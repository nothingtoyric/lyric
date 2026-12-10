from __future__ import annotations

import re

from customer_service.domain.assistant import MemoryCandidate, MemoryRecord
from customer_service.errors import AppError
from customer_service.repositories.memories import MemoryRepository

MEMORY_PATTERN = re.compile(
    r"记住[，, ]*(?:我)?(?:的)?(偏好|喜欢|常住|习惯)?[：: ]*(.+)"
)
ALLOWED_MEMORY_TYPES = {"preference", "fact", "profile"}
SENSITIVE_TERMS = (
    "密码",
    "身份证",
    "证件号",
    "护照",
    "银行卡",
    "信用卡",
    "卡号",
    "账号",
    "手机号",
    "电话号码",
    "验证码",
    "社保号",
)
SENSITIVE_PATTERNS = (
    re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)"),
    re.compile(r"(?<![A-Za-z0-9])[A-Za-z]\d{7,8}(?![A-Za-z0-9])"),
    re.compile(r"(?<!\d)\d{12,19}(?!\d)"),
    re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"),
)
RECOMMENDATION_HINTS = ("推荐", "酒店", "行程", "偏好", "记住")


class MemoryService:
    def __init__(self, repository: MemoryRepository):
        self.repository = repository

    def list_for_user(self, user_id: int) -> list[MemoryRecord]:
        return self.repository.list_for_user(user_id)

    def upsert(
        self,
        user_id: int,
        memory_type: str,
        memory_key: str,
        memory_value: str,
        source_session_id: int | None = None,
        confidence: float = 1.0,
    ) -> MemoryRecord:
        memory_type = memory_type.strip()
        memory_key = memory_key.strip()
        memory_value = memory_value.strip()
        if memory_type not in ALLOWED_MEMORY_TYPES:
            raise AppError(
                400,
                "memoryType 必须为 preference/fact/profile",
                "VALIDATION_ERROR",
            )
        if not memory_key or not memory_value:
            raise AppError(400, "记忆键和值不能为空", "VALIDATION_ERROR")
        if len(memory_key) > 100 or len(memory_value) > 500:
            raise AppError(400, "记忆内容过长", "VALIDATION_ERROR")
        if self.is_sensitive(memory_key) or self.is_sensitive(memory_value):
            raise AppError(400, "不记录敏感信息", "VALIDATION_ERROR")
        confidence = max(0.0, min(float(confidence), 1.0))
        return self.repository.upsert(
            user_id,
            memory_type,
            memory_key,
            memory_value,
            source_session_id,
            confidence,
        )

    def delete(self, memory_id: int, user_id: int) -> bool:
        return self.repository.delete(memory_id, user_id)

    def extract_explicit(self, text: str) -> MemoryCandidate | None:
        match = MEMORY_PATTERN.search(text)
        if match is None:
            return None
        label = match.group(1) or ""
        value = match.group(2).strip("。！!，, ")
        value = re.sub(r"^[是为]\s*", "", value).strip()
        if not value:
            return None
        key = {
            "偏好": "preference",
            "喜欢": "preference",
            "习惯": "habit",
            "常住": "city",
        }.get(label, "note")
        memory_type = "preference" if key in {"preference", "habit"} else "fact"
        return MemoryCandidate(
            memory_type=memory_type,
            memory_key=key,
            memory_value=value[:500],
        )

    @staticmethod
    def is_sensitive(text: str) -> bool:
        if any(term in text for term in SENSITIVE_TERMS):
            return True
        return any(pattern.search(text) is not None for pattern in SENSITIVE_PATTERNS)

    def relevant(
        self,
        user_id: int,
        query: str,
        limit: int = 5,
    ) -> list[MemoryRecord]:
        rows = self.repository.list_for_user(user_id)
        if not rows:
            return []
        if any(hint in query for hint in RECOMMENDATION_HINTS):
            return rows[:limit]
        return [
            row
            for row in rows
            if row.memory_value in query or row.memory_key in query
        ][:limit]
