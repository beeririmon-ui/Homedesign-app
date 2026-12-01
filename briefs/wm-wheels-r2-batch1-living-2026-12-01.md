# Brief: wheels round 2, batch 1 (living room M0-W) and STILLS-RS2 (render-agent, 2026-12-01)

## The approval
FB37 (`docs/studio-rules-digest.md`). The owner approved one cap of 22,300: round 2 at 19,500 and STILLS-RS2 at 2,800. This brief spends only:
- **Batch 1, living room:** estimate 2,240, cap **2,800**.
- **STILLS-RS2:** 7 re-shoots, estimate 2,240, cap **2,800**. A separate ledger; never move money between the two.

## The method
- The skills `room-wheel` (in-room options) and `studio-stills` (stills). Use the tools in `assets/renders/tools/`, and their README.
- The batch flow is the skill `wheel-pipeline`. Read it; don't repeat it.

## Batch 1: the living room, M0-W
The rows come from `docs/proposals/wm-wheels-round2-2026-12-01.md` §3.1, rows 1–2.

| Wheel | Options |
| --- | --- |
| **candle-holders** (on Olia) | `candle-holders-cj-travertine-pedestal` (today's default) · `candle-holders-cj-ceramic-pedestal-tray` (needs a studio still) · `candle-holders-aliexpress-matte-black-iron-pillar-set2` |
| **bowl** (on Olia) | `bowl-cj-matte-black-bowl-20` · `bowl-cj-glutinous-white-belly-bowl-21` · `bowl-cj-speckled-ivory-wide-bowl-21` (needs a studio still) |

- **Paired edit:** use it where the two objects don't touch (§4, "חיסכון"). The layers are still cut separately.
- **The framed-art half-wheel:** out. PRINT-PX waits for PR1 rights.
- **Publishing:** a round-2 manifest next to the round-1 manifest, `assets/renders/living-room/warm-modern/fb13-2026-11-25/layers/manifest-wheels-r2.json`.
  - Keep round-1 wheels untouched.
  - RND2 must be 0 for every combination of round-1 and round-2 wheels in the frame.

## STILLS-RS2: the 7 re-shoots
The stills are listed in `site/tools/studio-exclude.json`. The failures are in `docs/qa/qa-wheels-r1-stills-2026-12-01.md` (sections 1 and "Re-shoot 2026-12-01").
- magazine holder (living room)
- bin (bath)
- the jars (master open-shelf ceramics)
- stone pen holder or desk organizer (work)
- triangle or faceted desk vase (work)
- candle cup (bath): empty, matte, no glossy collar, aspect 1.09
- floor vase (dining): soft dents, chalk wash, thin lip, no neck

The route is text-only flux-2, per the skill. Pass the skill's gate before publishing.

## Outputs
- Layers and manifests.
- Studio stills in `assets/renders/wheel-studio/warm-modern/` and its manifest.
- Both ledgers: `assets/prompts/wm-wheels-r2-2026-12-01/jobs.json` and `assets/prompts/wm-stills-2026-11-28/jobs.json`.
- One line in §9 of the round-1 plan, or a §9 in the round-2 plan.
- A QA sheet in the scratchpad.

## Fixed rules
- Price each call first, and log every call, including failed and unused ones.
- Stop at each cap. If a row won't fit, report it; don't move money.
- Supplier photos only in scratch, read with `python3.12 -I`. Never put supplier pixels in a layer or a still.
- Don't edit `site/tools/studio-exclude.json`; I unhide after QA.
- No commits, no `git stash`, `checkout`, `reset`, `mv` or `rebase`.
- If var2 refuses for authentication, stop and report. Don't try any workaround.
- **Your summary:** Hebrew, at most 8 lines: per wheel and per still, published or not; the spend in each ledger; the QA list for qa-agent.
