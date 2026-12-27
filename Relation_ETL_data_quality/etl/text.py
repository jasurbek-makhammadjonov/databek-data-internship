"""Matnni tozalash. Manba fayllarda ayrim harflar buzilgan (kodlash xatosi)."""
import re

import pandas as pd

APOSTROPHES = "ʻʼ‘’`´"
EMPTY = {"", "nan", "none", "null", "not specified", "not defined", "n/a", "-"}


def clean_text(value) -> str | None:
    if pd.isna(value):
        return None
    text = str(value)
    text = re.sub(f"[{APOSTROPHES}]", "'", text)
    # o‘ / g‘ harflari o'rniga tushib qolgan buzuq belgilar
    text = re.sub(r"(?<=[OoGg])[?æÆ](?=[A-Za-z])", "'", text)
    text = re.sub(r"(?<=[A-Za-z])[æÆ](?=[a-z])", "'", text)
    text = text.replace("≥", "o'").replace("⌡", "o'").replace("╥", "O'").replace("ù", "-")
    text = re.sub(r"\s+", " ", text).strip(" .;,:-•*")

    # Kirill matn "????" bo'lib saqlangan: uni tiklab bo'lmaydi
    letters = sum(c.isalpha() for c in text)
    if text.count("?") > 0.3 * max(letters, 1):
        return None
    if text.lower() in EMPTY or letters == 0:
        return None
    return text
