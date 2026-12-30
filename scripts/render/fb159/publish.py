"""publish.py [--dry] ($0): writes the --fb159 files, status/mock66-colours-2026-12-30.json, status/fb159-colours-2026-12-30.json, and the newest files into the wheel-colour manifests.
FB159=<scratch> python3.12 publish.py"""
import re
import sys
import new as N
from redo import JOBS, KEY, S0, WCD, clean, cur, keyed, run  # noqa: F401
from lib import *  # noqa: F401,F403
sys.path.insert(0, REPO + '/scripts/render')
import fb148_edge as ED  # noqa: E402
DRY = '--dry' in sys.argv
CU = 'cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master'
KEEP = [('bath.mediterranean', 'hand-towel', 'linen', 'mediterranean-bath/layers/B2/hand-towel/hand-towel-aliexpress-pure-linen-towel-38x55--wc-linen-v2.png', 'fb150-round10-2026-12-29'),
        ('bath.mediterranean', 'hand-towel', 'terracotta', 'mediterranean-bath/layers/B2/hand-towel/hand-towel-aliexpress-pure-linen-towel-38x55--wc-terracotta.png', 'wheel-color-2026-12-29'),
        ('boy.japandi', 'cushions', 'pea green', f'japandi-boy/layers/K-boy/cushions/{CU}--wc-pea-green.png', 'wheel-color-2026-12-29'),
        ('master-mb1.modern-country', 'bench-throw', 'matcha green', 'modern-country-master/layers/MB1/bench-throw/bench-throw-aliexpress-muslin-6-layer-sage-green-130x150-556353--wc-matcha-green-v2.png', 'fb150-round10-2026-12-29'),
        ('master-mb1.nordic', 'bench-throw', 'beige', 'nordic-master/layers/MB1/bench-throw/bench-throw-aliexpress-muslin-6-layer-light-gray-130x150-556353--wc-beige-v2.png', 'fb150-round10-2026-12-29'),
        ('master-mb1.nordic', 'cushions', 'linen', f'nordic-master/layers/MB1/cushions/{CU}--wc-linen.png', 'wheel-color-2026-12-29'),
        ('master.nordic', 'cushions', 'linen', f'nordic-master/layers/MB0/cushions/{CU}--wc-linen.png', 'wheel-color-2026-12-29'),
        ('bath-b1.mediterranean', 'bath-mat', 'frame beige', 'mediterranean-bath/layers/B1/bath-mat/bath-mat-cj-tufted-cotton-frame-beige-40x60--wc-frame-beige.png', 'wheel-color-2026-12-29'),
        ('bath.mediterranean', 'bath-mat', 'frame beige', 'mediterranean-bath/layers/B2/bath-mat/bath-mat-cj-tufted-cotton-frame-beige-40x60--wc-frame-beige-v2.png', 'fb150-codefix-2026-12-29'),
        ('bath.nordic', 'storage-basket', 'light grey', 'nordic-bath/layers/B2/storage-basket/storage-basket-cj-cotton-rope-basket-43x33x19--wc-light-grey.png', 'wheel-color-2026-12-29'),
        ('bath.nordic', 'storage-basket', 'dark grey', 'nordic-bath/layers/B2/storage-basket/storage-basket-cj-cotton-rope-basket-43x33x19--wc-dark-grey.png', 'wheel-color-2026-12-29'),
        ('entry-hdx.boho', 'bench-throw', 'turmeric', 'boho-hall/layers/HDx/bench-throw/bench-throw-cj-openwork-knit-fringe-throw--wc-turmeric-v2.png', 'fb150-codefix-2026-12-29'),
        ('girl.boho', 'bedspread', 'forest green', 'boho-girl/layers/K-girl/bedspread/bedspread-cj-waffle-gauze-fringe-150x200--wc-green--f14.png', 'fb150-round14-fix-2026-12-29'),
        ('work.modern-country', 'chair-throw', 'light yellow', 'modern-country-work/layers/W0/chair-throw/bedspread-cj-six-layer-gauze-quilt--wc-light-yellow-v2.png', 'fb150-codefix-2026-12-29')]
NOTE = {'bath.mediterranean bath-mat': 'with shower-curtain-aliexpress-beige-flax-sheer a strip of an older mat shows left of the curtain: it is baked in the curtain layer and shows the same with the mat options already on the site',
        'work.modern-country chair-throw': 'QA: a very pale butter yellow, reads as cream', 'bath.mediterranean hand-towel': 'low stock at the last reading'}
CHG = {'jg-pea': 'colour fix: the hue of the SKU photo (greyer green, not lime), on the current shape', 'jg-lin': 'on the current shape; less butter-yellow, nearer the rosy beige of the SKU photo',
       'cg-ivo': 'on the current shape; almost white as the SKU photo; one clean outline', 'cm1-ivo': 'colour fix: almost white as the SKU photo, on the current shape (--v2--f14); replaces --f14, which was still cream',
       'cm0-ivo': 'colour fix, the same SKU as in MB1; the dashes under the cushion are out', 'nm1-ivo': 'the same SKU: almost white like the modern-country ones, was peach; one clean outline',
       'nm0-ivo': 'the same SKU: almost white like the modern-country ones, was peach; one clean outline', 'mb-lbr': 'the drape of this blanket was redrawn since: dyed again on the current drape, same median colour as the approved one',
       'bb-lbr': 'on the current shape; the brown threads at the right fringe are dyed, the label stays white', 'bb-cof': 'on the current shape; the brown threads at the right fringe are dyed, the label stays white'}
CARD = {}
for f in glob.glob(REPO + '/data/products/**/*.json', recursive=True):
    d = J(f)
    if isinstance(d, dict) and 'options' in d and 'id' in d:
        CARD[d['id']] = (d, os.path.relpath(f, REPO))
AU = {r['sku']: (r['stock'], r['read_at'][:10]) for r in J(REPO + '/data/leads/cj-stock-audit-2026-12-30.json')['rows'] if r['status'] == 'ok'}
for r in J(REPO + '/data/leads/cj-check-2026-12-29.json')['wheel_color']:
    AU.setdefault(r['sku'], (r['stock'], r['stock_read'][:10]))
W1 = J(REPO + '/status/wheel-color-2026-12-29.json')
W1 = W1['FOR-QA-WHEEL-COLOR'] + W1['held_stock_unknown']
M66 = {e['layer']: e.get('set') for f in ('mock66-site-changes-2026-12-30', 'mock66-site-changes-fb158-2026-12-30') for e in J(f'{REPO}/docs/qa/{f}.json')['entries'] if e.get('layer')}
QAH = 'waits on QA (FB159)'
ent, qa, newest = [], [], {}


def card(pr):
    return next(CARD[k] for k in sorted(CARD, key=len, reverse=True) if pr.startswith(k))


def stock(d, sku):
    k = next(x for x in d['options']['skus'] if x['id'] == sku)
    if sku in AU:
        return k['values'], AU[sku][0], AU[sku][1]
    m = re.search(r'item/(\d+)', d['supplier']['product_url'])
    s = J(f'{REPO}/data/sources/aliexpress/{m[1]}.json')
    p = s['sections']['product']
    q = [x['sku_available_stock'] for x in (p['payload']['result'].get('ae_item_sku_info_dtos') or []) if str(x['sku_id']) == sku]
    return k['values'], q[0] if q else k.get('stock'), p['fetched_at'][:10]


def add(f, s, co, pr, sku, layer, shadow, src, hold, ver, note, is_new=False):
    d, cf = card(pr)
    v, st, t = stock(d, sku)
    ae = 'AliExpress' in d['supplier']['name']
    ent.append(dict(frame=f, slot=s, step=None, option=v, colour=co, product=d['id'], sku=sku, layer=layer, shadow=shadow, light=None, z=ST[f]['slots'][s]['z'], default=False, action='add', old_layer=None, json_pointers=[],
                    manifest=f'site/tools/tour/fb148/{f}.manifest.json', set=M66.get(src['layer']), hold=hold, verdict_from=ver, note=note, new=is_new, colour_of=src['layer'],
                    stock=st, stock_read=t, stock_basis='AliExpress: the last cached reading of the listing; cannot be read now' if ae else 'CJ, live'))


def save(p, im):
    if os.path.exists(REPO + '/' + p) and not np.array_equal(rd(p), im):
        raise SystemExit('exists: ' + p)
    if not DRY:
        os.makedirs(os.path.dirname(REPO + '/' + p), exist_ok=True)
        cv2.imwrite(REPO + '/' + p, im, [cv2.IMWRITE_PNG_COMPRESSION, 9])


def gates(f, s, src, o, S1):
    L, S = rd(src['layer']), rd(src['shadow'])
    A, B = crop(f, (0, 0, W, H), {s: (L, S)}), crop(f, (0, 0, W, H), {s: (o, S1)})
    n1 = lambda x: (x if x.ndim == 2 else x[..., 0]) < 255  # noqa: E731
    out = int(((A != B).any(2) & ~((L[..., 3] > 0) | (o[..., 3] > 0) | n1(S) | n1(S1))).sum())
    g = ED.gates(s, o, S1)
    q = lab(o)[(o[..., 3] > 250) & (np.abs(o[..., :3].astype(int) - L[..., :3]).max(2) > 3)]
    return dict(rnd2_outside_px=out, edge_gate_ok=bool(g['ok']), edge_gate_source_ok=bool(ED.gates(s, L, S)['ok']), alpha_changed_px=int((np.abs(o[..., 3].astype(int) - L[..., 3]) > 8).sum()), median_lab=np.median(q, 0).round(1).tolist())


for f, s, co, l, ver in KEEP:
    r = next(r for r in W1 if r['frame'] == f and r['slot'] == s and r['layer'].split('/')[-1].split('--wc-')[0] == l.split('/')[-1].split('--wc-')[0] and (r['colour'] == co or co == 'forest green' and r['colour'] == 'green'))
    src = next(x for x in ST[f]['slots'][s]['opts'] if x['layer'] == r['source_layer'] or x['layer'].endswith('150x200--f14.png') and co == 'forest green')
    add(f, s, co, r['card_id'], r['sku'], WCD + l, src['shadow'], src, None, ver, NOTE.get(f + ' ' + s))
    newest[r['layer']] = (WCD + l, src['shadow'], None)
for j, v in JOBS.items():
    f, s, r, c, w1, o, w, md, lit = run(j)
    S1 = rd(c['shadow'])
    if j[0] == 'n':
        o, S1 = clean(f, s, rd(c['layer']), o, w, S1, **{'nm1-ivo': dict(r=8, sm=2.5), 'nm0-ivo': dict(r=6, sm=2)}[j])
    if j in KEY:
        o = keyed(j, rd(c['layer']), o)
    p = r['layer'][:-4] + '--fb159.png'
    sh = p.replace('/layers/', '/shadows/') if not np.array_equal(S1, rd(c['shadow'])) else c['shadow']
    save(p, o)
    if sh != c['shadow']:
        save(sh, S1)
    note = CHG.get(j, 'the approved colour on the current layer of the product: the layer it was cut from has changed')
    add(f, s, r['colour'], r['card_id'], r['sku'], p, sh, c, QAH, None, note)
    qa.append(dict(frame=f, slot=s, card_id=r['card_id'], colour=r['colour'], sku=r['sku'], layer=p, shadow=sh, z=ST[f]['slots'][s]['z'], colour_of=c['layer'], replaces=w1 if j != 'cm1-ivo' else w1[:-4] + '--f14.png', new=False, what_changed=note, **gates(f, s, c, o, S1), perspective='same shape as the option it is a colour of', on_site_allowed=False, waits_on='qa-agent'))
    newest[r['layer']] = (p, sh, QAH)
    print(j, qa[-1]['rnd2_outside_px'], qa[-1]['edge_gate_ok'], qa[-1]['edge_gate_source_ok'], qa[-1]['median_lab'], flush=True)
for j, e in N.E.items():
    if j in ('e-mg0', 'e-mg1', 'e-mgw', 'e-nhw', 'e-nhg'):
        continue
    f, s, src, L, o = N.dye(j)
    d, cf = card(src['product'])
    room, st = f.split('.')
    fr = re.search(r'/layers/([^/]+)/', src['layer'])[1]
    rm = {'dining': 'kitchen', 'dining-d2': 'kitchen', 'entry-h0': 'hall', 'master-mb1': 'master'}.get(room, room)
    p = f"{WCD}{st}-{rm}/layers/{fr}/{s}/{d['id']}--wc-{e[4].replace(' ', '-')}--fb159.png"
    save(p, o)
    S1 = rd(src['shadow'])
    n = 'new colour for a wheel with 2 options or fewer'
    if j == 'e-m1w':
        n += '; the notch in the far edge of the pad is closed in this layer (it is still in the two options on the site)'
    add(f, s, e[4], d['id'], e[5], p, src['shadow'], src, QAH, None, n, True)
    qa.append(dict(frame=f, slot=s, card_id=d['id'], colour=e[4], sku=e[5], layer=p, shadow=src['shadow'], z=ST[f]['slots'][s]['z'], colour_of=src['layer'], replaces=None, new=True, what_changed=n, **gates(f, s, src, o, S1), perspective='same shape as the option it is a colour of', on_site_allowed=False, waits_on='qa-agent'))
    print(j, qa[-1]['rnd2_outside_px'], qa[-1]['edge_gate_ok'], qa[-1]['edge_gate_source_ok'], qa[-1]['median_lab'], flush=True)
OUT = [dict(frame='boy.modern-country', slot='bedspread', colour='light yellow', sku='CJYD278625026ZA', why='failed QA twice; the last version (--f14) shows a dark rectangle by the basket')]
for r in J(REPO + '/status/wheel-color-fixes2-2026-12-29.json')['FOR-QA-WHEEL-COLOR-FIX2']['dropped']:
    OUT.append(dict(frame=r['frame'], slot=r['slot'], colour=r['colour'], sku=r['sku'], why='failed QA; ' + r['needs_paid_edit']))
TRIED = [dict(frame=x, slot='magazine-holder', colour='light gray', sku='CJYD276054801AZ', why='dark felt to light: the lining, the handles and the shade under it come out in patches') for x in ('master.nordic', 'master-mb1.nordic', 'work.nordic')]
TRIED += [dict(frame='entry-h0.nordic', slot='bench-cushion', colour=c, why='the bench-throw layers carry a baked piece of the grey-beige cushion, which shows beside any other colour') for c in ('rice white', 'light gray')]
WR = [dict(entry=k, frame=a, slot=b, sku_in_mock65=x, right_sku=y) for k, a, b, x, y in [(287, 'bath.mediterranean', 'bath-mat', 'CJYD289719807GT', 'CJYD289719801AZ'), (330, 'boy.modern-country', 'bedspread', 'CJCS299536706FU', 'CJCS299536702BY'), (355, 'girl.boho', 'bedspread', 'CJZW264585004DW', 'CJZW264585024XC'), (393, 'master-mb1.modern-country', 'cushions', '12000048653852325', '12000048653852317'), (425, 'work.modern-country', 'chair-throw', 'CJYD278625023WD', 'CJYD278625026ZA')]]
house = {}
for e in ent:
    h = house.setdefault(e['frame'].split('.')[1], dict(total=0, now=0, wait_qa=0, new=0))
    h['total'] += 1
    h['now' if e['hold'] is None else 'wait_qa'] += 1
    h['new'] += e['new']
LIST = dict(date='2026-12-30', release='MOCK66', by='render-agent', after='docs/qa/mock66-site-changes-2026-12-30.json and docs/qa/mock66-site-changes-fb158-2026-12-30.json', approval='FB159: all recoloured wheel options go in',
            counts=dict(entries=len(ent), apply_now=sum(e['hold'] is None for e in ent), on_hold=sum(e['hold'] is not None for e in ent), new=sum(e['new'] for e in ent), by_house=house),
            fields='the entry structure of mock66-site-changes; option = the axis values of the SKU in the card; colour, stock, stock_read, colour_of (the option it is a colour of) and new are extra. A shadow named in another folder is the shadow of colour_of: the shape is the same.',
            replaces_in_mock65=WR, replaces_in_mock65_note='these five rows of the MOCK65 list are on hold there and carry the SKU of another colour (the default of the card). Use the rows of this file instead',
            entries=ent, left_out=OUT, tried_not_clean=TRIED)
QA = {'id': 'fb159-colours-2026-12-30', 'date': '2026-12-30', 'by': 'render-agent', 'usd': 0, 'model_calls': 0, 'method': 'scripts/render/fb159: redo.py (approved colours on the current layers), new.py (new colours). Colours measured on the SKU photos in scratch; composed with every default and non-default neighbour of MOCK65 + MOCK66',
      'FOR-QA-FB159': qa}
if not DRY:
    for n, x in (('mock66-colours', LIST), ('fb159-colours', QA)):
        json.dump(x, open(f'{REPO}/status/{n}-2026-12-30.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    f2 = {r['replaces_failed']: r['layer'] for r in J(REPO + '/status/wheel-color-fixes2-2026-12-29.json')['FOR-QA-WHEEL-COLOR-FIX2']['rows']}
    f2.update({r['replaces_failed']: r['layer'] for r in J(REPO + '/status/wheel-color-fixes-2026-12-29.json')['FOR-QA-WHEEL-COLOR-2'] if r.get('replaces_failed')})
    for m in sorted(glob.glob(REPO + '/' + WCD + '*/manifest-wheels-color*.json')):
        d, base, n = J(m), os.path.relpath(os.path.dirname(m), REPO), 0
        for w in d['wheels'].values():
            for r in w:
                old = os.path.normpath(os.path.join(base, r['layer']))
                x = newest.get(old) or ((f2[old], None, None) if old in f2 else None)
                if not x or x[0] == old:
                    continue
                rel = lambda p: os.path.relpath(p, base)  # noqa: E731
                r['previous'] = dict(layer=r['layer'], shadow=r['shadow'])
                r['layer'] = rel(x[0])
                if x[1]:
                    r['shadow'] = rel(x[1])
                r['fix'] = 'FB159 2026-12-30: the newest file of this colour' + ('; ' + x[2] if x[2] else '')
                for k in ('edge_gates', 'alpha_px', 'alpha_255_px', 'bbox_px'):
                    r.pop(k, None)
                n += 1
        if n:
            json.dump(d, open(m, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
            print(os.path.relpath(m, REPO), n)
print(json.dumps(LIST['counts'], indent=1))
print([(e['frame'], e['colour'], e['stock'], e['stock_read']) for e in ent])
