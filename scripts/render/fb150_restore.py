"""fb150_restore.py <style>/<room>/<frame> ...: rebuilds $HD_SCRATCH/fb148 from the repo ($0), after the machine was replaced.

The stills come back from assets/renders/fb148-2026-12-25/stills/*.webp, and every step of a frame from its manifest: layer, shadow, light,
cut.json and the prompt record. The raw returns are gone, so a restored step can be moved, replaced or laid under a new edit, but not re-cut.
A step that already has a reg.png is never overwritten. `stills` alone restores only the stills."""
import glob
import json
import os
import shutil
import sys

import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_run as F  # noqa: E402

ROOT = os.path.join(F.REPO, 'assets/renders/fb148-2026-12-25')


def stills():
    d = os.path.join(F.scr(), 'fb148', 'stills')
    os.makedirs(d, exist_ok=True)
    n = 0
    for p in glob.glob(os.path.join(ROOT, 'stills', '*.webp')):
        q = os.path.join(d, os.path.basename(p)[:-5] + '.png')
        if not os.path.exists(q):
            cv2.imwrite(q, cv2.imread(p, -1))
            n += 1
    print('stills', n)


def frame(spec):
    st, rm, fr = spec.split('/')
    out = os.path.join(ROOT, f'{st}-{rm}')
    mp = os.path.join(out, f'manifest-wheels-fb148-{fr}.json')
    cp = F.make_cfg(st, rm, fr)
    if not os.path.exists(mp):
        return print(spec, 'no manifest: cfg only')
    m = json.load(open(mp))
    c = json.load(open(cp))
    c['plate'] = m['plate']
    root, seen, miss = os.path.dirname(cp), set(), []
    for r in m['layers'] + [r for w in m['wheels'].values() for r in w if not r.get('default')]:
        sid = r.get('step')
        rep = str(r.get('source', '')).startswith('the published layer repaired')
        if rep:
            sid = 'pub-' + r['slot']
            for a in ('layer', 'shadow'):
                shutil.copy(os.path.join(root, sid, a + '.png'), os.path.join(root, sid, a + '.fb128.png'))
        elif r.get('source') == 'fixes' and r.get('layer'):
            sid = ('f-' if 'f-' + r['slot'] in c['steps'] else 'pub-') + r['slot']            # the fixed file stands in the place of the published one
        if not sid or sid in seen:
            continue
        seen.add(sid)
        d = os.path.join(root, sid)
        if os.path.exists(os.path.join(d, 'reg.png')):
            continue
        os.makedirs(d, exist_ok=True)
        base = F.REPO if r.get('source') == 'fixes' else out
        for a in ('layer', 'shadow', 'light'):
            if r.get(a):
                p = os.path.join(base, r[a])
                shutil.copy(p if os.path.exists(p) else os.path.join(ROOT, r[a]), os.path.join(d, a + '.png'))
        if sid.startswith('f-') and not r.get('step'):
            L = cv2.imread(os.path.join(d, 'layer.png'), -1)
            ys, xs = (L[..., 3] > 127).nonzero()
            json.dump(dict(bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]), open(os.path.join(d, 'cut.json'), 'w'))
        if r.get('step'):
            json.dump({k: r.get(k) for k in ('alpha_px', 'alpha_255_px', 'shadow_px', 'bbox_px', 'recolour') if r.get(k) is not None}, open(os.path.join(d, 'cut.json'), 'w'))
            if r.get('prompt_record') and os.path.exists(os.path.join(F.REPO, r['prompt_record'])):
                rec = json.load(open(os.path.join(F.REPO, r['prompt_record'])))
                rec['register'] = r.get('registration') or rec.get('register')
                json.dump(rec, open(os.path.join(d, 'rec.json'), 'w'), indent=1, ensure_ascii=False)
            if sid not in c['steps']:
                miss.append(sid)
                continue
            s = c['steps'][sid]
            s['restored'] = True
            if r.get('recolour'):
                s['recolour'] = r['recolour']
            if not (r.get('edge_gates') or {}).get('ok', True):
                s['edge_ok'] = 'looked at in an earlier round'
    json.dump(c, open(cp, 'w'), indent=1, ensure_ascii=False)
    print(spec, 'restored', len(seen), 'not in the cfg', miss)


if __name__ == '__main__':
    stills()
    for a in sys.argv[1:]:
        if a != 'stills':
            frame(a)
