from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol

import pymysql

from app.database import db_cursor, fetch_all, fetch_one
from app.utils import count_total, local_now, make_no, offset_limit
from customer_service.domain.enums import FlowCode, FlowStatus, StepCode
from customer_service.domain.models import FlowSnapshot
from customer_service.errors import AppError


@dataclass(frozen=True)
class SessionRecord:
    id: int
    session_no: str
    user_id: int
    status_code: str
    created_at: datetime
    updated_at: datetime
    last_activity_at: datetime
    model_code: str | None = None


@dataclass(frozen=True)
class MessageRecord:
    id: int
    session_id: int
    role: str
    message_type: str
    content: str | None
    payload: dict[str, Any] | None
    intent_code: str | None
    confidence: float | None
    flow_code: str | None
    flow_state_id: int | None
    created_at: datetime


@dataclass(frozen=True)
class NewMessage:
    role: str
    message_type: str
    content: str | None = None
    payload: dict[str, Any] | None = None
    intent_code: str | None = None
    confidence: float | None = None
    flow_code: str | None = None


@dataclass(frozen=True)
class SavedTurn:
    user_message_id: int
    assistant_message_id: int
    flow_state_id: int | None


class ChatRepository(Protocol):
    def create_session(
        self, user_id: int, model_code: str | None = None
    ) -> SessionRecord: ...

    def list_sessions(
        self, user_id: int, page_no: int, page_size: int
    ) -> tuple[list[SessionRecord], int]: ...

    def get_session_for_user(
        self, session_id: int, user_id: int
    ) -> SessionRecord | None: ...

    def list_messages(
        self, session_id: int, page_no: int, page_size: int
    ) -> tuple[list[MessageRecord], int]: ...

    def get_active_flow(self, session_id: int) -> FlowSnapshot | None: ...

    def list_suspended_flows(self, session_id: int) -> list[FlowSnapshot]: ...

    def save_turn(
        self,
        *,
        session_id: int,
        user_message: NewMessage,
        assistant_message: NewMessage,
        flow: FlowSnapshot | None,
        create_flow: bool,
    ) -> SavedTurn: ...


def _loads_json(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (dict, list)):
        return value
    if isinstance(value, (bytes, bytearray)):
        value = value.decode("utf-8")
    return json.loads(value)


class MySqlChatRepository:
    @staticmethod
    def _session_from_row(row: dict[str, Any]) -> SessionRecord:
        return SessionRecord(
            id=int(row["id"]),
            session_no=str(row["session_no"]),
            user_id=int(row["user_id"]),
            status_code=str(row["status_code"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            last_activity_at=row["last_activity_at"],
            model_code=row.get("model_code"),
        )

    @staticmethod
    def _message_from_row(row: dict[str, Any]) -> MessageRecord:
        return MessageRecord(
            id=int(row["id"]),
            session_id=int(row["session_id"]),
            role=str(row["role"]),
            message_type=str(row["message_type"]),
            content=row["content"],
            payload=_loads_json(row["payload"]),
            intent_code=row["intent_code"],
            confidence=float(row["confidence"]) if row["confidence"] is not None else None,
            flow_code=row["flow_code"],
            flow_state_id=int(row["flow_state_id"]) if row["flow_state_id"] is not None else None,
            created_at=row["created_at"],
        )

    @staticmethod
    def _flow_from_row(row: dict[str, Any]) -> FlowSnapshot:
        return FlowSnapshot(
            flow_state_id=int(row["id"]),
            flow_code=FlowCode(row["flow_code"]),
            status=FlowStatus(row["status_code"]),
            step=StepCode(row["step_code"]),
            slots=_loads_json(row["slots"]) or {},
            stack_order=row["stack_order"],
        )

    def create_session(
        self, user_id: int, model_code: str | None = None
    ) -> SessionRecord:
        now = local_now()
        try:
            with db_cursor() as (_, cursor):
                cursor.execute(
                    """
                    INSERT INTO cs_sessions (
                        session_no, user_id, model_code, status_code,
                        created_at, updated_at, last_activity_at
                    ) VALUES (%s, %s, %s, 'active', %s, %s, %s)
                    """,
                    (make_no("CS"), user_id, model_code, now, now, now),
                )
                session_id = cursor.lastrowid
        except pymysql.err.IntegrityError as exc:
            raise AppError(401, "用户不存在或不可用", "UNAUTHORIZED") from exc
        row = fetch_one("SELECT * FROM cs_sessions WHERE id = %s", (session_id,))
        if row is None:
            raise RuntimeError("会话创建失败")
        return self._session_from_row(row)

    def list_sessions(
        self, user_id: int, page_no: int, page_size: int
    ) -> tuple[list[SessionRecord], int]:
        offset, limit = offset_limit(page_no, page_size)
        rows = fetch_all(
            """
            SELECT * FROM cs_sessions
            WHERE user_id = %s
            ORDER BY last_activity_at DESC, id DESC
            LIMIT %s OFFSET %s
            """,
            (user_id, limit, offset),
        )
        total = count_total(
            "SELECT COUNT(*) AS total FROM cs_sessions WHERE user_id = %s",
            (user_id,),
        )
        return [self._session_from_row(row) for row in rows], total

    def get_session_for_user(
        self, session_id: int, user_id: int
    ) -> SessionRecord | None:
        row = fetch_one(
            "SELECT * FROM cs_sessions WHERE id = %s AND user_id = %s",
            (session_id, user_id),
        )
        return self._session_from_row(row) if row is not None else None

    def list_messages(
        self, session_id: int, page_no: int, page_size: int
    ) -> tuple[list[MessageRecord], int]:
        offset, limit = offset_limit(page_no, page_size)
        rows = fetch_all(
            """
            SELECT * FROM cs_messages
            WHERE session_id = %s
            ORDER BY created_at DESC, id DESC
            LIMIT %s OFFSET %s
            """,
            (session_id, limit, offset),
        )
        total = count_total(
            "SELECT COUNT(*) AS total FROM cs_messages WHERE session_id = %s",
            (session_id,),
        )
        return [self._message_from_row(row) for row in rows], total

    def get_active_flow(self, session_id: int) -> FlowSnapshot | None:
        row = fetch_one(
            """
            SELECT * FROM cs_flow_states
            WHERE session_id = %s AND status_code = 'active'
            ORDER BY id DESC
            LIMIT 1
            """,
            (session_id,),
        )
        return self._flow_from_row(row) if row is not None else None

    def list_suspended_flows(self, session_id: int) -> list[FlowSnapshot]:
        rows = fetch_all(
            """
            SELECT * FROM cs_flow_states
            WHERE session_id = %s AND status_code = 'suspended'
            ORDER BY stack_order DESC, id DESC
            """,
            (session_id,),
        )
        return [self._flow_from_row(row) for row in rows]

    def save_turn(
        self,
        *,
        session_id: int,
        user_message: NewMessage,
        assistant_message: NewMessage,
        flow: FlowSnapshot | None,
        create_flow: bool,
    ) -> SavedTurn:
        now = local_now()
        with db_cursor() as (_, cursor):
            flow_state_id: int | None = None
            if flow is not None:
                slots_json = json.dumps(flow.slots, ensure_ascii=False)
                if create_flow or flow.flow_state_id is None:
                    cursor.execute(
                        """
                        INSERT INTO cs_flow_states (
                            session_id, flow_code, status_code, step_code, slots,
                            stack_order, created_at, updated_at
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            session_id,
                            flow.flow_code.value,
                            flow.status.value,
                            flow.step.value,
                            slots_json,
                            flow.stack_order,
                            now,
                            now,
                        ),
                    )
                    flow_state_id = int(cursor.lastrowid)
                else:
                    flow_state_id = int(flow.flow_state_id)
                    cursor.execute(
                        """
                        UPDATE cs_flow_states
                        SET status_code = %s, step_code = %s, slots = %s,
                            stack_order = %s, updated_at = %s
                        WHERE id = %s AND session_id = %s
                        """,
                        (
                            flow.status.value,
                            flow.step.value,
                            slots_json,
                            flow.stack_order,
                            now,
                            flow_state_id,
                            session_id,
                        ),
                    )

            user_message_id = self._insert_message(
                cursor, session_id, flow_state_id, user_message, now
            )
            assistant_message_id = self._insert_message(
                cursor, session_id, flow_state_id, assistant_message, now
            )
            cursor.execute(
                "UPDATE cs_sessions SET last_activity_at = %s, updated_at = %s WHERE id = %s",
                (now, now, session_id),
            )

        return SavedTurn(
            user_message_id=user_message_id,
            assistant_message_id=assistant_message_id,
            flow_state_id=flow_state_id,
        )

    @staticmethod
    def _insert_message(
        cursor,
        session_id: int,
        flow_state_id: int | None,
        message: NewMessage,
        now: datetime,
    ) -> int:
        payload = (
            json.dumps(message.payload, ensure_ascii=False)
            if message.payload is not None
            else None
        )
        cursor.execute(
            """
            INSERT INTO cs_messages (
                session_id, flow_state_id, role, message_type, content, payload,
                intent_code, confidence, flow_code, created_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                session_id,
                flow_state_id,
                message.role,
                message.message_type,
                message.content,
                payload,
                message.intent_code,
                message.confidence,
                message.flow_code,
                now,
            ),
        )
        return int(cursor.lastrowid)
