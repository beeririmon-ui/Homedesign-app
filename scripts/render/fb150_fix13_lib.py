"""fb150_fix13_lib.py ($0, code only): the tools of fb150_fix12 on the modern-country and nordic master (MB0/MB1), for the fixes of QA round 13.
The state is what QA saw: final_wheels of docs/qa/fb150-round13-2026-12-29.json (every option with its real file, also those of the earlier manifests)."""
import json
import os

import cv2
import numpy as np

import fb150_fix11_lib as A

REPO = A.REPO
QA = json.load(open(f'{REPO}/docs/qa/fb150-round13-2026-12-29.json'))
P0, P1, Q0, Q1 = 'modern-country-MB0', 'modern-country-MB1', 'nordic-MB0', 'nordic-MB1'


def man(n):
    if n not in A._m:
        st, fr = n.rsplit('-', 1)
        m = json.load(open(f'{A.SC}/orig/{n}.json'))
        z = {r['slot']: (r['z'], r['shadow_z']) for r in m['layers']}
        for k, w in m['wheels'].items():
            for r in w:
                if k not in z and r.get('z'):
                    z[k] = r['z'], r['shadow_z']
        full = {r['step']: r for w in m['wheels'].values() for r in w}
        steps, base = {}, []
        for k, w in QA['final_wheels'][f'{st}-master {fr}'].items():
            for i, o in enumerate(w['options']):
                s = o.get('step') or f'd-{k}'
                s = f'{s}:{k}' if 'smalls' in s else s          # one edit of the earlier manifests gave two slots
                r = dict(full.get(s, {}), slot=k, step=s, product=o['product'], layer=o['layer'], shadow=o.get('shadow'), default=o['default'], z=z[k][0])
                g = full.get(s, {}).get('light') or o.get('light')
                r['light'] = g if not g or g.startswith('assets/') else f'{A.ROOT}/{st}-master/{g}'
                steps[s] = r
                if o['default']:
                    base.append(r)
        A._m[n] = dict(plate=m['plate'], dir=REPO, steps=steps, layers=base)
    return A._m[n]


def raw(n, s, take=None):
    r = man(n)['steps'][s]
    rec = json.load(open(os.path.join(REPO, r['prompt_record'])))
    st, fr = n.rsplit('-', 1)
    im = cv2.imread(f'{REPO}/{A.ROOT}/raw/{st}-master-{fr}/{s}-t{take or rec.get("take", 1)}.webp')
    x0, y0, x1, y1 = rec['crop_px']
    im = cv2.resize(im, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA if im.shape[1] > x1 - x0 else cv2.INTER_LANCZOS4)
    g = r.get('registration') if not take else None
    if g and g.get('affine'):
        im = cv2.warpAffine(im, np.float32(g['affine']), (x1 - x0, y1 - y0), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    o = np.zeros((A.H, A.WD, 3), np.float32)
    o[y0:y1, x0:x1] = im
    return o


A.man, A.raw = man, raw          # before fb150_fix11 copies the names
import fb150_fix12_lib as B  # noqa: E402

A.man, A.raw = man, raw          # fix12_lib set its own
import fb150_fix11 as X  # noqa: E402
import fb150_fix12 as F12  # noqa: E402

X.raw = F12.raw = raw
X.man = F12.man = man
from fb150_fix12 import *  # noqa: E402,F401,F403
from fb150_fix12_lib import sheet  # noqa: E402,F401
man, raw = A.man, A.raw
