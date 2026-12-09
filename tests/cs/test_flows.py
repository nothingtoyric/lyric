from customer_service.domain.enums import FlowCode, Intent
from customer_service.domain.flows import FLOW_DEFINITIONS, flow_for_intent


def test_order_status_flow_definition():
    definition = flow_for_intent(Intent.ORDER_STATUS_QUERY)

    assert definition is not None
    assert definition.code == FlowCode.ORDER_STATUS
    assert definition.required_slots == ("orderNo",)
    assert definition.tool_name == "get_order_status"
    assert definition.confirmation_required is False


def test_unknown_intent_has_no_flow():
    assert flow_for_intent(Intent.CHIT_CHAT) is None
    assert FlowCode.ORDER_STATUS in FLOW_DEFINITIONS
