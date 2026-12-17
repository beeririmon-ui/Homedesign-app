# משימות התמונה של FB101 (2026-12-16)

> נוצר בקוד: `python3 scripts/render/registry.py`. הנתונים המלאים לכל משימה (תלויות, מודל, פרומפט, קלטים, מסכה, פלט, שערים, עלות, נקודת אישור, סטטוס): `status/render-jobs.json`. ההרצה: `scripts/render/gemini_run.py`, ההוראות: `docs/render-runbook-2026-12-16.md`. **לא נקראה שום API של תמונות.**

## 0. בקצרה

- **7,708 משימות** במספור קבוע `R-<style>-<room>-<frame>-<stage>-<slot>-<option>`; 6,992 מהן קריאות תמונה, והשאר קוד (clay, פיצול, הדפסים).
- **מוכנות להרצה (planned):** 2,279; **חסומות במוצר חסר:** 4,966; **ממלאי מקום של שטיח (FB43):** 328 (ברירת המחדל מצוירת בגיבור מטקסט; אפשרויות ריקות מחכות לשטיח של שותף); כבר נעשו: 19; בתור של var2 (שורות Q): 116.
- **עלות משוערת של כל ה-planned:** Google ‏$186.53 (×1.25 לטייקים: $233.05) מול var2 ‏769,360 קרדיט (×1.25: 961,652).
- **עריכות הקבוצה מותנות:** 155 רשומות, אבל לפי גיליונות שלב 1 צפויות כ-104 (2 לפריים, 52 פריימים). הצפי: $10.82 במקום $16.12 ב-Google, 41,600 במקום 62,000 ב-var2.

## 1. לפי שלב

| | jobs | planned | of them conditional | blocked | placeholder (FB43) | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| clay | 56 | 48 | 0 | 0 | 0 | 8 | 0 | $0.00 | $0.00 | 0 | 0 |
| still | 367 | 348 | 0 | 0 | 0 | 0 | 19 | $23.49 | $29.34 | 111,360 | 139,200 |
| plate | 56 | 48 | 0 | 0 | 0 | 4 | 4 | $4.92 | $6.15 | 31,200 | 38,976 |
| hero | 56 | 48 | 0 | 0 | 0 | 3 | 5 | $5.13 | $6.40 | 31,200 | 38,976 |
| edit | 355 | 155 | 155 | 143 | 40 | 4 | 13 | $16.12 | $20.14 | 62,000 | 77,500 |
| sample | 92 | 84 | 0 | 4 | 0 | 0 | 4 | $8.62 | $10.77 | 33,600 | 42,000 |
| split | 56 | 52 | 0 | 0 | 0 | 0 | 4 | $0.00 | $0.00 | 0 | 0 |
| wheel | 6602 | 1496 | 0 | 4818 | 288 | 0 | 0 | $128.25 | $160.25 | 500,000 | 625,000 |
| q | 68 | 0 | 0 | 1 | 0 | 0 | 67 | $0.00 | $0.00 | 0 | 0 |

## 2. לפי נקודת אישור (FB101: מנות)

- **AP2-BATCH:** אישור 2 לכל הבריפים והמוצרים יחד. פותח את clay, הסטילס של ברירות המחדל ועמדת הדוגמה, הפלייטים, הגיבורים, עריכות הקבוצה, הדוגמה והפיצול.
- **AP3-BATCH:** אישור 3 לכל מעטפות החדרים ועמדת הדוגמה יחד. פותח את אפשרויות הגלגל 2–8 (ילדים 12) והסטילס שלהן.

| | jobs | planned | of them conditional | blocked | placeholder (FB43) | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AP2-BATCH | 886 | 631 | 155 | 147 | 40 | 19 | 49 | $48.02 | $59.99 | 220,720 | 275,852 |
| AP3-BATCH | 6754 | 1648 | 0 | 4818 | 288 | 0 | 0 | $138.51 | $173.06 | 548,640 | 685,800 |
| approved (var2 queue) | 57 | 0 | 0 | 1 | 0 | 0 | 56 | $0.00 | $0.00 | 0 | 0 |
| owner approval of the line | 11 | 0 | 0 | 0 | 0 | 0 | 11 | $0.00 | $0.00 | 0 | 0 |

## 3. לפי בית

| | jobs | planned | of them conditional | blocked | placeholder (FB43) | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nordic | 1371 | 453 | 22 | 813 | 59 | 7 | 39 | $37.46 | $46.80 | 153,880 | 192,344 |
| modern-country | 1643 | 384 | 25 | 1161 | 59 | 12 | 27 | $30.62 | $38.25 | 125,480 | 156,844 |
| boho | 1798 | 564 | 38 | 1153 | 76 | 0 | 5 | $45.80 | $57.22 | 190,900 | 238,612 |
| mediterranean | 1662 | 531 | 40 | 1044 | 83 | 0 | 4 | $44.04 | $55.03 | 180,740 | 225,912 |
| japandi | 1200 | 347 | 30 | 794 | 51 | 0 | 8 | $28.60 | $35.74 | 118,360 | 147,940 |
| warm-modern | 27 | 0 | 0 | 0 | 0 | 0 | 27 | $0.00 | $0.00 | 0 | 0 |
| all | 7 | 0 | 0 | 1 | 0 | 0 | 6 | $0.00 | $0.00 | 0 | 0 |

## 4. לפי חדר

| | jobs | planned | of them conditional | blocked | placeholder (FB43) | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nordic/master | 328 | 119 | 0 | 164 | 14 | 5 | 26 | $9.76 | $12.19 | 39,680 | 49,600 |
| nordic/boy | 167 | 59 | 3 | 94 | 11 | 1 | 2 | $5.29 | $6.61 | 21,520 | 26,900 |
| nordic/girl | 153 | 45 | 3 | 94 | 11 | 1 | 2 | $4.34 | $5.43 | 17,040 | 21,300 |
| nordic/work | 128 | 54 | 3 | 67 | 7 | 0 | 0 | $4.42 | $5.52 | 18,020 | 22,524 |
| nordic/bath | 225 | 42 | 5 | 183 | 0 | 0 | 0 | $3.39 | $4.23 | 15,000 | 18,748 |
| nordic/hall | 361 | 134 | 8 | 211 | 16 | 0 | 0 | $10.27 | $12.83 | 42,620 | 53,272 |
| modern-country/master | 359 | 118 | 0 | 202 | 14 | 10 | 15 | $9.83 | $12.29 | 39,360 | 49,200 |
| modern-country/boy | 243 | 46 | 4 | 183 | 11 | 1 | 2 | $3.93 | $4.91 | 15,920 | 19,900 |
| modern-country/girl | 236 | 40 | 4 | 182 | 11 | 1 | 2 | $3.56 | $4.45 | 14,080 | 17,600 |
| modern-country/work | 171 | 44 | 4 | 120 | 7 | 0 | 0 | $3.29 | $4.11 | 13,620 | 17,024 |
| modern-country/bath | 252 | 35 | 5 | 217 | 0 | 0 | 0 | $2.85 | $3.56 | 12,600 | 15,748 |
| modern-country/hall | 374 | 101 | 8 | 257 | 16 | 0 | 0 | $7.16 | $8.95 | 29,900 | 37,372 |
| boho/master | 325 | 158 | 8 | 155 | 12 | 0 | 0 | $13.09 | $16.35 | 54,040 | 67,548 |
| boho/boy | 235 | 57 | 4 | 168 | 10 | 0 | 0 | $4.85 | $6.06 | 20,180 | 25,224 |
| boho/girl | 223 | 45 | 4 | 168 | 10 | 0 | 0 | $4.01 | $5.01 | 16,260 | 20,324 |
| boho/kitchen | 312 | 117 | 7 | 165 | 30 | 0 | 0 | $9.06 | $11.31 | 38,040 | 47,548 |
| boho/work | 154 | 52 | 4 | 95 | 7 | 0 | 0 | $4.32 | $5.39 | 17,460 | 21,824 |
| boho/bath | 254 | 40 | 5 | 214 | 0 | 0 | 0 | $3.36 | $4.20 | 14,600 | 18,248 |
| boho/hall | 290 | 95 | 6 | 188 | 7 | 0 | 0 | $7.12 | $8.90 | 30,320 | 37,896 |
| mediterranean/master | 330 | 138 | 9 | 178 | 14 | 0 | 0 | $11.88 | $14.84 | 47,960 | 59,948 |
| mediterranean/boy | 207 | 61 | 3 | 135 | 11 | 0 | 0 | $5.16 | $6.45 | 21,220 | 26,524 |
| mediterranean/girl | 197 | 49 | 3 | 137 | 11 | 0 | 0 | $4.28 | $5.35 | 17,220 | 21,524 |
| mediterranean/kitchen | 303 | 96 | 7 | 175 | 32 | 0 | 0 | $7.53 | $9.41 | 31,080 | 38,848 |
| mediterranean/work | 148 | 52 | 4 | 89 | 7 | 0 | 0 | $4.28 | $5.35 | 17,380 | 21,724 |
| mediterranean/bath | 240 | 48 | 6 | 192 | 0 | 0 | 0 | $4.25 | $5.31 | 17,960 | 22,448 |
| mediterranean/hall | 233 | 87 | 8 | 138 | 8 | 0 | 0 | $6.65 | $8.31 | 27,920 | 34,896 |
| japandi/master | 294 | 121 | 8 | 159 | 14 | 0 | 0 | $10.13 | $12.66 | 41,160 | 51,448 |
| japandi/boy | 152 | 31 | 3 | 110 | 11 | 0 | 0 | $2.64 | $3.30 | 10,820 | 13,524 |
| japandi/girl | 164 | 31 | 3 | 122 | 11 | 0 | 0 | $2.64 | $3.30 | 10,820 | 13,524 |
| japandi/work | 142 | 50 | 4 | 85 | 7 | 0 | 0 | $4.01 | $5.01 | 16,420 | 20,524 |
| japandi/bath | 255 | 32 | 6 | 223 | 0 | 0 | 0 | $2.68 | $3.35 | 11,720 | 14,648 |
| japandi/hall | 185 | 82 | 6 | 95 | 8 | 0 | 0 | $6.50 | $8.13 | 27,420 | 34,272 |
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
| nordic/master | 164 | bedding, bedside-carafe, bedside-sconces, bench-basket, bench-throw, candle-holders, floor-lamp, magazine-holder, nightstand-tray, nightstand-vase, pillowcases, planter, sill-vase, throw, trinket-dish |
| nordic/boy | 94 | bedding, bedspread, bookshelf, desk-organizer, framed-prints, pendant, pillowcase, roman-blind, toy-basket, toys, wall-sconce |
| nordic/girl | 94 | bedding, bedspread, bookshelf, desk-organizer, framed-prints, pendant, pillowcase, roman-blind, toy-basket, toys, wall-sconce |
| nordic/work | 67 | bookends, chair-throw, desk-lamp, desk-organizer, desk-tray, magazine-holder, planter, shelf-boxes, shelf-vase, wall-sconce, waste-basket |
| nordic/bath | 183 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-vase |
| nordic/hall | 211 | bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, door-mat, exterior-wall-light, gallery-art, gallery-stool, key-tray, picture-lights, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| modern-country/master | 202 | basket, bedding, bedside-carafe, bedside-sconces, bench-basket, bench-throw, candle-holders, curtains, floor-lamp, framed-art-2, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, shelf-vase-left, shelf-vase-right, sill-vase, throw, trinket-dish |
| modern-country/boy | 183 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, floor-cushion, framed-prints, night-light, peg-rail, pendant, pillowcase, roman-blind, skateboard, soft-toy, toy-basket, toy-cars, under-desk-bin, wall-sconce |
| modern-country/girl | 182 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, doll, doll-pram, floor-cushion, framed-prints, night-light, peg-rail, pendant, pillowcase, roman-blind, soft-toy, toy-basket, under-desk-bin, wall-sconce |
| modern-country/work | 120 | basket, bookends, chair-throw, curtains, desk-candle, desk-dish, desk-lamp, desk-organizer, desk-tray, desk-vase, framed-art-2, magazine-holder, pendant, picture-light, planter, shelf-boxes, shelf-object, shelf-vase, wall-sconce, waste-basket |
| modern-country/bath | 217 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-tray, vanity-vase, wall-sconce, window-sill-vase |
| modern-country/hall | 257 | basket, bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, door-mat, exterior-wall-light, gallery-art, gallery-stool, key-tray, picture-lights, planter, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| boho/master | 155 | bedside-carafe, bedside-sconces, bench-basket, bench-throw, candle-holders, floor-lamp, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, sill-vase, throw, trinket-dish |
| boho/boy | 168 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, floor-cushion, framed-prints, night-light, pendant, pillowcase, roman-blind, skateboard, soft-toy, toy-basket, toy-cars, under-desk-bin, wall-sconce |
| boho/girl | 168 | bedding, bedspread, bookends, bookshelf, cushions, desk-organizer, doll, doll-pram, floor-cushion, framed-prints, night-light, pendant, pillowcase, roman-blind, soft-toy, toy-basket, under-desk-bin, wall-sconce |
| boho/kitchen | 165 | bowl, candle-holders, canisters, centerpiece-vase, condiment-set, cutting-boards, dining-pendant, floor-vase, herb-pots, kitchen-sconce, mug-set, open-shelf-ceramics, paper-towel-holder, serving-boards, sink-set, step-stool, table-runner, tableware-set, tea-towel, utensil-crock |
| boho/work | 95 | bookends, chair-throw, desk-candle, desk-dish, desk-lamp, desk-organizer, desk-tray, desk-vase, magazine-holder, pendant, planter, shelf-boxes, shelf-object, shelf-vase, wall-sconce, waste-basket |
| boho/bath | 214 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-tray, vanity-vase, wall-sconce, window-sill-vase |
| boho/hall | 188 | bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, door-mat, exterior-wall-light, gallery-art, gallery-stool, hanging-planter, key-tray, picture-lights, planter, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| mediterranean/master | 178 | bedding, bedside-carafe, bedside-sconces, candle-holders, floor-lamp, framed-art-2, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, shelf-vase-left, shelf-vase-right, sill-vase, throw, trinket-dish |
| mediterranean/boy | 135 | bedding, bedspread, bench-cushion, bookends, bookshelf, cushions, desk-organizer, framed-prints, pendant, pillowcase, roman-blind, skateboard, soft-toy, toy-basket, toy-cars, wall-sconce |
| mediterranean/girl | 137 | bedding, bedspread, bench-cushion, bookends, bookshelf, cushions, desk-organizer, doll, doll-pram, framed-prints, pendant, pillowcase, roman-blind, soft-toy, toy-basket, wall-sconce |
| mediterranean/kitchen | 175 | bench-pad, bowl, candle-holders, canisters, centerpiece-vase, condiment-set, cutting-boards, dining-pendant, floor-vase, herb-pots, kitchen-sconce, mug-set, open-shelf-ceramics, paper-towel-holder, sink-set, step-stool, table-runner, tableware-set, tea-towel, utensil-crock |
| mediterranean/work | 89 | bookends, candle-holder, chair-throw, curtains, desk-lamp, desk-organizer, desk-tray, desk-vase, framed-art-2, magazine-holder, pendant, planter, shelf-boxes, shelf-vase, wall-sconce, waste-basket |
| mediterranean/bath | 192 | bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, olive-wood-soap-dish, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-vase, wall-sconce |
| mediterranean/hall | 138 | bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, gallery-art, gallery-stool, key-tray, planter, storage-boxes, table-lamp, umbrella-stand, wall-hooks, wall-sconce |
| japandi/master | 159 | basket, bedding, bedside-carafe, bedside-sconces, candle-holders, cushions, floor-cushion, floor-lamp, magazine-holder, nightstand-tray, nightstand-vase, pendant, pillowcases, planter, sill-vase, throw, trinket-dish |
| japandi/boy | 110 | bedding, bedspread, bookends, bookshelf, cushions, desk-lamp, floor-cushion, framed-prints, pen-cup, pendant, pillowcase, toy-basket |
| japandi/girl | 122 | bedding, bedspread, bookends, bookshelf, cushions, desk-lamp, doll-pram, floor-cushion, framed-prints, pen-cup, pendant, pillowcase, toy-basket |
| japandi/work | 85 | basket, bookends, chair-throw, desk-dish, desk-lamp, desk-organizer, desk-tray, magazine-holder, pendant, planter, shelf-boxes, shelf-object, shelf-vase, waste-basket |
| japandi/bath | 223 | bath-bucket, bath-mat, bath-towels, bin, candle, ceiling-light, floor-planter, hand-towel, ledge-planter, reed-diffuser, shower-curtain, shower-dispensers, shower-stool, soap-dispenser, storage-basket, toilet-brush, toilet-paper-stand, toothbrush-cup, towel-ladder, towel-ring, vanity-sconces, vanity-tray, vanity-vase, wall-sconce |
| japandi/hall | 95 | basket, bench-cushion, bench-throw, ceiling-light, ceiling-lights, console-vessel, gallery-art, gallery-stool, key-tray, picture-lights, storage-boxes, table-lamp, umbrella-stand, wall-hooks |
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

