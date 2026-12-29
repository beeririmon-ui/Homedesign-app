"""fb150_fix10_publish.py [write] ($0): the fixes of fb150_fix10.py into the repo: new --v2 files, and only the rows of the changed layers in the
manifests of the five frames. No file is written over. RND2 is measured again for every option of a frame."""
import datetime as dt
import glob
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_edge as ED  # noqa: E402
import fb148_publish as P  # noqa: E402
import fb148_run as F  # noqa: E402
import wheel_fb128 as W  # noqa: E402

GO = 'write' in sys.argv
EDGE_OK = {('modern-country-bath-B2', 'o2-shower-curtain'): 'the row of tassels is part of the product: the rough measure is for a smooth edge'}
out = []
ALL = ('japandi-bath-B1', 'japandi-bath-B2', 'japandi-master-MB0', 'japandi-master-MB1', 'modern-country-bath-B2')
ROUND = 'QA round 10 fixes, second code round' if 'b' in sys.argv else 'QA round 10'
for n in [a for a in sys.argv[1:] if a in ALL] or ALL:         # name the frames: another agent may own a manifest
    room, fr = n.rsplit('-', 1)
    root = os.path.join(F.REPO, P.ROOT, room)
    mp = os.path.join(root, f'manifest-wheels-fb148-{fr}.json')
    m = json.load(open(mp))
    c = W.load_cfg(os.path.join(F.scr(), 'fb148', n, 'cfg.json'))
    ch = []
    for sid in list(c['steps']):
        d = W.sdir(c, sid)
        if not os.path.exists(d + '/layer.r9.png'):
            continue
        rows = [r for r in m['layers'] + [r for w in m['wheels'].values() for r in w] if r.get('step') == sid]
        new = {}
        for k, fld in (('layer', 'layers'), ('shadow', 'shadows'), ('light', 'light')):
            p = f'{d}/{k}.png'
            if not os.path.exists(p) or not rows:
                continue
            px = cv2.imread(p, -1)
            cur = rows[0].get(k)
            if cur and np.array_equal(cv2.imread(os.path.join(root, cur), -1), px):
                continue
            b = os.path.splitext(cur)[0].split('--v')[0]
            v = 2
            while os.path.exists(os.path.join(root, f'{b}--v{v}.png')) and not np.array_equal(cv2.imread(os.path.join(root, f'{b}--v{v}.png'), -1), px):
                v += 1
            new[k] = (cur, f'{b}--v{v}.png')
            if GO and not os.path.exists(os.path.join(root, new[k][1])):
                cv2.imwrite(os.path.join(root, new[k][1]), px, [cv2.IMWRITE_PNG_COMPRESSION, 9])
        if not new:
            continue
        cj = json.load(open(d + '/cut.json'))
        g = ED.gates(c['steps'][sid]['slot'], *W.lay(c, sid))
        if not g['ok'] and (n, sid) not in EDGE_OK:
            print('GATE', n, sid, g)
        for r in rows:
            for k, (_, q) in new.items():
                r[k] = q
            r.update({k: cj[k] for k in ('alpha_px', 'alpha_255_px', 'shadow_px', 'bbox_px') if k in cj}, edge_gates=g)
            if (n, sid) in EDGE_OK:
                r['edge_ok'] = EDGE_OK[(n, sid)]
            r['fix'] = dict(round=ROUND, by='scripts/render/fb150_fix10b.py' if 'b' in sys.argv else 'scripts/render/fb150_fix10.py', what=cj.get('fix'), previous={k: a for k, (a, _) in new.items()})
            if (n, sid) == ('japandi-bath-B2', 'd-hand-towel'):
                cd = json.load(open(os.path.join(F.REPO, r['card'])))
                k = next(s for s in cd['options']['skus'] if s['values'] == {'color': 'linen', 'set': '1pc'})
                r.update(option={'color': 'linen', 'set': '1pc'}, sku=k['id'])
        ch.append(dict(step=sid, slot=c['steps'][sid]['slot'], product=c['steps'][sid].get('product'), gates_ok=g['ok'], what=cj.get('fix'), **{k: P.ROOT + f'/{room}/' + q for k, (_, q) in new.items()}))
    if n == 'japandi-bath-B1':                  # the towels hang behind the shower curtain
        od = [c['steps'][s]['slot'] for s in W.order(c)]
        m['layers'].sort(key=lambda r: od.index(r['slot']))
        for i, r in enumerate(m['layers']):
            for q in [r] + [w for w in m['wheels'][r['slot']] if w.get('default')]:
                q.update(z=10 * (i + 1), shadow_z=10 * (i + 1) - 1)
    full = W.all_defaults(c)
    fl = W.lit(c, full)
    rn = {}
    for w in m['wheels'].values():
        for r in w:
            if not r.get('default') and r.get('step') in c['steps']:
                rn[r['step']], _ = P.rnd2(c, r['step'], full, fl)
                r['rnd2'] = dict(changed_outside=rn[r['step']])
    m['updated'] = dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
    m['status'] = f'waits on QA ({ROUND}); HD_PUBLIC=0 only'
    if GO:
        v = 2
        while os.path.exists(q := os.path.join(root, f'defaults-{fr}--v{v}.webp')):
            v += 1
        cv2.imwrite(q, fl, [cv2.IMWRITE_WEBP_QUALITY, 90])
        json.dump(m, open(mp, 'w'), indent=1, ensure_ascii=False)
        # the files of the manifest give the same room as the work state
        o = W.canvas_of(c, m['plate'])
        rd = lambda p: cv2.imread(os.path.join(root, p), -1)  # noqa: E731
        o = W.compose(o, [(rd(r['layer']), rd(r['shadow'])) for r in sorted(m['layers'], key=lambda r: r['z'])])
        print('   manifest equals the work state:', bool(np.array_equal(o, full)))
    print(n, 'changed', len(ch), 'rnd2 max', max(rn.values()), [x['step'] for x in ch], flush=True)
    out += [dict(room=room, frame=fr, rnd2_outside_px=rn.get(x['step']), **x) for x in ch]
json.dump(out, open(os.path.join(F.scr(), 'published.json'), 'w'), indent=1, ensure_ascii=False)
