"""fb150_fix14_publish.py [write] ($0): the fixes of fb150_fix14.py as new files (--f14), their rows and the new defaults in the fb148 manifests (read again right before the
write), status/fb150-fix14-2026-12-29.json. A layer whose row lives outside these manifests gets a file and a line in the status file only. No file is written over."""
import datetime as dt
import glob
import json
import os
import sys

import cv2
import numpy as np

from fb150_fix14_lib import A, B1, B2, BB, BG, BM, CB, CM, CW, H, HT, NM, REPO, ROOT, SC, TB, TG, WD, cur, man, orig, room, split

GO = 'write' in sys.argv
Q = {}
for f in ('round14', 'codefix', 'round12-fix'):
    for r in json.load(open(f'{REPO}/docs/qa/fb150-{f}-2026-12-29.json'))['rows']:
        if r.get('verdict') == 'fail':
            Q[r['layer']] = r['reason']
LIVE = ' '.join(open(p).read() for p in glob.glob(f'{REPO}/site/tools/tour/**/*.json', recursive=True) if 'pin' not in p) if not GO or not os.path.exists(f'{SC}/live.txt') else open(f'{SC}/live.txt').read()
open(f'{SC}/live.txt', 'w').write(LIVE)
KNOWN = {(NM, 'v-pillowcases-2r'): Q.get(f'{ROOT}/fixes/nordic-master-MB1/pillowcases/pillowcases-cj-linen-pair-coconut-button-r13--v2.png'), (BG, 'o2-pillowcase'): 'half a side table baked in', (BG, 'o2-bedding'): 'smudges on the wall over the pillow', (TG, 'o2-bedding'): 'grey and black patches, a striped scrap behind the pillow',
         (BB, 'o2-cushions'): 'a patch of the default throw baked in', (TG, 'd-bedspread'): 'a smeared plane under the pillows, seen with cushions 2 and 3', (TB, 'd-soft-toy'): 'a green rim of the pillowcases',
         (CB, 'o2-bedspread'): 'the source of the light yellow: scraps under the hem', (CW, 'd-shelf-boxes'): Q.get(f'{ROOT}/persp-2026-12-29/work-modern-country/shelf-boxes/shelf-boxes-cj-lined-straw-basket-28x21x17-pair.png')}
WEAK = {(TG, 'o2-bedspread'): 'the part the default basket hid is copied from the same cloth: with basket 3 a soft seam can be seen at x1-x2', (TB, 'o2-bedspread'): 'the fringe on the left half is drawn in code',
        (TB, 'o2-bedding'): 'the upper turned part is a copy of the lower one, a little patchy at x2', (TG, 'o2-bedding'): 'the stripes are drawn in code on the real folds; pillow part of the set is not in the layer (as before)',
        (BG, 'o2-bedding'): 'the stripes are drawn in code on the real folds of the linen', (CB, 'o2-bedspread'): 'behind basket 2 the copied cloth is softer, at x2',
        (NM, 'v-pillowcases-2r'): 'QA to judge the faithfulness: the folds are those of the default linen pair, the tone and the buttons are of the SKU; on the left end only one button reads. If it fails: needs_paid_edit',
        (TB, 'd-toy-basket'): 'the handles are a little soft at x2', (CM, 'o2-cushions'): None}
DEF = {BG: ('o2-pendant', 'o2-toy-basket'), BB: ('o2-pendant', 'o2-toy-basket'), CW: ('o2-shelf-boxes',)}
PAID = {(HT, 'o2-bench-cushion'): 'code cannot fix it: the three throws are drawn lying on the bare board and cover the cushion. Needs one edit: a throw drawn over the cushion (or the cushion without a throw). Out of the wheel until then'}
out, now = [], dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')


def save(px, rel):
    if not GO:
        return
    p = f'{REPO}/{rel}'
    if os.path.exists(p):
        assert np.array_equal(cv2.imread(p, -1), px), p
        return
    os.makedirs(os.path.dirname(p), exist_ok=True)
    cv2.imwrite(p, px, [cv2.IMWRITE_PNG_COMPRESSION, 9])


for n in (TG, TB, B1, B2, HT, BG, BB, CB, CW, BM, CM, NM):
    rm, fr = split(n)
    M = man(n)
    od = f'{SC}/out/{n}'
    ch = {}
    for sid in sorted(os.listdir(od)):
        r0, cj, new = M['steps'][sid], json.load(open(f'{od}/{sid}/cut.json')), {}
        for k in ('layer', 'shadow'):
            px, was = cv2.imread(f'{od}/{sid}/{k}.png', -1), r0.get(k)
            if k == 'layer':
                stem = os.path.splitext(was)[0]
                own = was.startswith(f'{ROOT}/{rm}/')
            rel = f'{stem}--f14.png' if k == 'layer' else (os.path.splitext(was)[0] if was else stem.replace('/layers/', '/shadows/') + '-shadow') + '--f14.png'
            if not was or not was.startswith(ROOT):                 # an earlier manifest's row: the file goes under fixes/
                rel = f"{ROOT}/fixes/{rm}-{fr}/{r0['slot']}/{r0['product']}" + ('-shadow' if k == 'shadow' else '') + '--f14.png'
            if was and np.array_equal(cv2.imread(f'{REPO}/{was}', -1), px):
                continue
            save(px, rel)
            new[k] = (was, rel)
        ch[sid] = (cj, new, own)
    full, base = room(n), {r['slot']: r['step'] for r in M['layers']}
    mp = f'{REPO}/{ROOT}/{rm}/manifest-wheels-fb148-{fr}.json'
    rn = {}
    for s, r in M['steps'].items():
        b = base.get(r['slot'])
        if b is None or b == s or not (s in ch or b in ch) or not r.get('layer'):
            continue
        reg = np.zeros((H, WD), bool)
        for q in (s, b):
            for k in ('shadow', 'layer', 'light'):
                x = cur(n, q, k)
                if x is not None:
                    reg |= x[..., 3] > 0 if k == 'layer' else (x if x.ndim == 2 else x.min(2)) < 255 if k == 'shadow' else (x if x.ndim == 2 else x.max(2)) > 0
        rn[s] = int(((np.abs(room(n, [s]).astype(int) - full.astype(int)).max(2) > 0) & ~reg).sum())
    m = json.load(open(mp))                      # read again, only now
    P = f'{ROOT}/{rm}/'
    for sid, (cj, new, own) in ch.items():
        r0 = M['steps'][sid]
        rows = [r for w in list(m['wheels'].values()) + [m['layers']] for r in w if (r.get('step') or 'd-' + r['slot']) == sid]
        rows = [r for r in rows if r.get('product') == r0['product']]
        for r in rows:
            r.update({k: q[len(P):] for k, (_, q) in new.items()})
            r.update({k: cj[k] for k in ('alpha_px', 'alpha_255_px', 'shadow_px', 'bbox_px', 'edge_gates')})
            r['fix'] = dict(round='QA round 14', by='scripts/render/fb150_fix14.py', what=cj['fix'], previous={k: a for k, (a, _) in new.items()})
        old = r0['layer']
        why = Q.get(old) or KNOWN.get((n, sid))
        out.append(dict(frame=f'{rm} {fr}', slot=r0['slot'], option='default' if base.get(r0['slot']) == sid else r0.get('option') or 'option', step=sid, product=r0['product'], layer=new['layer'][1] if 'layer' in new else old, shadow=new['shadow'][1] if 'shadow' in new else r0.get('shadow'),
                        previous={k: a for k, (a, _) in new.items()}, what_changed=cj['fix'], was_fail=bool(why), what_was_wrong=why, live=old in LIVE, status='fixed, waits on QA', weak_point=WEAK.get((n, sid)), edge_gate_ok=cj['edge_gates']['ok'], rnd2_outside_px=rn.get(sid),
                        in_manifest=bool(rows), wiring=None if rows else 'an earlier manifest holds this row: after QA add it to fixes/index.json'))
    for w in m['wheels'].values():
        for r in w:
            if r.get('step') in rn:
                r['rnd2'] = dict(changed_outside=rn[r['step']])
    for s in DEF.get(n, ()):
        r = next(r for w in m['wheels'].values() for r in w if r.get('step') == s)
        prev = next((q for q in m['layers'] if q['slot'] == r['slot']), None)
        for q in m['wheels'][r['slot']]:
            q['default'] = q is r
        r.pop('no_default', None)
        r['role_fix'] = 'the default now (coordinator, 2026-12-29)' + (', until the baskets pass QA' if n == CW else '')
        if prev:
            r['z'], r['shadow_z'] = prev['z'], prev['shadow_z']
        m['layers'] = sorted([q for q in m['layers'] if q['slot'] != r['slot']] + [dict(r)], key=lambda q: q['z'])
        out.append(dict(frame=f'{rm} {fr}', slot=r['slot'], option='default', step=s, product=r['product'], layer=P + r['layer'], shadow=P + r['shadow'], previous=dict(default=prev and prev.get('step')), what_changed=r['role_fix'] + ', no px changed', was_fail=False, live=P + r['layer'] in LIVE,
                        status='default assigned', in_manifest=True, weak_point='the manifest keeps the first file; the site swaps in the passed perspective file (persp-2026-12-29) by its own table' if n == CW else None))
    for (f, s), why in PAID.items():
        if f == n:
            r = next(r for w in m['wheels'].values() for r in w if r.get('step') == s)
            r['needs_paid_edit'] = why
            out.append(dict(frame=f'{rm} {fr}', slot=r['slot'], option='option', step=s, product=r['product'], layer=P + r['layer'], previous=None, what_changed='nothing', was_fail=True, what_was_wrong=Q.get(P + r['layer']), live=P + r['layer'] in LIVE, status='needs_paid_edit', reason=why, in_manifest=True))
    if n == TB:
        r = next(r for r in m['wheels']['cushions'] if r['step'] == 'o3-cushions')
        r.update(sku='12000035593254186', sku_size='45x45', sku_price=dict(amount=6.69, currency='USD', source=r['card']), for_sale=False, hold='low stock: 2',
                 fix=dict(round='QA round 14', by='scripts/render/fb150_fix14_publish.py', what='the 45x45 SKU in the same colour: it fits the square cushion that is drawn (the 30x50 did not). Its price is in the stored card. Not for sale, low stock', previous=dict(sku='12000035593254184')))
        out.append(dict(frame=f'{rm} {fr}', slot='cushions', option=r['option'], step='o3-cushions', product=r['product'], layer=P + r['layer'], previous=dict(sku='12000035593254184'), what_changed='SKU 12000035593254186 (45x45, 6.69 USD in the stored card, stock 2); for_sale false, hold "low stock: 2"; no px changed', was_fail=True,
                        what_was_wrong=Q.get(P + r['layer']), live=P + r['layer'] in LIVE, status='data fixed, not for sale: low stock', in_manifest=True))
    m['updated'] = now
    if GO:
        full = room(n, [s for s in DEF.get(n, ())])
        cv2.imwrite(f'{REPO}/{P}defaults-{fr}--f14.webp', full, [cv2.IMWRITE_WEBP_QUALITY, 90])
        t = json.dumps(m, indent=1, ensure_ascii=False)
        open(mp, 'w').write(t)
    print(n, len(ch), 'rnd2', max(rn.values(), default=0), flush=True)
for d in sorted(os.listdir(f'{SC}/out-colour')):
    j = json.load(open(f'{SC}/out-colour/{d}/cut.json'))
    rel = os.path.splitext(j['previous'])[0]
    rel = (rel[:-3] if rel.endswith('-v2') else rel) + '--f14.png'
    srel = rel.replace('/layers/', '/shadows/')
    save(cv2.imread(f'{SC}/out-colour/{d}/layer.png', -1), rel)
    save(cv2.imread(f'{SC}/out-colour/{d}/shadow.png', -1), srel)
    r0 = man(j['frame'])['steps'][j['step']]
    out.append(dict(frame=' '.join(split(j['frame'])), slot=r0['slot'], option=dict(color=rel.split('--wc-')[1][:-9]), step=None, product=r0['product'], layer=rel, shadow=srel, previous=dict(layer=j['previous']), what_changed=j['note'], was_fail='ivory' not in rel, what_was_wrong=Q.get(j['previous']), live=j['previous'] in LIVE,
                    status='fixed, waits on QA', in_manifest=False, wiring='a recolour: the wheel-colour manifest was not touched', hold=None if 'ivory' in rel else 'CJ: stock not verified'))
S = {'FOR-QA-FB150-R14-FIX': dict(date='2026-12-29', by='render-agent', cost_usd=0, status='waits on QA; not merged', method='scripts/render/fb150_fix14.py, fb150_fix14_publish.py; every old file stays, the new ones end in --f14',
     notes=['Rows marked "found with the other options" were not in the QA list. They are neighbours (mostly defaults) that carried a piece of the default next to them, so the fixed option still looked broken. They must go live together with the fixed rows.',
            'Publish the bedding, pillowcase, bedspread, cushion and basket rows of one kids room together.',
            'Edge gate false on five floor baskets and on the bath vase: "shadow cut", the contact shade starts under the edge of the piece. By eye it is clean at x1-x2.',
            'Perspective gate G2.8: no opening was redrawn. The baskets on the shelf (modern-country work) stand above the horizon, their rim is a line and only the straps came down.',
            'Not touched: Mediterranean girl doll 2 still carries the outline of the default bookends (QA condition: do not show with bookends 2); toothbrush cup 2 and shower curtain 3 of bath B2 and pendant 3 of the boho kids rooms wait on a paid edit (QA).'],
     rows=out)}
if GO:
    json.dump(S, open(f'{REPO}/status/fb150-fix14-2026-12-29.json', 'w'), indent=1, ensure_ascii=False)
print(len(out), 'rows', sum(r['was_fail'] for r in out), 'fails', sum(bool(r['live']) for r in out), 'live')
print([(r['frame'], r['step'], r['live']) for r in out if r['was_fail']])
