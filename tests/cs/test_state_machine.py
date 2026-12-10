from customer_service.domain.enums import (
    ControlAction,
    FlowCode,
    FlowStatus,
    Intent,
    StepCode,
    TurnAction,
)
from customer_service.domain.models import FlowSnapshot
from customer_service.domain.state_machine import StateMachine
from customer_service.llm.base import LLMInterpretation


def test_starts_flow_and_asks_for_missing_order_no():
    decision = StateMachine().decide(
        None,
        LLMInterpretation(intent=Intent.ORDER_STATUS_QUERY, confidence=0.95),
    )

    assert decision.action == TurnAction.ASK
    assert decision.flow is not None
    assert decision.flow.flow_code == FlowCode.ORDER_STATUS
    assert decision.flow.step == StepCode.COLLECTING_SLOTS
    assert decision.prompt == "请提供订单号"


def test_merges_slot_and_executes_when_complete():
    active = FlowSnapshot(
        flow_state_id=1,
        flow_code=FlowCode.ORDER_STATUS,
        status=FlowStatus.ACTIVE,
        step=StepCode.COLLECTING_SLOTS,
        slots={},
    )
    decision = StateMachine().decide(
        active,
        LLMInterpretation(
            intent=Intent.ORDER_STATUS_QUERY,
            confidence=0.95,
            slots={"orderNo": "ORD0000000001"},
        ),
    )

    assert decision.action == TurnAction.EXECUTE
    assert decision.tool_name == "get_order_status"
    assert decision.flow is not None
    assert decision.flow.step == StepCode.EXECUTING


def test_cancel_takes_precedence_over_active_flow():
    active = FlowSnapshot(
        flow_state_id=1,
        flow_code=FlowCode.ORDER_STATUS,
        status=FlowStatus.ACTIVE,
        step=StepCode.COLLECTING_SLOTS,
        slots={"orderNo": "ORD0000000001"},
    )
    decision = StateMachine().decide(
        active,
        LLMInterpretation(
            intent=Intent.FLOW_CANCEL,
            confidence=0.99,
            control_action=ControlAction.CANCEL,
        ),
    )

    assert decision.action == TurnAction.CANCEL
    assert decision.flow is not None
    assert decision.flow.status == FlowStatus.CANCELLED
    assert decision.flow.slots == {}
