"""fb150_persp_lib.py ($0): one view of a frame for the perspective fixes: the site manifests (site/tools/tour/fb148) and the fb148 manifests that wait for QA."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SC = os.environ['HD_SCRATCH']
sys.path.insert(0, HERE)
import cv2  # noqa: E402
import numpy as np  # noqa: E402
import wheel_fb128 as W  # noqa: E402
from fb150_fix10 import H, WD, Xg, Yg, bgr, blur, el, lab, over, poly, rgba, warp  # noqa: E402,F401
from fb150_fix10b import edgefill  # noqa: E402,F401

ROOT = 'assets/renders/fb148-2026-12-25'
AUD = json.load(open(f'{REPO}/docs/qa/perspective-audit-2026-12-29.json'))
HZ = {f['frame']: float(str(f['horizon_y_1600x900']).split()[0]) * 1.7 for f in AUD['frames']}
_f = {}


def rd(p):
    im = cv2.imread(p if p.startswith('/') else f'{REPO}/{p}', -1)
    if im is None:
        raise SystemExit('no file ' + p)
    return cv2.resize(im, (WD, H), interpolation=cv2.INTER_AREA) if im.shape[:2] != (H, WD) else im


def frame(fr):
    """-> (plate, [dict(slot, layer, shadow, z)] of the defaults, {layer path: shadow path})"""
    if fr in _f:
        return _f[fr]
    sh, rows = {}, []
    if ' ' in fr:
        room, f = fr.split(' ')
        d = f'{ROOT}/{room}/'
        m = json.load(open(f'{REPO}/{d}manifest-wheels-fb148-{f}.json'))
        fix = lambda p: p if p.startswith('assets/') else d + p  # noqa: E731
        for r in m['layers'] + [r for w in m['wheels'].values() for r in w] + m.get('dropped', []):
            sh[fix(r['layer'])] = fix(r['shadow'])
        rows = [dict(slot=r['slot'], layer=fix(r['layer']), shadow=fix(r['shadow']), z=r['z']) for r in m['layers']]
        pl = W._canvas_of(dict(canvas=[WD, H]), m['plate'])
    else:
        m = json.load(open(f'{REPO}/site/tools/tour/fb148/{fr}.manifest.json'))
        for r in m['layers'] + [s for w in m['wheels'].values() for s in w['sets'].values()]:
            sh[r['layer']] = r['shadow']
        rows = [dict(slot=r['slot'], layer=r['layer'], shadow=r['shadow'], z=r['z']) for r in m['layers']]
        os.environ['HD_SCRATCH'] = os.path.dirname(SC)
        import wheel_color as WC
        pl = WC.plate(m)
        os.environ['HD_SCRATCH'] = SC
        if pl.shape[:2] != (H, WD):
            pl = cv2.resize(pl, (WD, H), interpolation=cv2.INTER_AREA)
    rows.sort(key=lambda r: r['z'])
    _f[fr] = pl, rows, sh
    return _f[fr]


def scene(fr, slot=None, LS=None, z=None, without=()):
    pl, rows, _ = frame(fr)
    im, done = pl, False
    for r in rows:
        if r['slot'] in without:
            continue
        if LS is not None and z is not None and not done and r['z'] > z:
            im, done = W.compose(im, [LS]), True
        if r['slot'] == slot:
            if LS is not None:
                im, done = W.compose(im, [LS]), True
            continue
        im = W.compose(im, [(rd(r['layer']), rd(r['shadow']))])
    return im if done or LS is None else W.compose(im, [LS])
