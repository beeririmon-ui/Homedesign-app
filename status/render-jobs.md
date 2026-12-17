# משימות התמונה של FB101 (2026-12-16)

> נוצר בקוד: `python3 scripts/render/registry.py`. הנתונים המלאים לכל משימה (תלויות, מודל, פרומפט, קלטים, מסכה, פלט, שערים, עלות, נקודת אישור, סטטוס): `status/render-jobs.json`. ההרצה: `scripts/render/gemini_run.py`, ההוראות: `docs/render-runbook-2026-12-16.md`. **לא נקראה שום API של תמונות.**

## 0. בקצרה

- **7,615 משימות** במספור קבוע `R-<style>-<room>-<frame>-<stage>-<slot>-<option>`; 7,236 מהן קריאות תמונה, והשאר קוד (clay, פיצול, הדפסים).
- **מוכנות להרצה (planned):** 2,035; **חסומות במוצר חסר:** 5,444; כבר נעשו: 19; בתור של var2 (שורות Q): 117.
- **עלות משוערת של כל ה-planned:** Google ‏$163.58 (×1.25 לטייקים: $204.38) מול var2 ‏678,000 קרדיט (×1.25: 847,452).
- **עריכות הקבוצה מותנות:** 156 רשומות, אבל לפי גיליונות שלב 1 צפויות כ-104 (2 לפריים, 52 פריימים). הצפי: $10.82 במקום $16.22 ב-Google, 41,600 במקום 62,400 ב-var2.

## 1. לפי שלב

| | jobs | planned | of them conditional | blocked | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| clay | 56 | 48 | 0 | 0 | 8 | 0 | $0.00 | $0.00 | 0 | 0 |
| still | 334 | 315 | 0 | 0 | 0 | 19 | $21.26 | $26.55 | 100,800 | 126,000 |
| plate | 56 | 48 | 0 | 0 | 4 | 4 | $4.92 | $6.15 | 31,200 | 38,976 |
| hero | 56 | 48 | 0 | 0 | 3 | 5 | $5.12 | $6.40 | 31,200 | 38,976 |
| edit | 344 | 156 | 156 | 170 | 4 | 14 | $16.22 | $20.27 | 62,400 | 78,000 |
| sample | 92 | 83 | 0 | 5 | 0 | 4 | $8.52 | $10.64 | 33,200 | 41,500 |
| split | 56 | 52 | 0 | 0 | 0 | 4 | $0.00 | $0.00 | 0 | 0 |
| wheel | 6553 | 1285 | 0 | 5268 | 0 | 0 | $107.52 | $134.35 | 419,200 | 524,000 |
| q | 68 | 0 | 0 | 1 | 0 | 67 | $0.00 | $0.00 | 0 | 0 |

## 2. לפי נקודת אישור (FB101: מנות)

- **AP2-BATCH:** אישור 2 לכל הבריפים והמוצרים יחד. פותח את clay, הסטילס של ברירות המחדל ועמדת הדוגמה, הפלייטים, הגיבורים, עריכות הקבוצה, הדוגמה והפיצול.
- **AP3-BATCH:** אישור 3 לכל מעטפות החדרים ועמדת הדוגמה יחד. פותח את אפשרויות הגלגל 2–8 (ילדים 12) והסטילס שלהן.

| | jobs | planned | of them conditional | blocked | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AP2-BATCH | 868 | 624 | 156 | 175 | 19 | 50 | $47.55 | $59.40 | 218,480 | 273,052 |
| AP3-BATCH | 6679 | 1411 | 0 | 5268 | 0 | 0 | $116.03 | $144.98 | 459,520 | 574,400 |
| approved (var2 queue) | 57 | 0 | 0 | 1 | 0 | 56 | $0.00 | $0.00 | 0 | 0 |
| owner approval of the line | 11 | 0 | 0 | 0 | 0 | 11 | $0.00 | $0.00 | 0 | 0 |

## 3. לפי בית

| | jobs | planned | of them conditional | blocked | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nordic | 1350 | 377 | 23 | 926 | 7 | 40 | $30.36 | $37.94 | 125,080 | 156,344 |
| modern-country | 1641 | 356 | 25 | 1246 | 12 | 27 | $27.78 | $34.71 | 114,360 | 142,944 |
| boho | 1767 | 497 | 36 | 1265 | 0 | 5 | $39.24 | $49.03 | 164,820 | 206,012 |
| mediterranean | 1644 | 487 | 42 | 1153 | 0 | 4 | $39.67 | $49.56 | 163,620 | 204,512 |
| japandi | 1179 | 318 | 30 | 853 | 0 | 8 | $26.52 | $33.14 | 110,120 | 137,640 |
| warm-modern | 27 | 0 | 0 | 0 | 0 | 27 | $0.00 | $0.00 | 0 | 0 |
| all | 7 | 0 | 0 | 1 | 0 | 6 | $0.00 | $0.00 | 0 | 0 |

## 4. לפי חדר

| | jobs | planned | of them conditional | blocked | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nordic/master | 322 | 103 | 0 | 187 | 5 | 27 | $8.29 | $10.36 | 33,680 | 42,100 |
| nordic/boy | 161 | 44 | 3 | 114 | 1 | 2 | $3.93 | $4.91 | 15,920 | 19,900 |
| nordic/girl | 152 | 35 | 3 | 114 | 1 | 2 | $3.32 | $4.15 | 13,040 | 16,300 |
| nordic/work | 127 | 43 | 4 | 84 | 0 | 0 | $3.32 | $4.15 | 13,700 | 17,124 |
| nordic/bath | 222 | 35 | 5 | 187 | 0 | 0 | $2.78 | $3.47 | 12,440 | 15,548 |
| nordic/hall | 357 | 117 | 8 | 240 | 0 | 0 | $8.73 | $10.91 | 36,300 | 45,372 |
| modern-country/master | 356 | 104 | 0 | 227 | 10 | 15 | $8.50 | $10.62 | 34,000 | 42,500 |
| modern-country/boy | 241 | 39 | 4 | 199 | 1 | 2 | $3.28 | $4.10 | 13,280 | 16,600 |
| modern-country/girl | 237 | 37 | 4 | 197 | 1 | 2 | $3.22 | $4.02 | 12,800 | 16,000 |
| modern-country/work | 174 | 44 | 4 | 130 | 0 | 0 | $3.18 | $3.98 | 13,380 | 16,724 |
| modern-country/bath | 251 | 35 | 5 | 216 | 0 | 0 | $2.85 | $3.56 | 12,600 | 15,748 |
| modern-country/hall | 374 | 97 | 8 | 277 | 0 | 0 | $6.75 | $8.44 | 28,300 | 35,372 |
| boho/master | 315 | 133 | 7 | 182 | 0 | 0 | $10.91 | $13.63 | 44,920 | 56,148 |
| boho/boy | 235 | 48 | 4 | 187 | 0 | 0 | $3.93 | $4.91 | 16,580 | 20,724 |
| boho/girl | 223 | 36 | 4 | 187 | 0 | 0 | $3.09 | $3.86 | 12,660 | 15,824 |
| boho/kitchen | 308 | 99 | 7 | 209 | 0 | 0 | $7.35 | $9.18 | 31,160 | 38,948 |
| boho/work | 157 | 46 | 4 | 111 | 0 | 0 | $3.60 | $4.49 | 14,820 | 18,524 |
| boho/bath | 255 | 45 | 5 | 210 | 0 | 0 | $3.80 | $4.75 | 16,440 | 20,548 |
| boho/hall | 269 | 90 | 5 | 179 | 0 | 0 | $6.57 | $8.21 | 28,240 | 35,296 |
| mediterranean/master | 328 | 127 | 10 | 201 | 0 | 0 | $10.79 | $13.48 | 43,640 | 54,548 |
| mediterranean/boy | 206 | 53 | 4 | 153 | 0 | 0 | $4.48 | $5.60 | 18,500 | 23,124 |
| mediterranean/girl | 197 | 42 | 4 | 155 | 0 | 0 | $3.57 | $4.46 | 14,420 | 18,024 |
| mediterranean/kitchen | 303 | 92 | 7 | 211 | 0 | 0 | $7.12 | $8.90 | 29,480 | 36,848 |
| mediterranean/work | 140 | 43 | 4 | 97 | 0 | 0 | $3.36 | $4.20 | 13,780 | 17,224 |
| mediterranean/bath | 234 | 51 | 6 | 183 | 0 | 0 | $4.49 | $5.61 | 19,000 | 23,748 |
| mediterranean/hall | 232 | 79 | 7 | 153 | 0 | 0 | $5.87 | $7.33 | 24,800 | 30,996 |
| japandi/master | 292 | 108 | 8 | 184 | 0 | 0 | $9.04 | $11.29 | 36,840 | 46,048 |
| japandi/boy | 152 | 25 | 3 | 127 | 0 | 0 | $2.13 | $2.66 | 8,820 | 11,024 |
| japandi/girl | 164 | 25 | 3 | 139 | 0 | 0 | $2.13 | $2.66 | 8,820 | 11,024 |
| japandi/work | 142 | 46 | 4 | 96 | 0 | 0 | $3.66 | $4.58 | 15,140 | 18,924 |
| japandi/bath | 239 | 40 | 6 | 199 | 0 | 0 | $3.46 | $4.33 | 14,840 | 18,548 |
| japandi/hall | 182 | 74 | 6 | 108 | 0 | 0 | $6.10 | $7.62 | 25,660 | 32,072 |
| nordic/dining | 4 | 0 | 0 | 0 | 0 | 4 | $0.00 | $0.00 | 0 | 0 |
| warm-modern/living-room | 4 | 0 | 0 | 0 | 0 | 4 | $0.00 | $0.00 | 0 | 0 |
| warm-modern/master | 9 | 0 | 0 | 0 | 0 | 9 | $0.00 | $0.00 | 0 | 0 |
| warm-modern/work | 2 | 0 | 0 | 0 | 0 | 2 | $0.00 | $0.00 | 0 | 0 |
| warm-modern/boy | 1 | 0 | 0 | 0 | 0 | 1 | $0.00 | $0.00 | 0 | 0 |
| warm-modern/girl | 2 | 0 | 0 | 0 | 0 | 2 | $0.00 | $0.00 | 0 | 0 |
| warm-modern/dining | 4 | 0 | 0 | 0 | 0 | 4 | $0.00 | $0.00 | 0 | 0 |
| all/various | 6 | 0 | 0 | 1 | 0 | 5 | $0.00 | $0.00 | 0 | 0 |
| nordic/various | 3 | 0 | 0 | 0 | 0 | 3 | $0.00 | $0.00 | 0 | 0 |
| modern-country/various | 3 | 0 | 0 | 0 | 0 | 3 | $0.00 | $0.00 | 0 | 0 |
| japandi/various | 3 | 0 | 0 | 0 | 0 | 3 | $0.00 | $0.00 | 0 | 0 |
| warm-modern/various | 3 | 0 | 0 | 0 | 0 | 3 | $0.00 | $0.00 | 0 | 0 |
| boho/various | 2 | 0 | 0 | 0 | 0 | 2 | $0.00 | $0.00 | 0 | 0 |
| nordic/living-room | 2 | 0 | 0 | 0 | 0 | 2 | $0.00 | $0.00 | 0 | 0 |
| modern-country/living-room | 4 | 0 | 0 | 0 | 0 | 4 | $0.00 | $0.00 | 0 | 0 |
| modern-country/dining | 1 | 0 | 0 | 0 | 0 | 1 | $0.00 | $0.00 | 0 | 0 |
| japandi/living-room | 2 | 0 | 0 | 0 | 0 | 2 | $0.00 | $0.00 | 0 | 0 |
| japandi/dining | 3 | 0 | 0 | 0 | 0 | 3 | $0.00 | $0.00 | 0 | 0 |
| warm-modern/bath | 1 | 0 | 0 | 0 | 0 | 1 | $0.00 | $0.00 | 0 | 0 |
| warm-modern/kids | 1 | 0 | 0 | 0 | 0 | 1 | $0.00 | $0.00 | 0 | 0 |
| boho/living-room | 3 | 0 | 0 | 0 | 0 | 3 | $0.00 | $0.00 | 0 | 0 |
| mediterranean/living-room | 2 | 0 | 0 | 0 | 0 | 2 | $0.00 | $0.00 | 0 | 0 |
| mediterranean/various | 2 | 0 | 0 | 0 | 0 | 2 | $0.00 | $0.00 | 0 | 0 |
| all/living-room | 1 | 0 | 0 | 0 | 0 | 1 | $0.00 | $0.00 | 0 | 0 |

## 5. חסום במוצר: העמדות

משימה חסומה כשאין כרטיס מוצר לברירת המחדל או לאפשרות. אפשרויות 4–8 (ילדים 9–12) חסומות ברובן כי אין עוד מועמדים בבחירה ובמאגר הכרטיסים (כלל FB82: מועמד, ציון סגנון 7 ומעלה, שורת מחיר).

| חדר | משימות חסומות | עמדות |
| --- | --- | --- |
| nordic/master | 187 | bedding, bedside-carafe, bedside-sconces, bench-basket, bench-throw, candle-holders, curtains, floor-lamp, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, rug, sill-vase, throw, trinket-dish |
| nordic/boy | 114 | bedding, bedspread, bookshelf, desk-organizer, framed-prints, pendant, pillowcase, roman-blind, rug, toy-basket, toys, wall-sconce |
| nordic/girl | 114 | bedding, bedspread, bookshelf, desk-organizer, framed-prints, pendant, pillowcase, roman-blind, rug, toy-basket, toys, wall-sconce |
| nordic/work | 84 | bookends, chair-throw, curtains, desk-lamp, desk-organizer, desk-tray, magazine-holder, pendant, planter, rug, shelf-boxes, shelf-vase, wall-sconce, waste-basket |
| nordic/bath | 187 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-vase |
| nordic/hall | 240 | bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, door-mat, exterior-wall-light, gallery-art, gallery-stool, key-tray, picture-lights, runner-rug, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| modern-country/master | 227 | basket, bedding, bedside-carafe, bedside-sconces, bench-basket, bench-throw, candle-holders, curtains, floor-lamp, framed-art-2, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, rug, shelf-vase-left, shelf-vase-right, sill-vase, throw, trinket-dish |
| modern-country/boy | 199 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, floor-cushion, framed-prints, night-light, peg-rail, pendant, pillowcase, roman-blind, rug, skateboard, soft-toy, toy-basket, toy-cars, under-desk-bin, wall-sconce |
| modern-country/girl | 197 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, doll, doll-pram, floor-cushion, framed-prints, night-light, peg-rail, pendant, pillowcase, roman-blind, rug, soft-toy, toy-basket, under-desk-bin, wall-sconce |
| modern-country/work | 130 | basket, bookends, chair-throw, curtains, desk-candle, desk-dish, desk-lamp, desk-organizer, desk-tray, desk-vase, framed-art-2, magazine-holder, pendant, picture-light, planter, rug, shelf-boxes, shelf-object, shelf-vase, wall-sconce, waste-basket |
| modern-country/bath | 216 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-tray, vanity-vase, wall-sconce, window-sill-vase |
| modern-country/hall | 277 | basket, bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, door-mat, exterior-wall-light, gallery-art, gallery-stool, key-tray, picture-lights, planter, runner-rug, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| boho/master | 182 | bedside-carafe, bedside-sconces, bench-basket, bench-throw, candle-holders, curtains, cushions, floor-lamp, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, rug, sill-vase, throw, trinket-dish |
| boho/boy | 187 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, floor-cushion, framed-prints, night-light, pendant, pillowcase, roman-blind, rug, skateboard, soft-toy, toy-basket, toy-cars, under-desk-bin, wall-sconce |
| boho/girl | 187 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, doll, doll-pram, floor-cushion, framed-prints, night-light, pendant, pillowcase, roman-blind, rug, soft-toy, toy-basket, under-desk-bin, wall-sconce |
| boho/kitchen | 209 | bowl, candle-holders, canisters, centerpiece-vase, condiment-set, curtains, cutting-boards, dining-pendant, dining-rug, floor-vase, herb-pots, kitchen-runner, kitchen-sconce, mug-set, open-shelf-ceramics, paper-towel-holder, serving-boards, sink-set, step-stool, table-runner, tableware-set, tea-towel, utensil-crock |
| boho/work | 111 | bookends, chair-throw, curtains, desk-candle, desk-dish, desk-lamp, desk-organizer, desk-tray, desk-vase, magazine-holder, pendant, planter, rug, shelf-boxes, shelf-object, shelf-vase, wall-sconce, waste-basket |
| boho/bath | 210 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-tray, vanity-vase, wall-sconce, window-sill-vase |
| boho/hall | 179 | basket, bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, door-mat, exterior-wall-light, gallery-art, gallery-stool, key-tray, picture-lights, planter, runner-rug, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| mediterranean/master | 201 | bedding, bedside-carafe, bedside-sconces, candle-holders, curtains, floor-lamp, framed-art-2, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, rug, shelf-vase-left, shelf-vase-right, sill-vase, throw, trinket-dish |
| mediterranean/boy | 153 | bedding, bedspread, bench-cushion, bookends, bookshelf, cushions, desk-organizer, framed-prints, pendant, pillowcase, roman-blind, rug, skateboard, soft-toy, toy-basket, toy-cars, wall-sconce |
| mediterranean/girl | 155 | bedding, bedspread, bench-cushion, bookends, bookshelf, cushions, desk-organizer, doll, doll-pram, framed-prints, pendant, pillowcase, roman-blind, rug, soft-toy, toy-basket, wall-sconce |
| mediterranean/kitchen | 211 | bench-pad, bowl, candle-holders, canisters, centerpiece-vase, condiment-set, curtains, cutting-boards, dining-pendant, dining-rug, floor-vase, herb-pots, kitchen-runner, kitchen-sconce, mug-set, open-shelf-ceramics, paper-towel-holder, sink-set, step-stool, table-runner, tableware-set, tea-towel, utensil-crock |
| mediterranean/work | 97 | bookends, chair-throw, curtains, desk-lamp, desk-organizer, desk-tray, desk-vase, framed-art-2, magazine-holder, pendant, planter, rug, shelf-boxes, shelf-vase, wall-sconce, waste-basket |
| mediterranean/bath | 183 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-vase, wall-sconce |
| mediterranean/hall | 153 | bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, gallery-art, gallery-stool, key-tray, planter, runner-rug, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| japandi/master | 184 | basket, bedding, bedside-carafe, bedside-sconces, candle-holders, curtains, cushions, floor-cushion, floor-lamp, framed-art, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, rug, sill-vase, throw, trinket-dish |
| japandi/boy | 127 | bedding, bedspread, bookends, bookshelf, cushions, desk-lamp, floor-cushion, framed-prints, pen-cup, pendant, pillowcase, rug, toy-basket |
| japandi/girl | 139 | bedding, bedspread, bookends, bookshelf, cushions, desk-lamp, doll-pram, floor-cushion, framed-prints, pen-cup, pendant, pillowcase, rug, toy-basket |
| japandi/work | 96 | basket, bookends, chair-throw, desk-dish, desk-lamp, desk-organizer, desk-tray, framed-art, magazine-holder, pendant, planter, rug, shelf-boxes, shelf-object, shelf-vase, waste-basket |
| japandi/bath | 199 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-tray, vanity-vase |
| japandi/hall | 108 | basket, bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, framed-art, gallery-art, gallery-stool, key-tray, picture-lights, runner-rug, storage-boxes, table-lamp, umbrella-stand, wall-hooks |
| all/various | 1 | after sourcing: a boucle or leather pouf from Israel/AE (CJ has none); AE needs re-auth |

## 6. החדרים

| חדר | פריימים | בריף | עמדת דוגמה |
| --- | --- | --- | --- |
| nordic/master | MB0, MB1 | `briefs/scene-nordic-master-2026-12-16.md` | bedding |
| nordic/boy | K-boy | `briefs/scene-nordic-boy-2026-12-16.md` | bedspread |
| nordic/girl | K-girl | `briefs/scene-nordic-girl-2026-12-16.md` | bedspread |
| nordic/work | W0 | `briefs/scene-nordic-work-2026-12-16.md` | chair-throw |
| nordic/bath | B1, B2 | `briefs/scene-nordic-bath-2026-12-16.md` | vanity-vase |
| nordic/hall | D0, H0, C0 | **חסר** (master-designer) | bench-throw |
| modern-country/master | MB0, MB1 | `briefs/scene-modern-country-master-2026-12-16.md` | cushions |
| modern-country/boy | K-boy | `briefs/scene-modern-country-boy-2026-12-16.md` | bedspread |
| modern-country/girl | K-girl | `briefs/scene-modern-country-girl-2026-12-16.md` | bedding |
| modern-country/work | W0 | `briefs/scene-modern-country-work-2026-12-16.md` | curtains (ברירת מחדל זמנית) |
| modern-country/bath | B1, B2 | `briefs/scene-modern-country-bath-2026-12-16.md` | shower-curtain (ברירת מחדל זמנית) |
| modern-country/hall | H0, D0, C0 | **חסר** (master-designer) | bench-throw |
| boho/master | MB0, MB1 | **חסר** (master-designer) | throw |
| boho/boy | K-boy | **חסר** (master-designer) | bedspread |
| boho/girl | K-girl | **חסר** (master-designer) | bedspread |
| boho/kitchen | D1, D2 | **חסר** (master-designer) | dining-pendant |
| boho/work | W0 | **חסר** (master-designer) | chair-throw |
| boho/bath | B1, B2 | **חסר** (master-designer) | shower-curtain |
| boho/hall | D0, HDx, HT, HC | **חסר** (master-designer) | bench-throw |
| mediterranean/master | MB0, MB1 | **חסר** (master-designer) | throw |
| mediterranean/boy | K-boy | **חסר** (master-designer) | bedspread |
| mediterranean/girl | K-girl | **חסר** (master-designer) | bedspread |
| mediterranean/kitchen | D1, D2 | `briefs/scene-mediterranean-dining-2026-12-08.md` | table-runner |
| mediterranean/work | W0 | **חסר** (master-designer) | wall-sconce |
| mediterranean/bath | B2, B1 | **חסר** (master-designer) | bath-towels |
| mediterranean/hall | D0, HT, HDx, HC | **חסר** (master-designer) | bench-throw |
| japandi/master | MB0, MB1 | `briefs/scene-japandi-master-2026-12-08.md` | bedding |
| japandi/boy | K-boy | **חסר** (master-designer) | bedspread |
| japandi/girl | K-girl | **חסר** (master-designer) | bedspread |
| japandi/work | W0 | **חסר** (master-designer) | desk-tray |
| japandi/bath | B1, B2 | **חסר** (master-designer) | vanity-vase |
| japandi/hall | D0, HT, HC | **חסר** (master-designer) | key-tray |

## 7. מקרא

- **planned:** הכול מוכן חוץ מהתמונה עצמה; רצה כשהתלויות גמורות והאישור ניתן.
- **done before / on the var2 queue:** כבר נעשה, או שורת Q מאושרת ב-`status/var2-queue.json`. לא נספרים בעלות, כדי שלא ישולם פעמיים.
- **conditional:** עריכת קבוצה רצה רק אם שער הגיבור נכשל בקבוצה (`gemini_run.py need <id>`).
- **מחירי Google:** ‏gemini-3.1-flash-image ‏(Nano Banana 2): ‏2K ‏$0.101, ‏1K ‏$0.067 לתמונה, ועוד קלט ($0.50 למיליון טוקן, 1,120 לתמונה). **var2:** ‏seedream ‏650, ‏nano ‏400, ‏flux-2 עם מט 320.

