"""MOCK41: the post folder of the FB123 retake passes (qa/qa-fb123-retakes-2026-12-19.json, verdict "pass": each supersedes its
original QA id) and of the post-retake passes (qa/qa-fb123-post-retakes-2026-12-19.json), keyed by QA id: a 512 WebP of every
still that clears check2 2.1 (raw_edge <= 1.0) and the eye (tools/eye.json), with its decision:
  new    QA passed it, through the post and the eye: in now (it supersedes the original take of the same id, never a still on
         the site: none of these ids is published)
  out    not on the site (check2, or the eye)
  alias  zero tokens: one passed still shown for another id whose card is the same product (the same SKU photo set and the
         same option values: make-stills.ts checks the two cards again at build)
  HD_SCRATCH=<scratch> FB123_RAWS=<dir> python3.12 -I -B index_r2.py <result.json>"""
import json, os, sys, hashlib
from collections import Counter
from PIL import Image
REPO = '/home/user/homedesign-app'
OUT = f'{REPO}/assets/renders/fb123-post-r2-2026-12-19'
HERE = os.path.dirname(os.path.abspath(__file__))
RAWS = os.environ['FB123_RAWS']
QA = {'retake': ('qa/qa-fb123-retakes-2026-12-19.json', 'assets/renders/fb123-stills-retake-2026-12-19'),
      'post-retake': ('qa/qa-fb123-post-retakes-2026-12-19.json', 'assets/renders/fb123-post-retake-2026-12-19')}
QAJ = {st: json.load(open(f'{REPO}/{q}')) for st, (q, _) in QA.items()}
RAWIDX = {st: {i['id']: i for i in json.load(open(f'{RAWS}/{d}/index.json'))['items']} for st, (_, d) in QA.items()}
EYE = json.load(open(f'{HERE}/eye.json'))
# zero tokens: the -3 id shows the -2 still (the same SEEDIQ gold 40 cm light, sold by two stores: the same photo set, options
# and in-room option; make-stills.ts compares the two cards again)
ALIAS = {'R-modern-country-hall-studio-still-picture-lights-3': 'R-modern-country-hall-studio-still-picture-lights-2'}
res = json.load(open(sys.argv[1]))
J, R = res['jobs'], res['results']
items = {}
for qid, (st, src, _) in sorted(J.items()):
    r, q, ri = R[qid], QAJ[st][qid], RAWIDX[st].get(qid, {})
    rec = dict(set=st, why=r.get('why', ''), check2=r.get('check'), fade=r.get('fade'), recipe=r.get('recipe'), fill=r.get('fill'),
               card_id=q['card_id'], qa=q['verdict'], qa_file=QA[st][0], src=q['src_path'], sku=ri.get('sku'), option=ri.get('option'),
               raw_sha256=hashlib.sha256(open(os.path.join(RAWS, q['src_path']), 'rb').read()).hexdigest())
    for k in ('rim_clamp', 'first', 'colour_fix', 'mirror'):
        if r.get(k): rec[k] = r[k]
    if q.get('original'): rec.update(supersedes=q['original'], supersedes_original=bool(q.get('supersedes_original')))
    dec = 'new' if r['ok'] and qid not in EYE else 'out'
    if r['ok'] and qid in EYE: rec['why'] = f'eye x1-x2: {EYE[qid]}'
    rec['decision'] = dec
    if dec == 'new':
        rec['use'] = 'fade'; rec['webp'] = f'{qid}.webp'
        Image.open(r['out']).convert('RGB').resize((512, 512), Image.LANCZOS).save(f'{OUT}/{qid}.webp', quality=90, method=6)
    else:
        rec['use'] = 'none'
        if os.path.exists(f'{OUT}/{qid}.webp'): os.remove(f'{OUT}/{qid}.webp')
    rec['ok'] = rec['use'] == 'fade'
    items[qid] = rec
for qid, of in ALIAS.items():
    base = items[of]
    q3 = QAJ['retake'].get(qid, {})
    card = q3.get('card_id')
    rec = dict(set='alias', of=of, card_id=card, qa=f"{of}: {base['qa']} ({base['qa_file']}); its own take: {q3.get('verdict')}",
               decision='alias' if base['ok'] else 'out', use='fade' if base['ok'] else 'none', ok=base['ok'],
               webp=base.get('webp') if base['ok'] else None, src=base['src'], raw_sha256=base['raw_sha256'], check2=base['check2'],
               sku=None, option=None, why='' if base['ok'] else f'{of} is not on the site',
               note='zero tokens: the same SEEDIQ gold 40 cm rechargeable picture light as the -2 card (another store): the same images.urls, '
                    'the same option values, and the in-room gold SKU of both shows the same SKU photo; its own take stays out (QA)')
    items[qid] = rec
counts = dict(Counter(i['decision'] for i in items.values()), ids=len(items), webp=len([f for f in os.listdir(OUT) if f.endswith('.webp')]))
json.dump(dict(id='fb123-post-r2-2026-12-19', date='2026-12-19', raw_edge_max=1.0,
               note='MOCK41: the FB123 retake passes (qa/qa-fb123-retakes-2026-12-19.json; each supersedes its original QA id, and '
                    'R-nordic-boy-studio-still-wall-sconce-4 the FB101 take, which never shows) and the post-retake passes '
                    '(qa/qa-fb123-post-retakes-2026-12-19.json), the raws read-only from the session scratch (their sha256 here). Post as '
                    'MOCK40 (tools/post_r2.py over fb123-post-2026-12-19/tools/post.py: studio.from_raw with the MOCK39 border fade; a '
                    'code-mask recipe where the default tore at the eye, tools/recipes.json; "mirror": a directionless product lit from '
                    'the wrong side, mirrored in code, studio-stills 6, pixcheck by QA on the raw), vanity-sconces-3 with QA\'s colourfix '
                    'toward the card hex #D8C3A5 (colour_fix, exposure-matched dE00 after the fade); gate: check2.py spec 2.1 as MOCK40 '
                    '(raw_edge dL <= 1.0), then the eye at x1-x2 (tools/eye.json). 512 WebP, LANCZOS, q90, method 6. "alias": one still '
                    'shown for another id of the same product. Read by site/tools/make-stills.ts (a source keyed by QA id).',
               counts=counts, items=items), open(f'{OUT}/index.json', 'w'), indent=1)
print(counts)
