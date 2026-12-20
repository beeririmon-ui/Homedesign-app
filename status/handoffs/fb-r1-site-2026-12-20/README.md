# FB-R1 site handoff (render session → coordinator frontend-dev, MOCK44)

Unapplied work from a frontend-dev run in the render session, stopped once the coordinator took over site/ for FB-R1.
Nothing here is applied to site/. Use it, adapt it or ignore it.

- `site.diff`: tracked site/ edits (git diff format, from the repo root).
- `new-files/site/...`: new files. These are 11 tour configs (9 nordic MB0, MB1, H0, C0, B1, B2, K-boy, K-girl, W0, plus 2 modern-country MB0, MB1), `tools/tour/gate_wheels.py`, `tools/make-shared-pages.ts` and a test.
- `gen_cfg.py`: generates the tour configs from the manifest-wheels files.

Status: the 11 frames were built and passed the wheels gate locally (0–2 levels). The release checks and screenshots were not run.
Result: 64 slots and 22 wheels.

## Loader for manifest-wheels
- Config: `wheels_stack: true` and `camera_from_manifest`.
- Drop rows marked `superseded`.
- A wheel set with `product` and `card`: use card = basename(card).
- Mask lights with the max alpha of all rows, not 1−Π(1−a).
- The `studio` field is the thumbnail. Resolve bare still ids through `.generated/stills.rows.json`.
- 26 cards are missing from `tools/tour/rooms.products.json`; the list is in the diff.
- `web/src/tour/data.ts` SR merge: keep the order of the empty rooms. Otherwise D0, HDx and HT get dropped.

## Share budget
- The last published share build has 490 files, not 496. Building the frames the usual way adds 6–9 files per frame, which doesn't fit.
- Proposal:
  - reuse the empty-room sheet as the base;
  - `make-shared-pages.ts` packs the 1920 pages whole onto shared 4096 sheets with `crop:[x,y,w,h]` (needs `atlasCrop()` in the engine);
  - studio sheets hold 32 each.
  That makes 9 new files in total, about 499.
- Shared frames must skip make-phone-widths and make-zoom-plates.
- Tests to update: mock31, mock27, mock43, mock42.
- Environment blocker: `site/.cache/supplier-images` was empty in this container. The FB67 print wheels drop out and mock20, mock24 and s17-rights fail. Release where that cache exists.

## Halo: cause and fix
- Tour: in `web/src/tour/gl.ts`, `EDGE_FS` builds a warm band of ±2 texels on a half-resolution mask, with a gain of 2.2 (8+ px spilling outside the silhouette).
  - Fix: a 1-texel line inside the product, at alpha 0.5, in RIM #F4F1EC, with no gain.
- `room.css` `.outlines`: change to fill none, a 1.25 px stroke and two 0.5 px dark drop-shadows. Remove the 12 px glow.
- The mask path (make-masks.py, alpha > 127, approxPolyDP 1.2) is already tight.
- The halo is specified in `docs/site-art-direction-2026-11-02.md` §6.4 (an 8 px blur), which FB-R1 overrides. skeleton-spec has nothing about it.
