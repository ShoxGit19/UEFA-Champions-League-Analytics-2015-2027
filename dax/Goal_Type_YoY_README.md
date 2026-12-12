# Gol turlari bo'yicha mavsumlar taqqoslanishi

9 ta gol turi uchun 54 ta measure: Right Foot, Left Foot, Header, Penalty,
Free Kick, Own Goal, Bicycle Kick, Back Heel, Volley.

## Hammasini bir martada qo'shish

1. Power BI Desktop'da hisobotni oching. YoY measure jadvali mavjud bo'lsin.
2. Chap tomondagi **DAX Query View** ni oching.
3. Goal_Type_YoY_All_Measures.dax faylini to'liq nusxalab yangi query'ga joylang.
4. **Run** ni bosing. Har bir mavsum va gol turi bo'yicha natijalarni tekshiring.
5. **Update model with changes** ni bosing. Shu nomdagi mavjud measurelar yangilanadi.
6. Season slicer: 'public vw_dim_seasons'[SEASON], **Single select = On**.
7. Barcha *_Goals_Change_Pct measurelar: **Percentage**, **1 decimal place**.
8. PBIX faylini saqlang.

**Run** query natijasini ko'rsatadi; measurelarni modelga saqlash uchun
**Update model with changes** ham bosilishi kerak.
Query barcha mavsumlarni ko'rsatadi; reportdagi slicerlar query'ga o'tmaydi.

## Alohida qo'shish

Goal_Type_YoY_All_Measures.dax ichidagi kerakli MEASURE blokini
**YoY > New measure** oynasiga nusxalang (MEASURE 'YoY'[Nomi] = o'rniga Nomi =).

## Har bir tur uchun

| Measure oxiri | Vazifasi |
|---|---|
| _Goals_Count | Tanlangan mavsumdagi gol soni |
| _Goals_Prev_Season | Oldingi kalendar mavsumdagi gol soni |
| _Goals_Change | Tanlangan mavsum minus oldingi mavsum |
| _Goals_Change_Pct | Farq / oldingi mavsum |
| _Change_Ind | Strelka va son, masalan: ? +20 ta |
| _Change_Color | Yashil, qizil yoki kulrang HEX rangi |

Prefikslar: Right_Foot, Left_Foot, Header, Penalty, Free_Kick,
Own, Bicycle_Kick, Back_Heel, Volley.

Card asosiy qiymati: masalan, Right_Foot_Goals_Count.
Qo'shimcha yozuv: Right_Foot_Change_Ind.
Yozuv rangi: **fx > Field value > Right_Foot_Change_Color**.

## Hisoblash qoidalari

- Jadval nomlari: public vw_goals, public vw_matches, public vw_dim_seasons.
- Mavsumdan matches/goals jadvallariga faol relationshiplar kerak.
- Mavsum qiymatlari 2026-2027 formatida bo'lishi kerak.
- Aynan oldingi mavsum olinadi: 2026-2027 -> 2025-2026.
- Bitta mavsum tanlanmasa, sonli measurelar BLANK qaytaradi.
- Oldingi mavsum dimension jadvalida bo'lmasa, taqqoslash BLANK bo'ladi.
- Mavsum mavjud, lekin shu turdagi gol yo'q bo'lsa, son 0 bo'ladi.
- Oldingi mavsumda 0 gol bo'lsa, foiz BLANK bo'ladi.
- Tanlangan mavsumning mavjud gollari oldingi mavsumning jami gollari bilan
  solishtiriladi; bir xil matchday yoki sanagacha bo'lgan taqqoslash emas.
- Hisoblash GOAL_DESC kategoriyalariga tayanadi: Penalty yoki Free Kick
  alohida kategoriya bo'lsa, ularning oyoq bilan urilganini qayta tasniflamaydi.
- Stage kabi boshqa filtrlar model relationshiplari orqali ta'sir qiladi.

## Tekshiruv

Fayllar tuzilishi, 54 ta noyob measure, ichki measure havolalari va Excel'dagi
9 ta gol kategoriyasi tekshirildi. Mahalliy Excel asosidagi kutilgan hisoblar
tayyorlandi. DAX Power BI hisoblash mexanizmida ishga tushirilmagan:
modeldagi natijalarni query'ni Run qilib tekshiring.

Microsoft hujjati:
https://learn.microsoft.com/en-us/power-bi/transform-model/dax-query-view

## Bitta HTML vizual

Goal_Type_YoY_HTML.txt 8 ta gol turini (Own Goal'siz) bitta 4 x 2 HTML
kartada ko'rsatadi. HTML Content vizualining o'lchami: 851 x 175.
