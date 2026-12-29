"""fb150_jughole.py: the opening of the jug handle, shelf-vase-right option 2 in modern-country MB1 (QA round 9, $0).

The old opening was a rough binary hole that left baked wall shadow and stairs. Here it follows the neck, the scrolls and the handle by a
hand-traced outline with a soft edge; the shadow of the neck and the lip on the wall behind it goes to the shadow layer. Works on the step in HD_SCRATCH."""
import json
import os

import cv2
import numpy as np
from scipy.interpolate import splev, splprep

d = os.path.join(os.environ['HD_SCRATCH'], 'fb148/modern-country-master-MB1/o2-shelf-vase-right')
P = [(2457, 94.5), (2460, 92.5), (2464, 91), (2468, 90), (2472, 88.5), (2475, 85.5), (2476.3, 82), (2474.5, 79.3), (2470.5, 78.3), (2469, 76), (2471.5, 73.2), (2477, 71.8),
     (2482, 73), (2487, 75.8), (2490, 79.5), (2491, 85), (2490.4, 92), (2490, 100), (2488.8, 108), (2486.3, 113.8), (2483, 118.3), (2479.5, 121.2), (2476.5, 121.2),
     (2473.5, 119.3), (2470, 119.6), (2467.6, 123), (2467.2, 127), (2469, 130.6), (2472.3, 133.5), (2474.3, 138), (2474.4, 143), (2473.2, 147.5), (2469.8, 150.8), (2468.2, 154.8),
     (2465.5, 153.8), (2460, 150.2), (2456, 145.8), (2453.6, 140), (2452.2, 133), (2451.9, 126), (2452.6, 118), (2454, 111), (2455.4, 104), (2456.4, 98.5)]
for a in ('layer', 'shadow'):
    if not os.path.exists(f'{d}/{a}.r9.png'):
        cv2.imwrite(f'{d}/{a}.r9.png', cv2.imread(f'{d}/{a}.png', -1))
L, S = cv2.imread(f'{d}/layer.r9.png', -1), cv2.imread(f'{d}/shadow.r9.png', -1)
x0, y0, w, h, k = 2430, 45, 90, 125, 8
q = np.array(P + P[:1], float).T
t, _ = splprep(q, s=6, per=True)
x, y = splev(np.linspace(0, 1, 900), t)
m = np.zeros((h * k, w * k), np.uint8)
cv2.fillPoly(m, [np.int32(np.stack([(x - x0) * k, (y - y0) * k], 1))], 255)
hole = cv2.resize(cv2.GaussianBlur(m, (0, 0), .55 * k), (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
R = L[y0:y0 + h, x0:x0 + w]
a = R[..., 3].astype(np.float32) / 255
old = np.zeros_like(a, np.uint8)                       # the old opening: the empty px inside the silhouette
n, lb = cv2.connectedComponents((a < .5).astype(np.uint8))
old[lb == lb[110 - y0, 2465 - x0]] = 1
near = cv2.dilate((old | (hole > .02)).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
rgb = cv2.inpaint(R[..., :3], cv2.dilate(old, np.ones((3, 3), np.uint8)), 3, cv2.INPAINT_TELEA)
out = np.where(near & (hole < 1), 1 - hole, np.where(hole >= 1, 0, a))
R[..., :3] = np.where((old > 0)[..., None] | (cv2.dilate(old, np.ones((3, 3), np.uint8)) > 0)[..., None], rgb, R[..., :3])
R[..., 3] = np.clip(out * 255 + .5, 0, 255)
L[L[..., 3] == 0] = 0
sil = out.astype(np.float32)                           # light from the left: the neck, the lip and the scroll fall a little right and down
sh = cv2.GaussianBlur(cv2.warpAffine(sil, np.float32([[1, 0, 5], [0, 1, 3]]), (w, h)), (0, 0), 2.6)
s = np.clip(1 - .34 * sh, 0, 1) * 255
wh = np.clip(cv2.GaussianBlur(hole, (0, 0), .8) * 1.5, 0, 1)
q = S[y0:y0 + h, x0:x0 + w].astype(np.float32)
S[y0:y0 + h, x0:x0 + w] = np.clip(q * (1 - wh) + s * wh + .5, 0, 255)
cv2.imwrite(f'{d}/layer.png', L)
cv2.imwrite(f'{d}/shadow.png', S)
j = json.load(open(f'{d}/cut.json'))
j.update(alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int((S < 255).sum()))
json.dump(j, open(f'{d}/cut.json', 'w'))
