from __future__ import annotations

import re

from customer_service.domain.enums import ControlAction, FlowCode, Intent

from .base import LLMClient, LLMContext, LLMInterpretation, ReplyContext

ORDER_NO_RE = re.compile(
    r"(?<![A-Za-z0-9])(?:ORD|TR|RR|WO)[A-Z0-9]{6,}(?![A-Za-z0-9])",
    re.IGNORECASE,
)
STATUS_LABELS = {
    "pending_payment": "待支付",
    "paid": "已支付",
    "cancelled": "已取消",
    "in_progress": "进行中",
    "finished": "已完成",
}
WEATHER_NOISE = (
    "帮我查",
    "查一下",
    "查询",
    "看看",
    "我想",
    "我要",
    "帮我",
    "查",
    "今天",
    "明天",
    "后天",
    "现在",
    "当前",
)


def _clean_city(text: str) -> str:
    value = text.strip("，,。！!？? ")
    for word in sorted(WEATHER_NOISE, key=len, reverse=True):
        value = value.replace(word, "")
    return value.strip("，,。！!？? ")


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
                slots={"orderNo": match.group(0).upper()} if match else {},
            )
        if context.active_flow is not None and context.active_flow.flow_code == FlowCode.WEATHER:
            if "天气" in text:
                city = _clean_city(text.split("天气", 1)[0])
            else:
                city = _clean_city(text)
                if any(
                    word in text
                    for word in ("你好", "谢谢", "取消", "继续", "不是", "没有")
                ):
                    city = ""
            return LLMInterpretation(
                intent=Intent.WEATHER_QUERY,
                confidence=0.92,
                slots={"city": city} if city else {},
            )
        if "天气" in text:
            city = _clean_city(text.split("天气", 1)[0])
            return LLMInterpretation(
                intent=Intent.WEATHER_QUERY,
                confidence=0.92,
                slots={"city": city} if city else {},
            )
        if any(word in text for word in ("你好", "谢谢", "在吗", "嗨")):
            return LLMInterpretation(intent=Intent.CHIT_CHAT, confidence=0.90)
        if any(
            word in text
            for word in (
                "政策",
                "规则",
                "退改",
                "退款",
                "取消",
                "入住",
                "发票",
                "行李",
                "积分",
                "保修",
            )
        ):
            return LLMInterpretation(intent=Intent.FAQ_QUERY, confidence=0.90)
        if any(word in text for word in ("推荐", "酒店", "产品")):
            return LLMInterpretation(intent=Intent.PRODUCT_INQUIRY, confidence=0.85)
        return LLMInterpretation(intent=Intent.UNKNOWN, confidence=0.30)

    async def generate_reply(self, context: ReplyContext) -> str:
        if context.tool_result:
            data = context.tool_result
            if "weather" in data:
                return (
                    f"{data.get('city', '')}当前天气 {data.get('weather', '')}，"
                    f"气温 {data.get('temperature', '')}℃。"
                )
            status = str(data.get("statusCode", ""))
            label = STATUS_LABELS.get(status, status)
            parts = [f"订单 {data.get('orderNo', '')} 当前状态为 {label}"]

            order_type = data.get("orderTypeCode")
            if order_type:
                parts.append(f"订单类型 {order_type}")

            items = data.get("items") or []
            if items and items[0].get("productName"):
                parts.append(f"产品 {items[0]['productName']}")

            amount = data.get("payableAmount")
            if amount is not None:
                try:
                    amount_text = f"{float(amount):.2f}"
                except (TypeError, ValueError):
                    amount_text = str(amount)
                parts.append(f"应付金额 {amount_text} 元")

            created_at = data.get("createdAt")
            if created_at:
                parts.append(f"下单时间 {created_at}")

            return "，".join(parts) + "。"
        if context.clarification:
            return context.clarification
        if context.rag_hits:
            sources = "\n".join(
                f"[{index + 1}] {hit.title}（{hit.category}）：{hit.content}"
                for index, hit in enumerate(context.rag_hits)
            )
            return (
                f"为你查到以下信息：\n{sources}\n\n"
                f"来源：{context.rag_hits[0].title}（{context.rag_hits[0].category}）"
            )
        if context.intent in {Intent.FAQ_QUERY, Intent.KNOWLEDGE_QUERY}:
            return "我暂时没有找到可靠的政策信息，可以提交工单让客服进一步处理。"
        if context.memories and any(
            word in context.user_message for word in ("推荐", "酒店", "行程", "偏好")
        ):
            preferences = "；".join(
                f"{memory.memory_key}={memory.memory_value}"
                for memory in context.memories
            )
            return f"根据你的长期偏好（{preferences}），为你推荐合适的酒店产品。"
        return "我可以帮你查订单、看行程、申请退款或提交工单。你想先了解哪一项？"
