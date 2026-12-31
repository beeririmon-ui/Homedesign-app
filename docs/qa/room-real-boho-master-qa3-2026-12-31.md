# QA 3: boho bedroom, finished with all wheels, 2026-12-31

**Bottom line:** both views are ready for the site once the must-fix options are left out: 4 in MB0 and 6 in MB1. The base is ready and all five open faults are closed. No default product fails, but two defaults need a $0 code clean-up before opening: the pinholes in the MB0 pouf and the outline of the MB1 avocado cushion.

Rebuilt from the delivered files; judged at x1, x2 and phone size against the listing photo of each variant. Sizes are estimates, about +-8% (floor items +-12%). Owner of the picture fixes: render-agent.

| View | Pass | Minor | Must-fix | Ready |
| --- | --- | --- | --- | --- |
| MB0 | 15 | 18 | 4 | yes, without the must-fix options |
| MB1 | 19 | 16 | 6 | yes, without the must-fix options |

## Must-fix options

| View | Slot | Product | What is wrong | Code or redraw | How |
| --- | --- | --- | --- | --- | --- |
| MB0 | candle-holders | candle-holders-cj-clay-low-pillar-9-5x7 | hard stepped outline, flat base and no contact shadow: at x1 the pair looks pasted on, and it is lighter than everything around it. On a phone it only looks weak | redraw | draw the pair again on this nightstand in its shade; a shadow added by code is against room-wheel chapter 0 |
| MB0 | nightstand-tray | nightstand-tray-aliexpress-acacia-wood-rectangular-tray-with-low-rim | black hole in the tray under the dish: the dish seems to hover on a black block. Seen at x1 and as a dark block on a phone, with all three dishes | code | fill the tray top with its own wood and keep only a short soft shadow under the dish; if the wood does not hold up, redraw |
| MB0 | throw | throw-cj-cotton-gauze-fringe-200x230-linen | torn outline: grey bits in the fringe and black and green chips on the right edge beside nightstand and pouf (x 2150-2330, y 1150-1390). Chips seen on a phone | code | use the clean alpha edge of the green blanket (same shape) and clear the old colour from the outer 2-3 px; redraw the fringe if that fails |
| MB0 | pouf | pouf-cj-rattan-vine-low-stool-a | burnt orange and glossy, while the listing and MB1 are honey and the basket beside it is neutral beige. Reads as another colour on a phone | code | lower the colour strength about 25-30% and lift the shaded side (mean L 34, MB1 41) |
| MB1 | bedding | bedding-cj-washed-linen-natural-set-natural-linen | crumbs of the default duvet's tufts are left along the whole edge of the blanket and by the bench (e.g. x 1250-1390, y 940-1000 and x 1150-1300, y 1290-1480). Seen on a phone, with every blanket | code | let the new duvet run 10-15 px further under the blanket and cover the old tufts |
| MB1 | bedding | bedding-cj-cotton-linen-gauze-cover-natural-220x240 | same crumbs as the washed linen set | code | same fix |
| MB1 | curtains | pool-cj-linen-look-tassel-curtain | lower right part of the right-hand panel dissolves into the wall above the bed instead of going behind it (x 700-790, y 860-910). Visible at x1, faint on a phone | code | carry the panel down behind the bed; if the drawing has no cloth there, redraw that corner |
| MB1 | planter | planter-aliexpress-tall-natural-seagrass-planter-basket-with-rope | wrong angle: drawn straight from the front as in the studio photo, with a flat top line. The camera is 65 cm above its rim and must see into it, as it does with the default basket beside the same wall. Also bright specks along the rack | redraw | redraw in the room seen from above; clean the specks along the rack in code |
| MB1 | throw | throw-cj-cotton-gauze-fringe-200x230-linen | grey-green stepped line along the whole right edge and the fringe, x1. Also darker and pinker than MB0 and the cream listing (L 55 against 62 in MB0) | code | same, and bring the tone to MB0 |
| MB1 | bench-throw | throw-cj-waffle-blanket-200x230-beige | salmon pink. Listing: L 68, a 6, b 9 (pale beige); picture: L 54, a 12, b 15, colour almost twice as strong. The other beige blanket in the same light is only 1.45 times stronger than its listing | code | lower a to about 8 and b to about 12, L up about 5 |

**One view only:** left out in one view but kept in the other, so a shopper loses them when changing view: washed linen set, gauze duvet, tassel curtain (MB0 only); clay holders, low tray, rattan stool (MB1 only). The oval glazed dish exists in MB0 only.

## Base: the five must-fixes

| View | Issue | State | Detail |
| --- | --- | --- | --- |
| MB1 | green blanket not green | closed | shade L 18.6, a -3.6, b 7.8 (MB0: 20.3, -3.7, 8.3); sun a -5.6 (MB0 -3.8) |
| MB0 | pouf front dark red-brown | closed | front L 21.6-22.8, hue 49; was L 16-19, hue 38. Pale outline on the right gone. A slightly brighter orange cloud is left under the top seam |
| MB1 | front bed corner unfinished | closed | fluffy rows, stitched hem, brown wooden leg |
| MB0 | lamp pole in two colours | closed | one gradual change, L 50 to 46 between y 930 and 1040, no jump |
| MB1 | sill vase outline smeared | closed | sharp again; a thin pale line on the left is left at x2 |

## Facts

- **Seagrass basket:** 34-37 wide at the belly. Height 26 to 33: the lower value corrects for looking down into the rim, the higher counts the whole body on screen. width fits SKU 38x34 (1775329665785880587) within 3-11%, and is 18-24% too small for 45x36 (1802719464228282376). Sell 38x34. The next size down, 36x32 (1775329665785880585), fits the width at least as well. The product id in manifest and selection still ends in d45-h36; the card already marks d38-h34 as in the room. Owner: sourcing-agent / manager.
- **Default sconce:** no product size on the card, package 15x15x15 cm, drawn at about 19-20 cm. Ask the seller. Owner: sourcing-agent.

## Combinations: 58 checked

| Pair | Checked | Result |
| --- | --- | --- |
| cushion x pillowcase | 24 | colour never bleeds. Two weak pairs: MB1 avocado cushion on khaki and on coconut (red-brown outline). MB0 light pairs show the dark red wedge between the pillows |
| tray x dish | 10 | fails: MB0 low tray with all three dishes (black hole). MB1 low tray: black patch at x2 only |
| blanket x bedding | 12 | light duvets in MB1 keep tuft crumbs with all three blankets. Linen blanket stays readable on both light duvets. MB0 holds, apart from the linen blanket's own chips |
| bench blanket x blanket x bedding | 6 | holds; the only fault is the waffle blanket's own colour |
| curtain x sill vase | 6 | holds |

## MB0: every option

`*` marks the default.

| Slot | Product | Verdict | Reason |
| --- | --- | --- | --- |
| bedding | bedding-aliexpress-boho-3d-tufted-cut-500672-us-queen-size-3-pcs * | pass | fluffy cords a little flat; small dark-blue chip at the right edge by the pouf, x2 |
| bedding | bedding-cj-washed-linen-natural-set-natural-linen | minor | a few leftover dashes of the old tufts above the blanket, x2 |
| bedding | bedding-cj-cotton-linen-gauze-cover-natural-220x240 | minor | same few dashes; squares larger than in MB1 |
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
| candle-holders | candle-holders-cj-clay-low-pillar-9-5x7 | **must-fix** | hard stepped outline, flat base and no contact shadow: at x1 the pair looks pasted on, and it is lighter than everything around it. On a phone it only looks weak |
| candle-holders | candle-holders-cj-terracotta-spiral-disc-12-brick-red | minor | stepped edge at x2, thin shadow; colour right |
| nightstand-tray | nightstand-tray-aliexpress-acacia-rounded-rect-tray-30x20-454644-30 * | pass |  |
| nightstand-tray | nightstand-tray-aliexpress-acacia-wood-rectangular-tray-with-low-rim | **must-fix** | black hole in the tray under the dish: the dish seems to hover on a black block. Seen at x1 and as a dark block on a phone, with all three dishes |
| planter | planter-zendrop-seagrass-belly-38x34-d45-h36 * | pass | cut by the frame |
| nightstand-vase | vase-aliexpress-vintage-distressed-clay-vase-589009 * | pass |  |
| trinket-dish | trinket-dish-aliexpress-retro-raw-rim-dish-8-5-1pcs-style-b * | pass |  |
| trinket-dish | trinket-dish-cj-dark-wood-footed-13-round | minor | front feet stand on the rim of the tray; black specks at the right at x2 |
| trinket-dish | trinket-dish-cj-reactive-glaze-oval-dish-9-suiyuan | minor | reads as a bowl full of cream; the listing has a cream ring round a dark brown centre. Strong glint |
| pillowcases | pillowcases-aliexpress-french-flax-linen-envelope-50x70-rust-red-1pcs * | pass | warmer than the listing in the sun, right in the shade |
| pillowcases | pillowcases-cj-pure-linen-envelope-pair-48x74-light-khaki-pair | minor | dark red wedge between the pillows (x 1370-1385, y 765-800), left from the red pair; x1 |
| pillowcases | pillowcases-cj-linen-pair-coconut-button | minor | same red wedge; 3 buttons show, the 4th is behind the duvet: plausible |
| throw | bedspread-cj-waffle-gauze-fringe-150x200-green * | pass |  |
| throw | sofa-cover-cj-cotton-muslin-fringe-clay | minor | fringe lumpy with pale bits in the sunlit part, x2 |
| throw | throw-cj-cotton-gauze-fringe-200x230-linen | **must-fix** | torn outline: grey bits in the fringe and black and green chips on the right edge beside nightstand and pouf (x 2150-2330, y 1150-1390). Chips seen on a phone |
| cushions | cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-avocado-green-1pcs * | minor | torn black-red line of 1-3 px under the lower edge, x1; brown corner on the light pillowcases |
| cushions | cushions-cj-washed-cotton-frayed-rust-orange | minor | more orange than the listing; fringe on the right side is a flat strip; about 57 cm for 50 (+14%) |
| cushions | cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-linen-1pcs-30x50 | pass |  |
| cushions | cushions-cj-woven-jute-band-45-middle-linen-45x45 | minor | right band and weave; short flat strip on the duvet at the lower right, x2 |
| pouf | pouf-cj-moroccan-oiled-leather-cognac-45 * | minor | about 80 pinholes in the cut-out show as dotted black lines on the white seams, top left (x 2270-2345, y 1250-1305). x2, not on a phone; the approved v3 picture does not have them |
| pouf | pouf-cj-cotton-knit-ball-cover | pass | about 47 cm for 50 |
| pouf | pouf-cj-rattan-vine-low-stool-a | **must-fix** | burnt orange and glossy, while the listing and MB1 are honey and the basket beside it is neutral beige. Reads as another colour on a phone |

## MB1: every option

`*` marks the default.

| Slot | Product | Verdict | Reason |
| --- | --- | --- | --- |
| bedding | bedding-aliexpress-boho-3d-tufted-cut-500672-us-queen-size-3-pcs * | pass |  |
| bedding | bedding-cj-washed-linen-natural-set-natural-linen | **must-fix** | crumbs of the default duvet's tufts are left along the whole edge of the blanket and by the bench (e.g. x 1250-1390, y 940-1000 and x 1150-1300, y 1290-1480). Seen on a phone, with every blanket |
| bedding | bedding-cj-cotton-linen-gauze-cover-natural-220x240 | **must-fix** | same crumbs as the washed linen set |
| curtains | curtains-aliexpress-natural-reed-roller-blind * | minor | same colour note |
| curtains | curtains-decorel-bamboo-roll-pecan | minor | the open left sash still shows the old reed blind |
| curtains | pool-cj-linen-look-tassel-curtain | **must-fix** | lower right part of the right-hand panel dissolves into the wall above the bed instead of going behind it (x 700-790, y 860-910). Visible at x1, faint on a phone |
| framed-art | wall-decor-cj-braided-corn-husk-round-40 * | pass |  |
| framed-art | wall-decor-cj-water-hyacinth-round-38 | minor | the 15% widening is fine: correct ellipse, 38 cm. Even light, the window bar stops at the plate |
| framed-art | framed-art-cj-straw-woven-wall-plates-set4-room | minor | same |
| bedside-sconces | wall-sconce-aliexpress-rattan-bamboo-wall-lamp-671943 * | minor | same |
| bedside-sconces | kitchen-sconce-aliexpress-plug-wall-sconce-handcrafted-159685 | pass | 19-20 cm for 20 |
| bedside-sconces | wall-sconce-aliexpress-handwoven-rattan-wall-lamp-915640 | pass | same |
| sill-vase | vase-cj-coarse-sand-white-tall * | pass | thin pale line on the left at x2 |
| sill-vase | vase-cj-textured-white-stoneware | minor | slightly stepped edge at x2 |
| candle-holders | candle-holders-aliexpress-ridged-chamberstick-swan-handle-bronze * | pass |  |
| candle-holders | candle-holders-cj-clay-low-pillar-9-5x7 | minor | stepped outline and thin shadow at x2; stands on the table |
| candle-holders | candle-holders-cj-terracotta-spiral-disc-12-brick-red | minor | a little more orange than the listing |
| nightstand-tray | nightstand-tray-aliexpress-acacia-rounded-rect-tray-30x20-454644-30 * | pass |  |
| nightstand-tray | nightstand-tray-aliexpress-acacia-wood-rectangular-tray-with-low-rim | minor | black patch behind and right of the dish at x2; on a phone it reads as a dark tray. About 28 cm for 25 (+12%) |
| planter | planter-zendrop-seagrass-belly-38x34-d45-h36 * | pass | size matches SKU 38x34, not 45x36, see facts |
| planter | planter-aliexpress-tall-natural-seagrass-planter-basket-with-rope | **must-fix** | wrong angle: drawn straight from the front as in the studio photo, with a flat top line. The camera is 65 cm above its rim and must see into it, as it does with the default basket beside the same wall. Also bright specks along the rack |
| nightstand-vase | vase-aliexpress-vintage-distressed-clay-vase-589009 * | pass |  |
| trinket-dish | trinket-dish-aliexpress-retro-raw-rim-dish-8-5-1pcs-style-b * | pass |  |
| trinket-dish | trinket-dish-cj-dark-wood-footed-13-round | minor | small pale squiggle at the foot of the vase, x2 |
| pillowcases | pillowcases-aliexpress-french-flax-linen-envelope-50x70-rust-red-1pcs * | pass |  |
| pillowcases | pillowcases-cj-pure-linen-envelope-pair-48x74-light-khaki-pair | pass |  |
| pillowcases | pillowcases-cj-linen-pair-coconut-button | pass | four buttons on the right pillow; the added one is even in size, line and light |
| throw | bedspread-cj-waffle-gauze-fringe-150x200-green * | pass | green now, close to MB0 |
| throw | sofa-cover-cj-cotton-muslin-fringe-clay | minor | browner-olive than MB0; light bits at the fringe, x2 |
| throw | throw-cj-cotton-gauze-fringe-200x230-linen | **must-fix** | grey-green stepped line along the whole right edge and the fringe, x1. Also darker and pinker than MB0 and the cream listing (L 55 against 62 in MB0) |
| cushions | cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-avocado-green-1pcs * | minor | dark red-brown outline all round, white gap below and two black dots. Hidden on the red pillows; on both light pillowcases it reads as a piping the product does not have. First on the list to clean |
| cushions | cushions-cj-woven-jute-band-45-middle-linen-45x45 | pass |  |
| cushions | cushions-cj-washed-cotton-frayed-rust-orange | minor | full fringe but squarer and more upright than in MB0, 46 cm; old cushion's outline faint on the red pillow |
| cushions | cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master-linen-1pcs-30x50 | pass |  |
| bench-throw | bench-throw-cj-openwork-knit-fringe-throw * | pass |  |
| bench-throw | throw-cj-waffle-blanket-200x230-beige | **must-fix** | salmon pink. Listing: L 68, a 6, b 9 (pale beige); picture: L 54, a 12, b 15, colour almost twice as strong. The other beige blanket in the same light is only 1.45 times stronger than its listing |
| bench-throw | bench-throw-aliexpress-muslin-6-layer-beige-130x150-556353-beige-200x230 | pass |  |
| pouf | pouf-cj-moroccan-oiled-leather-cognac-45 * | pass |  |
| pouf | pouf-cj-cotton-knit-ball-cover | minor | no sun on its left side although the sun lies right in front of it; soft contact |
| pouf | pouf-cj-rattan-vine-low-stool-a | minor | a little more orange than the listing; no sun on it. 37 cm for 38 |
| magazine-holder | magazine-holder * | minor | the listing has rope wound on the two lower side bars; missing here. 33x36 cm for 33x34 |

## Order of repair

1. MB1 avocado cushion outline (code)
2. MB0 pouf pinholes (code)
3. MB1 tuft crumbs under the two duvets (code)
4. MB1 curtain lower corner (code)
5. MB1 waffle blanket colour (code)
6. MB0 rattan stool colour (code)
7. MB0 low tray under the dish (code)
8. linen blanket edge, both views (code, else redraw)
9. MB1 tall basket (redraw)
10. MB0 clay holders (redraw)
