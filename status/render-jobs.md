# משימות התמונה של FB101 (2026-12-16)

> נוצר בקוד: `python3 scripts/render/registry.py`. הנתונים המלאים לכל משימה (תלויות, מודל, פרומפט, קלטים, מסכה, פלט, שערים, עלות, נקודת אישור, סטטוס): `status/render-jobs.json`. ההרצה: `scripts/render/gemini_run.py`, ההוראות: `docs/render-runbook-2026-12-16.md`. **לא נקראה שום API של תמונות.**

## 0. בקצרה

- **7,646 משימות** במספור קבוע `R-<style>-<room>-<frame>-<stage>-<slot>-<option>`; 7,258 מהן קריאות תמונה, והשאר קוד (clay, פיצול, הדפסים).
- **מוכנות להרצה (planned):** 2,270; **חסומות במוצר חסר:** 5,240; כבר נעשו: 19; בתור של var2 (שורות Q): 117.
- **עלות משוערת של כל ה-planned:** Google ‏$185.57 (×1.25 לטייקים: $231.86) מול var2 ‏765,680 קרדיט (×1.25: 957,052).
- **עריכות הקבוצה מותנות:** 158 רשומות, אבל לפי גיליונות שלב 1 צפויות כ-104 (2 לפריים, 52 פריימים). הצפי: $10.81 במקום $16.43 ב-Google, 41,600 במקום 63,200 ב-var2.

## 1. לפי שלב

| | jobs | planned | of them conditional | blocked | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| clay | 56 | 48 | 0 | 0 | 8 | 0 | $0.00 | $0.00 | 0 | 0 |
| still | 368 | 349 | 0 | 0 | 0 | 19 | $23.56 | $29.42 | 111,680 | 139,600 |
| plate | 56 | 48 | 0 | 0 | 4 | 4 | $4.92 | $6.15 | 31,200 | 38,976 |
| hero | 56 | 48 | 0 | 0 | 3 | 5 | $5.12 | $6.40 | 31,200 | 38,976 |
| edit | 341 | 158 | 158 | 165 | 4 | 14 | $16.43 | $20.53 | 63,200 | 79,000 |
| sample | 92 | 84 | 0 | 4 | 0 | 4 | $8.62 | $10.77 | 33,600 | 42,000 |
| split | 56 | 52 | 0 | 0 | 0 | 4 | $0.00 | $0.00 | 0 | 0 |
| wheel | 6553 | 1483 | 0 | 5070 | 0 | 0 | $126.92 | $158.58 | 494,800 | 618,500 |
| q | 68 | 0 | 0 | 1 | 0 | 67 | $0.00 | $0.00 | 0 | 0 |

## 2. לפי נקודת אישור (FB101: מנות)

- **AP2-BATCH:** אישור 2 לכל הבריפים והמוצרים יחד. פותח את clay, הסטילס של ברירות המחדל ועמדת הדוגמה, הפלייטים, הגיבורים, עריכות הקבוצה, הדוגמה והפיצול.
- **AP3-BATCH:** אישור 3 לכל מעטפות החדרים ועמדת הדוגמה יחד. פותח את אפשרויות הגלגל 2–8 (ילדים 12) והסטילס שלהן.

| | jobs | planned | of them conditional | blocked | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AP2-BATCH | 870 | 632 | 158 | 169 | 19 | 50 | $48.19 | $60.21 | 221,280 | 276,552 |
| AP3-BATCH | 6708 | 1638 | 0 | 5070 | 0 | 0 | $137.38 | $171.65 | 544,400 | 680,500 |
| approved (var2 queue) | 57 | 0 | 0 | 1 | 0 | 56 | $0.00 | $0.00 | 0 | 0 |
| owner approval of the line | 11 | 0 | 0 | 0 | 0 | 11 | $0.00 | $0.00 | 0 | 0 |

## 3. לפי בית

| | jobs | planned | of them conditional | blocked | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nordic | 1368 | 449 | 23 | 872 | 7 | 40 | $37.05 | $46.29 | 152,280 | 190,344 |
| modern-country | 1643 | 384 | 25 | 1220 | 12 | 27 | $30.62 | $38.25 | 125,480 | 156,844 |
| boho | 1778 | 566 | 37 | 1207 | 0 | 5 | $45.97 | $57.43 | 191,620 | 239,512 |
| mediterranean | 1644 | 529 | 43 | 1111 | 0 | 4 | $43.84 | $54.78 | 179,940 | 224,912 |
| japandi | 1179 | 342 | 30 | 829 | 0 | 8 | $28.09 | $35.10 | 116,360 | 145,440 |
| warm-modern | 27 | 0 | 0 | 0 | 0 | 27 | $0.00 | $0.00 | 0 | 0 |
| all | 7 | 0 | 0 | 1 | 0 | 6 | $0.00 | $0.00 | 0 | 0 |

## 4. לפי חדר

| | jobs | planned | of them conditional | blocked | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nordic/master | 327 | 117 | 0 | 178 | 5 | 27 | $9.55 | $11.93 | 38,880 | 48,600 |
| nordic/boy | 166 | 58 | 3 | 105 | 1 | 2 | $5.19 | $6.48 | 21,120 | 26,400 |
| nordic/girl | 152 | 44 | 3 | 105 | 1 | 2 | $4.24 | $5.30 | 16,640 | 20,800 |
| nordic/work | 128 | 54 | 4 | 74 | 0 | 0 | $4.42 | $5.52 | 18,020 | 22,524 |
| nordic/bath | 225 | 42 | 5 | 183 | 0 | 0 | $3.39 | $4.23 | 15,000 | 18,748 |
| nordic/hall | 361 | 134 | 8 | 227 | 0 | 0 | $10.27 | $12.83 | 42,620 | 53,272 |
| modern-country/master | 359 | 118 | 0 | 216 | 10 | 15 | $9.83 | $12.29 | 39,360 | 49,200 |
| modern-country/boy | 243 | 46 | 4 | 194 | 1 | 2 | $3.93 | $4.91 | 15,920 | 19,900 |
| modern-country/girl | 236 | 40 | 4 | 193 | 1 | 2 | $3.56 | $4.45 | 14,080 | 17,600 |
| modern-country/work | 171 | 44 | 4 | 127 | 0 | 0 | $3.29 | $4.11 | 13,620 | 17,024 |
| modern-country/bath | 252 | 35 | 5 | 217 | 0 | 0 | $2.85 | $3.56 | 12,600 | 15,748 |
| modern-country/hall | 374 | 101 | 8 | 273 | 0 | 0 | $7.16 | $8.95 | 29,900 | 37,372 |
| boho/master | 326 | 157 | 7 | 169 | 0 | 0 | $12.98 | $16.22 | 53,640 | 67,048 |
| boho/boy | 235 | 57 | 4 | 178 | 0 | 0 | $4.85 | $6.06 | 20,180 | 25,224 |
| boho/girl | 223 | 45 | 4 | 178 | 0 | 0 | $4.01 | $5.01 | 16,260 | 20,324 |
| boho/kitchen | 312 | 117 | 7 | 195 | 0 | 0 | $9.06 | $11.31 | 38,040 | 47,548 |
| boho/work | 154 | 52 | 4 | 102 | 0 | 0 | $4.32 | $5.39 | 17,460 | 21,824 |
| boho/bath | 255 | 43 | 5 | 212 | 0 | 0 | $3.63 | $4.54 | 15,720 | 19,648 |
| boho/hall | 268 | 95 | 6 | 173 | 0 | 0 | $7.12 | $8.90 | 30,320 | 37,896 |
| mediterranean/master | 329 | 137 | 10 | 192 | 0 | 0 | $11.78 | $14.71 | 47,560 | 59,448 |
| mediterranean/boy | 207 | 61 | 4 | 146 | 0 | 0 | $5.16 | $6.45 | 21,220 | 26,524 |
| mediterranean/girl | 197 | 49 | 4 | 148 | 0 | 0 | $4.28 | $5.35 | 17,220 | 21,524 |
| mediterranean/kitchen | 303 | 96 | 7 | 207 | 0 | 0 | $7.53 | $9.41 | 31,080 | 38,848 |
| mediterranean/work | 139 | 51 | 4 | 88 | 0 | 0 | $4.18 | $5.22 | 16,980 | 21,224 |
| mediterranean/bath | 232 | 48 | 6 | 184 | 0 | 0 | $4.25 | $5.31 | 17,960 | 22,448 |
| mediterranean/hall | 233 | 87 | 8 | 146 | 0 | 0 | $6.65 | $8.31 | 27,920 | 34,896 |
| japandi/master | 292 | 119 | 8 | 173 | 0 | 0 | $9.93 | $12.40 | 40,360 | 50,448 |
| japandi/boy | 151 | 30 | 3 | 121 | 0 | 0 | $2.54 | $3.17 | 10,420 | 13,024 |
| japandi/girl | 163 | 30 | 3 | 133 | 0 | 0 | $2.54 | $3.17 | 10,420 | 13,024 |
| japandi/work | 141 | 49 | 4 | 92 | 0 | 0 | $3.90 | $4.88 | 16,020 | 20,024 |
| japandi/bath | 239 | 32 | 6 | 207 | 0 | 0 | $2.68 | $3.35 | 11,720 | 14,648 |
| japandi/hall | 185 | 82 | 6 | 103 | 0 | 0 | $6.50 | $8.13 | 27,420 | 34,272 |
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
| nordic/master | 178 | bedding, bedside-carafe, bedside-sconces, bench-basket, bench-throw, candle-holders, floor-lamp, magazine-holder, nightstand-tray, nightstand-vase, pillowcases, planter, rug, sill-vase, throw, trinket-dish |
| nordic/boy | 105 | bedding, bedspread, bookshelf, desk-organizer, framed-prints, pendant, pillowcase, roman-blind, rug, toy-basket, toys, wall-sconce |
| nordic/girl | 105 | bedding, bedspread, bookshelf, desk-organizer, framed-prints, pendant, pillowcase, roman-blind, rug, toy-basket, toys, wall-sconce |
| nordic/work | 74 | bookends, chair-throw, desk-lamp, desk-organizer, desk-tray, magazine-holder, planter, rug, shelf-boxes, shelf-vase, wall-sconce, waste-basket |
| nordic/bath | 183 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-vase |
| nordic/hall | 227 | bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, door-mat, exterior-wall-light, gallery-art, gallery-stool, key-tray, picture-lights, runner-rug, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| modern-country/master | 216 | basket, bedding, bedside-carafe, bedside-sconces, bench-basket, bench-throw, candle-holders, curtains, floor-lamp, framed-art-2, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, rug, shelf-vase-left, shelf-vase-right, sill-vase, throw, trinket-dish |
| modern-country/boy | 194 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, floor-cushion, framed-prints, night-light, peg-rail, pendant, pillowcase, roman-blind, rug, skateboard, soft-toy, toy-basket, toy-cars, under-desk-bin, wall-sconce |
| modern-country/girl | 193 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, doll, doll-pram, floor-cushion, framed-prints, night-light, peg-rail, pendant, pillowcase, roman-blind, rug, soft-toy, toy-basket, under-desk-bin, wall-sconce |
| modern-country/work | 127 | basket, bookends, chair-throw, curtains, desk-candle, desk-dish, desk-lamp, desk-organizer, desk-tray, desk-vase, framed-art-2, magazine-holder, pendant, picture-light, planter, rug, shelf-boxes, shelf-object, shelf-vase, wall-sconce, waste-basket |
| modern-country/bath | 217 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-tray, vanity-vase, wall-sconce, window-sill-vase |
| modern-country/hall | 273 | basket, bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, door-mat, exterior-wall-light, gallery-art, gallery-stool, key-tray, picture-lights, planter, runner-rug, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| boho/master | 169 | bedside-carafe, bedside-sconces, bench-basket, bench-throw, candle-holders, floor-lamp, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, rug, sill-vase, throw, trinket-dish |
| boho/boy | 178 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, floor-cushion, framed-prints, night-light, pendant, pillowcase, roman-blind, rug, skateboard, soft-toy, toy-basket, toy-cars, under-desk-bin, wall-sconce |
| boho/girl | 178 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, doll, doll-pram, floor-cushion, framed-prints, night-light, pendant, pillowcase, roman-blind, rug, soft-toy, toy-basket, under-desk-bin, wall-sconce |
| boho/kitchen | 195 | bowl, candle-holders, canisters, centerpiece-vase, condiment-set, cutting-boards, dining-pendant, dining-rug, floor-vase, herb-pots, kitchen-runner, kitchen-sconce, mug-set, open-shelf-ceramics, paper-towel-holder, serving-boards, sink-set, step-stool, table-runner, tableware-set, tea-towel, utensil-crock |
| boho/work | 102 | bookends, chair-throw, desk-candle, desk-dish, desk-lamp, desk-organizer, desk-tray, desk-vase, magazine-holder, pendant, planter, rug, shelf-boxes, shelf-object, shelf-vase, wall-sconce, waste-basket |
| boho/bath | 212 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-tray, vanity-vase, wall-sconce, window-sill-vase |
| boho/hall | 173 | basket, bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, door-mat, exterior-wall-light, gallery-art, gallery-stool, key-tray, picture-lights, planter, runner-rug, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| mediterranean/master | 192 | bedding, bedside-carafe, bedside-sconces, candle-holders, floor-lamp, framed-art-2, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, rug, shelf-vase-left, shelf-vase-right, sill-vase, throw, trinket-dish |
| mediterranean/boy | 146 | bedding, bedspread, bench-cushion, bookends, bookshelf, cushions, desk-organizer, framed-prints, pendant, pillowcase, roman-blind, rug, skateboard, soft-toy, toy-basket, toy-cars, wall-sconce |
| mediterranean/girl | 148 | bedding, bedspread, bench-cushion, bookends, bookshelf, cushions, desk-organizer, doll, doll-pram, framed-prints, pendant, pillowcase, roman-blind, rug, soft-toy, toy-basket, wall-sconce |
| mediterranean/kitchen | 207 | bench-pad, bowl, candle-holders, canisters, centerpiece-vase, condiment-set, cutting-boards, dining-pendant, dining-rug, floor-vase, herb-pots, kitchen-runner, kitchen-sconce, mug-set, open-shelf-ceramics, paper-towel-holder, sink-set, step-stool, table-runner, tableware-set, tea-towel, utensil-crock |
| mediterranean/work | 88 | bookends, chair-throw, curtains, desk-lamp, desk-organizer, desk-tray, desk-vase, framed-art-2, magazine-holder, pendant, planter, rug, shelf-boxes, shelf-vase, wall-sconce, waste-basket |
| mediterranean/bath | 184 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-vase, wall-sconce |
| mediterranean/hall | 146 | bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, gallery-art, gallery-stool, key-tray, planter, runner-rug, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| japandi/master | 173 | basket, bedding, bedside-carafe, bedside-sconces, candle-holders, cushions, floor-cushion, floor-lamp, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, rug, sill-vase, throw, trinket-dish |
| japandi/boy | 121 | bedding, bedspread, bookends, bookshelf, cushions, desk-lamp, floor-cushion, framed-prints, pen-cup, pendant, pillowcase, rug, toy-basket |
| japandi/girl | 133 | bedding, bedspread, bookends, bookshelf, cushions, desk-lamp, doll-pram, floor-cushion, framed-prints, pen-cup, pendant, pillowcase, rug, toy-basket |
| japandi/work | 92 | basket, bookends, chair-throw, desk-dish, desk-lamp, desk-organizer, desk-tray, magazine-holder, pendant, planter, rug, shelf-boxes, shelf-object, shelf-vase, waste-basket |
| japandi/bath | 207 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-tray, vanity-vase, wall-sconce |
| japandi/hall | 103 | basket, bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, gallery-art, gallery-stool, key-tray, picture-lights, runner-rug, storage-boxes, table-lamp, umbrella-stand, wall-hooks |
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
| boho/master | MB0, MB1 | `briefs/scene-boho-master-2026-12-17.md` | throw |
| boho/boy | K-boy | `briefs/scene-boho-boy-2026-12-17.md` | bedspread |
| boho/girl | K-girl | `briefs/scene-boho-girl-2026-12-17.md` | bedspread |
| boho/kitchen | D1, D2 | `briefs/scene-boho-dining-2026-12-17.md` | dining-pendant |
| boho/work | W0 | `briefs/scene-boho-work-2026-12-17.md` | chair-throw |
| boho/bath | B1, B2 | `briefs/scene-boho-bath-2026-12-17.md` | shower-curtain |
| boho/hall | D0, HDx, HT, HC | **חסר** (master-designer) | bench-throw |
| mediterranean/master | MB0, MB1 | `briefs/scene-mediterranean-master-2026-12-17.md` | throw |
| mediterranean/boy | K-boy | `briefs/scene-mediterranean-boy-2026-12-17.md` | bedspread |
| mediterranean/girl | K-girl | `briefs/scene-mediterranean-girl-2026-12-17.md` | bedspread |
| mediterranean/kitchen | D1, D2 | `briefs/scene-mediterranean-dining-2026-12-17.md` | table-runner |
| mediterranean/work | W0 | `briefs/scene-mediterranean-work-2026-12-17.md` | wall-sconce |
| mediterranean/bath | B2, B1 | `briefs/scene-mediterranean-bath-2026-12-17.md` | bath-towels |
| mediterranean/hall | D0, HT, HDx, HC | **חסר** (master-designer) | bench-throw |
| japandi/master | MB0, MB1 | `briefs/scene-japandi-master-2026-12-17.md` | bedding |
| japandi/boy | K-boy | `briefs/scene-japandi-boy-2026-12-17.md` | bedspread |
| japandi/girl | K-girl | `briefs/scene-japandi-girl-2026-12-17.md` | bedspread |
| japandi/work | W0 | `briefs/scene-japandi-work-2026-12-17.md` | desk-tray |
| japandi/bath | B1, B2 | `briefs/scene-japandi-bath-2026-12-17.md` | vanity-vase |
| japandi/hall | D0, HT, HC | **חסר** (master-designer) | key-tray |

## 7. מקרא

- **planned:** הכול מוכן חוץ מהתמונה עצמה; רצה כשהתלויות גמורות והאישור ניתן.
- **done before / on the var2 queue:** כבר נעשה, או שורת Q מאושרת ב-`status/var2-queue.json`. לא נספרים בעלות, כדי שלא ישולם פעמיים.
- **conditional:** עריכת קבוצה רצה רק אם שער הגיבור נכשל בקבוצה (`gemini_run.py need <id>`).
- **מחירי Google:** ‏gemini-3.1-flash-image ‏(Nano Banana 2): ‏2K ‏$0.101, ‏1K ‏$0.067 לתמונה, ועוד קלט ($0.50 למיליון טוקן, 1,120 לתמונה). **var2:** ‏seedream ‏650, ‏nano ‏400, ‏flux-2 עם מט 320.

