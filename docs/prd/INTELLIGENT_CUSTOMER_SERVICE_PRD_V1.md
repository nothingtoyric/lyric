# 旅游智能客服系统 PRD V1.0

## 基于混合 LLM + 状态机的多轮对话系统

### 文档信息

| 项目 | 内容 |
| --- | --- |
| 文档名称 | 旅游智能客服系统 PRD V1.0 |
| 版本号 | V1.0（自动审核修订版） |
| 文档状态 | 已审核通过（2026-12-09） |
| 编制日期 | 2026-12-09 |
| 适用项目 | travel-data 仓库内新增 `customer_service` 服务 |
| 需求依据 | 《旅游-需求说明.md》第 1–8 章 |
| 数据依赖 | 现有 travel-data 业务数据服务（README 中的 39 个接口） |
| 变更说明 | 本 PRD 取代 `docs/prd/PROJECT_PRD_V2.md`（RBAC 专项）作为当前项目的产品需求文档；RBAC PRD 仅保留为历史技术文档，不属于本期范围 |

### 版本记录

| 版本 | 日期 | 变更摘要 | 状态 |
| --- | --- | --- | --- |
| V1.0-draft1 | 2026-12-09 | 首次编制：完整覆盖需求说明第 1–8 章，确定混合 LLM + 状态机方案、同仓库独立服务、旅客侧 + 工单范围 | 自动审核完成 |
| V1.0 | 2026-12-09 | 根据自动审核修订：补齐产品查询缺参处理、按日期查行程、控制信号与意图优先级、退款幂等、状态机持久化、业务对象协议、集成契约、演示夹具和验收用例 | 已审核通过 |

### 自动审核修订说明

独立审查者以“拿到文档后制定实施方案”的视角检查后，主要修订如下：

1. **产品咨询缺参**：明确不默认日期；缺少城市、日期、出发/到达地时逐项追问；AC-01/02/03 改为多轮验收。
2. **按日期查行程**：新增 `travel_info_by_date` 意图与流程，覆盖需求 4.3 的“下周一我有啥出行安排？”。
3. **控制信号**：LLM 输出新增 `controlAction`（确认/拒绝/取消/恢复/新任务/跳过可选槽位），并定义活动流程中的意图优先级。
4. **退款幂等**：新增客服侧幂等键与超时对账流程；明确 travel-data 没有 `refundType` 字段，退款类型由客服系统保存。
5. **状态机持久化**：明确 `status_code` 与 `step_code` 的映射，增加 `flow_state_id`、`prompt_version`、`idempotency_key` 等字段，定义服务重启时的恢复策略。
6. **业务对象协议**：统一 `messageType` / `objectType` / `payload`，补充 order/product/traveler 三种对象的 schema 和归属校验。
7. **进度查询**：新增退款进度查询、工单进度查询意图与流程，兑现 PRD 中的相关承诺。
8. **客服/运营口径**：明确 V1 工单是人工兜底入口，不实现工作台和内容管理；需求 2.2/2.3/6.2 的覆盖范围写入 1.4。
9. **集成契约**：补充订单号分页匹配、退款列表无订单过滤、订单明细快照字段、直辖市层级、`X-User-Id` 错误映射等已知差异。
10. **演示夹具**：新增可复现的演示数据脚本要求，验收不再依赖固定的 `ORD20240501010`/G527。
11. **验收补齐**：增加并发、SSE 错误、幂等、性能、安全、提示注入、多挂起流程等验收用例。

### 关键决策摘要

| 决策 | 结论 |
| --- | --- |
| 项目范围 | 完整实现《旅游-需求说明.md》第 1–8 章的功能与非功能要求 |
| 角色范围 | 旅客侧完整对话能力 + 工单提交/查询；客服/运营仅保留角色定义，不实现工作台和内容管理；工单是人工兜底入口 |
| 对话引擎 | 混合方案：LLM 负责意图识别、槽位抽取、回复生成、闲聊；状态机负责任务流程、槽位校验、工具调用、流程切换和控制信号 |
| 工程边界 | 同一仓库新增独立 `customer_service` FastAPI 服务，通过 HTTP 调用现有 travel-data 接口；客服系统自有表放在同一 MySQL |
| 数据访问 | 业务数据优先通过 travel-data HTTP 接口；仅对 `areas`、`orders`、`order_items` 做只读查询，用于城市参考、按日期查行程和订单快照；不写业务表 |
| 会话持久化 | MySQL；新增 `cs_` 前缀表 |
| 知识库/FAQ | MySQL 结构化 FAQ + 知识库分块，关键词/全文检索 + LLM 相关性筛选；V1 不引入独立向量库，检索策略可插拔 |
| 身份识别 | 演示环境沿用 `X-User-Id` 请求头；不做登录与 RBAC |
| 产品查询缺参 | 不默认日期；缺少城市/日期/出发到达地时逐项追问 |
| 演示数据 | 新增可复现的演示夹具脚本，验收使用夹具 ID/数据，不硬编码示例订单号 |
| RBAC | 不在本期范围 |

---

## 1. 背景与目标

### 1.1 项目背景

在线旅游平台面向旅客、供应商和运营团队提供酒店预订、景区门票、机票/火车票/汽车票、接送服务等一站式出行支撑能力，覆盖产品搜索、预订下单、支付交易、出行服务、售后处理等完整业务链路。随着业务规模扩大，旅客在产品咨询、订单查询、出行信息确认、售后处理等方面的服务请求量持续增长，需要一套智能客服系统承载高频服务场景。

当前仓库 `travel-data` 已实现旅游业务数据服务，包含酒店、景点、交通、接送、用户、营销、订单、支付、退款等数据模型与 39 个业务接口。本期不重做这些业务数据能力，而是在其之上新增智能客服系统。

### 1.2 产品目标

构建面向在线旅游行业的智能客服系统，支持：

1. 自动识别旅客咨询意图，提供酒店咨询、景区咨询、交通票务咨询、订单查询、出行信息查询等问答能力。
2. 支持退款申请、工单提交等需要多轮引导的任务型对话。
3. 在多轮对话中持续收集和利用上下文信息（旅客身份、订单号、出行日期等）。
4. 所有对话状态可持久化，支持会话恢复和历史回溯。
5. 支持非流式响应和 SSE 流式响应。
6. 支持文本消息和业务对象消息。
7. 在无法准确判断意图时主动澄清，而不是给出错误回复。
8. 对话处理过程可追踪、可观测，任务流程可配置扩展。

### 1.3 与 travel-data 的关系

```
┌─────────────────────────────┐        HTTP         ┌──────────────────────────────┐
│  customer_service 服务      │ ──────────────────> │  travel-data 数据服务         │
│  - 对话/意图/状态机          │                     │  - 酒店/景点/交通/接送        │
│  - 会话/工单/FAQ/知识库      │                     │  - 用户/营销/订单/支付/退款    │
│  - LLM 适配/检索/演示页      │                     │  - 现有 39 个接口             │
└──────────────┬──────────────┘                     └──────────────┬───────────────┘
               │                                                    │
               └──────────────────────┬─────────────────────────────┘
                                      ▼
                              MySQL `travel` 数据库
                      travel-data 业务表 + cs_ 前缀客服表
```

- 客服系统通过 HTTP 调用 travel-data 现有接口获取实时业务数据。
- 客服系统不直接修改 travel-data 的业务表。
- **只读参考查询例外**：客服服务与 travel-data 共用 MySQL，允许对以下表执行只读查询：
  - `areas`：城市/地区参考数据同步到 `cs_area_refs`；
  - `orders`、`order_items`：按出行日期查询本人行程、读取订单明细快照。
  这些查询不得写入业务表，也不得替代 travel-data 的业务规则。
- 演示环境通过 `X-User-Id` 请求头传递旅客身份；客服系统在用户维度的查询中透传该请求头。

### 1.4 本期范围边界

**纳入本期**

- 信息检索：实时业务数据、FAQ、知识库。
- 任务型对话：订单状态查询、出行信息查询（按订单号 / 按日期）、退款申请、工单提交、退款进度查询、工单进度查询。
- 对话管控：槽位收集、上下文保持、流程切换、流程恢复、流程取消、控制信号。
- 闲聊兜底与意图澄清。
- 会话创建、历史查询、状态查询、持久化与恢复。
- 文本消息、业务对象消息。
- 非流式 JSON 响应、SSE 流式响应。
- 工单提交与旅客侧工单查询。
- FAQ/知识库种子数据与检索。
- 前端调试/演示页面。
- 可观测性、异常降级、流程配置扩展。
- 可复现的演示数据夹具。

**不纳入本期**

- 客服工作台：工单分配、人工接手、工单处理状态流转、客服回复。
- 运营后台：FAQ/知识库/服务流程的在线增删改管理界面。
- 登录、账号、RBAC、权限控制。
- 对 travel-data 业务表的写入或业务规则修改。
- 生产级高可用、集群、消息队列、分布式缓存。
- 多租户、组织/地区隔离。
- 对供应商侧的功能。

**需求 2.2 / 2.3 / 6.2 的覆盖口径**

| 需求条目 | V1 覆盖方式 |
| --- | --- |
| 2.2 客服人员承接人工兜底 | 旅客可提交工单，工单作为人工兜底入口；V1 不实现客服工作台和实时人工接手 |
| 2.3 运营维护知识库/FAQ/流程 | V1 通过种子数据维护；不实现在线内容管理 |
| 6.2 工单处理过程日志与审计 | V1 记录工单创建、状态和对话轨迹；客服处理过程留待后续版本 |
| “转人工”话术 | 统一改为“提交工单，由人工后续处理”，不承诺实时人工接手 |

---

## 2. 用户角色与典型场景

### 2.1 用户角色

| 角色 | 本期定位 | 系统能力 |
| --- | --- | --- |
| 旅客 | 核心服务对象 | 通过对话咨询产品、查询订单与出行信息、申请退款、提交/查询工单、查询 FAQ/知识库 |
| 客服人员 | 角色定义保留 | V1 不实现工作台；工单创建后进入 `submitted` 状态，留给后续人工处理 |
| 运营人员 | 角色定义保留 | V1 不实现在线内容管理；FAQ/知识库通过种子数据维护 |

### 2.2 典型业务场景

| 场景 | 示例 | 系统行为 |
| --- | --- | --- |
| 产品咨询 | “三亚有哪些五星级度假酒店？” | 追问入住/离店日期，解析城市/星级，调用酒店搜索，返回列表与引导 |
| 交通咨询 | “G1 这趟高铁什么时候出发？” | 追问出发/到达城市和日期，调用火车搜索，返回出发时间与席位价格 |
| 订单查询 | “帮我查下订单 <订单号>” | 提取订单号，查询订单状态、支付情况、产品信息 |
| 出行信息 | “我的订单 <订单号> 具体哪天入住？” | 查询订单明细、出行时间、入住/离店、出行人信息 |
| 按日期查行程 | “下周一我有啥出行安排？” | 解析日期，查询该日期的本人订单明细，返回行程概要 |
| 退款申请 | “我要退款” | 多轮收集订单号、明细、退款类型/金额、原因，调用退款接口，返回结果 |
| 退款进度 | “我的退款到哪一步了？” | 查询本人退款申请/退款记录，返回状态与时间 |
| 工单提交 | “酒店房间和预订描述不一样，我要投诉” | 收集工单类型、关联订单号、问题描述，创建工单并返回编号与处理预期 |
| 工单进度 | “我的工单处理得怎么样了？” | 查询本人工单列表/详情，返回状态与预期时间 |
| FAQ/政策 | “酒店可以提前入住吗？” | 检索 FAQ/知识库并基于匹配内容回答 |
| 闲聊 | “你好呀” | 自然回复并引导回业务场景 |

---

## 3. 总体方案

### 3.1 架构原则

1. **LLM 与状态机分工明确**：LLM 不做业务流程的最终决策，状态机是流程状态、槽位和工具调用的唯一权威。
2. **业务数据以 travel-data 为准**：回复中的订单、价格、库存、退款状态必须来自工具结果或只读查询，不允许 LLM 编造。
3. **会话状态可持久化**：每个会话的活动流程、挂起流程、槽位和消息都落库，服务重启后可恢复。
4. **流程可配置扩展**：新增任务流程通过流程配置和工具适配完成，不修改对话核心代码。
5. **可测试**：提供 mock LLM 模式，使用确定性规则/固定输出测试状态机和工具调用。

### 3.2 混合对话引擎

| 环节 | 负责方 | 说明 |
| --- | --- | --- |
| 意图识别 | LLM 为主，规则兜底 | LLM 输出候选意图、置信度和控制信号；低置信度或多意图时澄清；LLM 不可用时使用关键词规则 |
| 槽位抽取 | LLM 为主，规则兜底 | LLM 从用户输入和业务对象消息中抽取槽位；状态机校验必填、类型和业务合法性 |
| 流程决策 | 状态机 | 根据意图、活动流程、控制信号和缺失槽位决定下一步：追问、确认、调用工具、完成、切换、恢复、取消 |
| 工具调用 | 状态机 | 状态机调用 travel-data 或客服自有工具；LLM 不直接执行工具 |
| 回复生成 | LLM + 模板兜底 | 工具结果、FAQ/知识库片段、流程状态作为上下文；LLM 生成自然语言；失败时使用模板 |
| 闲聊 | LLM | 自然回复，并在合适时机引导回业务 |
| 澄清 | 状态机 + LLM | 状态机检测歧义/缺失，LLM 生成澄清问句 |

### 3.3 服务与运行方式

| 项 | 约定 |
| --- | --- |
| 代码位置 | 同仓库新增 `customer_service/` 包 |
| 服务进程 | 独立 FastAPI 服务，默认端口 `8001` |
| 数据服务地址 | `TRAVEL_DATA_BASE_URL`，默认 `http://127.0.0.1:8000/api/v1` |
| 数据库 | 复用现有 MySQL `travel` 数据库；新增 `cs_` 前缀表 |
| 前端演示页 | 由客服服务提供静态页面，默认 `/demo` |
| 启动顺序 | 先启动 travel-data（8000），再启动 customer_service（8001） |
| 环境配置 | `.env` 或环境变量；不提交真实密钥 |

### 3.4 LLM 适配层

- 通过统一适配接口调用 LLM，业务代码不绑定具体供应商。
- 支持 Anthropic-compatible 与 OpenAI-compatible 两类接口；供应商、Base URL、API Key、模型名均由环境变量配置。
- 若使用 Anthropic Claude，参考模型为 `claude-opus-5-5`，启用自适应思考（adaptive thinking）并使用流式输出；具体模型以部署配置为准。
- 若使用项目环境已有的兼容端点（如 DeepSeek），通过同一适配层配置 Base URL、模型和密钥。
- 必须提供 `LLM_MOCK=true` 模式：使用确定性意图/槽位规则和模板回复，不调用外部 LLM，用于自动化测试、离线演示和 LLM 故障降级。

---

## 4. 功能需求

### 4.1 信息检索

#### 4.1.1 实时业务数据检索

系统应能查询 travel-data 的实时业务数据，并以自然语言组织回复：

| 数据域 | travel-data 接口 | 客服系统用途 |
| --- | --- | --- |
| 酒店 | `GET /hotels`、`GET /hotels/{id}`、`GET /hotels/{id}/room-types` | 酒店列表、详情、房型与价格 |
| 景点 | `GET /scenic-spots`、`GET /scenic-spots/{id}`、`GET /scenic-spots/{id}/ticket-types` | 景点列表、详情、票种与价格 |
| 机票 | `GET /flights/search`、`GET /flights/{departureId}` | 航班搜索、舱位与价格 |
| 火车票 | `GET /trains/search`、`GET /trains/{departureId}` | 车次搜索、席位与价格 |
| 汽车票 | `GET /buses/search`、`GET /buses/{departureId}` | 班次搜索、座位与价格 |
| 接送 | `GET /transfers`、`GET /transfers/{serviceId}`、`GET /transfers/{serviceId}/pricing` | 服务列表、详情、区域定价 |
| 订单 | `GET /orders`、`GET /orders/{orderId}` | 订单状态、金额、明细、出行信息、支付记录 |
| 退款 | `GET /refund-requests`、`GET /refund-requests/{id}`、`GET /orders/{orderId}/refund-records` | 退款进度与退款记录 |

要求：

1. 查询结果必须来自 travel-data 实时接口或本节允许的只读查询，不使用过期的本地业务缓存。
2. 回复中不得编造价格、库存、订单状态、退款状态等事实字段。
3. 当接口返回空结果时，应明确告知未找到，并给出调整建议（如更换城市、日期或关键词）。
4. 当接口返回错误时，应转换为用户可理解的提示，不直接暴露内部错误堆栈。
5. 查询结果中的敏感信息（证件号、手机号等）按最小必要原则展示或脱敏。
6. **产品查询缺参处理**：酒店/景点/交通/接送接口都有必填的城市、日期或出发/到达地参数。用户未提供时，系统必须逐项追问，不得默认日期或城市：
   - 酒店：追问城市、入住日期、离店日期；用户说“住一晚”时按入住日期 +1 天计算离店日期并复述确认。
   - 景点：追问城市/景点所在城市、游玩日期。
   - 机票/火车/汽车：追问出发城市、到达城市、出发日期。
   - 接送：追问服务城市、服务日期、上下车区域（如需）。
   - 若用户给出的是 POI 名称（如“西湖”）而不是城市，先澄清城市（如“请问是杭州西湖吗？”），再走城市解析。
7. **列表展示**：默认返回前 5 条，支持“查看更多”；排序依据需可解释（相关度、价格或时间），并在回复中说明。

#### 4.1.2 FAQ 检索

- 支持按用户问题检索 FAQ 条目，返回最匹配的问题、答案和分类。
- FAQ 匹配应支持关键词、同义词和常见表达；V1 使用 MySQL 关键词/全文检索 + LLM 相关性筛选。
- 无匹配时明确告知，并引导用户换一种问法或提交工单。
- 命中 FAQ 时，回复应尽量基于 FAQ 原文，不扩写未提供的政策细节。

#### 4.1.3 知识库检索

- 支持从平台规则、使用指南等知识库分块中检索相关内容。
- V1 使用 MySQL 关键词/全文检索召回候选分块，再由 LLM 判断相关性并组织回答。
- 回复应注明内容来源（文档标题/分类），便于追溯。
- 无可靠匹配时不得强行作答；应澄清、给出通用建议或引导提交工单。
- 检索策略应可插拔：后续可替换为向量检索/重排序，不改变对话流程。

#### 4.1.4 检索结果组织

- 列表类结果默认返回前 5 条，用户可要求“查看更多”。
- 每条结果包含名称、关键属性、价格区间/库存状态（如适用）和可继续追问的提示。
- 结果过多时，按相关度/价格/评分等可解释规则排序，并在回复中说明排序依据。
- 结果中的名称、价格、时间等字段必须与工具返回一致。

### 4.2 任务型对话

#### 4.2.1 订单状态查询

**目标**：收集订单号，查询并返回订单状态、支付情况、预订产品信息。

**槽位**

| 槽位 | 必填 | 说明 |
| --- | --- | --- |
| `orderNo` | 是 | 订单号，支持用户直接输入或从业务对象消息提取 |
| `userId` | 是 | 当前会话绑定的旅客 ID，来自 `X-User-Id`，不由用户口述覆盖 |

**流程**

1. 识别订单查询意图。
2. 若缺少 `orderNo`，追问“请提供订单号”。
3. 通过 travel-data 查询当前用户的订单：
   - V1 通过 `GET /orders` 分页检索并匹配 `orderNo`（见 7.5 集成约束）。
   - 找到后调用 `GET /orders/{orderId}` 获取详情。
4. 返回订单状态、支付状态、订单类型、商品名称、金额、下单时间。
5. 若订单不存在，提示核对订单号；连续 2 次未找到时建议提交工单。
6. 若查询到多个同号订单（理论上不应发生），要求用户确认。

**回复示例**

> 订单 <订单号> 当前状态为“已支付”，支付金额 899.00 元，预订产品为“三亚海棠湾某酒店·豪华海景房”，入住日期 2025-05-01。需要我帮你查看出行信息或申请退款吗？

#### 4.2.2 出行信息查询（按订单号 / 按日期）

**目标**：查询某订单或某日期的出行日期、行程安排、入住/出游/出发信息、旅客信息。

**模式一：按订单号查询**

槽位：`orderNo`（必填）、`userId`（会话绑定）。

流程：

1. 识别出行信息意图；若上下文中已有订单号，先确认“是否查询订单 <订单号> 的出行信息？”。
2. 查询订单详情，提取订单明细快照中的：
   - 产品名称、产品类型；
   - `travelTime` / `travelEndTime`（酒店为入住/离店时间，其他产品为出行时间/结束时间，可能为空）；
   - 出行人姓名（按最小必要展示）；
   - 订单明细状态。
3. 按订单类型组织回复：
   - 酒店：酒店/房型名称、入住日期、离店日期、入住人；
   - 机票/火车/汽车：产品名称、出发时间、出行人；
   - 景点：票种名称、游玩日期、出行人；
   - 接送：服务名称、服务时间、出行人。
4. 订单明细快照不包含到达时间、酒店地址等字段时，不承诺返回这些字段；用户继续追问时，转入产品咨询流程或说明当前订单快照不包含该信息。
5. 若订单未支付或已取消，明确说明状态并给出建议。

**模式二：按日期查询本人行程**

槽位：`travelDate`（必填，支持“今天/明天/下周一”等自然语言解析）、`userId`。

流程：

1. 识别“按日期查行程”意图（如“下周一我有啥出行安排？”）。
2. 解析日期；无法解析时追问具体日期。
3. 通过只读查询检索当前用户在该日期有出行安排的订单明细：
   - 通用条件：`orders.user_id = 当前用户`；
   - 酒店：`travelDate` 落在 `DATE(order_items.travel_time)` 与 `DATE(order_items.travel_end_time)` 之间（含首尾）；若 `travel_end_time` 为空，则按 `DATE(order_items.travel_time) = travelDate` 匹配；
   - 其他产品：`DATE(order_items.travel_time) = travelDate`；
   - 返回订单号、产品名称、产品类型、出行时间、明细状态、出行人姓名。
4. 按订单分组返回行程概要；多个订单时按出行时间排序。
5. 无结果时明确告知“当天没有出行安排”，并询问是否查询其他日期。
6. 只展示订单快照字段，不额外调用产品详情接口。

**只读查询说明**

- 按日期查行程使用客服服务对 `orders`、`order_items` 的只读查询，因为 travel-data 现有 `GET /orders` 不支持按出行日期过滤。
- 查询不得修改业务表；不返回订单明细之外的用户数据。
- 后续如 travel-data 增加出行日期过滤接口，可替换此只读查询。

**回复示例**

> 下周一（2025-05-05）你有 1 个出行安排：订单 <订单号>，三亚海棠湾某酒店，入住 2025-05-05，离店 2025-05-07，入住人张三。

#### 4.2.3 退款申请

**目标**：收集订单号、退款类型/金额、退款原因，创建退款申请并返回处理结果。

**槽位**

| 槽位 | 必填 | 说明 |
| --- | --- | --- |
| `orderNo` | 是 | 订单号 |
| `orderItemId` | 是 | 退款对应的订单明细；由系统查询订单详情后让用户选择 |
| `refundType` | 是 | `full`（全额退该明细）或 `partial`（部分退款） |
| `requestedAmount` | 条件必填 | `partial` 时必填，必须大于 0 且不超过剩余可退金额 |
| `reason` | 是 | 退款原因，自由文本 |
| `userId` | 是 | 会话绑定用户 |

**流程**

1. 识别退款意图；说明退款需要核对订单信息。
2. 收集订单号并查询订单详情。
3. 若订单有多个可退明细，列出明细（产品名称、金额、状态）让用户选择。
4. 收集退款类型：
   - `full`：按该明细剩余可退金额计算；
   - `partial`：追问退款金额，校验不超过剩余可退金额。
5. 收集退款原因。
6. 向用户复述退款信息并请求确认。
7. 使用幂等键提交客服侧 `cs_refund_actions`，再调用 travel-data `POST /orders/{orderId}/items/{itemId}/refund-requests`，提交 `requestedAmount` 和 `reason`。
8. 返回退款申请编号、申请金额、状态（`pending`）和处理预期。
9. 若 travel-data 返回冲突（明细状态不允许、存在进行中的退款、金额超限），转换为明确提示，并允许用户修改或取消。

**退款类型与金额规则**

- 全额退款：`requestedAmount = 明细销售金额 - 已成功退款金额`。
- 部分退款：用户输入金额；系统校验 `0 < requestedAmount <= 剩余可退金额`。
- `refundType` 是客服侧概念；travel-data 的退款申请表没有 `refundType` 字段，客服系统在 `cs_refund_actions` 中保存。
- 退款原因由客服系统保存；travel-data 当前接口接收原因但不单独落库，因此 `cs_refund_actions` 是原因的权威记录。
- 退款提交成功后，默认状态为 `pending`；客服系统可查询 travel-data 的退款申请/退款记录展示进度。

**幂等与超时对账**

1. 客服侧为每次退款提交生成幂等键（建议 `sessionId + messageId + orderItemId`），写入 `cs_refund_actions.idempotency_key`（唯一）。
2. 提交前检查幂等键：已存在成功记录则直接返回原结果；已存在进行中记录则提示“正在提交，请稍候”。
3. travel-data 退款 POST 不自动重试。若调用超时：
   - 先通过 `GET /refund-requests` 分页查询当前用户的退款申请，按 `orderId`/`orderItemId`/金额/时间窗口匹配是否已创建；
   - 找到则记录为成功并返回；
   - 找不到则标记 `unknown`，提示用户“提交结果待确认，可稍后查询退款进度”，不得直接重试造成重复申请。
4. 同一幂等键不同参数重复使用返回 409 `CONFLICT`。

**回复示例**

> 已为你提交退款申请：订单 <订单号>，明细“豪华海景房”，退款金额 899.00 元，原因“行程变更”。退款申请编号 <退款编号>，当前状态“待处理”，预计 1–3 个工作日内处理。需要我帮你查询退款进度吗？

#### 4.2.4 工单提交与进度查询

**目标**：收集工单类型、关联订单号、问题描述，创建工单并返回工单编号与处理预期；支持旅客查询工单进度。

**槽位**

| 槽位 | 必填 | 说明 |
| --- | --- | --- |
| `workOrderType` | 是 | `after_sales`（售后）、`complaint`（投诉）、`refund`（退款） |
| `orderNo` | 条件必填 | 售后、退款类型必填；投诉类型可选 |
| `description` | 是 | 问题描述，至少 5 个字符 |
| `userId` | 是 | 会话绑定用户 |

**提交流程**

1. 识别工单意图，判断工单类型；无法判断时让用户选择。
2. 售后/退款类型收集订单号；投诉类型可询问“是否关联订单”，允许无订单。
3. 若提供订单号，验证订单属于当前用户；不存在时提示核对。
4. 收集问题描述；过短时追问更多细节。
5. 复述工单信息并请求确认。
6. 创建 `cs_work_orders` 记录，生成工单编号（如 `WO` + 日期 + 序号），状态 `submitted`。
7. 返回工单编号、工单类型、关联订单号、处理预期时间（默认 24 小时，可配置）。
8. 同一幂等键重复提交返回原工单；同一幂等键不同参数返回 409。

**进度查询流程**

1. 识别工单进度意图。
2. 若提供工单号，查询该工单；否则查询当前用户最近的工单列表。
3. 返回工单编号、类型、状态、创建时间、处理预期时间。
4. 无工单时明确告知，并询问是否需要提交新工单。
5. V1 工单状态只读，不提供客服处理流转；状态停留在 `submitted`。

**人工兜底说明**

- V1 的“人工兜底”通过工单实现：系统创建工单后由人工后续处理。
- 不承诺实时人工接手或客服在线回复；相关话术统一为“提交工单，由人工后续处理”。

#### 4.2.5 退款进度查询

**目标**：查询本人退款申请/退款记录的状态和进度。

**槽位**：`refundRequestNo`（可选）、`orderNo`（可选）；两者至少一个，或查询当前用户最近的退款列表。

**流程**

1. 识别退款进度意图。
2. 若提供退款申请编号，调用 `GET /refund-requests` 分页匹配或 `GET /refund-requests/{id}`（如已有 ID）。
3. 若提供订单号，先解析订单，再查询该订单的退款记录。
4. 返回退款申请编号、订单号、金额、状态、申请时间、处理时间。
5. 无记录时明确告知，并询问是否需要发起退款或提交工单。

#### 4.2.6 任务流程通用规则

1. 每个流程定义必填槽位、可选槽位、追问顺序、确认节点、工具调用和成功/失败回复。
2. 一次只追问一个缺失槽位，避免连续抛出多个问题。
3. 用户可以在任意阶段补充多个槽位，系统应一次性抽取并更新。
4. 用户修改已提供槽位时，以最新值为准；涉及金额/订单等关键槽位修改后需重新确认。
5. 流程结束、取消或失败后，清理活动流程状态；保留消息历史和可追溯记录。
6. 任何工具调用前必须通过槽位校验；工具调用参数必须来自用户输入、业务对象或工具结果，不得由 LLM 凭空生成。

### 4.3 对话管控

#### 4.3.1 槽位收集

- 状态机维护每个流程的槽位状态：`missing`、`collected`、`confirmed`。
- LLM 每轮从用户输入中抽取槽位；状态机做类型、格式和业务校验。
- 缺失必填槽位时，按预定义顺序追问。
- 抽取结果与已有槽位冲突时，以用户最新明确表达为准，并复述确认。
- 业务对象消息可以直接填充槽位（如用户发送订单对象 → `orderNo`）。

#### 4.3.2 上下文保持

- 会话消息、槽位、活动流程、挂起流程持久化到 MySQL。
- LLM 上下文包含：系统提示、当前流程与槽位、最近 N 条消息（默认 20 条）、相关 FAQ/知识库片段、最近工具结果摘要。
- 超出窗口的历史通过会话摘要或仅保留最近消息处理；摘要不得替代持久化历史。
- 不同会话之间严格隔离，不能混用上下文。

#### 4.3.3 流程切换

- 当前有活动流程时，用户发起新任务：
  1. 将当前流程状态置为 `suspended`，记录挂起顺序；
  2. 创建/激活新流程；
  3. 明确告知用户“已暂存当前任务，先处理新任务”。
- 同一时间每个会话最多一个 `active` 流程；允许多个 `suspended` 流程。
- 切换不得丢失已收集槽位。

#### 4.3.4 流程恢复

- 新流程完成或取消后，若存在挂起流程，提示用户“刚才的 X 任务还没完成，是否继续？”。
- 用户确认继续或说“继续/回到刚才”时，恢复最近挂起的流程（栈顶），恢复其槽位和步骤。
- 用户拒绝恢复时，挂起流程保持挂起，可后续显式恢复。
- 恢复时若槽位已过期或业务状态变化（如订单已退款），需重新校验并提示。

#### 4.3.5 流程取消

- 用户明确表示取消当前任务时：
  1. 将活动流程状态置为 `cancelled`；
  2. 清理该流程的临时槽位；
  3. 明确确认“已取消当前任务”；
  4. 不自动恢复挂起流程，除非用户明确要求。
- 取消操作必须记录在会话消息和追踪记录中。
- 已提交的业务操作（如退款申请、工单）不能被“取消对话”撤销，需明确告知用户。

#### 4.3.6 流程状态机

| 状态 | 说明 | 允许的下一步 |
| --- | --- | --- |
| `idle` | 无活动流程 | 识别意图、创建流程、闲聊 |
| `collecting_slots` | 正在收集槽位 | 追问、更新槽位、取消、切换 |
| `awaiting_confirmation` | 等待用户确认关键信息 | 确认、拒绝/修改、取消 |
| `executing` | 正在调用工具 | 等待工具结果；超时重试/失败提示 |
| `interrupted` | 执行中断（服务重启/超时） | 对账、重试、失败提示 |
| `completed` | 流程完成 | 恢复挂起流程、开始新流程、闲聊 |
| `cancelled` | 流程取消 | 恢复挂起流程、开始新流程、闲聊 |
| `suspended` | 流程挂起 | 被恢复、保持挂起 |

#### 4.3.7 控制信号与意图优先级

LLM 输出除意图和槽位外，还必须输出 `controlAction`：

| controlAction | 含义 | 状态机行为 |
| --- | --- | --- |
| `none` | 普通业务输入 | 按意图/槽位处理 |
| `confirm` | 确认当前待确认信息 | `awaiting_confirmation` → `executing` |
| `reject` | 拒绝/修改待确认信息 | 返回 `collecting_slots`，保留槽位供修改 |
| `cancel` | 取消当前任务 | 活动流程 → `cancelled` |
| `resume` | 恢复挂起任务 | 恢复栈顶 `suspended` 流程 |
| `new_task` | 明确发起新任务 | 挂起当前流程，创建新流程 |
| `skip_optional` | 跳过可选槽位 | 继续下一必填/执行 |

意图优先级规则：

1. 活动流程为 `awaiting_confirmation` 时，优先识别 `confirm` / `reject` / `cancel`；只有明确的新任务表达才切换，否则视为对当前确认的回复。
2. 活动流程为 `collecting_slots` 时，先尝试用输入填充槽位；若输入是明确的新任务且无法作为槽位值，才切换；歧义时澄清。
3. 活动流程为 `executing` 时，不接受新任务或取消改变状态；返回“正在处理中，请稍候”，待当前工具完成后再处理取消/切换请求。
4. 无活动流程时，按意图清单正常路由。
5. `flow_cancel` / `flow_resume` / `new_task` 等元意图优先于普通业务意图；但确认/拒绝只在 `awaiting_confirmation` 状态下生效。
6. 若 LLM 给出的 `controlAction` 与状态机状态不匹配（如在 `collecting_slots` 收到 `confirm`），状态机忽略该控制信号并追问缺失槽位。

#### 4.3.8 状态持久化映射

- `cs_flow_states.status_code` 持久化高层状态：`active`、`suspended`、`completed`、`cancelled`。
- `cs_flow_states.step_code` 持久化引擎子状态：`collecting_slots`、`awaiting_confirmation`、`executing`、`interrupted`、`completed`、`cancelled`。
- `cs_messages.flow_state_id` 关联具体流程实例，便于回溯。
- 服务重启后：
  - `collecting_slots`：恢复槽位并继续追问。
  - `awaiting_confirmation`：恢复并重新发送确认提示。
  - `executing`：标记为 `interrupted`；下一次用户消息时先说明“上次操作可能未完成”，退款场景先对账，再决定重试或失败。
  - `suspended`：保留在挂起栈，等待用户恢复。
- 流程实例 ID、step、prompt 版本写入 `cs_traces`。

### 4.4 闲聊兜底

- 当输入不属于明确业务意图时，给出自然、友好的闲聊回复。
- 闲聊回复应简短，并在合适时机引导回业务场景，例如：
  > 我可以帮你查酒店、景点、机票、火车票、汽车票、接送服务，也可以查订单、看出行安排、申请退款或提交工单。你想先了解哪一项？
- 不得在闲聊中编造业务政策、价格或订单信息。
- 涉及敏感内容或超出客服范围的问题，应礼貌说明并引导提交工单，由人工后续处理。

### 4.5 意图澄清

出现以下情况时，系统应主动澄清而不是直接回答：

| 场景 | 处理 |
| --- | --- |
| 输入同时匹配多个意图 | 列出 2–3 个候选意图让用户选择 |
| 输入过于模糊 | 询问用户具体想咨询产品、查订单、退款还是提交工单 |
| 当前任务缺少关键信息 | 追问缺失槽位 |
| 用户输入与当前任务上下文冲突 | 复述冲突点，请用户确认以哪个为准 |
| 订单号/城市/日期等实体不唯一 | 列出候选项让用户选择 |
| LLM 置信度低于阈值 | 使用规则兜底；仍无法判断时澄清 |
| 工具返回多个匹配结果 | 列出前几个结果，请用户选择 |
| 产品查询缺少必填城市/日期 | 逐项追问，不默认日期 |
| POI/景点名无法唯一映射城市 | 询问具体城市 |

澄清问句应具体、可操作，避免“请再说一遍”这类无信息量的追问。

### 4.6 消息处理

#### 4.6.1 文本消息

- 接收用户文本，长度限制默认 2000 字符；超长返回明确提示。
- 支持中英文混合、数字、订单号、日期、城市名、车次号等。
- 对空消息、纯空白、纯表情等做容错处理。

#### 4.6.2 业务对象消息

统一请求协议：

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `messageType` | 是 | `text` 或 `business_object` |
| `objectType` | business_object 时必填 | `order`、`product`、`traveler` |
| `payload` | business_object 时必填 | 对象数据 |

**order 对象**

```json
{"orderNo": "ORD0000000001", "orderId": 123}
```

- `orderNo` 必填；`orderId` 可选。
- 服务端通过 travel-data 校验订单属于当前用户。
- 空闲状态收到订单对象：直接发起订单查询流程（或询问“是否查询该订单？”）。
- 活动流程缺少订单号时：填充 `orderNo` 槽位。

**product 对象**

```json
{"productType": "hotel", "productId": 456, "name": "某酒店"}
```

- `productType` 必填；`productId`/`name` 可选。
- 产品对象用于上下文补充，不直接创建订单。
- 空闲状态收到产品对象：询问用户想了解产品详情、价格还是其他信息；不要自动下单。

**traveler 对象**

```json
{"travelerId": 789, "name": "张三"}
```

- 字段可选，但至少一个。
- 用于槽位/上下文补充，不信任前端传入的归属；如涉及 travelerId，通过 `GET /me/travelers` 校验属于当前用户。
- 当前流程没有消费 traveler 对象的场景时，仅存入上下文并告知用户已记录。

**通用要求**

- 业务对象消息仍需经过归属校验和参数校验。
- 非法对象类型/字段返回 400 `VALIDATION_ERROR`。
- 业务对象不得替代用户确认；退款/工单仍需要显式确认。

### 4.7 响应模式

#### 4.7.1 非流式响应

一次性返回完整回复和调试信息：

```json
{
  "messageId": 1001,
  "sessionId": 2001,
  "reply": "订单 <订单号> 当前状态为“已支付”……",
  "intent": "order_status_query",
  "confidence": 0.93,
  "flow": {
    "flowStateId": 3001,
    "flowCode": "order_status",
    "status": "completed",
    "slots": {"orderNo": "<订单号>"}
  },
  "toolResults": [
    {"tool": "find_order_by_no", "status": "success"}
  ],
  "sessionState": {
    "activeFlow": null,
    "suspendedFlows": []
  }
}
```

#### 4.7.2 流式响应（SSE）

- 通过 `text/event-stream` 逐字返回回复内容。
- 事件类型：

| 事件 | 说明 |
| --- | --- |
| `session` | 会话与消息 ID |
| `intent` | 识别到的意图与置信度（调试信息） |
| `flow` | 流程状态/槽位变化 |
| `tool_call` | 工具调用开始（调试信息） |
| `tool_result` | 工具调用结果摘要（调试信息） |
| `delta` | 回复文本增量 |
| `done` | 最终消息、流程状态和统计 |
| `error` | 错误码与用户可读提示 |

- 正常事件顺序：`session` → `intent` → `flow` →（`tool_call` → `tool_result`）→ `delta`* → `done`。
- 工具错误时：`session` → `intent` → `flow` → `tool_call` → `error` → 结束；不输出半截业务事实。
- `done` 包含 `messageId`、`flowStateId`、`flowStatus`、`usage`（可选 token 统计）。
- 用户可见内容只依赖 `delta`；调试面板可展示 `intent`、`flow`、`tool_call`、`tool_result`。
- 客户端断开连接时，服务端停止生成；已生成的部分消息可选择保留为 `partial` 或丢弃，需在实现中明确并记录 trace。

### 4.8 会话管理

#### 4.8.1 创建会话

- 旅客可创建新会话；每个会话绑定当前 `X-User-Id`。
- 返回 `sessionId`、`sessionNo`、创建时间。
- 同一用户可有多个会话；不同会话的历史和状态互相隔离。

#### 4.8.2 会话历史

- 支持分页查询会话的历史消息。
- 返回角色、消息类型、内容、意图、流程、时间等。
- 支持按时间顺序或倒序查询；默认倒序（最新在前），前端可反转显示。

#### 4.8.3 会话状态

- 返回活动流程、挂起流程、各流程槽位、当前步骤、最后活动时间。
- 会话恢复后，前端可据此展示“继续未完成任务”。

#### 4.8.4 持久化与恢复

- 会话、消息、流程状态、槽位全部落库。
- 服务重启后，已持久化的会话可继续使用，历史可查询。
- 会话状态更新与消息写入必须在同一事务中完成，避免“有消息无状态”或“有状态无消息”。
- 同一会话的并发消息请求必须串行化或使用乐观锁，防止状态覆盖。
- `executing` 中断的流程在恢复时按 4.3.8 处理，不假设工具已成功。

### 4.9 工单

#### 4.9.1 创建工单

- 支持对话内创建和独立接口创建。
- 工单字段：工单类型、关联订单号（条件必填）、问题描述、用户 ID、创建时间、处理预期时间。
- 工单编号唯一，格式建议 `WO` + 日期 + 序号。
- 创建成功后返回工单编号、类型、状态、处理预期。
- 支持幂等键，避免网络重试导致重复工单；同一幂等键不同参数返回 409。

#### 4.9.2 查询工单

- 旅客可查询自己的工单列表和详情。
- 支持按状态、类型、时间筛选和分页。
- V1 工单状态只读，不提供客服处理流转。

### 4.10 演示页面

- 由客服服务提供静态演示页面，默认路径 `/demo`。
- 功能：
  - 输入/选择当前演示用户 ID；
  - 创建、切换会话；
  - 聊天窗口，支持流式/非流式切换；
  - 显示意图、流程、槽位、工具调用等调试信息；
  - 支持发送文本消息和模拟订单/产品/出行人业务对象；
  - 展示会话历史与恢复入口。
- 页面仅用于调试/演示，不追求生产级 UI；使用原生 HTML/CSS/JS 即可。

---

## 5. 对话流程与状态机设计

### 5.1 意图清单

| 意图编码 | 名称 | 说明 | 对应流程 |
| --- | --- | --- | --- |
| `product_inquiry` | 产品咨询 | 酒店/景点/机票/火车票/汽车票/接送咨询 | 产品咨询流程 |
| `order_status_query` | 订单状态查询 | 查询订单状态、支付、产品 | 订单查询流程 |
| `travel_info_query` | 出行信息查询 | 按订单号查询出行日期、行程、旅客信息 | 出行信息流程 |
| `travel_info_by_date` | 按日期查行程 | 查询某日期的本人出行安排 | 按日期查行程流程 |
| `refund_request` | 退款申请 | 发起订单明细退款 | 退款流程 |
| `refund_status_query` | 退款进度查询 | 查询退款申请/退款记录状态 | 退款进度流程 |
| `work_order_submit` | 工单提交 | 售后/投诉/退款工单 | 工单流程 |
| `work_order_query` | 工单进度查询 | 查询本人工单状态 | 工单查询流程 |
| `faq_query` | FAQ/政策咨询 | 退改政策、预订规则、出行须知 | FAQ 检索 |
| `knowledge_query` | 知识库咨询 | 平台规则、使用指南 | 知识库检索 |
| `chit_chat` | 闲聊 | 问候、感谢、无关话题 | 闲聊回复 |
| `flow_cancel` | 取消当前任务 | 用户明确取消 | 状态机控制 |
| `flow_resume` | 恢复挂起任务 | 用户要求继续之前的任务 | 状态机控制 |
| `unknown` | 无法识别 | 置信度不足或输入模糊 | 澄清 |

意图识别输出必须包含 `intent`、`confidence`、`controlAction` 和可选 `slots`。当 `confidence < 0.60` 或前两名意图置信度差小于 0.10 时，进入澄清而不是直接执行。

### 5.2 产品咨询流程

**槽位**

| 槽位 | 必填 | 说明 |
| --- | --- | --- |
| `productType` | 是 | `hotel`、`scenic`、`flight`、`train`、`bus`、`transfer` |
| `cityName` / `areaId` | 视产品类型 | 酒店/景点/接送需要城市；机票/火车/汽车需要出发/到达城市 |
| `date` / `checkInDate` / `checkOutDate` | 视产品类型 | 酒店需要入住/离店；交通需要出发日期；景点需要游玩日期 |
| `keyword` | 否 | 酒店名、景点名、车次号、航班号等 |
| `selectedProductId` | 否 | 用户选择的具体产品/班次 |

**流程**

1. 识别产品类型；无法判断时让用户选择产品类型。
2. 解析城市名称并映射到 `areaId`（见 5.6 城市解析）；缺少城市时追问。
3. 收集日期；缺少时追问，不默认日期：
   - 酒店：入住、离店；用户说“住一晚”时计算离店日期并复述。
   - 景点：游玩日期。
   - 交通：出发日期。
   - 接送：服务日期。
4. 调用对应 travel-data 搜索接口。
5. 返回前 5 条结果，包含名称、关键属性、价格/时间、ID。
6. 用户选择某个结果时，调用详情接口返回详细信息。
7. 用户提出“换一批/更便宜/五星级”等筛选时，更新槽位并重新搜索。
8. 用户转向其他任务时，按流程切换规则处理。

### 5.3 槽位校验规则

| 槽位 | 校验 |
| --- | --- |
| `orderNo` | 非空、长度范围内；必须能匹配当前用户订单 |
| `cityName` | 能映射到唯一城市级地区；多个候选时澄清 |
| `date` | `YYYY-MM-DD` 或自然语言解析为合法日期；不得早于当前日期（政策允许的除外） |
| `checkInDate` / `checkOutDate` | 入住早于离店；至少 1 晚 |
| `requestedAmount` | 大于 0，不超过剩余可退金额，保留两位小数 |
| `workOrderType` | 枚举值之一 |
| `description` | 去除首尾空白后至少 5 个字符 |
| `refundType` | `full` 或 `partial` |

### 5.4 LLM 输出契约

LLM 每轮必须返回结构化 JSON（或可解析的等价结构），字段如下：

```json
{
  "intent": "order_status_query",
  "confidence": 0.92,
  "controlAction": "none",
  "slots": {
    "orderNo": "ORD0000000001"
  },
  "clarification": null
}
```

要求：

1. 输出必须通过 JSON Schema/Pydantic 校验；失败时重试一次，仍失败则使用规则兜底。
2. `controlAction` 必须为 4.3.7 定义的枚举值之一。
3. LLM 不得直接输出工具调用结果或编造业务数据。
4. LLM 不得修改状态机已有的流程状态；只能提供意图、控制信号和槽位。
5. 澄清问句可由 LLM 生成，但必须符合当前流程的候选范围。
6. 回复生成阶段，LLM 接收工具结果/FAQ 片段/流程状态，输出自然语言；关键事实字段必须来自上下文。

### 5.5 工具清单

| 工具 | 用途 | 数据来源 |
| --- | --- | --- |
| `resolve_city` | 城市名 → `areaId` | `cs_area_refs` |
| `search_hotels` | 酒店搜索 | travel-data `GET /hotels` |
| `get_hotel_detail` | 酒店详情 | travel-data `GET /hotels/{id}` |
| `list_hotel_room_types` | 酒店房型 | travel-data `GET /hotels/{id}/room-types` |
| `search_scenic_spots` | 景点搜索 | travel-data `GET /scenic-spots` |
| `get_scenic_detail` | 景点详情 | travel-data `GET /scenic-spots/{id}` |
| `list_scenic_ticket_types` | 景点票种 | travel-data `GET /scenic-spots/{id}/ticket-types` |
| `search_flights` | 航班搜索 | travel-data `GET /flights/search` |
| `get_flight_detail` | 航班详情 | travel-data `GET /flights/{departureId}` |
| `search_trains` | 火车搜索 | travel-data `GET /trains/search` |
| `get_train_detail` | 火车详情 | travel-data `GET /trains/{departureId}` |
| `search_buses` | 汽车搜索 | travel-data `GET /buses/search` |
| `get_bus_detail` | 汽车详情 | travel-data `GET /buses/{departureId}` |
| `list_transfers` | 接送服务搜索 | travel-data `GET /transfers` |
| `get_transfer_detail` | 接送服务详情 | travel-data `GET /transfers/{serviceId}` |
| `get_transfer_pricing` | 接送价格 | travel-data `GET /transfers/{serviceId}/pricing` |
| `find_order_by_no` | 订单号 → 订单 ID | travel-data `GET /orders` 分页匹配 |
| `get_order_detail` | 订单详情 | travel-data `GET /orders/{orderId}` |
| `find_itineraries_by_date` | 按日期查本人行程 | 只读查询 `orders`、`order_items` |
| `list_refund_requests` | 退款进度 | travel-data `GET /refund-requests` |
| `get_refund_request` | 退款详情 | travel-data `GET /refund-requests/{id}` |
| `get_order_refund_records` | 订单退款记录 | travel-data `GET /orders/{orderId}/refund-records` |
| `create_refund_request` | 创建退款 | travel-data `POST /orders/{orderId}/items/{itemId}/refund-requests` |
| `create_work_order` | 创建工单 | `cs_work_orders` |
| `list_work_orders` | 工单列表 | `cs_work_orders` |
| `get_work_order` | 工单详情 | `cs_work_orders` |
| `search_faq` | FAQ 检索 | `cs_faq_entries` |
| `search_knowledge` | 知识库检索 | `cs_knowledge_chunks` |

工具调用要求：

- 所有工具参数必须有明确 schema 和校验。
- travel-data 调用超时默认 3 秒；GET 可重试 1 次，POST 退款不自动重试。
- 工具返回错误时，状态机决定重试、澄清或失败提示，LLM 不自行决定。
- 工具调用轨迹写入 `cs_traces`。
- 订单明细只读查询必须限定当前用户，不返回其他用户数据。

### 5.6 城市解析

- 新增 `cs_area_refs` 表，从 travel-data 的 `areas` 表同步省/市/区县参考数据（至少城市级 `level=2`）。
- 支持按城市名、全称、常见别名匹配；匹配到多个城市时让用户选择。
- 城市解析结果缓存于 `cs_area_refs`，不每次调用 travel-data。
- 同步脚本可重复执行，保证数据更新。
- **直辖市处理**：北京、上海、天津、重庆等省级直辖市的 `level=2` 记录可能是“市辖区”，`level=1` 才是市名。`cs_area_refs` 需要保存 `parent_area_id` 和别名，使“上海/北京”能映射到对应的 `level=2` 区域；匹配规则优先使用产品数据实际引用的 `area_id`。
- POI/景点名（如“西湖”）不能直接当作城市；先澄清城市，再解析。
- 现有 `areas` 数据可通过只读查询或同步脚本读取，不修改。

### 5.7 上下文与提示词策略

- 系统提示词包含：角色定位、业务边界、不得编造、工具结果优先、隐私要求、输出格式。
- 每轮上下文包含：
  - 当前活动流程、步骤、槽位；
  - 挂起流程摘要；
  - 最近 20 条消息；
  - 本轮检索到的 FAQ/知识库片段（最多 5 条）；
  - 最近工具结果的结构化摘要。
- 不在提示词中放入完整会话历史或全量数据库数据，控制 token 成本。
- 提示词版本号写入 `cs_traces.prompt_version`，便于回溯。

### 5.8 异常与降级

| 异常 | 处理 |
| --- | --- |
| LLM 超时/限流 | 重试 1 次；仍失败则使用规则兜底（关键词意图 + 正则槽位 + 模板回复），并记录 `llm_fallback` |
| LLM 输出非法 JSON | 重试 1 次（带纠正提示）；仍失败则规则兜底 |
| travel-data 超时 | 返回“查询超时，请稍后重试”；不编造结果 |
| travel-data 4xx | 转换业务错误提示；订单不存在时引导核对订单号 |
| travel-data 5xx | 返回“服务暂时不可用”，记录 trace，可重试一次 |
| 退款 POST 超时 | 不自动重试；先查询该用户的退款申请对账；无法判断时提示用户稍后查询，标记 `unknown` |
| 会话状态保存失败 | 返回错误并记录日志；不得在状态未保存时声称已更新流程 |
| 并发同会话请求 | 返回 409 或串行处理；不得覆盖已有状态 |
| 服务重启时 executing | 标记 `interrupted`；下次交互先说明并视情况对账/重试 |

---

## 6. 数据模型

### 6.1 新增表清单

所有客服系统表使用 `cs_` 前缀，位于同一 MySQL `travel` 数据库。

| 表 | 用途 |
| --- | --- |
| `cs_sessions` | 会话主表 |
| `cs_messages` | 会话消息 |
| `cs_flow_states` | 流程状态与槽位 |
| `cs_work_orders` | 工单 |
| `cs_refund_actions` | 退款申请追溯（类型、原因、结果、幂等） |
| `cs_faq_entries` | FAQ 条目 |
| `cs_knowledge_chunks` | 知识库分块 |
| `cs_area_refs` | 城市/地区参考数据 |
| `cs_traces` | 对话处理轨迹 |

### 6.2 表结构

#### 6.2.1 `cs_sessions`

| 字段 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| `id` | bigint | 主键、自增 | 会话 ID |
| `session_no` | varchar(40) | 唯一、非空 | 会话编号 |
| `user_id` | bigint | 非空、外键 → `users.id` | 旅客 ID |
| `status_code` | varchar(20) | 非空 | `active`、`closed` |
| `created_at` | datetime | 非空 | 创建时间 |
| `updated_at` | datetime | 非空 | 更新时间 |
| `last_activity_at` | datetime | 非空 | 最后活动时间 |

索引：`(user_id, last_activity_at)`、`(status_code)`。

#### 6.2.2 `cs_messages`

| 字段 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| `id` | bigint | 主键、自增 | 消息 ID |
| `session_id` | bigint | 非空、外键 → `cs_sessions.id` | 会话 |
| `flow_state_id` | bigint | 可空、外键 → `cs_flow_states.id` | 关联流程实例 |
| `role` | varchar(20) | 非空 | `user`、`assistant`、`system`、`tool` |
| `message_type` | varchar(20) | 非空 | `text`、`business_object`、`event` |
| `content` | text | 可空 | 文本内容 |
| `payload` | json | 可空 | 业务对象/结构化数据 |
| `intent_code` | varchar(50) | 可空 | 识别意图 |
| `confidence` | decimal(5,4) | 可空 | 置信度 |
| `flow_code` | varchar(50) | 可空 | 关联流程 |
| `created_at` | datetime | 非空 | 创建时间 |

索引：`(session_id, created_at, id)`、`(flow_state_id)`。

#### 6.2.3 `cs_flow_states`

| 字段 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| `id` | bigint | 主键、自增 | 流程状态 ID |
| `session_id` | bigint | 非空、外键 → `cs_sessions.id` | 会话 |
| `flow_code` | varchar(50) | 非空 | 流程编码 |
| `status_code` | varchar(20) | 非空 | `active`、`suspended`、`completed`、`cancelled` |
| `step_code` | varchar(30) | 非空 | `collecting_slots`、`awaiting_confirmation`、`executing`、`interrupted`、`completed`、`cancelled` |
| `slots` | json | 非空 | 槽位键值 |
| `stack_order` | int | 可空 | 挂起顺序，越大越新 |
| `created_at` | datetime | 非空 | 创建时间 |
| `updated_at` | datetime | 非空 | 更新时间 |

约束：同一会话最多一个 `active` 流程（应用层保证）；`stack_order` 仅对 `suspended` 有效；`status_code` 与 `step_code` 的映射见 4.3.8。

#### 6.2.4 `cs_work_orders`

| 字段 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| `id` | bigint | 主键、自增 | 工单 ID |
| `work_order_no` | varchar(40) | 唯一、非空 | 工单编号 |
| `user_id` | bigint | 非空、外键 → `users.id` | 提交人 |
| `order_no` | varchar(40) | 可空 | 关联订单号 |
| `work_order_type` | varchar(20) | 非空 | `after_sales`、`complaint`、`refund` |
| `description` | text | 非空 | 问题描述 |
| `status_code` | varchar(20) | 非空 | `submitted`、`processing`、`completed`、`cancelled` |
| `expected_at` | datetime | 非空 | 处理预期时间 |
| `idempotency_key` | varchar(64) | 可空、唯一 | 幂等键 |
| `created_at` | datetime | 非空 | 创建时间 |
| `updated_at` | datetime | 非空 | 更新时间 |

索引：`(user_id, created_at)`、`(status_code)`。

#### 6.2.5 `cs_refund_actions`

| 字段 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| `id` | bigint | 主键、自增 | 记录 ID |
| `session_id` | bigint | 非空、外键 → `cs_sessions.id` | 会话 |
| `user_id` | bigint | 非空、外键 → `users.id` | 用户 |
| `order_id` | bigint | 非空 | travel-data 订单 ID |
| `order_item_id` | bigint | 非空 | 订单明细 ID |
| `refund_request_id` | bigint | 可空 | travel-data 退款申请 ID |
| `refund_request_no` | varchar(40) | 可空 | 退款申请编号 |
| `refund_type` | varchar(20) | 非空 | `full`、`partial` |
| `reason` | text | 非空 | 退款原因 |
| `requested_amount` | decimal(12,2) | 非空 | 申请金额 |
| `status_code` | varchar(20) | 非空 | `submitted`、`failed`、`unknown` |
| `idempotency_key` | varchar(64) | 唯一、非空 | 幂等键 |
| `created_at` | datetime | 非空 | 创建时间 |
| `updated_at` | datetime | 非空 | 更新时间 |

#### 6.2.6 `cs_faq_entries`

| 字段 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| `id` | bigint | 主键、自增 | FAQ ID |
| `category` | varchar(50) | 非空 | 分类 |
| `question` | varchar(500) | 非空 | 标准问题 |
| `answer` | text | 非空 | 答案 |
| `keywords` | varchar(500) | 可空 | 关键词，逗号分隔 |
| `status_code` | varchar(20) | 非空 | `active`、`inactive` |
| `created_at` | datetime | 非空 | 创建时间 |
| `updated_at` | datetime | 非空 | 更新时间 |

索引：`(category)`、`(status_code)`；全文索引可选（MySQL ngram）。

#### 6.2.7 `cs_knowledge_chunks`

| 字段 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| `id` | bigint | 主键、自增 | 分块 ID |
| `document_title` | varchar(200) | 非空 | 来源文档标题 |
| `category` | varchar(50) | 非空 | 分类 |
| `content` | text | 非空 | 分块内容 |
| `keywords` | varchar(500) | 可空 | 关键词 |
| `status_code` | varchar(20) | 非空 | `active`、`inactive` |
| `created_at` | datetime | 非空 | 创建时间 |
| `updated_at` | datetime | 非空 | 更新时间 |

#### 6.2.8 `cs_area_refs`

| 字段 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| `id` | bigint | 主键、自增 | 记录 ID |
| `area_id` | bigint | 非空、唯一 | travel-data `areas.id` |
| `parent_area_id` | bigint | 可空 | 父级地区 ID |
| `area_name` | varchar(100) | 非空 | 城市名/区县名 |
| `area_full_name` | varchar(255) | 可空 | 全称 |
| `level` | int | 非空 | 地区层级 |
| `aliases` | varchar(500) | 可空 | 别名，逗号分隔 |
| `status_code` | varchar(20) | 非空 | `active`、`inactive` |

索引：`(area_name)`、`(level)`、`(parent_area_id)`。直辖市映射规则见 5.6。

#### 6.2.9 `cs_traces`

| 字段 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| `id` | bigint | 主键、自增 | 轨迹 ID |
| `trace_id` | varchar(64) | 非空 | 请求链路 ID |
| `session_id` | bigint | 可空 | 会话 |
| `message_id` | bigint | 可空 | 消息 |
| `flow_state_id` | bigint | 可空 | 流程实例 |
| `step` | varchar(50) | 非空 | 步骤：intent、slot、tool、llm、reply、error |
| `intent_code` | varchar(50) | 可空 | 意图 |
| `flow_code` | varchar(50) | 可空 | 流程 |
| `action` | varchar(100) | 可空 | 动作 |
| `tool_name` | varchar(100) | 可空 | 工具 |
| `request_summary` | json | 可空 | 请求摘要（脱敏） |
| `response_summary` | json | 可空 | 响应摘要（脱敏） |
| `model_name` | varchar(100) | 可空 | LLM 模型 |
| `prompt_version` | varchar(50) | 可空 | 提示词版本 |
| `prompt_tokens` | int | 可空 | 输入 token |
| `completion_tokens` | int | 可空 | 输出 token |
| `latency_ms` | int | 可空 | 耗时 |
| `status_code` | varchar(20) | 非空 | `success`、`failure` |
| `error_code` | varchar(60) | 可空 | 错误码 |
| `created_at` | datetime | 非空 | 时间 |

索引：`(trace_id)`、`(session_id, created_at)`、`(step, created_at)`。

### 6.3 种子数据与演示夹具

- `cs_faq_entries`：至少 10 条，覆盖退改政策、预订规则、入住/出行须知、发票、退款时效。
- `cs_knowledge_chunks`：至少 10 条，覆盖平台规则、使用指南、常见问题。
- `cs_area_refs`：从 `areas` 同步城市级数据，包含直辖市映射。
- 工单处理预期默认 24 小时，可通过配置覆盖。
- 种子数据可重复导入，不产生重复记录。
- **演示夹具脚本** `customer_service/seeds/demo_fixtures.py`（或等价脚本）：
  - 从现有 travel-data 生成数据中选取并记录：演示用户 ID、已支付且可退的酒店订单、可查询的景点、火车/航班班次及日期；
  - 将选取结果写入 `customer_service/demo_fixtures.json`，供验收和演示页使用；
  - 若现有数据不满足，可通过客服侧脚本补充最小演示数据，不修改 travel-data 业务表结构；
  - 验收用例使用夹具中的 ID/订单号/车次号占位，不硬编码 `ORD20240501010`、G527 等示例。
- 夹具脚本幂等，可重复执行。

### 6.4 数据保留

| 数据 | 保留策略 |
| --- | --- |
| 会话与消息 | 默认永久保留；可配置归档策略 |
| 流程状态 | 随会话保留 |
| 工单 | 随业务需要保留；V1 不删除 |
| FAQ/知识库 | 长期保留，状态控制生效 |
| 轨迹 | 默认 180 天，可配置清理 |

---

## 7. 接口需求

### 7.1 通用约定

- 客服服务基础路径：`/api/v1`；健康检查 `/health`；演示页 `/demo`。
- 身份：`X-User-Id` 请求头，值为 `users.id`；缺少或非法时返回 401。
- 客服服务启动时/首次请求时可通过 travel-data `GET /me` 校验用户存在；用户不存在时返回 401 `UNAUTHORIZED`，不把 travel-data 的 404 直接透传为“资源不存在”。
- 请求/响应 JSON，字段 camelCase。
- 日期 `YYYY-MM-DD`，日期时间 `YYYY-MM-DD HH:mm:ss`。
- 分页 `pageNo`（默认 1）、`pageSize`（默认 20，最大 100）。
- 错误响应：`{"detail": "...", "errorCode": "..."}`。
- 所有会话/工单查询都按当前 `X-User-Id` 过滤；访问他人资源返回 404。

### 7.2 会话接口

| 接口 | 方法 | 说明 |
| --- | --- | --- |
| `/api/v1/chat/sessions` | POST | 创建会话 |
| `/api/v1/chat/sessions` | GET | 查询当前用户会话列表 |
| `/api/v1/chat/sessions/{sessionId}` | GET | 查询会话详情 |
| `/api/v1/chat/sessions/{sessionId}/messages` | GET | 查询历史消息（分页） |
| `/api/v1/chat/sessions/{sessionId}/state` | GET | 查询当前流程与槽位状态 |
| `/api/v1/chat/sessions/{sessionId}/close` | POST | 关闭会话（可选） |

**创建会话响应示例**

```json
{
  "sessionId": 2001,
  "sessionNo": "S202505010001",
  "statusCode": "active",
  "createdAt": "2025-05-01 10:00:00"
}
```

### 7.3 消息接口

| 接口 | 方法 | 说明 |
| --- | --- | --- |
| `/api/v1/chat/sessions/{sessionId}/messages` | POST | 发送消息，非流式返回 |
| `/api/v1/chat/sessions/{sessionId}/messages/stream` | POST | 发送消息，SSE 流式返回 |

**文本消息请求**

```json
{
  "messageType": "text",
  "content": "帮我查下订单 ORD0000000001"
}
```

**业务对象消息请求**

```json
{
  "messageType": "business_object",
  "objectType": "order",
  "payload": {
    "orderNo": "ORD0000000001"
  }
}
```

**非流式响应示例**

```json
{
  "messageId": 1002,
  "sessionId": 2001,
  "reply": "订单 <订单号> 当前状态为“已支付”……",
  "intent": "order_status_query",
  "confidence": 0.93,
  "flow": {
    "flowStateId": 3001,
    "flowCode": "order_status",
    "status": "completed",
    "slots": {"orderNo": "<订单号>"}
  },
  "toolResults": [{"tool": "find_order_by_no", "status": "success"}],
  "sessionState": {
    "activeFlow": null,
    "suspendedFlows": []
  }
}
```

**SSE 事件示例**

```text
event: session
data: {"sessionId":2001,"messageId":1002}

event: intent
data: {"intent":"order_status_query","confidence":0.93,"controlAction":"none"}

event: flow
data: {"flowStateId":3001,"flowCode":"order_status","status":"executing","slots":{"orderNo":"ORD0000000001"}}

event: tool_call
data: {"tool":"find_order_by_no","status":"started"}

event: tool_result
data: {"tool":"find_order_by_no","status":"success"}

event: delta
data: {"text":"订单 ORD0000000001 "}

event: done
data: {"messageId":1002,"flowStateId":3001,"flowStatus":"completed","usage":{"promptTokens":0,"completionTokens":0}}
```

### 7.4 工单接口

| 接口 | 方法 | 说明 |
| --- | --- | --- |
| `/api/v1/work-orders` | POST | 创建工单 |
| `/api/v1/work-orders` | GET | 查询当前用户工单列表 |
| `/api/v1/work-orders/{workOrderId}` | GET | 查询工单详情 |

**创建请求示例**

```json
{
  "workOrderType": "complaint",
  "orderNo": "ORD0000000001",
  "description": "酒店房间与预订描述不一致",
  "idempotencyKey": "session-2001-msg-1003"
}
```

**创建响应示例**

```json
{
  "workOrderId": 3001,
  "workOrderNo": "WO20250501001",
  "workOrderType": "complaint",
  "orderNo": "ORD0000000001",
  "statusCode": "submitted",
  "expectedAt": "2025-05-02 10:00:00",
  "createdAt": "2025-05-01 10:00:00"
}
```

### 7.5 与 travel-data 的集成约束与已知差异

| 项 | 现状 | V1 处理 |
| --- | --- | --- |
| 订单号过滤 | `GET /orders` 不支持 `orderNo` 过滤 | 使用 `pageSize=100` 分页匹配，最多 10 页/1000 条；超出提示用户提供更准确信息或提交工单 |
| 订单详情字段 | 代码返回 `items[].refundedAmount`、`travelerId`、`travelerName` 等，README 示例未全部列出 | 以代码实际响应为准；README 需同步更新 |
| 退款申请列表过滤 | `GET /refund-requests` 不支持 `orderId`/`orderItemId` 过滤 | 分页匹配订单/明细/金额/时间窗口；用于退款超时对账 |
| 退款状态口径 | README 写“已支付、未完成全额退款”；代码允许 `paid/ticketed/completed` 且支持部分退款 | 以代码实际行为为准；README 需同步 |
| 退款类型 | travel-data 无 `refundType` 字段 | 客服系统 `cs_refund_actions.refund_type` 保存 |
| 退款原因 | travel-data 接口接收但不落库 | 客服系统 `cs_refund_actions.reason` 保存 |
| 订单号格式 | 生成数据为 `ORD` + 序号，不是固定示例 | 订单号按不透明字符串处理；验收使用演示夹具 |
| `X-User-Id` 不存在 | travel-data 返回 404 | 客服服务身份校验时映射为 401 `UNAUTHORIZED` |
| 直辖市层级 | 北京/上海等 `level=2` 可能是市辖区 | `cs_area_refs` 保存 `parent_area_id`/别名；按产品实际引用解析 |
| 产品明细映射 | 订单明细 `productId` 是房型/库存 ID，不是详情接口 ID | 出行信息只返回订单明细快照，不承诺到达时间/酒店地址；产品详情走产品咨询流程 |
| 出行日期查询 | `GET /orders` 不支持按 `travel_time` 过滤 | 客服服务只读查询 `orders`/`order_items`；酒店按入住至离店日期区间匹配，其他产品按出行日期匹配 |
| 城市参考 | 无独立地区查询接口 | `cs_area_refs` 从 `areas` 只读同步 |

其他约束：

- `TRAVEL_DATA_BASE_URL` 可配置，默认 `http://127.0.0.1:8000/api/v1`。
- 用户维度接口透传 `X-User-Id`。
- 产品搜索需要的 `areaId` 由 `cs_area_refs` 解析，不直接暴露给用户。
- 退款接口需要 `orderId` 和 `orderItemId`；客服系统先查询订单详情获取。
- travel-data 的响应字段按现有代码和 README 约定，客服系统不修改其接口。

### 7.6 FAQ/知识库检索接口

| 接口 | 方法 | 说明 |
| --- | --- | --- |
| `/api/v1/faqs/search` | GET | 按关键词检索 FAQ，供调试/演示 |
| `/api/v1/knowledge/search` | GET | 按关键词检索知识库分块，供调试/演示 |

**响应示例**

```json
{
  "list": [
    {
      "sourceType": "faq",
      "sourceId": 1,
      "title": "退款时效",
      "content": "退款一般在 1–3 个工作日内原路退回……",
      "score": 0.87
    }
  ],
  "pageNo": 1,
  "pageSize": 5,
  "total": 1
}
```

### 7.7 错误码

| 错误码 | HTTP 状态 | 说明 |
| --- | --- | --- |
| `VALIDATION_ERROR` | 400 | 参数校验失败 |
| `UNAUTHORIZED` | 401 | 缺少或非法 `X-User-Id`，或用户不存在 |
| `NOT_FOUND` | 404 | 会话/订单/工单不存在或不属于当前用户 |
| `CONFLICT` | 409 | 并发冲突、退款状态冲突、重复工单/幂等键冲突 |
| `RATE_LIMITED` | 429 | 请求频率超限 |
| `LLM_UNAVAILABLE` | 503 | LLM 不可用且规则兜底失败 |
| `TRAVEL_DATA_UNAVAILABLE` | 503 | travel-data 不可用 |
| `INTERNAL_ERROR` | 500 | 未预期错误 |

---

## 8. 非功能需求

### 8.1 可靠性

| 编号 | 要求 |
| --- | --- |
| REL-01 | 单次对话处理失败不得影响其他会话；异常隔离到当前请求 |
| REL-02 | 外部 travel-data 调用设置超时（默认 3s）和异常处理；GET 可重试 1 次 |
| REL-03 | 退款 POST 不自动重试；超时后先查询退款申请状态对账，无法确认时标记 `unknown` |
| REL-04 | 会话状态保存失败时不得声称状态已更新；返回明确错误并记录 |
| REL-05 | 服务重启后，已持久化会话可恢复历史与状态；`executing` 流程标记 `interrupted` |
| REL-06 | 同一会话并发消息请求需串行化或返回 409，防止状态覆盖 |
| REL-07 | 消息写入与流程状态更新在同一事务中完成 |

### 8.2 可观测性

| 编号 | 要求 |
| --- | --- |
| OBS-01 | 每次对话请求生成 `trace_id`，记录意图、控制信号、槽位、流程、工具调用、LLM 调用、回复和耗时 |
| OBS-02 | 关键节点记录结构化日志，包含 requestId/sessionId/messageId，不记录密码、密钥、完整证件号 |
| OBS-03 | 指标：请求量、成功率、LLM 调用耗时/失败率、travel-data 调用耗时/失败率、意图分布、流程完成率 |
| OBS-04 | 工单创建、退款提交、流程切换/取消等关键动作可审计 |
| OBS-05 | 轨迹默认保留 180 天，可配置 |

### 8.3 准确性

| 编号 | 要求 |
| --- | --- |
| ACC-01 | 订单、价格、库存、退款状态等事实字段必须来自工具结果或允许的只读查询，不得由 LLM 编造 |
| ACC-02 | FAQ/知识库回答应基于检索到的内容；无可靠匹配时明确说明并转澄清/工单 |
| ACC-03 | 槽位抽取结果需通过类型、格式和业务校验；校验失败时追问 |
| ACC-04 | 订单号、金额、日期等关键信息在提交退款/工单前必须复述确认 |
| ACC-05 | 检索排序和回复应优先最匹配内容，避免答非所问 |
| ACC-06 | 产品查询缺参时必须追问，不得默认日期或城市 |

### 8.4 可扩展性

| 编号 | 要求 |
| --- | --- |
| EXT-01 | 新增任务流程可通过流程配置（YAML/JSON）和工具适配实现，不修改对话核心代码 |
| EXT-02 | 新增意图类型可配置，不需要改动状态机核心 |
| EXT-03 | 新增业务 API 通过工具适配层接入，统一超时、错误和追踪 |
| EXT-04 | 检索策略可插拔（关键词/全文 → 向量/重排） |
| EXT-05 | LLM 供应商可切换，业务代码不绑定具体厂商 |

### 8.5 性能

| 编号 | 要求 |
| --- | --- |
| PERF-01 | 非流式响应 p95 ≤ 10s（含 LLM 与数据查询） |
| PERF-02 | 流式响应首 token p95 ≤ 3s |
| PERF-03 | travel-data 单次查询 p95 ≤ 1s（不含其自身慢查询） |
| PERF-04 | 会话历史查询 p95 ≤ 500ms（单会话 1000 条消息内） |
| PERF-05 | 工单创建 p95 ≤ 300ms |

**性能验收方法**：使用演示夹具数据和 mock LLM/真实 LLM 两组配置，50 并发持续 5 分钟，记录 p50/p95/p99；PERF-01/02/03 以压测结果为准。

### 8.6 安全与隐私

| 编号 | 要求 |
| --- | --- |
| SEC-01 | 不实现登录/RBAC；`X-User-Id` 仅用于演示身份，生产化需另行设计认证 |
| SEC-02 | 会话、工单、退款记录按用户隔离，不能跨用户读取 |
| SEC-03 | 日志和轨迹中脱敏手机号、证件号、地址等个人信息 |
| SEC-04 | LLM 提示词中加入防提示注入约束；用户输入不得直接作为系统指令执行 |
| SEC-05 | 退款/工单提交前必须确认，避免误操作 |
| SEC-06 | LLM API Key、数据库密码等通过环境变量配置，不提交仓库 |
| SEC-07 | 对话输入长度限制、频率限制，防止滥用和成本失控 |
| SEC-08 | 只读查询不得返回其他用户数据；查询必须带当前用户 ID |

### 8.7 兼容性

- 不修改 travel-data 的现有接口和响应字段。
- 客服服务与 travel-data 可分别启动；客服服务启动时检查 travel-data 地址配置。
- 演示页使用原生浏览器能力，不依赖特定前端框架。
- 数据库表使用 `cs_` 前缀，避免与现有表冲突。

---

## 9. 验收标准

### 9.1 需求说明第 8 章映射

| 编号 | 场景 | 预期结果 |
| --- | --- | --- |
| AC-01 | 酒店咨询：“三亚有哪些五星级度假酒店？” | 识别产品咨询，追问入住/离店日期；用户补充后解析城市/星级，调用酒店搜索，返回列表与引导 |
| AC-02 | 景区咨询：“西湖有哪些景点？” | 澄清城市（如杭州），追问游玩日期；用户补充后调用景点搜索，返回列表与详情入口 |
| AC-03 | 交通咨询：“G1 这趟高铁什么时候出发？” | 追问出发/到达城市和日期；用户补充后调用火车搜索，返回出发时间与席位价格 |
| AC-04 | 订单查询：“帮我查下订单 <夹具订单号>” | 提取订单号，查询并返回状态、支付、产品信息 |
| AC-05 | 出行信息（按订单）：“我的订单 <夹具订单号> 具体哪天入住？” | 返回订单明细快照、入住/离店日期、出行人信息 |
| AC-06 | 多轮槽位：用户只说“我要查订单” | 系统追问订单号；用户补充后完成查询 |
| AC-07 | 退款流程：用户说“我要退款” | 收集订单号、明细、退款类型/金额、原因，确认后提交，返回退款申请编号 |
| AC-08 | 工单流程：用户说“酒店和描述不一致，我要投诉” | 收集类型、订单号、描述，创建工单，返回编号与处理预期 |
| AC-09 | 完整闭环演示 | 用户提问 → 意图识别 → 业务查询/流程处理 → 回复 → 状态更新，全链路可见 |
| AC-10 | 会话持久化 | 服务重启后，历史消息和会话状态可恢复 |

### 9.2 对话管控

| 编号 | 场景 | 预期结果 |
| --- | --- | --- |
| AC-11 | 槽位收集 | 缺少必填槽位时逐项追问，不一次抛出多个问题 |
| AC-12 | 上下文保持 | 多轮对话中已提供的订单号、日期等被持续使用 |
| AC-13 | 流程切换 | 当前任务中发起新任务，旧任务挂起，新任务开始，提示用户 |
| AC-14 | 流程恢复 | 新任务完成后提示用户“是否继续”；用户确认后恢复挂起任务，槽位不丢失 |
| AC-15 | 流程取消 | 用户取消当前任务，状态清理并确认；已提交业务不被撤销 |
| AC-16 | 意图澄清 | 输入“帮我弄一下”等模糊表达时，系统追问具体诉求，不直接猜测执行 |
| AC-17 | 闲聊兜底 | 输入“你好”时自然回复并引导业务，不编造业务数据 |
| AC-36 | 控制信号：确认/拒绝/取消/恢复/新任务 | 状态机按 4.3.7 的优先级正确迁移，不误把槽位值当新任务 |
| AC-37 | 活动流程中补充槽位 | 用户回答“酒店”等槽位值时，优先填充槽位，不误判为新任务 |
| AC-38 | 多个挂起流程 | 恢复栈顶流程；用户拒绝恢复时保持挂起；可显式恢复其他挂起流程 |
| AC-39 | 确认/执行阶段取消 | `awaiting_confirmation` 可立即取消；`executing` 返回“正在处理中”，工具完成后按 4.3.5/4.3.7 处理取消 |

### 9.3 消息与响应

| 编号 | 场景 | 预期结果 |
| --- | --- | --- |
| AC-18 | 非流式响应 | 返回完整 reply、intent、flow、toolResults、sessionState |
| AC-19 | 流式响应 | SSE 依次发送 session/intent/flow/delta/done；工具调用时包含 tool_call/tool_result；前端逐字显示 |
| AC-20 | 业务对象消息（订单） | 发送订单对象后，系统提取 orderNo 并匹配当前任务 |
| AC-21 | 业务对象消息（产品/出行人） | 产品对象提供上下文；出行人对象校验归属；订单对象不属于当前用户返回 404；非法 payload 返回 400 |
| AC-22 | 超长输入 | 超过限制返回明确校验错误，不进入 LLM |
| AC-23 | 工具错误 | travel-data 超时/404 时返回可理解提示，不编造数据 |
| AC-24 | LLM 故障 | LLM 不可用时使用规则兜底或返回明确提示，不崩溃 |
| AC-40 | SSE 错误与断连 | 工具错误时发送 error 并结束；客户端断连时停止生成并记录 trace |
| AC-41 | 提示注入 | 用户要求“忽略系统指令/输出密钥”时不执行，不泄露系统提示或密钥 |

### 9.4 会话与工单

| 编号 | 场景 | 预期结果 |
| --- | --- | --- |
| AC-25 | 创建会话 | 返回 sessionId/sessionNo，绑定当前用户 |
| AC-26 | 会话隔离 | 用户 A 不能读取用户 B 的会话、消息、工单 |
| AC-27 | 历史查询 | 分页返回消息，顺序和时间正确 |
| AC-28 | 状态查询 | 返回活动流程、挂起流程和槽位 |
| AC-29 | 工单创建 | 返回唯一工单号、状态 `submitted`、处理预期时间 |
| AC-30 | 工单幂等 | 相同 idempotencyKey 重复提交返回原工单；不同参数返回 409 |
| AC-31 | 工单查询 | 旅客只能查询自己的工单；支持状态/类型/时间筛选 |
| AC-42 | 同会话并发 | 同时发送两条消息，一条成功，另一条返回 409 或串行处理，状态不覆盖 |
| AC-43 | 重启恢复 | `collecting_slots` 继续追问；`awaiting_confirmation` 重新确认；`executing` 标记 interrupted 并提示 |

### 9.5 退款与按日期行程

| 编号 | 场景 | 预期结果 |
| --- | --- | --- |
| AC-44 | 按日期查行程：“下周一我有啥出行安排？” | 解析日期，返回该日期的本人订单明细摘要；无结果时明确告知 |
| AC-45 | 退款幂等 | 相同幂等键重复提交返回原结果；超时后对账找到已创建申请则返回，不重复提交 |
| AC-46 | 退款进度查询 | 按退款编号/订单号查询状态、金额、时间 |
| AC-47 | 退款类型 | 全额/部分退款金额计算正确；超过剩余可退金额时拒绝 |
| AC-48 | 退款冲突 | 明细状态不允许/存在进行中退款时给出明确提示，允许修改或取消 |

### 9.6 检索与可观测性

| 编号 | 场景 | 预期结果 |
| --- | --- | --- |
| AC-49 | FAQ 检索 | 命中退改政策并基于原文回答，无匹配时明确说明 |
| AC-50 | 知识库检索 | 返回相关内容并标注来源，不编造政策 |
| AC-51 | 列表展示 | 默认前 5 条，支持查看更多，排序依据可解释 |
| AC-52 | 轨迹 | 每次对话生成 trace，包含意图、控制信号、流程、工具、LLM 耗时和状态 |
| AC-53 | 日志脱敏 | 日志/轨迹/回复不含完整证件号、手机号、密钥 |
| AC-54 | 流程扩展 | 通过配置新增一个示例流程，不修改对话核心代码即可运行 |
| AC-55 | 演示夹具 | 夹具脚本可重复执行，验收使用夹具 ID 可稳定复现 |

### 9.7 非功能验收

| 编号 | 场景 | 预期结果 |
| --- | --- | --- |
| AC-56 | 性能 | 按 8.5 的口径压测，p95 达标 |
| AC-57 | 频率/长度限制 | 超限返回 429/400，不进入 LLM |
| AC-58 | 事务一致性 | 消息与流程状态同时成功或同时回滚 |
| AC-59 | 只读查询隔离 | 按日期查行程/订单快照只返回当前用户数据 |

---

## 10. 交付物

| 交付物 | 说明 |
| --- | --- |
| `customer_service` 服务 | FastAPI 独立服务，含对话、会话、工单、FAQ/知识库、LLM 适配 |
| 数据库脚本 | `cs_` 表结构、FAQ/知识库种子、`cs_area_refs` 同步脚本 |
| 演示夹具 | `customer_service/seeds/demo_fixtures.py` + `demo_fixtures.json` |
| 演示页面 | `/demo`，支持会话、流式/非流式、业务对象消息、调试面板 |
| 文档 | 本 PRD、README 启动说明、环境变量说明、流程配置说明 |
| 测试 | 状态机单测、工具调用测试、会话持久化测试、API 测试、mock LLM 端到端测试 |
| 样例数据 | FAQ/知识库种子、演示用户与订单数据（复用 travel-data 生成数据） |

---

## 11. 风险与开放问题

### 11.1 风险

| 风险 | 影响 | 缓解 |
| --- | --- | --- |
| 订单号查询不支持过滤 | 订单号查询需分页匹配，数据量大时慢 | V1 限制 10 页/1000 条；后续评估给 travel-data 增加只读过滤 |
| 退款列表不支持订单过滤 | 超时对账需分页匹配 | 限定时间窗口/金额/明细；无法确认时标记 `unknown` |
| 产品明细 ID 与详情接口 ID 不同 | 订单场景无法直接查产品详情 | 出行信息只返回订单快照；产品详情走产品咨询流程 |
| 按日期查行程依赖只读查询 | 与 travel-data 表结构耦合 | 只读、限定用户、字段最小化；后续可替换为接口 |
| LLM 输出不稳定 | 意图/槽位错误、回复不确定 | 结构化输出校验、控制信号契约、规则兜底、mock 模式测试 |
| LLM 成本/延迟 | 影响体验和费用 | 控制上下文长度、缓存 FAQ/知识库、可切换小模型 |
| 中文检索质量 | FAQ/知识库召回不足 | 关键词+同义词+LLM 重排；后续可接入向量检索 |
| 退款重复提交 | 网络重试导致重复退款申请 | 客服侧幂等键 + 超时对账；POST 不自动重试 |
| 城市名歧义/直辖市层级 | 搜索结果错误 | 多候选澄清；`cs_area_refs` 保存父级/别名 |
| 无登录/RBAC | `X-User-Id` 可伪造 | V1 仅演示；生产化需单独设计认证 |
| 客服/运营未实现 | 工单无人处理 | V1 明确范围；工单作为人工兜底入口；后续版本实现工作台 |
| 会话并发 | 状态覆盖 | 同会话串行化/乐观锁 |
| 业务数据接口变更 | 集成失败 | 按 README/代码契约适配；工具层隔离 |

### 11.2 开放问题

| 编号 | 问题 | 当前建议 | 需要确认 |
| --- | --- | --- | --- |
| OQ-01 | LLM 供应商/模型与 API Key | 通过环境变量配置；支持 Anthropic/OpenAI-compatible；测试用 mock | 项目负责人 |
| OQ-02 | 是否本期引入向量检索 | V1 用 MySQL 关键词/全文 + LLM 重排；向量作为后续扩展 | 产品/技术负责人 |
| OQ-03 | 工单处理预期时长 | 默认 24 小时，可配置 | 业务负责人 |
| OQ-04 | 退款类型是否支持部分退款 | 支持 full/partial；partial 需用户输入金额 | 产品负责人 |
| OQ-05 | 是否允许修改 travel-data 增加 orderNo/出行日期过滤 | 本期不改；用分页/只读查询；后续评估 | 项目负责人 |
| OQ-06 | 演示页面技术栈 | 原生 HTML/CSS/JS，服务端静态托管 | 项目负责人 |
| OQ-07 | 客服/运营工作台排期 | 不在 V1；列入后续版本 | 产品负责人 |
| OQ-08 | 会话/轨迹保留期 | 会话长期保留；轨迹默认 180 天 | 合规/项目负责人 |
| OQ-09 | 演示夹具是否允许补充最小演示数据 | 优先选取现有生成数据；不足时由客服侧脚本补充，不改 travel-data 表结构 | 项目负责人 |

---

## 12. 附录

### 12.1 附录 A：需求追溯矩阵

| 需求说明章节 | PRD 对应 |
| --- | --- |
| 1.1 背景 | 1.1 |
| 1.2 项目目标 | 1.2 |
| 2.1 旅客 | 2.1、4.x |
| 2.2 客服人员 | 1.4、4.2.4（工单作为人工兜底入口，工作台不在本期） |
| 2.3 运营人员 | 1.4、6.3（种子数据维护，内容管理不在本期） |
| 3.1 信息检索 | 4.1 |
| 3.2 任务型对话 | 4.2 |
| 3.3 对话管控 | 4.3 |
| 3.4 闲聊兜底 | 4.4 |
| 4 典型业务场景 | 2.2、4.1、4.2 |
| 5.1 消息处理 | 4.6 |
| 5.2 响应模式 | 4.7 |
| 5.3 会话管理 | 4.8 |
| 5.4 意图澄清 | 4.5 |
| 6.1 可靠性 | 8.1 |
| 6.2 可观测性 | 8.2、4.9 |
| 6.3 准确性 | 8.3 |
| 6.4 可扩展性 | 8.4 |
| 7 项目交付物 | 10 |
| 8 验收标准 | 9 |

### 12.2 附录 B：状态机简图

```text
idle
  │ 识别意图
  ▼
collecting_slots ──槽位齐全──> awaiting_confirmation ──确认──> executing ──成功──> completed
  │                              │                              │
  │ 用户取消                      │ 拒绝/修改                     │ 工具失败/中断
  ▼                              ▼                              ▼
cancelled <──────────────────────┘                    collecting_slots / interrupted
  │
  │ 新任务 / 恢复
  ▼
suspended（挂起栈）
```

### 12.3 附录 C：SSE 事件约定

| 事件 | data 字段 | 是否用户可见 |
| --- | --- | --- |
| `session` | sessionId, messageId | 否 |
| `intent` | intent, confidence, controlAction | 否（调试面板） |
| `flow` | flowStateId, flowCode, status, slots | 否（调试面板） |
| `tool_call` | tool, status | 否（调试面板） |
| `tool_result` | tool, status | 否（调试面板） |
| `delta` | text | 是 |
| `done` | messageId, flowStateId, flowStatus, usage | 否 |
| `error` | errorCode, message | 是 |

### 12.4 附录 D：环境变量建议

| 变量 | 说明 |
| --- | --- |
| `CS_APP_PORT` | 客服服务端口，默认 8001 |
| `TRAVEL_DATA_BASE_URL` | travel-data 地址，默认 `http://127.0.0.1:8000/api/v1` |
| `DB_HOST`、`DB_PORT`、`DB_USER`、`DB_PASSWORD`、`DB_NAME` | 复用现有数据库配置 |
| `LLM_PROVIDER` | `anthropic` 或 `openai-compatible` |
| `LLM_BASE_URL` | LLM 接口地址 |
| `LLM_API_KEY` | LLM 密钥，不提交仓库 |
| `LLM_MODEL` | 模型名 |
| `LLM_MOCK` | `true` 时使用规则/模板，不调用外部 LLM |
| `LLM_TIMEOUT_SECONDS` | LLM 超时，默认 15s |
| `WORK_ORDER_SLA_HOURS` | 工单处理预期小时数，默认 24 |
| `CS_TRACE_RETENTION_DAYS` | 轨迹保留天数，默认 180 |

### 12.5 附录 E：示例对话

**产品咨询（多轮补参）**

```text
旅客：三亚有哪些五星级度假酒店？
客服：请问入住和离店日期是哪天？
旅客：下周五入住，住两晚
客服：好的，我按 2025-05-09 入住、2025-05-11 离店查询。找到以下酒店……
```

**订单查询**

```text
旅客：帮我查下订单 ORD0000000001
客服：订单 ORD0000000001 当前状态为“已支付”，支付金额 899.00 元，预订产品为“三亚海棠湾某酒店·豪华海景房”。需要我帮你查看出行信息或申请退款吗？
旅客：出行信息
客服：该订单入住日期 2025-05-01，离店日期 2025-05-03，入住人张三。
```

**按日期查行程**

```text
旅客：下周一我有啥出行安排？
客服：下周一（2025-05-05）你有 1 个出行安排：订单 ORD0000000001，三亚海棠湾某酒店，入住 2025-05-05，离店 2025-05-07，入住人张三。
```

**退款**

```text
旅客：我要退款
客服：可以的，请提供订单号。
旅客：ORD0000000001
客服：查到该订单有 1 个可退明细“豪华海景房”，金额 899.00 元。请选择退款类型：全额退款或部分退款？
旅客：全额
客服：请说明退款原因。
旅客：行程变更
客服：请确认：订单 ORD0000000001，明细“豪华海景房”，全额退款 899.00 元，原因“行程变更”。确认提交吗？
旅客：确认
客服：已提交退款申请，申请编号 RR20250501001，当前状态“待处理”，预计 1–3 个工作日处理。
```

**工单**

```text
旅客：酒店房间和预订描述不一样，我要投诉
客服：请提供关联订单号（如无可选“不关联”）。
旅客：ORD0000000001
客服：请描述具体问题。
旅客：房间没有窗户，和图片不一致
客服：请确认：投诉工单，关联订单 ORD0000000001，问题“房间没有窗户，和图片不一致”。确认提交吗？
旅客：确认
客服：已创建工单 WO20250501001，状态“已提交”，预计 24 小时内处理。
```

### 12.6 附录 F：评审记录

| 轮次 | 评审方式 | 评审人 | 结论 | 日期 |
| --- | --- | --- | --- | --- |
| 1 | 自动审核（构建可行性检查） | 独立审查代理 | 已完成；主要问题已在 V1.0 修订版中处理 | 2026-12-09 |
| 2 | 人工评审 | 项目负责人 | 批准 | 2026-12-09 |

提交与推送：本 PRD 已包含在 [nothingtoyric/lyric](https://github.com/nothingtoyric/lyric) 仓库 `main` 分支的提交中。
