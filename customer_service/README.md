# 智能客服服务（Phase 1 + Phase 2）

服务提供可运行、可测试的智能客服闭环：

- 独立 FastAPI 服务，默认端口 `8001`
- 会话创建、列表、详情、历史消息、当前流程状态
- 非流式与 SSE 流式对话接口
- 订单状态查询任务流程（多轮收集订单号）
- 模型注册表与模型选择（`cs_models`）
- 短期记忆（最近消息 + 摘要）与长期记忆（`cs_memories`，按用户隔离）
- 数据库驱动的自定义工具注册与调用（local/mock/http）
- RAG：FAQ/知识库召回、来源引用、无命中兜底
- 确定性 `MockLLMClient`，不依赖外部 LLM
- 客服自有数据使用 `cs_` 前缀表，与 travel-data 共用 MySQL
- 通过 HTTP 调用 travel-data 的业务接口

详细需求见 [`docs/prd/INTELLIGENT_CUSTOMER_SERVICE_PRD_V1.md`](../docs/prd/INTELLIGENT_CUSTOMER_SERVICE_PRD_V1.md)。
Phase 2 补充见 [`docs/prd/ASSISTANT_MODULE_ADDENDUM.md`](../docs/prd/ASSISTANT_MODULE_ADDENDUM.md)。
实施计划见 [`docs/superpowers/plans/2026-12-09-customer-service-foundation.md`](../docs/superpowers/plans/2026-12-09-customer-service-foundation.md)
与 [`docs/superpowers/plans/2026-12-10-customer-service-phase2-assistant.md`](../docs/superpowers/plans/2026-12-10-customer-service-phase2-assistant.md)。

## 启动顺序

1. 启动 MySQL，并确保 `travel` 数据库已按 travel-data 的 `sql/travel.sql` 初始化。
2. 配置 `.env`（可参考根目录 `.env.example`）：

```dotenv
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your-password
DB_NAME=travel

CS_APP_PORT=8001
TRAVEL_DATA_BASE_URL=http://127.0.0.1:8000/api/v1
LLM_MOCK=true
```

3. 安装依赖并初始化/迁移客服表（含 Phase 2 表和种子数据）：

```bash
uv sync
uv run python -m customer_service.init_db
```

`init_db` 可重复执行：会创建 `cs_models`、`cs_memories`、`cs_tool_definitions`，补齐 `cs_sessions.model_code` 与轨迹列，并写入演示模型、工具、FAQ/知识库种子。

4. 启动 travel-data 服务（端口 8000）：

```bash
uv run -m app.main
```

5. 启动客服服务（端口 8001）：

```bash
uv run uvicorn customer_service.main:app --host 0.0.0.0 --port 8001
```

Swagger UI：`http://127.0.0.1:8001/docs`

## 接口

| 接口 | 方法 | 说明 |
| --- | --- | --- |
| `/health` | GET | 健康检查 |
| `/api/v1/chat/sessions` | POST | 创建会话（可选 `modelCode`） |
| `/api/v1/chat/sessions` | GET | 当前用户会话列表 |
| `/api/v1/chat/sessions/{sessionId}` | GET | 会话详情 |
| `/api/v1/chat/sessions/{sessionId}/messages` | GET | 历史消息 |
| `/api/v1/chat/sessions/{sessionId}/state` | GET | 当前活动/挂起流程与槽位 |
| `/api/v1/chat/sessions/{sessionId}/messages` | POST | 发送消息（非流式） |
| `/api/v1/chat/sessions/{sessionId}/messages/stream` | POST | 发送消息（SSE 流式） |
| `/api/v1/chat/models` | GET | 查询启用模型列表 |
| `/api/v1/chat/memories` | GET/POST | 查询/新增本人长期记忆 |
| `/api/v1/chat/memories/{memoryId}` | DELETE | 删除本人长期记忆 |
| `/api/v1/chat/tools` | GET | 查询启用工具 |
| `/api/v1/chat/rag/search` | GET | RAG 召回调试（`q`、`topK`） |

所有用户维度接口都需要 `X-User-Id: <users.id>` 请求头。

## 示例对话

```bash
curl -X POST http://127.0.0.1:8001/api/v1/chat/sessions \
  -H "X-User-Id: 1"

curl -X POST http://127.0.0.1:8001/api/v1/chat/sessions/1/messages \
  -H "X-User-Id: 1" \
  -H "Content-Type: application/json" \
  -d '{"messageType":"text","content":"帮我查订单"}'

curl -X POST http://127.0.0.1:8001/api/v1/chat/sessions/1/messages \
  -H "X-User-Id: 1" \
  -H "Content-Type: application/json" \
  -d '{"messageType":"text","content":"ORD0000000001"}'
```

也支持订单业务对象：

```json
{
  "messageType": "business_object",
  "objectType": "order",
  "payload": {"orderNo": "ORD0000000001"}
}
```

## 测试

```bash
uv run pytest tests/cs -v
```

测试要求：

- MySQL 中已有 `travel` 数据库、`users` 表及至少两个可用用户；
- 使用 `X-User-Id` 演示身份；
- `LLM_MOCK=true`，不调用外部 LLM；
- 接口测试使用 `httpx.MockTransport` 模拟 travel-data，不要求 travel-data 服务运行。

## 当前范围与限制

Phase 1 + Phase 2 已实现：会话、订单状态、模型选择、短期/长期记忆、SSE、工具注册与调用、RAG、轨迹。

以下能力仍属于 Phase 3 或后续增强：

- 产品咨询、按日期查行程、退款、工单的完整业务流程
- 真实 LLM 适配器（Anthropic/OpenAI-compatible）与向量检索
- 客服/运营工作台、FAQ/知识库在线维护页面
- 演示页面 `/demo`、演示夹具 `demo_fixtures.json`
- 登录、RBAC；当前仍使用 `X-User-Id` 演示身份
- 多 worker 部署下的分布式会话锁
