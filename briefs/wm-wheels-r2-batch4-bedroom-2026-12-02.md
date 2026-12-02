# Brief: wheels round 2, batch 4, the bedroom MB0 and MB1 (render-agent, 2026-12-02)

## The approval
FB37: round 2 at 19,500. **Batch 4:** estimate 3,760, cap **4,700**. Ledger: `assets/prompts/wm-wheels-r2-2026-12-01/jobs.json`, with a batch-4 subtotal. Batches 1–3 have spent 6,250.

## The method
- The skills `room-wheel`, `studio-stills` and `wheel-pipeline`. Read the room-wheel rules of 2026-12-02 in "מה אסור" and in the gates.
- **Never** give var2 a supplier SKU photo as an edit input or reference.
- **The order:** first our studio still, passing its gate; then the in-room edit with our still as the reference.
- **pixcheck:** at 1×, on a ×3 crop, and on the raw return.
- The tools in `assets/renders/tools/`, with `HD_SCRATCH=/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad` and `HD_WHEEL_DIR=wr2`.
- **Log every call right after sending it.**

## The rows
From `docs/proposals/wm-wheels-round2-2026-12-01.md` §3.1 rows 8 and 10, §3.3 (MB1) and §3.4.
1. **bedding, a half-wheel in MB0 and MB1:**
   - the options are `bedding-cj-washed-linen-natural-set` (Natural Linen) and `bedding-cj-washed-cotton-khaki-set-220x240` (Khaki);
   - 2 studio stills (folded textiles), then 2 edits;
   - **the gate first, in code:** ΔE00 ≥ 10 at the foot of the bed, between every throw (Pecan, Flax, Clay) and every duvet.
2. **MB1, continuing MB0's wheels:** the bedside-sconces (two rows, east and west, as `rows`), the sill-vase, and the throw recoloured in code (Flax and Clay on MB1's Pecan layer, as in MB0). Use the same option ids as MB0; MOCK14 keeps the choice.
3. **bench-basket, a half-wheel in MB1:** `basket-cj-two-tone-rope-jute-white-30` and `basket-cj-jute-cotton-rope-cylinder-30-work`. One still is shared with the work room.
4. **Out:** the prints (PRINT-PX waits for PR1).
5. **If the cap runs short:** drop the bench basket first (plan §4).

## Outputs
- `manifest-wheels-r2.json` next to each frame's round-1 manifest.
- The stills and the ledger lines.
- A line in §9 of the plan.
- A QA hand-off JSON and sheets in scratch.

## Fixed rules
- Price each call first. Stop at the cap; never move money between batches.
- No supplier pixels. Supplier photos only in scratch, read with `python3.12 -I`.
- Don't edit `site/tools/studio-exclude.json`.
- No commits, no `git stash`, `checkout`, `reset`, `mv` or `rebase`.
- If var2 refuses for authentication, or a tool call is denied, stop and report.
- **Your summary:** Hebrew, at most 6 lines.
