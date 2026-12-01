"""card.py <card_id> [filter]: the card's facts (read-only) for the faithfulness check"""
import json, glob, sys
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import REPO  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
cid = sys.argv[1]; flt = sys.argv[2] if len(sys.argv) > 2 else None
f = glob.glob(f'{REPO}/data/products/**/{cid}.json', recursive=True)[0]
d = json.load(open(f))
print('==', f.replace(REPO + '/', ''))
for k in ('name', 'dimensions_cm', 'colors', 'materials', 'texture', 'finish', 'lighting', 'price', 'status', 'notes', 'placement'):
    if k in d:
        print(f'{k}:', json.dumps(d[k], ensure_ascii=False)[:900])
o = d.get('options') or {}
print('axes:', json.dumps(o.get('axes'), ensure_ascii=False)[:600])
print('default_sku:', o.get('default_sku'))
for i, s in enumerate(o.get('skus', [])):
    v = json.dumps(s.get('values'), ensure_ascii=False)
    if flt is None or flt.lower() in v.lower() or s.get('id') == o.get('default_sku'):
        print(f'  [{i}] sku', s.get('id'), v, (s.get('image') or '')[-60:], {k: s[k] for k in s if k not in ('id', 'values', 'image')})
print('images:', len((d.get('images') or {}).get('urls', [])), json.dumps({k: v for k, v in (d.get('images') or {}).items() if k != 'urls'}, ensure_ascii=False)[:400])
