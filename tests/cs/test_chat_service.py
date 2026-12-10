import asyncio
from dataclasses import replace
from datetime import datetime

from customer_service.domain.enums import FlowStatus
from customer_service.domain.state_machine import StateMachine
from customer_service.errors import AppError
from customer_service.llm.mock import MockLLMClient
from customer_service.repositories.chat import (
    NewMessage,
    SavedTurn,
    SessionRecord,
)
from customer_service.schemas import MessageRequest
from customer_service.services.chat import ChatService
from customer_service.tools.travel_data import TravelDataError

NOW = datetime(2025, 1, 1, 10, 0, 0)


class FakeRepository:
    def __init__(self):
        self.session = SessionRecord(
            id=1,
            session_no="S1",
            user_id=10001,
            status_code="active",
            created_at=NOW,
            updated_at=NOW,
            last_activity_at=NOW,
        )
        self.active_flow = None
        self._next_flow_id = 0

    def get_session_for_user(self, session_id, user_id):
        if session_id == 1 and user_id == 10001:
            return self.session
        return None

    def list_messages(self, session_id, page_no, page_size):
        return [], 0

    def get_active_flow(self, session_id):
        return self.active_flow

    def list_suspended_flows(self, session_id):
        return []

    def save_turn(
        self,
        *,
        session_id,
        user_message: NewMessage,
        assistant_message: NewMessage,
        flow,
        create_flow: bool,
    ):
        flow_id = None
        if flow is not None:
            if create_flow or flow.flow_state_id is None:
                self._next_flow_id += 1
                flow_id = self._next_flow_id
                self.active_flow = replace(flow, flow_state_id=flow_id)
            else:
                flow_id = flow.flow_state_id
                if flow.status == FlowStatus.ACTIVE:
                    self.active_flow = flow
                elif self.active_flow is not None:
                    self.active_flow = None
        return SavedTurn(
            user_message_id=10,
            assistant_message_id=11,
            flow_state_id=flow_id,
        )


class FakeTools:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = []

    async def execute(self, tool_name, *, user_id, slots):
        self.calls.append((tool_name, slots))
        if self.error is not None:
            raise self.error
        return self.result


def test_chat_service_asks_for_order_no_then_completes():
    repository = FakeRepository()
    tools = FakeTools(
        result={
            "orderNo": "ORD0000000001",
            "statusCode": "paid",
            "payableAmount": 899.0,
        }
    )
    service = ChatService(repository, MockLLMClient(), tools, StateMachine())

    first = asyncio.run(
        service.handle(10001, 1, MessageRequest(messageType="text", content="帮我查订单"))
    )
    assert "订单号" in first.reply
    assert tools.calls == []

    second = asyncio.run(
        service.handle(
            10001, 1, MessageRequest(messageType="text", content="ORD0000000001")
        )
    )
    assert "已支付" in second.reply
    assert tools.calls == [("get_order_status", {"orderNo": "ORD0000000001"})]
    assert second.flow is not None
    assert second.flow.status == "completed"


def test_chat_service_handles_tool_not_found_without_fabricating_data():
    tools = FakeTools(error=TravelDataError("NOT_FOUND", "订单不存在"))
    service = ChatService(FakeRepository(), MockLLMClient(), tools, StateMachine())

    response = asyncio.run(
        service.handle(
            10001, 1, MessageRequest(messageType="text", content="ORD9999999999")
        )
    )

    assert "未找到" in response.reply or "不存在" in response.reply
    assert "paid" not in response.reply


def test_chat_service_clarifies_unknown_input():
    service = ChatService(
        FakeRepository(), MockLLMClient(), FakeTools(), StateMachine()
    )

    response = asyncio.run(
        service.handle(10001, 1, MessageRequest(messageType="text", content="随便聊聊"))
    )

    assert response.reply
    assert response.flow is None


class SlowLLM(MockLLMClient):
    def __init__(self):
        super().__init__()
        self.active = 0
        self.max_active = 0

    async def interpret(self, context):
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        await asyncio.sleep(0.01)
        self.active -= 1
        return await super().interpret(context)


class ErrorFlowRepository(FakeRepository):
    def get_active_flow(self, session_id):
        raise AppError(500, "boom", "INTERNAL_ERROR")


def test_stream_fallback_emits_error_event_when_handle_raises():
    service = ChatService(ErrorFlowRepository(), MockLLMClient(), FakeTools())

    async def collect():
        return [
            event
            async for event in service.handle_stream(
                10001,
                1,
                MessageRequest(messageType="text", content="你好"),
            )
        ]

    events = asyncio.run(collect())

    assert events == [
        {
            "event": "error",
            "data": {"errorCode": "INTERNAL_ERROR", "detail": "boom"},
        }
    ]


def test_chat_service_serializes_same_session_requests():
    llm = SlowLLM()
    service = ChatService(FakeRepository(), llm, FakeTools(), StateMachine())

    async def run_two():
        await asyncio.gather(
            service.handle(
                10001, 1, MessageRequest(messageType="text", content="帮我查订单")
            ),
            service.handle(
                10001, 1, MessageRequest(messageType="text", content="帮我查订单")
            ),
        )

    asyncio.run(run_two())

    assert llm.max_active == 1
