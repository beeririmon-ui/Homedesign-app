# Brief: Design Bibles for the four remaining styles (master-designer, 2026-12-01)

## Why
The owner (2026-12-01): "עובדים על שאר סגנונות העיצוב במקביל?". Warm-modern is the template house, and Nordic is in progress. Boho, modern-country, Mediterranean and japandi have only brief drafts. Per CLAUDE.md, stage 0 for each style is its Design Bible, then **owner approval 1**.

## The task
Write the four Bibles, each in the structure and depth of `docs/design-bible/warm-modern.md` and `docs/design-bible/nordic.md`:
- `docs/design-bible/boho.md`
- `docs/design-bible/modern-country.md`
- `docs/design-bible/mediterranean.md`
- `docs/design-bible/japandi.md`

Each starts from its draft (`docs/design-bible/<style>-brief-draft.md`) and its catalog (`data/catalog/<style>-2026-10-12.json`). Each Bible gives:
1. **The house and its architecture:** each style has its own house (CLAUDE.md, "לכל סגנון בית ואדריכלות משלו"). Use the room list of `docs/house-plan.json`, adapted only where the style truly needs it.
2. **The palette, materials and textures.**
3. **The one hour and light of the house** (FB16).
4. **The camera and hero moment of the living room,** at magazine level (FB13 and FB24).
   - **Boho:** the approved magazine frames `assets/renders/editorial-phase-b-2026-11-06/boho-A-fin*.png` are the look.
   - **The others:** use their gate frames in `site/web/public/media/tour/styles/*/A.1920.webp` (Mediterranean, modern-country), or propose a gate frame.
5. **The accent carriers, density, and what never appears.**
6. **The slots per room:** which carry the style. Mark the slots where the catalog has fewer than 3 good candidates. CJ is active again; AE needs the owner's login.
7. **The order and cost to a living-room hero,** by the warm-modern and Nordic actuals: plate 650, hero 650, edits 400 each, studio stills about 320.

## Then
- **A one-page comparison of the four** (`docs/proposals/four-styles-plan-2026-12-01.md`): the order to build them, the first step per style, the cost to the first living-room hero, and the sourcing gaps.
- **Owner questions:** at most 2 in total.

## Fixed rules
- 0 tokens. New Bible files plus the one plan. Don't edit other binding docs or `data/`.
- Use the `interior-design-rules` skill.
- Work economically: read the digest, not the full rules.
- **Your summary:** Hebrew, at most 10 lines, with the order, the cost to the first hero per style, and the gaps.
