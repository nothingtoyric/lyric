from __future__ import annotations

from typing import Any

from .travel_data import TravelDataClient, TravelDataError


class ToolRegistry:
    def __init__(self, travel_data: TravelDataClient):
        self.travel_data = travel_data

    async def execute(
        self, tool_name: str, *, user_id: int, slots: dict[str, Any]
    ) -> dict[str, Any]:
        if tool_name == "get_order_status":
            order_no = slots.get("orderNo")
            if not order_no:
                raise TravelDataError("VALIDATION_ERROR", "缺少订单号")
            order = await self.travel_data.find_order_by_no(user_id, str(order_no))
            if order is None:
                raise TravelDataError("NOT_FOUND", "订单不存在")
            return await self.travel_data.get_order_detail(
                user_id, int(order["orderId"])
            )
        raise TravelDataError("UNKNOWN_TOOL", f"未知工具: {tool_name}")
