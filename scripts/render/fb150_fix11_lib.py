"""fb150_fix11_lib.py ($0, code only): the working state of the QA round 11 fixes (mediterranean kitchen D1/D2, master MB0/MB1).

A frame is read from its manifest as QA saw it (HD_SCRATCH/orig/<room>-<frame>.json), a changed layer from HD_SCRATCH/out/<room>-<frame>/<step>/.
Nothing in the repo is written here; fb150_fix11_publish.py does that. raw() is the archived return of a step, registered to the frame."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_edge as ED  # noqa: E402
import wheel_fb128 as W  # noqa: E402
from fb150_fix10 import H, WD, Xg, Yg, bgr, blur, el, fill_cloth, lab, over, poly, refine, rgba, tight, warp  # noqa: E402,F401
from fb150_fix10b import edgefill, under  # noqa: E402,F401

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SC = os.environ['HD_SCRATCH']
ROOT = 'assets/renders/fb148-2026-12-25'
K1, K2, M0, M1 = 'kitchen-D1', 'kitchen-D2', 'master-MB0', 'master-MB1'
_m = {}


def man(n):
    if n not in _m:
        m = json.load(open(f'{SC}/orig/{n}.json'))
        m['steps'] = {r['step']: r for w in m['wheels'].values() for r in w}
        m['dir'] = os.path.join(REPO, ROOT, 'mediterranean-' + n.split('-')[0])
        for i, r in enumerate(m['layers']):
            m['steps'][r['step']] = dict(r, default=True)
        _m[n] = m
    return _m[n]


def orig(n, s, k='layer'):
    m = man(n)
    p = m['steps'][s].get(k)
    return cv2.imread(os.path.join(m['dir'], p), -1) if p else None


def cur(n, s, k='layer'):
    p = f'{SC}/out/{n}/{s}/{k}.png'
    return cv2.imread(p, -1) if os.path.exists(p) else orig(n, s, k)


def plate(n):
    p = f'{SC}/plate-{n}.png'
    if not os.path.exists(p):
        c = dict(canvas=[WD, H])
        cv2.imwrite(p, W._canvas_of(c, man(n)['plate']))
    return cv2.imread(p)


def rows(n, swap=(), skip=(), upto=None):
    """the steps of the room in z order; swap = option steps"""
    m = man(n)
    sw = {m['steps'][s]['slot']: s for s in swap}
    out = []
    for r in sorted(m['layers'], key=lambda r: r['z']):
        if r['slot'] == upto:
            break
        if r['slot'] not in skip:
            out.append(sw.get(r['slot'], r['step']))
    return out


def room(n, swap=(), skip=(), upto=None, light=True):
    im = plate(n)
    st = rows(n, swap, skip, upto)
    A, G = np.zeros((H, WD), np.float32), None
    for s in st:
        L = cur(n, s)
        S = cur(n, s, 'shadow')
        im = W.compose(im, [(L, S)])
        if light:
            A = np.maximum(A, L[..., 3] / 255)
            g = cur(n, s, 'light')
            if g is not None:
                g = np.float32(g if g.ndim == 3 else g[..., None]) / 255
                G = g if G is None else 1 - (1 - G) * (1 - g)
    if light and G is not None:
        im = np.clip(255 - (255 - im.astype(np.float32)) * (1 - G * (1 - A[..., None])) + .5, 0, 255).astype(np.uint8)
    return im


def raw(n, s, take=None):
    r = man(n)['steps'][s]
    rec = json.load(open(os.path.join(REPO, r['prompt_record'])))
    t = take or rec.get('take', 1)
    im = cv2.imread(f'{REPO}/{ROOT}/raw/mediterranean-{n}/{s}-t{t}.webp')
    x0, y0, x1, y1 = rec['crop_px']
    im = cv2.resize(im, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA if im.shape[1] > x1 - x0 else cv2.INTER_LANCZOS4)
    g = r.get('registration') if not take else None
    if g and g.get('affine'):
        im = cv2.warpAffine(im, np.float32(g['affine']), (x1 - x0, y1 - y0), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    o = np.zeros((H, WD, 3), np.float32)
    o[y0:y1, x0:x1] = im
    return o


def put(n, s, L, S, note, light=None, gate_ok=None):
    L = np.clip(np.asarray(L, np.float32) + .5, 0, 255).astype(np.uint8)
    S = np.clip(np.asarray(S, np.float32) + .5, 0, 255).astype(np.uint8)
    L[L[..., 3] == 0] = 0
    d = f'{SC}/out/{n}/{s}'
    os.makedirs(d, exist_ok=True)
    cv2.imwrite(d + '/layer.png', L)
    cv2.imwrite(d + '/shadow.png', S)
    if light is not None:
        cv2.imwrite(d + '/light.png', light)
    ys, xs = np.nonzero(L[..., 3] > 127)
    g = ED.gates(man(n)['steps'][s]['slot'], L, S)
    j = dict(alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int((S < 255).sum()),
             bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], fix=note, edge_gates=g)
    if gate_ok:
        j['edge_ok'] = gate_ok
    json.dump(j, open(d + '/cut.json', 'w'), indent=1)
    print(n, s, j['bbox_px'], 'gates', g['ok'], '' if g['ok'] else g)


def raw_on(n, s, take=None, ks=np.arange(.5, 1.3, .01)):
    """the return brought onto the layer when the layer was scaled or moved after its cut: the best scale and shift by template match"""
    r = raw(n, s, take)
    L = orig(n, s)
    m = (L[..., 3] == 255).astype(np.uint8)
    x, y, w, h = cv2.boundingRect(m)
    t = np.float32(L[y:y + h, x:x + w, :3])
    mk = cv2.erode(m[y:y + h, x:x + w], np.ones((3, 3), np.uint8)).astype(np.float32)
    best = None
    for k in ks:
        R = cv2.resize(r, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
        cx, cy = int((x + w / 2) * k), int((y + h / 2) * k)
        p = 160
        X0, Y0 = max(cx - w // 2 - p, 0), max(cy - h // 2 - p, 0)
        q = R[Y0:cy + h // 2 + p, X0:cx + w // 2 + p]
        if q.shape[0] <= h or q.shape[1] <= w:
            continue
        c = cv2.matchTemplate(q, t, cv2.TM_SQDIFF, mask=np.dstack([mk] * 3))
        v, _, loc, _ = cv2.minMaxLoc(c)
        if best is None or v < best[0]:
            best = (v, k, loc[0] + X0, loc[1] + Y0)
    v, k, a, b = best
    M = np.float32([[k, 0, x - a], [0, k, y - b]])
    print('   raw_on', n, s, 'scale', round(float(k), 3), 'move', M[:, 2], 'rms', round(float(np.sqrt(v / mk.sum() / 3)), 2))
    return cv2.warpAffine(r, M, (WD, H), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC), k
