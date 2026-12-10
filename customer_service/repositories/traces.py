from __future__ import annotations

import json
from typing import Any, Protocol

from app.database import execute
from app.utils import make_no


class TraceRepository(Protocol):
    def record(
        self,
        *,
        session_id: int,
        model_code: str | None,
        intent: str | None,
        flow_code: str | None,
        action: str | None,
        tool_name: str | None,
        status_code: str,
        memory_refs: list[int],
        rag_refs: list[dict[str, Any]],
        latency_ms: int,
    ) -> None: ...


class MySqlTraceRepository:
    def record(
        self,
        *,
        session_id: int,
        model_code: str | None,
        intent: str | None,
        flow_code: str | None,
        action: str | None,
        tool_name: str | None,
        status_code: str,
        memory_refs: list[int],
        rag_refs: list[dict[str, Any]],
        latency_ms: int,
    ) -> None:
        execute(
            """
            INSERT INTO cs_traces (
                trace_id, session_id, step, intent_code, flow_code,
                action, tool_name, model_name, model_code, memory_refs,
                rag_refs, latency_ms, status_code
            ) VALUES (%s, %s, 'chat_turn', %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                make_no("TR"),
                session_id,
                intent,
                flow_code,
                action,
                tool_name,
                model_code,
                model_code,
                json.dumps(memory_refs),
                json.dumps(rag_refs, ensure_ascii=False),
                latency_ms,
                status_code,
            ),
        )
