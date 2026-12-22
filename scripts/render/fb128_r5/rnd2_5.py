"""rnd2_5.py: FB128 round 5, RND2 for the changed layers against the files QA saw (<step>/qa4/): the new region (alpha > 0 or
shadow < 255) must lie inside the round-4 region, so every option still changes only its own slot region and every combination
the round-4 gates covered stays 0 outside the union. Also prints how many pixels changed, inside the old region.

usage: HD_SCRATCH=... python3 rnd2_5.py MB0:d-bedding,v-bedding-3,v-bedding-4 H0:d-storage,v-key-tray-2
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import wheel_fb128 as W  # noqa: E402

bad = 0
for arg in sys.argv[1:]:
    fr, steps = arg.split(':')
    c = W.load_cfg(os.path.join(W.SCR, 'fb128', fr, 'cfg.json'))
    for sid in steps.split(','):
        d = W.sdir(c, sid)
        L, S = cv2.imread(f'{d}/layer.png', -1), cv2.imread(f'{d}/shadow.png', -1)
        Lq, Sq = cv2.imread(f'{d}/qa4/layer.png', -1), cv2.imread(f'{d}/qa4/shadow.png', -1)
        new = (L[..., 3] > 0) | (S < 255)
        old = (Lq[..., 3] > 0) | (Sq < 255)
        out = int((new & ~old).sum())
        # what the composite sees: alpha, shadow, and the RGB where either alpha is > 0 (RGB under alpha 0 is not drawn)
        vis = (L[..., 3] > 0) | (Lq[..., 3] > 0)
        ch = (L[..., 3] != Lq[..., 3]) | (S != Sq) | ((np.abs(L[..., :3].astype(int) - Lq[..., :3].astype(int)).max(2) > 0) & vis)
        print(fr, sid, 'outside the round-4 region', out, '| changed px', int(ch.sum()), 'all inside' if not (ch & ~old).any() else 'CHANGED OUTSIDE')
        bad += out + int((ch & ~old).sum())
sys.exit(1 if bad else 0)
