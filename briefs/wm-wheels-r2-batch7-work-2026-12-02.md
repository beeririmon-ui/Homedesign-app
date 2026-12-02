# Brief: wheels round 2, batch 7, the work room W0 (render-agent, 2026-12-02)

## The approval
FB37: round 2 at 19,500. After batch 4, 9,950 is spent; batches 5–6 are capped at 1,000 each.
- **Batch 7, the work room:** cap **5,900**. The plan's estimate is 4,720; without the shelf vase (below) it is 4,000.
- The ledger is `assets/prompts/wm-wheels-r2-2026-12-01/jobs.json`. Use `batch: 7` and keep a subtotal.
- Stop at the cap. Never move money between batches.
- If the batch nears its cap, drop rows from the end first: the desk vase, then the bookends (plan §377). Whatever is dropped goes back in your report.

## The method
- Follow the skills `room-wheel`, `studio-stills` and `wheel-pipeline`, including the room-wheel rules of 2026-12-02:
  - no SKU photo as a var2 input; our studio still comes first;
  - pixcheck at 1×, at ×3 and on the raw return;
  - run the band test on old layers that were made with an SKU reference.
- The tools are in `assets/renders/tools/`. Run them with `HD_SCRATCH=/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad` and `HD_WHEEL_DIR=wr2`.
- The frame is `assets/renders/work/warm-modern/stage1-2026-11-20/`, with its round-1 manifest in `layers/`.
- Log every call right after you send it. Publish each row into the repo as soon as it passes its gate, because the container restarts.

## The rows
They come from `docs/proposals/wm-wheels-round2-2026-12-01.md`: §3.1 rows 16–22, §2.7 and the "what else" list.

| # | Slot | Options (default first) | Way | Estimate |
| --- | --- | --- | --- | --- |
| 16 | chair-throw, half | Brown `throw-cj-cotton-linen-light-gray-200x230` · Pecan `sofa-cover-cj-cotton-muslin-fringe` | 1 edit | 400 |
| 17 | basket, half | two-tone · jute (the jute still from batch 4) | 1 edit | 400 |
| 18 | waste-basket, half | kraft brown · black, same listing | recolour in code | 0 |
| 19 | bookends, half | arch · L (stills from batches 5–6) | 1 edit | 400 |
| 20 | desk-vase, half | `vase-cj-faceted-cream` (RS2 still) · `vase-cj-white-textured-jar` Medium Bottle | 1 edit | 400 |
| 22 | wall-sconce, new | travertine cube Type A · black swan arm · rubberwood arm | 2 stills, 2 edits; light and wall pool in code | 1,440 |
| — | rugs, re-shoot | 3 studio stills, half rolled (QW1-L4, spec §2.3) | 3 flux | 960 |

- **Row 21, the shelf vase, is held.** Its second option was the white Style C moon jar, but after CARD-L1 the card `vase-cj-matte-moon-jar-white` is the black Style G for the kitchen. There is no white Style C card, so the row stays in the backlog.
- **The rugs:** CARD-L4 is still open (the layer is 160×230 and the card says 230×330). Both are about 0.70, so the still's aspect gate holds either way. Shoot the stills, and note the open card in the hand-off.
- **The two arm sconces:** the CE gate is a sales gate. It does not block the render.

## Outputs
- `manifest-wheels-r2.json` next to W0's round-1 manifest.
- Stills in `assets/renders/wheel-studio/warm-modern/work/manifest.json`.
- The ledger lines, and a line in §9 of the plan.
- One QA hand-off JSON with sheets, in scratch (`wr2/qa-b7/`).

## Fixed rules
- Price every call first.
- No supplier pixels in the repo. Supplier photos stay in scratch, read with `python3.12 -I`.
- Don't edit `site/tools/studio-exclude.json`.
- Commit your own files only, with a secret scan first. No `git stash`, `checkout`, `reset`, `mv` or `rebase`.
- If var2 refuses for authentication, or a tool call is denied, stop and report. Don't work around it.
- **Your summary:** Hebrew, at most 6 lines.
