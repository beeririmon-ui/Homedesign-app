"""pt10.py: the pasted test (as wheel_fb128.stack runs it per step) on one frame's default stack with r10 files swapped in.
usage: HD_SCRATCH=... python3.12 pt10.py <frame> <step>[,<step>...]   (each step's <step>/r10/ replaces its files; the
       rows of every named step are printed, before (qa9: what QA saw in round 9) and after)"""
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

sys.path.insert(0, os.path.join(W.REPO, 'assets/renders/tools/finish'))
import pasted_test as PT  # noqa: E402


def run(fr, r9):
    c = W.load_cfg(os.path.join(W.SCR, 'fb128', fr, 'cfg.json'))
    plate = W.canvas_of(c, c['plate'])
    steps = [k for k in W.order(c) if os.path.exists(os.path.join(W.sdir(c, k), 'layer.png'))]

    def files(k):
        if k in r9:
            return os.path.join(W.sdir(c, k), r9[k])
        return W.sdir(c, k)
    lys, lights = [], []
    for k in steps:
        d = files(k)
        L = cv2.imread(os.path.join(d, 'layer.png'), -1)
        S = cv2.imread(os.path.join(d, 'shadow.png'), -1)
        lys.append((cv2.cvtColor(L, cv2.COLOR_BGRA2RGBA), np.dstack([S] * 3)))
        lp = os.path.join(d, 'light.png')
        if os.path.exists(lp):
            lights.append(cv2.cvtColor(cv2.imread(lp), cv2.COLOR_BGR2RGB))
    ents = [dict(name=k, slot=c['steps'][k]['slot'], product=c['steps'][k].get('product')) for k in steps]
    rows = PT.run_test(dict(key=c['frame'], frame_box=c['frame_box'], entries=ents), cv2.cvtColor(plate, cv2.COLOR_BGR2RGB),
                       lys, lights)['rows']
    return {x['layer']: W.slim(x) for x in rows}


if __name__ == '__main__':
    fr, names = sys.argv[1], sys.argv[2].split(',')
    b, a = run(fr, {n: 'qa9' for n in names}), run(fr, {n: 'r10' for n in names})
    for n in names:
        print(n, 'BEFORE', {k: b[n][k] for k in ('score', 'fails', 'sharp_ratio', 'grain_ratio')})
        print(n, 'AFTER ', {k: a[n][k] for k in ('score', 'fails', 'sharp_ratio', 'grain_ratio')})
