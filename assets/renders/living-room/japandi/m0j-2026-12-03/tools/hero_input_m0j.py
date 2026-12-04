#!/usr/bin/env python3
"""hero_input_m0j.py: the H-J input = the P-J photograph with the clay's products pasted at their places (render-agent, 2026-12-04).
The M0-N method (nordic m0n-hero-2026-11-27/tools/hero_input.py), for the M0-J clay ids (products 30-43, fillers 50-54).
  python3.12 -I -B hero_input_m0j.py <clay_dir> <plate_photo.png> <out.png>
 1. the plate photo is registered to the clay plate guide (ECC affine on edge maps) and the shift is reported (camera kept?);
 2. the product and filler pixels of the clay hero guide (ids >= 30, the pendant cord included), warped like the room, are tone-matched
    to the photo by the low-pass ratio photo / clay-plate-guide (sigma 40 px) and pasted with a soft 0.8 px edge. The lamps' shades and
    the candles are pasted as drawn (lit). Also writes <out>.json with the registration and the product boxes (fractions)."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

NAMES = {30: "curtains", 31: "framed-art", 32: "accent-sconces", 33: "vase", 34: "rug", 35: "floor-lamp", 36: "planter", 37: "sofa-cover",
         38: "cushions", 39: "basket", 40: "tray", 41: "candle-holders", 42: "bowl", 43: "pendant", 50: "olive", 51: "branch", 52: "candles",
         53: "cord", 54: "throw"}
LIT = (35, 43, 52)
EXPO = 0.42   # the products at about 0.42 of their albedo in linear light: a lamp-lit room, darker than daylight


def edges(g):
    g = cv2.GaussianBlur(g, (0, 0), 1.5)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    e = np.sqrt(gx * gx + gy * gy)
    return e / (np.percentile(e, 99) + 1e-6)


def register(photo, guide):
    """affine mapping guide coords -> photo coords, on downscaled edge maps"""
    s = 0.25
    a = edges(cv2.resize(cv2.cvtColor(guide, cv2.COLOR_RGB2GRAY), None, fx=s, fy=s, interpolation=cv2.INTER_AREA).astype(np.float32) / 255)
    b = edges(cv2.resize(cv2.cvtColor(photo, cv2.COLOR_RGB2GRAY), None, fx=s, fy=s, interpolation=cv2.INTER_AREA).astype(np.float32) / 255)
    warp = np.eye(2, 3, dtype=np.float32)
    try:
        cc, warp = cv2.findTransformECC(a, b, warp, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-6), None, 5)
    except cv2.error:
        cc = None
    warp[:, 2] /= s
    return warp, cc


def main(clay, plate_path, out_path):
    P = np.asarray(Image.open(plate_path).convert("RGB"))
    H, W = P.shape[:2]
    up = lambda a, interp=cv2.INTER_CUBIC: cv2.resize(a, (W, H), interpolation=interp)
    gh = up(np.asarray(Image.open(os.path.join(clay, "guide-hero.png")).convert("RGB")))
    gp = up(np.asarray(Image.open(os.path.join(clay, "guide-plate.png")).convert("RGB")))
    ids = up(np.asarray(Image.open(os.path.join(clay, "ids16-hero.png"))).astype(np.float32), cv2.INTER_NEAREST).astype(np.int32)
    A, cc = register(P, gp)
    shift = dict(ecc=None if cc is None else round(float(cc), 4), matrix=[[round(float(x), 5) for x in r] for r in A],
                 centre_shift_px=[round(float(A[0, 0] * W / 2 + A[0, 1] * H / 2 + A[0, 2] - W / 2), 1),
                                  round(float(A[1, 0] * W / 2 + A[1, 1] * H / 2 + A[1, 2] - H / 2), 1)])
    wp = lambda a, interp=cv2.INTER_LINEAR: cv2.warpAffine(a, A, (W, H), flags=interp, borderMode=cv2.BORDER_REPLICATE)
    gh, gp = wp(gh), wp(gp)
    ids = wp(ids.astype(np.float32), cv2.INTER_NEAREST).astype(np.int32)
    m = (ids >= 30).astype(np.float32)
    # each product at its own colour (the clay's hex, from clay_m0j.COL) under a warm neutral lamp exposure, keeping the guide's shading
    # inside it (the low-pass ratio of the M0-N tool lit them blue and glowing against this dusky plate); the lamps and candles as drawn
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import clay_m0j as Cm
    lin = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - 0.055)
    ghl = lin(gh.astype(np.float32) / 255)
    prod = P.astype(np.float32).copy()
    for k in np.unique(ids[ids >= 30]):
        mk = ids == k
        if k in LIT:
            prod[mk] = gh[mk]
            continue
        tgt = lin(Cm.hex_rgb(Cm.COL.get(int(k), "#808080")) / 255) * EXPO
        cur = np.maximum(ghl[mk].mean(0), 1e-4)
        prod[mk] = np.clip(srgb(ghl[mk] * (tgt / cur)) * 255, 0, 255)
    a = cv2.GaussianBlur(m, (0, 0), 0.8)[..., None]
    out = P.astype(np.float32) * (1 - a) + prod * a
    Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).save(out_path)
    boxes = {}
    for k, name in NAMES.items():
        ys, xs = np.nonzero(ids == k)
        if len(xs):
            boxes[name] = [round(xs.min() / W, 3), round((xs.max() + 1) / W, 3), round(ys.min() / H, 3), round((ys.max() + 1) / H, 3)]
    Image.fromarray(ids.astype(np.uint16)).save(out_path[:-4] + "-ids16.png")
    json.dump(dict(registration=shift, boxes_u0_u1_v0_v1=boxes, size=[W, H]), open(out_path[:-4] + ".json", "w"), indent=1)
    print(json.dumps(shift), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
