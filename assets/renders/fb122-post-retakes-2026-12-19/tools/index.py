"""MOCK38: the post folder of the retakes: 512 WebP of every still that cleared check2 and the eye, index.json keyed by QA id."""
import json, os, hashlib
from PIL import Image
REPO = '/home/user/homedesign-app'
OUT = f'{REPO}/assets/renders/fb122-post-retakes-2026-12-19'
os.makedirs(OUT, exist_ok=True)
qa = json.load(open(f'{REPO}/qa/qa-fb122-retakes-2026-12-19.json'))
res = json.load(open('result.json'))
fixes = {json.load(open(f))['stem']: json.load(open(f)) for f in ('fx-navy.json', 'fx-olive.json', 'fx-clay.json')}
COLOUR_IDS = {'R-boho-kitchen-studio-still-centerpiece-vase-1', 'R-boho-master-studio-still-throw-2',
              'R-mediterranean-bath-studio-still-shower-curtain-7', 'R-modern-country-bath-studio-still-shower-curtain-7'}
EYE = {
    'R-modern-country-master-studio-still-nightstand-vase-2': 'product torn: the code matte lost the lit side of the white pitcher (a backdrop-coloured bite down its front)',
    'R-modern-country-work-studio-still-desk-vase-3': 'product torn: the code matte lost the lit side of the white pitcher (a backdrop-coloured bite down its front)',
    'R-nordic-bath-studio-still-vanity-vase-3': 'product torn: the code matte lost the lit left side of the white vase',
    'R-mediterranean-work-studio-still-desk-lamp-3': 'product torn: a jagged bite out of the left of the linen shade',
    'R-mediterranean-kitchen-studio-still-condiment-set-1': 'product torn: a bite out of the bottle beside the handle',
    'R-modern-country-master-studio-still-bedside-sconces-2': 'backdrop: the wall shadow ends in a hard rectangular block round the pair',
}
items = {}
for job, v in sorted(qa.items()):
    if v['verdict'] != 'pass' and job not in COLOUR_IDS: continue
    src = v['src_path']; stem = os.path.basename(src)[:-4]; r = res.get(src)
    rec = dict(card_id=v['card_id'], qa=v['verdict'], src=src, raw_sha256=hashlib.sha256(open(f'{REPO}/{src}', 'rb').read()).hexdigest())
    if v.get('retake_id'): rec['retake_id'] = v['retake_id']
    if r is None: rec.update(ok=False, why='not through the post')
    elif not r['ok']: rec.update(ok=False, why=r['why'], check2=r.get('check'))
    elif stem in EYE: rec.update(ok=False, why=f'eye x1-x2 (frontend-dev, MOCK38): {EYE[stem]}', check2=r['check'])
    else:
        rec.update(ok=True, check2=r['check'], webp=f'{stem}.webp')
        if stem in fixes:
            f = fixes[stem]; last = f['history'][-1]
            rec['colour_fix'] = dict(tool='assets/renders/tools/wheel/colourfix2.py', fix=f['colour_fix']['fix'], sku_photo=f['sku'], sel=f['sel'],
                                     de00_before=f['history'][0]['de00_exp'], de00_after=last['de00_exp'], de00_raw_after=last['de00'], measure='check2.py exposure-matched dE00 vs the SKU-option photo')
            if last['de00_exp'] > 3.5: rec.update(ok=False, why=f"colour: dE00 {last['de00_exp']} > 3.5 after colourfix2"); rec.pop('webp')
        if rec['ok'] and not os.path.exists(f'{OUT}/{stem}.webp'):
            Image.open(r['out']).convert('RGB').resize((512, 512), Image.LANCZOS).save(f'{OUT}/{stem}.webp', quality=90, method=6)
    items[job] = rec
json.dump(dict(id='fb122-post-retakes-2026-12-19', date='2026-12-19',
               note='MOCK38: the studio post of the Gemini retakes QA passed (qa/qa-fb122-retakes-2026-12-19.json, verdict pass; keyed by QA id, a shared still serves each id QA passed with it), plus the 4 borderline colour ids put through colourfix2 and re-measured (dE00 <= 3.5, exposure-matched, vs the SKU-option photo; marked colour_fix). Same post as fb122-post-2026-12-18: studio.py from_raw (code mask), check2.py spec 2.1 (backdrop 92/1/7 +-1, halo up/left dL p99 <= 1.0 (1.5 a lamp), product r <= 0.46, shadow r <= 0.48, fill 0.68-0.76, centre +-2%), then the eye at x1-x2. 512 WebP, LANCZOS, q90, method 6. Read by site/tools/make-stills.ts.',
               counts=dict(ids=len(items), clear=sum(i['ok'] for i in items.values()), webp=len([f for f in os.listdir(OUT) if f.endswith('.webp')]),
                           eye_dropped=sum('eye x1' in i.get('why', '') for i in items.values()), colour_fixed=sum('colour_fix' in i and i['ok'] for i in items.values())),
               items=items), open(f'{OUT}/index.json', 'w'), indent=1)
print(json.load(open(f'{OUT}/index.json'))['counts'])
