"""sheet_reg1b.py (REG1FIX second tries, $0): the before/after sheet at true x1 and x2 and RND2 of fix_reg1b.py, with the
$HD_SCRATCH/reg1fix2/<repo path> copies in place of the published files (the layout and the RND2 method of sheet_reg1.py).
Before = the published files (with the -r1f files published 2026-12-23); after = the reg1fix2 scratch copies.

usage: HD_SCRATCH=... python3 scripts/render/mock45/sheet_reg1b.py [--out assets/renders/reg1fix-2026-12-23/sheet-r2.jpg] [--rnd2 <json>]
"""
from __future__ import annotations

import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sheet as SH  # noqa: E402
import sheet_r2 as S2  # noqa: E402
import tourstack as T  # noqa: E402

REPO = T.REPO
SH.FIX = os.path.join(os.environ['HD_SCRATCH'], 'reg1fix2')
BP = 'bench-pad-aliexpress-linen-look-flat-cushion-130x35x3'
_R = [
    ('B1 MC kitchen D1 bench pad (default): own pixels only, soft knee', 'dining.modern-country.json', {}, (1450, 1080), (1560, 1070)),
    ('B1 MC kitchen D1 bench pad (option 3-light-grey), from the new default', 'dining.modern-country.json', {'bench-pad': BP + '-3-light-grey'}, (1450, 1080), (1560, 1070)),
    ('B1 MC kitchen D1 bench pad (option 2-beige), from the new default', 'dining.modern-country.json', {'bench-pad': BP + '-2-beige'}, (1450, 1080), (1560, 1070)),
    ('B1 MC kitchen D2 bench pad (default): the back edge by the cabinet', 'dining-d2.modern-country.json', {}, (330, 1220), (460, 1135)),
    ('B2 M0-MC waffle throw: the old-bowl footprint, both ends', 'living-room.modern-country.json', {}, (1300, 1210), (1300, 1205)),
    ('B3 M0-MC floor lamp: alpha tight to the shade, plain wall', 'living-room.modern-country.json', {}, (410, 720), (400, 690)),
    ('B3 M0-MC floor lamp: the base and the neck', 'living-room.modern-country.json', {}, (415, 1300), (415, 1345)),
    ('B4 M0-MC armchair: the block x 2205-2240 and the y 998 top', 'living-room.modern-country.json', {}, (2300, 1010), (2230, 990)),
    ('B4 M0-MC armchair: the notch at x ~2410', 'living-room.modern-country.json', {}, (2300, 1010), (2420, 1110)),
]
ROWS = [(t, c, sw, SH._b(*p, 480, 360), SH._b(*d, 240, 180)) for t, c, sw, p, d in _R]


def main():
    a = sys.argv[1:]
    out = a[a.index('--out') + 1] if '--out' in a else 'assets/renders/reg1fix-2026-12-23/sheet-r2.jpg'
    ov = SH.overrides()
    if '--rnd2' in a:
        rep = S2.rnd2(ov)
        json.dump(rep, open(a[a.index('--rnd2') + 1], 'w'), indent=1)
        print('RND2 all zero:', rep['all_zero'])
    rows = [SH.row(*r, ov) for r in ROWS]
    W = max(r.shape[1] for r in rows)
    rows = [np.hstack([r, np.full((r.shape[0], W - r.shape[1], 3), 255, np.uint8)]) for r in rows]
    head = SH.label(np.full((10, W, 3), 255, np.uint8), 'REG1FIX second tries, 2026-12-23, $0 code only, NOT published (waits for QA). '
                    'Left pair: before (published). Right pair: after (scratch copies). x1 = canvas pixels; detail = canvas x2.', 34)
    sheet = np.vstack([head] + [np.vstack([r, np.full((10, W, 3), 255, np.uint8)]) for r in rows])
    dst = os.path.join(REPO, out)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    cv2.imwrite(dst, sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(dst, sheet.shape, 'overrides', len(ov))


if __name__ == '__main__':
    main()
