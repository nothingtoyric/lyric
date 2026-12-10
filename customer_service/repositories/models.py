from __future__ import annotations

import json
from typing import Any, Protocol

from app.database import fetch_all, fetch_one
from customer_service.domain.assistant import ModelInfo


class ModelRepository(Protocol):
    def list_active(self) -> list[ModelInfo]: ...

    def get(self, model_code: str) -> ModelInfo | None: ...

    def get_default(self) -> ModelInfo | None: ...


def _capabilities(value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, (bytes, bytearray)):
        value = value.decode("utf-8")
    if isinstance(value, str):
        value = json.loads(value)
    if not isinstance(value, list):
        return ()
    return tuple(str(item) for item in value)


class MySqlModelRepository:
    @staticmethod
    def _from_row(row: dict[str, Any]) -> ModelInfo:
        return ModelInfo(
            model_code=str(row["model_code"]),
            model_name=str(row["model_name"]),
            provider=str(row["provider"]),
            model_id=str(row["model_id"]),
            capabilities=_capabilities(row["capabilities"]),
            sort_order=int(row["sort_order"]),
            is_default=bool(row["is_default"]),
            status_code=str(row["status_code"]),
        )

    def list_active(self) -> list[ModelInfo]:
        rows = fetch_all(
            """
            SELECT * FROM cs_models
            WHERE status_code = 'active'
            ORDER BY sort_order ASC, id ASC
            """
        )
        return [self._from_row(row) for row in rows]

    def get(self, model_code: str) -> ModelInfo | None:
        row = fetch_one(
            "SELECT * FROM cs_models WHERE model_code = %s",
            (model_code,),
        )
        return self._from_row(row) if row is not None else None

    def get_default(self) -> ModelInfo | None:
        row = fetch_one(
            """
            SELECT * FROM cs_models
            WHERE status_code = 'active'
            ORDER BY is_default DESC, sort_order ASC, id ASC
            LIMIT 1
            """
        )
        return self._from_row(row) if row is not None else None


class StaticModelRepository:
    """Small deterministic registry for service-unit tests."""

    def __init__(self, models: list[ModelInfo] | None = None):
        self.models = list(
            models
            or [
                ModelInfo(
                    model_code="mock-fast",
                    model_name="Mock Fast",
                    provider="Local",
                    model_id="mock-fast",
                    capabilities=("chat", "mock"),
                    sort_order=1,
                    is_default=True,
                    status_code="active",
                )
            ]
        )

    def list_active(self) -> list[ModelInfo]:
        return [model for model in self.models if model.status_code == "active"]

    def get(self, model_code: str) -> ModelInfo | None:
        for model in self.models:
            if model.model_code == model_code:
                return model
        return None

    def get_default(self) -> ModelInfo | None:
        active = self.list_active()
        for model in active:
            if model.is_default:
                return model
        return active[0] if active else None
