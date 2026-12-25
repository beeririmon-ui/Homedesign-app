"""fb148_sweep.py [out.json]: the two FB148 edge gates over the published FB128 / FB130 layers in the site ($0, read only)."""
import glob
import json
import os
import re
import sys

import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_edge as ED  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MORE = re.compile(r'vase|lamp$|basket|cup|bin$|tray|candle|books?|toys|diffuser|brush|stand|dispenser|planter|organizer|stool|clock|vessel|boxes|jar|jug')
NOT = re.compile(r'light|sconce|pendant|umbrella-cover|bookshelf')
frames = {}
for f in glob.glob(os.path.join(REPO, 'assets/renders/**/manifest-wheels-fb1[23]*.json'), recursive=True):
    m = json.load(open(f))
    k = (m['style'], m['room'], m['frame'])
    r = re.search(r'-r(\d+)-', os.path.basename(f))
    r = int(r.group(1)) if r else 1
    if k not in frames or r > frames[k][0]:
        frames[k] = (r, f, m)
out = []
for (st, rm, fr), (_, f, m) in sorted(frames.items()):
    seen = set()
    rows = [dict(r, role='default') for r in m['layers']] + [dict(x, role='default' if x.get('default') else 'option') for w in m.get('wheels', {}).values() for x in w['sets'].values()]
    for r in rows:
        if r['layer'] in seen:
            continue
        seen.add(r['layer'])
        d = os.path.dirname(f)
        L, S = cv2.imread(os.path.join(d, r['layer']), -1), cv2.imread(os.path.join(d, r['shadow']), -1)
        if L is None or S is None:
            out.append(dict(style=st, room=rm, frame=fr, slot=r['slot'], product=r['product'], role=r['role'], error='file missing'))
            continue
        S = S[..., 0] if S.ndim == 3 else S
        s = r['slot']
        g = ED.gates(s, L, S)
        if s not in ED.STANDING and MORE.search(s) and not NOT.search(s):
            g['contact'] = ED.contact(L, S)
            g['ok'] = g['jag']['ok'] and g['contact']['ok']
        fails = [k for k in ('jag', 'contact') if k in g and not g[k]['ok']]
        out.append(dict(style=st, room=rm, frame=fr, slot=s, product=r['product'], role=r['role'], fails=fails, jag=g['jag'], contact=g.get('contact'), layer=os.path.relpath(os.path.join(d, r['layer']), REPO)))
json.dump(out, open(sys.argv[1], 'w'), indent=1, ensure_ascii=False)
bad = [x for x in out if x.get('fails') or x.get('error')]
print(len(out), 'layers', len(bad), 'fail')
for x in bad:
    print(x['style'], x['frame'], x['slot'], x['role'], x.get('fails') or x['error'], (x.get('jag') or {}).get('soft'), (x.get('jag') or {}).get('rough'), (x.get('contact') or {}).get('dark'), x['product'][:50])
