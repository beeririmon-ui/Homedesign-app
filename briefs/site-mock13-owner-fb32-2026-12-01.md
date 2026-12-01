# Brief: MOCK13, the owner's notes on the site (FB32) (frontend-dev, 2026-12-01)

## The owner's words (FB32, `docs/studio-rules.md`)
> "במחשב הוא נראה הרבה יותר טוב מהטלפון... אני לא רואה מוצרים בגלגל חוץ מהכריות... צריך להיות איזשהו תפריט לבחירת הסגנון עיצוב... מעבר לנורדי, לכפרי, לבוהו ולכל השאר. הכרטיס מוצר קצת לוקה בחסר... יש חלק מהזומים על המוצר שפשוט נתקעים ואין דרך לחזור אחורה, ודרך המחשב לא ראיתי את הסרטוני מעבר... בסרטוני מעבר עשינו כמו תקיעה באמצע... בקטע של הגלילה, אז אפשר לבטל את זה שכל סרטון ירוץ פשוט חלק עד לקטע הבא. ואם יש מעבר בין חדרים לא לפי הסדר, אז או שזה ירוץ הרבה יותר מהר את כל התחנות, או שיהיה חיתוך בכניסה לתחנה שמדלגים עליה ופייד להמשך..."

He saw the published artifact at version 5. Version 6 (MOCK12) is now published at https://claude.ai/artifact/6uXxzHDMN49mwdBF7KnLav.

## What to build (design C, behind `HD_PUBLIC=0`)
1. **The phone is as good as the desktop.**
   - On a phone held upright, the room fills the screen, with no large empty dark area under the strip (see your MOCK12 shot `mock12-strip-master-400.png`).
   - The strip and the controls float over the image or sit tight under it. Keep everything thumb-friendly.
   - Check at 390 and 430 wide, and in landscape.
2. **Wheels everywhere they exist.** Wire every wheel manifest that exists, each with one config line:
   - the living room: `assets/renders/living-room/warm-modern/fb13-2026-11-25/layers/manifest-wheels-r1.json` (pendant, vase, accent sconces), plus the cushions;
   - the kitchen: `assets/renders/dining/warm-modern/stage1-2026-11-20/manifest-wheels-r1.json` (the centerpiece vase);
   - the earlier one-slot wheels: the hand towel, the throw, the bedspreads, the work-room art and the dining pendant.

   A product with a wheel shows a quiet hint ("3 גרסאות") on its mark and its strip tile, so the visitor knows to look. More wheels arrive as render-agent finishes rounds. Keep each one a one-line add.
3. **A style menu**, designed, in the corner cluster.
   - **The styles:** warm-modern (the full tour), Nordic, and the others that exist in `data/catalog/*-2026-10-12.json` (boho, japandi, Mediterranean, modern-country). Hebrew names from `data/catalog/names-he.json` or the Bible.
   - **A style that has no tour yet** opens its magazine gate frame, if one exists: `assets/renders/editorial-phase-b-2026-11-06/*-fin*.png` for nordic, boho and warm-modern, and look for others in `assets/renders/`. Give it a "shop the look" strip from its catalog, and a quiet "הסיור בקרוב". Never an empty page.
   - **Nordic:** also show the M0-N living room frame (`assets/renders/living-room/nordic/m0n-hero-2026-11-27/default-frame-m0n.png`), if its manifest makes that clean.
4. **No crop anywhere outside the room.**
   - The strip, the wheel, the card and the product page use the studio still, or the clean name tile from MOCK12.
   - Remove the remaining "existing card" crops (`cards.360` atlas) from these places. The studio stills for every product are being made (FB29).
5. **The product zoom never traps the visitor.** Find every path that gets stuck, and always offer a way out: a visible close, Esc, the back gesture or browser back, and a tap outside. Add an e2e test that opens and closes every zoom on desktop and phone.
6. **The transitions on desktop.**
   - The owner did not see the transition clips on his computer. Reproduce it in Chromium at 1280–1920 against the published artifact build (a sandboxed iframe with no byte ranges) and fix it.
   - Check the 1920@60 mp4s: codec level, size, preload, and the code path that picks 1920.
7. **No stops in the middle.** Remove the scroll-scrub stops from the arrival and the legs.
   - Once a clip starts, it plays smoothly at its own pace to the next station. Scroll or "הלאה" only starts it.
   - Keep the pixel-exact landing and the soft swaps at both ends.
8. **Jumping out of order** (two or more stations ahead):
   - **Default:** play the departure of the first leg (about 1.5–2 s), then a soft fade through warm light into the last 2–3 s of the final leg arriving at the target room. The rooms in between are skipped.
   - **Also:** keep the fast chained run behind `?jump=chain`, so the owner can compare.
   - **Going back:** stays the designed fade through light.

## Outputs
- `site/dist-artifact/` rebuilt, with `check-artifact` passing and the batches listed.
  - Run `tools/supplier-images.ts` only with `--offline`, with no network downloads.
  - Write the list of `dist-artifact` files that changed against version 6 to `site/.generated/artifact-changed.json`.
- A walkthrough video, at most 15 MB, 1280×720, at `/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/mock13/walkthrough.mp4`. It shows:
  - the desktop route with the legs playing smoothly;
  - one jump of 3 stations;
  - two wheels in the living room;
  - the style menu, into Nordic and into boho;
  - a zoom opened and closed.
- Phone screens at 390, in the same folder: a room, the strip, a wheel and the style menu.
- A short "MOCK13" section in `site/README.md`.

## Checks
typecheck, lint, vitest, e2e mock10–12 plus a new mock13 spec (smooth legs, jump, style menu, zoom always closes, phone fill). Both builds.

## Fixed rules
- 0 tokens, no var2, no commits, no keys, no network downloads.
- **Don't edit** `data/`, binding docs or render folders.
- **Never** `git stash`, `checkout` or `reset`. Never `npx` without `--no-install`. Don't run `playwright install`.
- **Your report:** a Hebrew summary of at most 8 lines.
