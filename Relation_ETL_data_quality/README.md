# Jobgram DWH

Jobgram CSV fayllarini PostgreSQL'dagi Star Schema omboriga yuklaydigan ETL quvuri.

## Ishga tushirish

1. CSV fayllarni `data/` papkasiga qo'ying: `jobs.csv`, `requirement_skills.csv`, `job_locations.csv`, `occupations.csv`.
2. `.env.example` faylini `.env` nomi bilan nusxalang va `DB_PASSWORD` ni o'zgartiring.
3. Buyruqlar:

```bash
pip install -r requirements.txt
docker compose up -d
python main.py
```

## Sxema

```mermaid
erDiagram
    dim_locations ||--o{ fact_jobs : location_key
    dim_occupations ||--o{ fact_jobs : occupation_key
    fact_jobs ||--o{ bridge_job_skills : job_id
    dim_skills ||--o{ bridge_job_skills : skill_key
```

| Jadval | Primary Key | Foreign Key |
|---|---|---|
| fact_jobs | job_id | location_key, occupation_key |
| dim_locations | location_key | |
| dim_occupations | occupation_key | |
| dim_skills | skill_key | |
| bridge_job_skills | (job_id, skill_key) | job_id, skill_key |

## Valyuta kursi

O'zbekiston Markaziy banki kursi, **2026-12-26** holatiga:

| Valyuta | So'm |
|---|---|
| USD | 12 186,46 |
| EUR | 13 038,29 |
| RUB | 148,52 |

## Maosh qoidalari

- Barcha maoshlar oylik so'mda (`salary_uzs`). Oraliq berilsa, o'rtasi olinadi.
- Kunlik maosh × 26, soatlik × 208, haftalik × 4,3, yillik ÷ 12.
- 500 000 so'mdan past yoki 200 mln so'mdan yuqori qiymatlar noto'g'ri deb hisoblanadi.
- Valyuta yozilmagan bo'lsa: Rossiyada 10 000–500 000 oralig'i rubl, 100 000 va undan katta sonlar so'm.
- Bo'sh, "Kelishiladi" yoki o'qib bo'lmaydigan maosh kasb o'rtachasi bilan to'ldiriladi. Kasbda ma'lumot bo'lmasa yoki kasb `Unknown` bo'lsa, umumiy o'rtacha olinadi.

## Natija (22 616 vakansiya)

| Maosh manbai (`salary_source`) | Soni |
|---|---|
| original | 15 614 |
| occupation_avg (to'ldirilgan) | 2 690 |
| overall_avg (to'ldirilgan) | 4 312 |

Jami 7 002 ta maosh to'ldirilgan.

## Ma'lumot cheklovlari

- Manba CSV'larda kirill matn `????` ko'rinishida saqlangan va tiklanmaydi. Shu sababli vakansiyalarning taxminan uchdan birida kasb `Unknown`.
- `requirement_skills.csv` da ko'p qatorlar ko'nikma emas, talab jumlasi. Ular vergul va nuqta-vergul bo'yicha ajratiladi.
- Turli tildagi bir xil ko'nikmalar birlashtirilmaydi.
- Faqat `is_job_vacancy = 1` qatorlar yuklanadi.

## Qayta ishga tushirish

Upsert va `UNIQUE` cheklovlari tufayli dublikat qatorlar paydo bo'lmaydi.
