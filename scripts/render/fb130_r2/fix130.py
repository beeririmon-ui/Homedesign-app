"""fix130.py: FB130 round 2, part B: the QA fix list in code ($0), replayable from the cfg.

  run <cfg> <step,...>   per step: a non-recolour step is re-cut and its cfg 'post130' list replayed (post130.redo, with the
                         round-2 fixes below added to the registry), then finished (wheel_fb128_finish.finish_step); a recolour
                         step is recoloured and finished by finish_step. Then the cfg 'post_finish' list is applied to the
                         finished files (fixes that must see the finished layer, e.g. a copy from the finished default).
  one <cfg> <step> <fix> '<json>'   apply one fix to the current files (for trying; record it in the cfg to keep it)
Round-2 fixes (each appends to <step>/post130.json):
  keep_colour  inside json.boxes keep the alpha only where the layer colour is the product's: L* < json.dark_L (black
               hardware; json.dark_grow px: closed by 2*dark_grow+3 to keep its highlight, grown 1 px) or (L* >= json.light_L and b* >= json.min_b) (the cream textile); 3x3 open, components under
               json.min_area dropped, 0.8 px feather on the new edge; the shadow there is kept within json.r px of the alpha
  copy_dark_from   pixels in json.boxes where the source step's finished layer is dark (L* < json.L) or grey
               (chroma < json.max_chroma: the metal rings) and opaque
               (alpha > 128), dilated by 1 px, take the source's layer and shadow (the black track and rings kept on a
               curtain option, not recoloured)
  clip_mask    alpha x (1 - a mask): json.poly polygons (canvas px), json.from_step's alpha > 0.5 or
               json.outside_step's alpha 0 inside json.box (a fixed
               piece of the plate that stays in front); json.feather px (0.8); json.shadow_fill: the shadow
               inpainted over the clipped pixels from round them
  annulus      a round ring's outer rim from a fitted ellipse (the beaded rim goes), the bracket kept
  hem_shadow   a hanging textile's own soft hem contact shadow (the default's hem profile), other shadow in the box cleared
  fill_poly    a bitten notch filled with the product's nearest colour
  base_ellipse a round base disc re-cut to a fitted ellipse (the jagged speckled rim goes), the roll on it kept
  wood_map     a large wood lift in code (walnut -> beech): gamma on L* (shading kept, grain compressed), a*/b* to the target
  lab_to       a measured colour correction to a QA target median (L* gain, a*/b* offset)
  scale_contact    the layer and shadow scaled by json.s about json.anchor (the contact line centre), like
               post130.scale_about (a shrink only: s <= 1), 0.45 px blur on a downscale
The qa1 copies (<step>/qa1/) are the round-1 files QA saw; nothing is written outside the step dir.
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
import wheel_fb128_finish as FN  # noqa: E402
import post130 as P  # noqa: E402


def _rw(d):
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    S = cv2.imread(os.path.join(d, 'shadow.png'), cv2.IMREAD_UNCHANGED)
    return L, S


def _save(d, L, S, cut=True):
    cv2.imwrite(os.path.join(d, 'layer.png'), L)
    cv2.imwrite(os.path.join(d, 'shadow.png'), S)
    if cut:
        cv2.imwrite(os.path.join(d, 'layer.cut.png'), L)
        cv2.imwrite(os.path.join(d, 'shadow.cut.png'), S)


def _upd_cut(d, L, S):
    cj = os.path.join(d, 'cut.json')
    r = json.load(open(cj))
    ys, xs = np.nonzero(L[..., 3] > 127)
    r.update(alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int((S < 255).sum()),
             bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())])
    json.dump(r, open(cj, 'w'), indent=1)


def keep_colour(c, sid, J, cut=True):
    d = W.sdir(c, sid)
    L, S = _rw(d)
    lab = W.lab(np.ascontiguousarray(L[..., :3]))
    a = L[..., 3].astype(np.float32) / 255
    box = np.zeros(a.shape, bool)
    for x0, y0, x1, y1 in J['boxes']:
        box[y0:y1, x0:x1] = True
    dark = (lab[..., 0] < J.get('dark_L', 38)).astype(np.uint8)
    if J.get('dark_grow'):       # the hardware's own highlight between its dark edges (a round track reads grey on top)
        g = int(J['dark_grow'])
        dark = cv2.morphologyEx(dark, cv2.MORPH_CLOSE, np.ones((2 * g + 3,) * 2, np.uint8))
        dark = cv2.dilate(dark, np.ones((3, 3), np.uint8))
    ok = (dark > 0) | ((lab[..., 0] >= J.get('light_L', 200)) & (lab[..., 2] >= J.get('min_b', 99)))
    keep = (ok & (a > 0)).astype(np.uint8)
    keep = cv2.morphologyEx(keep, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(keep, 8)
    small = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] < J.get('min_area', 60)]
    keep[np.isin(lb, small) & box] = 0
    k = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 0.8)
    k = np.where(keep > 0, 1.0, k)
    na = np.where(box, a * k, a)
    dropped = int(((a > 0) & (na < 0.5 / 255) & box).sum())
    L[..., 3] = (na * 255 + 0.5).astype(np.uint8)
    dist = cv2.distanceTransform((L[..., 3] < 128).astype(np.uint8), cv2.DIST_L2, 5)
    r = J.get('r', 6)
    fade = np.clip(1 - (dist - r) / max(r, 1), 0, 1)
    Sf = S.astype(np.float32)
    Sf = np.where(box, 255 - (255 - Sf) * fade, Sf)
    S = np.clip(Sf + 0.5, 0, 255).astype(np.uint8)
    S[S > 251] = 255
    _save(d, L, S, cut)
    _upd_cut(d, L, S)
    P.record(d, dict(fix='keep_colour', opts=J, dropped_px=dropped))
    print(sid, 'keep_colour dropped', dropped)


def copy_dark_from(c, sid, J, cut=False):
    d = W.sdir(c, sid)
    L, S = _rw(d)
    L2, S2 = _rw(W.sdir(c, J['step']))
    lb2 = W.lab(np.ascontiguousarray(L2[..., :3]))
    lab2 = lb2[..., 0]
    grey = np.hypot(lb2[..., 1], lb2[..., 2]) < J.get('max_chroma', -1)   # the metal rings (grey, not the fabric's warm hue)
    m = np.zeros(L.shape[:2], np.uint8)
    for x0, y0, x1, y1 in J['boxes']:
        m[y0:y1, x0:x1] = (((lab2[y0:y1, x0:x1] < J.get('L', 40)) | grey[y0:y1, x0:x1]) & (L2[y0:y1, x0:x1, 3] > 128)).astype(np.uint8)
    if J.get('grow'):            # the track's grey highlight between its dark edges
        g = int(J['grow'])
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((2 * g + 3,) * 2, np.uint8))
    m = (cv2.dilate(m, np.ones((3, 3), np.uint8)) > 0) & (L2[..., 3] > 0)
    L[m] = L2[m]
    S[m] = S2[m]
    _save(d, L, S, cut)
    P.record(d, dict(fix='copy_dark_from', opts=J, px=int(m.sum())))
    print(sid, 'copy_dark_from', J['step'], int(m.sum()))


def clip_mask(c, sid, J, cut=True):
    d = W.sdir(c, sid)
    L, S = _rw(d)
    m = np.zeros(L.shape[:2], np.uint8)
    for pg in J.get('polys', []):
        cv2.fillPoly(m, [np.int32(pg)], 1)
    if J.get('from_step'):
        Lf = cv2.imread(os.path.join(W.sdir(c, J['from_step']), 'layer.png'), cv2.IMREAD_UNCHANGED)
        x0, y0, x1, y1 = J['box']
        m[y0:y1, x0:x1] |= (Lf[y0:y1, x0:x1, 3] > 127).astype(np.uint8)
    if J.get('outside_step'):    # the same clip as another step: where its alpha is 0 inside json.box (a fixed piece in front)
        Lf = cv2.imread(os.path.join(W.sdir(c, J['outside_step']), 'layer.png'), cv2.IMREAD_UNCHANGED)
        x0, y0, x1, y1 = J['box']
        m[y0:y1, x0:x1] |= (Lf[y0:y1, x0:x1, 3] < 8).astype(np.uint8)
    if J.get('plate_mask'):      # a mask file (png, 255 = the fixed piece stays in front)
        pm = cv2.imread(W.X(J['plate_mask']), cv2.IMREAD_GRAYSCALE)
        m |= (pm > 127).astype(np.uint8)
    k = 1 - cv2.GaussianBlur(m.astype(np.float32), (0, 0), J.get('feather', 0.8))
    k = np.where(m > 0, 0, k)
    n = int(((L[..., 3] > 0) & (m > 0)).sum())
    had = (L[..., 3] > 0) & (m > 0)
    L[..., 3] = (L[..., 3].astype(np.float32) * k + 0.5).astype(np.uint8)
    if J.get('shadow_fill') and had.any():   # the wall under a clipped fragment takes the shadow round it (no bright patch)
        hm = cv2.dilate(had.astype(np.uint8), np.ones((5, 5), np.uint8))
        S = cv2.inpaint(np.ascontiguousarray(S), hm, 7, cv2.INPAINT_TELEA)
        S[L[..., 3] == 255] = 255
    _save(d, L, S, cut)
    _upd_cut(d, L, S)
    P.record(d, dict(fix='clip_mask', opts=J, px=n))
    print(sid, 'clip_mask', n)


def annulus(c, sid, J, cut=True):
    """a round ring's outer rim from a fitted ellipse: the dark metal (L* < json.dark_L) inside json.box, minus json.keep_boxes
    (the bracket), closed and fitted (cv2.fitEllipse on its outer contour); the alpha outside the ellipse grown by json.grow px
    goes (0.8 px feather), except in json.keep_boxes; small specks (< json.specks px) in json.box go too"""
    d = W.sdir(c, sid)
    L, S = _rw(d)
    lab = W.lab(np.ascontiguousarray(L[..., :3]))[..., 0]
    x0, y0, x1, y1 = J['box']
    dk = np.zeros(lab.shape, np.uint8)
    dk[y0:y1, x0:x1] = ((lab[y0:y1, x0:x1] < J.get('dark_L', 35)) & (L[y0:y1, x0:x1, 3] > 128)).astype(np.uint8)
    keep = np.zeros(lab.shape, np.uint8)
    for bx0, by0, bx1, by1 in J.get('keep_boxes', []):
        keep[by0:by1, bx0:bx1] = 1
    dk[keep > 0] = 0
    dk = cv2.morphologyEx(dk, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    cs, _ = cv2.findContours(dk, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cnt = max(cs, key=cv2.contourArea)
    (cx, cy), (ax1, ax2), ang = cv2.fitEllipse(cnt)
    g = J.get('grow', 0.5)
    em = np.zeros(lab.shape, np.uint8)
    cv2.ellipse(em, ((cx, cy), (ax1 + 2 * g, ax2 + 2 * g), ang), 1, -1)
    em = np.maximum(em, keep)
    k = cv2.GaussianBlur(em.astype(np.float32), (0, 0), J.get('feather', 0.8))
    k = np.where(cv2.erode(em, np.ones((3, 3), np.uint8)) > 0, 1.0, k)
    box = np.zeros(lab.shape, bool)
    box[y0:y1, x0:x1] = True
    a = L[..., 3].astype(np.float32)
    n = int(((a > 0) & (em == 0) & box).sum())
    a = np.where(box, a * k, a)
    L[..., 3] = (a + 0.5).astype(np.uint8)
    if J.get('specks'):
        n_, lb_, st_, _ = cv2.connectedComponentsWithStats((L[..., 3] > 0).astype(np.uint8), connectivity=8)
        for i in range(1, n_):
            if st_[i, cv2.CC_STAT_AREA] < J['specks']:
                L[..., 3][(lb_ == i) & box] = 0
    _save(d, L, S, cut)
    _upd_cut(d, L, S)
    P.record(d, dict(fix='annulus', opts=J, ellipse=[round(cx, 1), round(cy, 1), round(ax1, 1), round(ax2, 1), round(ang, 1)], dropped_px=n))
    print(sid, 'annulus', [round(cx, 1), round(cy, 1), round(ax1, 1), round(ax2, 1), round(ang, 1)], 'dropped', n)


def hem_shadow(c, sid, J, cut=True):
    """a hanging textile's own hem shadow: inside json.box the shadow goes (255) outside the alpha, then under each column's
    lowest opaque pixel a soft contact band D(t) = json.depth x (t/json.peak) x exp(1 - t/json.peak), t px below the hem,
    blurred by json.sigma (the default's hem profile, measured; no ghost of another hem)"""
    d = W.sdir(c, sid)
    L, S = _rw(d)
    x0, y0, x1, y1 = J['box']
    a = L[..., 3]
    Sf = S.astype(np.float32)
    sub = Sf[y0:y1, x0:x1]
    sub[a[y0:y1, x0:x1] < 128] = 255
    D = np.zeros((y1 - y0, x1 - x0), np.float32)
    pk, dep = float(J.get('peak', 5)), float(J.get('depth', 0.06))
    for i in range(x1 - x0):
        col = np.nonzero(a[y0:y1, x0 + i] > 128)[0]
        if not len(col):
            continue
        yb = int(col.max()) + 1
        t = np.arange(y1 - y0 - yb, dtype=np.float32) + 1
        D[yb:, i] = dep * (t / pk) * np.exp(1 - t / pk)
    D = cv2.GaussianBlur(D, (0, 0), J.get('sigma', 2.0))
    D[a[y0:y1, x0:x1] >= 128] = 0
    sub[:] = np.minimum(sub, 255 * (1 - D))
    Sf[y0:y1, x0:x1] = sub
    S = np.clip(Sf + 0.5, 0, 255).astype(np.uint8)
    S[S > 251] = 255
    _save(d, L, S, cut)
    _upd_cut(d, L, S)
    P.record(d, dict(fix='hem_shadow', opts=J))
    print(sid, 'hem_shadow')


def fill_poly(c, sid, J, cut=True):
    """a bitten notch in the product filled: inside json.polys the alpha becomes 255 (0.8 px feather), the colour the nearest
    opaque pixel of the layer outside the polys (alpha 255), smoothed by a 1 px blur inside the fill"""
    d = W.sdir(c, sid)
    L, S = _rw(d)
    m = np.zeros(L.shape[:2], np.uint8)
    for pg in J['polys']:
        cv2.fillPoly(m, [np.int32(pg)], 1)
    core = ((L[..., 3] == 255) & (m == 0)).astype(np.uint8)
    _, li = cv2.distanceTransformWithLabels(1 - core, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(core)
    tab = np.zeros((li.max() + 1, 3), np.uint8)
    tab[li[ys, xs]] = L[..., :3][ys, xs]
    fillc = tab[li]
    bl = cv2.GaussianBlur(fillc, (0, 0), 1.0)
    L[..., :3][m > 0] = bl[m > 0]
    k = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8)
    na = np.maximum(L[..., 3].astype(np.float32) / 255, np.where(m > 0, 1.0, 0.0))
    near = (cv2.dilate(m, np.ones((3, 3), np.uint8)) > 0) & (m == 0)
    na = np.where(near, np.maximum(na, k), na)
    L[..., :3][near & (L[..., 3] < 128)] = bl[near & (L[..., 3] < 128)]
    L[..., 3] = (na * 255 + 0.5).astype(np.uint8)
    S[m > 0] = 255
    _save(d, L, S, cut)
    _upd_cut(d, L, S)
    P.record(d, dict(fix='fill_poly', opts=J, px=int(m.sum())))
    print(sid, 'fill_poly', int(m.sum()))


def base_ellipse(c, sid, J, cut=True):
    """a round base disc re-cut as an ellipse: fitted (cv2.fitEllipse) to the outer rim of the dark metal inside json.box (per
    column the lowest dark pixel, per row the outermost two); in json.box the alpha outside the ellipse (grown json.grow px)
    goes, except in json.keep_boxes (the roll on it); 1.2 px feather"""
    d = W.sdir(c, sid)
    L, S = _rw(d)
    lab = W.lab(np.ascontiguousarray(L[..., :3]))[..., 0]
    x0, y0, x1, y1 = J['box']
    dk = (lab[y0:y1, x0:x1] < J.get('dark_L', 35)) & (L[y0:y1, x0:x1, 3] > 128)
    dk = cv2.morphologyEx(dk.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    pts = []
    for i in range(dk.shape[1]):
        col = np.nonzero(dk[:, i])[0]
        if len(col):
            pts.append((x0 + i, y0 + col.max()))
    for j in range(dk.shape[0]):
        row = np.nonzero(dk[j])[0]
        if len(row) > 1:
            pts += [(x0 + row.min(), y0 + j), (x0 + row.max(), y0 + j)]
    (cx, cy), (a1, a2), ang = cv2.fitEllipse(np.array(pts, np.float32))
    g = J.get('grow', 0.5)
    em = np.zeros(lab.shape, np.uint8)
    cv2.ellipse(em, ((cx, cy), (a1 + 2 * g, a2 + 2 * g), ang), 1, -1)
    for bx0, by0, bx1, by1 in J.get('keep_boxes', []):
        em[by0:by1, bx0:bx1] = 1
    k = cv2.GaussianBlur(em.astype(np.float32), (0, 0), J.get('feather', 1.2))
    k = np.where(cv2.erode(em, np.ones((3, 3), np.uint8)) > 0, 1.0, k)
    box = np.zeros(lab.shape, bool)
    box[y0:y1, x0:x1] = True
    a = L[..., 3].astype(np.float32)
    n = int(((a > 0) & (em == 0) & box).sum())
    L[..., 3] = (np.where(box, a * k, a) + 0.5).astype(np.uint8)
    _save(d, L, S, cut)
    _upd_cut(d, L, S)
    P.record(d, dict(fix='base_ellipse', opts=J, ellipse=[round(cx, 1), round(cy, 1), round(a1, 1), round(a2, 1), round(ang, 1)], dropped_px=n))
    print(sid, 'base_ellipse', [round(cx, 1), round(cy, 1), round(a1, 1), round(a2, 1), round(ang, 1)], 'dropped', n)


def wood_map(c, sid, J, cut=True):
    """a wood option in code (walnut -> beech, a large lift): inside json.box, on the wood pixels (all but the fillers' coloured pens:
    chroma >= json.chroma_max, or > 8 outside hue json.hue; holes filled), L* -> to_L x (L*/L_med)^json.gamma (the shading kept, the grain
    contrast compressed as beech is), a*/b* -> to_ab + (a*/b* - med) x json.k_ab; soft weights at the mask edge. json.to_lab
    is our beech still's median shifted by the frame's measured room/still shift (json.why)"""
    d = W.sdir(c, sid)
    L, S = _rw(d)
    x0, y0, x1, y1 = J['box']
    sub = np.ascontiguousarray(L[y0:y1, x0:x1, :3])
    lab = cv2.cvtColor(sub, cv2.COLOR_BGR2LAB).astype(np.float32)
    Ls, A, B = lab[..., 0] * 100 / 255, lab[..., 1] - 128, lab[..., 2] - 128
    hue = np.degrees(np.arctan2(B, A)) % 360
    ch = np.hypot(A, B)
    h0, h1 = J.get('hue', [20, 110])
    pen = (ch >= J.get('chroma_max', 26)) | ((ch > 8) & ~((hue > h0) & (hue < h1)))   # a coloured pen (not wood, not dark)
    top = np.zeros(pen.shape, bool)
    top[:J.get('pen_top', 14)] = True
    pen &= (Ls > 30) | top             # below the rim a dark edge pixel (the wall blended in) is the cup's outline, not a pen
    w = ((~pen) & (L[y0:y1, x0:x1, 3] > 0)).astype(np.uint8)
    w = cv2.morphologyEx(w, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    w = W.fill_holes(w)
    w = cv2.dilate(w, np.ones((3, 3), np.uint8)) & ~pen   # the thin dark outline at the cup's edge too
    w = w.astype(np.float32) * (L[y0:y1, x0:x1, 3] > 0)
    m = w > 0.5
    lm, am, bm = np.median(Ls[m]), np.median(A[m]), np.median(B[m])
    tL, ta, tb = J['to_lab']
    g, k = J.get('gamma', 0.35), J.get('k_ab', 0.5)
    nL = tL * np.power(np.clip(Ls, 0.5, 100) / lm, g)
    nA = ta + (A - am) * k
    nB = tb + (B - bm) * k
    ws = cv2.GaussianBlur(w, (0, 0), 0.8)
    oL, oA, oB = Ls + (nL - Ls) * ws, A + (nA - A) * ws, B + (nB - B) * ws
    u8 = np.dstack([oL * 255 / 100, oA + 128, oB + 128])
    L[y0:y1, x0:x1, :3] = cv2.cvtColor(np.clip(u8 + 0.5, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
    _save(d, L, S, cut)
    P.record(d, dict(fix='wood_map', opts=J, from_lab=[round(float(lm), 2), round(float(am), 2), round(float(bm), 2)], px=int(m.sum())))
    print(sid, 'wood_map from', [round(float(lm), 1), round(float(am), 1), round(float(bm), 1)], 'to', J['to_lab'], 'px', int(m.sum()))


def lab_to(c, sid, J, cut=True):
    """a measured colour correction to a target: inside json.box on alpha > 0, L* x (to_L / L*_med) and a*/b* + (to - med),
    the medians over the alpha-255 pixels of the box (QA's measure); json.to_lab from the QA verdict (the option's still with
    the default's room-vs-still shift), recorded in json.why"""
    d = W.sdir(c, sid)
    L, S = _rw(d)
    x0, y0, x1, y1 = J['box']
    sub = np.ascontiguousarray(L[y0:y1, x0:x1, :3])
    a = L[y0:y1, x0:x1, 3]
    lab = cv2.cvtColor(sub, cv2.COLOR_BGR2LAB).astype(np.float32)
    Ls, A, B = lab[..., 0] * 100 / 255, lab[..., 1] - 128, lab[..., 2] - 128
    m = a == 255
    lm, am, bm = float(np.median(Ls[m])), float(np.median(A[m])), float(np.median(B[m]))
    tL, ta, tb = J['to_lab']
    on = a > 0
    if J.get('keep_neutral'):    # the white rod and rings stay: near-neutral and light
        kc, kL = J['keep_neutral']
        rows = np.zeros(on.shape, bool)
        rows[:J.get('neutral_rows', on.shape[0])] = True   # only the rod rows (sunlit sheer is near-neutral too)
        on &= ~((np.hypot(A, B) < kc) & (Ls > kL) & rows)
    Ls = np.where(on, np.clip(Ls * (tL / lm), 0, 100), Ls)
    A = np.where(on, A + (ta - am), A)
    B = np.where(on, B + (tb - bm), B)
    u8 = np.dstack([Ls * 255 / 100, A + 128, B + 128])
    L[y0:y1, x0:x1, :3] = cv2.cvtColor(np.clip(u8 + 0.5, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
    _save(d, L, S, cut)
    P.record(d, dict(fix='lab_to', opts=J, from_lab=[round(lm, 2), round(am, 2), round(bm, 2)]))
    print(sid, 'lab_to from', [round(lm, 1), round(am, 1), round(bm, 1)], 'to', J['to_lab'])


def scale_contact(c, sid, J, cut=True):
    if float(J['s']) > 1:
        raise SystemExit('shrink only')
    P.scale_about(c, sid, J)


REG = {}


def registry():
    REG.update({'add_dark': P.add_dark, 'drop_box': P.drop_box, 'keep_light': P.keep_light, 'hem': P.hem, 'hem_poly': P.hem_poly,
                'poly': P.poly, 'shadow_near': P.shadow_near, 'hole': P.hole, 'shadow_blur': P.shadow_blur, 'copy_from': P.copy_from,
                'lab_shift': P.lab_shift, 'shift': P.shift, 'inpaint': P.inpaint, 'scale_about': P.scale_about,
                'keep_colour': keep_colour, 'copy_dark_from': copy_dark_from, 'clip_mask': clip_mask, 'annulus': annulus, 'hem_shadow': hem_shadow, 'fill_poly': fill_poly, 'wood_map': wood_map, 'lab_to': lab_to, 'base_ellipse': base_ellipse, 'scale_contact': scale_contact})
    P.FIX.update(REG)


def post_finish(c, sid):
    d = W.sdir(c, sid)
    for name, J in c['steps'][sid].get('post_finish', []):
        f = REG[name]
        if name in ('copy_dark_from', 'keep_colour', 'clip_mask', 'annulus', 'lab_to'):
            f(c, sid, J, cut=False)
        else:   # a post130 fix writes layer.cut.png too: keep the finish's cut copy
            keep = {fn: cv2.imread(os.path.join(d, fn), cv2.IMREAD_UNCHANGED) for fn in ('layer.cut.png', 'shadow.cut.png')}
            f(c, sid, J)
            for fn, im in keep.items():
                cv2.imwrite(os.path.join(d, fn), im)


def run(c, sid):
    st = c['steps'][sid]
    d = W.sdir(c, sid)
    if not st.get('recolour'):
        P.redo(c, sid)
    elif os.path.exists(os.path.join(d, 'post130.json')):
        os.remove(os.path.join(d, 'post130.json'))
    FN.finish_step(c, sid)
    post_finish(c, sid)


def main():
    registry()
    cmd, cfgp = sys.argv[1], sys.argv[2]
    c = W.load_cfg(cfgp)
    if cmd == 'run':
        for sid in sys.argv[3].split(','):
            run(c, sid)
    elif cmd == 'one':
        REG[sys.argv[4]](c, sys.argv[3], json.loads(sys.argv[5]))


if __name__ == '__main__':
    main()
