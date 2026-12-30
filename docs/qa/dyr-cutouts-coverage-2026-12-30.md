# MOCK62b: חיתוכים ל"עצב את החדר שלך", כיסוי לפי סגנון ואיור (2026-12-30)

- **היום מוצעים 23 מוצרים בסלון.** ב-17 מתוך 48 התאים יש 2 מוצרים או יותר, וב-19 אין אף מוצר.
- **27 מועמדים חדשים:** 19 מחכים ל-QA, ו-8 מוחזקים (חיתוך מוכן, אבל הדף או השרת עוד לא יכולים להשתמש בו).
- **10 חיתוכים מ-MOCK62 שעברו QA** ועדיין לא בדף, והסיבות למטה.
- **אם הכול מאושר ומחובר:** 26 תאים עם 2 ומעלה, 14 ריקים. עם המוחזקים: 31.
- הספירה מחושבת מהקבצים. הטור "היום" זהה לפלט של `make-room-design.ts --report`. הגלגל מציג עד 5 מוצרים. עלות: $0.

בכל תא: היום → אחרי אישור (בסוגריים: עם המוחזקים, כשזה שונה).

| סגנון | תמונות קיר | מנורה | כריות | שמיכה | סל | אגרטל | קערה | פמוטים |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| נורדי | **0 → 0** | **0 → 1** | 1 → 7 | 3 → 4 (5) | 4 → 6 | 2 → 5 | **0 → 0 (1)** | **0 → 0** |
| מודרני חם | **0 → 0 (1)** | 1 → 2 | 1 → 6 | **1 → 1 (2)** | **1 → 1** | 2 → 5 | **0 → 0 (1)** | **0 → 0** |
| יפני | **0 → 0** | 1 → 2 | 1 → 4 | 4 → 5 | 3 → 4 | 3 → 6 | **1 → 1 (3)** | **0 → 1** |
| כפרי | **0 → 1** | 2 → 3 | 1 → 6 | 2 → 5 | 3 → 3 | **1 → 1** | 0 → 2 (4) | **0 → 0 (2)** |
| בוהו | 2 → 5 (6) | **0 → 0** | 2 → 6 | 3 → 6 (7) | 4 → 5 | 1 → 3 | **0 → 0 (3)** | **0 → 0 (1)** |
| ים-תיכוני | **0 → 1** | **0 → 0** | 2 → 7 | 1 → 3 | 4 → 6 | 2 → 4 | **0 → 0 (2)** | **0 → 0 (1)** |

## מה חוסם את מה שכבר נחתך

1. **`approve` מדלג על חיתוכים שתוקנו.** 6 חיתוכים מ-MOCK62 עברו QA אחרי תיקון, אבל הפקודה משווה לחתימה של הקריאה הראשונה (`seen`). צריך תיקון קוד קטן או עדכון `seen`.
2. **הצילום לא רשום כצילום של המוצר** ברישום ובאתר: 11 מהמועמדים החדשים ו-7 מהקודמים. בלי זה `approve` משאיר אותם בהמתנה.
3. **4 מוצרים חדשים נכנסים לקטלוג רק עם MOCK66.** המזהה שלהם חושב מהכרטיס.
4. **צורה:** השרת דוחה מוצר שהשטח שלו גדול ביותר מ-1.5625 מהמסגרת שבתוכנית. קערה נראית בצילום מלמעלה והתוכנית מציירת אותה מהצד; שמיכה מקופלת מצוירת בעובי 20 ס"מ. 5 מהמוחזקים נופלים כאן.
5. **פמוטים שנמכרים בזוג:** התוכנית מציירת יחידה אחת. צריך להחליט: אחד או שניים.
6. **הדפס בלי מסגרת:** הדף תולה עד שלושה הדפסים ומדביק חיתוך אחד לכולם. צריך חיתוך לכל הדפס.

## המועמדים

| מוצר | סגנונות | QA של הצילום | מצב | ספקות |
| --- | --- | --- | --- | --- |
| `wall-decor-braided-corn-husk-round-a3h96` (תמונות קיר) | כפרי, בוהו, ים-תיכוני | fb148-2026-12-25 | ל-QA | the still leans, seen a little from the side: 36.7 wide at 40 high |
| `wall-decor-macrame-dowel-4hx2b` (תמונות קיר) | בוהו | stills30-b-2026-12-30 | ל-QA | the hanging cord is left out on purpose: the card's 50 x 70 is the rod and the fringe without it; paper shows between the swags and the fringe |
| `wall-decor-woven-seagrass-leaf-a7m19` (תמונות קיר) | בוהו | studio registry, live or ready | ל-QA | the leaf of the still is slimmer than the card: 27.7 wide at 50 high, the card says 33 |
| `framed-art-frameless-minimalist-wall-art-lv30f` (תמונות קיר) | מודרני חם, בוהו | studio registry, live or ready | מוחזק: the page hangs up to three prints of it (prints 1, 2 and 3 in the cart) and pastes one mask for all: it needs a mask for every print; this one is print 1, the SKU that is sold by default | the print of the still is 48 wide at 70 high, the card says 50; the still shows it small (220 x 321 px) |
| `cushions-knitted-chenille-bean-green-4z66l` (כריות) | נורדי, מודרני חם, כפרי | stills30-b-2026-12-30 | ל-QA | QA of the still: the lit side leans to mint |
| `cushions-sandstone-chenille-flange-nubfy` (כריות) | נורדי, כפרי, בוהו, ים-תיכוני | stills30-c-2026-12-30 | ל-QA | QA of the still: small dots on the cloth that the SKU has not |
| `cushions-wide-stripe-corduroy-light-green-narue` (כריות) | מודרני חם | stills30-b-2026-12-30 | ל-QA | QA of the still: the ribs run on, the SKU's are broken into links; a thin dark line at the lower edge |
| `cushions-cream-cotton-tassel-h9jkv` (כריות) | בוהו | studio registry, live or ready | ל-QA | white on cream: the upper edge and the outer edge of the left tassels were drawn by hand |
| `cushions-loop-tufted-half-arch-rust-pq7se` (כריות) | בוהו | studio registry, live or ready | ל-QA | the upper and left edges were drawn by hand |
| `cushions-farmhouse-floral-pillow-covers-mgrj1` (כריות) | כפרי, ים-תיכוני | fb148-2026-12-25 | ל-QA | the front one of the two in the still; its left and upper edges against the other one were drawn by hand; sold as a pair, as cushions are placed |
| `sofa-cover-washed-hemp-throw-g8qc5` (שמיכה) | נורדי, מודרני חם, בוהו | stills30-c-2026-12-30 | מוחזק: the server refuses its shape (see over_plan): the plan draws a folded throw 20 cm thick at the most, this one is folded higher | QA of the still: more crinkled than the SKU |
| `throw-cotton-gauze-fringe-linen-hrckt` (שמיכה) | יפני, כפרי, בוהו, ים-תיכוני | fb148-2026-12-25 | ל-QA | QA of the still: a little more peach than the supplier; 1.50 of the 1.5625 the server allows |
| `throw-cotton-linen-light-green-4xhfp` (שמיכה) | כפרי | studio registry, live or ready | ל-QA | 1.50 of the 1.5625 the server allows |
| `throw-waffle-blanket-beige-ldnx8` (שמיכה) | נורדי, כפרי, בוהו | studio registry, live or ready | ל-QA | the far edge of the top was drawn by hand |
| `throw-waffle-blanket-turmeric-9ah41` (שמיכה) | בוהו | studio registry, live or ready | ל-QA | 1.53 of the 1.5625 the server allows; look at the yellow: the bench throw of the same series failed on colour |
| `vase-coarse-sand-white-tall-hye4v` (אגרטל) | נורדי, מודרני חם, יפני, בוהו, ים-תיכוני | studio registry, live | ל-QA | the light comes from the right in this still, from the left in the others |
| `vase-matte-moon-jar-white-rf544` (אגרטל) | נורדי, מודרני חם, יפני | stills30-a-2026-12-30 | ל-QA | the id says white, the option that is sold is black; a warm light rim on both flanks is in the still itself (the paper's reflection); QA of the still: rounder than the SKU |
| `vase-white-plum-hand-thrown-karts` (אגרטל) | נורדי, מודרני חם, יפני, ים-תיכוני | studio registry, live or ready | ל-QA | the left edge was drawn by hand: the shaded flank has the paper's colour |
| `bowl-speckled-ivory-wide-bowl-1491s` (קערה) | נורדי, מודרני חם, יפני, כפרי, בוהו, ים-תיכוני | studio registry, live or ready | מוחזק: the server refuses its shape (see over_plan): the plan draws a bowl from the front, the still looks into it | the rim meets the body with a small step at the lower left |
| `bowl-speckled-stoneware-rattan-handle-bowl-8bkvi` (קערה) | כפרי, בוהו, ים-תיכוני | studio registry, live or ready | מוחזק: the server refuses its shape (see over_plan): the plan draws a bowl from the front, the still looks into it | small steps on the rim beside the right handle |
| `bowl-vietnam-rattan-fruit-plate-living-ff3qp` (קערה) | בוהו | fb148-2026-12-25 | מוחזק: the server refuses its shape (see over_plan): the plan draws a bowl from the front, the still looks into it | QA of the still: flatter and more golden than the supplier's |
| `candle-holders-turned-wood-pedestal-8rwff` (פמוטים) | כפרי, ים-תיכוני | studio registry, live or ready | מוחזק: sold as a pair (the page buys the pair) and the plan draws one piece: decide whether one or two are drawn | the left one of the two in the still; slimmer than the card: 7.3 wide at 15.2 high, the card says 10.2 |
| `candle-holders-ridged-chamberstick-swan-handle-uy204` (פמוטים) | כפרי, בוהו | studio registry, live or ready | מוחזק: sold as a pair (the page buys the pair) and the plan draws one piece: decide whether one or two are drawn | the left one of the two in the still, small there (332 px wide); 10.7 wide at 8.5 high, the card says 13 |
| `bowl-cream-footed-relief-zm71u` (קערה) | כפרי | stills30-a-2026-12-30 | ל-QA | white on cream: rim and stem were drawn by hand; we look into it, so the paste is 18 cm high where the card says 12; 1.50 of the 1.5625 the server allows |
| `bowl-light-wood-x274j` (קערה) | כפרי | stills30-c-2026-12-30 | ל-QA | 1.52 of the 1.5625 the server allows |
| `bowl-black-rust-cone-3xfm0` (קערה) | יפני | stills30-c-2026-12-30 | מוחזק: the server refuses its shape (see over_plan): the plan draws a bowl from the front, the still looks into it | none in the cut |
| `candle-holders-clay-low-pillar-dze0l` (פמוטים) | יפני | stills30-c-2026-12-30 | ל-QA | QA of the still: the foot's right edge is a little jagged at x2 |

## תאים שנשארים מתחת ל-2

| תא | אחרי | מוחזק | צריך צילום חדש או תיקון | חסרה רק מידה בכרטיס | נמכר בחדר אחר בלבד |
| --- | --- | --- | --- | --- | --- |
| נורדי / תמונות קיר | 0 | — | 9 הדפסים בלי צילום סטודיו, `wall-decor-natural-raffia-woven-bohemian-wgypa` | — | — |
| נורדי / מנורה | 1 (רק מוצר אחד למכירה) | — | — | — | — |
| נורדי / קערה | 0 (רק מוצר אחד למכירה) | `bowl-speckled-ivory-wide-bowl-1491s` | — | — | `bowl-glutinous-white-belly-bowl-dmhuc` |
| נורדי / פמוטים | 0 (רק מוצר אחד למכירה) | — | `candle-holders-travertine-pedestal-5hc18` | — | `candle-holders-charcoal-stoneware-candle-plate-2fb82`, `candle-holders-matte-black-iron-pillar-r3cy4` |
| מודרני חם / תמונות קיר | 0 | `framed-art-frameless-minimalist-wall-art-lv30f` | 6 הדפסים בלי צילום סטודיו | — | — |
| מודרני חם / שמיכה | 1 | `sofa-cover-washed-hemp-throw-g8qc5`, `sofa-cover-cotton-muslin-fringe-0iz5d` | `bench-throw-muslin-layer-beige-2lv1t` | — | — |
| מודרני חם / סל | 1 (רק מוצר אחד למכירה) | — | — | — | — |
| מודרני חם / קערה | 0 | `bowl-speckled-ivory-wide-bowl-1491s` | `bowl-matte-black-bowl-2mk8v` | — | `bowl-glutinous-white-belly-bowl-dmhuc` |
| מודרני חם / פמוטים | 0 (רק מוצר אחד למכירה) | — | `candle-holders-travertine-pedestal-5hc18` | — | `candle-holders-ceramic-pedestal-tray-2f4o9`, `candle-holders-matte-black-iron-pillar-r3cy4` |
| יפני / תמונות קיר | 0 | — | 6 הדפסים בלי צילום סטודיו | — | — |
| יפני / קערה | 1 | `bowl-speckled-ivory-wide-bowl-1491s`, `bowl-black-rust-cone-3xfm0` | `bowl-matte-black-bowl-2mk8v` | — | `bowl-burnt-paulownia-footed-bowl-6tjr1`, `bowl-glutinous-white-belly-bowl-dmhuc`, `bowl-kiln-corrugated-raw-rim-bowl-rwrjl`, `bowl-reactive-white-rimmed-plate-jeo2t` |
| יפני / פמוטים | 1 | — | `candle-holders-travertine-pedestal-5hc18` | — | `candle-holders-black-iron-ball-foot-1bpqg`, `candle-holders-black-lava-stone-candle-fpk4w`, `candle-holders-charcoal-stoneware-candle-plate-2fb82`, `candle-holders-matte-black-iron-pillar-r3cy4` |
| כפרי / תמונות קיר | 1 | — | 5 הדפסים בלי צילום סטודיו | — | — |
| כפרי / אגרטל | 1 (רק מוצר אחד למכירה) | — | — | `nightstand-vase-relief-milk-jug-large-p1das`, `vase-relief-milk-jug-large-x1s4x`, `vase-vintage-distressed-clay-vase-1bzp3`, `vase-whitewashed-terracotta-amphora-h5me0` | `nightstand-vase-unglazed-white-amphora-s9a8i` |
| כפרי / פמוטים | 0 | `candle-holders-turned-wood-pedestal-8rwff`, `candle-holders-ridged-chamberstick-swan-handle-uy204` | — | `candle-holders-ceramic-chamberstick-beige-pair-fgyc2` | — |
| בוהו / מנורה | 0 (אין מוצר למכירה) | — | — | — | — |
| בוהו / קערה | 0 | `bowl-speckled-ivory-wide-bowl-1491s`, `bowl-speckled-stoneware-rattan-handle-bowl-8bkvi`, `bowl-vietnam-rattan-fruit-plate-living-ff3qp` | — | — | `bowl-carved-paulownia-dough-bowl-2f1xw`, `bowl-kiln-corrugated-raw-rim-bowl-rwrjl`, `bowl-vietnam-rattan-fruit-plate-iyasv` |
| בוהו / פמוטים | 0 (רק מוצר אחד למכירה) | `candle-holders-ridged-chamberstick-swan-handle-uy204` | — | — | — |
| ים-תיכוני / תמונות קיר | 1 | — | 6 הדפסים בלי צילום סטודיו | — | — |
| ים-תיכוני / מנורה | 0 (אין מוצר למכירה) | — | — | — | — |
| ים-תיכוני / קערה | 0 | `bowl-speckled-ivory-wide-bowl-1491s`, `bowl-speckled-stoneware-rattan-handle-bowl-8bkvi` | — | — | `bowl-carved-paulownia-dough-bowl-2f1xw`, `bowl-double-handle-speckled-stoneware-dish-fua3r`, `bowl-glutinous-white-belly-bowl-dmhuc`, `bowl-kiln-corrugated-raw-rim-bowl-rwrjl` |
| ים-תיכוני / פמוטים | 0 | `candle-holders-turned-wood-pedestal-8rwff` | `candle-holders-travertine-pedestal-5hc18` | `candle-holders-ceramic-chamberstick-beige-pair-fgyc2` | `candle-holders-black-iron-ball-foot-1bpqg`, `candle-holders-matte-black-iron-pillar-r3cy4` |

הסיבה המלאה לכל מוצר שלא נחתך: `not_cut` ו-`mock66` בקובץ ה-JSON.

## לחדרים אחרים, בהמשך

188 צילומים מותרים מ-stills-2026-12-30 שייכים למוצרים שלא נחתכו כאן (`other_rooms_later`). מתוכם 9 מנורות תלויות: אין להן איור בדף (המפרט, סעיף 4), ולכן לא נחתכו.

הגיליונות ל-QA (רקע כהה, בהיר וצבעוני, ×2): `/tmp/claude-0/s/413234451779/scratchpad/dyr62b/sheets/`. לשחזור: `scripts/room-design/candidates.py build <id>` ו-`sheet <folder> <id>`.
