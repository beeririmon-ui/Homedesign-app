"""cush7b.py: FB128 round 7, MB0 d-cushions, after cush7.py: the new d-pillowcases-r behind the cushion moves the pasted
test's plate reference (SHARP 1.10 -> 0.49 for the unchanged qa6 layer, GRAIN 0.72). The finish pass's own fix_sharp and
fix_grain (wheel_fb128_finish.py) are applied to the trimmed layer in the new stack; the alpha may not grow beyond its
current support (RND2 support unchanged). Record: <step>/postfix7b.json.

usage: HD_SCRATCH=... python3 cush7b.py <cfg.json> <step>
"""
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402
import wheel_fb128_finish as FF  # noqa: E402

c = W.load_cfg(sys.argv[1])
sid = sys.argv[2]
d = W.sdir(c, sid)
FF.BAND_SHARP[:] = c['steps'][sid].get('band_sharp', [0.90, 1.10])
ctx = FF.context(c, sid)
L = cv2.cvtColor(cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA).astype(np.float32)
S = cv2.imread(os.path.join(d, 'shadow.png'), cv2.IMREAD_UNCHANGED)
m0 = FF.measure(ctx, L, S)
allow = L[..., 3] > 0
rec = dict(step=sid, tool='scripts/render/fb128_r7/cush7b.py', before={k: m0.get(k) for k in ('sharp', 'grain')})
L, m1 = FF.fix_sharp(ctx, L, S, allow, rec)
L, m2 = FF.fix_grain(ctx, L, S, rec)
L[..., 3] = np.where(allow, L[..., 3], 0)
m3 = FF.measure(ctx, L, S)
rec['after'] = {k: m3.get(k) for k in ('sharp', 'grain')}
out = cv2.cvtColor(np.clip(L + 0.5, 0, 255).astype(np.uint8), cv2.COLOR_RGBA2BGRA)
cv2.imwrite(os.path.join(d, 'layer.png'), out)
json.dump(rec, open(os.path.join(d, 'postfix7b.json'), 'w'), indent=1, default=float)
print(json.dumps(dict(before=rec['before'], after=rec['after']), default=float))
