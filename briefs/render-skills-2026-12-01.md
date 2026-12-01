# Brief: skills for studio stills and wheel options in the room (render-agent, 2026-12-01)

## Why
FB36: shorten and order the work. Every round re-derives the method from long briefs and proposals, and the same mistakes come back:
- nano copies its reference;
- the edit draws products 1.15–1.55× too large;
- halos;
- a reshoot drifts in shape;
- a placeholder call wastes 350.

A skill fixes the method once, the way `.claude/skills/room-transitions/SKILL.md` does for transitions.

## The task (0 tokens, no var2)
Write two skills, each a short `SKILL.md` with a frontmatter `description` that says when to use it. Follow the format of `.claude/skills/room-transitions/SKILL.md`.

### 1. `.claude/skills/studio-stills/SKILL.md`: a studio still for a product (FB20/FB29)
- **The look:** cream seamless background, the house angle A, the same key light and fill, the shadow side, whole, no halo. Textiles are folded.
- **The proven route:** text-only flux-2 from a written description of the SKU. The SKU photos are only read by eye.
  - When nano or an SKU reference is allowed, and when it isn't (it copies).
  - Writing the description: shape, proportion from the card's dimensions, material, colour, sold unit (empty vessel, no reeds, a set of N).
- **The gate before publishing:** `pixcheck.py` (inliers and high-frequency NCC), the ΔE to the SKU, the aspect ratio against the card, and the shadow side against a neighbour still. Give the thresholds.
- **Publishing:** the manifest entry, the file names, webp settings, and `studio-exclude.json`.
- **Spend discipline:**
  - price each job first;
  - log every call in the round's `jobs.json`, including failed or unused ones;
  - stop at the cap;
  - never send a placeholder call.
- **The failures seen so far, and their fixes:** the docs below, and the QA re-shoot section.

### 2. `.claude/skills/room-wheel/SKILL.md`: one wheel option rendered into a room frame
- **The pipeline:** a 2K edit on a crop of the hero, then registration and tone matching, then the cut in code. Name the scripts in `tools/wheel/` and `assets/renders/tools/finish/`, and their real paths.
- **Fit the card's size:** measure the drawn size against the card, and rescale in code. Fill what a smaller silhouette uncovers.
- **Lamps:** the light and the pool on the wall go in code (FB15/FB16).
- **The gates:**
  - RND2 is 0 outside the region, for every combination of wheels in the frame;
  - the pasted test and edge bleed (give the default thresholds);
  - the shadow and grade match;
  - faithful to the SKU.
- **Publishing:** `manifest-wheels-*.json` and its shape, the matching studio still, and the line in the plan's progress log.
- **The QA hand-off:** what to send qa-agent (changed regions only, per EFF1).
- **Spend discipline:** as above.

### 3. The tool index
- Add one `assets/renders/tools/README.md` that lists each tool these skills use, with its real path and a one-line usage.
- Don't move files. `scan_edge_bleed.py` sits at `assets/renders/living-room/warm-modern/phase2-2026-11-10/layers/`; list it where it is.

## Inputs
- `docs/proposals/wm-studio-stills-all-2026-11-28.md`, `docs/proposals/wm-wheels-plan-2026-11-28.md` (5.4 and 9).
- `docs/qa/qa-wheels-r1-stills-2026-12-01.md`, including the re-shoot and charcoal vase sections.
- `assets/prompts/wm-stills-2026-11-28/jobs.json`, `assets/prompts/wm-wheels-r1-2026-11-28/jobs.json`.
- The tools themselves.

## Fixed rules
- 0 tokens, no var2 calls. Write only the two skills and the tools README.
- No commits, no `git stash`, `checkout`, `reset`, `mv` or `rebase`.
- **Your summary:** Hebrew, at most 6 lines.
