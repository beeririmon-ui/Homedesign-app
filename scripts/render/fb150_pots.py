"""fb150_pots.py ($0): modern-country bath B1, the four rim pots of the ledge (sold as a 4-pack; the model drew three, twice, and too large).
The three pots of our own edit, cut by their clay colour, brought to the card size; the first stands again as the fourth. Contact shadow in code."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_cut as FC  # noqa: E402
import fb148_edge as ED  # noqa: E402
import wheel_fb128 as W  # noqa: E402

N, SID, K = 'modern-country-bath-B1', 'd-ledge-planter', 0.83
c = FC.load(N, SID)
d = W.sdir(c, SID)
E = FC.edit_full(c, SID)[0]
lab = cv2.cvtColor(cv2.GaussianBlur(E, (0, 0), .8).astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
m = ((lab[..., 1] > 16) & (lab[..., 2] > 12)).astype(np.uint8)
box = np.zeros_like(m)
box[735:840, 735:1050] = 1
m = cv2.morphologyEx(m & box, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
n, lb, st, _ = cv2.connectedComponentsWithStats(m)
P = sorted((st[i, 0], i) for i in range(1, n) if st[i, 4] > 2500)
print([st[i].tolist() for _, i in P])
assert len(P) == 3
H, Wd = E.shape[:2]
L = np.zeros((H, Wd, 4), np.float32)
for q, k in enumerate((0, 1, 2, 0)):
    i = P[k][1]
    x, y, w, hh, _ = st[i]
    fm = FC.fill_holes((lb == i).astype(np.uint8)).astype(np.uint8)
    for u in range(x + 2, x + w - 2):          # the dark inside behind the front rim: up to the level of the back rim
        v = np.nonzero(fm[:, u])[0]
        if len(v):
            fm[y - 1:v[0], u] = 1
    fm = (cv2.GaussianBlur(cv2.morphologyEx(fm, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)).astype(np.float32), (0, 0), 1.5) > .55).astype(np.float32)
    cx = 773 + q * 82.5
    by = 830 - (cx - 795) * .028
    A = np.float32([[K, 0, cx - K * (x + w / 2)], [0, K, by - K * (y + hh)]])
    a = cv2.warpAffine(cv2.GaussianBlur(fm, (0, 0), .8), A, (Wd, H), flags=cv2.INTER_AREA)
    px = cv2.warpAffine(cv2.GaussianBlur(E.astype(np.float32), (0, 0), .4), A, (Wd, H), flags=cv2.INTER_LINEAR)
    L = np.where(a[..., None] > .02, np.dstack([px, a * 255]), L)
L = np.clip(L + .5, 0, 255).astype(np.uint8)
S = ED.contact_shadow(L, np.full((H, Wd), 255, np.uint8), .45, .18)
cv2.imwrite(os.path.join(d, 'layer.png'), L)
cv2.imwrite(os.path.join(d, 'shadow.png'), S)
ys, xs = np.nonzero(L[..., 3] > 127)
j = dict(alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int((S < 255).sum()), bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
         by='fb150_pots.py', scale=K, edge_gates=ED.gates('ledge-planter', L, S))
json.dump(j, open(os.path.join(d, 'cut.json'), 'w'), indent=1)
print(j)
