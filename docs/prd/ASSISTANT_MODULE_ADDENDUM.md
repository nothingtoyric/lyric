# 智能助手模块需求补充说明（Addendum）

## 版本与定位

| 项目 | 内容 |
| --- | --- |
| 文档名称 | 智能助手模块需求补充说明 |
| 版本 | V1.0 |
| 编制日期 | 2026-12-10 |
| 上级文档 | [`INTELLIGENT_CUSTOMER_SERVICE_PRD_V1.md`](./INTELLIGENT_CUSTOMER_SERVICE_PRD_V1.md) |
| 定位 | 在已批准的智能客服 PRD 基础上，补充“模型选择、短期/长期记忆、流式输出、自定义工具调用、RAG”五项能力，作为 Phase 2 的需求依据 |
| 实现状态 | Phase 1 已实现会话、订单查询状态机、非流式接口与 Mock LLM；Phase 2 后端已实现模型选择、短期/长期记忆、SSE、工具注册与 RAG；前端 Mock 保留交互演示 |

---

## 1. 背景与目标

Phase 1 已经完成“旅客侧订单状态查询”的最小闭环。为了让智能助手具备可演示、可扩展的完整能力，新增以下目标：

1. 用户只能从系统已配置的模型列表中选择模型，避免任意模型名导致不可控调用。
2. 智能助手具备短期记忆（当前会话上下文）和长期记忆（跨会话用户偏好/事实）。
3. 回复支持 SSE 流式输出。
4. 支持注册和调用自定义外部工具。
5. 支持 RAG：从 FAQ/知识库检索内容并带引用回答。

---

## 2. 功能需求

### 2.1 模型列表与选择

#### 2.1.1 模型注册表

- 系统维护一个模型注册表 `cs_models`，字段至少包括：
  - `model_code`：模型编码，唯一；
  - `model_name`：展示名称；
  - `provider`：供应商类型（如 `openai-compatible`、`anthropic`、`mock`）；
  - `model_id`：供应商侧的模型 ID；
  - `capabilities`：能力标签（`chat`、`reasoning`、`vision`、`streaming`）；
  - `status_code`：`active` / `inactive`；
  - `sort_order`：列表排序；
  - `config_payload`：供应商配置引用（不得存明文密钥）。
- 只有 `status_code = active` 的模型出现在可选列表中。
- 模型列表由管理员/配置文件维护，V2 不提供在线增删改页面。

#### 2.1.2 模型列表接口

- `GET /api/v1/chat/models`：返回当前可选模型列表。
- 响应字段：`modelCode`、`modelName`、`provider`、`capabilities`、`isDefault`。
- 未登录/缺少 `X-User-Id` 返回 401。

#### 2.1.3 会话绑定模型

- 创建会话时允许传 `modelCode`；不传则使用默认模型。
- 服务端校验 `modelCode` 必须存在于启用模型列表；非法值返回 400 `VALIDATION_ERROR`。
- 会话创建后，模型编码持久化在 `cs_sessions.model_code`。
- 同一会话内不允许切换到未配置或停用的模型；切换模型需新建会话（或显式重新绑定，Phase 2 可选）。
- 模型选择不改变系统提示词的安全边界；停用模型后，已有会话的新消息返回 409/400 并提示重新选择。

#### 2.1.4 验收要点

- 模型下拉框只展示启用列表。
- 传入不存在的 `modelCode` 被拒绝。
- 会话消息的 trace 记录实际使用的 `model_code`。

### 2.2 短期记忆

- 短期记忆 = 当前会话内最近若干轮消息 + 当前活动流程/槽位。
- 默认上下文窗口：最近 20 条消息；超出后可使用会话摘要（Phase 2）。
- 每次请求构建上下文时包含：
  - 系统提示词；
  - 当前活动流程、步骤、槽位；
  - 最近 N 条消息；
  - 最近工具结果摘要。
- 短期记忆必须与会话绑定，不能跨会话混用。
- 会话历史持久化到 `cs_messages`；服务重启后可恢复。

### 2.3 长期记忆

- 长期记忆 = 跨会话保留的用户偏好、事实、常用信息（如“偏好靠窗座位”“常住上海”“会员等级”）。
- 新增 `cs_memories` 表：
  - `id`、`user_id`、`memory_type`（preference/fact/profile）、`memory_key`、`memory_value`、`source_session_id`、`confidence`、`status_code`、`created_at`、`updated_at`。
- 写入方式：
  - 用户显式说“记住……”时写入；
  - 系统从对话中抽取候选记忆，必要时征求用户确认；
  - 用户可查看、删除自己的长期记忆。
- 读取方式：
  - 每轮对话按 `user_id` 检索相关记忆（关键词/主题/最近使用）；
  - 将匹配记忆注入上下文，并在调试面板显示“使用了哪些记忆”；
  - 不允许把其他用户的记忆注入。
- 隐私：
  - 长期记忆默认仅对本人可见；
  - 支持删除；
  - 日志中脱敏；
  - 不记录密码、完整证件号等敏感信息。

> Phase 2 实现说明：已支持显式“记住……”写入、查看、删除和按用户检索注入；系统自动抽取候选记忆并征求确认的增强流程列入 Phase 3。

### 2.4 流式输出

- 新增 `POST /api/v1/chat/sessions/{sessionId}/messages/stream`，返回 `text/event-stream`。
- 事件类型与 Phase 1 PRD 一致：`session`、`intent`、`flow`、`tool_call`、`tool_result`、`delta`、`done`、`error`。
- 要求：
  - 首 token p95 ≤ 3s；
  - 每个 `delta` 包含文本片段；
  - 工具调用事件用于调试面板；
  - 工具失败时发送 `error` 并结束，不输出编造的业务事实；
  - 客户端断开时停止生成，记录 trace；
  - 流式结束后落库完整 assistant 消息与流程状态。
- 非流式接口继续保留，便于测试和降级。

### 2.5 自定义外部工具

- 新增工具注册表 `cs_tool_definitions`（或配置文件）：
  - `tool_code`、`tool_name`、`description`、`input_schema`、`handler_type`、`endpoint`、`timeout_ms`、`status_code`。
- 工具类型：
  - HTTP 工具（调用 travel-data 或外部 API）；
  - 本地工具（客服系统自有查询/写入）；
  - Mock 工具（演示环境）。
- 工具调用约束：
  - 只允许调用注册且启用的工具；
  - 参数必须通过 JSON Schema 校验；
  - 超时、重试和错误映射统一由工具层处理；
  - 工具调用写入 `cs_traces`；
  - 涉及写操作的工具（退款、工单）必须二次确认和幂等。

### 2.6 RAG 知识检索

- 复用/扩展 Phase 1 的 `cs_faq_entries`、`cs_knowledge_chunks`。
- 检索流程：
  1. 用户问题 → 关键词/全文召回候选；
  2. LLM 相关性筛选/重排；
  3. 相关度阈值判断；
  4. 构建带来源的上下文；
  5. LLM 生成回答并标注引用。
- 要求：
  - 无可靠匹配时不得强行作答，应澄清或引导提交工单；
  - 回答中展示来源标题/分类；
  - 支持运营维护 FAQ/知识库（Phase 2 管理接口/页面）；
  - 检索策略可插拔，后续可接入向量检索。
- 新增 `GET /api/v1/chat/rag/search` 调试接口（可选，用于演示页展示召回结果）。

---

## 3. 数据模型补充

| 表 | 用途 | 关键字段 |
| --- | --- | --- |
| `cs_models` | 模型注册表 | `model_code`、`model_name`、`provider`、`model_id`、`capabilities`、`status_code`、`sort_order` |
| `cs_memories` | 长期记忆 | `user_id`、`memory_type`、`memory_key`、`memory_value`、`source_session_id`、`confidence`、`status_code` |
| `cs_tool_definitions` | 工具注册表 | `tool_code`、`tool_name`、`description`、`input_schema`、`handler_type`、`endpoint`、`timeout_ms`、`status_code` |
| `cs_sessions` | 增加模型绑定 | 新增 `model_code` |
| `cs_traces` | 已有 | 增加 `model_code`、`memory_refs`、`rag_refs`（JSON） |

---

## 4. 接口补充

| 接口 | 方法 | 说明 |
| --- | --- | --- |
| `/api/v1/chat/models` | GET | 查询启用模型列表 |
| `/api/v1/chat/sessions` | POST | 请求体新增 `modelCode` |
| `/api/v1/chat/sessions/{sessionId}/messages/stream` | POST | SSE 流式对话 |
| `/api/v1/chat/memories` | GET | 查询本人长期记忆 |
| `/api/v1/chat/memories` | POST | 新增/更新长期记忆 |
| `/api/v1/chat/memories/{memoryId}` | DELETE | 删除本人长期记忆 |
| `/api/v1/chat/tools` | GET | 查询启用工具列表（演示/调试） |
| `/api/v1/chat/rag/search` | GET | RAG 召回调试接口 |

---

## 5. 验收标准

| 编号 | 场景 | 预期结果 |
| --- | --- | --- |
| AC-A01 | 打开模型选择 | 只展示系统配置的启用模型，不能输入任意模型名 |
| AC-A02 | 创建会话时传非法 `modelCode` | 返回 400，会话不创建 |
| AC-A03 | 同一会话连续两轮 | 第二轮使用第一轮上下文；超出窗口时保留摘要 |
| AC-A04 | 用户说“记住我偏好靠窗座位” | 写入长期记忆，下轮对话可检索并注入 |
| AC-A05 | 删除长期记忆 | 后续对话不再使用该记忆 |
| AC-A06 | 发送消息并选择流式 | SSE 依次返回 session/intent/flow/delta/done，首 token ≤3s |
| AC-A07 | 工具调用成功/失败 | 成功返回结构化结果；失败给出可理解提示，不编造数据 |
| AC-A08 | RAG 命中/未命中 | 命中时回答带来源；未命中时澄清或转工单 |
| AC-A09 | 跨用户记忆 | 用户 A 不能读取/使用用户 B 的长期记忆 |
| AC-A10 | 模型停用 | 已有会话新消息被拒绝或要求重新选择模型 |

---

## 6. 分期与范围

- Phase 1（已完成）：会话、订单状态查询、非流式、Mock LLM。
- Phase 2（已完成）：模型列表与绑定、短期/长期记忆、SSE 流式输出、工具注册与调用、RAG 检索与引用、对话轨迹。
- Phase 3：客服工作台、运营知识库管理、真实模型接入、向量检索、生产化。

> 说明：`customer_service` 已按本补充说明实现 Phase 2 后端；前端 Mock 继续用于离线演示。真实供应商模型、向量索引与工作台仍属于 Phase 3。
