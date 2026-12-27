"""Erkin matndagi maoshni oylik so'm miqdoriga aylantirish."""
import re

from .config import MAX_SALARY_UZS, MIN_SALARY_UZS, RATES

NUMBER = re.compile(
    r"(\d{1,3}(?:[ .,']\d{3})+(?!\d)|\d+(?:[.,]\d+)?)"  # 3 000 000 | 2.5 | 3000000
    r"\s*(mln|million|milion|ming\b|k\b)?"
    r"(\s*%)?"
)
MULTIPLIER = {"mln": 1_000_000, "million": 1_000_000, "milion": 1_000_000, "ming": 1_000, "k": 1_000}


def detect_currency(text: str) -> str | None:
    if re.search(r"\$|usd|dollar|у\.е|y\.e", text):
        return "USD"
    if re.search(r"€|\beur|evro", text):
        return "EUR"
    if re.search(r"rub|руб|₽", text):
        return "RUB"
    if re.search(r"so.?m|сум|сўм|uzs|sum", text):
        return "UZS"
    return None


def parse_numbers(text: str) -> list[float]:
    found = []
    for raw, unit, percent in NUMBER.findall(text):
        if percent:
            continue
        if re.fullmatch(r"\d{1,3}(?:[ .,']\d{3})+", raw):
            value = float(re.sub(r"[ .,']", "", raw))
        else:
            value = float(raw.replace(",", "."))
        found.append([value, unit])

    # "3-4 mln": birlik ikkala songa ham tegishli
    for current, following in zip(found, found[1:]):
        if not current[1] and following[1] and current[0] < 1000:
            current[1] = following[1]

    # "2 000 000 mln" kabi xatolarda birlik qayta ko'paytirilmaydi
    return [v * MULTIPLIER[u] if u and v < 100_000 else v for v, u in found]


def monthly_factor(text: str, amount_uzs: float) -> float:
    if re.search(r"soat|per hour|hourly", text) and amount_uzs < 300_000:
        return 208
    if re.search(r"kunlik|kuniga|daily|per day|a day", text) and amount_uzs < 2_000_000:
        return 26
    if re.search(r"hafta|week", text) and amount_uzs < 10_000_000:
        return 4.3
    if re.search(r"yillik|annual|per year|yearly", text):
        return 1 / 12
    return 1


def parse_salary(raw, country: str | None = None) -> tuple[float | None, str | None]:
    """(oylik maosh so'mda, asl valyuta) yoki (None, None)."""
    if not isinstance(raw, str):
        return None, None
    text = raw.lower()
    numbers = parse_numbers(text)
    if not numbers:
        return None, None

    currency = detect_currency(text)
    if currency is None:
        biggest = max(numbers)
        if country == "Russia" and 10_000 <= biggest < 500_000:
            currency = "RUB"
        elif biggest >= 100_000:
            currency = "UZS"
        else:
            return None, None  # valyutasi noma'lum: taxmin qilmaymiz

    amounts = [n * RATES[currency] for n in numbers if n > 0]
    if not amounts:
        return None, None
    factor = monthly_factor(text, max(amounts))
    plausible = [a * factor for a in amounts if MIN_SALARY_UZS <= a * factor <= MAX_SALARY_UZS]
    if not plausible:
        return None, None
    pair = plausible[:2]  # "dan ... gacha" oralig'ining o'rtasi
    return round(sum(pair) / len(pair), 2), currency
