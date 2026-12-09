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
cv2.imwrite(f'{S5}/masks/Z-fix1.png', Z * 255)
hero4 = np.clip(h3 * (1 - a[..., None]) + ed * a[..., None] + .5, 0, 255).astype(np.uint8); cv2.imwrite(f'{S5}/hero4.png', hero4)
# ---- the move. The runner is flush with the table end (moving it left hangs it off the end, checked on s5/move-view.jpg), so the
# chambersticks move right instead, by SC = the smallest even shift with runner v1 and v2 >= 24 px (4.5 cm) clear; the planks run along x,
# so the exposed table is filled from the same rows 70 px to the left (hero4 there = the clean empty table), the candles' own band moves with them.
R0 = {v: cv2.imread(f'{S3}/runner-{v}.png', -1) for v in ('v1', 'v2', 'v3')}
for v in R0: cv2.imwrite(f'{S5}/runner-{v}-fix1.png', R0[v])
cv2.imwrite(f'{S5}/masks/runner-union-t-fix1.png', RUo * 255)
dish = mk(cand & (np.arange(H)[:, None] > 1190))
def gaps(s):
    dt = cv2.distanceTransform((1 - np.roll(dish, s, 1)).astype(np.uint8), cv2.DIST_L2, 5); return [round(float(dt[R0[v][..., 3] > 127].min()), 1) for v in R0]
SC = next(s for s in range(0, 121, 2) if min(gaps(s)[:2]) >= 24)   # v1, v2; v3 (40 cm) cannot reach 24 px without touching the tray (checked: 62 px -> 0 px to the tray)
C = cand; A = cv2.GaussianBlur(dil(C, 6).astype(np.float32), (0, 0), 1.5); An = np.roll(A, SC, 1)
E = mk(dil(C, 6) & (1 - dil(np.roll(C, SC, 1), 6))); aE = cv2.GaussianBlur(dil(E, 2).astype(np.float32), (0, 0), 1.2)[..., None]
h = hero4.astype(np.float32); h = h * (1 - aE) + np.roll(h, 70, 1) * aE; h = h * (1 - An[..., None]) + np.roll(hero4.astype(np.float32), SC, 1) * An[..., None]
hero5 = np.clip(h + .5, 0, 255).astype(np.uint8); cv2.imwrite(f'{S5}/hero4.png', hero5)   # the split reads hero4.png: the empty table + the moved candles
Cn = np.roll(C, SC, 1); cv2.imwrite(f'{S5}/masks/candles-fix1.png', Cn * 255)
D = np.load(f'{S3}/D.npy'); old = dil(C, 14); new = np.roll(old, SC, 1); D5 = D.copy(); D5[old > 0] = 0; D5[new > 0] = np.roll(D, SC, 1)[new > 0]; np.save(f'{S5}/D-fix1.npy', D5)
dtb = cv2.distanceTransform((1 - (tray | bowl)).astype(np.uint8), cv2.DIST_L2, 5)
rep = dict(runner='not moved: flush with the table end at the back corner, any shift left hangs it off the end', candles_shift_px=SC, candles_shift_cm=round(SC / 5.33, 1),
           gaps_px_v123=gaps(SC), gaps_cm_v123=[round(g / 5.33, 1) for g in gaps(SC)], gaps_before_px=gaps(0), candles_to_tray_bowl_px=round(float(dtb[Cn > 0].min()), 1),
           candles_bbox_new=bb(Cn), table_right_px=bb(tab)[2], Z_px=int(Z.sum()), px_per_cm=5.33)
json.dump(rep, open(f'{S5}/move.json', 'w'), indent=1); print(json.dumps(rep))
