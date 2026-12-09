"""pix_m0mc.py: the supplier-pixel gate of M0-MC on every product layer, 0 tokens (the method of qa-pool/tools/pixrun.sh).
  python3.12 -I -B pix_m0mc.py <repo m0mc folder> <scratch m0-mc>
For each product layer (and set C): the crop at x1 over mid grey with its alpha, the same at x3 (Lanczos), and the raw var2 return it was
cut from (the hero, or the edit through its crop box); each run through the repo pixcheck.py and QA's pix3.py against every SKU photo of
each card in the layer, in scratch only (python3.12 -I). Writes <scratch>/pix/results.json. The rug (no SKU) and the fixed furniture
(not sold) have no supplier photos and are not run."""
import json, os, subprocess, sys
import numpy as np, cv2

SP = os.environ.get('HD_SCRATCH', '/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad')
PIXCHECK = '/home/user/homedesign-app/assets/renders/tools/stills/pixcheck.py'
PIX3 = f'{SP}/qa-r2b7/tools/pix3.py'
F = '166217'
CARDS = {
    'curtains': ['curtains-aliexpress-linen-blend-s-fold-180502'], 'framed-art': ['framed-art-aliexpress-misty-landscape-386242-work'],
    'accent-sconces': ['bedside-sconces-aliexpress-ceramic-drum-brass-pair-543696'], 'wall-decor': ['wall-decor-cj-braided-corn-husk-round-40'],
    'picture-lights': ['picture-lights-aliexpress-seediq-gold-rechargeable-40-701741'], 'vase': ['vase-cj-whitewashed-terracotta-amphora-28'],
    'floor-lamp': ['floor-lamp-aliexpress-turned-solid-wood-floor-lamp-with-pleated'], 'sofa-cover': ['throw-cj-cotton-waffle-ruffle-khaki-150x200'],
    'cushions/set-A': ['cushions-aliexpress-farmhouse-floral-pillow-covers-166217', 'cushions-cj-knitted-chenille-bean-green', 'sofa-cover-cj-cotton-muslin-fringe'],
    'cushions/set-C': ['cushions-aliexpress-farmhouse-floral-pillow-covers-166217', 'cushions-cj-wide-wale-corduroy', 'bedspread-cj-muslin-blanket-beige-150x200'],
    'basket': ['basket-zendrop-seagrass-belly-38x34'], 'table-runner': ['table-runner-aliexpress-french-linen-stonewash-40x140'],
    'tray': ['desk-tray-aliexpress-bamboo-round-tray-with-scalloped-edge'], 'bowl': ['bowl-cj-speckled-ivory-wide-bowl-21'],
    'candle-holders': ['candle-holders-cj-ceramic-chamberstick-beige-pair'], 'pendant': ['pendant-aliexpress-pleated-cone-shade-41'],
}
RAW = {  # the raw return each layer was cut from: (file, crop box in canvas px or None for the full hero)
    'hero': ('dl/hmc-r1.png', None), 'e1': ('edits/e1-r1.jpg', (762, 933, 1578, 1392)), 'e2': ('edits/e2-r1.jpg', (491, 276, 2720, 1530)),
    'e3': ('edits/e3-r1.jpg', (109, 0, 1795, 948)), 'setc': ('edits/setc-r1.jpg', (491, 276, 2720, 1530)),
}
SRC = {'tray': 'e1', 'bowl': 'e1', 'candle-holders': 'e1', 'cushions/set-A': 'e2', 'cushions/set-C': 'setc', 'wall-decor': 'e3',
       'pendant': 'e3', 'accent-sconces': 'e3', 'floor-lamp': 'e3', 'framed-art': 'e3', 'picture-lights': 'e3'}


def layer_path(R, k):
    if '/' in k: return f'{R}/layers/{k}.png'
    d = f'{R}/layers/{k}'; return os.path.join(d, sorted(os.listdir(d))[0])


def prep(R, S, k):
    P = f'{S}/pix'; os.makedirs(P, exist_ok=True); n = k.replace('/', '-')
    L = cv2.imread(layer_path(R, k), cv2.IMREAD_UNCHANGED); a = L[..., 3]
    ys, xs = np.nonzero(a > 200); x0, y0, x1, y1 = max(xs.min() - 8, 0), max(ys.min() - 8, 0), xs.max() + 9, ys.max() + 9
    f = a[y0:y1, x0:x1, None] / 255.0; c = (L[y0:y1, x0:x1, :3] * f + 128 * (1 - f)).astype(np.uint8)
    out = {}
    for v, img, m in (('x1', c, a[y0:y1, x0:x1] > 127),
                      ('x3', cv2.resize(c, None, fx=3, fy=3, interpolation=cv2.INTER_LANCZOS4),
                       cv2.resize(a[y0:y1, x0:x1], None, fx=3, fy=3) > 127)):
        cv2.imwrite(f'{P}/{n}-{v}.png', img); cv2.imwrite(f'{P}/{n}-{v}-a.png', m.astype(np.uint8) * 255); np.save(f'{P}/{n}-{v}.npy', m)
        out[v] = f'{P}/{n}-{v}.png'
    rf, cb = RAW[SRC.get(k, 'hero')]; im = cv2.imread(f'{S}/{rf}'); Hh, Ww = im.shape[:2]
    if cb is None: rx0, ry0, rx1, ry1 = max(x0 - 20, 0), max(y0 - 20, 0), min(x1 + 20, Ww), min(y1 + 20, Hh)
    else:
        s = Ww / (cb[2] - cb[0])
        rx0, ry0, rx1, ry1 = [int(round(v)) for v in ((x0 - cb[0] - 20) * s, (y0 - cb[1] - 20) * s, (x1 - cb[0] + 20) * s, (y1 - cb[1] + 20) * s)]
        rx0, ry0, rx1, ry1 = max(rx0, 0), max(ry0, 0), min(rx1, Ww), min(ry1, Hh)
    rc = im[ry0:ry1, rx0:rx1]; cv2.imwrite(f'{P}/{n}-raw.png', rc); cv2.imwrite(f'{P}/{n}-raw-a.png', np.full(rc.shape[:2], 255, np.uint8))
    np.save(f'{P}/{n}-raw.npy', np.ones(rc.shape[:2], bool)); out['raw'] = f'{P}/{n}-raw.png'
    return out, dict(bbox=[int(x0), int(y0), int(x1), int(y1)], raw=rf, raw_crop=[int(rx0), int(ry0), int(rx1), int(ry1)])


def run(img, card):
    env = dict(os.environ, HD_SCRATCH=SP); a = img[:-4] + '-a.png'; npy = img[:-4] + '.npy'; r = {}
    try:
        o = subprocess.run(['python3.12', '-I', '-B', PIXCHECK, img, card, a], capture_output=True, text=True, timeout=900, env=env).stdout
        d = json.loads(o); r['pixcheck'] = dict(verdict=d['verdict'], max_inliers=d['max_inliers'], ncc_hf=d['worst'].get('ncc_hf'), photo=d['worst'].get('photo'))
    except Exception as e: r['pixcheck'] = dict(verdict='ERROR', error=str(e)[:120])
    try:
        o = subprocess.run(['python3.12', '-I', '-B', PIX3, img, f'{SP}/stills/sup/{card}', npy], capture_output=True, text=True, timeout=1200).stdout
        d = json.loads(o.strip().splitlines()[-1]); w = d['worst']
        r['pix3'] = dict(verdict=d['verdict'], max_inliers=d['max_inliers'], ncc15=w.get('ncc15'), ncc3=w.get('ncc3'), photo=w.get('photo'))
    except Exception as e: r['pix3'] = dict(verdict='ERROR', error=str(e)[:120])
    return r


if __name__ == '__main__':
    R, S = sys.argv[1:3]; res = {}
    for k, cards in CARDS.items():
        files, meta = prep(R, S, k); res[k] = dict(meta=meta, runs={})
        for v, f in files.items():
            for c in cards:
                res[k]['runs'][f'{v}|{c}'] = run(f, c)
        json.dump(res, open(f'{S}/pix/results.json', 'w'), indent=1); print(k, flush=True)
    bad = [(k, r) for k, v in res.items() for r, x in v['runs'].items() if x['pixcheck'].get('verdict') != 'no copy' or x['pix3'].get('verdict') not in ('no copy', 'clean', 'pass', 'ok')]
    print(json.dumps(dict(layers=len(res), runs=sum(len(v['runs']) for v in res.values()), flagged=bad[:20])))
