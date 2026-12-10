from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from ..dependencies import get_current_user_id, get_model_repository
from ..repositories.models import ModelRepository
from ..schemas import ModelListResponse, ModelResponse

router = APIRouter(prefix="/api/v1/chat/models", tags=["chat-models"])


@router.get("", response_model=ModelListResponse)
def list_models(
    current_user_id: Annotated[int, Depends(get_current_user_id)],
    repository: Annotated[ModelRepository, Depends(get_model_repository)],
):
    models = repository.list_active()
    default = next((model for model in models if model.is_default), None)
    if default is None and models:
        default = models[0]
    return ModelListResponse(
        list=[
            ModelResponse(
                modelCode=model.model_code,
                modelName=model.model_name,
                provider=model.provider,
                capabilities=list(model.capabilities),
                isDefault=model.is_default,
            )
            for model in models
        ],
        defaultModelCode=default.model_code if default is not None else None,
    )
