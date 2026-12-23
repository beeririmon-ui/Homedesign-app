"""sheet.py (MOCK45, $0): the before/after sheet of the MOCK45 edge fixes, at x1 and x2, on each frame's own stack (the
tour's compose: plate, shadows multiply, layers straight alpha in z order, lights screen x (1 - every alpha)). Before = the
published files; after = the $HD_SCRATCH/mock45 copies in their place. One row per change (a crop round it, and the option
swapped in when the fix is an option's), x1 crop beside x2 detail, before | after.

usage: HD_SCRATCH=... python3 sheet.py [--out assets/renders/mock45-2026-12-23/sheet.jpg]
"""
from __future__ import annotations

import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tourstack as T  # noqa: E402

REPO = T.REPO
SCR = os.environ['HD_SCRATCH']
FIX = os.path.join(SCR, 'mock45')

# (title, tour config, swap, x1 crop box, x2 detail box)
def _b(cx, cy, w, h):
    return (cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2)


# (title, tour config, swap, x1 crop 480 x 360 round (cx, cy), x2 detail 240 x 180 round (dx, dy)): true x1 and x2
_R = [
    ('WM MB0 sconces, cone (default): left', 'master.warm-modern.json', {}, (770, 575), (762, 578)),
    ('WM MB0 sconces, cone (default): right', 'master.warm-modern.json', {}, (1960, 575), (1968, 578)),
    ('Nordic MB0 curtains (default): left hem', 'master.nordic.json', {}, (440, 330), (390, 400)),
    ('Nordic MB0 bedding (default): left cover edge', 'master.nordic.json', {}, (420, 1250), (310, 1340)),
    ('Nordic MB0 bedding (default): sheet top', 'master.nordic.json', {}, (720, 1050), (650, 1030)),
    ('Nordic MB0 throw (default): right drape', 'master.nordic.json', {}, (2220, 1200), (2200, 1110)),
    ('Japandi D1 candle-holders (default)', 'dining.japandi.json', {}, (660, 830), (660, 810)),
    ('Modern-country M0 vase (default): on the sill', 'living-room.modern-country.json', {}, (1960, 760), (1950, 845)),
]
ROWS = [(t, c, sw, _b(*p, 480, 360), _b(*d, 240, 180)) for t, c, sw, p, d in _R]


def overrides():
    o = {}
    for root, _, fs in os.walk(FIX):
        for f in fs:
            if f.endswith('.png'):
                p = os.path.join(root, f)
                rel = os.path.relpath(p, FIX)
                if os.path.exists(os.path.join(REPO, rel)):
                    o[os.path.join(REPO, rel)] = p
    return o


def label(im, t, h=26):
    bar = np.full((h, im.shape[1], 3), 255, np.uint8)
    cv2.putText(bar, t, (6, h - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (30, 30, 30), 1, cv2.LINE_AA)
    return np.vstack([bar, im])


def row(title, cfg, swap, b1, b2, ov, H=360):
    s = T.Stack(cfg)
    out = []
    for use in (False, True):
        s.override = ov if use else {}
        s.cache = {}
        x0, y0, x1, y1 = b1
        c1 = s.compose(swap, crop=(slice(y0, y1), slice(x0, x1)))
        cv2.rectangle(c1, (b2[0] - x0, b2[1] - y0), (b2[2] - x0, b2[3] - y0), (60, 60, 220), 1)
        x0, y0, x1, y1 = b2
        c2 = s.compose(swap, crop=(slice(y0, y1), slice(x0, x1)))
        c2 = cv2.resize(c2, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        f1 = H / c1.shape[0]
        c1 = cv2.resize(c1, None, fx=f1, fy=f1, interpolation=cv2.INTER_AREA if f1 < 1 else cv2.INTER_CUBIC)
        f2 = H / c2.shape[0]
        c2 = cv2.resize(c2, None, fx=f2, fy=f2, interpolation=cv2.INTER_CUBIC) if abs(f2 - 1) > 1e-3 else c2
        tag = 'after' if use else 'before'
        out.append(label(c1, f'{tag} x{f1:.2f} (red box = detail)'))
        out.append(label(c2, f'{tag} detail x{2 * f2:.1f}'))
    sep = np.full((H + 26, 8, 3), 255, np.uint8)
    r = np.hstack([out[0], sep, out[1], np.full((H + 26, 24, 3), 200, np.uint8), out[2], sep, out[3]])
    return label(r, title, 30)


def main():
    a = sys.argv[1:]
    out = a[a.index('--out') + 1] if '--out' in a else 'assets/renders/mock45-2026-12-23/sheet.jpg'
    ov = overrides()
    rows = [row(*r, ov) for r in ROWS]
    W = max(r.shape[1] for r in rows)
    rows = [np.hstack([r, np.full((r.shape[0], W - r.shape[1], 3), 255, np.uint8)]) for r in rows]
    head = label(np.full((10, W, 3), 255, np.uint8), 'MOCK45 edge fixes, 2026-12-23, $0 code only, NOT published (waits for QA). '
                 'Left pair: before (published). Right pair: after (scratch copies). x1 = canvas pixels; x2 = canvas x2.', 34)
    sheet = np.vstack([head] + [np.vstack([r, np.full((10, W, 3), 255, np.uint8)]) for r in rows])
    dst = os.path.join(REPO, out)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    cv2.imwrite(dst, sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(dst, sheet.shape, 'overrides', len(ov))


if __name__ == '__main__':
    main()
