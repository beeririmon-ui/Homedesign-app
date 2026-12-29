"""fb150_recolour_step.py <frame-dir> <from step> <to step> L a b ($0): the to-layer is the from-layer (same weave, same fall) in another colour, read off our own accepted edit or the SKU photo."""
import json
import os
import shutil
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_run as F  # noqa: E402
import wheel_fb128 as W  # noqa: E402

n, a, b = sys.argv[1:4]
T = [float(v) for v in sys.argv[4:7]]
c = W.load_cfg(os.path.join(F.scr(), 'fb148', n, 'cfg.json'))
da, db = W.sdir(c, a), W.sdir(c, b)
L = cv2.imread(da + '/layer.png', -1)
q = cv2.cvtColor(L[..., :3].astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
m = L[..., 3] > 200
cur = np.median(q[m], 0)
q[..., 0] = np.clip(q[..., 0] * T[0] / cur[0], 0, 97)
rel = np.clip(q[..., 0] / T[0], .6, 1.0)
for k in (1, 2):
    q[..., k] = T[k] * rel + (q[..., k] - cur[k]) * .25
o = np.clip(cv2.cvtColor(q, cv2.COLOR_LAB2BGR) * 255 + .5, 0, 255).astype(np.uint8)
L2 = np.dstack([o, L[..., 3]])
L2[L2[..., 3] == 0] = 0
cv2.imwrite(db + '/layer.png', L2)
shutil.copy(da + '/shadow.png', db + '/shadow.png')
j = json.load(open(da + '/cut.json'))
j.update(by='fb150_recolour_step.py', recolour=dict(from_step=a, target_lab=T))
json.dump(j, open(db + '/cut.json', 'w'), indent=1)
print(b, 'from', a, cur.round(1), '->', T)
