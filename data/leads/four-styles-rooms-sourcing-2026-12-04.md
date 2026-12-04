# Sourcing the room gaps of the four styles (sourcing-agent, 2026-12-04)

Input: the four gap files `data/leads/<style>-rooms-gaps-2026-12-04.json` (FB50, approval 2), the selections `data/selections/<room>.<style>.json` (`gap_ref`) and `status/backlog-low.md` SEL-L3 to SEL-L5. Rules: FB43 (active listing, ships to Israel, margin by `scripts/economics/no_loss.py`), the CE gate for lighting (S2B: CE declared by the seller is enough to list; the document before the first sale), IP44 or more in the bath, FB50 for the kids' rooms, PR1. 0 var2 tokens. No seller contact, no sign-up, no scraping.

Prices below are the studio formula (`no_loss.py`, USD/ILS 3.3, VAT 18%, returns 8%, card 2% + ILS 1.2) on the cheapest tracked method to Israel, quoted today. "40%" = the lowest price ending in 9 with a 40% margin (VR1). Style scores marked "est." are sourcing's first estimate; the master-designer confirms.

## 1. The hero blockers

| Style, room, slot | Result | Candidates (card, style score, 40% price) |
| --- | --- | --- |
| Japandi, hall, table-lamp | **Solved on CE, open on price.** Two cards already in the sheet (7.0) do declare CE in the AE Certification attribute; their notes and the gap row said "no CE" by mistake. Re-read with a fresh product.get. | `table-lamp-aliexpress-wabi-sabi-retro-ceramic-533166` (japandi 7.0, CE/LVD/EMC, $108.54, free tracked China Post, **ILS 859**; at ILS 799 36.6%) · `table-lamp-aliexpress-chuban-wabi-sabi-ceramic-392322` (7.0, CE, EU plug, $119.09, free, ILS 939). Both replace the 045552 exception if the owner accepts ILS 859 (band 399-799). |
| Modern country, bath, vanity-sconces (B2) and wall-sconce (B1) | **Partly.** One buyable IP54 + CE lamp; nothing with an opal globe on a brass arm and IP44 exists on AE or CJ today. | `wall-sconce-aliexpress-nautical-bulkhead-ip54-gold-625450` (est. 6.5, IP54 in the title, CE, $27.89 + $1.99, **ILS 239**, in band). Leads without a card: IWHD caged bulkhead IP44 + CE (4000082286931: freight query refused, DELIVERY_RATE_LIMIT_FOR_SINGLE_PRODUCT); milk-glass ball on a gold plate (1005009311509862: CE, no IP, dry rooms only). |
| Boho, bath, vanity-sconces (B2) | **Partly.** Three IP65 + CE lamps in sand travertine, buyable; but stone bricks, not ceramic or plaster, and horizontal: est. 6.0-6.5. | `vanity-sconces-aliexpress-kk-travertine-brick-ip65-780535` (est. 6.5, 22x8x5, $26.39 + $20.63, **ILS 379**, 48.5% at ILS 449) · `vanity-sconces-aliexpress-travertine-slab-ip65-500982` (est. 6.0, upright, ILS 459, stock 5) · `vanity-sconces-aliexpress-lumos-stone-brick-ip65-382867` (est. 6.5, same lamp as KK, ILS 509). Also scored for the Mediterranean bath (est. 6.5). |
| Boho, work, curtains (reed blind, window 120), SEL-L3 | **Solved.** Same card, smaller SKUs, quoted per SKU: free tracked shipping, stock 100. | `curtains-aliexpress-natural-reed-roller-blind`: 2 x 60x200 (SKU 12000059845228724, $48.29) or 2 x 70x200 (SKU 12000059845228734, $48.59): **ILS 389 a blind, ILS 769 the pair** at 40%. Master (window 150): 2 x 80x200 (SKU 12000059845228739) ILS 469 / ILS 929 the pair, or the FB48 90x250 pair. Shipping added to those SKUs in `options`. |
| Mediterranean, hall, table-lamp | **Not solved at the band.** No CE lamp at ILS 249-449 found; ceramic lamps ship heavy. | The White X SKU of 533166 (lime-white pot base, washed-linen coolie shade, est. 7.0 for that SKU, CE) at ILS 859. Rejected: two CE ceramic lamps with $181 and $267 freight. |
| Mediterranean, boy/girl, toys | **Closed by FB50**, not by sourcing: seven cards already score 7+, and EN 71 is no longer a condition for selection and rendering. | - |
| Modern country, corridor and work, picture-lights | **Solved on CE, above the band.** Battery picture lights in gold with CE/EMC. | `picture-lights-aliexpress-seediq-gold-rechargeable-40-701741` (est. 7.0, CRI 90, 295 sold, $40.69 + $1.99, **ILS 329**, band 149-249) · `picture-lights-aliexpress-seediq-official-gold-rechargeable-40-061138` (7.0, same lamp, brand store, ILS 419) · `picture-lights-aliexpress-ecoglam-gold-rechargeable-732047` (6.5, ILS 229 in band, but stock 2). The gold is brighter than antique brass: check the SKU photo. |
| Boho, master, curtains (window 150) | Covered by the reed blind row above (80x200 pair, or FB48's pair outside the opening, clay check). | - |

## 2. The other gaps, by style

### Japandi
- **roman-blind (kids), toys (kids):** closed by FB50 (no EN 13120 or EN 71 condition); 632151 (cordless) and the toy cards count as they are.
- **pendant (work, 28 or less, paper):** nothing new. Every paper pendant on AE is an Akari/Noguchi copy (g.4) or already in the registry.
- **floor-cushion:** nothing. Linen zafus are embroidered, printed, polyester or only 30 cm (1005006652917915 kept as a lead).
- **bedside-carafe, magazine-holder, utensil-crock, canisters:** searched on AE and CJ; no matte stoneware or ink/walnut piece came up.
- Not searched: prints (PR1), the CE-document row (needs seller contact, d.8), planter, floor-vase, shower-stool and bath-mat (route IL, heavy), shower-curtain (AE results are polyester).

### Mediterranean
- **wall-sconce (work, boy, girl):** `wall-sconce-aliexpress-kinlams-black-swing-arm-linen-shade-040251` (est. 7.0: thin matte black arm, beige fabric empire shade, EU plug, CE; $29.99 + $23.60, ILS 429, band 199-349). One of 3.
- **bath wall-sconce / vanity:** the three travertine IP65 cards above (est. 6.5).
- **bath ceiling-light:** nothing with IP44 that fits (opal drum or plaster).
- **towel-ladder:** nothing. CJ ladders have no Israel freight, and AE ladders are long parcels.
- Not searched: floor lamp, planters, amphora and herb pots (IL), prints and the 802890 rights (PR1), doll pram (IL).

### Modern country
- **bath:** the bulkhead above (B1, and a lead for the vanity pair and the ceiling).
- **corridor and work, picture-lights:** the three cards above.
- **master, cushions (need 1):** `cushions-aliexpress-double-gauze-ruffle-cushion-ivory-45-390706` (est. 7.5: cotton double gauze, single ruffle, ivory 45x45, 12 colours x 6 sizes; $11.89 + $1.99, **ILS 119**, in band). **Closes the row.**
- **kids, wall-sconce (brass arm):** the brass-and-walnut swing arm with a pleated ceramic shade (1005013222321418) ships at $53: rejected.
- **bench cushion, bench pad and shower curtain in ticking:** the AE ticking listings are already in the registry, or polyester prints.
- **master throw and girl bedspread (scalloped quilt):** no scalloped cotton quilt under $100.
- Not searched: the IL rows (planters, door mat, floor vase, shower stool), prints, the night light and the doll pram.

### Boho
- **work, pendant (28 or less):** `pendant-aliexpress-joyinled-paper-rope-woven-24-190149` (est. 7.0: honey paper-rope weave, 24x18, CE, free shipping, ILS 359; 30.7% at ILS 299) · `pendant-aliexpress-rattan-teardrop-wood-cap-d25-157655` (est. 6.5, $35.60 freight, ILS 549: loses at the band).
- **bath vanity:** the three travertine IP65 cards above.
- **dining centerpiece vase, candle vessels, reed diffuser:** no terracotta amphora or unglazed candle jar on AE. The results are glass or 3D-printed PLA.
- Not searched: rugs (FB43), prints (PR1), the CE and EN 71 paper rows (d.8), and the IL rows (floor planters, skateboard, soft toy).

## 3. Cards written or changed
New (11):
- **Bath:**
  - `data/products/bath/vanity-sconces/vanity-sconces-aliexpress-kk-travertine-brick-ip65-780535.json`
  - `data/products/bath/vanity-sconces/vanity-sconces-aliexpress-travertine-slab-ip65-500982.json`
  - `data/products/bath/vanity-sconces/vanity-sconces-aliexpress-lumos-stone-brick-ip65-382867.json`
  - `data/products/bath/wall-sconce/wall-sconce-aliexpress-nautical-bulkhead-ip54-gold-625450.json`
- **Corridor:**
  - `data/products/corridor/picture-lights/picture-lights-aliexpress-seediq-gold-rechargeable-40-701741.json`
  - `data/products/corridor/picture-lights/picture-lights-aliexpress-seediq-official-gold-rechargeable-40-061138.json`
  - `data/products/corridor/picture-lights/picture-lights-aliexpress-ecoglam-gold-rechargeable-732047.json`
- **Work:**
  - `data/products/work/pendant/pendant-aliexpress-joyinled-paper-rope-woven-24-190149.json`
  - `data/products/work/pendant/pendant-aliexpress-rattan-teardrop-wood-cap-d25-157655.json`
  - `data/products/work/wall-sconce/wall-sconce-aliexpress-kinlams-black-swing-arm-linen-shade-040251.json`
- **Master:**
  - `data/products/master/cushions/cushions-aliexpress-double-gauze-ruffle-cushion-ivory-45-390706.json`

Changed (3):
- `table-lamp-aliexpress-wabi-sabi-retro-ceramic-533166`: CE as a seller claim, the new price $108.54, freight re-quoted, the Mediterranean White X note.
- `table-lamp-aliexpress-chuban-wabi-sabi-ceramic-392322`: CE, $119.09, freight re-quoted.
- `curtains-aliexpress-natural-reed-roller-blind`: SEL-L3 sizes and per-SKU shipping.

Every new card has every SKU in `options` (`scripts/sourcing/options.py validate`: 0 invalid), freight to Israel on the default SKU, `safety` with CE and IP as seller claims, `style_scores` first estimates, and a buyability note with the margin. HEX values are median-cut estimates from the seller photo; QA measures them against the SKU photo.

## 4. Budget and registry
- **AliExpress:** 130 calls in run `rooms-gaps-ae-1`. The day's total is 216 of the 9,600 soft stop (82 searches, 87 product reads and 47 freight quotes, all runs). The token worked all through, with no auth error.
- **CJ:** 460 points in run `rooms-gaps-cj-1` (8 searches, 3 products, 3 freight quotes). CJ adds little here: its lamps have no CE and its towel ladders no Israel freight.
- **var2:** 0 tokens.
- **Budget stops:** none hit.
- **`--force` opens, each with its reason:**
  - 1005008784533166 and 1005013080392322: CE re-read for the Japandi blocker.
  - 1005005335040251: seen in October with no reason, no card.
- **Registry (`data/sources/seen.json`):** every opened item is marked card, rejected or seen, with a reason.
  - Freight queries for 1005008808666263, 1005009306135186 and 4000082286931 return `DELIVERY_RATE_LIMIT_FOR_SINGLE_PRODUCT`. They are marked seen, to retry another day.
  - Search results that the registry marked skip were not opened.

## 5. For the coordinator
- **Japandi hall lamp:** 533166 at ILS 859 (40%), or ILS 799 at 36.6% as a VR1 exception. Either is better than the 045552 exception (6.5). This is an owner price question.
- **The bath in modern country and boho:** IP44+ and CE is now buyable (the bulkhead, and the travertine bricks). But no lamp matches the Bible's vanity look (opal globe on brass; glazed ceramic or plaster).
  - FB50's default holds: the bath stays at the end of the queue unless the designer accepts these.
- **Picture lights:** they are buyable with CE, but 40% is above the ILS 149-249 band (ILS 329 for SEEDIQ). The EcoGlam card is in the band, but it has 2 in stock.
