from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Response

from app.utils import format_datetime

from ..dependencies import get_current_user_id, get_memory_service
from ..domain.assistant import MemoryRecord
from ..errors import AppError
from ..schemas import MemoryCreateRequest, MemoryListResponse, MemoryResponse
from ..services.memory import MemoryService

router = APIRouter(prefix="/api/v1/chat/memories", tags=["chat-memories"])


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


@router.get("", response_model=MemoryListResponse)
def list_memories(
    current_user_id: Annotated[int, Depends(get_current_user_id)],
    service: Annotated[MemoryService, Depends(get_memory_service)],
):
    records = service.list_for_user(current_user_id)
    return MemoryListResponse(
        list=[_memory_response(record) for record in records],
        total=len(records),
    )


@router.post("", response_model=MemoryResponse)
def create_memory(
    request: MemoryCreateRequest,
    current_user_id: Annotated[int, Depends(get_current_user_id)],
    service: Annotated[MemoryService, Depends(get_memory_service)],
):
    record = service.upsert(
        current_user_id,
        request.memoryType,
        request.memoryKey,
        request.memoryValue,
        source_session_id=request.sourceSessionId,
        confidence=request.confidence,
    )
    return _memory_response(record)


@router.delete("/{memoryId}", status_code=204)
def delete_memory(
    memory_id: Annotated[int, Path(alias="memoryId")],
    current_user_id: Annotated[int, Depends(get_current_user_id)],
    service: Annotated[MemoryService, Depends(get_memory_service)],
):
    if not service.delete(memory_id, current_user_id):
        raise AppError(404, "记忆不存在", "NOT_FOUND")
    return Response(status_code=204)
