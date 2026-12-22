"""post130.py: small documented FB130 cut fixes on a step's layer ($0, code only).

  add_dark <cfg> <step> '<json>'   thin dark hardware the cut reads as shadow (a black ceiling track, a black rod):
                                   pixels inside json.boxes whose L* is at least json.dL below the stack under the step
                                   become opaque layer pixels (colour from the edit), with a 0.8 px feather; the shadow
                                   there is cleared. json.max_L caps the L* of a taken pixel (only the dark hardware).
  drop_box <cfg> <step> '<json>'   alpha and shadow set to 0 / 255 inside json.boxes (a stray bit of the edit's floor).
Records go to <step>/post130.json (appended), and layer.cut.png is refreshed so the finish pass starts from the fixed cut.
"""
from __future__ import annotations

import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402


def edit_full(c, sid):
    st = c['steps'][sid]
    ds = W.sdir(c, st.get('edit_of', sid))
    x0, y0, x1, y1 = json.load(open(os.path.join(ds, 'rec.json')))['crop_px']
    E = W.base_of(c, sid).copy()
    E[y0:y1, x0:x1] = cv2.imread(os.path.join(ds, 'reg.png'))
    return E


def record(d, entry):
    p = os.path.join(d, 'post130.json')
    log = json.load(open(p)) if os.path.exists(p) else []
    log.append(entry)
    json.dump(log, open(p, 'w'), indent=1)


def add_dark(c, sid, J):
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    S = cv2.imread(os.path.join(d, 'shadow.png'), cv2.IMREAD_UNCHANGED)
    E = edit_full(c, sid)
    U = W.under_of(c, sid)
    lE, lU = W.lab(E)[..., 0], W.lab(U)[..., 0]
    m = np.zeros(lE.shape, np.uint8)
    for x0, y0, x1, y1 in J['boxes']:
        sub = (lU[y0:y1, x0:x1] - lE[y0:y1, x0:x1] > J.get('dL', 18)) & (lE[y0:y1, x0:x1] < J.get('max_L', 55))
        m[y0:y1, x0:x1] |= sub.astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    keep = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= J.get('min_area', 40)]
    m = np.isin(lbl, keep).astype(np.uint8)
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8)
    a = np.where(m > 0, 1.0, a)
    old = L[..., 3].astype(np.float32) / 255
    na = np.maximum(old, a)
    take = a > old
    L[..., :3][take] = E[take]
    L[..., 3] = (na * 255 + 0.5).astype(np.uint8)
    S[m > 0] = 255
    cv2.imwrite(os.path.join(d, 'layer.png'), L)
    cv2.imwrite(os.path.join(d, 'shadow.png'), S)
    for f in ('layer.cut.png', 'shadow.cut.png'):
        src = os.path.join(d, f.replace('.cut', ''))
        cv2.imwrite(os.path.join(d, f), cv2.imread(src, cv2.IMREAD_UNCHANGED))
    record(d, dict(fix='add_dark', opts=J, px=int(m.sum())))
    print(sid, 'add_dark', int(m.sum()), 'px')


def drop_box(c, sid, J):
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    S = cv2.imread(os.path.join(d, 'shadow.png'), cv2.IMREAD_UNCHANGED)
    n = 0
    for x0, y0, x1, y1 in J.get('boxes', []):
        n += int((L[y0:y1, x0:x1, 3] > 0).sum())
        L[y0:y1, x0:x1, 3] = 0
        if J.get('shadow', True):
            S[y0:y1, x0:x1] = 255
    for pg in J.get('polys', []):    # a tapered corner (a soft 1 px edge)
        pm = np.zeros(L.shape[:2], np.uint8)
        cv2.fillPoly(pm, [np.int32(pg)], 1)
        k = 1 - cv2.GaussianBlur(pm.astype(np.float32), (0, 0), 0.8)
        k = np.where(pm > 0, 0, k)
        n += int(((L[..., 3] > 0) & (pm > 0)).sum())
        L[..., 3] = (L[..., 3].astype(np.float32) * k + 0.5).astype(np.uint8)
    cv2.imwrite(os.path.join(d, 'layer.png'), L)
    cv2.imwrite(os.path.join(d, 'shadow.png'), S)
    for f in ('layer.cut.png', 'shadow.cut.png'):
        src = os.path.join(d, f.replace('.cut', ''))
        cv2.imwrite(os.path.join(d, f), cv2.imread(src, cv2.IMREAD_UNCHANGED))
    record(d, dict(fix='drop_box', opts=J, alpha_px=n))
    print(sid, 'drop_box', n, 'alpha px')


def keep_light(c, sid, J):
    """inside json.boxes keep the layer only where the edit is at least json.min_L (the light textile), so the edit's
    darker floor between the hem folds is not carried; a 0.8 px feather on the new edge."""
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    E = edit_full(c, sid)
    lE = W.lab(E)[..., 0]
    a = L[..., 3].astype(np.float32) / 255
    n = 0
    for x0, y0, x1, y1 in J['boxes']:
        keep = (lE[y0:y1, x0:x1] >= J['min_L']).astype(np.uint8)
        keep = cv2.morphologyEx(keep, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        k = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 0.8)
        k = np.where(keep > 0, 1.0, k)
        before = a[y0:y1, x0:x1].copy()
        a[y0:y1, x0:x1] = before * k
        n += int(((before > 0) & (k < 0.5)).sum())
    L[..., 3] = (a * 255 + 0.5).astype(np.uint8)
    cv2.imwrite(os.path.join(d, 'layer.png'), L)
    cv2.imwrite(os.path.join(d, 'layer.cut.png'), L)
    record(d, dict(fix='keep_light', opts=J, dropped_px=n))
    print(sid, 'keep_light dropped', n)


def hem(c, sid, J):
    """a hanging textile's hem: per column inside json.box, the alpha below the lowest textile pixel (edit L* >= json.min_L)
    goes to 0 (the edit's own floor under and beside the hem is not carried); a column with no textile pixel in the box
    loses its alpha in the box. A 1 px soft bottom edge."""
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    E = edit_full(c, sid)
    lE = W.lab(E)[..., 0]
    x0, y0, x1, y1 = J['box']
    a = L[..., 3].astype(np.float32)
    n = 0
    tex = (lE[y0:y1, x0:x1] >= J['min_L']) & (a[y0:y1, x0:x1] > 0)
    tex = cv2.morphologyEx(tex.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    for i in range(x1 - x0):
        col = np.nonzero(tex[:, i])[0]
        b = int(col.max()) + 1 if len(col) else 0
        seg = a[y0 + b:y1, x0 + i]
        n += int((seg > 0).sum())
        seg[:] = 0
        if b > 0 and y0 + b < a.shape[0]:
            a[y0 + b, x0 + i] *= 0.5
    L[..., 3] = (a + 0.5).astype(np.uint8)
    cv2.imwrite(os.path.join(d, 'layer.png'), L)
    cv2.imwrite(os.path.join(d, 'layer.cut.png'), L)
    record(d, dict(fix='hem', opts=J, dropped_px=n))
    print(sid, 'hem dropped', n)


def hem_poly(c, sid, J):
    """a hanging textile's hem read by eye on the x4 edit: json.spans = [[x0, x1, y_bottom], ...] (canvas px); in each span
    the alpha below y_bottom goes to 0; columns in json.box outside every span lose their alpha from json.box's top down."""
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    bx0, by0, bx1, by1 = J['box']
    bottom = np.full(bx1 - bx0, by0, np.int32)
    for x0, x1, yb in J['spans']:
        bottom[x0 - bx0:x1 - bx0] = yb
    n = 0
    a = L[..., 3]
    for i in range(bx1 - bx0):
        seg = a[bottom[i]:by1, bx0 + i]
        n += int((seg > 0).sum())
        seg[:] = 0
        if bottom[i] > by0:
            a[bottom[i] - 1, bx0 + i] //= 2
    cv2.imwrite(os.path.join(d, 'layer.png'), L)
    cv2.imwrite(os.path.join(d, 'layer.cut.png'), L)
    record(d, dict(fix='hem_poly', opts=J, dropped_px=n))
    print(sid, 'hem_poly dropped', n)


def snap(E, poly, band=3):
    """polycut.py's snap (assets/renders/tools/wheel): a hand polygon snapped by GrabCut in a +-band px ring"""
    h, w = E.shape[:2]
    pm = np.zeros((h, w), np.uint8)
    cv2.fillPoly(pm, [np.int32(poly)], 1)
    xs, ys = [q[0] for q in poly], [q[1] for q in poly]
    bx0, by0, bx1, by1 = max(min(xs) - 30, 0), max(min(ys) - 30, 0), min(max(xs) + 30, w), min(max(ys) + 30, h)
    sub = np.ascontiguousarray(E[by0:by1, bx0:bx1])
    pp = pm[by0:by1, bx0:bx1]
    k = 3
    big = cv2.resize(sub, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    pb = cv2.resize(pp, None, fx=k, fy=k, interpolation=cv2.INTER_NEAREST)
    gc = np.full(pb.shape, cv2.GC_BGD, np.uint8)
    ker = np.ones((2 * band * k + 1,) * 2, np.uint8)
    gc[cv2.dilate(pb, ker) > 0] = cv2.GC_PR_BGD
    gc[pb > 0] = cv2.GC_PR_FGD
    gc[cv2.erode(pb, ker) > 0] = cv2.GC_FGD
    bg, fg = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(big, gc, None, bg, fg, 5, cv2.GC_INIT_WITH_MASK)
    r = ((gc == 1) | (gc == 3)).astype(np.float32)
    r = cv2.resize(r, (bx1 - bx0, by1 - by0), interpolation=cv2.INTER_AREA) > 0.5
    r = cv2.morphologyEx(r.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(r, 8)
    if n > 1:
        r = (lb == 1 + int(np.argmax(st[1:, 4]))).astype(np.uint8)
    ff = np.pad(r.copy(), 1)
    cv2.floodFill(ff, None, (0, 0), 1)
    r = r | (1 - ff[1:-1, 1:-1])
    out = np.zeros((h, w), bool)
    out[by0:by1, bx0:bx1] = r > 0
    return out


def poly(c, sid, J):
    """the layer's alpha from hand polygons snapped by GrabCut (json.polys, json.band), RGB from the edit, a 1 px feather;
    the shadow kept only within json.r px of the new alpha and (json.below) under its top json.below share."""
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    S = cv2.imread(os.path.join(d, 'shadow.png'), cv2.IMREAD_UNCHANGED).astype(np.float32)
    E = edit_full(c, sid)
    m = np.zeros(E.shape[:2], bool)
    for pg in J['polys']:
        m |= snap(E, pg, J.get('band', 6))
    if J.get('green'):            # a filler sprig: its green pixels (a* below json.green.a_max) inside json.green.box
        gx0, gy0, gx1, gy1 = J['green']['box']
        lb_ = W.lab(E)
        U = W.under_of(c, sid)
        dE = np.linalg.norm(lb_ - W.lab(U), axis=2)
        g_ = np.zeros(m.shape, bool)
        g_[gy0:gy1, gx0:gx1] = (lb_[gy0:gy1, gx0:gx1, 1] < J['green']['a_max']) & (dE[gy0:gy1, gx0:gx1] > 6)
        g_ = cv2.morphologyEx(g_.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
        m |= g_
    m8 = m.astype(np.uint8)
    a = cv2.GaussianBlur(m8.astype(np.float32), (0, 0), J.get('feather', 1.0))
    a = np.where(m, np.maximum(a, 0.5), a)
    a[~cv2.dilate(m8, np.ones((5, 5), np.uint8)).astype(bool)] = 0
    a = np.where(cv2.erode(m8, np.ones((3, 3), np.uint8)) > 0, 1.0, a)
    old_a = L[..., 3].astype(np.float32) / 255
    for x0, y0, x1, y1 in J.get('union_cut_boxes', []):   # thin parts (reeds) kept from the cut inside these boxes
        a[y0:y1, x0:x1] = np.maximum(a[y0:y1, x0:x1], old_a[y0:y1, x0:x1])
        m[y0:y1, x0:x1] |= old_a[y0:y1, x0:x1] > 0.5
    m8 = m.astype(np.uint8)
    L[..., :3] = E
    core = cv2.erode(m8, np.ones((3, 3), np.uint8))
    if core.any():   # edge pixels take the nearest core colour (no background carried in the soft edge)
        _, li = cv2.distanceTransformWithLabels(1 - core, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        ys, xs = np.nonzero(core)
        tab = np.zeros((li.max() + 1, 3), np.uint8)
        tab[li[ys, xs]] = E[ys, xs]
        edge = (a > 0) & (core == 0)
        L[..., :3][edge] = tab[li[edge]]
    L[..., 3] = (a * 255 + 0.5).astype(np.uint8)
    dist = cv2.distanceTransform(1 - m8, cv2.DIST_L2, 5)
    fade = np.clip(1 - (dist - J.get('r', 25)) / max(J.get('r', 25) * 0.5, 1), 0, 1)
    if J.get('below') is not None:
        ys = np.nonzero(m.any(1))[0]
        y0_, hh = ys.min(), ys.max() - ys.min()
        yy = np.arange(fade.shape[0], dtype=np.float32)[:, None]
        ramp = np.clip((yy - (y0_ + J['below'] * hh)) / max(0.25 * hh, 1), 0, 1)   # a soft top, no hard line
        fade = fade * ramp
    D = (255 - S) * fade
    if J.get('soften'):          # no box edge where the cut zone ended
        D = cv2.GaussianBlur(D, (0, 0), J['soften'])
    S = 255 - D
    S[m] = 255
    S = np.clip(S + 0.5, 0, 255).astype(np.uint8)
    S[S > 251] = 255
    cv2.imwrite(os.path.join(d, 'layer.png'), L)
    cv2.imwrite(os.path.join(d, 'shadow.png'), S)
    cv2.imwrite(os.path.join(d, 'layer.cut.png'), L)
    cv2.imwrite(os.path.join(d, 'shadow.cut.png'), S)
    ys, xs = np.nonzero(a > 0.5)
    record(d, dict(fix='poly', opts=J, alpha_px=int((a > 0).sum()), bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]))
    cj = os.path.join(d, 'cut.json')
    if os.path.exists(cj):
        r = json.load(open(cj))
        r.update(alpha_px=int((a > 0).sum()), alpha_255_px=int((a >= 0.999).sum()), shadow_px=int((S < 255).sum()),
                 bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], post130='poly')
        json.dump(r, open(cj, 'w'), indent=1)
    print(sid, 'poly alpha', int((a > 0).sum()), 'bbox', [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())])


def shadow_near(c, sid, J):
    """inside json.boxes the shadow stays only within json.r px of the layer's alpha (the edit's ceiling smudges go)."""
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    S = cv2.imread(os.path.join(d, 'shadow.png'), cv2.IMREAD_UNCHANGED).astype(np.float32)
    dist = cv2.distanceTransform((L[..., 3] < 128).astype(np.uint8), cv2.DIST_L2, 5)
    fade = np.clip(1 - (dist - J['r']) / max(J['r'], 1), 0, 1)
    n = 0
    for x0, y0, x1, y1 in J['boxes']:
        sub = S[y0:y1, x0:x1]
        new = 255 - (255 - sub) * fade[y0:y1, x0:x1]
        n += int(((sub < 255) & (new >= 254.5)).sum())
        S[y0:y1, x0:x1] = new
    S = np.clip(S + 0.5, 0, 255).astype(np.uint8)
    S[S > 251] = 255
    cv2.imwrite(os.path.join(d, 'shadow.png'), S)
    cv2.imwrite(os.path.join(d, 'shadow.cut.png'), S)
    record(d, dict(fix='shadow_near', opts=J, cleared_px=n))
    print(sid, 'shadow_near cleared', n)


def hole(c, sid, J):
    """the open middle of a ring the cut's hole fill closed: alpha 0 inside json.circle [cx, cy, r] above json.y_max,
    except json.keep_boxes (the bracket); 0.8 px feather on the new inner edge"""
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    h_ = np.zeros(L.shape[:2], np.uint8)
    cx, cy, r = J['circle']
    cv2.circle(h_, (int(cx), int(cy)), int(r), 1, -1)
    h_[int(J['y_max']):, :] = 0
    for x0, y0, x1, y1 in J.get('keep_boxes', []):
        h_[y0:y1, x0:x1] = 0
    if J.get('dark_L'):          # keep the dark metal (the ring, the bracket): only the lighter wall pixels open
        lE = W.lab(edit_full(c, sid))[..., 0]
        dk = cv2.dilate((lE < J['dark_L']).astype(np.uint8), np.ones((3, 3), np.uint8))
        h_ = h_ & (1 - dk)
        h_ = cv2.morphologyEx(h_, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    k = 1 - cv2.GaussianBlur(h_.astype(np.float32), (0, 0), 0.8)
    k = np.where(h_ > 0, 0, k)
    near = cv2.dilate(h_, np.ones((5, 5), np.uint8)) > 0
    a = L[..., 3].astype(np.float32)
    a[near] = a[near] * k[near]
    L[..., 3] = (a + 0.5).astype(np.uint8)
    if J.get('specks'):          # small leftover bits inside the ring (not joined to the ring) go too
        circ = np.zeros(L.shape[:2], np.uint8)
        cv2.circle(circ, (int(cx), int(cy)), int(r), 1, -1)
        n_, lb_, st_, _ = cv2.connectedComponentsWithStats((L[..., 3] > 0).astype(np.uint8), connectivity=8)
        for i in range(1, n_):
            if st_[i, cv2.CC_STAT_AREA] < J['specks']:
                L[..., 3][(lb_ == i) & (circ > 0)] = 0
    cv2.imwrite(os.path.join(d, 'layer.png'), L)
    cv2.imwrite(os.path.join(d, 'layer.cut.png'), L)
    record(d, dict(fix='hole', opts=J, px=int(h_.sum())))
    print(sid, 'hole', int(h_.sum()))


def shadow_blur(c, sid, J):
    """the shadow's darkness blurred by json.sigma (no hard edge where a fix or the zone cut it), never over the alpha core"""
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    S = cv2.imread(os.path.join(d, 'shadow.png'), cv2.IMREAD_UNCHANGED).astype(np.float32)
    D = cv2.GaussianBlur(255 - S, (0, 0), J['sigma'])
    S = np.clip(255 - D + 0.5, 0, 255).astype(np.uint8)
    S[S > 251] = 255
    cv2.imwrite(os.path.join(d, 'shadow.png'), S)
    cv2.imwrite(os.path.join(d, 'shadow.cut.png'), S)
    record(d, dict(fix='shadow_blur', opts=J))
    print(sid, 'shadow_blur', J['sigma'])


def copy_from(c, sid, J):
    """the layer and shadow inside json.boxes (minus json.minus) copied from another step (json.step): the default's
    black track kept on every curtain option, so the hardware does not change with the curtain"""
    d = W.sdir(c, sid)
    ds = W.sdir(c, J['step'])
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    S = cv2.imread(os.path.join(d, 'shadow.png'), cv2.IMREAD_UNCHANGED)
    L2 = cv2.imread(os.path.join(ds, 'layer.png'), cv2.IMREAD_UNCHANGED)
    S2 = cv2.imread(os.path.join(ds, 'shadow.png'), cv2.IMREAD_UNCHANGED)
    m = np.zeros(L.shape[:2], bool)
    for x0, y0, x1, y1 in J['boxes']:
        m[y0:y1, x0:x1] = True
    for x0, y0, x1, y1 in J.get('minus', []):
        m[y0:y1, x0:x1] = False
    L[m] = L2[m]
    S[m] = S2[m]
    cv2.imwrite(os.path.join(d, 'layer.png'), L)
    cv2.imwrite(os.path.join(d, 'shadow.png'), S)
    cv2.imwrite(os.path.join(d, 'layer.cut.png'), L)
    cv2.imwrite(os.path.join(d, 'shadow.cut.png'), S)
    record(d, dict(fix='copy_from', opts=J, px=int(m.sum())))
    print(sid, 'copy_from', J['step'], int(m.sum()))


def lab_shift(c, sid, J):
    """a measured colour correction on the layer's fabric: json.db (b*) and json.da (a*) added where alpha > 0, inside
    json.box when given (the track kept); from the room/still shift of the default (record the measurement in json.why)"""
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    m = L[..., 3] > 0
    if J.get('box'):
        x0, y0, x1, y1 = J['box']
        bm = np.zeros(m.shape, bool)
        bm[y0:y1, x0:x1] = True
        m &= bm
    lab = cv2.cvtColor(L[..., :3], cv2.COLOR_BGR2LAB).astype(np.float32)
    lab[..., 1][m] += J.get('da', 0)
    lab[..., 2][m] += J.get('db', 0)
    L[..., :3] = cv2.cvtColor(np.clip(lab + 0.5, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
    cv2.imwrite(os.path.join(d, 'layer.png'), L)
    cv2.imwrite(os.path.join(d, 'layer.cut.png'), L)
    record(d, dict(fix='lab_shift', opts=J, px=int(m.sum())))
    print(sid, 'lab_shift', J)


def shift(c, sid, J):
    """the whole layer and its shadow moved by json.dx, json.dy (canvas px): a small object the edit put where a fixed
    piece hides it, moved to its slot position (recorded with json.why)"""
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    S = cv2.imread(os.path.join(d, 'shadow.png'), cv2.IMREAD_UNCHANGED)
    M = np.float32([[1, 0, J['dx']], [0, 1, J['dy']]])
    h, w = L.shape[:2]
    L = cv2.warpAffine(L, M, (w, h), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))
    S = cv2.warpAffine(S, M, (w, h), flags=cv2.INTER_LINEAR, borderValue=255)
    for f, im in (('layer', L), ('shadow', S)):
        cv2.imwrite(os.path.join(d, f + '.png'), im)
        cv2.imwrite(os.path.join(d, f + '.cut.png'), im)
    ys, xs = np.nonzero(L[..., 3] > 127)
    cj = os.path.join(d, 'cut.json')
    r = json.load(open(cj))
    r.update(bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], post130_shift=[J['dx'], J['dy']])
    json.dump(r, open(cj, 'w'), indent=1)
    record(d, dict(fix='shift', opts=J))
    print(sid, 'shift', J['dx'], J['dy'])


def inpaint(c, sid, J):
    """a ghost the edit left inside a layer (an object since moved or dropped): json.boxes inpainted (TELEA r 9) from the
    layer's own surroundings, alpha kept"""
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    m = np.zeros(L.shape[:2], np.uint8)
    for x0, y0, x1, y1 in J['boxes']:
        m[y0:y1, x0:x1] = 1
    if J.get('dx'):              # room-wheel 4 'fill': the same rows json.dx px to the side (texture kept, no smear)
        dx = int(J['dx'])
        for x0, y0, x1, y1 in J['boxes']:
            L[y0:y1, x0:x1] = L[y0:y1, x0 + dx:x1 + dx]
        cv2.imwrite(os.path.join(d, 'layer.png'), L)
        cv2.imwrite(os.path.join(d, 'layer.cut.png'), L)
        record(d, dict(fix='inpaint', opts=J, px=int(m.sum())))
        print(sid, 'fill dx', dx, int(m.sum()))
        return
    m &= (L[..., 3] > 0).astype(np.uint8)
    L[..., :3] = cv2.inpaint(np.ascontiguousarray(L[..., :3]), m, 9, cv2.INPAINT_TELEA)
    cv2.imwrite(os.path.join(d, 'layer.png'), L)
    cv2.imwrite(os.path.join(d, 'layer.cut.png'), L)
    record(d, dict(fix='inpaint', opts=J, px=int(m.sum())))
    print(sid, 'inpaint', int(m.sum()))


def scale_about(c, sid, J):
    """room-wheel 4 size against the card: the layer and its shadow scaled by json.s about json.anchor (a hanging lamp's
    ceiling mount, so the mount stays on the ceiling); 0.45 px blur on a downscale; recorded with the card size and the
    measured px/cm in json.why"""
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED).astype(np.float32)
    S = cv2.imread(os.path.join(d, 'shadow.png'), cv2.IMREAD_UNCHANGED).astype(np.float32)
    s_, (ax, ay) = float(J['s']), J['anchor']
    M = np.float32([[s_, 0, ax - s_ * ax], [0, s_, ay - s_ * ay]])
    h, w = L.shape[:2]
    a = L[..., 3:4] / 255.0
    pm = np.dstack([L[..., :3] * a, a])
    wp = cv2.warpAffine(pm, M, (w, h), flags=cv2.INTER_AREA, borderValue=0)
    if s_ < 1:
        wp = cv2.GaussianBlur(wp, (0, 0), 0.45)
    wa = np.clip(wp[..., 3], 0, 1)
    rgb = wp[..., :3] / np.maximum(wa, 1e-4)[..., None]
    out = np.dstack([np.clip(rgb + 0.5, 0, 255), wa * 255 + 0.5]).astype(np.uint8)
    D = cv2.warpAffine(255 - S, M, (w, h), flags=cv2.INTER_AREA, borderValue=0)
    S2 = np.clip(255 - D + 0.5, 0, 255).astype(np.uint8)
    S2[S2 > 251] = 255
    for f, im in (('layer', out), ('shadow', S2)):
        cv2.imwrite(os.path.join(d, f + '.png'), im)
        cv2.imwrite(os.path.join(d, f + '.cut.png'), im)
    ys, xs = np.nonzero(out[..., 3] > 127)
    cj = os.path.join(d, 'cut.json')
    r = json.load(open(cj))
    r.update(bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], alpha_px=int((out[..., 3] > 0).sum()), post130_scale=s_)
    json.dump(r, open(cj, 'w'), indent=1)
    record(d, dict(fix='scale_about', opts=J))
    print(sid, 'scale_about', s_, r['bbox_px'])


FIX = {}


def redo(c, sid):
    """re-cut the step (wheel_fb128.cut) and replay its cfg 'post130' list in order: the layer from the cfg alone"""
    d = W.sdir(c, sid)
    if os.path.exists(os.path.join(d, 'post130.json')):
        os.remove(os.path.join(d, 'post130.json'))
    W.cut(c, sid)
    for name, J in c['steps'][sid].get('post130', []):
        FIX[name](c, sid, J)


if __name__ == '__main__':
    FIX.update({'add_dark': add_dark, 'drop_box': drop_box, 'keep_light': keep_light, 'hem': hem, 'hem_poly': hem_poly, 'poly': poly, 'shadow_near': shadow_near, 'hole': hole, 'shadow_blur': shadow_blur, 'copy_from': copy_from, 'lab_shift': lab_shift, 'shift': shift, 'inpaint': inpaint, 'scale_about': scale_about})
    if sys.argv[1] == 'redo':
        c = W.load_cfg(sys.argv[2])
        for sid in sys.argv[3].split(','):
            redo(c, sid)
        raise SystemExit(0)
    cmd, cfgp, sid = sys.argv[1:4]
    J = json.loads(sys.argv[4])
    c = W.load_cfg(cfgp)
    {'add_dark': add_dark, 'drop_box': drop_box, 'keep_light': keep_light, 'hem': hem, 'hem_poly': hem_poly, 'poly': poly, 'shadow_near': shadow_near}[cmd](c, sid, J)
