"""sup.py: gather a card's supplier photos from the site's offline cache into the scratch (never into the repo).
usage: python3.12 -I sup.py <card_id> [<card_id> ...]  -> wr1/sup/<card_id>/NN-<kind>.jpg and wr1/sup/<card_id>/index.json
Only cached originals are copied (no download). The SKU image of each option comes first, tagged with its option values."""
import hashlib, json, os, sys, glob
from PIL import Image
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import REPO, ST as WR  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
CACHE = REPO + '/site/.cache/supplier-images'
h = lambda u: hashlib.sha256(u.encode()).hexdigest()[:24]


def card_path(cid):
    f = glob.glob(f'{REPO}/data/products/**/{cid}.json', recursive=True)
    return f[0] if f else None


def gather(cid):
    f = card_path(cid)
    if not f:
        return dict(card=cid, error='no card')
    d = json.load(open(f))
    urls = []
    for s in ((d.get('options') or {}).get('skus') or []):
        if s.get('image'):
            urls.append((s['image'], 'sku:' + s.get('id', '') + ':' + json.dumps(s.get('values', {}), ensure_ascii=False)))
    for u in (d.get('images') or {}).get('urls', []):
        urls.append((u, 'gallery'))
    out = os.path.join(WR, 'sup', cid)
    os.makedirs(out, exist_ok=True)
    idx, seen = [], set()
    for i, (u, kind) in enumerate(urls):
        if u in seen:
            continue
        seen.add(u)
        src = os.path.join(CACHE, h(u) + '.bin')
        rec = dict(i=i, url=u, kind=kind, cached=os.path.exists(src))
        if rec['cached']:
            try:
                im = Image.open(src).convert('RGB')
                p = os.path.join(out, f'{i:02d}.jpg')
                im.save(p, quality=92)
                rec.update(file=p, size=im.size)
            except Exception as e:  # noqa
                rec['error'] = str(e)[:80]
        idx.append(rec)
    json.dump(dict(card=cid, card_file=os.path.relpath(f, REPO), photos=idx), open(os.path.join(out, 'index.json'), 'w'), indent=1, ensure_ascii=False)
    return dict(card=cid, n=len(idx), cached=sum(r['cached'] for r in idx))


if __name__ == '__main__':
    for c in sys.argv[1:]:
        print(json.dumps(gather(c)))
