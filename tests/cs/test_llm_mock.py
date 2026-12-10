import asyncio

from customer_service.domain.enums import ControlAction, Intent
from customer_service.llm.base import LLMContext
from customer_service.llm.mock import MockLLMClient


def test_mock_extracts_order_no():
    result = asyncio.run(
        MockLLMClient().interpret(LLMContext(message="帮我查下订单 ORD0000000001"))
    )

    assert result.intent == Intent.ORDER_STATUS_QUERY
    assert result.slots["orderNo"] == "ORD0000000001"
    assert result.control_action == ControlAction.NONE


def test_mock_recognizes_cancel_and_chitchat():
    llm = MockLLMClient()
    cancel = asyncio.run(llm.interpret(LLMContext(message="取消")))
    chat = asyncio.run(llm.interpret(LLMContext(message="你好呀")))

    assert cancel.control_action == ControlAction.CANCEL
    assert chat.intent == Intent.CHIT_CHAT


def test_mock_extracts_order_no_adjacent_to_chinese_and_uppercases():
    result = asyncio.run(
        MockLLMClient().interpret(
            LLMContext(message="帮我查订单ord0000000001")
        )
    )

    assert result.slots["orderNo"] == "ORD0000000001"


def test_mock_routes_common_policy_questions_to_faq():
    llm = MockLLMClient()

    refund = asyncio.run(llm.interpret(LLMContext(message="可以退款吗")))
    cancel = asyncio.run(llm.interpret(LLMContext(message="可以取消订单吗")))

    assert refund.intent == Intent.FAQ_QUERY
    assert cancel.intent == Intent.FAQ_QUERY
