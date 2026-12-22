"""rnd2_r1b.py: RND2 for the FB-R1 part B fixes (fix_r1b.py), in the repocheck method (plate LANCZOS, shadow multiply, layer
straight alpha in z order, light rows screen x (1 - every alpha)), with the b1 scratch files in place of the published ones.

Per case: (1) every combination of the listed wheels (the overlapping bed group), each against the all-defaults composite of
the SAME file set: 0 px may change outside the union of the swapped regions (option + default: alpha > 0 or shadow < 255);
(2) when a default row's file is replaced: the default composite before vs after changes only inside that file's old/new
region. The unpublished MC MB1 v-bedding-2 is checked as the bedding wheel it would form (d-bedding row + v-bedding-2 b1).

usage: HD_SCRATCH=... python3 rnd2_r1b.py [--out <json>]
"""
from __future__ import annotations

import copy
import itertools
import json
import os
import sys

import cv2
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCR = os.environ['HD_SCRATCH']
N128 = 'assets/renders/master/nordic/fb128-2026-12-19'


def run(man, wheels, over, extra=None):
    mp = os.path.join(REPO, man)
    O = os.path.dirname(mp)
    m = json.load(open(mp))
    if extra:
        m = copy.deepcopy(m)
        m['wheels'].update(extra)
    plate = cv2.resize(cv2.imread(os.path.join(REPO, m['plate'])), tuple(m['canvas']), interpolation=cv2.INTER_LANCZOS4)
    cache = {}

    def rd(p, use_over):
        p = over.get(p, p) if use_over else p
        k = p
        if k not in cache:
            cache[k] = cv2.imread(p if os.path.isabs(p) else os.path.join(O, p), -1)
            if cache[k] is None:
                raise SystemExit('missing ' + p)
        return cache[k]
    lights = [rd(x['file'], False).astype(np.float64) / 255 for x in m.get('light', [])]

    def comp(sw, uo):
        o = plate.astype(np.float64)
        A = np.zeros(o.shape[:2])
        for r in sorted(m['layers'], key=lambda r: r['z']):
            L, S = sw.get(r['slot'], (r['layer'], r['shadow']))
            S, L = rd(S, uo), rd(L, uo)
            o = o * (S[..., None] / 255.0)
            a = L[..., 3:4] / 255.0
            o = L[..., :3] * a + o * (1 - a)
            A = np.maximum(A, a[..., 0])
        if lights:
            Sc = np.zeros(o.shape)
            for li in lights:
                Sc = 1 - (1 - Sc) * (1 - li)
            o = 255 - (255 - o) * (1 - Sc * (1 - A)[..., None])
        return np.clip(o + 0.5, 0, 255).astype(np.uint8)
    reg = lambda s, uo: (rd(s['layer'], uo)[..., 3] > 0) | (rd(s['shadow'], uo) < 255)
    base = comp({}, True)
    W = m['wheels']
    bad = n = 0
    for combo in itertools.product(*[list(W[s]['sets'].values()) for s in wheels]):
        sw = {s: (st['layer'], st['shadow']) for s, st in zip(wheels, combo)}
        im = comp(sw, True)
        ch = np.abs(im.astype(int) - base.astype(int)).max(2) > 0
        uni = np.zeros(ch.shape, bool)
        for s, st in zip(wheels, combo):
            if not st['default']:
                uni |= reg(st, True) | reg(W[s]['sets'][W[s]['default']], True)
        bad += int((ch & ~uni).sum())
        n += 1
    res = dict(manifest=man, wheels=wheels, combos=n, changed_outside_union=bad)
    rows = [r for r in m['layers'] if r['layer'] in over or r['shadow'] in over]
    if rows:
        b0 = comp({}, False)
        ch = np.abs(b0.astype(int) - base.astype(int)).max(2) > 0
        uni = np.zeros(ch.shape, bool)
        for r in rows:
            uni |= reg(r, True) | reg(r, False)
        res['default_rows_replaced'] = [r['step'] for r in rows]
        res['defaults_changed_px'] = int(ch.sum())
        res['defaults_outside_own_region'] = int((ch & ~uni).sum())
    print(json.dumps(res))
    return res


def main():
    b1 = lambda *p: os.path.join(SCR, *p, 'b1')
    M0 = json.load(open(os.path.join(REPO, N128, 'manifest-wheels-fb128-MB0.json')))
    M1 = json.load(open(os.path.join(REPO, N128, 'manifest-wheels-fb128-MB1.json')))
    over = {}

    def put(m, slot, key, d):
        e = m['wheels'][slot]['sets'][key]
        over[e['layer']] = os.path.join(d, 'layer.png')
        over[e['shadow']] = os.path.join(d, 'shadow.png')
    o0 = {}
    over = o0
    put(M0, 'throw', 'throw-cj-waffle-blanket-200x230-beige', b1('fb128/MB0/d-throw'))
    put(M0, 'throw', 'throw-cj-waffle-blanket-200x230-light-grey', b1('fb128/MB0/v-throw-5'))
    o1 = {}
    over = o1
    for k, e in M1['wheels']['bedding']['sets'].items():
        put(M1, 'bedding', k, b1('fb128/MB1', e['step']))
    KB = 'assets/renders/boy/nordic/fb130-2026-12-20/manifest-wheels-fb130-K-boy.json'
    kb = json.load(open(os.path.join(REPO, KB)))
    tr = next(r for r in kb['layers'] if r['slot'] == 'toys')
    ok = {tr['layer']: os.path.join(b1('fb130/boy/K-boy', tr['step']), 'layer.png'),
          tr['shadow']: os.path.join(b1('fb130/boy/K-boy', tr['step']), 'shadow.png')}
    MC = 'assets/renders/master/modern-country/fb130-2026-12-20/manifest-wheels-fb130-r3-MB1.json'
    mc = json.load(open(os.path.join(REPO, MC)))
    dr = next(r for r in mc['layers'] if r['slot'] == 'bedding')
    vb = b1('fb130/master-mc/MB1/v-bedding-2')
    extra = {'bedding': dict(slot='bedding', default=dr['product'], sets={
        dr['product']: dict(layer=dr['layer'], shadow=dr['shadow'], default=True),
        'v-bedding-2': dict(layer=os.path.join(vb, 'layer.png'), shadow=os.path.join(vb, 'shadow.png'), default=False)})}
    out = dict(
        nordic_MB0_bed_group=run(f'{N128}/manifest-wheels-fb128-MB0.json', ['throw', 'bedding', 'pillowcases'], o0),
        nordic_MB1_bed_group=run(f'{N128}/manifest-wheels-fb128-MB1.json', ['bedding', 'throw', 'pillowcases'], o1),
        K_boy_all=run(KB, list(kb['wheels']), ok),
        mc_MB1_bed_group=run(MC, ['bedding', 'pillowcases'], {}, extra),
    )
    if '--out' in sys.argv:
        json.dump(out, open(sys.argv[sys.argv.index('--out') + 1], 'w'), indent=1)
    return out


if __name__ == '__main__':
    main()
