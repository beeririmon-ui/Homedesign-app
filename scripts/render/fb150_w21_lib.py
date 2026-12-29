"""fb150_w21_lib.py ($0, code only): the working state of the FB150 wheel options of 2026-12-29 (the 194 rows of status/render-fb150-remaining.json).

A frame n = "<style>-<room>-<frame>" is read from its CURRENT manifest; a new option from $HD_SCRATCH/fb148/<n>/<step>/ (layer.png, shadow.png, light.png).
room(n, swap) is the picture the site makes with those options. publish() only appends option rows and writes new files."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_edge as ED  # noqa: E402
import wheel_fb128 as W  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SC = os.environ['HD_SCRATCH']
ROOT = os.path.join(REPO, 'assets/renders/fb148-2026-12-25')
H, WD = 1530, 2720
_m, _i = {}, {}
# the frames of the first houses: their options live in other manifests; the site's room file (read only) says which
OLD = {'warm-modern-kitchen-D1': 'dining.warm-modern', 'warm-modern-boy-K-boy': 'boy.warm-modern', 'warm-modern-girl-K-girl': 'girl.warm-modern', 'warm-modern-bath-B1': 'bath-b1.warm-modern',
       'warm-modern-bath-B2': 'bath.warm-modern', 'warm-modern-work-W0': 'work.warm-modern', 'warm-modern-master-MB0': 'master.warm-modern', 'warm-modern-master-MB1': 'master-mb1.warm-modern',
       'warm-modern-living-M0-W': 'living-room-m0w.warm-modern', 'nordic-living-M0-N': 'living-room.nordic', 'japandi-living-M0-J': 'living-room.japandi', 'mediterranean-living-M0-MED': 'living-room.mediterranean'}


def split(n):
    for r in ('kitchen', 'master', 'bath', 'boy', 'girl', 'hall', 'work', 'living'):
        if f'-{r}-' in n:
            a, b = n.split(f'-{r}-')
            return a, r, b
    raise ValueError(n)


def mpath(n):
    s, r, f = split(n)
    return f'{ROOT}/{s}-{r}/manifest-wheels-fb148-{f}.json'


def old(n):
    t = json.load(open(f'{REPO}/site/tools/tour/{OLD[n]}.json', encoding='utf-8'))
    d, fr = os.path.join(REPO, t['layers']), t.get('frame_id') or t['camera']
    M = json.load(open(os.path.join(d, t['manifest']), encoding='utf-8'))
    ok = lambda p: next((q for q in (os.path.join(d, p), os.path.join(d, os.path.dirname(t['manifest']), p), os.path.join(REPO, p), os.path.join(d, 'layers', p)) if p and os.path.exists(q)), None)  # noqa: E731
    m = dict(plate=os.path.relpath(ok(t['plate']), REPO), layers=[], wheels={}, dir=os.path.join(d, os.path.dirname(t['manifest'])), old=True, tour=t, steps={}, root=d, truth=ok(t['truth']))
    for r in M['layers']:
        if r.get('frame', fr) != fr or r.get('default') is False:
            continue
        q = dict(slot=r['slot'], product=r.get('product'), z=r['z'] + .001 * len(m['layers']), z0=r['z'], shadow_z=r.get('shadow_z'), _k='pub-' + r['slot'])
        q['_k'] += '' if q['_k'] not in m['steps'] else f"~{len(m['layers'])}"
        for a in ('layer', 'shadow'):
            q[a] = ok(r.get(a) or '')
        q['rel'] = {a: r.get(a) for a in ('layer', 'shadow')}
        m['layers'].append(q)
        m['steps'][q['_k']] = q
    li = M.get('light') or []
    m['lights'] = [ok(x['file']) for x in (li if isinstance(li, list) else [li]) if x.get('frame', fr) == fr and ok(x.get('file') or '')]
    return m


def man(n):
    if n in OLD:
        if n not in _m:
            _m[n] = old(n)
        return _m[n]
    if n not in _m:
        m = json.load(open(mpath(n), encoding='utf-8'))
        m['dir'] = os.path.dirname(mpath(n))
        st = {}
        for r in m['layers']:
            r['_k'] = r.get('step') or 'pub-' + r['slot']
            st[r['_k']] = r
        for sl, w in m['wheels'].items():
            for r in w:
                r['_k'] = r.get('step') or 'pub-' + sl + '-' + str(r.get('product'))
                r.setdefault('slot', sl)
                st.setdefault(r['_k'], r)
        m['steps'] = st
        if n == 'nordic-girl-K-girl':          # QA round 16: the window dressing lies under the bed and its pillows
            for r in m['layers']:
                if r['slot'] == 'roman-blind':
                    r['z'], r['shadow_z'] = 5, 4
        _m[n] = m
    return _m[n]


def rfile(m, r, k):
    p = r.get(k)
    if not p:
        return None
    c = [os.path.join(m['dir'], p), os.path.join(REPO, p), os.path.join(ROOT, p)]
    if r.get('manifest'):
        c.insert(0, os.path.join(REPO, os.path.dirname(r['manifest']), p))
    if r.get('previous') and r.get('source', '').startswith('the published'):
        c = c[1:] + c[:1]
    return next((q for q in c if os.path.exists(q)), None)


def img(n, s, k='layer'):
    p = f'{SC}/fb148/{n}/{s}/{k}.png'
    m = man(n)
    r = m['steps'].get(s)
    mine = f'{SC}/fb148/{n}/{s}/cut.json'
    if os.path.exists(mine) and '"by": "fb150_w21' in open(mine).read():
        r = None          # my own step: the newest cut in scratch, not the published one
    q = rfile(m, r, k) if r else (p if os.path.exists(p) else None)
    if q is None:
        return None
    key = (q, os.path.getmtime(q))
    if key not in _i:
        _i[key] = cv2.imread(q, -1)
        if k == 'shadow' and _i[key].ndim == 3:
            _i[key] = _i[key][..., 0]
    return _i[key]


def plate(n):
    return W._canvas_of(dict(canvas=[WD, H]), man(n)['plate'])


def slot_of(n, s):
    r = man(n)['steps'].get(s)
    return r['slot'] if r else s.split('-', 1)[1].split('~')[0]


def rows(n, swap=(), skip=(), upto=None):
    sw = {slot_of(n, s): s for s in swap}
    out = []
    for r in sorted(man(n)['layers'], key=lambda r: r['z']):
        if r['slot'] == upto:
            break
        if r['slot'] not in skip and r.get('layer'):
            out.append(sw.get(r['slot'], r['_k']))
    have, z = {r['slot'] for r in man(n)['layers']}, zmap(n)
    zs = {r['_k']: r['z'] for r in man(n)['layers']}
    zs.update({sw[r['slot']]: r['z'] for r in man(n)['layers'] if r['slot'] in sw})
    for sl, s in sw.items():         # a slot with no default yet: the option goes in at its own z (z.json)
        if sl not in have and sl not in skip:
            zs[s] = z[sl]
            out.append(s)
    return sorted(out, key=lambda q: zs[q])


def zmap(n):
    p = f'{SC}/z.json'
    return json.load(open(p)).get(n, {}) if os.path.exists(p) else {}


def room(n, swap=(), skip=(), upto=None, light=True):
    im = plate(n)
    A, G = np.zeros((H, WD), np.float32), []
    for s in rows(n, swap, skip, upto):
        L, S = img(n, s), img(n, s, 'shadow')
        im = W.compose(im, [(L, S)])
        A = np.maximum(A, L[..., 3].astype(np.float32) / 255)
        g = img(n, s, 'light') if light else None
        if g is not None:
            G.append(g)
    if light and man(n).get('old'):
        G += [cv2.imread(p) for p in man(n)['lights']]
    for g in G:
        g = np.float32(g if g.ndim == 3 else g[..., None]) / 255 * (1 - A)[..., None]
        im = np.clip(255 - (255 - im.astype(np.float32)) * (1 - g) + .5, 0, 255).astype(np.uint8)
    return im


def rnd2(n, s):
    """px outside the option and its default that change when the option takes the default's place"""
    a, b = room(n), room(n, [s])
    d0 = next((r['_k'] for r in man(n)['layers'] if r['slot'] == slot_of(n, s)), None)
    z = np.zeros((H, WD), bool)
    for q in (s, d0) if d0 else (s,):
        z |= (img(n, q)[..., 3] > 0) | (img(n, q, 'shadow') < 255)
        g = img(n, q, 'light')
        if g is not None:
            z |= (g.max(2) if g.ndim == 3 else g) > 0
    return int(((np.abs(a.astype(int) - b.astype(int)).max(2) > 0) & ~z).sum())
