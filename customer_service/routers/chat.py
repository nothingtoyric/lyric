from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path

from ..dependencies import get_chat_service, get_current_user_id
from ..schemas import ChatResponse, MessageRequest
from ..services.chat import ChatService

router = APIRouter(prefix="/api/v1/chat/sessions", tags=["chat"])


@router.post("/{sessionId}/messages", response_model=ChatResponse)
async def send_message(
    session_id: Annotated[int, Path(alias="sessionId")],
    request: MessageRequest,
    current_user_id: Annotated[int, Depends(get_current_user_id)],
    service: Annotated[ChatService, Depends(get_chat_service)],
):
    return await service.handle(current_user_id, session_id, request)
