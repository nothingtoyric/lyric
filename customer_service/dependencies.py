from __future__ import annotations

from typing import Annotated

from fastapi import Header

from .errors import AppError
from .repositories.chat import ChatRepository, MySqlChatRepository


def get_current_user_id(
    x_user_id: Annotated[str | None, Header(alias="X-User-Id")] = None,
) -> int:
    if x_user_id is None or not x_user_id.strip().isdigit():
        raise AppError(401, "缺少或非法 X-User-Id", "UNAUTHORIZED")
    return int(x_user_id)


def get_chat_repository() -> ChatRepository:
    return MySqlChatRepository()
