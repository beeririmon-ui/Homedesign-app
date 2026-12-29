"""fb150_fix15_publish.py [--dry] ($0): the rows of fb150_fix15.py and fb150_fix15_clean.py as NEW files (--fix15) into the fb148 manifests, the SKU notes and the default swaps of the coordinator, and
status/fb150-fix15-2026-12-29.json. Every manifest is read again right before its write; only the rows named here change."""
import json
import os
import shutil
import sys

import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb150_w21_lib as Q  # noqa: E402
from fb150_w21_lib import ED, REPO, SC, mpath  # noqa: E402

dry = '--dry' in sys.argv
K = [a for a in sys.argv[1:] if a != '--dry']
swan = 'bronze from our own stills: ridged saucer and fluted socket, S handle with the curl of the SKU, metal highlights'
mug = 'body, rim, foot and handle from our own still of this SKU colour; '
crock = 'the weave of the paid edit on a body of 8 x 10 cm seen at the height of the counter: the mouth is almost shut'
W = {
 'boho-kitchen-D1': {'d-candle-holders': swan, 'o2-mug-set': mug + 'cream handle with a brown edge, clear dots', 'd-utensil-crock': crock},
 'boho-kitchen-D2': {'o2-mug-set': mug + 'cream handle with a brown edge, clear dots', 'd-utensil-crock': crock},
 'mediterranean-kitchen-D1': {'o2-mug-set': mug + 'the handle has the olive of the body, a thin brown edge'},
 'mediterranean-kitchen-D2': {'o2-mug-set': mug + 'the handle has the olive of the body, a thin brown edge'},
 'boho-master-MB0': {'d-candle-holders': swan, 'd-sill-vase': 'mouth shut at the height of the horizon; the rest of the vase is unchanged'},
 'boho-master-MB1': {'d-candle-holders': swan, 'd-sill-vase': 'mouth shut at the height of the horizon; the rest of the vase is unchanged'},
 'modern-country-master-MB0': {'o2-candle-holders': swan, 'o2-shelf-vase-left': 'whole rim, scroll handle joined to the rim and the belly, foot on the edge of the shelf, no light rim'},
 'modern-country-master-MB1': {'o2-candle-holders': swan, 'o2-shelf-vase-left': 'whole rim, scroll handle joined to the rim and the belly, foot on the edge of the shelf, no light rim'},
 'mediterranean-master-MB0': {'o3-candle-holders': 'speckled clay from the paid edit; deep saucer; the handle goes from the saucer up to the cup, as in the SKU', 'o3-trinket-dish': 'white-grey glaze, dense dark dots, brown clay rim, straight wall'},
 'mediterranean-master-MB1': {'o3-candle-holders': 'speckled clay from the paid edit; deep saucer; the handle goes from the saucer up to the cup, as in the SKU', 'o3-trinket-dish': 'white-grey glaze, dense dark dots, brown clay rim, straight wall'},
 'japandi-master-MB1': {'d-trinket-dish': 'cut again by hand from the paid edit: the pale blue wedge is out', 'o2-trinket-dish': 'slab of 10 x 10 cm flat on the table with its edges along the table, contact shadow, darker stone', 'o3-trinket-dish': 'white glaze, beige raw rim, straight wall, small dots; stands on the table to the right of the tray'},
 'japandi-work-W0': {'d-bookends': 'two boards of 10 x 15.3 cm as 3D blocks with the walnut of our own still, seen from under: no metal foot over the shelf, no white line; true size (they were about 30% too small)', 'o2-shelf-object': 'soft shade to the foot, tone of the room, no sharp light edge',
                     'o2-shelf-boxes': 'not on the list: wall, corners of the old bookends and the foot of the default vase were baked into this layer and showed under bookends or vase 2; out, soft wall shadow'},
 'mediterranean-work-W0': {'d-candle-holder': 'the M size, 26 cm: slim column, thin dish at the top, wide domed foot; black iron of our own still', 'd-shelf-boxes': '3D crate 29 x 20.5 x 13: boards and corner posts of one wood on the front and on the side, posts joined to the boards'},
 'nordic-work-W0': {'d-desk-tray': 'thick rounded rim, sunk floor, pink-beige travertine, 24 x 17 x 1.8 cm'},
 'modern-country-work-W0': {'o2-shelf-object': 'rounded wall on a small foot, tan rim, no paper corners', 'o2-shelf-boxes': 'not on the list: wall and the rim of the old bowl were baked into this layer and showed over bowl 2; out, soft wall shadow'},
 'boho-work-W0': {'o2-shelf-object': 'rounded wall on a small foot, tan rim, no paper corners'},
 'nordic-girl-K-girl': {'o2-pillowcase': 'the piece of headboard is out of the cloth layer; one shadow in the shadow layer, no pink streak'},
 'boho-girl-K-girl': {'d-bedding': 'the loose pale patch over the right pillow is out'},
 'mediterranean-girl-K-girl': {'o2-doll': 'wall and the outline of the default bookend are out of the layer; one soft shadow'},
}
SKU = {('mediterranean-work-W0', 'd-candle-holder'): ('12000059804185933', {'color': 'tyzt-m-hei'}, 'M, 26 cm: the option of the row; the card still marks L (…932) as in_room'),
       ('nordic-work-W0', 'd-desk-tray'): ('CJYD238979001AZ', {'other': 'beige-hole'}, 'variant id instead of the parent id'),
       ('japandi-master-MB1', 'o3-trinket-dish'): ('12000043383204411', {'color': '1pcs-style-b'}, 'the drawn dish is the white one with the beige rim; the card still marks caramel (…410) as in_room'),
       ('japandi-bath-B1', 'o2-ledge-planter'): ('12000058389302454', {'color': '26681-3'}, 'the drawn pot is 26681-3; the card still marks 26681-1 (…453) as in_room'),
       ('mediterranean-kitchen-D1', 'o3-bowl'): ('CJCJ241334805EV', {'other': 'large-white'}, 'variant id instead of the parent id'), ('mediterranean-kitchen-D2', 'o3-bowl'): ('CJCJ241334805EV', {'other': 'large-white'}, 'variant id instead of the parent id')}
SWAP = [('boho-kitchen-D1', 'candle-holders', 'o2-candle-holders'), ('boho-master-MB0', 'candle-holders', 'o2-candle-holders'), ('boho-master-MB1', 'candle-holders', 'o2-candle-holders'),
        ('boho-master-MB0', 'sill-vase', 'o2-sill-vase'), ('boho-master-MB1', 'sill-vase', 'o2-sill-vase')]
R15 = {(r['room'] + '-' + r['frame'], r['step']): r for r in json.load(open(REPO + '/docs/qa/fb150-round15-2026-12-29.json'))['rows']}


def key(r):
    return r.get('step') or 'pub-' + r['slot']


out, files, sw_, sk_ = [], [], [], []
for n in sorted(set(W) | {a for a, _ in SKU}):
    if K and n not in K:
        continue
    p = mpath(n)
    d, fr = os.path.dirname(p), Q.split(n)[2]
    new = {}
    for s, what in W.get(n, {}).items():
        q = f'{SC}/fb148/{n}/{s}'
        c = json.load(open(q + '/cut.json'))
        r0 = Q.man(n)['steps'][s]
        L, S = cv2.imread(q + '/layer.png', -1), cv2.imread(q + '/shadow.png', -1)
        e = {}
        for a, f in (('layer', 'layers'), ('shadow', 'shadows')):
            e[a] = f"{f}/{fr}/{r0['slot']}/{r0['product']}--fix15.png"
            t = os.path.join(d, e[a])
            assert not os.path.exists(t) or r0['layer'].endswith('--fix15.png') or dry, t
            files.append(os.path.relpath(t, REPO))
            if not dry:
                os.makedirs(os.path.dirname(t), exist_ok=True)
                shutil.copy(f'{q}/{a}.png', t)
        prev = r0['fix']['previous'] if r0['layer'].endswith('--fix15.png') else dict(layer=r0['layer'], shadow=r0['shadow'])
        e.update(edge_gates=ED.gates(r0['slot'], L, S), alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int((S < 255).sum()), bbox_px=c['bbox_px'], rnd2=dict(changed_outside=Q.rnd2(n, s)),
                 fix=dict(round='QA round 15 fix, 2026-12-29', by='scripts/render/' + ('fb150_fix15_clean.py' if 'method' in c['solid'] else 'fb150_fix15.py'), how=c['solid'], what=what, previous=prev))
        new[s] = (e, prev, r0)
    m = json.load(open(p, encoding='utf-8'))                  # read again, right before the write
    z0 = [(r['slot'], r['z']) for r in m['layers']]
    al = m['layers'] + [r for w in m['wheels'].values() for r in w]
    for s, (e, prev, r0) in new.items():
        rows = [r for r in al if key(r) == s]
        assert rows and all(r['layer'] == r0['layer'] for r in rows), (n, s, 'changed under me')
        for r in rows:
            r.update(json.loads(json.dumps(e)))
        o = R15.get((n, s))
        out.append(dict(frame=' '.join([n[:-len(fr) - 1], fr]), slot=r0['slot'], step=s, product=r0['product'], default=bool(rows[0].get('default')), layer=os.path.relpath(os.path.join(d, e['layer']), REPO), shadow=os.path.relpath(os.path.join(d, e['shadow']), REPO),
                        previous={k: os.path.relpath(os.path.join(d, v), REPO) for k, v in prev.items()}, what_changed=e['fix']['what'], material=e['fix']['how'].get('mat'), what_was_wrong=o and o['reason'], was=o and o['verdict'], bbox_px=e['bbox_px'],
                        edge_ok=e['edge_gates'].get('ok'), rnd2_far_px=e['rnd2']['changed_outside'], sku=r0.get('sku')))
    for (a, s), (sku, opt, why) in SKU.items():
        if a == n:
            rows = [r for r in al if key(r) == s]
            assert rows, (n, s)
            old = rows[0].get('sku')
            for r in rows:
                r.update(sku=sku, option=opt, sku_note=why)
            sk_.append(dict(frame=n, step=s, product=rows[0]['product'], old=old, new=sku, why=why))
            for o in out:
                if o['frame'].replace(' ', '-') == n and o['step'] == s:
                    o['sku'] = sku
    for a, sl, s in SWAP:
        if a == n:
            i = next(i for i, r in enumerate(m['layers']) if r['slot'] == sl)
            was = m['layers'][i]
            if key(was) == s:
                continue
            w = m['wheels'][sl]
            nr = next(r for r in w if key(r) == s)
            for r in w:
                r['default'] = r is nr
            nr.update(z=was['z'], shadow_z=was['shadow_z'], default_why='coordinator, 2026-12-29: the default until the swan pair / tall sand vase pass QA')
            m['layers'][i] = json.loads(json.dumps(nr))
            sw_.append(dict(frame=n, slot=sl, old=key(was), new=s))
            for o in out:
                if o['frame'].replace(' ', '-') == n and o['step'] == key(was):
                    o['default'] = False
    assert z0 == [(r['slot'], r['z']) for r in m['layers']]
    files.append(os.path.relpath(p, REPO))
    if not dry:
        json.dump(m, open(p + '.tmp15', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        os.replace(p + '.tmp15', p)
    print(n, list(new), [o['edge_ok'] for o in out[-len(new):]] if new else '', [o['rnd2_far_px'] for o in out[-len(new):]] if new else '', flush=True)
J = {'FOR-QA-FB150-R15-FIX': dict(date='2026-12-29', by='render-agent', cost_usd=0, status='waits on QA; not merged',
     method='scripts/render/fb150_fix15.py (3D bodies, colour baked from our own stills and paid edits, fb150_fix15_lib.py), fb150_fix15_clean.py (pieces of neighbours out of old layers), fb150_fix15_publish.py; every old file stays, the new ones end in --fix15',
     notes=['Nothing was dropped and no row needs a paid edit.',
            'Two rows are extra: lidded boxes 2 in japandi work and in modern-country work carried pieces of the wall and of their neighbours; with the new bookends and the new bowl they would have shown.',
            'Default swaps are in the manifests; the swan pair and the tall sand vase are now drawn for a switch back after QA.',
            'Three cards mark another variant as in_room than the one drawn here: taper holder (L, drawn M), raw rim dish 8.5 (caramel, drawn white), ribbed pot (26681-1, drawn 26681-3). Cards were not changed.',
            'The utensil crock is drawn at 8 x 10 cm (SKU A, size picture of the supplier); it is small in the frame because it is small.'],
     default_swaps=sw_, sku_changes=sk_, rows=out)}
if not dry:
    f = REPO + '/status/fb150-fix15-2026-12-29.json'
    json.dump(J, open(f, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    open(SC + '/add.txt', 'w').write('\n'.join(sorted(set(files)) + ['status/fb150-fix15-2026-12-29.json', *('scripts/render/' + x for x in ('fb150_fix15.py', 'fb150_fix15_lib.py', 'fb150_fix15_clean.py', 'fb150_fix15_publish.py'))]))
print(len(out), 'rows', len(sw_), 'swaps', len(sk_), 'sku')
