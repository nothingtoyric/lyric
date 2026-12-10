from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class ModelInfo:
    model_code: str
    model_name: str
    provider: str
    model_id: str
    capabilities: tuple[str, ...]
    sort_order: int
    is_default: bool
    status_code: str


@dataclass(frozen=True)
class MemoryRecord:
    id: int
    user_id: int
    memory_type: str
    memory_key: str
    memory_value: str
    source_session_id: int | None
    confidence: float
    status_code: str
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class MemoryCandidate:
    memory_type: str
    memory_key: str
    memory_value: str
    confidence: float = 1.0


@dataclass(frozen=True)
class ToolDefinition:
    tool_code: str
    tool_name: str
    description: str
    input_schema: dict[str, Any]
    handler_type: str
    endpoint: str | None
    timeout_ms: int
    status_code: str


@dataclass(frozen=True)
class RagHit:
    source_type: str
    source_id: int
    title: str
    category: str
    content: str
    score: float
