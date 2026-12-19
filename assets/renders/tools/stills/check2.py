"""check2.py <slot> <sku.jpg> <sel> [out_dir]: the 2.1 checks on out/<slot>.png (+ -mask.png, raw matte for the edge):
backdrop, halo by side (ring 4-40 px vs the far field), edge (alpha 10-90% width), circle (product r<=0.46, shadow end <0.48),
fill, centre, the raw-border edge (MOCK39: dL* across the raw frame's border <= 1.0, studio.RAW_EDGE_MAX) and the backdrop's
steepest step, and the main colour dE00 against the SKU photo (raw and exposure-matched). sel: all | dark | leather | brown"""
import json, sys, os
import numpy as np, cv2
from PIL import Image
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import CODE as _CODE, ST  # noqa: E402
sys.path.insert(0, _o.path.join(_CODE, 'assets/renders/wheel-studio/warm-modern/tools'))
from common import de00, main_colour, to_lin, to_srgb  # noqa
sys.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
import studio as _studio  # noqa: E402  (MOCK39: the raw-border and backdrop edge checks)
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
D = ST
slot, skuf, sel = sys.argv[1], sys.argv[2], sys.argv[3]
lab = lambda rgb: cv2.cvtColor(np.clip(rgb, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab)
o = np.asarray(Image.open(f'{D}/out/{slot}.png').convert('RGB')).astype(np.float32) / 255
m = np.asarray(Image.open(f'{D}/out/{slot}-mask.png')) > 127
L = lab(o); N = o.shape[0]
dist = cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5)
far = dist > 120
fieldL = float(np.median(L[..., 0][far]))
ring = (dist >= 4) & (dist <= 40)
yy, xx = np.mgrid[0:N, 0:N]
ys, xs = np.nonzero(m); cy, cx = (ys.min() + ys.max()) / 2, (xs.min() + xs.max()) / 2
ang = np.degrees(np.arctan2(yy - cy, xx - cx))           # 0 = right, 90 = down
sides = {'up': (ang > -135) & (ang < -45), 'left': (ang > 135) | (ang < -135), 'right': (ang > -45) & (ang < 45), 'down': (ang >= 45) & (ang <= 135)}
halo = {k: dict(dL_p50=round(float(np.median(L[..., 0][ring & v]) - fieldL), 2), dL_p99=round(float(np.percentile(L[..., 0][ring & v], 99) - fieldL), 2)) for k, v in sides.items() if (ring & v).sum() > 50}
lighter = int(((L[..., 0] > fieldL + 1.0) & ring).sum())
# circle
r = np.hypot(yy - N / 2, xx - N / 2) / N
prod_rmax = float(r[m].max())
Lb = cv2.GaussianBlur(L[..., 0], (0, 0), 4)
shadow = (~m) & (Lb < fieldL - 1.0) & (dist > 2)
sh_rmax = float(r[shadow].max()) if shadow.any() else 0.0
sh_p999 = float(np.percentile(r[shadow], 99.9)) if shadow.sum() > 100 else sh_rmax
# edge: alpha 10-90% band width from the post's matte warp, if saved
edge = None
ap = f'{D}/out/{slot}-alpha.png'
if os.path.exists(ap):
    A = np.asarray(Image.open(ap)).astype(np.float32) / 255
    band = ((A > 0.1) & (A < 0.9)).sum(); per = cv2.findContours(((A > 0.5) * 255).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0]
    P = sum(cv2.arcLength(c, True) for c in per)
    edge = round(float(band / max(P, 1)), 2)
# MOCK39: a hard edge on the backdrop or its shadow: across the raw frame's border (its footprint, -frame.png, saved by
# studio.from_raw), and the steepest L* step anywhere off the product (no footprint needed)
fp = f'{D}/out/{slot}-frame.png'
raw_edge = _studio.raw_edge(o, np.asarray(Image.open(fp)).astype(np.float32) / 255, m) if os.path.exists(fp) else None
bd_edge = _studio.backdrop_edge(o, m)
# colour
s = np.asarray(Image.open(skuf).convert('RGB')).astype(np.float32) / 255
Ls = lab(s)
bg = (Ls[..., 0] > 93) & (np.hypot(Ls[..., 1], Ls[..., 2]) < 6)
ms = ~bg
ms = cv2.morphologyEx(ms.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
n, lb, st, _ = cv2.connectedComponentsWithStats(ms, 8)
keep = np.zeros(ms.shape, bool)
for i in range(1, n):
    if st[i, cv2.CC_STAT_AREA] > 0.01 * ms.size:
        keep |= lb == i
me = cv2.erode(m.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
ks = cv2.erode(keep.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
def pick(Lx, mx):
    if sel == 'tan':
        return mx & (np.hypot(Lx[..., 1], Lx[..., 2]) > 14)
    if sel == 'stone':
        return mx & (Lx[..., 0] < 82) & (Lx[..., 0] > 40)
    if sel == 'dark':
        return mx & (Lx[..., 0] < 50)
    if sel == 'leather':
        return mx & (Lx[..., 1] > 8) & (Lx[..., 2] > 15) & (Lx[..., 0] > 25)
    if sel == 'brown':
        return mx & (Lx[..., 1] > 4) & (Lx[..., 2] > 10) & (Lx[..., 0] > 25) & (Lx[..., 0] < 62)
    if sel.startswith('box:'):
        b = [float(v) for v in sel[4:].split(',')]; h, w = mx.shape; bx = np.zeros_like(mx)
        bx[int(b[1] * h):int(b[3] * h), int(b[0] * w):int(b[2] * w)] = True
        return mx & bx
    return mx
if sel.startswith('hex:'):
    hx, sub = (sel[4:].split(':') + ['all'])[:2]
    sel = sub
    sr = pick(L, me); c_o = main_colour(L, sr)
    c_s = cv2.cvtColor(np.float32([[[int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)]]]), cv2.COLOR_RGB2Lab)[0, 0]; ss = np.zeros(1, bool)
elif sel.startswith('boxc:'):
    b = [float(v) for v in sel[5:].split(',')]; h, w = Ls.shape[:2]; bx = np.zeros(Ls.shape[:2], bool)
    bx[int(b[1] * h):int(b[3] * h), int(b[0] * w):int(b[2] * w)] = True
    ss = bx & (np.hypot(Ls[..., 1], Ls[..., 2]) > 12) & (Ls[..., 0] < 88); sr = me
    c_o, c_s = main_colour(L, sr), main_colour(Ls, ss)
else:
    sr, ss = pick(L, me), pick(Ls, ks if not sel.startswith('box:') else np.ones_like(ks))
    c_o, c_s = main_colour(L, sr), main_colour(Ls, ss)
lin = lambda c: to_lin(cv2.cvtColor(np.float32(c)[None, None], cv2.COLOR_Lab2RGB)[0, 0])
Yo, Ys = float(lin(c_o) @ [0.2126, 0.7152, 0.0722]), float(lin(c_s) @ [0.2126, 0.7152, 0.0722])
k = Yo / max(Ys, 1e-6)
c_sk = cv2.cvtColor(np.float32(np.clip(to_srgb(lin(c_s) * k), 0, 1))[None, None], cv2.COLOR_RGB2Lab)[0, 0]
rec = dict(slot=slot, backdrop_lab=[round(float(v), 2) for v in np.median(L[far], 0)], halo_by_side=halo, ring_px_lighter_1L=lighter,
           product_rmax=round(prod_rmax, 3), shadow_rmax_p999=round(sh_p999, 3), edge_10_90_px=edge, raw_edge=raw_edge, backdrop_edge=bd_edge,
           fill=round(float(max(xs.max() - xs.min(), ys.max() - ys.min()) / N), 3), centre=[round(cx / N, 3), round(cy / N, 3)],
           render_lab=[round(float(v), 1) for v in c_o], sku_lab=[round(float(v), 1) for v in c_s], de00=round(de00(c_o, c_s), 2),
           de00_exposure_matched=round(de00(c_o, c_sk), 2), exposure_k=round(k, 3), px=[int(sr.sum()), int(ss.sum())])
json.dump(rec, open(f'{D}/out/{slot}-check.json', 'w'), indent=1)
print(json.dumps(rec))
