"""fb148_fixpub.py: the code repair ($0) of one published FB128 layer of nordic H0, written as new files (the FB128 files stay).
storage-boxes: a binary, stepped alpha -> a smooth one; its straight floating floor shadow -> a contact shadow on the base curve.
bench-cushion is NOT repaired here: the FB128 edit drew it deeper than the seat (its front corner would hang ~38 px over the bench edge)
and the cut zone ended at y 1344, so a straight line was left; the pixels under it do not exist. It needs a new edit."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_edge as ED  # noqa: E402
import fb148_cut as FC  # noqa: E402
import wheel_fb128 as W  # noqa: E402

N = 'nordic-hall-H0'
c = FC.load(N, 'd-basket')


def rd(s, k):
    d = W.sdir(c, s)
    p = os.path.join(d, k + '.fb128.png')
    if not os.path.exists(p):
        cv2.imwrite(p, cv2.imread(os.path.join(d, k + '.png'), -1))
    return cv2.imread(p, -1)


def wr(s, L, S):
    d = W.sdir(c, s)
    cv2.imwrite(os.path.join(d, 'layer.png'), L)
    cv2.imwrite(os.path.join(d, 'shadow.png'), S)
    ys, xs = np.nonzero(L[..., 3] > 127)
    j = dict(alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int((S < 255).sum()),
             bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], by='fb148_fixpub.py', edge_gates=ED.gates(c['steps'][s]['slot'], L, S))
    json.dump(j, open(os.path.join(d, 'cut.json'), 'w'), indent=1)
    print(s, j['bbox_px'], j['edge_gates'])


L, S = rd('pub-storage-boxes', 'layer'), rd('pub-storage-boxes', 'shadow')
L = ED.smooth_alpha(L, 3.5, 0.62)
y1 = np.nonzero(L[..., 3] > 127)[0].max()
S = S.copy()
S[y1 - 45:] = 255
S = cv2.GaussianBlur(S, (0, 0), 3)
S = ED.contact_shadow(L, S)
wr('pub-storage-boxes', L, S)

L, S = rd('pub-bench-cushion', 'layer'), rd('pub-bench-cushion', 'shadow')
wr('pub-bench-cushion', L, S)        # unchanged: see the note at the top
