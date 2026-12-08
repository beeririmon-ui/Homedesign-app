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

## CJ (coordinator run with Bash, 2026-12-08)

**How:** only `python3.12 scripts/sourcing/cj_source.py` (`search`, `product`, `options`, `freight`, `check`), one call per 1.6 s, run id `fb55-cj-2026-12-08`. 40 API calls: 18 searches, 14 products and 8 freight quotes (1,120 points; `check` and `options` make no call). No `source`, `source-status` or `source-batch`. Photos were NOT viewed (no image tool in this run): every fit note below is from the API text (names, variants, sizes, weights, cartons) and earlier cards. The designer checks the photos before anything enters the room (FB55).

**Economics:** the studio formula (`site/shared/src/pricing.ts`, `unitEconomics` and `recommendedRetailIls`, run with tsx on `DEFAULT_SETTINGS`: 3.3, VAT 18%, card 2% + ₪1.2, returns 8%, packaging 0). Freight is CJPacket Eub (tracked, 12–50 days) unless stated; a pair is one parcel by the studio's combined parcel (`shipForQtyCents`). "Market" is the price used for the caps above. No price was written to `data/economics/products.json`.

**Result:** 2 products have a CJ alternative at about 40% or more at the market price (kitchen-sconce, bowl), 1 reaches 40% only at ₪109 (tea-towel, linen), and 2 have none (candle-holders, bench-pad). An existing card also passes for the tea towels (cotton waffle, 47.9% at ₪80).

### 1. candle-holders (D1, pair; market ₪310; landed cap ₪130; slot rule "פחם חובה בכל וריאציה")
| Rank | pid / vid | Item | Price | IL freight, days | Landed | Margin at ₪310 | Fit |
| --- | --- | --- | --- | --- | --- | --- | --- |
| – | 1784198394320265216 / A 1784198394412539904 + B 1784198394483843072 | "Retro Ins Cave Stone Candle Holder", Yellow Cave Stone Type A + Type B (also Rosso Lepanto red) | $12.44 + $10.78 | A: $14.67, 12–50 (pair parcel $25.62) | ₪161.2 | 27.8% | **Fails:** honey travertine, not charcoal; heights not stated; under 40% |
| – | 1781965542203596800 / 1781965542291677184 ×2 (card `candle-holders-cj-travertine-pedestal`) | Travertine pillar holder 7×11 | $9.12 ×2 | $13.66 (quote of 2026-10, not re-sent), pair $23.60 | ₪138.1 | 36.6% | **Fails:** pillar, not taper; honey, not charcoal |

Opened and not fit: 1423564324382838784 (a 15×9×19.5 vase), 1614846356055666688 (a 12×12×3.5 spiral plate), 2610070405391627100 (limestone blocks 12×7×5 and 9×7×5 for block candles), 1623840884070559744 (a plastic mould). Searches: "lava stone candle holder", "volcanic stone candlestick", "basalt taper candle holder", "black ceramic taper candle holder", "black stone candlestick". CJ has no lava, basalt or black-stone taper pair; "lava" hits are bracelets and beads, "cave stone" is travertine.
**Best: none found.**

### 2. bench-pad (D1, 130×35×5; market ₪290; landed cap ₪122; envelope 135–140 × 30–35 × 3–5)
| Rank | pid / vid | Item | Price | IL freight, days | Landed | Margin at ₪290 | Fit |
| --- | --- | --- | --- | --- | --- | --- | --- |
| – | 2123872900035694594 (and the 2033808…, 2123753…, 2123612… "Bench Cushion(s)" family) | "Bench Cushion (Only seat cushion)" | $75.23–$159.97 | not quoted | ₪248 before freight | −11.9% before freight | **Fails on cost alone** |
| – | 2412030809121622200 (card `bench-pad-cj-tufted-long-cushion-khaki-120`) | Tufted long cushion, khaki, 120×50×8 | $6.30 | $24.53 (quote of 2026-10) | ₪101.7 | 47.8% | **Fails on form:** buttons and tufting, outside the envelope; the Bible and the brief want a sharp box edge with no buttons |

Also rejected earlier: 2512170224521611600 (180×50 outdoor). Searches: "long bench seat cushion", "linen bench cushion pad", "custom size window seat cushion". The custom-size AE leads above (3256809823700316 and family) are the only route left; they wait for the AE token.
**Best: none found.**

### 3. bowl (D1, about 23; market ₪84–139; landed cap ₪57.7 at ₪139; envelope d 20–26, h 5–11)
| Rank | pid / vid | Item | Price | IL freight, days | Landed | Margin at ₪139 (₪119) | Fit |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 1690916058045100032 / 1690916058095431680 (`CJCJ182168902BY`) | "Japanese Ceramic Bamboo Hat Salad Bowl", Rust Point White, 9 in (22.9), 650 ml, porcelain | $4.66 | $12.61, 12–50 (Liquid Line 9–23: $30.30, a loss) | ₪57.0 | **40.3%** (31.9%); 40% price ₪139 | Wide, shallow, speckled white: Bible 5 "קערה שטוחה". **Deviates from the brief:** no corrugated rings and a glazed rim. Height not stated. Black (ink) and marble-grey options. **Card written:** `data/products/dining/bowl/bowl-cj-rust-dot-white-bamboo-hat-bowl-23.json` |
| 2 | 2610300822501616800 / 2610300822501618401 (`CJCJ353941902BY`) | "Original Earthenware … Ribbed Large Bowl", 7.8 in (19.8), "natural clay color" | $3.69 | $12.36, 12–50 | ₪53.0 | 43.7% (35.9%) | Ribbed, like the brief, but 19.8 (the envelope starts at 20; the brief wants 23), a deeper soup bowl, and the clay colour is probably brown, not oat-cream. listedNum 1. **No card:** photo check first |

Opened and not fit: 1613485196014268416 (grey ripple bowl, carton 17×17, about 15 cm), 2408220946121611400 (lotus tea bowl). Searches: "ribbed ceramic fruit bowl", "stoneware serving bowl ripple", "corrugated ceramic bowl", "ripple ceramic salad bowl", "Japanese stoneware large shallow bowl".
**Best: #1, 40.3% at ₪139.**

### 4. kitchen-sconce (D2, stone 16; market ₪294–399; landed cap ₪167.9 at ₪399; envelope h 15–28)
| Rank | pid / vid | Item | Price | IL freight, days | Landed | Margin at ₪399 (₪349) | Fit |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2509290740271629700 / 2509290740281620400 (`CJYD254545505EV`) | "Japanese-style Creative Yellow Cave Stone LED Wall Lamp", Type B Indoor: travertine block 8×8×16, up/down, LED 9W, 220V | $14.97 | $22.00, 12–50 (re-quoted, unchanged; To Door 11–18: $37.69, 37.9%) | ₪122.0 | **53.2%** (48.0%); 40% price ₪299 | The brief's form exactly (block 8×8×16, honey travertine, light from the end faces; this one also lights up). Designer score on the living card: japandi 7.5. **CE not stated** (blocker for sale, S2B); hardwired. **Card written** (copy, `mirror_of` the living card): `data/products/dining/kitchen-sconce/kitchen-sconce-cj-travertine-block-updown-8x16.json` |
| 2 | 2612080839371628400 / 2612080839371629300 (`CJYD379804801AZ`) | "Japanese Wabi-sabi Style Cave Stone Wall Lamp", listed today, 1.0 kg, carton 38×15×15 | $12.03 | $16.59, 12–50 | ₪94.5 | 61.4% (57.3%) | Size and form not stated (the carton suggests a longer piece); CE not stated. **No card:** photos first |
| 3 | 2509290740271629700 / 2509290740281620100 (card `wall-sconce-cj-travertine-cube-updown-12`) | Type A Indoor cube 12×12×12 | $13.86 | $28.32 (quote of 2026-10) | ₪139.2 | 48.1% | A cube, not the 16 block; CE not stated |

Opened and not fit: 2611050722531630400 (Huangdong stone with a glass shade and a wood arm; glass is out, Bible 9.3). The other cave-stone lamps in the results were already seen or rejected in earlier rounds (registry). Searches: "travertine wall lamp", "natural stone wall sconce", "cave stone wall lamp".
**Best: #1, 53.2% at ₪399 (needs CE evidence before any sale).**

### 5. tea-towel (D2, set of 2; market ₪80 for a cotton-linen pair, up to ~₪100; landed cap ₪32.7–41)
| Rank | pid / vid | Item | Price | IL freight, days | Landed | Margin at ₪80 / ₪100 | Fit |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 1441631961343987712 / 2610140741121626800 (`CJJT129882423WD`, Raw hemp 2PCS); grey 2611120323081619008 (`CJJT129882424XC`, Fog gray 2PCS) | "Linen Hanging Napkin Cloth Tea Towel", 35×55 with a loop, sold as 1, 2 or 3 in 14 colours | $6.26 per 2 | $6.59, 12–50 (both vids) | ₪42.4 | 25.3% / 38.2%; **40% from ₪109** (42.4%) | The best Bible fit: linen, raw natural plus a warm grey, plain. 35 vs 38 wide (−8%), a corner loop, and blues in the option list (only the in-room SKU is set). **Card written:** `data/products/dining/tea-towel/tea-towel-cj-linen-hanging-towel-35x55-raw-hemp-2pc.json` |
| 2 | 2412080948421613600 / 2412080948421617000 (`CJYD223761715OL`, card `tea-towel-cj-waffle-cotton-beige-45x65-pair`) | Cotton waffle 45×65, Beige 2pcs | $2.24 per 2 | $5.98, 12–50 (re-quoted, unchanged) | ₪27.1 | **47.9%** / 56.2% | Passes 40% at ₪80. Cotton waffle, not linen; the 2-pack is beige only (the grey would be two singles, Dark or Light Gray, $1.22 each). Existing card, no new one |
| 3 | EFC857EF-3FD6-404F-9DBC-71525C1D8D70 / A6BBD9B1-CEF1-4264-B549-B367B9C1A5A7 (Beige 2pcs) | "Cotton Home Kitchen Plain Fabric Tea Towel", 100% cotton, Beige, Light Grey, Dark Grey or Khaki 2pcs | $2.06 per 2 | $5.98 (quote of 2026-10) | ₪26.5 | 48.8% at ₪80 | Plain cotton; the size is not stated ("square"). Not re-opened, no card |

Opened and not fit: 2406170400421607300 (plain waffle, $1.00, size not stated), 2605080208481638300 (printed animals). Seen earlier and not re-opened: 1396647705073291264 (cotton-linen 60×45, $3.87 each: ₪25.5 per pair before freight, so it cannot pass at ₪80). Searches: "linen tea towel", "cotton linen kitchen towel".
**Best: #2 by margin (47.9% at ₪80, existing card); #1 by fit (40% only from ₪109).**

### For the coordinator
- **Three new cards,** all `candidate`, marked FB55 in the name and notes, with no `style_scores`: the bowl, the linen towel, and the kitchen-sconce copy. Per FB55 they go to the designer before any room or price.
- **The registry** still has the bowl and towel pids as `seen` (this run did not use `mark`). The sconce pid already has `card`.
- **Supplier files written by the tool:** `data/sources/cj/<pid>.json` for the 14 products opened and the freight quotes, `data/sources/cj/queries/` for the searches, and `last_seen` in `data/sources/seen.json`.
