from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import replace
from typing import Any

from app.utils import format_datetime
from customer_service.domain.assistant import MemoryRecord, RagHit
from customer_service.domain.enums import (
    FlowCode,
    FlowStatus,
    Intent,
    StepCode,
    TurnAction,
)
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
from customer_service.repositories.traces import TraceRepository
from customer_service.schemas import (
    ChatFlowResponse,
    ChatResponse,
    FlowStateResponse,
    MemoryResponse,
    MessageRequest,
    RagSourceResponse,
    SessionStateResponse,
    ToolResultResponse,
)
from customer_service.services.context import build_short_term
from customer_service.services.memory import MemoryService
from customer_service.services.rag import RagService
from customer_service.tools.registry import ToolRegistry
from customer_service.tools.travel_data import TravelDataError

from .locks import SESSION_LOCKS

logger = logging.getLogger(__name__)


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


def _memory_response(record: MemoryRecord) -> MemoryResponse:
    return MemoryResponse(
        memoryId=record.id,
        memoryType=record.memory_type,
        memoryKey=record.memory_key,
        memoryValue=record.memory_value,
        sourceSessionId=record.source_session_id,
        confidence=record.confidence,
        statusCode=record.status_code,
        createdAt=format_datetime(record.created_at) or "",
        updatedAt=format_datetime(record.updated_at) or "",
    )


def _rag_response(hit: RagHit) -> RagSourceResponse:
    return RagSourceResponse(
        sourceType=hit.source_type,
        sourceId=hit.source_id,
        title=hit.title,
        category=hit.category,
        content=hit.content,
        score=hit.score,
    )


class ChatService:
    def __init__(
        self,
        repository: ChatRepository,
        llm: LLMClient,
        tools: ToolRegistry,
        state_machine: StateMachine | None = None,
        models: ModelRepository | None = None,
        memories: MemoryService | None = None,
        rag: RagService | None = None,
        traces: TraceRepository | None = None,
    ):
        self.repository = repository
        self.llm = llm
        self.tools = tools
        self.state_machine = state_machine or StateMachine()
        self.models = models
        self.memories = memories
        self.rag = rag
        self.traces = traces

    async def handle(
        self, user_id: int, session_id: int, request: MessageRequest
    ) -> ChatResponse:
        async with SESSION_LOCKS.lock_for(session_id):
            return await self._handle(user_id, session_id, request)

    async def validate_stream_request(
        self, user_id: int, session_id: int, request: MessageRequest
    ) -> None:
        """Validate errors that must be returned before SSE headers are sent."""
        self._extract_text(request)
        session = self.repository.get_session_for_user(session_id, user_id)
        if session is None:
            raise AppError(404, "会话不存在", "NOT_FOUND")
        self._ensure_model_active(session)

    async def handle_stream(
        self,
        user_id: int,
        session_id: int,
        request: MessageRequest,
        disconnect: Callable[[], Awaitable[bool]] | None = None,
    ) -> AsyncIterator[dict[str, Any]]:
        async with SESSION_LOCKS.lock_for(session_id):
            try:
                response = await self._handle(user_id, session_id, request)
            except AppError as exc:
                yield {
                    "event": "error",
                    "data": {
                        "errorCode": exc.error_code,
                        "detail": exc.detail,
                    },
                }
                return

            yield {
                "event": "session",
                "data": {
                    "sessionId": response.sessionId,
                    "modelCode": response.modelCode,
                },
            }
            yield {
                "event": "intent",
                "data": {
                    "intent": response.intent,
                    "confidence": response.confidence,
                },
            }
            if response.flow is not None:
                yield {"event": "flow", "data": response.flow.model_dump()}

            for tool in response.toolResults:
                yield {
                    "event": "tool_call",
                    "data": {
                        "tool": tool.tool,
                        "arguments": tool.arguments or {},
                    },
                }
                yield {
                    "event": "tool_result",
                    "data": {
                        "tool": tool.tool,
                        "status": tool.status,
                        "result": tool.result,
                    },
                }

            if any(tool.status == "failure" for tool in response.toolResults):
                yield {
                    "event": "error",
                    "data": {
                        "errorCode": "TOOL_ERROR",
                        "detail": response.reply,
                    },
                }
                return

            for chunk in self._chunks(response.reply):
                if disconnect is not None and await disconnect():
                    return
                yield {"event": "delta", "data": {"text": chunk}}
                await asyncio.sleep(0)

            yield {
                "event": "done",
                "data": {
                    "messageId": response.messageId,
                    "reply": response.reply,
                    "sessionState": response.sessionState.model_dump(),
                },
            }

    @staticmethod
    def _chunks(text: str, size: int = 8) -> list[str]:
        if not text:
            return []
        return [text[index : index + size] for index in range(0, len(text), size)]

    async def _handle(
        self, user_id: int, session_id: int, request: MessageRequest
    ) -> ChatResponse:
        started_at = time.perf_counter()
        text = self._extract_text(request)

        session = self.repository.get_session_for_user(session_id, user_id)
        if session is None:
            raise AppError(404, "会话不存在", "NOT_FOUND")
        self._ensure_model_active(session)

        active_flow = self.repository.get_active_flow(session_id)
        short_term = build_short_term(self.repository, session_id)
        memories_for_turn = (
            self.memories.relevant(user_id, text) if self.memories is not None else []
        )

        explicit = (
            self.memories.extract_explicit(text) if self.memories is not None else None
        )
        if explicit is not None and self.memories is not None:
            if self.memories.is_sensitive(
                explicit.memory_key
            ) or self.memories.is_sensitive(explicit.memory_value):
                interpretation = LLMInterpretation(
                    intent=Intent.LONG_MEMORY_WRITE,
                    confidence=explicit.confidence,
                )
                return self._finish_turn(
                    session=session,
                    session_id=session_id,
                    request=request,
                    text=text,
                    interpretation=interpretation,
                    reply="抱歉，我不会记录密码、完整证件号等敏感信息。",
                    flow=active_flow,
                    create_flow=False,
                    tool_results=[],
                    memories_used=[],
                    started_at=started_at,
                )
            record = self.memories.upsert(
                user_id,
                explicit.memory_type,
                explicit.memory_key,
                explicit.memory_value,
                source_session_id=session_id,
                confidence=explicit.confidence,
            )
            interpretation = LLMInterpretation(
                intent=Intent.LONG_MEMORY_WRITE,
                confidence=explicit.confidence,
            )
            reply = (
                f"好的，我记住了：{explicit.memory_value}。"
                "后续对话会自动参考这条长期记忆。"
            )
            return self._finish_turn(
                session=session,
                session_id=session_id,
                request=request,
                text=text,
                interpretation=interpretation,
                reply=reply,
                flow=active_flow,
                create_flow=False,
                tool_results=[],
                memories_used=[record],
                started_at=started_at,
            )

        context = LLMContext(
            message=text,
            active_flow=active_flow,
            recent_messages=short_term.recent_messages,
            user_id=user_id,
            model_code=session.model_code,
            memories=tuple(memories_for_turn),
            summary=short_term.summary,
        )
        if request.messageType == "business_object":
            interpretation = LLMInterpretation(
                intent=Intent.ORDER_STATUS_QUERY,
                confidence=1.0,
                slots={"orderNo": text},
            )
        else:
            interpretation = await self.llm.interpret(context)

        if active_flow is None and interpretation.intent == Intent.PRODUCT_INQUIRY:
            reply = await self.llm.generate_reply(
                ReplyContext(
                    user_message=text,
                    intent=interpretation.intent,
                    flow_code=None,
                    slots={},
                    model_code=session.model_code,
                    memories=tuple(memories_for_turn),
                )
            )
            return self._finish_turn(
                session=session,
                session_id=session_id,
                request=request,
                text=text,
                interpretation=interpretation,
                reply=reply,
                flow=None,
                create_flow=False,
                tool_results=[],
                memories_used=memories_for_turn,
                started_at=started_at,
            )

        if active_flow is None and interpretation.intent in {
            Intent.FAQ_QUERY,
            Intent.KNOWLEDGE_QUERY,
        }:
            rag_hits = self.rag.search(text) if self.rag is not None else []
            reply = await self.llm.generate_reply(
                ReplyContext(
                    user_message=text,
                    intent=interpretation.intent,
                    flow_code=None,
                    slots={},
                    model_code=session.model_code,
                    memories=tuple(memories_for_turn),
                    rag_hits=tuple(rag_hits),
                )
            )
            return self._finish_turn(
                session=session,
                session_id=session_id,
                request=request,
                text=text,
                interpretation=interpretation,
                reply=reply,
                flow=None,
                create_flow=False,
                tool_results=[],
                memories_used=memories_for_turn,
                rag_results=rag_hits,
                started_at=started_at,
            )

        decision = self.state_machine.decide(active_flow, interpretation)

        flow = decision.flow
        create_flow = flow is not None and (
            active_flow is None or flow.flow_state_id is None
        )
        tool_results: list[ToolResultResponse] = []

        if decision.action == TurnAction.EXECUTE:
            if flow is None:
                raise AppError(400, "缺少可执行的流程", "INVALID_STATE")
            tool_arguments = dict(flow.slots)
            try:
                result = await self.tools.execute(
                    decision.tool_name or "", user_id=user_id, slots=flow.slots
                )
            except TravelDataError as exc:
                reply, flow = self._tool_error_reply(exc, flow)
                tool_results = [
                    ToolResultResponse(
                        tool=decision.tool_name or "",
                        status="failure",
                        arguments=tool_arguments,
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
                        memories=tuple(memories_for_turn),
                    )
                )
                flow = replace(
                    flow,
                    status=FlowStatus.COMPLETED,
                    step=StepCode.COMPLETED,
                )
                tool_results = [
                    ToolResultResponse(
                        tool=decision.tool_name or "",
                        status="success",
                        arguments=tool_arguments,
                        result=result,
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
        elif decision.action in {
            TurnAction.CHITCHAT,
            TurnAction.RESUME,
            TurnAction.SUSPEND,
        }:
            reply = await self.llm.generate_reply(
                ReplyContext(
                    user_message=text,
                    intent=interpretation.intent,
                    flow_code=flow.flow_code if flow else None,
                    slots=flow.slots if flow else {},
                    clarification=decision.prompt or interpretation.clarification,
                    model_code=session.model_code,
                    memories=tuple(memories_for_turn),
                )
            )
            if (
                decision.action in {TurnAction.RESUME, TurnAction.SUSPEND}
                and decision.prompt
            ):
                reply = decision.prompt
        else:
            reply = decision.prompt or "请补充必要信息。"

        return self._finish_turn(
            session=session,
            session_id=session_id,
            request=request,
            text=text,
            interpretation=interpretation,
            reply=reply,
            flow=flow,
            create_flow=create_flow,
            tool_results=tool_results,
            memories_used=memories_for_turn,
            started_at=started_at,
        )

    def _finish_turn(
        self,
        *,
        session: SessionRecord,
        session_id: int,
        request: MessageRequest,
        text: str,
        interpretation: LLMInterpretation,
        reply: str,
        flow: FlowSnapshot | None,
        create_flow: bool,
        tool_results: list[ToolResultResponse],
        memories_used: list[MemoryRecord],
        rag_results: list[RagHit] | None = None,
        started_at: float | None = None,
    ) -> ChatResponse:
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

        if self.traces is not None:
            tool_name = tool_results[0].tool if tool_results else None
            status_code = (
                "failure"
                if any(tool.status == "failure" for tool in tool_results)
                else "success"
            )
            try:
                self.traces.record(
                    session_id=session_id,
                    model_code=session.model_code,
                    intent=interpretation.intent.value,
                    flow_code=flow.flow_code.value if flow is not None else None,
                    action="tool" if tool_results else "reply",
                    tool_name=tool_name,
                    status_code=status_code,
                    memory_refs=[record.id for record in memories_used],
                    rag_refs=[
                        {
                            "sourceType": hit.source_type,
                            "sourceId": hit.source_id,
                            "title": hit.title,
                            "score": hit.score,
                        }
                        for hit in (rag_results or [])
                    ],
                    latency_ms=(
                        int((time.perf_counter() - started_at) * 1000)
                        if started_at is not None
                        else 0
                    ),
                )
            except Exception:
                # Trace persistence must not turn an already-saved turn into a 500.
                logger.exception("failed to persist chat trace")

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
            memoriesUsed=[_memory_response(record) for record in memories_used],
            ragResults=[
                _rag_response(hit) for hit in (rag_results or [])
            ],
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
        if flow.flow_code == FlowCode.WEATHER:
            if exc.code == "NOT_FOUND":
                return (
                    "未找到该城市的天气信息，请核对城市后重试。",
                    replace(
                        flow,
                        slots={},
                        status=FlowStatus.ACTIVE,
                        step=StepCode.COLLECTING_SLOTS,
                    ),
                )
            return (
                "查询天气时出现问题，请稍后重试。",
                replace(
                    flow,
                    status=FlowStatus.ACTIVE,
                    step=StepCode.INTERRUPTED,
                ),
            )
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
