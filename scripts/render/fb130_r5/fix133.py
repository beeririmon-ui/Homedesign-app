"""fix133.py: FB130 round 5, part B: the QA round-4 fix list in code ($0), replayable from the cfg. Extends
scripts/render/fb130_r4/fix132.py (same registry) with:

  seam_restore  a fill's boundary on clean textile blended back into that textile, with its own folds in phase (R4-K1).
                Inside json.box, where the layer differs from json.clean_from (<step>/<dir>/layer.png: the state before the
                fill, clean in this box at x >= json.x_clean) the colour is
                  x >= json.x_clean: the clean textile itself (its own folds and stripes, so they meet the textile beyond
                                     the box in phase, and no box edge is left);
                  json.x_fade <= x < json.x_clean: a crossfade (smoothstep, x_fade -> x_clean) from the fill to the clean
                                     textile carried leftwards along its fold direction (json.slope: dy per px moving left,
                                     measured by a structure tensor on the clean duvet), sampled at column x_clean, so the
                                     folds run on in phase and fade into the fill;
                  x < json.x_fade:   the fill, unchanged.
                The alpha is kept (the back edge QA passed); a clean pixel under alpha < 255 in the clean source takes the first
                opaque clean pixel below it; the shadow is unchanged. json.blur px on the crossfade band only (the layer's
                defocus there)
usage: HD_SCRATCH=... python3 fix133.py r5 <cfg> <step,...> (qa4 + cfg post_r5)  |  one <cfg> <step> <fix> '<json>'
"""
from __future__ import annotations

import json
import os
import shutil
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
for sub in ('fb130', 'fb130_r2', 'fb130_r3', 'fb130_r4'):
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), sub))
import wheel_fb128 as W  # noqa: E402
import post130 as P  # noqa: E402
import fix130 as F0  # noqa: E402
import fix131 as F1  # noqa: E402
import fix132 as F2  # noqa: E402


def seam_restore(c, sid, J, cut=True):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    C = cv2.imread(os.path.join(d, J['clean_from'], 'layer.png'), cv2.IMREAD_UNCHANGED)
    x0, y0, x1, y1 = J['box']
    xc, xf, k = J['x_clean'], J['x_fade'], float(J['slope'])
    a = L[..., 3]
    ch = np.abs(L.astype(int) - C.astype(int)).max(2) > 0
    out = L[..., :3].astype(np.float32).copy()
    cv = C[..., 3] == 255

    def clean_at(y, x):           # the clean source at (y, x), or the first opaque clean pixel below it
        y = int(round(y))
        for yy in range(max(y, 0), min(y + 12, C.shape[0])):
            if cv[yy, x]:
                return C[yy, x, :3].astype(np.float32)
        return None
    band = np.zeros(a.shape, bool)
    n_rest = n_fade = 0
    for y in range(y0, y1):
        for x in range(x0, x1):
            if a[y, x] == 0 or not ch[y, x]:
                continue
            if x >= xc:
                v = clean_at(y, x)
                if v is not None:
                    out[y, x] = v
                    n_rest += 1
            elif x >= xf:
                v = clean_at(y - (xc - x) * k, xc)
                if v is not None:
                    t = (x - xf) / float(xc - xf)
                    w = t * t * (3 - 2 * t)
                    out[y, x] = out[y, x] * (1 - w) + v * w
                    band[y, x] = True
                    n_fade += 1
    o8 = np.clip(out + 0.5, 0, 255).astype(np.uint8)
    if J.get('blur'):
        bl = cv2.GaussianBlur(o8, (0, 0), J['blur'])
        o8[band] = bl[band]
    L[..., :3] = o8
    F0._save(d, L, S, cut)
    F0._upd_cut(d, L, S)
    P.record(d, dict(fix='seam_restore', opts=J, restored_px=n_rest, crossfade_px=n_fade))
    print(sid, 'seam_restore restored', n_rest, 'crossfade', n_fade)


def replay_r5(c, sid):
    """round 5: start from <step>/qa4/ (the round-4 files QA saw) and apply the cfg 'post_r5' list in order"""
    d = W.sdir(c, sid)
    for fn in os.listdir(os.path.join(d, 'qa4')):
        p = os.path.join(d, 'qa4', fn)
        if os.path.isfile(p):
            shutil.copy2(p, os.path.join(d, fn))
    for name, J in c['steps'][sid].get('post_r5', []):
        F0.REG[name](c, sid, J)


NEW = {'seam_restore': seam_restore}


def main():
    F0.registry()
    F0.REG.update(F1.NEW)
    F0.REG.update(F2.NEW)
    F0.REG.update(NEW)
    P.FIX.update(F1.NEW)
    P.FIX.update(F2.NEW)
    P.FIX.update(NEW)
    cmd, cfgp = sys.argv[1], sys.argv[2]
    c = W.load_cfg(cfgp)
    if cmd == 'r5':
        for sid in sys.argv[3].split(','):
            replay_r5(c, sid)
    elif cmd == 'one':
        F0.REG[sys.argv[4]](c, sys.argv[3], json.loads(sys.argv[5]))


if __name__ == '__main__':
    main()
