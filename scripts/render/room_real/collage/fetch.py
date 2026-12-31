"""Seller photos of the exact SKU for the mediterranean master and the boho living room ($0, scratch only, one request a second).
Every address comes from data/products cards or docs/qa/variants-truth-2026-12-31.json. python3.12 -I fetch.py -> $HD_C71/ref/<card>/{sku-<sku>,p0..p5}.jpg + ref/index.json"""
import glob, json, os, re, time, urllib.request
R = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../..')) + '/'
S = os.environ.get('HD_C71', '/tmp/claude-0/s/413234451779/scratchpad/collage71') + '/'
HOSTS = ('ae01.alicdn.com', 'cf.cjdropshipping.com', 'oss-cf.cjdropshipping.com', 'frontend.cjdropshipping.com')
EXTRA = [('nightstand-tray-aliexpress-acacia-rounded-rect-tray-30x20-454644', '12000044904454644'), ('cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master', '12000048653852333'),
         ('table-runner-aliexpress-french-linen-stonewash-40x140', '12000044133070199'), ('candle-holders-cj-ceramic-chamberstick-beige-pair', 'CJJT141541304DW'), ('open-shelf-ceramics-cj-patina-clay-pitcher-and-jar', 'CJJT316296203CX'),
         ('framed-art-cj-fb67-0432', ''), ('basket-cj-seagrass-belly-xl', '')]


def main():
    idx = {}
    for f in glob.glob(R + 'data/products/**/*.json', recursive=True):
        try: c = json.load(open(f)); idx.setdefault(c['id'], c)
        except Exception: pass
    T = json.load(open(R + 'docs/qa/variants-truth-2026-12-31.json')); W = {}
    for i in T['items']:
        if i['room'] not in ('mediterranean-master', 'boho-living'): continue
        w = W.setdefault(i['product'], []); s = i['sku_to_use']; s = s if isinstance(s, list) else re.split(r'[^A-Za-z0-9\-]+(?=C?\w)', str(s))
        w.append((str(s[0]), i['photo_url'])); w += [(None, u) for u in i.get('more_photos') or []]
    for i in T['boho_living_planned_options']['items']:
        if i['verdict'] == 'ready': W.setdefault(i['product'], []).append((i['sku'], None))
    for c, s in EXTRA: W.setdefault(c, []).append((s, None))
    out = {}; n = 0
    for card, jobs in W.items():
        c = idx.get(card) or next((idx[k] for k in idx if k.startswith(card) or card.startswith(k)), None)
        if not c: print('no card', card); continue
        sk = {str(q['id']): q for q in (c.get('options') or {}).get('skus') or []}; u = []
        for s, a in jobs:
            if s and s in sk and sk[s].get('image'): u.append(('sku-' + s, sk[s]['image']))
            elif a: u.append(('sku-' + s if s else 'm', a))
            elif s: print('  no sku picture', card, s, len(sk))
        u += [(f'p{k}', a) for k, a in enumerate(((c.get('images') or {}).get('urls') or [])[:6])]; seen = {}; d = S + 'ref/' + card; os.makedirs(d, exist_ok=True)
        for k, (nm, a) in enumerate(u):
            if nm == 'm': nm = f'm{k}'
            if a in seen or a.split('/')[2] not in HOSTS: 
                if a.split('/')[2] not in HOSTS: print('  host', a.split('/')[2])
                continue
            p = f'{d}/{nm}.jpg'; seen[a] = nm
            if os.path.exists(p): continue
            try:
                b = urllib.request.urlopen(urllib.request.Request(a, headers={'User-Agent': 'image-fetch/1.0'}), timeout=20).read(8_000_000); open(p, 'wb').write(b); n += 1
            except Exception as e: print('  no', card, nm, type(e).__name__, flush=True)
            time.sleep(1)
        out[card] = dict(dims=c.get('dimensions_cm'), photos={v: k for k, v in seen.items()})
    json.dump(out, open(S + 'ref/index.json', 'w'), indent=1); print('got', n, 'cards', len(out))


main()
