# משימות התמונה של FB101 (2026-12-16)

> נוצר בקוד: `python3 scripts/render/registry.py`. הנתונים המלאים לכל משימה (תלויות, מודל, פרומפט, קלטים, מסכה, פלט, שערים, עלות, נקודת אישור, סטטוס): `status/render-jobs.json`. ההרצה: `scripts/render/gemini_run.py`, ההוראות: `docs/render-runbook-2026-12-16.md`. **לא נקראה שום API של תמונות.**

## 0. בקצרה

- **7,557 משימות** במספור קבוע `R-<style>-<room>-<frame>-<stage>-<slot>-<option>`; 7,153 מהן קריאות תמונה, והשאר קוד (clay, פיצול, הדפסים).
- **מוכנות להרצה (planned):** 2,187; **חסומות במוצר חסר:** 5,194; **ממלאי מקום של שטיח (FB43):** 39 (ברירת המחדל מצוירת בגיבור מטקסט; אפשרויות ריקות מחכות לשטיח של שותף); כבר נעשו: 19; בתור של var2 (שורות Q): 118.
- **עלות משוערת של כל ה-planned:** Google ‏$174.25 (×1.25 לטייקים: $217.71) מול var2 ‏729,920 קרדיט (×1.25: 912,352).
- **עריכות הקבוצה מותנות:** 155 רשומות, אבל לפי גיליונות שלב 1 צפויות כ-104 (2 לפריים, 52 פריימים). הצפי: $10.81 במקום $16.12 ב-Google, 41,600 במקום 62,000 ב-var2.

## 1. לפי שלב

| | jobs | planned | of them conditional | blocked | placeholder (FB43) | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| clay | 56 | 48 | 0 | 0 | 0 | 8 | 0 | $0.00 | $0.00 | 0 | 0 |
| still | 517 | 496 | 0 | 0 | 0 | 0 | 21 | $33.48 | $41.81 | 158,720 | 198,400 |
| plate | 56 | 48 | 0 | 0 | 0 | 4 | 4 | $4.92 | $6.15 | 31,200 | 38,976 |
| hero | 56 | 48 | 0 | 0 | 0 | 3 | 5 | $5.13 | $6.40 | 31,200 | 38,976 |
| edit | 360 | 155 | 155 | 149 | 39 | 4 | 13 | $16.12 | $20.14 | 62,000 | 77,500 |
| sample | 92 | 88 | 0 | 0 | 0 | 0 | 4 | $9.03 | $11.28 | 35,200 | 44,000 |
| split | 56 | 52 | 0 | 0 | 0 | 0 | 4 | $0.00 | $0.00 | 0 | 0 |
| wheel | 6296 | 1252 | 0 | 5044 | 0 | 0 | 0 | $105.58 | $131.92 | 411,600 | 514,500 |
| q | 68 | 0 | 0 | 1 | 0 | 0 | 67 | $0.00 | $0.00 | 0 | 0 |

## 2. לפי נקודת אישור (FB101: מנות)

- **AP2-BATCH:** אישור 2 לכל הבריפים והמוצרים יחד. פותח את clay, הסטילס של ברירות המחדל ועמדת הדוגמה, הפלייטים, הגיבורים, עריכות הקבוצה, הדוגמה והפיצול.
- **AP3-BATCH:** אישור 3 לכל מעטפות החדרים ועמדת הדוגמה יחד. פותח את אפשרויות הגלגל 2–8 (ילדים 12) והסטילס שלהן.

| | jobs | planned | of them conditional | blocked | placeholder (FB43) | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AP2-BATCH | 929 | 671 | 155 | 149 | 39 | 19 | 51 | $50.86 | $63.53 | 233,840 | 292,252 |
| AP3-BATCH | 6560 | 1516 | 0 | 5044 | 0 | 0 | 0 | $123.40 | $154.17 | 496,080 | 620,100 |
| approved (var2 queue) | 66 | 0 | 0 | 1 | 0 | 0 | 65 | $0.00 | $0.00 | 0 | 0 |
| owner approval of the line | 2 | 0 | 0 | 0 | 0 | 0 | 2 | $0.00 | $0.00 | 0 | 0 |

## 3. לפי בית

| | jobs | planned | of them conditional | blocked | placeholder (FB43) | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nordic | 1350 | 410 | 23 | 886 | 7 | 7 | 40 | $31.82 | $39.75 | 133,880 | 167,344 |
| modern-country | 1637 | 428 | 25 | 1162 | 7 | 12 | 28 | $33.89 | $42.34 | 141,080 | 176,344 |
| mediterranean | 1608 | 486 | 36 | 1108 | 10 | 0 | 4 | $38.79 | $48.46 | 161,620 | 202,012 |
| japandi | 1164 | 309 | 29 | 841 | 6 | 0 | 8 | $25.45 | $31.79 | 106,680 | 133,340 |
| boho | 1764 | 554 | 42 | 1196 | 9 | 0 | 5 | $44.31 | $55.36 | 186,660 | 233,312 |
| warm-modern | 27 | 0 | 0 | 0 | 0 | 0 | 27 | $0.00 | $0.00 | 0 | 0 |
| all | 7 | 0 | 0 | 1 | 0 | 0 | 6 | $0.00 | $0.00 | 0 | 0 |

## 4. לפי חדר

| | jobs | planned | of them conditional | blocked | placeholder (FB43) | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nordic/master | 331 | 142 | 0 | 155 | 2 | 5 | 27 | $11.55 | $14.43 | 47,600 | 59,500 |
| modern-country/master | 364 | 139 | 0 | 197 | 2 | 10 | 16 | $11.36 | $14.19 | 46,320 | 57,900 |
| mediterranean/kitchen | 284 | 104 | 7 | 176 | 4 | 0 | 0 | $8.04 | $10.04 | 33,560 | 41,948 |
| japandi/master | 286 | 110 | 8 | 174 | 2 | 0 | 0 | $9.20 | $11.50 | 37,880 | 47,348 |
| nordic/boy | 170 | 55 | 3 | 111 | 1 | 1 | 2 | $4.39 | $5.48 | 18,800 | 23,500 |
| nordic/girl | 142 | 27 | 3 | 111 | 1 | 1 | 2 | $2.50 | $3.12 | 9,840 | 12,300 |
| nordic/work | 125 | 36 | 3 | 88 | 1 | 0 | 0 | $2.50 | $3.12 | 10,660 | 13,324 |
| nordic/bath | 228 | 45 | 5 | 183 | 0 | 0 | 0 | $3.59 | $4.49 | 15,960 | 19,948 |
| nordic/hall | 345 | 105 | 9 | 238 | 2 | 0 | 0 | $7.29 | $9.11 | 31,020 | 38,772 |
| modern-country/boy | 252 | 68 | 4 | 180 | 1 | 1 | 2 | $5.48 | $6.85 | 23,120 | 28,900 |
| modern-country/girl | 227 | 46 | 4 | 177 | 1 | 1 | 2 | $4.10 | $5.13 | 16,320 | 20,400 |
| modern-country/work | 168 | 38 | 4 | 129 | 1 | 0 | 0 | $2.74 | $3.42 | 11,700 | 14,624 |
| modern-country/bath | 257 | 44 | 5 | 213 | 0 | 0 | 0 | $3.59 | $4.49 | 15,800 | 19,748 |
| modern-country/hall | 361 | 93 | 8 | 266 | 2 | 0 | 0 | $6.62 | $8.27 | 27,820 | 34,772 |
| boho/master | 335 | 171 | 9 | 163 | 1 | 0 | 0 | $14.07 | $17.58 | 58,440 | 73,048 |
| boho/boy | 233 | 60 | 4 | 172 | 1 | 0 | 0 | $4.85 | $6.05 | 20,660 | 25,824 |
| boho/girl | 212 | 39 | 4 | 172 | 1 | 0 | 0 | $3.39 | $4.24 | 13,860 | 17,324 |
| boho/kitchen | 289 | 114 | 8 | 171 | 4 | 0 | 0 | $8.81 | $11.01 | 37,320 | 46,648 |
| boho/work | 152 | 41 | 4 | 110 | 1 | 0 | 0 | $3.15 | $3.94 | 13,140 | 16,424 |
| boho/bath | 254 | 43 | 5 | 211 | 0 | 0 | 0 | $3.67 | $4.58 | 15,800 | 19,748 |
| boho/hall | 284 | 86 | 8 | 197 | 1 | 0 | 0 | $6.37 | $7.96 | 27,440 | 34,296 |
| mediterranean/master | 323 | 132 | 8 | 189 | 2 | 0 | 0 | $11.05 | $13.81 | 45,080 | 56,348 |
| mediterranean/boy | 199 | 54 | 3 | 144 | 1 | 0 | 0 | $4.55 | $5.68 | 18,980 | 23,724 |
| mediterranean/girl | 186 | 39 | 3 | 146 | 1 | 0 | 0 | $3.26 | $4.07 | 13,220 | 16,524 |
| mediterranean/work | 141 | 35 | 4 | 105 | 1 | 0 | 0 | $2.50 | $3.13 | 10,500 | 13,124 |
| mediterranean/bath | 246 | 59 | 6 | 187 | 0 | 0 | 0 | $5.17 | $6.46 | 21,880 | 27,348 |
| mediterranean/hall | 225 | 63 | 5 | 161 | 1 | 0 | 0 | $4.23 | $5.28 | 18,400 | 22,996 |
| japandi/boy | 144 | 36 | 3 | 107 | 1 | 0 | 0 | $3.08 | $3.85 | 12,660 | 15,824 |
| japandi/girl | 154 | 34 | 3 | 119 | 1 | 0 | 0 | $2.95 | $3.68 | 12,020 | 15,024 |
| japandi/work | 137 | 30 | 3 | 106 | 1 | 0 | 0 | $2.33 | $2.91 | 9,940 | 12,424 |
| japandi/bath | 257 | 36 | 6 | 221 | 0 | 0 | 0 | $3.02 | $3.77 | 13,160 | 16,448 |
| japandi/hall | 178 | 63 | 6 | 114 | 1 | 0 | 0 | $4.86 | $6.08 | 21,020 | 26,272 |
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
| nordic/master | 155 | basket, bedding, bedside-carafe, bedside-sconces, bench-basket, bench-throw, candle-holders, floor-lamp, magazine-holder, nightstand-tray, nightstand-vase, pillowcases, planter, sill-vase, throw, trinket-dish |
| nordic/boy | 111 | bedding, bedspread, bookshelf, cushions, desk-organizer, framed-prints, pendant, pillowcase, roman-blind, toy-basket, toys, wall-sconce |
| nordic/girl | 111 | bedding, bedspread, bookshelf, cushions, desk-organizer, framed-prints, pendant, pillowcase, roman-blind, toy-basket, toys, wall-sconce |
| nordic/work | 88 | basket, bookends, chair-throw, desk-lamp, desk-organizer, desk-tray, magazine-holder, pendant, planter, shelf-boxes, shelf-vase, wall-sconce, waste-basket |
| nordic/bath | 183 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-vase |
| nordic/hall | 238 | basket, bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, door-mat, exterior-wall-light, gallery-art, gallery-stool, key-tray, picture-lights, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| modern-country/master | 197 | basket, bedding, bedside-carafe, bedside-sconces, bench-basket, bench-throw, candle-holders, curtains, floor-lamp, framed-art-2, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, shelf-vase-left, shelf-vase-right, sill-vase, trinket-dish |
| modern-country/boy | 180 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, floor-cushion, framed-prints, night-light, peg-rail, pendant, pillowcase, roman-blind, skateboard, soft-toy, toy-basket, toy-cars, under-desk-bin, wall-sconce |
| modern-country/girl | 177 | bedspread, bookends, bookshelf, cushions, desk-organizer, doll, doll-pram, floor-cushion, framed-prints, night-light, peg-rail, pendant, pillowcase, roman-blind, soft-toy, toy-basket, under-desk-bin, wall-sconce |
| modern-country/work | 129 | basket, bookends, chair-throw, curtains, desk-candle, desk-dish, desk-lamp, desk-organizer, desk-tray, desk-vase, framed-art, framed-art-2, magazine-holder, pendant, picture-light, planter, shelf-boxes, shelf-object, shelf-vase, wall-sconce, waste-basket |
| modern-country/bath | 213 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-tray, vanity-vase, wall-sconce, window-sill-vase |
| modern-country/hall | 266 | basket, bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, door-mat, exterior-wall-light, framed-art, gallery-art, gallery-stool, key-tray, picture-lights, planter, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| boho/master | 163 | basket, bedding, bedside-carafe, bedside-sconces, bench-basket, bench-throw, candle-holders, cushions, floor-lamp, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, pouf, sill-vase, trinket-dish |
| boho/boy | 172 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, floor-cushion, framed-prints, night-light, pendant, pillowcase, roman-blind, skateboard, soft-toy, toy-basket, toy-cars, under-desk-bin, wall-sconce |
| boho/girl | 172 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, doll, doll-pram, floor-cushion, framed-prints, night-light, pendant, pillowcase, roman-blind, soft-toy, toy-basket, under-desk-bin, wall-sconce |
| boho/kitchen | 171 | bowl, candle-holders, canisters, centerpiece-vase, condiment-set, cutting-boards, dining-pendant, floor-vase, framed-art, herb-pots, kitchen-sconce, mug-set, open-shelf-ceramics, paper-towel-holder, serving-boards, sink-set, step-stool, table-runner, tableware-set, tea-towel, utensil-crock |
| boho/work | 110 | basket, bookends, chair-throw, desk-candle, desk-dish, desk-lamp, desk-organizer, desk-tray, desk-vase, framed-art, magazine-holder, pendant, planter, shelf-boxes, shelf-object, shelf-vase, wall-sconce, waste-basket |
| boho/bath | 211 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-tray, vanity-vase, wall-sconce, window-sill-vase |
| boho/hall | 197 | basket, bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, door-mat, exterior-wall-light, framed-art, gallery-art, gallery-stool, hanging-planter, key-tray, picture-lights, planter, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| mediterranean/master | 189 | basket, bedding, bedside-carafe, bedside-sconces, candle-holders, curtains, cushions, floor-lamp, framed-art-2, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, shelf-vase-left, shelf-vase-right, sill-vase, throw, trinket-dish |
| mediterranean/boy | 144 | bedding, bedspread, bench-cushion, bookends, bookshelf, cushions, desk-organizer, framed-prints, pendant, pillowcase, roman-blind, skateboard, soft-toy, toy-basket, toy-cars, wall-sconce |
| mediterranean/girl | 146 | bedding, bedspread, bench-cushion, bookends, bookshelf, cushions, desk-organizer, doll, doll-pram, framed-prints, pendant, pillowcase, roman-blind, soft-toy, toy-basket, wall-sconce |
| mediterranean/kitchen | 176 | bench-pad, bowl, candle-holders, canisters, centerpiece-vase, condiment-set, curtains, cutting-boards, dining-pendant, floor-vase, herb-pots, kitchen-sconce, mug-set, open-shelf-ceramics, paper-towel-holder, sink-set, step-stool, table-runner, tableware-set, tea-towel, utensil-crock |
| mediterranean/work | 105 | basket, bookends, candle-holder, chair-throw, curtains, desk-lamp, desk-organizer, desk-tray, desk-vase, framed-art-2, magazine-holder, pendant, planter, shelf-boxes, shelf-vase, wall-sconce, waste-basket |
| mediterranean/bath | 187 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, olive-wood-soap-dish, reed-diffuser, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-vase, wall-sconce |
| mediterranean/hall | 161 | basket, bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, gallery-art, gallery-stool, key-tray, planter, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| japandi/master | 174 | basket, bedding, bedside-carafe, bedside-sconces, candle-holders, curtains, cushions, floor-cushion, floor-lamp, framed-art, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, sill-vase, throw, trinket-dish |
| japandi/boy | 107 | bedding, bedspread, bookends, bookshelf, cushions, desk-lamp, floor-cushion, framed-prints, pen-cup, pendant, pillowcase, toy-basket |
| japandi/girl | 119 | bedding, bedspread, bookends, bookshelf, cushions, desk-lamp, doll-pram, floor-cushion, framed-prints, pen-cup, pendant, pillowcase, toy-basket |
| japandi/work | 106 | basket, bookends, chair-throw, curtains, desk-dish, desk-lamp, desk-organizer, desk-tray, framed-art, magazine-holder, pendant, planter, shelf-boxes, shelf-object, shelf-vase, wall-sconce, waste-basket |
| japandi/bath | 221 | bath-bucket, bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-tray, vanity-vase, wall-sconce |
| japandi/hall | 114 | basket, bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, framed-art, gallery-art, gallery-stool, key-tray, picture-lights, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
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

