"""fb148_railfix.py: the wooden dado rail of the modern-country boy plate (K-boy), $0. Two parts of the rail came out painted green;
the wood of the neighbour part goes on along the rail (its own perspective and light). A new file; the approved plate stays."""
import os

import cv2
import numpy as np

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = 'assets/renders/fb119-rooms-2026-12-18/boy/plate-modern-country-boy-K-boy.jpg'
OUT = 'assets/renders/fb148-2026-12-25/plates'
P = cv2.imread(os.path.join(R, SRC))
Q = cv2.resize(P, (2720, 1530), interpolation=cv2.INTER_LANCZOS4)
AX = [1120, 1340, 1535, 1815, 2011, 2020]                       # measured rail edges, 2720 px canvas
top = lambda x: np.interp(x, AX, [532.5, 520, 508, 490, 477.5, 476.8])     # noqa: E731
bot = lambda x: np.interp(x, AX, [555, 541.8, 532.5, 517.5, 506.5, 505.6])  # noqa: E731
N = 48
f = Q.astype(np.float32)


def strip(x0, x1):
    xs = np.arange(x0, x1, dtype=np.float32)
    v = (np.arange(N, dtype=np.float32) + .5) / N
    ys = top(xs)[None] + 1 + v[:, None] * (bot(xs) - top(xs) - 1.5)[None]
    return cv2.remap(f, np.repeat(xs[None], N, 0), ys.astype(np.float32), cv2.INTER_CUBIC)


def smooth(a):
    return cv2.GaussianBlur(a, (0, 0), 14, borderType=cv2.BORDER_REPLICATE)


wood = strip(1548, 1800)
flat = wood / np.maximum(wood.mean(1, keepdims=True).mean(0, keepdims=True), 1)      # the grain and the profile without the local light
flat = wood / np.maximum(cv2.GaussianBlur(wood.mean(0, keepdims=True), (61, 1), 0), 1)
tile = np.concatenate([flat[:, ::-1], flat, flat[:, ::-1], flat], 1)
out = f.copy()
A = np.zeros(Q.shape[:2], np.float32)
for x0, x1, l0, l1, off in ((1112, 1540, (1080, 1106), (1548, 1575), 40), (1802, 2016, (1772, 1796), (2022, 2050), 150)):
    cl, cr = strip(*l0).mean((0, 1)), strip(*l1).mean((0, 1))
    for x in range(x0, x1):
        t = (x - x0) / (x1 - x0)
        col = tile[:, off + x - x0] * (cl * (1 - t) + cr * t)
        yt, yb = float(top(x)), float(bot(x))
        for y in range(int(yt) - 1, int(yb) + 2):
            v = (y + .5 - yt) / (yb - yt) * N
            a = np.clip(y + 1 - yt, 0, 1) * np.clip(yb - y, 0, 1) * min(1, (x - x0 + 1) / 8, (x1 - x) / 8)
            if a <= 0:
                continue
            c = col[int(np.clip(v, 0, N - 1))]
            out[y, x] = f[y, x] * (1 - a) + c * a
            A[y, x] = a
os.makedirs(os.path.join(R, OUT), exist_ok=True)
o8 = np.clip(out + .5, 0, 255).astype(np.uint8)
dst = os.path.join(R, OUT, 'plate-modern-country-boy-K-boy-rail1.jpg')
cv2.imwrite(dst, o8, [1, 96])
b, a = Q[380:640, 900:2300], o8[380:640, 900:2300]
full = np.hstack([cv2.resize(i, (1400, 788), interpolation=cv2.INTER_AREA) for i in (Q, o8)])
x2 = np.vstack([cv2.resize(i, (2800, 520), interpolation=cv2.INTER_CUBIC) for i in (b, a)])
for im, t, p in ((full, 'before', (10, 30)), (full, 'after', (1410, 30)), (x2, 'before x2', (10, 30)), (x2, 'after x2', (10, 550))):
    cv2.putText(im, t, p, 0, .9, (0, 0, 0), 2, cv2.LINE_AA)
cv2.imwrite(os.path.join(R, 'assets/renders/fb148-2026-12-25/sheets/plate-modern-country-boy-rail.jpg'), np.vstack([full, x2]), [1, 88])
print(dst, 'changed px', int((A > 0).sum()))
