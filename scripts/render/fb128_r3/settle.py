"""settle.py <frame> <step,...>: after the round-3 code fixes (postfix.py, g1fix.py, ...), the layer's SHARP and GRAIN brought
back into the pasted-test bands with wheel_fb128_finish's own fixes (no BLACK toe for a cfg 'true_black' step, no edge kill:
the fixes above already chose the alpha). The alpha stays inside the fixed layer's own support (+2 px; 4 px for a blur).
Writes layer.png in place and settle.json."""
import sys, os, json, cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCR = os.environ['HD_SCRATCH']  # the FB128 scratch (images stay out of the repo)
import wheel_fb128 as W
import wheel_fb128_finish as FN

fr, steps = sys.argv[1], sys.argv[2].split(',')
c = W.load_cfg(f'{SCR}/fb128/{fr}/cfg.json')
for sid in steps:
    st = c['steps'][sid]
    d = W.sdir(c, sid)
    FN.MAX_BLUR[0] = float(st.get('max_blur', 3.0))
    FN.BAND_SHARP[:] = st.get('band_sharp', [0.90, 1.10])
    L = cv2.cvtColor(cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA).astype(np.float32)
    S = cv2.imread(os.path.join(d, 'shadow.png'), cv2.IMREAD_UNCHANGED)
    ctx = FN.context(c, sid)
    sup = (L[..., 3] > 0).astype(np.uint8)
    allow = cv2.dilate(sup, np.ones((5, 5), np.uint8)) > 0
    allow_b = cv2.dilate(sup, np.ones((9, 9), np.uint8)) > 0
    m0 = FN.measure(ctx, L, S)
    rec = dict(step=sid, before=dict(sharp=m0.get('sharp'), grain=m0.get('grain'), p05=m0.get('p05')))
    L, _ = FN.fix_sharp(ctx, L, S, allow, rec, allow_b)
    L, _ = FN.fix_grain(ctx, L, S, rec)
    m = FN.measure(ctx, L, S)
    if not st.get('true_black') and m.get('p05') is not None and m['p05'] < ctx['bp'] - 1.5:
        b = ctx['bp'] - 0.8
        L, n = FN.toe(L, b, b + 20.0)
        rec['black_toe'] = n
        m = FN.measure(ctx, L, S)
    out = np.dstack([np.clip(L[..., :3] + 0.5, 0, 255), np.clip(L[..., 3] + 0.5, 0, 255)]).astype(np.uint8)
    if os.environ.get('EDGE'):   # the finish's own EDGE / SHADOW fix (carried background inside the edge), once
        out, S = FN.edge_shadow_fix(ctx, out, S, rec)
        cv2.imwrite(os.path.join(d, 'shadow.png'), S)
        m = FN.measure(ctx, out.astype(np.float32), S)
    rec['after'] = dict(sharp=m.get('sharp'), grain=m.get('grain'), p05=m.get('p05'))
    cv2.imwrite(os.path.join(d, 'layer.png'), cv2.cvtColor(out, cv2.COLOR_RGBA2BGRA))
    json.dump(rec, open(os.path.join(d, 'settle.json'), 'w'), indent=1, default=float)
    print(sid, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in rec['before'].items()}, '->',
          {k: (round(v, 3) if isinstance(v, float) else v) for k, v in rec['after'].items()}, flush=True)
