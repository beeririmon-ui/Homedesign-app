"""sheet_r2.py: the FB-R1 part B review sheet: assets/renders/halo-sweep-2026-12-20/sheet-r2.jpg.
One row per fixed state: before | after at x1 (the defect in context) and before | after at x2 (on the defect), composited in
the repocheck method from the published files (before) and the <step>/b1/ scratch files (after; fix_r1b.py).

usage: HD_SCRATCH=... python3 sheet_r2.py
"""
from __future__ import annotations

import json
import os

import cv2
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCR = os.environ['HD_SCRATCH']
OUT = os.path.join(REPO, 'assets/renders/halo-sweep-2026-12-20/sheet-r2.jpg')
N128 = 'assets/renders/master/nordic/fb128-2026-12-19'
H = 300   # row height (px)


class St:
    def __init__(s, man):
        s.O = os.path.dirname(os.path.join(REPO, man))
        s.m = json.load(open(os.path.join(REPO, man)))
        s.plate = cv2.resize(cv2.imread(os.path.join(REPO, s.m['plate'])), tuple(s.m['canvas']), interpolation=cv2.INTER_LANCZOS4)

    def rd(s, p):
        return cv2.imread(p if os.path.isabs(p) else os.path.join(s.O, p), -1)

    def comp(s, sw):
        o = s.plate.astype(np.float64)
        A = np.zeros(o.shape[:2])
        for r in sorted(s.m['layers'], key=lambda r: r['z']):
            L, S = sw.get(r['slot'], (r['layer'], r['shadow']))
            L, S = s.rd(L), s.rd(S)
            o = o * (S[..., None] / 255.0)
            a = L[..., 3:4] / 255.0
            o = L[..., :3] * a + o * (1 - a)
            A = np.maximum(A, a[..., 0])
        ls = [s.rd(x['file']).astype(np.float64) / 255 for x in s.m.get('light', [])]
        if ls:
            Sc = np.zeros(o.shape)
            for li in ls:
                Sc = 1 - (1 - Sc) * (1 - li)
            o = 255 - (255 - o) * (1 - Sc * (1 - A)[..., None])
        return np.clip(o + 0.5, 0, 255).astype(np.uint8)


def tile(im, box, k):
    x0, y0, x1, y1 = box
    c = cv2.resize(im[y0:y1, x0:x1], None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    s = H / c.shape[0]
    return cv2.resize(c, (int(c.shape[1] * s), H), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)


def label(t, w=330):
    im = np.full((H, w, 3), 245, np.uint8)
    for i, line in enumerate(t.split('\n')):
        cv2.putText(im, line, (10, 30 + 26 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (30, 30, 30), 1, cv2.LINE_AA)
    return im


def main():
    b1 = lambda *p: (os.path.join(SCR, *p, 'b1', 'layer.png'), os.path.join(SCR, *p, 'b1', 'shadow.png'))
    rows = []
    m0 = St(f'{N128}/manifest-wheels-fb128-MB0.json')
    th, bd = m0.m['wheels']['throw']['sets'], m0.m['wheels']['bedding']['sets']
    for key, step, bkey, tag in [
            ('throw-cj-waffle-blanket-200x230-beige', 'd-throw', 'bedding-cj-washed-linen-natural-set', 'DEFAULT, linen bedding'),
            ('throw-cj-waffle-blanket-200x230-beige', 'd-throw', 'bedding-cj-plain-linen-flat-sheet-raw-jute-260x280', 'DEFAULT, jute sheet'),
            ('throw-cj-waffle-blanket-200x230-light-grey', 'v-throw-5', 'bedding-cj-washed-linen-natural-set', 'option, linen bedding'),
            ('throw-cj-waffle-blanket-200x230-light-grey', 'v-throw-5', 'bedding-cj-cotton-linen-gauze-cover-natural-220x240', 'option, gauze bedding')]:
        e, b = th[key], bd[bkey]
        bef = m0.comp({'throw': (e['layer'], e['shadow']), 'bedding': (b['layer'], b['shadow'])})
        aft = m0.comp({'throw': b1('fb128/MB0', step), 'bedding': (b['layer'], b['shadow'])})
        rows.append((f'nordic MB0 throw\n{key[22:]}\n{tag}\nwhite duvet rim past\nthe top edge', bef, aft,
                     (1780, 900, 2300, 1200), (1990, 1010, 2160, 1110)))
    kb = St('assets/renders/boy/nordic/fb130-2026-12-20/manifest-wheels-fb130-K-boy.json')
    tr = next(r for r in kb.m['layers'] if r['slot'] == 'toys')
    rows.append(('K-boy toy-cars (DEFAULT)\ndashed contact line ->\none soft contact shadow', kb.comp({}),
                 kb.comp({'toys': b1('fb130/boy/K-boy', tr['step'])}), (1880, 780, 2300, 1010), (1970, 880, 2215, 955)))
    m1 = St(f'{N128}/manifest-wheels-fb128-MB1.json')
    for key, e in m1.m['wheels']['bedding']['sets'].items():
        rows.append((f'nordic MB1 bedding\n{key[12:40]}\n{"DEFAULT" if e["default"] else "option"}\nstraight cut at y 1392\n-> hem + feather',
                     m1.comp({'bedding': (e['layer'], e['shadow'])}), m1.comp({'bedding': b1('fb128/MB1', e['step'])}),
                     (760, 1150, 1460, 1440), (960, 1320, 1260, 1410)))
    mc = St('assets/renders/master/modern-country/fb130-2026-12-20/manifest-wheels-fb130-r3-MB1.json')
    vb = os.path.join(SCR, 'fb130/master-mc/MB1/v-bedding-2')
    rows.append(('modern-country MB1\nv-bedding-2 (gauze)\nunpublished, r3 -> b1\nfoot-corner patch seams',
                 mc.comp({'bedding': (os.path.join(vb, 'r3/layer.png'), os.path.join(vb, 'r3/shadow.png'))}),
                 mc.comp({'bedding': b1('fb130/master-mc/MB1/v-bedding-2')}), (700, 900, 1400, 1350), (920, 1030, 1200, 1300)))
    out = []
    for t, bef, aft, bx1, bx2 in rows:
        parts = [label(t), tile(bef, bx1, 1), tile(aft, bx1, 1), np.full((H, 12, 3), 255, np.uint8), tile(bef, bx2, 2), tile(aft, bx2, 2)]
        sep = np.full((H, 4, 3), 255, np.uint8)
        r = np.hstack([x for p in parts for x in (p, sep)])
        out.append(r)
    w = max(r.shape[1] for r in out)
    out = [np.hstack([r, np.full((H, w - r.shape[1], 3), 255, np.uint8)]) for r in out]
    head = np.full((44, w, 3), 255, np.uint8)
    cv2.putText(head, 'FB-R1 part B ($0, not published, waits for re-QA): per row  label | before x1 | after x1 || before x2 | after x2',
                (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 1, cv2.LINE_AA)
    sheet = np.vstack([head] + [x for r in out for x in (r, np.full((6, w, 3), 255, np.uint8))])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    cv2.imwrite(OUT, sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(OUT, sheet.shape)


if __name__ == '__main__':
    main()
