#!/usr/bin/env python3
"""fix4_m0med.py: M0-MED fix4, QA M0MED-F11 (docs/qa/qa-m0med-fix23-2026-12-09.json; render-agent, 2026-12-09). 0 tokens.
  python3.12 -I -B fix4_m0med.py <m0med_dir> <work>
The fix2 bowl re-cut by colour dropped the pixels where the fix1 bowl alpha carried the right iron candle plate in front of its candle
(canvas about x 1667-1696, y 1305-1314): the candle-holders layer has no alpha there, so the base table showed through (L 15.6 -> 69.8).
The fix: those fix1 bowl pixels (the dropped, dark part next to the candle plate only: the plate's front rim; NOT the fix2 blot under
the bowl, which fix2 removed on purpose) go into a new candle-holders layer, -fix4, over its own pixels (straight alpha "over").
Its shadow stays the fix2 file. New files only: layers/candle-holders/...-fix4.png, layers/manifest-fix4.json (manifest-fix3 with the
candle-holders row on -fix4), default-frame-m0med-fix4.png / -internal-fix4.png, checks-compose-fix4.json (RND2 hide-one, the options
B and C against the default, the empty room, and the change against fix3, which must sit inside the patch)."""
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
PLATE_BOX = (1655, 1298, 1710, 1322)     # around the right candle's plate rim, above the figs; the fix2 blot under the bowl is below y 1340


def dump(p, d):
    tmp = p + ".tmp"
    json.dump(d, open(tmp, "w"), indent=1, ensure_ascii=False)
    os.replace(tmp, p)


def main(mdir, work):
    rgb8 = lambda p: np.asarray(Image.open(p).convert("RGB"))
    rgba8 = lambda p: np.asarray(Image.open(p).convert("RGBA"))
    m1 = json.load(open(os.path.join(mdir, "layers", "manifest-fix1.json")))
    m3 = json.load(open(os.path.join(mdir, "layers", "manifest-fix3.json")))
    row = lambda m, s: [e for e in m["layers"] if e["slot"] == s][0]
    b1 = rgba8(os.path.join(mdir, row(m1, "bowl")["layer"])).astype(np.float32) / 255
    b3 = rgba8(os.path.join(mdir, row(m3, "bowl")["layer"])).astype(np.float32) / 255
    crow = row(m3, "candle-holders")
    c3 = rgba8(os.path.join(mdir, crow["layer"])).astype(np.float32) / 255
    h, w = b1.shape[:2]
    box = np.zeros((h, w), bool)
    x0, y0, x1, y1 = PLATE_BOX
    box[y0:y1, x0:x1] = True
    L1 = cv2.cvtColor(b1[..., :3], cv2.COLOR_RGB2Lab)[..., 0]
    dropped = (b1[..., 3] > 0) & (b3[..., 3] < b1[..., 3]) & (c3[..., 3] < 1) & box
    core = dropped & (L1 < 40)
    patch = (dil(core, 1) & dropped)
    a_add = np.where(patch, b1[..., 3], 0.0)
    a_c = c3[..., 3]
    a_new = a_c + a_add * (1 - a_c)
    rgb_new = np.where((a_new > 0)[..., None],
                       (c3[..., :3] * a_c[..., None] + b1[..., :3] * (a_add * (1 - a_c))[..., None]) / np.maximum(a_new[..., None], 1e-6),
                       c3[..., :3])
    L8 = np.dstack([np.clip(np.rint(rgb_new * 255), 0, 255).astype(np.uint8), np.rint(np.clip(a_new, 0, 1) * 255).astype(np.uint8)])
    L8[L8[..., 3] == 0] = 0
    keep = ~patch
    L8[keep] = (c3[keep] * 255 + 0.5).astype(np.uint8)        # outside the patch: the fix1 candle-holders layer byte for byte
    src = rgba8(os.path.join(mdir, crow["layer"]))
    L8[keep] = src[keep]
    name = os.path.basename(crow["layer"]).replace("-fix1.png", "-fix4.png")
    rel = os.path.join("layers", "candle-holders", name)
    dst = os.path.join(mdir, rel)
    assert not os.path.exists(dst), dst
    Image.fromarray(L8).save(dst, optimize=True)
    ys, xs = np.nonzero(patch)
    rec = dict(finding="M0MED-F11", patch_px=int(patch.sum()), patch_bbox=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1],
               source="the fix1 bowl layer's pixels there (the plate's front rim), over the fix1 candle-holders layer", layer=rel,
               L_star_patch=round(float(cv2.cvtColor(L8[..., :3][patch].astype(np.float32)[None] / 255, cv2.COLOR_RGB2Lab)[0, :, 0].mean()), 1))
    # the frame manifest fix4
    fm = json.loads(json.dumps(m3))
    fm["id"] = "mediterranean-living-room-m0med-2026-12-05-fix4"
    fm["status"] = "M0-MED fix4 (QA M0MED-F11: the right candle plate restored). Not QA'd; HD_PUBLIC=0 only."
    for e in fm["layers"]:
        if e["slot"] == "candle-holders":
            e["layer"] = rel
            e["alpha_px"] = int((L8[..., 3] > 127).sum())
            e["fix4"] = dict(rec, why="the fix2 bowl re-cut dropped the plate rim (the candle-holders alpha had none there)")
    fm["fix4"] = {"date": "2026-12-09", "previous": "manifest-fix3.json (unchanged)", "changed": ["candle-holders"],
                  "qa": "docs/qa/qa-m0med-fix23-2026-12-09.json M0MED-F11", "tool": "tools/fix4_m0med.py", "checks": "../checks-compose-fix4.json"}
    fm["files"] = dict(fm["files"], default_frame_public="../default-frame-m0med-fix4.png",
                       default_frame_internal="../default-frame-m0med-internal-fix4.png")
    dump(os.path.join(mdir, "layers", "manifest-fix4.json"), fm)
    # frames and checks
    base = rgb8(os.path.join(mdir, "layers", fm["base"]))
    unlit = rgb8(os.path.join(mdir, "plate-PMED-unlit-fix1.png"))
    lay = lambda m: [(e["slot"], rgba8(os.path.join(mdir, e["layer"])), rgb8(os.path.join(mdir, e["shadow"]))) for e in m["layers"]]
    layers, layers3 = lay(fm), lay(m3)
    lights = [(l["lamps"][0], rgb8(os.path.join(mdir, l["file"]))) for l in fm["light"]]
    full = SP.compose(base, layers, lights)
    pub = SP.compose(base, layers, lights, skip=("framed-art",))
    full3 = SP.compose(base, layers3, lights)
    for nm, im in (("default-frame-m0med-fix4.png", pub), ("default-frame-m0med-internal-fix4.png", full)):
        p = os.path.join(mdir, nm)
        assert not os.path.exists(p), p
        Image.fromarray(cv2.resize(im, (1920, 1080), interpolation=cv2.INTER_AREA)).save(p, optimize=True)
    Image.fromarray(pub).save(os.path.join(work, "stack-public-fix4.png"))
    ch3 = np.abs(full.astype(int) - full3.astype(int)).max(-1) > 0
    rnd2 = {}
    for k, L, S in layers:
        c2 = SP.compose(base, layers, lights, skip=(k,))
        ch = np.abs(c2.astype(int) - full.astype(int)).max(-1) > 0
        reg = dil((L[..., 3] > 0) | (S < 255).any(-1), 1)
        rnd2[k] = dict(changed_px=int(ch.sum()), changed_outside_its_region_px=int((ch & ~reg).sum()))
    defL, defS = [(L, S) for k, L, S in layers if k == "cushions"][0]
    dreg = dil((defL[..., 3] > 0) | (defS < 255).any(-1), 1)
    opts = {}
    for name_ in ("B", "C"):
        Lx = rgba8(os.path.join(mdir, "layers", "cushions", f"set-{name_}-fix1.png"))
        Sx = rgb8(os.path.join(mdir, "shadows", "cushions", f"set-{name_}-fix1.png"))
        sw = [(k, (Lx if k == "cushions" else L), (Sx if k == "cushions" else S)) for k, L, S in layers]
        comp = SP.compose(base, sw, lights, skip=("framed-art",))
        ch = np.abs(comp.astype(int) - pub.astype(int)).max(-1) > 0
        opts[name_] = dict(changed_px=int(ch.sum()), changed_outside_px=int((ch & ~(dreg | dil((Lx[..., 3] > 0) | (Sx < 255).any(-1), 1))).sum()))
    allreg = np.zeros((h, w), bool)
    for k, L, S in layers:
        allreg |= (L[..., 3] > 0) | (S < 255).any(-1)
    for k, G in lights:
        allreg |= (G > 0).any(-1)
    out = ~dil(allreg, 1)
    dAB = np.abs(pub.astype(int) - base.astype(int)).max(-1)
    Lc = cv2.cvtColor(full.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)[..., 0]
    L3 = cv2.cvtColor(full3.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)[..., 0]
    checks = dict(fix4=rec, vs_fix3=dict(changed_px=int(ch3.sum()), changed_outside_patch_px=int((ch3 & ~dil(patch, 1)).sum()),
                                         patch_L_mean_fix3=round(float(L3[patch].mean()), 1), patch_L_mean_fix4=round(float(Lc[patch].mean()), 1)),
                  rnd2_hide_one=rnd2, options_vs_default=opts,
                  empty_vs_full=dict(unlit_equals_base=bool((unlit == base).all()), outside_px=int(out.sum()), max_diff_outside=int(dAB[out].max())),
                  frames=dict(public="default-frame-m0med-fix4.png", internal="default-frame-m0med-internal-fix4.png"))
    dump(os.path.join(mdir, "checks-compose-fix4.json"), checks)
    np.save(os.path.join(work, "f11-patch.npy"), patch)
    print(json.dumps(dict(rec=rec, vs_fix3=checks["vs_fix3"], rnd2_max=max(v["changed_outside_its_region_px"] for v in rnd2.values()),
                          options=opts, empty=checks["empty_vs_full"])))


if __name__ == "__main__":
    main(*sys.argv[1:3])
