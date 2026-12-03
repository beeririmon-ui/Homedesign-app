#!/usr/bin/env python3
"""
fix_lumbar.py: the correction of the gate (render-agent, 2026-12-03): the moss lumbar back to the card's 30 x 50. The first edit drew it
~64 x 34 cm; one nano-banana-2 2K edit of the cushions crop (x 860-1940, y 720-1328 of gate_ed6.py's output, upscaled to 2560) asked
for it at the squares' width. Here the return is registered onto the crop (SIFT + RANSAC affine, from 2752 down to 1080), tone-fitted on
the unchanged pixels, and only the lumbar zone is put back: the old lumbar and the new one (green by a*) grown 12 px, feathered 4 px,
inside the cushions band, plus the dark crevice the long one left against the charcoal square (x 1500-1542); everything else stays the
composite's own pixels.
  python3.12 -I -B fix_lumbar.py <composite.png> <return.jpg> <out.png> <record.json>
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gate_ed6 import lab, register, biggest, fill_holes, feather  # noqa: E402

CROP = (860, 720, 1940, 1328)
BAND = (1150, 940, 1560, 1175)        # where the lumbar may be (full-frame coordinates)


def green(img_lab, box):
    x0, y0, x1, y1 = box
    m = np.zeros(img_lab.shape[:2], bool)
    sub = img_lab[y0:y1, x0:x1]
    m[y0:y1, x0:x1] = (sub[..., 1] < -0.5) & (sub[..., 2] > 2) & (sub[..., 0] > 12) & (sub[..., 0] < 60)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8))
    return fill_holes(biggest(m))


def main():
    comp_p, ret_p, out_p, rec_p = sys.argv[1:5]
    comp = np.array(Image.open(comp_p).convert("RGB"))
    x0, y0, x1, y1 = CROP
    crop = comp[y0:y1, x0:x1]
    ret = np.array(Image.open(ret_p).convert("RGB"))
    reg, rr = register(crop, ret)
    full = comp.astype(np.float32).copy()
    newfull = full.copy()
    newfull[y0:y1, x0:x1] = reg
    old = green(lab(full), BAND)
    new = green(lab(newfull), BAND)
    z = cv2.dilate((old | new).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))) > 0
    bx0, by0, bx1, by1 = BAND
    keep = np.zeros(z.shape, bool)
    keep[by0 - 20:by1 + 10, bx0 - 20:bx1 + 20] = True
    z &= keep
    # the dark crevice the long lumbar left against the charcoal square (x 1509-1542): the return's sofa back there
    z[985:1162, 1500:1542] = True
    a = feather(z, 4)
    out = full * (1 - a[..., None]) + newfull * a[..., None]
    res = np.clip(out + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(res).save(out_p, optimize=True)

    def box_of(m):
        ys, xs = np.nonzero(m)
        return [int(xs.min()), int(ys.min()), int(xs.max() + 1), int(ys.max() + 1)]

    ob, nb = box_of(old), box_of(new)
    ch = np.abs(res.astype(int) - comp.astype(int)).sum(2) > 0
    rec = dict(crop=list(CROP), registration=rr, lumbar_before_box=ob, lumbar_after_box=nb,
               lumbar_before_wh_px=[ob[2] - ob[0], ob[3] - ob[1]], lumbar_after_wh_px=[nb[2] - nb[0], nb[3] - nb[1]],
               zone_px=int((a > 0.5).sum()), px_changed=int(ch.sum()), px_changed_outside_zone=int((ch & ~(a > 0)).sum()))
    json.dump(rec, open(rec_p, "w"), indent=1)
    print(json.dumps(rec))


if __name__ == "__main__":
    main()
