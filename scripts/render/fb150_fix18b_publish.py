"""fb150_fix18b_publish.py [--dry] ($0): the rows of the second fix of QA round 18 as NEW files (--fix18b) into the fb148 render manifests and status/fb150-fix18b-2026-12-30.json.
Every manifest is read again right before its write; only the rows named here change, the new blanket comes in as a new row. The site reads its own copies, so nothing goes live before QA."""
import json
import os
import sys

import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb150_w21_lib as Q  # noqa: E402
from fb150_w21_lib import ED, REPO, SC, mpath  # noqa: E402
from fb150_fix18b_blanket import JOB  # noqa: E402

dry = '--dry' in sys.argv
JB, JG, NB, NG, CB, CG, CW = 'japandi-boy-K-boy', 'japandi-girl-K-girl', 'nordic-boy-K-boy', 'nordic-girl-K-girl', 'modern-country-boy-K-boy', 'modern-country-girl-K-girl', 'modern-country-work-W0'
W = {
 CB: {'o3-bedding': ('f18b-bedding', 'fail'), 'o2-bedspread': ('f18b-bedspread~new', 'fail'), 'o2-bedding': ('f18b-bedding~2', 'site fault'), 'o2-pillowcase': ('f18b-pillowcase~2', 'found on the way')},
 CW: {'o3-desk-organizer': ('f18b-desk-organizer~3', 'fail')},
 NB: {'o2-pillowcase': ('f18b-pillowcase~2', 'holds an option')},
 NG: {'o2-pillowcase': ('f18b-pillowcase~2', 'holds an option'), 'o2-cushions': ('f18b-cushions~2', 'site fault'), 'd-bedspread': ('f18b-bedspread', 'found on the way')},
 JB: {'o2-bedding': ('f18b-bedding~2', 'holds an option')},
 JG: {'o2-bedding': ('f18b-bedding~2', 'holds an option'), 'o2-cushions': ('f18b-cushions~2', 'site fault'), 'o3-bedspread': ('f18b-bedspread~3', 'found on the way'), 'd-cushions': ('f18b-cushions', 'found on the way'), 'd-toy-basket': ('f18b-toy-basket', 'found on the way')},
 CG: {'o2-bedding': ('f18b-bedding~2', 'holds an option'), 'o2-pillowcase': ('f18b-pillowcase~2', 'site fault'), 'o2-cushions': ('f18b-cushions~2', 'found on the way')},
}
FREES = {(NB, 'o2-pillowcase'): 'boy.nordic o4-cushions', (NG, 'o2-pillowcase'): 'girl.nordic o4-cushions', (JB, 'o2-bedding'): 'boy.japandi o3-bedspread', (JG, 'o2-bedding'): 'girl.japandi o3-bedspread', (CG, 'o2-bedding'): 'girl.modern-country o3-cushions'}
GOES = {(CB, 'o3-bedding'): ['o2-bedspread'], (CB, 'o2-bedding'): ['o2-bedspread'], (JG, 'o2-bedding'): ['o3-bedspread', 'd-cushions', 'd-toy-basket'], (NG, 'o2-pillowcase'): ['d-bedspread'], (CG, 'o2-bedding'): ['o2-pillowcase']}
KH = dict(product='bedspread-cj-gauze-khaki-150x200', sku='CJZW309263414NM')
EV = dict(product='bedspread-cj-six-layer-gauze-quilt', sku='CJYD278625005EV', option={'size': '150x200', 'other': '04-beige-khaki'})
OLD = 'bedspread-cj-muslin-blanket-beige-150x200'
NOTE = {'mediterranean-boy-K-boy': 'the ribs of the old drawing were too deep for this gauze; made shallower in code, judged by eye at x2',
        'japandi-hall-HT': 'bits of the slatted wall along the upper edge of the old layer covered with the cloth itself, seen clean with both bench cushions', 'nordic-boy-K-boy': 'drawn from the matcha layer of the same product in this room, as the ruling says',
        'japandi-boy-K-boy': 'drawn on the default drape of the room (fine gauze grid), like the --fix18 file of the old blanket', 'japandi-girl-K-girl': 'drawn on the closed default drape (--fix18): the old layer of this option had the hole round the cushion'}
S = {}
key = lambda r: r.get('step') or 'pub-' + r['slot']  # noqa: E731
site = {f: open(f'{REPO}/site/tools/tour/fb148/{f}', encoding='utf-8').read() for f in os.listdir(REPO + '/site/tools/tour/fb148')}
out, files = [], ['status/fb150-fix18b-2026-12-30.json'] + [f'scripts/render/fb150_fix18b_{x}.py' for x in ('beds', 'blanket', 'publish')]


def frame_of(n):
    st, rm, fr = Q.split(n)
    return {'boy': 'boy', 'girl': 'girl', 'work': 'work', 'hall': 'entry-' + fr.lower(), 'master': 'master' if fr == 'MB0' else 'master-mb1'}[rm] + '.' + st


def on_site(sf, slot, product, default):
    m = json.loads(site.get(sf + '.manifest.json', '{}'))
    w = (m.get('wheels') or {}).get(slot) or {}
    hit = [v['layer'] for k, v in (w.get('sets') or {}).items() if k.startswith(product)] or [r['layer'] for r in m.get('layers', []) if r.get('slot') == slot and default]
    return hit[0] if hit else None


def put(n, d, fr, r0, f18, name):
    q = f'{SC}/fb148/{n}/{f18}'
    c, e = json.load(open(q + '/cut.json')), {}
    for a, fld in (('layer', 'layers'), ('shadow', 'shadows')):
        e[a] = f"{fld}/{fr}/{r0['slot']}/{name}--fix18b.png"
        t = os.path.join(d, e[a])
        files.append(os.path.relpath(t, REPO))
        if not dry:
            os.makedirs(os.path.dirname(t), exist_ok=True)
            cv2.imwrite(t, cv2.imread(f'{q}/{a}.png', -1), [cv2.IMWRITE_PNG_COMPRESSION, 9])
    L, Sh = cv2.imread(q + '/layer.png', -1), cv2.imread(q + '/shadow.png', -1)
    e.update(edge_gates=ED.gates(r0['slot'], L, Sh), alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int((Sh < 255).sum()), bbox_px=c['bbox_px'], rnd2=dict(changed_outside=Q.rnd2(n, f18)))
    return e, c


for n in dict.fromkeys([*W, *JOB]):
    p = mpath(n)
    d, fr, sf = os.path.dirname(p), Q.split(n)[2], frame_of(n)
    todo = []
    for s, (f18, kind) in W.get(n, {}).items():
        r0 = Q.man(n)['steps'][s]
        assert not r0.get('light'), (n, s)
        prev = dict(r0['fix']['previous']) if '--fix18b' in r0['layer'] else {k: r0[k] for k in ('layer', 'shadow', 'manifest') if r0.get(k)}
        e, c = put(n, d, fr, r0, f18, r0['product'])
        e['fix'] = dict(round='QA round 18 second fix, 2026-12-30', by='scripts/render/' + c['by'], what=c['solid']['method'], previous=prev)
        todo.append((s, kind, r0, e, prev))
    new = None
    if n in JOB and n != CB:
        src, slot, _, _ = JOB[n]
        o0 = next(r for r in Q.man(n)['steps'].values() if r.get('product') == OLD)
        P = EV if n == NB else KH
        st = next((r['_k'] for r in Q.man(n)['steps'].values() if r.get('sku') == P['sku'] and '--fix18b' in r['layer']), None)
        k = 2
        while st is None:
            if f'o{k}-{slot}' not in Q.man(n)['steps']:
                st = f'o{k}-{slot}'
            k += 1
        e, c = put(n, d, fr, o0, f'f18b-{slot}~new', P['product'] + ('-04-beige-khaki' if n == NB else ''))
        new = dict(step=st, slot=slot, **P, default=False, **e, replaces=dict(step=o0['_k'], product=OLD, sku='CJCS235508402BY', why='discontinued at CJ', was_default=bool(o0.get('default'))), recoloured_from=src, method=c['solid']['method'], by='scripts/render/fb150_fix18b_blanket.py', qa='waiting')
    m = json.load(open(p, encoding='utf-8'))
    z0 = [(r['slot'], r.get('z')) for r in m['layers']]
    al = m['layers'] + [r for w in m['wheels'].values() for r in w]
    for s, kind, r0, e, prev in todo:
        rows = [r for r in al if key(r) == s]
        assert rows and all(r['layer'] == r0['layer'] for r in rows), (n, s, 'changed under me')
        for r in rows:
            r.update(json.loads(json.dumps(e)))
            if r.get('manifest'):
                r['published_manifest'] = r.pop('manifest')
            if (n, s) == (CB, 'o2-bedspread'):
                r.update(sku=EV['sku'], option=EV['option'])
        base = os.path.basename(prev['layer'])
        out.append(dict(room=n[:-len(fr) - 1], frame=fr, site_frame=sf, step=s, slot=r0['slot'], product=r0['product'], sku=rows[0].get('sku'), default=bool(rows[0].get('default', s.startswith(('d-', 'pub-')))), action='replace' if s != 'o3-bedspread' and kind != 'fail' or (n, s) == (CB, 'o2-bedspread') else 'add', kind=kind,
                        layer=os.path.relpath(os.path.join(d, e['layer']), REPO), shadow=os.path.relpath(os.path.join(d, e['shadow']), REPO), previous=prev, previous_live=any(base in v for f, v in site.items() if f.startswith(sf + '.')), what_changed=e['fix']['what'], by=e['fix']['by'],
                        site_layer_now=on_site(sf, r0['slot'], r0['product'], s.startswith(('d-', 'pub-'))), frees=FREES.get((n, s)), goes_with=GOES.get((n, s)), manifest=os.path.relpath(p, REPO), bbox_px=e['bbox_px'], edge_ok=e['edge_gates'].get('ok'), rnd2_far_px=e['rnd2']['changed_outside'], needs_paid_edit=False))
    if new:
        w = m['wheels'].setdefault(new['slot'], [])
        w[:] = [r for r in w if key(r) != new['step']] + [new]
        old = [r for r in al if r.get('product') == OLD]
        out.append(dict(room=n[:-len(fr) - 1], frame=fr, site_frame=sf, step=new['step'], slot=new['slot'], product=new['product'], sku=new['sku'], option=new.get('option'), default=False, action='add, in place of ' + new['replaces']['step'], kind='blanket replacement', replaces=new['replaces'], suggested_default=new['replaces']['was_default'],
                        z=next((r['z'] for r in m['layers'] if r['slot'] == new['slot']), old[0].get('z')), layer=os.path.relpath(os.path.join(d, new['layer']), REPO), shadow=os.path.relpath(os.path.join(d, new['shadow']), REPO), recoloured_from=new['recoloured_from'], what_changed=new['method'], by=new['by'], note=NOTE.get(n),
                        manifest=os.path.relpath(p, REPO), bbox_px=new['bbox_px'], edge_ok=new['edge_gates'].get('ok'), rnd2_far_px=new['rnd2']['changed_outside'], needs_paid_edit=False))
    assert z0 == [(r['slot'], r.get('z')) for r in m['layers']]
    files.append(os.path.relpath(p, REPO))
    if not dry:
        json.dump(m, open(p + '.tmp18b', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        os.replace(p + '.tmp18b', p)
    print(n, [(x['step'], x['kind'], x['edge_ok'], x['rnd2_far_px'], 'LIVE' if x.get('previous_live') else '') for x in out if x['manifest'] == os.path.relpath(p, REPO)], flush=True)
J = {'FOR-QA-FB150-R18-FIX2': dict(date='2026-12-30', by='render-agent', cost_usd=0, status='waits on QA; not merged',
     method='code only, from our own layers; the SKU photos of the two blankets and the pen cup were looked at and measured, never used as pixels. Old files stay, the new ones end in --fix18b',
     counts={k: sum(x['kind'] == k for x in out) for k in dict.fromkeys(x['kind'] for x in out)},
     notes=[
      'girl.japandi o2-bedspread is the discontinued blanket: nothing was cleaned there. o3-cushions (charcoal) can go in as soon as that option leaves the wheel; it was seen clean with the new khaki cover.',
      'boy.modern-country o2-bedspread: the site file (wheel-color v2) has grey patches behind the handles of basket 2 and is olive, while the SKU CJYD278625005EV is a light warm beige. The new file is the whole drape of the old muslin option in the colour of the SKU. If QA does not take it, keep assets/renders/wheel-color-2026-12-29/modern-country-boy/layers/K-boy/bedspread/bedspread-cj-six-layer-gauze-quilt-v2.png.',
      'The rows of one bed go in as a set (goes_with). boy.modern-country was seen with the site file of basket 1 (wheel-color v2).',
      'The two japandi striped sets are the duvet of the same product from our modern-country boy room, fitted to this bed; the sheet has the same two tones.',
      'work.modern-country cup: the layer of the boho study stops 2 px short on its right side; here the cup is whole. The boho layer itself was not changed.',
      'The khaki colour is #C9B59C on the SKU photo, turned to the light of each room; in five rooms the target was then set by eye beside the other cloths (ROOM in fb150_fix18b_blanket.py).',
      'The khaki blanket has no card in data/products yet, only data/leads/thin-wheels-2026-12-30/cards. Its studio still has to be new (ruling): not part of this round.',
      'mediterranean girl has no muslin layer in the manifests, so there was nothing to recolour (the ruling names her room).'],
     seen_on_the_way_not_fixed=[
      dict(frame='master.japandi', on_site=True, what='pillowcases o2 and o3 have a hole where the default cushion lay: with cushions o2 or o3 the wall and white scraps show round the cushion, at x1. Clean only with the default cushion. Not in the list of this round'),
      dict(frame='boy.modern-country', on_site=True, what='basket 1 and 2 were seen as they are; o2-pillowcase was torn behind the bunny at x1 and is fixed here')],
     blocked_until_other_action=[dict(frame='girl.japandi', option='o3-cushions', until='o2-bedspread (discontinued CJCS235508402BY) leaves the wheel')],
     needs_paid_edit=[], dropped=[], rows=out)}
if not dry:
    json.dump(J, open(REPO + '/status/fb150-fix18b-2026-12-30.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    open(SC + '/add.txt', 'w').write('\n'.join(sorted(set(files))))
print(len(out), 'rows', len(set(files)), 'files')
