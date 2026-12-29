"""fb150_fix17_publish.py [--dry] ($0): the rows of fb150_fix17.py as NEW files (--fix17) into the fb154 manifests of their frames; every path starts from the room folder (the `layers` folder of the site's
room file). The walnut of the master bedroom, which waits for QA, gets a manifest of its own, so that the Linen that passed can be connected without it. The clean neighbour layers stand under
`neighbours`; the published wheel manifests are not touched. Writes status/fb150-fix17-2026-12-29.json."""
import copy
import json
import os
import shutil
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb150_fix17 as X  # noqa: E402
import fb150_w21_lib as B  # noqa: E402
import wheel_fb128 as W  # noqa: E402
from fb148_edge import gates  # noqa: E402

dry = '--dry' in sys.argv
Q17 = {(r['site_frame'], r['step']): r for r in json.load(open(f'{B.REPO}/docs/qa/fb150-round17-2026-12-29.json', encoding='utf-8'))['rows']}
GRAY = 'the card id says 150x260; the SKU drawn and sold here is 200x260 (CJYD218713937KP); the card was not renamed'
# frame: (step, slot, old step, hem seen, what changed)
ROWS = {
 X.K: ('r17-curtains', 'curtains', 'o4-curtains', 'the cloth ends at the chair back, the rim of the table, the pedestal and the leather seat, cut by hand; the cloth itself is the one that passed', None),
 X.W0: ('r17-curtains', 'curtains', 'o4-curtains', 'the loose strip under the right fold is out', None),
 X.M0: ('r17-curtains-walnut', 'curtains', 'o5-curtains', 'folds and weave of the paid edit on every fold, no flat or pink front fold, no sill showing; hem at 0.22 m, its left corner is seen beside the bed', None),
 X.M1: ('r17-curtains-walnut', 'curtains', 'o5-curtains', 'cloth of the paid kitchen edit (opaque) turned round, so no sill shows; hem at 0.22 m, which is behind the bench', 'assets/prompts/fb148-wheels-2026-12-25/FB148-warm-modern-kitchen-D1-o4-curtains.json'),
 X.GI: ('r17-roman-blind', 'roman-blind', 'o4-roman-blind', "right panel again from the paid edit: no burnt fold, weave on every fold; the left panel is the one that passed", None),
 X.NO: ('r17-curtains', 'curtains', 'o4-curtains', 'whole cloth behind the plant with its own folds; light, folds and weave of the published cloth, neutral light gray', None),
 X.JA: ('r17-curtains', 'curtains', 'o4-curtains', 'whole cloth behind the twigs; the front fold is back; the strip on the window frame is out; neutral light gray', None),
 X.ME: ('r17-curtains', 'curtains', 'o4-curtains', 'full length: by the house camera the floor line of the cloth lies just under the lower margin of the frame, so the cloth runs out of the picture and no hem hangs over the floor; the braid is 2 cm in from the edge, with plain cloth outside it', None),
}
NEAR = {
 X.W0: [('r17-wall-sconce-swan', 'wall-sconce', 'wall-sconce-cj-black-swan-arm-pleated-linen', 'layers/wall-sconce/wall-sconce-cj-black-swan-arm-pleated-linen-v2.png', 'the lamp and its light on the wall only; the light fades before the curtain'),
        ('r17-wall-sconce-rubberwood', 'wall-sconce', 'wall-sconce-cj-rubberwood-pleated', 'layers/wall-sconce/wall-sconce-cj-rubberwood-pleated.png', 'the lamp and its light on the wall only; the light fades before the curtain')],
 X.BO: [('r17-pillowcase-hemp', 'pillowcase', 'pillowcases-cj-pure-linen-envelope-pair-48x74-rain-and-dew-hemp', 'layers/pillowcase/pillowcases-cj-pure-linen-envelope-pair-48x74-rain-and-dew-hemp-fb94c.png', 'two pieces of green wall over the pillow are out'),
        ('r17-pillowcase-khaki', 'pillowcase', 'pillowcases-cj-pure-linen-envelope-pair-48x74-light-khaki', 'layers/pillowcase/pillowcases-cj-pure-linen-envelope-pair-48x74-light-khaki-fb94c.png', 'two pieces of green wall over the pillow are out')],
 X.NO: [('r17-curtains-whole', 'curtains', None, None, 'the default curtain whole behind the plant'), ('r17-planter', 'planter', None, None, 'leaves and branches alone; no pieces of the old curtain, no torn shadow on the cloth')],
 X.JA: [('r17-curtains-whole', 'curtains', None, None, 'the default curtain whole behind the twigs'), ('r17-vase', 'vase', None, None, 'whole twigs, no pieces of the old curtain and no light strip on the window frame')],
}
step = lambda n, s: [cv2.imread(f'{B.SC}/fb148/{n}/{s}/{k}.png', -1) for k in ('layer', 'shadow')]  # noqa: E731


def raw(n, o):
    im = B.plate(n)
    for r in sorted(B.man(n)['layers'], key=lambda r: r['z']):
        s = o.get(r['slot'])
        im = W.compose(im, [tuple(step(n, s)) if s else (B.img(n, r['_k']), B.img(n, r['_k'], 'shadow'))])
    return im


def rnd2(n, o):
    d = np.abs(raw(n, {}).astype(int) - raw(n, o).astype(int)).max(2)
    z = np.zeros((B.H, B.WD), bool)
    for sl, s in o.items():
        k = 'pub-' + sl
        for L, S in (step(n, s), (B.img(n, k), B.img(n, k, 'shadow'))):
            z |= (L[..., 3] > 0) | (S < 255)
    return int(((d > 0) & ~z).sum()), d


files, rows, nrows, checked = [], [], [], []


def put(n, root, fr, s, slot, name):
    e = {}
    L, S = step(n, s)
    for a, im in (('layer', L), ('shadow', S)):
        e[a] = f'fb154/{a}s/{fr}/{slot}/{name}--fix17.png'
        t = os.path.join(root, e[a])
        assert not os.path.exists(t) or np.array_equal(cv2.imread(t, -1), im), t
        if not dry:
            os.makedirs(os.path.dirname(t), exist_ok=True)
            shutil.copy(f'{B.SC}/fb148/{n}/{s}/{a}.png', t)
        files.append(os.path.relpath(t, B.REPO))
    c = json.load(open(f'{B.SC}/fb148/{n}/{s}/cut.json'))
    e.update(alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int((S < 255).sum()), bbox_px=c['bbox_px'], edge_gates=gates(slot, L, S), made='scripts/render/' + c['by'], method=c['solid']['method'])
    return e


for n in B.OLD:
    if n == 'warm-modern-living-M0-W':
        continue
    m = B.man(n)
    root, fr = m['root'], m['tour'].get('frame_id') or m['tour']['camera']
    p = next(q for q in (f'{root}/manifest-wheels-fb154-{fr}.json', f'{root}/layers/manifest-wheels-fb154-{fr}.json') if os.path.exists(q))
    M = json.load(open(p, encoding='utf-8'))
    slot = next(iter(M['wheels']))
    wh = M['wheels'][slot]
    fixed_paths = 0
    for e in list(wh['sets'].values()) + M.get('neighbours', []):
        for a in ('layer', 'shadow'):
            if e[a].startswith('../fb154/') and not os.path.exists(os.path.join(root, e[a])):
                e[a] = e[a][3:]
                fixed_paths += 1
    M['paths_from'] = os.path.relpath(root, B.REPO)
    for cid, e in wh['sets'].items():
        q = Q17.get((B.OLD[n], e.get('step')))
        if q and q['verdict'] != 'fail':
            e['qa'] = dict(round=17, verdict=q['verdict'])
    if n in ROWS:
        s, sl, was, what, pr = ROWS[n]
        cid = next(c for c, e in wh['sets'].items() if e.get('step') == was or e.get('fix', {}).get('step_before') == was)
        e = wh['sets'][cid]
        prev = e['fix']['previous'] if 'fix' in e else dict(layer=e['layer'], shadow=e['shadow'])
        o = {sl: s}
        for a in NEAR.get(n, []) if n in (X.NO, X.JA) else []:
            if a[1] != sl:
                o[a[1]] = a[0]
        px, _ = rnd2(n, o)
        e.update(put(n, root, fr, s, sl, cid), rnd2=dict(changed_outside=px), step=s, qa=dict(round=17, verdict='fail', now='fixed, waits on QA'), fix=dict(round='QA round 17 fix, 2026-12-29', by='scripts/render/fb150_fix17.py', what=what, step_before=was, previous=prev))
        if pr:
            e['prompt_records'] = [pr]
        if 'light-gray' in cid:
            e['note'] = GRAY
        r = Q17[(B.OLD[n], was)]
        mp = p
        if len([1 for x in wh['sets'].values() if not x.get('default')]) > 1:                    # Linen passed: the walnut goes into its own manifest
            mp = p.replace(f'fb154-{fr}.json', f'fb154-walnut-{fr}.json')
            M2 = copy.deepcopy(M)
            M2['id'] += '-walnut'
            w2 = M2['wheels'][slot]
            keep = [w2['default'], cid]
            w2['order'], w2['sets'] = keep, {k: w2['sets'][k] for k in keep}
            M2.pop('neighbours', None)
            wh['order'] = [k for k in wh['order'] if k != cid]
            del wh['sets'][cid]
            if not dry:
                json.dump(M2, open(mp, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
            files.append(os.path.relpath(mp, B.REPO))
            checked.append((mp, M2, root))
        rows.append(dict(room=n[:-len(fr) - 1], frame=fr, site_frame=B.OLD[n], step=s, step_before=was, slot=sl, product=cid, sku=e['products'][0]['sku'], option=e['products'][0]['option'], layer=os.path.relpath(os.path.join(root, e['layer']), B.REPO),
                         shadow=os.path.relpath(os.path.join(root, e['shadow']), B.REPO), previous={k: os.path.relpath(os.path.join(root, v), B.REPO) for k, v in prev.items()}, manifest=os.path.relpath(mp, B.REPO), what_was_wrong=r['reason'], what_changed=what,
                         hem_above_floor_m=e['hem_above_floor_m'], edge_gate_ok=e['edge_gates'].get('ok'), rnd2_far_px=px, goes_with=[a[2] or 'neighbours: ' + a[1] for a in NEAR.get(n, [])] or None, **({'note': GRAY} if 'light-gray' in cid else {})))
    if n in NEAR:
        old_nb = {a['slot']: a for a in M.get('neighbours', [])}
        nb = []
        for s, sl, prod, src, what in NEAR[n]:
            d = next(r for r in m['layers'] if r['slot'] == sl)
            prod = prod or d['product']
            if src:
                rp = dict(layer=src, shadow=src.replace('layers/', 'shadows/', 1))
            else:
                rp = old_nb[sl]['replaces'] if 'replaces' in old_nb.get(sl, {}) else d['rel']
            assert all(os.path.exists(os.path.join(root, v)) for v in rp.values()), rp
            where = []
            t = m['tour']
            for f in dict.fromkeys([t['manifest'], t.get('wheel_manifest'), *(t.get('wheel_manifests') or [])]):
                if f and os.path.basename(rp['layer']) in open(os.path.join(root, f), encoding='utf-8').read():
                    where.append(os.path.relpath(os.path.join(root, f), B.REPO))
            e = dict(slot=sl, product=prod, z=d['z0'], replaces=dict(rp), replace_in=where, **put(n, root, fr, s, sl, prod + ('-whole' if s.endswith('whole') else '')), what=what, qa='waits on QA')
            nb.append(e)
            nrows.append(dict(room=n[:-len(fr) - 1], frame=fr, site_frame=B.OLD[n], slot=sl, product=prod, default=prod == d['product'], layer=os.path.relpath(os.path.join(root, e['layer']), B.REPO), shadow=os.path.relpath(os.path.join(root, e['shadow']), B.REPO),
                              replaces={k: os.path.relpath(os.path.join(root, v), B.REPO) for k, v in rp.items()}, replace_in=where, manifest=os.path.relpath(p, B.REPO), what_changed=what, edge_gate_ok=e['edge_gates'].get('ok')))
        M['neighbours'] = nb
        if n in (X.NO, X.JA):                       # the default picture with the two clean files, against the default picture
            px, d = rnd2(n, {a[1]: a[0] for a in NEAR[n]})
            nrows[-1]['default_picture_with_both'] = dict(changed_outside_px=px, px_over_8=int((d > 8).sum()), px_over_25=int((d > 25).sum()))
    if not dry:
        json.dump(M, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    files.append(os.path.relpath(p, B.REPO))
    checked.append((p, M, root))
    print(n, 'paths corrected', fixed_paths, flush=True)
bad, tot = [], 0
for p, M, root in checked:
    for w in M['wheels'].values():
        for e in [*w['sets'].values(), *M.get('neighbours', [])]:
            for a in ('layer', 'shadow'):
                tot += 1
                if not os.path.exists(os.path.join(root, e[a])):
                    bad.append((os.path.basename(p), e[a]))
print('paths checked from the room folder', tot, 'missing', bad)
out = {'FOR-QA-FB150-R17-FIX': dict(date='2026-12-29', by='render-agent', cost_usd=0, status='waits on QA; not merged', method='scripts/render/fb150_fix17.py, fb150_fix17_publish.py; every old file stays, the new ones end in --fix17', path_check=dict(from_='the layers folder of the site room file', checked=tot, missing=bad),
       notes=['Colours and folds are judged in the finished picture (fb16 grade; a glow tied to the default curtain or blind is left out, as the site does).',
              'MB0 and MB1: the walnut now has a manifest of its own (manifest-wheels-fb154-walnut-MB0.json / -MB1.json); manifest-wheels-fb154-MB0.json and -MB1.json hold only the Linen that passed, so they can be connected now without an exclusion.',
              'nordic and japandi living: the gray curtain and the two neighbour files go in together; the two files also fit the default curtain. Without them the old plant and vase show pieces of the old curtain.',
              'work and boy: the clean sconces and pillowcases are under neighbours in the fb154 manifest, with the file they replace and the manifests that name it (replace_in). The published manifests were not changed.',
              'japandi: the second vase (589009), hidden on the site, still carries a small piece of the old curtain at one twig.',
              GRAY], needs_paid_edit=[], dropped=[], rows=rows, neighbours=nrows)}
if not dry:
    json.dump(out, open(f'{B.REPO}/status/fb150-fix17-2026-12-29.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    files += ['status/fb150-fix17-2026-12-29.json', 'scripts/render/fb150_fix17.py', 'scripts/render/fb150_fix17_publish.py']
    open(f'{B.SC}/files17.txt', 'w').write('\n'.join(dict.fromkeys(files)))
for r in rows + nrows:
    print(r['site_frame'], r['slot'], r['product'][:45], 'edge', r['edge_gate_ok'], 'rnd2', r.get('rnd2_far_px'), r.get('default_picture_with_both', ''), r.get('replace_in', ''))
