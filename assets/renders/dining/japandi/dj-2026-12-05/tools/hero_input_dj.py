#!/usr/bin/env python3
"""hero_input_dj.py: the hero input = the plate photograph with the clay's products pasted at their places (render-agent, 2026-12-05).
The M0-J method (m0j-2026-12-03/tools/hero_input_m0j.py) for the D1-J / D2-J clay ids (products 40-59, fillers 60-63).
  python3.12 -I -B hero_input_dj.py <clay_dir> <frame tag d1j|d2j> <plate_photo.png> <out.png>
 1. the plate photo is registered to the clay plate guide (ECC affine on edge maps) and the shift is reported (camera kept?);
 2. the product and filler pixels of the clay hero guide (ids >= 40), warped like the room, are drawn at their own colour (clay_dj.COL)
    under a warm lamp exposure, keeping the guide's shading, and pasted with a soft 0.8 px edge; the lanterns as drawn (lit).
    Also writes <out>.json with the registration and the product boxes (fractions), and <out>-ids16.png."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clay_dj as C  # noqa: E402

LIT = (C.SLOTS["dining-pendant"],)
EXPO = 0.42


def edges(g):
    g = cv2.GaussianBlur(g, (0, 0), 1.5)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    e = np.sqrt(gx * gx + gy * gy)
    return e / (np.percentile(e, 99) + 1e-6)


def register(photo, guide, s=0.25):
    a = edges(cv2.resize(cv2.cvtColor(guide, cv2.COLOR_RGB2GRAY), None, fx=s, fy=s, interpolation=cv2.INTER_AREA).astype(np.float32) / 255)
    b = edges(cv2.resize(cv2.cvtColor(photo, cv2.COLOR_RGB2GRAY), None, fx=s, fy=s, interpolation=cv2.INTER_AREA).astype(np.float32) / 255)
    warp = np.eye(2, 3, dtype=np.float32)
    try:
        cc, warp = cv2.findTransformECC(a, b, warp, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 400, 1e-6), None, 5)
    except cv2.error:
        cc = None
    warp[:, 2] /= s
    return warp, cc


def shift_report(A, W, H, cc):
    pts = {"centre": (W / 2, H / 2), "top_left": (0, 0), "top_right": (W, 0), "bottom_left": (0, H), "bottom_right": (W, H)}
    d = {k: [round(float(A[0, 0] * x + A[0, 1] * y + A[0, 2] - x), 1), round(float(A[1, 0] * x + A[1, 1] * y + A[1, 2] - y), 1)]
         for k, (x, y) in pts.items()}
    return dict(ecc=None if cc is None else round(float(cc), 4), matrix=[[round(float(x), 5) for x in r] for r in A], shift_px=d,
                scale=round(float(np.sqrt(abs(np.linalg.det(A[:, :2])))), 4))


def main(clay, tag, plate_path, out_path):
    P = np.asarray(Image.open(plate_path).convert("RGB"))
    H, W = P.shape[:2]
    up = lambda a, interp=cv2.INTER_CUBIC: cv2.resize(a, (W, H), interpolation=interp)
    gh = up(np.asarray(Image.open(os.path.join(clay, f"guide-hero-{tag}.png")).convert("RGB")))
    gp = up(np.asarray(Image.open(os.path.join(clay, f"guide-plate-{tag}.png")).convert("RGB")))
    ids = up(np.asarray(Image.open(os.path.join(clay, f"ids16-hero-{tag}.png"))).astype(np.float32), cv2.INTER_NEAREST).astype(np.int32)
    A, cc = register(P, gp)
    rep = shift_report(A, W, H, cc)
    wp = lambda a, interp=cv2.INTER_LINEAR: cv2.warpAffine(a, A, (W, H), flags=interp, borderMode=cv2.BORDER_REPLICATE)
    gh = wp(gh)
    ids = wp(ids.astype(np.float32), cv2.INTER_NEAREST).astype(np.int32)
    m = (ids >= 40).astype(np.float32)
    lin = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - 0.055)
    ghl = lin(gh.astype(np.float32) / 255)
    prod = P.astype(np.float32).copy()
    for k in np.unique(ids[ids >= 40]):
        mk = ids == k
        if k in LIT:
            prod[mk] = gh[mk]
            continue
        tgt = lin(C.hex_rgb(C.COL.get(int(k), "#808080")) / 255) * EXPO
        cur = np.maximum(ghl[mk].mean(0), 1e-4)
        prod[mk] = np.clip(srgb(ghl[mk] * (tgt / cur)) * 255, 0, 255)
    a = cv2.GaussianBlur(m, (0, 0), 0.8)[..., None]
    out = P.astype(np.float32) * (1 - a) + prod * a
    Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).save(out_path)
    boxes = {}
    for k, name in C.NAMES.items():
        if k < 40:
            continue
        ys, xs = np.nonzero(ids == k)
        if len(xs):
            boxes[name] = [round(xs.min() / W, 3), round((xs.max() + 1) / W, 3), round(ys.min() / H, 3), round((ys.max() + 1) / H, 3)]
    Image.fromarray(ids.astype(np.uint16)).save(out_path[:-4] + "-ids16.png")
    json.dump(dict(registration=rep, boxes_u0_u1_v0_v1=boxes, size=[W, H]), open(out_path[:-4] + ".json", "w"), indent=1)
    print(json.dumps(rep), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:5])
