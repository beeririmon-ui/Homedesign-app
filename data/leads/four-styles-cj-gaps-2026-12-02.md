# CJ gaps of the four new living rooms (sourcing-agent, 2026-12-02)

Scope: the rows with `CJ` in `route` in `data/leads/four-styles-gaps-2026-12-01.json`, in the order the coordinator set (boho blind first, then Mediterranean, Japandi, Modern country, the other boho rows). CJ only, through `scripts/sourcing/cj_source.py` (run `four-styles-cj-gaps-2026-12-02`), at least 1.5 s between calls. No supplier image in the repo: photos were checked from the scratchpad only.
All cards are `status: candidate`, `usage_rights: unclear`, with `options` from the cached `/product/query` (the linen sheet's options were written by hand, `source: manual`, because the seller's size names broke the automatic split). `style_scores` hold only a first estimate for the target style, marked "sourcing-agent ... first estimate": master-designer confirms. Freight to IL is the CJ quote of the default SKU on 2026-12-02.

## Budget
- Run: 101 calls, 3,170 points (39 search, 15 list, 30 product, 17 freight). Below the run cap (150 calls, 5,000 points); no budget stop.
- Registry: 106 of 1,675 search hits were skipped because they were already seen. Two cards (the jug and the terracotta jar) were written from the cache, with no product call.
- `--force` used twice, with a reason: `1392426429546893312` (rejected only for "rattan", a Nordic ban; Mediterranean and boho want cane) and `2409040753081613900` (rejected only for "straw"; turned out to be plastic wicker, rejected again).
- What CJ search could not do: listV2 matches words loosely (a search for "bamboo roll up blind" returns hair curlers). A category plus one word (`list` with `--category`) is the only precise form, and only the few categories in `docs/suppliers/cj-categories.md` have ids.

## Bottom line
| Style | Gap (need) | Cards | State |
| --- | --- | --- | --- |
| Boho | curtains: reed or bamboo roll-up blind (1, blocks the hero) | 0 | **Empty.** CJ's only bamboo blinds are EU listings (supplier DVLL) with no freight to Israel |
| Mediterranean | floor-lamp (3) | 0 | Empty |
| Mediterranean | magazine-holder (2) | 1 | Partial, and it is dearer than the current card |
| Mediterranean | sofa-cover, striped flat weave (1) | 0 | Empty |
| Mediterranean | pouf (2) | 2 | Filled (both lose money on freight) |
| Mediterranean | wall-sconce (1) | 0 | Empty |
| Mediterranean | candle-holders (1) | 0 | Empty |
| Japandi | pouf / floor cushion J2 (3) | 3 | Filled |
| Japandi | wall-decor, linen scroll (3) | 0 | Empty |
| Japandi | magazine-holder (3) | 0 | Empty |
| Japandi | sofa-cover, flat linen (2) | 1 | Partial (the listing also has stone, charcoal and black) |
| Japandi | basket, paper rope (1) | 0 | Empty |
| Japandi | floor-lamp, paper lantern on a tripod (1) | 0 | Empty |
| Modern country | picture-lights (3) | 0 | Empty |
| Modern country | magazine-holder (3) | 0 | Empty |
| Modern country | sofa-cover, scalloped quilt (1) | 1 | Filled (loses money on freight) |
| Modern country | cushions, block-print floral (1) | 0 | Empty |
| Modern country | tray, scalloped (2) | 2 | Filled, both weak (6.5) |
| Modern country | bowl (1) | 0 | Empty |
| Modern country | basket, willow log basket (1) | 0 | Empty |
| Modern country | vase, sage jug (1) | 1 | Filled (6.5, loses money on freight) |
| Boho | sofa-cover, kilim throw (1) | 0 | Empty |
| Boho | candle-holders (3) | 0 | Empty |
| Boho | floor-lamp (3) | 0 | Empty (two design copies) |
| Boho | cushions (1) | 1 | Filled (8.0, above the price band) |
| Boho | magazine-holder (2) | 1 | Partial (natural-wood SKU of the Mediterranean card, 6.5) |
| Boho | vase (1) | 1 | Filled (loses money on freight) |
| Boho | tray (1) | 1 | Filled |
| Boho | pouf (route IL or AE, found on the way) | 1 | Extra card |

13 new cards; 19 items rejected with a reason in `data/sources/seen.json`.

## 1. Boho: curtains (reed or bamboo roll-up blind for the double doors). Blocks the hero.
No card. What CJ has:
- `1990446648768782338`, `1990443915768143874`, `1990502769809993730`: bamboo roller blinds up to 150 wide and 220 long. Supplier DVLL (EU stock). `freightCalculate` to IL returned no lines for all three. Rejected for shipping only, so they can be checked again after 90 days.
- `2115717769107943426`: a plain fabric roller blind, not bamboo. `1490929441625477120`: a ramie fabric roll-up, 35-60 wide. Both rejected.
- Searches for reed, straw, roman, split bamboo and woven, and the curtains category with roll, straw, woven and blind, found nothing else.
**Next step (coordinator):** BOHO-Q1 cannot be closed from CJ. Two routes are left: AE (waits for the owner's login) or an Israeli shop (IL1). A CJ Sourcing request is another route; it needs the owner's approval (d.9).

## 2. Mediterranean
### floor-lamp (thin black iron or olive wood, linen drum 35-38, 150-160, CE): empty
- `2003456508803084290`: a column shade 20x45, not a drum, polyester. Rejected.
- `2507310900251604500`: a black arc with a linen drum. No dimensions, no CE, "<=36V". Rejected.
- The other linen floor lamps are US listings (2003...) or gold. Lighting with CE stays weak on CJ.
### magazine-holder (arch, black iron, cane sling; need 2): 1 card
| Card | Price + freight (USD) | Size | Note |
| --- | --- | --- | --- |
| `magazine-holder-cj-bentwood-cane-arch-32` | 28.23 + 29.20 Eub | 32x29x28 | Bentwood with cane webbing in two arches, black or natural. Table-top height (28 against 36-48). Dearer than the current arch card, so it does not answer "same design, cheaper seller": that seller was not found. Med 7.0 (estimate) |
### sofa-cover (striped flat weave, peshtemal style, 150x200 or more): empty
Peshtemals on CJ are 90-100 x 180 (bath towels, already carded for the bath). The only striped throw found, `AC02AF91-...`, is acrylic in teal and orange (rejected).
### pouf (woven jute or seagrass, or sand linen, 45x35; need 2): 2 cards
| Card | Price + freight (USD) | Size | Note |
| --- | --- | --- | --- |
| `pouf-cj-jute-rope-stool-linen-top-40x30` | 29.73 + 43.45 Eub | Ø40 x 30 | Jute rope drum with a sand linen top and rope handles. Real home photos. Med 7.5 |
| `pouf-cj-rush-rope-pier-linen-top-40` | 27.04 + 6.74 Eub | Ø40 x 30 | Woven rope pier with a linen pad. The seller's weight (240 g) looks low: check that it is the full pier. Also a Japandi card. Med 7.0 |
### wall-sconce (black iron swing arm, linen shade): empty
Every swing-arm lamp in CJ's wall-lamp category has a metal shade. The linen ones are brass or copper candle arms (they suit modern country, which is not a gap).
### candle-holders (pair, tall pillar, matte cast iron, 15-25): empty
CJ's black iron holders are for tapers or tealights, and most are already in the registry.

## 3. Japandi
### pouf / floor cushion J2 (round, linen or rush, Ø45-50 x 20-30; need 3): 3 cards
| Card | Price + freight (USD) | Size | Note |
| --- | --- | --- | --- |
| `pouf-cj-linen-pumpkin-floor-cushion-50` | 3.47 + 13.18 Eub | Ø50 x 15 | Cotton-linen tufted floor cushion. A beige (raw linen), B light grey (stone). 20 photos of the real colours. Height under 20. Jap 7.0 |
| `pouf-cj-rush-rope-pier-linen-top-40` | 27.04 + 6.74 Eub (h30) | Ø40 x 20 or 30 | Woven rope pier with a linen top (see Mediterranean). Jap 7.5 |
| `pouf-cj-cattail-straw-pier-50` | 26.17 + 22.89 Eub | Ø50 x 17 | Hand-braided cattail rush, also in rattan and banana-leaf braids. Jap 7.0 |
Rejected: two cotton-linen seat pads (6 cm thick) and a corn-husk pad (6-7 cm).
### wall-decor (linen scroll on a dark rod): empty
CJ's "hanging scroll" items are printed posters on light rods (botanicals, a Japanese red sun), or macramé and raffia hangings. No plain linen scroll.
### magazine-holder (black iron or walnut): empty
Almost every CJ magazine rack is already in the registry. The new ones are desk organisers, brochure stands or US-style furniture.
### sofa-cover (flat washed linen, dark stone; need 2): 1 card
| Card | Price + freight (USD) | Size | Note |
| --- | --- | --- | --- |
| `sofa-cover-cj-washed-linen-flat-sheet-lead-grey-150x230` | 16.19 + 10.65 Eub (14.59 fast) | 150x230 | 100% washed linen flat sheet, Lead gray. The same listing has Khaki Grey (stone), German Grey (charcoal) and Go black (ink). So the second variation is a SKU of this card, not a new product. Jap 7.5 |
Rejected: `2611110341311606900` (90% cotton, blue-grey or pale green).
### basket (low cylinder, paper rope, ink or walnut): empty
The paper and hemp rope baskets on CJ are small craft baskets with lace and pearls, or boxes that are too low.
### floor-lamp (paper column lantern on a tripod, no Akari copy): empty
Every rice-paper floor lamp on CJ is an Akari-style lantern on wire legs, or a paper column on a pole with no tripod.

## 4. Modern country
### picture-lights (pair, antique brass, battery or short cable): empty
The battery picture lights in brass or gold are US listings (`1980543820236705793`, `2037097862249746434`). Their sister listing has no freight to Israel, so they were not opened. The existing CJ tube light (`2605210139371622300`) comes only in black.
### magazine-holder (wicker or painted wood): empty
The "Japanese straw magazine basket" is plastic wicker (rejected). A wicker hand basket is 23 cm (rejected).
### sofa-cover (scalloped quilt over the sofa, 230x250+): 1 card
| Card | Price + freight (USD) | Size | Note |
| --- | --- | --- | --- |
| `sofa-cover-cj-scalloped-embossed-cotton-quilt-beige-230x250` | 44.39 + 47.87 Eub | 230x250 + 2 shams | Cotton shell and fill, embossed floral quilting, scalloped edge (pointed). Beige or white. A loss at 249-399 on freight. MC 8.0 |
Rejected: `1952603438530285570` (microfiber, US stock).
### cushions (block-print floral in clay-rose and sage on ivory): empty
The CJ floral covers are digital prints of pink cabbage roses or mint block prints.
### tray (scalloped rim, honey oak, 30-40; need 2): 2 cards (both pool cards: `tray` is not a slot yet)
| Card | Price + freight (USD) | Size | Note |
| --- | --- | --- | --- |
| `pool-cj-acacia-notched-corner-tray-30x20` | 5.29 + 8.77 Eub | 30x20x2 | Acacia with a stepped (notched) rim. Darker than honey oak. Only 2 photos. MC 6.5 |
| `pool-cj-acacia-tray-brass-handles-40` | 9.89 + 21.38 Eub | 40x26.8x5 | Acacia with notched corners and gold handles. Mainly a boho card. MC 6.5 |
### bowl (footed, sage or cream, Ø20-24): empty
The footed bowls are small rice or dessert bowls. A lotus set in celadon has a petal rim (not carded).
### basket (willow log basket with handles, 32-38): empty
### vase (jug or belly jar, sage, body 25-35): 1 card
| Card | Price + freight (USD) | Size | Note |
| --- | --- | --- | --- |
| `vase-cj-wabi-sabi-stoneware-jug-olive-large` | 23.00 + 41.81 Eub | not published (package 38x27x27) | Handmade stoneware jug in an olive glaze. From the cache, so no product call. A clear loss on freight. MC 6.5 |

## 5. Boho, the other CJ rows
### sofa-cover (kilim or kente woven throw, rust, sand, olive): empty
No cotton or wool kilim throw was found. The registry already rejects 6 kilim "sofa towels" (prints, colours, fibre).
### candle-holders (pair, aged brass or terracotta, 8-20): empty
- `1466275119717552128`: solid brass holders, 6-7 cm high, $20-28 each. Rejected.
- The terracotta holder found (`2049329305511817217`) is a US listing at $31.
### floor-lamp (rattan or cane shade, wood base, CE): empty
- `2605130853001620100`: a copy of the GUBI 9602 (Tynell), with GUBI's own photos. Rejected (g.4).
- `1561259143372222464`: a rattan cocoon on three legs. It looks like a Santa & Cole Fora copy (to confirm), and it has no CE. Rejected.
### cushions (small-scale kilim, 45x45): 1 card
| Card | Price + freight (USD) | Size | Note |
| --- | --- | --- | --- |
| `cushions-cj-handwoven-wool-kilim-45` | 20.31 + 13.80 Eub | 45x45 (also 60x60) | Real hand-woven wool kilims from India, 26 designs, each with its own photo. Default R (rust, olive, cream). I and G are the quieter sand designs. Above the 59-99 band. Boho 8.0 |
### magazine-holder (rattan or seagrass basket, or cognac leather on wood): partial
The natural-wood SKU of `magazine-holder-cj-bentwood-cane-arch-32` (boho 6.5). The rest of CJ is either already in the registry or plastic.
### vase (terracotta or rust reactive glaze, 25-32): 1 card
| Card | Price + freight (USD) | Size | Note |
| --- | --- | --- | --- |
| `vase-cj-rustic-terracotta-jar-no19-29` | 6.91 + 29.57 Eub | Ø16 x 29 | Aged unglazed terracotta jar, 22 numbered styles. No. 18 and No. 16 (with handles, also a Mediterranean niche option) are in the same listing. From the cache. A loss on freight. Boho 7.5 |
### tray (with handles, dark wood, 35-40): 1 card
`pool-cj-acacia-tray-brass-handles-40` (above). Boho 7.5.
### Found on the way: pouf (boho route IL or AE)
`pouf-cj-moroccan-oiled-leather-cognac-45`: a Moroccan stitched pouf in deep orange (cognac), 45x45x30, filled, $27.75 + $24.15 Eub. The seller says oil-waxed leather; PU is not ruled out. Boho 7.0.

## Patterns for the coordinator
- **Freight decides most of these.** Woven and stuffed items are volumetric. The fast lines cost $130-300, and Eub (12-50 days) is the only reasonable line. Six of the 13 cards lose money at their band on freight alone: the jute stool, the quilt, the jug, the terracotta jar, the kilim cushion and the cane rack.
- **CJ lighting with CE is close to nil** for these styles. Every rattan or paper floor lamp found was either a design copy or had no CE.
- **The empty gaps fit AE or IL better:** the boho blind, the scroll, the picture lights, the cast-iron pillar holders, the block-print cushion, the kilim throw and the striped peshtemal throw.
