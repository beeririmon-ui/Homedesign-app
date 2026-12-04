# Brief: stage 1 for the other rooms in the four new styles (master-designer, 2026-12-04)

## The owner's request
FB47, 2026-12-04: "לבינתיים אפשר לעבוד על שאר החדרים בסגנונות העיצוב, אפילו במקביל כי יש לנו את הסקילס כבר".

One master-designer agent per style, running in parallel. This is stage 1 only, at 0 tokens: product selection and scene briefs. Rendering these rooms needs its own budget (SPEND2), so each sheet also prices its room.

## The rooms
These are the rooms of the shared house plan (DIR2: a shared plan of about 170 m², with each style's own architecture). See `docs/house-plan.md`, `docs/house-plan.json` and the slot files `data/slots/<room>.json`.
- `hall` (the entrance)
- `dining-room` (kitchen and dining)
- `work`
- `boy` and `girl` (`data/slots/kids.json`)
- `bath`
- `master`
- `corridor` (short: fillers only)

The living room is already done (FB40), so don't redo it.

## Inputs, per style
- **The Bible:** `docs/design-bible/<style>.md`, and its brief draft.
- **The approved living-room sheet**, which is the format and the level of detail to follow:
  - `docs/proposals/<style>-living-stage1-2026-12-01.md`;
  - `data/selections/living-room.<style>.json`.
- **The warm-modern precedent for every room:** `data/selections/*.warm-modern.json` and the round-2 plan `docs/proposals/wm-wheels-round2-2026-12-01.md`.
- **The catalog:** all cards in `data/products/**` with `style_scores.<style>`, plus the leads files `data/leads/four-styles-*.json` and `*.md`, including today's CJ and AE rounds.
- **The rules:** `docs/studio-rules-digest.md`, especially:
  - **FB43:** only truly buyable products, meaning an active listing, shipping to Israel and a price with margin. The rugs are "coming soon" placeholders in a wheel slot.
  - **PR1:** prints are shown only with written rights.
  - **The CE gate** for lighting.
  - **EN 71 / EN 13120** for the kids' rooms.
- **The skill** `.claude/skills/interior-design-rules/`, used for ranking and choosing.

## Outputs, per style
1. **`docs/proposals/<style>-rooms-stage1-2026-12-04.md`.** One section per room, in the living-room sheet's format:
   - the ranking;
   - the pick per slot (a default and up to 2 options, each scoring 7 or more, with a "buyable" column);
   - the emphasis carriers;
   - a short scene brief (camera from the plan, the architecture per DIR2, the light);
   - the gaps.
2. **`data/leads/<style>-rooms-gaps-2026-12-04.json`.** Gap rows in the format of `four-styles-gaps-2026-12-01.json`, with `blocks_hero`, `route` and `search`.
3. **A priced plan for the whole house in this style (SPEND2),** as a section at the end of the sheet.
   - Use the price list in `docs/proposals/four-styles-plan-2026-12-01.md` §3: plate 650, hero 650, edit 400, studio still about 320.
   - Give the estimate per room and a total, with the cap at estimate + 25%. Note what the shared warm-modern stills save.
   - Order the rooms by the FB21 route.
4. **`style_scores.<style>`** written into the cards you rank, for that style only.

Don't write to `data/selections/`; that comes after the owner's approval 2. Don't change any binding document.

## Acceptance
- Every product in a pick has a card.
- No slot is filled with a product that isn't buyable, except the placeholder rugs.
- The sheets contradict no binding document.
- At most 3 questions for the owner per style, at the end.

**Your summary:** Hebrew, at most 6 lines. Give the number of rooms covered, the gaps that block a hero, the house total (estimate and cap), and the questions.
