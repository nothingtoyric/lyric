from __future__ import annotations

import json
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request
from fastapi.responses import StreamingResponse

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


@router.post("/{sessionId}/messages/stream")
async def stream_message(
    session_id: Annotated[int, Path(alias="sessionId")],
    payload: MessageRequest,
    http_request: Request,
    current_user_id: Annotated[int, Depends(get_current_user_id)],
    service: Annotated[ChatService, Depends(get_chat_service)],
):
    await service.validate_stream_request(current_user_id, session_id, payload)

    async def event_source():
        async for event in service.handle_stream(
            current_user_id,
            session_id,
            payload,
            disconnect=http_request.is_disconnected,
        ):
            data = json.dumps(event["data"], ensure_ascii=False)
            yield f"event: {event['event']}\ndata: {data}\n\n"

    return StreamingResponse(
        event_source(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
