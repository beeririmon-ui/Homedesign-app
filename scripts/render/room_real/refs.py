"""Listing photos of the exact variant in each room ($0, scratch only: seller pixels never enter the repo). python3.12 -I refs.py list|get
$HD_PREP/ref/<card>/sku-<sku>.jpg = the picture of the variant that stands in the room; p0..p3 = the card's own first pictures. One request a second."""
import glob, json, os, re, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geo2 import R, FR
from truth import T, STYLE, S, expand


# the variant that stands in THIS room where the card's in_room mark names another one (site tour `variants`, or what the truth sheet asks for)
OVR = {('boho-living', 'cushions-cj-washed-cotton-frayed'): 'rust-orange 50x50', ('japandi-master', 'cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master'): 'dark-grey-1pcs 30x50', ('boho-living', 'cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master'): 'olive-green-1pcs 30x50',
       ('modern-country-kitchen', 'tea-towel-aliexpress-pure-linen-towel-38x55'): 'moss-green 2pc', ('modern-country-bath', 'hand-towel-aliexpress-pure-linen-towel-38x55'): 'linen 2pc', ('modern-country-kitchen', 'table-runner-aliexpress-french-linen-stonewash-40x140'): 'sage-green 40x180',
       ('modern-country-bath', 'toothbrush-cup-cj-reactive-glaze-tumbler-7'): 'flowing-clouds', ('mediterranean-kitchen', 'table-runner-aliexpress-french-linen-stonewash-40x140'): 'caramel 40x240'}


def cards():
    idx = {}
    for f in glob.glob(R + 'data/products/**/*.json', recursive=True):
        try: c = json.load(open(f)); idx.setdefault(c['id'], c)
        except Exception: pass
    return idx


def find(idx, card):
    if card in idx: return card
    k = card.split(' ')[0]; p = [i for i in idx if i.startswith(k)]
    while not p and '-' in k: k = k.rsplit('-', 1)[0]; p = [i for i in idx if i.startswith(k)]
    return min(p, key=len) if p else None


def wanted():
    idx = cards(); W = {}
    for room, r in T.items():
        sku = {}
        for f in r['frames']:
            j = json.load(open(R + f'site/tools/tour/{FR[f]}.{STYLE(room)}.json')); p = j.get('fb148')
            if p:
                for l in json.load(open(R + p))['layers']: sku.setdefault(l['product'], l.get('sku'))
        for slot, card, *_ in expand(room):
            if not card or card == 'placeholder': continue
            i = find(idx, card)
            if not i: W.setdefault(card, dict(rooms=[], slots=[], skus={}, missing=True))['rooms'].append(room); continue
            c = idx[i]; sk = (c.get('options') or {}).get('skus') or []; s = sku.get(card) or next((q['id'] for q in sk if q.get('in_room')), None) or (c.get('supplier') or {}).get('sku')
            if (room, i) in OVR: s = next((q['id'] for q in sk if set(OVR[room, i].split()) <= set(map(str, q['values'].values()))), s)
            q = next((q for q in sk if str(q['id']) == str(s)), None); w = W.setdefault(i, dict(rooms=[], slots=[], skus={}, urls=(c.get('images') or {}).get('urls') or [], dims=c.get('dimensions_cm'), name=c['name'], colors=c.get('colors')))
            if room not in w['rooms']: w['rooms'].append(room)
            if slot not in w['slots']: w['slots'].append(slot)
            w['skus'][str(s)] = dict(rooms=w['skus'].get(str(s), {}).get('rooms', []) + [room], values=q and q.get('values'), image=q and q.get('image'), found=bool(q))
    return W


def get():
    W = wanted(); json.dump(W, open(S + 'refs.json', 'w'), indent=1, ensure_ascii=False); t0 = time.time(); n = 0
    for i, w in W.items():
        d = S + 'ref/' + i; os.makedirs(d, exist_ok=True); seen = set()
        jobs = [(f'sku-{re.sub("[^A-Za-z0-9]", "", s)}', v['image']) for s, v in w['skus'].items() if v['image']] + [(f'p{k}', u) for k, u in enumerate(w.get('urls', [])[:4])]
        for name, u in jobs:
            p = f'{d}/{name}.jpg'
            if u in seen or os.path.exists(p) or not u.startswith('https://'): seen.add(u); continue
            seen.add(u)
            try:
                b = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'image-fetch/1.0'}), timeout=15).read(8_000_000); open(p, 'wb').write(b); n += 1
            except Exception as e: print('no', i, name, type(e).__name__, flush=True)
            time.sleep(1)
    print('done', n, round(time.time() - t0), 's')


if __name__ == '__main__':
    if sys.argv[1] == 'get': get()
    else:
        for i, w in wanted().items(): print(i, w['rooms'], {k: (v['values'], v['found'], bool(v['image'])) for k, v in w['skus'].items()} if not w.get('missing') else 'MISSING')
