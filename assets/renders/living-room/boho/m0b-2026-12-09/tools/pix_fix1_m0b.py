"""pix_fix1_m0b.py (stage 5): pix_m0b.py on the changed layers of s5/out and the raw table-empty-r1 only.\npix_m0b.py: pixcheck + pix3 on every product layer (x1, x3, with the .npy alpha mask) and on the raw var2 returns, against the SKU photos that exist in stills/sup. 0 tokens."""
import os, sys, json, subprocess
import numpy as np, cv2
SP = '/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad'; M0 = f'{SP}/m0-b'; R = sys.argv[1]; P = f'{M0}/s5/pix'; os.makedirs(P, exist_ok=True)
PIXCHECK = '/home/user/homedesign-app/assets/renders/tools/stills/pixcheck.py'; PIX3 = f'{SP}/qa-r2b7/tools/pix3.py'
SUP = f'{SP}/stills/sup'; have = set(os.listdir(SUP))
CARDS = {'accent-sconces': ['wall-sconce-aliexpress-handwoven-rattan-wall-lamp-915640'], 'wall-decor': ['wall-decor-cj-water-hyacinth-round-38'], 'planter': ['planter-cj-seagrass-belly'],
 'sofa-cover': ['bedspread-cj-waffle-gauze-fringe-150x200'], 'cushions': ['cushions-cj-washed-cotton-frayed', 'cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master', 'cushions-cj-cream-cotton-tassel-45', 'sofa-cover-cj-cotton-muslin-fringe'],
 'basket': ['basket-cj-seagrass-belly-xl'], 'table-runner': ['table-runner-aliexpress-boho-macrame-table-runners-263532', 'table-runner-cj-woven-crochet-coffee-stripe-120', 'table-runner-aliexpress-french-linen-stonewash-40x140'],
 'tray': ['desk-tray-cj-acacia-organic-tray-30x20'], 'candle-holders': ['candle-holders-aliexpress-ridged-chamberstick-swan-handle-bronze'], 'bowl': ['bowl-aliexpress-carved-paulownia-dough-bowl-25-223208'],
 'pendant': ['pendant-aliexpress-dense-woven-rattan-dome-pendant'], 'curtains': ['curtains-aliexpress-natural-reed-roller-blind'], 'framed-art': ['framed-art-aliexpress-boho-terracotta-sage-trio-718532']}
RAW = {'hb-r1': f'{M0}/raw/hb-r1.png', 'e1-r1': f'{M0}/s2/raw/e1-r1.jpg', 'e2-r1': f'{M0}/s2/raw/e2-r1.jpg', 'pendant-r1': f'{M0}/s2/raw/pendant-r1.jpg', 'runner-v2-r1': f'{M0}/s2/raw/runner-v2-r1.jpg', 'runner-v3-r1': f'{M0}/s2/raw/runner-v3-r1.jpg', 'plate2-r1': f'{M0}/s2/raw/plate2-r1.png'}
RAWC = {'hb-r1': sum(CARDS.values(), []), 'e1-r1': CARDS['table-runner'][:1] + CARDS['tray'] + CARDS['candle-holders'] + CARDS['bowl'], 'e2-r1': CARDS['sofa-cover'] + CARDS['cushions'], 'pendant-r1': CARDS['pendant'],
        'runner-v2-r1': CARDS['table-runner'][1:2], 'runner-v3-r1': CARDS['table-runner'][2:], 'plate2-r1': sum(CARDS.values(), [])}
def run(img, card, tag):
    env = dict(os.environ, HD_SCRATCH=SP); r = {}; a = img[:-4] + '-a.png'; npy = img[:-4] + '.npy'
    try:
        d = json.loads(subprocess.run(['python3.12', '-I', '-B', PIXCHECK, img, card, a], capture_output=True, text=True, timeout=900, env=env).stdout)
        r['pixcheck'] = dict(verdict=d['verdict'], max_inliers=d['max_inliers'], ncc_hf=d['worst'].get('ncc_hf'))
    except Exception as e: r['pixcheck'] = dict(verdict='ERROR', error=str(e)[:100])
    try:
        o = subprocess.run(['python3.12', '-I', '-B', PIX3, img, f'{SUP}/{card}', npy], capture_output=True, text=True, timeout=1200).stdout
        d = json.loads(o.strip().splitlines()[-1]); r['pix3'] = dict(verdict=d['verdict'], max_inliers=d['max_inliers'], ncc15=d['worst'].get('ncc15'), ncc3=d['worst'].get('ncc3'))
    except Exception as e: r['pix3'] = dict(verdict='ERROR', error=str(e)[:100])
    return r
res = {}; missing = set()
def go(name, path, cards, raw=False):
    L = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if raw:
        im = L[..., :3]; m = np.ones(im.shape[:2], bool)
        if max(im.shape[:2]) > 2800: im = cv2.resize(im, None, fx=.6, fy=.6, interpolation=cv2.INTER_AREA); m = np.ones(im.shape[:2], bool)
        crops = {'raw': (im, m)}
    else:
        a = L[..., 3]; ys, xs = np.nonzero(a > 200); x0, y0, x1, y1 = max(xs.min() - 8, 0), max(ys.min() - 8, 0), xs.max() + 9, ys.max() + 9
        f = a[y0:y1, x0:x1, None] / 255.0; c = (L[y0:y1, x0:x1, :3] * f + 128 * (1 - f)).astype(np.uint8)
        crops = {'x1': (c, a[y0:y1, x0:x1] > 127), 'x3': (cv2.resize(c, None, fx=3, fy=3, interpolation=cv2.INTER_LANCZOS4), cv2.resize(a[y0:y1, x0:x1], None, fx=3, fy=3) > 127)}
    for v, (img, m) in crops.items():
        f = f'{P}/{name}-{v}.png'; cv2.imwrite(f, img); cv2.imwrite(f[:-4] + '-a.png', m.astype(np.uint8) * 255); np.save(f[:-4] + '.npy', m)
        for c in cards:
            if c not in have: missing.add(c); continue
            res[f'{name}|{v}|{c}'] = run(f, c, name)
    json.dump(dict(runs=res, no_sku_folder=sorted(missing)), open(f'{P}/results.json', 'w'), indent=1)
CH = json.load(open(f'{M0}/s5/checks-fix1.json'))['changed_vs_repo']   # fix1: only the changed / new product layers and the raw return
for rel in sorted(CH):
    if not rel.startswith('layers/') or rel.split('/')[1] not in CARDS: continue
    slot, fn = rel.split('/')[1], rel.split('/')[2]; c = [x for x in CARDS[slot] if fn[:-4] == x] if slot == 'table-runner' else CARDS[slot]
    go(f'{slot}-{fn[:-4][:30]}', f'{R}/{rel}', c)
go('table-empty-r1', f'{M0}/s5/raw/table-empty-r1.jpg', CARDS['table-runner'][:1] + CARDS['tray'] + CARDS['candle-holders'] + CARDS['bowl'], raw=True)
bad = {k: v for k, v in res.items() if v['pixcheck'].get('verdict') != 'no copy' or v['pix3'].get('verdict') not in ('no copy', 'clean', 'pass', 'ok')}
json.dump(dict(runs=res, no_sku_folder=sorted(missing), flagged=bad), open(f'{P}/results.json', 'w'), indent=1); print('DONE', len(res), 'runs', len(bad), 'flagged', sorted(missing))
