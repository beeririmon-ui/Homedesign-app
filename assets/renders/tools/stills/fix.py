"""fix.py <slot>: the colour fixes in code (0 tokens), on out/<slot>.png, product pixels only (the post's mask and warped alpha):
 floor-lamp: the walnut stem's chroma to the card's walnut (#4A3528: L* 24, a* 7.4, b* 11.9; the SKU photo's stem L* 29, a* 8, b* 15)
 framed-art: the prints' black ink lifted to the SKU's espresso (L* 19-24, a* 4-6, b* 8-11), then the light-oak mouldings to the
             M0-W walnut (L* 25, a* 15, b* 17); the prints' own pixels otherwise untouched"""
import sys, os, json, shutil
import numpy as np, cv2
from PIL import Image
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import ST  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
D = _o.path.join(ST, 'out')
slot = sys.argv[1]
f = f'{D}/{slot}.png'
os.makedirs(f'{D}/pre', exist_ok=True)
if not os.path.exists(f'{D}/pre/{slot}.png'):
    shutil.copy(f, f'{D}/pre/{slot}.png')
rgb = np.asarray(Image.open(f'{D}/pre/{slot}.png').convert('RGB')).astype(np.float32) / 255
A = np.asarray(Image.open(f'{D}/{slot}-alpha.png')).astype(np.float32) / 255
L = cv2.cvtColor(rgb, cv2.COLOR_RGB2Lab)
rec = {}
if os.path.exists(f'{D}/{slot}-fixspec.json'):
    # generic colour fix toward the SKU / card colour (proposal 2.1: dE00 > 3.5 -> fix in code): on the product's pixels in an L* band,
    # L* scaled, a* and b* scaled then shifted; weighted by the alpha and a soft band edge
    F_ = json.load(open(f'{D}/{slot}-fixspec.json'))
    lo, hi = F_.get('L', [0, 100])
    w = A * np.clip((L[..., 0] - lo) / 6 + 1, 0, 1) * np.clip((hi - L[..., 0]) / 6 + 1, 0, 1)
    if F_.get('Cmin') is not None:
        w = w * np.clip((np.hypot(L[..., 1], L[..., 2]) - F_['Cmin']) / 4, 0, 1)
    N = L.copy()
    N[..., 0] = L[..., 0] * (1 + w * (F_.get('kL', 1.0) - 1))
    N[..., 1] = L[..., 1] + w * ((F_.get('ka', 1.0) - 1) * L[..., 1] + F_.get('da', 0.0))
    N[..., 2] = L[..., 2] + w * ((F_.get('kb', 1.0) - 1) * L[..., 2] + F_.get('db', 0.0))
    rec = dict(fix='colour toward the SKU / card colour', spec=F_, px=int((w > 0.5).sum()))
elif slot == 'floor-lamp':
    C = np.hypot(L[..., 1], L[..., 2]); h = np.degrees(np.arctan2(L[..., 2], L[..., 1]))
    w = A * np.clip((58 - L[..., 0]) / 10, 0, 1) * np.clip((66 - h) / 8, 0, 1) * np.clip((C - 6) / 6, 0, 1)
    w = cv2.GaussianBlur(w, (0, 0), 0.7)
    sa, sb, sl = 0.45, 0.58, 1.08
    N = L.copy()
    N[..., 0] = L[..., 0] * (1 + w * (sl - 1)); N[..., 1] = L[..., 1] * (1 + w * (sa - 1)); N[..., 2] = L[..., 2] * (1 + w * (sb - 1))
    rec = dict(fix='walnut stem chroma', px=int((w > 0.5).sum()), scale_L_a_b=[sl, sa, sb])
elif slot == 'candle-holders':
    # the travertine warmer than the SKU (dE00 4.99 exposure-matched): its chroma toward the SKU's (a* 3.4, b* 15.5); the lit wax (L* > 84) kept
    w = A * np.clip((86 - L[..., 0]) / 6, 0, 1) * np.clip((L[..., 0] - 30) / 10, 0, 1)
    N = L.copy(); sa, sb = 0.62, 0.72
    N[..., 1] = L[..., 1] * (1 + w * (sa - 1)); N[..., 2] = L[..., 2] * (1 + w * (sb - 1))
    rec = dict(fix='travertine chroma toward the SKU', scale_a_b=[sa, sb], px=int((w > 0.5).sum()))
elif slot == 'framed-art':
    N = L.copy()
    # 1. the black ink -> espresso: a monotonic lift of L* below 35 (0 -> 18, 35 -> 35) and a warm shift fading to 0 at 35
    wd = A * np.clip((35 - L[..., 0]) / 35, 0, 1)
    N[..., 0] = np.where(L[..., 0] < 35, L[..., 0] + A * (18 - L[..., 0] * 18 / 35), L[..., 0])
    N[..., 1] = L[..., 1] + wd * 4.8; N[..., 2] = L[..., 2] + wd * 9.0
    # 2. the mouldings, geometric: in the frontal view each frame is an upright rectangle; its mouldings are the columns and rows
    #    where light oak (L* 55-90, C* > 14, hue 58-88) dominates. One rectangle band per frame, so no print pixel is picked by colour.
    C = np.hypot(L[..., 1], L[..., 2]); h = np.degrees(np.arctan2(L[..., 2], L[..., 1]))
    m = A > 0.5
    oak = (L[..., 0] > 55) & (L[..., 0] < 90) & (C > 14) & (h > 58) & (h < 88) & m
    ys, xs = np.nonzero(m); y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    fcol = oak[y0:y1 + 1].mean(0)
    runs = lambda v: [(i, j) for i, j in zip(*[np.nonzero(np.diff(np.r_[0, v.astype(int), 0]))[0][k::2] for k in (0, 1)])]
    vb = [(i, j) for i, j in runs(fcol > 0.45) if j - i >= 3 and fcol[i:j].max() > 0.7]
    mould = np.zeros(m.shape, bool); inner = np.zeros(m.shape, bool); frames = []
    for k in range(0, len(vb) - 1, 2):
        (l0, l1), (r0, r1) = vb[k], vb[k + 1]
        frow = oak[:, l1:r0].mean(1)
        hb = [(i, j) for i, j in runs(frow > 0.45) if j - i >= 3 and frow[i:j].max() > 0.7]
        if len(hb) < 2:
            continue
        (t0, t1), (b0, b1) = hb[0], hb[-1]
        inner[t1:b0, l1:r0] = True
        mould[t0:b1, l0:l1] = True; mould[t0:b1, r0:r1] = True; mould[t0:t1, l0:r1] = True; mould[b0:b1, l0:r1] = True
        frames.append(dict(x=[int(l0), int(r1)], y=[int(t0), int(b1)], side_px=[int(l1 - l0), int(r1 - r0)], top_bottom_px=[int(t1 - t0), int(b1 - b0)]))
    oak_any = (L[..., 0] > 50) & (C > 12) & (h > 55) & (h < 90) & (A > 0.2)
    mould |= oak_any & cv2.dilate(mould.astype(np.uint8), np.ones((13, 13), np.uint8)).astype(bool) & ~inner
    mould = cv2.dilate(mould.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~cv2.erode(inner.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    wf = np.clip(cv2.GaussianBlur(mould.astype(np.float32), (0, 0), 0.6), 0, 1) * A
    sel = mould & oak
    Lm, am, bm = [float(np.median(L[..., i][sel])) for i in range(3)]
    tL, ta, tb = 25.0, 15.0, 17.0
    N[..., 0] = N[..., 0] * (1 - wf) + wf * (L[..., 0] * tL / Lm)
    kL = np.clip(L[..., 0] / Lm, 0, 1.3)                       # walnut chroma follows the pixel's lightness: dark edges stay neutral
    N[..., 1] = N[..., 1] * (1 - wf) + wf * (ta * kL)
    N[..., 2] = N[..., 2] * (1 - wf) + wf * (tb * kL)
    # 3. the gaps between the frames (5 cm): the backdrop in the left frame's soft shadow (key from the upper left), not the raw's
    #    half-caught side faces and grey shape; L* from 74 at the left frame to 84 at the right one, back to the field above the frames
    rng = np.random.default_rng(11); gaps = []; gapm = np.zeros(m.shape, bool)
    for fa_, fb_ in zip(frames, frames[1:]):
        gx0, gx1 = fa_['x'][1] + 1, fb_['x'][0] - 1
        gy0, gy1 = min(fa_['y'][0], fb_['y'][0]), max(fa_['y'][1], fb_['y'][1]) + 2
        if gx1 < gx0:
            continue
        xs_ = np.arange(gx0, gx1 + 1); tx = (xs_ - gx0) / max(gx1 - gx0, 1)
        for y in range(gy0 - 6, gy1 + 1):
            ty = np.clip((y - (gy0 - 6)) / 10, 0, 1)
            Lg = 92 * (1 - ty) + ty * (74 + 10 * tx)
            N[y, gx0:gx1 + 1, 0] = Lg + rng.normal(0, 0.35, len(xs_)); N[y, gx0:gx1 + 1, 1] = 1.0 + 0.6 * ty; N[y, gx0:gx1 + 1, 2] = 7.0 + 1.0 * ty
        gaps.append([int(gx0), int(gx1), int(gy0), int(gy1)]); gapm[gy0 - 6:gy1 + 1, gx0:gx1 + 1] = True
    blue = (A > 0.02) & (N[..., 2] < 0) & (N[..., 0] < 45) & ~gapm        # the post's un-mixing fringe on the bottom edge (row 680): walnut
    kb = np.clip(N[..., 0] / Lm, 0, 1.3)
    N[..., 1] = np.where(blue, ta * kb, N[..., 1]); N[..., 2] = np.where(blue, tb * kb, N[..., 2])
    rec = dict(fringe_px=int(blue.sum()), gaps=gaps)
    rec.update(fix='ink to espresso; oak mouldings to the M0-W walnut', ink_px=int((wd > 0.6).sum()), moulding_px=int(sel.sum()),
               oak_lab_before=[round(Lm, 1), round(am, 1), round(bm, 1)], walnut_target=[tL, ta, tb], frames=frames)
out = np.clip(cv2.cvtColor(N.astype(np.float32), cv2.COLOR_Lab2RGB), 0, 1)
keep = (A > 0.002) | (gapm if slot == 'framed-art' else np.zeros(A.shape, bool))
out = np.where(keep[..., None], out, rgb)
if slot == 'framed-art':
    Image.fromarray((gapm * 255).astype(np.uint8)).save(f'{D}/{slot}-gaps.png')
Image.fromarray(np.clip(np.rint(out * 255), 0, 255).astype(np.uint8)).save(f, optimize=True)
json.dump(rec, open(f'{D}/{slot}-fix.json', 'w'), indent=1)
print(json.dumps(rec))
