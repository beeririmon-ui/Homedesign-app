# הכנת גאומטריה לעשרת החדרים (FB170), 2026-12-31

עלות: $0, בלי קריאות למודל. הנתונים המלאים, התיקונים, החיתוכים והפרומפטים: `geometry-prep-2026-12-31.json`. הכלים: `scripts/render/room_real/` (‏`geo2.py`, ‏`camcheck.py`, ‏`truth.py`, ‏`pan.py`, ‏`guides.py`, ‏`refs.py`, ‏`plans.py`).

## מצלמות: היסט בפיקסלים (ברוחב 2720)
| חדר | פריים | אמון | מדידה |
|---|---|---|---|
| הורים ים-תיכוני | MB1 | גבוה | 0-12: floor line 0, table side 4, far jamb 8, sill 9, bed corner 12 |
| הורים ים-תיכוני | MB0 | גבוה (קירות ושידות) | tables 4-6; the right wall and the beams are not on the plan |
| סלון בוהו | M0-B | גבוה | prints 6, corner 12, floor 11; table top 31 low (drawn 4.5 cm lower), wall beam 34 low (underside 2.72, not 2.80) |
| רחצה ים-תיכונית | B2 | גבוה | corner 0, vanity 4, mirror frame about 3 |
| רחצה ים-תיכונית | B1 | גבוה (רק החצי השמאלי) | window 2-5, WC ledge 1; vanity, pier and shower are not on the plan |
| מטבח ים-תיכוני | D1 | גבוה | table 5, corner 7, window 12, hood 5-11; shelves 30-34 low (underside about 1.47, not 1.55), counter about 10 low |
| מטבח ים-תיכוני | D2 | לא להשתמש | corner about 40; counter and shelf 60-75 low; hood 70 left |
| מטבח בוהו | D1 | גבוה | corner 2, bench 2, table 3, counter foot 5, hood 6-26, shelf 15-18 |
| מטבח בוהו | D2 | נמוך | heights 9-39, but the corner is about 74 and the chimney 57-100 to the side |
| רחצה בוהו | B2 | גבוה | mirror 1-3; corner within about 5 by eye |
| רחצה בוהו | B1 | גבוה (צד החלון) | corner 1, ledge 2, window 12-15; the vanity is not on the plan |
| רחצה כפרית | B1 | גבוה | window 1-12, ledge 4, shower corner about 5 by eye |
| רחצה כפרית | B2 | בינוני | vanity and lamps fit; the shower (curtain about 20 cm off, green boards) does not |
| הורים יפנדי | MB1 | גבוה | sill 1, floor 2, jambs 3-7, bed 3, table 4 |
| הורים יפנדי | MB0 | בינוני | tables 6, far jamb about 60 (behind the curtain, uncertain); floor line 69 low; right wall and canopy not on the plan |
| הורים נורדי | MB0 | גבוה | tables within 5 by eye, corner 14, jamb 19 |
| הורים נורדי | MB1 | גבוה | corner 1, sill 2, bed 4, tables 8-18; the window frame is drawn 40-48 inside its opening |
| מטבח כפרי | D2 | גבוה | shelf 1-18, counter 4-17, foot 4, hood 21-29 |
| מטבח כפרי | D1 | גבוה | corner 1, foot 3, table 3-18, shelf 4-5, counter 5-10, hood 10 |

כל פריים מקור נמצא באמון גבוה. הפריימים שלא עומדים על המצלמה הם אלה שמחושבים או מצוירים מחדש בכל מקרה.

## תיקוני קואורדינטות
| חדר | פריט | היה | תוקן | למה |
|---|---|---|---|---|
| הורים ים-תיכוני | bedside-sconces L | [-1.875, 17.66, 1.3] | [-1.875, 17.8, 1.3] | the shade hangs on an arm, 14 cm off the wall; on the wall plane it lands 26 px too far left in MB1 |
| הורים ים-תיכוני | bedside-sconces R | [0.475, 17.66, 1.3] | [0.475, 17.8, 1.3] | same |
| הורים ים-תיכוני | planter (olive) | [1.45, 18.1, 0.0] | [1.55, 17.98, 0.0] | the pot ran 9.5 cm into the magazine holder |
| הורים ים-תיכוני | bedside-carafe jar |  | 14.5x15 | jar C03D137, size printed on the listing photo and in the card name |
| הורים ים-תיכוני | shelf-vase-left | 20x31 | 18x29 | 20x31 is the package; the photo of this size prints 18 x 29 |
| סלון בוהו | accent-sconces | [[-0.85, 0.0, 1.58], [1.25, 0.0, 1.58]] | [[-0.85, 0.14, 1.58], [1.25, 0.14, 1.58]] | shade 14 cm off the wall (same lamp as the master) |
| סלון בוהו | basket | [-1.47, 0.74, 0.0] | [-1.42, 0.8, 0.0] | ran 3 cm into the planter |
| רחצה ים-תיכונית | shower-dispensers | [[5.63, 10.02, 0.87], [5.78, 10.02, 0.87], [5.92, 10.02, 0.87]] | [[5.59, 9.88, 0.87], [5.74, 9.88, 0.87], [5.89, 9.88, 0.87]] | Y 10.02 is 3 cm in front of the wall (Y 9.95): inside the niche is Y 9.88. X as drawn in B2, which stays |
| רחצה ים-תיכונית | bin | [4.66, 10.08, 0.0] | [4.7, 10.08, 0.0] | touched the paper stand (2 cm) |
| רחצה ים-תיכונית | bath-mat | [4.95, 10.75, 0.0] | [4.97, 10.65, 0.0] | 30% fell below the B1 frame |
| רחצה ים-תיכונית | vanity-sconces | ["B2"] | ["B1", "B2"] | the left lamp is 93% inside B1 |
| מטבח ים-תיכוני | kitchen-sconce | [7.25, 1.45, 2.25] | [7.25, 1.32, 2.3] | as drawn in D1, which stays |
| מטבח ים-תיכוני | open-shelf-ceramics | [[7.11, 1.13, 1.6], [7.11, 1.3, 1.6]] | [[7.11, 1.2, 1.6], [7.11, 1.4, 1.6]] | as drawn in D1 (9 cm to the right) |
| מטבח ים-תיכוני | bowl | [7.05, 3.55, 0.9] | [7.05, 3.5, 0.9] | as drawn in D1 |
| מטבח ים-תיכוני | tableware-set | [7.12, 3.42, 1.6] | [7.1, 3.42, 1.6] | 26.7 plate on a 25 shelf: overhangs 1-2 cm at the front, never into the wall |
| מטבח בוהו | sink-set | [7.12, 1.68, 0.9] | [7.12, 0.92, 0.9] | left of the sink, as D1 has it: the place right of the sink goes to the boards |
| מטבח בוהו | utensil-crock | [7.02, 1.79, 0.9] | [7.05, 0.76, 0.9]; 8x10 | it stood in front of the boards. height 10 printed on the listing photo, width by proportion |
| מטבח בוהו | cutting-boards | [[7.21, 1.88, 0.9], [7.18, 2.03, 0.9]] | [[7.21, 1.73, 0.9], [7.17, 1.79, 0.9]] | at 1.88 / 2.03 the chimney pier (from Y 2.15) hides them in both views: nothing beyond about Y 1.90 on the wall can be seen |
| מטבח בוהו | kitchen-sconce | [7.25, 1.1, 2.25] | [7.25, 0.96, 2.3]; 23x25 | as drawn in D1, which stays. size read from the listing drawing: 23 wide, 25 high, 12 deep |
| מטבח בוהו | open-shelf-ceramics | [[7.11, 1.05, 1.6], [7.11, 1.24, 1.6]] | [[7.11, 1.1, 1.6], [7.11, 1.29, 1.6]] | as drawn in D1 |
| מטבח בוהו | floor-vase | ?x60; ["D1"] | 21x60; ["D1", "D2"] | 82% inside D2, partly behind the table. width by proportion in the listing photo |
| מטבח בוהו | centerpiece-vase |  | 15x31 | variant L, size printed on the listing photo |
| מטבח בוהו | paper-towel-holder |  | 11.5x28.5 | size printed on the listing photo |
| רחצה בוהו | bath-mat | [4.95, 10.8, 0.0] | [4.97, 10.7, 0.0] | 38% fell below the B1 frame |
| רחצה בוהו | vanity-sconces | ["B2"] | ["B1", "B2"] | the left lamp is inside B1 |
| רחצה כפרית | shower-dispensers | ["B1"] | ["B1", "B2"] | with the curtain at X 5.20, Y 10.55-11.10 nothing hides the niche in B2: the bottles are seen there too |
| רחצה כפרית | ledge-planter | [[3.93, 10.06, 0.95], [4.07, 10.06, 0.95], [4.21, 10.06, 0.95], [4.33, 10.06, 0.95]] | [[3.91, 10.06, 0.95], [4.05, 10.06, 0.95], [4.19, 10.06, 0.95], [4.33, 10.06, 0.95]] | pots 3 and 4 ran 1.7 cm into each other |
| רחצה כפרית | candle | [3.81, 10.08, 0.95] | [3.79, 10.08, 0.95] | moved with the pots |
| רחצה כפרית | bath-mat | [4.95, 10.8, 0.0] | [4.97, 10.7, 0.0] | 37% fell below the B1 frame |
| רחצה כפרית | vanity-sconces | ["B2"] | ["B1", "B2"] | the left lamp is inside B1 |
| הורים יפנדי | bedside-sconces | [[-1.875, 17.66, 1.09], [0.475, 17.66, 1.09]] | [[-1.875, 17.74, 1.09], [0.475, 17.74, 1.09]] | centre of the 15 cm cube |
| הורים יפנדי | curtains | ["MB0", "MB1"] | ["MB1"] | the near stack (Y 19.80) is outside MB0: only the far stack shows there. Its picture has a curtain at the left edge: delete |
| הורים נורדי | bedside-sconces | [[-1.875, 17.66, 1.27], [0.475, 17.66, 1.27]] | [[-1.875, 17.76, 1.27], [0.475, 17.76, 1.27]] | centre of the half drum |
| הורים נורדי | nightstand-vase | [-1.92, 17.84, 0.55] | [-1.95, 17.84, 0.55] | ran 1 cm into the dish |
| מטבח כפרי | cutting-boards | 35x23x2 | 20x33 | the variant is two boards, 20x33 and 16x26.5; 35x23 is wrong |
| מטבח כפרי | dining-pendant | 41x? | 41x26 | height by proportion in the listing photo (about 26) |
| מטבח ים-תיכוני | curtains | {"x": [4.75, 5.15]} | {"x": [4.99, 5.6], "y": 0.06} | as drawn in D1, which stays |
| מטבח ים-תיכוני | dining-pendant | [4.6, 1.65, 1.5] | [4.6, 1.65, 1.33] | hangs 17 cm lower in D1; the owner approved this pendant (FB152), so the picture stays |

ברחצות ובמטבחים החצי המשותף הוא תמונת המקור בסיבוב. מה שנמצא בו עומד איפה שהמקור מראה, והטבלה רק בודקת אותו.

## תמונות מוכר
נאספו צילומי הווריאנט לכל המוצרים (scratch בלבד). בעיות:
- **bedding-cj-washed-linen-natural-set** (mediterranean, nordic master): the marked variant is a flat sheet; the pictures show whole sets
- **open-shelf-ceramics-cj-patina-clay-pitcher-and-jar** (4 rooms): the marked variant is the jug alone; the jar is another variant (sy-c03d137, 14.5x15). Selling "set of 2" from this variant is wrong
- **tableware-set-aliexpress-kiln-corrugated-stoneware-set-300525** (both kitchens with it): the variant is one 27.5 cm plate, not a stack and no bowls
- **tableware-set-cj-swirl-coarse-pottery-set-23** (boho kitchen): the variant is one 23 cm platter; the room shows a stack with a bowl
- **trinket-dish-cj-travertine-rough-edge-10x10** (mediterranean master): it is a flat square stone tile, not a dish
- **curtains-aliexpress-natural-linen-s-fold-613202** (mediterranean kitchen): close-ups of cloth only, no whole curtain
- **curtains-cj-japanese-linen-half-shade** (japandi master): only details, no whole curtain
- **curtains-aliexpress-linen-blend-s-fold-180502 / shower-curtain ...slub-panel** (nordic, modern country, mediterranean): the variant picture is a collage with text; use p1
- **cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master** (4 rooms): olive (brown olive) and dark grey (mauve grey) are clear in colour but show a larger cushion; only pea green shows 30x50
- **cushions-cj-washed-cotton-frayed (rust)** (boho living): colour clear, but the picture shows the long size, not 50x50
- **nightstand-vase-cj-wabi-stoneware-flared-23** (japandi master): the first picture is another, round vase: use p1
- **shelf-vase-left-cj-rustic-pottery-20x31** (mediterranean master): no variant picture; p2 (18x29) is the closest. The drawn vase is rounder than all of them
- **condiment-set-cj-rubberwood-mill-pair-6in** (modern-country kitchen): no variant picture and no width; the general pictures are clear
- **herb-pots-cj-fern-print-terracotta-pot-11-pair** (3 kitchens): clear; black fern print must stay readable
- **wall-sconce ...915640, bath-mat ...beige-40x60, bowl-cj-glutinous..., towel-ring, waste-basket, toothbrush-cup travertine, tray scalloped** (several): no variant mark on the card; one variant only or clear general pictures

## המצויר שונה מהמוצר
- **pendant-aliexpress-dense-woven-rattan-dome-pendant** (boho living): drawn as a smooth dome; the product has a stepped cone top and a straight band
- **sofa-cover-cj-cotton-muslin-fringe** (boho living): drawn burgundy; the marked variant is pecan brown
- **bin-cj-bent-walnut-round-swing-lid** (modern-country bath): drawn pale; the variant is dark walnut
- **bench-pad-aliexpress-linen-look-flat-cushion-130x35x3** (modern-country kitchen): drawn sage; the variant is off-white and the card has no sage
- **cutting-boards-aliexpress-2pcs-1pc-wooden-cutting-280363** (modern-country kitchen): two boards are sold, one is drawn
- **framed-art-aliexpress-misty-landscape-386242-work** (modern-country kitchen): marked variant is 30x40 without a frame; sheet and card say 60x40
- **framed-art** (boho living): the site shows the trio 718532, the sheet names fb67-0432: choose one before painting
- **candle-holders-cj-turned-wood-pedestal-15** (modern-country kitchen): brown wood; drawn pale
- **tableware-set-aliexpress-kiln-corrugated-stoneware-set-300525** (modern-country kitchen): drawn as a glossy amber stack with small bowls; the variant is one pale yellow-brown plate

## מה מוכן
- הורים ים-תיכוני: ready: three guide pictures with real products (MB1, MB0 without beams, MB0 with a beam)
- סלון בוהו: ready: one guide picture with real products
- רחצה ים-תיכונית: half ready: shared half computed (guide-<room>-<frame>.png); the product collage is still to be made (code, $0)
- מטבח ים-תיכוני: half ready: shared half computed (guide-<room>-<frame>.png); the product collage is still to be made (code, $0)
- מטבח בוהו: half ready: shared half computed (guide-<room>-<frame>.png); the product collage is still to be made (code, $0)
- רחצה בוהו: half ready: shared half computed (guide-<room>-<frame>.png); the product collage is still to be made (code, $0)
- רחצה כפרית: half ready: shared half computed (guide-<room>-<frame>.png); the product collage is still to be made (code, $0)
- הורים יפנדי: half ready: cameras, places and crops; the wall homography runs from geo2; the product collage is still to be made (code, $0)
- הורים נורדי: half ready: cameras, places and crops; the wall homography runs from geo2; the product collage is still to be made (code, $0)
- מטבח כפרי: half ready: shared half computed (guide-<room>-<frame>.png); the product collage is still to be made (code, $0)

## קריאות ועלות
בסיס: יומן הורים בוהו, 68 קריאות, $7.98. צפוי = מעבר ראשון × 1.35 חזרות, ועוד 25% לסבב QA. גלגלים = שתי אפשרויות נוספות לכל עמדה בכל זווית, ‎$0.055 לתמונה.

| חדר | קריאות במעבר ראשון | צפוי | בסיס כולל QA | גלגלים | סה"כ |
|---|---|---|---|---|---|
| הורים ים-תיכוני | 17 | 23 | $2.95 | $3.28 | **$6.23** |
| סלון בוהו | 9 | 12 | $1.54 | $1.64 | **$3.18** |
| רחצה ים-תיכונית | 14 | 19 | $2.44 | $2.07 | **$4.51** |
| מטבח ים-תיכוני | 15 | 20 | $2.56 | $2.73 | **$5.29** |
| מטבח בוהו | 14 | 19 | $2.44 | $3.06 | **$5.5** |
| רחצה בוהו | 12 | 16 | $2.05 | $1.64 | **$3.69** |
| רחצה כפרית | 11 | 15 | $1.93 | $1.86 | **$3.78** |
| הורים יפנדי | 20 | 27 | $3.46 | $2.73 | **$6.19** |
| הורים נורדי | 19 | 26 | $3.34 | $2.73 | **$6.07** |
| מטבח כפרי | 15 | 20 | $2.56 | $3.28 | **$5.84** |
| **עשרה חדרים** | 146 | 197 | $25.27 | $25.02 | **$50.28** |

טווח סביר: $45–60. במטבחים וברחצות אפשרות בחצי המשותף מצוירת פעם אחת ומחושבת לזווית השנייה, ולכן הגלגלים שם יכולים לרדת.
