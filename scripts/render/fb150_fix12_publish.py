"""fb150_fix12_publish.py [frame ...] [write] ($0): the fixes of fb150_fix12.py into the repo: new --v<n> files, and only the changed rows in the manifests of the boho
kitchen and master; the default swaps decided by the coordinator and the designer; the SKU corrections (only ids and prices that the stored cards hold);
status/fb150-fix12-2026-12-29.json. No file is written over; the manifest is read again just before it is written."""
import datetime as dt
import json
import os
import sys

import cv2
import numpy as np

import fb150_fix12_lib as B
from fb150_fix12_lib import A, H, K1, K2, M0, M1, WD
from fb150_fix11_lib import REPO, ROOT, SC

GO = 'write' in sys.argv
RND = 'QA round 12'
QAF = 'docs/qa/fb150-round12-2026-12-29.json'
CUT_ID = 'the recorded id was cut short; the pair that is drawn is CJYD264652003CX'
DATA = {(K1, 'o3-tableware-set'): ('CJYD264652003CX', {'set': '2pc'}, CUT_ID), (K2, 'o3-tableware-set'): ('CJYD264652003CX', {'set': '2pc'}, CUT_ID),
        (M1, 'o3-bench-throw'): ('12000058941431806', {'color': 'beige', 'size': '200x230'}, 'drawn at the length of the large size; the 130x150 id was recorded')}
RULE = 'data/leads/fb150-design-rulings-2026-12-29.md'
SC_ = 'not the lamp of the SKU: an extra back plate, a round arm with a ring in place of the fork, a seam in the shade, no wood cap, about 14 cm in place of 20'
# (frame, new default, old default, why, needs a paid edit)
SWAP = [(K1, 'o2-kitchen-sconce', 'd-kitchen-sconce', SC_, True), (K2, 'o2-kitchen-sconce', 'd-kitchen-sconce', SC_, True),
        (K1, 'o2-centerpiece-vase', 'd-centerpiece-vase', 'not the jar of the SKU: a tall neck and an almost plain body; the Medium Bottle has no neck and a coarse pebble relief', True),
        (K1, 'o3-dining-pendant', 'd-dining-pendant', 'the 18 cm lamp is too small over the dining table (designer ruling 3)', False)]
PAID = {(K1, 'o3-mug-set'): 'another mug than the SKU: cylinder with a separate dark foot and a small handle', (K2, 'o3-mug-set'): 'another mug than the SKU: cylinder with a separate dark foot and a small handle',
        (K1, 'o2-table-runner'): 'plain flat cloth; the SKU is thick crochet with a camel stripe and open bands', (M1, 'o2-nightstand-tray'): 'rounded corners; the SKU has notched ones, as in MB0'}
QA = {(r['room'], r['frame'], r['step']): r for r in json.load(open(os.path.join(REPO, QAF)))['rows']}
out = []


def card_sku(card, i):
    k = [s for s in json.load(open(os.path.join(REPO, card)))['options']['skus'] if str(s['id']) == i]
    if len(k) != 1 or not (k[0].get('price') or {}).get('amount'):
        raise SystemExit(f'{card}: no stored id and price for {i}')
    return k[0]


for n in [a for a in sys.argv[1:] if a in (K1, K2, M0, M1)] or (K1, K2, M0, M1):
    rm, fr = n.split('-')
    room = 'boho-' + rm
    root = os.path.join(REPO, ROOT, room)
    mp = os.path.join(root, f'manifest-wheels-fb148-{fr}.json')
    m = json.load(open(mp))
    ch = {}
    find = lambda s: [r for r in m['layers'] + [r for w in m['wheels'].values() for r in w] if r.get('step') == s]  # noqa: E731,B023
    od = f'{SC}/out/{n}'
    for sid in sorted(set(os.listdir(od)) | {s for a, s in list(DATA) + list(PAID) if a == n}):
        rows = find(sid)
        if not rows:
            raise SystemExit('no row ' + sid)
        d, new = f'{od}/{sid}', {}
        for k in ('layer', 'shadow'):
            if not os.path.exists(f'{d}/{k}.png'):
                continue
            px, was = cv2.imread(f'{d}/{k}.png', -1), rows[0].get(k)
            if was and np.array_equal(cv2.imread(os.path.join(root, was), -1), px):
                continue
            b, v = os.path.splitext(was)[0].split('--v')[0], 2
            while os.path.exists(q := os.path.join(root, f'{b}--v{v}.png')) and not np.array_equal(cv2.imread(q, -1), px):
                v += 1
            new[k] = (was, f'{b}--v{v}.png')
            if GO and not os.path.exists(q):
                cv2.imwrite(q, px, [cv2.IMWRITE_PNG_COMPRESSION, 9])
        rec = dict(room=room, frame=fr, slot=rows[0]['slot'], step=sid, option=rows[0].get('option'), product=rows[0].get('product'))
        base = len(rec)
        if new:
            cj = json.load(open(d + '/cut.json'))
            for r in rows:
                r.update({k: q for k, (_, q) in new.items()})
                r.update({k: cj[k] for k in ('alpha_px', 'alpha_255_px', 'shadow_px', 'bbox_px', 'edge_gates')})
                r['fix'] = dict(round=RND, by='scripts/render/fb150_fix12.py', what=cj['fix'], previous={k: a for k, (a, _) in new.items()})
            rec.update(what_changed=cj['fix'], edge_gate_ok=cj['edge_gates']['ok'], previous={k: a for k, (a, _) in new.items()}, **{k: f'{ROOT}/{room}/{q}' for k, (_, q) in new.items()})
        if (n, sid) in DATA:
            i, op, why = DATA[(n, sid)]
            s = card_sku(rows[0]['card'], i)
            was = dict(sku=rows[0].get('sku'), option=rows[0].get('option'))
            if str(was['sku']) != i:
                for r in rows:
                    r['sku'], r['option'] = s['id'], op
                    r['sku_fix'] = dict(round=RND, previous=was, why=why)
                rec.update(option=op, sku=s['id'], sku_price=s['price'], sku_card_values=s['values'], sku_previous=was, sku_why=why, layer=f"{ROOT}/{room}/{rows[0]['layer']}", what_changed='data only: ' + why)
        if (n, sid) in PAID:
            for r in rows:
                r['needs_paid_edit'] = f'{RND}: {PAID[(n, sid)]}'
            rec.update(needs_paid_edit=PAID[(n, sid)], what_changed='no code fix; stays closed until a paid edit', layer=f"{ROOT}/{room}/{rows[0]['layer']}")
        if len(rec) > base:
            ch[sid] = rec
    for a, nd, od_, why, paid in SWAP:
        if a != n or not any(r['step'] == od_ for r in m['layers']):
            continue
        z = next(r for r in m['layers'] if r['step'] == od_)
        w = m['wheels'][z['slot']]
        old, nw = next(r for r in w if r['step'] == od_), next(r for r in w if r['step'] == nd)
        nw.update(default=True, z=z['z'], shadow_z=z['shadow_z'], role_fix=f'{RND}: the default now ({RULE})')
        nw.pop('rnd2', None)
        m['layers'][m['layers'].index(z)] = dict(nw)
        m['wheels'][z['slot']] = [nw] + [r for r in w if r not in (nw, old)]
        x = dict(old, default=False, why=f'{RND}: {why}')
        if paid:
            x['needs_paid_edit'] = why
        m.setdefault('dropped', []).append(x)
        c = ch.setdefault(nd, dict(room=room, frame=fr, slot=nw['slot'], step=nd, option=nw.get('option'), product=nw['product'], layer=f"{ROOT}/{room}/{nw['layer']}", shadow=f"{ROOT}/{room}/{nw['shadow']}", previous={},
                                   edge_gate_ok=nw['edge_gates']['ok']))
        c['previous']['default'] = od_ + ' (dropped)'
        c['what_changed'] = 'the default now' + (', no px changed' if 'what_changed' not in c else '; ' + c['what_changed'])
        if nw.get('light'):
            c['light'] = f"{ROOT}/{room}/{nw['light']}"
        ch[od_] = dict(room=room, frame=fr, slot=old['slot'], step=od_, option=old.get('option'), product=old['product'], dropped=True, needs_paid_edit=why if paid else None, previous=dict(layer=old['layer'], shadow=old['shadow']),
                       what_changed='moved to dropped; the files stay. ' + why)
    if n == K1:            # the layer is not a cut of the t2 return
        for r in find('o3-dining-pendant'):
            if 'source' not in r:
                r['source'] = dict(kind='our studio still, placed in code (fb150_stillplace.py)', still=f'{ROOT}/stills/still-f150-dome-40-t1.webp', still_prompt='assets/prompts/fb148-wheels-2026-12-25/FB148-still-f150-dome-40.json',
                                   note='checked by eye and by template match; the two in-room returns (t1, t2) draw another shade and are not the source')
                r['prompt_record_was'], r['prompt_record'] = r['prompt_record'], r['source']['still_prompt']
                r['registration'] = None
        ch['o3-dining-pendant']['record_fix'] = 'prompt_record pointed to the t2 return; the layer is our studio still, take 1'
    B.A._m[n] = dict(m, dir=root, steps={r['step']: r for w in m['wheels'].values() for r in w})
    if GO:
        A.cur = A.orig
    full = A.room(n)
    ld = lambda s, k: A.cur(n, s, k)  # noqa: E731,B023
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
                    reg |= (g.max(2) if g.ndim == 3 else g) > 0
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
        r.update(role='dropped' if r.get('dropped') else 'default' if any(x.get('default') and x['step'] == s for w in m['wheels'].values() for x in w) else 'option', was_fail=q.get('verdict') == 'fail', what_was_wrong=q.get('reason'), qa_fix=q.get('fix'))
        out.append(r)
    print(n, 'changed', len(ch), 'files', sum(k in r and 'fix' not in r for r in ch.values() for k in ('layer', 'shadow')), 'rnd2 max', max([r['rnd2']['changed_outside'] for w in m['wheels'].values() for r in w if 'rnd2' in r] or [0]),
          'gates', [s for s, r in ch.items() if r.get('edge_gate_ok') is False], flush=True)
json.dump(out, open(f'{SC}/published.json', 'w'), indent=1, ensure_ascii=False)
