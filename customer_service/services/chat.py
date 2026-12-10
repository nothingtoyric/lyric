from __future__ import annotations

from dataclasses import replace

from customer_service.domain.enums import FlowStatus, Intent, StepCode, TurnAction
from customer_service.domain.models import FlowSnapshot
from customer_service.domain.state_machine import StateMachine
from customer_service.errors import AppError
from customer_service.llm.base import (
    LLMClient,
    LLMContext,
    LLMInterpretation,
    ReplyContext,
)
from customer_service.repositories.chat import ChatRepository, NewMessage, SessionRecord
from customer_service.repositories.models import ModelRepository
from customer_service.schemas import (
    ChatFlowResponse,
    ChatResponse,
    FlowStateResponse,
    MessageRequest,
    SessionStateResponse,
    ToolResultResponse,
)
from customer_service.tools.registry import ToolRegistry
from customer_service.tools.travel_data import TravelDataError

from .locks import SESSION_LOCKS


def _flow_state_response(flow: FlowSnapshot | None) -> FlowStateResponse | None:
    if flow is None:
        return None
    return FlowStateResponse(
        flowStateId=flow.flow_state_id or 0,
        flowCode=flow.flow_code.value,
        statusCode=flow.status.value,
        stepCode=flow.step.value,
        slots=flow.slots,
        stackOrder=flow.stack_order,
    )


class ChatService:
    def __init__(
        self,
        repository: ChatRepository,
        llm: LLMClient,
        tools: ToolRegistry,
        state_machine: StateMachine | None = None,
        models: ModelRepository | None = None,
    ):
        self.repository = repository
        self.llm = llm
        self.tools = tools
        self.state_machine = state_machine or StateMachine()
        self.models = models

    async def handle(
        self, user_id: int, session_id: int, request: MessageRequest
    ) -> ChatResponse:
        async with SESSION_LOCKS.lock_for(session_id):
            return await self._handle(user_id, session_id, request)

    async def _handle(
        self, user_id: int, session_id: int, request: MessageRequest
    ) -> ChatResponse:
        text = self._extract_text(request)

        session = self.repository.get_session_for_user(session_id, user_id)
        if session is None:
            raise AppError(404, "会话不存在", "NOT_FOUND")
        self._ensure_model_active(session)

        active_flow = self.repository.get_active_flow(session_id)
        recent_messages, _ = self.repository.list_messages(session_id, 1, 20)
        context = LLMContext(
            message=text,
            active_flow=active_flow,
            recent_messages=tuple(
                {"role": message.role, "content": message.content}
                for message in recent_messages
            ),
            user_id=user_id,
            model_code=session.model_code,
        )
        if request.messageType == "business_object":
            interpretation = LLMInterpretation(
                intent=Intent.ORDER_STATUS_QUERY,
                confidence=1.0,
                slots={"orderNo": text},
            )
        else:
            interpretation = await self.llm.interpret(context)
        decision = self.state_machine.decide(active_flow, interpretation)

        flow = decision.flow
        create_flow = flow is not None and (
            active_flow is None or flow.flow_state_id is None
        )
        tool_results: list[ToolResultResponse] = []

        if decision.action == TurnAction.EXECUTE:
            if flow is None:
                raise AppError(400, "缺少可执行的流程", "INVALID_STATE")
            try:
                result = await self.tools.execute(
                    decision.tool_name or "", user_id=user_id, slots=flow.slots
                )
            except TravelDataError as exc:
                reply, flow = self._tool_error_reply(exc, flow)
                tool_results = [
                    ToolResultResponse(
                        tool=decision.tool_name or "", status="failure"
                    )
                ]
            else:
                reply = await self.llm.generate_reply(
                    ReplyContext(
                        user_message=text,
                        intent=interpretation.intent,
                        flow_code=flow.flow_code,
                        slots=flow.slots,
                        tool_result=result,
                        model_code=session.model_code,
                    )
                )
                flow = replace(
                    flow,
                    status=FlowStatus.COMPLETED,
                    step=StepCode.COMPLETED,
                )
                tool_results = [
                    ToolResultResponse(
                        tool=decision.tool_name or "", status="success"
                    )
                ]
        elif decision.action in {
            TurnAction.ASK,
            TurnAction.CONFIRM,
            TurnAction.CLARIFY,
        }:
            reply = (
                decision.prompt
                or interpretation.clarification
                or "请补充必要信息。"
            )
        elif decision.action == TurnAction.CANCEL:
            reply = decision.prompt or "已取消当前任务。"
        elif decision.action in {TurnAction.CHITCHAT, TurnAction.RESUME, TurnAction.SUSPEND}:
            reply = await self.llm.generate_reply(
                ReplyContext(
                    user_message=text,
                    intent=interpretation.intent,
                    flow_code=flow.flow_code if flow else None,
                    slots=flow.slots if flow else {},
                    clarification=decision.prompt or interpretation.clarification,
                    model_code=session.model_code,
                )
            )
            if decision.action in {TurnAction.RESUME, TurnAction.SUSPEND} and decision.prompt:
                reply = decision.prompt
        else:
            reply = decision.prompt or "请补充必要信息。"

        user_message = NewMessage(
            role="user",
            message_type=request.messageType,
            content=text,
            payload=request.payload,
            intent_code=interpretation.intent.value,
            confidence=interpretation.confidence,
            flow_code=flow.flow_code.value if flow else None,
        )
        assistant_message = NewMessage(
            role="assistant",
            message_type="text",
            content=reply,
            intent_code=interpretation.intent.value,
            confidence=interpretation.confidence,
            flow_code=flow.flow_code.value if flow else None,
        )
        saved = self.repository.save_turn(
            session_id=session_id,
            user_message=user_message,
            assistant_message=assistant_message,
            flow=flow,
            create_flow=create_flow,
        )

        active_after = self.repository.get_active_flow(session_id)
        suspended_after = self.repository.list_suspended_flows(session_id)
        suspended_responses: list[FlowStateResponse] = []
        for item in suspended_after:
            response_item = _flow_state_response(item)
            if response_item is not None:
                suspended_responses.append(response_item)

        return ChatResponse(
            messageId=saved.assistant_message_id,
            sessionId=session_id,
            modelCode=session.model_code,
            reply=reply,
            intent=interpretation.intent.value,
            confidence=interpretation.confidence,
            flow=(
                ChatFlowResponse(
                    flowStateId=saved.flow_state_id,
                    flowCode=flow.flow_code.value,
                    status=flow.status.value,
                    slots=flow.slots,
                )
                if flow is not None
                else None
            ),
            toolResults=tool_results,
            sessionState=SessionStateResponse(
                activeFlow=_flow_state_response(active_after),
                suspendedFlows=suspended_responses,
            ),
        )

    def _ensure_model_active(self, session: SessionRecord) -> None:
        if self.models is None or session.model_code is None:
            return
        model = self.models.get(session.model_code)
        if model is None or model.status_code != "active":
            raise AppError(
                409,
                "当前会话模型已停用，请新建会话",
                "MODEL_INACTIVE",
            )

    @staticmethod
    def _extract_text(request: MessageRequest) -> str:
        if request.messageType == "text":
            text = (request.content or "").strip()
            if not text:
                raise AppError(400, "消息内容不能为空", "VALIDATION_ERROR")
        elif request.messageType == "business_object":
            if request.objectType != "order":
                raise AppError(
                    400, "当前阶段仅支持 order 业务对象", "VALIDATION_ERROR"
                )
            order_no = (request.payload or {}).get("orderNo")
            if order_no is None or not str(order_no).strip():
                raise AppError(
                    400, "订单业务对象缺少 orderNo", "VALIDATION_ERROR"
                )
            text = str(order_no).strip()
        else:
            raise AppError(400, "messageType 不合法", "VALIDATION_ERROR")

        if len(text) > 2000:
            raise AppError(400, "消息内容过长", "VALIDATION_ERROR")
        return text

    @staticmethod
    def _tool_error_reply(
        exc: TravelDataError, flow: FlowSnapshot
    ) -> tuple[str, FlowSnapshot]:
        if exc.code == "NOT_FOUND":
            slots = dict(flow.slots)
            slots["orderNo"] = None
            return (
                "未找到该订单，请核对订单号后重试。",
                replace(
                    flow,
                    slots=slots,
                    status=FlowStatus.ACTIVE,
                    step=StepCode.COLLECTING_SLOTS,
                ),
            )
        if exc.code == "TRAVEL_DATA_UNAVAILABLE":
            return (
                "查询服务暂时不可用，请稍后重试。",
                replace(
                    flow,
                    status=FlowStatus.ACTIVE,
                    step=StepCode.INTERRUPTED,
                ),
            )
        return (
            "查询订单时出现问题，请稍后重试。",
            replace(
                flow,
                status=FlowStatus.ACTIVE,
                step=StepCode.INTERRUPTED,
            ),
        )
