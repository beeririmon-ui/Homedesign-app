# Brief: stage 1 for the four styles: the living-room products (master-designer, 2026-12-01)

## The decision
FB35 (`docs/studio-rules.md`): the owner approved approval 1 for the Bibles of Mediterranean, japandi, modern-country and boho, and the order (in that sequence). JAP1: the whole japandi house is at the blue hour.

## The task: the living room of each of the four styles (0 tokens)
For each style, following its Bible and `docs/proposals/four-styles-plan-2026-12-01.md`:
1. **Score the cards:** fill or refresh `style_scores.<style>` for every living-room-relevant card in `data/products/**` that lacks it.
   - About 520 cards are newer than the 10-12 catalogs.
   - Use the rubric of the `interior-design-rules` skill.
   - This is the one place you may edit `data/`: only the `style_scores.<style>` field of cards.
2. **Pick 3 per living-room slot,** from candidates scoring 7 and above:
   - real choices, differing on one or two axes;
   - the Bible's accent-carrier rule.
   - Mark the default.
3. **The scene brief** for the living-room hero, in the warm-modern M0-W method:
   - camera and lens, the hour and light, the hero moment, density and fillers;
   - each with the gate frame as the look.
4. **The gaps:** slots with fewer than 3 good candidates. Write them as a sourcing list, with what to search for (type, material, colour, size and price band), to `data/leads/four-styles-gaps-2026-12-01.json`. CJ is active; AE needs the owner's login; Israeli shops are an option.

## Outputs
- `docs/proposals/<style>-living-stage1-2026-12-01.md` for each of the four: the picks per slot with card ids and scores, the scene brief, and the gaps.
- These are the approval-2 sheets. The owner approves each before any render.

## Fixed rules
- 0 tokens.
- **Edit only:** `style_scores.<style>` on cards, the four proposals and the gaps file. No other binding docs.
- Use the `interior-design-rules` skill. Read the digest, not the full rules.
- **Your summary:** Hebrew, at most 10 lines: per style, the slots that are full or have gaps, and the default look in one line.
