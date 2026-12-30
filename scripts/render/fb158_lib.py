"""fb158_lib.py ($0): one loader for every frame of the thin-wheel round (FB158, data/leads/thin-wheels-2026-12-30/render-order.json).
A frame is named as in the order ("living-room.boho"). Its rows come from the site's room file (read only) or, for a room of the fb148 generation, from its fb148 manifest.
frame(f)          plate, default rows (slot, product, z, layer, shadow, light), every wheel option, the folder its paths start from
picture(f, ..)    the picture of the site before its grade: swap = {slot: (layer, shadow) or product}, skip = slots left out
Scratch: $W158."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SC = os.environ.get('W158', '/tmp/claude-0/s/413234451779/scratchpad/w158')
WD, H = 2720, 1530
LEADS = f'{REPO}/data/leads/thin-wheels-2026-12-30'
ORDER = next(v for v in json.load(open(LEADS + '/render-order.json', encoding='utf-8')).values() if isinstance(v, list))
ROOM = {'dining': ('kitchen', 'D1'), 'dining-d2': ('kitchen', 'D2'), 'master': ('master', 'MB0'), 'master-mb1': ('master', 'MB1'), 'bath': ('bath', 'B2'), 'bath-b1': ('bath', 'B1'), 'work': ('work', 'W0'),
        'boy': ('boy', 'K-boy'), 'girl': ('girl', 'K-girl'), 'entry-h0': ('hall', 'H0'), 'entry-hdx': ('hall', 'HDx'), 'entry-ht': ('hall', 'HT')}
_f, _i = {}, {}
TOUR = SC + '/site/tour'          # the room files of the coming site (MOCK65 working copy): every option that a customer can put beside mine
S66 = f'{REPO}/docs/qa/mock66-site-changes-2026-12-30.json'          # and what the next release changes in them


def site_state(f, o):
    """the options as the site will show them: the manifest of the room in the working copy, then the MOCK66 list"""
    p = f'{TOUR}/fb148/{f}.manifest.json'
    ab = lambda q: q and (q if q.startswith('/') else os.path.join(REPO, q))  # noqa: E731
    if fb148(f) and os.path.exists(p):
        M = json.load(open(p, encoding='utf-8'))
        for r in o['rows']:
            L = [x for x in M['layers'] if x['slot'] == r['slot']]
            same = len(L) == 1 and L[0].get('layer') and os.path.dirname(ab(L[0]['layer'])) == os.path.dirname(r['layer'] or '') and os.path.basename(r['layer']).startswith(os.path.basename(L[0]['layer'])[:-4])
            if len(L) == 1 and L[0].get('layer') and not same:          # same: the room manifest already names a later fix of the same picture
                r.update(product=L[0]['product'], layer=ab(L[0]['layer']), shadow=ab(L[0].get('shadow')))
        for sl, w in M['wheels'].items():
            d = next((r['layer'] for r in o['rows'] if r['slot'] == sl), None)
            q = {k: (ab(e['layer']), ab(e.get('shadow'))) for k, e in w['sets'].items() if e.get('layer') and ab(e['layer']) != d}
            o['wheels'][sl] = q
    for e in json.load(open(S66, encoding='utf-8'))['entries']:
        if e['frame'] != f or not e.get('layer'):
            continue
        sl, new, w = e['slot'], (ab(e['layer']), ab(e.get('shadow'))), o['wheels'].setdefault(e['slot'], {})
        r = next((r for r in o['rows'] if r['slot'] == sl), None)
        if e['action'] == 'remove_option':
            for k in [k for k, v in w.items() if v[0] == new[0]]:
                w.pop(k)
        elif e['action'] in ('add', 'replace', 'replace_product', 'set_default'):
            old = ab(e.get('old_layer'))
            if r and old and r['layer'] == old:
                r.update(product=e['product'], layer=new[0], shadow=new[1] or r['shadow'])
                continue
            for k in [k for k, v in w.items() if old and v[0] == old]:
                w.pop(k)
            if e.get('default') and r and r['layer'] != new[0]:
                w[r['product']] = (r['layer'], r['shadow'])
                w = {k: v for k, v in w.items() if v[0] != new[0]}
                o['wheels'][sl] = w
                r.update(product=e['product'], layer=new[0], shadow=new[1])
            elif not r or r['layer'] != new[0]:
                k = e['product']
                while k in w and w[k][0] != new[0]:
                    k += '+'
                w[k] = new


def fb148(f):
    r, s = f.split('.')
    if r not in ROOM:
        return None
    p = f'{REPO}/assets/renders/fb148-2026-12-25/{s}-{ROOM[r][0]}/manifest-wheels-fb148-{ROOM[r][1]}.json'
    return p if os.path.exists(p) else None


def _find(roots, p):
    return next((q for d in roots for q in (os.path.join(d, p), os.path.join(d, 'layers', p)) if p and os.path.exists(q)), None)


def frame(f):
    if f in _f:
        return _f[f]
    r, s = f.split('.')
    p = f'{TOUR}/{f}.json' if os.path.exists(f'{TOUR}/{f}.json') and not fb148(f) else f'{REPO}/site/tools/tour/{f}.json'
    m148 = fb148(f)
    old = os.path.exists(p) and m148 is None
    o = dict(name=f, old=old, rows=[], wheels={}, lights=[])
    if old:
        t = json.load(open(p, encoding='utf-8'))
        if 'layers' in t:
            root = os.path.join(REPO, t['layers'])
            mp = os.path.join(root, t['manifest'])
        else:
            mp = os.path.join(REPO, t['manifest'])
            root = os.path.dirname(mp)
        M = json.load(open(mp, encoding='utf-8'))
        roots = [root, os.path.dirname(mp), REPO]
        fr = t.get('frame_id') or t['camera']
        pl = t.get('plate') or M.get('base') or M.get('plate')
        o.update(tour=t, root=root, fr=fr, manifest=mp, M=M, plate=_find(roots, pl if isinstance(pl, str) else pl.get('file')), truth=_find(roots, t.get('truth') or ''))
        if 'layers' not in M and isinstance(M.get('frames'), dict):
            M = next(v for k, v in M['frames'].items() if k == fr or v.get('frame_id') == fr)
            o['M'] = M
        n = 0
        for q in M['layers']:
            if q.get('frame', fr) == fr and q.get('default') is False and q.get('layer') and _find(roots, q['layer']):
                o['wheels'].setdefault(q['slot'], {})[q.get('product')] = (_find(roots, q['layer']), _find(roots, q.get('shadow') or ''))
            if q.get('frame', fr) != fr or q.get('default') is False or not q.get('layer'):
                continue
            if any(x['slot'] == q['slot'] for x in o['rows']) and q['slot'] == 'table-runner':
                continue
            k = sum(x['slot'].rsplit('-', 1)[0] == q['slot'] and x['slot'][-1].isdigit() or x['slot'] == q['slot'] for x in o['rows'])       # a second row of a slot is its own wheel on the site: sink-set, sink-set-2
            o['rows'].append(dict(slot=q['slot'] + (f'-{k + 1}' if k else ''), product=q.get('product'), z=q['z'] + .001 * n, z0=q['z'], shadow_z=q.get('shadow_z'), rel={a: q.get(a) for a in ('layer', 'shadow')}, **{a: _find(roots, q.get(a) or '') for a in ('layer', 'shadow')}))
            n += 1
        li = M.get('light') or M.get('lights') or []
        for x in li if isinstance(li, list) else [li]:
            q = _find(roots, x.get('file') or x.get('light') or '') if isinstance(x, dict) and x.get('frame', fr) == fr else None
            if q and x.get('product') and f.split('.')[1] == 'nordic' and r.startswith('dining') and x['product'] not in [w['product'] for w in o['rows']]:
                continue          # one manifest for both kitchen frames: D1N has only the pendant, D2N only the sconce
            if q:
                o['lights'].append(q)
        for w in dict.fromkeys([t.get('wheel_manifest'), *(t.get('wheel_manifests') or []), t['manifest']]):
            q = _find(roots, w or '')
            if not q:
                continue
            W = json.load(open(q, encoding='utf-8'))
            for nb_ in W.get('neighbours') or [] if 'fb154' in os.path.basename(q) and r == 'living-room' else []:          # fb154: the whole default curtain and the clean pieces beside it, live since MOCK65
                for r_ in o['rows']:
                    a = _find([os.path.dirname(q), os.path.dirname(os.path.dirname(q)), *roots], nb_.get('layer') or '')
                    if a and r_['slot'] == nb_.get('slot') and r_['product'] == nb_.get('product'):
                        r_.update(layer=a, shadow=_find([os.path.dirname(q), os.path.dirname(os.path.dirname(q)), *roots], nb_.get('shadow') or '') or r_['shadow'])
            W = W.get('wheels') or {}
            for sl, w_ in W.items():
                if isinstance(w_, dict) and w_.get('frame', fr) == fr:
                    for k, e in (w_.get('sets') or {}).items():
                        a = _find([os.path.dirname(q), *roots], e.get('layer') or '')
                        if a and not e.get('default'):
                            o['wheels'].setdefault(sl, {})[k] = (a, _find([os.path.dirname(q), *roots], e.get('shadow') or ''))
    else:
        M = json.load(open(m148, encoding='utf-8'))
        root = os.path.dirname(m148)
        o.update(root=root, fr=ROOM[r][1], manifest=m148, M=M, plate=_find([REPO, root], M['plate']), truth=None, tour=json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {})

        def look(x, k):
            c = [root, REPO]
            if x.get('manifest'):
                c.insert(0, os.path.join(REPO, os.path.dirname(x['manifest'])))
            return next((os.path.join(d, x[k]) for d in c if x.get(k) and os.path.exists(os.path.join(d, x[k]))), None)
        for x in M['layers']:
            o['rows'].append(dict(slot=x['slot'], product=x.get('product'), z=x['z'], z0=x['z'], shadow_z=x.get('shadow_z'), rel={a: x.get(a) for a in ('layer', 'shadow')}, **{a: look(x, a) for a in ('layer', 'shadow', 'light')}))
        d0 = {x['slot']: x.get('product') for x in M['layers']}
        for sl, w in M['wheels'].items():
            for x in w:
                if look(x, 'layer') and x.get('product') != d0.get(sl):
                    o['wheels'].setdefault(sl, {})[x['product']] = (look(x, 'layer'), look(x, 'shadow'))
    site_state(f, o)
    fx = lambda p: next((p[:-4] + k for k in ('--fix21.png', '--fix20.png', '--fix18c.png') if os.path.exists(p[:-4] + k) and not (k == '--fix20.png' and '/desk-dish/' in p)), p) if p else p  # noqa: E731    the clean files of QA round 18 (third fix) and of round 20 (px moved between two default layers, the default picture stays the same)
    for r in o['rows']:
        r.update({a: fx(r[a]) for a in ('layer', 'shadow')})
    for w in o['wheels'].values():
        for k in w:
            w[k] = tuple(fx(p) for p in w[k])
    o['rows'].sort(key=lambda q: q['z'])
    _f[f] = o
    return o


def im(p):
    if p is None:
        return None
    if p not in _i:
        if len(_i) > 60:
            _i.pop(next(iter(_i)))
        q = cv2.imread(p, -1)
        if q.shape[1] != WD:
            q = cv2.resize(q, (WD, H), interpolation=cv2.INTER_AREA if q.shape[1] > WD else cv2.INTER_LANCZOS4)
        _i[p] = q
    return _i[p]


def over(b, L, S):
    """shadow (multiply), then layer, on a float picture; only inside their box"""
    m = L[..., 3] > 0
    if S is not None:
        m = m | ((S if S.ndim == 2 else S.min(2)) < 255)
    x, y, w, h = cv2.boundingRect(m.astype(np.uint8))
    if not w:
        return b
    q, L = b[y:y + h, x:x + w], L[y:y + h, x:x + w].astype(np.float32)
    if S is not None:
        S = S[y:y + h, x:x + w].astype(np.float32) / 255
        q = q * (S[..., None] if S.ndim == 2 else S[..., :3])
    a = L[..., 3:] / 255
    b[y:y + h, x:x + w] = L[..., :3] * a + q * (1 - a)
    return b


def row(f, slot):
    return next((r for r in frame(f)['rows'] if r['slot'] == slot), None)


def pair_of(f, slot, v):
    """v: a product key of the wheel, or (layer, shadow) arrays"""
    if isinstance(v, str):
        r = row(f, slot)
        if r and v == r['product']:
            return im(r['layer']), im(r['shadow'])
        a = frame(f)['wheels'][slot][v]
        return im(a[0]), im(a[1])
    return v


def picture(f, swap=None, skip=(), upto=None, light=True):
    swap = dict(swap or {})
    F = frame(f)
    b = (swap.pop('_plate')[0] if '_plate' in swap else im(F['plate']))[..., :3].astype(np.float32).copy()
    A, G = np.zeros((H, WD), np.float32), []
    for r in F['rows']:
        if r['slot'] == upto:
            break
        if r['slot'] in skip:
            continue
        L, S = pair_of(f, r['slot'], swap[r['slot']]) if r['slot'] in swap else (im(r['layer']), im(r['shadow']))
        b = over(b, L, S)
        A = np.maximum(A, L[..., 3].astype(np.float32) / 255)
        if light and r.get('light') and r['slot'] not in swap:
            G.append(im(r['light']))
    for q in F['lights'] if light else []:
        G.append(im(q))
    for g in G:
        g = (g[..., :3] if g.ndim == 3 else g[..., None]).astype(np.float32) / 255 * (1 - A)[..., None]
        b = 255 - (255 - b) * (1 - g)
    return np.clip(b, 0, 255)


def horizon(f):
    """y of the horizon on the 2720 x 1530 canvas, and the source"""
    F = frame(f)
    v = json.load(open(f'{SC}/hor.json')).get(f) if os.path.exists(f'{SC}/hor.json') else None
    if v:
        return v, 'hor.json'
    c = (F.get('tour') or {}).get('camera_def') or (F['M'].get('camera') if isinstance(F['M'].get('camera'), dict) else {})
    if c.get('v0'):
        return c['v0'] * H, 'camera_def'
    P = json.load(open(f'{REPO}/docs/house-plan.json', encoding='utf-8'))['cameras']
    k = (F.get('tour') or {}).get('camera') or F['fr']
    q = next((q for q in P if q['id'] == k), None) or next((q for q in P if q['id'] == F['fr']), None)
    return (q['v0'] * H, 'house-plan ' + q['id']) if q and q.get('v0') else (None, None)


if __name__ == '__main__':
    for f in dict.fromkeys(q['frame'] for q in ORDER):
        try:
            F = frame(f)
            sl = [q for q in ORDER if q['frame'] == f]
            miss = [r['slot'] for r in F['rows'] if not r['layer']]
            h = horizon(f)
            print(f, 'old' if F['old'] else 'fb148', len(F['rows']), 'hor', h[0] and round(h[0]), h[1], 'missing', miss, 'plate', bool(F['plate']), 'lights', len(F['lights']), 'no default:', sorted({q['slot'] for q in sl if not row(f, q['slot'])}))
        except Exception as e:  # noqa: BLE001
            print(f, 'ERR', repr(e))
