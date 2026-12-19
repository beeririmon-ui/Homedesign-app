"""MOCK40: the post folder of the FB123 stills and of the re-masked stills on the site: a 512 WebP of every still that clears
check2 2.1 (with raw_edge <= 1.0) and the eye, and index.json keyed by QA id, with each id's decision:
  new        fb123: QA passed it (or a borderline colour that colourfix2 brought within dE00 3.5 of the card hex); in now
  kept       fb123: an id already on the site (MOCK38/39): the published still stands (never replaced)
  remade     remask: a still on the site, re-posted from its raw with a fixed code mask (tools/recipes.py); this folder's webp
  off        remask: still not clean; off the site, its product falls back as before MOCK37
  out        not on the site (check2, or the eye: tools/eye.json)
  HD_SCRATCH=<scratch> FB123_RAWS=<dir> python3.12 -I -B index.py <result.json>"""
import json, os, sys, hashlib
from collections import Counter
from PIL import Image
REPO = '/home/user/homedesign-app'
OUT = f'{REPO}/assets/renders/fb123-post-2026-12-19'
HERE = os.path.dirname(os.path.abspath(__file__))
RAWS = os.environ['FB123_RAWS']
QA = json.load(open(f'{REPO}/qa/qa-fb123-stills-2026-12-19.json'))
RAWIDX = {i['id']: i for i in json.load(open(f'{RAWS}/assets/renders/fb123-stills-new-2026-12-19/index.json'))['items']}
FADE = json.load(open(f'{REPO}/assets/renders/fb122-post-fade-2026-12-19/index.json'))['items']
EYE = json.load(open(f'{HERE}/eye.json'))
res = json.load(open(sys.argv[1]))
J, R = res['jobs'], res['results']
items = {}
for qid, (st, src, _) in sorted(J.items()):
    r = R[qid]
    rec = dict(set=st, why=r.get('why', ''), check2=r.get('check'), fade=r.get('fade'), recipe=r.get('recipe'), fill=r.get('fill'))
    if r.get('rim_clamp'): rec['rim_clamp'] = r['rim_clamp']
    if r.get('first'): rec['first'] = r['first']
    if st == 'fb123':
        q = QA[qid]; ri = RAWIDX.get(qid, {})
        rec.update(card_id=q['card_id'], qa=q['verdict'], src=q['src_path'], sku=ri.get('sku'), option=ri.get('option'),
                   raw_sha256=hashlib.sha256(open(src, 'rb').read()).hexdigest())
        if r.get('colour_fix'): rec['colour_fix'] = r['colour_fix']
        live = FADE.get(qid)
        if live and live.get('use') in ('fade', 'old'):
            dec = 'kept'; rec['why'] = f"already on the site ({live['set']}, {live['decision']}): never replaced"
        elif r['ok'] and qid not in EYE:
            dec = 'new'
        else:
            dec = 'out'
            if r['ok']: rec['why'] = f'eye x1-x2: {EYE[qid]}'
    else:
        f = FADE[qid]
        rec.update(card_id=f['card_id'], src=f['src'], raw_sha256=f['raw_sha256'], before=dict(set=f['set'], decision=f['decision'], webp=f.get('webp')))
        for k in ('qa', 'colour_fix', 'retake_id'):
            if f.get(k): rec[k] = f[k]
        dec = 'remade' if r['ok'] and qid not in EYE else 'off'
        if dec == 'off':
            rec['why'] = rec['why'] or f'eye x1-x2: {EYE[qid]}'
            rec['note'] = 'off the site: its product falls back as before MOCK37 (no studio still)'
    rec['decision'] = dec
    if dec in ('new', 'remade'):
        rec['use'] = 'fade'; rec['webp'] = f'{qid}.webp'
        Image.open(r['out']).convert('RGB').resize((512, 512), Image.LANCZOS).save(f'{OUT}/{qid}.webp', quality=90, method=6)
    else:
        rec['use'] = 'none' if dec in ('off', 'out') else 'old'
        if os.path.exists(f'{OUT}/{qid}.webp'): os.remove(f'{OUT}/{qid}.webp')
    rec['ok'] = rec['use'] == 'fade'
    items[qid] = rec
counts = dict(Counter(i['decision'] for i in items.values()), ids=len(items), webp=len([f for f in os.listdir(OUT) if f.endswith('.webp')]))
json.dump(dict(id='fb123-post-2026-12-19', date='2026-12-19', raw_edge_max=1.0,
               note='MOCK40: (1) the FB123 stills QA passed (qa/qa-fb123-stills-2026-12-19.json; the raws stay in the session scratch, '
                    'their sha256 here), and boho-hall/basket-3 (QA borderline colour) with a colourfix2 toward the card dominant #B5A68C '
                    '(colour_fix, exposure-matched dE00 after the fade); (2) the stills on the site whose matte tore and the two Mediterranean '
                    'kitchen bench pads, re-posted from their raws with a code-mask recipe (tools/recipes.py). Post: studio.from_raw with the '
                    'MOCK39 border fade (fill 0.72, or 0.68 for a still whose corners or shadow left the circle: spec 2.1 runs 0.68-0.76); gate: '
                    'check2.py spec 2.1 as MOCK39 (backdrop 92/1/7 +-1, halo up/left dL p99 <= 1.0 (1.5 a lamp), product r <= 0.46, shadow r '
                    '<= 0.48, fill 0.68-0.76, centre +-2%, raw_edge dL <= 1.0), then the eye at x1-x2 (tools/eye.json). 512 WebP, LANCZOS, q90, '
                    'method 6. Read by site/tools/make-stills.ts: "remask" records override the MOCK39 fade index by QA id; "fb123" records are a '
                    'new source keyed by QA id.',
               counts=counts, items=items), open(f'{OUT}/index.json', 'w'), indent=1)
print(counts)
