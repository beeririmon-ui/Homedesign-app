# QA recheck: boho bedroom v2, 2026-12-31

**Bottom line:** a big step forward, but neither picture is ready as the base yet. Of the 13 must-fixes, 11 are closed and 2 are partly open. Five must-fixes are left: four can be done by code, one needs a small redraw.

| Picture | Ready | Why |
| --- | --- | --- |
| MB0 | no | Two faults left, both possible by code: the pouf is too dark and red, and the lamp pole changes colour halfway |
| MB1 | no | Three faults left: the blanket is no longer green (code), the front bed corner is unfinished (small redraw), the sill vase has a smudged outline (code) |

## Must-fix, most visible on a phone first

| # | Picture | What | Measured | Seen at | Fix |
| --- | --- | --- | --- | --- | --- |
| 1 | MB1 | Green blanket is not green | Shade L 15, a +0.6, hue 85; MB0 L 20, a -4.6, hue 114; listing SKU photo L 26, a -5, hue about 108. In the sun a +1.0 against -3.4 | phone: olive-charcoal in one view, forest green in the other | **code.** Blanket mask only: a about -5, shade L about +4, until hue is 105-115. No redraw |
| 2 | MB0 | Pouf front is dark red-brown, not cognac | Front L 12-14, chroma 16, hue 37; the shaded side in MB1 L 18-24, chroma 23-27, hue 51. The top agrees where lit (L 39 / 38) | phone: looks like another pouf | **code.** Front mask: L about +8, hue towards 50, soft gradient to the floor. In the same step clean the pale outline at the right edge (x 2690, y 1480-1530) |
| 3 | MB1 | Front corner of the bed is unfinished | x 960-1380, y 1390-1530: three flat pink ribbons instead of tufts, cloth without a hem, blurred red bed leg | x1; at the lower edge on a phone | **one small redraw in the room.** Corner only, with the finished tufts beside it and the listing photo; bed leg in the brown of the headboard |
| 4 | MB0 | Floor lamp pole in two colours | L 52 to 69 between y 930 and 970, colour from pink to yellow wood. New: the old picture was even there (49-52). The wall right of it also has a faint step of 1.9 L at y 955 | x1; weak on a phone | **code.** Match the lower part to the upper one down to the pouf, same for the wall patch |
| 5 | MB1 | Sill vase outline smeared | Edge 5-6 px wide, was 2; white blot at the left of the rim | x2, soft at x1; not on a phone. Must-fix because it is a sold product that reads as cut out | **code.** Take the vase edge again from mb1.png, 2 px inside the orange line, with a soft edge of 1-1.5 px; keep the filled window behind it |

Owner of all five: render-agent.

**Product data, not the picture.** The cushion card marks SKU pea-green (pale sage) as the one in the room, but the picture shows the avocado-green SKU 12000048653852253. The selection says 'olive green'. Set the card to avocado-green, otherwise the shop sells another colour than shown. Owner: sourcing-agent

## Nice to have (does not block)

- MB1: room corner right (x 2625-2640, y 130-400), thin orange crack with black chips. x1, at the very edge of the frame
- MB0: bedding tufts are flat combed cords, a little flatter than before the fix; fluffy in MB1 and in the listing. x1-x2
- Pouf: 12-19 cm and about 25-30 degrees different between the views
- MB0: plate shadow has a hard scalloped edge on the right. x2
- Both: short brush streaks and small dark chips along the inner arch edge. x2
- MB0: lamp shade weave swirls; MB1 is regular. No product
- MB0: right pillow has a vertical piped seam near its right end that MB1 does not show
- MB0: nightstand darker than in MB1 (L 9 against 20)
- MB0: reed visible through the sash and blind roll lower than in MB1 (unchanged)
- MB1: rack lacks the rope wrapping on the lower side bars of the listing

## The 13 earlier must-fixes

| # | Fault | State | Measured |
| --- | --- | --- | --- |
| 1 | One floor layout | closed | Pouf is now in MB0, rack is not, basket is cut by the right edge. Basket edge at x 2645 where MB1 projects 2675 (about 5 cm). Pouf centre: MB0 (0.69, 18.72), MB1 (0.68, 18.55) +-0.05: 12-19 cm apart, and turned about 25-30 degrees differently |
| 2 | Mustard throw | closed | Only on the bench, folded, with the openwork and plain bands of the listing and separate tassels. Bed carries only the green blanket in both |
| 3 | Olive cushion | closed | Same cushion in both: 50-53 cm wide in MB0, 47-50 x 31-33 cm in MB1 (card 50 x 30). Linen, bottom sinks into the duvet, same sun patch. Colour note: see data_check |
| 4 | Wall plate split | closed | No vertical split. 41 x 42 cm in MB0, 41 x 41 in MB1 (card 40), centre within 1 cm. The slanted bar of the window crosses plate and wall in one line in both |
| 5 | Bedding and bench in MB1 | partly open | Tufts on top, side and foot are fluffy now; bench and floor under it are solid. The front corner of the duvet (x 960-1380, y 1390-1530) is still melted: flat pink ribbons, no hem, red bed leg |
| 6 | Sconces in MB0 | closed | Straight wooden neck, button cap, open weave, one round back plate: matches the listing and MB1 |
| 7 | Basket in MB0 | closed | Plaited seagrass, fold line and rope handles as in the listing |
| 8 | Nightstand in MB1 | closed | Rounded corners, one drawer, open shelf, both tables. Same shape as MB0 |
| 9 | Sill vase outline in MB1 | partly open | Orange line is gone, but the edge is now smeared: the light-to-dark step grew from 2 to 5-6 px, with a white blot at the left of the rim. The rest of the window is sharp |
| 10 | Tray and dish in MB1 | closed | Tray 106 px where 123 is computed: about 26 cm (-14%, within limit). Dish straight-walled with brown rim, 7.6 cm (-11%) |
| 11 | Candlesticks in MB1 | closed | Ribbed cup, round ribbed saucer, scroll handle. Saucer 13.7 cm (+5%), place within about 5 cm of MB0 |
| 12 | Black wedge at pillow | closed | Gone; pillow corner is whole and rests on the sheet |
| 13 | Tone step above left lamp | closed | Was a jump of L 37 to 53 within one 10 px sample; now a slope of 48 to 59 over about 55 px. Reads as beam shadow. A faint line at the room corner (x 930-1010, y 170) is left at x1 |

## View against view

| Item | Verdict | MB0 / MB1 |
| --- | --- | --- |
| pouf | slightly different | Same product and size (about 43 cm). 12-19 cm apart, turned 25-30 degrees. Front too dark in MB0 (must-fix) |
| green blanket | different | Same cloth and fringe. Green in MB0, olive-charcoal in MB1 (must-fix) |
| bench and mustard throw | same | Only in MB1; just below the MB0 picture, which is correct |
| olive cushion | same | Same shape, colour (sun L 52 / 51, b 30 / 29) and sun patch. Looks shorter in MB1 because of the angle |
| pillows | same | Same pair, place and light; one seam extra in MB0 |
| wall plate | same | Size, place, honey colour and light bar agree |
| sun patches in the niche | same | Same slatted patch at the same place in both |
| headboard light | same | Sun now lies on the same parts in both |
| sconces | same | Same lamp body. Globe a little redder in MB0 (a 17 against 9) |
| nightstands | same | Rounded in both. Darker in MB0 |
| candlesticks | same | Same shape, within about 5 cm |
| tray | slightly different | 30 cm / 26 cm, both within 15% |
| dish | slightly different | 9.4 / 7.6 cm (card 8.5), both within 15%, same shape |
| nightstand vase | same | 28 cm high, 13 cm wide in both; colour L 58 / 59 |
| basket | same | Within about 5 cm; 35 cm wide, 33 high in MB1 (card 38 x 34) |
| rack | same | Only in MB1, as decided |
| bedding | slightly different | Same pattern. Flat cords in MB0, fluffy in MB1 |
| sill vase | slightly different | As before; outline smeared in MB1 |
| floor lamp | slightly different | Base about 10 cm apart; pole in two colours in MB0 |
| wall tone | same | Right of the arch L 58 / 57 with the same colour; niche L 42 / 40. Low right wall is 9 L darker in MB0 |
| sharpness | closer | Edge energy 1.53 / 1.74 (was 1.67 / 2.27): the 'other camera' feeling is nearly gone |

## Light

One low sun from the window side, slatted patches, shadows to the right in both. All standing and lying products have contact. The pictures now read as one photographed room apart from the five faults above.

## How it was measured

coordinates in 2720x1530 pixels, read by eye. Wall items about +-1.5 cm, floor and table items +-10%, their positions +-10 cm. Colours are CIE Lab (L lightness, a green-red, b blue-yellow). Positions through `scripts/render/room_real/geo.py`. Product colours against the listing photo of the exact SKU. Listing photos were kept in scratch only and are deleted. The maker's report was read after the first full look and the position measurements, but before the colour and edge measurements.
