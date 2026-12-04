# AliExpress round: boho blind, curtain wheels, the bath dispenser and the four-style AE gaps (sourcing-agent, 2026-12-04)

Scope, in the coordinator's order: (1) the boho reed or bamboo blind (BOHO-Q1, FB44); (2) FB45, curtain options for the curtain wheels of the warm-modern house (and the new styles where the budget allowed); (3) the pending AE dispenser card in the warm-modern bath; (4) the rows with `AE` in `route` in `data/leads/four-styles-gaps-2026-12-01.json`, in the order Mediterranean, Japandi, modern country, boho. Rugs (FB43) and art prints (PR1) were skipped.

Method: the official AliExpress DS API only, through `scripts/ae/ds.py` (run `ae-styles-2026-12-04`). Ship-to IL, prices in USD as the API returned them. No page scraping, no seller contact, no supplier image in the repo (photos were looked at in the scratchpad only; HEX values are colour estimates from the seller photos). Every card is `status: candidate`, `usage_rights: unclear`, with `options` (all SKUs) written by `ds.py card`; a few axes were relabelled by hand (noted in the card). `style_scores` hold a first estimate only ("first estimate, sourcing-agent 2026-12-04"); master-designer confirms. Margins use the studio formula (`scripts/economics/no_loss.py`: rate 3.3, VAT 18%, card 2% + ILS 1.2, returns 8%); every price below is a proposal, **not approved**.

FB43 test on each card: active listing (onSelling, stock), a shipping quote to IL for the room SKU, and a price that leaves a margin. "Below floor" = positive margin under 40% (VR1; allowed only as a flagged h.11 exception).

## Budget
- **AE calls: 86** (28 search, 37 product, 21 freight), all in one run, under the run cap of 150 and far under the daily soft stop (9,600). No budget stop, no auth error.
- Registry: 157 of 556 search hits were hidden because they were already seen. `--force` was used twice, both on items that already had a status: the dispenser (`1005011549888151`, card, to refresh a 2026-10-11 price) and the modern-country lead `1005012396864609` (seen 2026-10-11, cache stale).
- Freight errors: `DELIVERY_RATE_LIMIT_FOR_SINGLE_PRODUCT` on three items; one retry each (`--no-cache`). Two then quoted; one still failed and was dropped (`1005009332649616`).

## 1. Boho blind for the double doors (BOHO-Q1): 4 cards, best 2

The opening: W-living 180 wide, head 2.70 (`docs/house-plan.json`). No AE listing found is wider than 100, so the answer is **two blinds side by side, one per door leaf, 90 x 250**, hung at the head and rolled to half (lower edge 1.60-1.80, Bible 7). All are cord-lift: not for the kids' rooms (EN 13120).

| # | Card | Item | Room SKU | Price / blind | Shipping to IL | Margin | FB43 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `curtains-aliexpress-natural-reed-roller-blind` | 1005012951954660 | 90x250 (12000059845228744) | 69.59 | free, 22-29 d (only option) | pair ILS 798 = 21.4%; 40% at ILS 1,099 | **Buyable, below floor.** Coarse reed, the Bible's look. New listing, 0 reviews |
| 2 | `curtains-aliexpress-carbonized-reed-roller-blind` | 1005006745239952 | 90x250 (12000038166807603) | 70.49 | 9.84, 19-26 d (only option) | pair ILS 899 = 21.5%; 40% at ILS 1,239 | **Buyable, below floor.** Same blind, same photos, store with reviews (5.0, 6) |
| 3 | `curtains-aliexpress-bamboo-roller-blind-beige-tape` | 1005010798302563 | beige 95x200 (12000053539934729) | 76.59 | 9.84, 22-29 d (after one retry) | pair ILS 899 = 16.2% | Buyable, below floor. Fine split bamboo, pale; tallest is 200 |
| 4 | `curtains-aliexpress-waterproof-bamboo-roller-blind` | 1005012953807183 | beige 90x250 (12000059832197516) | 172.59 | free, 22-29 d | break-even ILS 751 a blind | **Not buyable** at its price (kept for the record, h.12) |

- **Best:** #1 (reed, free shipping, cheapest), then #2 (the same blind from a reviewed store, as a backup seller). #3 only if the designer prefers fine bamboo slats.
- **Price problem:** the only priced Israeli comp is Decorel's bamboo roll blind, 180x160 at ILS 420 (`four-styles-il-blockers-r2-2026-12-03.md`). The 40% price for the pair of 90x250 reed blinds is ILS 1,099; break-even ILS 606. At ILS 399 a blind (ILS 798 the pair) the margin is 21.4%. The slot has no alternative at 40%, so this needs the owner's h.11 exception or a higher price ("above market" flag). A shorter drop is cheaper: 90x200 at 59.09.
- **Rejected:** `1005010240847186` (bamboo roman, widest 55); `32985683067` (custom only, 433.55 a blind); `1005011673359704` (jute roman, custom only, unrated store); `1005010183678162` (nylon wind chime); `1005009747210786` (custom, "contact seller before order"); `1005009332649616` (wide-slat bamboo 90x250 at 91.99, no IL freight twice).
- Found 4, not 6: AE text search returns few real reed or bamboo roller blinds (most hits are car shades and blind-box toys), and the door sizes are expensive.

## 2. Curtain wheels (FB45): 3 new cards, shared by the house curtain family

**Defaults confirmed** (`grep -rn curtains` in `assets/renders/*/warm-modern/**/manifest*.json`):
- living-room: phase2 manifests (r3-r12, fb12, lfix, basket) carry `curtains-aliexpress-beige-linen-sheer-curtains-554205` (marked default in M0 `manifest-r12`), with `curtains-cj-japanese-linen-half-shade` in r7-r9, fb12 and lfix; the fb13 manifests (wheel, wheels-r1/r2, pecan) carry `curtains-aliexpress-linen-blend-s-fold-180502`. `data/selections/living-room.warm-modern.json` names 180502 the default since 2026-11-11.
- master (stage1 and mb1), work (stage1) and dining (stage1): `curtains-aliexpress-linen-blend-s-fold-180502`, default.

The slot files say every room uses "the house curtain family" (`data/slots/master.json`, `dining-room.json`), so the three cards below are one family, written once in `data/products/curtains/` with `rooms` = living-room, master, work, dining-room. Each is one axis from 180502 (ivory #EDE7DB sheer, hook heading): **tone**. All three have a hook heading for the recessed track. No heavier-weight option was found at 260-270 (every thick linen-look listing stops at 250; see the rejections).

| Card | Item | Room SKU | Panel | Price | Shipping to IL | Pair (living, master, work) | One panel (dining) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `curtains-aliexpress-sand-linen-look-sheer-hook-265` | 1005013039024591 | 150x265, tape for hooks | sand-oat #D7CBBB, polyester linen look | 18.77 | free, 26-33 d | **ILS 299 = 40.3%: buyable at 40%** | ILS 169 = 45.6% |
| `curtains-aliexpress-caramel-linen-sheer-hook-260` | 1005012631577659 | "multicolor" 140x260, hooks tape | caramel-sand #B59A80, 220 gsm | 27.19 | 1.99, 9-16 d | ILS 349 = 26.3% (40% at ILS 449): below floor | ILS 199 = 31.8% |
| `curtains-aliexpress-japanese-tan-linen-sheer-200x260` | 1005013079529074 | 200x260, hooks tape | tan #A48D7C, vertical slub, 60 gsm | 42.09 | 1.99, 9-16 d | 2 panels ILS 499 = 22.1%: below floor | ILS 249 = 20.1% |

Hem: 265 leaves about 17 cm above the floor from the 2.82 fabric top, 260 leaves 22 cm (as the Japanese half-shade, WM-C3).

### Curtain wheels, per room
- **living-room (M0-W, a pair):** sand-oat 265 (the tone step, the only one at 40%); caramel 260 (the darker "curtain 3" the selection asked for); tan 200x260 (texture and tone).
- **master (MB0/MB1, a pair):** sand-oat 265; caramel 260.
- **work (W0, a pair, one stack seen):** sand-oat 265; tan 200x260 (one wide panel per stack).
- **dining (D1, one panel):** sand-oat 150x265 (ILS 169); caramel 140x260 (ILS 199).

### New styles (from the same cards, no extra calls)
Their curtain picks in `data/selections/living-room.<style>.json` already have 3 each (gap: none), so no separate search was run. First scores on the cards:
- **Mediterranean:** sand-oat 7.5 (close to the default sand linen #E2D3BC); tan 6.5.
- **Japandi:** tan 7.5 (sheer, vertical slub, near stone #A39D93); sand-oat 7.0; caramel 6.5.
- **Modern country:** sand-oat 6.5 and caramel 6.5, with the ring SKU (Grommet Top) for the Bible's brass rod.

**Opened, no card:** `1005009347143308` (flax blend 150x270 hooks, 40.50; the only IL shipping is 74 days, no tracking; a card was written and removed); `1005002359541531` (drops 245); `1005007906102431`, `1005006954941239`, `1005013421456965` (drops 250); `1005008856658050` (43.87 a panel); `1005013271207349` (0 sold); `1005004743754386` (striped); `1005009239647618` (store 4.1).

## 3. The pending dispenser (warm-modern bath)
`data/products/bath/shower-dispensers/shower-dispensers-aliexpress-sand-coarse-pottery-pump-bottle-set3.json` (item 1005011549888151, SKU A 12000055889954680). The card had a 2026-10-11 price and a shipping quote borrowed from SKU B. Refreshed today:
- **Price:** SKU A **10.25 USD** (was 9.98), stock **4** (one set of 3 only: risk); SKU B 9.89, stock 53. Active, 40 sold, 5.0 (3).
- **Shipping to IL (SKU A, qty 1 and qty 3):** 1.99 USD, AliExpress Selection Standard Fast for Special Goods, 10-17 days, tracked; the only option.
- **Margin, set of 3:** landed ILS 108.0; ILS 229 = 33.3%, ILS 249 = 37.9%, **ILS 269 = 41.7%**. Proposed ILS 269 for three (about ILS 90 each, inside the comps of round5). Buyable under FB43, with the stock risk. `price.suggested_retail` = 269, marked a proposal in the notes; `data/economics/products.json` has no row for it yet.

## 4. The AE gap rows of the four styles

| Style | Row (need) | Cards | Candidates (price, shipping, FB43) |
| --- | --- | --- | --- |
| Mediterranean | framed-art (2) | - | **Skipped:** art prints (PR1). No other AE row in this style |
| Japandi | pouf / floor cushion J2 (3) | - | **Not run:** filled by CJ on 2026-12-02 (3 cards); the AE leads are 30 cm (under the 45-50 envelope) |
| Japandi | wall-decor, linen scroll (3) | 0 | **Empty.** Two searches: macramé, printed scrolls and bare rods only |
| Japandi | magazine-holder (3) | 0 | **Empty.** Two searches: furniture and organisers. The row's lead `1005012782060549` was rejected in October (loses money) |
| Modern country | picture-lights (3) | 1 | `pool-aliexpress-satin-gold-rechargeable-picture-light-40`: 23.89, free 12-19 d; pair ILS 379 = 40%: **buyable**. Satin gold bar, battery, remote; CE is a seller claim. Twin seller `1005009021919861` as backup |
| Modern country | cushions, block-print floral (1) | 0 | **Empty for this palette.** The lead `1005011530710046` was rejected (rating 2.3, polyester). The only real block print found is rust (card in the boho row) |
| Modern country | candle-holders (1) | 3 | `candle-holders-aliexpress-ridged-chamberstick-swan-handle-bronze`: 6.79, 1.99 9-16 d; pair ILS 129 = 41.5%: **buyable** (best: chamberstick, 13 cm dish, antique bronze). `...-ring-handle-chamberstick-gold`: 4.33, 1.99 9-16 d; pair ILS 99 = 46.3%: buyable, gloss gold, 9 cm. `...-antique-bronze-taper-holder-curved-handle`: 10.45, 1.99 9-16 d; pair ILS 149 = 28.9% (40% at 189): below floor, new store |
| Modern country | tray, scalloped (2) | 0 | **Empty.** One search: a wavy oval tray in dark walnut (store 3.9) and a water-hyacinth basket-tray, both rejected |
| Boho | candle-holders (3) | 0 new | **Empty for pillar holders.** The brass glass-dome lantern pair (`1005012061018696`) ships only by the seller's method in 60 days (card removed); the bestseller `1005012067066852` is gone (ITEM_ID_NOT_FOUND). The modern-country bronze chamberstick carries a boho 7.0 (tapers, not pillars) |
| Boho | pouf (2) | 0 | **Empty.** Every leather pouf cover on AE is PU (the row wants real leather); kilim hits are printed cushion covers |
| Boho | cushions (1) | 2 | `cushions-aliexpress-loop-tufted-half-arch-rust`: 13.15, free 12-19 d; ILS 109 = 40% (ILS 99 = 36.5%): buyable, tufted arch in rust and mustard on ivory. `cushions-aliexpress-rust-block-print-ruffle-cotton-set2`: 15.06 the pair, 4.26 19-26 d (fastest 26.23, 18-20 d); ILS 179 the set = 46.8%: buyable but **stock 2** |

**Empty gaps:** Mediterranean framed-art (PR1, by rule); Japandi wall-decor and magazine-holder; modern-country block-print cushions (clay-rose on ivory) and the scalloped tray; boho pillar candle-holders and the pouf.

## Files
- New cards (13): `data/products/curtains/curtains-aliexpress-{natural-reed-roller-blind, carbonized-reed-roller-blind, bamboo-roller-blind-beige-tape, waterproof-bamboo-roller-blind, sand-linen-look-sheer-hook-265, caramel-linen-sheer-hook-260, japanese-tan-linen-sheer-200x260}.json`; `data/products/candle-holders/candle-holders-aliexpress-{ridged-chamberstick-swan-handle-bronze, ring-handle-chamberstick-gold, antique-bronze-taper-holder-curved-handle}.json`; `data/products/pool/picture-lights/pool-aliexpress-satin-gold-rechargeable-picture-light-40.json`; `data/products/cushions/cushions-aliexpress-{loop-tufted-half-arch-rust, rust-block-print-ruffle-cotton-set2}.json`.
- Updated card: the bath dispenser (above).
- Registry and cache: `data/sources/seen.json`, `data/sources/aliexpress/<id>.json` and `data/sources/aliexpress/queries/`.
- `python3 -I scripts/sourcing/options.py validate`: 538 cards with options, 0 invalid.
