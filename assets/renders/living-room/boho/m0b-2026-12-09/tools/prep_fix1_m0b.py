"""prep_fix1_m0b.py (stage 5, 0 tokens): hero4 = hero3 with the table under the runner taken from the registered empty-table edit (s5/table-empty-reg.png);
the three runner layers moved left by one shift S (smallest even S with every variant >= 24 px = 4.5 cm clear of the chamberstick dishes). Writes s5/hero4.png, s5/runner-v{1,2,3}-fix1.png, s5/masks/*-fix1.png, s5/move.json"""
from c3lib_m0b import *
S5 = f'{SP}/s5'; M = lambda p: mk(cv2.imread(p, 0) > 127)
h3, ed = rd(f'{S3}/hero3.png'), rd(f'{S5}/table-empty-reg.png'); X0, Y0, X1, Y1 = json.load(open(f'{S5}/crop.json'))['crop']
tab, cand, tray, bowl = (M(f'{S3}/masks/{k}.png') for k in ('table-only', 'candles', 'tray', 'bowl'))
RUo = M(f'{S3}/masks/runner-union-t.png'); ROo = dil(M(f'{S2}/runner/union-mask.png'), 6); ROo[1285:, 1340:1480] = 1
box = np.zeros((H, W), np.uint8); box[Y0:Y1, X0:X1] = 1
Z = mk(((tab | (dil(RUo | ROo, 10) & (dil(tab, 6) | RUo | ROo))) & box) & (1 - dil(cand | tray | bowl, 3)))
ramp = np.clip((1620 - np.arange(W, dtype=np.float32)) / 60, 0, 1)[None, :]
a = np.clip(cv2.GaussianBlur(Z.astype(np.float32), (0, 0), 2) * ramp, 0, 1); a[(RUo | ROo) > 0] = np.maximum(a[(RUo | ROo) > 0], Z[(RUo | ROo) > 0])
hero4 = np.clip(h3 * (1 - a[..., None]) + ed * a[..., None] + .5, 0, 255).astype(np.uint8); cv2.imwrite(f'{S5}/hero4.png', hero4)
# ---- the move
R0 = {v: cv2.imread(f'{S3}/runner-{v}.png', -1) for v in ('v1', 'v2', 'v3')}
dt = cv2.distanceTransform((1 - mk(cand & (np.arange(H)[:, None] > 1190))).astype(np.uint8), cv2.DIST_L2, 5)
def cap(v):   # the largest shift that keeps the runner over the table end: per row, runner left edge minus table left edge (rows where both exist)
    al = R0[v][..., 3] > 127; c = []
    for y in range(1170, 1331):   # the top and its front face (the fringe below hangs in front of the leg)
        xr, xt = np.nonzero(al[y])[0], np.nonzero(tab[y])[0]
        if len(xr) and len(xt) and xt.min() < xr.min(): c.append(int(xr.min() - xt.min()))
    return min(c) if c else 0
def sh(im, s): return cv2.warpAffine(im, np.float32([[1, 0, -s], [0, 1, 0]]), (W, H), flags=cv2.INTER_NEAREST, borderValue=0)
gap = lambda v, s: round(float(dt[sh(R0[v], s)[..., 3] > 127].min()), 1)
SH = {}; rep = dict(rule='per variant: the smallest even shift with >= 24 px (4.5 cm) to the chamberstick dishes, capped so the runner stays over the table end', px_per_cm=5.33, Z_px=int(Z.sum()))
for v in R0:
    cp = cap(v); s = next((s for s in range(0, 101, 2) if gap(v, s) >= 24), None); S = min(s if s is not None else cp, cp)
    SH[v] = S; rep[v] = dict(cap_px=cp, wanted_px=s, shift_px=S, shift_cm=round(S / 5.33, 1), gap_px=gap(v, S), gap_cm=round(gap(v, S) / 5.33, 1), gap_before_px=gap(v, 0))
U = np.zeros((H, W), np.uint8)
for v in R0:
    L = sh(R0[v], SH[v]); cv2.imwrite(f'{S5}/runner-{v}-fix1.png', L); U |= mk(L[..., 3] > 20); cv2.imwrite(f'{S5}/masks/runner-{v}-t-fix1.png', mk(L[..., 3] > 127) * 255)
cv2.imwrite(f'{S5}/masks/runner-union-t-fix1.png', U * 255); json.dump(rep, open(f'{S5}/move.json', 'w'), indent=1); print(json.dumps(rep))
