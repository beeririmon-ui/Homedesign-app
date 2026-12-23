"""sheet46.py (MOCK46, $0): before/after sheet of the leg move, x1 and x2, on the MB0 manifest-wheels stack (plate,
shadows multiply, layers straight alpha in z order, light rows screen x (1 - every alpha)). Before = the published r10
files; after = the $HD_SCRATCH/mock46 copies. Rows: default; basket hidden; lamp hidden; the floor-lamp layer alone (with its shadow,
on the plate); the magazine-holder layer alone (on a checker). Each row: x1 crop (480 x 360) before | after, then a
x2 detail (240 x 180 shown at 480 x 360) before | after.

usage: HD_SCRATCH=... python3.12 sheet46.py [--out assets/renders/mock46-2026-12-23/sheet.jpg]
"""
import json
import os
import sys

import cv2
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
O = os.path.join(REPO, 'assets/renders/master/nordic/fb128-2026-12-19')
N = os.path.join(os.environ['HD_SCRATCH'], 'mock46', 'assets/renders/master/nordic/fb128-2026-12-19')
m = json.load(open(os.path.join(O, 'manifest-wheels-fb128-MB0.json')))
plate = cv2.resize(cv2.imread(os.path.join(REPO, m['plate'])), tuple(m['canvas']), interpolation=cv2.INTER_LANCZOS4)


def rd(p, new):
    q = os.path.join(N, p)
    return cv2.imread(q if new and os.path.exists(q) else os.path.join(O, p), -1)


def comp(new, only=None, skip=()):
    o = plate.astype(np.float64)
    A = np.zeros(o.shape[:2])
    for r in sorted(m['layers'], key=lambda r: r['z']):
        if r['slot'] in skip or (only and r['slot'] not in only):
            continue
        S, L = rd(r['shadow'], new), rd(r['layer'], new)
        o = o * (S[..., None] / 255.)
        a = L[..., 3:4] / 255.
        o = L[..., :3] * a + o * (1 - a)
        A = np.maximum(A, a[..., 0])
    if not only or 'floor-lamp' in only:
        Sc = np.zeros(o.shape)
        for li in m['light']:
            Sc = 1 - (1 - Sc) * (1 - rd(li['file'], new).astype(np.float64) / 255)
        o = 255 - (255 - o) * (1 - Sc * (1 - A)[..., None])
    return np.clip(o + .5, 0, 255).astype(np.uint8)


def checker(slot, new):
    r = [r for r in m['layers'] if r['slot'] == slot][0]
    L = rd(r['layer'], new)
    yy, xx = np.mgrid[0:L.shape[0], 0:L.shape[1]]
    bg = np.where(((yy // 16 + xx // 16) % 2 == 0)[..., None], 205, 150).astype(np.float64) * np.ones(3)
    a = L[..., 3:4] / 255.
    return np.clip(L[..., :3] * a + bg * (1 - a) + .5, 0, 255).astype(np.uint8)


def lab(im, t, h=24):
    bar = np.full((h, im.shape[1], 3), 255, np.uint8)
    cv2.putText(bar, t, (6, h - 7), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (30, 30, 30), 1, cv2.LINE_AA)
    return np.vstack([bar, im])


B1 = (2240, 1000, 2720, 1360)      # x1 crop 480 x 360
B2 = (2350, 1190, 2590, 1370)      # x2 detail 240 x 180: both leg feet
ROWS = [('default (basket on)', lambda n: comp(n)),
        ('basket hidden: the lamp must be whole', lambda n: comp(n, skip=('magazine-holder',))),
        ('lamp hidden: the basket keeps its own cast shadow', lambda n: comp(n, skip=('floor-lamp',))),
        ('floor-lamp layer + its shadow alone on the plate', lambda n: comp(n, only=('floor-lamp',))),
        ('magazine-holder layer alone (checker): basket only', lambda n: checker('magazine-holder', n))]


def main():
    a = sys.argv[1:]
    out = os.path.join(REPO, a[a.index('--out') + 1] if '--out' in a else 'assets/renders/mock46-2026-12-23/sheet.jpg')
    rows = []
    for t, f in ROWS:
        cells = []
        for new in (False, True):
            im = f(new)
            x0, y0, x1, y1 = B1
            cells.append(lab(im[y0:y1, x0:x1], f"{'after' if new else 'before'} x1"))
        for new in (False, True):
            im = f(new)
            x0, y0, x1, y1 = B2
            cells.append(lab(cv2.resize(im[y0:y1, x0:x1], None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST), f"{'after' if new else 'before'} x2"))
        sep = np.full((cells[0].shape[0], 8, 3), 255, np.uint8)
        r = np.hstack([cells[0], sep, cells[1], sep, sep, cells[2], sep, cells[3]])
        rows.append(lab(r, 'Nordic MB0, floor lamp + magazine holder: ' + t, 28))
    sheet = np.vstack([np.vstack([r, np.full((10, r.shape[1], 3), 255, np.uint8)]) for r in rows])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cv2.imwrite(out, sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(out, sheet.shape)


if __name__ == '__main__':
    main()
