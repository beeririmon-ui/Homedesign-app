# Japandi kitchen and dining room: D1-J and D2-J (2026-12-05)

Render-agent, per `briefs/scene-japandi-dining-2026-12-05.md`, the M0-J method. Nothing here has been through QA yet: HD_PUBLIC=0 only.

## Frames
- **Cameras:** both frames share the centre PD (2.80, 3.80, 1.10), a 24 mm lens, u0 0.52, v0 0.43 and tilt 0. D1-J looks at yaw −56 and D2-J at yaw −86. A rotation homography (`tools/project_dj.py`) maps one frame onto the other exactly, at every depth.
- **Composition:** start from `plate-D1J.png` or `plate-D2J.png`. Then, for each layer in z order, multiply its shadow and lay the layer over it (straight alpha). Last, screen the lights, times (1 − every alpha). The full spec is in `layers/manifest.json`.
- **Empty room:** `plate-D1J-unlit.png` and `plate-D2J-unlit.png`.

## Files
| What | Where |
| --- | --- |
| Layers and shadows | `layers/D1/<slot>/<product>.png` and `shadows/D1/<slot>/<product>.png`, the same for D2. Lights are in `light/D1/` and `light/D2/` |
| Sample slot (D1-J centerpiece vase, 3 options) | `layers/manifest-wheels.json` and `vase-wheel-d1j.jpg` |
| Records | `checks.json` (RND2, stack vs hero, cross-frame sizes, pix gate) and `gate-dj.json` (pixcheck + pix3 for every product layer: 1×, a ×3 crop, and the raw returns) |
| Sheets | `owner-sheet-dj.jpg` (approval 3) and `qa-sheet-dj.jpg` |
| Ledger | `assets/prompts/japandi-house-2026-12-05/jobs.json` |

## Pipeline (`tools/`)
1. `clay_dj.py`, then `guide_dj.py`.
2. P-D1J and P-D2J: seedream 2K. Fixes in code:
   - `fix_plate_d1j.py`: the jamb.
   - `warp_plate_d2j.py`: a homography onto the clay.
   - `project_dj.py`: tone and the bottom band.
3. H-D1J and H-D2J: seedream 2K, input from `hero_input_dj.py`.
4. Group edits: nano 2K on crops, through `edit_dj.py`. The inputs are built in code at the card size:
   - `refit_input_dj.py`: E1b and E4b.
   - `d2_inputs_dj.py`: E3 and E5.
   - `reedit_inputs_dj.py`: V2c, E3c and E5c.
   - `vase_input_dj.py`: V3.
5. Code moves:
   - `curtain_move_dj.py`: the curtain.
   - `sprig_trim_dj.py`: the sprig.
6. Grok segment maps (free), placed with `seg_dj.py`.
7. `masks_dj.py`.
8. `split_dj.py`: the relit base, the layers, shadows and lights, and the shared finish. D1-J's cutting boards are D2-J's, projected.
9. `gate_dj.py`, then `manifest_dj.py`, `sheets_dj.py` and `handoff_dj.py`.

No supplier image was used as an input or a reference in any call.
