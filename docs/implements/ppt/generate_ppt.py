"""Generate the business-style training presentation."""

from __future__ import annotations

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

BASE = Path(__file__).resolve().parent
DOCS = BASE.parents[1]
DIAGRAMS = DOCS / "prd" / "diagrams"
OUT = BASE / "智能客服系统-实训汇报.pptx"

NAVY = RGBColor(0x0B, 0x1F, 0x3A)
DEEP = RGBColor(0x12, 0x3B, 0x5E)
TEAL = RGBColor(0x0F, 0xA3, 0xA3)
GOLD = RGBColor(0xD9, 0xA4, 0x41)
LIGHT = RGBColor(0xF3, 0xF6, 0xF8)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GRAY = RGBColor(0x5B, 0x6B, 0x7A)
PALE = RGBColor(0xEA, 0xF7, 0xF7)
RED = RGBColor(0xC0, 0x39, 0x2B)

FONT = "Microsoft YaHei"
SW = Inches(13.333)
SH = Inches(7.5)


def _set_font(run, size: int, color: RGBColor, bold: bool = False) -> None:
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    rpr = run._r.get_or_add_rPr()
    ea = rpr.find(qn("a:ea"))
    if ea is None:
        ea = rpr.makeelement(qn("a:ea"), {})
        rpr.append(ea)
    ea.set("typeface", FONT)


def add_text(
    slide,
    text: str,
    left,
    top,
    width,
    height,
    size: int = 18,
    color: RGBColor = NAVY,
    bold: bool = False,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    spacing: float = 1.15,
):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    lines = text.split("\n")
    for index, line in enumerate(lines):
        p = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        run = p.add_run()
        run.text = line
        _set_font(run, size, color, bold)
    return box


def add_rect(slide, left, top, width, height, fill, line=None, radius=True):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = line if line else fill
    shape.line.width = Pt(1)
    if radius:
        shape.adjustments[0] = 0.08
    return shape


def add_bg(slide, color: RGBColor = WHITE) -> None:
    bg = slide.background
    bg.fill.solid()
    bg.fill.fore_color.rgb = color


def add_header(slide, title: str, kicker: str = "") -> None:
    add_bg(slide, WHITE)
    add_rect(slide, Inches(0.65), Inches(0.45), Inches(0.09), Inches(0.62), TEAL, radius=False)
    if kicker:
        add_text(slide, kicker, Inches(0.9), Inches(0.38), Inches(8), Inches(0.25), 11, TEAL, True)
        add_text(slide, title, Inches(0.9), Inches(0.62), Inches(11.5), Inches(0.5), 26, NAVY, True)
    else:
        add_text(slide, title, Inches(0.9), Inches(0.48), Inches(11.5), Inches(0.6), 28, NAVY, True)
    add_rect(slide, Inches(0.9), Inches(1.22), Inches(11.6), Inches(0.025), GOLD, radius=False)


def add_footer(slide, number: int) -> None:
    add_text(slide, "旅游智能客服系统 · 实训项目", Inches(0.65), Inches(7.08), Inches(7), Inches(0.25), 9, GRAY)
    add_text(slide, f"{number:02d}", Inches(12.1), Inches(7.05), Inches(0.6), Inches(0.3), 10, TEAL, True, PP_ALIGN.RIGHT)


def add_image_fit(slide, path: Path, left, top, max_w, max_h):
    with Image.open(path) as image:
        image_w, image_h = image.size
    scale = min(max_w / image_w, max_h / image_h)
    width = int(image_w * scale)
    height = int(image_h * scale)
    x = left + (max_w - width) // 2
    y = top + (max_h - height) // 2
    slide.shapes.add_picture(str(path), x, y, width=width, height=height)


def add_card(slide, left, top, width, height, title, body, accent=TEAL):
    add_rect(slide, left, top, width, height, LIGHT, line=RGBColor(0xDD, 0xE6, 0xEC))
    add_rect(slide, left, top, Inches(0.08), height, accent, radius=False)
    add_text(slide, title, left + Inches(0.3), top + Inches(0.22), width - Inches(0.45), Inches(0.4), 17, NAVY, True)
    add_text(slide, body, left + Inches(0.3), top + Inches(0.72), width - Inches(0.5), height - Inches(0.85), 12, GRAY, spacing=1.25)


def add_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


def build() -> None:
    prs = Presentation()
    prs.slide_width = SW
    prs.slide_height = SH
    blank = prs.slide_layouts[6]

    # 1 Cover
    slide = prs.slides.add_slide(blank)
    add_bg(slide, NAVY)
    add_rect(slide, Inches(0), Inches(0), SW, Inches(0.08), TEAL, radius=False)
    add_text(slide, "TRAVELMIND · PRACTICE PROJECT", Inches(0.9), Inches(0.9), Inches(9), Inches(0.3), 12, TEAL, True)
    add_text(slide, "旅游智能客服系统", Inches(0.9), Inches(1.55), Inches(11), Inches(0.9), 42, WHITE, True)
    add_text(slide, "实训项目汇报", Inches(0.9), Inches(2.45), Inches(8), Inches(0.6), 26, GOLD, True)
    add_text(
        slide,
        "混合 LLM + 状态机  ·  模型选择  ·  双记忆  ·  流式输出  ·  Tools + RAG",
        Inches(0.9),
        Inches(3.25),
        Inches(11.5),
        Inches(0.4),
        14,
        RGBColor(0xC9, 0xD6, 0xE2),
    )
    add_rect(slide, Inches(0.9), Inches(4.15), Inches(3.2), Inches(0.04), GOLD, radius=False)
    add_text(slide, "业务需求对齐 · 架构设计 · 可运行实现 · 质量验证", Inches(0.9), Inches(4.45), Inches(9), Inches(0.35), 14, WHITE)
    add_text(slide, "2026-12-10", Inches(0.9), Inches(6.55), Inches(4), Inches(0.3), 11, RGBColor(0x9F, 0xB3, 0xC6))
    add_notes(slide, "开场：介绍项目定位——面向在线旅游场景的智能客服实训项目，重点展示从需求到可运行实现、再到质量验证的完整闭环。")

    # 2 Agenda
    slide = prs.slides.add_slide(blank)
    add_header(slide, "汇报目录", "AGENDA")
    items = [
        ("01", "项目简介与背景", "目标、范围、痛点与卖点"),
        ("02", "业务流程与用例", "基本流程、用例图、活动图"),
        ("03", "技术栈与架构", "选型理由、系统架构"),
        ("04", "核心能力与创新", "混合引擎、记忆、流式、Tools + RAG"),
        ("05", "测试质量与展望", "验证结果、后续路线"),
    ]
    y = Inches(1.65)
    for number, title, desc in items:
        add_text(slide, number, Inches(1.0), y, Inches(0.8), Inches(0.55), 24, TEAL, True)
        add_text(slide, title, Inches(1.85), y - Inches(0.02), Inches(4.2), Inches(0.45), 19, NAVY, True)
        add_text(slide, desc, Inches(6.1), y + Inches(0.02), Inches(5.5), Inches(0.35), 12, GRAY)
        add_rect(slide, Inches(1.85), y + Inches(0.6), Inches(10.3), Inches(0.012), RGBColor(0xE3, 0xEA, 0xEF), radius=False)
        y += Inches(0.92)
    add_footer(slide, 2)
    add_notes(slide, "目录：先讲为什么做，再讲怎么做，最后讲验证与未来规划。")

    # 3 Project intro
    slide = prs.slides.add_slide(blank)
    add_header(slide, "项目简介", "PROJECT OVERVIEW")
    add_text(
        slide,
        "面向在线旅游场景的智能客服系统：让旅客用自然语言完成产品咨询、订单与行程查询、退款和工单提交。",
        Inches(0.9),
        Inches(1.55),
        Inches(11.4),
        Inches(0.7),
        16,
        NAVY,
    )
    add_card(slide, Inches(0.9), Inches(2.55), Inches(3.7), Inches(3.5), "项目目标", "自动识别意图\n多轮任务对话\n上下文持续利用\n会话可恢复\n工具与知识检索", TEAL)
    add_card(slide, Inches(4.8), Inches(2.55), Inches(3.7), Inches(3.5), "本期范围", "旅客侧完整对话\n订单/出行/退款/工单\n模型选择与双记忆\nSSE 流式输出\n自定义工具 + RAG", GOLD)
    add_card(slide, Inches(8.7), Inches(2.55), Inches(3.7), Inches(3.5), "交付物", "PRD 与用例/活动图\ncustomer_service 服务\n32 个自动化测试\n前端 Mock + start.bat\n商务汇报 PPT", DEEP)
    add_text(slide, "16 个用例   ·   16 张活动图   ·   32 个测试通过", Inches(0.9), Inches(6.35), Inches(11), Inches(0.4), 14, TEAL, True)
    add_footer(slide, 3)
    add_notes(slide, "项目定位：不是单点问答，而是覆盖旅行服务链路的可控智能客服。")

    # 4 Background
    slide = prs.slides.add_slide(blank)
    add_header(slide, "项目背景与痛点", "WHY NOW")
    pains = [
        ("咨询高频", "产品、订单、出行、售后咨询量大，人工响应成本高。"),
        ("信息分散", "产品、订单、退款、工单数据分散，旅客需要多次描述。"),
        ("体验不一致", "不同客服口径不一，政策解释容易出错。"),
        ("流程不可控", "纯 LLM 对话容易跑偏，任务状态难以追踪。"),
    ]
    x = Inches(0.9)
    for index, (title, body) in enumerate(pains):
        add_rect(slide, x, Inches(1.6), Inches(2.85), Inches(2.4), LIGHT, line=RGBColor(0xDD, 0xE6, 0xEC))
        add_text(slide, f"0{index + 1}", x + Inches(0.2), Inches(1.78), Inches(0.6), Inches(0.4), 18, TEAL, True)
        add_text(slide, title, x + Inches(0.2), Inches(2.18), Inches(2.4), Inches(0.4), 16, NAVY, True)
        add_text(slide, body, x + Inches(0.2), Inches(2.62), Inches(2.45), Inches(1.1), 11, GRAY, spacing=1.25)
        x += Inches(3.0)
    add_rect(slide, Inches(0.9), Inches(4.5), Inches(11.5), Inches(1.35), PALE, line=TEAL)
    add_text(
        slide,
        "“让旅客用自然语言完成查询与售后，让业务流程可控、可追溯。”",
        Inches(1.2),
        Inches(4.85),
        Inches(10.9),
        Inches(0.6),
        20,
        DEEP,
        True,
        PP_ALIGN.CENTER,
    )
    add_footer(slide, 4)
    add_notes(slide, "痛点归纳为供给分散、服务高频、口径不一致、流程不可控四个维度。")

    # 5 Selling points
    slide = prs.slides.add_slide(blank)
    add_header(slide, "项目卖点", "VALUE PROPOSITION")
    points = [
        ("模型可选", "系统配置模型列表\n避免任意模型调用"),
        ("双记忆", "短期会话上下文\n长期用户偏好"),
        ("流式体验", "SSE 逐字输出\n首 token ≤ 3s"),
        ("工具调用", "订单/退款/工单\n白名单 + 参数校验"),
        ("RAG 引用", "FAQ/知识库检索\n回答带来源"),
        ("状态机", "任务流程可控\n不编造业务事实"),
    ]
    x, y = Inches(0.9), Inches(1.55)
    for index, (title, body) in enumerate(points):
        col = index % 3
        row = index // 3
        left = x + col * Inches(3.95)
        top = y + row * Inches(2.35)
        add_card(slide, left, top, Inches(3.6), Inches(2.0), title, body, TEAL if index % 2 == 0 else GOLD)
    add_footer(slide, 5)
    add_notes(slide, "六个卖点：模型可控、记忆分层、流式体验、工具白名单、RAG 引用、状态机约束。")

    # 6 Business flow
    slide = prs.slides.add_slide(blank)
    add_header(slide, "基本业务流程", "CUSTOMER JOURNEY")
    add_image_fit(slide, DIAGRAMS / "business-flow.png", Inches(0.65), Inches(1.5), Inches(12.0), Inches(3.7))
    steps = [
        ("1", "模型/会话"),
        ("2", "输入问题"),
        ("3", "意图路由"),
        ("4", "工具/RAG"),
        ("5", "流式回复"),
        ("6", "更新记忆"),
    ]
    x = Inches(0.9)
    for number, text in steps:
        add_text(slide, number, x, Inches(5.55), Inches(0.35), Inches(0.3), 13, TEAL, True)
        add_text(slide, text, x + Inches(0.35), Inches(5.55), Inches(1.5), Inches(0.4), 10, GRAY)
        x += Inches(1.95)
    add_footer(slide, 6)
    add_notes(slide, "业务主链路：模型选择与会话创建后，按意图进入问答、任务或知识检索，最终流式回复并更新记忆。")

    # 7 Tech stack
    slide = prs.slides.add_slide(blank)
    add_header(slide, "技术栈与选型", "TECH STACK")
    rows = [
        ("后端", "Python 3.12 / FastAPI / Pydantic 2"),
        ("数据", "MySQL（travel-data 业务表 + cs_* 客服表）"),
        ("HTTP", "httpx（调用 travel-data、LLM 适配层）"),
        ("对话", "混合 LLM + 状态机；Mock LLM 可测试"),
        ("前端", "原生 HTML/CSS/JS Mock，无构建依赖"),
        ("工具链", "uv / pytest / ruff / pyright / Graphviz / python-pptx"),
    ]
    y = Inches(1.65)
    for label, value in rows:
        add_text(slide, label, Inches(1.0), y, Inches(1.6), Inches(0.4), 13, TEAL, True)
        add_text(slide, value, Inches(2.6), y, Inches(9.6), Inches(0.4), 14, NAVY)
        add_rect(slide, Inches(1.0), y + Inches(0.55), Inches(11.4), Inches(0.01), RGBColor(0xE3, 0xEA, 0xEF), radius=False)
        y += Inches(0.72)
    add_text(slide, "选型原则：轻量、可测试、与现有 travel-data 服务低耦合。", Inches(1.0), Inches(6.15), Inches(11), Inches(0.4), 12, GRAY)
    add_footer(slide, 7)
    add_notes(slide, "技术栈围绕可测试与低耦合：独立 FastAPI 服务、HTTP 调数据服务、Mock LLM 保证离线测试。")

    # 8 Architecture
    slide = prs.slides.add_slide(blank)
    add_header(slide, "系统架构", "ARCHITECTURE")
    add_image_fit(slide, DIAGRAMS / "architecture.png", Inches(0.5), Inches(1.45), Inches(8.7), Inches(5.2))
    bullets = [
        "独立 customer_service 服务，端口 8001",
        "共享 MySQL，客服表统一 cs_ 前缀",
        "HTTP 调 travel-data，业务规则不重复",
        "LLM 适配层 / 工具 / RAG 可插拔",
        "单会话锁 + 幂等 + trace 预留",
    ]
    add_rect(slide, Inches(9.45), Inches(1.55), Inches(3.35), Inches(4.9), PALE, line=TEAL)
    add_text(slide, "架构要点", Inches(9.7), Inches(1.8), Inches(2.8), Inches(0.4), 16, NAVY, True)
    y = Inches(2.3)
    for item in bullets:
        add_text(slide, "•", Inches(9.7), y, Inches(0.2), Inches(0.3), 13, TEAL, True)
        add_text(slide, item, Inches(9.95), y, Inches(2.65), Inches(0.6), 10, GRAY)
        y += Inches(0.78)
    add_footer(slide, 8)
    add_notes(slide, "架构：API → ChatService → 状态机/LLM/记忆/RAG/工具；外部依赖 travel-data 与 MySQL。")

    # 9 Use case view
    slide = prs.slides.add_slide(blank)
    add_header(slide, "用例视图", "USE CASES")
    add_image_fit(slide, DIAGRAMS / "use-case-diagram.png", Inches(0.55), Inches(1.35), Inches(12.2), Inches(5.45))
    add_text(slide, "旅客  ·  客服  ·  运营  ·  travel-data  ·  LLM  ·  知识库", Inches(0.9), Inches(6.85), Inches(11), Inches(0.3), 10, GRAY)
    add_footer(slide, 9)
    add_notes(slide, "用例图覆盖 16 个用例，当前实现集中在旅客侧订单查询；其余按 Phase 2/3 规划。")

    # 10 Core capabilities
    slide = prs.slides.add_slide(blank)
    add_header(slide, "核心能力", "CORE CAPABILITIES")
    cards = [
        ("混合引擎", "LLM 负责意图/生成\n状态机负责槽位/流程\n工具结果优先，不编造"),
        ("模型选择", "cs_models 注册表\n列表内选择\n非法模型拒绝"),
        ("双记忆", "最近 20 条短期上下文\n长期偏好/事实\n用户可查看删除"),
        ("流式输出", "SSE 事件\n首 token ≤ 3s\n断连续传 trace"),
        ("Tools + RAG", "工具白名单 + Schema\nFAQ/知识库召回\n回答带来源"),
    ]
    x = Inches(0.75)
    for title, body in cards:
        add_card(slide, x, Inches(1.6), Inches(2.35), Inches(3.9), title, body, TEAL if cards.index((title, body)) % 2 == 0 else GOLD)
        x += Inches(2.45)
    add_text(slide, "核心原则：业务事实来自工具/知识库，流程由状态机约束，模型只负责理解与表达。", Inches(0.9), Inches(6.2), Inches(11.5), Inches(0.4), 13, DEEP, True)
    add_footer(slide, 10)
    add_notes(slide, "五项核心能力对应新增需求 1.1–1.4；实现上坚持事实可追溯、流程可控。")

    # 11 Business innovation
    slide = prs.slides.add_slide(blank)
    add_header(slide, "业务创新", "BUSINESS INNOVATION")
    items = [
        ("全链路旅行服务", "产品咨询、订单、出行、退款、工单统一入口，减少旅客重复描述。"),
        ("人工兜底闭环", "系统无法处理时生成工单，保留对话与订单上下文，便于客服跟进。"),
        ("可配置流程", "任务流程与工具通过注册/配置扩展，新增场景不改对话核心。"),
    ]
    y = Inches(1.7)
    for index, (title, body) in enumerate(items):
        add_rect(slide, Inches(0.9), y, Inches(11.4), Inches(1.35), LIGHT, line=RGBColor(0xDD, 0xE6, 0xEC))
        add_text(slide, f"0{index + 1}", Inches(1.15), y + Inches(0.3), Inches(0.7), Inches(0.5), 22, GOLD, True)
        add_text(slide, title, Inches(1.95), y + Inches(0.22), Inches(3.2), Inches(0.4), 17, NAVY, True)
        add_text(slide, body, Inches(5.2), y + Inches(0.25), Inches(6.7), Inches(0.8), 12, GRAY)
        y += Inches(1.55)
    add_footer(slide, 11)
    add_notes(slide, "业务创新：全链路、工单闭环、流程可配置，直接对应旅客与客服的真实协作场景。")

    # 12 Technical innovation
    slide = prs.slides.add_slide(blank)
    add_header(slide, "技术创新", "TECH INNOVATION")
    items = [
        ("LLM + 状态机", "LLM 负责理解与生成，状态机保证槽位、流程和工具调用确定性。"),
        ("工具白名单", "注册表 + JSON Schema 校验 + 超时/错误映射，避免模型任意调用。"),
        ("RAG 引用", "检索 → 重排 → 阈值 → 带来源回答；无匹配不强答。"),
        ("双记忆分层", "短期消息窗口 + 长期偏好库；按用户隔离，可删除。"),
    ]
    x, y = Inches(0.9), Inches(1.7)
    for index, (title, body) in enumerate(items):
        col = index % 2
        row = index // 2
        left = x + col * Inches(5.85)
        top = y + row * Inches(2.25)
        add_card(slide, left, top, Inches(5.5), Inches(1.9), title, body, TEAL if index % 2 == 0 else GOLD)
    add_text(slide, "工程质量：幂等键、同会话串行锁、trace、纯逻辑可脱库测试。", Inches(0.9), Inches(6.35), Inches(11.5), Inches(0.4), 12, GRAY)
    add_footer(slide, 12)
    add_notes(slide, "技术创新集中在可控性、可追溯与可测试：状态机、工具白名单、RAG 引用、双记忆和并发/幂等设计。")

    # 13 Test quality
    slide = prs.slides.add_slide(blank)
    add_header(slide, "测试与质量", "QUALITY")
    metrics = [
        ("32", "客服测试通过"),
        ("26", "Phase 1 验收用例"),
        ("65", "全仓库测试收集"),
        ("0", "ruff / pyright 问题"),
    ]
    x = Inches(0.9)
    for value, label in metrics:
        add_rect(slide, x, Inches(1.65), Inches(2.75), Inches(1.6), LIGHT, line=RGBColor(0xDD, 0xE6, 0xEC))
        add_text(slide, value, x + Inches(0.2), Inches(1.85), Inches(2.2), Inches(0.6), 30, TEAL if value != "0" else GOLD, True)
        add_text(slide, label, x + Inches(0.2), Inches(2.55), Inches(2.3), Inches(0.35), 11, GRAY)
        x += Inches(3.0)
    add_text(slide, "独立代码审查与修复", Inches(0.9), Inches(3.7), Inches(5), Inches(0.4), 17, NAVY, True)
    fixes = [
        "C1：不存在但数字合法的用户 → 401（不再 500）",
        "I1：同一会话并发消息 → 进程内串行锁",
        "I2：订单回复补齐订单类型/产品/金额/时间",
        "质量：标准错误包裹、取消清槽位、lastActivityAt、纯单测脱库",
    ]
    y = Inches(4.2)
    for item in fixes:
        add_text(slide, "•", Inches(1.0), y, Inches(0.2), Inches(0.3), 13, TEAL, True)
        add_text(slide, item, Inches(1.3), y, Inches(10.8), Inches(0.35), 12, GRAY)
        y += Inches(0.42)
    add_text(slide, "说明：现有 travel-data 全量测试需完整种子库；隔离测试库仅含最小夹具，未在本环境跑全量。", Inches(0.9), Inches(6.25), Inches(11.5), Inches(0.4), 10, RED)
    add_footer(slide, 13)
    add_notes(slide, "测试与质量：客服套件 32 个测试通过；审查发现的 500、并发与回复字段问题已修复。")

    # 14 Outlook
    slide = prs.slides.add_slide(blank)
    add_header(slide, "项目展望", "ROADMAP")
    phases = [
        ("Phase 1", "已完成", "会话、订单状态查询、非流式、Mock LLM、基础测试"),
        ("Phase 2", "进行中", "模型列表、短期/长期记忆、SSE、工具注册、RAG"),
        ("Phase 3", "规划中", "客服工作台、运营知识库管理、真实模型、向量检索"),
    ]
    x = Inches(0.9)
    for index, (phase, status, body) in enumerate(phases):
        add_rect(slide, x, Inches(1.7), Inches(3.7), Inches(3.8), LIGHT, line=TEAL if index < 2 else RGBColor(0xDD, 0xE6, 0xEC))
        add_text(slide, phase, x + Inches(0.3), Inches(1.95), Inches(3.0), Inches(0.4), 18, NAVY, True)
        add_text(slide, status, x + Inches(0.3), Inches(2.45), Inches(3.0), Inches(0.35), 12, TEAL if index < 2 else GOLD, True)
        add_text(slide, body, x + Inches(0.3), Inches(2.95), Inches(3.1), Inches(1.8), 11, GRAY, spacing=1.3)
        x += Inches(3.95)
    add_text(slide, "最终目标：从可演示的智能客服实训项目，演进为可运营、可审计的生产级服务。", Inches(0.9), Inches(5.95), Inches(11.5), Inches(0.4), 12, DEEP, True)
    add_footer(slide, 14)
    add_notes(slide, "路线：Phase 1 已完成；Phase 2 是本次新增的模型/记忆/流式/工具/RAG；Phase 3 进入工作台与生产化。")

    # 15 Deliverables
    slide = prs.slides.add_slide(blank)
    add_header(slide, "交付物清单", "DELIVERABLES")
    items = [
        ("需求", "PRD V1、智能助手模块补充说明、用例说明书"),
        ("图表", "用例图、16 张活动图、业务流程/架构图（SVG + PNG）"),
        ("代码", "customer_service 服务、cs_* 数据表、32 个测试"),
        ("前端", "app/frontend Mock 界面、app/start.bat 一键启动"),
        ("汇报", "本 PPT（docs/implements/ppt）"),
    ]
    y = Inches(1.7)
    for title, body in items:
        add_text(slide, title, Inches(1.0), y, Inches(1.2), Inches(0.35), 15, TEAL, True)
        add_text(slide, body, Inches(2.3), y, Inches(10.0), Inches(0.35), 13, NAVY)
        add_rect(slide, Inches(1.0), y + Inches(0.5), Inches(11.3), Inches(0.01), RGBColor(0xE3, 0xEA, 0xEF), radius=False)
        y += Inches(0.9)
    add_text(slide, "所有产物位于仓库 docs/ 与 app/ 目录，可直接演示与复现。", Inches(0.9), Inches(6.3), Inches(11.5), Inches(0.4), 11, GRAY)
    add_footer(slide, 15)
    add_notes(slide, "交付物按需求、图表、代码、前端、汇报五类归档，路径见仓库。")

    # 16 Thanks
    slide = prs.slides.add_slide(blank)
    add_bg(slide, NAVY)
    add_rect(slide, Inches(0), Inches(0), SW, Inches(0.08), TEAL, radius=False)
    add_text(slide, "谢谢", Inches(0.9), Inches(2.2), Inches(6), Inches(0.9), 46, WHITE, True)
    add_text(slide, "欢迎提问与交流", Inches(0.9), Inches(3.2), Inches(6), Inches(0.5), 22, GOLD)
    add_text(slide, "旅游智能客服系统 · 实训项目", Inches(0.9), Inches(4.1), Inches(6), Inches(0.4), 14, RGBColor(0xC9, 0xD6, 0xE2))
    add_notes(slide, "结束页：感谢评审，欢迎提问。")

    prs.save(OUT)
    print(f"saved {OUT}")


if __name__ == "__main__":
    build()
