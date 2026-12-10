# 智能助手 Phase 2 后端实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在现有 `customer_service` 服务上落地模型选择、短期/长期记忆、SSE 流式输出、数据库驱动工具注册和 RAG 检索五项 Phase 2 能力，并保持 Phase 1 的非流式接口兼容。

**Architecture:** 继续使用 FastAPI + Pydantic + MySQL 分层。新增模型、记忆、工具、RAG、轨迹五组仓储；`ChatService` 作为编排层，通过可选依赖注入这些能力，缺省时保持 Phase 1 行为。SSE 使用 Starlette `StreamingResponse`，流式与非流式共用同一次 `_handle` 结果，避免重复落库。

**Tech Stack:** Python 3.12、FastAPI、Pydantic 2、PyMySQL、httpx、pytest、uv、ruff、pyright。不新增第三方依赖。

**Spec:** [`docs/prd/ASSISTANT_MODULE_ADDENDUM.md`](../../prd/ASSISTANT_MODULE_ADDENDUM.md)

## Global Constraints

- 所有新表使用 `cs_` 前缀，字符集 `utf8mb4`，MySQL 8。
- 所有 API 继续使用 `X-User-Id` 演示身份；缺失/非法返回 401 `UNAUTHORIZED`。
- 错误响应统一为 `{"detail": "...", "errorCode": "..."}`。
- 模型只能来自 `cs_models` 的启用列表；非法/停用模型不得进入 LLM 调用。
- 长期记忆必须按 `user_id` 隔离；跨用户读写返回 404。
- RAG 无可靠匹配时不得编造政策；工具失败时不得编造业务事实。
- SSE 事件名固定为 `session`、`intent`、`flow`、`tool_call`、`tool_result`、`delta`、`done`、`error`。
- 测试使用隔离 MySQL 3308；纯单元测试必须能在数据库不可达时通过。
- 每个任务完成后运行对应测试并独立提交；最终运行 `pytest tests/cs`、`ruff check customer_service tests/cs`、`pyright customer_service`。

## Review Focus

1. **会话模型被停用**：已有会话发送新消息必须返回 409/400 并提示重新选择，不能继续调用 LLM。
2. **跨用户记忆**：用户 A 不能通过列表、删除或对话注入读取用户 B 的记忆；所有查询必须带 `user_id`。
3. **SSE 工具失败**：流式接口在工具失败时应发送 `error` 并结束，不能输出编造的业务事实，且完整消息仍应落库。
4. **RAG 无命中**：知识型问题没有可靠匹配时必须澄清或建议工单，不能编造政策；命中时必须返回来源。
5. **工具参数/外部调用异常**：缺参数、未知工具、HTTP 超时/非 2xx 必须映射为用户可理解错误，不能 500。

---

## File Structure

**新增：**

- `customer_service/domain/assistant.py` —— 模型、记忆、工具、RAG 领域数据类。
- `customer_service/repositories/models.py` —— 模型注册表读写 + 静态测试实现。
- `customer_service/repositories/memories.py` —— 长期记忆仓储。
- `customer_service/repositories/tools.py` —— 工具定义仓储 + 静态测试实现。
- `customer_service/repositories/rag.py` —— FAQ/知识库读取 + 文档数据类。
- `customer_service/repositories/traces.py` —— `cs_traces` 写入。
- `customer_service/services/context.py` —— 短期记忆上下文（最近 20 条 + 摘要）。
- `customer_service/services/memory.py` —— 长期记忆抽取、检索、CRUD。
- `customer_service/services/rag.py` —— 可插拔关键词/字符二元组召回与排序。
- `customer_service/routers/models.py` —— `GET /api/v1/chat/models`。
- `customer_service/routers/memories.py` —— 记忆 CRUD。
- `customer_service/routers/tools.py` —— `GET /api/v1/chat/tools`。
- `customer_service/routers/rag.py` —— `GET /api/v1/chat/rag/search`。
- `customer_service/sql/002_phase2.sql` —— 新表定义。
- `tests/cs/test_phase2_schema.py`、`test_models_api.py`、`test_memory_service.py`、`test_memories_api.py`、`test_tool_registry.py`、`test_tools_api.py`、`test_rag_service.py`、`test_rag_api.py`、`test_stream_api.py`、`test_phase2_acceptance.py`。

**修改：**

- `customer_service/sql/001_cs_schema.sql` —— 为新建库补 `cs_sessions.model_code` 和 `cs_traces` 新列。
- `customer_service/init_db.py` —— 幂等加列、Phase 2 种子数据。
- `customer_service/domain/enums.py` —— 增加 `LONG_MEMORY_WRITE`。
- `customer_service/llm/base.py` —— 上下文增加 `model_code`、`memories`、`summary`、`rag_hits`。
- `customer_service/llm/mock.py` —— 识别记忆/FAQ/产品意图，回复使用记忆与 RAG 来源。
- `customer_service/repositories/chat.py` —— 会话绑定模型；`SessionRecord.model_code`。
- `customer_service/services/chat.py` —— 编排模型校验、短期/长期记忆、工具、RAG、SSE、轨迹。
- `customer_service/tools/registry.py` —— 数据库驱动、参数校验、local/mock/http 分发。
- `customer_service/schemas.py` —— 新请求/响应模型。
- `customer_service/dependencies.py` —— 新仓储依赖与注入。
- `customer_service/routers/sessions.py`、`routers/chat.py`、`main.py` —— 模型绑定、流式路由、注册新路由。
- `docs/prd/ASSISTANT_MODULE_ADDENDUM.md`、`docs/deliverables/交付清单.md`、`docs/deliverables/测试报告.md` —— 更新实现状态与验证结果。

---

## Task 1: Phase 2 表结构、幂等迁移与种子数据

**Files:**
- Create: `customer_service/sql/002_phase2.sql`
- Modify: `customer_service/sql/001_cs_schema.sql`
- Modify: `customer_service/init_db.py`
- Test: `tests/cs/test_phase2_schema.py`

**Interfaces:**
- Produces tables `cs_models`、`cs_memories`、`cs_tool_definitions`；`cs_sessions.model_code`；`cs_traces.model_code/memory_refs/rag_refs`。
- Produces seed rows：至少 4 个模型（`deepseek-v3` 为默认）、至少 3 个工具、至少 6 条 FAQ/知识库内容。
- `init_cs_schema()` 可重复执行且不重复插入种子。

- [ ] **Step 1: 写失败测试**

```python
# tests/cs/test_phase2_schema.py
from app.database import fetch_all, fetch_one
from customer_service.init_db import init_cs_schema


def test_phase2_schema_is_created_and_seeded_idempotently():
    init_cs_schema()
    init_cs_schema()

    names = {next(iter(row.values())) for row in fetch_all("SHOW TABLES LIKE 'cs_%'")}
    assert {"cs_models", "cs_memories", "cs_tool_definitions"} <= names

    session_columns = {row["Field"] for row in fetch_all("SHOW COLUMNS FROM cs_sessions")}
    assert "model_code" in session_columns
    trace_columns = {row["Field"] for row in fetch_all("SHOW COLUMNS FROM cs_traces")}
    assert {"model_code", "memory_refs", "rag_refs"} <= trace_columns

    assert fetch_one("SELECT COUNT(*) AS total FROM cs_models")["total"] >= 4
    assert fetch_one("SELECT COUNT(*) AS total FROM cs_tool_definitions")["total"] >= 3
    assert fetch_one("SELECT COUNT(*) AS total FROM cs_faq_entries")["total"] >= 1
    assert fetch_one("SELECT COUNT(*) AS total FROM cs_knowledge_chunks")["total"] >= 1
```

- [ ] **Step 2: 运行测试确认失败**

Run: `DB_HOST=127.0.0.1 DB_PORT=3308 DB_USER=root DB_PASSWORD= DB_NAME=travel uv run pytest tests/cs/test_phase2_schema.py -v`
Expected: FAIL，提示 `cs_models` 不存在或字段缺失。

- [ ] **Step 3: 实现 SQL、加列与种子**

`002_phase2.sql` 创建：

```sql
CREATE TABLE IF NOT EXISTS cs_models (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    model_code VARCHAR(64) NOT NULL,
    model_name VARCHAR(100) NOT NULL,
    provider VARCHAR(50) NOT NULL,
    model_id VARCHAR(100) NOT NULL,
    capabilities JSON NOT NULL,
    status_code VARCHAR(20) NOT NULL DEFAULT 'active',
    sort_order INT NOT NULL DEFAULT 0,
    is_default TINYINT(1) NOT NULL DEFAULT 0,
    config_payload JSON NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_cs_models_code (model_code),
    KEY idx_cs_models_status_sort (status_code, sort_order)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客服模型注册表';

CREATE TABLE IF NOT EXISTS cs_memories (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NOT NULL,
    memory_type VARCHAR(20) NOT NULL,
    memory_key VARCHAR(100) NOT NULL,
    memory_value TEXT NOT NULL,
    source_session_id BIGINT UNSIGNED NULL,
    confidence DECIMAL(5,4) NOT NULL DEFAULT 1.0000,
    status_code VARCHAR(20) NOT NULL DEFAULT 'active',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_cs_memories_user_key (user_id, memory_type, memory_key),
    KEY idx_cs_memories_user_status (user_id, status_code),
    CONSTRAINT fk_cs_memories_user FOREIGN KEY (user_id) REFERENCES users (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客服长期记忆';

CREATE TABLE IF NOT EXISTS cs_tool_definitions (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    tool_code VARCHAR(64) NOT NULL,
    tool_name VARCHAR(100) NOT NULL,
    description VARCHAR(500) NOT NULL,
    input_schema JSON NOT NULL,
    handler_type VARCHAR(20) NOT NULL,
    endpoint VARCHAR(500) NULL,
    timeout_ms INT NOT NULL DEFAULT 3000,
    status_code VARCHAR(20) NOT NULL DEFAULT 'active',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uk_cs_tool_definitions_code (tool_code),
    KEY idx_cs_tool_definitions_status (status_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='客服工具注册表';
```

`init_db.py` 在 SQL 执行后调用 `_ensure_column` 补：

- `cs_sessions.model_code VARCHAR(64) NULL AFTER user_id`
- `cs_traces.model_code VARCHAR(64) NULL AFTER model_name`
- `cs_traces.memory_refs JSON NULL AFTER model_code`
- `cs_traces.rag_refs JSON NULL AFTER memory_refs`

`_seed_phase2(cursor)`：

- `cs_models`：`deepseek-v3`（默认、active）、`deepseek-r1`、`claude-opus`、`mock-fast`；`capabilities` 用 JSON 字符串。
- `cs_tool_definitions`：
  - `get_order_status`，`local`，schema 要求 `orderNo`。
  - `get_weather`，`mock`，schema 要求 `city`。
  - `search_faq`，`local`，schema 要求 `query`。
- `cs_faq_entries` 为空时插入“酒店退改政策”“入住与提前入住”“发票申请”。
- `cs_knowledge_chunks` 为空时插入“行李与托运”“接送服务预约”“会员积分抵扣”。

- [ ] **Step 4: 运行测试确认通过**

Run: `DB_HOST=127.0.0.1 DB_PORT=3308 DB_USER=root DB_PASSWORD= DB_NAME=travel uv run pytest tests/cs/test_phase2_schema.py tests/cs/test_schema.py -v`
Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add customer_service/sql customer_service/init_db.py tests/cs/test_phase2_schema.py
git commit -m "feat(cs): add phase 2 schema and seed data"
```

---

## Task 2: 模型注册表、模型列表与会话绑定

**Files:**
- Create: `customer_service/domain/assistant.py`、`customer_service/repositories/models.py`、`customer_service/routers/models.py`
- Modify: `customer_service/repositories/chat.py`、`customer_service/schemas.py`、`customer_service/routers/sessions.py`、`customer_service/dependencies.py`
- Test: `tests/cs/test_models_api.py`

**Interfaces:**
- `ModelInfo(model_code, model_name, provider, model_id, capabilities, sort_order, is_default, status_code)`。
- `ModelRepository.list_active() -> list[ModelInfo]`；`get(model_code) -> ModelInfo | None`；`get_default() -> ModelInfo | None`。
- `ChatRepository.create_session(user_id, model_code: str | None = None)`；`SessionRecord.model_code`。
- `SessionCreateRequest(modelCode: str | None = None)`；`SessionResponse.modelCode`。
- `GET /api/v1/chat/models` 返回 `{"list": [...], "defaultModelCode": "..."}`；条目含 `modelCode/modelName/provider/capabilities/isDefault`。

- [ ] **Step 1: 写失败测试**

```python
# tests/cs/test_models_api.py
from app.database import execute, fetch_one


def test_list_models_requires_auth_and_returns_only_active(client, user_id):
    assert client.get("/api/v1/chat/models").status_code == 401
    headers = {"X-User-Id": str(user_id)}
    response = client.get("/api/v1/chat/models", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["defaultModelCode"] == "deepseek-v3"
    assert {item["modelCode"] for item in body["list"]} >= {
        "deepseek-v3", "deepseek-r1", "claude-opus", "mock-fast"
    }


def test_create_session_binds_selected_or_default_model(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    default = client.post("/api/v1/chat/sessions", headers=headers)
    assert default.json()["modelCode"] == "deepseek-v3"

    selected = client.post(
        "/api/v1/chat/sessions", headers=headers, json={"modelCode": "deepseek-r1"}
    )
    assert selected.status_code == 200
    assert selected.json()["modelCode"] == "deepseek-r1"


def test_create_session_rejects_unknown_or_inactive_model(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    before = fetch_one("SELECT COUNT(*) AS total FROM cs_sessions")["total"]

    unknown = client.post(
        "/api/v1/chat/sessions", headers=headers, json={"modelCode": "not-configured"}
    )
    assert unknown.status_code == 400
    assert unknown.json()["errorCode"] == "VALIDATION_ERROR"

    execute("UPDATE cs_models SET status_code = 'inactive' WHERE model_code = 'mock-fast'")
    inactive = client.post(
        "/api/v1/chat/sessions", headers=headers, json={"modelCode": "mock-fast"}
    )
    assert inactive.status_code == 400
    assert fetch_one("SELECT COUNT(*) AS total FROM cs_sessions")["total"] == before


def test_inactive_session_model_blocks_new_messages(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post(
        "/api/v1/chat/sessions", headers=headers, json={"modelCode": "mock-fast"}
    ).json()["sessionId"]
    execute("UPDATE cs_models SET status_code = 'inactive' WHERE model_code = 'mock-fast'")

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "你好"},
    )
    assert response.status_code == 409
    assert response.json()["errorCode"] == "MODEL_INACTIVE"
```

- [ ] **Step 2: 运行测试确认失败**

Run: `DB_HOST=127.0.0.1 DB_PORT=3308 DB_USER=root DB_PASSWORD= DB_NAME=travel uv run pytest tests/cs/test_models_api.py -v`
Expected: FAIL，`/chat/models` 404 或会话响应无 `modelCode`。

- [ ] **Step 3: 实现模型仓储、会话绑定和路由**

- `MySqlModelRepository`：`list_active` 过滤 `status_code='active'` 并按 `sort_order, id`；`get` 不过滤状态（用于停用判断）；`get_default` 优先 `is_default=1`，否则第一条 active。
- `SessionRecord` 增加 `model_code: str | None = None`；`create_session` INSERT 增加 `model_code`。
- `routers/sessions.py` 的 `create_session` 接受可选 body；有 `modelCode` 时校验 active，否则取默认；无可用模型返回 503 `MODEL_UNAVAILABLE`。
- `ChatService` 构造参数增加 `models: ModelRepository | None = None`；`_handle` 开头若 `session.model_code` 非空则校验 active，否则 `AppError(409, "当前会话模型已停用，请新建会话", "MODEL_INACTIVE")`。
- 把 `session.model_code` 写入 `LLMContext.model_code` 和 `ReplyContext.model_code`。
- `ChatResponse` 增加 `modelCode`。

- [ ] **Step 4: 运行测试确认通过**

Run: `DB_HOST=127.0.0.1 DB_PORT=3308 DB_USER=root DB_PASSWORD= DB_NAME=travel uv run pytest tests/cs/test_models_api.py tests/cs/test_sessions_api.py tests/cs/test_chat_api.py -v`
Expected: PASS，旧会话 API 测试不回归。

- [ ] **Step 5: 提交**

```bash
git add customer_service tests/cs/test_models_api.py
git commit -m "feat(cs): add model registry and session model binding"
```

---

## Task 3: 短期上下文与长期记忆仓储/服务

**Files:**
- Create: `customer_service/repositories/memories.py`、`customer_service/services/context.py`、`customer_service/services/memory.py`
- Modify: `customer_service/domain/assistant.py`、`customer_service/domain/enums.py`、`customer_service/llm/base.py`
- Test: `tests/cs/test_memory_service.py`

**Interfaces:**
- `ShortTermContext(recent_messages: tuple[dict[str, Any], ...], summary: str | None)`。
- `build_short_term(repository, session_id, limit=20) -> ShortTermContext`：按时间正序返回最近 `limit` 条；更早消息拼接为不超过 1000 字的摘要。
- `MemoryRecord` 与 `MemoryCandidate`；`MemoryService.extract_explicit(text) -> MemoryCandidate | None`；`relevant(user_id, query, limit=5) -> list[MemoryRecord]`；`upsert(...)`；`delete(memory_id, user_id) -> bool`；`list_for_user(user_id)`。
- `LLMContext` 增加 `model_code`、`memories`、`summary`；`ReplyContext` 增加 `model_code`、`memories`、`rag_hits`。
- `Intent.LONG_MEMORY_WRITE = "long_memory_write"`。

- [ ] **Step 1: 写失败测试**

```python
# tests/cs/test_memory_service.py
from datetime import datetime

from customer_service.domain.enums import Intent
from customer_service.llm.base import LLMContext
from customer_service.repositories.chat import MessageRecord
from customer_service.services.context import build_short_term
from customer_service.services.memory import MemoryService

NOW = datetime(2025, 1, 1, 10, 0, 0)


class FakeMemoryRepository:
    def __init__(self):
        self.rows = []

    def list_for_user(self, user_id):
        return [row for row in self.rows if row.user_id == user_id]

    def upsert(self, user_id, memory_type, memory_key, memory_value,
               source_session_id, confidence=1.0):
        from customer_service.domain.assistant import MemoryRecord
        record = MemoryRecord(
            id=len(self.rows) + 1, user_id=user_id, memory_type=memory_type,
            memory_key=memory_key, memory_value=memory_value,
            source_session_id=source_session_id, confidence=confidence,
            status_code="active", created_at=NOW, updated_at=NOW,
        )
        self.rows.append(record)
        return record

    def delete(self, memory_id, user_id):
        before = len(self.rows)
        self.rows = [
            row for row in self.rows
            if not (row.id == memory_id and row.user_id == user_id)
        ]
        return len(self.rows) < before


class FakeMessageRepository:
    def list_messages(self, session_id, page_no, page_size):
        rows = [
            MessageRecord(
                id=i, session_id=session_id, role="user" if i % 2 else "assistant",
                message_type="text", content=f"消息{i}", payload=None,
                intent_code=None, confidence=None, flow_code=None,
                flow_state_id=None, created_at=NOW,
            )
            for i in range(1, 26)
        ]
        return list(reversed(rows)), 25


def test_extract_explicit_memory_prefers_and_city():
    service = MemoryService(FakeMemoryRepository())
    pref = service.extract_explicit("记住我偏好靠窗座位")
    city = service.extract_explicit("记住我常住上海")

    assert pref is not None and pref.memory_key == "preference"
    assert pref.memory_value == "靠窗座位"
    assert city is not None and city.memory_key == "city"
    assert city.memory_value == "上海"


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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `DB_HOST=127.0.0.1 DB_PORT=3399 DB_USER=root DB_PASSWORD= DB_NAME=travel uv run pytest tests/cs/test_memory_service.py -v`
Expected: FAIL，模块不存在。

- [ ] **Step 3: 实现短期上下文与记忆服务**

- `build_short_term` 使用 `list_messages(session_id, 1, 100)`，反转后取最后 20 条；更早消息摘要由 `role: content` 拼接并截断 1000 字。
- `MemoryService.extract_explicit` 正则：
  `记住[，, ]*(?:我)?(?:的)?(偏好|喜欢|常住|习惯)?[：: ]*(.+)`；
  `偏好/喜欢/习惯` → `preference`，`常住` → `city`，其余 `note`；`memory_type` 为 `preference` 或 `fact`。
- `MemoryService.relevant`：查询包含“推荐/酒店/行程/偏好”时返回最近 5 条；否则按 key/value 是否出现在 query 中筛选。
- `MemoryService.upsert` 拒绝空 key/value、超过 100/500 字、`memory_type` 不在 `preference/fact/profile`、value 含“密码/身份证/证件号”；`confidence` 限制 0–1。
- `MySqlMemoryRepository` 使用 `cs_memories`，唯一键 `(user_id, memory_type, memory_key)`；`upsert` 使用 `ON DUPLICATE KEY UPDATE`。
- `MockLLMClient` 在 `generate_reply` 中若有 `context.memories` 且用户消息含“推荐/酒店/行程”，回复前缀“根据你的长期偏好（key=value）”。

- [ ] **Step 4: 运行测试确认通过**

Run: `DB_HOST=127.0.0.1 DB_PORT=3399 DB_USER=root DB_PASSWORD= DB_NAME=travel uv run pytest tests/cs/test_memory_service.py -v`
Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add customer_service tests/cs/test_memory_service.py
git commit -m "feat(cs): add short-term context and long-term memory services"
```

---

## Task 4: 长期记忆 API 与对话集成

**Files:**
- Create: `customer_service/routers/memories.py`
- Modify: `customer_service/schemas.py`、`customer_service/dependencies.py`、`customer_service/services/chat.py`、`customer_service/main.py`
- Test: `tests/cs/test_memories_api.py`

**Interfaces:**
- `GET /api/v1/chat/memories` → `{"list": [MemoryResponse], "total": int}`。
- `POST /api/v1/chat/memories` body `memoryType/memoryKey/memoryValue/confidence` → `MemoryResponse`。
- `DELETE /api/v1/chat/memories/{memoryId}` → 204；他人记忆 404。
- `ChatResponse.memoriesUsed: list[MemoryResponse]`；`ChatResponse.intent` 可为 `long_memory_write`。

- [ ] **Step 1: 写失败测试**

```python
# tests/cs/test_memories_api.py
def test_memory_crud_and_user_isolation(client, user_id, other_user_id):
    headers = {"X-User-Id": str(user_id)}
    other = {"X-User-Id": str(other_user_id)}

    created = client.post(
        "/api/v1/chat/memories",
        headers=headers,
        json={"memoryType": "preference", "memoryKey": "preference",
              "memoryValue": "靠窗座位"},
    )
    assert created.status_code == 200
    memory_id = created.json()["memoryId"]

    mine = client.get("/api/v1/chat/memories", headers=headers)
    assert [item["memoryValue"] for item in mine.json()["list"]] == ["靠窗座位"]
    assert client.get("/api/v1/chat/memories", headers=other).json()["list"] == []

    assert client.delete(f"/api/v1/chat/memories/{memory_id}", headers=other).status_code == 404
    assert client.delete(f"/api/v1/chat/memories/{memory_id}", headers=headers).status_code == 204
    assert client.get("/api/v1/chat/memories", headers=headers).json()["list"] == []


def test_chat_remembers_and_uses_long_term_memory(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post("/api/v1/chat/sessions", headers=headers).json()["sessionId"]

    remembered = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "记住我偏好靠窗座位"},
    )
    assert remembered.status_code == 200
    assert remembered.json()["intent"] == "long_memory_write"
    assert "记住了" in remembered.json()["reply"]

    recommendation = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "推荐酒店"},
    )
    body = recommendation.json()
    assert body["intent"] == "product_inquiry"
    assert any(item["memoryValue"] == "靠窗座位" for item in body["memoriesUsed"])
    assert "靠窗座位" in body["reply"]
```

- [ ] **Step 2: 运行测试确认失败**

Run: `DB_HOST=127.0.0.1 DB_PORT=3308 DB_USER=root DB_PASSWORD= DB_NAME=travel uv run pytest tests/cs/test_memories_api.py -v`
Expected: FAIL，路由/字段不存在。

- [ ] **Step 3: 实现 API 与 ChatService 集成**

- `MemoryCreateRequest`、`MemoryResponse`、`MemoryListResponse`；`format_datetime` 输出时间。
- `ChatService` 构造参数增加 `memories: MemoryService | None = None`。
- `_handle` 开头：`candidate = memories.extract_explicit(text)`；命中则 `memories.upsert(...)`，回复“好的，我记住了：{value}。后续对话会自动参考这条长期记忆。”，`intent=LONG_MEMORY_WRITE`，保留当前 active flow，不调用状态机/LLM。
- 正常轮次：`memories.relevant(user_id, text)` 注入 `LLMContext.memories` 与 `ReplyContext.memories`；`ChatResponse.memoriesUsed` 返回本轮注入的记忆。
- `MockLLMClient.interpret` 识别 `推荐/酒店/产品` → `Intent.PRODUCT_INQUIRY`；`ChatService` 在无 active flow 且 intent 为 `PRODUCT_INQUIRY` 时调用 `generate_reply`，不启动流程。
- `ChatResponse` 增加 `memoriesUsed`。

- [ ] **Step 4: 运行测试确认通过**

Run: `DB_HOST=127.0.0.1 DB_PORT=3308 DB_USER=root DB_PASSWORD= DB_NAME=travel uv run pytest tests/cs/test_memories_api.py tests/cs/test_chat_api.py -v`
Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add customer_service tests/cs/test_memories_api.py
git commit -m "feat(cs): add memory APIs and chat memory integration"
```

---

## Task 5: 数据库驱动的工具注册表与工具 API

**Files:**
- Create: `customer_service/repositories/tools.py`、`customer_service/routers/tools.py`
- Modify: `customer_service/tools/registry.py`、`customer_service/schemas.py`、`customer_service/dependencies.py`、`customer_service/main.py`
- Test: `tests/cs/test_tool_registry.py`、`tests/cs/test_tools_api.py`

**Interfaces:**
- `ToolDefinition(tool_code, tool_name, description, input_schema, handler_type, endpoint, timeout_ms, status_code)`。
- `ToolRepository.list_active() -> list[ToolDefinition]`；`get(tool_code) -> ToolDefinition | None`。
- `ToolRegistry(travel_data, repository: ToolRepository | None = None, http_transport=None)`；支持 `local`、`mock`、`http`。
- `GET /api/v1/chat/tools` → `{"list": [ToolResponse]}`。

- [ ] **Step 1: 写失败测试**

```python
# tests/cs/test_tool_registry.py
import asyncio

import httpx
import pytest

from customer_service.domain.assistant import ToolDefinition
from customer_service.tools.registry import ToolRegistry
from customer_service.tools.travel_data import TravelDataError


class FakeToolRepository:
    def __init__(self, definitions):
        self.definitions = definitions

    def list_active(self):
        return list(self.definitions.values())

    def get(self, tool_code):
        return self.definitions.get(tool_code)


def _weather_tool(handler_type="mock", endpoint=None):
    return ToolDefinition(
        tool_code="get_weather", tool_name="天气查询", description="查询城市天气",
        input_schema={"type": "object", "required": ["city"],
                      "properties": {"city": {"type": "string"}}},
        handler_type=handler_type, endpoint=endpoint, timeout_ms=1000,
        status_code="active",
    )


def test_unknown_tool_and_missing_required_slot_are_rejected():
    registry = ToolRegistry(None, FakeToolRepository({"get_weather": _weather_tool()}))
    with pytest.raises(TravelDataError) as unknown:
        asyncio.run(registry.execute("missing", user_id=1, slots={}))
    assert unknown.value.code == "UNKNOWN_TOOL"

    with pytest.raises(TravelDataError) as missing:
        asyncio.run(registry.execute("get_weather", user_id=1, slots={}))
    assert missing.value.code == "VALIDATION_ERROR"


def test_mock_tool_returns_structured_result():
    registry = ToolRegistry(None, FakeToolRepository({"get_weather": _weather_tool()}))
    result = asyncio.run(
        registry.execute("get_weather", user_id=1, slots={"city": "上海"})
    )
    assert result["city"] == "上海"
    assert "weather" in result


def test_http_tool_uses_registered_endpoint_and_timeout():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, json={"rate": 7.12, "from": "USD"})
    )
    tool = _weather_tool(handler_type="http", endpoint="https://tools.test/rate")
    registry = ToolRegistry(
        None, FakeToolRepository({"get_weather": tool}), http_transport=transport
    )
    result = asyncio.run(
        registry.execute("get_weather", user_id=1, slots={"city": "上海"})
    )
    assert result["rate"] == 7.12
```

```python
# tests/cs/test_tools_api.py
from app.database import execute


def test_list_tools_requires_auth_and_hides_inactive(client, user_id):
    assert client.get("/api/v1/chat/tools").status_code == 401
    headers = {"X-User-Id": str(user_id)}
    codes = {
        item["toolCode"]
        for item in client.get("/api/v1/chat/tools", headers=headers).json()["list"]
    }
    assert {"get_order_status", "get_weather", "search_faq"} <= codes

    execute("UPDATE cs_tool_definitions SET status_code='inactive' WHERE tool_code='get_weather'")
    active = {
        item["toolCode"]
        for item in client.get("/api/v1/chat/tools", headers=headers).json()["list"]
    }
    assert "get_weather" not in active
```

- [ ] **Step 2: 运行测试确认失败**

Run: `DB_HOST=127.0.0.1 DB_PORT=3308 DB_USER=root DB_PASSWORD= DB_NAME=travel uv run pytest tests/cs/test_tool_registry.py tests/cs/test_tools_api.py -v`
Expected: FAIL，工具仓储/路由不存在。

- [ ] **Step 3: 实现工具仓储、注册表分发和 API**

- `MySqlToolRepository` 读 `cs_tool_definitions`，`input_schema` JSON 解码。
- `ToolRegistry.execute`：先查定义并校验 active；`_validate_schema` 支持 `required`、`type`（string/number/integer/boolean/object/array）、`enum`；失败抛 `TravelDataError("VALIDATION_ERROR", ...)`。
- `local` 且 `get_order_status` 保留现有 travel-data 逻辑；`mock` 工具 `get_weather` 返回 `{"city": city, "weather": "晴", "temperature": 26}`；`http` 用 `httpx.AsyncClient(timeout=timeout_ms/1000, transport=http_transport)` POST endpoint，非 2xx/超时映射为 `TOOL_ERROR`/`TIMEOUT`。
- `ToolRegistry(None, ...)` 仅在测试 mock/http 工具时允许；`local` 订单工具仍要求 `travel_data` 非空。
- `get_chat_service` 注入 `MySqlToolRepository`；新增 `GET /chat/tools`。

- [ ] **Step 4: 运行测试确认通过**

Run: `DB_HOST=127.0.0.1 DB_PORT=3308 DB_USER=root DB_PASSWORD= DB_NAME=travel uv run pytest tests/cs/test_tool_registry.py tests/cs/test_tools_api.py tests/cs/test_chat_api.py -v`
Expected: PASS，订单工具不回归。

- [ ] **Step 5: 提交**

```bash
git add customer_service tests/cs/test_tool_registry.py tests/cs/test_tools_api.py
git commit -m "feat(cs): add database-driven tool registry"
```

---

## Task 6: RAG 召回、检索 API 与对话引用

**Files:**
- Create: `customer_service/repositories/rag.py`、`customer_service/services/rag.py`、`customer_service/routers/rag.py`
- Modify: `customer_service/llm/base.py`、`customer_service/llm/mock.py`、`customer_service/services/chat.py`、`customer_service/schemas.py`、`customer_service/dependencies.py`、`customer_service/main.py`
- Test: `tests/cs/test_rag_service.py`、`tests/cs/test_rag_api.py`

**Interfaces:**
- `RagDocument(source_type, source_id, title, category, content, keywords)`。
- `RagRepository.list_active() -> list[RagDocument]`。
- `RagService.search(query, top_k=3) -> list[RagHit]`；`RagHit` 字段 `source_type/source_id/title/category/content/score`。
- `GET /api/v1/chat/rag/search?q=...&topK=3` → `{"query": ..., "hits": [...]}`。
- `ChatResponse.ragResults: list[RagSourceResponse]`；`ReplyContext.rag_hits`。

- [ ] **Step 1: 写失败测试**

```python
# tests/cs/test_rag_service.py
from customer_service.repositories.rag import RagDocument
from customer_service.services.rag import RagService


class FakeRagRepository:
    def list_active(self):
        return [
            RagDocument("faq", 1, "入住与提前入住", "酒店",
                        "标准入住时间为 14:00 后，提前入住需视房态。",
                        ("入住", "提前入住", "入住时间")),
            RagDocument("knowledge", 2, "行李与托运", "交通",
                        "经济舱通常包含 1 件 23kg 免费托运行李。",
                        ("行李", "托运")),
        ]


def test_rag_ranks_matching_document_and_returns_empty_for_no_match():
    service = RagService(FakeRagRepository())
    hits = service.search("酒店可以提前入住吗")
    assert hits
    assert hits[0].title == "入住与提前入住"
    assert hits[0].score > 0
    assert service.search("量子计算机保修政策") == []
```

```python
# tests/cs/test_rag_api.py
def test_rag_search_and_chat_citation(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    search = client.get(
        "/api/v1/chat/rag/search",
        headers=headers,
        params={"q": "提前入住", "topK": 3},
    )
    assert search.status_code == 200
    assert search.json()["hits"][0]["title"] == "入住与提前入住"
    assert search.json()["hits"][0]["sourceType"] == "faq"

    session_id = client.post("/api/v1/chat/sessions", headers=headers).json()["sessionId"]
    chat = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "酒店可以提前入住吗"},
    )
    assert chat.status_code == 200
    body = chat.json()
    assert body["intent"] == "faq_query"
    assert body["ragResults"]
    assert "来源" in body["reply"]


def test_rag_no_match_does_not_fabricate(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post("/api/v1/chat/sessions", headers=headers).json()["sessionId"]
    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "量子计算机的保修规则是什么"},
    )
    body = response.json()
    assert body["ragResults"] == []
    assert "没有找到" in body["reply"] or "工单" in body["reply"]
```

- [ ] **Step 2: 运行测试确认失败**

Run: `DB_HOST=127.0.0.1 DB_PORT=3308 DB_USER=root DB_PASSWORD= DB_NAME=travel uv run pytest tests/cs/test_rag_service.py tests/cs/test_rag_api.py -v`
Expected: FAIL，模块/路由不存在。

- [ ] **Step 3: 实现 RAG 召回、API 与对话集成**

- `MySqlRagRepository` 同时读取 `cs_faq_entries`（title=question, content=answer, source_type=`faq`）和 `cs_knowledge_chunks`（title=document_title, content=content, source_type=`knowledge`），仅 active。
- `RagService`：对 query 与文档做小写归一，取字符二元组交集比例，关键词命中加 0.5；过滤 score ≤ 0.05，按 score 降序取 top_k。
- `MockLLMClient.interpret` 对“政策/规则/退改/入住/发票/行李/积分/可以…吗”返回 `FAQ_QUERY`；`generate_reply` 在有 `rag_hits` 时输出首条内容 + 来源标题/分类，无命中时输出“没有找到可靠的政策信息，可以提交工单”。
- `ChatService`：无 active flow 且 intent 为 `FAQ_QUERY/KNOWLEDGE_QUERY` 时调用 `RagService.search`，用带 `rag_hits` 的 `ReplyContext` 生成回复，不启动流程；`ChatResponse.ragResults` 返回命中。
- `GET /chat/rag/search` 需要 `X-User-Id`；`topK` 限制 1–10。

- [ ] **Step 4: 运行测试确认通过**

Run: `DB_HOST=127.0.0.1 DB_PORT=3308 DB_USER=root DB_PASSWORD= DB_NAME=travel uv run pytest tests/cs/test_rag_service.py tests/cs/test_rag_api.py tests/cs/test_chat_api.py -v`
Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add customer_service tests/cs/test_rag_service.py tests/cs/test_rag_api.py
git commit -m "feat(cs): add RAG retrieval and cited replies"
```

---

## Task 7: SSE 流式接口

**Files:**
- Modify: `customer_service/services/chat.py`、`customer_service/routers/chat.py`、`customer_service/schemas.py`
- Test: `tests/cs/test_stream_api.py`

**Interfaces:**
- `POST /api/v1/chat/sessions/{sessionId}/messages/stream`，`text/event-stream`。
- `ChatService.handle_stream(user_id, session_id, request, disconnect=None) -> AsyncIterator[dict[str, Any]]`，每个元素 `{"event": str, "data": dict}`。
- 事件顺序：`session` → `intent` → `flow`（有流程时）→ `tool_call/tool_result`（有工具时）→ `delta`… → `done`；工具失败改为 `error` 后结束。
- `ToolResultResponse` 增加 `arguments`、`result`。

- [ ] **Step 1: 写失败测试**

```python
# tests/cs/test_stream_api.py
def _parse_sse(text: str):
    events = []
    for block in text.split("\n\n"):
        if not block.strip():
            continue
        lines = dict(
            line.split(": ", 1) for line in block.splitlines() if ": " in line
        )
        events.append((lines.get("event"), lines.get("data")))
    return events


def test_stream_emits_session_intent_flow_delta_done(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post("/api/v1/chat/sessions", headers=headers).json()["sessionId"]

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages/stream",
        headers=headers,
        json={"messageType": "text", "content": "帮我查订单"},
    )
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    names = [name for name, _ in _parse_sse(response.text)]
    assert names[0] == "session"
    assert "intent" in names
    assert "flow" in names
    assert "delta" in names
    assert names[-1] == "done"


def test_stream_tool_success_and_failure(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post("/api/v1/chat/sessions", headers=headers).json()["sessionId"]

    ok = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages/stream",
        headers=headers,
        json={"messageType": "text", "content": "ORD0000000001"},
    )
    ok_names = [name for name, _ in _parse_sse(ok.text)]
    assert "tool_call" in ok_names
    assert "tool_result" in ok_names
    assert ok_names[-1] == "done"

    failed = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages/stream",
        headers=headers,
        json={"messageType": "text", "content": "ORD9999999999"},
    )
    failed_names = [name for name, _ in _parse_sse(failed.text)]
    assert "error" in failed_names
    assert "delta" not in failed_names
```

- [ ] **Step 2: 运行测试确认失败**

Run: `DB_HOST=127.0.0.1 DB_PORT=3308 DB_USER=root DB_PASSWORD= DB_NAME=travel uv run pytest tests/cs/test_stream_api.py -v`
Expected: FAIL，路由 404。

- [ ] **Step 3: 实现 SSE**

- `ChatService.handle_stream` 获取同一会话锁，调用 `_handle` 得到完整 `ChatResponse`（含落库结果），再按事件顺序 yield；`_chunks(reply, 8)` 分片，`await asyncio.sleep(0)` 让出事件循环。
- 工具失败判定：`any(tool.status == "failure" for tool in response.toolResults)`；失败时 yield `error`，`data={"errorCode": "TOOL_ERROR", "detail": response.reply}`，然后 return。
- 路由用 `StreamingResponse`，media type `text/event-stream`，headers `Cache-Control: no-cache`、`X-Accel-Buffering: no`；`data: json.dumps(..., ensure_ascii=False)`。
- `ToolResultResponse` 在 ChatService 执行工具时填充 `arguments` 和 `result`。

- [ ] **Step 4: 运行测试确认通过**

Run: `DB_HOST=127.0.0.1 DB_PORT=3308 DB_USER=root DB_PASSWORD= DB_NAME=travel uv run pytest tests/cs/test_stream_api.py tests/cs/test_chat_api.py -v`
Expected: PASS。

- [ ] **Step 5: 提交**

```bash
git add customer_service tests/cs/test_stream_api.py
git commit -m "feat(cs): add SSE streaming chat endpoint"
```

---

## Task 8: 轨迹、验收测试与交付文档

**Files:**
- Create: `customer_service/repositories/traces.py`、`tests/cs/test_phase2_acceptance.py`
- Modify: `customer_service/services/chat.py`、`customer_service/dependencies.py`、`customer_service/routers/chat.py`（如需）
- Modify: `docs/prd/ASSISTANT_MODULE_ADDENDUM.md`、`docs/deliverables/交付清单.md`、`docs/deliverables/测试报告.md`

**Interfaces:**
- `TraceRepository.record(session_id, model_code, intent, action, tool_name, status_code, memory_refs, rag_refs, latency_ms)`。
- `cs_traces` 每次对话写入一行，`model_code` 为会话模型，`memory_refs`/`rag_refs` 为 JSON 数组。

- [ ] **Step 1: 写失败测试**

```python
# tests/cs/test_phase2_acceptance.py
from app.database import fetch_one


def test_trace_records_model_and_tool(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    session_id = client.post(
        "/api/v1/chat/sessions", headers=headers, json={"modelCode": "deepseek-r1"}
    ).json()["sessionId"]
    client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "ORD0000000001"},
    )

    row = fetch_one(
        "SELECT model_code, tool_name, status_code FROM cs_traces "
        "WHERE session_id = %s ORDER BY id DESC LIMIT 1",
        (session_id,),
    )
    assert row is not None
    assert row["model_code"] == "deepseek-r1"
    assert row["tool_name"] == "get_order_status"
    assert row["status_code"] == "success"


def test_models_memory_rag_stream_end_to_end(client, user_id):
    headers = {"X-User-Id": str(user_id)}
    models = client.get("/api/v1/chat/models", headers=headers).json()
    assert models["list"]

    session_id = client.post(
        "/api/v1/chat/sessions", headers=headers, json={"modelCode": "deepseek-r1"}
    ).json()["sessionId"]

    remembered = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers=headers,
        json={"messageType": "text", "content": "记住我偏好靠窗座位"},
    )
    assert remembered.json()["intent"] == "long_memory_write"

    rag = client.get(
        "/api/v1/chat/rag/search",
        headers=headers,
        params={"q": "提前入住"},
    )
    assert rag.json()["hits"]

    stream = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages/stream",
        headers=headers,
        json={"messageType": "text", "content": "推荐酒店"},
    )
    assert "event: done" in stream.text
```

- [ ] **Step 2: 运行测试确认失败**

Run: `DB_HOST=127.0.0.1 DB_PORT=3308 DB_USER=root DB_PASSWORD= DB_NAME=travel uv run pytest tests/cs/test_phase2_acceptance.py -v`
Expected: FAIL，`cs_traces` 无记录或模型字段为空。

- [ ] **Step 3: 实现轨迹与文档**

- `MySqlTraceRepository.record` 写 `cs_traces`：`trace_id=make_no("TR")`、`step='chat_turn'`、`status_code`、`model_code`、`model_name=model_code`、`memory_refs=json.dumps([...])`、`rag_refs=json.dumps([...])`、`latency_ms`。
- `ChatService` 记录本轮开始时间；成功保存后调用 `traces.record`；异常路径至少记录 `status_code='failed'`（可选）。
- 更新 `ASSISTANT_MODULE_ADDENDUM.md` 实现状态为“Phase 2 后端已实现”。
- 更新交付清单和测试报告：新增接口、测试数量、验证命令、已知限制（真实模型/向量检索仍为 Phase 3）。

- [ ] **Step 4: 运行全量验证**

Run:
```bash
DB_HOST=127.0.0.1 DB_PORT=3308 DB_USER=root DB_PASSWORD= DB_NAME=travel uv run pytest tests/cs -v
uv run ruff check customer_service tests/cs
uv run pyright customer_service
node app/frontend/mock.test.js
```
Expected: 全部通过；记录实际测试数量。

- [ ] **Step 5: 提交**

```bash
git add customer_service tests/cs docs/prd/ASSISTANT_MODULE_ADDENDUM.md docs/deliverables
git commit -m "feat(cs): add phase 2 traces, acceptance tests, and docs"
```

---

## Execution Handoff

按用户已确认的“继续”与之前的分步执行方式，本计划采用 **Native / executing-plans** 在当前会话逐任务执行；每个任务独立测试并提交。全部任务完成后做一次全分支代码审查，再询问是否合并/推送。

**Plan complete and saved to `docs/superpowers/plans/2026-12-10-customer-service-phase2-assistant.md`.**
