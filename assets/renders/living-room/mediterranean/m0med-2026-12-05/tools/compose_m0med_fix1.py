#!/usr/bin/env python3
"""compose_m0med_fix1.py: the fix1 frames and checks from the staged files only (render-agent, 2026-12-08). 0 tokens.
  python3.12 -I -B compose_m0med_fix1.py <stage> <work> [fix1|fix2]  (the manifest part work/split-manifest-part-<sfx>.json)
Writes default-frame-m0med-fix1.png (public, no trio: PR1) and default-frame-m0med-internal-fix1.png (1920 x 1080, INTER_AREA), the
canvas stacks for the sheets (A, B, C), and checks-compose-fix1.json: RND2 hide-one for every layer, the options B and C against A,
the empty room (the base, exposure A) against the full room (exposure B) outside every product / shadow / light, and the frame's
numbers against the Bible."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import split_m0med as SP  # noqa: E402

dil = SP.dil


def main(stage, work, sfx="fix1"):
    man = json.load(open(os.path.join(work, f"split-manifest-part-{sfx}.json")))
    rgb8 = lambda p: np.asarray(Image.open(p).convert("RGB"))
    rgba8 = lambda p: np.asarray(Image.open(p).convert("RGBA"))
    base = rgb8(os.path.join(stage, "plate-PMED-fix1.png"))
    unlit = rgb8(os.path.join(stage, "plate-PMED-unlit-fix1.png"))
    layers = [(e["slot"], rgba8(os.path.join(stage, e["layer"])), rgb8(os.path.join(stage, e["shadow"]))) for e in man["layers"]]
    lights = [(l["lamps"][0], rgb8(os.path.join(stage, l["file"]))) for l in man["light"]]
    full = SP.compose(base, layers, lights)
    pub = SP.compose(base, layers, lights, skip=("framed-art",))
    Image.fromarray(cv2.resize(full, (1920, 1080), interpolation=cv2.INTER_AREA)).save(os.path.join(stage, f"default-frame-m0med-internal-{sfx}.png"), optimize=True)
    Image.fromarray(cv2.resize(pub, (1920, 1080), interpolation=cv2.INTER_AREA)).save(os.path.join(stage, f"default-frame-m0med-{sfx}.png"), optimize=True)
    Image.fromarray(full).save(os.path.join(work, "stack-full.png"))
    Image.fromarray(pub).save(os.path.join(work, "stack-public.png"))
    rnd2 = {}
    for k, L8, S8 in layers:
        c2 = SP.compose(base, layers, lights, skip=(k,))
        ch = np.abs(c2.astype(int) - full.astype(int)).max(-1) > 0
        reg = dil((L8[..., 3] > 0) | (S8 < 255).any(-1), 1)
        rnd2[k] = dict(changed_px=int(ch.sum()), changed_outside_its_region_px=int((ch & ~reg).sum()))
    defL = [L for k, L, S in layers if k == "cushions"][0]
    defS = [S for k, L, S in layers if k == "cushions"][0]
    dreg = dil((defL[..., 3] > 0) | (defS < 255).any(-1), 1)
    opts = {}
    for name in ("B", "C"):
        L8 = rgba8(os.path.join(stage, "layers", "cushions", f"set-{name}-fix1.png"))
        S8 = rgb8(os.path.join(stage, "shadows", "cushions", f"set-{name}-fix1.png"))
        swap = [(k, (L8 if k == "cushions" else L), (S8 if k == "cushions" else S)) for k, L, S in layers]
        for vis, skip in (("public", ("framed-art",)), ("internal", ())):
            comp = SP.compose(base, swap, lights, skip=skip)
            ref = pub if vis == "public" else full
            ch = np.abs(comp.astype(int) - ref.astype(int)).max(-1) > 0
            reg = dreg | dil((L8[..., 3] > 0) | (S8 < 255).any(-1), 1)
            opts[f"{name}-{vis}"] = dict(changed_px=int(ch.sum()), changed_outside_px=int((ch & ~reg).sum()))
            if vis == "public":
                Image.fromarray(comp).save(os.path.join(work, f"stack-set-{name}.png"))
    allreg = np.zeros(base.shape[:2], bool)
    for k, L8, S8 in layers:
        allreg |= (L8[..., 3] > 0) | (S8 < 255).any(-1)
    for k, Lg8 in lights:
        allreg |= (Lg8 > 0).any(-1)
    out = ~dil(allreg, 1)
    dAB = np.abs(pub.astype(int) - base.astype(int)).max(-1)
    checks = dict(rnd2_hide_one=rnd2, options_vs_default=opts,
                  empty_vs_full=dict(unlit_equals_base=bool((unlit == base).all()), outside_px=int(out.sum()), max_diff_outside=int(dAB[out].max())),
                  frames=dict(public=f"default-frame-m0med-{sfx}.png", internal=f"default-frame-m0med-internal-{sfx}.png"))
    json.dump(checks, open(os.path.join(stage, f"checks-compose-{sfx}.json"), "w"), indent=1)
    print(json.dumps(dict(rnd2_max=max(v["changed_outside_its_region_px"] for v in rnd2.values()), options=opts, empty_vs_full=checks["empty_vs_full"])))


if __name__ == "__main__":
    main(*sys.argv[1:4])
