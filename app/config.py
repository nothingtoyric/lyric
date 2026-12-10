import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


def env_int(name: str, default: int | None = None) -> int:
    """Parse an integer env var, tolerating inline ``#`` comments."""
    raw = os.environ.get(name)
    if raw is None:
        if default is None:
            raise KeyError(name)
        return default
    value = raw.split("#", 1)[0].strip()
    if not value:
        if default is None:
            raise ValueError(f"环境变量 {name} 不能为空")
        return default
    return int(value)


DB_CONFIG = {
    "host": os.environ["DB_HOST"],
    "port": env_int("DB_PORT"),
    "user": os.environ["DB_USER"],
    "password": os.environ["DB_PASSWORD"],
    "database": os.environ["DB_NAME"],
    "charset": "utf8mb4",
    "autocommit": False,
}

APP_PORT = env_int("APP_PORT")
DEMO_PAYMENT_SIGNATURE = os.environ.get(
    "DEMO_PAYMENT_SIGNATURE", "mock-payment-signature"
)
