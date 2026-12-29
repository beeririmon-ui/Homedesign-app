"""fb150_fix14_lib.py ($0, code only): the tools of fb150_fix11/12 on every fb148 frame, for the fixes of QA round 14 and of the faults that are live on the preview.
A frame is '<style>-<room>-<frame>', read from HD_SCRATCH/orig/<frame>.json (the fb148 manifest as QA saw it). HD_EDITS/<frame>/<step>/reg.png is the registered
return of the edit, where one is left. A changed layer goes to HD_SCRATCH/out/<frame>/<step>/. Nothing in the repo is written here."""
import json
import os
import shutil

import cv2
import numpy as np

import fb150_fix11_lib as A

REPO, SC, ROOT = A.REPO, A.SC, A.ROOT
EDITS = os.environ.get('HD_EDITS', os.path.join(os.path.dirname(SC), 'wheels21', 'fb148'))
_FR = ('K-girl', 'K-boy')


def split(n):
    for f in _FR:
        if n.endswith('-' + f):
            return n[:-len(f) - 1], f
    return tuple(n.rsplit('-', 1))


def _p(d, v):
    return v if not v or v.startswith('assets/') else f'{ROOT}/{d}/{v}'


def man(n):
    if n not in A._m:
        room, fr = split(n)
        o = f'{SC}/orig/{n}.json'
        if not os.path.exists(o):
            shutil.copy(f'{REPO}/{ROOT}/{room}/manifest-wheels-fb148-{fr}.json', o)
        m = json.load(open(o))
        steps, z = {}, {r['slot']: r['z'] for r in m['layers']}
        for w in m['wheels'].values():
            for r in w:
                if not r.get('layer'):
                    continue
                s = r.get('step') or 'd-' + r['slot']
                steps[s] = dict(r, step=s, z=r.get('z') or z.get(r['slot'], 108))
        lay = []
        for r in m['layers']:
            s = r.get('step') or 'd-' + r['slot']
            r = steps[s] = dict(steps.get(s, {}), **dict(r, step=s, default=True))
            lay.append(r)
        for r in steps.values():
            for k in ('layer', 'shadow', 'light'):
                r[k] = _p(room, r.get(k))
        if room in ('nordic-master', 'modern-country-master'):          # a part of these two lives in the earlier manifests: the files QA round 13 saw, with the fixes of the day
            Q = json.load(open(f'{REPO}/docs/qa/fb150-round13-2026-12-29.json'))['final_wheels'][f'{room} {fr}']
            for k, w in Q.items():
                for o in w['options']:
                    s = o.get('step') or f'd-{k}'
                    r = steps.get(s) or steps.setdefault(s, dict(slot=k, step=s, product=o['product'], z=z.get(k, 100)))
                    if not r.get('layer') or not os.path.exists(f"{REPO}/{r['layer']}"):
                        r.update(layer=o['layer'], shadow=o.get('shadow'))
                    if o['default'] and not any(q['slot'] == k for q in lay):
                        r['default'] = True
                        lay.append(r)
        A._m[n] = dict(plate=m['plate'], dir=REPO, steps=steps, layers=lay)
    return A._m[n]


def raw(n, s, take=None):
    r = man(n)['steps'][s]
    rec = json.load(open(os.path.join(REPO, r['prompt_record'])))
    x0, y0, x1, y1 = rec['crop_px']
    p = f'{EDITS}/{n}/{s}/reg.png'
    if take is None and os.path.exists(p) and cv2.imread(p).shape[:2] == (y1 - y0, x1 - x0):
        im = cv2.imread(p)
    else:
        im = cv2.imread(f'{REPO}/{ROOT}/raw/{n}/{s}-t{take or rec.get("take", 1)}.webp')
        im = cv2.resize(im, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA if im.shape[1] > x1 - x0 else cv2.INTER_LANCZOS4)
        g = r.get('registration') if not take else None
        if g and g.get('affine'):
            im = cv2.warpAffine(im, np.float32(g['affine']), (x1 - x0, y1 - y0), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    o = np.zeros((A.H, A.WD, 3), np.float32)
    o[y0:y1, x0:x1] = im
    return o


A.man, A.raw = man, raw
import fb150_fix12_lib as B  # noqa: E402

A.man, A.raw = man, raw
import fb150_fix11 as X  # noqa: E402
import fb150_fix12 as F12  # noqa: E402

X.raw = F12.raw = raw
X.man = F12.man = man
from fb150_fix12 import *  # noqa: E402,F401,F403
from fb150_fix12_lib import sheet  # noqa: E402,F401
man, raw = A.man, A.raw


def blur(a, s, sy=None):
    """Gauss; the wide ones on a small copy (the full kernel took minutes)"""
    a = np.float32(a)
    if s < 8 or (sy or s) < 8:
        return cv2.GaussianBlur(a, (0, 0), sigmaX=s, sigmaY=sy or s)
    f = max(2, int(s // 5))
    h, w = a.shape[:2]
    q = cv2.copyMakeBorder(a, 0, -h % f, 0, -w % f, cv2.BORDER_REPLICATE)
    t = cv2.resize(q, None, fx=1 / f, fy=1 / f, interpolation=cv2.INTER_AREA)
    t = cv2.GaussianBlur(t, (0, 0), sigmaX=s / f, sigmaY=(sy or s) / f)
    return cv2.resize(t, (q.shape[1], q.shape[0]), interpolation=cv2.INTER_LINEAR)[:h, :w]


BG, BB, TG, TB, B1, B2, HT = ('boho-girl-K-girl', 'boho-boy-K-boy', 'mediterranean-girl-K-girl', 'mediterranean-boy-K-boy', 'mediterranean-bath-B1', 'mediterranean-bath-B2', 'mediterranean-hall-HT')
CB, CW, BM, CM, NM = 'modern-country-boy-K-boy', 'modern-country-work-W0', 'boho-master-MB1', 'modern-country-master-MB1', 'nordic-master-MB1'


def opts(n, slot):
    return [s for s, r in man(n)['steps'].items() if r['slot'] == slot]


def rows(n, swap=(), skip=(), upto=None):
    """the steps in z order; also the slots without a default when swap names one"""
    m = man(n)
    sw = {m['steps'][s]['slot']: s for s in swap}
    base = {r['slot']: r for r in m['layers']}
    for k, s in sw.items():
        base[k] = dict(m['steps'][s])
    o = []
    for r in sorted(base.values(), key=lambda r: r['z']):
        if r['slot'] == upto:
            break
        if r['slot'] not in skip:
            o.append(r['step'])
    return o


A.rows = rows
room = A.room


def pts(box, k, P):
    """points read off an enlargement of a crop -> frame px"""
    return [[box[0] + x / k, box[1] + y / k] for x, y in P]


def look(p, n, box, k, combos, cols=None, grid=0):
    ims = [room(n, c) for c in combos]
    sheet(p, box, ims, k, cols)
