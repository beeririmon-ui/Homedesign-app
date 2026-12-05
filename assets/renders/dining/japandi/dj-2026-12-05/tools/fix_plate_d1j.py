#!/usr/bin/env python3
"""fix_plate_d1j.py: P-D1J drew the window's right jamb 89 px right of the clay (the wall edge at x 505 = u 0.186 against the clay's
u 0.153): it put the glass up to the clay's wall line and added the frame and the reveal beyond it. 0 tokens: the frame + reveal strip
(x 405-510, rows 0 .. the sill's foot) moves 89 px left onto the clay line; the vacated strip (and 30 px beyond, as a feather) takes the
wall 119 px to its right, scaled per row by the ratio of the blurred wall at the seam to the blurred source (so the light runs on); the
last 6 rows blend into the unchanged wall below.
The glass left of x 316 is untouched.  python3.12 -I -B fix_plate_d1j.py <in.png> <out.png>"""
import json
import sys

import numpy as np
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
A = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)
DX, X0, X1, Y1 = 89, 405, 510, 852
out = A.copy()
out[:Y1, X0 - DX:X1 - DX] = A[:Y1, X0:X1]
import cv2
SH, FE = 119, 30
blur = cv2.GaussianBlur(A, (0, 0), 12)
g = (blur[:Y1, X1 + 5:X1 + FE].mean(1) / np.maximum(blur[:Y1, X1 + 5 + SH:X1 + FE + SH].mean(1), 1))[:, None, :]
for x in range(X1 - DX, X1 + FE):
    src_col = A[:Y1, x + SH] * g[:, 0]
    w = 1.0 if x < X1 else 1 - (x - X1 + 1) / (FE + 1)
    out[:Y1, x] = src_col * w + A[:Y1, x] * (1 - w) if x >= X1 else src_col
for k in range(6):
    w = (k + 1) / 7
    y = Y1 - 6 + k
    out[y, X0 - DX:X1] = out[y, X0 - DX:X1] * (1 - w) + A[y, X0 - DX:X1] * w
Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).save(dst)
print(json.dumps(dict(fix="P-D1J window jamb onto the clay line", shift_px=-DX, strip=[X0, X1], rows=[0, Y1],
                      changed_px=int((np.abs(out - A).sum(2) > 0).sum()))))
