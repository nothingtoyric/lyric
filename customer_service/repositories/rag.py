from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from app.database import fetch_all


@dataclass(frozen=True)
class RagDocument:
    source_type: str
    source_id: int
    title: str
    category: str
    content: str
    keywords: tuple[str, ...]


class RagRepository(Protocol):
    def list_active(self) -> list[RagDocument]: ...


def _keywords(value: Any) -> tuple[str, ...]:
    if not value:
        return ()
    return tuple(
        item.strip() for item in str(value).split(",") if item.strip()
    )


class MySqlRagRepository:
    def list_active(self) -> list[RagDocument]:
        documents: list[RagDocument] = []

        faq_rows = fetch_all(
            """
            SELECT id, question, category, answer, keywords
            FROM cs_faq_entries
            WHERE status_code = 'active'
            ORDER BY id ASC
            """
        )
        for row in faq_rows:
            documents.append(
                RagDocument(
                    source_type="faq",
                    source_id=int(row["id"]),
                    title=str(row["question"]),
                    category=str(row["category"]),
                    content=str(row["answer"]),
                    keywords=_keywords(row["keywords"]),
                )
            )

        knowledge_rows = fetch_all(
            """
            SELECT id, document_title, category, content, keywords
            FROM cs_knowledge_chunks
            WHERE status_code = 'active'
            ORDER BY id ASC
            """
        )
        for row in knowledge_rows:
            documents.append(
                RagDocument(
                    source_type="knowledge",
                    source_id=int(row["id"]),
                    title=str(row["document_title"]),
                    category=str(row["category"]),
                    content=str(row["content"]),
                    keywords=_keywords(row["keywords"]),
                )
            )
        return documents
