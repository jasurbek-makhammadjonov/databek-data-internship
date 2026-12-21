# Task 03 — SQL tahlil natijalari

Ma'lumot: 4354 ta fayl, jami 1 088 341 qator (`dbo.abituriyent_2024`).

## 1. Status bo'yicha taqsimot

**SQL so'rov:**

```sql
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
```

**Natija:**

| Status | soni | foiz |
|---|---|---|
| Yiqilgan | 959 857 | 88.20 |
| Kontrakt | 99 829 | 9.17 |
| Grant | 28 655 | 2.63 |
| **Jami** | **1 088 341** | **100.00** |


**Xulosa:** Abituriyentlarning 2.63 % i grantga, 9.17 % i kontraktga kirgan, 88.20 % i esa o'qishga kira olmagan.

## 2. Universitetlar reytingi

**SQL so'rov:**

```sql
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
```

**Natija:**

| Oliy ta'lim muassasasi | grant_soni | ortacha_ball |
|---|---|---|
| Samarqand davlat chet tillar instituti Payariq "Xorijiy tillar" fakulʼteti | 2 | 174.55 |
| Samarqand davlat chet tillar instituti Narpay "Xorijiy tillar" fakulʼteti | 8 | 171.84 |
| Samarqand davlat chet tillar instituti | 468 | 168.84 |
| Andijon davlat chet tillari instituti | 155 | 165.54 |
| O‘zbekiston davlat jahon tillari universiteti Angren fakulteti | 3 | 164.30 |
| Namangan davlat chet tillari instituti | 119 | 162.19 |
| O‘zbekiston  davlat jismoniy tarbiya va sport universiteti | 438 | 159.74 |
| "Ipak yo‘li" turizm va madaniy meros xalqaro universiteti | 127 | 157.41 |
| Andijon davlat tibbiyot instituti | 767 | 157.36 |
| Buxoro davlat tibbiyot instituti | 672 | 155.05 |


**Xulosa:** Grant olganlarning o'rtacha bali eng yuqori bo'lgan oliy ta'lim muassasasi: Samarqand davlat chet tillar instituti Payariq "Xorijiy tillar" fakulʼteti (174.55 ball, 2 ta grant), ya'ni raqobat shu yerda eng kuchli. Eslatma: grantlar soni oz, shuning uchun o'rtacha ball kam ishonchli.

## 3. Yo'nalishlar kesimi

**SQL so'rov:**

```sql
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
```

**Natija:**

| ID | F.I.SH | Oliy ta'lim muassasasi | Yo'nalish | Ball | TR class |
|---|---|---|---|---|---|
| 5555034 | ABDULLAJONOV M. R. | Farg‘ona davlat universiteti | Iqtisodiyot | 196.9 | table-secondary custom-border-info-imt |


**Xulosa:** Tanlangan yo'nalish: **Iqtisodiyot**. O'qishga kira olmagan eng yuqori ballli abituriyent: ABDULLAJONOV M. R. (196.9 ball, Farg‘ona davlat universiteti).

## 4. Til va natija

**SQL so'rov:**

```sql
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
```

**Natija:**

| til | jami | grant_soni | grant_ulushi | kontrakt_ulushi | yiqilgan_ulushi | grant_ortacha_ball |
|---|---|---|---|---|---|---|
| O'zbek | 970 311 | 25712 | 2.65 | 9.00 | 88.35 | 124.61 |
| Rus | 87 843 | 1469 | 1.67 | 10.10 | 88.23 | 124.59 |
| Qoraqalpoq | 27 719 | 1327 | 4.79 | 11.13 | 84.08 | 127.45 |
| Qozoq | 1 195 | 90 | 7.53 | 18.41 | 74.06 | 87.02 |
| Tadjik | 1 184 | 38 | 3.21 | 21.37 | 75.42 | 100.82 |
| Qirg'iz | 55 | 12 | 21.82 | 70.91 | 7.27 | 87.56 |
| Turkman | 34 | 7 | 20.59 | 58.82 | 20.59 | 83.23 |


**Xulosa:** O'zbek tili guruhida grant ulushi 2.65 %, rus tili guruhida 1.67 % (farq 0.98 foiz punkt, O'zbek guruhi foydasiga); grant olganlarning o'rtacha bali mos ravishda 124.61 va 124.59.
