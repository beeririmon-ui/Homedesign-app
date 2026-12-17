# משימות התמונה של FB101 (2026-12-16)

> נוצר בקוד: `python3 scripts/render/registry.py`. הנתונים המלאים לכל משימה (תלויות, מודל, פרומפט, קלטים, מסכה, פלט, שערים, עלות, נקודת אישור, סטטוס): `status/render-jobs.json`. ההרצה: `scripts/render/gemini_run.py`, ההוראות: `docs/render-runbook-2026-12-16.md`. **לא נקראה שום API של תמונות.**

## 0. בקצרה

- **7,500 משימות** במספור קבוע `R-<style>-<room>-<frame>-<stage>-<slot>-<option>`; 7,073 מהן קריאות תמונה, והשאר קוד (clay, פיצול, הדפסים).
- **מוכנות להרצה (planned):** 2,656; **חסומות במוצר חסר:** 4,667; **ממלאי מקום של שטיח (FB43):** 40 (ברירת המחדל מצוירת בגיבור מטקסט; אפשרויות ריקות מחכות לשטיח של שותף); כבר נעשו: 19; בתור של var2 (שורות Q): 118.
- **עלות משוערת של כל ה-planned:** Google ‏$221.76 (×1.25 לטייקים: $277.08) מול var2 ‏912,480 קרדיט (×1.25: 1,140,552).
- **עריכות הקבוצה מותנות:** 155 רשומות, אבל לפי גיליונות שלב 1 צפויות כ-104 (2 לפריים, 52 פריימים). הצפי: $10.82 במקום $16.12 ב-Google, 41,600 במקום 62,000 ב-var2.

## 1. לפי שלב

| | jobs | planned | of them conditional | blocked | placeholder (FB43) | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| clay | 56 | 48 | 0 | 0 | 0 | 8 | 0 | $0.00 | $0.00 | 0 | 0 |
| still | 470 | 449 | 0 | 0 | 0 | 0 | 21 | $30.31 | $37.85 | 143,680 | 179,600 |
| plate | 56 | 48 | 0 | 0 | 0 | 4 | 4 | $4.92 | $6.15 | 31,200 | 38,976 |
| hero | 56 | 48 | 0 | 0 | 0 | 3 | 5 | $5.13 | $6.40 | 31,200 | 38,976 |
| edit | 357 | 155 | 155 | 145 | 40 | 4 | 13 | $16.12 | $20.14 | 62,000 | 77,500 |
| sample | 92 | 88 | 0 | 0 | 0 | 0 | 4 | $9.03 | $11.28 | 35,200 | 44,000 |
| split | 56 | 52 | 0 | 0 | 0 | 0 | 4 | $0.00 | $0.00 | 0 | 0 |
| wheel | 6289 | 1768 | 0 | 4521 | 0 | 0 | 0 | $156.26 | $195.25 | 609,200 | 761,500 |
| q | 68 | 0 | 0 | 1 | 0 | 0 | 67 | $0.00 | $0.00 | 0 | 0 |

## 2. לפי נקודת אישור (FB101: מנות)

- **AP2-BATCH:** אישור 2 לכל הבריפים והמוצרים יחד. פותח את clay, הסטילס של ברירות המחדל ועמדת הדוגמה, הפלייטים, הגיבורים, עריכות הקבוצה, הדוגמה והפיצול.
- **AP3-BATCH:** אישור 3 לכל מעטפות החדרים ועמדת הדוגמה יחד. פותח את אפשרויות הגלגל 2–8 (ילדים 12) והסטילס שלהן.

| | jobs | planned | of them conditional | blocked | placeholder (FB43) | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AP2-BATCH | 907 | 652 | 155 | 145 | 40 | 19 | 51 | $49.58 | $61.93 | 227,760 | 284,652 |
| AP3-BATCH | 6525 | 2004 | 0 | 4521 | 0 | 0 | 0 | $172.19 | $215.14 | 684,720 | 855,900 |
| approved (var2 queue) | 66 | 0 | 0 | 1 | 0 | 0 | 65 | $0.00 | $0.00 | 0 | 0 |
| owner approval of the line | 2 | 0 | 0 | 0 | 0 | 0 | 2 | $0.00 | $0.00 | 0 | 0 |

## 3. לפי בית

| | jobs | planned | of them conditional | blocked | placeholder (FB43) | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nordic | 1337 | 530 | 23 | 753 | 7 | 7 | 40 | $44.52 | $55.62 | 182,760 | 228,444 |
| modern-country | 1620 | 501 | 25 | 1072 | 7 | 12 | 28 | $41.46 | $51.81 | 169,640 | 212,044 |
| boho | 1745 | 624 | 41 | 1106 | 10 | 0 | 5 | $51.40 | $64.21 | 213,620 | 267,012 |
| mediterranean | 1603 | 596 | 36 | 993 | 10 | 0 | 4 | $50.15 | $62.66 | 205,620 | 257,012 |
| japandi | 1161 | 405 | 30 | 742 | 6 | 0 | 8 | $34.24 | $42.78 | 140,840 | 176,040 |
| warm-modern | 27 | 0 | 0 | 0 | 0 | 0 | 27 | $0.00 | $0.00 | 0 | 0 |
| all | 7 | 0 | 0 | 1 | 0 | 0 | 6 | $0.00 | $0.00 | 0 | 0 |

## 4. לפי חדר

| | jobs | planned | of them conditional | blocked | placeholder (FB43) | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nordic/master | 327 | 151 | 0 | 142 | 2 | 5 | 27 | $12.62 | $15.76 | 51,520 | 64,400 |
| nordic/boy | 165 | 79 | 3 | 82 | 1 | 1 | 2 | $7.03 | $8.78 | 28,800 | 36,000 |
| nordic/girl | 142 | 56 | 3 | 82 | 1 | 1 | 2 | $5.47 | $6.84 | 21,440 | 26,800 |
| nordic/work | 120 | 51 | 3 | 68 | 1 | 0 | 0 | $4.14 | $5.18 | 16,900 | 21,124 |
| nordic/bath | 228 | 45 | 5 | 183 | 0 | 0 | 0 | $3.59 | $4.49 | 15,960 | 19,948 |
| nordic/hall | 346 | 148 | 9 | 196 | 2 | 0 | 0 | $11.67 | $14.58 | 48,140 | 60,172 |
| modern-country/master | 360 | 159 | 0 | 173 | 2 | 10 | 16 | $13.55 | $16.93 | 54,640 | 68,300 |
| modern-country/boy | 243 | 74 | 4 | 165 | 1 | 1 | 2 | $6.41 | $8.01 | 26,240 | 32,800 |
| modern-country/girl | 225 | 57 | 4 | 164 | 1 | 1 | 2 | $5.30 | $6.63 | 20,880 | 26,100 |
| modern-country/work | 166 | 50 | 4 | 115 | 1 | 0 | 0 | $3.83 | $4.79 | 15,860 | 19,824 |
| modern-country/bath | 257 | 44 | 5 | 213 | 0 | 0 | 0 | $3.59 | $4.49 | 15,800 | 19,748 |
| modern-country/hall | 361 | 117 | 8 | 242 | 2 | 0 | 0 | $8.77 | $10.96 | 36,220 | 45,272 |
| boho/master | 325 | 174 | 8 | 149 | 2 | 0 | 0 | $14.48 | $18.09 | 59,880 | 74,848 |
| boho/boy | 230 | 74 | 4 | 155 | 1 | 0 | 0 | $6.39 | $7.98 | 26,500 | 33,124 |
| boho/girl | 212 | 56 | 4 | 155 | 1 | 0 | 0 | $5.14 | $6.42 | 20,660 | 25,824 |
| boho/kitchen | 286 | 119 | 8 | 163 | 4 | 0 | 0 | $9.22 | $11.52 | 38,760 | 48,448 |
| boho/work | 149 | 50 | 4 | 98 | 1 | 0 | 0 | $4.08 | $5.09 | 16,580 | 20,724 |
| boho/bath | 254 | 43 | 5 | 211 | 0 | 0 | 0 | $3.67 | $4.58 | 15,800 | 19,748 |
| boho/hall | 284 | 108 | 8 | 175 | 1 | 0 | 0 | $8.42 | $10.52 | 35,440 | 44,296 |
| mediterranean/master | 321 | 154 | 8 | 165 | 2 | 0 | 0 | $13.38 | $16.72 | 54,040 | 67,548 |
| mediterranean/boy | 198 | 71 | 3 | 126 | 1 | 0 | 0 | $6.22 | $7.77 | 25,460 | 31,824 |
| mediterranean/girl | 186 | 57 | 3 | 128 | 1 | 0 | 0 | $5.10 | $6.38 | 20,420 | 25,524 |
| mediterranean/kitchen | 282 | 108 | 7 | 170 | 4 | 0 | 0 | $8.52 | $10.64 | 35,320 | 44,148 |
| mediterranean/work | 141 | 55 | 4 | 85 | 1 | 0 | 0 | $4.55 | $5.69 | 18,500 | 23,124 |
| mediterranean/bath | 244 | 57 | 6 | 187 | 0 | 0 | 0 | $5.03 | $6.29 | 21,240 | 26,548 |
| mediterranean/hall | 227 | 94 | 5 | 132 | 1 | 0 | 0 | $7.34 | $9.17 | 30,640 | 38,296 |
| japandi/master | 286 | 140 | 8 | 144 | 2 | 0 | 0 | $11.87 | $14.83 | 48,280 | 60,348 |
| japandi/boy | 143 | 45 | 3 | 97 | 1 | 0 | 0 | $4.04 | $5.05 | 16,340 | 20,424 |
| japandi/girl | 154 | 44 | 3 | 109 | 1 | 0 | 0 | $3.97 | $4.97 | 16,020 | 20,024 |
| japandi/work | 135 | 48 | 4 | 86 | 1 | 0 | 0 | $3.80 | $4.75 | 15,620 | 19,524 |
| japandi/bath | 257 | 36 | 6 | 221 | 0 | 0 | 0 | $3.02 | $3.77 | 13,160 | 16,448 |
| japandi/hall | 178 | 92 | 6 | 85 | 1 | 0 | 0 | $7.53 | $9.41 | 31,420 | 39,272 |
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
| nordic/master | 142 | bedside-carafe, bedside-sconces, bench-basket, bench-throw, candle-holders, floor-lamp, magazine-holder, nightstand-tray, nightstand-vase, pillowcases, planter, sill-vase, throw, trinket-dish |
| nordic/boy | 82 | bedding, bedspread, bookshelf, desk-organizer, framed-prints, pendant, pillowcase, roman-blind, toy-basket, toys, wall-sconce |
| nordic/girl | 82 | bedding, bedspread, bookshelf, desk-organizer, framed-prints, pendant, pillowcase, roman-blind, toy-basket, toys, wall-sconce |
| nordic/work | 68 | bookends, chair-throw, desk-lamp, desk-organizer, desk-tray, magazine-holder, planter, shelf-boxes, shelf-vase, wall-sconce, waste-basket |
| nordic/bath | 183 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-vase |
| nordic/hall | 196 | bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, door-mat, exterior-wall-light, gallery-art, gallery-stool, key-tray, picture-lights, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| modern-country/master | 173 | basket, bedside-carafe, bedside-sconces, bench-basket, bench-throw, candle-holders, floor-lamp, framed-art-2, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, shelf-vase-left, shelf-vase-right, sill-vase, trinket-dish |
| modern-country/boy | 165 | bedspread, bookends, bookshelf, cushions, desk-organizer, floor-cushion, framed-prints, night-light, peg-rail, pendant, pillowcase, roman-blind, skateboard, soft-toy, toy-basket, toy-cars, under-desk-bin, wall-sconce |
| modern-country/girl | 164 | bedspread, bookends, bookshelf, cushions, desk-organizer, doll, doll-pram, floor-cushion, framed-prints, night-light, peg-rail, pendant, pillowcase, roman-blind, soft-toy, toy-basket, under-desk-bin, wall-sconce |
| modern-country/work | 115 | basket, bookends, chair-throw, desk-candle, desk-dish, desk-lamp, desk-organizer, desk-tray, desk-vase, framed-art-2, magazine-holder, pendant, picture-light, planter, shelf-boxes, shelf-object, shelf-vase, wall-sconce, waste-basket |
| modern-country/bath | 213 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-tray, vanity-vase, wall-sconce, window-sill-vase |
| modern-country/hall | 242 | basket, bench-cushion, ceiling-light, ceiling-lights, console-vessel, door-mat, exterior-wall-light, gallery-art, gallery-stool, key-tray, picture-lights, planter, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| boho/master | 149 | bedside-carafe, bedside-sconces, bench-basket, bench-throw, candle-holders, floor-lamp, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, pouf, sill-vase, trinket-dish |
| boho/boy | 155 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, floor-cushion, framed-prints, night-light, pendant, pillowcase, roman-blind, skateboard, soft-toy, toy-basket, toy-cars, under-desk-bin, wall-sconce |
| boho/girl | 155 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, doll, doll-pram, floor-cushion, framed-prints, night-light, pendant, pillowcase, roman-blind, soft-toy, toy-basket, under-desk-bin, wall-sconce |
| boho/kitchen | 163 | bowl, candle-holders, canisters, centerpiece-vase, condiment-set, cutting-boards, dining-pendant, floor-vase, herb-pots, kitchen-sconce, mug-set, open-shelf-ceramics, paper-towel-holder, serving-boards, sink-set, step-stool, table-runner, tableware-set, tea-towel, utensil-crock |
| boho/work | 98 | bookends, chair-throw, desk-candle, desk-dish, desk-lamp, desk-organizer, desk-tray, desk-vase, magazine-holder, pendant, planter, shelf-boxes, shelf-object, shelf-vase, wall-sconce, waste-basket |
| boho/bath | 211 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-tray, vanity-vase, wall-sconce, window-sill-vase |
| boho/hall | 175 | bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, door-mat, exterior-wall-light, gallery-art, gallery-stool, hanging-planter, key-tray, picture-lights, planter, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| mediterranean/master | 165 | bedside-carafe, bedside-sconces, candle-holders, floor-lamp, framed-art-2, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, shelf-vase-left, shelf-vase-right, sill-vase, throw, trinket-dish |
| mediterranean/boy | 126 | bedding, bedspread, bench-cushion, bookends, bookshelf, cushions, desk-organizer, framed-prints, pendant, pillowcase, roman-blind, skateboard, soft-toy, toy-basket, toy-cars, wall-sconce |
| mediterranean/girl | 128 | bedding, bedspread, bench-cushion, bookends, bookshelf, cushions, desk-organizer, doll, doll-pram, framed-prints, pendant, pillowcase, roman-blind, soft-toy, toy-basket, wall-sconce |
| mediterranean/kitchen | 170 | bench-pad, bowl, candle-holders, canisters, centerpiece-vase, condiment-set, cutting-boards, dining-pendant, floor-vase, herb-pots, kitchen-sconce, mug-set, open-shelf-ceramics, paper-towel-holder, sink-set, step-stool, table-runner, tableware-set, tea-towel, utensil-crock |
| mediterranean/work | 85 | bookends, candle-holder, chair-throw, desk-lamp, desk-organizer, desk-tray, desk-vase, framed-art-2, magazine-holder, pendant, planter, shelf-boxes, shelf-vase, wall-sconce, waste-basket |
| mediterranean/bath | 187 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, olive-wood-soap-dish, reed-diffuser, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-vase, wall-sconce |
| mediterranean/hall | 132 | bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, gallery-art, gallery-stool, key-tray, planter, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| japandi/master | 144 | basket, bedding, bedside-carafe, bedside-sconces, candle-holders, cushions, floor-cushion, floor-lamp, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, sill-vase, throw, trinket-dish |
| japandi/boy | 97 | bedding, bedspread, bookends, bookshelf, cushions, desk-lamp, floor-cushion, framed-prints, pen-cup, pendant, pillowcase, toy-basket |
| japandi/girl | 109 | bedding, bedspread, bookends, bookshelf, cushions, desk-lamp, doll-pram, floor-cushion, framed-prints, pen-cup, pendant, pillowcase, toy-basket |
| japandi/work | 86 | basket, bookends, chair-throw, desk-dish, desk-lamp, desk-organizer, desk-tray, magazine-holder, pendant, planter, shelf-boxes, shelf-object, shelf-vase, waste-basket |
| japandi/bath | 221 | bath-bucket, bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-tray, vanity-vase, wall-sconce |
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

