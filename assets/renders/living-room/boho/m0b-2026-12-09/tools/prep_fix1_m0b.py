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
# trim each runner layer to the cloth: drop the edge pixels that match the empty table (dE <= 22 vs the registered edit; the old layers carried a
# strip of ungraded table right of the runner), keep holes inside the cloth (dark stripes, leaf shadows), straight alpha kept where the cloth is
Le = lab(ed); TR = {}
for v in R0:
    al = R0[v][..., 3]; dE = np.linalg.norm(lab(np.ascontiguousarray(R0[v][..., :3])) - Le, axis=2); Lr = lab(np.ascontiguousarray(R0[v][..., :3])); wood = np.zeros((H, W), bool)   # trim OFF: a colour trim vs the empty table cut real cloth (v3 -12 %, the back ends near the candles)
    keep = mk((al > 0) & ~wood)
    keep = biggest(cv2.morphologyEx(keep, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), .03); ff = mk(clos(keep, 3)).copy(); hm = np.zeros((H + 2, W + 2), np.uint8)
    inv = (1 - ff).astype(np.uint8); cv2.floodFill(inv, hm, (0, 0), 0); keep = mk(ff | inv)   # fill holes
    a2 = np.minimum(al.astype(np.float32), np.where(keep > 0, 255., cv2.GaussianBlur(keep.astype(np.float32), (0, 0), .8) * 255)); R0[v] = R0[v].copy(); R0[v][..., 3] = a2.astype(np.uint8)
    TR[v] = dict(alpha_px_before=int((al > 127).sum()), alpha_px_after=int((a2 > 127).sum()))
# hand mask (coordinator 2026-12-09): v1 and v2 carry a strip of ungraded table between the cloth end and the old candle place; in the box
# x 1370-1466, y 1184-1226 (2720 space) each row keeps the cloth up to its last cloth pixel (dE > 30 vs the empty table, median over 5 rows) and drops the rest
BX0, BX1, BY0, BY1 = 1370, 1466, 1184, 1226; HM = {}
for v in ():   # hand mask OFF (coordinator 2026-12-10)
    al = R0[v][..., 3].copy(); dE = np.linalg.norm(lab(np.ascontiguousarray(R0[v][..., :3])) - Le, axis=2); xb = []
    for y in range(BY0, BY1):
        xs = np.nonzero((al[y, BX0:BX1] > 127) & (dE[y, BX0:BX1] > 30))[0]; xb.append(BX0 + int(xs.max()) + 1 if len(xs) else BX0)
    xb = np.array([int(np.median(xb[max(0, i - 2):i + 3])) for i in range(len(xb))]); cut = np.zeros((H, W), np.uint8)
    for i, y in enumerate(range(BY0, BY1)): cut[y, xb[i] + 1:BX1] = 1
    cut = mk(cut & (al > 0)); a2 = al.astype(np.float32); a2[cut > 0] = 0; R0[v] = R0[v].copy(); R0[v][..., 3] = np.clip(a2, 0, 255).astype(np.uint8)
    HM[v] = dict(box=[BX0, BY0, BX1, BY1], removed_px=int(cut.sum()), border_x=[int(xb.min()), int(xb.max())])
cv2.imwrite(f'{S5}/masks/hand-strip-fix1.png', ((R0['v1'][..., 3] == 0) & (cv2.imread(f'{S3}/runner-v1.png', -1)[..., 3] > 0)).astype(np.uint8) * 255)
for v in R0: cv2.imwrite(f'{S5}/runner-{v}-fix1.png', R0[v])
cv2.imwrite(f'{S5}/masks/runner-union-t-fix1.png', RUo * 255)
dish = mk(cand & (np.arange(H)[:, None] > 1190))
def gaps(s):
    dt = cv2.distanceTransform((1 - np.roll(dish, s, 1)).astype(np.uint8), cv2.DIST_L2, 5); return [round(float(dt[R0[v][..., 3] > 127].min()), 1) for v in R0]
SC = 0   # coordinator decision 2026-12-10: the candle holders stay (a code move leaves ghosts behind the old tapers: no clean source); clearance logged as M0B-L5   # v1, v2; v3 (40 cm) cannot reach 24 px without touching the tray (checked: 62 px -> 0 px to the tray)
C = cand; A = cv2.GaussianBlur(dil(C, 6).astype(np.float32), (0, 0), 1.5); An = np.roll(A, SC, 1)
E = mk(dil(C, 6) & (1 - dil(np.roll(C, SC, 1), 6))); aE = cv2.GaussianBlur(dil(E, 2).astype(np.float32), (0, 0), 1.2)[..., None]
h = hero4.astype(np.float32); K = 170; TBL = (np.arange(H)[:, None] >= 1188); ring = mk(dil(E, 6) & (1 - E) & (1 - dil(C, 6)) & (1 - dil(np.roll(C, SC, 1), 6)) & TBL)
dyt = min(range(-20, 21), key=lambda dy: float(((np.roll(np.roll(h, K, 1), dy, 0) - h) ** 2).sum(2)[ring > 0].mean())); DY = dict(table=dyt, above='inpaint')
aT = aE * TBL[..., None]; h = h * (1 - aT) + np.roll(np.roll(h, K, 1), dyt, 0) * aT   # the table: the same planks K px left, seams fitted
Ea = mk(E & ~TBL); PL = rd(f'{S2}/plate-2.png').astype(np.float32); rg = mk(dil(Ea, 8) & (1 - dil(Ea, 2)) & (1 - dil(C, 6)) & (1 - dil(np.roll(C, SC, 1), 6)))
gn = np.clip(nc(h / np.maximum(PL, 1), rg.astype(np.float32), 6), .3, 3); aA = cv2.GaussianBlur(dil(Ea, 1).astype(np.float32), (0, 0), 1)[..., None]
h = h * (1 - aA) + PL * gn * aA   # above the table: the taper strips from plate-2 (no candles there) x the local hero/plate gain, like fix_m0b's table refill
h = h * (1 - An[..., None]) + np.roll(hero4.astype(np.float32), SC, 1) * An[..., None]
hero5 = np.clip(h + .5, 0, 255).astype(np.uint8); cv2.imwrite(f'{S5}/hero4.png', hero5)   # the split reads hero4.png: the empty table + the moved candles
Cn = np.roll(C, SC, 1); cv2.imwrite(f'{S5}/masks/candles-fix1.png', Cn * 255)
D = np.load(f'{S3}/D.npy'); old = dil(C, 14); new = np.roll(old, SC, 1); D5 = D.copy(); D5[old > 0] = 0; D5[new > 0] = np.roll(D, SC, 1)[new > 0]; np.save(f'{S5}/D-fix1.npy', D5)
dtb = cv2.distanceTransform((1 - (tray | bowl)).astype(np.uint8), cv2.DIST_L2, 5)
rep = dict(hand_mask=HM, trim=TR, fill_offset_px=dict(dx=-170, dy=DY), runner='not moved: flush with the table end at the back corner, any shift left hangs it off the end', candles_shift_px=SC, candles_shift_cm=round(SC / 5.33, 1),
           gaps_px_v123=gaps(SC), gaps_cm_v123=[round(g / 5.33, 1) for g in gaps(SC)], gaps_before_px=gaps(0), candles_to_tray_bowl_px=round(float(dtb[Cn > 0].min()), 1),
           candles_bbox_new=bb(Cn), table_right_px=bb(tab)[2], Z_px=int(Z.sum()), px_per_cm=5.33)
json.dump(rep, open(f'{S5}/move.json', 'w'), indent=1); print(json.dumps(rep))
