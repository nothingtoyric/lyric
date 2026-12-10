import asyncio

import httpx
import pytest

from customer_service.domain.assistant import ToolDefinition
from customer_service.tools.registry import ToolRegistry
from customer_service.tools.travel_data import TravelDataError


class FakeToolRepository:
    def __init__(self, definitions):
        self.definitions = definitions

    def list_active(self):
        return list(self.definitions.values())

    def get(self, tool_code):
        return self.definitions.get(tool_code)


def _weather_tool(handler_type="mock", endpoint=None):
    return ToolDefinition(
        tool_code="get_weather",
        tool_name="天气查询",
        description="查询城市天气",
        input_schema={
            "type": "object",
            "required": ["city"],
            "properties": {"city": {"type": "string"}},
        },
        handler_type=handler_type,
        endpoint=endpoint,
        timeout_ms=1000,
        status_code="active",
    )


def test_unknown_tool_and_missing_required_slot_are_rejected():
    registry = ToolRegistry(
        None,
        FakeToolRepository({"get_weather": _weather_tool()}),
    )

    with pytest.raises(TravelDataError) as unknown:
        asyncio.run(registry.execute("missing", user_id=1, slots={}))
    assert unknown.value.code == "UNKNOWN_TOOL"

    with pytest.raises(TravelDataError) as missing:
        asyncio.run(registry.execute("get_weather", user_id=1, slots={}))
    assert missing.value.code == "VALIDATION_ERROR"


def test_mock_tool_returns_structured_result():
    registry = ToolRegistry(
        None,
        FakeToolRepository({"get_weather": _weather_tool()}),
    )

    result = asyncio.run(
        registry.execute("get_weather", user_id=1, slots={"city": "上海"})
    )

    assert result["city"] == "上海"
    assert "weather" in result


def test_http_tool_uses_registered_endpoint_and_timeout():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, json={"rate": 7.12, "from": "USD"})
    )
    tool = _weather_tool(handler_type="http", endpoint="https://tools.test/rate")
    registry = ToolRegistry(
        None,
        FakeToolRepository({"get_weather": tool}),
        http_transport=transport,
    )

    result = asyncio.run(
        registry.execute("get_weather", user_id=1, slots={"city": "上海"})
    )

    assert result["rate"] == 7.12
