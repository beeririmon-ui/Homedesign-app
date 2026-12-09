"""pix_fix1_m0b.py (stage 5 fix1, 0 tokens): pixcheck + pix3 on the product layers the fix1 split changed (x1, x3) and on the raw empty-table return,
against the SKU photos in stills/sup. Reuses run() of pix_m0b.py. python3.12 -B pix_fix1_m0b.py <fix1 out root> -> s5/pix/results-fix1.json"""
import os, sys, json, subprocess
import numpy as np, cv2
SP = '/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad'; M0 = f'{SP}/m0-b'; R = sys.argv[1]; P = f'{M0}/s5/pix'; os.makedirs(P, exist_ok=True)
REPO = '/home/user/homedesign-app/assets/renders/living-room/boho/m0b-2026-12-09'
PIXCHECK = '/home/user/homedesign-app/assets/renders/tools/stills/pixcheck.py'; PIX3 = f'{SP}/qa-r2b7/tools/pix3.py'; SUP = f'{SP}/stills/sup'; have = set(os.listdir(SUP))
src = open(f'{os.path.dirname(os.path.abspath(__file__))}/pix_m0b.py').read()
exec(src[src.index('CARDS = '):src.index('RAW = ')]); exec(src[src.index('def run('):src.index('res = {}')])
res = {}; missing = set(); targets = []
for slot, cards in CARDS.items():
    d = f'{R}/layers/{slot}'
    if not os.path.isdir(d): continue
    for fn in sorted(os.listdir(d)):
        old = f'{REPO}/layers/{slot}/{fn}'; new = cv2.imread(f'{d}/{fn}', -1)
        if os.path.exists(old) and np.array_equal(cv2.imread(old, -1), new): continue   # unchanged by fix1: covered by the stage-3 run
        targets.append((f'{slot}-{fn[:-4][:30]}', f'{d}/{fn}', [x for x in cards if fn[:-4] == x] if slot == 'table-runner' else cards, False))
targets.append(('table-empty-fix1-r1', f'{M0}/s5/raw/table-empty-r1.jpg', CARDS['table-runner'] + CARDS['tray'] + CARDS['candle-holders'] + CARDS['bowl'], True))
for name, path, cards, raw in targets:
    L = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if raw: crops = {'raw': (L[..., :3], np.ones(L.shape[:2], bool))}
    else:
        a = L[..., 3]; ys, xs = np.nonzero(a > 200); x0, y0, x1, y1 = max(xs.min() - 8, 0), max(ys.min() - 8, 0), xs.max() + 9, ys.max() + 9
        f = a[y0:y1, x0:x1, None] / 255.0; c = (L[y0:y1, x0:x1, :3] * f + 128 * (1 - f)).astype(np.uint8)
        crops = {'x1': (c, a[y0:y1, x0:x1] > 127), 'x3': (cv2.resize(c, None, fx=3, fy=3, interpolation=cv2.INTER_LANCZOS4), cv2.resize(a[y0:y1, x0:x1], None, fx=3, fy=3) > 127)}
    for v, (img, m) in crops.items():
        f = f'{P}/{name}-{v}.png'; cv2.imwrite(f, img); cv2.imwrite(f[:-4] + '-a.png', m.astype(np.uint8) * 255); np.save(f[:-4] + '.npy', m)
        for c in cards:
            if c not in have: missing.add(c); continue
            res[f'{name}|{v}|{c}'] = run(f, c, name)
bad = {k: v for k, v in res.items() if v['pixcheck'].get('verdict') != 'no copy' or v['pix3'].get('verdict') not in ('no copy', 'clean', 'pass', 'ok')}
out = dict(targets=[t[0] for t in targets], runs=res, no_sku_folder=sorted(missing), flagged=bad)
json.dump(out, open(f'{P}/results-fix1.json', 'w'), indent=1); print('DONE', [t[0] for t in targets], len(res), 'runs', len(bad), 'flagged', sorted(missing))
