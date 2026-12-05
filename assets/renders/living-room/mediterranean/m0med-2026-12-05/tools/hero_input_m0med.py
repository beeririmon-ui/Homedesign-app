#!/usr/bin/env python3
"""hero_input_m0med.py: the H-MED input = the P-MED photograph with the clay's products pasted at their places (render-agent, 2026-12-05).
The M0-N / M0-J method (japandi/m0j-2026-12-03/tools/hero_input_m0j.py) for the M0-MED clay ids (products 30-44, fillers 50-55):
  1. the plate photo is registered to the clay plate guide (ECC affine on edge maps) and the shift is reported (camera kept?);
  2. the product and filler pixels of the clay hero guide (already lit at 17:00 and in the card colours), warped like the room, are
     tone-matched to the photo by the low-pass luminance ratio photo / clay plate guide (sigma 40 px) and pasted with a soft 0.8 px edge;
     the pendant is pasted as drawn (glowing). Writes <out>.json with the registration and the product boxes (fractions).
  python3.12 -I -B hero_input_m0med.py <guide_dir> <plate_photo.png> <out.png>
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, "/home/user/homedesign-app/assets/renders/living-room/japandi/m0j-2026-12-03/tools")
from hero_input_m0j import register  # noqa: E402

NAMES = {30: "curtains", 31: "framed-art", 32: "accent-sconces", 33: "vase", 34: "rug", 35: "wall-decor", 36: "planter",
         37: "sofa-cover", 38: "cushions", 39: "magazine-holder", 40: "tray", 41: "candle-holders", 42: "bowl", 43: "pendant",
         44: "table-runner", 50: "olive", 51: "branch", 52: "candles", 53: "cord", 54: "magazines", 55: "figs"}
LIT = (43,)


def main(gdir, plate_path, out_path):
    P = np.asarray(Image.open(plate_path).convert("RGB"))
    H, W = P.shape[:2]
    up = lambda a, interp=cv2.INTER_CUBIC: cv2.resize(a, (W, H), interpolation=interp)
    gh = up(np.asarray(Image.open(os.path.join(gdir, "guide-hero.png")).convert("RGB")))
    gp = up(np.asarray(Image.open(os.path.join(gdir, "guide-plate.png")).convert("RGB")))
    ids = up(np.asarray(Image.open(os.path.join(gdir, "ids16-hero.png"))).astype(np.float32), cv2.INTER_NEAREST).astype(np.int32)
    A, cc = register(P, gp)
    shift = dict(ecc=None if cc is None else round(float(cc), 4), matrix=[[round(float(x), 5) for x in r] for r in A],
                 centre_shift_px=[round(float(A[0, 0] * W / 2 + A[0, 1] * H / 2 + A[0, 2] - W / 2), 1),
                                  round(float(A[1, 0] * W / 2 + A[1, 1] * H / 2 + A[1, 2] - H / 2), 1)])
    wp = lambda a, interp=cv2.INTER_LINEAR: cv2.warpAffine(a, A, (W, H), flags=interp, borderMode=cv2.BORDER_REPLICATE)
    gh, gp = wp(gh).astype(np.float32), wp(gp).astype(np.float32)
    ids = wp(ids.astype(np.float32), cv2.INTER_NEAREST).astype(np.int32)
    m = (ids >= 30).astype(np.float32)
    lp = lambda a: cv2.GaussianBlur(a, (0, 0), 40)
    # the ratio is taken where the plate guide shows the room (not under the products), then spread
    room = (ids < 30).astype(np.float32)
    luma = lambda a: a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114
    num = lp(luma(P.astype(np.float32)) * room)
    den = lp(luma(gp) * room)
    ratio = np.clip(num / np.maximum(den, 1.0), 0.6, 1.6)          # luminance only: the products keep their card colours
    prod = np.clip(gh * ratio[..., None], 0, 255)
    for k in LIT:
        mk = ids == k
        prod[mk] = gh[mk]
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
    print(json.dumps(dict(registration=shift, boxes=boxes)), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:4])
