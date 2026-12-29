"""fb150_tassels.py <frame-dir> <step> '<[[x, y], ...]>' <gap px> <length px> ($0): the row of small tassels the curtain is sold with, along its hanging edge, in the curtain's own colour."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_run as F  # noqa: E402
import wheel_fb128 as W  # noqa: E402

n, sid, P, gap, ln = sys.argv[1], sys.argv[2], json.loads(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
c = W.load_cfg(os.path.join(F.scr(), 'fb148', n, 'cfg.json'))
p = os.path.join(W.sdir(c, sid), 'layer.png')
keep = p.replace('layer.png', 'layer.notassel.png')
if not os.path.exists(keep) or os.path.getmtime(p) > os.path.getmtime(keep) + 5 and '--again' not in sys.argv:
    cv2.imwrite(keep, cv2.imread(p, -1))
L = cv2.imread(keep, -1).astype(np.float32)
rng = np.random.default_rng(5)
P = np.float32(P)
seg = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
ss = 4
for s in np.arange(gap / 2, seg[-1], gap):
    x, y = np.interp(s, seg, P[:, 0]), np.interp(s, seg, P[:, 1])
    x0, y0 = int(x) - 16, int(y) - 8
    m = np.zeros((44 * ss, 32 * ss), np.float32)
    cx, cy = (x - x0) * ss, (y - y0) * ss
    a = rng.normal(0, .8) * ss
    cv2.line(m, (int(cx), int(cy - 1 * ss)), (int(cx + a * .2), int(cy + 2.5 * ss)), 1, 4)
    q = np.int32([[cx - 1.3 * ss, cy + 2 * ss], [cx + 1.3 * ss, cy + 2 * ss], [cx + a + 2.3 * ss, cy + ln * ss], [cx + a - 2.3 * ss, cy + ln * ss]])
    cv2.fillPoly(m, [q], 1)
    cv2.circle(m, (int(cx), int(cy + 2.4 * ss)), int(1.7 * ss), 1, -1)
    m = cv2.resize(cv2.GaussianBlur(m, (0, 0), 1.6), (32, 44), interpolation=cv2.INTER_AREA)
    yy, xx = slice(y0, y0 + 44), slice(x0, x0 + 32)
    src = L[int(y) - 5:int(y) + 12, int(x) - 45:int(x) + 45]
    ok = src[..., 3] > 240
    if ok.sum() < 50:
        continue
    col = np.median(src[ok][:, :3], 0)
    shade = np.linspace(1.04, .82, 32)[None] * np.linspace(1.0, .9, 44)[:, None] * (1 + rng.normal(0, .035, (1, 32)))
    b = L[yy, xx]
    al = b[..., 3:] / 255
    ao = m[..., None] + al * (1 - m[..., None])
    b[..., :3] = np.where(ao > 0, (col * shade[..., None] * m[..., None] + b[..., :3] * al * (1 - m[..., None])) / np.maximum(ao, 1e-3), 0)
    b[..., 3:] = ao * 255
    L[yy, xx] = b
cv2.imwrite(p, np.clip(L + .5, 0, 255).astype(np.uint8))
print(n, sid, 'tassels', len(np.arange(gap / 2, seg[-1], gap)))
