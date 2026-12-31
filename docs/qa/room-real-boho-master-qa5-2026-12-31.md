# QA 5: boho bedroom, short recheck of manifest--v3, 2026-12-31

**Bottom line:** no must-fix is left. MB0 and MB1 are both ready with nothing left out. The linen blanket in MB0 can go back in. The small marks left are on non-default states and do not block.

Rebuilt from `manifest--v3.json`; only what changed since v2 was looked at, at x1 and x2. All other options keep their qa3 or qa4 verdict (full list in the JSON).

| View | Ready | Pass | Minor | Must-fix | Leave out |
| --- | --- | --- | --- | --- | --- |
| MB0 | yes | 21 | 16 | 0 | nothing |
| MB1 | yes | 28 | 14 | 0 | nothing |

**Default state against v3 at x1:** same picture in both views; the avocado cushion outline is cleaner than v3.

## Rechecked options (* = default)

| View | Slot | Product | Was | Now | What is seen |
| --- | --- | --- | --- | --- | --- |
| MB0 | cushions | cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-avocado-green-1pcs * | minor | pass | lump, smudge and steps gone; lower edge and right corner clean on red and on both light pillowcases, equal to the v3 picture. Contact shade at the lower right a little dark on light pillowcases, natural. Red dash under it on the light duvets belongs to the duvet layers, see bedding |
| MB0 | cushions | cushions-cj-washed-cotton-frayed-rust-orange | minor | minor | as before: more orange than the listing, flat fringe on the right, about 57 cm for 50 (+14%). On the default duvet a few hard pale steps are left at the lower right (x 1525-1560, y 908-925), small at x1, clear at x2; not on the light duvets |
| MB0 | cushions | cushions-cj-woven-jute-band-45-middle-linen-45x45 | minor | minor | right band and weave. On the default duvet hard pale steps at the lower right (x 1525-1560, y 905-925), small at x1, clear at x2, a little worse than the flat strip of v2; also a few white steps at the lower left (x 1240-1265, y 910) |
| MB0 | cushions | cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-linen-1pcs-30x50 | pass | minor | new with the v3 plate: short white dash on its lower edge (x 1435-1450, y 912), just seen at x1. As before a faint square smudge at the right corner and, on light duvets, a flat patch and a red dash under it, x2 |
| MB0 | pillowcases | pillowcases-cj-pure-linen-envelope-pair-48x74-light-khaki-pair | pass | pass | ends cleanly under the cushion, no red line on the default duvet |
| MB0 | pillowcases | pillowcases-cj-linen-pair-coconut-button | pass | pass | ends cleanly under the cushion, no red line on the default duvet; 3 buttons show, the 4th is behind the duvet: plausible |
| MB0 | pouf | pouf-cj-moroccan-oiled-leather-cognac-45 * | pass | pass | seams and sunlit panel whole, clean against all three duvets and blankets |
| MB0 | throw | bedspread-cj-waffle-gauze-fringe-150x200-green * | pass | pass | picture unchanged; a few brown bits under the fringe on the light duvets at x2, as before |
| MB0 | throw | throw-cj-cotton-gauze-fringe-200x230-linen | must-fix | minor | usable now: weave runs to the edge, fringe whole left and right, strips, loose chip and nibbles gone on all three duvets. Colour equals MB1 (sun L 80, a 6, b 24 against 83, 5, 24; shade 59, 8, 21 against 52, 8, 21) and is near the listing, slightly warmer (a 6-8 against 2-3) as the room light is. Left at x2: flat middle of the lower fringe (x 1220-1700), olive specks under it and a thin dark dotted line along the top edge on the default duvet |
| MB0 | bedding | bedding-cj-washed-linen-natural-set-natural-linen | minor | minor | strip and red and white line beside the pouf gone, the duvet runs on to the leather with all three blankets. New finding, also there in v2: a thin dark red and white dash baked into this duvet right under the avocado cushion (x 1262-1345, y 911-917) with every pillowcase, faint at x1, clear at x2. A few dashes of old tufts above the blanket, x2 |
| MB0 | bedding | bedding-cj-cotton-linen-gauze-cover-natural-220x240 | minor | minor | strip and red and white line beside the pouf gone, the duvet runs on to the leather with all three blankets. New finding, also there in v2: a thin dark red and white dash baked into this duvet right under the avocado cushion (x 1262-1345, y 911-917) with every pillowcase, faint at x1, clear at x2. A few dashes of old tufts above the blanket, x2; squares larger than in MB1 |
| MB1 | magazine-holder | magazine-holder * | minor | minor | dots and doubled top edge gone, equal to the v3 picture. Only the old point is left: rope winding on the two lower side bars is missing. 33x36 cm for 33x34 |
| MB1 | planter | planter-zendrop-seagrass-belly-38x34 * | pass | pass | clean along the rack, equal to the v3 picture |
| MB1 | planter | planter-aliexpress-tall-natural-seagrass-planter-basket-with-rope | pass | pass | as before; the gap in the rack is open now and shows floor and wall, no bits of the default basket. Post edge a little dotted against the floor at x2 |

## Optional clean-up (render-agent, code, $0)

- optional, code, $0: MB0 light duvets, red and white dash under the cushion (in both bedding files, x 1262-1345, y 911-917)
- optional, code, $0: MB0 plate, pale steps at the duvet edge under jute, rust and linen cushions (x 1435-1450 and 1525-1560, y 905-925)

Still open from before: the default sconce has no product size on its card (sourcing-agent).

Listing photos were kept in scratch only and are deleted.
