"""fix_mc.py: FB130 modern-country master ($0, code only): post130's documented fixes plus three for the bed textiles.

  tone_keep   json.boxes: inside them the layer keeps only the textile's own pixels in the edit: chroma C* < json.c_max,
              a* > json.a_min, L* > json.l_min (the oak nightstands, the sage panelling and the floor the edit regenerated
              around a drape are not carried); opened/closed, the largest json.keep components, holes filled, 0.8 px feather
  occlude     json.x0..x1, json.y0..y1: the fixed piece in front of the textile (MB0: the cream foot rail): per column the
              plate's occluding edge = the first row after the darkest crease row in [y0, y1]; the alpha from that row down
              goes to 0 (the plate's own rail stays in front), a half-alpha edge row; json.below_ok lists [x0, x1] spans kept
  lab_shift   (post130) and every other post130 fix
usage: HD_SCRATCH=... python3 fix_mc.py redo <cfg.json> <step[,step]>     (cut + the cfg 'post130' list, in order)
       HD_SCRATCH=... python3 fix_mc.py <op> <cfg.json> <step> '<json>'
"""
from __future__ import annotations

import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'fb130'))
import wheel_fb128 as W  # noqa: E402
import post130 as P  # noqa: E402


def _save(d, L, S=None):
    cv2.imwrite(os.path.join(d, 'layer.png'), L)
    cv2.imwrite(os.path.join(d, 'layer.cut.png'), L)
    if S is not None:
        cv2.imwrite(os.path.join(d, 'shadow.png'), S)
        cv2.imwrite(os.path.join(d, 'shadow.cut.png'), S)
    a = L[..., 3]
    ys, xs = np.nonzero(a > 127)
    cj = os.path.join(d, 'cut.json')
    if os.path.exists(cj) and len(xs):
        r = json.load(open(cj))
        r.update(alpha_px=int((a > 0).sum()), alpha_255_px=int((a == 255).sum()),
                 bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())])
        if S is not None:
            r['shadow_px'] = int((S < 255).sum())
        json.dump(r, open(cj, 'w'), indent=1)


def tone_keep(c, sid, J):
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    E = P.edit_full(c, sid)
    lb = W.lab(E)
    C = np.hypot(lb[..., 1], lb[..., 2])
    keep = (C < J.get('c_max', 15)) & (lb[..., 1] > J.get('a_min', -2.5)) & (lb[..., 0] > J.get('l_min', 40)) & (lb[..., 0] < J.get('l_max', 101))
    box = np.zeros(keep.shape, bool)
    for x0, y0, x1, y1 in J['boxes']:
        box[y0:y1, x0:x1] = True
    m = (keep & box & (L[..., 3] > 0)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((J.get('close', 15),) * 2, np.uint8))
    n, lbl, st, _ = cv2.connectedComponentsWithStats(m)
    good = sorted(range(1, n), key=lambda i: -st[i, 4])[:J.get('keep', 1)]
    m = np.isin(lbl, good).astype(np.uint8)
    m = W.fill_holes(m)
    if J.get('smooth'):         # no staircase on the drape's edge: the kept mask blurred and re-thresholded
        m = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), J['smooth']) > 0.5).astype(np.uint8)
    k = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8)
    k = np.where(m > 0, 1.0, k)
    a = L[..., 3].astype(np.float32)
    before = (a > 0) & box
    a = np.where(box, a * k, a)
    L[..., 3] = (a + 0.5).astype(np.uint8)
    dropped = int((before & (L[..., 3] == 0)).sum())
    _save(d, L)
    P.record(d, dict(fix='tone_keep', opts=J, dropped_px=dropped))
    print(sid, 'tone_keep dropped', dropped)


def occlude(c, sid, J):
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    S = cv2.imread(os.path.join(d, 'shadow.png'), cv2.IMREAD_UNCHANGED)
    pl = W.canvas_of(c, c['plate'])
    lp = W.lab(pl)[..., 0]
    n = 0
    if J.get('spans'):          # the occluding edge measured on the plate's L* profiles: [[x0, x1, y_edge], ...]
        x0, x1 = min(s_[0] for s_ in J['spans']), max(s_[1] for s_ in J['spans'])
        rows = np.full(x1 - x0, 10 ** 6, int)
        for a0, a1, ye in J['spans']:
            rows[a0 - x0:a1 - x0] = np.minimum(rows[a0 - x0:a1 - x0], ye)
    else:
        x0, x1, y0, y1 = J['x0'], J['x1'], J['y0'], J['y1']
        sm = cv2.GaussianBlur(lp, (0, 0), 2)
        rows = np.array([y0 + int(np.argmin(sm[y0:y1, x])) + 1 + J.get('dy', 0) for x in range(x0, x1)], np.float32)
        rows = np.round(np.convolve(np.pad(rows, 7, mode='edge'), np.ones(15) / 15, mode='valid')).astype(int)
    for i, x in enumerate(range(x0, x1)):
        e = rows[i]
        n += int((L[e:, x, 3] > 0).sum())
        L[e:, x, 3] = 0
        L[e - 1, x, 3] = L[e - 1, x, 3] // 2
        S[e:, x] = 255
    _save(d, L, S)
    P.record(d, dict(fix='occlude', opts=J, dropped_px=n, edge_rows=[int(rows.min()), int(rows.max())]))
    print(sid, 'occlude dropped', n, 'edge rows', rows.min(), rows.max())


def top_line(c, sid, J):
    """json.points [[x, y], ...]: a textile's top edge read by eye on the edit (x1.2 gridded zoom); between the first and last
    x the alpha above the interpolated line goes to 0 (the regenerated headboard is not carried), a half-alpha edge row"""
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    pts = np.array(J['points'], np.float32)
    xs = np.arange(int(pts[0, 0]), int(pts[-1, 0]) + 1)
    ys = np.round(np.interp(xs, pts[:, 0], pts[:, 1])).astype(int)
    n = 0
    for x, y in zip(xs, ys):
        n += int((L[:y, x, 3] > 0).sum())
        L[:y, x, 3] = 0
        L[y, x, 3] = L[y, x, 3] // 2
    _save(d, L)
    P.record(d, dict(fix='top_line', opts=J, dropped_px=n))
    print(sid, 'top_line dropped', n)


def mirror_fill(c, sid, J):
    """a round object's surface under the piece that stands on it (the tray under the dish): columns of json.box copied from
    their mirror about json.axis (the object's own symmetry axis, so its rim curve matches); columns whose mirror falls inside
    the box use json.axis2. Alpha unchanged."""
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    x0, y0, x1, y1 = J['box']
    src = L.copy()
    n = 0
    for x in range(x0, x1):
        sx = int(round(2 * J['axis'] - x))
        if x0 <= sx < x1:
            sx = int(round(2 * J['axis2'] - x))
        L[y0:y1, x, :3] = src[y0:y1, sx, :3]
        n += y1 - y0
    _save(d, L)
    P.record(d, dict(fix='mirror_fill', opts=J, px=n))
    print(sid, 'mirror_fill', n)


def move_part(c, sid, J):
    """room-wheel 4 size against the card for one piece of a set layer (the pitcher, the jar): the layer and shadow inside
    json.box are lifted out, scaled by json.s about json.anchor (the piece's foot on its surface; 0.45 px blur on a downscale)
    and moved by json.dx, json.dy along that surface, then put back; the old place becomes transparent / no shadow."""
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED).astype(np.float32)
    S = cv2.imread(os.path.join(d, 'shadow.png'), cv2.IMREAD_UNCHANGED).astype(np.float32)
    x0, y0, x1, y1 = J['box']
    bm = np.zeros(L.shape[:2], np.float32)
    bm[y0:y1, x0:x1] = 1
    s_, (ax, ay) = float(J['s']), J['anchor']
    M = np.float32([[s_, 0, ax - s_ * ax + J.get('dx', 0)], [0, s_, ay - s_ * ay + J.get('dy', 0)]])
    h, w = L.shape[:2]
    a = L[..., 3:4] / 255.0 * bm[..., None]
    pm = np.dstack([L[..., :3] * a, a])
    wp = cv2.warpAffine(pm, M, (w, h), flags=cv2.INTER_AREA, borderValue=0)
    D = cv2.warpAffine((255 - S) * bm, M, (w, h), flags=cv2.INTER_AREA, borderValue=0)
    if s_ < 1:
        wp = cv2.GaussianBlur(wp, (0, 0), 0.45)
    # remove the part from its old place
    L[..., 3] *= (1 - bm)
    S = 255 - (255 - S) * (1 - bm)
    # over the rest of the layer (premultiplied 'over')
    ra = L[..., 3:4] / 255.0
    na = wp[..., 3:4] + ra * (1 - wp[..., 3:4])
    rgb = (wp[..., :3] + L[..., :3] * ra * (1 - wp[..., 3:4])) / np.maximum(na, 1e-4)
    out = np.dstack([np.clip(rgb + 0.5, 0, 255), np.clip(na * 255 + 0.5, 0, 255)]).astype(np.uint8)
    S2 = np.clip(255 - np.maximum(255 - S, D) + 0.5, 0, 255).astype(np.uint8)
    S2[S2 > 251] = 255
    S2[out[..., 3] > 250] = 255
    _save(d, out, S2)
    P.record(d, dict(fix='move_part', opts=J))
    print(sid, 'move_part', J['box'], s_, J.get('dx', 0), J.get('dy', 0))


def plate_keepout(c, sid, J):
    """a fixed piece of the plate that stands in front of (or beside) the textile keeps its pixels: inside json.boxes the alpha
    goes to 0 where the PLATE is that piece's oak (C* > json.c_min and b* > json.b_min), grown by json.grow px, 0.8 px feather"""
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    S = cv2.imread(os.path.join(d, 'shadow.png'), cv2.IMREAD_UNCHANGED)
    lp = W.lab(W.canvas_of(c, c['plate']))
    wood = (np.hypot(lp[..., 1], lp[..., 2]) > J.get('c_min', 18)) & (lp[..., 2] > J.get('b_min', 12))
    box = np.zeros(wood.shape, bool)
    for x0, y0, x1, y1 in J['boxes']:
        box[y0:y1, x0:x1] = True
    m = (wood & box).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    if J.get('grow'):
        m = cv2.dilate(m, np.ones((2 * J['grow'] + 1,) * 2, np.uint8))
    k = 1 - cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8)
    k = np.where(m > 0, 0, k)
    k = np.where(box, k, 1)
    n = int(((L[..., 3] > 0) & (m > 0)).sum())
    L[..., 3] = (L[..., 3].astype(np.float32) * k + 0.5).astype(np.uint8)
    S[m > 0] = 255
    _save(d, L, S)
    P.record(d, dict(fix='plate_keepout', opts=J, dropped_px=n))
    print(sid, 'plate_keepout dropped', n)


def bottom_line(c, sid, J):
    """json.points [[x, y], ...]: the plate's occluding edge under a textile (a rail top measured on the plate); between the first and
    last x the alpha from the interpolated line down goes to 0 and the shadow there is cleared; a half-alpha edge row"""
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    S = cv2.imread(os.path.join(d, 'shadow.png'), cv2.IMREAD_UNCHANGED)
    pts = np.array(J['points'], np.float32)
    xs = np.arange(int(pts[0, 0]), int(pts[-1, 0]) + 1)
    ys = np.round(np.interp(xs, pts[:, 0], pts[:, 1])).astype(int)
    n = 0
    for x, y in zip(xs, ys):
        n += int((L[y:, x, 3] > 0).sum())
        L[y:, x, 3] = 0
        L[y - 1, x, 3] = L[y - 1, x, 3] // 2
        if J.get('clear_shadow', True):
            S[y:, x] = 255
    _save(d, L, S)
    P.record(d, dict(fix='bottom_line', opts=J, dropped_px=n))
    print(sid, 'bottom_line dropped', n)


FIX = {}


def redo(c, sid):
    d = W.sdir(c, sid)
    if os.path.exists(os.path.join(d, 'post130.json')):
        os.remove(os.path.join(d, 'post130.json'))
    W.cut(c, sid)
    for name, J in c['steps'][sid].get('post130', []):
        FIX[name](c, sid, J)


if __name__ == '__main__':
    P.FIX.update({'add_dark': P.add_dark, 'drop_box': P.drop_box, 'keep_light': P.keep_light, 'hem': P.hem, 'hem_poly': P.hem_poly,
                  'poly': P.poly, 'shadow_near': P.shadow_near, 'hole': P.hole, 'shadow_blur': P.shadow_blur, 'copy_from': P.copy_from,
                  'lab_shift': P.lab_shift, 'shift': P.shift, 'inpaint': P.inpaint, 'scale_about': P.scale_about})
    FIX.update(P.FIX)
    FIX.update({'tone_keep': tone_keep, 'occlude': occlude, 'top_line': top_line, 'mirror_fill': mirror_fill, 'move_part': move_part, 'plate_keepout': plate_keepout, 'bottom_line': bottom_line})
    if sys.argv[1] == 'redo':
        cfg = W.load_cfg(sys.argv[2])
        for s in sys.argv[3].split(','):
            redo(cfg, s)
        raise SystemExit(0)
    op, cfgp, s = sys.argv[1:4]
    FIX[op](W.load_cfg(cfgp), s, json.loads(sys.argv[4]))
