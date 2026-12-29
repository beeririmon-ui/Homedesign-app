"""fb150_w21_pubold.py [--dry] ($0): the curtain options of the first houses, as NEW wheel manifests in the format their site rooms already read (wheels.<slot>.sets). Nothing published is changed:
new files under <room folder>/fb154/, one manifest-wheels-fb154-<frame>.json per frame beside the frame's own wheel manifest. `neighbours`: rows of the default picture that carried pieces of the
old curtain, with their clean files (the default picture stays the same to the eye); they have to be taken together with the option."""
import json
import os
import shutil
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_run as F  # noqa: E402
import fb150_w21_lib as B  # noqa: E402
from fb148_edge import gates  # noqa: E402

C, P = 'data/leads/curtains-2026-12-29/cards/', 'data/products/curtains/'
WAL = (P + 'curtains-cj-japanese-linen-half-shade-200x260-brown.json', 'CJYD218713910JQ', {'color': 'brown', 'size': '200x260', 'style': 'hook'}, 0.22)
GRY = (C + 'curtains-cj-japanese-linen-light-gray-150x260.json', 'CJYD218713937KP', {'color': 'light-gray', 'size': '200x260', 'style': 'hook'}, 0.22)
AMB = (P + 'curtains-cj-wabi-linen-sheer-132x274-amber.json', 'CJYD370939225YB', {'color': 'amber', 'size': '132x274'}, 0.08)
LIN = (P + 'curtains-cj-wabi-linen-sheer-132x274-linen.json', 'CJYD370939220TG', {'color': 'linen', 'size': '132x274'}, 0.08)
CHA = (C + 'shower-curtain-cj-linen-look-charcoal-200x240.json', 'CJYD236063514NM', {'color': 'linen-gray-large-hole', 'size': '200x240'}, 0.05)
DBR = (C + 'shower-curtain-cj-waffle-120-dark-brown-180x200.json', 'CJYD182728828BY', {'color': 'brown', 'size': '180x200'}, 0.05)
COF = (C + 'curtains-cj-short-linen-sheer-pair-132x213-coffee.json', 'CJYD375151539MN', {'color': 'brown', 'size': '132x213', 'set': 'pair'}, 0.69)
MTE = (C + 'curtains-cj-short-linen-sheer-pair-132x213-milk-tea.json', 'CJYD375151547UF', {'color': 'milk-tea', 'size': '132x213', 'set': 'pair'}, 0.69)
BRA = (C + 'curtains-cj-jute-braid-edge-150x300.json', 'CJYD241248724XC', {'color': 'jute-lace-wear-rod-type', 'size': '150x300'}, 0.0)
ROWS = {
 'warm-modern-kitchen-D1': [('o4-curtains', WAL)], 'warm-modern-work-W0': [('o4-curtains', AMB)], 'warm-modern-master-MB0': [('o4-curtains', LIN), ('o5-curtains', WAL)],
 'warm-modern-master-MB1': [('o4-curtains', LIN), ('o5-curtains', WAL)], 'warm-modern-bath-B1': [('o4-shower-curtain', CHA), ('o5-shower-curtain', DBR)],
 'warm-modern-bath-B2': [('o4-shower-curtain', CHA), ('o5-shower-curtain', DBR)], 'warm-modern-boy-K-boy': [('o4-roman-blind', COF)], 'warm-modern-girl-K-girl': [('o4-roman-blind', MTE)],
 'nordic-living-M0-N': [('o4-curtains', GRY)], 'japandi-living-M0-J': [('o4-curtains', GRY)], 'mediterranean-living-M0-MED': [('o4-curtains', BRA)],
}
NEAR = {'nordic-living-M0-N': ['fix-curtains', 'fix-planter'], 'japandi-living-M0-J': ['fix-curtains', 'fix-vase']}
dry, L_ = '--dry' in sys.argv, json.load(open(F.MAIN))['jobs']
files, qa = [], []
for n, R in ROWS.items():
    m = B.man(n)
    t, root = m['tour'], m['root']
    fr = n.split('-', 3)[-1] if 'living' not in n else n.split('living-')[1]
    fr = t.get('frame_id') or t['camera']
    wm = t.get('wheel_manifest') or (t.get('wheel_manifests') or [t['manifest']])[0]
    od = os.path.dirname(os.path.join(root, wm))                       # the folder the paths of that manifest start from
    raw = json.load(open(os.path.join(root, t['manifest'])))
    slot = R[0][0].split('-', 1)[1]
    d0 = next(r for r in raw['layers'] if r['slot'] == slot and r.get('frame', fr) == fr and r.get('default') is not False)
    base = os.path.relpath(root, od)

    def put(step, slot, name):
        e = {}
        for a in ('layer', 'shadow'):
            v = 1
            while True:
                rel = os.path.normpath(f"{base}/fb154/{a}s/{fr}/{slot}/{name}{'' if v == 1 else f'--v{v}'}.png")
                dst, sr = os.path.join(od, rel), f'{B.SC}/fb148/{n}/{step}/{a}.png'
                if not os.path.exists(dst) or np.array_equal(cv2.imread(dst, -1), cv2.imread(sr, -1)):
                    break
                v += 1
            if not dry:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy(sr, dst)
                files.append(os.path.relpath(dst, B.REPO))
            e[a] = rel
        L, S = B.img(n, step), B.img(n, step, 'shadow')
        cut = json.load(open(f'{B.SC}/fb148/{n}/{step}/cut.json'))
        e.update(alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int((S < 255).sum()), bbox_px=cut['bbox_px'], edge_gates=gates(slot, L, S), made='scripts/render/' + cut['by'], method=cut['solid']['method'])
        return e

    sets = {d0['product']: dict(default=True, layer=d0['layer'], shadow=d0['shadow'], source="the frame's own default layer (unchanged)")}
    for step, (card, sku, opt, hem) in R:
        cd = json.load(open(os.path.join(B.REPO, card), encoding='utf-8'))
        assert any(str(k.get('id')) == sku for k in (cd.get('options') or {}).get('skus') or []), (card, sku)
        cid = os.path.basename(card)[:-5]
        e = dict(products=[dict(card_id=cid, card=card, sku=sku, option=opt, role='curtain')], default=False, studio=None, **put(step, slot, cid), hem_above_floor_m=hem, step=step, rnd2=dict(changed_outside=B.rnd2(n, step)))
        k = f'RL-{n}-{step}'
        tk = F.takes(k, L_)
        if tk:
            e['prompt_records'] = [f'assets/prompts/fb148-wheels-2026-12-25/{F.lid_of(k, x)}.json' for x in tk]
        sets[cid] = e
        qa.append(dict(room=n.rsplit(fr, 1)[0].rstrip('-'), frame=fr, step=step, slot=slot, product=cid, sku=sku, option=opt, layer=os.path.relpath(os.path.join(od, e['layer']), B.REPO), shadow=os.path.relpath(os.path.join(od, e['shadow']), B.REPO),
                       edge_ok=e['edge_gates'].get('ok'), rnd2=e['rnd2']['changed_outside'], made=e['made'], manifest=os.path.relpath(f'{od}/manifest-wheels-fb154-{fr}.json', B.REPO)))
        print(n, step, cid[:50], sku, 'rnd2', e['rnd2']['changed_outside'], 'edge', e['edge_gates'].get('ok'), flush=True)
    out = dict(id=f'{raw["id"] if raw.get("id") else n}-wheels-fb154', frame=fr, frames=[fr], room=raw.get('room'), style=raw.get('style'), canvas=[B.WD, B.H], frame_box=raw.get('frame_box'), note='FB154-FB156 curtains (2026-12-29); options only, waits for QA. The layers are in the space of the frame before its fb16 grade, like every layer here',
               layers=[], wheels={slot: dict(slot=slot, z=d0['z'], shadow_z=d0.get('shadow_z', d0['z'] - 1), default=d0['product'], order=list(sets), sets=sets)})
    if slot == 'roman-blind':
        out['wheels'][slot]['proposed_default'] = list(sets)[-1]
    nb = []
    for s in NEAR.get(n, []):
        sl = s.split('-', 1)[1]
        r = next(r for r in raw['layers'] if r['slot'] == sl and r.get('default') is not False)
        nb.append(dict(slot=sl, product=r['product'], z=r['z'], replaces=dict(layer=r['layer'], shadow=r['shadow']), **put(s, sl, str(r['product']) + '-whole')))
    if nb:
        out['neighbours'] = nb
    p = f'{od}/manifest-wheels-fb154-{fr}.json'
    if not dry:
        json.dump(out, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        files.append(os.path.relpath(p, B.REPO))
json.dump(dict(files=files, rows=qa), open(f'{B.SC}/pubold.json', 'w'), indent=1, ensure_ascii=False)
