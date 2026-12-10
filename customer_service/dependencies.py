from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header

from .config import get_config
from .domain.state_machine import StateMachine
from .errors import AppError
from .llm.mock import MockLLMClient
from .repositories.chat import ChatRepository, MySqlChatRepository
from .repositories.memories import MemoryRepository, MySqlMemoryRepository
from .repositories.models import ModelRepository, MySqlModelRepository
from .repositories.rag import MySqlRagRepository, RagRepository
from .repositories.tools import MySqlToolRepository, ToolRepository
from .repositories.traces import MySqlTraceRepository, TraceRepository
from .services.chat import ChatService
from .services.memory import MemoryService
from .services.rag import RagService
from .tools.registry import ToolRegistry
from .tools.travel_data import TravelDataClient, TravelDataError


def get_travel_data_client() -> TravelDataClient:
    return TravelDataClient(get_config().travel_data_base_url)


async def get_current_user_id(
    travel_data: Annotated[TravelDataClient, Depends(get_travel_data_client)],
    x_user_id: Annotated[str | None, Header(alias="X-User-Id")] = None,
) -> int:
    if x_user_id is None or not x_user_id.strip().isdigit():
        raise AppError(401, "缺少或非法 X-User-Id", "UNAUTHORIZED")

    user_id = int(x_user_id)
    try:
        await travel_data.get_me(user_id)
    except TravelDataError as exc:
        if exc.code == "NOT_FOUND":
            raise AppError(401, "用户不存在或不可用", "UNAUTHORIZED") from exc
        raise AppError(
            503, "身份校验服务暂时不可用", "TRAVEL_DATA_UNAVAILABLE"
        ) from exc
    return user_id


def get_chat_repository() -> ChatRepository:
    return MySqlChatRepository()


def get_model_repository() -> ModelRepository:
    return MySqlModelRepository()


def get_tool_repository() -> ToolRepository:
    return MySqlToolRepository()


def get_rag_repository() -> RagRepository:
    return MySqlRagRepository()


def get_rag_service(
    repository: Annotated[RagRepository, Depends(get_rag_repository)],
) -> RagService:
    return RagService(repository)


def get_trace_repository() -> TraceRepository:
    return MySqlTraceRepository()


def get_memory_repository() -> MemoryRepository:
    return MySqlMemoryRepository()


def get_memory_service(
    repository: Annotated[MemoryRepository, Depends(get_memory_repository)],
) -> MemoryService:
    return MemoryService(repository)


def get_chat_service(
    repository: Annotated[ChatRepository, Depends(get_chat_repository)],
    travel_data: Annotated[TravelDataClient, Depends(get_travel_data_client)],
    models: Annotated[ModelRepository, Depends(get_model_repository)],
    memories: Annotated[MemoryService, Depends(get_memory_service)],
    tool_repository: Annotated[ToolRepository, Depends(get_tool_repository)],
    rag: Annotated[RagService, Depends(get_rag_service)],
    traces: Annotated[TraceRepository, Depends(get_trace_repository)],
) -> ChatService:
    config = get_config()
    if not config.llm_mock:
        raise AppError(
            503,
            "真实 LLM 适配器尚未实现，请设置 LLM_MOCK=true",
            "LLM_UNAVAILABLE",
        )
    return ChatService(
        repository,
        MockLLMClient(),
        ToolRegistry(travel_data, tool_repository, rag=rag),
        StateMachine(),
        models=models,
        memories=memories,
        rag=rag,
        traces=traces,
    )
