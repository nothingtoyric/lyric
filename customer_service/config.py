from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

from app.config import ROOT_DIR


@dataclass(frozen=True)
class CSConfig:
    app_port: int
    travel_data_base_url: str
    llm_mock: bool


def get_config() -> CSConfig:
    load_dotenv(ROOT_DIR / ".env", override=False)
    return CSConfig(
        app_port=int(os.environ.get("CS_APP_PORT", "8001")),
        travel_data_base_url=os.environ.get(
            "TRAVEL_DATA_BASE_URL", "http://127.0.0.1:8000/api/v1"
        ),
        llm_mock=os.environ.get("LLM_MOCK", "true").lower() in {"1", "true", "yes"},
    )
