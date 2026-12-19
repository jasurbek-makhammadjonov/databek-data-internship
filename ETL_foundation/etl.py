"""ETL: mandat.uzbmb.uz 2025 fayllari -> Azure SQL Server (abituriyent_2024).

Extract  : papkadagi (yoki .zip ichidagi) barcha CSV/Excel fayllar -> bitta DataFrame
Transform: 'TR class' -> Status (Grant / Kontrakt / Yiqilgan), 'Ball' -> float
Load     : Azure SQL'dagi abituriyent_2024 jadvaliga (qayta ishga tushirilganda dublikat bo'lmaydi)

Ulanish ma'lumotlari faqat muhit o'zgaruvchilaridan olinadi (.env.example ga qarang).
"""
import logging
import os
import sys
import tempfile
import zipfile
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text, types
from sqlalchemy.engine import URL

try:  # .env ixtiyoriy: bo'lsa o'qiydi, bo'lmasa oddiy muhit o'zgaruvchilari ishlaydi
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

TABLE_NAME = "abituriyent_2024"
DATA_PATH = os.getenv("DATA_PATH", "data")  # papka yoki .zip fayl
SUPPORTED = {".csv", ".xlsx", ".xls"}

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("etl")


# ----------------------------------------------------------------- EXTRACT
def _read_csv(path: Path) -> pd.DataFrame:
    last_err = None
    for enc in ("utf-8-sig", "utf-8", "cp1251", "latin-1"):
        try:
            # sep=None -> vergul / nuqta-vergul / tab ni o'zi aniqlaydi
            return pd.read_csv(path, dtype=str, sep=None, engine="python", encoding=enc)
        except UnicodeDecodeError as e:
            last_err = e
    raise last_err


def _read_excel(path: Path) -> pd.DataFrame:
    # barcha varaqlarni o'qib, birlashtiramiz
    sheets = pd.read_excel(path, dtype=str, sheet_name=None)
    return pd.concat(sheets.values(), ignore_index=True) if sheets else pd.DataFrame()


def extract(data_path: str) -> tuple[pd.DataFrame, int]:
    src = Path(data_path)
    if not src.exists():
        sys.exit(f"DATA_PATH topilmadi: {src.resolve()}")

    tmp = None
    if src.is_file() and src.suffix.lower() == ".zip":
        tmp = tempfile.TemporaryDirectory()
        with zipfile.ZipFile(src) as z:
            z.extractall(tmp.name)
        src = Path(tmp.name)

    files = sorted(
        p for p in src.rglob("*")
        if p.is_file() and p.suffix.lower() in SUPPORTED
        and not p.name.startswith(("~$", "."))
        and "__MACOSX" not in p.parts
    )
    if not files:
        sys.exit(f"{src} ichida CSV/Excel fayl topilmadi")

    frames = []
    for f in files:
        df = _read_excel(f) if f.suffix.lower() in {".xlsx", ".xls"} else _read_csv(f)
        df.columns = [str(c).strip() for c in df.columns]
        df["source_file"] = f.name
        log.info("o'qildi: %-40s %7d qator", f.name, len(df))
        frames.append(df)

    df_all = pd.concat(frames, ignore_index=True)
    if tmp:
        tmp.cleanup()
    return df_all, len(files)


# --------------------------------------------------------------- TRANSFORM
def tr_class_to_status(value) -> str:
    s = "" if pd.isna(value) else str(value)
    if "table-success" in s:
        return "Grant"
    if "table-warning" in s:
        return "Kontrakt"
    return "Yiqilgan"


def transform(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in ("TR class", "Ball"):
        if col not in df.columns:
            sys.exit(f"'{col}' ustuni yo'q. Mavjud ustunlar: {list(df.columns)}")

    df["Status"] = df["TR class"].map(tr_class_to_status)

    ball = df["Ball"].astype("string").str.strip().str.replace(",", ".", regex=False)
    df["Ball"] = pd.to_numeric(ball, errors="coerce").astype("float64")
    bad = int(df["Ball"].isna().sum())
    if bad:
        log.warning("Ball ustunida %d ta qiymat songa aylanmadi (NULL bo'ladi)", bad)

    log.info("Status taqsimoti:\n%s", df["Status"].value_counts().to_string())
    return df


# -------------------------------------------------------------------- LOAD
def get_engine():
    needed = ["AZURE_SQL_SERVER", "AZURE_SQL_DATABASE", "AZURE_SQL_USER", "AZURE_SQL_PASSWORD"]
    missing = [k for k in needed if not os.getenv(k)]
    if missing:
        sys.exit(f"Muhit o'zgaruvchilari berilmagan: {', '.join(missing)}")

    url = URL.create(
        "mssql+pyodbc",
        username=os.environ["AZURE_SQL_USER"],
        password=os.environ["AZURE_SQL_PASSWORD"],
        host=os.environ["AZURE_SQL_SERVER"],  # masalan: myserver.database.windows.net
        port=1433,
        database=os.environ["AZURE_SQL_DATABASE"],
        query={
            "driver": os.getenv("AZURE_SQL_DRIVER", "ODBC Driver 18 for SQL Server"),
            "Encrypt": "yes",
            "TrustServerCertificate": "no",
            "Connection Timeout": "60",
        },
    )
    return create_engine(url, fast_executemany=True)


def _sql_types(df: pd.DataFrame) -> dict:
    out = {}
    for col in df.columns:
        if col == "Ball":
            out[col] = types.Float()
        else:
            longest = df[col].astype("string").str.len().max()
            longest = 0 if pd.isna(longest) else int(longest)
            out[col] = types.NVARCHAR(500) if longest <= 500 else types.NVARCHAR(None)
    return out


def load(df: pd.DataFrame, engine) -> int:
    """Jadvalni to'liq almashtiradi (bitta tranzaksiyada) -> qayta ishga tushirsa ham dublikat bo'lmaydi."""
    with engine.begin() as conn:  # xato bo'lsa hammasi rollback
        conn.execute(text(f"DROP TABLE IF EXISTS dbo.{TABLE_NAME}"))
        df.to_sql(
            TABLE_NAME, conn, schema="dbo", if_exists="fail",
            index=False, chunksize=1000, dtype=_sql_types(df),
        )
        db_rows = conn.execute(text(f"SELECT COUNT(*) FROM dbo.{TABLE_NAME}")).scalar_one()

    if db_rows != len(df):
        raise RuntimeError(f"Qatorlar soni mos emas: DataFrame={len(df)}, jadval={db_rows}")
    return db_rows


# -------------------------------------------------------------------- MAIN
def main():
    df, n_files = extract(DATA_PATH)
    log.info("EXTRACT: %d ta fayl, jami %d qator", n_files, len(df))

    df = transform(df)

    if os.getenv("DRY_RUN") == "1":
        log.info("DRY_RUN=1 -> bazaga yuklanmadi")
        print(df.head(10).to_string())
        return

    rows = load(df, get_engine())
    log.info("LOAD: dbo.%s ga %d qator yuklandi (DataFrame bilan teng)", TABLE_NAME, rows)
    print(f"\nREADME uchun: fayllar soni = {n_files}, jami qatorlar = {len(df)}")


if __name__ == "__main__":
    main()
