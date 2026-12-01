"""cardx.py <card>...: compact facts: name, dims, colours, the default (in_room) SKU values and its photo index, set wording in the notes"""
import json, glob, sys, re, os
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import REPO, ST as WR  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
for cid in sys.argv[1:]:
    f = glob.glob(f'{REPO}/data/products/**/{cid}.json', recursive=True)
    if not f:
        print('==', cid, 'NO CARD'); continue
    d = json.load(open(f[0])); o = d.get('options') or {}
    dsku = o.get('default_sku')
    inr = [s for s in o.get('skus', []) if s.get('in_room') or s.get('id') == dsku]
    ix = json.load(open(f'{WR}/sup/{cid}/index.json'))['photos']
    def pidx(url):
        return [r['i'] for r in ix if r['url'] == url]
    print('==', cid, '|', f[0].split('products/')[1])
    print('  name:', (d.get('name') or '')[:150])
    print('  dims:', d.get('dimensions_cm'), 'colors:', (d.get('colors') or {}).get('dominant_hex'), (d.get('colors') or {}).get('secondary_hex'), '| mat:', str(d.get('materials'))[:90])
    for s in inr[:3]:
        print('  sku:', s.get('id'), s.get('values'), 'photo#', pidx(s.get('image')), 'price', (s.get('price') or {}).get('amount'))
    n = d.get('notes') or ''
    hits = [m.group(0) for m in re.finditer(r'[^.;]{0,90}\b(set|pair|pcs|piece|pieces|includ|2 ?x|x ?2|3 ?pcs|unit|lid|stick|reed|zemach|ציפ|זוג|סט)\b[^.;]{0,90}', n, re.I)]
    print('  notes:', n[:220].replace('\n', ' '))
    for h in hits[:4]:
        print('   ~', h.strip()[:200])
    print('  photos:', [(r['i'], 'S' if r['kind'].startswith('sku') else 'g') for r in ix if r.get('file')][:16])
