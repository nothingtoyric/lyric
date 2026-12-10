from pathlib import Path

import pymysql

from app.config import DB_CONFIG

SQL_DIR = Path(__file__).parent / "sql"


def init_cs_schema() -> None:
    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cursor:
            for sql_file in sorted(SQL_DIR.glob("*.sql")):
                sql = sql_file.read_text(encoding="utf-8")
                statements = [part.strip() for part in sql.split(";") if part.strip()]
                for statement in statements:
                    cursor.execute(statement)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    init_cs_schema()
    print("customer service schema initialized")
