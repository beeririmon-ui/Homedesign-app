# FB55 round: alternatives for 5 Japandi D1/D2 products (sourcing-agent, 2026-12-08)

Basis: FB55 ("ובכל מקרה חפש אלטרנטיבות"), FB43 (buyable, 40% floor), FB54 (precedent), `data/economics/prices-dj-2026-12-08.md`.

## Status: INCOMPLETE, no verified candidate, no new cards

**Why:** this run had no Bash tool, only WebSearch / WebFetch / file tools. So:
- `scripts/sourcing/cj_source.py` was NOT run (no CJ search, no freight quote, no `seen.json` update).
- `scripts/ae/ds.py` was not used (token expired, per the brief).
- AliExpress and CJ pages were not fetched (no scraping). The only AE data below is what a public web search showed (title and URL). It has no verified price, shipping or dimensions, so no card was written: a card needs a real cost, and inventing one is forbidden.
- Israeli shops and maker sites: not searched in this run beyond the market figures already in the pricing sheet. Resale from an Israeli retailer cannot reach 40% at the market price anyway.
- No file in the repo was changed except this one. `data/sources/seen.json` was not touched.

## Landed-cost ceiling for 40% (use this to screen any quote)
Formula from the pricing sheet (3.3 ILS/USD, VAT 18%, card 2% + 1.2, returns 8%): contribution = 0.9 x net - 1.2 - landed, so 40% needs landed <= price/2.36 - 1.2.

| Slot | Market price (ILS) | Max landed, cost + shipping (ILS) | Same in USD |
| --- | --- | --- | --- |
| candle-holders, pair 11 + 7 | 310 (2 x 145-155) | 130 | 39.4 |
| bench-pad 130x35x5 | 290 (top of 250-290) | 122 | 36.9 |
| bowl 23 | 139 (top of 84-139) | 57.7 | 17.5 |
| kitchen-sconce 16 | 399 (top of 294-399) | 167.9 | 50.9 |
| tea-towel, set of 2 | 80 (Cotton Club) to ~100 | 32.7 to ~41 | 9.9 to ~12.4 |

For comparison, today's cards: lava pair 57.80 USD (needs 39.4 or less: fails), stone lamp 1.99 USD cost but weak freight; bowl and towels see the pricing sheet.

## Leads (public web search only, ALL UNVERIFIED: "AE, to check by API")
Ranked by likelihood of passing. None has a margin estimate: price and freight are unknown.

### 1. candle-holders (D1, lava pair 11 and 7)
| Rank | Source | Item | Fit notes |
| --- | --- | --- | --- |
| - | none found | Search found no real lava-stone pair with 11 and 7 cm on AE, CJ or elsewhere (public search, 3 queries). Results were single holders (Target Aloha Bay, one piece ~USD 20), cast aluminium with a lava-like coating (Evergood "Pumice", set of 2, US shop), and beige marble (Westwing). | Possible direction for the next run: CJ search "volcanic stone / basalt taper holder" and AE search by image of the current card; accept a coated-aluminium pumice-texture pair only with the designer's OK (it is not stone). The slot needs ink-black, pitted, two heights. |

AE category page seen: "Stone Candle Holders" (`https://www.aliexpress.com/w/wholesale-stone-candle-holders.html`), a search page, not an item. Not a candidate.

### 2. bench-pad (D1, 130x35x5)
| Rank | Source | Item | Fit notes |
| --- | --- | --- | --- |
| 1 | AE, to check by API | 3256809823700316, "5cm Thickness Long Bench Seat Cushion, Long Mattress Custom" | Per the search summary, a 130x35x5 size is offered; cover and fill not confirmed (AI-written summary). Weight and carton decide the freight (the current card's 9.80 USD freight is the issue). |
| 2 | AE, to check by API | 3256809738772805, "Custom Long Bench Cushion ... Bay Window Pad" | A size range that may include 130x35; thickness not stated. |
| 3 | AE, to check by API | 3256805488731123, "Custom Size Long Bench Cushions Thickened" | Same family. |
| 4 | AE, to check by API | 3256805846306853, "Thick Bench Seat Cushion ... Tatami" | Velvet and PE foam per the search summary: wrong texture for linen (Bible), likely a fall-back only. |

Fit risk: a linen-look cover in stone or raw is needed; the listings above are described as polyester or cotton blend and velvet. Photos not viewed.

### 3. bowl (D1, corrugated 23)
| Rank | Source | Item | Fit notes |
| --- | --- | --- | --- |
| - | none found | No corrugated or fluted 23 cm stoneware bowl surfaced in 3 queries (only unrelated plates, a glass stripe bowl, an ANTOWALL 9-inch matte bowl without relief). | Ceiling is tight: landed 57.7 ILS (17.5 USD) at 139, and 49 ILS (14.9 USD) at 119. The current SKU (22.31 USD) is far above. Try CJ and AE image search on the current card photo, and the sister rice bowl line (1.99 USD) for a 23 cm member. |

Seen, not a candidate: the ANTOWALL "Retro ceramic 9 inch matte deep dish" (no relief; the Bible wants the corrugation).

### 4. kitchen-sconce (D2, stone 16)
| Rank | Source | Item | Fit notes |
| --- | --- | --- | --- |
| 1 | AE, to check by API | 3256805019849154, "Natural Stone LED Wall Lamp Sconce ... E27" | Has a 16 cm option. Search snippet price 69.80 USD (about 230 ILS before freight), which is above the 167.9 ILS ceiling: expected to FAIL 40% at 399. CE not stated. Worth a quote only if the real price is lower. |
| 2 | AE, to check by API | 3256811738156900, "Wabi Sabi Yellowstone Round Wall Lamp" (YUNCHOU) | 20 cm shade, CCC and CE claimed, 110/220V. Size 20, not 16: needs the designer's exception. Price unknown. |
| 3 | AE, to check by API | 3256806009199404, "Wabi Sabi Marble Wall Light LED" | Form and size unknown. |
| - | Not fit | 3256809749471038 "Long Strip" travertine | Wrong form (strip). |

Foreign public shops (not dropship, for the look only): Sklum Davise travertine and wood, 15 cm (EUR price not read); Blow Lighting travertine lantern 16 x 30 (not a fit by height). Neither is a margin candidate.
Reminder: CE evidence and ת"י 20 are required before the first sale (S2B); seller claims only so far.

### 5. tea-towel (D2, set of 2)
| Rank | Source | Item | Fit notes |
| --- | --- | --- | --- |
| 1 | AE, to check by API | 3256801742096998, "Waffle Tea Towel 45x65 Cotton Kitchen Napkin" | Pure cotton waffle, 45x65, sold per piece (about 4.67 USD each from a snippet on a similar listing, minimum 2). Colours include beige, dark grey, khaki: right palette. Two pieces about 9.3 USD plus freight: borderline at 80 ILS, fine at 100 or more. Waffle, not linen. |
| 2 | AE, to check by API | 3256811675810389, "Cotton Dish Cloths Pack of 2 ... Hanging Loop" | Pack of 2, cotton, with a loop. Colours unknown. Looks like dish cloths, probably too casual. |
| 3 | AE, to check by API | "2PCS Linen Cute Tea Towel" (found on the category page `https://www.aliexpress.us/w/wholesale-linen-tea-towels.html`; no item id read) | Linen, 2 pcs. Needs an id, size and price. |

Also the two existing set-of-2 SKUs from the pricing sheet (12000059652334994 and ...996): they only need the AE freight quote, which is blocked by the token.

## What the coordinator should do
1. **Re-run this brief with Bash** (or have the coordinator run it): `cj_source.py search` for the five slots with the ceilings above, then `freight` on the top 1-2 per slot, and write the cards. Respect 1 request per 1.5 s; never `source` or `source-status`.
2. **AE quotes** wait for the owner's re-authorisation (`python3 scripts/ae/auth.py url`). The leads above are the first list to quote.
3. **Realistic expectation:** the lava pair and the corrugated bowl probably have no 40% alternative at the market price, so the owner's choices in the pricing sheet (exception, "not for sale yet", or swap to a selection alternative) remain the likely outcome for those two.

Sources (public web search results only): https://www.aliexpress.us/item/3256809823700316.html , https://www.aliexpress.us/item/3256805019849154.html , https://www.aliexpress.us/item/3256811738156900.html , https://www.aliexpress.us/item/3256801742096998.html , https://www.aliexpress.us/item/3256811675810389.html , https://www.aliexpress.us/item/3256809738772805.html , https://www.aliexpress.us/item/3256805488731123.html , https://www.aliexpress.us/item/3256806009199404.html , https://www.theevergood.com/products/pumice-taper-holders-set-of-2 , https://www.sklum.com/uk/buy-wall-lamps/202965-wall-lamp-o15-cm-in-travertine-and-davise-wood.html
