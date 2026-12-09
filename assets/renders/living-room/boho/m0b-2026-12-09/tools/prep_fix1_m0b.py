"""prep_fix1_m0b.py (stage 5, 0 tokens): hero4 = hero3 with the table under the runner taken from the registered empty-table edit (s5/table-empty-reg.png);
the runner layers moved 4.5 cm left (RS = -24 px at 5.33 px/cm, QA M0B-B1); v3 (caramel, 40 cm) only as far as the table end allows
(it does not fit 4.5 cm left: its edge would hang past the end). The chambersticks stay where the hero has them.
Writes s5/hero4.png, s5/runner-v{1,2,3}-fix1.png, s5/masks/{runner-union-t,candles}-fix1.png, s5/D-fix1.npy, s5/move.json"""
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
# ---- the move: the runner (all three variants and their union) 24 px = 4.5 cm left along the table (planks and the front edge run along x).
# Under the old and the new place hero4 is the clean empty table (Z covers the whole table in the crop box), so nothing is exposed.
PXCM = 5.33; RS = -int(round(4.5 * PXCM))
R0 = {v: cv2.imread(f'{S3}/runner-{v}.png', -1) for v in ('v1', 'v2', 'v3')}
assert all(int(R0[v][:, RS:, 3].max()) == 0 for v in R0)   # nothing wraps round the frame edge
tl = np.array([np.nonzero(r)[0].min() if r.any() else 9999 for r in tab]); te = {y: int(tl[y]) for y in range(1245, 1301) if tl[y] < 1200}   # the table end, rows where it is in view
def margin(a): return min(int(np.nonzero(a[y])[0].min()) - x for y, x in te.items() if a[y].any())   # < 0 = hangs past the end
SH = {}
for v in R0:
    SH[v] = next(s for s in range(RS, 1) if margin(np.roll(R0[v][..., 3] > 127, s, 1)) >= 3)
R1 = {v: np.roll(R0[v], SH[v], 1) for v in R0}
for v in R1: cv2.imwrite(f'{S5}/runner-{v}-fix1.png', R1[v])
RU = np.zeros_like(RUo)
for s in set(SH.values()): RU |= np.roll(RUo, s, 1)
cv2.imwrite(f'{S5}/masks/runner-union-t-fix1.png', RU * 255)
C = cand; cv2.imwrite(f'{S5}/masks/candles-fix1.png', C * 255); np.save(f'{S5}/D-fix1.npy', np.load(f'{S3}/D.npy'))
dish = mk(cand & (np.arange(H)[:, None] > 1190)); dt = cv2.distanceTransform((1 - dish).astype(np.uint8), cv2.DIST_L2, 5)
gaps = lambda R: [round(float(dt[R[v][..., 3] > 127].min()), 1) for v in ('v1', 'v2', 'v3')]
rep = dict(runner_shift_px=SH, runner_shift_cm={v: round(-s / PXCM, 1) for v, s in SH.items()}, candles_shift_px=0, gaps_px_v123=gaps(R1), gaps_cm_v123=[round(g / PXCM, 1) for g in gaps(R1)],
           gaps_before_px=gaps(R0), margin_to_table_end_px_v123=[margin(R1[v][..., 3] > 127) for v in R1], margin_before_px=[margin(R0[v][..., 3] > 127) for v in R0],
           table_end_rows=f'{min(te)}-{max(te)} x {min(te.values())}-{max(te.values())}', bbox_v123={v: bb(mk(R1[v][..., 3] > 127)) for v in R1}, Z_px=int(Z.sum()), px_per_cm=PXCM)
json.dump(rep, open(f'{S5}/move.json', 'w'), indent=1); print(json.dumps(rep))
