from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from ..dependencies import get_current_user_id, get_tool_repository
from ..repositories.tools import ToolRepository
from ..schemas import ToolListResponse, ToolResponse

router = APIRouter(prefix="/api/v1/chat/tools", tags=["chat-tools"])


@router.get("", response_model=ToolListResponse)
def list_tools(
    current_user_id: Annotated[int, Depends(get_current_user_id)],
    repository: Annotated[ToolRepository, Depends(get_tool_repository)],
):
    tools = repository.list_active()
    return ToolListResponse(
        list=[
            ToolResponse(
                toolCode=tool.tool_code,
                toolName=tool.tool_name,
                description=tool.description,
                inputSchema=tool.input_schema,
                handlerType=tool.handler_type,
                timeoutMs=tool.timeout_ms,
            )
            for tool in tools
        ]
    )
