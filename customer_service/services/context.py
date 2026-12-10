from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from customer_service.repositories.chat import ChatRepository


@dataclass(frozen=True)
class ShortTermContext:
    recent_messages: tuple[dict[str, Any], ...]
    summary: str | None = None


def build_short_term(
    repository: ChatRepository,
    session_id: int,
    limit: int = 20,
) -> ShortTermContext:
    messages, _ = repository.list_messages(session_id, 1, 100)
    ordered = list(reversed(messages))
    if limit <= 0:
        recent = []
        older = ordered
    else:
        recent = ordered[-limit:]
        older = ordered[:-limit]

    summary = None
    if older:
        parts = [
            f"{message.role}: {message.content}"
            for message in older
            if message.content
        ]
        if parts:
            summary = "；".join(parts)[-1000:]

    recent_payload = tuple(
        {
            "role": message.role,
            "content": message.content,
            "intent": message.intent_code,
            "flowCode": message.flow_code,
        }
        for message in recent
    )
    return ShortTermContext(recent_messages=recent_payload, summary=summary)
