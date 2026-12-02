# Brief: wheels round 2, batch 3, the bath B2 and B1 (render-agent, 2026-12-02)

## The approval
FB37: round 2 at 19,500. **Batch 3:** estimate 2,240, cap **2,800**. Ledger: `assets/prompts/wm-wheels-r2-2026-12-01/jobs.json`, with a batch-3 subtotal. Batches 1–2 have spent 3,600 so far.

## The method
- The skills `room-wheel`, `studio-stills` and `wheel-pipeline`.
- The tools in `assets/renders/tools/`, with `HD_SCRATCH=/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad` and `HD_WHEEL_DIR=wr2`.
- **Log every call to the ledger right after sending it.** The container has restarted twice.

## The row
From `docs/proposals/wm-wheels-round2-2026-12-01.md` §3.1, row 7, and §3.3.

**shower-dispensers, in the niche of B2 and B1: a new 3-option wheel in both frames.**
- `shower-dispensers-cj-sand-ribbed-ceramic-pump-bottle`: the default; its still exists.
- `shower-dispensers-aliexpress-sand-coarse-pottery-pump-bottle-set3`: needs a still.
- `shower-dispensers-cj-ribbed-terracotta-pump-bottle-set3`: needs a still.
- The sold unit matters: a set of 3 is shown as a set of 3.

**Where it goes:**
- `manifest-wheels-r2.json` next to each frame's round-1 manifest, B2 (`assets/renders/bath/warm-modern/stage1-2026-11-17/layers/`) and B1 (`assets/renders/bath/warm-modern/b1-2026-11-19/layers/`).
- Use the same option ids in both frames: MOCK14 keeps the choice across B2↔B1.
- B1's niche is its close-up point, so faithfulness at ×2 matters.

**Stills:** text-only flux per the skill. A still that fails twice is reported, not retried a third time.

## Outputs
- The layers and manifests, the stills, and the ledger lines.
- A line in §9 of the round-2 plan.
- A QA hand-off JSON and sheets in scratch.

## Fixed rules
- Price each call first, and log every call right after sending it.
- Stop at the cap; never move money between batches.
- No supplier pixels in layers or stills. Supplier photos only in scratch, read with `python3.12 -I`.
- Don't edit `site/tools/studio-exclude.json`.
- No commits, no `git stash`, `checkout`, `reset`, `mv` or `rebase`.
- If var2 refuses for authentication, or a tool call is denied, stop and report. No workaround.
- **Your summary:** Hebrew, at most 6 lines.
