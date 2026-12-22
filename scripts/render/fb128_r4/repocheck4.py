"""repocheck4.py: RND2 from the repo files only (room-wheel 6), for the FB128 manifest-wheels with light rows.

Composes the plate, then each row (shadow multiply, layer straight alpha) in z order, then the light rows
(screen x (1 - max alpha of every row)), as the site does. For every combination of every wheel in the manifest:
0 px may change outside the union of the swapped regions (option + default: alpha > 0 or shadow < 255).
Also: every published file is byte-identical to its scratch file (the file QA saw), when HD_SCRATCH is set.

usage: [HD_SCRATCH=...] python3 repocheck4.py MB0 MB1 H0
"""
import hashlib
import itertools
import json
import os
import sys

import cv2
import numpy as np

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
O = R + '/assets/renders/master/nordic/fb128-2026-12-19'
SCR = os.environ.get('HD_SCRATCH')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
bad_all = 0
for fr in sys.argv[1:]:
    m = json.load(open(f'{O}/manifest-wheels-fb128-{fr}.json'))
    plate = cv2.imread(R + '/' + m['plate'])
    plate = cv2.resize(plate, tuple(m['canvas']), interpolation=cv2.INTER_LANCZOS4)
    cache = {}

    def rd(p):
        if p not in cache:
            cache[p] = cv2.imread(f'{O}/{p}', -1)
            if cache[p] is None:
                raise SystemExit('missing ' + p)
        return cache[p]
    lights = [rd(x['file']).astype(np.float64) / 255.0 for x in m.get('light', [])]

    def comp(sw):
        o = plate.astype(np.float64)
        A = np.zeros(o.shape[:2])
        for row in sorted(m['layers'], key=lambda r: r['z']):
            L, S = row['layer'], row['shadow']
            if row['slot'] in sw:
                L, S = sw[row['slot']]
            S, L = rd(S), rd(L)
            o = o * (S[..., None] / 255.)
            a = L[..., 3:4] / 255.
            o = L[..., :3] * a + o * (1 - a)
            A = np.maximum(A, a[..., 0])
        if lights:
            Sc = np.zeros(o.shape)
            for li in lights:
                Sc = 1 - (1 - Sc) * (1 - li)
            Sc = Sc * (1 - A)[..., None]
            o = 255 - (255 - o) * (1 - Sc)
        return np.clip(o + .5, 0, 255).astype(np.uint8)
    base = comp({})
    reg = lambda s: (rd(s['layer'])[..., 3] > 0) | (rd(s['shadow']) < 255)
    Wh = m['wheels']
    bad = n = 0
    slots = list(Wh)
    for combo in itertools.product(*[list(Wh[s]['sets'].values()) for s in slots]):
        sw = {s: (st['layer'], st['shadow']) for s, st in zip(slots, combo)}
        im = comp(sw)
        ch = np.abs(im.astype(int) - base.astype(int)).max(2) > 0
        uni = np.zeros(ch.shape, bool)
        for s, st in zip(slots, combo):
            if not st['default']:
                uni |= reg(st) | reg(Wh[s]['sets'][Wh[s]['default']])
        bad += int((ch & ~uni).sum())
        n += 1
    same = 'not checked (no HD_SCRATCH)'
    if SCR:
        diff = []
        seen = {(r['step'], r['layer'], r['shadow']) for r in m['layers']}
        for w in Wh.values():
            seen |= {(s['step'], s['layer'], s['shadow']) for s in w['sets'].values()}
        for step, L, S in seen:
            d = f'{SCR}/fb128/{fr}/{step}'
            for rel, fn in ((L, 'layer.png'), (S, 'shadow.png')):
                if sha(f'{O}/{rel}') != sha(f'{d}/{fn}'):
                    diff.append(rel)
        for x in m.get('light', []):
            if sha(f'{O}/{x["file"]}') != sha(f'{SCR}/fb128/{fr}/{x["step"]}/light.png'):
                diff.append(x['file'])
        same = 'all identical to scratch' if not diff else f'DIFFERENT: {diff}'
    print(fr, 'rows', len(m['layers']), 'lights', len(lights), 'wheels', slots, 'combos', n, 'changed outside union', bad, '|', same)
    bad_all += bad
sys.exit(1 if bad_all else 0)
