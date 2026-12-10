from __future__ import annotations

from dataclasses import dataclass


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
