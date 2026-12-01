"""rmask.py <name> <json rects canvas> [t] [sig]: relight-invariant product mask. The edit E over the room without the slot B, as a ratio;
the ratio's smooth part (normalised convolution over the pixels that are not object, sigma sig) is the light the edit added or took
(a lamp's wash, a new shadow); E divided by it is compared with B: what is left is the object. 3 passes, hysteresis, holes filled,
the largest component per rect (and its near neighbours). -> opt/<name>-rmask.png (canvas)"""
import json, sys
import numpy as np, cv2
from PIL import Image
import os as _o; sys.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))  # this folder's tools
from edit import room_cache, J, meta_path, WR
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)


def rmask(name, rects, t=0.075, sig=7.0, keep_near=8, passes=4, close=5):
    m = J(meta_path(name)); x0, y0, x1, y1 = m['crop']
    r, pre, disp = room_cache(m['room'])
    i = r.idx(m['slot'])[0]
    _, disp_wo = r.compose(drop=(i,))
    E = np.clip(np.load(f'{WR}/ret/{name}-reg.npz')['w1'], 1, 255).astype(np.float32) / 255
    B = np.clip(disp_wo[y0:y1, x0:x1].astype(np.float32), 1, 255) / 255
    Eb, Bb = cv2.GaussianBlur(E, (0, 0), 0.8), cv2.GaussianBlur(B, (0, 0), 0.8)
    Y = lambda x: x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    ratio = (Y(Eb) + 0.02) / (Y(Bb) + 0.02)
    obj = np.zeros(ratio.shape, bool)
    for _ in range(passes):
        w = (~cv2.dilate(obj.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)).astype(np.float32)
        f = cv2.GaussianBlur(ratio * w, (0, 0), sig) / np.maximum(cv2.GaussianBlur(w, (0, 0), sig), 1e-4)
        Ec = Eb / f[..., None]
        d = np.abs(Ec - Bb).max(2)
        obj = d > t
    out = np.zeros((1530, 2720), np.uint8)
    hi = d > t; lo = d > 0.55 * t
    for rx0, ry0, rx1, ry1 in rects:
        sl = (slice(max(ry0 - y0, 0), ry1 - y0), slice(max(rx0 - x0, 0), rx1 - x0))
        h_, l_ = np.zeros_like(hi), np.zeros_like(lo)
        h_[sl], l_[sl] = hi[sl], lo[sl]
        n, lb = cv2.connectedComponents(l_.astype(np.uint8), 8)
        ks = np.unique(lb[h_]); ks = ks[ks > 0]
        s = np.isin(lb, ks).astype(np.uint8)
        s = cv2.morphologyEx(s, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close, close)))
        s = cv2.morphologyEx(s, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        n, lb, st, _ = cv2.connectedComponentsWithStats(s, 8)
        if n < 2:
            continue
        big = 1 + int(np.argmax(st[1:, 4]))
        dil = cv2.dilate((lb == big).astype(np.uint8), np.ones((2 * keep_near + 1,) * 2, np.uint8))
        keep = np.zeros_like(s)
        for j in range(1, n):
            if j == big or (st[j, 4] >= 0.02 * st[big, 4] and (dil[lb == j] > 0).any()):
                keep[lb == j] = 1
        ff = np.pad(keep.copy(), 1); cv2.floodFill(ff, None, (0, 0), 1); keep = keep | (1 - ff[1:-1, 1:-1])
        full = np.zeros((1530, 2720), np.uint8); full[y0:y1, x0:x1] = keep
        out |= full * 255
        ys, xs = np.nonzero(keep)
        print('rect', [rx0, ry0, rx1, ry1], 'bbox', [int(xs.min() + x0), int(ys.min() + y0), int(xs.max() + x0), int(ys.max() + y0)], 'w', int(np.ptp(xs) + 1), 'h', int(np.ptp(ys) + 1), 'px', int(keep.sum()))
    Image.fromarray(out).save(f'{WR}/rooms/{m["room"]}/opt/{name}-rmask.png')


if __name__ == '__main__':
    a = sys.argv
    rmask(a[1], json.loads(a[2]), float(a[3]) if len(a) > 3 else 0.075, float(a[4]) if len(a) > 4 else 7.0)
