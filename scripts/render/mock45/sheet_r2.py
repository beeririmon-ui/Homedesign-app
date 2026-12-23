"""sheet_r2.py (MOCK45 round 2, $0): the before/after sheet and RND2 of the round-2 code fixes (fix_r2.py), with the
$HD_SCRATCH/mock45b/<repo path> copies in place of the published files. Before = the published files; after = the
scratch copies. One row per change, true x1 crop beside a true x2 detail, before | after (the layout of sheet.py).

RND2 (rnd2_check.py's method): every frame the tour reads that uses one of the copies, every combination of its wheels
against the all-defaults composite of the same file set, 0 px may change outside the union of the swapped regions; and the
default composite before vs after changes only inside the old and new regions of the replaced files.

usage: HD_SCRATCH=... python3 sheet_r2.py [--out assets/renders/mock45-2026-12-23/sheet-r2.jpg] [--rnd2 <json>] [--no-sheet]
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
import tourstack as T  # noqa: E402

REPO = T.REPO
SH.FIX = os.path.join(os.environ['HD_SCRATCH'], 'mock45b')

_R = [
    ('Nordic MB0 curtains (default): left hem, the whole gap filled', 'master.nordic.json', {}, (420, 360), (388, 330)),
    ('Nordic MB0 curtains (default): the hem end, no ledge', 'master.nordic.json', {}, (420, 470), (390, 480)),
    ('Warm-modern D1 curtains (default): chair top', 'dining.warm-modern.json', {}, (520, 870), (470, 860)),
    ('Warm-modern D1 curtains (default): under the table', 'dining.warm-modern.json', {}, (540, 1000), (560, 1030)),
    ('Warm-modern D1 table-runner (default): by the candle holders', 'dining.warm-modern.json', {}, (760, 900), (760, 905)),
    ('Warm-modern D1 table-runner (default): front edge', 'dining.warm-modern.json', {}, (640, 930), (630, 950)),
    ('Warm-modern W0 planter beige (default): fronds', 'work.warm-modern.json', {}, (840, 790), (860, 800)),
    ('Warm-modern W0 planter grey (option)', 'work.warm-modern.json', {'planter': 'planter-cj-cement-ribbed-belly-grey'}, (840, 790), (860, 800)),
    ('Mediterranean M0 wall-decor: middle bottle', 'living-room.mediterranean.json', {}, (2450, 900), (2450, 900)),
    ('Mediterranean M0 olive planter: trunk seam', 'living-room.mediterranean.json', {}, (1010, 1110), (1015, 1130)),
    ('Mediterranean M0 olive planter: pot outline on the wall', 'living-room.mediterranean.json', {}, (1010, 1130), (950, 1150)),
]
ROWS = [(t, c, sw, SH._b(*p, 480, 360), SH._b(*d, 240, 180)) for t, c, sw, p, d in _R]


def rnd2(ov):
    res = {}
    for n in T.tour_configs():
        s = T.Stack(n)
        files = {r['layer'] for r in s.rows} | {r['shadow'] for r in s.rows if r['shadow']}
        for w in s.wheels.values():
            for rows in w['sets'].values():
                files |= {r['layer'] for r in rows} | {r['shadow'] for r in rows if r['shadow']}
        hit = sorted(f for f in files if f in ov)
        if not hit:
            continue
        before = s.compose()
        reg = np.zeros(s.plate.shape[:2], bool)
        for f in hit:
            im = s.rd(f)
            reg |= (im[..., 3] > 0) if im.ndim == 3 else (im < 255)
        s.override = ov
        s.cache = {}
        after = s.compose()
        for f in hit:
            im = s.rd(f)
            reg |= (im[..., 3] > 0) if im.ndim == 3 else (im < 255)
        ch = np.abs(after.astype(int) - before.astype(int)).max(2) > 0
        r2 = s.rnd2()
        res[n] = dict(replaced=[os.path.relpath(f, REPO) for f in hit], rnd2_with_fixes=r2, default_changed_px=int(ch.sum()),
                      default_changed_outside_old_new_regions=int((ch & ~reg).sum()))
        print(n, json.dumps(res[n]), flush=True)
    ok = all(v['rnd2_with_fixes']['changed_outside_union'] == 0 and v['default_changed_outside_old_new_regions'] == 0 for v in res.values())
    return dict(frames=res, all_zero=ok)


def main():
    a = sys.argv[1:]
    out = a[a.index('--out') + 1] if '--out' in a else 'assets/renders/mock45-2026-12-23/sheet-r2.jpg'
    ov = SH.overrides()
    if '--rnd2' in a:
        rep = rnd2(ov)
        json.dump(rep, open(a[a.index('--rnd2') + 1], 'w'), indent=1)
        print('RND2 all zero:', rep['all_zero'])
    if '--no-sheet' in a:
        return
    rows = [SH.row(*r, ov) for r in ROWS]
    W = max(r.shape[1] for r in rows)
    rows = [np.hstack([r, np.full((r.shape[0], W - r.shape[1], 3), 255, np.uint8)]) for r in rows]
    head = SH.label(np.full((10, W, 3), 255, np.uint8), 'MOCK45 round 2 fixes, 2026-12-23, $0 code only, NOT published (waits for QA). '
                    'Left pair: before (published). Right pair: after (scratch copies). x1 = canvas pixels; x2 = canvas x2.', 34)
    sheet = np.vstack([head] + [np.vstack([r, np.full((10, W, 3), 255, np.uint8)]) for r in rows])
    dst = os.path.join(REPO, out)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    cv2.imwrite(dst, sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(dst, sheet.shape, 'overrides', len(ov))


if __name__ == '__main__':
    main()
