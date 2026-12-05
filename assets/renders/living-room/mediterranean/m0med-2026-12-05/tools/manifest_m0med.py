#!/usr/bin/env python3
"""manifest_m0med.py: layers/manifest.json and layers/manifest-wheels-r1.json for M0-MED, in the M0-J format (render-agent, 2026-12-05).
0 tokens. It also re-composes the cushion sets B and C on the current base (after the trio-ring fix of the relight) and re-runs RND2
for each against the public default stack, so the wheel manifest carries numbers measured on the files as they now are.
  python3.12 -I -B manifest_m0med.py <m0med folder> <work_dir(scratch split)> <pix results...>
"""
import importlib.util
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("split_m0med", os.path.join(HERE, "split_m0med.py"))
SP = importlib.util.module_from_spec(spec)
spec.loader.exec_module(SP)

JOBS = "../../../../../prompts/styles-hero-2026-12-03/jobs.json"
PR = "assets/prompts/styles-hero-2026-12-03/"
CAMERA = dict(loc=[0.83, 4.69, 1.00], yaw=23.0, lens=24.0, u0=0.49, v0=0.63, tilt=0,
              status="PROPOSAL (clay/clay-m0med.json): for registration after approval 3 (brief ch. 13)")
COMPOSE = ("../plate-PMED.png; per layer in z order: shadow (multiply, at shadow_z), then the layer (straight alpha); "
           "lights (screen, z 90) times (1 - every alpha)")
STATUS = "M0-MED hero (brief scene-mediterranean-living-room-2026-12-05, FB53/FB54). Not QA'd; HD_PUBLIC=0 only."
METHOD = ("clay (tools/clay_m0med.py; camera solved inside the plan's licence) -> guides (guide_m0med.py) -> P-MED seedream 2K (the clay "
          "plate guide + the mirrored gate ed7 and its window crop for the look) -> H-MED seedream 2K (hero_input_m0med.py: the plate with "
          "the clay products at their places; refs: the mirrored gate + 3 of OUR passed studio stills; no supplier image) -> E-left, "
          "E-pend and E12 nano 2K on crops (text only; SIFT/RANSAC zone paste) -> grok segment map (0) + masks_m0med.py -> split_m0med.py "
          "(niche lime-wash and the sconces' up-light out in code, relit base, layers, shadows, lights, card-size refits on the layers, "
          "shared finish) -> slot_m0med.py (cushion sets B and C: nano 2K in-context edits of the bench crop, registered, tone-fitted, "
          "cut in code) -> manifest_m0med.py")
SOLD = {
    "curtains": "yes (brief ch. 5): 299 the pair",
    "framed-art": "on condition PR1 (no written rights): the layer is OFF on the public site; blank prints",
    "accent-sconces": "yes: 659 the pair, 339 each",
    "wall-decor": "on condition: one shipping offer for the three SKUs as one parcel, then the price (step 0)",
    "vase": "yes, to price (landing 116; not losing from 159)",
    "rug": "coming soon (FB43 stand-in, no SKU, no price, no buy button)",
    "planter": "yes, 459 (FB54: the Mashtela wide-lip 42 x 38 replaces the Villa Toscana pot)",
    "fixed-furniture": "fixed (the bench is in the shell; mattress and table are the furniture layer)",
    "sofa-cover": "yes, to price (landing 133; typical 179, an ex.11 exception)",
    "cushions": "set A: white 49, rust red 50 139, olive 30x50 119; the flax throw to price (139 site floor)",
    "magazine-holder": "yes: 179 (2.3%, ex.11)",
    "table-runner": "yes: 109",
    "tray": "yes, to price: 119",
    "candle-holders": "yes: 59 (5.1%, ex.11; 5 in stock)",
    "bowl": "yes, to price: 99 (FB54; render unchanged)",
    "pendant": "NOT YET ON SALE (FB54: rendered as briefed, marked 'עוד לא במכירה'); 74-day shipping without tracking to be written on the page",
}
NOTES = {
    "curtains": "one S-fold stack on the near side of the window niche; the sky glow on its window side",
    "framed-art": "three thin olive-wood frames 50 x 70, no mat, BLANK print areas (the model drew no print; no print layer until written "
                  "rights, PR1)",
    "accent-sconces": "travertine cylinders on walnut blocks, refit to the card in code (L x0.74, R x0.70); light downward only (the "
                      "upward glow removed in code)",
    "wall-decor": "the niche trio 13K509 / 01K024 / 07K524 lime-washed in code (the hero drew beige stoneware); 13K509 x1.08 to its 24 cm",
    "vase": "the amphora 12K121 in white lime slip with loop handles (E-left), refit x0.79 to 28 cm; one dry olive branch (filler)",
    "rug": "jute flatweave stand-in 240 x 340, the frame for the partners' rugs",
    "planter": "the Mashtela wide-lip pot (E-left), the pot refit x0.72 to 42 x 38; the olive (filler) keeps its place, the trunk extended",
    "fixed-furniture": "the mattress and the oak table; the bench is in the shell; its shadow (z 34) sits above the rug (20)",
    "sofa-cover": "the cotton gauze throw on the left half of the mattress; the gauze reads on the left end only (low)",
    "cushions": "set A (wheel default): white 50 + rust red 50 + olive lumbar 30 x 50 + the flax-brown muslin throw (E12 made it lighter); "
                "the cushion group refit x0.90 / x0.97",
    "magazine-holder": "black iron double arch with the cane carrier; two papers without readable text (filler)",
    "table-runner": "the linen runner across the table's left third, the front drop in the sun",
    "tray": "the acacia pebble tray (E12), refit x0.76 to 30 cm, the table under it filled by mirroring along the planks",
    "candle-holders": "the iron pair on the tray, candles cream 7 x 10 and 7 x 14, unlit (filler)",
    "bowl": "the carved paulownia dough bowl with figs (filler), on the blade's edge",
    "pendant": "the dense honey dome (E-pend), 242 px against the clay's 237; no bulb seen; the diagonal swirl reads weak (low)",
}
INFL = {k: v for k, v in SP.RADIUS.items()}

SETS = {
    "set-A": dict(default=True, role="default", products=[
        dict(card_id="cushions-cj-washed-cotton-frayed", card="data/products/cushions/cushions-cj-washed-cotton-frayed.json",
             sku="CJZT218451503CX", option={"size": "50x50", "other": "white"}),
        dict(card_id="cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master",
             card="data/products/master/cushions/cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master.json",
             sku="12000048653852402", option={"color": "rust-red-1pcs", "size": "50x50"}),
        dict(card_id="cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master",
             card="data/products/master/cushions/cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master.json",
             sku="12000048653852245", option={"color": "olive-green-1pcs", "size": "30x50"}),
        dict(card_id="sofa-cover-cj-cotton-muslin-fringe", card="data/products/sofa-cover/sofa-cover-cj-cotton-muslin-fringe.json",
             sku="CJYD205807538LO", option={"size": "150x200", "other": "flax-brown"})]),
    "set-B": dict(default=False, role="option", products=[
        dict(card_id="cushions-aliexpress-farmhouse-floral-pillow-covers-166217",
             card="data/products/cushions/cushions-aliexpress-farmhouse-floral-pillow-covers-166217.json",
             sku="12000059675354792", option={"color": "1", "size": "45x45"}, qty=2),
        dict(card_id="armchair-cushion-aliexpress-solid-sofa-cushion-cover-911182",
             card="data/products/pool/cushions/armchair-cushion-aliexpress-solid-sofa-cushion-cover-911182.json",
             sku="12000035593254184", option={"style": "c03", "size": "30x50"},
             note="the card's in-room SKU (the rust C03); no price yet, stock 2 (brief ch. 8: on condition; if sold out in step 0, the "
                  "French-flax rust red 30 x 50 replaces it)"),
        dict(card_id="bedspread-cj-muslin-blanket-beige-150x200",
             card="data/products/kids/bedspread/bedspread-cj-muslin-blanket-beige-150x200.json",
             sku="CJCS235508402BY", option={"color": "beige", "size": "200x150", "set": "1pc"})]),
    "set-C": dict(default=False, role="option", products=[
        dict(card_id="cushions-cj-linen-look-charcoal", card="data/products/cushions/cushions-cj-linen-look-charcoal.json",
             sku="CJZT113551604DW", option={"color": "blue", "style": "pillow-core-and-pillowcase", "size": "50x50"}),
        dict(card_id="cushions-cj-washed-cotton-frayed", card="data/products/cushions/cushions-cj-washed-cotton-frayed.json",
             sku="CJZT218451518RI", option={"size": "50x50", "other": "earthy-orange"}),
        dict(card_id="cushions-cj-washed-cotton-frayed", card="data/products/cushions/cushions-cj-washed-cotton-frayed.json",
             sku="CJZT218451513MN", option={"size": "30x50", "other": "moss-green"}),
        dict(card_id="sofa-cover-cj-cotton-muslin-fringe", card="data/products/sofa-cover/sofa-cover-cj-cotton-muslin-fringe.json",
             sku="CJYD205807526ZA", option={"size": "150x200", "other": "white"})]),
}


def rd(p, mode):
    return np.asarray(Image.open(p).convert(mode))


def pix_summary(paths):
    rows = []
    for p in paths:
        for line in open(p):
            f = line.strip().split("|")
            if len(f) == 5:
                rows.append(f)
    out = {}
    for n, v, c, a, b in rows:
        e = out.setdefault(n, dict(cards=set(), runs=0, verdicts=set(), max_inliers=0))
        e["cards"].add(c)
        e["runs"] += 1
        e["verdicts"].add("no copy" if ("no copy" in a and "no copy" in b) else "CHECK")
        for t in (a, b):
            w = t.split()
            if len(w) > 3 and w[3].isdigit():
                e["max_inliers"] = max(e["max_inliers"], int(w[3]))
    return {k: dict(cards=sorted(v["cards"]), runs=v["runs"], verdict="/".join(sorted(v["verdicts"])), max_inliers=v["max_inliers"])
            for k, v in out.items()}


def main(mdir, work, *pix):
    part = json.load(open(os.path.join(work, "split-manifest-part.json")))
    slot = json.load(open(os.path.join(work, "slot.json")))
    checks = json.load(open(os.path.join(mdir, "checks-m0med.json")))
    plab = json.load(open(os.path.join(work, "product-L.json")))
    pixs = pix_summary(pix)
    base = rd(os.path.join(mdir, "plate-PMED.png"), "RGB")
    layers = []
    for e in part["layers"]:
        layers.append((e["slot"], rd(os.path.join(mdir, e["layer"]), "RGBA"), rd(os.path.join(mdir, e["shadow"]), "RGB")))
    lights = [(l["lamps"][0], rd(os.path.join(mdir, l["file"]), "RGB")) for l in part["light"]]
    pub = SP.compose(base, layers, lights, skip=("framed-art",))
    full = SP.compose(base, layers, lights)
    # the cushions' default region (set A) for the RND2 of B and C
    LA = dict((k, (L, S)) for k, L, S in layers)["cushions"]
    def_region = SP.dil((LA[0][..., 3] > 0) | (LA[1] < 255).any(-1), 1)
    rnd2 = {}
    for name in ("B", "C"):
        L8 = rd(os.path.join(mdir, f"layers/cushions/set-{name}.png"), "RGBA")
        S8 = rd(os.path.join(mdir, f"shadows/cushions/set-{name}.png"), "RGB")
        swap = [(k, (L8 if k == "cushions" else L), (S8 if k == "cushions" else S)) for k, L, S in layers]
        comp = SP.compose(base, swap, lights, skip=("framed-art",))
        ch_ = np.abs(comp.astype(int) - pub.astype(int)).max(-1) > 0
        reg_ = def_region | SP.dil((L8[..., 3] > 0) | (S8 < 255).any(-1), 1)
        rnd2[name] = dict(changed_px=int(ch_.sum()), changed_outside_px=int((ch_ & ~reg_).sum()))
        Image.fromarray(comp).save(os.path.join(work, f"stack-set-{name}.png"))
        Image.fromarray(SP.compose(base, swap, lights)).save(os.path.join(work, f"stack-set-{name}-internal.png"))
    Image.fromarray(pub).save(os.path.join(work, "stack-public.png"))
    Image.fromarray(full).save(os.path.join(work, "stack-full.png"))
    fr = rd(os.path.join(mdir, "default-frame-m0med.png"), "RGB")
    same_public = bool(np.array_equal(fr, cv2.resize(pub, (1920, 1080), interpolation=cv2.INTER_AREA)))

    head = dict(room="living-room", style="mediterranean", frame="M0-MED", canvas=[2720, 1530], frame_box=[0, 0, 2720, 1530],
                base="../plate-PMED.png", empty_state="../plate-PMED-unlit.png", camera=CAMERA, compose=COMPOSE, status=STATUS,
                method=METHOD,
                grade=dict(file="tools/split_m0med.py", note="no separate grade pass: the plate and the hero came from one seedream "
                           "look (the mirrored gate); the plate is relit to the hero at 40 px (ratio 0.35..2.0) and the shared finish "
                           "(grain seed 1540, 0.15-stop vignette) is baked into the base, the unlit plate and every layer"),
                colour_fixes={"wall-decor (the niche trio)": checks["split"]["fixes"]["wall-decor lime-wash"] | dict(
                    rule="the SKU is a white lime slip over terracotta; L to the niche back wall + 3, chroma x 0.45, texture kept")})
    lay = []
    for e in part["layers"]:
        k = e["slot"]
        row = dict(e)
        row["sold"] = SOLD[k]
        row["source"] = ("hero-HMED.png cut in code (tools/masks_m0med.py + split_m0med.py)" if k != "cushions" else
                         "hero-HMED.png cut in code (tools/masks_m0med.py + split_m0med.py); the wheel default set A")
        row["note"] = NOTES[k]
        if k in plab:
            row["L_star"] = dict(mean=plab[k]["L_mean"], p05=plab[k]["L_p05"], p95=plab[k]["L_p95"])
        if k in pixs:
            row["pix_gate"] = pixs[k]
        if k == "framed-art":
            row["public"] = False
        if k == "pendant":
            row["on_sale"] = False
            row["badge_he"] = "עוד לא במכירה"
        lay.append(row)
    man = dict(id="mediterranean-living-room-m0med-2026-12-05", **head, layers=lay, light=part["light"], influence_radius_px=INFL,
               public_off=["framed-art (PR1: no written rights; the public frame is default-frame-m0med.png, without it)"],
               not_on_sale=["pendant (FB54: rendered as briefed, the badge 'עוד לא במכירה')"],
               coming_soon=["rug (FB43 stand-in, no SKU; the slot is built as a wheel by frontend-dev, its first tile 'coming soon')"],
               empty_slots=["wall-sconce, floor-lamp, basket, pouf (M1-MED, brief ch. 5)"],
               fillers=["olive (planter)", "one dry olive branch (vase)", "two cream pillar candles 7 x 10 and 7 x 14, unlit "
                        "(candle-holders)", "up to five figs (bowl)", "two papers without readable text (magazine-holder)"],
               files=dict(hero="../hero-HMED.png", plate="../plate-PMED.png", plate_unlit="../plate-PMED-unlit.png",
                          default_frame_public="../default-frame-m0med.png", default_frame_internal="../default-frame-m0med-internal.png",
                          checks="../checks-m0med.json", sheet="../qa-sheet-m0med.jpg", owner_sheet="../owner-sheet-m0med.jpg",
                          gate_mirrored="../gate-ref-mirrored.png", jobs=JOBS),
               refit=dict(tool="tools/split_m0med.py (REFITS)", rows=checks["split"]["refits"]),
               checks=dict(rnd2_hide_one=checks["rnd2_hide_one"], stack_vs_hero=checks["stack_vs_hero_finished"],
                           base=checks["split"]["base"], public_frame_matches_layers=same_public))
    json.dump(man, open(os.path.join(mdir, "layers", "manifest.json"), "w"), indent=1, ensure_ascii=False)

    sets = {}
    for sid, sd in SETS.items():
        nm = sid.split("-")[1]
        if sid == "set-A":
            src = dict(layer="layers/cushions/set-A.png", shadow="shadows/cushions/set-A.png",
                       source="the frame's own default layer (unchanged)", prompt_record=PR + "med-m0med-hero-hmed.json",
                       alpha_px=next(e for e in part["layers"] if e["slot"] == "cushions")["alpha_px"],
                       bbox_px=next(e for e in part["layers"] if e["slot"] == "cushions")["bbox_px"],
                       refit=[r for r in checks["split"]["refits"] if r["slot"] == "cushions"])
        else:
            s = slot[nm]
            src = dict(layer=s["layer"], shadow=s["shadow"], alpha_px=s["alpha_px"], bbox_px=s["bbox_px"],
                       source=f"nano-banana-2 2K in-context edit of the bench crop x 1240-2290, y 820-1411 of the public stack (text "
                              f"only, no image reference, no supplier image), registered, tone-fitted and cut in code (tools/slot_m0med.py)",
                       prompt_record=PR + f"med-m0med-cushions-set-{nm}.json", registration=s["registration"], tone_fit=s["tone_fit"],
                       refit=s["refits"], rnd2=rnd2[nm])
        prods = [dict(p, role=sd["role"]) for p in sd["products"]]
        sets[sid] = dict(products=prods, default=sd["default"], studio=None, **src,
                         L_star=(dict(mean=plab["cushions"]["L_mean"], p05=plab["cushions"]["L_p05"], p95=plab["cushions"]["L_p95"])
                                 if sid == "set-A" else dict(mean=plab[f"cushions {nm}"]["L_mean"], p05=plab[f"cushions {nm}"]["L_p05"],
                                                             p95=plab[f"cushions {nm}"]["L_p95"])),
                         pix_gate=pixs.get("cushions" if sid == "set-A" else sid))
    sets["set-B"]["note"] = ("the florals drawn 190 px wide against 174 for 45 cm (+9%): the group refit x0.93 / x0.95 in code; two pattern "
                             "surfaces in the frame, the Bible 6 maximum")
    sets["set-C"]["note"] = "the Aegean blue drawn 7% under its 50 cm (left as drawn: a refit tore the set); blue about 1% of the frame"
    wman = dict(id="mediterranean-living-room-m0med-wheels-r1-2026-12-05", **head,
                public_off=man["public_off"], not_on_sale=man["not_on_sale"], coming_soon=man["coming_soon"], files=man["files"],
                wheels=dict(cushions=dict(slot="cushions", z=55, shadow_z=54, default="set-A", order=["set-A", "set-B", "set-C"],
                                          sets=sets)),
                wheels_r1=dict(date="2026-12-05", brief="briefs/scene-mediterranean-living-room-2026-12-05.md ch. 8",
                               status="not QA'd; HD_PUBLIC=0 only (rule 7)", previous="manifest.json",
                               how="room-wheel method: nano-banana-2 2K in-context edit of the bench crop, registered, tone-fitted, cut "
                                   "in code; RND2 0 outside the slot",
                               lights="the cushions are not lamps; the sconces' cones and the pendant glow are the same in every set",
                               grade="cut from the finished public stack (display space), as the frame's layers are baked",
                               jobs=JOBS, qa_sheet="../cushions-wheel-m0med.jpg",
                               studio="MISSING: the three cushion-set stills (brief ch. 10) failed at the provider (flux-2 provider_error "
                                      "on A r1-r3, B r2-r3, C r1-r3, refunded, 0 tokens; B r1 drew plump pillows, not used). The wheel "
                                      "tiles wait for them; the next run sends them again",
                               rnd2=rnd2,
                               notes=["the base under the cushions is the relit plate after the trio-ring fix (split_m0med.py "
                                      "FRAME_RING); B and C were re-composed and RND2 re-run on it here",
                                      "911182 (set B lumbar) is on condition: no price, stock 2 (brief ch. 8)"]))
    json.dump(wman, open(os.path.join(mdir, "layers", "manifest-wheels-r1.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(dict(rnd2=rnd2, public_frame_matches_layers=same_public, pix={k: (v["runs"], v["verdict"], v["max_inliers"])
                                                                                   for k, v in pixs.items()})))


if __name__ == "__main__":
    main(*sys.argv[1:])
