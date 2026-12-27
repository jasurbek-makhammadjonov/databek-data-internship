# 2-topshiriq: Jobgram biznes-tahlili

1-topshiriqda qurilgan star schema ustida SQL tahlil. Natija va xulosalar: [ANALYSIS.md](ANALYSIS.md).

## Talablar

- 1-topshiriq bajarilgan bo'lishi kerak (PostgreSQL ishlab turibdi, `.env` sozlangan, `python main.py` ishga tushirilgan).
- `data/` papkasida qo'shimcha `messages.csv` va `channels.csv` fayllari bo'lishi kerak.

## Ishga tushirish

Loyihaning asosiy papkasida:

```bash
python -m task2.run
```

Skript kanallarni bazaga qo'shadi, view yaratadi va so'rovlar natijasini terminalga chiqaradi. Qayta ishga tushirilsa dublikat paydo bo'lmaydi.

## Fayllar

| Fayl | Vazifasi |
|---|---|
| `run.py` | Kanallarni yuklaydi va so'rovlarni ishga tushiradi |
| `analysis.sql` | View va barcha SQL so'rovlar |
| `ANALYSIS.md` | So'rov, natija va xulosalar |

## Sxemaga qo'shimchalar

| Obyekt | Tavsif |
|---|---|
| `dim_channels` | `channel_key` (PK), `channel_name` |
| `fact_jobs.channel_key` | `dim_channels` ga Foreign Key |
| `v_uz_jobs` | O'zbekiston vakansiyalari va ularning viloyati |

Kanal bog'lanishi: `jobs.message_id → messages.id → messages.chat_id → channels.chat_id`.

## Savollar

1. IT sohasida top-5 ko'nikma
2. Toshkent va viloyatlar maosh farqi, vakansiyalar o'sishi
3. "Oltin" kasblar
4. Sifatli vakansiyalar eng ko'p chiqadigan kanallar
5. Qo'shimcha: talablar soni va maosh
6. Qo'shimcha: masofaviy va ofis ishlari

## Ko'rsatkichlar

- **Maosh farqi:** `(Toshkent − viloyatlar) / viloyatlar × 100`, faqat asl ko'rsatilgan maoshlar.
- **O'sish:** 2024-yil oktabrdan noyabrga, kunlik o'rtacha vakansiyalar soni bo'yicha.
- **Sifatli vakansiya:** maosh ko'rsatilgan, 75-persentildan past emas (7 311 876 so'm) va kamida 3 ta talab bor.

## Cheklovlar

- Kirill matnlar manbada buzilgan, shu sababli ayrim kasb va hududlar aniqlanmagan.
- Takroriy e'lonlar umumiy hisobdan olib tashlanmagan.