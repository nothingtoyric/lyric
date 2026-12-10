from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header

from .config import get_config
from .domain.state_machine import StateMachine
from .errors import AppError
from .llm.mock import MockLLMClient
from .repositories.chat import ChatRepository, MySqlChatRepository
from .services.chat import ChatService
from .tools.registry import ToolRegistry
from .tools.travel_data import TravelDataClient


def get_current_user_id(
    x_user_id: Annotated[str | None, Header(alias="X-User-Id")] = None,
) -> int:
    if x_user_id is None or not x_user_id.strip().isdigit():
        raise AppError(401, "缺少或非法 X-User-Id", "UNAUTHORIZED")
    return int(x_user_id)


def get_chat_repository() -> ChatRepository:
    return MySqlChatRepository()


def get_travel_data_client() -> TravelDataClient:
    return TravelDataClient(get_config().travel_data_base_url)


def get_chat_service(
    repository: Annotated[ChatRepository, Depends(get_chat_repository)],
    travel_data: Annotated[TravelDataClient, Depends(get_travel_data_client)],
) -> ChatService:
    return ChatService(
        repository,
        MockLLMClient(),
        ToolRegistry(travel_data),
        StateMachine(),
    )
