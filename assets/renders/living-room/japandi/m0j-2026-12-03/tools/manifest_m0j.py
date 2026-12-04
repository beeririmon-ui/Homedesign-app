#!/usr/bin/env python3
"""manifest_m0j.py: layers/manifest.json of M0-J, in the M0-N / M0-W v2 format (render-agent, 2026-12-04). 0 tokens.
  python3.12 -I -B manifest_m0j.py <m0j_dir> <split-manifest-part.json> <prep.json>
Refuses to overwrite an existing manifest (FB39: new files only)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import split_m0j as SP  # noqa: E402

SOLD = {"curtains": "yes, to price (brief ch. 5)", "framed-art": "on condition PR1 (no written rights): the layer is OFF on the public site; blank prints",
        "accent-sconces": "yes, to price", "vase": "yes (ILS 199)", "rug": "COMING SOON: a stand-in with no SKU (FB43); no price, no buy; the slot is a wheel",
        "floor-lamp": "yes, to price; the certificate before the first sale (S2B)", "planter": "yes (ILS 229)", "fixed-furniture": "NOT sold (plan B): fixed, no dot",
        "sofa-cover": "yes, to price (option Khaki Grey 150 x 230, CJCS103979026ZA)", "cushions": "yes: 3 covers to price, the gauze quilt ILS 199",
        "basket": "yes, to price", "tray": "yes (ILS 89)", "candle-holders": "yes (ILS 59)", "bowl": "yes, to price (black, CJJT276748901AZ)",
        "pendant": "on condition: the E27 kit (step 0)"}
NOTE = {"framed-art": "three thin ink frames 40 x 50 with washi mats and BLANK print areas (the model drew no print; no print layer until written rights, PR1)",
        "vase": "with one bare branch (filler), the same in every option", "planter": "with the olive (filler); the wall seen between its leaves comes with the layer",
        "fixed-furniture": "the sofa (raw linen, oak plinth) and the oak table (120 x 65 x 38); z 40 ABOVE the rug, its shadow at z 34 (on the rug too: taken out of the rug layer), so any rug sits under them",
        "rug": "the stand-in rug (flat weave, fine rib, stone grey, no border); the furniture's shadow on it lives in the fixed-furniture shadow (z 34): partner rugs use the same envelope",
        "sofa-cover": "over the left and middle seats (R5Q1), from the E12b edit", "cushions": "set A: linen 50 (French flax), charcoal 50, moss lumbar 30 x 50, and the beige-khaki gauze quilt folded on the right arm",
        "tray": "from the E1+E2 edit (dark walnut, 25.5 x 16.5)", "candle-holders": "with two cream pillar candles, lit (filler)",
        "bowl": "the footed black burnt-paulownia bowl, from E12b; its copper sheen taken to charcoal in code (prep_m0j.py)",
        "pendant": "the flat oval rice-paper lantern, its black cord, and its reflection in the glass (cut with it)",
        "accent-sconces": "down light only: the model's upward cones taken out of the hero in code (fix_light_m0j.py)"}


def main(m0j, part_p, prep_p):
    out = os.path.join(m0j, "layers", "manifest.json")
    if os.path.exists(out):
        raise SystemExit("exists: " + out)
    part = json.load(open(part_p))
    prep = json.load(open(prep_p))
    layers = []
    for e in part["layers"]:
        e = dict(e)
        e["sold"] = SOLD[e["slot"]]
        e["source"] = "hero-HJ.png cut in code (tools/masks_m0j.py + split_m0j.py)"
        e["note"] = NOTE.get(e["slot"], "")
        if e["slot"] == "framed-art":
            e["public"] = False
        layers.append(e)
    man = dict(
        id="japandi-living-room-m0j-2026-12-04", room="living-room", style="japandi", frame="M0-J", canvas=[2720, 1530], frame_box=[0, 0, 2720, 1530],
        base="../plate-PJ.png", empty_state="../plate-PJ-unlit.png",
        camera=dict(loc=[0.83, 4.64, 0.8], yaw=15.0, lens=24.0, u0=0.5, v0=0.66, tilt=0, status="PROPOSAL (clay/clay-m0j.json): for registration after approval 3 (brief ch. 13)"),
        compose="../plate-PJ.png; per layer in z order: shadow (multiply, at shadow_z), then the layer (straight alpha); lights (screen, z 90) times (1 - every alpha)",
        status="M0-J hero (brief scene-japandi-living-room-2026-12-03, FB46). Not QA'd; HD_PUBLIC=0 only.",
        method=("clay (tools/clay_m0j.py) -> guides (guide_m0j.py) -> P-J seedream 2K (the clay guide + the gate ed6 for the look) -> H-J seedream 2K "
                "(hero_input_m0j.py; refs: ed6 and its crops + 4 of OUR passed studio stills; no supplier image) -> the sconces' up-cones out in code "
                "(fix_light_m0j.py) -> E1+E2 and E12b nano 2K on one crop (text only; place_zone_m0j.py) -> grok segment map (0) + masks_m0j.py -> "
                "prep_m0j.py (product chroma fixes, plate registration, one grade) -> split_m0j.py (relit base, layers, shadows, lights, shared finish)"),
        grade=dict(file="tools/prep_m0j.py", **prep["grade"]), colour_fixes=prep.get("colour_fixes"),
        layers=layers, light=part["light"], influence_radius_px=SP.RADIUS,
        public_off=["framed-art (PR1: no written rights; the public frame is default-frame-m0j.png, without it)"],
        empty_slots=["wall-decor (no card)", "magazine-holder (no card)", "pouf (J2, belongs to M1-J)", "table-runner (moved to M1-J)"],
        not_in_frame=["wall-sconce (off-frame, not rendered; the armchair is off-frame too)"],
        fillers=["olive (planter)", "one bare branch (vase)", "two cream pillar candles 7 x 10 and 7 x 14, lit (candle-holders)"],
        files=dict(hero="../hero-HJ.png", plate="../plate-PJ.png", plate_unlit="../plate-PJ-unlit.png", default_frame_public="../default-frame-m0j.png",
                   default_frame_internal="../default-frame-m0j-internal.png", checks="../checks-m0j.json", sheet="../qa-sheet-m0j.jpg",
                   jobs="../../../../../prompts/styles-hero-2026-12-03/jobs.json"))
    json.dump(man, open(out, "w"), indent=1, ensure_ascii=False)
    print(out, len(layers))


if __name__ == "__main__":
    main(*sys.argv[1:4])
