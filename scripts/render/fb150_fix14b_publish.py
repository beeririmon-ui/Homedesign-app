"""fb150_fix14b_publish.py [write] ($0): the second pass (fb150_fix14b.py) as new files (--f14b), its rows in the fb148 manifests (read again right before the write),
status/fb150-fix14b-2026-12-29.json. No file is written over."""
import datetime as dt
import json
import os
import sys

import cv2
import numpy as np

from fb150_fix14_lib import BB, BG, CB, H, REPO, ROOT, SC, TB, TG, WD, cur, man, room, split

GO = 'write' in sys.argv
Q = {(r['frame'], r['step']): r['reason'] for r in json.load(open(f'{REPO}/docs/qa/fb150-round14-fix-2026-12-29.json'))['rows'] if r['verdict'] == 'fail'}
MORE = {(BG, 'd-bedding'): 'a torn patch of shade on the wall right of the pillows (live)', (BG, 'd-bookshelf'): 'the ledges slope down to the right, the wall lines rise (live)', (BB, 'd-bookshelf'): 'the ledges slope down to the right, the wall lines rise (live)',
        (BB, 'o2-bedding'): None}
WEAK = {(TB, 'o2-bedspread'): 'the cloth is a little softer than in the boho room; the label is tan', (TB, 'o2-bedding'): 'the far part under the bedspreads is smooth, only seen without one',
        (BB, 'd-bedspread'): 'a few light dots on the edge by the footboard, at x3 only', (BG, 'o2-bedding'): 'the stripes are drawn in code on the real folds'}
PER = {(TB, 'o2-bookshelf'), (BB, 'd-bookshelf'), (BG, 'd-bookshelf')}
out = []
for n in (TG, TB, BG, BB, CB):
    rm, fr = split(n)
    M, P = man(n), f'{ROOT}/{rm}/'
    od, ch = f'{SC}/out/{n}', {}
    for sid in sorted(os.listdir(od)) if os.path.isdir(od) else ():
        r0, new = M['steps'][sid], {}
        for k in ('layer', 'shadow'):
            px, was = cv2.imread(f'{od}/{sid}/{k}.png', -1), r0[k]
            if np.array_equal(cv2.imread(f'{REPO}/{was}', -1), px):
                continue
            rel = os.path.splitext(was)[0].replace('--f14', '') + '--f14b.png'
            new[k] = (was, rel)
            if GO:
                p = f'{REPO}/{rel}'
                if os.path.exists(p):
                    assert np.array_equal(cv2.imread(p, -1), px), p
                else:
                    cv2.imwrite(p, px, [cv2.IMWRITE_PNG_COMPRESSION, 9])
        ch[sid] = json.load(open(f'{od}/{sid}/cut.json')), new
    full, base, rn = room(n), {r['slot']: r['step'] for r in M['layers']}, {}
    for s, r in M['steps'].items():
        b = base.get(r['slot'])
        if not b or b == s or not (s in ch or b in ch):
            continue
        reg = np.zeros((H, WD), bool)
        for q in (s, b):
            for k in ('shadow', 'layer', 'light'):
                x = cur(n, q, k)
                if x is not None:
                    reg |= x[..., 3] > 0 if k == 'layer' else (x if x.ndim == 2 else x.min(2)) < 255 if k == 'shadow' else (x if x.ndim == 2 else x.max(2)) > 0
        rn[s] = int(((np.abs(room(n, [s]).astype(int) - full.astype(int)).max(2) > 0) & ~reg).sum())
    mp = f'{REPO}/{P}manifest-wheels-fb148-{fr}.json'
    m = json.load(open(mp))
    allr = [r for w in list(m['wheels'].values()) + [m['layers']] for r in w]
    for sid, (cj, new) in ch.items():
        r0 = M['steps'][sid]
        rows = [r for r in allr if r.get('step') == sid]
        assert rows and all(P + r['layer'] == r0['layer'] for r in rows), (n, sid)
        for r in rows:
            r.update({k: q[len(P):] for k, (_, q) in new.items()})
            r.update({k: cj[k] for k in ('alpha_px', 'alpha_255_px', 'shadow_px', 'bbox_px', 'edge_gates')})
            r['fix'] = dict(round='QA round 14, second pass', by='scripts/render/fb150_fix14b.py', what=cj['fix'], previous={k: a for k, (a, _) in new.items()})
        f = f'{rm} {fr}'
        why = Q.get((f, sid)) or MORE.get((n, sid))
        out.append(dict(frame=f, slot=r0['slot'], option='default' if base.get(r0['slot']) == sid else r0.get('option') or 'option', step=sid, product=r0['product'], layer=new['layer'][1] if 'layer' in new else r0['layer'], shadow=new['shadow'][1] if 'shadow' in new else r0['shadow'],
                        previous={k: a for k, (a, _) in new.items()}, before_round_14={k: r0[k].replace('--f14', '') for k in ('layer', 'shadow')}, what_changed=cj['fix'], was_fail=bool(why), what_was_wrong=why, status='fixed, waits on QA', weak_point=WEAK.get((n, sid)),
                        perspective='the ledges follow the vanishing point of the frames on the same wall' if (n, sid) in PER else None, edge_gate_ok=cj['edge_gates']['ok'], rnd2_outside_px=rn.get(sid), in_manifest=True))
    for w in m['wheels'].values():
        for r in w:
            if r.get('step') in rn:
                r['rnd2'] = dict(changed_outside=rn[r['step']])
    if n == CB:
        why = 'two ways were tried (the quilt of the boho room, the folds of the default spread of this bed); both leave a seam or a wrong light patch by the basket'
        for r in allr:
            if r.get('step') == 'o2-bedspread':
                was = {k: P + r[k] for k in ('layer', 'shadow')}
                r.update({k: r[k].replace('--f14', '') for k in ('layer', 'shadow')})
                assert all(os.path.exists(f'{REPO}/{P}{r[k]}') for k in ('layer', 'shadow'))
                r['fix'] = dict(round='QA round 14, second pass', by='scripts/render/fb150_fix14b_publish.py', what='back to the file from before round 14: ' + why, previous=was)
                for k in ('alpha_px', 'alpha_255_px', 'shadow_px', 'bbox_px', 'edge_gates'):
                    r.pop(k, None)
                now = {k: P + r[k] for k in ('layer', 'shadow')}
        out.append(dict(frame=f'{rm} {fr}', slot='bedspread', option='option', step='o2-bedspread', product='bedspread-cj-six-layer-gauze-quilt', **now, previous=was, what_changed='back to the file from before round 14', was_fail=True, what_was_wrong=Q[(f'{rm} {fr}', 'o2-bedspread')], status='old file kept', reason=why, in_manifest=True))
        out.append(dict(frame=f'{rm} {fr}', slot='bedspread', option=dict(color='light yellow'), step=None, product='bedspread-cj-six-layer-gauze-quilt', layer=None, was_fail=True, what_was_wrong=Q[(f'{rm} {fr}', 'bedspread')], what_changed='nothing', status='dropped', reason='its source, quilt 2, could not be cleaned; ' + why, in_manifest=False))
    if GO:
        m['updated'] = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
        t = json.dumps(m, indent=1, ensure_ascii=False)
        open(mp, 'w').write(t)
        if ch:
            cv2.imwrite(f'{REPO}/{P}defaults-{fr}--f14b.webp', full, [cv2.IMWRITE_WEBP_QUALITY, 90])
    print(n, len(ch), 'rnd2', max(rn.values(), default=0), flush=True)
S = {'FOR-QA-FB150-R14-FIX2': dict(date='2026-12-29', by='render-agent', cost_usd=0, status='waits on QA; not merged', method='scripts/render/fb150_fix14b.py, fb150_fix14b_publish.py; every old file stays, the new ones end in --f14b',
     notes=['Mediterranean bedspread 2 (both rooms) and boy bedding 2 now take the same product as it was drawn whole in the boho kids rooms: same camera, warped onto this bed, in this tone. The fringe is a drawn fringe.',
            'The ledge pairs: the vanishing point was read off the frames beside them (x -1457, y 680 in the boho rooms; x -1363, y 673 in the Mediterranean one). The top face was visible above the horizon too: it is out, the underside shows. The wall is not in the layer any more.',
            'boho boy bedding 2 was not on the list: its shade fell on the footboard too, and a strip showed on the wall behind bedspread 3.',
            'Not touched: nordic MB1 pillowcases 2 and hall HT bench cushion 2 (paid edits).',
            'modern-country work: the baskets passed QA. The lidded boxes are still the default in the manifest; the switch back is for the coordinator.'], rows=out)}
if GO:
    json.dump(S, open(f'{REPO}/status/fb150-fix14b-2026-12-29.json', 'w'), indent=1, ensure_ascii=False)
print(len(out), [(r['frame'], r['step'], r['status'], r.get('edge_gate_ok')) for r in out])
