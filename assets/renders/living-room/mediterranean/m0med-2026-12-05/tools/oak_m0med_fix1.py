#!/usr/bin/env python3
"""oak_m0med_fix1.py: the oak table top in the sun to the brief's 'up to 82, with veins' (ch. 6; design review b1), after the table
step. One monotone shoulder on L* (identity to 68, then 68 + (L - 68) x 0.5, so 96 -> 82; chroma scaled the same way), applied to the
clay table's pixels in the base (= the empty room) and in the fixed-furniture layer alike, so exposure A and B stay one table.
  HD_M0MED_SCRATCH=<scratch m0-med> python3.12 -I -B oak_m0med_fix1.py <stage> <work>"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image


def shoulder(rgb8, m):
    a = rgb8.astype(np.float32) / 255
    Lab = cv2.cvtColor(a, cv2.COLOR_RGB2Lab)
    L = Lab[..., 0]
    L2 = np.where(L > 68, 68 + (L - 68) * 0.5, L)
    s = np.clip(L2 / np.maximum(L, 1e-3), 0.5, 1.0)
    out = np.dstack([L2, Lab[..., 1] * s, Lab[..., 2] * s])
    o = np.clip(cv2.cvtColor(out.astype(np.float32), cv2.COLOR_Lab2RGB), 0, 1)
    w = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.0)[..., None]
    return np.clip(np.rint((a * (1 - w) + o * w) * 255), 0, 255).astype(np.uint8)


def main(stage, work):
    scr = os.environ.get("HD_M0MED_SCRATCH", "")
    t = np.load(os.path.join(scr, "split", "masks.npz"))["clay_table"]
    man = json.load(open(os.path.join(work, "split-manifest-part-fix1.json")))
    ffp = os.path.join(stage, [e for e in man["layers"] if e["slot"] == "fixed-furniture"][0]["layer"])
    base = np.asarray(Image.open(os.path.join(stage, "plate-PMED-fix1.png")).convert("RGB"))
    nb = shoulder(base, t)
    Image.fromarray(nb).save(os.path.join(stage, "plate-PMED-fix1.png"), optimize=True)
    Image.fromarray(nb).save(os.path.join(stage, "plate-PMED-unlit-fix1.png"), optimize=True)
    FF = np.asarray(Image.open(ffp).convert("RGBA")).copy()
    FF[..., :3] = shoulder(FF[..., :3], t & (FF[..., 3] > 0))
    FF[FF[..., 3] == 0] = 0
    Image.fromarray(FF).save(ffp, optimize=True)
    L = cv2.cvtColor(nb.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)[..., 0]
    top = t.copy()
    top[1300:] = False
    r = dict(table_top_L=[round(float(np.percentile(L[top], q)), 1) for q in (50, 95, 99.9)])
    json.dump(r, open(os.path.join(work, "oak-fix1.json"), "w"))
    print(r)


if __name__ == "__main__":
    main(*sys.argv[1:3])
