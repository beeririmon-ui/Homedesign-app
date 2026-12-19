"""MOCK39: the post folder of the border fade: 512 WebP of every still the fade changed and that still clears check2 2.1, the
raw-border edge check and the eye; index.json keyed by QA id, with each id's decision:
  faded      published before, re-posted with the fade (this folder's webp)
  unchanged  published before; the raw fills the square and the mask cuts no shadow, the fade is a no-op: the old file stands
  kept-old   published before; the faded still fails the gate or the eye: the old file stands (listed)
  new        not published before (MOCK38 check2 shadow r, or the sconces pair's hard block); in now (this folder's webp)
  remade     the cream tassel cushion: a new code mask from its raw (MOCK39 item 2)
  out        not published, before or now (why)
  HD_SCRATCH=<scratch> python3.12 -I -B index.py <result.json>"""
import json, os, sys, hashlib
import numpy as np, cv2
from PIL import Image
REPO = '/home/user/homedesign-app'
OUT = f'{REPO}/assets/renders/fb122-post-fade-2026-12-19'
P37 = 'assets/renders/fb122-post-2026-12-18'
P38 = 'assets/renders/fb122-post-retakes-2026-12-19'
sys.path.insert(0, f'{REPO}/assets/renders/tools/stills')
import studio  # noqa: E402
CUSHION = 'R-boho-boy-studio-still-cushions-1'
# the eye at x1-x2 (frontend-dev, MOCK39), on each still the fade changed and each candidate: a still listed here is not used
EYE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'eye.json')))
res = json.load(open(sys.argv[1]))
QA38 = json.load(open(f'{REPO}/qa/qa-fb122-retakes-2026-12-19.json'))
J, R = res['jobs'], res['results']
old37 = json.load(open(f'{REPO}/{P37}/index.json'))['items']
old38 = json.load(open(f'{REPO}/{P38}/index.json'))['items']


def product_dE(new_webp, old_webp, mask_png):
    """mean dE76 on the product core (the mask eroded, off the shadow-like pixels) between the new 512 webp and the old one
    (both through the same encoder): the fade must not touch the product"""
    a = np.asarray(Image.open(new_webp).convert('RGB')).astype(np.float32) / 255
    b = np.asarray(Image.open(old_webp).convert('RGB')).astype(np.float32) / 255
    m = np.asarray(Image.open(mask_png).convert('L').resize((512, 512), Image.NEAREST)) > 127
    core, _ = studio.product_core(a, m)
    core = cv2.erode(core.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    if core.sum() < 100: return None
    d = np.linalg.norm(studio.lab(a)[core] - studio.lab(b)[core], axis=-1)
    return dict(mean=round(float(d.mean()), 2), p99=round(float(np.percentile(d, 99)), 2))


items = {}
os.makedirs(OUT, exist_ok=True)
for job, (st, src) in sorted(J.items()):
    old = (old37 if st == 'mock37' else old38)[job]
    oldp = P37 if st == 'mock37' else P38
    r = R[src]; stem = os.path.basename(r['out'])[:-4] if r.get('out') else os.path.basename(src)[:-4]
    rec = dict(set=st, card_id=old['card_id'], src=src, raw_sha256=hashlib.sha256(open(f'{REPO}/{src}', 'rb').read()).hexdigest(),
               before=dict(ok=old['ok'], why=old.get('why', ''), webp=f"{oldp}/{old['webp']}" if old.get('webp') else None,
                           edge=r.get('edge_before')))
    if st == 'mock38' and old.get('qa'): rec['qa'] = old['qa']
    for k in ('retake_id', 'colour_fix'):
        if old.get(k): rec[k] = old[k]
    rec.update(check2=r.get('check'), fade=r.get('fade'), why=r.get('why', ''))
    if r.get('colour_replay'): rec['colour_replay'] = r['colour_replay']
    eye = EYE.get(job) or EYE.get(stem)
    fade_noop = bool(r.get('fade')) and not r['fade'].get('present')
    if job == CUSHION:
        rec['recipe'] = 'studio.from_raw(protect=texture_mask core, clip=texture_mask +9 px minus the smooth rim): tools/post.py RECIPE_CODE'
        dec = 'remade' if r['ok'] and not eye else 'out'
        if dec == 'out': rec['why'] = rec['why'] or f'eye x1-x2: {eye}'; rec['note'] = 'off the site: its product keeps its supplier-free fallback (as before MOCK37)'
    elif old['ok']:
        if r['ok'] and not eye: dec = 'unchanged' if fade_noop else 'faded'
        else:
            dec = 'kept-old'
            if eye and r['ok']: rec['why'] = f'eye x1-x2: {eye}'
    else:
        verdict = str(QA38.get(job, {}).get('verdict', ''))
        dec = 'new' if r['ok'] and not eye else 'out'
        if eye and r['ok']: rec['why'] = f'eye x1-x2: {eye}'
        if dec == 'new' and not verdict.startswith('pass'):
            # a QA borderline colour enters only with a colourfix2 re-measured against the SKU-option photo, which this
            # session's scratch does not hold: it stays out
            dec = 'out'; rec['why'] = f'QA {verdict}: needs colourfix2 re-measured against the SKU-option photo (not run in MOCK39)'
    rec['decision'] = dec
    if dec in ('faded', 'new', 'remade'):
        rec['use'] = 'fade'; rec['webp'] = f'{stem}.webp'
        if not os.path.exists(f'{OUT}/{stem}.webp'):
            Image.open(r['out']).convert('RGB').resize((512, 512), Image.LANCZOS).save(f'{OUT}/{stem}.webp', quality=90, method=6)
        if rec['before']['webp'] and dec == 'faded':
            rec['product_dE_vs_old'] = product_dE(f'{OUT}/{stem}.webp', f"{REPO}/{rec['before']['webp']}", r['out'].replace('.png', '-mask.png'))
    elif dec in ('unchanged', 'kept-old'):
        rec['use'] = 'old'
    else:
        rec['use'] = 'none'
    rec['ok'] = rec['use'] != 'none'
    items[job] = rec
from collections import Counter
counts = dict(Counter(i['decision'] for i in items.values()), ids=len(items), webp=len([f for f in os.listdir(OUT) if f.endswith('.webp')]))
json.dump(dict(id='fb122-post-fade-2026-12-19', date='2026-12-19',
               note='MOCK39: every still on the site (fb122-post-2026-12-18, fb122-post-retakes-2026-12-19) re-posted with studio.from_raw\'s '
                    'border fade: toward the raw frame\'s border the cast shadow and the backdrop fade softly (smoothstep over 96 px) to the 92/1/7 '
                    'field, and where the code mask took the cast shadow in with the product, its cut through the shadow is softened (the product '
                    'core is never touched: product_dE_vs_old). Same mask, framing and MOCK38 colour fixes (replayed to their recorded targets). '
                    'Gate: check2.py spec 2.1 as before (backdrop 92/1/7 +-1, halo up/left dL p99 <= 1.0 (1.5 a lamp), product r <= 0.46, shadow r '
                    '<= 0.48, fill 0.68-0.76, centre +-2%) plus the raw-border edge check (check2 raw_edge: dL* across the raw frame border <= 1.0, '
                    'studio.RAW_EDGE_MAX), then the eye at x1-x2. A still that passed before and fails after stays on its old file (kept-old). '
                    '512 WebP, LANCZOS, q90, method 6. Read by site/tools/make-stills.ts (it overrides the two older indexes by QA id).',
               raw_edge_max=studio.RAW_EDGE_MAX, counts=counts, items=items), open(f'{OUT}/index.json', 'w'), indent=1)
print(counts)
