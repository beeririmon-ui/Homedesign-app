"""hmask.py <name> <json rects canvas> [t_hp] [t_ab]: the product as the convex hull of texture / chroma change (edit vs the room without
the slot) inside each rect: the light wash is smooth and nearly neutral, the object is not. -> opt/<name>-hmask.png (canvas)"""
import json, sys
import numpy as np, cv2
from PIL import Image
import os as _o; sys.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))  # this folder's tools
from edit import room_cache, J, meta_path, WR
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
name = sys.argv[1]; rects = json.loads(sys.argv[2]); t_hp = float(sys.argv[3]) if len(sys.argv) > 3 else 5.0; t_ab = float(sys.argv[4]) if len(sys.argv) > 4 else 6.0
m = J(meta_path(name)); x0, y0, x1, y1 = m['crop']
r, pre, disp = room_cache(m['room'])
i = r.idx(m['slot'])[0]
_, disp_wo = r.compose(drop=(i,))
E = np.clip(np.load(f'{WR}/ret/{name}-reg.npz')['w1'], 0, 255).astype(np.float32) / 255
B = disp_wo[y0:y1, x0:x1].astype(np.float32) / 255
lab = lambda x: cv2.cvtColor(x, cv2.COLOR_RGB2Lab)
LE, LB = lab(E), lab(B)
hp = lambda L: L - cv2.GaussianBlur(L, (0, 0), 3)
tex = lambda L: np.sqrt(cv2.GaussianBlur(hp(L) ** 2, (0, 0), 1.5))
dT = np.abs(tex(LE[..., 0]) - tex(LB[..., 0]))
# chroma change relative to a smooth version of the edit (a warm wash is smooth; the object's own hue changes sharply)
abE = LE[..., 1:]; abS = cv2.GaussianBlur(abE, (0, 0), 6)
dAB = np.hypot(*(abE - LB[..., 1:]).transpose(2, 0, 1))
dL = np.abs(LE[..., 0] - LB[..., 0])
seed = (dT > t_hp) | ((dAB > t_ab) & (np.hypot(*(abE - abS).transpose(2, 0, 1)) > 2.0))
out = np.zeros((1530, 2720), np.uint8)
for rx0, ry0, rx1, ry1 in rects:
    s = np.zeros_like(seed); s[ry0 - y0:ry1 - y0, rx0 - x0:rx1 - x0] = seed[ry0 - y0:ry1 - y0, rx0 - x0:rx1 - x0]
    s = cv2.morphologyEx(s.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(s, 8)
    if n < 2:
        continue
    big = 1 + int(np.argmax(st[1:, 4]))
    keep = np.zeros_like(s)
    # the largest blob and blobs near it (within 6 px)
    dil = cv2.dilate((lb == big).astype(np.uint8), np.ones((13, 13), np.uint8))
    for j in range(1, n):
        if st[j, 4] >= 6 and (dil[lb == j] > 0).any():
            keep[lb == j] = 1
    pts = cv2.findNonZero(keep)
    hull = cv2.convexHull(pts)
    h = np.zeros_like(s); cv2.fillConvexPoly(h, hull, 1)
    full = np.zeros((1530, 2720), np.uint8); full[y0:y1, x0:x1] = h
    out |= full * 255
    ys, xs = np.nonzero(h)
    print('rect', [rx0, ry0, rx1, ry1], 'hull bbox canvas', [int(xs.min() + x0), int(ys.min() + y0), int(xs.max() + x0), int(ys.max() + y0)], 'w', int(np.ptp(xs) + 1), 'h', int(np.ptp(ys) + 1), 'px', int(h.sum()))
Image.fromarray(out).save(f'{WR}/rooms/{m["room"]}/opt/{name}-hmask.png')
