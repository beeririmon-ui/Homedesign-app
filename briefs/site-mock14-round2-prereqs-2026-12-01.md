# Brief: MOCK14, the site's prerequisites for wheels round 2 (frontend-dev, 2026-12-01)

## Why
- FB36/FB37: round 2 adds 22 wheels in batches, one room at a time. The render agent found that the site can't take them yet (`assets/renders/tools/README.md`, `docs/proposals/wm-wheels-round2-2026-12-01.md` §4 and §6).
- Batch 1 (the living room) is rendering now. Its manifest will be `assets/renders/living-room/warm-modern/fb13-2026-11-25/layers/manifest-wheels-r2.json`, next to `manifest-wheels-r1.json`.

## The task (0 tokens)
1. **Several wheel manifests per frame:** each frame takes a list of manifests (r1, r2, …).
   - Merge them by slot; a later round adds wheels and never replaces earlier ones.
   - The existing single `wheel_manifest` keeps working.
   - A test: M0-W with r1 and a fixture r2 shows all wheels, and every combination composes.
2. **D2:** its own wheels manifest. It shares a folder with D1, so give each frame its own file name or key.
3. **Two rows in one slot:** MB1's lamps have two layer rows for one slot. The site must accept a slot with several layers per option, composed together.
4. **The choice persists across frames of the same room:** a wheel choice made in MB0 is the one shown in MB1, and the same for B2↔B1 and D1↔D2.
   - By slot and option id.
   - Only where the other frame has that option; otherwise it shows its default.
5. **SHARE-L1, supplier names in the share build:** the share build's page code holds about 221 card ids with supplier and listing numbers (e.g. `-aliexpress-…-180502`). In `HD_SHARE=1` only:
   - map every card id to a short stable alias, such as a hash;
   - strip supplier names, listing numbers and supplier fields from the data the page ships.
   - The preview build stays as it is.
   - Add a check to `scripts/release.py`'s scan that fails the share build on a supplier name or listing-number pattern.

## Then
Run `python3.12 scripts/release.py --only site` and report the plan's table. Don't publish; I publish from the plan (skill `site-release`).

## Fixed rules
- Never download or ship supplier images.
- No `git stash`, `checkout`, `reset`, `mv` or `rebase`. No commits.
- Use `npx` only with `--no-install`.
- Add a short MOCK14 section to `site/README.md`.
- **Your summary:** Hebrew, at most 8 lines.
