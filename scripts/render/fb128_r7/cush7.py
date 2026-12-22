"""cush7.py: FB128 round 7, MB0 d-cushions margin trim ($0). The cushion was cut over the old d-pillowcases; its 0-6 px edge band
still carries old-pillow and d-bedding pixels (cream, a* > -1 against the sage core a* -4), which show as light bits beside
the new d-pillowcases-r and as light ticks over v-bedding-3/4. Those band pixels go transparent; the kept mask is opened 3 px
and re-feathered (sigma 0.8); RGB and the core are untouched; the shadow fades out by 10 px. Before: <step>/qa6/.

usage: python3 cush7.py <step dir>
"""
import json
import os
import sys

import cv2
import numpy as np

d = sys.argv[1]
P = dict(band_px=6, a_max=-1.0, open=3, feather=0.8, fade_in=3, fade_out=10)
L = cv2.imread(os.path.join(d, 'qa6', 'layer.png'), cv2.IMREAD_UNCHANGED)
a = L[..., 3].astype(np.float32) / 255
lab = cv2.cvtColor(L[..., :3], cv2.COLOR_BGR2LAB).astype(np.float32)
A = lab[..., 1] - 128
dist = cv2.distanceTransform((a > 0).astype(np.uint8), cv2.DIST_L2, 5)
bad = (a > 0) & (dist <= P['band_px']) & (A > P['a_max'])
keep = ((a > 0.5) & ~bad).astype(np.uint8)
keep = cv2.morphologyEx(keep, cv2.MORPH_OPEN, np.ones((P['open'],) * 2, np.uint8))
n, lbl, st, _ = cv2.connectedComponentsWithStats(keep)
keep = (lbl == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
soft = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), P['feather'])
soft = np.where(keep > 0, np.maximum(soft, 0.5), soft)
a2 = np.minimum(a, soft)
L[..., 3] = np.clip(a2 * 255 + 0.5, 0, 255).astype(np.uint8)
cv2.imwrite(os.path.join(d, 'layer.png'), L)
# shadow: the old stack's shade left a hard-edged blob 3-10 px beside the cushion (on the new right pillow); the shade now
# fades from 1 within fade_in px of the cushion to 0 at fade_out px, then a sigma 1.2 blur inside the old support
S0 = cv2.imread(os.path.join(d, 'qa6', 'shadow.png'), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
dk = 1 - S0
do = cv2.distanceTransform((a2 < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
w = np.clip((P['fade_out'] - do) / (P['fade_out'] - P['fade_in']), 0, 1)
dk2 = cv2.GaussianBlur(dk * w, (0, 0), 1.2)
dk2[S0 >= 1.0] = 0
S2 = np.clip((1 - dk2) * 255 + 0.5, 0, 255).astype(np.uint8)
S2[S2 > 251] = 255
cv2.imwrite(os.path.join(d, 'shadow.png'), S2)
rec = dict(tool='scripts/render/fb128_r7/cush7.py', params=P, bad_px=int(bad.sum()), alpha_px_before=int((a > 0).sum()),
           alpha_px_after=int((a2 > 0).sum()), from_='qa6/layer.png', shadow_px_before=int((S0 < 1).sum()), shadow_px_after=int((S2 < 255).sum()))
json.dump(rec, open(os.path.join(d, 'postfix7.json'), 'w'), indent=1)
print(json.dumps(rec))
