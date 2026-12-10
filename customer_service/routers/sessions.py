from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.utils import format_datetime

from ..dependencies import (
    get_chat_repository,
    get_current_user_id,
    get_model_repository,
)
from ..domain.models import FlowSnapshot
from ..errors import AppError
from ..repositories.chat import ChatRepository, MessageRecord, SessionRecord
from ..repositories.models import ModelRepository
from ..schemas import (
    FlowStateResponse,
    MessageListResponse,
    MessageResponse,
    SessionCreateRequest,
    SessionListResponse,
    SessionResponse,
    SessionStateResponse,
)

router = APIRouter(prefix="/api/v1/chat/sessions", tags=["chat-sessions"])


def _session_response(record: SessionRecord) -> SessionResponse:
    return SessionResponse(
        sessionId=record.id,
        sessionNo=record.session_no,
        userId=record.user_id,
        modelCode=record.model_code,
        statusCode=record.status_code,
        createdAt=format_datetime(record.created_at) or "",
        updatedAt=format_datetime(record.updated_at) or "",
        lastActivityAt=format_datetime(record.last_activity_at) or "",
    )


def _message_response(record: MessageRecord) -> MessageResponse:
    return MessageResponse(
        messageId=record.id,
        sessionId=record.session_id,
        flowStateId=record.flow_state_id,
        role=record.role,
        messageType=record.message_type,
        content=record.content,
        payload=record.payload,
        intent=record.intent_code,
        confidence=record.confidence,
        flowCode=record.flow_code,
        createdAt=format_datetime(record.created_at) or "",
    )


def _flow_response(flow: FlowSnapshot) -> FlowStateResponse:
    return FlowStateResponse(
        flowStateId=flow.flow_state_id or 0,
        flowCode=flow.flow_code.value,
        statusCode=flow.status.value,
        stepCode=flow.step.value,
        slots=flow.slots,
        stackOrder=flow.stack_order,
    )


def _ensure_session(
    repository: ChatRepository, session_id: int, user_id: int
) -> SessionRecord:
    session = repository.get_session_for_user(session_id, user_id)
    if session is None:
        raise AppError(404, "会话不存在", "NOT_FOUND")
    return session


@router.post("", response_model=SessionResponse)
def create_session(
    current_user_id: Annotated[int, Depends(get_current_user_id)],
    repository: Annotated[ChatRepository, Depends(get_chat_repository)],
    models: Annotated[ModelRepository, Depends(get_model_repository)],
    request: SessionCreateRequest | None = None,
):
    requested_code = request.modelCode if request is not None else None
    if requested_code is not None:
        model = models.get(requested_code)
        if model is None or model.status_code != "active":
            raise AppError(400, "模型未配置或已停用", "VALIDATION_ERROR")
    else:
        model = models.get_default()
        if model is None:
            raise AppError(503, "系统未配置可用模型", "MODEL_UNAVAILABLE")

    return _session_response(
        repository.create_session(
            current_user_id,
            model_code=model.model_code,
        )
    )


@router.get("", response_model=SessionListResponse)
def list_sessions(
    current_user_id: Annotated[int, Depends(get_current_user_id)],
    repository: Annotated[ChatRepository, Depends(get_chat_repository)],
    page_no: Annotated[int, Query(alias="pageNo")] = 1,
    page_size: Annotated[int, Query(alias="pageSize")] = 20,
):
    sessions, total = repository.list_sessions(current_user_id, page_no, page_size)
    return SessionListResponse(
        list=[_session_response(session) for session in sessions],
        pageNo=page_no,
        pageSize=page_size,
        total=total,
    )


@router.get("/{sessionId}", response_model=SessionResponse)
def get_session(
    session_id: Annotated[int, Path(alias="sessionId")],
    current_user_id: Annotated[int, Depends(get_current_user_id)],
    repository: Annotated[ChatRepository, Depends(get_chat_repository)],
):
    return _session_response(
        _ensure_session(repository, session_id, current_user_id)
    )


@router.get("/{sessionId}/messages", response_model=MessageListResponse)
def list_messages(
    session_id: Annotated[int, Path(alias="sessionId")],
    current_user_id: Annotated[int, Depends(get_current_user_id)],
    repository: Annotated[ChatRepository, Depends(get_chat_repository)],
    page_no: Annotated[int, Query(alias="pageNo")] = 1,
    page_size: Annotated[int, Query(alias="pageSize")] = 20,
):
    _ensure_session(repository, session_id, current_user_id)
    messages, total = repository.list_messages(session_id, page_no, page_size)
    return MessageListResponse(
        list=[_message_response(message) for message in messages],
        pageNo=page_no,
        pageSize=page_size,
        total=total,
    )


@router.get("/{sessionId}/state", response_model=SessionStateResponse)
def get_session_state(
    session_id: Annotated[int, Path(alias="sessionId")],
    current_user_id: Annotated[int, Depends(get_current_user_id)],
    repository: Annotated[ChatRepository, Depends(get_chat_repository)],
):
    session = _ensure_session(repository, session_id, current_user_id)
    active_flow = repository.get_active_flow(session_id)
    suspended = repository.list_suspended_flows(session_id)
    return SessionStateResponse(
        activeFlow=_flow_response(active_flow) if active_flow else None,
        suspendedFlows=[_flow_response(flow) for flow in suspended],
        lastActivityAt=format_datetime(session.last_activity_at),
    )
