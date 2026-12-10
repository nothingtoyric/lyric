from __future__ import annotations

from customer_service.domain.assistant import RagHit
from customer_service.repositories.rag import RagDocument, RagRepository

QUERY_NOISE = (
    "可以",
    "能否",
    "怎么",
    "怎样",
    "什么",
    "如何",
    "请问",
    "帮我",
    "一下",
    "我要",
    "想",
    "吗",
    "呢",
    "的",
    "是",
    "查",
    "问",
    "我",
)


def _normalize(text: str) -> str:
    return "".join(char for char in text.lower() if char.isalnum())


def _clean_query(text: str) -> str:
    normalized = _normalize(text)
    for word in sorted(QUERY_NOISE, key=len, reverse=True):
        normalized = normalized.replace(word, "")
    return normalized or _normalize(text)


def _bigrams(text: str) -> set[str]:
    if len(text) < 2:
        return {text} if text else set()
    return {text[index : index + 2] for index in range(len(text) - 1)}


def _document_title_grams(document: RagDocument) -> set[str]:
    return _bigrams(
        _normalize(
            document.title
            + document.category
            + "".join(document.keywords)
        )
    )


class RagService:
    def __init__(self, repository: RagRepository):
        self.repository = repository

    def search(self, query: str, top_k: int = 3) -> list[RagHit]:
        if top_k <= 0:
            return []
        normalized_query = _clean_query(query)
        if not normalized_query:
            return []
        query_grams = _bigrams(normalized_query)

        hits: list[RagHit] = []
        for document in self.repository.list_active():
            score = self._score(query_grams, document)
            if score <= 0:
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
        return hits[: min(top_k, 10)]

    @staticmethod
    def _score(query_grams: set[str], document: RagDocument) -> float:
        title_grams = _document_title_grams(document)
        content_grams = _bigrams(_normalize(document.content))
        denominator = max(len(query_grams), 1)

        title_coverage = len(query_grams & title_grams) / denominator
        content_coverage = len(query_grams & content_grams) / denominator

        # The document title/keywords must cover the question's topic.
        # Content overlap alone is not enough: it would let a hotel policy
        # answer a flight-refund question merely because both contain "退改".
        if title_coverage < 0.5:
            return 0.0
        score = title_coverage * 0.7 + content_coverage * 0.3
        return score if score >= 0.35 else 0.0
