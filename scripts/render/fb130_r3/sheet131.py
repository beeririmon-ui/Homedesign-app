"""sheet131.py: the round-3 review sheet of one frame: per changed step a row of before (the qa2 files QA saw in round 2) and after,
x1 on the step's padded bbox and x2 on the focus box of the fix, over the full default stack (the option in its slot).

usage: HD_SCRATCH=... python3 sheet131.py <cfg.json> <out.jpg> '<json: [[step, [x0,y0,x1,y1] focus, "label"], ...]>'
"""
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

c = W.load_cfg(sys.argv[1])
rows = json.loads(sys.argv[3])
plate = W.canvas_of(c, c['plate'])
q1 = lambda k: os.path.join(W.sdir(c, k), 'qa2')


def comp(swap, before):
    items = []
    for k in W.order(c):
        kk = swap.get(c['steps'][k]['slot'], k)
        if before and c['steps'][kk].get('retake_of'):   # a retake: before = the take it replaces, as QA saw it (qa2)
            kk = c['steps'][kk]['retake_of']
            c['steps'].setdefault(kk, c['_dropped'][kk])
        dd = q1(kk) if before else W.sdir(c, kk)
        if os.path.exists(os.path.join(dd, 'layer.png')):
            items.append((cv2.imread(os.path.join(dd, 'layer.png'), -1), cv2.imread(os.path.join(dd, 'shadow.png'), -1)))
    return W.compose(plate, items)


def lab(im, t):
    im = im.copy()
    cv2.rectangle(im, (0, 0), (min(im.shape[1], 12 + 9 * len(t)), 22), (255, 255, 255), -1)
    cv2.putText(im, t, (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    return im


H = 360
out = []
for sid, fb, label in rows:
    st = c['steps'][sid]
    sw = {} if st['kind'] == 'default' else {st['slot']: sid}
    B, A = comp(sw, True), comp(sw, False)
    L = cv2.imread(os.path.join(W.sdir(c, sid), 'layer.png'), -1)
    S = cv2.imread(os.path.join(W.sdir(c, sid), 'shadow.png'), -1)
    z = (L[..., 3] > 0) | (S < 255)
    ys, xs = np.nonzero(z)
    p = 24
    bx = [max(0, xs.min() - p), max(0, ys.min() - p), min(c['canvas'][0], xs.max() + p), min(c['canvas'][1], ys.max() + p)]
    tiles = []
    for im, t in ((B, 'before x1'), (A, 'after x1')):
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
    cv2.putText(head, f"{c['frame']} {sid}: {label}", (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 1)
    out.append(np.vstack([head, row]))
Wd = max(r.shape[1] for r in out)
out = [np.hstack([r, np.full((r.shape[0], Wd - r.shape[1], 3), 255, np.uint8)]) for r in out]
img = np.vstack(out)
if os.path.exists(sys.argv[2]):
    raise SystemExit(sys.argv[2] + ' exists: new files only')
cv2.imwrite(sys.argv[2], img, [cv2.IMWRITE_JPEG_QUALITY, 86])
print(sys.argv[2], img.shape)
