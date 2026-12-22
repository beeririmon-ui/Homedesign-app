"""rnd2_8.py: FB128 round 8, RND2 on all 54 MB0 bed combinations: 3 beddings x 3 pillowcase states (d-pillowcases-r,
v-pillowcases-2r, none) x cushions (d-cushions, none) x 3 throws, with the light rows (lit), against the default composite:
0 px may change outside the union of the bed-textile regions (every step of bedding, pillowcases, cushions, throw).
Set A = the files as published / QA-passed; set B = the round-8 fixes (<step>/r8/) for d-pillowcases-r and v-bedding-4.
Writes a crop per combo (x1 box 760-1960 x 680-1010) to <out>/ for the eye check.

usage: HD_SCRATCH=... python3 rnd2_8.py A|B <outdir>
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

tag, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
c = W.load_cfg(os.path.join(W.SCR, 'fb128', 'MB0', 'cfg.json'))
R8 = {'d-pillowcases-r', 'v-bedding-4'} if tag == 'B' else set()
_lay = W.lay
cache = {}


def lay(c_, sid):
    if sid not in cache:
        if sid in R8:
            d = os.path.join(W.sdir(c_, sid), 'r8')
            cache[sid] = (cv2.imread(os.path.join(d, 'layer.png'), -1), cv2.imread(os.path.join(d, 'shadow.png'), -1))
        else:
            cache[sid] = _lay(c_, sid)
    return cache[sid]


W.lay = lay
G = {'bedding': ['d-bedding', 'v-bedding-3', 'v-bedding-4'], 'pillowcases': ['d-pillowcases-r', 'v-pillowcases-2r', 'none'],
     'cushions': ['d-cushions', 'none'], 'throw': ['d-throw', 'v-throw-2', 'v-throw-5']}
uni = np.zeros(c['canvas'][::-1], bool)
for s, steps in G.items():
    for k in steps:
        if k != 'none':
            L, S = lay(c, k)
            uni |= (L[..., 3] > 0) | (S < 255)
base = W.lit(c, W.all_defaults(c))
res = []
for combo in itertools.product(*G.values()):
    sw = dict(zip(G, combo))
    im = W.lit(c, W.all_defaults(c, swap=sw), swap=sw)
    ch = np.abs(im.astype(int) - base.astype(int)).max(2) > 0
    n = int((ch & ~uni).sum())
    res.append(dict(combo=list(combo), changed_outside_union=n))
    cv2.imwrite(os.path.join(out, 'c_' + '_'.join(combo) + '.jpg'), im[680:1010, 760:1960], [cv2.IMWRITE_JPEG_QUALITY, 92])
summary = dict(set=tag, combos=len(res), all_zero=all(r['changed_outside_union'] == 0 for r in res),
               nonzero=[r for r in res if r['changed_outside_union']], r8_files=sorted(R8))
json.dump(dict(summary, rows=res), open(os.path.join(out, 'rnd2_8.json'), 'w'), indent=1)
print(json.dumps(summary))
