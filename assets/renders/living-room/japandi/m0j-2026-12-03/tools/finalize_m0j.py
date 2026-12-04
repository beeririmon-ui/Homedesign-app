#!/usr/bin/env python3
"""finalize_m0j.py: after the refits, the M0-J frames and checks again from the repo files (render-agent, 2026-12-04). 0 tokens.
  python3.12 -I -B finalize_m0j.py <m0j_dir> <hero_graded.png (scratch)>
Composes default-frame-m0j-internal.png (every layer) and default-frame-m0j.png (public: the triptych layer off, PR1) at 1920 x 1080 from
layers/manifest.json; refreshes each layer's alpha_px, shadow_px and bbox_px in the manifest (the refits changed four of them) and adds
the refit record; writes checks-m0j.json: RND2 (hiding each product changes nothing outside its layer and its shadow) and the stack
against the finished hero."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import split_m0j as SP  # noqa: E402


def main(m0j, hero_p):
    mp = os.path.join(m0j, "layers", "manifest.json")
    man = json.load(open(mp))
    base = np.asarray(Image.open(os.path.join(m0j, "layers", man["base"])).convert("RGB"))
    h, w = base.shape[:2]
    lay = [(e["slot"], np.asarray(Image.open(os.path.join(m0j, e["layer"])).convert("RGBA")), np.asarray(Image.open(os.path.join(m0j, e["shadow"])).convert("RGB")))
           for e in man["layers"]]
    li = [(l["lamps"][0], np.asarray(Image.open(os.path.join(m0j, l["file"])).convert("RGB"))) for l in man["light"]]
    full = SP.compose(base, lay, li)
    pub = SP.compose(base, lay, li, skip=("framed-art",))
    Image.fromarray(cv2.resize(full, (1920, 1080), interpolation=cv2.INTER_AREA)).save(os.path.join(m0j, "default-frame-m0j-internal.png"), optimize=True)
    Image.fromarray(cv2.resize(pub, (1920, 1080), interpolation=cv2.INTER_AREA)).save(os.path.join(m0j, "default-frame-m0j.png"), optimize=True)
    rnd2 = {}
    for (k, L8, S8), e in zip(lay, man["layers"]):
        c2 = SP.compose(base, lay, li, skip=(k,))
        ch = np.abs(c2.astype(int) - full.astype(int)).max(-1) > 0
        reg = SP.dil((L8[..., 3] > 0) | (S8 < 255).any(-1), 1)
        rnd2[k] = dict(changed_px=int(ch.sum()), changed_outside_its_region_px=int((ch & ~reg).sum()))
        ys, xs = np.nonzero(L8[..., 3] > 0)
        e["alpha_px"] = int((L8[..., 3] > 127).sum())
        e["shadow_px"] = int((S8 < 254).any(-1).sum())
        e["bbox_px"] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
    rf = os.path.join(m0j, "layers", "refit-m0j.json")
    if os.path.exists(rf):
        man["refit"] = dict(file="refit-m0j.json", tool="tools/refit_m0j.py", rows=json.load(open(rf)))
        for e in man["layers"]:
            if e["slot"] in [r["slot"] for r in man["refit"]["rows"]]:
                e["note"] = (e.get("note", "") + "; scaled to the card in code (refit-m0j.json), the old footprint filled from the frame round it").lstrip("; ")
    json.dump(man, open(mp, "w"), indent=1, ensure_ascii=False)
    H8 = np.asarray(Image.open(hero_p).convert("RGB"))
    vig, g = SP.finish_fields(h, w)
    Hb = SP.bake(H8, vig, g).astype(int)
    d = np.abs(full.astype(int) - Hb).max(-1)
    checks = dict(rnd2_hide_one=rnd2, stack_vs_hero_finished=dict(mean=round(float(d.mean()), 2), p99=float(np.percentile(d, 99)),
                  note="the products are the hero's pixels (four scaled to the card); the room between them is the plate relit to the hero's light, the window the hero's"),
                  refit=man.get("refit"))
    old = os.path.join(m0j, "checks-m0j.json")
    if os.path.exists(old):
        checks["split"] = json.load(open(old)).get("split")
    json.dump(checks, open(old, "w"), indent=1)
    Image.fromarray(full).save(os.path.join(os.path.dirname(hero_p), "stack-full.png"))
    print(json.dumps({k: v["changed_outside_its_region_px"] for k, v in rnd2.items()}), json.dumps(checks["stack_vs_hero_finished"]))


if __name__ == "__main__":
    main(*sys.argv[1:3])
