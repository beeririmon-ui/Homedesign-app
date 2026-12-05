#!/usr/bin/env python3
"""project_dj.py: the D1-J <-> D2-J projection (render-agent, 2026-12-05). Both frames share the centre PD (2.80, 3.80, 1.10) and the
intrinsics (24 mm, u0 0.52, v0 0.43, tilt 0); only the yaw differs (-56 / -86). So a pixel maps between them by the rotation
homography, exact at every depth (brief ch. 3; the warm-modern compose_edits.py `project`). 0 tokens.
  map_coords(src_frame, dst_frame, W, H)  -> (map_x, map_y) float32 for cv2.remap: the source pixel of every destination pixel
  python3.12 -I -B project_dj.py fill <d1_image.png> <d2_image.png> <d2_valid_mask.npy|-> <out.png>
        fills the D2 pixels outside the valid mask from the D1 image (projected), tone-matched on their overlap; writes <out>.json
  python3.12 -I -B project_dj.py layer <d1_layer.png> <out_d2_layer.png>   an RGBA (or L) layer of D1 projected to D2
  python3.12 -I -B project_dj.py compare <d1_image.png> <d2_image.png>     dE00 on the shared surfaces (the overlap), per region"""
import json
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clay_dj as C  # noqa: E402


def dirs(cam, W, H):
    """world directions of every pixel centre (H, W, 3)"""
    return C.rays(cam, W, H)


def map_coords(src, dst, W=2720, H=1530):
    cs, cd = C.CAMS[src], C.CAMS[dst]
    D = dirs(cd, W, H)
    f, r, ku, kv = C.basis(cs)
    d = D @ f
    x = D @ r
    z = D[..., 2]
    with np.errstate(divide="ignore", invalid="ignore"):
        u = cs["u0"] + ku * x / d
        v = cs["v0"] - kv * z / d
    mx = (u * W - 0.5).astype(np.float32)
    my = (v * H - 0.5).astype(np.float32)
    bad = d <= 0
    mx[bad] = -1e4
    my[bad] = -1e4
    return mx, my


def lab(a8):
    l = cv2.cvtColor(a8, cv2.COLOR_RGB2Lab).astype(np.float32)
    l[..., 0] *= 100 / 255
    l[..., 1:] -= 128
    return l


def fill(d1p, d2p, validp, outp):
    A = np.asarray(Image.open(d1p).convert("RGB"))
    B = np.asarray(Image.open(d2p).convert("RGB"))
    H, W = B.shape[:2]
    mx, my = map_coords("D1-J", "D2-J", W, H)
    P = cv2.remap(A, mx, my, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
    inside = (mx >= 0) & (mx <= W - 1) & (my >= 0) & (my <= H - 1)
    valid = np.load(validp) if validp != "-" else np.ones((H, W), bool)
    over = inside & valid
    # tone match: a per-channel linear fit on the overlap's middle 90 % (low-passed, so a few px of misregistration do not matter)
    Pb, Bb = cv2.GaussianBlur(P.astype(np.float32), (0, 0), 6), cv2.GaussianBlur(B.astype(np.float32), (0, 0), 6)
    near = over & (cv2.distanceTransform(valid.astype(np.uint8), cv2.DIST_L2, 5) < 220)
    cal = []
    Pc = P.astype(np.float32).copy()
    for k in range(3):
        a, b = Pb[..., k][near], Bb[..., k][near]
        lo, hi = np.percentile(a, 5), np.percentile(a, 95)
        s = (a > lo) & (a < hi)
        g, o = np.linalg.lstsq(np.vstack([a[s], np.ones(s.sum())]).T, b[s], rcond=None)[0]
        Pc[..., k] = P[..., k] * g + o
        cal.append([round(float(g), 4), round(float(o), 2)])
    need = ~valid & inside
    f = cv2.GaussianBlur((~valid).astype(np.float32), (0, 0), 4) * inside
    f = np.where(need, 1.0, f)
    O = B.astype(np.float32) * (1 - f[..., None]) + Pc * f[..., None]
    O8 = np.clip(np.rint(O), 0, 255).astype(np.uint8)
    Image.fromarray(O8).save(outp)
    rec = dict(filled_px=int(need.sum()), still_empty_px=int((~valid & ~inside).sum()), calibration=cal, overlap_px=int(near.sum()))
    json.dump(rec, open(outp[:-4] + ".json", "w"), indent=1)
    print(json.dumps(rec))


def layer(inp, outp):
    im = Image.open(inp)
    A = np.asarray(im)
    H, W = A.shape[:2]
    mx, my = map_coords("D1-J", "D2-J", W, H)
    P = cv2.remap(A, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    Image.fromarray(P, mode=im.mode).save(outp)


def compare(d1p, d2p):
    A = np.asarray(Image.open(d1p).convert("RGB"))
    B = np.asarray(Image.open(d2p).convert("RGB"))
    H, W = B.shape[:2]
    mx, my = map_coords("D1-J", "D2-J", W, H)
    P = cv2.remap(A, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    inside = (mx >= 0) & (mx <= W - 1) & (my >= 0) & (my <= H - 1)
    LP, LB = lab(cv2.GaussianBlur(P, (0, 0), 3)), lab(cv2.GaussianBlur(B, (0, 0), 3))
    regions = {"backsplash (limestone)": (420, 520, 760, 690), "lower fronts (smoked oak)": (500, 800, 900, 1000),
               "hood plaster": (820, 150, 1150, 420), "wall left of the shelf": (120, 120, 260, 420), "floor": (900, 1250, 1400, 1450)}
    out = {}
    for k, (x0, y0, x1, y1) in regions.items():
        m = np.zeros((H, W), bool)
        m[y0:y1, x0:x1] = True
        m &= inside
        if m.sum() < 200:
            out[k] = "outside the overlap"
            continue
        a, b = np.median(LP[m], 0), np.median(LB[m], 0)
        out[k] = dict(d1=[round(float(v), 1) for v in a], d2=[round(float(v), 1) for v in b], dE76=round(float(np.linalg.norm(a - b)), 2))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "fill":
        fill(*sys.argv[2:6])
    elif c == "layer":
        layer(*sys.argv[2:4])
    elif c == "compare":
        compare(*sys.argv[2:4])


def tonematch(d1p, d2p, validp, outp):
    """P-D2J's tone to P-D1J's (brief ch. 11: a deviation over dE00 2.5 on the shared surfaces is fixed in code first, as KD-L4):
    a per-channel curve (a monotone piecewise-linear fit of quantiles) from the D2 pixels to the projected D1 pixels on the overlap,
    low-passed (sigma 6) and without the LED lines and the niche glow (L* > 85), applied to the whole D2 plate"""
    A = np.asarray(Image.open(d1p).convert("RGB"))
    B = np.asarray(Image.open(d2p).convert("RGB"))
    H, W = B.shape[:2]
    mx, my = map_coords("D1-J", "D2-J", W, H)
    P = cv2.remap(A, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    inside = (mx >= 8) & (mx <= W - 9) & (my >= 8) & (my <= H - 9)
    valid = np.load(validp) if validp != "-" else np.ones((H, W), bool)
    Pb, Bb = cv2.GaussianBlur(P, (0, 0), 6).astype(np.float32), cv2.GaussianBlur(B, (0, 0), 6).astype(np.float32)
    Lb = lab(Bb.astype(np.uint8))[..., 0]
    m = inside & valid & (Lb < 85)
    m &= cv2.erode(m.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    O = B.astype(np.float32).copy()
    curves = []
    qs = np.linspace(1, 99, 25)
    for k in range(3):
        xb, yb = np.percentile(Bb[..., k][m], qs), np.percentile(Pb[..., k][m], qs)
        xb = np.maximum.accumulate(xb + np.arange(25) * 1e-3)
        yb = np.maximum.accumulate(yb)
        xs = np.concatenate([[0], xb, [255]])
        ys = np.concatenate([[max(0.0, yb[0] - xb[0])], yb, [255]])
        O[..., k] = np.interp(B[..., k].astype(np.float32), xs, ys)
        curves.append([[round(float(a), 1), round(float(b), 1)] for a, b in zip(xs, ys)])
    O8 = np.clip(np.rint(O), 0, 255).astype(np.uint8)
    Image.fromarray(O8).save(outp)
    json.dump(dict(curves_rgb=curves, overlap_px=int(m.sum())), open(outp[:-4] + ".json", "w"), indent=1)
    print(json.dumps(dict(overlap_px=int(m.sum()))))


if __name__ == "__main__" and sys.argv[1] == "tonematch":
    tonematch(*sys.argv[2:6])
