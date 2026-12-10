from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from customer_service.domain.assistant import MemoryRecord, RagHit
from customer_service.domain.enums import ControlAction, FlowCode, Intent
from customer_service.domain.models import FlowSnapshot


@dataclass(frozen=True)
class LLMInterpretation:
    intent: Intent
    confidence: float
    control_action: ControlAction = ControlAction.NONE
    slots: dict[str, Any] = field(default_factory=dict)
    clarification: str | None = None


@dataclass(frozen=True)
class LLMContext:
    message: str
    active_flow: FlowSnapshot | None = None
    recent_messages: tuple[dict[str, Any], ...] = ()
    user_id: int | None = None
    model_code: str | None = None
    memories: tuple[MemoryRecord, ...] = ()
    summary: str | None = None


@dataclass(frozen=True)
class ReplyContext:
    user_message: str
    intent: Intent
    flow_code: FlowCode | None
    slots: dict[str, Any]
    tool_result: dict[str, Any] | None = None
    clarification: str | None = None
    model_code: str | None = None
    memories: tuple[MemoryRecord, ...] = ()
    rag_hits: tuple[RagHit, ...] = ()


class LLMClient(Protocol):
    async def interpret(self, context: LLMContext) -> LLMInterpretation: ...
    async def generate_reply(self, context: ReplyContext) -> str: ...
