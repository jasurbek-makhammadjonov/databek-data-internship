"""Task 03: 4 ta biznes savoliga javob. Azure SQL KERAK EMAS - fayllarni o'zi o'qiydi.

Ishga tushirish (task_03 papkasidan; etl.py qo'shni papkada bo'lsa ham topiladi):
    python analyze.py
data/ papka etl.py yonida bo'lsa o'zi topadi, boshqa joyda bo'lsa DATA_PATH ni bering.
Natija: answers.md (analyze.py yonida) (SQL + jadval + xulosa) - tayyor topshirish uchun.
Mantiq queries.sql dagi so'rovlar bilan bir xil.
"""
import re
import sys
from pathlib import Path

import pandas as pd

# etl.py boshqa papkada (masalan task_02_...) turgan bo'lsa ham o'zi topadi
HERE = Path(__file__).resolve().parent
ETL_DIR = next((d for d in [HERE, *sorted(p for p in HERE.parent.iterdir() if p.is_dir())]
                if (d / "etl.py").exists()), None)
if ETL_DIR is None:
    sys.exit("etl.py topilmadi: uni shu papkaga yoki qo'shni papkalardan biriga qo'ying")
sys.path.insert(0, str(ETL_DIR))

from etl import DATA_PATH, extract, transform  # noqa: E402

C_UNI, C_DIR, C_LANG, C_NAME, C_ID = "Oliy ta'lim muassasasi", "Yo'nalish", "Ta'lim tili", "F.I.SH", "ID"
DIRECTION = "Iqtisodiyot"


def md_table(df: pd.DataFrame) -> str:
    df = df.copy()
    head = "| " + " | ".join(map(str, df.columns)) + " |\n|" + "---|" * len(df.columns) + "\n"
    rows = "".join("| " + " | ".join(str(v) for v in r) + " |\n" for r in df.itertuples(index=False))
    return head + rows


def fmt(n) -> str:
    return f"{int(n):,}".replace(",", " ")


def canon_lang(v) -> str:
    s = str(v).lower().replace("‘", "'").replace("’", "'").replace("`", "'").replace("ʻ", "'").replace("ʼ", "'")
    if "zbek" in s or "узбек" in s or "ўзбек" in s:
        return "O'zbek"
    if "rus" in s or "рус" in s:
        return "Rus"
    return str(v).strip()


def q1(df):
    vc = df["Status"].value_counts()
    raw = vc * 100 / vc.sum()
    pct = raw.round(2)
    pct.iloc[0] = round(100 - pct.iloc[1:].sum(), 2)  # yig'indi aniq 100.00
    t = pd.DataFrame({"Status": vc.index, "soni": [fmt(x) for x in vc.values], "foiz": [f"{p:.2f}" for p in pct.values]})
    t.loc[len(t)] = ["**Jami**", f"**{fmt(vc.sum())}**", f"**{pct.sum():.2f}**"]
    p = dict(zip(vc.index, pct.values))
    txt = (f"Abituriyentlarning {p.get('Grant', 0):.2f} % i grantga, {p.get('Kontrakt', 0):.2f} % i kontraktga kirgan, "
           f"{p.get('Yiqilgan', 0):.2f} % i esa o'qishga kira olmagan.")
    return md_table(t), txt


def q2(df):
    g = df[(df["Status"] == "Grant") & df["Ball"].notna()]
    r = (g.groupby(C_UNI)["Ball"].agg(grant_soni="count", ortacha_ball="mean")
           .sort_values("ortacha_ball", ascending=False).head(10).reset_index())
    top = r.iloc[0]
    r["ortacha_ball"] = r["ortacha_ball"].round(2).map("{:.2f}".format)
    txt = (f"Grant olganlarning o'rtacha bali eng yuqori bo'lgan oliy ta'lim muassasasi: {top[C_UNI]} "
           f"({float(top['ortacha_ball']):.2f} ball, {fmt(top['grant_soni'])} ta grant), ya'ni raqobat shu yerda eng kuchli.")
    if top["grant_soni"] < 10:
        txt += " Eslatma: grantlar soni oz, shuning uchun o'rtacha ball kam ishonchli."
    return md_table(r), txt


def q3(df):
    d = df[df[C_DIR].astype(str).str.contains(DIRECTION, case=False, na=False)]
    chosen = DIRECTION
    sec = d[d["TR class"].astype(str).str.contains("table-secondary", na=False) & d["Ball"].notna()]
    if sec.empty:  # tanlangan yo'nalishda topilmasa - table-secondary eng ko'p yo'nalishni olamiz
        s_all = df[df["TR class"].astype(str).str.contains("table-secondary", na=False) & df["Ball"].notna()]
        chosen = s_all[C_DIR].value_counts().index[0] if not s_all.empty else DIRECTION
        sec = s_all[s_all[C_DIR] == chosen]
        note = f" ('{DIRECTION}' bo'yicha table-secondary topilmadi, shuning uchun eng ko'p table-secondary bor yo'nalish tanlandi)"
    else:
        note = ""
    if sec.empty:
        return "_table-secondary qatorlari topilmadi_", "Ma'lumotda table-secondary qatorlari yo'q."
    best = sec[sec["Ball"] == sec["Ball"].max()]
    t = best[[C_ID, C_NAME, C_UNI, C_DIR, "Ball", "TR class"]].head(10)
    row = best.iloc[0]
    txt = (f"Tanlangan yo'nalish: **{chosen}**{note}. O'qishga kira olmagan eng yuqori ballli abituriyent: "
           f"{row[C_NAME]} ({row['Ball']:.1f} ball, {row[C_UNI]}).")
    if len(best) > 1:
        txt += f" Bir xil eng yuqori ball bilan yana {len(best) - 1} ta abituriyent bor (jadvalda ko'rsatilgan)."
    return md_table(t), txt


def q4(df):
    df = df.copy()
    df["til"] = df[C_LANG].map(canon_lang)
    rows = []
    for til, g in df.groupby("til"):
        n = len(g)
        rows.append({
            "til": til, "jami": n,
            "grant_soni": int((g["Status"] == "Grant").sum()),
            "grant_ulushi": round((g["Status"] == "Grant").mean() * 100, 2),
            "kontrakt_ulushi": round((g["Status"] == "Kontrakt").mean() * 100, 2),
            "yiqilgan_ulushi": round((g["Status"] == "Yiqilgan").mean() * 100, 2),
            "grant_ortacha_ball": round(g.loc[g["Status"] == "Grant", "Ball"].mean(), 2),
        })
    r = pd.DataFrame(rows).sort_values("jami", ascending=False).reset_index(drop=True)
    by = r.set_index("til")
    if {"O'zbek", "Rus"} <= set(by.index):
        u, ru = by.loc["O'zbek"], by.loc["Rus"]
        diff = u.grant_ulushi - ru.grant_ulushi
        hi, lo = ("O'zbek", "rus") if diff > 0 else ("Rus", "o'zbek")
        txt = (f"O'zbek tili guruhida grant ulushi {u.grant_ulushi:.2f} %, rus tili guruhida {ru.grant_ulushi:.2f} % "
               f"(farq {abs(diff):.2f} foiz punkt, {hi} guruhi foydasiga); grant olganlarning o'rtacha bali mos ravishda "
               f"{u.grant_ortacha_ball:.2f} va {ru.grant_ortacha_ball:.2f}.")
    else:
        txt = f"O'zbek/Rus guruhlari to'liq topilmadi, mavjud tillar: {list(by.index)}."
    show = r.copy()
    show["jami"] = show["jami"].map(fmt)
    for c in ("grant_ulushi", "kontrakt_ulushi", "yiqilgan_ulushi", "grant_ortacha_ball"):
        show[c] = show[c].map("{:.2f}".format)
    return md_table(show), txt


def sql_sections() -> dict:
    for p in (HERE / "queries.sql",):
        if p.exists():
            s = p.read_text(encoding="utf-8")
            parts = re.split(r"(?=/\* -{10} (\d)\.)", s)
            out, i = {}, 1
            while i < len(parts) - 1:
                out[parts[i]] = parts[i + 1].strip()
                i += 2
            return out
    return {}


def main():
    data = Path(DATA_PATH)
    if not data.exists():  # data/ papka etl.py yonida bo'lsa
        data = ETL_DIR / DATA_PATH
    df, n_files = extract(str(data))
    df = transform(df)
    sql = sql_sections()
    titles = {"1": "Status bo'yicha taqsimot", "2": "Universitetlar reytingi",
              "3": "Yo'nalishlar kesimi", "4": "Til va natija"}
    funcs = {"1": q1, "2": q2, "3": q3, "4": q4}

    out = [f"# Task 03 — SQL tahlil natijalari\n\nMa'lumot: {n_files} ta fayl, jami {fmt(len(df))} qator (`dbo.abituriyent_2024`).\n"]
    for k in "1234":
        table, txt = funcs[k](df)
        out.append(f"## {k}. {titles[k]}\n")
        if k in sql:
            out.append("**SQL so'rov:**\n\n```sql\n" + sql[k] + "\n```\n")
        out.append("**Natija:**\n\n" + table + "\n")
        out.append("**Xulosa:** " + txt + "\n")
    (HERE / "answers.md").write_text("\n".join(out), encoding="utf-8")
    print("answers.md yaratildi")


if __name__ == "__main__":
    main()