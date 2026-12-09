from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


@pytest.fixture(autouse=True)
def isolated_db_transaction():
    """Override the travel-data DB fixture for CS unit tests.

    DB-backed CS tests will opt into their own fixture once MySQL
    credentials are available.
    """
    yield

