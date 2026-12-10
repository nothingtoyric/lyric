from datetime import datetime

from customer_service.domain.assistant import MemoryRecord
from customer_service.repositories.chat import MessageRecord
from customer_service.services.context import build_short_term
from customer_service.services.memory import MemoryService

NOW = datetime(2025, 1, 1, 10, 0, 0)


class FakeMemoryRepository:
    def __init__(self):
        self.rows: list[MemoryRecord] = []

    def list_for_user(self, user_id):
        return [row for row in self.rows if row.user_id == user_id]

    def upsert(
        self,
        user_id,
        memory_type,
        memory_key,
        memory_value,
        source_session_id,
        confidence=1.0,
    ):
        record = MemoryRecord(
            id=len(self.rows) + 1,
            user_id=user_id,
            memory_type=memory_type,
            memory_key=memory_key,
            memory_value=memory_value,
            source_session_id=source_session_id,
            confidence=confidence,
            status_code="active",
            created_at=NOW,
            updated_at=NOW,
        )
        self.rows.append(record)
        return record

    def delete(self, memory_id, user_id):
        before = len(self.rows)
        self.rows = [
            row
            for row in self.rows
            if not (row.id == memory_id and row.user_id == user_id)
        ]
        return len(self.rows) < before


class FakeMessageRepository:
    def list_messages(self, session_id, page_no, page_size):
        rows = [
            MessageRecord(
                id=i,
                session_id=session_id,
                role="user" if i % 2 else "assistant",
                message_type="text",
                content=f"消息{i}",
                payload=None,
                intent_code=None,
                confidence=None,
                flow_code=None,
                flow_state_id=None,
                created_at=NOW,
            )
            for i in range(1, 26)
        ]
        return list(reversed(rows)), 25


def test_extract_explicit_memory_prefers_and_city():
    service = MemoryService(FakeMemoryRepository())

    pref = service.extract_explicit("记住我偏好靠窗座位")
    city = service.extract_explicit("记住我常住上海")
    with_copula = service.extract_explicit("记住我的偏好是靠窗座位")

    assert pref is not None and pref.memory_key == "preference"
    assert pref.memory_value == "靠窗座位"
    assert city is not None and city.memory_key == "city"
    assert city.memory_value == "上海"
    assert with_copula is not None
    assert with_copula.memory_value == "靠窗座位"


def test_sensitive_memory_detection_checks_terms_and_patterns():
    service = MemoryService(FakeMemoryRepository())

    assert service.is_sensitive("护照号是E12345678")
    assert service.is_sensitive("身份证 110101199001011234")
    assert service.is_sensitive("手机号 13800138000")
    assert service.is_sensitive("卡号是6222021234567890")
    assert not service.is_sensitive("电话叫醒服务")
    assert not service.is_sensitive("靠窗座位")


def test_relevant_returns_own_memories_for_recommendation_query():
    repository = FakeMemoryRepository()
    service = MemoryService(repository)
    service.upsert(10001, "preference", "preference", "靠窗座位", None)
    service.upsert(10002, "preference", "preference", "大床房", None)

    hits = service.relevant(10001, "推荐酒店")

    assert [hit.memory_value for hit in hits] == ["靠窗座位"]


def test_short_term_keeps_last_20_and_summary():
    context = build_short_term(FakeMessageRepository(), 1)

    assert len(context.recent_messages) == 20
    assert context.recent_messages[-1]["content"] == "消息25"
    assert context.summary is not None
    assert "消息1" in context.summary
