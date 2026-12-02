# Brief: the round-2 leftover, the held items (render-agent, 2026-12-02)

## The approval
FB38, 2026-12-02: the owner approved R2-POOL. What's left of round 2, **2,850** (16,650 of 19,500 spent), is one shared cap for the items held back for budget.
- **The ledger:** `assets/prompts/wm-wheels-r2-2026-12-01/jobs.json`. Use `batch: 'POOL'` and keep a subtotal.
- **The total must not pass 19,500.** Stop at 2,850 for this batch. Anything that doesn't fit goes back to the owner.
- **If you run short,** drop from the end of the table first: the girl's arch, then the swan arm.

## The method
- Follow the skills `room-wheel`, `studio-stills` and `wheel-pipeline`, including section 3א, the lessons from round 2.
- **Stills:** text only. A supplier image never enters any call.
- **In-room edits:** the only reference is our own studio still, which has passed its gate. Never an SKU photo.
- **pixcheck:** at 1×, on a ×3 crop, and on the raw return.
- **Repeated failure:** two failures with the same method means switching method. If the new method fails too, the option leaves the wheel and goes to the backlog. Never pay for a third identical attempt.
- **Code fixes:** new files only (`-fixN`), with a new frame manifest and a new wheel file. Never edit a published manifest.
- **Don't touch tour pointers** in `site/tools/tour/`; frontend-dev changes them after QA.
- **Paths:** the tools are in `assets/renders/tools/`. Run them with `HD_SCRATCH=/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad` and `HD_WHEEL_DIR=wr2`.
- **Log** every call right after you send it, with its pid. Publish each row into the repo as soon as it passes its gate, and `git add` it.

## The items, in order
| # | What | Where | Way | Estimate |
| --- | --- | --- | --- | --- |
| 1 | **The moon jar, Style G, black:** a studio still | D1/D2 kitchen shelf | flux text | 320 |
| 2 | **The swirl bowl:** a re-shot still. No room edit. | living room, Olia | flux text | ~300 |
| 3 | **The black lava candle holders:** a still, then the room edit | D1 | still by another method, then 1 edit | ~800 |
| 4 | **The 665862 vase crescent in D1** | D1 | code, 0 | 0 |
| 5 | **The swan arm sconce:** a re-shot still, then the room edit | W0 | flux text, then 1 edit | ~875 |
| 6 | **The girl's arch bookends:** a room edit, in place of the recolour | K-girl | 1 edit | ~400 |
| 7 | **MB1's disc sconce halo** | MB1 | code, 0 | 0 |

### Row details
1. **The moon jar** follows the conditions in `docs/proposals/wm-wheels-round2-2026-12-01.md`, under "2. כד הירח במטבח":
   - 25 high, 23 wide, a 10 cm mouth and an 11 cm foot;
   - a satin finish with one soft highlight;
   - L\* 16–24, never bluish;
   - standing and empty;
   - no lettering.
   The card is `data/products/vase/vase-cj-matte-moon-jar-white.json`, which is Style G, black, after CARD-L1. **Only the still.** No wheel.
2. **The swirl bowl:** the card is `data/products/bowl/bowl-cj-speckled-ivory-wide-bowl-21.json` (Large White). The shape and finish are in the same file, under the bowl decisions (QA's prompt #3):
   - a straight, wide cone on a narrow foot, about a quarter of the rim's diameter;
   - a cream glaze with tan-brown brush rings.
   **No room edit.**
3. **The lava:**
   - **The still:** two flux text attempts failed. The short holder came out 21% too tall, and the top was a plate with a cup. So use another text-only method, for example gpt-image-2 or nano-banana-2 with no input image. If it fails, the lava leaves the wheel (backlog), and you don't spend the 400 on the edit.
   - **The edit:** only after the still passes its gate, with our still as the only reference.
   - **The earlier layer** was deleted for being a supplier copy. See the D1 r2 manifest and the round-2 plan §9, batch 2.
4. **The 665862 vase crescent:** the cleaned candidate is in scratch at `wr2/b2fix/`. It goes in new files, in the same new D1 wheel file as the lava.
5. **The swan arm:** QA batch 7 failed it in both the room and the still. It came out as an L arm from the plate's lower edge, not a swan neck like the SKU. See `docs/qa/qa-r2-batch7-2026-12-02.json`. Describe the neck in words, and say what it is not. Then do the room edit on W0 fix1, in a new wheel file built on `manifest-wheels-r2-sconce.json`.
6. **The girl's arch:** the recolour from the boy's layers failed twice (R2B7-G1). This is the other method: an edit in the girl's room, with our studio still of the walnut arch as the reference. Put it in a new wheel file built on `manifest-wheels-r2-fix2.json`.
7. **The disc halo:** the crescent from QA 5–6 (`qa-r2b56/out/mb1-west-disc-x5.jpg`). Fix it in code, in a new wheel file built on `manifest-wheels-r2-nodisc.json`, with the disc back in. If it needs var2, stop and report.

## Outputs
- The new wheel files and stills, listed by path.
- The ledger lines, and a line in §9 of the plan.
- One QA hand-off JSON with sheets, in `wr2/qa-pool/`.

## Fixed rules
- Price every call first.
- No supplier pixels in the repo.
- Don't edit `site/tools/studio-exclude.json`.
- Don't commit; `git add` only. No `git stash`, `checkout`, `reset`, `mv` or `rebase`.
- If var2 refuses for authentication, or any tool call is denied, stop and report. Don't work around it.
- **Your summary:** Hebrew, at most 6 lines, with the spend against 2,850 and the list of staged files.
