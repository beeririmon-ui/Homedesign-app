#!/usr/bin/env python3
"""curtain_move_dj.py: the curtain of D1-J onto the clay's stack (render-agent, 2026-12-05). 0 tokens.
E2b drew the right curtain (one narrow gathered linen stack) but 70 px right of the clay (x 392-552 against 322-482), so it still passed
behind the left lantern (brief ch. 3 b). A translation, no scaling (F3 allows a move when the fill is rebuilt):
  1. the band: the E2b curtain (from the E2b paste s3, x 392-552, rows 0-850); where the left lantern covers it (rows 280-456), each
     column is completed from the same column just above and just below the lantern (the folds are vertical), linearly;
  2. the wall where the old wide curtain hung right of the new stack (x 482-612, rows 0-850, outside the lantern; joined over 40 px to x 652): the low frequencies
     from a masked blur of the wall-only pixels round it (sigma 28, and sigma 140 beyond its reach; the lanterns, the cord, the vase, the sprig and the candle
     zone left out), plus the fine texture of a clean plaster patch (x 1000-1180, y 520-700, high-pass, tiled);
  3. the band pasted 70 px left (feathered 3 px at its sides), never over the lantern; the rebuild runs in each column down to the
     table's far edge (the clay line less 3 px), stopping at the near chair's top rail (x < 437) and the far chair's (x >= 618);
  4. under the table (rows 1040-1200, between the chair and the table legs): the old curtain's cream pixels
     right of x 482 are filled from round them (cv2 inpaint); the chair and the table are not touched.
The candle zone (x 530-800, y 620-950) is replaced by the E1b paste afterwards.
  python3.12 -I -B curtain_move_dj.py <state_s2.png> <e2b_paste_s3.png> <lantern_mask.npy> <out.png>"""
import json
import sys

import cv2
import numpy as np
from PIL import Image

s2_p, s3_p, lm_p, out_p = sys.argv[1:5]
S2 = np.asarray(Image.open(s2_p).convert("RGB")).astype(np.float32)
S3 = np.asarray(Image.open(s3_p).convert("RGB")).astype(np.float32)
LM = np.load(lm_p)
H, W = S2.shape[:2]
DX, Y1 = -70, 850
bx0, bx1 = 392, 552
nx0, nx1 = bx0 + DX, bx1 + DX
YMAX = 910


def ybot(x):
    """the last row the curtain/wall rebuild may touch in column x: the table's far edge (the line through the clay's table corners
    (155, 938) and (1072, 834), less 3 px), the near chair's top rail left of x 437 (856) and the far chair's top rail from x 618 (832)"""
    if x < 437:
        return 856
    if x >= 618:
        return 832
    return int(938 - (x - 155) * (104 / 917) - 3)


COLM = np.zeros((H, W), bool)
for x in range(nx0, 660):
    COLM[:ybot(x), x] = True


def nblur(img, w, sigma, f=4):
    """a normalised (masked) blur; returns the blur and its weight"""
    hs, ws = img.shape[0] // f, img.shape[1] // f
    num = cv2.resize(img * w[..., None], (ws, hs), interpolation=cv2.INTER_AREA)
    den = cv2.resize(w, (ws, hs), interpolation=cv2.INTER_AREA)
    num, den = cv2.GaussianBlur(num, (0, 0), sigma / f), cv2.GaussianBlur(den, (0, 0), sigma / f)
    num = cv2.resize(num, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    den = cv2.resize(den, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    return num / np.maximum(den[..., None], 1e-6), den


# 1. the band, completed behind the lantern
band = S3[:YMAX, bx0:bx1].copy()
lmb = LM[:YMAX, bx0:bx1]
for j in range(bx1 - bx0):
    rows = np.nonzero(lmb[:, j])[0]
    if not len(rows):
        continue
    ya, yb = max(rows.min() - 4, 0), min(rows.max() + 4, YMAX - 1)
    for y in range(ya + 1, yb):
        t = (y - ya) / (yb - ya)
        band[y, j] = band[ya, j] * (1 - t) + band[yb, j] * t
# 2. the wall right of the new stack
L = cv2.cvtColor(np.clip(S2, 0, 255).astype(np.uint8), cv2.COLOR_RGB2Lab)[..., 0].astype(np.float32) * 100 / 255
wallm = np.zeros((H, W), np.float32)
wallm[0:Y1, 616:1200] = 1
lanterns = (L > 70)
lanterns[:, :470] = False
lanterns[560:, :] = False
wallm[cv2.dilate(lanterns.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0] = 0
wallm[0:300, 664:682] = 0                        # the left lantern's cord
wallm[440:950, 800:1000] = 0                     # the vase and the sprig
wallm[600:950, 520:800] = 0                      # the candle zone
low_s, den_s = nblur(S2, wallm, 28.0)
low_l, _ = nblur(S2, wallm, 140.0)
k = np.clip(den_s / 0.25, 0, 1)[..., None]              # the narrow blur where it has weight, the wide one beyond its reach
low = low_s * k + low_l * (1 - k)
patch = S2[520:700, 1000:1180]
hp = patch - cv2.GaussianBlur(patch, (0, 0), 4)
th, tw = hp.shape[:2]
x0, x1 = nx1, 652
tile = np.tile(hp, (YMAX // th + 2, (x1 - x0) // tw + 2, 1))[:YMAX, :x1 - x0]
out = S2.copy()
R = COLM[:YMAX, x0:x1].astype(np.float32)
R[LM[:YMAX, x0:x1]] = 0
fillr = low[:YMAX, x0:x1] + tile
# a soft join into the wall right of the old curtain (x 612): the last 40 columns blend, smoothstep
for k in range(40):
    t = (k + 1) / 41
    R[:, -40 + k] *= 1 - t * t * (3 - 2 * t)
out[:YMAX, x0:x1] = fillr * R[..., None] + out[:YMAX, x0:x1] * (1 - R[..., None])
# 3. the band 70 px left, never over the lantern
a = COLM[:YMAX, nx0:nx1].astype(np.float32)
for k in range(3):
    a[:, k] *= (k + 1) / 4
    a[:, -1 - k] *= (k + 1) / 4
a = np.where(LM[:YMAX, nx0:nx1], 0.0, a)
out[:YMAX, nx0:nx1] = band * a[..., None] + out[:YMAX, nx0:nx1] * (1 - a[..., None])
# a 2 px soft edge where the rebuild meets the chairs and the table edge
edge = (cv2.dilate(COLM.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & ~COLM
edge[:, :nx0] = False
out[edge] = out[edge] * 0.5 + S2[edge] * 0.5
# 4. below Y1: the old curtain's cream pixels right of the new stack
lab = cv2.cvtColor(np.clip(S2, 0, 255).astype(np.uint8), cv2.COLOR_RGB2Lab).astype(np.float32)
Lb, b = lab[..., 0] * 100 / 255, lab[..., 2] - 128
m = np.zeros((H, W), np.uint8)
zone = np.zeros((H, W), bool)
zone[1040:1200, nx1:616] = True               # under the table only (the table top and runner end above 1040)
m[zone & (Lb > 40) & (b < 22) & (b > 4)] = 1
m = cv2.dilate(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), np.ones((5, 5), np.uint8))
o8 = cv2.inpaint(np.clip(np.rint(out), 0, 255).astype(np.uint8), m, 7, cv2.INPAINT_TELEA)
Image.fromarray(o8).save(out_p)
ch = np.abs(o8.astype(int) - np.clip(np.rint(S2), 0, 255).astype(int)).max(-1) > 0
print(json.dumps(dict(move_px=DX, band=[bx0, bx1], new_stack=[nx0, nx1], wall_fill=[x0, x1], rows='0 .. the table far edge per column', below_filled_px=int(m.sum()),
                      changed_px=int(ch.sum()), changed_in_lantern_px=int((ch & LM).sum()))))
