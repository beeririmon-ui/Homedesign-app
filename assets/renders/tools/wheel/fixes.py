"""fixes.py <name> '<json>': recorded code fixes on an option layer: toe (lift L* below t to the plate's p0.5 b) and shadow_cap (darkening
beyond d px of the product capped at c)"""
import sys, json, numpy as np, cv2
from PIL import Image
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import WR  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
W = WR + '/'
name, J = sys.argv[1], json.loads(sys.argv[2])
m = json.load(open(W + f'send/{name}.json')); room = m['room']
lp = W + f'rooms/{room}/opt/{name}-layer.png'; sp = W + f'rooms/{room}/opt/{name}-shadow.png'
L = np.asarray(Image.open(lp).convert('RGBA')).copy(); a = L[..., 3] > 0
rec = {}
if 'toe' in J:
    t, b = J['toe']
    lab = cv2.cvtColor(L[..., :3].astype(np.float32) / 255, cv2.COLOR_RGB2LAB); Lc = lab[..., 0]
    sel = a & (Lc < t)
    lab[..., 0] = np.where(sel, b + (Lc / t) * (t - b), Lc)
    L[..., :3] = np.where(a[..., None], np.clip(np.rint(cv2.cvtColor(lab, cv2.COLOR_LAB2RGB) * 255), 0, 255).astype(np.uint8), L[..., :3])
    Image.fromarray(L, 'RGBA').save(lp)
    rec['black_toe'] = dict(rule=f'L* < {t} mapped to {b} + L*/{t} x {t - b} (the plate p0.5)', px=int(sel.sum()))
if 'shadow_cap' in J:
    dpx, c = J['shadow_cap']
    S = np.asarray(Image.open(sp).convert('RGB')).astype(np.float32)
    d = cv2.distanceTransform((~(L[..., 3] > 5)).astype(np.uint8), cv2.DIST_L2, 5)[..., None]
    dark = 1 - S / 255
    cap = np.where(d > dpx, np.minimum(dark, c), dark)
    ramp = np.clip((d - (dpx - 4)) / 4, 0, 1)
    dark2 = dark * (1 - ramp) + cap * ramp
    Image.fromarray(np.clip(np.rint((1 - dark2) * 255), 0, 255).astype(np.uint8)).save(sp)
    rec['shadow_cap'] = f'darkening beyond {dpx} px of the product capped at {c}'
m['cut'].setdefault('code_fixes', {}).update(rec)
json.dump(m, open(W + f'send/{name}.json', 'w'), indent=1)
print(json.dumps(rec))
