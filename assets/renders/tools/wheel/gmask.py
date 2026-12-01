"""gmask.py <name> <json rects in canvas px [[x0,y0,x1,y1],...]> [iters]: GrabCut of the registered edit inside each rect -> rooms/<room>/opt/<name>-gmask.png (canvas)"""
import json, sys, os
import numpy as np, cv2
from PIL import Image
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import WR  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
name = sys.argv[1]; rects = json.loads(sys.argv[2]); it = int(sys.argv[3]) if len(sys.argv) > 3 else 6
m = json.load(open(f'{WR}/send/{name}.json'))
x0, y0, x1, y1 = m['crop']
E = np.clip(np.load(f'{WR}/ret/{name}-reg.npz')['w1'], 0, 255).astype(np.uint8)
out = np.zeros((1530, 2720), np.uint8)
for rx0, ry0, rx1, ry1 in rects:
    pad = 25
    cx0, cy0, cx1, cy1 = max(rx0 - pad, x0), max(ry0 - pad, y0), min(rx1 + pad, x1), min(ry1 + pad, y1)
    sub = np.ascontiguousarray(E[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0])
    k = 3
    big = cv2.resize(sub, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    gc = np.zeros(big.shape[:2], np.uint8)
    rect = ((rx0 - cx0) * k, (ry0 - cy0) * k, (rx1 - rx0) * k, (ry1 - ry0) * k)
    bg, fg = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(cv2.cvtColor(big, cv2.COLOR_RGB2BGR), gc, rect, bg, fg, it, cv2.GC_INIT_WITH_RECT)
    r = ((gc == 1) | (gc == 3)).astype(np.uint8)
    r = cv2.resize(r, (cx1 - cx0, cy1 - cy0), interpolation=cv2.INTER_AREA if False else cv2.INTER_LINEAR)
    r = cv2.morphologyEx(r, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(r, 8)
    if n > 1:
        j = 1 + int(np.argmax(st[1:, 4])); r = (lb == j).astype(np.uint8)
    ff = np.pad(r.copy(), 1); cv2.floodFill(ff, None, (0, 0), 1); r = r | (1 - ff[1:-1, 1:-1])
    out[cy0:cy1, cx0:cx1] |= r * 255
    ys, xs = np.nonzero(r)
    print('rect', [rx0, ry0, rx1, ry1], 'mask bbox', [int(xs.min() + cx0), int(ys.min() + cy0), int(xs.max() + cx0), int(ys.max() + cy0)], 'px', int(r.sum()))
Image.fromarray(out).save(f'{WR}/rooms/{m["room"]}/opt/{name}-gmask.png')
