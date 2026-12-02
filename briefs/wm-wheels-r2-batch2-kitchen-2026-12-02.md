# Brief: wheels round 2, batch 2, the kitchen D1 and D2 (render-agent, 2026-12-02)

## The approval
FB37: round 2 at 19,500 in total. **Batch 2:** estimate 1,040, cap **1,300**. Ledger: `assets/prompts/wm-wheels-r2-2026-12-01/jobs.json`. Batch 1 spent 2,050 there; keep a per-batch subtotal.

## The method
- The skills `room-wheel`, `studio-stills` and `wheel-pipeline`.
- The tools in `assets/renders/tools/`.
- The environment: `HD_SCRATCH=/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad` and `HD_WHEEL_DIR=wr2`.

## The rows
From `docs/proposals/wm-wheels-round2-2026-12-01.md` §3.1, rows 4–5, and §3.2.

1. **candle-holders on D1, a half-wheel:**
   - the options are `candle-holders-aliexpress-matte-black-iron-pillar-set2` (its studio still exists) and `candle-holders-aliexpress-black-lava-stone-candle-holders` (needs a studio still);
   - 1 edit and 1 still.
2. **bench-pad on D1 and D2, a half-wheel in code (0 tokens):**
   - khaki and beige, the same card;
   - it opens only if ΔE00 between the two SKU photos is at least 6 (plan §7);
   - beige is a code recolour of the existing layer and still.
   - Continue it to D2 with the same option ids (MOCK14 keeps the choice across frames).
   - D2 gets its own wheels manifest, or a `frame` key per wheel (MOCK14).
3. **Out of this batch:**
   - framed-art: PRINT-PX waits for PR1 rights;
   - the moon jar still: waits for the card fix CARD-L1.

## Outputs
- `manifest-wheels-r2.json` for D1, and D2's own file or the `frame` keys.
- The new still.
- The ledger lines.
- A line in §9 of the round-2 plan.
- A QA hand-off JSON and sheets in scratch, like batch 1.

## Fixed rules
- Price each call first, and log every call. Stop at the cap; never move money.
- No supplier pixels in layers or stills. Supplier photos only in scratch, read with `python3.12 -I`.
- Don't edit `site/tools/studio-exclude.json`.
- No commits, no `git stash`, `checkout`, `reset`, `mv` or `rebase`.
- If var2 refuses for authentication, stop and report.
- **Your summary:** Hebrew, at most 6 lines.
