# Task 02 — Abituriyent ETL (mandat.uzbmb.uz 2025 -> Azure SQL)

Pipeline: **Extract** (barcha fayllar -> bitta DataFrame) -> **Transform** (`TR class` -> `Status`, `Ball` -> float) -> **Load** (Azure SQL, `dbo.abituriyent_2024`).

## Ma'lumot hajmi

| Ko'rsatkich | Qiymat |
|---|---|
| Fayllar soni | **4354** |
| Jami qatorlar | **1088341** |
| Azure SQL'dagi qatorlar | **1088341** (DataFrame bilan teng) |


## Transform qoidalari

- `TR class` ichida `table-success` bo'lsa -> `Grant`; `table-warning` bo'lsa -> `Kontrakt`; qolgan hammasi -> `Yiqilgan`. Natija yangi `Status` ustuniga yoziladi.
- `Ball`: vergul nuqtaga almashtiriladi va `float`ga o'tkaziladi (`110,9` -> `110.9`). Songa aylanmaganlar `NULL` bo'ladi (ogohlantirish chiqadi).
- Manba fayl nomi `source_file` ustunida saqlanadi.

## Ishga tushirish

1. Python 3.10+ va **ODBC Driver 18 for SQL Server** o'rnatilgan bo'lsin.
2. ```bash
   python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. `mandat_uzbmb_uz_2025.zip` ni shu papkaga qo'ying va `DATA_PATH`ni belgilang (yoki zip ichidagi fayllarni `data/` ga oching).
4. Ulanish ma'lumotlari — **kodda emas**, muhit o'zgaruvchilarida:
   ```bash
   cp .env.example .env     # va to'ldiring
   ```
   (yoki `export AZURE_SQL_SERVER=...` va hokazo)
5. Azure Portal'da: SQL server -> *Networking* -> o'zingizning IP manzilingizni firewall'ga qo'shing.
6. Ishga tushirish:
   ```bash
   python etl.py
   # avval bazasiz tekshirish uchun:
   DRY_RUN=1 python etl.py
   ```

## Dublikatlar

Yuklash bitta tranzaksiyada bajariladi: jadval o'chiriladi va qayta yaratiladi. Shuning uchun skriptni qayta ishga tushirsangiz ham qatorlar ko'paymaydi; xato bo'lsa, o'zgarishlar bekor qilinadi (rollback). Yuklangandan so'ng jadvaldagi qatorlar soni DataFrame bilan solishtiriladi, mos kelmasa skript xato beradi.
