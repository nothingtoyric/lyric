from app.database import fetch_all
from customer_service.init_db import init_cs_schema


def test_init_cs_schema_creates_tables_idempotently():
    init_cs_schema()
    init_cs_schema()

    rows = fetch_all("SHOW TABLES LIKE 'cs_%'")
    names = {next(iter(row.values())) for row in rows}

    assert {
        "cs_sessions",
        "cs_messages",
        "cs_flow_states",
        "cs_work_orders",
        "cs_refund_actions",
        "cs_faq_entries",
        "cs_knowledge_chunks",
        "cs_area_refs",
        "cs_traces",
        "cs_models",
        "cs_memories",
        "cs_tool_definitions",
    } <= names
