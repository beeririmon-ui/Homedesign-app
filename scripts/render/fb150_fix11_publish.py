"""fb150_fix11_publish.py [b] [write] ($0): the fixes of fb150_fix11.py into the repo: new --v<n> files, and only the changed rows in the manifests of the
mediterranean kitchen and master; the SKU corrections (only ids and prices that the stored cards hold); status/fb150-fix11-2026-12-29.json. No file is written over."""
import datetime as dt
import glob
import json
import os
import sys

import cv2
import numpy as np

import fb150_fix11_lib as A
from fb150_fix11_lib import H, K1, K2, M0, M1, REPO, ROOT, SC, WD

GO = 'write' in sys.argv
B = 'b' in sys.argv          # the second round (fb150_fix11b.py), on docs/qa/fb150-round11-fix
RND = 'QA round 11, second code round' if B else 'QA round 11'
RUN = 'table-runner-aliexpress-french-linen-stonewash-40x140'
LONG = 'the runner hangs over both ends of a 160 cm table (about 220 cm): the sold variant is now the long one'
WRONG = 'the recorded id was of another colour'
CAR, OLI, RED = '12000044133070218', '12000048653852245', '12000048653852397'
# (frame, step): (sku id, the option of the row, why)
DATA = {
    (K1, 'd-table-runner'): (CAR, {'color': 'caramel', 'size': '40x240'}, LONG),
    (K1, 'o2-table-runner'): ('12000044133070202', {'color': 'olive-green', 'size': '40x240'}, LONG + '; ' + WRONG),
    (K1, 'o3-table-runner'): ('CJYD242507906FU', {'color': '1-beige', 'size': '33x228'}, LONG),
    (K2, 'd-table-runner'): (CAR, {'color': 'caramel', 'size': '40x240'}, LONG),
    (K1, 'o2-condiment-set'): ('CJYD289918001AZ', {'color': 'Kiln Baked Green'}, WRONG),
    (K2, 'o2-condiment-set'): ('CJYD289918001AZ', {'color': 'Kiln Baked Green'}, WRONG),
    (K2, 'o2-tea-towel'): ('12000059652536004', {'color': 'moss-green', 'set': '2pc'}, WRONG + '; named moss-green as the seller does'),
    (K1, 'o2-bench-pad'): ('12000051878164470', {'color': '2-beige', 'size': '130x35x3'}, 'drawn in the beige, recorded as off-white; "sand" is not sold'),
    (K2, 'o2-bench-pad'): ('12000051878164470', {'color': '2-beige', 'size': '130x35x3'}, 'drawn in the beige, recorded as off-white; "sand" is not sold')}
for n_ in (M0, M1):
    DATA.update({(n_, 'd-cushions'): (OLI, {'color': 'olive green'}, WRONG + ' (pea-green)'), (n_, 'o2-cushions'): (RED, {'color': 'rust red'}, WRONG + ' (pea-green)'),
                 (n_, 'd-pillowcases'): ('CJYD223749802BY', {'color': 'Caramel'}, WRONG), (n_, 'o2-pillowcases'): ('12000048653852398', {'color': 'rust red'}, WRONG + ' (linen)'),
                 (n_, 'o3-trinket-dish'): ('12000041568292076', {'style': 'e'}, 'recorded as "b, orange"; the id and the drawing are style e, speckled grey white')})
QA = {(r['room'], r['frame'], r['step']): r for r in json.load(open(os.path.join(REPO, 'docs/qa/fb150-round11-fix-2026-12-29.json' if B else 'docs/qa/fb150-round11-2026-12-29.json')))['rows']}
out = []


def card_sku(card, i):
    k = [s for s in json.load(open(os.path.join(REPO, card)))['options']['skus'] if str(s['id']) == i]
    if len(k) != 1 or not (k[0].get('price') or {}).get('amount'):
        raise SystemExit(f'{card}: no stored id and price for {i}')
    return k[0]


for n in [a for a in sys.argv[1:] if a in (K1, K2, M0, M1)] or (K1, K2, M0, M1):
    rm, fr = n.split('-')
    room = 'mediterranean-' + rm
    root = os.path.join(REPO, ROOT, room)
    mp = os.path.join(root, f'manifest-wheels-fb148-{fr}.json')
    m = json.load(open(mp))
    ch = {}
    for sid in sorted(set(os.listdir(f'{SC}/out/{n}') if os.path.isdir(f'{SC}/out/{n}') else []) | {s for a, s in DATA if a == n and not B}):
        rows = [r for r in m['layers'] + [r for w in m['wheels'].values() for r in w] if r.get('step') == sid]
        if not rows:
            raise SystemExit('no row ' + sid)
        d = f'{SC}/out/{n}/{sid}'
        new = {}
        for k in ('layer', 'shadow', 'light'):
            if not os.path.exists(f'{d}/{k}.png'):
                continue
            px, was = cv2.imread(f'{d}/{k}.png', -1), rows[0].get(k)
            if was and np.array_equal(cv2.imread(os.path.join(root, was), -1), px):
                continue
            if k == 'light' and not was:
                continue
            b, v = os.path.splitext(was)[0].split('--v')[0], 2
            while os.path.exists(q := os.path.join(root, f'{b}--v{v}.png')) and not np.array_equal(cv2.imread(q, -1), px):
                v += 1
            new[k] = (was, f'{b}--v{v}.png')
            if GO and not os.path.exists(q):
                cv2.imwrite(q, px, [cv2.IMWRITE_PNG_COMPRESSION, 9])
        rec = dict(room=room, frame=fr, slot=rows[0]['slot'], step=sid, option=rows[0].get('option'), product=rows[0].get('product'))
        if new:
            cj = json.load(open(d + '/cut.json'))
            for r in rows:
                r.update({k: q for k, (_, q) in new.items()})
                r.update({k: cj[k] for k in ('alpha_px', 'alpha_255_px', 'shadow_px', 'bbox_px', 'edge_gates')})
                r['fix'] = dict(round=RND, by='scripts/render/fb150_fix11b.py' if B else 'scripts/render/fb150_fix11.py', what=cj['fix'], previous={k: a for k, (a, _) in new.items()})
            rec.update(what_changed=cj['fix'], edge_gate_ok=cj['edge_gates']['ok'], previous={k: a for k, (a, _) in new.items()}, **{k: f'{ROOT}/{room}/{q}' for k, (_, q) in new.items()})
        if (n, sid) in DATA and not B:
            i, op, why = DATA[(n, sid)]
            s = card_sku(rows[0]['card'], i)
            was = dict(sku=rows[0].get('sku'), option=rows[0].get('option'))
            if str(was['sku']) != i or was['option'] != op:
                for r in rows:
                    r['sku'], r['option'] = s['id'], op
                    r['sku_fix'] = dict(round='QA round 11', previous=was, why=why)
                rec.update(option=op, sku=s['id'], sku_price=s['price'], sku_card_values=s['values'], sku_previous=was, sku_why=why)
        if len(rec) > 6:
            ch[sid] = rec
    if n == K1:
        w = m['wheels']['dining-pendant']
        old = [r for r in w if r['step'] == 'd-dining-pendant']
        if old:
            z = next(r for r in m['layers'] if r['slot'] == 'dining-pendant')
            nw = next(r for r in w if r['step'] == 'o2-dining-pendant')
            nw.update(default=True, z=z['z'], shadow_z=z['shadow_z'], role_fix='QA round 11: the allowed option 2 is the default now')
            nw.pop('rnd2', None)
            m['layers'][m['layers'].index(z)] = dict(nw)
            m['wheels']['dining-pendant'] = [nw] + [r for r in w if r not in (nw, old[0])]
            m.setdefault('dropped', []).append(dict(old[0], default=False, why='QA round 11: not the shade of the product (closed lattice, a broken patch); option 2 took its place'))
            ch['o2-dining-pendant'] = dict(room=room, frame=fr, slot='dining-pendant', step='o2-dining-pendant', option=None, product=nw['product'], layer=f"{ROOT}/{room}/{nw['layer']}", shadow=f"{ROOT}/{room}/{nw['shadow']}",
                                           light=f"{ROOT}/{room}/{nw['light']}", previous=dict(default='d-dining-pendant (dropped)'), what_changed='the allowed option 2 is the default now, no px changed; the old default is dropped', edge_gate_ok=True)
    if B and rm == 'master':
        w = m['wheels']['bedding']
        for r in [r for r in w if r['step'] == 'o3-bedding']:
            w.remove(r)
            m.setdefault('dropped', []).append(dict(r, why='QA round 11-fix: cannot be told from the default (the same folds, nearly the same tone)'))
            ch['o3-bedding'] = dict(room=room, frame=fr, slot='bedding', step='o3-bedding', option=r.get('option'), product=r['product'], dropped=True, previous=dict(layer=r['layer'], shadow=r['shadow']),
                                    what_changed='moved to dropped; the files stay')
    # the room from the files of the manifest; RND2 of every option again
    A._m[n] = dict(m, dir=root, steps={r['step']: r for w in m['wheels'].values() for r in w})
    m2 = A._m[n]
    full = A.room(n)
    if GO:
        A.cur = A.orig
        full = A.room(n)
    ld = lambda s, k: A.cur(n, s, k)  # noqa: E731
    for slot, w in m['wheels'].items():
        d0 = next(r for r in w if r.get('default'))
        for r in w:
            if r is d0:
                continue
            reg = np.zeros((H, WD), bool)
            for s in (r['step'], d0['step']):
                reg |= (ld(s, 'layer')[..., 3] > 0) | (ld(s, 'shadow') < 255)
                g = ld(s, 'light')
                if g is not None:
                    reg |= g.max(2) > 0
            im = A.room(n, [r['step']])
            r['rnd2'] = dict(changed_outside=int(((np.abs(im.astype(int) - full.astype(int)).max(2) > 0) & ~reg).sum()))
            if r['step'] in ch:
                ch[r['step']]['rnd2_outside_px'] = r['rnd2']['changed_outside']
    m['updated'] = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
    m['status'] = f'waits on QA ({RND} fixes); HD_PUBLIC=0 only'
    if GO:
        v = 2
        while os.path.exists(q := os.path.join(root, f'defaults-{fr}--v{v}.webp')):
            v += 1
        cv2.imwrite(q, full, [cv2.IMWRITE_WEBP_QUALITY, 90])
        json.dump(m, open(mp, 'w'), indent=1, ensure_ascii=False)
    for s, r in ch.items():
        q = QA.get((room, fr, s), {})
        r.update(role='default' if any(x.get('default') and x['step'] == s for w in m['wheels'].values() for x in w) else 'option', was_fail=q.get('verdict') == 'fail', what_was_wrong=q.get('reason'), qa_fix=q.get('fix'))
        out.append(r)
    print(n, 'changed', len(ch), 'layers', sum('layer' in r for r in ch.values()), 'rnd2 max', max([r['rnd2']['changed_outside'] for w in m['wheels'].values() for r in w if 'rnd2' in r] or [0]),
          'gates', [s for s, r in ch.items() if r.get('edge_gate_ok') is False], flush=True)
json.dump(out, open(f'{SC}/published.json', 'w'), indent=1, ensure_ascii=False)
