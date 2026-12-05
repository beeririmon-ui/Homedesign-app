#!/usr/bin/env python3
"""manifest_dj.py: layers/manifest.json (both frames, the M0-J format), layers/manifest-wheels.json (the sample slot) and checks.json
(render-agent, 2026-12-05). 0 tokens. Also the cross-frame check: every product seen in both frames, its D2-J mask projected into D1-J
(the rotation homography) against its D1-J mask (IoU, width and height ratio): the same product should be the same size in both.
  python3.12 -I -B manifest_dj.py <scratch dj folder> <repo dj folder> <gate.json>"""
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import project_dj as PJ  # noqa: E402

CAM = {"D1-J": dict(loc=[2.80, 3.80, 1.10], yaw=-56.0, lens=24.0, u0=0.52, v0=0.43, tilt=0),
       "D2-J": dict(loc=[2.80, 3.80, 1.10], yaw=-86.0, lens=24.0, u0=0.52, v0=0.43, tilt=0)}


def cross_frame(work):
    M1 = dict(np.load(os.path.join(work, "split", "masks-d1.npz")))
    M2 = dict(np.load(os.path.join(work, "split", "masks-d2.npz")))
    h, w = next(iter(M1.values())).shape
    mx, my = PJ.map_coords("D2-J", "D1-J", w, h)
    out = {}
    for k in sorted(set(M1) & set(M2)):
        if k in ("fixed-furniture", "dining-rug", "kitchen-runner", "bench-pad", "table-runner"):
            continue                                   # partly outside one frame: a bbox ratio means nothing
        p = cv2.remap(M2[k].astype(np.uint8), mx, my, cv2.INTER_NEAREST) > 0
        a = M1[k]
        if not p.any() or not a.any():
            continue
        iou = (p & a).sum() / max((p | a).sum(), 1)
        ya, xa = np.nonzero(a)
        yp, xp = np.nonzero(p)
        out[k] = dict(iou=round(float(iou), 3), d1_wh=[int(np.ptp(xa) + 1), int(np.ptp(ya) + 1)], d2_projected_wh=[int(np.ptp(xp) + 1), int(np.ptp(yp) + 1)],
                      w_ratio=round(float((np.ptp(xa) + 1) / (np.ptp(xp) + 1)), 3), h_ratio=round(float((np.ptp(ya) + 1) / (np.ptp(yp) + 1)), 3))
    return out


def main(work, repo, gate_p):
    S = json.load(open(os.path.join(work, "split", "split-out.json")))
    G = json.load(open(gate_p))
    gate = {r["layer"]: r["passed"] for r in G["layers"]}
    frames = {}
    for tag, f in S["files"].items():
        fr = f"{tag}-J"
        rows = []
        for r in f["rows"]:
            r = dict(r)
            r["pix_gate"] = gate.get(r["layer"], "not run (not sold: filler, fixed or stand-in)")
            rows.append(r)
        frames[fr] = dict(frame_id=tag, camera=CAM[fr], canvas=[2720, 1530], frame_box=[0, 0, 2720, 1530],
                          base=f"../{f['base']}", empty_state=f"../{f['unlit']}",
                          compose=f"../{f['base']}; per layer in z order: shadow (multiply, at shadow_z), then the layer (straight alpha); "
                                  "lights (screen, z 90) times (1 - every alpha)",
                          layers=rows, light=f["lights"], hero=f"../hero-H{tag}J.png", default_frame=f"../default-frame-{tag.lower()}j.png",
                          empty_slots=["paper-towel-holder (no SKU passed check 1; the slot stays empty)", "floor-vase", "canisters", "utensil-crock"])
    man = dict(id="japandi-kitchen-dining-dj-2026-12-05", room="kitchen-dining", style="japandi", frames=frames,
               status="not QA'd; HD_PUBLIC=0 only until QA and approval 3",
               method="clay (clay_dj.py) -> guides (guide_dj.py) -> P-D1J / P-D2J seedream 2K -> H-D1J / H-D2J seedream 2K (our plates, our "
                      "passed studio stills; no supplier image) -> group edits nano 2K on crops (edit_dj.py; refit inputs in code, E1b/E4b/E3c/E5c) -> "
                      "grok segment maps (0) + masks_dj.py -> split_dj.py (relit base, layers, shadows, lights, shared finish; D1-J boards = "
                      "D2-J boards projected) -> gate_dj.py (pixcheck + pix3)",
               jobs="../../../../../prompts/japandi-house-2026-12-05/jobs.json", checks="../checks.json", owner_sheet="../owner-sheet-dj.jpg",
               qa_sheet="../qa-sheet-dj.jpg", note="every file is new (FB39)")
    json.dump(man, open(os.path.join(repo, "layers", "manifest.json"), "w"), indent=1, ensure_ascii=False)
    D1 = S["files"]["D1"]
    vrow = next(r for r in D1["rows"] if r["slot"] == "centerpiece-vase")
    opts = {vrow["product"]: dict(layer=vrow["layer"], shadow=vrow["shadow"], alpha_px=vrow["alpha_px"], shadow_px=vrow["shadow_px"],
                                  bbox_px=vrow["bbox_px"], source="the frame's own default layer (unchanged)", pix_gate=gate.get(vrow["layer"]),
                                  light="", colour={}, note="meiping M, 33 x 22.4")}
    for pid, r in S["vase_options"].items():
        o = {k: v for k, v in r.items() if k != "rnd2"}
        o.update(rnd2=r["rnd2"], pix_gate=gate.get(r["layer"]), light="", colour={},
                 note="tapered Black L, 28 cm (V2c)" if "tapered" in pid else "coarse-sand Tall, 30 cm (V3)")
        opts[pid] = o
    wheels = dict(id="japandi-kitchen-dining-wheels-dj-2026-12-05", frame="D1-J",
                  wheels={"centerpiece-vase": dict(slot="centerpiece-vase", z=56, shadow_z=55, default=vrow["product"], options=opts)},
                  how="each option from its own hero state (the default canvas changed only inside 785,640,1005,906; the sprig above Z 1.10 "
                      "the default's), cut in code; the shadow over the frame's base within 50 px; the runner layer completed behind the meiping",
                  lights="the pair's screen layer is filled under the products from round them: an option that uncovers the wall gets the wash",
                  grade="the shared finish (seed 1540) as every layer", rnd2="0 px changed outside the option's and the default's regions (checks.json)")
    json.dump(wheels, open(os.path.join(repo, "layers", "manifest-wheels.json"), "w"), indent=1, ensure_ascii=False)
    checks = dict(S["rec"])
    checks["cross_frame_same_product"] = cross_frame(work)
    checks["cross_frame_note"] = ("measured on the heroes' own drawings (masks before the projections): it is why D1-J's boards and stone block "
                                  "and D2-J's cruet, mills, bowl and pears are the other frame's layers projected; those final layers are "
                                  "identical across the frames by construction (split_dj.py)")
    checks["pix_gate"] = dict(passed=G["passed"], total=len(G["layers"]), failed=G["failed"], file="gate-dj.json")
    json.dump(checks, open(os.path.join(repo, "checks.json"), "w"), indent=1)
    print(json.dumps(checks["cross_frame_same_product"]))


if __name__ == "__main__":
    main(*sys.argv[1:4])
