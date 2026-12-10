from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from ..dependencies import get_current_user_id, get_rag_service
from ..domain.assistant import RagHit
from ..schemas import RagSearchResponse, RagSourceResponse
from ..services.rag import RagService

router = APIRouter(prefix="/api/v1/chat/rag", tags=["chat-rag"])


def _rag_response(hit: RagHit) -> RagSourceResponse:
    return RagSourceResponse(
        sourceType=hit.source_type,
        sourceId=hit.source_id,
        title=hit.title,
        category=hit.category,
        content=hit.content,
        score=hit.score,
    )


@router.get("/search", response_model=RagSearchResponse)
def search_rag(
    q: Annotated[str, Query(min_length=1, max_length=200)],
    current_user_id: Annotated[int, Depends(get_current_user_id)],
    service: Annotated[RagService, Depends(get_rag_service)],
    top_k: Annotated[int, Query(alias="topK", ge=1, le=10)] = 3,
):
    hits = service.search(q, top_k)
    return RagSearchResponse(
        query=q,
        hits=[_rag_response(hit) for hit in hits],
    )
