"""fix_m0b.py: stage-3 code fixes (0 tokens): tray x1/1.4 and bowl x1/1.2 to the card (silhouette masks, the table refilled from the plate),
the caramel runner x1.27 about its centre line, the runner moved left until >= 4.5 cm (24 px) clear of the chamberstick dishes.
Writes s3/hero3.png and s3/runner-{v1,v2,v3}.png (RGBA, straight alpha, transformed) + s3/fix.json."""
from c3lib_m0b import *
hero = rd(f'{S2}/hero-s2.png'); Pg = rd(f'{S3}/Pg-pre.png'); M = lambda k: mk(cv2.imread(f'{S3}/masks/{k}.png', 0) > 127)
tray, bowl, cand = M('tray'), M('bowl'), M('candles'); tab = M('table-only'); union = mk(cv2.imread(f'{S2}/runner/union-mask.png', 0) > 127)
rep = {}
# ---- tray and bowl
def warp(img, m, s, c, shift=(0, 0)):
    A = np.float32([[s, 0, c[0] * (1 - s) + shift[0]], [0, s, c[1] * (1 - s) + shift[1]]])
    return cv2.warpAffine(img, A, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE), cv2.warpAffine(m, A, (W, H), flags=cv2.INTER_LINEAR)
x0, y0, x1, y1 = bb(tray); ct = ((x0 + x1) / 2, (y0 + y1) / 2); wt = x1 - x0 + 1
bx0, by0, bx1, by1 = bb(bowl); wb = bx1 - bx0 + 1; cb = ((bx0 + bx1) / 2, by1)   # bowl scaled about its bottom centre
st, sb = 195.5 / wt, 162.9 / wb
tr_img, tr_m = warp(hero, tray, st, ct)
off = ((cb[0] - ct[0]) * st, (cb[1] - ct[1]) * st); newb = (ct[0] + off[0], ct[1] + off[1])
bo_img, bo_m = warp(hero, bowl, sb, cb, (newb[0] - cb[0], newb[1] - cb[1]))
# table refill: the plate's table x a smooth gain (hero/plate on the visible table)
vis = mk(tab & ~dil(tray | bowl | cand | union, 18)).astype(np.float32)
gain = np.clip(nc(np.clip(luma(hero.astype(np.float32)) / np.maximum(luma(Pg.astype(np.float32)), 1), .3, 3), vis, 40), .3, 3)
fill = np.clip(Pg.astype(np.float32) * gain[..., None], 0, 255)
K = mk(dil(tray | bowl, 14) & ~dil(cand, 2) & ~union) & dil(tab, 0)
Kf = cv2.GaussianBlur(K.astype(np.float32), (0, 0), 2.5)[..., None]; Kf = np.maximum(Kf, K[..., None].astype(np.float32) * 1.0)
img = hero.astype(np.float32) * (1 - Kf) + fill * Kf
# soft contact shadow of the small tray
sh = cv2.GaussianBlur(np.roll(tr_m.astype(np.float32), (4, 2), (0, 1)), (0, 0), 6) * (1 - tr_m) * 0.30
img *= (1 - sh[..., None])
at = cv2.GaussianBlur(tr_m.astype(np.float32), (0, 0), .8)[..., None]; at = np.where(tr_m[..., None] > .99, 1.0, at); img = tr_img * at + img * (1 - at)
ab = cv2.GaussianBlur(bo_m.astype(np.float32), (0, 0), .8)[..., None]; ab = np.where(bo_m[..., None] > .99, 1.0, ab); img = bo_img * ab + img * (1 - ab)
hero3 = np.clip(img + .5, 0, 255).astype(np.uint8); cv2.imwrite(f'{S3}/hero3.png', hero3)
tray2, bowl2 = mk(tr_m > .5), mk(bo_m > .5); cv2.imwrite(f'{S3}/masks/tray.png', tray2 * 255); cv2.imwrite(f'{S3}/masks/bowl.png', bowl2 * 255)
rep['tray_w_px'] = [wt, bb(tray2)[2] - bb(tray2)[0] + 1, 195.5]; rep['bowl_w_px'] = [wb, bb(bowl2)[2] - bb(bowl2)[0] + 1, 162.9]
# ---- runner variants
RM = {}
for v in ('v1', 'v2', 'v3'):
    m = M(f'runner-{v}'); m[1285:, 1340:] = 0; RM[v] = biggest(m)
def cx_rows(m):
    c = {}
    for y in np.nonzero(m.any(1))[0]:
        xs = np.nonzero(m[y])[0]; c[y] = (xs.min() + xs.max()) / 2
    return c
S3x = 1.27
def xform(v, dx):
    im = rd(f'{S2}/runner/{v}-{ {"v1":"macrame","v2":"coffee","v3":"caramel"}[v]}.png'); m = RM[v]
    # keep the pixels of the variant under its mask; premultiplied remap
    a = cv2.GaussianBlur(dil(m, 2).astype(np.float32), (0, 0), .8); a[m > 0] = 1
    pm = np.dstack([im.astype(np.float32) * a[..., None], a]); mx = np.zeros((H, W), np.float32); my = np.arange(H, dtype=np.float32)[:, None] * np.ones((1, W), np.float32)
    mx[:] = np.arange(W, dtype=np.float32)[None, :]
    if v == 'v3':
        cxr = cx_rows(m); ys = sorted(cxr); cs = np.array([cxr[y] for y in ys]); cs = np.convolve(np.pad(cs, 8, mode='edge'), np.ones(17) / 17, 'valid')
        cc = np.interp(np.arange(H), ys, cs)[:, None]; mx = cc + (mx - cc) / S3x
    mx = (mx + dx).astype(np.float32)   # destination x -> source x - dx  (the object moves left by dx when dx > 0)
    out = cv2.remap(pm, mx, my, cv2.INTER_LINEAR, borderValue=0)
    al = out[..., 3]; rgb = out[..., :3] / np.maximum(al[..., None], 1e-3)
    return np.dstack([np.clip(rgb, 0, 255), np.clip(al * 255, 0, 255)]).astype(np.uint8)
ccand = mk(cand & (np.arange(H)[:, None] > 1190))   # the dishes and cups only (below the taper tops)
dt = cv2.distanceTransform((1 - ccand).astype(np.uint8), cv2.DIST_L2, 5)
best = None
for dx in range(0, 141, 4):
    gaps = []
    for v in RM:
        m = cv2.warpAffine(RM[v], np.float32([[1, 0, -dx], [0, 1, 0]]), (W, H), flags=cv2.INTER_NEAREST) if v != 'v3' else (xform(v, dx)[..., 3] > 127).astype(np.uint8)
        gaps.append(float(dt[m > 0].min()))
    if min(gaps) >= 24: best = dx; break
rep['dx_px_wanted'] = best; best = 0; rep['dx_px'] = best; rep['gaps_at_dx'] = gaps
d0 = [float(dt[RM[v] > 0].min()) for v in RM]; rep['gaps_before_px'] = d0
U = np.zeros((H, W), np.uint8)
for v in RM:
    L = xform(v, best); cv2.imwrite(f'{S3}/runner-{v}.png', L); U |= mk(L[..., 3] > 20); cv2.imwrite(f'{S3}/masks/runner-{v}-t.png', mk(L[..., 3] > 127) * 255)
    rep[f'{v}_bbox'] = bb(mk(L[..., 3] > 127)); 
cv2.imwrite(f'{S3}/masks/runner-union-t.png', U * 255)
# v2 / v3 frames outside the union equal hero3 (their tray / bowl are the fixed ones)
json.dump(rep, open(f'{S3}/fix.json', 'w'), indent=1); print(json.dumps(rep))
sheet = []
for v in ('v1', 'v2', 'v3'):
    L = rd(f'{S3}/hero3.png').astype(np.float32); R = cv2.imread(f'{S3}/runner-{v}.png', -1).astype(np.float32); a = R[..., 3:4] / 255
    sheet.append((R[..., :3] * a + L * (1 - a)).astype(np.uint8)[1030:1470, 1020:1900])
cv2.imwrite(f'{S3}/fix-sheet.jpg', np.vstack([np.hstack(sheet[:1]), np.hstack(sheet[1:2]), sheet[2]]), [cv2.IMWRITE_JPEG_QUALITY, 85])
