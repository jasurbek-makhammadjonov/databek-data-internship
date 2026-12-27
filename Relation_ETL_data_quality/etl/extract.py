import pandas as pd

from .config import DATA_DIR

FILES = {
    "jobs": "jobs.csv",
    "skills": "requirement_skills.csv",
    "locations": "job_locations.csv",
    "occupations": "occupations.csv",
}


def extract() -> dict[str, pd.DataFrame]:
    frames = {}
    for name, filename in FILES.items():
        path = DATA_DIR / filename
        if not path.exists():
            raise SystemExit(f"Fayl topilmadi: {path}. CSV fayllarni data/ papkasiga qo'ying.")
        frames[name] = pd.read_csv(path, dtype=str, encoding="utf-8-sig")
        print(f"[extract] {filename}: {len(frames[name])} qator")
    return frames
