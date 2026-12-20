"""sheet6.py <frame> <out.jpg>: FB128 round-6 re-QA sheet, only the changed box (EFF1.2, R5-1): v-bedding-3 and v-bedding-4,
each with every throw, the lit composite crop before (the round-5 files QA saw, <step>/qa5/) and after, at x1 and x2.

usage: HD_SCRATCH=... python3 sheet6.py MB0 assets/renders/fb128-nordic-wheels-2026-12-19/sheet-nordic-MB0-r6.jpg
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import wheel_fb128 as W  # noqa: E402

# step, swap, crop (x0, y0, x1, y1), label: the R5-1 box with every throw
BOX = (360, 1330, 600, 1500)
ITEMS = {
    'MB0': [(b, {'bedding': b, 'throw': t}, BOX, f'R5-1 {b} + {t}: the R4-3 blotch box (400-536 x 1362-1482)')
            for b in ('v-bedding-3', 'v-bedding-4') for t in ('d-throw', 'v-throw-2', 'v-throw-5')],
}
BEFORE = 'qa5'   # the round-5 files QA saw (saved before the round-6 change)


def comp(c, swap, old):
    lay0 = W.lay
    if old:
        W.lay = lambda c_, s: ((cv2.imread(os.path.join(W.sdir(c_, s), BEFORE, 'layer.png'), -1),
                                cv2.imread(os.path.join(W.sdir(c_, s), BEFORE, 'shadow.png'), -1))
                               if os.path.exists(os.path.join(W.sdir(c_, s), BEFORE, 'layer.png')) else lay0(c_, s))
    try:
        return W.lit(c, W.all_defaults(c, swap), swap)
    finally:
        W.lay = lay0


def main():
    fr, out = sys.argv[1], sys.argv[2]
    c = W.load_cfg(os.path.join(W.SCR, 'fb128', fr, 'cfg.json'))
    rows = []
    cache = {}
    for sid, swap, (x0, y0, x1, y1), label in ITEMS[fr]:
        tiles = []
        for old in (True, False):
            k = (tuple(sorted(swap.items())), old)
            if k not in cache:
                cache[k] = comp(c, swap, old)
            cr = cache[k][y0:y1, x0:x1]
            tiles.append(cr)
            tiles.append(cv2.resize(cr[cr.shape[0] // 4: cr.shape[0] * 3 // 4, cr.shape[1] // 4: cr.shape[1] * 3 // 4], (cr.shape[1], cr.shape[0]),
                                    interpolation=cv2.INTER_CUBIC))
        h = 300
        tiles = [cv2.resize(t, (int(t.shape[1] * h / t.shape[0]), h), interpolation=cv2.INTER_AREA) for t in tiles]
        row = np.hstack(tiles)
        bar = np.full((28, row.shape[1], 3), 255, np.uint8)
        cv2.putText(bar, f'{label}   |  before x1  |  before x2  |  after x1  |  after x2', (6, 20), 0, 0.55, (0, 0, 0), 1, cv2.LINE_AA)
        rows.append(np.vstack([bar, row]))
    wmax = max(r.shape[1] for r in rows)
    rows = [np.pad(r, ((0, 0), (0, wmax - r.shape[1]), (0, 0)), constant_values=255) for r in rows]
    sheet = np.vstack(rows)
    if sheet.shape[1] > 4000:
        sheet = cv2.resize(sheet, (4000, int(sheet.shape[0] * 4000 / sheet.shape[1])), interpolation=cv2.INTER_AREA)
    cv2.imwrite(out, sheet, [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(out, sheet.shape)


if __name__ == '__main__':
    main()
