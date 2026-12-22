"""niche_clear_fb124.py: 0 calls. Japandi D2 w4 (FB124): the take put a round log slice in the coffee niche (a prop; the
plate is empty and the spec's one log is the hari on the ceiling, above this frame). Each column of the log box is refilled
from the free oak back panel above it in the same column (mirror-tiled; the grain runs vertically), with the row brightness
of the clean back-panel columns either side; the niche floor rows from the clean floor beside it. Feathered; nothing else
changes.

usage: python3 scripts/render/niche_clear_fb124.py <in png> <out png>
"""
import json
import sys

import cv2
import numpy as np

X0, X1, Y0, Y1 = 1714, 1909, 604, 744     # the log box (2720 x 1530 frame), measured on plate-fb119p-w4-c.png
SRC = (512, 600)                           # free back-panel rows above it, under the niche LED
REF = [(1640, 1708), (1914, 1966)]         # clean back-panel columns either side (row brightness)
FLOOR = (744, 758)                         # the niche floor and lip rows under the log
src, dst = sys.argv[1], sys.argv[2]
im = cv2.imread(src).astype(np.float32)
out = im.copy()
ref = np.concatenate([im[:, a:b] for a, b in REF], axis=1).mean(axis=1)    # (H, 3) per-row brightness
n = SRC[1] - SRC[0]
for y in range(Y0, Y1):
    k = (y - Y0) % (2 * n)
    sy = SRC[1] - 1 - k if k < n else SRC[0] + (k - n)                     # mirror-tiled rows
    out[y, X0:X1] = im[sy, X0:X1] * (ref[y] / np.maximum(ref[sy], 1))[None, :]
fl = np.concatenate([im[FLOOR[0]:FLOOR[1], a:b] for a, b in REF], axis=1).mean(axis=1)   # (rows, 3)
out[FLOOR[0]:FLOOR[1], X0:X1] = fl[:, None, :]
m = np.zeros(im.shape[:2], np.float32)
m[Y0:FLOOR[1], X0:X1] = 1
m = cv2.GaussianBlur(m, (0, 0), 3)
m[Y0 + 6:FLOOR[1] - 4, X0 + 6:X1 - 6] = 1
res = im * (1 - m[..., None]) + out * m[..., None]
cv2.imwrite(dst, np.clip(res + .5, 0, 255).astype(np.uint8))
json.dump(dict(tool='scripts/render/niche_clear_fb124.py', src=src, box=[X0, X1, Y0, Y1], src_rows=SRC, ref_cols=REF, floor_rows=FLOOR),
          open(dst[:-4] + '.json', 'w'), indent=1)
print('ok', dst)
