from __future__ import annotations

from typing import Any

import httpx

from customer_service.domain.assistant import ToolDefinition
from customer_service.repositories.tools import StaticToolRepository, ToolRepository
from customer_service.services.rag import RagService

from .travel_data import TravelDataClient, TravelDataError


class ToolRegistry:
    def __init__(
        self,
        travel_data: TravelDataClient | None,
        repository: ToolRepository | None = None,
        http_transport: httpx.AsyncBaseTransport | None = None,
        rag: RagService | None = None,
    ):
        self.travel_data = travel_data
        self.repository = repository or StaticToolRepository()
        self.http_transport = http_transport
        self.rag = rag

    async def execute(
        self, tool_name: str, *, user_id: int, slots: dict[str, Any]
    ) -> dict[str, Any]:
        definition = self.repository.get(tool_name)
        if definition is None or definition.status_code != "active":
            raise TravelDataError("UNKNOWN_TOOL", f"未知或已停用工具: {tool_name}")
        self._validate_schema(definition.input_schema, slots)

        if definition.handler_type in {"local", "travel_data"}:
            return await self._execute_local(definition, user_id, slots)
        if definition.handler_type == "mock":
            return self._execute_mock(definition, slots)
        if definition.handler_type == "http":
            return await self._execute_http(definition, slots)
        raise TravelDataError(
            "UNKNOWN_TOOL",
            f"不支持的 handler_type: {definition.handler_type}",
        )

    async def _execute_local(
        self,
        definition: ToolDefinition,
        user_id: int,
        slots: dict[str, Any],
    ) -> dict[str, Any]:
        if definition.tool_code == "get_order_status":
            if self.travel_data is None:
                raise TravelDataError("TOOL_ERROR", "订单查询客户端未配置")
            order_no = slots.get("orderNo")
            if not order_no:
                raise TravelDataError("VALIDATION_ERROR", "缺少订单号")
            order = await self.travel_data.find_order_by_no(user_id, str(order_no))
            if order is None:
                raise TravelDataError("NOT_FOUND", "订单不存在")
            return await self.travel_data.get_order_detail(
                user_id, int(order["orderId"])
            )
        if definition.tool_code == "search_faq":
            if self.rag is None:
                raise TravelDataError("TOOL_ERROR", "RAG 服务未配置")
            query = slots.get("query")
            if not query:
                raise TravelDataError("VALIDATION_ERROR", "缺少查询词")
            hits = self.rag.search(str(query))
            return {
                "hits": [
                    {
                        "sourceType": hit.source_type,
                        "sourceId": hit.source_id,
                        "title": hit.title,
                        "category": hit.category,
                        "content": hit.content,
                        "score": hit.score,
                    }
                    for hit in hits
                ]
            }
        raise TravelDataError(
            "UNKNOWN_TOOL",
            f"本地工具尚未实现: {definition.tool_code}",
        )

    @staticmethod
    def _execute_mock(
        definition: ToolDefinition, slots: dict[str, Any]
    ) -> dict[str, Any]:
        if definition.tool_code == "get_weather":
            return {
                "city": str(slots["city"]),
                "weather": "晴",
                "temperature": 26,
            }
        raise TravelDataError(
            "UNKNOWN_TOOL",
            f"Mock 工具尚未实现: {definition.tool_code}",
        )

    async def _execute_http(
        self, definition: ToolDefinition, slots: dict[str, Any]
    ) -> dict[str, Any]:
        if not definition.endpoint:
            raise TravelDataError("TOOL_ERROR", "HTTP 工具缺少 endpoint")
        if not definition.endpoint.startswith(("http://", "https://")):
            raise TravelDataError("TOOL_ERROR", "HTTP 工具 endpoint 非法")
        for attempt in range(2):
            try:
                async with httpx.AsyncClient(
                    timeout=definition.timeout_ms / 1000,
                    transport=self.http_transport,
                ) as client:
                    response = await client.post(definition.endpoint, json=slots)
            except httpx.TimeoutException as exc:
                if attempt == 0:
                    continue
                raise TravelDataError("TIMEOUT", "工具调用超时") from exc
            except httpx.InvalidURL as exc:
                raise TravelDataError("TOOL_ERROR", f"工具 endpoint 非法: {exc}") from exc
            except httpx.HTTPError as exc:
                raise TravelDataError("TOOL_ERROR", f"工具调用失败: {exc}") from exc

            if response.status_code >= 500 and attempt == 0:
                continue
            if response.status_code >= 400:
                raise TravelDataError(
                    "TOOL_ERROR",
                    f"工具返回错误状态: {response.status_code}",
                )
            try:
                payload = response.json()
            except ValueError as exc:
                raise TravelDataError("TOOL_ERROR", "工具返回非 JSON") from exc
            return payload if isinstance(payload, dict) else {"result": payload}

        raise TravelDataError("TOOL_ERROR", "工具调用失败")

    @staticmethod
    def _validate_schema(schema: dict[str, Any], slots: dict[str, Any]) -> None:
        required = schema.get("required", [])
        if isinstance(required, list):
            for name in required:
                value = slots.get(name)
                if value is None or (
                    isinstance(value, str) and not value.strip()
                ):
                    raise TravelDataError(
                        "VALIDATION_ERROR", f"缺少参数: {name}"
                    )

        properties = schema.get("properties", {})
        if not isinstance(properties, dict):
            return
        for name, spec in properties.items():
            if name not in slots or not isinstance(spec, dict):
                continue
            value = slots[name]
            expected = spec.get("type")
            if expected == "string" and not isinstance(value, str):
                raise TravelDataError(
                    "VALIDATION_ERROR", f"参数 {name} 必须为字符串"
                )
            if expected == "number" and (
                not isinstance(value, (int, float)) or isinstance(value, bool)
            ):
                raise TravelDataError(
                    "VALIDATION_ERROR", f"参数 {name} 必须为数字"
                )
            if expected == "integer" and (
                not isinstance(value, int) or isinstance(value, bool)
            ):
                raise TravelDataError(
                    "VALIDATION_ERROR", f"参数 {name} 必须为整数"
                )
            if expected == "boolean" and not isinstance(value, bool):
                raise TravelDataError(
                    "VALIDATION_ERROR", f"参数 {name} 必须为布尔值"
                )
            if expected == "object" and not isinstance(value, dict):
                raise TravelDataError(
                    "VALIDATION_ERROR", f"参数 {name} 必须为对象"
                )
            if expected == "array" and not isinstance(value, list):
                raise TravelDataError(
                    "VALIDATION_ERROR", f"参数 {name} 必须为数组"
                )
            enum_values = spec.get("enum")
            if isinstance(enum_values, list) and value not in enum_values:
                raise TravelDataError(
                    "VALIDATION_ERROR", f"参数 {name} 不在允许范围"
                )
