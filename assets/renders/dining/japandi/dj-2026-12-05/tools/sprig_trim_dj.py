#!/usr/bin/env python3
"""sprig_trim_dj.py: the olive sprig (a filler in the centerpiece vase) ends at Z 1.20 (brief ch. 3 c: at least 0.15 under the lanterns'
bottom at 1.38). E1 and E1b (the method's two tries) drew it to Z ~1.27 (top y 532; Z 1.20 is y 590.6 at the vase). 0 tokens: the
sprig's pixels above y 590 (the main stem above its fork: what departs from a 25 px median of the wall by more than 7 levels,
dilated 3 px) are inpainted from the plaster round them (the wall's texture is +-3 L, so a thin inpainted line does not read).
The fork, its leaves and the side shoots stay.   python3.12 -I -B sprig_trim_dj.py <in.png> <out.png>"""
import json
import sys

import cv2
import numpy as np
from PIL import Image

S = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float32)
H, W = S.shape[:2]
X0, X1, Y0, YC = 836, 990, 505, 590
box = np.zeros((H, W), bool)
box[Y0:YC, X0:X1] = True
wall = np.zeros((H, W), np.float32)
wall[Y0 - 60:YC + 10, X0 - 80:X1 + 80] = 1
wall[Y0 - 10:YC + 90, X0 - 6:X1 + 6] = 0          # the sprig's whole box (and below it) out of the reference


def nblur(img, w, sigma):
    num = cv2.GaussianBlur(img * w[..., None], (0, 0), sigma)
    den = cv2.GaussianBlur(w, (0, 0), sigma)
    return num / np.maximum(den[..., None], 1e-6), den


s8 = np.clip(np.rint(S), 0, 255).astype(np.uint8)
med = cv2.medianBlur(s8, 25).astype(np.float32)            # the wall without the thin branch and leaves
dev = np.abs(S - med).max(-1)
spr = box & (dev > 7)
spr = cv2.morphologyEx(spr.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
spr = (cv2.dilate(spr, np.ones((7, 7), np.uint8)) > 0) & box
fill = cv2.inpaint(s8, spr.astype(np.uint8), 6, cv2.INPAINT_TELEA).astype(np.float32)
a = cv2.GaussianBlur(spr.astype(np.float32), (0, 0), 0.8)
a = np.where(spr, 1.0, a) * box
for k2 in range(3):
    a[YC - 3 + k2] *= 1 - (k2 + 1) / 4
out = S * (1 - a[..., None]) + fill * a[..., None]
Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).save(sys.argv[2])
print(json.dumps(dict(removed_px=int(spr.sum()), box=[X0, Y0, X1, YC], new_top_row=YC)))
