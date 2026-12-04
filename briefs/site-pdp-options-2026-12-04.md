# Brief: the product page with options and sizes (frontend-dev, 2026-12-04)

## The owner's request
FB45, 2026-12-04: "נבנה במקביל את דף המוצר שנותן את האופציות, גדלים וכו".

The owner will take the site to shops and agencies to win partners (FB43), so the product page must look complete and trustworthy.

## What already exists
`site/web/src/pages/Product.tsx` already has:
- `OptionPicker`, `PackPicker`, `variants.ts` (`defaultVariantId`, `variantView`, `variantPackPrice`);
- the gallery, `SafetyRow` and `Waitlist`;
- and the room's option shown first.

Start with an audit of what works and what's missing, then build on it. No rewrite.

## What to build
1. **Option axes from the card.**
   - The source is `options.skus[]`, with axis names from `sku_property_name` and labels in Hebrew via `scripts/sourcing/options.py` and the catalog.
   - Show each axis as its own picker: colour as swatches with the option image, size as chips.
   - Disable a combination that doesn't exist or is out of stock, with a short Hebrew reason.
   - Price, stock and shipping time update per SKU.
2. **Sizes.**
   - Show the product's dimensions for the chosen SKU.
   - A small size guide per category:
     - **curtains:** width × drop, panels per window, and a note on double doors;
     - **rugs:** the size against the seating area;
     - **bedding:** bed sizes.
   - Text and layout only; no new images.
3. **Curtains need the most care,** because the owner is adding curtain wheels now (FB45).
   - Width and drop as two axes.
   - A quantity hint for a pair or double doors.
   - Roll-up blinds versus panel curtains.
4. **"Coming soon" products** (FB43: the placeholder rugs, and later sofas and tables).
   - A product page that says "בקרוב, ממבחר החנויות השותפות", with no price and no cart.
   - Use `Waitlist` only if EMAIL1 allows; otherwise none.
   - The room's picture and the style it belongs to.
5. **From the tour to the page and back.**
   - The hotspot or wheel option opens the product page with that exact SKU preselected.
   - "חזרה לחדר" returns to the same room and the same wheel choice (`site/web/src/tour/choices.ts`).
6. **Share build.** No supplier names, ids or links (the share aliases and `site/tools/share/supplier-patterns.json`), and no print close-ups (PR1).

## Tests
- vitest for the axis logic: impossible combinations, price per SKU, and the default from the room.
- One e2e: from a wheel option to the product page, change the size, and back to the room with the choice kept.

## The release
- Run `python3.12 scripts/release.py`. Every check must pass. The output is `site/.generated/release-plan.json`.
- Don't publish; the coordinator publishes.

## Rules
- Don't touch `assets/renders/` or the cards' prices.
- Hebrew text: short and clear, right-to-left.
- `git add` your files and don't commit. No stash, checkout, reset, mv or rebase.
- If a tool call is denied, stop and report.
- **Your summary:** Hebrew, at most 6 lines, with 2–3 screenshots (deviceScaleFactor 1) in the scratchpad: a curtain, a rug placeholder and a product with colour × size.
