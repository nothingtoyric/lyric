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
