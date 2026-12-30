# QA: boho bedroom, one room from two views, 2026-12-31

**Bottom line:** neither picture is ready. The wall is now one wall: arch, headboard, straw plate and lamp positions agree within 1-2 cm. The things in the room do not agree yet: the pouf and the mustard throw exist in one view only, basket and rack jump about 40 cm, and several products are drawn as two different objects.

| Picture | Pass | Minor | Must-fix products | Ready |
| --- | --- | --- | --- | --- |
| MB0 | 4 | 7 | 4 | no. Pouf and mustard throw missing, and the plate, olive cushion, sconces and basket must be redrawn |
| MB1 | 4 | 7 | 6 | no. Closer. Cushion, tray, dish, candlesticks, nightstand and bedding/bench need a redraw; three faults can be fixed by code |

Must-fix list: 13 items, 3 by code alone, 10 need a redraw in the room. Owner of all fixes: render-agent.

## The owner's complaints

| Complaint | Now |
| --- | --- |
| Two different rooms | Wall fixed: arch, headboard, plate and lamp positions agree within 1-2 cm. Not fixed: furniture and products (pouf, throw, basket, rack, nightstand, cushion) |
| Straw plate another size, pasted | Size fixed: 40 cm in both. Still looks pasted in MB0 because of its light; mild in MB1 |
| Wrong shadows and light direction | Sun comes from the window side in both. Left over: plate and olive cushion in MB0, sill vase in both |
| Not aligned to wall or shelf | Fixed for all wall and shelf items. Left over: the olive cushion in MB0 |

## Must-fix, most visible on a phone first

| # | Picture | What | Fix | How |
| --- | --- | --- | --- | --- |
| 1 | mb0 + mb1 | One floor layout. The pouf is missing in MB0; basket and rack jump about 40 cm | redraw in the room | Decide the layout once, project it with geo.py into both views, then redraw the right floor corner of MB0. If the MB1 layout is kept, basket and rack fall mostly outside MB0 |
| 2 | mb0 | Mustard throw missing from the bed | redraw in the room | Redraw the bed of MB0 with the throw, or remove the throw from the MB1 bed |
| 3 | mb0 + mb1 | Olive cushion: two different cushions; cut out and floating in MB0, leather-like and too big in MB1 | redraw in the room | Both from the olive linen listing photo with a 50 x 30 size box |
| 4 | mb0 | Wall plate split in light and shade by a vertical line | redraw in the room | Redraw the niche with the plate and the slat lines of MB1 in one go. In MB1 let the slats cross the plate in the same step |
| 5 | mb1 | Bedding tufts look cracked and melted; bench top and the floor under it look oily and melted | redraw in the room | Redraw bed front and bench from the listing photo; no further sharpening |
| 6 | mb0 | Sconces: wrong body and brown second disc | redraw in the room | Use the MB1 lamp as the reference |
| 7 | mb0 | Basket is not the sold basket | redraw in the room | Same step as the floor corner |
| 8 | mb1 | Nightstand square, in MB0 rounded | redraw in the room | Redraw to the MB0 shape |
| 9 | mb1 | Orange line round the sill vase | code | Pull the edge in 2-3 px and refill from the window |
| 10 | mb1 | Tray +44% and wrong dish | redraw in the room | One redraw with a 30 x 20 size box and the dish listing photo |
| 11 | mb1 | Candlesticks without ribs, boat-shaped saucer, 13-15 cm off | redraw in the room | Same step as the nightstand |
| 12 | mb1 | Black wedge at the left pillow corner | code | Fill from the pillow cloth next to it |
| 13 | mb1 | Tone step above the left lamp, from the ceiling corner to the beam | code | Lightness jumps from 27 to 44 within about 16 px, exactly on the line where the MB0 picture ends (z 2.37 m). It passes for a beam shadow at first look. Even it out over 100 px or more |

The order comes from looking at both pictures at 390 px wide. From number 9 on, the fault is small on a phone; it shows at x1 or x2, or the product differs from the one sold.

## View against view

| Item | Verdict | MB0 / MB1 |
| --- | --- | --- |
| arch | same | Outer width 189 cm in both, top 2.34 / 2.35 m, inner top 2.26 / 2.27 m. Edges within 1.5 cm at the measured points |
| headboard | same | X -1.60 to 0.22 / 0.23 m, top 1.13 m in both. The sun lies on its left part in MB0, on its middle and right in MB1 |
| window | slightly different | Same type and sill. MB0 shows reed through the open sash; MB1 shows plain wall through it |
| blind | slightly different | Same reed. Roll about 20 cm lower in MB0 (about 1.38 / 1.59 m; grazing angle, +-10 cm). In MB0 reed goes on below the roll behind the sash glass |
| nightstands | different | Right one: rounded corners in MB0, square box in MB1; outer edge about 5 cm further out in MB1. Left one: outer edge within 1 cm, but the visible corner is also square in MB1 |
| wall plate | same | 40.0 / 40.7 cm wide, 40.5 / 40.3 cm high, centre within 1 cm. Card 40. Light on it differs (see must-fix) |
| sconces | different | Wall position within 1.5 cm. Another lamp body: MB0 has a flared collar and a bottom ring, MB1 a straight neck with a button cap. Globe 18 / 21-22 cm |
| floor lamp | slightly different | Base 9 cm apart; height 161 / 144 cm (-10%); shade 46 / 43 cm. MB0 weave swirls, MB1 is regular |
| basket | different | 38 cm further right in MB1. MB0 is a coiled cord basket with smooth handles, MB1 plaited seagrass with rope handles. Width 36 / 33 cm |
| rack | different | Same object, 39-48 cm further right in MB1; width 37 / 32 cm |
| pouf | different | Only in MB1. Its floor spot (X 0.40-0.95, Y 18.4-18.9) is inside the MB0 picture, and partly where the MB0 rack stands |
| mustard bench throw | different | Only in MB1, across the bed and down its right side. MB0 shows the same part of the bed without it. The bench itself is just below the MB0 frame, which is correct |
| pillows | slightly different | Same place and rust red. MB0 bottoms are cut on a straight line; MB1 has a black hole at the left corner. Right pillow is much darker in MB1 |
| olive cushion | different | MB0: flat linen lumbar, about 53 x 27 cm. MB1: fat, near-square, pebbled like leather, about 58-69 x 35 cm. Card 50 x 30 |
| green blanket | slightly different | Same cloth type and fringe now. Forest green in MB0, lighter sage in MB1 (shade about L 19-34 / 25-37, less green) |
| bedding pattern | slightly different | Stripes at the foot and arches on top in both. Fluffy tufts in MB0, thin hard ridges in MB1. The big arch on the side is not visible from MB0 |
| tray | different | 30 cm in MB0. In MB1 it covers 192 px where a 30 x 20 tray covers 133: about +44% |
| nightstand vase | same | 29 x 13 / 31 x 15 cm; place within about 15 cm. A little yellower in MB1 |
| dish | different | MB0: straight wall, raw rim, 9.6 cm. MB1: footed white bowl, 11 cm |
| candlesticks | different | MB0: ribbed cup and ribbed round saucer. MB1: no ribs, squared cup, boat-shaped saucer. About 13-15 cm further right in MB1 |
| sill vase | slightly different | 17 x 28 / 17 x 30 cm, right size. About 45 cm nearer the bed wall in MB0; only a small shift in the MB0 picture |
| sun patches | slightly different | Same window shape at the same place in the niche. MB1 has slat lines, MB0 is one soft patch without them |
| wall tone | same | Colour distance 2-4 on plaster, 2-6 in the niche. MB1 as a whole is crisper and more contrasty (edge energy 33 against 20), which adds to the "other camera" feeling |

## Every product

| Picture | Product | Verdict | Reason |
| --- | --- | --- | --- |
| MB0 | wall plate | **must-fix** | Hangs flat, right size and braid. Sun ends in a vertical line through its centre while the wall on both sides is sunlit; hard grey shadow; black chips and a flat cut at the bottom |
| MB0 | olive cushion | **must-fix** | Right size and cloth. Sharp dark outline, straight bottom, no dent and almost no shadow on the duvet: it floats over the fold |
| MB0 | sconces | **must-fix** | Not the listing body (flared collar, bottom ring; listing: straight neck, button cap). Shadow of the back plate cut into the lamp as a ragged brown second disc |
| MB0 | basket | **must-fix** | Not the listing: coiled cord and smooth handles. Listing is plaited seagrass with rope handles. Stands well |
| MB0 | sill vase | minor | Right vase and size. Stepped edge, flat base with a black line, no shadow on the sill |
| MB0 | pillows | minor | Stepped edge at x2, bottoms cut straight, no pressure on the duvet |
| MB0 | green blanket | minor | Right cloth and colour. Upper edge against the duvet is a clean cut |
| MB0 | rack | pass | Stands well, light and shadow right. No product card, identity not checked |
| MB0 | tray | pass | 30 cm, right wood |
| MB0 | nightstand vase | pass | Right vase; faint pale edge at x2 |
| MB0 | dish | pass | Right dish, 9.6 cm for 8.5 (+13%), somewhat high |
| MB0 | candlesticks | minor | Right shape and ribs; saucer about 14-15 cm for 13. Dark, without the metal shine |
| MB0 | bedding | minor | Right tufts. A gap in the stripes at the foot |
| MB0 | blind | minor | Even honey; the listing is streaked brown and yellow |
| MB0 | floor lamp | minor | No product. Swirling weave, light outline round the shade and pole |
| MB1 | olive cushion | **must-fix** | Sits naturally, good light. Wrong shape, size (+15 to +35%) and material: pebbled leather look, the listing is flat linen 50 x 30 |
| MB1 | dish | **must-fix** | Another product: a footed round bowl, 11 cm (+29%) |
| MB1 | tray | **must-fix** | Right wood, stands well, about +44% too large |
| MB1 | candlesticks | **must-fix** | Listing ribs are gone, saucer is boat-shaped, cup squared. Good contact and light |
| MB1 | bedding | **must-fix** | Right pattern, wrong material: tufts look like cracks and hard ridges, melted at the front corner |
| MB1 | sill vase | **must-fix** | Right vase and size. Orange line all round, confirmed; reads as a cut-out against the window |
| MB1 | pouf | minor | Now matches the listing: one seam per side, flowers, medallion. Perspective right within about 30 px, 45 cm wide, height about 25-26 for 30 (-15%, on the limit). Light bits confirmed at the left edge and back corner. Contact line good |
| MB1 | wall plate | minor | Right size, angle and braid, soft shadow. The slat light stops at its edge instead of crossing it |
| MB1 | sconces | pass | Match the listing; best lamps of the two pictures. Card has no size |
| MB1 | basket | pass | Matches the listing, 33 cm for 38 (-13%) |
| MB1 | rack | pass | Stands well. No product card |
| MB1 | nightstand vase | minor | Right shape, 31 cm. Yellower, hard contact line, hardly any shadow on the tray |
| MB1 | pillows | minor | Lie well. Black wedge at the lower left corner |
| MB1 | green blanket | minor | Right cloth now. Lighter than the listing |
| MB1 | mustard throw | minor | Falls naturally. Wavy knit all over, the listing alternates openwork and plain panels; last tassels melted into a block |
| MB1 | blind | minor | As MB0 |
| MB1 | floor lamp | pass | No product. Best version of the lamp |

## Artefacts

| Picture | Type | Where |
| --- | --- | --- |
| mb1 | tone step | x 925-1110, y 140-180: edge of the warped MB0 wall. must-fix |
| mb1 | repeated texture | Fine dot pattern like leather on the plaster right of the bed (around x 1960-2600). Seen at x2, not at x1, not on a phone. Soften by code |
| mb0 + mb1 | smears | Brush-like streaks along the inner edge of the arch, small broken chips at its top; vertical streaks left of the bed in MB1. x2 only |
| mb1 | smears | Right side wall and corner (x 2620-2720): vertical streaks and an orange crack line. Visible at x1, at the frame edge |
| mb0 | seams | Faint vertical line right of the lamp (x about 2390, 1.8 lightness levels) and a faint cool step on the right wall (y about 1075). Below the visibility limit |
| mb1 | melted parts | Bench top and legs, floor under the bench, front duvet corner, last mustard tassels, bent little wood end above the arch |

## How it was measured

- Positions and sizes: the cameras of the house plan through `scripts/render/room_real/geo.py`, with points read by eye. Wall items about +-1.5 cm. Floor and table items about +-10%, their positions +-10 cm.
- Identity: listing photos of the exact variant where the card has one. The basket listing has only small photos; the cards of the sconces and the nightstand vase have no size.
- The rack and floor lamp have no product card.
- Listing photos were kept in scratch only and deleted.
