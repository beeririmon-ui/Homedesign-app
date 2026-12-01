"""glow.py <stem>: proposal 3.7 #10 (C): 'opaque body, the glow at the openings in code, no wash on the wall'. The cube's underside
(seen from just below) is painted as the lit opening: a 3 px stone rim kept along the front edges, inside it a soft warm 2700 K glow.
Edits out/<stem>.png in place (keeps out/<stem>-preglow.png). 0 tokens."""
import sys, json, numpy as np, cv2
from PIL import Image
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import ST  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
D = _o.path.join(ST, 'out'); stem = sys.argv[1]
rgb = np.asarray(Image.open(f'{D}/pre/{stem}-preglow.png').convert('RGB')).astype(np.float32) / 255
A = np.asarray(Image.open(f'{D}/{stem}-alpha.png')).astype(np.float32) / 255
Lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2Lab); L = Lab[..., 0]
Lb = cv2.GaussianBlur(L, (0, 0), 3); m = A > 0.5; H, W = m.shape
yb = np.full(W, -1); yf = np.full(W, -1.0)
for x in range(W):
    c = np.where(m[:, x])[0]
    if not len(c): continue
    yb[x] = c.max()
    for y in range(yb[x] - 3, max(yb[x] - 80, 0), -1):
        if Lb[y, x] > 66: yf[x] = y; break
xs = np.where(yf > 0)[0]; x0, x1 = xs.min(), xs.max()
# the face edge: two straight lines meeting at the corner (the highest point of the edge), fitted robustly
cx = xs[np.argmin(cv2.blur(yf[xs].astype(np.float32)[None], (31, 1))[0])]
def fit(sel):
    xx, yy = xs[sel], yf[xs][sel]
    for _ in range(3):
        p = np.polyfit(xx, yy, 1); r = yy - np.polyval(p, xx); k = np.abs(r) < max(2.0, 2 * np.std(r)); xx, yy = xx[k], yy[k]
    return p
pl, pr = fit((xs > x0 + 8) & (xs < cx - 8)), fit((xs > cx + 8) & (xs < x1 - 8))
xx = np.arange(W); edge = np.where(xx <= cx, np.polyval(pl, xx), np.polyval(pr, xx))
yy = np.mgrid[0:H, 0:W][0]
under = m & (yy > edge[None, :] + 0.5) & (xx[None, :] >= x0) & (xx[None, :] <= x1)
# distance into the opening from its boundary; the rim (<= 3 px) stays stone, the glow ramps in over 6 px
d = cv2.distanceTransform(under.astype(np.uint8), cv2.DIST_L2, 5)
w = np.clip((d - 3) / 6, 0, 1) * A
depth = np.clip(d / max(d.max(), 1), 0, 1)
G = np.zeros_like(Lab); G[..., 0] = 84 + 10 * depth; G[..., 1] = 5 - 1.5 * depth; G[..., 2] = 30 - 6 * depth
N = Lab * (1 - w[..., None]) + G * w[..., None]
out = np.clip(cv2.cvtColor(N.astype(np.float32), cv2.COLOR_Lab2RGB), 0, 1)
Image.fromarray(np.rint(out * 255).astype(np.uint8)).save(f'{D}/{stem}.png', optimize=True)
rec = dict(glow='bottom opening lit in code (2700 K, L* 84-94), 3 px stone rim kept; no wash on the wall', px=int((w > 0.5).sum()),
           corner_x=int(cx), lines=[[round(float(v), 4) for v in pl], [round(float(v), 4) for v in pr]])
json.dump(rec, open(f'{D}/{stem}-glow.json', 'w')); print(rec)
