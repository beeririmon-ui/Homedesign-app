"""sheet5.py <frame> <out.jpg>: FB128 round-5 re-QA sheet, only the changed layers (EFF1.2): for each, the lit composite
crop before (the round-4 files in <step>/qa4/, the files QA saw) and after, at x1 and x2, with the swap that shows the option.

usage: HD_SCRATCH=... python3 sheet5.py MB0 assets/renders/fb128-nordic-wheels-2026-12-19/sheet-nordic-MB0-r5.jpg
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import wheel_fb128 as W  # noqa: E402

# step, swap, crop (x0, y0, x1, y1), label
ITEMS = {
    'MB0': [('d-bedding', {}, (120, 1250, 520, 1530), 'R4-1 d-bedding left of the drape: plate skirting and floor over the mattress ghost'),
            ('d-bedding', {}, (640, 1430, 1300, 1530), 'R4-2 d-bedding foot hem: ragged edge, brown specks, pale blob'),
            ('v-bedding-3', {'bedding': 'v-bedding-3'}, (120, 1250, 520, 1530), 'R4-1 v-bedding-3 left of the drape'),
            ('v-bedding-4', {'bedding': 'v-bedding-4'}, (120, 1250, 520, 1530), 'R4-1 v-bedding-4 left of the drape'),
            ('v-bedding-3', {'bedding': 'v-bedding-3'}, (360, 1330, 600, 1500), 'R4-3 v-bedding-3 lower-left drape blotches'),
            ('v-bedding-4', {'bedding': 'v-bedding-4'}, (360, 1330, 600, 1500), 'R4-3 v-bedding-4 lower-left drape blotches'),
            ('v-bedding-3', {'bedding': 'v-bedding-3', 'throw': 'v-throw-2'}, (1420, 900, 1980, 1080), 'R4-4 v-bedding-3 + v-throw-2: band under the pillows'),
            ('v-bedding-4', {'bedding': 'v-bedding-4', 'throw': 'v-throw-2'}, (1420, 900, 1980, 1080), 'R4-4 v-bedding-4 + v-throw-2: band under the pillows'),
            ('v-bedding-3', {'bedding': 'v-bedding-3'}, (1420, 900, 1980, 1080), 'R4-4 v-bedding-3 + d-throw (the band above the throw)')],
    'H0': [('d-storage', {}, (1740, 1380, 2080, 1530), 'R4-5 d-storage: base edge, specks under the base, black speck left'),
           ('v-key-tray-2', {'key-tray': 'v-key-tray-2'}, (1925, 975, 2115, 1030), 'R4-6 v-key-tray-2: top groove, front-face seam')],
}


def comp(c, swap, old):
    lay0 = W.lay
    if old:
        W.lay = lambda c_, s: ((cv2.imread(os.path.join(W.sdir(c_, s), 'qa4', 'layer.png'), -1),
                                cv2.imread(os.path.join(W.sdir(c_, s), 'qa4', 'shadow.png'), -1))
                               if os.path.exists(os.path.join(W.sdir(c_, s), 'qa4', 'layer.png')) else lay0(c_, s))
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
