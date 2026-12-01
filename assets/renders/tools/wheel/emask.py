"""emask.py <name> <json rects canvas> [lo] [hi] [gap]: the object as what a flood from each rect's border cannot reach across the
edit's edges (Canny on L*, gaps closed by <gap> px), restricted to pixels the edit changed. -> opt/<name>-emask.png (canvas)"""
import json, sys
import numpy as np, cv2
from PIL import Image
import os as _o; sys.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))  # this folder's tools
from edit import room_cache, J, meta_path, WR
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)


def emask(name, rects, lo=18, hi=45, gap=1, k=2):
    m = J(meta_path(name)); x0, y0, x1, y1 = m['crop']
    E = np.clip(np.load(f'{WR}/ret/{name}-reg.npz')['w1'], 0, 255).astype(np.uint8)
    out = np.zeros((1530, 2720), np.uint8)
    for rx0, ry0, rx1, ry1 in rects:
        sub = E[ry0 - y0:ry1 - y0, rx0 - x0:rx1 - x0]
        big = cv2.resize(sub, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
        L = cv2.cvtColor(big, cv2.COLOR_RGB2Lab)[..., 0]
        L = cv2.GaussianBlur(L, (0, 0), 1.0)
        ed = cv2.Canny(L, lo, hi, L2gradient=True)
        if gap:
            ed = cv2.dilate(ed, np.ones((2 * gap + 1,) * 2, np.uint8))
        free = (ed == 0).astype(np.uint8)
        ff = np.pad(free, 1, constant_values=1)
        reach = np.zeros((ff.shape[0] + 2, ff.shape[1] + 2), np.uint8)
        cv2.floodFill(ff, reach, (0, 0), 2, flags=8)
        obj = (ff[1:-1, 1:-1] != 2)
        obj = cv2.morphologyEx(obj.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        n, lb, st, _ = cv2.connectedComponentsWithStats(obj, 8)
        if n < 2:
            continue
        j = 1 + int(np.argmax(st[1:, 4])); obj = (lb == j).astype(np.uint8)
        if gap:   # give back the edge band the dilation took
            obj = cv2.dilate(obj, np.ones((2 * gap + 1,) * 2, np.uint8)) & cv2.dilate(obj, np.ones((2 * gap + 3,) * 2, np.uint8))
        obj = cv2.resize(obj, (rx1 - rx0, ry1 - ry0), interpolation=cv2.INTER_AREA)
        out[ry0:ry1, rx0:rx1] |= (obj > 0).astype(np.uint8) * 255
        ys, xs = np.nonzero(obj)
        print('rect', [rx0, ry0, rx1, ry1], 'bbox', [int(xs.min() + rx0), int(ys.min() + ry0), int(xs.max() + rx0), int(ys.max() + ry0)], 'w', int(np.ptp(xs) + 1), 'h', int(np.ptp(ys) + 1), 'px', int((obj > 0).sum()))
    Image.fromarray(out).save(f'{WR}/rooms/{m["room"]}/opt/{name}-emask.png')


if __name__ == '__main__':
    a = sys.argv
    emask(a[1], json.loads(a[2]), *(float(x) for x in a[3:6]))
