"""PostgreSQL'ga yuklash. Qayta ishga tushirilsa dublikat paydo bo'lmaydi (upsert)."""
import pandas as pd
from sqlalchemy import create_engine, text

from .config import SCHEMA_FILE, db_url


def records(df: pd.DataFrame) -> list[dict]:
    return df.astype(object).where(df.notna(), None).to_dict("records")


def upsert_dim(conn, sql: str, df: pd.DataFrame) -> None:
    conn.execute(text(sql), records(df))


def load(fact: pd.DataFrame, skills: pd.DataFrame) -> None:
    engine = create_engine(db_url())
    with engine.begin() as conn:  # bitta tranzaksiya: xato bo'lsa hammasi bekor qilinadi
        for statement in SCHEMA_FILE.read_text(encoding="utf-8").split(";"):
            if statement.strip():
                conn.execute(text(statement))

        upsert_dim(conn, """
            INSERT INTO dim_locations (country, city, is_remote)
            VALUES (:country, :city, :is_remote) ON CONFLICT DO NOTHING
        """, fact[["country", "city", "is_remote"]].drop_duplicates())
        upsert_dim(conn, """
            INSERT INTO dim_occupations (occupation_name)
            VALUES (:occupation) ON CONFLICT DO NOTHING
        """, fact[["occupation"]].drop_duplicates())
        upsert_dim(conn, """
            INSERT INTO dim_skills (skill_name)
            VALUES (:skill) ON CONFLICT DO NOTHING
        """, skills[["skill"]].drop_duplicates())

        locations = pd.read_sql(text("SELECT * FROM dim_locations"), conn)
        occupations = pd.read_sql(text("SELECT * FROM dim_occupations"), conn)
        dim_skills = pd.read_sql(text("SELECT * FROM dim_skills"), conn)

        rows = fact.merge(locations, on=["country", "city", "is_remote"], validate="m:1")
        rows = rows.merge(occupations, left_on="occupation", right_on="occupation_name", validate="m:1")

        columns = [
            "job_id", "location_key", "occupation_key", "job_name", "company_name", "job_type",
            "salary_raw", "original_currency", "salary_uzs", "salary_source", "created_at",
        ]
        updates = ", ".join(f"{c} = EXCLUDED.{c}" for c in columns[1:])
        conn.execute(text(f"""
            INSERT INTO fact_jobs ({", ".join(columns)})
            VALUES ({", ".join(":" + c for c in columns)})
            ON CONFLICT (job_id) DO UPDATE SET {updates}
        """), records(rows[columns]))

        bridge = skills.merge(dim_skills, left_on="skill", right_on="skill_name", validate="m:1")
        conn.execute(text("DELETE FROM bridge_job_skills WHERE job_id = ANY(:ids)"),
                     {"ids": fact["job_id"].tolist()})
        conn.execute(text("""
            INSERT INTO bridge_job_skills (job_id, skill_key)
            VALUES (:job_id, :skill_key) ON CONFLICT DO NOTHING
        """), records(bridge[["job_id", "skill_key"]]))

        for table in ("fact_jobs", "dim_locations", "dim_occupations", "dim_skills", "bridge_job_skills"):
            count = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar_one()
            print(f"[load] {table}: {count}")
