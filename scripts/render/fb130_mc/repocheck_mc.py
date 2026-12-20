"""repocheck_mc.py: RND2 from the repo files only (room-wheel 6) for the FB130 modern-country master review manifests
(assets/renders/master/modern-country/fb130-2026-12-20/manifest-wheels-fb130-<MB0|MB1>.json); repocheck132.py's method.

Composes the plate (LANCZOS to the canvas), then each row (shadow multiply, layer straight alpha) in z order, then any light
rows. For every combination of every wheel in the manifest: 0 px may change outside the union of the swapped regions
(option + default: alpha > 0 or shadow < 255). With HD_SCRATCH set, every published file is byte-identical to its scratch
twin ($HD_SCRATCH/fb130/master-mc/<frame>/<step>/<scratch>/, scratch='qa1' = the files QA saw). With HD_REPOCHECK_OUT set,
the default composite is written there as repo-<frame>.png. Exit 1 if any pixel changes outside a union.

usage: [HD_SCRATCH=...] python3 repocheck_mc.py [--r2|--r3|--r4] MB0 MB1
  --r2: check the round-2 additions manifests (manifest-wheels-fb130-r2-<frame>.json, publish_mc_r2.py) instead
  --r3: check the round-3 manifests (manifest-wheels-fb130-r3-<frame>.json, publish_mc_r3.py) instead
  --r4: check the round-4 manifest (manifest-wheels-fb130-r4-MB1.json, scripts/render/halo_sweep/publish_b1.py) instead
"""
import hashlib
import itertools
import json
import os
import sys

import cv2
import numpy as np

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ROOM_DIR = {'MB0': 'master-mc/MB0', 'MB1': 'master-mc/MB1'}
SCR = os.environ.get('HD_SCRATCH')
OUTDIR = os.environ.get('HD_REPOCHECK_OUT')  # optional: write the default composite there
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
bad_all = 0
TAG = 'r4-' if '--r4' in sys.argv else 'r3-' if '--r3' in sys.argv else 'r2-' if '--r2' in sys.argv else ''
for fr in [a for a in sys.argv[1:] if not a.startswith('--')]:
    O = f'{R}/assets/renders/master/modern-country/fb130-2026-12-20'
    m = json.load(open(f'{O}/manifest-wheels-fb130-{TAG}{fr}.json'))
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
        seen = {(r['step'], r['layer'], r['shadow'], r.get('scratch')) for r in m['layers']}
        for w in Wh.values():
            seen |= {(s['step'], s['layer'], s['shadow'], s.get('scratch')) for s in w['sets'].values()}
        for step, L, S, twin in seen:
            d = f'{SCR}/fb130/{ROOM_DIR[fr]}/{step}/' + (twin or 'qa1')
            for rel, fn in ((L, 'layer.png'), (S, 'shadow.png')):
                if sha(f'{O}/{rel}') != sha(f'{d}/{fn}'):
                    diff.append(rel)
        for x in m.get('light', []):
            if sha(f'{O}/{x["file"]}') != sha(f'{SCR}/fb130/{ROOM_DIR[fr]}/{x["step"]}/' + (x.get('scratch') or 'qa1') + '/light.png'):
                diff.append(x['file'])
        same = 'all identical to the QA-seen scratch' if not diff else f'DIFFERENT: {diff}'
    if OUTDIR:
        cv2.imwrite(f'{OUTDIR}/repo-{fr}.png', base)
    print(fr, 'rows', len(m['layers']), 'lights', len(lights), 'wheels', slots, 'combos', n, 'changed outside union', bad, '|', same)
    bad_all += bad
sys.exit(1 if bad_all else 0)
