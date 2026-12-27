# Jobgram biznes-tahlili

Ishga tushirish (1-topshiriqdan keyin, `data/` ga `messages.csv` va `channels.csv` qo'shib): `python -m task2.run`. U `fact_jobs` ga `channel_key` ustunini va `dim_channels` jadvalini qo'shadi.

So'rovlar `task2/analysis.sql` faylida. Maoshlar oylik, so'mda. 2–3-so'rovlar u yerda yaratiladigan `v_uz_jobs` view'idan foydalanadi (`fact_jobs` + `dim_locations`).

## 1. Eng talabgir ko'nikmalar (IT)

IT vakansiya `occupation_name` bo'yicha ajratildi (developer, dasturchi, software, frontend, backend, devops, data, QA, IT). Ko'nikmalar talab matnidan kalit so'z orqali aniqlandi; har bir vakansiya bir marta sanaladi.

```sql
WITH it_jobs AS (
    SELECT job_id FROM v_uz_jobs
    JOIN dim_occupations USING (occupation_key)
    WHERE occupation_name ~* '(developer|dasturchi|programm|software|front.?end|back.?end|devops|full.?stack|data (analyst|scientist|engineer)|\mQA\M|\mIT\M)'
),
tech(skill, pattern) AS (VALUES
    ('JavaScript', 'javascript|\mjs\M'), ('HTML', 'html'), ('CSS', '\mcss'),
    ('Python', 'python'), ('Java', '\mjava\M'), ('React', '\mreact'),
    ('SQL', 'sql|postgres'), ('C++', 'c\+\+'), ('C#', 'c#'), ('PHP', '\mphp\M'),
    ('Git', '\mgit(hub|lab)?\M'), ('Docker', 'docker'), ('TypeScript', 'typescript'),
    ('Vue', '\mvue'), ('Flutter', 'flutter'), ('Excel', 'excel')
)
SELECT t.skill,
       COUNT(DISTINCT j.job_id) AS vacancies,
       ROUND(100.0 * COUNT(DISTINCT j.job_id) / (SELECT COUNT(*) FROM it_jobs), 1) AS pct_of_it_jobs
FROM it_jobs j
JOIN bridge_job_skills b USING (job_id)
JOIN dim_skills s USING (skill_key)
JOIN tech t ON s.skill_name ~* t.pattern
GROUP BY t.skill
ORDER BY vacancies DESC
LIMIT 5;
```

| skill | vacancies | pct_of_it_jobs |
|---|---|---|
| JavaScript | 77 | 30.3 |
| CSS | 68 | 26.8 |
| HTML | 65 | 25.6 |
| Java | 59 | 23.2 |
| React | 52 | 20.5 |

**Xulosa:** IT bozorida eng ko'p so'ralayotganlari JavaScript (30,3%), CSS, HTML, Java va React. Veb-dasturlash, ayniqsa frontend, talab markazida.

## 2a. Toshkent va viloyatlar maosh farqi

Formula: `(Toshkent o'rtachasi − viloyatlar o'rtachasi) / viloyatlar o'rtachasi × 100`. Faqat asl ko'rsatilgan maoshlar (`salary_source = 'original'`) olindi, to'ldirilgan qiymatlar farqni buzmasligi uchun. Hududi aniqlanmagan qatorlar kirmaydi.

```sql
WITH g AS (
    SELECT CASE WHEN region = 'Toshkent shahri' THEN 'T' ELSE 'V' END AS grp, salary_uzs
    FROM v_uz_jobs
    WHERE region IS NOT NULL AND salary_source = 'original'
),
a AS (
    SELECT COUNT(*) FILTER (WHERE grp = 'T') AS n_tashkent,
           COUNT(*) FILTER (WHERE grp = 'V') AS n_regions,
           AVG(salary_uzs) FILTER (WHERE grp = 'T') AS t,
           AVG(salary_uzs) FILTER (WHERE grp = 'V') AS v,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY salary_uzs) FILTER (WHERE grp = 'T') AS t_med,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY salary_uzs) FILTER (WHERE grp = 'V') AS v_med
    FROM g
)
SELECT n_tashkent, n_regions, ROUND(t) AS tashkent_avg, ROUND(v) AS regions_avg,
       ROUND(100 * (t - v) / v, 1) AS avg_diff_pct,
       t_med AS tashkent_median, v_med AS regions_median,
       ROUND((100 * (t_med - v_med) / v_med)::numeric, 1) AS median_diff_pct
FROM a;
```

| n_tashkent | n_regions | tashkent_avg | regions_avg | avg_diff_pct | tashkent_median | regions_median | median_diff_pct |
|---|---|---|---|---|---|---|---|
| 10214 | 2634 | 6 023 291 | 4 810 308 | 25.2 | 4 500 000 | 3 750 000 | 20.0 |

**Xulosa:** Toshkent shahrida o'rtacha maosh viloyatlardan 25,2% yuqori, median bo'yicha esa 20% yuqori.

## 2b. Vakansiyalar o'sishi

Davr: 2024-yil oktabr va noyabr (sentabr faqat oxirgi 10 kunni, dekabr 1 kunni qamraydi). Formula: `((noyabr soni / noyabrdagi kunlar) / (oktabr soni / oktabrdagi kunlar) − 1) × 100`. Kunlar soni ma'lumot mavjud kunlar (27 va 30). Oktabrda 30 tadan kam vakansiyasi bor viloyatlar chiqarib tashlandi.

```sql
WITH m AS (
    SELECT region, date_trunc('month', created_at) AS month,
           COUNT(*) AS n, COUNT(DISTINCT created_at) AS days
    FROM v_uz_jobs
    WHERE region IS NOT NULL AND created_at >= DATE '2024-10-01' AND created_at < DATE '2024-12-01'
    GROUP BY 1, 2
),
d AS (
    SELECT date_trunc('month', created_at) AS month, COUNT(DISTINCT created_at) AS days
    FROM fact_jobs GROUP BY 1
)
SELECT m.region,
       SUM(n) FILTER (WHERE m.month = '2024-10-01') AS oct,
       SUM(n) FILTER (WHERE m.month = '2024-11-01') AS nov,
       ROUND(100 * (
           SUM(n::numeric / d.days) FILTER (WHERE m.month = '2024-11-01')
         / SUM(n::numeric / d.days) FILTER (WHERE m.month = '2024-10-01') - 1), 1) AS daily_growth_pct
FROM m JOIN d ON d.month = m.month
GROUP BY m.region
HAVING SUM(n) FILTER (WHERE m.month = '2024-10-01') >= 30
ORDER BY daily_growth_pct DESC;
```

| region | oct | nov | daily_growth_pct |
|---|---|---|---|
| Xorazm | 122 | 448 | 230.5 |
| Jizzax | 37 | 51 | 24.1 |
| Navoiy | 58 | 77 | 19.5 |
| Buxoro | 144 | 163 | 1.9 |
| Andijon | 695 | 769 | -0.4 |
| Farg'ona | 264 | 291 | -0.8 |
| Samarqand | 122 | 129 | -4.8 |
| Sirdaryo | 35 | 33 | -15.1 |
| Qashqadaryo | 76 | 69 | -18.3 |
| Toshkent shahri | 4764 | 4070 | -23.1 |
| Namangan | 124 | 83 | -39.8 |
| Toshkent viloyati | 160 | 73 | -58.9 |

**Xulosa:** Eng yuqori o'sish Xorazmda: +230,5% (122 → 448). Bu sakrash bir oylik, unga asoslanib uzoq muddatli trend haqida xulosa qilib bo'lmaydi.

## 3. "Oltin" kasblar

Mezon: 5–20 vakansiya, kamida 5 tasida maosh ko'rsatilgan, kamida 3 xil kompaniya. Median bo'yicha saralandi.

```sql
SELECT o.occupation_name,
       COUNT(*) AS vacancies,
       COUNT(*) FILTER (WHERE f.salary_source = 'original') AS with_salary,
       COUNT(DISTINCT f.company_name) AS companies,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY f.salary_uzs)
           FILTER (WHERE f.salary_source = 'original') AS median_salary
FROM v_uz_jobs f
JOIN dim_occupations o USING (occupation_key)
WHERE o.occupation_name <> 'Unknown'
GROUP BY o.occupation_name
HAVING COUNT(*) BETWEEN 5 AND 20
   AND COUNT(*) FILTER (WHERE f.salary_source = 'original') >= 5
   AND COUNT(DISTINCT f.company_name) >= 3  -- bitta ish beruvchining takroriy e'lonlari chiqarib tashlanadi
ORDER BY median_salary DESC
LIMIT 10;
```

| occupation_name | vacancies | with_salary | companies | median_salary |
|---|---|---|---|---|
| Java Developer | 7 | 5 | 4 | 18 279 690 |
| Backend Developer | 16 | 13 | 14 | 18 279 690 |
| General Worker | 20 | 19 | 8 | 13 405 106 |
| Call Center Specialist | 12 | 11 | 5 | 12 500 000 |
| Frontend Developer | 17 | 10 | 10 | 12 343 230 |
| Flutter Developer | 8 | 6 | 7 | 12 311 876 |
| Menedjer po prodazham | 8 | 8 | 3 | 11 800 000 |
| English Teacher | 10 | 6 | 5 | 11 500 000 |
| Designer | 12 | 11 | 4 | 10 000 000 |
| Pharmacist | 15 | 8 | 4 | 10 000 000 |

**Xulosa:** Java va Backend Developer eng yuqori medianga ega (taxminan 18,3 mln so'm), vakansiyasi esa kam. Bu kadrlar yetishmovchiligiga ishora qilishi mumkin, lekin nomzodlar soni ma'lumotda yo'q, shuning uchun uni isbotlamaydi.

## 4. Kanallar sifati

Sifatli vakansiya: (1) maosh asl ko'rsatilgan, (2) maosh ≥ 75-persentil (7 311 876 so'm), (3) kamida 3 ta talab/ko'nikma. Kamida 80 vakansiyali kanallar solishtirildi.

```sql
WITH p AS (
    SELECT percentile_cont(0.75) WITHIN GROUP (ORDER BY salary_uzs) AS p75
    FROM fact_jobs WHERE salary_source = 'original'
),
s AS (SELECT job_id, COUNT(*) AS skills FROM bridge_job_skills GROUP BY job_id)
SELECT c.channel_name,
       COUNT(*) AS vacancies,
       COUNT(*) FILTER (WHERE f.salary_source = 'original' AND f.salary_uzs >= p.p75 AND s.skills >= 3) AS quality,
       ROUND(100.0 * COUNT(*) FILTER (WHERE f.salary_source = 'original' AND f.salary_uzs >= p.p75 AND s.skills >= 3)
             / COUNT(*), 1) AS quality_pct
FROM fact_jobs f
JOIN dim_channels c USING (channel_key)
LEFT JOIN s USING (job_id)
CROSS JOIN p
WHERE c.channel_name <> 'Unknown'
GROUP BY c.channel_name
HAVING COUNT(*) >= 80
ORDER BY quality_pct DESC
LIMIT 8;
```

| channel_name | vacancies | quality | quality_pct |
|---|---|---|---|
| uzdev_jobs | 86 | 41 | 47.7 |
| jobmarket_uz | 115 | 19 | 16.5 |
| ish_qidiring | 546 | 71 | 13.0 |
| ish_keremi | 1184 | 133 | 11.2 |
| ishtoparkanal | 1122 | 102 | 9.1 |
| Ishga_marhamat_elonlari | 256 | 23 | 9.0 |
| rabota_vakansiya_toshkent_ishlar | 574 | 48 | 8.4 |
| vakansiya_bor_kerak_toshkent | 8707 | 727 | 8.3 |

**Xulosa:** Ulush bo'yicha uzdev_jobs yetakchi (47,7%). Son bo'yicha esa vakansiya_bor_kerak_toshkent birinchi (727 ta), lekin uning sifat ulushi 8,3%.

## 5. Qo'shimcha: talablar soni va maosh

Faqat asl maoshlar. `0` guruhiga talabi o'qib bo'lmagan vakansiyalar ham kiradi.

```sql
WITH s AS (SELECT job_id, COUNT(*) AS n FROM bridge_job_skills GROUP BY job_id)
SELECT CASE WHEN s.n IS NULL THEN '0' WHEN s.n <= 2 THEN '1-2'
            WHEN s.n <= 4 THEN '3-4' ELSE '5+' END AS skills_count,
       COUNT(*) AS vacancies,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY f.salary_uzs) AS median_salary
FROM v_uz_jobs f
LEFT JOIN s USING (job_id)
WHERE f.salary_source = 'original'
GROUP BY 1
ORDER BY 1;
```

| skills_count | vacancies | median_salary |
|---|---|---|
| 0 | 4498 | 4 000 000 |
| 1-2 | 3927 | 4 500 000 |
| 3-4 | 4567 | 4 750 000 |
| 5+ | 1186 | 4 874 584 |

**Xulosa:** Talablar ko'paygani sari median maosh oshadi: 4,0 mln dan 4,87 mln so'mgacha. Bu bog'liqlik, sabab-oqibat emas.

## 6. Qo'shimcha: masofaviy va ofis

Maosh medianasi faqat asl maoshlardan hisoblandi.

```sql
SELECT l.is_remote,
       COUNT(*) AS vacancies,
       ROUND(100.0 * COUNT(*) FILTER (WHERE f.salary_source = 'original') / COUNT(*), 1) AS salary_stated_pct,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY f.salary_uzs)
           FILTER (WHERE f.salary_source = 'original') AS median_salary
FROM fact_jobs f
JOIN dim_locations l USING (location_key)
GROUP BY l.is_remote
ORDER BY l.is_remote;
```

| is_remote | vacancies | salary_stated_pct | median_salary |
|---|---|---|---|
| Yo'q | 22035 | 70.0 | 4 500 000 |
| Ha | 581 | 32.7 | 5 000 000 |

**Xulosa:** Masofaviy ishlarda median maosh yuqoriroq (5,0 mln va 4,5 mln), lekin maosh ancha kam ko'rsatiladi (32,7% va 70%).

## Cheklovlar

- Kirill matnlar manbada buzilgan, shu sababli ayrim kasb, hudud va talablar aniqlanmagan.
- Takroriy e'lonlar (repost) olib tashlanmagan.
- Kanali aniqlanmagan vakansiyalar kanal reytingiga kirmaydi.
