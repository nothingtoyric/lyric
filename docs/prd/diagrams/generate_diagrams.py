"""Generate high-resolution use-case, activity, business-flow and architecture diagrams."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOT_CANDIDATES = [
    Path(r"C:\Program Files\Graphviz\bin\dot.exe"),
    Path("dot"),
]
DOT_BIN = next((str(p) for p in DOT_CANDIDATES if p.exists()), shutil.which("dot") or "dot")
FDP_CANDIDATES = [
    Path(r"C:\Program Files\Graphviz\bin\fdp.exe"),
    Path("fdp"),
]
FDP_BIN = next((str(p) for p in FDP_CANDIDATES if p.exists()), shutil.which("fdp") or "fdp")

GRAPH_STYLE = """
  graph [bgcolor="white", fontname="Microsoft YaHei", fontsize=17,
         nodesep=0.42, ranksep=0.52, pad=0.35, dpi=220];
  node [fontname="Microsoft YaHei", fontsize=13, penwidth=1.4,
        margin="0.16,0.09"];
  edge [fontname="Microsoft YaHei", fontsize=11, color="#0FA3A3",
        penwidth=1.6, arrowsize=0.8];
"""


def activity(title: str, body: str) -> str:
    return f"""digraph G {{
{GRAPH_STYLE}
  rankdir=TB;
  label="{title}";
  labelloc="t";
  labeljust="c";
  start [shape=ellipse, style="filled", fillcolor="#0FA3A3",
         color="#0FA3A3", fontcolor="white", label="开始", width=0.9];
  end [shape=ellipse, style="filled", fillcolor="#D9A441",
       color="#D9A441", fontcolor="white", label="结束", width=0.9];
  {body}
}}"""


USE_CASE = f"""graph G {{
{GRAPH_STYLE}
  rankdir=LR;
  label="旅游智能客服系统 用例图";
  labelloc="t";
  labeljust="c";

  traveler [shape=box, style="rounded,filled", fillcolor="#0B1F3A",
            color="#0B1F3A", fontcolor="white", label="旅客", width=1.3, height=0.6];
  service [shape=box, style="rounded,filled", fillcolor="#123B5E",
           color="#123B5E", fontcolor="white", label="客服人员", width=1.4, height=0.6];
  operator [shape=box, style="rounded,filled", fillcolor="#123B5E",
            color="#123B5E", fontcolor="white", label="运营人员", width=1.4, height=0.6];
  travel_data [shape=box, style="rounded,filled", fillcolor="#F3F6F8",
               color="#7A95A8", label="travel-data\\n业务数据服务", width=1.8];
  llm [shape=box, style="rounded,filled", fillcolor="#F3F6F8",
       color="#7A95A8", label="LLM 模型服务", width=1.6];
  knowledge [shape=box, style="rounded,filled", fillcolor="#F3F6F8",
             color="#7A95A8", label="FAQ / 知识库", width=1.5];

  subgraph cluster_system {{
    label="智能客服系统";
    fontname="Microsoft YaHei";
    fontsize=16;
    color="#0FA3A3";
    style="rounded,dashed";
    margin=18;

    uc_session [shape=ellipse, style="filled", fillcolor="#EAF7F7",
                color="#0FA3A3", label="新建会话"];
    uc_model [shape=ellipse, style="filled", fillcolor="#EAF7F7",
              color="#0FA3A3", label="选择模型"];
    uc_qa [shape=ellipse, style="filled", fillcolor="#EAF7F7",
           color="#0FA3A3", label="简单问答"];
    uc_stream [shape=ellipse, style="filled", fillcolor="#EAF7F7",
               color="#0FA3A3", label="流式输出"];
    uc_short [shape=ellipse, style="filled", fillcolor="#EAF7F7",
              color="#0FA3A3", label="短期记忆"];
    uc_long [shape=ellipse, style="filled", fillcolor="#EAF7F7",
             color="#0FA3A3", label="长期记忆"];
    uc_tool [shape=ellipse, style="filled", fillcolor="#FFF7E6",
             color="#D9A441", label="自定义工具调用"];
    uc_rag [shape=ellipse, style="filled", fillcolor="#FFF7E6",
            color="#D9A441", label="RAG 知识检索"];
    uc_order [shape=ellipse, style="filled", fillcolor="#EAF7F7",
              color="#0FA3A3", label="订单状态查询"];
    uc_travel [shape=ellipse, style="filled", fillcolor="#EAF7F7",
               color="#0FA3A3", label="出行信息查询"];
    uc_refund [shape=ellipse, style="filled", fillcolor="#EAF7F7",
               color="#0FA3A3", label="退款申请"];
    uc_wo [shape=ellipse, style="filled", fillcolor="#EAF7F7",
           color="#0FA3A3", label="工单提交"];
    uc_wo_q [shape=ellipse, style="filled", fillcolor="#EAF7F7",
             color="#0FA3A3", label="工单查询"];
    uc_resume [shape=ellipse, style="filled", fillcolor="#EAF7F7",
               color="#0FA3A3", label="会话恢复 / 流程切换"];
    uc_faq_admin [shape=ellipse, style="filled", fillcolor="#F3F6F8",
                  color="#7A95A8", label="FAQ / 知识库维护"];
    uc_wo_handle [shape=ellipse, style="filled", fillcolor="#F3F6F8",
                  color="#7A95A8", label="工单处理"];
  }}

  traveler -- uc_session;
  traveler -- uc_model;
  traveler -- uc_qa;
  traveler -- uc_stream;
  traveler -- uc_short;
  traveler -- uc_long;
  traveler -- uc_order;
  traveler -- uc_travel;
  traveler -- uc_refund;
  traveler -- uc_wo;
  traveler -- uc_wo_q;
  traveler -- uc_resume;
  service -- uc_wo_handle [style=dashed];
  service -- uc_wo_q [style=dashed];
  operator -- uc_faq_admin [style=dashed];
  operator -- uc_rag [style=dashed];
  uc_model -- llm [style=dashed, arrowhead=none];
  uc_qa -- llm [style=dashed, arrowhead=none];
  uc_tool -- travel_data [style=dashed, arrowhead=none];
  uc_order -- travel_data [style=dashed, arrowhead=none];
  uc_travel -- travel_data [style=dashed, arrowhead=none];
  uc_refund -- travel_data [style=dashed, arrowhead=none];
  uc_rag -- knowledge [style=dashed, arrowhead=none];
}}"""


ACTIVITIES = {
    "activity-01-session-model": (
        "活动图：新建会话与选择模型",
        """
  open [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="打开智能助手"];
  models [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="读取系统已配置模型列表"];
  available [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="模型列表可用?"];
  create [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="新建会话"];
  select [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="从列表中选择模型"];
  bind [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="绑定模型与会话上下文"];
  ready [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="进入对话界面"];
  error [shape=box, style="rounded,filled", fillcolor="#FDE8E8", color="#C0392B", label="提示无可用模型 / 联系管理员"];
  start -> open -> models -> available;
  available -> create [label="是"];
  create -> select -> bind -> ready -> end;
  available -> error [label="否"];
  error -> end;
""",
    ),
    "activity-02-simple-qa": (
        "活动图：简单问答与流式输出",
        """
  input [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="用户输入问题"];
  intent [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="识别意图"];
  simple [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="组装模型上下文"];
  call [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="调用所选模型"];
  stream [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="SSE 逐字输出"];
  save [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="保存消息与上下文"];
  trim [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="更新短期记忆窗口"];
  task [shape=box, style="rounded,filled", fillcolor="#FFF7E6", color="#D9A441", label="进入任务型对话 / 工具 / RAG 流程"];
  start -> input -> intent;
  intent -> simple [label="闲聊/简单问答"];
  simple -> call -> stream -> save -> trim -> end;
  intent -> task [label="任务/知识/工具"];
  task -> end;
""",
    ),
    "activity-03-short-memory": (
        "活动图：短期记忆",
        """
  msg [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="接收新消息"];
  load [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="读取当前会话最近 N 条消息"];
  slots [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="合并活动流程与槽位"];
  build [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="构建模型上下文"];
  reply [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="生成回复"];
  append [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="写回消息历史"];
  window [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="超出上下文窗口?"];
  summary [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="生成/更新会话摘要"];
  endflow [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="保留最近消息"];
  start -> msg -> load -> slots -> build -> reply -> append -> window;
  window -> summary [label="是"];
  summary -> end;
  window -> endflow [label="否"];
  endflow -> end;
""",
    ),
    "activity-04-long-memory": (
        "活动图：长期记忆",
        """
  msg [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="对话 / 用户操作"];
  candidate [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="发现可记忆信息?"];
  confirm [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="需要用户确认?"];
  ask [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="询问是否记住"];
  store [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="写入长期记忆库"];
  retrieve [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="下一轮按用户/主题检索记忆"];
  inject [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="注入模型上下文"];
  answer [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="生成个性化回复"];
  skip [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="仅保留短期上下文"];
  start -> msg -> candidate;
  candidate -> confirm [label="是"];
  confirm -> ask [label="是"];
  ask -> store -> retrieve -> inject -> answer -> end;
  confirm -> store [label="否/自动记忆"];
  candidate -> skip [label="否"];
  skip -> end;
""",
    ),
    "activity-05-tool-call": (
        "活动图：自定义外部工具调用",
        """
  input [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="用户请求"];
  detect [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="命中工具意图?"];
  choose [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="从工具注册表选择工具"];
  validate [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="参数校验通过?"];
  ask [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="追问缺失参数"];
  call [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="调用外部工具"];
  success [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="调用成功?"];
  format [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="结构化结果 + 自然语言回复"];
  fallback [shape=box, style="rounded,filled", fillcolor="#FDE8E8", color="#C0392B", label="错误提示 / 重试 / 转工单"];
  chat [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="按普通问答处理"];
  start -> input -> detect;
  detect -> choose [label="是"];
  choose -> validate;
  validate -> ask [label="否"];
  ask -> validate;
  validate -> call [label="是"];
  call -> success;
  success -> format [label="是"];
  success -> fallback [label="否"];
  detect -> chat [label="否"];
  format -> end;
  fallback -> end;
  chat -> end;
""",
    ),
    "activity-06-rag": (
        "活动图：RAG 知识检索",
        """
  question [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="用户知识型问题"];
  retrieve [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="FAQ / 知识库召回候选"];
  rerank [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="LLM 相关性筛选 / 重排"];
  threshold [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="相关度达标?"];
  context [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="构建带引用上下文"];
  answer [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="生成带来源的回答"];
  clarify [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="澄清 / 给出通用建议 / 转工单"];
  start -> question -> retrieve -> rerank -> threshold;
  threshold -> context [label="是"];
  context -> answer -> end;
  threshold -> clarify [label="否"];
  clarify -> end;
""",
    ),
    "activity-07-order-status": (
        "活动图：订单状态查询",
        """
  intent [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="识别订单查询意图"];
  has_no [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="已有订单号?"];
  ask [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="追问订单号"];
  find [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="调用 find_order_by_no"];
  found [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="找到订单?"];
  detail [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="查询订单详情"];
  reply [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="返回状态/支付/商品/金额"];
  notfound [shape=box, style="rounded,filled", fillcolor="#FDE8E8", color="#C0392B", label="提示核对订单号"];
  start -> intent -> has_no;
  has_no -> ask [label="否"];
  ask -> find;
  has_no -> find [label="是"];
  find -> found;
  found -> detail [label="是"];
  detail -> reply -> end;
  found -> notfound [label="否"];
  notfound -> end;
""",
    ),
    "activity-08-travel-info": (
        "活动图：出行信息查询",
        """
  intent [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="识别出行信息意图"];
  mode [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="按订单号还是日期?"];
  by_order [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="查询订单明细快照"];
  by_date [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="按出行日期查询本人行程"];
  group [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="按订单/时间组织行程"];
  reply [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="返回日期/产品/出行人"];
  empty [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="有结果?"];
  none [shape=box, style="rounded,filled", fillcolor="#FDE8E8", color="#C0392B", label="告知当天无安排 / 换日期"];
  start -> intent -> mode;
  mode -> by_order [label="订单号"];
  mode -> by_date [label="日期"];
  by_order -> group;
  by_date -> group;
  group -> empty;
  empty -> reply [label="是"];
  empty -> none [label="否"];
  reply -> end;
  none -> end;
""",
    ),
    "activity-09-refund": (
        "活动图：退款申请",
        """
  intent [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="识别退款意图"];
  order [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="收集并校验订单号"];
  items [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="列出可退明细"];
  type [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="选择全额/部分退款"];
  amount [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="部分退款?"];
  input [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="收集退款金额与原因"];
  full [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="计算剩余可退金额"];
  confirm [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="复述并确认"];
  submit [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="幂等提交退款申请"];
  result [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="返回申请编号与处理预期"];
  conflict [shape=box, style="rounded,filled", fillcolor="#FDE8E8", color="#C0392B", label="冲突/超时 → 提示对账或修改"];
  start -> intent -> order -> items -> type -> amount;
  amount -> input [label="是"];
  amount -> full [label="否"];
  input -> confirm;
  full -> confirm;
  confirm -> submit -> result -> end;
  submit -> conflict [label="失败"];
  conflict -> end;
""",
    ),
    "activity-10-work-order": (
        "活动图：工单提交与查询",
        """
  intent [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="识别工单意图"];
  type [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="确定工单类型"];
  order [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="需要关联订单?"];
  collect [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="收集/校验订单号与描述"];
  desc [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="收集问题描述"];
  confirm [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="复述并确认"];
  create [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="幂等创建工单"];
  reply [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="返回工单号与处理预期"];
  query [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="用户查询进度?"];
  status [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="返回工单状态"];
  start -> intent -> type -> order;
  order -> collect [label="是"];
  order -> desc [label="否"];
  collect -> desc -> confirm -> create -> reply -> query;
  query -> status [label="是"];
  query -> end [label="否"];
  status -> end;
""",
    ),
    "activity-01-new-session": (
        "活动图：新建会话（UC-01）",
        """
  open [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="打开智能助手"];
  click [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="点击“新建会话”"];
  init [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="生成会话编号，绑定旅客与模型"];
  state [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="初始化消息历史 / 流程 / 短期记忆"];
  save [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="保存成功?"];
  chat [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="进入对话界面"];
  error [shape=box, style="rounded,filled", fillcolor="#FDE8E8", color="#C0392B", label="提示创建失败，可重试"];
  start -> open -> click -> init -> state -> save;
  save -> chat [label="是"];
  save -> error [label="否"];
  chat -> end;
  error -> end;
""",
    ),
    "activity-02-select-model": (
        "活动图：选择模型（UC-02）",
        """
  open [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="打开模型选择器"];
  load [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="读取系统已配置模型列表"];
  available [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="存在启用模型?"];
  select [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="从列表中选择模型"];
  valid [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="modelCode 合法?"];
  bind [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="绑定模型到会话"];
  no [shape=box, style="rounded,filled", fillcolor="#FDE8E8", color="#C0392B", label="提示无可用模型 / 联系管理员"];
  invalid [shape=box, style="rounded,filled", fillcolor="#FDE8E8", color="#C0392B", label="拒绝并提示重新选择"];
  start -> open -> load -> available;
  available -> select [label="是"];
  available -> no [label="否"];
  select -> valid;
  valid -> bind [label="是"];
  valid -> invalid [label="否"];
  invalid -> select;
  bind -> end;
  no -> end;
""",
    ),
    "activity-03-simple-qa": (
        "活动图：简单问答（UC-03）",
        """
  input [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="旅客输入问题"];
  intent [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="识别为闲聊 / 简单问答"];
  context [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="组装系统提示词与短期记忆"];
  call [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="调用所选模型"];
  reply [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="生成自然语言回复"];
  save [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="保存用户/助手消息"];
  start -> input -> intent -> context -> call -> reply -> save -> end;
""",
    ),
    "activity-04-streaming": (
        "活动图：流式输出（UC-04）",
        """
  send [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="发送消息并选择流式"];
  connect [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="建立 SSE 连接"];
  events [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="发送 session / intent / flow"];
  delta [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="发送 delta 文本片段"];
  more [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="生成完成?"];
  done [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="发送 done，落库并更新状态"];
  fail [shape=box, style="rounded,filled", fillcolor="#FDE8E8", color="#C0392B", label="发送 error 并结束"];
  start -> send -> connect -> events -> delta -> more;
  more -> delta [label="否"];
  more -> done [label="是"];
  done -> end;
  events -> fail [label="工具/模型错误", style=dashed];
  fail -> end;
""",
    ),
    "activity-12-work-order-submit": (
        "活动图：工单提交（UC-12）",
        """
  intent [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="识别工单提交意图"];
  type [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="确定工单类型"];
  order [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="需要关联订单?"];
  collect [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="收集/校验订单号"];
  desc [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="收集问题描述"];
  confirm [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="复述并确认"];
  create [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="幂等创建工单"];
  reply [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="返回工单号与处理预期"];
  start -> intent -> type -> order;
  order -> collect [label="是"];
  collect -> desc;
  order -> desc [label="否"];
  desc -> confirm -> create -> reply -> end;
""",
    ),
    "activity-13-work-order-query": (
        "活动图：工单查询（UC-13）",
        """
  intent [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="识别工单查询意图"];
  has_no [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="提供工单号?"];
  by_no [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="按工单号查询"];
  by_list [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="查询本人最近工单"];
  found [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="找到工单?"];
  reply [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="返回类型/状态/预期"];
  none [shape=box, style="rounded,filled", fillcolor="#FDE8E8", color="#C0392B", label="告知无工单，询问是否提交"];
  start -> intent -> has_no;
  has_no -> by_no [label="是"];
  has_no -> by_list [label="否"];
  by_no -> found;
  by_list -> found;
  found -> reply [label="是"];
  found -> none [label="否"];
  reply -> end;
  none -> end;
""",
    ),
    "activity-11-flow-switch": (
        "活动图：会话恢复与流程切换",
        """
  input [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="用户新输入"];
  active [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="存在活动流程?"];
  newtask [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="明确新任务?"];
  slot [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="按当前流程填充槽位"];
  suspend [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="暂存当前流程 (suspended)"];
  startnew [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="启动新流程"];
  complete [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="新流程完成/取消"];
  prompt [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="提示恢复挂起流程?"];
  resume [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="恢复栈顶流程与槽位"];
  endflow [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="保持挂起 / 结束"];
  start -> input -> active;
  active -> newtask [label="是"];
  active -> end [label="否"];
  newtask -> slot [label="否"];
  slot -> end;
  newtask -> suspend [label="是"];
  suspend -> startnew -> complete -> prompt;
  prompt -> resume [label="是"];
  prompt -> endflow [label="否"];
  resume -> end;
  endflow -> end;
""",
    ),
    "activity-12-faq-maintenance": (
        "活动图：FAQ / 知识库维护（运营，规划中）",
        """
  login [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="运营人员进入管理页"];
  choose [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="选择 FAQ / 知识库内容"];
  edit [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="新增 / 编辑内容"];
  review [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="审核通过?"];
  revise [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="返回修改"];
  publish [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="发布并更新检索索引"];
  audit [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="记录操作审计"];
  start -> login -> choose -> edit -> review;
  review -> publish [label="是"];
  review -> revise [label="否"];
  revise -> edit;
  publish -> audit -> end;
""",
    ),
    "activity-13-work-order-handling": (
        "活动图：工单处理（客服，规划中）",
        """
  login [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="客服人员登录工作台"];
  list [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="查看工单列表"];
  claim [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="领取 / 分配工单"];
  detail [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="查看订单与对话上下文"];
  contact [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="联系旅客 / 处理问题"];
  resolve [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="处理完成?"];
  close [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="填写处理结果并关闭"];
  escalate [shape=box, style="rounded,filled", fillcolor="#FDE8E8", color="#C0392B", label="升级 / 转交"];
  audit [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="记录处理审计"];
  start -> login -> list -> claim -> detail -> contact -> resolve;
  resolve -> close [label="是"];
  resolve -> escalate [label="否"];
  close -> audit -> end;
  escalate -> audit;
""",
    ),
}


BUSINESS_FLOW = f"""digraph G {{
{GRAPH_STYLE}
  rankdir=LR;
  label="智能客服基本业务流程";
  labelloc="t";
  start [shape=ellipse, style="filled", fillcolor="#0FA3A3", color="#0FA3A3", fontcolor="white", label="旅客"];

  a [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="选择模型\\n新建会话"];
  b [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="输入问题\\n(文本/业务对象)"];
  c [shape=diamond, style="filled", fillcolor="#FFF4D6", color="#D9A441", label="意图路由"];
  d [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="简单问答 / 闲聊"];
  e [shape=box, style="rounded,filled", fillcolor="#FFF7E6", color="#D9A441", label="任务型对话\\n状态机 + 槽位"];
  f [shape=box, style="rounded,filled", fillcolor="#FFF7E6", color="#D9A441", label="工具调用 / RAG"];
  g [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="模型生成回复"];
  h [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="SSE 流式输出"];
  i [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="更新短期 / 长期记忆"];
  end [shape=ellipse, style="filled", fillcolor="#D9A441", color="#D9A441", fontcolor="white", label="结束"];

  start -> a -> b -> c;
  c -> d [label="问答"];
  c -> e [label="任务"];
  c -> f [label="知识/工具"];
  d -> g; e -> f -> g;
  g -> h -> i -> end;
}}"""


ARCHITECTURE = f"""digraph G {{
{GRAPH_STYLE}
  rankdir=TB;
  label="智能客服系统技术架构";
  labelloc="t";
  compound=true;

  subgraph cluster_client {{
    label="前端层";
    fontsize=14; color="#0FA3A3"; style="rounded,dashed";
    ui [shape=box, style="rounded,filled", fillcolor="#EAF7F7", color="#0FA3A3", label="旅行客服 Web UI (Mock)\\n会话 / 模型选择 / 流式 / 记忆 / 工具 / RAG"];
  }}

  subgraph cluster_api {{
    label="API 层";
    fontsize=14; color="#0FA3A3"; style="rounded,dashed";
    api [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="FastAPI\\nSessions / Chat / SSE / Work Orders"];
    auth [shape=box, style="rounded,filled", fillcolor="#EAF2F8", color="#0B1F3A", label="X-User-Id\\n用户校验"];
  }}

  subgraph cluster_engine {{
    label="对话引擎";
    fontsize=14; color="#D9A441"; style="rounded,dashed";
    orch [shape=box, style="rounded,filled", fillcolor="#FFF7E6", color="#D9A441", label="ChatService\\n编排 / 并发锁"];
    sm [shape=box, style="rounded,filled", fillcolor="#FFF7E6", color="#D9A441", label="StateMachine\\n槽位 / 流程"];
    llm [shape=box, style="rounded,filled", fillcolor="#FFF7E6", color="#D9A441", label="LLM Adapter\\nMock / 真实模型"];
    mem [shape=box, style="rounded,filled", fillcolor="#FFF7E6", color="#D9A441", label="Memory\\n短期 / 长期"];
    rag [shape=box, style="rounded,filled", fillcolor="#FFF7E6", color="#D9A441", label="RAG\\nFAQ / 知识库"];
    tools [shape=box, style="rounded,filled", fillcolor="#FFF7E6", color="#D9A441", label="Tool Registry\\n订单 / 退款 / 工单"];
  }}

  subgraph cluster_data {{
    label="数据与外部服务";
    fontsize=14; color="#7A95A8"; style="rounded,dashed";
    mysql [shape=box, style="rounded,filled", fillcolor="#F3F6F8", color="#7A95A8", label="MySQL\\ntravel-data + cs_* 表"];
    td [shape=box, style="rounded,filled", fillcolor="#F3F6F8", color="#7A95A8", label="travel-data API\\n业务数据"];
    model [shape=box, style="rounded,filled", fillcolor="#F3F6F8", color="#7A95A8", label="LLM 服务\\n模型列表"];
    kb [shape=box, style="rounded,filled", fillcolor="#F3F6F8", color="#7A95A8", label="知识库\\nFAQ / 文档"];
  }}

  ui -> api; api -> auth; api -> orch;
  orch -> sm; orch -> llm; orch -> mem; orch -> rag; orch -> tools;
  mem -> mysql; rag -> kb; tools -> td; llm -> model;
  sm -> mysql; api -> mysql;
}}"""


DIAGRAMS = {
    "use-case-diagram": USE_CASE,
    "business-flow": BUSINESS_FLOW,
    "architecture": ARCHITECTURE,
    **{name: activity(title, body) for name, (title, body) in ACTIVITIES.items()},
}


def render(name: str, source: str) -> None:
    dot_path = ROOT / f"{name}.dot"
    svg_path = ROOT / f"{name}.svg"
    png_path = ROOT / f"{name}.png"
    engine = FDP_BIN if name == "use-case-diagram" else DOT_BIN
    dot_path.write_text(source, encoding="utf-8")
    subprocess.run(
        [engine, "-Tsvg", str(dot_path), "-o", str(svg_path)],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        [engine, "-Tpng", "-Gdpi=220", str(dot_path), "-o", str(png_path)],
        check=True,
        capture_output=True,
    )
    print(f"rendered {name}.svg / {name}.png")


if __name__ == "__main__":
    for name, source in DIAGRAMS.items():
        render(name, source)
