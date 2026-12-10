from __future__ import annotations

from dataclasses import replace

from customer_service.llm.base import LLMInterpretation

from .enums import ControlAction, FlowStatus, Intent, StepCode, TurnAction
from .flows import FLOW_DEFINITIONS, FlowDefinition, flow_for_intent
from .models import FlowSnapshot, TurnDecision

GENERIC_CLARIFICATION = "请告诉我你想咨询产品、查订单、看行程、申请退款还是提交工单？"


class StateMachine:
    """Pure dialogue state machine.

    The LLM only proposes an intent, control action and slots. This class is
    the authority for flow state, slot validation and the next action.
    """

    def decide(
        self, active_flow: FlowSnapshot | None, interpretation: LLMInterpretation
    ) -> TurnDecision:
        if interpretation.control_action == ControlAction.CANCEL:
            if active_flow is None:
                return TurnDecision(
                    action=TurnAction.CLARIFY,
                    flow=None,
                    intent=interpretation.intent,
                    prompt="当前没有进行中的任务。",
                    control_action=interpretation.control_action,
                )
            cancelled = replace(
                active_flow,
                status=FlowStatus.CANCELLED,
                step=StepCode.CANCELLED,
                slots={},
            )
            return TurnDecision(
                action=TurnAction.CANCEL,
                flow=cancelled,
                intent=interpretation.intent,
                prompt="已取消当前任务。",
                control_action=interpretation.control_action,
            )

        if interpretation.control_action == ControlAction.RESUME:
            return TurnDecision(
                action=TurnAction.RESUME,
                flow=None,
                intent=interpretation.intent,
                prompt="恢复暂存任务将在后续版本支持。",
                control_action=interpretation.control_action,
            )

        definition = flow_for_intent(interpretation.intent)

        if active_flow is not None:
            return self._continue_flow(active_flow, definition, interpretation)

        if definition is None:
            if interpretation.intent == Intent.CHIT_CHAT:
                return TurnDecision(
                    action=TurnAction.CHITCHAT,
                    flow=None,
                    intent=interpretation.intent,
                    control_action=interpretation.control_action,
                )
            return TurnDecision(
                action=TurnAction.CLARIFY,
                flow=None,
                intent=interpretation.intent,
                prompt=interpretation.clarification or GENERIC_CLARIFICATION,
                control_action=interpretation.control_action,
            )

        flow = FlowSnapshot(
            flow_state_id=None,
            flow_code=definition.code,
            status=FlowStatus.ACTIVE,
            step=StepCode.COLLECTING_SLOTS,
            slots=dict(interpretation.slots),
        )
        return self._advance(flow, definition, interpretation)

    def _continue_flow(
        self,
        active_flow: FlowSnapshot,
        definition: FlowDefinition | None,
        interpretation: LLMInterpretation,
    ) -> TurnDecision:
        active_definition = FLOW_DEFINITIONS.get(active_flow.flow_code)
        if active_definition is None:
            return TurnDecision(
                action=TurnAction.CLARIFY,
                flow=active_flow,
                intent=interpretation.intent,
                prompt=GENERIC_CLARIFICATION,
                control_action=interpretation.control_action,
            )

        slots = dict(active_flow.slots)
        slots.update(interpretation.slots)

        if active_flow.step == StepCode.AWAITING_CONFIRMATION:
            if interpretation.control_action == ControlAction.CONFIRM:
                return TurnDecision(
                    action=TurnAction.EXECUTE,
                    flow=replace(
                        active_flow,
                        slots=slots,
                        status=FlowStatus.ACTIVE,
                        step=StepCode.EXECUTING,
                    ),
                    intent=interpretation.intent,
                    tool_name=active_definition.tool_name,
                    control_action=interpretation.control_action,
                )
            if interpretation.control_action == ControlAction.REJECT:
                missing = self._missing_slot(active_definition, slots)
                prompt = (
                    active_definition.slot_prompts.get(missing, f"请提供{missing}")
                    if missing
                    else "请修改相关信息后重新确认。"
                )
                return TurnDecision(
                    action=TurnAction.ASK,
                    flow=replace(
                        active_flow,
                        slots=slots,
                        status=FlowStatus.ACTIVE,
                        step=StepCode.COLLECTING_SLOTS,
                    ),
                    intent=interpretation.intent,
                    prompt=prompt,
                    control_action=interpretation.control_action,
                )

        if definition is not None and definition.code != active_flow.flow_code:
            if interpretation.control_action == ControlAction.NEW_TASK:
                suspended = replace(
                    active_flow,
                    slots=slots,
                    status=FlowStatus.SUSPENDED,
                    step=StepCode.COLLECTING_SLOTS,
                )
                return TurnDecision(
                    action=TurnAction.SUSPEND,
                    flow=suspended,
                    intent=interpretation.intent,
                    prompt="已暂存当前任务；多任务切换将在后续版本支持。",
                    control_action=interpretation.control_action,
                )
            if self._missing_slot(active_definition, slots) is not None:
                return self._advance(
                    replace(active_flow, slots=slots), active_definition, interpretation
                )
            return TurnDecision(
                action=TurnAction.CLARIFY,
                flow=replace(active_flow, slots=slots),
                intent=interpretation.intent,
                prompt="你是在回复当前任务，还是想开始新任务？",
                control_action=interpretation.control_action,
            )

        return self._advance(
            replace(active_flow, slots=slots), active_definition, interpretation
        )

    def _advance(
        self,
        flow: FlowSnapshot,
        definition: FlowDefinition,
        interpretation: LLMInterpretation,
    ) -> TurnDecision:
        missing = self._missing_slot(definition, flow.slots)
        if missing is not None:
            return TurnDecision(
                action=TurnAction.ASK,
                flow=replace(
                    flow,
                    status=FlowStatus.ACTIVE,
                    step=StepCode.COLLECTING_SLOTS,
                ),
                intent=interpretation.intent,
                prompt=definition.slot_prompts.get(missing, f"请提供{missing}"),
                control_action=interpretation.control_action,
            )

        if definition.confirmation_required:
            details = "，".join(f"{key}={value}" for key, value in flow.slots.items())
            return TurnDecision(
                action=TurnAction.CONFIRM,
                flow=replace(
                    flow,
                    status=FlowStatus.ACTIVE,
                    step=StepCode.AWAITING_CONFIRMATION,
                ),
                intent=interpretation.intent,
                prompt=f"请确认：{details}。确认提交吗？",
                control_action=interpretation.control_action,
            )

        return TurnDecision(
            action=TurnAction.EXECUTE,
            flow=replace(
                flow,
                status=FlowStatus.ACTIVE,
                step=StepCode.EXECUTING,
            ),
            intent=interpretation.intent,
            tool_name=definition.tool_name,
            control_action=interpretation.control_action,
        )

    @staticmethod
    def _missing_slot(
        definition: FlowDefinition, slots: dict[str, object]
    ) -> str | None:
        for slot_name in definition.required_slots:
            value = slots.get(slot_name)
            if value is None or (isinstance(value, str) and not value.strip()):
                return slot_name
        return None
