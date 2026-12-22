"""pix10.py: pixcheck (x1 and a x3 enlargement, room-wheel 6) on each <step>/r10/layer.png, as wheel_fb128.pixcheck does.
usage: HD_SCRATCH=... python3.12 pix10.py <frame>:<step> [...]   (writes r10/pix1.png, r10/pix3.png, r10/pix10.json)"""
import json
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

for arg in sys.argv[1:]:
    fr, st = arg.split(':')
    c = W.load_cfg(os.path.join(W.SCR, 'fb128', fr, 'cfg.json'))
    card = c['steps'][st]['product']
    d = os.path.join(W.sdir(c, st), 'r10')
    L = cv2.imread(os.path.join(d, 'layer.png'), -1)
    ys, xs = np.nonzero(L[..., 3] > 127)
    y0, y1, x0, x1 = max(ys.min() - 8, 0), ys.max() + 8, max(xs.min() - 8, 0), xs.max() + 8
    sub = L[y0:y1, x0:x1]
    p1, p3 = os.path.join(d, 'pix1.png'), os.path.join(d, 'pix3.png')
    cv2.imwrite(p1, sub)
    cv2.imwrite(p3, cv2.resize(sub, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC))
    res = {}
    for tag, p in (('x1', p1), ('x3', p3)):
        o = subprocess.run(['python3.12', '-I', os.path.join(W.REPO, 'assets/renders/tools/stills/pixcheck.py'), p, card],
                           capture_output=True, text=True, timeout=600, env=dict(os.environ))
        j = json.loads(o.stdout.strip().splitlines()[-1])
        res[tag] = j.get('verdict')
        res[tag + '_detail'] = {k: j.get(k) for k in ('worst', 'inliers', 'ncc', 'photos') if k in j}
    json.dump(res, open(os.path.join(d, 'pix10.json'), 'w'), indent=1)
    print(fr, st, res['x1'], res['x3'])
