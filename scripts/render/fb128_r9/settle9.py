"""settle9.py <frame> <step,...>: after post9.py, the r9 layer's SHARP and GRAIN brought back into the pasted-test bands with
wheel_fb128_finish's own fixes (as fb128_r3/settle.py), on <step>/r9/. The alpha stays inside the r9 support (+2 px; +4 px
for a blur) AND inside the qa8 region (alpha > 0 or shadow < 255) plus post9's own alpha (its growth is recorded in
post9.json), so the settle never grows the footprint. Starts from
r9/layer.pre.png (post9's output, kept the first time) so it re-runs; writes r9/layer.png and r9/settle9.json.
usage: HD_SCRATCH=... python3.12 settle9.py <frame> <step,...> [band=0.90,1.10] [only=changed]"""
import json
import os
import shutil
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402
import wheel_fb128_finish as FN  # noqa: E402

fr, steps = sys.argv[1], sys.argv[2].split(',')
band = [0.90, 1.10]
only_changed = 'only=changed' in sys.argv     # keep the settled pixels only where post9 changed the layer (+2 px)
for x in sys.argv[3:]:
    if x.startswith('band='):
        band = [float(v) for v in x[5:].split(',')]
c = W.load_cfg(os.path.join(W.SCR, 'fb128', fr, 'cfg.json'))
_lay = W.lay
for sid in steps:
    d = W.sdir(c, sid)
    r9 = os.path.join(d, 'r9')
    pre = os.path.join(r9, 'layer.pre.png')
    if not os.path.exists(pre):
        shutil.copy2(os.path.join(r9, 'layer.png'), pre)
    W.lay = lambda c_, k, _s=sid, _r=r9: ((cv2.imread(pre, -1), cv2.imread(os.path.join(_r, 'shadow.png'), -1)) if k == _s
                                         else _lay(c_, k))
    FN.MAX_BLUR[0] = 3.0
    FN.BAND_SHARP[:] = band
    L = cv2.cvtColor(cv2.imread(pre, -1), cv2.COLOR_BGRA2RGBA).astype(np.float32)
    S = cv2.imread(os.path.join(r9, 'shadow.png'), -1)
    L8 = cv2.imread(os.path.join(d, 'qa8', 'layer.png'), -1)
    S8 = cv2.imread(os.path.join(d, 'qa8', 'shadow.png'), -1)
    oldreg = (L8[..., 3] > 0) | (S8 < 255) | (cv2.imread(pre, -1)[..., 3] > 0)   # + post9's own (recorded) growth
    ctx = FN.context(c, sid)
    sup = (L[..., 3] > 0).astype(np.uint8)
    allow = (cv2.dilate(sup, np.ones((5, 5), np.uint8)) > 0) & oldreg
    allow_b = (cv2.dilate(sup, np.ones((9, 9), np.uint8)) > 0) & oldreg
    m0 = FN.measure(ctx, L, S)
    rec = dict(step=sid, frame=fr, tool='scripts/render/fb128_r9/settle9.py', band_sharp=band,
               before=dict(sharp=m0.get('sharp'), grain=m0.get('grain'), p05=m0.get('p05')))
    L, _ = FN.fix_sharp(ctx, L, S, allow, rec, allow_b)
    L, _ = FN.fix_grain(ctx, L, S, rec)
    m = FN.measure(ctx, L, S)
    if not c['steps'][sid].get('true_black') and m.get('p05') is not None and m['p05'] < ctx['bp'] - 1.5:
        b = ctx['bp'] - 0.8
        L, n = FN.toe(L, b, b + 20.0)
        rec['black_toe'] = n
        m = FN.measure(ctx, L, S)
    out = np.dstack([np.clip(L[..., :3] + 0.5, 0, 255), np.clip(L[..., 3] + 0.5, 0, 255)]).astype(np.uint8)
    out[..., 3][~oldreg] = 0
    if only_changed:
        P8 = cv2.cvtColor(cv2.imread(pre, -1), cv2.COLOR_BGRA2RGBA)
        ch = np.abs(P8.astype(int) - cv2.cvtColor(L8, cv2.COLOR_BGRA2RGBA).astype(int)).max(2) > 0
        ch = cv2.dilate(ch.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        out = np.where(ch[..., None], out, P8)
        m = FN.measure(ctx, out.astype(np.float32), S)
        rec['only_changed_px'] = int(ch.sum())
    rec['after'] = dict(sharp=m.get('sharp'), grain=m.get('grain'), p05=m.get('p05'))
    cv2.imwrite(os.path.join(r9, 'layer.png'), cv2.cvtColor(out, cv2.COLOR_RGBA2BGRA))
    json.dump(rec, open(os.path.join(r9, 'settle9.json'), 'w'), indent=1, default=float)
    print(sid, json.dumps({k: rec.get(k) for k in ('before', 'sharp', 'grain', 'after')}, default=float)[:600])
    W.lay = _lay
