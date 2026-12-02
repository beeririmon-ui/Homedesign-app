# Brief: wheels round 2, batches 5 and 6, the kids' rooms (render-agent, 2026-12-02)

## The approval
FB37: round 2 at 19,500, of which 10,950 is spent after batch 4. Each batch keeps its own cap:
- **Batch 5, the boy:** cap **1,000** (estimate 800).
- **Batch 6, the girl:** cap **1,000** (estimate 800).

The ledger is `assets/prompts/wm-wheels-r2-2026-12-01/jobs.json`, with a subtotal per batch.

## The method
- The skills `room-wheel`, `studio-stills` and `wheel-pipeline`. Read the room-wheel rules of 2026-12-02.
- No SKU photo as a var2 input; our studio still first (most exist already). pixcheck at 1×, ×3 and on the raw return.
- The tools are in `assets/renders/tools/`, with `HD_SCRATCH=/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad` and `HD_WHEEL_DIR=wr2`.
- Log every call right after sending it, and publish each row into the repo as soon as it passes its gate.

## The rows
From `docs/proposals/wm-wheels-round2-2026-12-01.md` §3.1, rows 11–15.

**Batch 5, the boy (K-boy):**
- **bookends, a half-wheel:** the walnut L on steel and the walnut arch on steel. 1 edit.
- **pen-cup, a half-wheel:** walnut and beech, from the same listing. 1 edit, dark to light.

**Batch 6, the girl (K-girl):**
- **toy-basket, a half-wheel:** white cotton rope and jute. 1 edit.
- **bookends, a half-wheel:** L and arch, as in the boy's room. 1 edit.
- **pen-cup, a half-wheel:** beech and walnut. A recolour in code, light to dark, 0 tokens.

## Outputs
- `manifest-wheels-r2.json` next to each frame's round-1 manifest.
- The ledger lines.
- A line in §9 of the plan.
- One QA hand-off JSON for both batches, with sheets, in scratch.

## Fixed rules
- Price each call first. Stop at each cap; never move money between batches.
- No supplier pixels. Supplier photos only in scratch, read with `python3.12 -I`.
- Don't edit `site/tools/studio-exclude.json`.
- No commits, no `git stash`, `checkout`, `reset`, `mv` or `rebase`.
- If var2 refuses for authentication, or a tool call is denied, stop and report.
- **Your summary:** Hebrew, at most 6 lines.
