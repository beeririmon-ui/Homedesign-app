"""fb150_fix13_publish.py [write] ($0): the fixes of fb150_fix13.py as new files, the changed rows and the new defaults in the fb148 manifests of the modern-country and
nordic master, status/fb150-fix13-2026-12-29.json. Layers of the earlier manifests (fb128 / fb130) get a new file under fixes/ and a line in the status file only:
fixes/index.json is what the site reads, so a row goes in there after QA. No file is written over."""
import datetime as dt
import json
import os
import sys

import cv2
import numpy as np

from fb150_fix13_lib import A, H, P0, P1, Q0, Q1, QA, WD, man  # noqa: F401
from fb150_fix11_lib import REPO, ROOT, SC

GO = 'write' in sys.argv
DEF = {P0: ('o2-candle-holders', 'o3-bedside-sconces'), P1: ('o2-candle-holders',)}
WHY = {'o2-candle-holders': 'the default now (coordinator; QA round 13 allows it in MB0 and MB1, FB147)',
       'o3-bedside-sconces': 'the default now (coordinator): QA round 13 allows it, and the selection file rules out the drum as the default'}
QR = {(r['room'], r['frame'], r['step']): r for r in QA['rows']}
WD_ = {(r['room'], r['frame'], r['product']): r['reason'] for r in QA['withdraw_recommended']}
out = []
for n in (P0, P1, Q1):
    st, fr = n.rsplit('-', 1)
    room = st + '-master'
    root = f'{REPO}/{ROOT}/{room}'
    mp = f'{root}/manifest-wheels-fb148-{fr}.json'
    m, M = json.load(open(mp)), man(n)
    ch = {}
    od = f'{SC}/out/{n}'
    for sid in sorted(os.listdir(od)):
        r0 = M['steps'][sid]
        rows = [r for w in m['wheels'].values() for r in w if r.get('step') == sid]
        cj, new = json.load(open(f'{od}/{sid}/cut.json')), {}
        for k in ('layer', 'shadow'):
            px, was = cv2.imread(f'{od}/{sid}/{k}.png', -1), r0[k]
            if np.array_equal(cv2.imread(f'{REPO}/{was}', -1), px):
                continue
            if rows:
                b = os.path.splitext(was)[0].split('--v')[0]
            else:
                b = f"{ROOT}/fixes/{room}-{fr}/{r0['slot']}/{r0['product']}-r13" + ('-shadow' if k == 'shadow' else '')
            v = 2
            while os.path.exists(f'{REPO}/{b}--v{v}.png') and not np.array_equal(cv2.imread(f'{REPO}/{b}--v{v}.png', -1), px):
                v += 1
            new[k] = (was, f'{b}--v{v}.png')
            if GO and not os.path.exists(f'{REPO}/{new[k][1]}'):
                os.makedirs(os.path.dirname(f'{REPO}/{new[k][1]}'), exist_ok=True)
                cv2.imwrite(f'{REPO}/{new[k][1]}', px, [cv2.IMWRITE_PNG_COMPRESSION, 9])
        if not new:
            continue
        for r in rows + [r for r in m['layers'] if r.get('step') == sid]:
            r.update({k: q[len(f'{ROOT}/{room}/'):] for k, (_, q) in new.items()})
            r.update({k: cj[k] for k in ('alpha_px', 'alpha_255_px', 'shadow_px', 'bbox_px', 'edge_gates')})
            r['fix'] = dict(round='QA round 13', by='scripts/render/fb150_fix13.py', what=cj['fix'], previous={k: a for k, (a, _) in new.items()})
        q = QR.get((room, fr, sid), {})
        wr = WD_.get((room, fr, r0['product']))
        ch[sid] = dict(room=room, frame=fr, slot=r0['slot'], step=sid, product=r0['product'], option=r0.get('option'), role='default' if r0['default'] else 'option', was_fail=q.get('verdict') == 'fail', was_withdraw_recommended=bool(wr),
                       what_was_wrong=q.get('reason') or wr, what_changed=cj['fix'], edge_gate_ok=cj['edge_gates']['ok'], previous={k: a for k, (a, _) in new.items()}, **{k: q_ for k, (_, q_) in new.items()},
                       in_manifest=bool(rows), wiring=None if rows else 'an older manifest holds this row: after QA add it to fixes/index.json')
        r0.update({k: q_ for k, (_, q_) in new.items()} if GO else {})
    for s in DEF.get(n, ()):
        r = next(r for w in m['wheels'].values() for r in w if r['step'] == s)
        r.update(default=True, role_fix='QA round 13: ' + WHY[s])
        r.pop('rnd2', None)
        if not any(q.get('step') == s for q in m['layers']):
            m['layers'].append(dict(r))
            m['layers'].sort(key=lambda q: q['z'])
        M['steps'][s]['default'] = True
        M['layers'].append(M['steps'][s])
        ch[s] = dict(room=room, frame=fr, slot=r['slot'], step=s, product=r['product'], option=r.get('option'), role='default', was_fail=False, what_changed=WHY[s] + ', no px changed', edge_gate_ok=r['edge_gates']['ok'],
                     previous=dict(default=None), layer=f"{ROOT}/{room}/{r['layer']}", shadow=f"{ROOT}/{room}/{r['shadow']}", light=f"{ROOT}/{room}/{r['light']}" if r.get('light') else None, in_manifest=True)
    ld = lambda s, k: A.cur(n, s, k)  # noqa: E731,B023
    full = A.room(n)
    for s, r in M['steps'].items():
        base = next((q['step'] for q in M['layers'] if q['slot'] == r['slot']), None)
        if base == s or base is None or not (s in ch or base in ch):
            continue
        reg = np.zeros((H, WD), bool)
        for q in (s, base):
            sh = ld(q, 'shadow')
            reg |= ld(q, 'layer')[..., 3] > 0
            if sh is not None:
                reg |= (sh if sh.ndim == 2 else sh.min(2)) < 255
            g = ld(q, 'light')
            if g is not None:
                reg |= (g.max(2) if g.ndim == 3 else g) > 0
        c = int(((np.abs(A.room(n, [s]).astype(int) - full.astype(int)).max(2) > 0) & ~reg).sum())
        for q in [q for w in m['wheels'].values() for q in w if q.get('step') == s]:
            q['rnd2'] = dict(changed_outside=c)
        if s in ch:
            ch[s]['rnd2_outside_px'] = c
    m['updated'] = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
    m['status'] = 'waits on QA (QA round 13 fixes); HD_PUBLIC=0 only'
    if GO:
        v = 2
        while os.path.exists(q := f'{root}/defaults-{fr}--v{v}.webp'):
            v += 1
        cv2.imwrite(q, full, [cv2.IMWRITE_WEBP_QUALITY, 90])
        json.dump(m, open(mp, 'w'), indent=1, ensure_ascii=False)
    out += ch.values()
    print(n, 'changed', len(ch), 'rnd2 max', max([r.get('rnd2_outside_px', 0) for r in ch.values()]), 'gates', [s for s, r in ch.items() if not r['edge_gate_ok']], flush=True)
p = lambda room, fr, s, y, hz, d, v, note: dict(room=room, frame=fr, step=s, rim_y=y, horizon_y=hz, ellipse_expected=round((y - hz) / 1813, 3), ellipse_drawn_about=d, verdict=v, note=note)  # noqa: E731
C, N = 'modern-country-master', 'nordic-master'
per = [p(C, 'MB0', 'o2-candle-holders', 985, 704, .4, 'mismatch', 'THE DEFAULT NOW. The saucers are more than twice too open; the kept room edits show the same still view'),
       p(C, 'MB1', 'o2-candle-holders', 910, 685, .42, 'mismatch', 'THE DEFAULT NOW. The saucers are about 3 times too open'), p(C, 'MB0', 'o3-bedside-sconces', 440, 704, 0, 'ok', 'a globe on a bracket, side view'),
       p(N, 'MB1', 'o2-nightstand-vase', 700, 685, .13, 'mismatch', 'the mouth should be a line'), p(N, 'MB1', 'd-trinket-dish', 835, 685, .4, 'mismatch', 'about 5 times too open'),
       p(N, 'MB1', 'o3-trinket-dish', 847, 685, .3, 'mismatch', 'the slab shows too much of its top'), p(N, 'MB0', 'o3-trinket-dish', 990, 704, .25, 'mismatch', 'a little too open'),
       p(N, 'MB1', 'o3-nightstand-vase', 729, 685, .05, 'ok', 'side view'), p(N, 'MB0', 'o3-nightstand-vase', 841, 704, .05, 'ok', 'side view')]
S = {'FOR-QA-FB150-R13-FIX': dict(date='2026-12-29', by='render-agent', cost_usd=0, status='waits on QA; not merged', method='scripts/render/fb150_fix13.py, fb150_fix13_publish.py; every old file stays',
     notes=['the horizon of MB1 is not in the plan file; about y 685, read off the plates', 'the milk jug rows (4) need a new still and were not touched; nightstand-vase and shelf-vase-left stay without a default',
            'modern-country MB1 cushions 2 was not in the QA list: a sliver of the default floral cushion showed right of it in the combinations',
            'seen, not touched: the modern-country MB1 default pillowcases carry a small pin above the left pillow and a white hole on its left, at x2',
            'plaid cushions 3: the colours and the weave follow the SKU; the wide purple and white stripes of the SKU are still thin lines in the drawing'],
     rows=out, perspective_rows=per)}
if GO:
    json.dump(S, open(f'{REPO}/status/fb150-fix13-2026-12-29.json', 'w'), indent=1, ensure_ascii=False)
print(len(out), 'rows')
