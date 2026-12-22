"""fix_mc2.py: FB130 modern-country master, round 2 part B: the QA fix list (status/qa/fb130-mc-master-qa.json fix_list.code_0usd)
in code ($0), replayable. Each listed step starts from <step>/qa1/ (the files QA saw, saved before any change) and its
scripts/render/fb130_mc/post_r2.json list is applied in order (fix130/fix131 registry plus the fixes below); where a list ends
with 'finish' the finish pass is re-run on the fixed layer. Records go to <step>/post130.json (appended).

  col_trim      per column of json.box (x0, y0, x1, y1): mode 'last_dark' = the lowest row whose L* (blur json.blur) < json.dark_L
                with alpha > 127 (the crease / shadow line under a band's ruffle or fold); mode 'chroma_run' = the end of the first
                run of rows from the top of the alpha whose b* >= json.b_min and L* >= json.l_min (gaps <= json.gap px). The edge row per column is
                median-filtered over json.med columns; below edge + json.margin the alpha goes to 0 (one half-alpha row);
                columns without an edge are left as they are. json.shadow_clear clears the shadow there too.
  row_trim      the same along rows (json.side 'left': the leftmost dark pixel, the alpha left of it goes)
  alpha_holes   interior holes of the alpha (components of alpha <= 127 enclosed by alpha > 127, json.min_px..json.max_px, inside
                json.box) filled: alpha 255, colour the nearest opaque pixel, 1 px blur; the shadow there cleared
  restore_edit  inside json.polys the colour comes from the step's registered edit, mapped to the finished layer by a per-channel
                gain measured in a json.ring px ring of opaque layer pixels round the polys; alpha 255 (json.feather px edge)
  opaque_poly   inside json.polys (eroded 1 px) the alpha becomes 255 where it was > 0 (the colour is kept: straight alpha)
  mirror_poly   a round piece's bitten side rebuilt from its own mirror about its axis (see the function)
  seam_xfade    a code seam on the surface under the option (the d-tray mirror_fill edge): the stack under the slot is
                crossfaded across json.x_seam .. x_seam + json.band from its mirror about json.axis to itself (smoothstep), in
                rows json.y0..json.y1 where json.surface_step's alpha is 255 and the layer's own alpha < 255; those pixels go
                into the option layer (alpha 255; colour x the option's own shadow), so the seam does not show without the
                default dish. The default rows are not touched.
  finish        the FB128 finish pass re-run on the fixed layer (SHARP / GRAIN / BLACK back into the pasted bounds)
  fill_default  (json.exposed: only where the upper steps' alpha dropped from qa1 by more than 8, i.e. what their trim opened)
                a bedding option filled from the default bedding where it is missing or wrong: H = (json.polys, feathered
                json.feather px across their edge: the option's own pixels fade into the fill) or (the old
                support of json.upper steps (qa1 alpha > 0), dilated json.grow px, where the option alpha < 0.98), inside the
                default's alpha; colour = the default's pixels x a local per-channel gain (normalised convolution sigma 35 px,
                fallback 120 px) from the pixels where both are opaque (the g1fix method, fb128_r3/g1fix.py); alpha max
usage: HD_SCRATCH=... python3 fix_mc2.py r2 <MB0|MB1> <step,...>   |   one <MB0|MB1> <step> <fix> '<json>'
"""
from __future__ import annotations

import json
import os
import shutil
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
for sub in ('fb130', 'fb130_r2', 'fb130_r3'):
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), sub))
import wheel_fb128 as W  # noqa: E402
import post130 as P  # noqa: E402
import fix130 as F0  # noqa: E402
import fix131 as F1  # noqa: E402
import wheel_fb128_finish as FN  # noqa: E402

LIST = os.path.join(HERE, 'post_r2.json')


def cfg_of(fr):
    return W.load_cfg(os.path.join(W.SCR, 'fb130/master-mc', fr, 'cfg.json'))


def _done(d, L, S, name, J, **info):
    F0._save(d, L, S, True)
    F0._upd_cut(d, L, S)
    P.record(d, dict(fix=name, opts=J, **info))
    print(os.path.basename(d), name, info)


def _cut_along(a, S, edges, axis_cols, margin, shadow_clear, side):
    n = 0
    for i, e in edges:
        if e is None:
            continue
        e = int(e) + margin
        if axis_cols:
            if side == 'below':
                n += int((a[e + 1:, i] > 0).sum())
                a[e + 1:, i] = 0
                a[e, i] = a[e, i] // 2
                if shadow_clear:
                    S[e + 1:, i] = 255
        else:
            n += int((a[i, :e] > 0).sum())
            a[i, :e] = 0
            a[i, e] = a[i, e] // 2
            if shadow_clear:
                S[i, :e] = 255
    return n


def _smooth(vals, med):
    idx = [k for k, v in enumerate(vals) if v is not None]
    if not idx or med <= 1:
        return vals
    v = np.array([vals[k] for k in idx], np.float32)
    h = med // 2
    out = list(vals)
    for j, k in enumerate(idx):
        out[k] = float(np.median(v[max(0, j - h):j + h + 1]))
    return out


def col_trim(c, sid, J, cut=True):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    x0, y0, x1, y1 = J['box']
    lab = W.lab(cv2.GaussianBlur(np.ascontiguousarray(L[..., :3]), (0, 0), J.get('blur', 1.0)))
    a = L[..., 3]
    edges = []
    for x in range(x0, x1):
        col = a[y0:y1, x] > 127
        if J.get('mode', 'last_dark') == 'last_dark':
            hit = np.nonzero(col & (lab[y0:y1, x, 0] < J['dark_L']))[0]
            edges.append(y0 + int(hit.max()) if len(hit) else None)
        else:
            ys = np.nonzero(col)[0]
            if not len(ys):
                edges.append(None)
                continue
            ok = col & (lab[y0:y1, x, 2] >= J['b_min']) & (lab[y0:y1, x, 0] >= J.get('l_min', 0))
            y, last, gap = int(ys.min()), None, 0
            while y < y1 - y0:
                if ok[y]:
                    last, gap = y, 0
                elif last is not None:
                    gap += 1
                    if gap > J.get('gap', 3):
                        break
                y += 1
            edges.append(y0 + last if last is not None else None)
    edges = _smooth(edges, J.get('med', 5))
    A = a.copy()
    n = _cut_along(A, S, [(x0 + k, e) for k, e in enumerate(edges)], True, J.get('margin', 2), J.get('shadow_clear', False), 'below')
    L[..., 3] = A
    _done(d, L, S, 'col_trim', J, dropped_px=n, cols=sum(e is not None for e in edges))


def row_trim(c, sid, J, cut=True):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    x0, y0, x1, y1 = J['box']
    lab = W.lab(cv2.GaussianBlur(np.ascontiguousarray(L[..., :3]), (0, 0), J.get('blur', 1.0)))
    a = L[..., 3]
    edges = []
    for y in range(y0, y1):
        hit = np.nonzero((a[y, x0:x1] > 127) & (lab[y, x0:x1, 0] < J['dark_L']))[0]
        edges.append(x0 + int(hit.min()) if len(hit) else None)
    edges = _smooth(edges, J.get('med', 5))
    A = a.copy()
    n = _cut_along(A, S, [(y0 + k, e) for k, e in enumerate(edges)], False, -J.get('margin', 2), J.get('shadow_clear', False), 'left')
    L[..., 3] = A
    _done(d, L, S, 'row_trim', J, dropped_px=n, rows=sum(e is not None for e in edges))


def alpha_holes(c, sid, J, cut=True):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    x0, y0, x1, y1 = J['box']
    A = (L[..., 3] > 127).astype(np.uint8)
    sub = 1 - A[y0:y1, x0:x1]
    n_, lb, st, _ = cv2.connectedComponentsWithStats(sub, connectivity=4)
    H = np.zeros(A.shape, np.uint8)
    holes = []
    h, w = sub.shape
    for i in range(1, n_):
        bx, by, bw, bh, ar = st[i]
        if bx == 0 or by == 0 or bx + bw >= w or by + bh >= h:
            continue
        if J.get('min_px', 8) <= ar <= J.get('max_px', 400):
            H[y0:y1, x0:x1][lb == i] = 1
            holes.append(int(ar))
    core = ((L[..., 3] == 255) & (H == 0)).astype(np.uint8)
    _, li = cv2.distanceTransformWithLabels(1 - core, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(core)
    tab = np.zeros((li.max() + 1, 3), np.uint8)
    tab[li[ys, xs]] = L[..., :3][ys, xs]
    fill = cv2.GaussianBlur(tab[li], (0, 0), 1.0)
    Hg = cv2.dilate(H, np.ones((3, 3), np.uint8)) > 0
    sel = Hg & (L[..., 3] < 255)
    L[..., :3][sel] = fill[sel]
    L[..., 3][sel] = 255
    S[sel] = 255
    _done(d, L, S, 'alpha_holes', J, holes_px=holes, filled_px=int(sel.sum()))


def restore_edit(c, sid, J, cut=True):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    E = P.edit_full(c, sid).astype(np.float32)
    m = np.zeros(L.shape[:2], np.uint8)
    for pg in J['polys']:
        cv2.fillPoly(m, [np.int32(pg)], 1)
    ring = (cv2.dilate(m, np.ones((2 * J.get('ring', 12) + 1,) * 2, np.uint8)) > 0) & (m == 0) & (L[..., 3] == 255)
    g = (L[..., :3][ring].astype(np.float32).mean(0) + 1) / (E[ring].mean(0) + 1)
    col = np.clip(E * g + 0.5, 0, 255).astype(np.uint8)
    k = cv2.GaussianBlur(m.astype(np.float32), (0, 0), J.get('feather', 0.7))
    k = np.where(m > 0, 1.0, k)
    a = L[..., 3].astype(np.float32) / 255
    na = np.maximum(a, k)
    newpx = (na > a + 1e-3)
    mix = np.where(m > 0, 1.0, np.where(newpx, (na - a) / np.maximum(na, 1e-4), 0.0))[..., None]
    L[..., :3] = np.clip(L[..., :3] * (1 - mix) + col * mix + 0.5, 0, 255).astype(np.uint8)
    L[..., 3] = np.clip(na * 255 + 0.5, 0, 255).astype(np.uint8)
    if J.get('hem_shade'):       # the hem's underside a little darker over its last rows (a hanging edge, not a cut)
        rows, f = J['hem_shade']
        x_min, x_max, y_hem = J['hem_x'][0], J['hem_x'][1], J['hem_y']
        for t in range(rows):
            y = y_hem - t
            s = 1 - (1 - f) * (1 - t / rows)
            L[y, x_min:x_max, :3] = np.clip(L[y, x_min:x_max, :3] * s + 0.5, 0, 255).astype(np.uint8)
    S[m > 0] = 255
    _done(d, L, S, 'restore_edit', J, px=int(m.sum()), gain=np.round(g, 3).tolist())


def opaque_poly(c, sid, J, cut=True):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    m = np.zeros(L.shape[:2], np.uint8)
    for pg in J['polys']:
        cv2.fillPoly(m, [np.int32(pg)], 1)
    m = cv2.erode(m, np.ones((3, 3), np.uint8)) > 0
    sel = m & (L[..., 3] > 0) & (L[..., 3] < 255)
    L[..., 3][sel] = 255
    _done(d, L, S, 'opaque_poly', J, px=int(sel.sum()))


def mirror_poly(c, sid, J, cut=True):
    """inside json.polys (a round piece's outline, eroded 1 px) the pixels that are not the piece (alpha < 250, or L* <
    json.not_L: the surface under it the cut carried) take the piece's own pixel mirrored about its axis json.axis (x' = 2 axis - x),
    where that pixel is opaque and the piece, scaled by json.shade (the side away from the window is darker); alpha 255,
    a json.feather px edge (0.7)"""
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    m = np.zeros(L.shape[:2], np.uint8)
    for pg in J['polys']:
        cv2.fillPoly(m, [np.int32(pg)], 1)
    m = cv2.erode(m, np.ones((3, 3), np.uint8))
    if J.get('box'):             # only the bitten part (json.box), not the piece's own dark inner wall
        x0, y0, x1, y1 = J['box']
        bm = np.zeros(m.shape, np.uint8)
        bm[y0:y1, x0:x1] = 1
        m &= bm
    lab = W.lab(np.ascontiguousarray(L[..., :3]))
    ax = float(J['axis'])
    n = 0
    src = L.copy()
    for y, x in zip(*np.nonzero(m)):
        if src[y, x, 3] >= 250 and lab[y, x, 0] >= J['not_L']:
            continue
        mx = int(round(2 * ax - x))
        if src[y, mx, 3] < 250 or lab[y, mx, 0] < J['not_L']:
            continue
        L[y, x, :3] = np.clip(src[y, mx, :3].astype(np.float32) * J.get('shade', 1.0) + 0.5, 0, 255).astype(np.uint8)
        L[y, x, 3] = 255
        S[y, x] = 255
        n += 1
    _done(d, L, S, 'mirror_poly', J, px=n)


def seam_xfade(c, sid, J, cut=True):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    U = W.under_of(c, J['under_of']).astype(np.float32)
    Ls = cv2.imread(os.path.join(W.sdir(c, J['surface_step']), 'layer.png'), cv2.IMREAD_UNCHANGED)
    xs, B, ax = J['x_seam'], J['band'], float(J['axis'])
    n = 0
    for y in range(J['y0'], J['y1']):
        for x in range(xs - J.get('pre', 0), xs + B):
            if Ls[y, x, 3] < 255 or L[y, x, 3] == 255:
                continue
            mx = int(round(2 * ax - x))
            t = min(max((x - xs) / float(B), 0.0), 1.0)
            w = t * t * (3 - 2 * t)
            v = U[y, mx] * (1 - w) + U[y, x] * w if x >= xs else U[y, x]
            v = v * (S[y, x] / 255.0)
            a = L[y, x, 3] / 255.0
            out = L[y, x, :3].astype(np.float32) * a + v * (1 - a)    # the option's own semi-transparent rim kept over it
            L[y, x, :3] = np.clip(out + 0.5, 0, 255).astype(np.uint8)
            L[y, x, 3] = 255
            n += 1
    _done(d, L, S, 'seam_xfade', J, px=n)


def fill_default(c, sid, J, cut=True):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    Ld = cv2.imread(os.path.join(W.sdir(c, J['default']), 'layer.png'), cv2.IMREAD_UNCHANGED)
    Sd = cv2.imread(os.path.join(W.sdir(c, J['default']), 'shadow.png'), cv2.IMREAD_UNCHANGED)
    ao = L[..., 3].astype(np.float32) / 255
    ad = Ld[..., 3].astype(np.float32) / 255
    H = np.zeros(ao.shape, bool)
    for k in J.get('upper', []):
        q = cv2.imread(os.path.join(W.sdir(c, k), 'qa1', 'layer.png'), cv2.IMREAD_UNCHANGED)[..., 3] > 0
        if J.get('exposed'):     # only what the upper step's round-2 trim opened: its old support minus its new opaque core
            qa = cv2.imread(os.path.join(W.sdir(c, k), 'qa1', 'layer.png'), cv2.IMREAD_UNCHANGED)[..., 3].astype(int)
            q &= cv2.imread(os.path.join(W.sdir(c, k), 'layer.png'), cv2.IMREAD_UNCHANGED)[..., 3].astype(int) < qa - 8
        g = int(J.get('grow', 7))
        q = cv2.dilate(q.astype(np.uint8), np.ones((2 * g + 1,) * 2, np.uint8)) > 0
        H |= q & (ao < 0.98)
    P_ = np.zeros(ao.shape, np.uint8)
    for pg in J.get('polys', []):
        cv2.fillPoly(P_, [np.int32(pg)], 1)
    wf = np.clip(cv2.GaussianBlur(P_.astype(np.float32), (0, 0), J['feather']), 0, 1) if J.get('feather') else P_.astype(np.float32)
    wf = np.where(P_ > 0, np.maximum(wf, 0.5 if J.get('feather') else 1.0), wf)
    if J.get('feather'):         # inside the polys the weight rises from 0.5 at the edge to 1 (feather px), outside it falls to 0
        inner = cv2.distanceTransform(P_, cv2.DIST_L2, 5)
        wf = np.where(P_ > 0, np.clip(0.5 + inner / (2 * J['feather']), 0, 1), wf)
    H |= wf > 0.01
    if J.get('box'):
        x0, y0, x1, y1 = J['box']
        bm = np.zeros(H.shape, bool)
        bm[y0:y1, x0:x1] = True
        H &= bm
    H &= ad > 0
    both = ((ao > 0.98) & (ad > 0.98) & (wf < 0.01)).astype(np.float32)
    Do = Ld[..., :3].astype(np.float32) + 1
    Oo = L[..., :3].astype(np.float32) + 1

    def gain_at(sig):
        return np.dstack([cv2.GaussianBlur(Oo[..., i] * both, (0, 0), sig) /
                          np.maximum(cv2.GaussianBlur(Do[..., i] * both, (0, 0), sig), 1e-3) for i in range(3)]), \
            cv2.GaussianBlur(both, (0, 0), sig)
    g1, w1 = gain_at(J.get('sigma', 35))
    g2, w2 = gain_at(120)
    t_ = np.clip((w1 - 0.005) / 0.03, 0, 1)[..., None]
    gm = g1 * t_ + g2 * (1 - t_)
    fill = np.clip(Do * gm - 1, 0, 255)
    if J.get('blur'):            # the default's finish grain is coarser than the option's: a light blur on the fill only
        fill = cv2.GaussianBlur(fill.astype(np.float32), (0, 0), J['blur'])
    forced = wf > 0.01
    ao_eff = ao * (1 - wf)
    na = np.where(H, np.maximum(ao_eff, ad), ao)
    rgb = np.where(H[..., None], (L[..., :3] * ao_eff[..., None] + fill * (na - ao_eff)[..., None]) / np.maximum(na, 1e-4)[..., None],
                   L[..., :3])
    L[..., :3] = np.clip(rgb + 0.5, 0, 255).astype(np.uint8)
    L[..., 3] = np.clip(na * 255 + 0.5, 0, 255).astype(np.uint8)
    S = np.where(H, np.minimum(S, Sd), S).astype(np.uint8) if J.get('shadow_from_default', True) else S
    _done(d, L, S, 'fill_default', J, filled_px=int(H.sum()), forced_px=int(forced.sum()))


def finish(c, sid, J, cut=True):
    """the FB128 finish pass (wheel_fb128_finish.finish_step: BLACK toe, SHARP and GRAIN into the pasted bounds, measured in the
    step's stack) on the fixed layer: the fixes above write layer.cut.png, so the pass starts from the fixed cut"""
    if J.get('band_sharp'):      # the pass's own SHARP target band for this step (in memory only; the cfg is not changed)
        c['steps'][sid]['band_sharp'] = J['band_sharp']
    FN.finish_step(c, sid)
    d = W.sdir(c, sid)
    P.record(d, dict(fix='finish', opts=J, finish=json.load(open(os.path.join(d, 'finish.json'))) if os.path.exists(os.path.join(d, 'finish.json')) else None))
    print(sid, 'finish')


NEW = {'finish': finish, 'col_trim': col_trim, 'row_trim': row_trim, 'alpha_holes': alpha_holes, 'restore_edit': restore_edit,
       'opaque_poly': opaque_poly, 'mirror_poly': mirror_poly, 'seam_xfade': seam_xfade, 'fill_default': fill_default}


def replay_r2(c, fr, sid):
    d = W.sdir(c, sid)
    q = os.path.join(d, 'qa1')
    for fn in os.listdir(q):
        if os.path.isfile(os.path.join(q, fn)):
            shutil.copy2(os.path.join(q, fn), os.path.join(d, fn))
    for name, J in json.load(open(LIST))[fr][sid]:
        F0.REG[name](c, sid, J)


def main():
    F0.registry()
    F0.REG.update(F1.NEW)
    F0.REG.update(NEW)
    P.FIX.update(F0.REG)
    cmd, fr = sys.argv[1], sys.argv[2]
    c = cfg_of(fr)
    if cmd == 'r2':
        for sid in sys.argv[3].split(','):
            replay_r2(c, fr, sid)
    elif cmd == 'one':
        F0.REG[sys.argv[4]](c, sys.argv[3], json.loads(sys.argv[5]))


if __name__ == '__main__':
    main()
