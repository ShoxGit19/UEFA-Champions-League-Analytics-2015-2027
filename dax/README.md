# UEFA Champions League DAX Measures

Bu papkadagi fayllar Power BI modelida ishlatiladigan HTML measurelarning toza nusxalari.

## Model talablari

- Season slicer: `'public vw_matches'[SEASON]`
- Match jadvali: `'public vw_matches'`
- Team jadvali: `'public vw_teams'`
- Player jadvali: `'public vw_players'`
- Goal jadvali: `'public vw_goals'`
- Season filter uchun modeldagi `SEASON_ID` relationshiplari active bo‘lishi kerak.

## Measures

| Fayl | Measure | Vazifasi |
|---|---|---|
| `Top_Teams_HTML.txt` | `Top_Teams_HTML` | Tanlangan mavsumdagi jamoalarni ochko, goal difference va urilgan gollar bo‘yicha tartiblaydi. |
| `Goal_Explosion_HTML.txt` | `Goal_Explosion_HTML` | Tanlangan mavsumdagi league-phase gollarini vaqt oralig‘i bo‘yicha HTML ko‘rinishda beradi. |
| `Team_Rank_Timeline_HTML.txt` | `Team_Rank_Timeline_HTML` | Jamoalarning mavsum davomida turdan-turga o‘zgarishini timeline ko‘rinishida beradi. |
| `UCL_Matchday_Control_Center_HTML.txt` | `UCL_Matchday_Control_Center_HTML` | Tanlangan match, jamoa va mavsum uchun matchday control-center panelini chiqaradi. |
| `Top_Scorer_Count.dax.txt` | `Top Scorer Count` | Eng ko‘p gol urgan futbolchi soni. |
| `Top_Scorer_Name.dax.txt` | `Top Scorer Name` | Eng ko‘p gol urgan futbolchi nomi. Tenglikda ism ASC. |
| `Top_Scorer_Photo.dax.txt` | `Top Scorer Photo` | Top scorer rasmi. |
| `Top_Assist_Count.dax.txt` | `Top Assist Count` | Eng ko‘p assist qilgan futbolchi soni. |
| `Top_Assist_Name.dax.txt` | `Top Assist Name` | Eng ko‘p assist qilgan futbolchi nomi. Tenglikda ism ASC. |
| `Top_Assist_Photo.dax.txt` | `Top Assist Photo` | Top assist futbolchisi rasmi. |
| `Top_Player_Profile_HTML.txt` | `Top Player Profile HTML` | Tanlangan mavsumdagi eng yuqori goal contribution qilgan futbolchi profili, club logo, player photo va bio ma’lumotlari. |

## Qo‘shimcha measurelar

| Fayl | Measure | Vazifasi |
|---|---|---|
| `Top_Scorer_Bio_HTML.txt` | `Top_Scorer_Bio_HTML` | Eng ko‘p gol urgan futbolchi bio kartasi. Klub uning gol urgan matchlaridan aniqlanadi. |
| `Goal_Type_YoY_HTML.txt` | `Goal_Type_YoY_HTML` | Gol turlarini oldingi mavsum bilan solishtiradi. Batafsil: `Goal_Type_YoY_README.md`. |

## Ishlatish tartibi

1. Fayldagi measure nomi bilan Power BI’da measure yarating.
2. To‘liq DAX kodini mos `.txt` fayldan nusxalang.
3. Measure’ni HTML Content yoki HTML Viewer custom visualiga joylang.
4. Season slicerda `public vw_matches[SEASON]` ustunidan foydalaning.

Measurelar tanlangan season bo‘lmasa, mavjud yakunlangan league-phase matchlar orasidan eng oxirgi seasonni fallback sifatida oladi.
