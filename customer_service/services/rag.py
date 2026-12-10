from __future__ import annotations

from customer_service.domain.assistant import RagHit
from customer_service.repositories.rag import RagDocument, RagRepository


def _normalize(text: str) -> str:
    return "".join(char for char in text.lower() if char.isalnum())


def _bigrams(text: str) -> set[str]:
    if len(text) < 2:
        return {text} if text else set()
    return {text[index : index + 2] for index in range(len(text) - 1)}


class RagService:
    def __init__(self, repository: RagRepository):
        self.repository = repository

    def search(self, query: str, top_k: int = 3) -> list[RagHit]:
        normalized_query = _normalize(query)
        if not normalized_query:
            return []
        query_grams = _bigrams(normalized_query)

        hits: list[RagHit] = []
        for document in self.repository.list_active():
            score = self._score(normalized_query, query_grams, document)
            if score <= 0.05:
                continue
            hits.append(
                RagHit(
                    source_type=document.source_type,
                    source_id=document.source_id,
                    title=document.title,
                    category=document.category,
                    content=document.content,
                    score=round(score, 4),
                )
            )

        hits.sort(key=lambda hit: (-hit.score, hit.source_type, hit.source_id))
        return hits[: max(1, min(top_k, 10))]

    @staticmethod
    def _score(
        normalized_query: str,
        query_grams: set[str],
        document: RagDocument,
    ) -> float:
        document_text = _normalize(
            document.title
            + document.category
            + document.content
            + "".join(document.keywords)
        )
        document_grams = _bigrams(document_text)
        overlap = len(query_grams & document_grams) / max(len(query_grams), 1)

        keyword_bonus = 0.5 if any(
            keyword and keyword in normalized_query for keyword in document.keywords
        ) else 0.0
        title_bonus = (
            0.2
            if document.title and _normalize(document.title) in normalized_query
            else 0.0
        )
        return overlap + keyword_bonus + title_bonus
