from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pymysql

from app.config import DB_CONFIG

SQL_DIR = Path(__file__).parent / "sql"

MODELS: tuple[tuple[Any, ...], ...] = (
    (
        "deepseek-v3",
        "DeepSeek V3",
        "DeepSeek",
        "deepseek-chat",
        ["chat", "streaming", "tools"],
        "active",
        1,
        1,
    ),
    (
        "deepseek-r1",
        "DeepSeek R1",
        "DeepSeek",
        "deepseek-reasoner",
        ["chat", "reasoning", "streaming"],
        "active",
        2,
        0,
    ),
    (
        "claude-opus",
        "Claude Opus",
        "Anthropic",
        "claude-opus-4-1",
        ["chat", "reasoning", "streaming"],
        "active",
        3,
        0,
    ),
    (
        "mock-fast",
        "Mock Fast",
        "Local",
        "mock-fast",
        ["chat", "mock"],
        "active",
        4,
        0,
    ),
)

TOOLS: tuple[tuple[Any, ...], ...] = (
    (
        "get_order_status",
        "订单状态查询",
        "查询订单状态、支付和产品信息",
        {
            "type": "object",
            "properties": {"orderNo": {"type": "string"}},
            "required": ["orderNo"],
        },
        "local",
        None,
        3000,
        "active",
    ),
    (
        "get_weather",
        "天气查询",
        "按城市查询天气（演示 Mock 工具）",
        {
            "type": "object",
            "properties": {"city": {"type": "string"}},
            "required": ["city"],
        },
        "mock",
        None,
        3000,
        "active",
    ),
    (
        "search_faq",
        "FAQ 检索",
        "检索 FAQ 与知识库内容",
        {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
        "local",
        None,
        3000,
        "active",
    ),
)

FAQ_ENTRIES: tuple[tuple[str, str, str, str], ...] = (
    (
        "退款",
        "酒店订单可以免费取消吗？",
        "酒店订单在入住前 24 小时可免费取消；入住前 24 小时内取消将收取首晚房费。具体以订单详情中的退改规则为准。",
        "退改,退款,取消,政策",
    ),
    (
        "酒店",
        "酒店可以提前入住吗？",
        "标准入住时间为 14:00 后，离店时间为 12:00 前。提前入住需视房态，建议提前联系酒店确认。",
        "入住,提前入住,入住时间,离店",
    ),
    (
        "售后",
        "订单完成后如何申请发票？",
        "订单完成后可在订单详情中申请电子发票，通常 1–3 个工作日内开具；发票抬头需与订单信息一致。",
        "发票,开票,报销",
    ),
)

KNOWLEDGE_CHUNKS: tuple[tuple[str, str, str, str], ...] = (
    (
        "行李与托运规则",
        "交通",
        "经济舱通常包含 1 件 23kg 免费托运行李；具体额度以航司和舱位规则为准，低价票可能不含托运。",
        "行李,托运,登机",
    ),
    (
        "接送服务预约说明",
        "接送",
        "接送服务建议至少提前 4 小时预约；航班延误时请及时联系司机或客服更新到达时间。",
        "接送,机场,包车",
    ),
    (
        "会员积分抵扣说明",
        "会员",
        "会员积分可在下单时抵扣部分金额，积分抵扣比例和上限以订单结算页展示为准。",
        "积分,会员,抵扣",
    ),
)


def init_cs_schema() -> None:
    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cursor:
            for sql_file in sorted(SQL_DIR.glob("*.sql")):
                sql = sql_file.read_text(encoding="utf-8")
                statements = [part.strip() for part in sql.split(";") if part.strip()]
                for statement in statements:
                    cursor.execute(statement)
            _ensure_columns(cursor)
            _seed_phase2(cursor)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _columns(cursor, table: str) -> set[str]:
    cursor.execute(f"SHOW COLUMNS FROM {table}")
    return {str(row[0]) for row in cursor.fetchall()}


def _ensure_columns(cursor) -> None:
    session_columns = _columns(cursor, "cs_sessions")
    if "model_code" not in session_columns:
        cursor.execute(
            "ALTER TABLE cs_sessions ADD COLUMN model_code VARCHAR(64) NULL AFTER user_id"
        )

    trace_columns = _columns(cursor, "cs_traces")
    if "model_code" not in trace_columns:
        cursor.execute(
            "ALTER TABLE cs_traces ADD COLUMN model_code VARCHAR(64) NULL AFTER model_name"
        )
    if "memory_refs" not in trace_columns:
        cursor.execute(
            "ALTER TABLE cs_traces ADD COLUMN memory_refs JSON NULL AFTER model_code"
        )
    if "rag_refs" not in trace_columns:
        cursor.execute(
            "ALTER TABLE cs_traces ADD COLUMN rag_refs JSON NULL AFTER memory_refs"
        )


def _seed_phase2(cursor) -> None:
    for model in MODELS:
        cursor.execute(
            """
            INSERT IGNORE INTO cs_models (
                model_code, model_name, provider, model_id, capabilities,
                status_code, sort_order, is_default
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                model[0],
                model[1],
                model[2],
                model[3],
                json.dumps(model[4], ensure_ascii=False),
                model[5],
                model[6],
                model[7],
            ),
        )

    cursor.execute(
        """
        UPDATE cs_sessions s
        JOIN cs_models m ON m.is_default = 1 AND m.status_code = 'active'
        SET s.model_code = m.model_code
        WHERE s.model_code IS NULL
        """
    )

    for tool in TOOLS:
        cursor.execute(
            """
            INSERT IGNORE INTO cs_tool_definitions (
                tool_code, tool_name, description, input_schema,
                handler_type, endpoint, timeout_ms, status_code
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (
                tool[0],
                tool[1],
                tool[2],
                json.dumps(tool[3], ensure_ascii=False),
                tool[4],
                tool[5],
                tool[6],
                tool[7],
            ),
        )

    cursor.execute("SELECT COUNT(*) FROM cs_faq_entries")
    if int(cursor.fetchone()[0]) == 0:
        cursor.executemany(
            """
            INSERT INTO cs_faq_entries (category, question, answer, keywords, status_code)
            VALUES (%s, %s, %s, %s, 'active')
            """,
            FAQ_ENTRIES,
        )

    cursor.execute("SELECT COUNT(*) FROM cs_knowledge_chunks")
    if int(cursor.fetchone()[0]) == 0:
        cursor.executemany(
            """
            INSERT INTO cs_knowledge_chunks (
                document_title, category, content, keywords, status_code
            ) VALUES (%s, %s, %s, %s, 'active')
            """,
            KNOWLEDGE_CHUNKS,
        )


if __name__ == "__main__":
    init_cs_schema()
    print("customer service schema initialized")
