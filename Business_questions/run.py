"""2-topshiriq: kanallarni bazaga qo'shadi va tahlil so'rovlarini ishga tushiradi.

Avval 1-topshiriq bajarilgan bo'lishi kerak (python main.py).
Ishga tushirish: python -m task2.run
"""
import re
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

from etl.config import DATA_DIR, db_url

SQL_FILE = Path(__file__).with_name("analysis.sql")


def read_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / name, dtype=str, encoding="utf-8-sig")


def add_channels(conn) -> None:
    """jobs.message_id -> messages.id -> messages.chat_id -> channels.chat_id"""
    jobs, messages, channels = read_csv("jobs.csv"), read_csv("messages.csv"), read_csv("channels.csv")
    names = dict(zip(channels["chat_id"], channels["title"]))
    chats = dict(zip(messages["id"], messages["chat_id"]))
    channel = jobs["message_id"].map(chats).map(names).fillna("Unknown")
    rows = [{"job_id": int(i), "channel": c} for i, c in zip(jobs["id"], channel)]

    conn.execute(text("""
        CREATE TABLE IF NOT EXISTS dim_channels (
            channel_key  SERIAL PRIMARY KEY,
            channel_name TEXT NOT NULL UNIQUE
        )
    """))
    conn.execute(text(
        "ALTER TABLE fact_jobs ADD COLUMN IF NOT EXISTS channel_key INTEGER REFERENCES dim_channels"
    ))
    conn.execute(text(
        "INSERT INTO dim_channels (channel_name) VALUES (:channel) ON CONFLICT DO NOTHING"
    ), [{"channel": c} for c in channel.unique()])
    conn.execute(text("""
        UPDATE fact_jobs SET channel_key =
            (SELECT channel_key FROM dim_channels WHERE channel_name = :channel)
        WHERE job_id = :job_id
    """), rows)


def main() -> None:
    parts = re.split(r"^-- @(q\d) (.*)$", SQL_FILE.read_text(encoding="utf-8"), flags=re.M)
    engine = create_engine(db_url())
    with engine.begin() as conn:
        add_channels(conn)
        # parts[0] - view; keyin (raqam, sarlavha, so'rov) uchliklari
        conn.exec_driver_sql(parts[0].replace("%", "%%"))
        for title, query in zip(parts[2::3], parts[3::3]):
            result = conn.exec_driver_sql(query.replace("%", "%%"))
            table = pd.DataFrame(result.fetchall(), columns=list(result.keys()))
            print(f"\n=== {title} ===")
            print(table.to_string(index=False))


if __name__ == "__main__":
    main()
