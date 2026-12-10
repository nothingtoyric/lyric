# 旅游智能客服系统 用例图与用例说明

## 1. 用例图

<p align="center">
  <img src="./diagrams/use-case-diagram.svg" alt="旅游智能客服系统用例图" style="max-width:100%; height:auto;" />
</p>

> 高清位图：[`use-case-diagram.png`](./diagrams/use-case-diagram.png)（3471 × 1696，220 DPI）
> 可编辑源文件：[`use-case-diagram.dot`](./diagrams/use-case-diagram.dot)

## 2. 参与者

| 参与者 | 类型 | 说明 |
| --- | --- | --- |
| 旅客 | 主要业务角色 | 使用智能助手咨询产品、查询订单/行程、申请退款、提交/查询工单、管理自己的长期记忆 |
| 客服人员 | 业务角色 | 查询并处理工单、查看订单与对话上下文（Phase 3 工作台） |
| 运营人员 | 业务角色 | 维护 FAQ/知识库、配置模型与工具（Phase 3 管理后台） |
| travel-data 业务数据服务 | 外部系统 | 提供酒店、景点、交通、订单、支付、退款等实时数据 |
| LLM 模型服务 | 外部系统 | 提供系统已配置模型的推理能力 |
| FAQ / 知识库 | 外部/内部数据源 | 为 RAG 提供政策、规则、使用指南等内容 |

## 3. 用例清单

| 用例编号 | 用例名称 | 主要参与者 | 所属阶段 | 对应活动图 |
| --- | --- | --- | --- | --- |
| UC-01 | 新建会话 | 旅客 | Phase 1 | `activity-01-new-session` |
| UC-02 | 选择模型 | 旅客 | Phase 2 | `activity-02-select-model` |
| UC-03 | 简单问答 | 旅客 | Phase 1 | `activity-03-simple-qa` |
| UC-04 | 流式输出 | 旅客 | Phase 2 | `activity-04-streaming` |
| UC-05 | 短期记忆 | 旅客 | Phase 2 | `activity-03-short-memory` |
| UC-06 | 长期记忆 | 旅客 | Phase 2 | `activity-04-long-memory` |
| UC-07 | 自定义工具调用 | 旅客 | Phase 1（订单工具） | `activity-05-tool-call` |
| UC-08 | RAG 知识检索 | 旅客、运营 | Phase 2 | `activity-06-rag` |
| UC-09 | 订单状态查询 | 旅客 | Phase 1 | `activity-07-order-status` |
| UC-10 | 出行信息查询 | 旅客 | Phase 2 | `activity-08-travel-info` |
| UC-11 | 退款申请 | 旅客 | Phase 2 | `activity-09-refund` |
| UC-12 | 工单提交 | 旅客 | Phase 2 | `activity-12-work-order-submit` |
| UC-13 | 工单查询 | 旅客、客服 | Phase 2 | `activity-13-work-order-query` |
| UC-14 | 会话恢复 / 流程切换 | 旅客 | Phase 2 | `activity-11-flow-switch` |
| UC-15 | FAQ / 知识库维护 | 运营 | Phase 3 | `activity-12-faq-maintenance` |
| UC-16 | 工单处理 | 客服 | Phase 3 | `activity-13-work-order-handling` |

## 4. 用例之间的关系

- **包含关系**：UC-09/UC-10/UC-11/UC-12 都包含“槽位收集”和“工具调用”能力；UC-03/UC-08 都依赖“模型调用”。
- **扩展关系**：UC-04 扩展 UC-03（流式输出是简单问答的可选响应方式）；UC-06 扩展 UC-05（长期记忆在短期上下文之外补充跨会话信息）。
- **依赖关系**：UC-07/UC-09/UC-10/UC-11/UC-12 依赖 travel-data；UC-08 依赖 FAQ/知识库；UC-02/UC-03 依赖 LLM 模型服务。
- **阶段关系**：UC-15/UC-16 是后续工作台能力，当前以虚线/规划中标识。

## 5. 用例说明书

完整的用例描述（参与者、目标、前置条件、主流程、异常流程、后置条件）见：

- [`USE_CASE_SPECIFICATION.md`](./USE_CASE_SPECIFICATION.md)
- 每个用例的活动图与流程说明见：[`ACTIVITY_DIAGRAMS.md`](./ACTIVITY_DIAGRAMS.md)

## 6. 与需求的对应

| 需求来源 | 覆盖用例 |
| --- | --- |
| 《旅游-需求说明》2.1 旅客 | UC-01、UC-03、UC-09、UC-10、UC-11、UC-12、UC-14 |
| 《旅游-需求说明》2.2 客服人员 | UC-13、UC-16 |
| 《旅游-需求说明》2.3 运营人员 | UC-08、UC-15 |
| 《旅游-需求说明》3.1 信息检索 | UC-08、UC-09、UC-10 |
| 《旅游-需求说明》3.2 任务型对话 | UC-09、UC-10、UC-11、UC-12 |
| 《旅游-需求说明》3.3 对话管控 | UC-05、UC-14 |
| 《旅游-需求说明》3.4 闲聊兜底 | UC-03 |
| 《旅游-需求说明》5.2 响应模式 | UC-04 |
| 《ASSISTANT_MODULE_ADDENDUM》2.1 模型列表 | UC-02 |
| 《ASSISTANT_MODULE_ADDENDUM》2.2/2.3 记忆 | UC-05、UC-06 |
| 《ASSISTANT_MODULE_ADDENDUM》2.4 流式 | UC-04 |
| 《ASSISTANT_MODULE_ADDENDUM》2.5 工具 | UC-07 |
| 《ASSISTANT_MODULE_ADDENDUM》2.6 RAG | UC-08、UC-15 |
