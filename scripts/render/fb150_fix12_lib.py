"""fb150_fix12_lib.py ($0, code only): the tools of fb150_fix11 on the boho kitchen (D1/D2) and master (MB0/MB1), for the fixes of QA round 12.
HD_SCRATCH/orig/<room>-<frame>.json is the manifest QA saw; the work goes to HD_SCRATCH/out. Nothing in the repo is written here."""
import json
import os

import cv2
import numpy as np

import fb150_fix11_lib as A

ST = 'boho-'


def man(n):
    if n not in A._m:
        m = json.load(open(f'{A.SC}/orig/{n}.json'))
        m['steps'] = {r['step']: r for w in m['wheels'].values() for r in w}
        m['dir'] = os.path.join(A.REPO, A.ROOT, ST + n.split('-')[0])
        for r in m['layers']:
            m['steps'][r['step']] = dict(r, default=True)
        A._m[n] = m
    return A._m[n]


def raw(n, s, take=None):
    r = man(n)['steps'][s]
    rec = json.load(open(os.path.join(A.REPO, r['prompt_record'])))
    im = cv2.imread(f'{A.REPO}/{A.ROOT}/raw/{ST}{n}/{s}-t{take or rec.get("take", 1)}.webp')
    x0, y0, x1, y1 = rec['crop_px']
    im = cv2.resize(im, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA if im.shape[1] > x1 - x0 else cv2.INTER_LANCZOS4)
    g = r.get('registration') if not take else None
    if g and g.get('affine'):
        im = cv2.warpAffine(im, np.float32(g['affine']), (x1 - x0, y1 - y0), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    o = np.zeros((A.H, A.WD, 3), np.float32)
    o[y0:y1, x0:x1] = im
    return o


A.man, A.raw = man, raw          # before fb150_fix11 copies the names
import fb150_fix11 as X  # noqa: E402
A_ = A

from fb150_fix11_lib import *  # noqa: E402,F401,F403
from fb150_fix11 import ONE, contact, cutp, drop, recol, soft_poly, spl, toned  # noqa: E402,F401
man, raw = A.man, A.raw


def sheet(p, box, ims, k=2, cols=None):
    """crops side by side at xk, for the eye"""
    x0, y0, x1, y1 = box
    t = []
    for im in ims:
        im = np.asarray(im, np.float32)
        if im.ndim == 2:
            im = np.dstack([im] * 3)
        if im.shape[2] == 4:
            a = im[..., 3:] / 255
            im = im[..., :3] * a + np.float32([200, 60, 200]) * (1 - a)
        c = np.clip(im[y0:y1, x0:x1], 0, 255).astype(np.uint8)
        c = cv2.resize(c, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA)
        t.append(cv2.copyMakeBorder(c, 0, 6, 0, 6, cv2.BORDER_CONSTANT, value=(0, 0, 255)))
    cols = cols or len(t)
    while len(t) % cols:
        t.append(np.zeros_like(t[0]))
    cv2.imwrite(p, np.vstack([np.hstack(t[i:i + cols]) for i in range(0, len(t), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 93])
