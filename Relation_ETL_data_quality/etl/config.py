import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SCHEMA_FILE = ROOT / "sql" / "schema.sql"

# O'zbekiston Markaziy banki rasmiy kursi (1 birlik = N so'm)
RATE_DATE = "2026-12-26"
RATES = {"UZS": 1.0, "USD": 12186.46, "EUR": 13038.29, "RUB": 148.52}

# Oylik maosh shu oraliqdan tashqarida bo'lsa, noto'g'ri deb hisoblanadi
MIN_SALARY_UZS = 500_000
MAX_SALARY_UZS = 200_000_000

# O'rtacha hisoblash uchun sohada kamida shuncha real maosh bo'lishi kerak
MIN_SAMPLES = 1


def db_url() -> URL:
    load_dotenv(ROOT / ".env")
    missing = [k for k in ("DB_HOST", "DB_NAME", "DB_USER", "DB_PASSWORD") if not os.getenv(k)]
    if missing:
        raise SystemExit(f".env faylida quyidagilar yo'q: {', '.join(missing)}")
    return URL.create(
        "postgresql+psycopg",
        username=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host=os.environ["DB_HOST"],
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.environ["DB_NAME"],
    )
