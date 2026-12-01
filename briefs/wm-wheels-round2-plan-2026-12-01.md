# Brief: wheels round 2, the plan to finish every wheel and every product (master-designer, 2026-12-01)

## Why
FB36 (`docs/studio-rules-digest.md`): the owner wants every wheel done "until all products are embedded", with shorter and more orderly work. The owner approves one cap for the rest of the wheels, so the plan must give one total, in batches.

## Inputs
- `docs/proposals/wm-wheels-plan-2026-11-28.md`: the round 1 plan.
  - The price list: an edit is 400 and a studio still about 320; a 3-option wheel is 1,760.
  - Chapter 4 lists the gaps, 5.3 the additions, and 9 what is done.
- What is live:
  - `site/tools/tour/*.warm-modern.json` and each room's `manifest-wheels-r1.json`;
  - `assets/renders/wheel-studio/warm-modern/manifest.json`;
  - `site/tools/studio-exclude.json`;
  - `site/.generated/studio-missing.json`: the 26 products shown by name only.
- `data/slots/*.json` and the cards in `data/products/**`, with `style_scores.warm-modern` and `status`.
- `status/backlog-low.md` and `docs/qa/qa-wheels-r1-stills-2026-12-01.md`.

## The task (0 tokens)
1. **The inventory:** one row per product slot in every warm-modern frame (M0-W, D1/D2, B2/B1, MB0/MB1, K-boy, K-girl, W0, and the hall if it has slots). Each row gives:
   - the wheel today (full, half or none);
   - the options with a real choice (score 7 or more, differing on one or two axes);
   - whether every option has a studio still that passed (or is excluded or missing).
2. **Round 2:**
   - **New wheels:** every slot with 3 real options and no wheel; a half-wheel where there are 2.
   - **Code-only wheels:** for 0 tokens, such as recolours, prints by homography, or the kitchen art.
   - **The 5.3 additions:** MB1, shower-dispensers, mug-set, pencil cups.
   - **Stills:** the missing stills for products that are sold in a room but show only a name.
   - **Out:** what you'd leave out, and why (too small to see at ×1 or ×2, per EFF1).
3. **The batches:** in the FB21 route order, one batch per room, each with its cost. The renders follow the round-1 price list, plus 25% for retakes.
   - Give one total and one cap for round 2.
   - Give the cost of the 7 still re-shoots (STILLS-RS2) separately.
4. **The gaps:** update chapter 4 into one sourcing list, ordered by what a wheel would give (frame %).
   - Mark what CJ can answer now through `scripts/cj.py`, what needs an Israeli shop, and what needs AE.
   - Write it to `data/leads/wm-wheels-r2-gaps-2026-12-01.json`.

## Outputs
- `docs/proposals/wm-wheels-round2-2026-12-01.md`:
  - a two-minute summary first;
  - then the inventory table, the batches with costs, the one cap, and the gaps.
- The gaps JSON above.

## Fixed rules
- 0 tokens. Edit only the two outputs.
- Use the `interior-design-rules` skill, and read the digest, not the full rules.
- **Your summary:** Hebrew, at most 8 lines: the number of wheels after round 2, the total and cap, the batches, and the top 3 gaps.
