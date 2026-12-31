"""The shared half of a bath or kitchen ($0): both cameras stand on one point, so the second view's shared part IS the first view, turned. Products included.
python3.12 pan.py -> $HD_PREP/pan-<room>-<target>.png (computed pixels), -mask.png (255 = computed), guide-<room>-<target>.png (computed half over today's picture: the first call's input) and one sheet a room."""
import cv2, numpy as np, os, sys
from geo2 import Cam, pan_H, warp
from truth import STYLE, S
import sources
# room: (source, target). The second pair of modern-country-bath fills B1's right edge; of the modern-country kitchen, D2's window side from D1
P = {'mediterranean-bath': [('B2', 'B1')], 'mediterranean-kitchen': [('D1', 'D2')], 'boho-kitchen': [('D1', 'D2')], 'boho-bath': [('B2', 'B1')], 'modern-country-bath': [('B1', 'B2'), ('B2', 'B1')], 'modern-country-kitchen': [('D2', 'D1'), ('D1', 'D2')]}


def one(room, a, b):
    st = STYLE(room); ca, cb = Cam.load(a, st), Cam.load(b, st); im = sources.src(a, st); H = pan_H(ca, cb); o, m = warp(im, H); m = cv2.erode(m, np.ones((9, 9)))
    m[:4] = m[-4:] = 0; cv2.imwrite(S + f'pan-{room}-{b}.png', np.where(m[..., None] > 127, o, 0)); cv2.imwrite(S + f'pan-{room}-{b}-mask.png', m)
    a_ = cv2.GaussianBlur(cv2.erode(m, np.ones((61, 61))), (0, 0), 14).astype(np.float32)[..., None] / 255; t = sources.src(b, st).astype(np.float32); cv2.imwrite(S + f'guide-{room}-{b}.png', (t * (1 - a_) + o * a_).round().astype(np.uint8))
    ys, xs = np.where(m[::40, ::40] > 0); G = np.linalg.inv(H); sc = []
    for x, y in zip(xs * 40, ys * 40):
        q = lambda u, v: (lambda w: w[:2] / w[2])(G @ [u, v, 1.]); sc.append(np.sqrt(abs(np.linalg.det([q(x + 1, y) - q(x, y), q(x, y + 1) - q(x, y)]))))
    return im, o, m, sources.src(b, st), float((m > 0).mean()), float(np.min(sc)), float(np.median(sc))


if __name__ == '__main__':
    import warnings; warnings.filterwarnings('ignore'); D = sys.argv[1] if len(sys.argv) > 1 else S
    for room, ps in P.items():
        rows = []
        for a, b in ps:
            im, o, m, t, sh, lo, md = one(room, a, b); print(f'{room} {a} -> {b}: {sh:.0%} of {b} computed; source pixels per target pixel: median {md:.2f}, worst {lo:.2f}')
            h = np.full_like(t, 60); yy, xx = np.mgrid[:1530, :2720]; h[((xx + yy) // 40) % 2 == 0] = 80; c = np.where(m[..., None] > 127, o, h)
            lab = lambda i, s: cv2.putText(cv2.putText(cv2.resize(i, (800, 450), interpolation=3), s, (12, 440), 0, .7, (0, 0, 0), 5), s, (12, 440), 0, .7, (255, 255, 255), 2)
            rows.append(np.hstack([lab(im, f'{a} today (source)'), lab(c, f'{b} computed from {a}: {sh:.0%}. hatched = to paint'), lab(t, f'{b} today')]))
        s = np.vstack(rows); cv2.imwrite(D + f'pan-{room}.jpg', cv2.resize(s, None, fx=1600 / 2400, fy=1600 / 2400, interpolation=3), [1, 88])
