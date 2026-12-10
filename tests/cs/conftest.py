from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app.database as database_module
from app.database import fetch_all, fetch_one
from customer_service.init_db import init_cs_schema
from customer_service.main import app as cs_app

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


class TransactionalConnection:
    def __init__(self, connection):
        self._connection = connection

    def cursor(self, *args, **kwargs):
        return self._connection.cursor(*args, **kwargs)

    def commit(self) -> None:
        return None

    def rollback(self) -> None:
        return None

    def close(self) -> None:
        return None

    def __getattr__(self, name):
        return getattr(self._connection, name)


@pytest.fixture(scope="session", autouse=True)
def cs_schema():
    init_cs_schema()


@pytest.fixture(autouse=True)
def isolated_db_transaction(monkeypatch):
    connection = database_module.get_connection()
    wrapped = TransactionalConnection(connection)
    monkeypatch.setattr(database_module, "get_connection", lambda: wrapped)
    try:
        yield
    finally:
        connection.rollback()
        connection.close()


@pytest.fixture
def client():
    return TestClient(cs_app)


@pytest.fixture
def user_id():
    row = fetch_one(
        "SELECT id FROM users WHERE status_code <> 'inactive' ORDER BY id ASC LIMIT 1"
    )
    if row is None:
        pytest.skip("测试数据库没有可用用户")
    return int(row["id"])


@pytest.fixture
def other_user_id():
    rows = fetch_all(
        "SELECT id FROM users WHERE status_code <> 'inactive' ORDER BY id ASC LIMIT 2"
    )
    if len(rows) < 2:
        pytest.skip("测试数据库少于两个可用用户")
    return int(rows[1]["id"])
