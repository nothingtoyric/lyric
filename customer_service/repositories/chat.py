from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol

from app.database import db_cursor, fetch_all, fetch_one
from app.utils import count_total, local_now, make_no, offset_limit

from customer_service.domain.enums import FlowCode, FlowStatus, StepCode
from customer_service.domain.models import FlowSnapshot


@dataclass(frozen=True)
class SessionRecord:
    id: int
    session_no: str
    user_id: int
    status_code: str
    created_at: datetime
    updated_at: datetime
    last_activity_at: datetime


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


class ChatRepository(Protocol):
    def create_session(self, user_id: int) -> SessionRecord: ...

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

    def create_session(self, user_id: int) -> SessionRecord:
        now = local_now()
        with db_cursor() as (_, cursor):
            cursor.execute(
                """
                INSERT INTO cs_sessions (
                    session_no, user_id, status_code, created_at, updated_at, last_activity_at
                ) VALUES (%s, %s, 'active', %s, %s, %s)
                """,
                (make_no("CS"), user_id, now, now, now),
            )
            session_id = cursor.lastrowid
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
