"""pt8.py: the pasted test (wheel_fb128.stack's per-step run) for one MB0 step, with chosen files swapped in (round 8 checks).
usage: HD_SCRATCH=... python3 pt8.py <step> [step=path/to/dir ...]   (dir holds layer.png + shadow.png)"""
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

sys.path.insert(0, os.path.join(W.REPO, 'assets/renders/tools/finish'))
import pasted_test as PT  # noqa: E402

c = W.load_cfg(os.path.join(W.SCR, 'fb128', 'MB0', 'cfg.json'))
sid = sys.argv[1]
over = dict(a.split('=') for a in sys.argv[2:])
_lay = W.lay
W.lay = lambda c_, k: ((cv2.imread(os.path.join(over[k], 'layer.png'), -1), cv2.imread(os.path.join(over[k], 'shadow.png'), -1))
                       if k in over else _lay(c_, k))
plate = W.canvas_of(c, c['plate'])
st = c['steps'][sid]
steps = []
for k in W.order(c):
    kk = sid if c['steps'][k]['slot'] == st['slot'] else k
    if os.path.exists(os.path.join(W.sdir(c, kk), 'layer.png')):
        steps.append(kk)
ents = [dict(name=k, slot=c['steps'][k]['slot'], product=c['steps'][k].get('product')) for k in steps]
lys = []
for k in steps:
    L, S = W.lay(c, k)
    lys.append((cv2.cvtColor(L, cv2.COLOR_BGRA2RGBA), np.dstack([S] * 3)))
lights = [cv2.cvtColor(cv2.imread(os.path.join(W.sdir(c, k), 'light.png')), cv2.COLOR_BGR2RGB) for k in steps
          if os.path.exists(os.path.join(W.sdir(c, k), 'light.png'))]
r = {x['layer']: x for x in PT.run_test(dict(key=c['frame'], frame_box=c['frame_box'], entries=ents), cv2.cvtColor(plate, cv2.COLOR_BGR2RGB), lys, lights)['rows']}
print(sid, over, W.slim(r[sid]))
