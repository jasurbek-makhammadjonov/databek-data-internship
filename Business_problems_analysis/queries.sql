/* ============================================================
   Task 03 - SQL tahlil (Azure SQL / T-SQL), jadval: dbo.abituriyent_2024
   Ustunlar: ID, F.I.SH, Ball, Yo'nalish, Oliy ta'lim muassasasi,
   Ta'lim tili, Ta'lim shakli, Batafsil, TR class (+ Status, source_file)
   ============================================================ */

/* ---------- 1. Status bo'yicha taqsimot ----------
   Foizlar 2 xonagacha yaxlitlanadi; yaxlitlash xatosi eng katta
   guruhga qo'shiladi, shuning uchun yig'indi aniq 100.00 bo'ladi. */
WITH s AS (
    SELECT Status,
           COUNT(*)                                        AS soni,
           COUNT(*) * 100.0 / SUM(COUNT(*)) OVER ()        AS raw_foiz,
           ROW_NUMBER() OVER (ORDER BY COUNT(*) DESC)      AS rn
    FROM dbo.abituriyent_2024
    GROUP BY Status
)
SELECT Status, soni,
       CASE WHEN rn = 1
            THEN CAST(100 - SUM(CASE WHEN rn > 1 THEN ROUND(raw_foiz, 2) ELSE 0 END) OVER () AS DECIMAL(5,2))
            ELSE CAST(ROUND(raw_foiz, 2) AS DECIMAL(5,2))
       END AS foiz
FROM s
ORDER BY rn;


/* ---------- 2. Universitetlar reytingi (grant olganlarning o'rtacha bali) ----------
   Eng yuqori o'rtacha ball = raqobat eng kuchli. Grant soni juda kam
   universitetlar ko'rsatkichni buzmasligi uchun grant_soni ham chiqariladi. */
SELECT TOP 10
       [Oliy ta'lim muassasasi],
       COUNT(*)                              AS grant_soni,
       CAST(ROUND(AVG(Ball), 2) AS DECIMAL(6,2)) AS ortacha_ball
FROM dbo.abituriyent_2024
WHERE Status = 'Grant'              -- ya'ni TR class = table-success
  AND Ball IS NOT NULL
GROUP BY [Oliy ta'lim muassasasi]
ORDER BY AVG(Ball) DESC;


/* ---------- 3. Yo'nalishlar kesimi ----------
   Tanlangan yo'nalish: IQTISODIYOT (o'zgartirish mumkin).
   table-secondary = o'qishga kira olmagan; eng yuqori ball bilan. */
DECLARE @yonalish NVARCHAR(200) = N'Iqtisodiyot';

SELECT TOP 1 WITH TIES
       [ID], [F.I.SH], [Oliy ta'lim muassasasi], [Yo'nalish], Ball, [TR class]
FROM dbo.abituriyent_2024
WHERE [Yo'nalish] LIKE N'%' + @yonalish + N'%'
  AND [TR class]  LIKE '%table-secondary%'
  AND Ball IS NOT NULL
ORDER BY Ball DESC;


/* ---------- 4. Til va natija ----------
   Imlo variantlari birlashtiriladi (O'zbek / O`zbek tili -> O'zbek; Rus). Bir xil
   ko'rsatkichlar: grant ulushi, kontrakt ulushi, yiqilganlar ulushi, grant o'rtacha bali. */
WITH d AS (
    SELECT *,
           CASE WHEN LOWER([Ta'lim tili]) LIKE N'%zbek%' THEN N'O''zbek'
                WHEN LOWER([Ta'lim tili]) LIKE N'%rus%'  THEN N'Rus'
                ELSE [Ta'lim tili] END AS til
    FROM dbo.abituriyent_2024
    WHERE [Ta'lim tili] IS NOT NULL
)
SELECT til,
       COUNT(*)                                                  AS jami,
       SUM(CASE WHEN Status = 'Grant'    THEN 1 ELSE 0 END)      AS grant_soni,
       CAST(ROUND(100.0 * SUM(CASE WHEN Status = 'Grant'    THEN 1 ELSE 0 END) / COUNT(*), 2) AS DECIMAL(5,2)) AS grant_ulushi,
       CAST(ROUND(100.0 * SUM(CASE WHEN Status = 'Kontrakt' THEN 1 ELSE 0 END) / COUNT(*), 2) AS DECIMAL(5,2)) AS kontrakt_ulushi,
       CAST(ROUND(100.0 * SUM(CASE WHEN Status = 'Yiqilgan' THEN 1 ELSE 0 END) / COUNT(*), 2) AS DECIMAL(5,2)) AS yiqilgan_ulushi,
       CAST(ROUND(AVG(CASE WHEN Status = 'Grant' THEN Ball END), 2) AS DECIMAL(6,2)) AS grant_ortacha_ball
FROM d
GROUP BY til
ORDER BY jami DESC;
