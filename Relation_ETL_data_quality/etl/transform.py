import re

import pandas as pd

from .config import MIN_SAMPLES
from .salary import parse_salary
from .text import clean_text

UNKNOWN = "Unknown"
COUNTRIES = {
    "o'zbekiston": "Uzbekistan", "oʼzbekiston": "Uzbekistan", "ozbekiston": "Uzbekistan",
    "uzbekistan": "Uzbekistan", "rossiya": "Russia", "russia": "Russia",
}
CITIES = {
    "tashkent": "Toshkent", "toshkent shahri": "Toshkent", "fargona": "Farg'ona",
    "fergana": "Farg'ona", "andijan": "Andijon", "samarkand": "Samarqand",
    "bukhara": "Buxoro", "moskva": "Moscow", "krasnyar": "Krasnoyarsk",
}
# Bir xil kasbning turli yozilishlari
OCCUPATIONS = {
    "sales manager": "Sotuv menejeri", "salesperson": "Sotuvchi", "seller": "Sotuvchi",
    "sales representative": "Sotuvchi", "cashier": "Kassir", "cook": "Oshpaz", "chef": "Oshpaz",
    "courier": "Kuryer", "driver": "Haydovchi", "cleaner": "Farrosh", "teacher": "O'qituvchi",
}


def proper(value: str) -> str:
    return value[:1].upper() + value[1:]


def build_locations(raw: pd.DataFrame) -> pd.DataFrame:
    df = pd.DataFrame({"job_id": raw["job_id"].astype(int)})
    country = raw["country"].map(clean_text)
    city = raw["city"].map(clean_text)
    df["country"] = country.map(lambda x: COUNTRIES.get(x.lower(), x) if isinstance(x, str) else UNKNOWN)
    df["city"] = city.map(lambda x: CITIES.get(x.lower(), proper(x)) if isinstance(x, str) else UNKNOWN)
    df["is_remote"] = raw["is_remote_work"].eq("1")
    return df.drop_duplicates("job_id")


def build_occupations(raw: pd.DataFrame) -> pd.DataFrame:
    """Har bir vakansiya uchun birinchi o'qiladigan kasb."""
    df = raw.assign(job_id=raw["job_id"].astype(int), id=raw["id"].astype(int))
    df["occupation"] = df["occupation"].map(clean_text)
    df = df.dropna(subset=["occupation"]).sort_values("id").drop_duplicates("job_id").copy()
    df["occupation"] = df["occupation"].map(lambda x: OCCUPATIONS.get(x.lower(), proper(x)))
    # "Sotuv Menejeri" va "Sotuv menejeri" bitta kasb
    key = df["occupation"].str.casefold()
    df["occupation"] = key.map(df.groupby(key)["occupation"].agg(lambda s: s.mode().iat[0]))
    return df[["job_id", "occupation"]]


def split_skills(value) -> list[str]:
    if not isinstance(value, str):
        return []
    parts = re.split(r"[,;](?![^()]*\))", value)  # qavs ichidagi vergul bo'linmaydi
    return [p for p in (clean_text(x) for x in parts) if p and 2 <= len(p) <= 200]


def build_job_skills(raw: pd.DataFrame) -> pd.DataFrame:
    df = pd.DataFrame({"job_id": raw["job_id"].astype(int), "skill": raw["skill"].map(split_skills)})
    df = df.explode("skill").dropna(subset=["skill"])
    df["skill_key"] = df["skill"].str.casefold()
    names = df.groupby("skill_key")["skill"].agg(lambda s: proper(s.mode().iat[0]))
    df["skill"] = df["skill_key"].map(names)
    return df.drop_duplicates(["job_id", "skill_key"])[["job_id", "skill"]]


def impute_salaries(fact: pd.DataFrame) -> pd.DataFrame:
    known = fact.dropna(subset=["salary_uzs"])
    if known.empty:
        raise SystemExit("Birorta ham maosh o'qilmadi, jobs.csv faylini tekshiring.")
    stats = known[known["occupation"] != UNKNOWN].groupby("occupation")["salary_uzs"].agg(["mean", "count"])
    means = stats.loc[stats["count"] >= MIN_SAMPLES, "mean"]

    fact["salary_source"] = "original"
    missing = fact["salary_uzs"].isna()
    by_occupation = fact["occupation"].map(means)
    fact.loc[missing & by_occupation.notna(), "salary_source"] = "occupation_avg"
    fact.loc[missing & by_occupation.isna(), "salary_source"] = "overall_avg"
    fact.loc[missing, "salary_uzs"] = by_occupation[missing].fillna(known["salary_uzs"].mean())
    fact["salary_uzs"] = fact["salary_uzs"].round(2)
    return fact


def transform(frames: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, pd.DataFrame]:
    jobs = frames["jobs"]
    jobs = jobs[jobs["is_job_vacancy"] == "1"].copy()
    jobs["job_id"] = jobs["id"].astype(int)
    jobs = jobs.drop_duplicates("job_id")

    created = pd.to_datetime(jobs["created_at"], format="mixed", errors="coerce")
    if created.isna().any():
        raise SystemExit(f"{created.isna().sum()} ta qatorda created_at o'qilmadi")
    jobs["created_at"] = created.dt.date  # bazada DATE: YYYY-MM-DD

    fact = jobs.merge(build_locations(frames["locations"]), on="job_id", how="left")
    fact = fact.merge(build_occupations(frames["occupations"]), on="job_id", how="left")
    fact = fact.fillna({"country": UNKNOWN, "city": UNKNOWN, "occupation": UNKNOWN})
    fact["is_remote"] = fact["is_remote"].eq(True)

    parsed = [parse_salary(s, c) for s, c in zip(fact["job_salary"], fact["country"])]
    fact["salary_uzs"] = pd.Series([p[0] for p in parsed], index=fact.index, dtype=float)
    fact["original_currency"] = [p[1] for p in parsed]
    fact = impute_salaries(fact)

    for column in ("job_name", "company_name", "job_type"):
        fact[column] = fact[column].map(clean_text)
    fact["salary_raw"] = fact["job_salary"]

    columns = [
        "job_id", "job_name", "company_name", "job_type", "salary_raw", "original_currency",
        "salary_uzs", "salary_source", "created_at", "occupation", "country", "city", "is_remote",
    ]
    skills = build_job_skills(frames["skills"])
    skills = skills[skills["job_id"].isin(fact["job_id"])]

    counts = fact["salary_source"].value_counts()
    print(f"[transform] vakansiyalar: {len(fact)}")
    print(f"[transform] asl maosh: {counts.get('original', 0)}")
    print(f"[transform] soha o'rtachasi bilan to'ldirildi: {counts.get('occupation_avg', 0)}")
    print(f"[transform] umumiy o'rtacha bilan to'ldirildi: {counts.get('overall_avg', 0)}")
    print(f"[transform] vakansiya-ko'nikma juftliklari: {len(skills)}")
    return fact[columns], skills
