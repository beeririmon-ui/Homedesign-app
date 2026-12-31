# QA 4: boho bedroom, recheck of the 29 changes, 2026-12-31

**Bottom line:** 9 of the 10 must-fix options are closed. The linen blanket in MB0 stays a must-fix. Both views are ready with that one option left out. Two small new faults sit on default products: the corner of the avocado cushion in MB0 and dots on the magazine rack in MB1; both are $0 code work and should be cleaned before opening.

Rebuilt from `manifest--v2.json`, judged at x1 and x2 on light and dark neighbours, both views, against the listing photo of each variant. Options that did not change keep their qa3 verdict. Owner of the fixes: render-agent.

| View | Pass | Minor | Must-fix | Leave out |
| --- | --- | --- | --- | --- |
| MB0 | 21 | 15 | 1 | throw-cj-cotton-gauze-fringe-200x230-linen |
| MB1 | 28 | 14 | 0 | nothing |

## Changed options

| View | Slot | Product | Was | Now | What is seen |
| --- | --- | --- | --- | --- | --- |
| MB0 | throw | throw-cj-cotton-gauze-fringe-200x230-linen | must-fix | **must-fix** | fringe is whole and the big chips are gone, but the left shoulder over the nightstand now carries flat pale-yellow strips and a flat grey band without any weave (x 540-710, y 1055-1170), seen at x1 on every duvet; a loose chip stands beside the left corner on the light duvets (x 395-415, y 1310), and black nibbles are left at the pouf (x 2270-2310, y 1290-1350). Hardly seen on a phone |
| MB0 | bedding | bedding-cj-washed-linen-natural-set-natural-linen | minor | minor | a few leftover dashes of the old tufts above the blanket, x2. Looked at again: with the default pouf a pale strip with a hard lower edge (x 2310-2345, y 1380) and a thin red and white line (x 2340-2395, y 1380-1450) are left between duvet and pouf, x1 on a close look; not with the other two poufs |
| MB0 | bedding | bedding-cj-cotton-linen-gauze-cover-natural-220x240 | minor | minor | same few dashes; squares larger than in MB1. Looked at again: with the default pouf a pale strip with a hard lower edge (x 2310-2345, y 1380) and a thin red and white line (x 2340-2395, y 1380-1450) are left between duvet and pouf, x1 on a close look; not with the other two poufs |
| MB0 | throw | sofa-cover-cj-cotton-muslin-fringe-clay | minor | minor | outline clean on both sides, fringe whole; hair-thin pale line on the left shoulder at x2 |
| MB0 | cushions | cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-avocado-green-1pcs * | minor | minor | black-red line and brown corner gone. New: the lower right corner is a small torn lump with a grey-blue smudge beside it (x 1520-1552, y 895-932), and the lower edge is stepped. Slightly worse than v3 at x1, clear at x2, not on a phone. On the light pillowcases a thin dark red line is left under it (x 1240-1330, y 910), x2 |
| MB1 | bedding | bedding-cj-washed-linen-natural-set-natural-linen | must-fix | minor | crumbs round the blanket, the pouf and the bench blanket gone with all three blankets. A few tuft bits left at the lower hem and beside the bench leg (x 825-1085, y 1265-1390), x2 |
| MB1 | bedding | bedding-cj-cotton-linen-gauze-cover-natural-220x240 | must-fix | minor | same as the washed linen set |
| MB1 | throw | throw-cj-cotton-gauze-fringe-200x230-linen | must-fix | minor | stepped grey-green line gone, tone equals MB0 (L 60.8 against 62.8). Weave is flat in the sunlit part and the edge on the default duvet is a little dotted, x2 |
| MB1 | magazine-holder | magazine-holder * | minor | minor | new: about 15 black and white dots along the right post over the basket (x 2438-2456, y 1282-1314) and a doubled top edge, x2, a faint speckle at x1; v3 does not have them. As before: rope winding on the two lower side bars is missing. 33x36 cm for 33x34 |
| MB0 | candle-holders | candle-holders-cj-clay-low-pillar-9-5x7 | must-fix | pass | stands on the table in its shade, right shape and colour; about 9 cm for 9.5 |
| MB0 | nightstand-tray | nightstand-tray-aliexpress-acacia-wood-rectangular-tray-with-low-rim | must-fix | pass | black hole gone: whole wooden tray with a low rim, all three dishes stand on it. Soft dark smudge on the wall behind it at x2; about 25 cm for 25 |
| MB0 | planter | planter-zendrop-seagrass-belly-38x34 * | pass | pass | cut by the frame; picture unchanged, id is now the SKU sold |
| MB0 | pillowcases | pillowcases-cj-pure-linen-envelope-pair-48x74-light-khaki-pair | minor | pass | red wedge gone, shaded wood between the pillows with every cushion |
| MB0 | pillowcases | pillowcases-cj-linen-pair-coconut-button | minor | pass | red wedge gone; 3 buttons show, the 4th is behind the duvet: plausible |
| MB0 | throw | bedspread-cj-waffle-gauze-fringe-150x200-green * | pass | pass |  |
| MB0 | pouf | pouf-cj-moroccan-oiled-leather-cognac-45 * | minor | pass | pinholes gone, seams whole; fine grain in the sunlit panel at x2 only |
| MB0 | pouf | pouf-cj-rattan-vine-low-stool-a | must-fix | pass | honey now, close to the listing and to MB1; Lab 41, 13, 25 (was 34, 17, 31; listing 56, 18, 39 in bright light) |
| MB1 | curtains | pool-cj-linen-look-tassel-curtain | must-fix | pass | right panel goes down behind the bed; its far edge is soft at x2 |
| MB1 | candle-holders | candle-holders-cj-clay-low-pillar-9-5x7 | minor | pass | natural edge and foot, soft contact shade, matches MB0 |
| MB1 | planter | planter-zendrop-seagrass-belly-38x34 * | pass | pass | picture right for SKU 38x34; the dots along the rack are noted under the magazine holder |
| MB1 | planter | planter-aliexpress-tall-natural-seagrass-planter-basket-with-rope | must-fix | pass | seen from above into the opening, right weave, handles and clear liner, stands on the floor. Size ruling: keep 23x40, see facts. Bits of the default basket show through the rack beside it at x2 |
| MB1 | trinket-dish | trinket-dish-cj-reactive-glaze-oval-dish-9-suiyuan | new | pass | dark brown centre with a cream ring, as in the listing; stands on both trays; about 10.3 cm for 9.5 (+8%) |
| MB1 | throw | bedspread-cj-waffle-gauze-fringe-150x200-green * | pass | pass | clean on the light duvets too; a few brown bits under the front corner at x2 |
| MB1 | throw | sofa-cover-cj-cotton-muslin-fringe-clay | minor | pass | tone equals MB0 now (L 28.5 against 30.7, same hue); clean outline |
| MB1 | cushions | cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-avocado-green-1pcs * | minor | pass | red-brown outline, white gap and black dots gone; reads as plain green linen on both light pillowcases. Edge a little stepped at x2 |
| MB1 | bench-throw | bench-throw-cj-openwork-knit-fringe-throw * | pass | pass | a few crumbs along its top edge on the light duvets, x2 (x 545-600, y 1130-1145) |
| MB1 | bench-throw | throw-cj-waffle-blanket-200x230-beige | must-fix | pass | pale beige now: Lab 59, 7, 12 against 59, 7, 11 measured on the bed in the listing photo |
| MB1 | pouf | pouf-cj-cotton-knit-ball-cover | minor | pass | sun patch reads natural: from the window side, in line with the sun on the floor and as strong as on the default pouf, the knit stays visible in it. Soft contact |
| MB1 | pouf | pouf-cj-rattan-vine-low-stool-a | minor | pass | sun patch reads natural on the seat and the side; honey colour. 37 cm for 38 |

`*` marks the default.

## Rulings

- **Tall basket, size:** keep the 23x40 on the card. Own measurement with the house camera: about 22.5 wide at the rim and 36 high (-2% and -10%), inside the +-12% for floor items. On the same scale the default basket reads 34-37 for a true 38, so the two baskets are right next to each other. The next size down, 21x35, fits these numbers about as well, so the picture does not prove 23x40, but nothing contradicts it. A buyer would not be misled.
- **Sun patch on the two MB1 poufs:** a buyer would not notice anything false. Side, height, warmth and soft edge agree with the sun on the floor and on the default pouf. Only on a very close look the right edge of the patch runs straight over the round knit pouf.
- **Default state against v3:** MB1 at x1: same picture, cushion outline cleaner than v3; faint speckle on the rack at x2. MB0 at x1: same picture except the cushion, whose lower right corner and lower edge are a little worse than v3. Nothing else differs in a way that can be seen.
- **Oval glazed dish:** MB1 pass. MB0 stays minor: only the cream shows, no dark centre. At the low camera there the front rim hides most of the inside, so it is possible, but the two views do not look like the same glaze and a buyer may expect a cream inside.

## What to fix, in order

1. MB0 avocado cushion: lower edge and right corner back from v3, inside the new alpha (code, default product).
2. MB1 magazine rack: remove the dots along the right post and the doubled top edge, v3 pixels are clean (code, default product).
3. MB0 linen blanket: left shoulder, loose chip and black nibbles (redraw the shoulder, the code repair did not hold).
4. MB0 light duvets: strip beside the default pouf (code).

## Combinations

| Pair | Checked | Result |
| --- | --- | --- |
| cushion x pillowcase | 12 | colour never bleeds; MB1 holds on both light pairs. MB0 wedge gone; avocado leaves a thin dark red line under it on the light pairs, x2 |
| tray x dish | 12 | all hold, also the new oval dish in MB1. MB1 low tray keeps its soft dark patch at x2 |
| blanket x bedding | 18 | MB1 holds. MB0: linen blanket fails on every duvet; light duvets leave a hard strip beside the default pouf |
| bench blanket x bedding | 6 | holds; a few crumbs above the ochre blanket on light duvets, x2 |
| tall basket x magazine holder | 1 | holds; bits of the default basket show inside the rack, x2 |

## Facts

- **Seagrass basket:** closed: id and SKU are 38x34 in manifest--v2. The site selection must use the new id. Owner: manager / frontend-dev.
- **Default sconce:** no product size on the card, package 15x15x15 cm, drawn at about 19-20 cm. Ask the seller. Owner: sourcing-agent.
- **One view only:** linen blanket: left out in MB0, kept in MB1, so a shopper loses it when changing view.

## MB0: carried over from qa3

| Slot | Product | Verdict | Reason |
| --- | --- | --- | --- |
| bedding | bedding-aliexpress-boho-3d-tufted-cut-500672-us-queen-size-3-pcs * | pass | fluffy cords a little flat; small dark-blue chip at the right edge by the pouf, x2 |
| curtains | curtains-aliexpress-natural-reed-roller-blind * | minor | even honey colour, the listing is streaked brown and yellow (known) |
| curtains | curtains-decorel-bamboo-roll-pecan | minor | still shows the cords and lines of the reed blind; hardly differs from the default. MB1 shows the slatted product well |
| curtains | pool-cj-linen-look-tassel-curtain | pass | hangs from above the frame, tassels whole |
| framed-art | wall-decor-cj-braided-corn-husk-round-40 * | pass |  |
| framed-art | wall-decor-cj-water-hyacinth-round-38 | minor | braid finer than the listing and than MB1; sun patch hardly crosses it |
| framed-art | framed-art-cj-straw-woven-wall-plates-set4-room | minor | right four plates and layout; sun patch weak on them |
| bedside-sconces | wall-sconce-aliexpress-rattan-bamboo-wall-lamp-671943 * | minor | right lamp. Shade drawn about 19-20 cm; the card has no size and its package is 15x15x15 cm: size to be confirmed |
| bedside-sconces | kitchen-sconce-aliexpress-plug-wall-sconce-handcrafted-159685 | pass | 19.5 cm for 20; black cord gland is there |
| bedside-sconces | wall-sconce-aliexpress-handwoven-rattan-wall-lamp-915640 | pass | right shade now; 15.3 cm for 17 (-10%) |
| sill-vase | vase-cj-coarse-sand-white-tall * | pass |  |
| sill-vase | vase-cj-textured-white-stoneware | minor | hardly any contact shadow, relief softer than the listing |
| candle-holders | candle-holders-aliexpress-ridged-chamberstick-swan-handle-bronze * | pass |  |
| candle-holders | candle-holders-cj-terracotta-spiral-disc-12-brick-red | minor | stepped edge at x2, thin shadow; colour right |
| nightstand-tray | nightstand-tray-aliexpress-acacia-rounded-rect-tray-30x20-454644-30 * | pass |  |
| nightstand-vase | vase-aliexpress-vintage-distressed-clay-vase-589009 * | pass |  |
| trinket-dish | trinket-dish-aliexpress-retro-raw-rim-dish-8-5-1pcs-style-b * | pass |  |
| trinket-dish | trinket-dish-cj-dark-wood-footed-13-round | minor | front feet stand on the rim of the tray; black specks at the right at x2 |
| trinket-dish | trinket-dish-cj-reactive-glaze-oval-dish-9-suiyuan | minor | reads as a bowl full of cream; the listing has a cream ring round a dark brown centre. Strong glint |
| pillowcases | pillowcases-aliexpress-french-flax-linen-envelope-50x70-rust-red-1pcs * | pass | warmer than the listing in the sun, right in the shade |
| cushions | cushions-cj-washed-cotton-frayed-rust-orange | minor | more orange than the listing; fringe on the right side is a flat strip; about 57 cm for 50 (+14%) |
| cushions | cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-linen-1pcs-30x50 | pass |  |
| cushions | cushions-cj-woven-jute-band-45-middle-linen-45x45 | minor | right band and weave; short flat strip on the duvet at the lower right, x2 |
| pouf | pouf-cj-cotton-knit-ball-cover | pass | about 47 cm for 50 |

## MB1: carried over from qa3

| Slot | Product | Verdict | Reason |
| --- | --- | --- | --- |
| bedding | bedding-aliexpress-boho-3d-tufted-cut-500672-us-queen-size-3-pcs * | pass |  |
| curtains | curtains-aliexpress-natural-reed-roller-blind * | minor | even honey colour, the listing is streaked brown and yellow (known) |
| curtains | curtains-decorel-bamboo-roll-pecan | minor | the open left sash still shows the old reed blind |
| framed-art | wall-decor-cj-braided-corn-husk-round-40 * | pass |  |
| framed-art | wall-decor-cj-water-hyacinth-round-38 | minor | the 15% widening is fine: correct ellipse, 38 cm. Even light, the window bar stops at the plate |
| framed-art | framed-art-cj-straw-woven-wall-plates-set4-room | minor | right four plates and layout; sun patch weak on them |
| bedside-sconces | wall-sconce-aliexpress-rattan-bamboo-wall-lamp-671943 * | minor | right lamp; no product size on the card, drawn about 19-20 cm: size to be confirmed |
| bedside-sconces | kitchen-sconce-aliexpress-plug-wall-sconce-handcrafted-159685 | pass | 19-20 cm for 20 |
| bedside-sconces | wall-sconce-aliexpress-handwoven-rattan-wall-lamp-915640 | pass | right shade; about 15 cm for 17 (-10%) |
| sill-vase | vase-cj-coarse-sand-white-tall * | pass | thin pale line on the left at x2 |
| sill-vase | vase-cj-textured-white-stoneware | minor | slightly stepped edge at x2 |
| candle-holders | candle-holders-aliexpress-ridged-chamberstick-swan-handle-bronze * | pass |  |
| candle-holders | candle-holders-cj-terracotta-spiral-disc-12-brick-red | minor | a little more orange than the listing |
| nightstand-tray | nightstand-tray-aliexpress-acacia-rounded-rect-tray-30x20-454644-30 * | pass |  |
| nightstand-tray | nightstand-tray-aliexpress-acacia-wood-rectangular-tray-with-low-rim | minor | black patch behind and right of the dish at x2; on a phone it reads as a dark tray. About 28 cm for 25 (+12%) |
| nightstand-vase | vase-aliexpress-vintage-distressed-clay-vase-589009 * | pass |  |
| trinket-dish | trinket-dish-aliexpress-retro-raw-rim-dish-8-5-1pcs-style-b * | pass |  |
| trinket-dish | trinket-dish-cj-dark-wood-footed-13-round | minor | small pale squiggle at the foot of the vase, x2 |
| pillowcases | pillowcases-aliexpress-french-flax-linen-envelope-50x70-rust-red-1pcs * | pass |  |
| pillowcases | pillowcases-cj-pure-linen-envelope-pair-48x74-light-khaki-pair | pass |  |
| pillowcases | pillowcases-cj-linen-pair-coconut-button | pass | four buttons on the right pillow; the added one is even in size, line and light |
| cushions | cushions-cj-woven-jute-band-45-middle-linen-45x45 | pass |  |
| cushions | cushions-cj-washed-cotton-frayed-rust-orange | minor | full fringe but squarer and more upright than in MB0, 46 cm; old cushion's outline faint on the red pillow |
| cushions | cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-linen-1pcs-30x50 | pass |  |
| bench-throw | bench-throw-aliexpress-muslin-6-layer-beige-130x150-556353-beige-200x230 | pass |  |
| pouf | pouf-cj-moroccan-oiled-leather-cognac-45 * | pass |  |
