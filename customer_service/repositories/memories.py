from __future__ import annotations

from typing import Any, Protocol

from app.database import execute, fetch_all, fetch_one
from customer_service.domain.assistant import MemoryRecord


class MemoryRepository(Protocol):
    def list_for_user(self, user_id: int) -> list[MemoryRecord]: ...

    def upsert(
        self,
        user_id: int,
        memory_type: str,
        memory_key: str,
        memory_value: str,
        source_session_id: int | None,
        confidence: float = 1.0,
    ) -> MemoryRecord: ...

    def delete(self, memory_id: int, user_id: int) -> bool: ...


class MySqlMemoryRepository:
    @staticmethod
    def _from_row(row: dict[str, Any]) -> MemoryRecord:
        return MemoryRecord(
            id=int(row["id"]),
            user_id=int(row["user_id"]),
            memory_type=str(row["memory_type"]),
            memory_key=str(row["memory_key"]),
            memory_value=str(row["memory_value"]),
            source_session_id=(
                int(row["source_session_id"])
                if row["source_session_id"] is not None
                else None
            ),
            confidence=float(row["confidence"]),
            status_code=str(row["status_code"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def list_for_user(self, user_id: int) -> list[MemoryRecord]:
        rows = fetch_all(
            """
            SELECT * FROM cs_memories
            WHERE user_id = %s AND status_code = 'active'
            ORDER BY updated_at DESC, id DESC
            """,
            (user_id,),
        )
        return [self._from_row(row) for row in rows]

    def upsert(
        self,
        user_id: int,
        memory_type: str,
        memory_key: str,
        memory_value: str,
        source_session_id: int | None,
        confidence: float = 1.0,
    ) -> MemoryRecord:
        execute(
            """
            INSERT INTO cs_memories (
                user_id, memory_type, memory_key, memory_value,
                source_session_id, confidence, status_code
            ) VALUES (%s, %s, %s, %s, %s, %s, 'active')
            ON DUPLICATE KEY UPDATE
                memory_value = VALUES(memory_value),
                source_session_id = VALUES(source_session_id),
                confidence = VALUES(confidence),
                status_code = 'active',
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                user_id,
                memory_type,
                memory_key,
                memory_value,
                source_session_id,
                confidence,
            ),
        )
        row = fetch_one(
            """
            SELECT * FROM cs_memories
            WHERE user_id = %s AND memory_type = %s AND memory_key = %s
            """,
            (user_id, memory_type, memory_key),
        )
        if row is None:
            raise RuntimeError("长期记忆写入失败")
        return self._from_row(row)

    def delete(self, memory_id: int, user_id: int) -> bool:
        return (
            execute(
                "DELETE FROM cs_memories WHERE id = %s AND user_id = %s",
                (memory_id, user_id),
            )
            > 0
        )
