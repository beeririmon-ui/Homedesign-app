# משימות התמונה של FB101 (2026-12-16)

> נוצר בקוד: `python3 scripts/render/registry.py`. הנתונים המלאים לכל משימה (תלויות, מודל, פרומפט, קלטים, מסכה, פלט, שערים, עלות, נקודת אישור, סטטוס): `status/render-jobs.json`. ההרצה: `scripts/render/gemini_run.py`, ההוראות: `docs/render-runbook-2026-12-16.md`. **לא נקראה שום API של תמונות.**

## 0. בקצרה

- **7,818 משימות** במספור קבוע `R-<style>-<room>-<frame>-<stage>-<slot>-<option>`; 7,103 מהן קריאות תמונה, והשאר קוד (clay, פיצול, הדפסים).
- **מוכנות להרצה (planned):** 2,704; **חסומות במוצר חסר:** 4,651; **ממלאי מקום של שטיח (FB43):** 328 (ברירת המחדל מצוירת בגיבור מטקסט; אפשרויות ריקות מחכות לשטיח של שותף); כבר נעשו: 19; בתור של var2 (שורות Q): 116.
- **עלות משוערת של כל ה-planned:** Google ‏$226.48 (×1.25 לטייקים: $282.97) מול var2 ‏931,200 קרדיט (×1.25: 1,163,952).
- **עריכות הקבוצה מותנות:** 155 רשומות, אבל לפי גיליונות שלב 1 צפויות כ-104 (2 לפריים, 52 פריימים). הצפי: $10.82 במקום $16.12 ב-Google, 41,600 במקום 62,000 ב-var2.

## 1. לפי שלב

| | jobs | planned | of them conditional | blocked | placeholder (FB43) | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| clay | 56 | 48 | 0 | 0 | 0 | 8 | 0 | $0.00 | $0.00 | 0 | 0 |
| still | 475 | 455 | 0 | 0 | 0 | 0 | 20 | $30.71 | $38.36 | 145,600 | 182,000 |
| plate | 56 | 48 | 0 | 0 | 0 | 4 | 4 | $4.92 | $6.15 | 31,200 | 38,976 |
| hero | 56 | 48 | 0 | 0 | 0 | 3 | 5 | $5.13 | $6.40 | 31,200 | 38,976 |
| edit | 357 | 155 | 155 | 146 | 40 | 4 | 12 | $16.12 | $20.14 | 62,000 | 77,500 |
| sample | 92 | 88 | 0 | 0 | 0 | 0 | 4 | $9.03 | $11.28 | 35,200 | 44,000 |
| split | 56 | 52 | 0 | 0 | 0 | 0 | 4 | $0.00 | $0.00 | 0 | 0 |
| wheel | 6602 | 1810 | 0 | 4504 | 288 | 0 | 0 | $160.57 | $200.63 | 626,000 | 782,500 |
| q | 68 | 0 | 0 | 1 | 0 | 0 | 67 | $0.00 | $0.00 | 0 | 0 |

## 2. לפי נקודת אישור (FB101: מנות)

- **AP2-BATCH:** אישור 2 לכל הבריפים והמוצרים יחד. פותח את clay, הסטילס של ברירות המחדל ועמדת הדוגמה, הפלייטים, הגיבורים, עריכות הקבוצה, הדוגמה והפיצול.
- **AP3-BATCH:** אישור 3 לכל מעטפות החדרים ועמדת הדוגמה יחד. פותח את אפשרויות הגלגל 2–8 (ילדים 12) והסטילס שלהן.

| | jobs | planned | of them conditional | blocked | placeholder (FB43) | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AP2-BATCH | 905 | 651 | 155 | 146 | 40 | 19 | 49 | $49.51 | $61.85 | 227,440 | 284,252 |
| AP3-BATCH | 6845 | 2053 | 0 | 4504 | 288 | 0 | 0 | $176.97 | $221.12 | 703,760 | 879,700 |
| approved (var2 queue) | 66 | 0 | 0 | 1 | 0 | 0 | 65 | $0.00 | $0.00 | 0 | 0 |
| owner approval of the line | 2 | 0 | 0 | 0 | 0 | 0 | 2 | $0.00 | $0.00 | 0 | 0 |

## 3. לפי בית

| | jobs | planned | of them conditional | blocked | placeholder (FB43) | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nordic | 1393 | 530 | 23 | 759 | 59 | 7 | 38 | $44.55 | $55.67 | 182,840 | 228,544 |
| modern-country | 1678 | 511 | 25 | 1068 | 59 | 12 | 28 | $42.45 | $53.04 | 173,560 | 216,944 |
| boho | 1822 | 647 | 41 | 1094 | 76 | 0 | 5 | $53.51 | $66.86 | 222,260 | 277,812 |
| mediterranean | 1680 | 605 | 36 | 988 | 83 | 0 | 4 | $51.11 | $63.85 | 209,300 | 261,612 |
| japandi | 1211 | 411 | 30 | 741 | 51 | 0 | 8 | $34.85 | $43.55 | 143,240 | 179,040 |
| warm-modern | 27 | 0 | 0 | 0 | 0 | 0 | 27 | $0.00 | $0.00 | 0 | 0 |
| all | 7 | 0 | 0 | 1 | 0 | 0 | 6 | $0.00 | $0.00 | 0 | 0 |

## 4. לפי חדר

| | jobs | planned | of them conditional | blocked | placeholder (FB43) | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nordic/master | 340 | 148 | 0 | 148 | 14 | 5 | 25 | $12.34 | $15.42 | 50,400 | 63,000 |
| nordic/boy | 176 | 80 | 3 | 82 | 11 | 1 | 2 | $7.13 | $8.91 | 29,200 | 36,500 |
| nordic/girl | 153 | 57 | 3 | 82 | 11 | 1 | 2 | $5.58 | $6.97 | 21,840 | 27,300 |
| nordic/work | 127 | 52 | 3 | 68 | 7 | 0 | 0 | $4.25 | $5.30 | 17,300 | 21,624 |
| nordic/bath | 228 | 45 | 5 | 183 | 0 | 0 | 0 | $3.59 | $4.49 | 15,960 | 19,948 |
| nordic/hall | 360 | 148 | 9 | 196 | 16 | 0 | 0 | $11.67 | $14.58 | 48,140 | 60,172 |
| modern-country/master | 375 | 163 | 0 | 172 | 14 | 10 | 16 | $13.92 | $17.40 | 56,160 | 70,200 |
| modern-country/boy | 254 | 75 | 4 | 165 | 11 | 1 | 2 | $6.52 | $8.14 | 26,640 | 33,300 |
| modern-country/girl | 236 | 58 | 4 | 164 | 11 | 1 | 2 | $5.41 | $6.75 | 21,280 | 26,600 |
| modern-country/work | 173 | 51 | 4 | 115 | 7 | 0 | 0 | $3.94 | $4.92 | 16,260 | 20,324 |
| modern-country/bath | 257 | 44 | 5 | 213 | 0 | 0 | 0 | $3.59 | $4.49 | 15,800 | 19,748 |
| modern-country/hall | 375 | 120 | 8 | 239 | 16 | 0 | 0 | $9.08 | $11.34 | 37,420 | 46,772 |
| boho/master | 334 | 178 | 8 | 144 | 12 | 0 | 0 | $14.82 | $18.52 | 61,320 | 76,648 |
| boho/boy | 242 | 77 | 4 | 155 | 10 | 0 | 0 | $6.66 | $8.32 | 27,620 | 34,524 |
| boho/girl | 223 | 58 | 4 | 155 | 10 | 0 | 0 | $5.34 | $6.68 | 21,460 | 26,824 |
| boho/kitchen | 316 | 124 | 8 | 162 | 30 | 0 | 0 | $9.67 | $12.08 | 40,600 | 50,748 |
| boho/work | 156 | 56 | 4 | 93 | 7 | 0 | 0 | $4.66 | $5.82 | 18,900 | 23,624 |
| boho/bath | 254 | 44 | 5 | 210 | 0 | 0 | 0 | $3.77 | $4.71 | 16,200 | 20,248 |
| boho/hall | 292 | 110 | 8 | 175 | 7 | 0 | 0 | $8.59 | $10.74 | 36,160 | 45,196 |
| mediterranean/master | 334 | 155 | 8 | 165 | 14 | 0 | 0 | $13.52 | $16.89 | 54,520 | 68,148 |
| mediterranean/boy | 210 | 74 | 3 | 125 | 11 | 0 | 0 | $6.49 | $8.11 | 26,580 | 33,224 |
| mediterranean/girl | 197 | 60 | 3 | 126 | 11 | 0 | 0 | $5.41 | $6.76 | 21,620 | 27,024 |
| mediterranean/kitchen | 308 | 106 | 7 | 170 | 32 | 0 | 0 | $8.38 | $10.47 | 34,680 | 43,348 |
| mediterranean/work | 148 | 55 | 4 | 86 | 7 | 0 | 0 | $4.55 | $5.69 | 18,500 | 23,124 |
| mediterranean/bath | 245 | 61 | 6 | 184 | 0 | 0 | 0 | $5.41 | $6.76 | 22,760 | 28,448 |
| mediterranean/hall | 234 | 94 | 5 | 132 | 8 | 0 | 0 | $7.34 | $9.17 | 30,640 | 38,296 |
| japandi/master | 302 | 144 | 8 | 144 | 14 | 0 | 0 | $12.21 | $15.26 | 49,720 | 62,148 |
| japandi/boy | 153 | 45 | 3 | 97 | 11 | 0 | 0 | $4.08 | $5.09 | 16,420 | 20,524 |
| japandi/girl | 165 | 45 | 3 | 109 | 11 | 0 | 0 | $4.08 | $5.09 | 16,420 | 20,524 |
| japandi/work | 142 | 49 | 4 | 86 | 7 | 0 | 0 | $3.90 | $4.88 | 16,020 | 20,024 |
| japandi/bath | 256 | 36 | 6 | 220 | 0 | 0 | 0 | $3.05 | $3.82 | 13,240 | 16,548 |
| japandi/hall | 185 | 92 | 6 | 85 | 8 | 0 | 0 | $7.53 | $9.41 | 31,420 | 39,272 |
| nordic/dining | 4 | 0 | 0 | 0 | 0 | 0 | 4 | $0.00 | $0.00 | 0 | 0 |
| warm-modern/living-room | 4 | 0 | 0 | 0 | 0 | 0 | 4 | $0.00 | $0.00 | 0 | 0 |
| warm-modern/master | 9 | 0 | 0 | 0 | 0 | 0 | 9 | $0.00 | $0.00 | 0 | 0 |
| warm-modern/work | 2 | 0 | 0 | 0 | 0 | 0 | 2 | $0.00 | $0.00 | 0 | 0 |
| warm-modern/boy | 1 | 0 | 0 | 0 | 0 | 0 | 1 | $0.00 | $0.00 | 0 | 0 |
| warm-modern/girl | 2 | 0 | 0 | 0 | 0 | 0 | 2 | $0.00 | $0.00 | 0 | 0 |
| warm-modern/dining | 4 | 0 | 0 | 0 | 0 | 0 | 4 | $0.00 | $0.00 | 0 | 0 |
| all/various | 6 | 0 | 0 | 1 | 0 | 0 | 5 | $0.00 | $0.00 | 0 | 0 |
| nordic/various | 3 | 0 | 0 | 0 | 0 | 0 | 3 | $0.00 | $0.00 | 0 | 0 |
| modern-country/various | 3 | 0 | 0 | 0 | 0 | 0 | 3 | $0.00 | $0.00 | 0 | 0 |
| japandi/various | 3 | 0 | 0 | 0 | 0 | 0 | 3 | $0.00 | $0.00 | 0 | 0 |
| warm-modern/various | 3 | 0 | 0 | 0 | 0 | 0 | 3 | $0.00 | $0.00 | 0 | 0 |
| boho/various | 2 | 0 | 0 | 0 | 0 | 0 | 2 | $0.00 | $0.00 | 0 | 0 |
| nordic/living-room | 2 | 0 | 0 | 0 | 0 | 0 | 2 | $0.00 | $0.00 | 0 | 0 |
| modern-country/living-room | 4 | 0 | 0 | 0 | 0 | 0 | 4 | $0.00 | $0.00 | 0 | 0 |
| modern-country/dining | 1 | 0 | 0 | 0 | 0 | 0 | 1 | $0.00 | $0.00 | 0 | 0 |
| japandi/living-room | 2 | 0 | 0 | 0 | 0 | 0 | 2 | $0.00 | $0.00 | 0 | 0 |
| japandi/dining | 3 | 0 | 0 | 0 | 0 | 0 | 3 | $0.00 | $0.00 | 0 | 0 |
| warm-modern/bath | 1 | 0 | 0 | 0 | 0 | 0 | 1 | $0.00 | $0.00 | 0 | 0 |
| warm-modern/kids | 1 | 0 | 0 | 0 | 0 | 0 | 1 | $0.00 | $0.00 | 0 | 0 |
| boho/living-room | 3 | 0 | 0 | 0 | 0 | 0 | 3 | $0.00 | $0.00 | 0 | 0 |
| mediterranean/living-room | 2 | 0 | 0 | 0 | 0 | 0 | 2 | $0.00 | $0.00 | 0 | 0 |
| mediterranean/various | 2 | 0 | 0 | 0 | 0 | 0 | 2 | $0.00 | $0.00 | 0 | 0 |
| all/living-room | 1 | 0 | 0 | 0 | 0 | 0 | 1 | $0.00 | $0.00 | 0 | 0 |

## 5. חסום במוצר: העמדות

משימה חסומה כשאין כרטיס מוצר לברירת המחדל או לאפשרות. אפשרויות 4–8 (ילדים 9–12) חסומות ברובן כי אין עוד מועמדים בבחירה ובמאגר הכרטיסים (כלל FB82: מועמד, ציון סגנון 7 ומעלה, שורת מחיר).

| חדר | משימות חסומות | עמדות |
| --- | --- | --- |
| nordic/master | 148 | bedside-carafe, bedside-sconces, bench-basket, bench-throw, candle-holders, floor-lamp, magazine-holder, nightstand-tray, nightstand-vase, pillowcases, planter, sill-vase, throw, trinket-dish |
| nordic/boy | 82 | bedding, bedspread, bookshelf, desk-organizer, framed-prints, pendant, pillowcase, roman-blind, toy-basket, toys, wall-sconce |
| nordic/girl | 82 | bedding, bedspread, bookshelf, desk-organizer, framed-prints, pendant, pillowcase, roman-blind, toy-basket, toys, wall-sconce |
| nordic/work | 68 | bookends, chair-throw, desk-lamp, desk-organizer, desk-tray, magazine-holder, planter, shelf-boxes, shelf-vase, wall-sconce, waste-basket |
| nordic/bath | 183 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-vase |
| nordic/hall | 196 | bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, door-mat, exterior-wall-light, gallery-art, gallery-stool, key-tray, picture-lights, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| modern-country/master | 172 | basket, bedside-carafe, bedside-sconces, bench-basket, bench-throw, candle-holders, floor-lamp, framed-art-2, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, shelf-vase-left, shelf-vase-right, sill-vase, trinket-dish |
| modern-country/boy | 165 | bedspread, bookends, bookshelf, cushions, desk-organizer, floor-cushion, framed-prints, night-light, peg-rail, pendant, pillowcase, roman-blind, skateboard, soft-toy, toy-basket, toy-cars, under-desk-bin, wall-sconce |
| modern-country/girl | 164 | bedspread, bookends, bookshelf, cushions, desk-organizer, doll, doll-pram, floor-cushion, framed-prints, night-light, peg-rail, pendant, pillowcase, roman-blind, soft-toy, toy-basket, under-desk-bin, wall-sconce |
| modern-country/work | 115 | basket, bookends, chair-throw, desk-candle, desk-dish, desk-lamp, desk-organizer, desk-tray, desk-vase, framed-art-2, magazine-holder, pendant, picture-light, planter, shelf-boxes, shelf-object, shelf-vase, wall-sconce, waste-basket |
| modern-country/bath | 213 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-tray, vanity-vase, wall-sconce, window-sill-vase |
| modern-country/hall | 239 | basket, bench-cushion, ceiling-light, ceiling-lights, console-vessel, door-mat, exterior-wall-light, gallery-art, gallery-stool, key-tray, picture-lights, planter, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| boho/master | 144 | bedside-carafe, bedside-sconces, bench-basket, bench-throw, candle-holders, floor-lamp, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, pouf, sill-vase, trinket-dish |
| boho/boy | 155 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, floor-cushion, framed-prints, night-light, pendant, pillowcase, roman-blind, skateboard, soft-toy, toy-basket, toy-cars, under-desk-bin, wall-sconce |
| boho/girl | 155 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, doll, doll-pram, floor-cushion, framed-prints, night-light, pendant, pillowcase, roman-blind, soft-toy, toy-basket, under-desk-bin, wall-sconce |
| boho/kitchen | 162 | bowl, candle-holders, canisters, centerpiece-vase, condiment-set, cutting-boards, dining-pendant, floor-vase, herb-pots, kitchen-sconce, mug-set, open-shelf-ceramics, paper-towel-holder, serving-boards, sink-set, step-stool, table-runner, tableware-set, tea-towel, utensil-crock |
| boho/work | 93 | bookends, chair-throw, desk-candle, desk-dish, desk-lamp, desk-organizer, desk-tray, desk-vase, magazine-holder, pendant, planter, shelf-boxes, shelf-object, shelf-vase, wall-sconce, waste-basket |
| boho/bath | 210 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-tray, vanity-vase, wall-sconce, window-sill-vase |
| boho/hall | 175 | bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, door-mat, exterior-wall-light, gallery-art, gallery-stool, hanging-planter, key-tray, picture-lights, planter, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| mediterranean/master | 165 | bedside-carafe, bedside-sconces, candle-holders, floor-lamp, framed-art-2, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, shelf-vase-left, shelf-vase-right, sill-vase, throw, trinket-dish |
| mediterranean/boy | 125 | bedding, bedspread, bench-cushion, bookends, bookshelf, cushions, desk-organizer, framed-prints, pendant, pillowcase, roman-blind, skateboard, soft-toy, toy-basket, toy-cars, wall-sconce |
| mediterranean/girl | 126 | bedding, bedspread, bench-cushion, bookends, bookshelf, cushions, desk-organizer, doll, doll-pram, framed-prints, pendant, pillowcase, roman-blind, soft-toy, toy-basket, wall-sconce |
| mediterranean/kitchen | 170 | bench-pad, bowl, candle-holders, canisters, centerpiece-vase, condiment-set, cutting-boards, dining-pendant, floor-vase, herb-pots, kitchen-sconce, mug-set, open-shelf-ceramics, paper-towel-holder, sink-set, step-stool, table-runner, tableware-set, tea-towel, utensil-crock |
| mediterranean/work | 86 | bookends, candle-holder, chair-throw, desk-lamp, desk-organizer, desk-tray, desk-vase, framed-art-2, magazine-holder, pendant, planter, shelf-boxes, shelf-vase, wall-sconce, waste-basket |
| mediterranean/bath | 184 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, olive-wood-soap-dish, reed-diffuser, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-vase, wall-sconce |
| mediterranean/hall | 132 | bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, gallery-art, gallery-stool, key-tray, planter, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| japandi/master | 144 | basket, bedding, bedside-carafe, bedside-sconces, candle-holders, cushions, floor-cushion, floor-lamp, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, sill-vase, throw, trinket-dish |
| japandi/boy | 97 | bedding, bedspread, bookends, bookshelf, cushions, desk-lamp, floor-cushion, framed-prints, pen-cup, pendant, pillowcase, toy-basket |
| japandi/girl | 109 | bedding, bedspread, bookends, bookshelf, cushions, desk-lamp, doll-pram, floor-cushion, framed-prints, pen-cup, pendant, pillowcase, toy-basket |
| japandi/work | 86 | basket, bookends, chair-throw, desk-dish, desk-lamp, desk-organizer, desk-tray, magazine-holder, pendant, planter, shelf-boxes, shelf-object, shelf-vase, waste-basket |
| japandi/bath | 220 | bath-bucket, bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-tray, vanity-vase, wall-sconce |
| japandi/hall | 85 | basket, bench-cushion, ceiling-light, ceiling-lights, console-vessel, gallery-art, gallery-stool, key-tray, picture-lights, storage-boxes, table-lamp, umbrella-stand, wall-hooks |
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

