"""sheet4.py <frame> <out.jpg>: FB128 round-4 re-QA sheet, only the changed layers (EFF1.2): for each, the lit composite
crop before (the round-3 files in <step>/qa3/) and after, at x1 and x2, with the swap that shows the option.

usage: HD_SCRATCH=... python3 sheet4.py MB0 assets/renders/fb128-nordic-wheels-2026-12-19/sheet-nordic-MB0-r4.jpg
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import wheel_fb128 as W  # noqa: E402

# step, swap, crop (x0, y0, x1, y1), label
ITEMS = {
    'MB0': [('d-bedding', {}, (120, 1000, 720, 1530), 'd-bedding left: trimmed to bed + duvet, blotch, speck'),
            ('d-bedding', {}, (2050, 1000, 2550, 1530), 'd-bedding right'),
            ('v-bedding-3', {'bedding': 'v-bedding-3'}, (2050, 1000, 2550, 1530), 'v-bedding-3 right: grey box, white blob, strip'),
            ('v-bedding-4', {'bedding': 'v-bedding-4'}, (2050, 1000, 2550, 1530), 'v-bedding-4 right'),
            ('v-bedding-3', {'bedding': 'v-bedding-3'}, (120, 1000, 720, 1530), 'v-bedding-3 left'),
            ('v-throw-2', {'throw': 'v-throw-2'}, (1600, 960, 2100, 1200), 'v-throw-2 top fold notch'),
            ('d-pillowcases', {}, (1400, 780, 1980, 1060), 'd-pillowcases notch, box, grey box (+ d-cushions shadow)'),
            ('d-bedwall-r', {}, (560, 430, 860, 660), 'd-bedwall-r left: the right sconce mirrored here'),
            ('d-bedwall-r', {}, (1860, 430, 2160, 660), 'd-bedwall-r right (source, unchanged)'),
            ('v-jar-r', {'nightstand-vase': 'v-jar-r'}, (540, 780, 760, 1010), 'v-jar-r: tapered, round shoulders, true black')],
    'MB1': [('d-candles', {}, (1780, 760, 2040, 940), 'd-candles: left holder restored'),
            ('d-rug', {}, (850, 1280, 1450, 1530), 'd-rug: rug under the bed in shadow, no black wedge')],
    'H0': [('d-storage', {}, (1650, 1200, 2200, 1530), 'd-storage: contact shadow, rim, base wedge'),
           ('v-key-tray-2', {'key-tray': 'v-key-tray-2'}, (1900, 950, 2140, 1045), 'v-key-tray-2: base cleaned')],
}


def comp(c, swap, old):
    lay0 = W.lay
    if old:
        W.lay = lambda c_, s: ((cv2.imread(os.path.join(W.sdir(c_, s), 'qa3', 'layer.png'), -1),
                                cv2.imread(os.path.join(W.sdir(c_, s), 'qa3', 'shadow.png'), -1))
                               if os.path.exists(os.path.join(W.sdir(c_, s), 'qa3', 'layer.png')) else lay0(c_, s))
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
