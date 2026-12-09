#!/usr/bin/env python3.12
"""fix6_m0med.py: M0MED-F12, set C in-room layer re-cut (code only, 0 tokens). python3.12 -I -B fix6_m0med.py <mdir> <out_layer> <out_shadow> <report.json>
 1 the blue cushion's shadowed fold (grey, x>=1490,y<=1050) recoloured to the blue (the stepped cut was the edge of the colour pass);
 2 the pale blot on the blue inpainted + grain; 3 the lumbar's sun stripe: luminance gain compressed to set A's (soft knee), chroma lifted;
 4 alpha: stairs smoothed on the blue's open edges, then silhouette + 2 px with colour extended from the edge, 1 px antialiased."""
import sys, os, json
import numpy as np, cv2
mdir, outL, outS, rep = sys.argv[1:5]
im = cv2.imread(os.path.join(mdir, 'layers/cushions/set-C-fix1.png'), -1)
sh = cv2.imread(os.path.join(mdir, 'shadows/cushions/set-C-fix1.png'), -1)
rgb = im[..., 2::-1].astype(np.float32) / 255
a0 = im[..., 3].astype(np.float32) / 255
lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2Lab)
L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
H, W = a0.shape
yy, xx = np.mgrid[0:H, 0:W]
solid = a0 > 0.98
info = {}
# 1 grey fold -> blue
C = np.hypot(A, B)
zone = solid & (xx >= 1440) & (xx <= 1530) & (yy >= 962) & (yy <= 1038) & (A < 10)
zone = cv2.morphologyEx(zone.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool) & solid & (A < 10)
bl = solid & (B < -8) & (L < 45) & (xx < 1460) & (yy < 1130)
ab_b = (float(np.median(A[bl])), float(np.median(B[bl]))); Lb = float(np.median(L[bl]))
wz = cv2.GaussianBlur(zone.astype(np.float32), (0, 0), 1.6) * solid * np.clip((xx - 1440) / 45.0, 0, 1)
Lfl = 20.0 + 12.0 * np.log1p(np.exp((L - 20.0) / 12.0)) - 12.0 * np.log(2)   # soft floor at ~14: the dark stair band lifted to the fold's tone
Lab2 = lab.copy()
Lz = cv2.GaussianBlur(np.maximum(Lfl, L) * zone, (0, 0), 3.0) / np.maximum(cv2.GaussianBlur(zone.astype(np.float32), (0, 0), 3.0), 1e-4)
Lab2[..., 0] = L * (1 - wz) + np.where(zone, Lz, np.maximum(Lfl, L)) * wz
Lab2[..., 1] = A * (1 - wz) + ab_b[0] * wz
Lab2[..., 2] = B * (1 - wz) + ab_b[1] * wz
info['fold'] = dict(px=int(zone.sum()), blue_ab=[round(v, 1) for v in ab_b], blue_L=round(Lb, 1))
# 2 blot
box = (slice(1074, 1114), slice(1385, 1422))
Lm = cv2.medianBlur(np.clip(L / 100 * 255, 0, 255).astype(np.uint8), 31).astype(np.float32) * 100 / 255
ex = (L - Lm)
blot = np.zeros((H, W), bool)
blot[box] = True
blot &= solid & (xx < 1418) & (B < -3) & ((ex > 3.0) | (B > -10.5))
blot = cv2.dilate(cv2.morphologyEx(blot.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))).astype(bool) & solid & (B < -1)
info['blot_px'] = int(blot.sum())
rgb2 = np.clip(cv2.cvtColor(Lab2, cv2.COLOR_Lab2RGB), 0, 1)
_res = rgb2 - cv2.GaussianBlur(rgb2, (0, 0), 2.0)
_r = np.random.default_rng(7); _s = np.nonzero(bl); _zy, _zx = np.nonzero(wz > 0.05)
_i = _r.integers(0, len(_s[0]), len(_zy)); _g = np.zeros_like(rgb2); _g[_zy, _zx] = _res[_s[0][_i], _s[1][_i]]
rgb2 = np.clip(rgb2 + np.clip(_g, -0.04, 0.04) * wz[..., None] * 0.8, 0, 1)
if blot.any():
    wsrc = (bl & ~blot & (xx < 1405)).astype(np.float32)
    ip = cv2.GaussianBlur(rgb2 * wsrc[..., None], (0, 0), 7.0) / np.maximum(cv2.GaussianBlur(wsrc, (0, 0), 7.0), 1e-4)[..., None]
    res = rgb2 - cv2.GaussianBlur(rgb2, (0, 0), 2.0)
    rng = np.random.default_rng(1540)
    gr = np.zeros_like(rgb2)
    ys, xs = np.nonzero(blot)
    sel = np.nonzero(bl)
    idx = rng.integers(0, len(sel[0]), len(ys))
    gr[ys, xs] = res[sel[0][idx], sel[1][idx]]
    wb = cv2.GaussianBlur(blot.astype(np.float32), (0, 0), 1.2)[..., None]
    rgb2 = rgb2 * (1 - wb) + np.clip(ip + gr, 0, 1) * wb
# 3 sun stripe on the lumbar
lab3 = cv2.cvtColor(rgb2.astype(np.float32), cv2.COLOR_RGB2Lab)
L3, A3, B3 = lab3[..., 0], lab3[..., 1], lab3[..., 2]
lum = solid & (xx >= 1400) & (xx <= 1625) & (yy >= 1038) & (yy <= 1190) & (A3 < 12) & (B3 > 2)
L0 = float(np.median(L3[lum & (L3 < 30)]))
ab0 = (float(np.median(A3[lum & (L3 < 30)])), float(np.median(B3[lum & (L3 < 30)])))
Y = lambda l: ((l + 16) / 116) ** 3
Yi = lambda y: 116 * np.cbrt(y) - 16
Y0 = Y(L0)
g = Y(L3) / Y0
gl = cv2.GaussianBlur(g, (0, 0), 3.0); g = np.where(lum, gl * g / np.maximum(cv2.GaussianBlur(g, (0, 0), 1.0), 1e-3), g)  # soften the stripe's edge, keep the weave
G1, KN = 3.5, 0.3
gn = np.where(g <= G1, g, G1 + (g - G1) * KN)
Ln = np.where(lum, Yi(Y0 * np.maximum(gn, 0)), L3)
w = cv2.GaussianBlur(((g > 2.0) & lum).astype(np.float32), (0, 0), 2.5) * lum
wc = np.clip(w, 0, 1)
An = np.where(lum, A3 * (1 - 0.8 * wc), A3); Bn = np.where(lum, B3 * (1 + 0.25 * wc), B3)
wl = cv2.GaussianBlur(lum.astype(np.float32), (0, 0), 1.2)
lab4 = lab3.copy()
lab4[..., 0] = L3 * (1 - wl) + Ln * wl; lab4[..., 1] = A3 * (1 - wl) + An * wl; lab4[..., 2] = B3 * (1 - wl) + Bn * wl
info['stripe'] = dict(L0=round(L0, 1), ab0=[round(v, 1) for v in ab0], px_lit=int(((g > 2) & lum).sum()), L_p95_before=round(float(np.percentile(L3[lum], 95)), 1),
                      L_p95_after=round(float(np.percentile(Ln[lum], 95)), 1), G1=G1, knee=KN, a_x0_2_b_x1_25=True)
rgb3 = np.clip(cv2.cvtColor(lab4, cv2.COLOR_Lab2RGB), 0, 1)
# 4 alpha: smooth the blue's open edges, then silhouette + 2 px
bm = (a0 > 0.5).astype(np.float32)
sm = (cv2.GaussianBlur(bm, (0, 0), 2.6) > 0.5).astype(np.float32)
open_edge = ((xx < 1470) & (yy < 1050)) | (xx < 1404)
open_edge &= (yy < 1140) & (xx >= 1330)
bm = np.where(open_edge, sm, bm)
bm = cv2.morphologyEx(bm, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
dil0 = cv2.dilate(bm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
_blue_zone = cv2.dilate(((xx < 1530) & (yy < 1140) & (B < -4) & (a0 > 0.5)).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
dil = np.where(_blue_zone, dil0, bm)   # +2 px on the blue; the fringed covers keep their own edge (a pale rim shows on the fringe at x2)
# colour extension: normalised blur of the solid colour
wsol = cv2.erode((a0 > 0.5).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
num = cv2.GaussianBlur(rgb3 * wsol[..., None], (0, 0), 1.5); den = cv2.GaussianBlur(wsol, (0, 0), 1.5)[..., None]
ext = num / np.maximum(den, 1e-4)
band = (dil > 0.5) & (cv2.erode((a0 > 0.5).astype(np.uint8), np.ones((5, 5), np.uint8)) == 0) & open_edge & (xx < 1404) | ((dil > 0.5) & (cv2.erode((a0 > 0.5).astype(np.uint8), np.ones((5, 5), np.uint8)) == 0) & (xx < 1470) & (yy < 1040) & (xx >= 1330) & (L < 45) & (B < -4))
newpx = ((dil > 0.5) & (a0 <= 0.5)) | band
rgbF = np.where(newpx[..., None], ext, rgb3)
aF = np.clip(cv2.GaussianBlur(dil, (0, 0), 0.7), 0, 1)
aF = np.where(a0 > 0.98, np.maximum(aF, 0), aF)
aF[(dil < 0.5) & (cv2.GaussianBlur(dil, (0, 0), 1.0) < 0.15)] = 0
out = np.dstack([np.clip(rgbF * 255 + 0.5, 0, 255).astype(np.uint8)[..., ::-1], (aF * 255 + 0.5).astype(np.uint8)])
out[..., :3][aF == 0] = 0
cv2.imwrite(outL, out, [cv2.IMWRITE_PNG_COMPRESSION, 9])
cv2.imwrite(outS, sh, [cv2.IMWRITE_PNG_COMPRESSION, 9])
info['alpha_px_before'] = int((a0 > 0).sum()); info['alpha_px_after'] = int((aF > 0).sum())
json.dump(info, open(rep, 'w'), indent=1)
print(json.dumps(info))
