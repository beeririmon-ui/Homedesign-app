#!/usr/bin/env python3
"""edit_dj.py: crop edits (group edits) for D1-J / D2-J, the kd_crop.py method of the warm-modern dining (render-agent, 2026-12-05).
A crop round the products, upscaled so each product is several times larger in the model's input (it holds place and size better);
the return is locked back onto the crop (ECC affine on the gradient, on the stable pixels outside the allowed boxes), tone-calibrated
per channel on those stable pixels, and pasted into the full canvas ONLY inside the allowed boxes (feathered 4 px): RND2 by build.
  prep <name> <src.png> x0 y0 x1 y1 <W_out>          -> <work>/<name>-crop.jpg (+ .json): the crop upscaled to W_out wide
  paste <name> <ret.png> <src.png> <out.png> '<boxes json [[x0,y0,x1,y1],...]>' ['<polys json>']
                                                     -> <out.png> and <work>/<name>-paste.json (registration, calibration, changed px)
<work> = $HD_SCRATCH/dj/edits. HD_KEEP_MASK=<mask.npy> keeps those canvas pixels out of the paste; HD_ALLOW_RET=<mask.npy> (the return's size) adds allowed
pixels given in the return's own coordinates (segment masks), dilated HD_ALLOW_RET_DILATE px (4). 0 tokens."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

WORK = os.path.join(os.environ.get("HD_SCRATCH", "/tmp/hd-scratch"), "dj", "edits")


def grad(g):
    g = cv2.GaussianBlur(g, (0, 0), 1.2)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    e = np.sqrt(gx * gx + gy * gy)
    return e / (np.percentile(e, 99) + 1e-6)


def prep(name, src, x0, y0, x1, y1, wout):
    os.makedirs(WORK, exist_ok=True)
    im = Image.open(src).convert("RGB")
    c = im.crop((x0, y0, x1, y1))
    s = wout / (x1 - x0)
    c2 = c.resize((int(round((x1 - x0) * s)), int(round((y1 - y0) * s))), Image.LANCZOS)
    p = os.path.join(WORK, f"{name}-crop.jpg")
    c2.save(p, quality=94)
    rec = dict(name=name, src=src, box=[x0, y0, x1, y1], aspect=round((x1 - x0) / (y1 - y0), 4), upscale=round(s, 4), size=list(c2.size))
    json.dump(rec, open(os.path.join(WORK, f"{name}-crop.json"), "w"), indent=1)
    print(json.dumps(rec))


def paste(name, ret, src, out, boxes, polys=None):
    rec = json.load(open(os.path.join(WORK, f"{name}-crop.json")))
    x0, y0, x1, y1 = rec["box"]
    S = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)
    crop = S[y0:y1, x0:x1]
    h, w = crop.shape[:2]
    R = np.asarray(Image.open(ret).convert("RGB").resize((w, h), Image.LANCZOS)).astype(np.float32)
    allow = np.zeros(S.shape[:2], np.uint8)
    for b in boxes:
        allow[b[1]:b[3], b[0]:b[2]] = 1
    for pg in (polys or []):
        cv2.fillPoly(allow, [np.int32(pg)], 1)
    allow_ret = os.environ.get("HD_ALLOW_RET")                 # an extra allowed mask in the RETURN's own pixels (e.g. segment masks)
    keep = os.environ.get("HD_KEEP_MASK")                      # pixels that must stay (e.g. a lamp the crop passes behind)
    if keep:
        allow[np.load(keep)] = 0
    allow_c = allow[y0:y1, x0:x1]
    stable = cv2.dilate(allow_c, np.ones((41, 41), np.uint8)) == 0
    ga = grad(cv2.cvtColor(crop.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32) / 255)
    gb = grad(cv2.cvtColor(R.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32) / 255)
    warp = np.eye(2, 3, dtype=np.float32)
    try:
        cc, warp = cv2.findTransformECC(ga, gb, warp, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-6),
                                        stable.astype(np.uint8), 5)
    except cv2.error:
        cc = None
    Rw = cv2.warpAffine(R, warp, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    if allow_ret:
        ar = np.load(allow_ret).astype(np.float32)
        ar = cv2.resize(ar, (w, h), interpolation=cv2.INTER_LINEAR)
        ar = cv2.warpAffine(ar, warp, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP) > 0.5
        dpx = int(os.environ.get("HD_ALLOW_RET_DILATE", "4"))
        ar = cv2.dilate(ar.astype(np.uint8), np.ones((2 * dpx + 1, 2 * dpx + 1), np.uint8)) > 0
        allow_c = np.maximum(allow_c, ar.astype(np.uint8))
        allow[y0:y1, x0:x1] = allow_c
    # tone calibration per channel on the stable pixels (a linear fit, robust: the middle 90 %)
    cal = []
    Rc = Rw.copy()
    for k in range(3):
        a, b = Rw[..., k][stable], crop[..., k][stable]
        lo, hi = np.percentile(a, 5), np.percentile(a, 95)
        sel = (a > lo) & (a < hi)
        A = np.vstack([a[sel], np.ones(sel.sum())]).T
        g, o = np.linalg.lstsq(A, b[sel], rcond=None)[0]
        Rc[..., k] = Rw[..., k] * g + o
        cal.append([round(float(g), 4), round(float(o), 2)])
    resid = np.abs(Rc[stable] - crop[stable]).mean()
    f = cv2.GaussianBlur(allow_c.astype(np.float32), (0, 0), 2.0)
    f = np.where(cv2.erode(allow_c, np.ones((5, 5), np.uint8)) > 0, 1.0, f) * (allow_c > 0)
    O = S.copy()
    O[y0:y1, x0:x1] = crop * (1 - f[..., None]) + Rc * f[..., None]
    O8 = np.clip(np.rint(O), 0, 255).astype(np.uint8)
    Image.fromarray(O8).save(out)
    ch = np.abs(O8.astype(int) - S.astype(np.uint8).astype(int)).max(-1) > 0
    outside = int((ch & (allow == 0)).sum())
    res = dict(name=name, ret=ret, src=src, out=out, ecc=None if cc is None else round(float(cc), 4),
               warp=[[round(float(v), 5) for v in r] for r in warp], calibration_gain_offset=cal,
               stable_residual_levels=round(float(resid), 2), changed_px=int(ch.sum()), changed_outside_allowed_px=outside,
               boxes=boxes, polys=polys or [])
    json.dump(res, open(os.path.join(WORK, f"{name}-paste.json"), "w"), indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "prep":
        prep(sys.argv[2], sys.argv[3], *[int(v) for v in sys.argv[4:9]])
    elif cmd == "paste":
        paste(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], json.loads(sys.argv[6]), json.loads(sys.argv[7]) if len(sys.argv) > 7 else None)
