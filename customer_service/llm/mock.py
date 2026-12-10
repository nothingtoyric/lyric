from __future__ import annotations

import re

from customer_service.domain.enums import ControlAction, Intent
from .base import LLMClient, LLMContext, LLMInterpretation, ReplyContext

ORDER_NO_RE = re.compile(r"\b(?:ORD|TR|RR|WO)[A-Z0-9]{6,}\b", re.IGNORECASE)
STATUS_LABELS = {
    "pending_payment": "待支付",
    "paid": "已支付",
    "cancelled": "已取消",
    "in_progress": "进行中",
    "finished": "已完成",
}


class MockLLMClient(LLMClient):
    def __init__(self, scripted: list[LLMInterpretation] | None = None):
        self._scripted = list(scripted or [])

    async def interpret(self, context: LLMContext) -> LLMInterpretation:
        if self._scripted:
            return self._scripted.pop(0)

        text = context.message.strip()
        if text in {"取消", "算了", "不弄了"}:
            return LLMInterpretation(
                intent=Intent.FLOW_CANCEL,
                confidence=0.99,
                control_action=ControlAction.CANCEL,
            )
        if text in {"继续", "接着刚才", "恢复"}:
            return LLMInterpretation(
                intent=Intent.FLOW_RESUME,
                confidence=0.99,
                control_action=ControlAction.RESUME,
            )
        match = ORDER_NO_RE.search(text)
        if match or ("订单" in text and "查" in text):
            return LLMInterpretation(
                intent=Intent.ORDER_STATUS_QUERY,
                confidence=0.95,
                slots={"orderNo": match.group(0)} if match else {},
            )
        if any(word in text for word in ("你好", "谢谢", "在吗", "嗨")):
            return LLMInterpretation(intent=Intent.CHIT_CHAT, confidence=0.90)
        return LLMInterpretation(intent=Intent.UNKNOWN, confidence=0.30)

    async def generate_reply(self, context: ReplyContext) -> str:
        if context.tool_result:
            data = context.tool_result
            status = str(data.get("statusCode", ""))
            label = STATUS_LABELS.get(status, status)
            return (
                f"订单 {data.get('orderNo', '')} 当前状态为 {label}，"
                f"应付金额 {data.get('payableAmount', '')} 元。"
            )
        if context.clarification:
            return context.clarification
        return "我可以帮你查订单、看行程、申请退款或提交工单。你想先了解哪一项？"
