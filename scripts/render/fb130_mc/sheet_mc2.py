"""sheet_mc2.py: the FB130 modern-country master round-2 review sheet of one frame (sheet133.py with before = <step>/qa1/, the
files QA saw, and a row's subject may be a list of steps: the bed-group states, e.g. ["v-bedding-2", "d-throw"]; the options in it
go in their slots, the bbox is the first step's): per changed step (and per state) a row of before (qa1) and after, x1 on the step's padded bbox and x2 on the focus box of the fix, over the default stack (the option in
its slot), with the light rows (screen x (1 - every alpha)). A row may leave default rows out (json skip: e.g. the bunny off,
the bed alone), so a layer that must read whole alone is shown alone.

usage: HD_SCRATCH=... python3 sheet_mc2.py <cfg.json> <out.jpg> '<json: [[step | [steps], [x0,y0,x1,y1] focus, "label", [skip steps]], ...]>'
"""
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))  # scripts/render
import wheel_fb128 as W  # noqa: E402

c = W.load_cfg(sys.argv[1])
rows = json.loads(sys.argv[3])
plate = W.canvas_of(c, c['plate']).astype(np.float64)


def comp(swap, before, skip):
    o = plate.copy()
    A = np.zeros(o.shape[:2])
    lights = []
    for k in W.order(c):
        st = c['steps'][k]
        if st['kind'] != 'default' or st.get('dropped') or k in skip:
            continue
        kk = swap.get(st['slot'], k)
        dd = os.path.join(W.sdir(c, kk), 'qa1') if before else W.sdir(c, kk)
        L = cv2.imread(os.path.join(dd, 'layer.png'), -1)
        S = cv2.imread(os.path.join(dd, 'shadow.png'), -1)
        if S.ndim == 3:
            S = S[..., 0]
        o = o * (S[..., None] / 255.)
        a = L[..., 3:4] / 255.
        o = L[..., :3] * a + o * (1 - a)
        A = np.maximum(A, a[..., 0])
        lp = os.path.join(dd, 'light.png')
        if os.path.exists(lp):
            lights.append(cv2.imread(lp).astype(np.float64) / 255.)
    if lights:
        Sc = np.zeros(o.shape)
        for li in lights:
            Sc = 1 - (1 - Sc) * (1 - li)
        o = 255 - (255 - o) * (1 - Sc * (1 - A)[..., None])
    return np.clip(o + .5, 0, 255).astype(np.uint8)


def lab(im, t):
    im = im.copy()
    cv2.rectangle(im, (0, 0), (min(im.shape[1], 12 + 9 * len(t)), 22), (255, 255, 255), -1)
    cv2.putText(im, t, (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    return im


H = 360
out = []
for r in rows:
    sids, fb, label = r[:3]
    sids = sids if isinstance(sids, list) else [sids]
    sid = sids[0]
    skip = r[3] if len(r) > 3 else []
    sw = {c['steps'][k]['slot']: k for k in sids if c['steps'][k]['kind'] != 'default'}
    B, A = comp(sw, True, skip), comp(sw, False, skip)
    L = cv2.imread(os.path.join(W.sdir(c, sid), 'layer.png'), -1)
    S = cv2.imread(os.path.join(W.sdir(c, sid), 'shadow.png'), -1)
    if S.ndim == 3:
        S = S[..., 0]
    z = (L[..., 3] > 0) | (S < 255)
    ys, xs = np.nonzero(z)
    p = 24
    bx = [max(0, xs.min() - p), max(0, ys.min() - p), min(c['canvas'][0], xs.max() + p), min(c['canvas'][1], ys.max() + p)]
    tiles = []
    for im, t in ((B, 'before x1 (qa1)'), (A, 'after x1')):
        cr = im[bx[1]:bx[3], bx[0]:bx[2]]
        s = H / cr.shape[0]
        tiles.append(lab(cv2.resize(cr, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC), t))
    for im, t in ((B, 'before x2'), (A, 'after x2')):
        x0, y0, x1, y1 = fb
        cr = cv2.resize(im[y0:y1, x0:x1], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        s = H / cr.shape[0]
        tiles.append(lab(cv2.resize(cr, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC), t + ('' if abs(s - 1) < 0.02 else f' (shown x{2 * s:.1f})')))
    sep = np.full((H, 8, 3), 255, np.uint8)
    row = tiles[0]
    for t in tiles[1:]:
        row = np.hstack([row, sep, t])
    head = np.full((26, row.shape[1], 3), 235, np.uint8)
    cv2.putText(head, f"{c['frame']} {' + '.join(sids)}: {label}" + (f"  [without {', '.join(skip)}]" if skip else ''), (6, 18),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 1)
    out.append(np.vstack([head, row]))
Wd = max(r.shape[1] for r in out)
out = [np.hstack([r, np.full((r.shape[0], Wd - r.shape[1], 3), 255, np.uint8)]) for r in out]
img = np.vstack(out)
if os.path.exists(sys.argv[2]):
    raise SystemExit(sys.argv[2] + ' exists: new files only')
cv2.imwrite(sys.argv[2], img, [cv2.IMWRITE_JPEG_QUALITY, 86])
print(sys.argv[2], img.shape)
