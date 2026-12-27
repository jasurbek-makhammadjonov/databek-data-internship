-- Yordamchi view: O'zbekiston shaharlarini viloyatga ajratish
CREATE OR REPLACE VIEW v_uz_jobs AS
SELECT f.*, l.city,
    CASE
        WHEN l.city ~* '(vil|region|zangi|chirchiq|angren|olmaliq|nazarbek|toshkent tuman|qibray)' THEN 'Toshkent viloyati'
        WHEN l.city ~* '^(toshkent|chilon|yunusobod|serg[ei]li|mirzo|mirobod|yashn|yakkasaroy|chorsu|novza|qoraqamish|olmazor|shayxon|uchtepa|yangihayot|bektemir)' THEN 'Toshkent shahri'
        WHEN l.city ~* '(andij|shahrixon|asaka)' THEN 'Andijon'
        WHEN l.city ~* '(far.?g|qo.?qon|marg.?ilon|rishton|quva)' THEN 'Farg''ona'
        WHEN l.city ~* '(urg.?nch|xorazm|xiva|shovot|qo.?shko)' THEN 'Xorazm'
        WHEN l.city ~* '(bux|g.?ijduvon)' THEN 'Buxoro'
        WHEN l.city ~* '(samar)' THEN 'Samarqand'
        WHEN l.city ~* '(namangan|chust)' THEN 'Namangan'
        WHEN l.city ~* '(navoi|zarafshon)' THEN 'Navoiy'
        WHEN l.city ~* '(jizz)' THEN 'Jizzax'
        WHEN l.city ~* '(qashqa|qarshi|shah?.?risabz|shaxrisabz)' THEN 'Qashqadaryo'
        WHEN l.city ~* '(surxon|termiz|denov)' THEN 'Surxondaryo'
        WHEN l.city ~* '(sirdaryo|guliston)' THEN 'Sirdaryo'
        WHEN l.city ~* '(qoraqalp|nukus|beruniy)' THEN 'Qoraqalpog''iston'
    END AS region
FROM fact_jobs f
JOIN dim_locations l USING (location_key)
WHERE l.country = 'Uzbekistan';

-- @q1 IT bozorida top-5 ko'nikma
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

-- @q2 Toshkent shahri va viloyatlar maosh farqi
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

-- @q3 Vakansiyalar o'sishi: 2024-yil oktabr -> noyabr, kunlik o'rtacha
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

-- @q4 "Oltin" kasblar: kam vakansiya (5-20), yuqori median maosh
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

-- @q5 Sifatli vakansiyalar: maosh ko'rsatilgan, >= P75 va kamida 3 ta talab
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

-- @q6 Qo'shimcha: talablar soni ko'p bo'lsa maosh yuqorimi?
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

-- @q7 Qo'shimcha: masofaviy va ofis ishlari
SELECT l.is_remote,
       COUNT(*) AS vacancies,
       ROUND(100.0 * COUNT(*) FILTER (WHERE f.salary_source = 'original') / COUNT(*), 1) AS salary_stated_pct,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY f.salary_uzs)
           FILTER (WHERE f.salary_source = 'original') AS median_salary
FROM fact_jobs f
JOIN dim_locations l USING (location_key)
GROUP BY l.is_remote
ORDER BY l.is_remote;
