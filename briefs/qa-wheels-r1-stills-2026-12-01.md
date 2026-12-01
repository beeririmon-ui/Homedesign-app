# Brief: QA of wheels round 1 and the first studio stills (qa-agent, 2026-12-01)

## Scope (EFF1: only what changed)
1. **Wheels round 1:** 11 wheels in 7 rooms. Each manifest `manifest-wheels-r1.json` sits next to its room's manifest:
   - `assets/renders/living-room/warm-modern/fb13-2026-11-25/layers/`
   - `assets/renders/dining/warm-modern/stage1-2026-11-20/`
   - `assets/renders/bath/warm-modern/stage1-2026-11-17/layers/`
   - `assets/renders/bath/warm-modern/b1-2026-11-19/layers/`
   - `assets/renders/master/warm-modern/stage1-2026-11-17/layers/`
   - `assets/renders/work/warm-modern/stage1-2026-11-20/layers/`
   - `assets/renders/boy/warm-modern/stage1-2026-11-24/`
2. **The studio stills published so far:** living room, kitchen and bath, plus the wheel-option stills. The index is `assets/renders/wheel-studio/warm-modern/manifest.json`; the spec is `docs/proposals/wm-studio-stills-all-2026-11-28.md`.

## What to check, per asset
- **Faithfulness:** each option against its card (`data/products/**`) and its SKU photos.
  - The photos are in `site/.cache/supplier-images/` or the card URLs. Keep any copy in your scratch folder, and read them with `python3.12 -I`.
  - Shape, colour, material, set composition and sold unit.
- **In the room:**
  - each option composes on the room's stack with RND2 0 outside its region;
  - no pasted look (`assets/renders/tools/finish/` has `scan_edge_bleed.py` and `pasted_test.py`, or use your own);
  - the light and shadow match the room's FB16 grade;
  - the size is plausible against the card's dimensions.
- **The stills:**
  - no halo or light rim;
  - the product is whole and not cut;
  - the background and fill are the same across the set;
  - no supplier pixels: compare against the SKU photos for any composite.
- **The site:** in the published build (`site/dist-artifact/`), each new wheel shows its options and its studio pictures.

## Outputs
- `docs/qa/qa-wheels-r1-stills-2026-12-01.md`: one line per asset (pass, fail or minor) with the reason, plus a short summary.
- **Failures:** the asset, why, and the smallest fix.
- **Low findings:** one line each, appended to `status/backlog-low.md`.

## Fixed rules
- Read-only on assets, `data/`, `docs/` (except your report) and `site/`.
- 0 tokens, no var2, no commits, no keys. Supplier pixels only in your scratch folder.
- **Your summary:** Hebrew, at most 8 lines.
