#!/usr/bin/env python3
"""lamp_paste_dj.py: the E3d return (the stone block at the clay size, its glow re-drawn, the flat square gone) into H-D2J
(render-agent, 2026-12-05). 0 tokens. edit_dj.py paste registered the return (ECC 0.985) and calibrated it per channel on the dark wall
round the box; extrapolated to the bright glow that linear fit turned the glow pink at the box's top and bottom. So: the block itself
(its segment as placed, + 3 px) keeps the registered return as it is; in the rest of the box the return's lightness L* is kept and its
a*/b* are the input's (the hero's own warm glow, smoothed), and the box edge is feathered 14 px (smoothstep) into H-D2J.
  python3.12 -I -B lamp_paste_dj.py <hd2j-s4.png> <e3d-input.png> <e3d-paste.png> <e3d-input.json> <masks-d2.npz> <out.png>"""
import json
import sys

import cv2
import numpy as np
from PIL import Image

s4_p, inp_p, pst_p, js_p, m_p, out_p = sys.argv[1:7]
S4 = np.asarray(Image.open(s4_p).convert("RGB"))
I = np.asarray(Image.open(inp_p).convert("RGB"))
E = np.asarray(Image.open(pst_p).convert("RGB"))
j = json.load(open(js_p))
H, W = S4.shape[:2]
x0, y0, x1, y1 = 545, 200, 705, 345
lab = lambda a: cv2.cvtColor(a, cv2.COLOR_RGB2Lab).astype(np.float32)
Le, Li = lab(E), lab(I)
Li_s = cv2.GaussianBlur(Li, (0, 0), 6)
mix = Le.copy()
mix[..., 1:] = Li_s[..., 1:]
mixed = cv2.cvtColor(np.clip(mix, 0, 255).astype(np.uint8), cv2.COLOR_Lab2RGB).astype(np.float32)
# the block as placed (the E3 segment scaled into the clay box), + 3 px: the return untouched there
dx0, dy0, dx1, dy1 = j["drawn"]
X0, Y0, X1, Y1 = j["placed"]
blk = np.zeros((H, W), np.uint8)
seg = dict(np.load(m_p))["kitchen-sconce"][dy0:dy1, dx0:dx1].astype(np.uint8)
blk[Y0:Y1, X0:X1] = cv2.resize(seg, (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_NEAREST)
blk = cv2.dilate(blk, np.ones((7, 7), np.uint8)).astype(np.float32)
blk = cv2.GaussianBlur(blk, (0, 0), 1.5)[..., None]
inner = E.astype(np.float32) * blk + mixed * (1 - blk)
# the box edge: a 14 px smoothstep into H-D2J
a = np.zeros((H, W), np.float32)
a[y0:y1, x0:x1] = 1
d = cv2.distanceTransform((a > 0).astype(np.uint8), cv2.DIST_L2, 5)
t = np.clip(d / 14.0, 0, 1)
a = (t * t * (3 - 2 * t))[..., None]
O = S4.astype(np.float32) * (1 - a) + inner * a
O8 = np.clip(np.rint(O), 0, 255).astype(np.uint8)
Image.fromarray(O8).save(out_p)
ch = np.abs(O8.astype(int) - S4.astype(int)).max(-1) > 0
ys, xs = np.nonzero(ch)
print(json.dumps(dict(changed_px=int(ch.sum()), bbox=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1], box=[x0, y0, x1, y1])))
