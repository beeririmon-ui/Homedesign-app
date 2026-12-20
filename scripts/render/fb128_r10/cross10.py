"""cross10.py: FB128 round 10 B, the MB0 lamp and basket fixes (no wheel, so rnd2_10's combinations do not cross them)
crossed with every bedding x throw option, light rows on: for each combination, the stack with the r10 files against the
stack with the qa9 files; 0 px may change outside the union of the two files' regions (alpha > 0, shadow < 255, light row).
usage: HD_SCRATCH=... python3.12 cross10.py [out.json]"""
import itertools
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

c = W.load_cfg(os.path.join(W.SCR, 'fb128', 'MB0', 'cfg.json'))
FIX = ('d-right', 'd-magazine')
_lay = W.lay
state = {}


def lay(c_, sid):
    d = _sdir(c_, sid)
    if sid in FIX or sid == 'd-trinket-r':
        d = os.path.join(d, state.get(sid, 'qa9'))
    return cv2.imread(os.path.join(d, 'layer.png'), -1), cv2.imread(os.path.join(d, 'shadow.png'), -1)


W.lay = lay
_sdir = W.sdir


def sdir(c_, sid):                       # lit() reads light.png from sdir
    d = _sdir(c_, sid)
    return os.path.join(d, state.get(sid, 'qa9')) if sid in FIX else d


uni = np.zeros(c['canvas'][::-1], bool)
for s in FIX:
    for sub in ('qa9', 'r10'):
        d = os.path.join(_sdir(c, s), sub)
        uni |= (cv2.imread(os.path.join(d, 'layer.png'), -1)[..., 3] > 0) | (cv2.imread(os.path.join(d, 'shadow.png'), -1) < 255)
        lp = os.path.join(d, 'light.png')
        if os.path.exists(lp):
            uni |= cv2.imread(lp).max(2) > 0
res = []
for bed, thr in itertools.product(['d-bedding', 'v-bedding-3', 'v-bedding-4'], ['d-throw', 'v-throw-2', 'v-throw-5']):
    swap = {k: v for k, v in (('bedding', bed), ('throw', thr)) if not v.startswith('d-')}
    ims = []
    for sub in ('qa9', 'r10'):
        state.clear()
        state.update({s: sub for s in FIX})
        W.sdir = sdir
        im = W.lit(c, W.all_defaults(c, swap=swap), swap=swap)
        W.sdir = _sdir
        ims.append(im)
    ch = np.abs(ims[0].astype(int) - ims[1].astype(int)).max(2) > 0
    res.append(dict(bedding=bed, throw=thr, changed_px=int(ch.sum()), outside_union=int((ch & ~uni).sum())))
    print(res[-1])
out = dict(n=len(res), total_outside=sum(r['outside_union'] for r in res), combos=res)
print(json.dumps({k: out[k] for k in ('n', 'total_outside')}))
if len(sys.argv) > 1:
    json.dump(out, open(sys.argv[1], 'w'), indent=1)
