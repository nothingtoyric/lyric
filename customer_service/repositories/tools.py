from __future__ import annotations

import json
from typing import Any, Protocol

from app.database import fetch_all, fetch_one
from customer_service.domain.assistant import ToolDefinition


class ToolRepository(Protocol):
    def list_active(self) -> list[ToolDefinition]: ...

    def get(self, tool_code: str) -> ToolDefinition | None: ...


def _schema(value: Any) -> dict[str, Any]:
    if value is None:
        return {}
    if isinstance(value, (bytes, bytearray)):
        value = value.decode("utf-8")
    if isinstance(value, str):
        value = json.loads(value)
    return value if isinstance(value, dict) else {}


class MySqlToolRepository:
    @staticmethod
    def _from_row(row: dict[str, Any]) -> ToolDefinition:
        return ToolDefinition(
            tool_code=str(row["tool_code"]),
            tool_name=str(row["tool_name"]),
            description=str(row["description"]),
            input_schema=_schema(row["input_schema"]),
            handler_type=str(row["handler_type"]),
            endpoint=row["endpoint"],
            timeout_ms=int(row["timeout_ms"]),
            status_code=str(row["status_code"]),
        )

    def list_active(self) -> list[ToolDefinition]:
        rows = fetch_all(
            """
            SELECT * FROM cs_tool_definitions
            WHERE status_code = 'active'
            ORDER BY tool_code ASC
            """
        )
        return [self._from_row(row) for row in rows]

    def get(self, tool_code: str) -> ToolDefinition | None:
        row = fetch_one(
            "SELECT * FROM cs_tool_definitions WHERE tool_code = %s",
            (tool_code,),
        )
        return self._from_row(row) if row is not None else None


DEFAULT_TOOLS: dict[str, ToolDefinition] = {
    "get_order_status": ToolDefinition(
        tool_code="get_order_status",
        tool_name="订单状态查询",
        description="查询订单状态、支付和产品信息",
        input_schema={
            "type": "object",
            "properties": {"orderNo": {"type": "string"}},
            "required": ["orderNo"],
        },
        handler_type="local",
        endpoint=None,
        timeout_ms=3000,
        status_code="active",
    )
}


class StaticToolRepository:
    def __init__(self, definitions: dict[str, ToolDefinition] | None = None):
        self.definitions = dict(definitions or DEFAULT_TOOLS)

    def list_active(self) -> list[ToolDefinition]:
        return [
            definition
            for definition in self.definitions.values()
            if definition.status_code == "active"
        ]

    def get(self, tool_code: str) -> ToolDefinition | None:
        return self.definitions.get(tool_code)
