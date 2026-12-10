from customer_service.repositories.rag import RagDocument
from customer_service.services.rag import RagService


class FakeRagRepository:
    def list_active(self):
        return [
            RagDocument(
                source_type="faq",
                source_id=1,
                title="入住与提前入住",
                category="酒店",
                content="标准入住时间为 14:00 后，提前入住需视房态。",
                keywords=("入住", "提前入住", "入住时间"),
            ),
            RagDocument(
                source_type="knowledge",
                source_id=2,
                title="行李与托运",
                category="交通",
                content="经济舱通常包含 1 件 23kg 免费托运行李。",
                keywords=("行李", "托运"),
            ),
        ]


def test_rag_ranks_matching_document_and_returns_empty_for_no_match():
    service = RagService(FakeRagRepository())

    hits = service.search("酒店可以提前入住吗")

    assert hits
    assert hits[0].title == "入住与提前入住"
    assert hits[0].score > 0
    assert service.search("量子计算机怎么保修") == []


def test_rag_rejects_topic_mismatch_and_uncovered_questions():
    service = RagService(FakeRagRepository())

    assert service.search("机票退改规则是什么") == []
    assert service.search("行李丢失怎么赔偿") == []
    assert service.search("酒店停车") == []
