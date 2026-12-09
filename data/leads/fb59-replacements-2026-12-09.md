# FB59 round: replacements for the pleated pendant, the IDANA coffee table and the Fox Home candle (sourcing-agent, 2026-12-09)

**Basis:** FB59 (2026-12-09). The pendant: "תחפש אחר ואם לא אז נפחית טיפה מהמחיר". The Israeli retailers' products: "Replace them with our products". Also FB43 (buyable, 40% floor), FB55 (precedent, tolerance) and S2B (lighting: CE, and ת"י 20 before the first sale). Context and market prices: `data/economics/prices-site-unpriced-2026-12-09.md`.

**Out of scope:** the two W0 rugs (Fox Home Connie, IKEA TIDTABELL). They become FB43 "coming soon" placeholders.

**Method:**
- **CJ:** only `python3.12 scripts/sourcing/cj_source.py` (search, product, freight, check, mark), run `fb59-cj-2026-12-09`, at least 1.6 s between calls (one product call hit a 429 when two pids went in one call; after that one pid per call).
- **Israel:** public pages and the market figures already in the repo, with no contact.
- **AliExpress:** web search only, with no AE page opened. The token is expired, so AE leads are marked "AE, to check by API".
- **Photos:** supplier photos were looked at in the scratchpad only. None is in the repo.
- **Margins:** the studio formula (`site/shared/src/pricing.ts`, `unitEconomics`): 3.3 ILS/USD, VAT 18%, card 2% + ILS 1.2, returns 8%, before CAC (CAC ILS 100 / 1.4 items = ILS 71.43). As a check, it gives the current pendant the sheet's numbers (ILS 519 = 40.3%, 459 = 33.8%, 499 = 38.3%).
- **Prices:** every price below is a proposal, **not approved**. No row was written to `data/economics/products.json`.

**40% screen:** contribution = net − landed − fee − returns, so 40% needs landed ≤ price / 2.36 − 1.2.

| Product | Market price used | Max landed for 40% |
| --- | --- | --- |
| Pendant | ILS 460 (top of 315-460) | ILS 192.3 (USD 58.28) |
| Pendant | ILS 390 (Nord Light) | ILS 162.9 (USD 49.35) |
| Coffee table | ILS 5,000 (IDANA Olia itself) | ILS 2,102 (USD 637) |
| Coffee table | ILS 2,790 (cheapest IL solid-wood 120-130) | ILS 1,172 (USD 355) |
| Candle | ILS 149.90 (Fox Home list) | ILS 61.9 (USD 18.75) |
| Candle | ILS 89.94 (Fox Home sale) | ILS 36.6 (USD 11.10) |

## Bottom line
| Product | Result | What the owner can decide |
| --- | --- | --- |
| **Pleated pendant** | **No replacement found.** No CJ fabric pendant states CE. The scalloped bells are bulky, so CJ quotes no economy line: USD 226-373 freight. The only cheap-freight pleated one (a 40 cm "flower wave") also has no CE and gives the same margin as today's pendant | "Lower the price a bit": ILS 469 = **35.0%**, ILS 489 = **37.3%** (table below). **CE is still missing at any price,** so it stays "not for sale yet" until a CE document arrives (S2B) |
| **IDANA Olia coffee table** | **No route through our suppliers.** CJ ships tables to Israel by DHL only: USD 354 for a 7 kg flat-pack, USD 666 for 40 kg, USD 1,007 for 23 kg in a large carton. A US-warehouse solid-oak table gets no Israel option at all | Keep "not for sale yet". Realistic routes: an Israeli maker or importer at a partner price (owner contact), or the FB43 "coming soon" slot for tables |
| **Fox Home Hiba candle** | **One candidate, carded:** a matte beige footed ceramic candle cup, 11.7 × 7.4, CJ, tracked. **43.2% at ILS 99**, inside the Fox Home band (ILS 89.94-149.90) | The designer checks the fit (smaller than the envelope, footed form). The price is the owner's |

## 1. The pleated fabric pendant (`pendant-cj-scalloped-pleated-bell`, D1 V3 and the M0-W pendant wheel)
**Target:** a scalloped or pleated fabric bell in warm white or cream, d 45-55 and shade height up to 30 (D1 envelope, `data/slots/dining-room.json`), CE, hardwired, and no chrome (Bible). 40% at ILS 460 or less.

### Fallback: the current pendant at a lower price
CJ vid 2601120857281610700 (`CJYD272605101AZ`), USD 29.52 + CJPacket Eub USD 35.88 (12-50 d) = **landed ILS 215.82**. Market ILS 315-460.

| Price | Margin | Contribution | After CAC | vs the top of the market (460) |
| --- | --- | --- | --- | --- |
| ILS 459 | 33.8% | ILS 131.66 | ILS 60.24 | inside |
| **ILS 469** | **35.0%** | **ILS 139.26** | ILS 67.83 | +2.0% |
| **ILS 489** | **37.3%** | **ILS 154.45** | ILS 83.03 | +6.3% |
| ILS 499 | 38.3% | ILS 162.05 | ILS 90.62 | +8.5% |
| ILS 519 (today's 40%) | 40.3% | ILS 177.24 | ILS 105.82 | +12.8% |

- ILS 469 and 489 are both within FB55's 10% tolerance. That tolerance was set for the five FB55 products only, so either price is the owner's exception.
- **CE:** the listing says "Voltage: 220V" only. A lower price does not make it buyable. Before the first sale it needs a CE document and ת"י 20 (S2B). A CE question to CJ is allowed (c.3), but only by the owner or with his approval (d.8).
- **The card is still `rejected`** (chrome canopy, sleeve and bead; 2026-11-07), though it is a wheel option. That mismatch is the designer's.

### Ranked: what was found
| # | Item | Source | Cost | IL freight | Landed | 40% price | Margin at ILS 460 | CE | Fit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ref | Scalloped pleated bell 45 × 30 (today's option) | CJ pid 2601120857281610500 | USD 29.52 | Eub USD 35.88, 12-50 d, tracked | ILS 215.8 | ILS 519 | 34.0% | not stated ("220V") | In both wheels today |
| 1 | Pleated "flower wave" pendant, 40 cm, brass canopy (`CJYD214971305EV`, vid 2409290953571607000) | CJ pid 2409290953571606200, listedNum 72 | USD 45.11 | **Eub USD 19.11, 12-50 d** (flat carton 42 × 42 × 15). Liquid Line USD 95.21, To Door 96.86, DHL 295.58 | ILS 211.9 | ILS 509 | **35.0%** (ILS 390: 25.2%) | **not stated** ("free LED three-colour light") | Pleated fabric with a wavy hem, but a loose flower form, not a bell. 40 is under D1's 45-55. The 50 cm (USD 51.58, carton 52 × 52 × 15) was not quoted. Same margin as today, and no CE: **not better, no card** |
| 2 | Scalloped petal bell 40 × 35, walnut cap and ball (`CJYD254059301AZ`, vid 2509241102291609500; also 50 × 40, 60 × 40) | CJ pid 2509241102291609300, listedNum 11 | USD 51.08 | **No Eub** (carton 49 × 49 × 28). Sensitive USD 226.08, 22-27 d; To Door 231.28; DHL 517.10 | ILS 914.6 | ILS 2,179 | −145% | not stated ("220V") | The closest form: a scalloped petal bell, and walnut instead of chrome (a better Bible fit). But a coiled black rise-and-fall cord, a thin brass hoop, and height 35 > 30. **Fails on freight** |
| 3 | Scalloped two-tier fabric drum 45 × 34 (vid 2601120800011602500; also 55, 65) | CJ pid 2601120800011602300 | USD 43.27 | Sensitive USD 372.97; To Door 378.16; DHL 486.76 | ILS 1,373.6 | ILS 3,269 | −263% | not stated ("≤36V") | A drum, not a bell; fails on freight |
| 4 | Fabric drum on a gold, black or chrome body, 40/50/60 | CJ pid 2611090829481605600 | USD 34.72-53.82 | not quoted | | | | not stated | A tiered drum (the wheel already has one); chrome option. Not quoted |

**CJ, looked at and not opened:** the shade-only listing 2601070941311620200 (35 styles, all 24-36 cm wide: velvet, tassel, printed); 39D3E05D… pleated hotel shade (bottom 24, seen in October); and 2606101042451600000 (pleated cone, rejected in October as a known design). The other hits were jewellery, glass, rattan and crystal. 10 searches: "pleated fabric pendant light", "scalloped pendant light", "pleated lampshade chandelier", "French pleated fabric chandelier", "pleated pendant lamp", "scalloped lampshade", "pleated fabric lamp shade", "fabric pendant lampshade large", "pleated chandelier shade cloth". "pendant cord set E27" returned jewellery.

**Why CJ cannot do it:**
- **CE:** none of the CJ fabric pendants opened in this round (4), and none of the 8 CJ pendant cards in the repo, states CE. CJ listings give "Voltage" only. The CE-declared pendants in the repo are all AliExpress (seller attribute).
- **Freight:** a 45 cm bell in a rigid carton (48-61 cm a side) gets no Eub to Israel. The next line is USD 226 or more, which alone is above the ILS 192 cap. Only a flat carton (height 15) got Eub.

### AliExpress: leads only, "AE, to check by API"
| Lead | What the web search showed | Why it is worth a quote |
| --- | --- | --- |
| aliexpress 3256808413962735, "French Cream Chandelier Nordic Medieval … Fabric Retro Master Cloth Pendant Lights" | 40-80 cm, warm or cold light. Price unclear in the snippet ("USD 24 off USD 149"). CE unknown | The same French cream fabric family as today's bell, from an AE seller (AE sellers usually state CE as an attribute) |
| aliexpress 3256808999474696, "E27 Retro Fabric Petal Lampshade" | Shade only, creamy or khaki. Size unknown | The scalloped petal shade of rank 2 above, sold flat without electrics: see route B |
| aliexpress 3256802108854768, "Pleated Fabric … Lampshade E27" | Shade only, 25-44 cm. Cream not confirmed | A pleated drum shade near 45: see route B |

**Route B, shade plus a certified set** (the model already used in `pendant-aliexpress-scalloped-pleated-shade-26-ivory`):
- **How it works:** the shade has no electrics. The CE requirement then sits on the E27 pendant set. The earlier cards used IKEA HAVSDJUP (CE stated on the IKEA Israel page; ת"י 20 not stated), costed at ILS 48 with local pick, pack and delivery (`data/economics/fulfillment-research.md` model, not verified).
- **The screen:** at ILS 460, shade + its freight must stay at or under **ILS 144 (USD 43.7)**.
- **The catches:**
  - It needs a local packing step, which the studio does not run yet (E1).
  - IKEA is itself an Israeli retailer. FB59 may want a supplier's CE set instead.
  - No shade of 45 cm with a price was found in this round.

## 2. The IDANA Olia coffee table (`coffee-table-idana-javorina-olia-natural`, M0-W)
**Target:** natural solid oak (or a wood of the same tone), about 120 × 65 × 38, rectangle with soft corners, waterfall or slab legs, light-looking (FB12, FB12-T: "סטיילי אבל לא כבד"). Bible: no rustic, reclaimed or industrial wood, no hairpin legs.

**The Israeli market for a solid-wood 120-130 table** (cards already in `data/products/living-room/coffee-table/`): Rahiti Teva Upsula 130 ILS 2,790; Turkiz Resort oval 130 ILS 2,880; Nalla Chile 120 ILS 3,290 (travertine top); IDANA Rowico ILS 4,788; IDANA Tintin 120 ILS 4,900; **IDANA Olia ILS 5,000**; Tollman's Boomerang 126 ILS 6,257.

### CJ: the shipping facts (all quoted 2026-12-09)
| Item | pid / vid | Cost | Packed | IL freight | Landed | 40% price | At ILS 5,000 | Fit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Small solid-wood table 80 × 40 × 35 | 1638466531141103616 / 1638466531216601088 | USD 17.31 | 7.2 kg, 83 × 43 × 12 | **DHL only, USD 353.56** | ILS 1,224 | ILS 2,919 | (60.7%) | Too small, a shipping reference only |
| Round 76 cm, cream top on walnut legs | 2509110627491600900 / 2509110627491601100 | USD 214.93 | 40 kg, 80 × 40 × 30 | **DHL only, USD 666.42** | ILS 2,908 | ILS 6,919 | 21.0% | Wrong form |
| Rustic beam blocks on an iron frame, 104 × 50 | 1554280007130951680 / 1554280007214837760 | USD 181.77 | 23 kg, 120 × 52 × 52 | **DHL only, USD 1,006.68** | ILS 3,922 | ILS 9,329 | −2.9% | Rustic and industrial: out |
| Solid oak MCM 2-tier, 100 × 50 × 44 (US warehouse, `CJFU`) | 2051574863170789377 / 2051574864773013505 | USD 137.47 | 11.9 kg, 105 × 54 × 14 | **No option to Israel** | — | — | — | A shelf and splayed legs; out |

- **What this means:** from CJ, any table goes to Israel by DHL express only, and the price follows the carton's volume. Olia itself is 40 kg flat-packed. A comparable 120 × 65 oak table would cost about USD 650-1,000 to ship, on top of a factory price of USD 200-300. That gives 40% only at about ILS 7,000-10,000, against a market of ILS 2,790-5,000.
- **The US and EU warehouse listings** (vidaXL-type "Coffee Table 100x Wood Material", mostly engineered "Sonoma oak") are chipboard or pine. The one solid-oak US table opened gets no Israel option.
- **5 searches** ("solid oak coffee table", "solid wood coffee table rectangular", "waterfall coffee table wood", "Nordic solid wood tea table living room", "Japanese oak log coffee table") found no solid-oak waterfall table in China at all.

### AliExpress
- **No fit with an item ID.** The web search returned category pages, a rock-slab top table (3256812324669907, not wood), a rustic oval with drawers (3256812048851847) and an oak side table (3256803168769249, too small).
- AE furniture over about 20 kg usually has no Israel line. When the token returns, the AE DS freight call for Israel is the first test, before any card.

### Realistic routes (for the owner; contact only through him, d.8)
1. **An Israeli maker or importer at a partner price,** with its own delivery (the FB43 partner model). To give 40% at ILS 5,000, the trade price including delivery must be ILS 2,102 or less: 42% of IDANA's retail price. For IDANA that is a deep discount; a workshop that makes the table itself is more likely to meet it.
   - **For comparison,** buying Olia at retail (ILS 5,000 + ILS 450 delivery) and selling it at ILS 5,000 is −39.0%.
2. **FB43 for tables:** the rendered Olia stays as a "coming soon" partner slot, like the rugs. FB43 named tables as a possible later case. That is the owner's decision.
3. **A pallet to a warehouse in Israel (E1)** only makes sense at volume (20-30 units a month), so not now.

## 3. The Fox Home Hiba candle (`nightstand-objects-foxhome-hiba-ceramic-candle-500g-cream`, W0 desk)
**Target:** a candle in a ceramic bowl, cream to sand, matte; envelope d 14-19, h 6-10 (`data/slots/work.json`). The Hiba is rendered at ×0.70, so it reads about 12.6 wide in W0. Bible: no print, pattern or text; no pure white. Studio rules c.1: the candle wax is filler, and the vessel is the product (as in bath/candle).

| # | Item | Source | Cost | IL freight | Landed | 40% price | Margin at market | Fit | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | **Matte ceramic footed candle cup, 11.7 × 7.4, 430 ml, Beige** (`CJJT137211302BY`, vid 1467381170412064769) | CJ pid 1467381170340761600, listedNum 230, re-read today at USD 3.31 | USD 3.31 | **CJPacket Eub USD 8.14, 12-50 d, tracked.** Faster: Liquid Line USD 10.44, 9-23 d; To Door 15.86, 11-18 d | **ILS 37.79** | **ILS 99** (43.2%) | **ILS 89.94: 38.5%. ILS 99: 43.2%. ILS 119: 51.0%. ILS 149.90: 59.0%.** With Liquid Line: 40% from ILS 119 | Beige #D9C8AE = the Bible's travertine-limestone swatch (#D8C8AE); matte. **Against:** 11.7 wide is 16% under the envelope (7% under the rendered Hiba), and it is a bowl on a short foot, not the Hiba's low straight cylinder. Packing list "Candle cup ×1", but the photos show it filled: confirm before sale whether wax is included. Warm-modern 7.0 on the bath card | **card** `desk-candle-cj-matte-footed-ceramic-cup-12` |
| 2 | Fluted matte ceramic bowl 17.5 × 6, "candle vessel", black, white or cream | CJ pid 1493046314123005952 (cache, October) | USD 5.87 | not quoted | | | | Size inside the envelope; fluted ceramic is a Bible material. But it has a central taper socket: a taper holder, not a poured candle, and the taper breaks h 6-10. Only one variant (YBH2019, colour not named) is in the API | near miss, no card |
| 3 | Two-wick ceramic bowl candle 13 × 6 | CJ pid 1737744876676059136 | USD 4.11 | **no option to Israel** (khaki) | | | | Printed text "LOVE YOUR LIFE" (Bible: no text); no cream (magenta, light grey, black, khaki) | rejected |

**CJ, opened and rejected:** 1515170522877931520 (taper holders, donut and arch), 2507060817331613500 (printed apples and stars, 10 cm), 2608100932431602400 (floral print on a wooden ball base), 1698245264525496320 (painted cups 8 × 8.8). 10 searches ("ceramic scented candle", "scented candle ceramic bowl", "ceramic jar candle cream", "three wick candle ceramic", "large ceramic candle bowl", "soy wax candle ceramic vessel", "matte ceramic candle jar", "wooden wick candle ceramic", "ceramic bowl candle", "large aromatherapy candle ceramic cup"). CJ has no wide, low, cream, filled candle bowl of 14-19 cm.

**The market:** Fox Home sells the Hiba (filled, 500 g, 18 × 18 × 7) at ILS 89.94 on sale and ILS 149.90 list. Empty ceramic candle vessels in Israel sell at ILS 109-129 (Fine Lab, from the round5 card), and the candle-holder median is ILS 89 (`market-prices.json`). Under ILS 299 the customer also pays ILS 29 delivery, which raises the contribution.
- **After CAC,** a single cup at ILS 99 is −ILS 35.21. The ILS 29 delivery fee, or a second item in the order, covers part of it.

**AliExpress:** no item ID surfaced in the web search (only category pages and wax). For the API, when the token returns: "ceramic candle bowl 3 wick", "matte ceramic candle jar 15 cm", in beige or cream, tracked to Israel.

## What the coordinator can take to the owner
1. **The pendant:** no CE alternative was found. The choice is ILS 469 (35.0%) or ILS 489 (37.3%) as an exception. Either way it stays "not for sale yet" until a CE document arrives (S2B), so a CE question to the CJ seller (owner's approval) comes first. If the AE token is renewed, quote the three AE leads, and route B, first.
2. **The coffee table:** "not for sale yet". The realistic choices are an Israeli maker at a partner price (needs ILS 2,102 or less delivered, for 40% at ILS 5,000), or FB43 "coming soon" for tables. Our suppliers cannot ship a table to Israel at a sane cost.
3. **The candle:** the beige footed cup at about ILS 99 (43.2%), after the designer's ruling on size and form. Until then the slot is "not for sale yet".

## Budget and checks
- **CJ:** 49 calls, 1,490 points: 25 searches, 15 product reads (one returned a 429, one `--force` re-read of the candle cup to confirm price and stock), and 9 freight quotes. No `source`, `source-status` or `source-batch`. The run cap was 60 calls.
- **AliExpress:** 0 API calls. Web search only; no AE page was opened.
- **Registry (`data/sources/seen.json`):**
  - **rejected, 13 pids:** the pendants 2509241102291609300, 2601120800011602300, 2611090829481605600 and 2601070941311620200; the tables 2509110627491600900, 2051574863170789377, 1554280007130951680 and 1638466531141103616; the candles 1515170522877931520, 2507060817331613500, 1698245264525496320, 2608100932431602400 and 1737744876676059136.
  - **seen, with the freight note:** 2409290953571606200.
  - **card:** 1467381170340761600 (the new card added to its card list).
- **`python3 -I scripts/sourcing/options.py validate`:** 555 cards with options, 0 invalid. The new card's options are a copy of the bath card's (`source: api`). Required fields and enums were checked against `data/product-card.schema.json` by script (no jsonschema module in the environment).
- **Not changed:** `data/economics/products.json`, the selections, the slot files, the existing cards (the pendant, Olia and Hiba included), the Bible and the binding documents.

## Files
- `data/products/work/desk-candle/desk-candle-cj-matte-footed-ceramic-cup-12.json` (new, `candidate`, "FB59 candidate" in the name and notes, no `style_scores`).
- `data/leads/fb59-replacements-2026-12-09.md` (this file).
- `data/sources/seen.json`, `data/sources/cj/<pid>.json` for the 13 products opened today and the two updated caches (1467381170340761600, 2409290953571606200), and 25 search caches under `data/sources/cj/queries/`.

Sources (public web search results only): https://www.aliexpress.us/item/3256808413962735.html , https://www.aliexpress.us/item/3256808999474696.html , https://www.aliexpress.us/item/3256802108854768.html , https://www.aliexpress.us/item/3256812324669907.html , https://www.aliexpress.us/item/3256812048851847.html , https://www.aliexpress.us/item/3256803168769249.html
