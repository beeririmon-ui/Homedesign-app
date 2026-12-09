"""split_tour.py: M0-N tour, 0 tokens. The E-L and W-B/W-C returns -> registered to the sent crop (SIFT + RANSAC affine), tone-matched
on what they left alone, then cut against the base they were drawn on. The model re-drew the sun bars on the wall and the sofa back, so
the object is NOT the whole change: the lamp = its shade (the bright column, filled row by row) + its oak legs (sharp chroma/edge change
in the tripod triangle); each cushion = GrabCut in its own box (seeded by the colour class: charcoal L<45, sage h 95-150), one
component per box. Shadows: the contact only (cushions: min(lowpass ratio, 1) within 40 px under/around the cushion, on the sofa;
lamp: the feet on the floor). The lamp light = the old floor-lamp light layer moved with the shade centre, same intensity (brief 2).
Outside the alphas, shadows and light nothing differs from the base (RND2 by construction)."""
import json, os, sys, urllib.request
import numpy as np, cv2
from PIL import Image
R = '/home/user/homedesign-app'
D = f'{R}/assets/renders/living-room/nordic/m0n-hero-2026-11-27'
SP = sys.argv[1]; W = f'{SP}/work'; O = f'{SP}/fix/out'; RAW = f'{SP}/raw'
m = json.load(open(f'{D}/layers/manifest-v2.json')); LY = {e['slot']: e for e in m['layers']}
rd = lambda p, mode='RGB': np.asarray(Image.open(p).convert(mode)).copy()
lab = lambda x: cv2.cvtColor(np.clip(x, 0, 255).astype(np.float32) / 255, cv2.COLOR_RGB2LAB)
CROP = json.load(open(f'{W}/crops.json'))
FL = 'floor-lamp-aliexpress-wabi-sabi-japan-floor-217361'
res = {}
def register(raw, base_crop):
    h, w = base_crop.shape[:2]; s = (2 * w) / raw.shape[1]
    r2 = cv2.resize(raw, (2 * w, int(round(raw.shape[0] * s))), interpolation=cv2.INTER_AREA)
    b2 = cv2.resize(base_crop, (2 * w, 2 * h), interpolation=cv2.INTER_LANCZOS4)
    sift = cv2.SIFT_create(6000); g = lambda x: cv2.cvtColor(x, cv2.COLOR_RGB2GRAY)
    k1, d1 = sift.detectAndCompute(g(r2), None); k2, d2 = sift.detectAndCompute(g(b2), None)
    mt = [a for a, b in cv2.BFMatcher().knnMatch(d1, d2, k=2) if a.distance < 0.75 * b.distance]
    p1 = np.float32([k1[x.queryIdx].pt for x in mt]); p2 = np.float32([k2[x.trainIdx].pt for x in mt])
    M, inl = cv2.estimateAffine2D(p1, p2, ransacReprojThreshold=2.0, maxIters=5000)
    rr = np.linalg.norm((p1[inl[:, 0] > 0] @ M[:, :2].T + M[:, 2]) - p2[inl[:, 0] > 0], axis=1)
    A = (np.diag([0.5, 0.5, 1]) @ np.vstack([M, [0, 0, 1]]) @ np.diag([s, s, 1]))[:2]
    e = cv2.warpAffine(cv2.GaussianBlur(raw, (0, 0), 0.5 / s), A, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return e.astype(np.float32), dict(inliers=int(inl.sum()), resid_px_x2=round(float(np.median(rr)), 2))
def tone(e, b, zone):
    for _ in range(2):
        dE = np.linalg.norm(cv2.GaussianBlur(lab(e), (0, 0), 3) - cv2.GaussianBlur(lab(b), (0, 0), 3), axis=2)
        fit = ~zone & (dE < 4); out = np.empty_like(e)
        for c in range(3):
            X = np.stack([e[..., c][fit], np.ones(int(fit.sum()))], 1)
            k, *_ = np.linalg.lstsq(X, b[..., c][fit].astype(np.float32), rcond=None); out[..., c] = e[..., c] * k[0] + k[1]
        e = out
    return e
def fill_holes(mk):
    ff = mk.astype(np.uint8).copy(); h, w = ff.shape; fl = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(ff, fl, (0, 0), 2); return mk | (ff == 0)
def biggest(mk):
    n, lb, st, _ = cv2.connectedComponentsWithStats(mk.astype(np.uint8))
    return (lb == (1 + int(np.argmax(st[1:, 4])))) if n > 1 else mk
def soft(mk):
    a = cv2.GaussianBlur(mk.astype(np.float32), (0, 0), 0.7); a[cv2.erode(mk.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0] = 1; return a
def load(k, crop, base_full, zone_box):
    x0, y0, x1, y1 = crop; b = base_full[y0:y1, x0:x1]
    p = [f for f in os.listdir(RAW) if f.startswith(k + '.')][0]
    e, reg = register(rd(f'{RAW}/{p}'), b)
    zone = np.zeros(b.shape[:2], bool); zx0, zy0, zx1, zy1 = zone_box; zone[zy0 - y0:zy1 - y0, zx0 - x0:zx1 - x0] = True
    return tone(e, b, zone), b, reg
def put(base_full, crop, e, a, sh):
    H, Wd = base_full.shape[:2]; x0, y0, x1, y1 = crop
    L = np.zeros((H, Wd, 4), np.uint8); L[y0:y1, x0:x1, :3] = np.clip(np.rint(e), 0, 255); L[y0:y1, x0:x1, 3] = np.clip(np.rint(a * 255), 0, 255)
    L[..., :3][L[..., 3] == 0] = 0
    S = np.full((H, Wd, 3), 255, np.uint8); S[y0:y1, x0:x1] = np.clip(np.rint(sh * 255), 0, 255)
    return L, S
def contact(e, b, a, near, floor_only=None):
    rl = cv2.GaussianBlur(np.clip(e, 1, 255), (0, 0), 2.5) / cv2.GaussianBlur(np.maximum(b.astype(np.float32), 1), (0, 0), 2.5)
    d = cv2.distanceTransform((a < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    f = np.clip(1 - (d - 0.5 * near) / (0.5 * near), 0, 1) * (1 - a)
    if floor_only is not None: f = f * floor_only
    sh = 1 - (1 - np.clip(rl, 0.55, 1)) * f[..., None]; sh[(1 - sh).max(2) < 0.02] = 1
    return sh
for sub in ('layers/floor-lamp', 'shadows/floor-lamp', 'light', 'layers/cushions', 'shadows/cushions'): os.makedirs(f'{O}/{sub}', exist_ok=True)
# ---- E-L
nl = rd(f'{W}/base-nolamp.png'); cr = CROP['EL']; x0, y0 = cr[:2]
e, b, reg = load('EL', cr, nl, (1900, 380, 2300, 1290))
Le, Lb = lab(e), lab(b)
dE = np.linalg.norm(cv2.GaussianBlur(Le, (0, 0), 1) - cv2.GaussianBlur(Lb, (0, 0), 1), axis=2)
band = np.zeros(dE.shape, bool); band[540 - y0:920 - y0, 2060 - x0:2250 - x0] = True
Ce = np.hypot(Le[..., 1], Le[..., 2])
# the shade: the column's two vertical edges (the strongest pair of x-gradient peaks 70-160 px apart), then its top and bottom edges
Lx = cv2.GaussianBlur(Le[..., 0], (0, 0), 1.0)
gx = np.abs(cv2.Sobel(Lx, cv2.CV_32F, 1, 0, ksize=3)); gy = np.abs(cv2.Sobel(Lx, cv2.CV_32F, 0, 1, ksize=3))
c0, c1 = 2040 - x0, 2270 - x0
px_ = np.convolve(gx[640 - y0:840 - y0, c0:c1].mean(0), np.ones(3) / 3, 'same')
best = max((px_[i] + px_[j], i, j) for i in range(px_.size) for j in range(i + 70, min(px_.size, i + 160)))
xl, xr = best[1] + c0, best[2] + c0
py_ = gy[:, xl + 8:xr - 8].mean(1)
yt = int(np.argmax(py_[540 - y0:720 - y0])) + 540 - y0; yb = int(np.argmax(py_[800 - y0:960 - y0])) + 800 - y0
shade = np.zeros(dE.shape, bool); shade[yt:yb + 1, xl:xr + 1] = True
sy0, sy1 = yt, yb
cx = int(np.median(np.nonzero(shade)[1])); top_leg = sy1 - 4
tri = np.zeros(dE.shape, np.uint8)
cv2.fillConvexPoly(tri, np.int32([[cx - 16, top_leg], [cx + 16, top_leg], [cx + 125, 1280 - y0], [cx - 125, 1280 - y0]]), 1)
Dl = Le[..., 0] - Lb[..., 0]; hf = np.abs(Dl - cv2.GaussianBlur(Dl, (0, 0), 6))
dc = np.linalg.norm(Le[..., 1:] - Lb[..., 1:], axis=2)
Cb = np.hypot(Lb[..., 1], Lb[..., 2])
# fix1 (B1): legs rebuilt from their axis lines (fitted on the E-L return, fix/fit.py), band half-width HW, tapered, no colour threshold
yy_, xx_ = np.mgrid[0:dE.shape[0], 0:dE.shape[1]]
def leg(xa, ya, xb, yb_, hw0, hw1):
    ya -= y0; yb_ -= y0; xa -= x0; xb -= x0
    t = np.clip((yy_ - ya) / (yb_ - ya), 0, 1); xc = xa + (xb - xa) * t
    hw = hw0 + (hw1 - hw0) * t; m = (np.abs(xx_ - xc) <= hw) & (yy_ >= ya) & (yy_ <= yb_)
    return m
legs = leg(2157.3 + 0.0032 * (880 - 1048), 880, 2157.3 + 0.0032 * (1222 - 1048), 1222, 5.2, 4.6) | leg(2094.9 - 0.18 * (884 - 1108.7), 884, 2094.9 - 0.18 * (1241 - 1108.7), 1241, 5.0, 3.6)
legs &= ~shade
mk = shade | legs; a = soft(mk)
# the lit shade to the brief's band (L* 93-97, 0 % burnt): lift its bright part only, in Lab
Ls = Le[..., 0][shade]; q = float(np.median(Ls[Ls >= np.percentile(Ls, 75)])); p10 = float(np.percentile(Ls, 10))
if q < 93:
    Lab2 = Le.copy(); w_ = np.clip((Le[..., 0] - p10) / max(q - p10, 1), 0, 1) * shade
    Lab2[..., 0] = np.minimum(Le[..., 0] + (95 - q) * w_, 97.5)
    e = np.where(shade[..., None], cv2.cvtColor(Lab2.astype(np.float32), cv2.COLOR_LAB2RGB) * 255, e)
shade_lift = [round(q, 1), round(min(q + (95 - q), 97.5) if q < 93 else q, 1)]
floor = np.zeros(dE.shape, np.float32); floor[1180 - y0:, :] = 1
sh = contact(e, b, a, 30, floor)
L, S = put(nl, cr, e, a, sh)
Image.fromarray(L).save(f'{O}/layers/floor-lamp/{FL}.png'); Image.fromarray(S).save(f'{O}/shadows/floor-lamp/{FL}.png')
yy, xx = np.nonzero(mk)
lamp_box = [int(xx.min() + x0), int(yy.min() + y0), int(xx.max() + x0), int(yy.max() + y0)]
sc = [int(np.median(np.nonzero(shade)[1]) + x0), int((sy0 + sy1) / 2 + y0)]
oldL = rd(f'{D}/{LY["floor-lamp"]["layer"]}', 'RGBA')[..., 3]
oy, ox = np.nonzero(oldL > 128); osh = (oldL > 128) & (np.arange(oldL.shape[0])[:, None] < oy.min() + 130)
oc = [int(np.median(np.nonzero(osh)[1])), int(np.median(np.nonzero(osh)[0]))]
oldG = rd(f'{D}/{[l for l in m["light"] if l["lamps"] == ["floor-lamp"]][0]["file"]}')
T = np.float32([[1, 0, sc[0] - oc[0]], [0, 1, sc[1] - oc[1]]])
G = cv2.warpAffine(oldG, T, (oldG.shape[1], oldG.shape[0]), flags=cv2.INTER_LINEAR, borderValue=0)
Image.fromarray(G).save(f'{O}/light/{FL}.png')
res['EL'] = dict(reg=reg, alpha_px=int(mk.sum()), shade_px=int(shade.sum()), legs_px=int(legs.sum()), box=lamp_box, height_px=lamp_box[3] - lamp_box[1],
                 shade_wh_px=[int(np.nonzero(shade)[1].max() - np.nonzero(shade)[1].min()), int(sy1 - sy0)], light_shift=[sc[0] - oc[0], sc[1] - oc[1]],
                 light_peak_same=bool(oldG.max() == G.max()))
print(res)
