# 旅游智能客服系统 活动图与用例流程说明

> 用例图与用例清单：[`USE_CASE_DIAGRAM.md`](./USE_CASE_DIAGRAM.md)
> 完整用例说明书：[`USE_CASE_SPECIFICATION.md`](./USE_CASE_SPECIFICATION.md)
> 所有图片为 Graphviz 生成的 SVG（矢量）和 220 DPI PNG；`dot` 源文件位于 [`diagrams/`](./diagrams/)。

---

## 1. 新建会话与选择模型（UC-01 / UC-02）——综合总览

<p align="center">
  <img src="./diagrams/activity-01-session-model.svg" alt="新建会话与选择模型活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：旅客
- **触发**：旅客点击“新建会话”或打开智能助手。
- **流程说明**：
  1. 系统读取已配置的模型列表（`cs_models`）。
  2. 若列表为空，提示联系管理员，流程结束。
  3. 旅客选择模型后创建会话，绑定模型与用户。
  4. 初始化空消息、流程状态和短期记忆，进入对话界面。
- **异常/备选**：模型列表为空；传入未配置/停用模型；会话写入失败。
- **后置条件**：会话可查询、可恢复；后续请求使用所选模型。
- **阶段**：Phase 1（会话）/ Phase 2（模型列表）
- **高清位图**：[`activity-01-session-model.png`](./diagrams/activity-01-session-model.png)

---

## 2. 简单问答与流式输出（UC-03 / UC-04）——综合总览

<p align="center">
  <img src="./diagrams/activity-02-simple-qa.svg" alt="简单问答与流式输出活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：旅客
- **触发**：旅客发送文本问题。
- **流程说明**：
  1. 识别意图为闲聊/简单问答。
  2. 组装系统提示词、短期记忆和最近消息。
  3. 调用所选模型。
  4. 通过 SSE 逐字输出，结束后保存消息与上下文。
- **异常/备选**：模型超时/不可用 → 模板兜底或提示重试；识别为任务/知识/工具 → 转入对应流程。
- **后置条件**：回复写入会话；短期记忆窗口更新。
- **阶段**：Phase 1（非流式）/ Phase 2（SSE）
- **高清位图**：[`activity-02-simple-qa.png`](./diagrams/activity-02-simple-qa.png)

---

## 3. 短期记忆（UC-05）

<p align="center">
  <img src="./diagrams/activity-03-short-memory.svg" alt="短期记忆活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：旅客
- **触发**：会话产生新消息。
- **流程说明**：
  1. 读取当前会话最近 N 条消息与活动槽位。
  2. 合并为模型上下文。
  3. 生成回复后写回历史。
  4. 超出窗口时生成/更新摘要或仅保留最近消息。
- **异常/备选**：历史过长；会话不属于当前用户。
- **后置条件**：会话内上下文连续；不同会话隔离。
- **阶段**：Phase 2（基础上下文已在 Phase 1）
- **高清位图**：[`activity-03-short-memory.png`](./diagrams/activity-03-short-memory.png)

---

## 4. 长期记忆（UC-06）

<p align="center">
  <img src="./diagrams/activity-04-long-memory.svg" alt="长期记忆活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：旅客
- **触发**：对话中出现可记忆的偏好/事实，或用户主动说“记住”。
- **流程说明**：
  1. 识别候选记忆，必要时询问用户确认。
  2. 写入 `cs_memories`（用户、类型、键值、来源、置信度）。
  3. 下一轮按用户/主题检索记忆并注入上下文。
  4. 生成个性化回复。
- **异常/备选**：用户拒绝记忆 → 仅保留短期上下文；删除记忆 → 不再使用；跨用户访问 → 拒绝。
- **后置条件**：长期记忆可查询、可删除、按用户隔离。
- **阶段**：Phase 2
- **高清位图**：[`activity-04-long-memory.png`](./diagrams/activity-04-long-memory.png)

---

## 5. 自定义外部工具调用（UC-07）

<p align="center">
  <img src="./diagrams/activity-05-tool-call.svg" alt="自定义外部工具调用活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：旅客
- **触发**：用户请求需要外部数据或操作（订单、退款、工单等）。
- **流程说明**：
  1. 识别工具意图，从注册表选择工具。
  2. 校验参数；缺失时追问。
  3. 调用 HTTP/本地/Mock 工具。
  4. 成功则结构化为自然语言；失败则重试/提示/转工单。
- **异常/备选**：工具未注册、超时、参数非法、业务冲突。
- **后置条件**：工具调用写入 trace；事实数据来自工具结果。
- **阶段**：Phase 1（订单工具）/ Phase 2（更多工具）
- **高清位图**：[`activity-05-tool-call.png`](./diagrams/activity-05-tool-call.png)

---

## 6. RAG 知识检索（UC-08）

<p align="center">
  <img src="./diagrams/activity-06-rag.svg" alt="RAG 知识检索活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：旅客、运营人员
- **触发**：旅客询问政策、规则、使用指南等知识型问题。
- **流程说明**：
  1. FAQ/知识库召回候选。
  2. LLM 相关性筛选/重排。
  3. 相关度达标后构建带来源上下文。
  4. 生成回答并展示引用。
- **异常/备选**：无可靠匹配 → 澄清/通用建议/转工单；知识库不可用 → 提示重试。
- **后置条件**：回答可追溯；不编造政策。
- **阶段**：Phase 2
- **高清位图**：[`activity-06-rag.png`](./diagrams/activity-06-rag.png)

---

## 7. 订单状态查询（UC-09）

<p align="center">
  <img src="./diagrams/activity-07-order-status.svg" alt="订单状态查询活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：旅客
- **触发**：用户输入“查订单/订单号”。
- **流程说明**：
  1. 识别订单查询意图。
  2. 缺少订单号时追问。
  3. 调用 `find_order_by_no` 分页匹配订单号。
  4. 命中后查询订单详情。
  5. 返回状态、支付、订单类型、产品、金额、下单时间。
- **异常/备选**：订单不存在 → 提示核对；非本人订单 → 未找到；travel-data 超时 → 提示重试。
- **后置条件**：消息和流程状态持久化。
- **阶段**：Phase 1（已实现）
- **高清位图**：[`activity-07-order-status.png`](./diagrams/activity-07-order-status.png)

---

## 8. 出行信息查询（UC-10）

<p align="center">
  <img src="./diagrams/activity-08-travel-info.svg" alt="出行信息查询活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：旅客
- **触发**：用户询问“哪天入住/下周一有什么安排”。
- **流程说明**：
  1. 识别出行信息意图。
  2. 选择按订单号或按日期查询。
  3. 查询订单明细快照或按日期只读查询。
  4. 按订单/时间组织行程并返回。
- **异常/备选**：无结果 → 告知无安排/换日期；快照缺字段 → 说明并转产品咨询。
- **后置条件**：查询结果写入会话；不修改业务数据。
- **阶段**：Phase 2
- **高清位图**：[`activity-08-travel-info.png`](./diagrams/activity-08-travel-info.png)

---

## 9. 退款申请（UC-11）

<p align="center">
  <img src="./diagrams/activity-09-refund.svg" alt="退款申请活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：旅客
- **触发**：用户说“我要退款”。
- **流程说明**：
  1. 收集并校验订单号，列出可退明细。
  2. 选择全额/部分退款，收集金额（部分）和原因。
  3. 复述并确认。
  4. 幂等提交退款申请，返回编号与预期。
- **异常/备选**：明细不可退/存在进行中退款/金额超限 → 明确提示；超时 → 对账，不自动重试。
- **后置条件**：travel-data 有退款申请；客服侧保存类型/原因/幂等键。
- **阶段**：Phase 2
- **高清位图**：[`activity-09-refund.png`](./diagrams/activity-09-refund.png)

---

## 10. 工单提交与查询（UC-12 / UC-13）——综合总览

<p align="center">
  <img src="./diagrams/activity-10-work-order.svg" alt="工单提交与查询活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：旅客、客服人员（查询）
- **触发**：用户投诉/售后/退款需人工跟进，或查询进度。
- **流程说明**：
  1. 识别工单意图并确定类型。
  2. 条件性收集订单号和问题描述。
  3. 复述并确认。
  4. 幂等创建工单，返回工单号和预期。
  5. 用户可继续查询工单状态。
- **异常/备选**：订单不存在；描述过短；幂等键冲突；无工单可查。
- **后置条件**：工单落库；旅客可查询；处理审计可追溯。
- **阶段**：Phase 2
- **高清位图**：[`activity-10-work-order.png`](./diagrams/activity-10-work-order.png)

---

## 11. 会话恢复与流程切换（UC-14）

<p align="center">
  <img src="./diagrams/activity-11-flow-switch.svg" alt="会话恢复与流程切换活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：旅客
- **触发**：用户在当前任务中发起新任务，或说“继续之前的”。
- **流程说明**：
  1. 判断是否存在活动流程。
  2. 明确新任务时挂起当前流程，启动新流程。
  3. 新流程完成/取消后提示恢复挂起流程。
  4. 用户确认后恢复栈顶流程与槽位。
- **异常/备选**：用户拒绝恢复；槽位过期/业务状态变化；执行中取消需等待工具完成。
- **后置条件**：流程栈持久化；不丢槽位。
- **阶段**：Phase 2
- **高清位图**：[`activity-11-flow-switch.png`](./diagrams/activity-11-flow-switch.png)

---

## 12. FAQ / 知识库维护（UC-15，规划中）

<p align="center">
  <img src="./diagrams/activity-12-faq-maintenance.svg" alt="FAQ 知识库维护活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：运营人员
- **触发**：新增/修改 FAQ 或知识库内容。
- **流程说明**：
  1. 进入管理页，选择内容类型。
  2. 新增/编辑内容。
  3. 审核通过后发布并更新检索索引。
  4. 记录操作审计。
- **异常/备选**：审核不通过返回修改；索引更新失败保留草稿并告警。
- **后置条件**：RAG 可检索新内容；操作可审计。
- **阶段**：Phase 3（规划中）
- **高清位图**：[`activity-12-faq-maintenance.png`](./diagrams/activity-12-faq-maintenance.png)

---

## 13. 工单处理（UC-16，规划中）

<p align="center">
  <img src="./diagrams/activity-13-work-order-handling.svg" alt="客服工单处理活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：客服人员
- **触发**：客服登录工作台处理待办工单。
- **流程说明**：
  1. 查看工单列表，领取/分配工单。
  2. 查看订单与对话上下文。
  3. 联系旅客并处理问题。
  4. 填写处理结果并关闭；无法处理则升级/转交。
  5. 记录处理审计。
- **异常/备选**：无法处理升级/转交；旅客失联保持待处理。
- **后置条件**：工单状态更新；处理过程可追溯。
- **阶段**：Phase 3（规划中）
- **高清位图**：[`activity-13-work-order-handling.png`](./diagrams/activity-13-work-order-handling.png)

---

## 14. 一用例一图：拆分活动图

为满足“每一个用例用一张活动图”的要求，以下为 UC-01/02/03/04/12/13 的独立活动图。前文的综合图保留为总览。

### 14.1 新建会话（UC-01）

<p align="center">
  <img src="./diagrams/activity-01-new-session.svg" alt="新建会话活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：旅客
- **主流程**：打开助手 → 点击新建会话 → 生成会话编号并绑定旅客/模型 → 初始化消息、流程、短期记忆 → 保存成功 → 进入对话。
- **异常/备选**：保存失败提示重试，不创建半初始化会话。
- **后置条件**：会话可查询、可恢复。
- **高清位图**：[`activity-01-new-session.png`](./diagrams/activity-01-new-session.png)

### 14.2 选择模型（UC-02）

<p align="center">
  <img src="./diagrams/activity-02-select-model.svg" alt="选择模型活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：旅客
- **主流程**：打开模型选择器 → 读取系统配置列表 → 选择模型 → 校验 `modelCode` → 绑定到会话。
- **异常/备选**：无启用模型 → 提示联系管理员；非法/停用模型 → 拒绝并要求重新选择。
- **后置条件**：会话使用所选模型，trace 记录 `model_code`。
- **高清位图**：[`activity-02-select-model.png`](./diagrams/activity-02-select-model.png)

### 14.3 简单问答（UC-03）

<p align="center">
  <img src="./diagrams/activity-03-simple-qa.svg" alt="简单问答活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：旅客
- **主流程**：输入问题 → 识别为闲聊/简单问答 → 组装系统提示词与短期记忆 → 调用所选模型 → 生成回复 → 保存消息。
- **异常/备选**：识别为任务/知识/工具 → 转入对应流程；模型超时 → 模板兜底/提示重试。
- **后置条件**：消息持久化，短期记忆更新。
- **高清位图**：[`activity-03-simple-qa.png`](./diagrams/activity-03-simple-qa.png)

### 14.4 流式输出（UC-04）

<p align="center">
  <img src="./diagrams/activity-04-streaming.svg" alt="流式输出活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：旅客
- **主流程**：发送消息并选择流式 → 建立 SSE → 发送 session/intent/flow → 循环发送 delta → 发送 done → 落库并更新状态。
- **异常/备选**：工具/模型错误 → 发送 error 并结束；客户端断开 → 停止生成并记录 trace。
- **后置条件**：完整回复持久化，客户端收到 done。
- **高清位图**：[`activity-04-streaming.png`](./diagrams/activity-04-streaming.png)

### 14.5 工单提交（UC-12）

<p align="center">
  <img src="./diagrams/activity-12-work-order-submit.svg" alt="工单提交活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：旅客
- **主流程**：识别工单意图 → 确定类型 → 条件性收集订单号 → 收集描述 → 复述确认 → 幂等创建 → 返回工单号与预期。
- **异常/备选**：订单不存在；描述过短；幂等键冲突。
- **后置条件**：工单落库，可查询。
- **高清位图**：[`activity-12-work-order-submit.png`](./diagrams/activity-12-work-order-submit.png)

### 14.6 工单查询（UC-13）

<p align="center">
  <img src="./diagrams/activity-13-work-order-query.svg" alt="工单查询活动图" style="max-width:100%; height:auto;" />
</p>

- **参与者**：旅客、客服人员
- **主流程**：识别查询意图 → 有工单号则按号查询，否则查最近工单 → 找到后返回类型/状态/预期。
- **异常/备选**：无工单 → 告知并询问是否提交；查询他人工单 → 404。
- **后置条件**：只读，不修改工单状态。
- **高清位图**：[`activity-13-work-order-query.png`](./diagrams/activity-13-work-order-query.png)

---

## 附录：图片规格

| 项 | 说明 |
| --- | --- |
| 生成工具 | Graphviz 16.1.3 |
| 矢量格式 | SVG，适合文档/网页无损缩放 |
| 位图格式 | PNG，220 DPI |
| 布局 | 活动图自上而下（`rankdir=TB`）；用例图使用 `fdp` 平衡布局 |
| 中文字体 | Microsoft YaHei |
| 源文件 | `docs/prd/diagrams/*.dot` |
| 重新生成 | `python docs/prd/diagrams/generate_diagrams.py` |
