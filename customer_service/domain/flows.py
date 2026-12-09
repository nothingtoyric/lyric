from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from .enums import FlowCode, Intent


@dataclass(frozen=True)
class FlowDefinition:
    code: FlowCode
    intents: tuple[Intent, ...]
    required_slots: tuple[str, ...]
    optional_slots: tuple[str, ...]
    slot_prompts: Mapping[str, str]
    confirmation_required: bool
    tool_name: str
    completion_template: str


ORDER_STATUS_FLOW = FlowDefinition(
    code=FlowCode.ORDER_STATUS,
    intents=(Intent.ORDER_STATUS_QUERY,),
    required_slots=("orderNo",),
    optional_slots=(),
    slot_prompts={"orderNo": "请提供订单号"},
    confirmation_required=False,
    tool_name="get_order_status",
    completion_template="订单 {orderNo} 当前状态为 {statusCode}，应付金额 {payableAmount} 元。",
)

FLOW_DEFINITIONS: dict[FlowCode, FlowDefinition] = {
    ORDER_STATUS_FLOW.code: ORDER_STATUS_FLOW,
}


def flow_for_intent(intent: Intent) -> FlowDefinition | None:
    for definition in FLOW_DEFINITIONS.values():
        if intent in definition.intents:
            return definition
    return None
