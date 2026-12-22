"""band_ab_fb124.py: 0 calls. The a*/b* step of compose_plate_fb119 (AB_MIX of the way to the spec hex, capped, a smooth
weight, faded in the dark) applied to ONE clay label of a finished plate, for a surface an edit has just repainted
(FB124: the nordic girl's flat #E8D5CC band). L* is not touched (light and sun patches stay).

usage: python3 scripts/render/band_ab_fb124.py <in png> <out png> <ids png> <ids json> <label> <hex> [--exclude a,b]
"""
import argparse
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import compose_plate_fb119 as CP  # noqa: E402

P = CP.P
ap = argparse.ArgumentParser()
for k in ('src', 'dst', 'ids', 'names', 'label', 'hex'):
    ap.add_argument(k)
ap.add_argument('--exclude', default='')
a = ap.parse_args()
r = CP.rd(a.src)
ids = cv2.imread(a.ids, cv2.IMREAD_UNCHANGED)
ids = ids[..., 0] if ids.ndim == 3 else ids
names = json.load(open(a.names))
pm = cv2.erode((ids == names[a.label]).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
for e in filter(None, a.exclude.split(',')):
    pm &= ~(cv2.dilate((ids == names[e]).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0)
L = P.to_lab(r)
t = P.hex_lab(a.hex)
before = [round(float(np.median(L[pm][:, k])), 2) for k in (1, 2)]
med = np.array(before)
pm2 = pm & (L[..., 0] > 35) & (np.hypot(L[..., 1] - med[0], L[..., 2] - med[1]) < 7)
wgt = np.clip(P.gblur(pm2.astype(np.float32), 12) * 1.5, 0, 1) * pm * np.clip((L[..., 0] - 35) / 15, 0, 1)
for k in (1, 2):
    f = CP.nblur(L[..., k], pm2, CP.SIG_AB)
    L[..., k] = L[..., k] + wgt * np.clip(CP.AB_MIX * (t[k] - f), -CP.AB_CAP, CP.AB_CAP)
after = [round(float(np.median(L[pm2][:, k])), 2) for k in (1, 2)]
cv2.imwrite(a.dst, cv2.cvtColor(np.clip(np.rint(P.from_lab(L) * 255), 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR))
rec = dict(tool='scripts/render/band_ab_fb124.py', src=a.src, label=a.label, hex=a.hex, target_ab=[round(float(t[1]), 2), round(float(t[2]), 2)],
           before_median_ab=before, after_median_ab=after, mix=CP.AB_MIX, cap=CP.AB_CAP, px=int(pm2.sum()))
json.dump(rec, open(a.dst[:-4] + '.json', 'w'), indent=1)
print(rec)
