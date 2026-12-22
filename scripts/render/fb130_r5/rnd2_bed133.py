"""rnd2_bed133.py: RND2 on the K-girl bed group in every combination (FB130 round 5, R4-K1 re-check), from the scratch layers.

For bedding (d-bedding, v-bedding-2) x pillow on/off x bunny on/off x cushion on/off (16 states), over the plate and every
other default row: the stack with v-bedding-2 against the same stack with d-bedding may change only inside the union of the
two bedding regions (alpha > 0 or shadow < 255); and each state's stack against the same state built from <step>/<before>/
may change only inside json box (the fix). Prints per state; exit 1 on any pixel outside.

usage: HD_SCRATCH=... python3 rnd2_bed133.py <cfg.json> <before dir, e.g. qa4> <x0,y0,x1,y1 fix box>
"""
import itertools
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

c = W.load_cfg(sys.argv[1])
before = sys.argv[2]
fx0, fy0, fx1, fy1 = [int(v) for v in sys.argv[3].split(',')]
plate = W.canvas_of(c, c['plate']).astype(np.float64)
cache = {}


def lay(k, sub):
    key = (k, sub)
    if key not in cache:
        d = os.path.join(W.sdir(c, k), sub) if sub else W.sdir(c, k)
        L = cv2.imread(os.path.join(d, 'layer.png'), -1)
        S = cv2.imread(os.path.join(d, 'shadow.png'), -1)
        if S.ndim == 3:
            S = S[..., 0]
        cache[key] = (L, S)
    return cache[key]


def comp(bed, skip, sub_for):
    o = plate.copy()
    for k in W.order(c):
        st = c['steps'][k]
        if st['kind'] != 'default' or st.get('dropped') or k in skip:
            continue
        kk = bed if st['slot'] == 'bedding' else k
        L, S = lay(kk, sub_for.get(kk))
        o = o * (S[..., None] / 255.)
        a = L[..., 3:4] / 255.
        o = L[..., :3] * a + o * (1 - a)
    return np.clip(o + .5, 0, 255).astype(np.uint8)


def reg(k):
    L, S = lay(k, None)
    return (L[..., 3] > 0) | (S < 255)


uni = reg('d-bedding') | reg('v-bedding-2')
box = np.zeros(uni.shape, bool)
box[fy0:fy1, fx0:fx1] = True
bad = 0
rows = []
for pil, toy, cus in itertools.product((True, False), repeat=3):
    skip = [k for k, on in (('d-pillow', pil), ('d-toy', toy), ('d-cushion', cus)) if not on]
    A = comp('v-bedding-2', skip, {})
    D = comp('d-bedding', skip, {})
    out_u = int(((np.abs(A.astype(int) - D.astype(int)).max(2) > 0) & ~uni).sum())
    for bed in ('d-bedding', 'v-bedding-2'):
        now = A if bed == 'v-bedding-2' else D
        was = comp(bed, skip, {k: before for k in c['steps']})
        ch = np.abs(now.astype(int) - was.astype(int)).max(2) > 0
        out_b = int((ch & ~box).sum())
        bad += out_u + out_b
        rows.append(dict(bed=bed, pillow=pil, bunny=toy, cushion=cus, rnd2_outside_union=out_u,
                         changed_vs_before=int(ch.sum()), changed_outside_fix_box=out_b))
        print(f'{bed:12s} pillow {pil!s:5} bunny {toy!s:5} cushion {cus!s:5} | RND2 outside union {out_u} | vs {before}: '
              f'changed {int(ch.sum())}, outside the fix box {out_b}')
print(json.dumps(dict(states=len(rows), worst=max(r['rnd2_outside_union'] + r['changed_outside_fix_box'] for r in rows))))
sys.exit(1 if bad else 0)
