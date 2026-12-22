"""post9.py: FB128 round 9, part B. Code-only fixes ($0, no calls), each waiting for re-QA, none published.

Every fix starts from <frame>/<step>/qa8/ (the layer, shadow and light as they stood before round 9, saved by `save` the
first time; d-pillowcases-r: = qa7/ = the published -r7 file). The result goes to <frame>/<step>/r9/ (a new scratch path):
the step's own files, which the published manifests and repocheck4 use, stay untouched. Record: r9/post9.json.

ops (usage: HD_SCRATCH=... python3 post9.py <op> [...]):
  vase    MB0 d-vase: the alpha hole on the shade side filled and the light strip right of it rebuilt (from the clean rows
          above / below at the same distance from the edge); outline smoothed (shrink only); the foot tapered on into the
          base (shrink only) and shaded with the body's own lateral profile (no flat grey block). Size h 0.93 not fixable
          in code: growing is not allowed (recorded).
  right0  MB0 d-right (floor lamp): the shade outline as two straight edges fitted on the clean rows (the chair-rail step
          at rows 565-597 closed, the ragged right edge removed) and its edge band / dark specks rebuilt from the shade's
          own column x row profile plus its own grain; the grey wall strip and stray bits carried beside the legs removed
          (wood-hue pixels only below the shade); the wall shadow's hard box edge above the basket rim (old shadow_minus
          box at y 1110) continued down to the basket rim, so the line is gone.
  mag     MB0 d-magazine: the rectangular notch in the basket's right edge (the sun patch showing through) filled from
          the felt rows above and below; the smear on the sunlit lower body rebuilt as a smooth sunlit tone plus the
          basket's own felt grain (relative high-pass cloned from the clean upper body).
  cand    MB0 d-candles: each holder re-cut as a clean, axis-symmetric silhouette (median-smoothed half-widths, shrink
          only) and its 2-px edge band recoloured from the nearest pixel 3-4 px inside (no light/dark dotted fringe).
  right1  MB1 d-right: the shade given form: white paper (the card's and our still's colour), a hot centre with fall-off
          to the rims, cylinder shading across, a vertical seam, darker top / bottom hems, its own grain kept; outline
          anti-aliased on sub-pixel straight edges, corners rounded (shrink only).
  pill    MB0 d-pillowcases-r (R8-1): the gap closed in alpha the way v-pillowcases-2r has it: the pinched inner ends of
          both pillows stretched toward the gap (a local x-remap of the last 80 px of each end, rows 772-892) so the gap
          is <= 30 px (2r: 16-32); the widest row (899) is not changed, so the card size stays 0.98 / 0.99; the gap
          shadow one vertical gradient (light at the top, darkest at the crease).
  save    <frame> <step>: copy layer/shadow/light to qa8/ (never overwrites).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys

import cv2
import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def d_of(frame, step):
    return os.path.join(W.SCR, 'fb128', frame, step)


def save(frame, step):
    d = d_of(frame, step)
    q = os.path.join(d, 'qa8')
    os.makedirs(q, exist_ok=True)
    for fn in ('layer.png', 'shadow.png', 'light.png'):
        s, t = os.path.join(d, fn), os.path.join(q, fn)
        if os.path.exists(s) and not os.path.exists(t):
            shutil.copy2(s, t)
    return q


def load(frame, step):
    q = save(frame, step)
    L = cv2.imread(os.path.join(q, 'layer.png'), -1)
    S = cv2.imread(os.path.join(q, 'shadow.png'), -1)
    return L, S


def write(frame, step, L, S, rec):
    d = d_of(frame, step)
    r = os.path.join(d, 'r9')
    os.makedirs(r, exist_ok=True)
    L0, S0 = load(frame, step)
    old = (L0[..., 3] > 0) | (S0 < 255)
    new = (L[..., 3] > 0) | (S < 255)
    rec = dict(step=step, frame=frame, src='qa8', tool='scripts/render/fb128_r9/post9.py', **rec)
    rec['region'] = dict(old_px=int(old.sum()), new_px=int(new.sum()), grown_outside_old_px=int((new & ~old).sum()),
                         alpha_px_before=int((L0[..., 3] > 0).sum()), alpha_px_after=int((L[..., 3] > 0).sum()),
                         rgb_or_alpha_px_changed=int((np.abs(L.astype(int) - L0.astype(int)).max(2) > 0).sum()),
                         shadow_px_changed=int((S != S0).sum()))
    cv2.imwrite(os.path.join(r, 'layer.png'), L)
    if os.path.exists(os.path.join(r, 'layer.pre.png')):
        os.remove(os.path.join(r, 'layer.pre.png'))          # settle9.py starts again from this new file
    cv2.imwrite(os.path.join(r, 'shadow.png'), S)
    lp = os.path.join(d, 'qa8', 'light.png')
    if os.path.exists(lp):
        shutil.copy2(lp, os.path.join(r, 'light.png'))
        rec['light'] = 'unchanged (copied from qa8)'
    rec['sha256'] = {fn: sha(os.path.join(r, fn)) for fn in ('layer.png', 'shadow.png')}
    json.dump(rec, open(os.path.join(r, 'post9.json'), 'w'), indent=1)
    print(step, json.dumps(rec['region']))


# ------------------------------------------------------------------ helpers
def to_lab(bgr):
    f = bgr.astype(np.float32) / 255.0
    return cv2.cvtColor(f, cv2.COLOR_BGR2LAB)          # L 0-100, a/b signed


def from_lab(lab):
    return np.clip(cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_LAB2BGR) * 255 + 0.5, 0, 255).astype(np.uint8)


def nblur(img, m, s):
    """normalised blur of img over the mask m (per channel)"""
    m = m.astype(np.float32)
    w = cv2.GaussianBlur(m, (0, 0), s) + 1e-6
    if img.ndim == 2:
        return cv2.GaussianBlur(img * m, (0, 0), s) / w
    return np.dstack([cv2.GaussianBlur(img[..., k] * m, (0, 0), s) / w for k in range(img.shape[2])])


def row_cov(x0, x1, n, off=0):
    """anti-aliased coverage of [x0, x1] (sub-pixel, pixel centres at i + 0.5) on n pixels starting at off"""
    xs = np.arange(n) + off + 0.5
    return np.clip(np.minimum(xs - x0 + 0.5, x1 - xs + 0.5), 0, 1)


def edge_band_recolour(L, a_new, band=3, src=(4, 6), sig=2.0):
    """pixels within `band` px inside the new edge take the mean colour of the pixels src[0]-src[1] px inside"""
    inside = a_new > 127
    dist = ndi.distance_transform_edt(inside)
    col = L[..., :3].astype(np.float32)
    srcm = (dist >= src[0]) & (dist <= src[1])
    if sig:
        fill = nblur(col, srcm, sig)
    else:                                                     # the nearest pixel at that depth, no blur (crisp)
        _, (iy, ix) = ndi.distance_transform_edt(~srcm, return_indices=True)
        fill = col[iy, ix]
    m = (dist > 0) & (dist <= band) | ((a_new > 0) & ~inside)
    out = L.copy()
    out[..., :3][m] = np.clip(fill[m] + 0.5, 0, 255).astype(np.uint8)
    return out, int(m.sum())


# ------------------------------------------------------------------ MB0 d-vase
def op_vase():
    fr, st = 'MB0', 'd-vase'
    L0, S = load(fr, st)
    L = L0.copy()
    BX = (520, 800, 720, 990)                               # work box (x0, y0, x1, y1)
    x0b, y0b, x1b, y1b = BX
    a = L[..., 3].astype(np.float32) / 255
    lab = to_lab(L[..., :3])
    work = np.zeros(a.shape, bool)                          # every pixel whose colour this op writes
    # 1. the open hole on the shade side (rows 902-945): the body run ends at the hole, a half-transparent strip
    #    (alpha 0.25-0.8) lies outside it; the edge there = the line between the clean edges of rows 901 and 946
    def edge_r(y):
        xs = np.nonzero(a[y, x0b:x1b] > 0.5)[0] + x0b
        return xs.max() + a[y, xs.max() + 1]
    yA, yB = 901, 946
    eA, eB = edge_r(yA), edge_r(yB)
    reb = np.zeros(a.shape, bool)
    hole_rows = []
    for y in range(yA + 1, yB):
        e = eA + (eB - eA) * (y - yA) / (yB - yA)
        run = np.nonzero(a[y, x0b:x1b] > 0.5)[0] + x0b
        body_end = run[0] + np.argmax(np.diff(np.r_[run, 10**6]) > 1)     # end of the first run from the left
        if e - body_end > 2:
            hole_rows.append(y)
            reb[y, int(body_end) - 1:int(np.ceil(e)) + 1] = True
            a[y, int(body_end):x1b] = row_cov(-1e9, e, x1b - int(body_end), int(body_end))
    # rebuild in (distance from the right edge, y) from the clean rows above and below, plus their grain
    Lb = cv2.GaussianBlur(lab, (0, 0), 1.0)
    hp = lab[..., 0] - cv2.GaussianBlur(lab[..., 0], (0, 0), 1.5)
    ya, yb = min(hole_rows) - 2, max(hole_rows) + 2
    ea, eb = edge_r(ya), edge_r(yb)
    for y in hole_rows:
        e = eA + (eB - eA) * (y - yA) / (yB - yA)
        t = (y - ya) / (yb - ya)
        for x in np.nonzero(reb[y])[0]:
            u = e - (x + 0.5)
            ca = Lb[ya, int(ea - u)]
            cb = Lb[yb, int(eb - u)]
            lab[y, x] = ca * (1 - t) + cb * t
            ys_ = ya - 1 - ((y - ya) % 16)
            lab[y, x, 0] += hp[ys_, int(edge_r(ys_) - u)]
    work |= reb
    # 2. outline: per-row sub-pixel edges, gaussian-smoothed along y (sigma 3), shrink only; 3. the foot tapers on
    rows = [y for y in range(y0b, y1b) if (a[y, x0b:x1b] > 0.5).any()]
    rr = np.array(rows)
    left = np.array([np.nonzero(a[y, x0b:x1b] > 0.5)[0].min() + x0b - a[y, np.nonzero(a[y, x0b:x1b] > 0.5)[0].min() + x0b - 1]
                     for y in rr])
    right = np.array([edge_r(y) for y in rr])
    # the shade side carries 4-6 px of the dark wall inside the alpha (L* ~50 against the vase's ~70-77) from row 876:
    # the edge moves in to the last pixel within 12 L* of the side's own tone (shrink only)
    choke = {}
    for i, y in enumerate(rr):
        if y < 876:
            continue
        e = int(np.floor(right[i])) - 1
        ref = np.median(lab[y, e - 22:e - 8, 0])
        k = 0
        while k < 8 and lab[y, e - k, 0] < ref - 12:
            k += 1
        if k:
            right[i] = min(right[i], e - k + 1.0)
            choke[int(y)] = k
    below_neck = rr >= 826                                  # the neck / mouth step keeps sigma 3; the body sigma 5
    lsm = np.where(below_neck, ndi.gaussian_filter1d(left, 5.0, mode='nearest'), ndi.gaussian_filter1d(left, 3.0, mode='nearest'))
    rsm = np.where(below_neck, ndi.gaussian_filter1d(right, 5.0, mode='nearest'), ndi.gaussian_filter1d(right, 3.0, mode='nearest'))
    yF, yE = 944, rr.max()
    iF = int(np.nonzero(rr == yF)[0][0])
    sl = ((lsm[iF] - lsm[iF - 14]) / 14.0, (rsm[iF] - rsm[iF - 14]) / 14.0)
    for i, y in enumerate(rr):
        if y > yF:
            k = (y - yF)
            f = k * (1 - k / (2.0 * 24))                     # the taper's slope fades to 0 over 24 rows, then holds
            f = min(f, 12.0)
            lsm[i] = max(lsm[i], lsm[iF] + sl[0] * f)
            rsm[i] = min(rsm[i], rsm[iF] + sl[1] * f)
    lsm, rsm = np.maximum(lsm, left), np.minimum(rsm, right)
    an = a.copy()
    for i, y in enumerate(rr):
        an[y, x0b:x1b] = np.minimum(an[y, x0b:x1b], row_cov(lsm[i], rsm[i], x1b - x0b, x0b))
    foot = dict(slopes=[round(float(v), 3) for v in sl], width_944=round(float(rsm[iF] - lsm[iF]), 1),
                width_base_before=round(float(right[-1] - left[-1]), 1), width_base_after=round(float(rsm[-1] - lsm[-1]), 1),
                width_max=round(float((rsm - lsm).max()), 1))
    # 4. the foot's shading: the body's lateral profile at the same relative position (rows 926-944), fading in over
    #    6 rows below 944, a 10% contact darkening to the base; the foot's own grain kept
    Lb = cv2.GaussianBlur(lab, (0, 0), 1.2)
    hp = lab[..., 0] - cv2.GaussianBlur(lab[..., 0], (0, 0), 1.5)
    prof = [int(np.nonzero(rr == yp)[0][0]) for yp in range(926, 945)]
    foot_px = 0
    for i, y in enumerate(rr):
        if y <= yF:
            continue
        xs = np.arange(int(np.floor(lsm[i])), int(np.ceil(rsm[i])) + 1)
        u = (xs + 0.5 - lsm[i]) / max(rsm[i] - lsm[i], 1)
        acc = np.zeros((len(xs), 3))
        for ip in prof:
            xp = np.clip(lsm[ip] + u * (rsm[ip] - lsm[ip]), np.ceil(lsm[ip]) + 1, np.floor(rsm[ip]) - 1).astype(int)
            acc += Lb[rr[ip], xp]
        acc /= len(prof)
        t = (y - yF) / (yE - yF)
        acc[:, 0] *= 1 - 0.10 * t
        mix = min(1.0, (y - yF) / 6.0)
        lab[y, xs] = lab[y, xs] * (1 - mix) + acc * mix
        lab[y, xs, 0] += hp[y, xs] * mix
        work[y, xs] = True
        foot_px += len(xs)
    an8 = np.clip(an * 255 + 0.5, 0, 255).astype(np.uint8)
    newc = from_lab(lab)
    L[..., :3][work] = newc[work]
    L[..., 3] = an8
    L2, nb = edge_band_recolour(L, an8, band=2, src=(3, 5))
    band = (np.abs(L2.astype(int) - L.astype(int)).max(2) > 0)
    band[:y0b] = False
    L = L2
    hh = np.nonzero((an8 > 127).any(1))[0]
    write(fr, st, L, S, dict(op='vase', hole_rows=[min(hole_rows), max(hole_rows)], hole_rebuilt_px=int(reb.sum()),
                             edge_band_px=nb, foot=foot, foot_px=foot_px,
                             right_edge_choke=dict(rows=[min(choke), max(choke)] if choke else None, px_max=max(choke.values()) if choke else 0, why='dark wall carried inside the shade-side edge'),
                             outline='per-row sub-pixel edges, gaussian sigma 5 rows below the neck (3 at the neck), shrink only (min with the old edge)',
                             size=dict(h_px=int(hh.max() - hh.min() + 1),
                                       note='h 0.93 of the 33 cm card, unchanged: only shrinking is allowed, so the '
                                            'height cannot be fixed in code (a retake or an exception)')))


# ------------------------------------------------------------------ MB0 d-candles
def op_cand():
    fr, st = 'MB0', 'd-candles'
    L0, S = load(fr, st)
    L = L0.copy()
    a = L[..., 3].astype(np.float32) / 255
    lab_n, n = ndi.label(a > 0.5)
    sizes = ndi.sum(np.ones_like(a), lab_n, range(1, n + 1))
    keep = np.argsort(sizes)[::-1][:2] + 1
    an = np.zeros_like(a)
    holders = []
    for k in keep:
        m = lab_n == k
        ys = np.nonzero(m.any(1))[0]
        rows, ls, rs = [], [], []
        for y in ys:
            xs = np.nonzero(m[y])[0]
            x0_, x1_ = xs.min(), xs.max()
            rows.append(y)
            ls.append(x0_ - a[y, x0_ - 1])
            rs.append(x1_ + a[y, x1_ + 1])
        rows, ls, rs = np.array(rows), np.array(ls), np.array(rs)
        cen = (ls + rs) / 2
        # the axis: a robust line through the row centres (the holders stand straight)
        A = np.vstack([rows, np.ones_like(rows)]).T.astype(float)
        w = np.ones(len(rows))
        for _ in range(5):
            coef = np.linalg.lstsq(A * w[:, None], cen * w, rcond=None)[0]
            res = np.abs(cen - A @ coef)
            w = 1 / np.maximum(res, 0.5)
        ax = A @ coef
        h = np.minimum(ax - ls, rs - ax)                      # symmetric, shrink only
        h = ndi.median_filter(h, size=9, mode='nearest')      # bumps and notches out, the collar / stem steps kept
        h = ndi.gaussian_filter1d(h, 0.8, mode='nearest')
        h = np.minimum(h, np.minimum(ax - ls, rs - ax) + 1.0)  # never beyond the old edge by more than its AA pixel
        x0b, x1b = int(ls.min()) - 4, int(rs.max()) + 5
        for i, y in enumerate(rows):
            cov = row_cov(ax[i] - h[i], ax[i] + h[i], x1b - x0b, x0b)
            an[y, x0b:x1b] = np.maximum(an[y, x0b:x1b], np.minimum(cov, np.maximum(a[y, x0b:x1b], (cov > 0.99) * 1.0)))
        holders.append(dict(rows=[int(rows.min()), int(rows.max())], axis_x=[round(float(ax[0]), 1), round(float(ax[-1]), 1)],
                            width_px=[round(float(2 * h.min()), 1), round(float(2 * h.max()), 1)]))
    an8 = np.clip(an * 255 + 0.5, 0, 255).astype(np.uint8)
    L[..., 3] = an8
    if os.environ.get('CAND_BAND', '1') == '1':
        L, nb = edge_band_recolour(L, an8, band=3, src=(4, 5), sig=0)
    else:
        nb = 0
    write(fr, st, L, S, dict(op='cand', holders=holders, edge_band_px=nb,
                             how='each holder: robust axis line through the row centres; half-width = min of the two sides '
                                 '(shrink only), median 9 rows (bumps / notches out, collar and stem steps kept), sigma 0.8; '
                                 'anti-aliased sub-pixel edges; the 3-px edge band recoloured from the nearest pixel 4-5 px inside (no blur)'))


# ------------------------------------------------------------------ shade helpers (MB0 / MB1 floor lamp)
def shade_rows(a, x0, x1, minw):
    ys = [y for y in range(a.shape[0]) if (a[y, x0:x1] > 0.5).sum() >= minw]
    y = ys[0]
    while y + 1 in ys:                                        # the first contiguous block (not the spread tripod legs)
        y += 1
    return ys[0], y


def sub_edges(a, y, x0, x1):
    xs = np.nonzero(a[y, x0:x1] > 0.5)[0] + x0
    l_, r_ = xs.min(), xs.max()
    return l_ - a[y, l_ - 1], r_ + a[y, r_ + 1]


def robust_line(ys, v, skip=()):
    ys = np.asarray(ys, float)
    v = np.asarray(v, float)
    w = np.array([0.0 if any(s0 <= y <= s1 for s0, s1 in skip) else 1.0 for y in ys])
    A = np.vstack([ys, np.ones_like(ys)]).T
    for _ in range(6):
        coef = np.linalg.lstsq(A * w[:, None], v * w, rcond=None)[0]
        res = np.abs(v - A @ coef)
        w = np.where(w > 0, 1 / np.maximum(res, 0.5), 0) * (res < 3)
    return coef


# ------------------------------------------------------------------ MB0 d-right (floor lamp)
def op_right0():
    fr, st = 'MB0', 'd-right'
    L0, S0 = load(fr, st)
    L = L0.copy()
    S = S0.copy()
    a = L[..., 3].astype(np.float32) / 255
    lab = to_lab(L[..., :3])
    work = np.zeros(a.shape, bool)
    SX0, SX1 = 2270, 2530
    yt, yb = shade_rows(a, SX0, SX1, 150)
    core = range(yt + 12, yb - 7)
    le = {y: sub_edges(a, y, SX0, SX1) for y in range(yt, yb + 1)}
    STEP = (560, 600)
    cl = robust_line(list(core), [le[y][0] for y in core], skip=[STEP])
    cr = robust_line(list(core), [le[y][1] for y in core], skip=[STEP])
    an = a.copy()
    for y in range(yt, yb + 1):
        cov = row_cov(cl[0] * y + cl[1], cr[0] * y + cr[1], SX1 - SX0, SX0)
        if y in core:
            an[y, SX0:SX1] = cov
        else:
            an[y, SX0:SX1] = np.minimum(a[y, SX0:SX1], cov)
    grown_step = int(((an > 0.5) & (a <= 0.5))[STEP[0]:STEP[1]].sum())
    # the shade's colour model: row mean + column profile, fitted on the clean interior
    X = np.arange(SX0, SX1)
    xl = cl[0] * np.arange(a.shape[0]) + cl[1]
    xr = cr[0] * np.arange(a.shape[0]) + cr[1]
    rows = np.array(list(core))
    sub = lab[rows][:, SX0:SX1]
    dl = X[None, :] - xl[rows][:, None]
    dr = xr[rows][:, None] - X[None, :]
    med = ndi.median_filter(sub[..., 0], size=5)
    clean = (dl >= 6) & (dr >= 12) & (np.abs(sub[..., 0] - med) < 4) & ~((rows[:, None] >= STEP[0] - 4) & (rows[:, None] <= STEP[1] + 4))
    rowm = np.array([np.median(sub[i][clean[i]], 0) if clean[i].sum() > 20 else np.full(3, np.nan) for i in range(len(rows))])
    okr = ~np.isnan(rowm[:, 0])
    for k in range(3):                                        # rows without clean pixels (the step rows): interpolated
        rowm[~okr, k] = np.interp(rows[~okr], rows[okr], rowm[okr, k])
    rowm = ndi.gaussian_filter1d(rowm, 4, axis=0, mode='nearest')
    resid = sub - rowm[:, None, :]
    colp = np.zeros((len(X), 3))
    have = clean.sum(0) > 20
    for j in np.nonzero(have)[0]:
        colp[j] = np.median(resid[:, j][clean[:, j]], 0)
    hj = np.nonzero(have)[0]
    for j in range(len(X)):                                   # edge columns: the trend of the last 10 clean columns
        if not have[j]:
            near = hj[np.argsort(np.abs(hj - j))[:10]]
            k = np.polyfit(near, colp[near], 1)
            colp[j] = k[0] * j + k[1]
    colp = ndi.gaussian_filter1d(colp, 1.5, axis=0, mode='nearest')
    model = rowm[:, None, :] + colp[None, :, :]
    hp = sub[..., 0] - cv2.GaussianBlur(sub[..., 0], (0, 0), 1.2)
    an_s = an[rows][:, SX0:SX1]
    dr_n = (cr[0] * rows + cr[1])[:, None] - X[None, :]
    dl_n = X[None, :] - (cl[0] * rows + cl[1])[:, None]
    speck = np.abs(sub[..., 0] - model[..., 0]) > 7
    reb = (an_s > 0) & ((dr_n < 9) | (dl_n < 3) | speck | ((rows[:, None] >= STEP[0] - 3) & (rows[:, None] <= STEP[1] + 3) & (dr_n < 16)))
    shift = 14
    for i, y in enumerate(rows):
        for j in np.nonzero(reb[i])[0]:
            js = j - shift if dr_n[i, j] < 20 else (j + shift if dl_n[i, j] < 20 else j)
            g = hp[i, js] if 0 <= js < len(X) and not reb[i, js] else 0.0
            lab[y, SX0 + j] = model[i, j]
            lab[y, SX0 + j, 0] += g
            work[y, SX0 + j] = True
    shade = dict(rows=[int(yt), int(yb)], left=[round(float(cl[0] * yt + cl[1]), 2), round(float(cl[0] * yb + cl[1]), 2)],
                 right=[round(float(cr[0] * yt + cr[1]), 2), round(float(cr[0] * yb + cr[1]), 2)], step_rows=list(STEP),
                 step_px_closed=grown_step, rebuilt_px=int(reb.sum()), specks_px=int((speck & (an_s > 0)).sum()))
    # legs (below the shade): the grey wall and stray bits carried in the cut out (wood hue only)
    ch = np.hypot(lab[..., 1], lab[..., 2])
    legz = np.zeros(a.shape, bool)
    legz[yb + 3:1300, 2300:2620] = True
    grey = legz & (an > 0) & (ch < 9) & (lab[..., 0] > 42)
    an[grey] = 0
    m = an > 0.5
    lb, n = ndi.label(m)
    sz = ndi.sum(np.ones_like(an), lb, range(1, n + 1))
    small = np.isin(lb, np.nonzero(sz < 80)[0] + 1) & legz
    an[small] = 0
    m = ndi.binary_opening(an > 0.5, iterations=1) | ~legz         # 1-px spurs on the leg outlines
    an[legz & ~m & (an > 0.5)] = 0
    legs = dict(grey_px_removed=int(grey.sum()), small_bits_px=int(small.sum()))
    # the right leg: cut flat at y 1095 by an old box; continued down to the basket rim along its own line
    Lm = cv2.imread(os.path.join(save(fr, 'd-magazine'), 'layer.png'), -1)
    am = Lm[..., 3]
    rl_rows = list(range(1040, 1092))
    rle = []
    for y in rl_rows:
        xs = np.nonzero(an[y, 2420:2530] > 0.5)[0] + 2420
        runs = np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1)
        r = runs[-1]
        rle.append((r[0] - an[y, r[0] - 1], r[-1] + an[y, r[-1] + 1]))
    rle = np.array(rle)
    kl = np.polyfit(rl_rows, rle[:, 0], 1)
    kr = np.polyfit(rl_rows, rle[:, 1], 1)
    ext = 0
    y = 1092
    while y < 1160:
        xl_, xr_ = np.polyval(kl, y), np.polyval(kr, y)
        xc = int((xl_ + xr_) / 2)
        if am[y, xc] >= 250 and am[y, int(xl_)] >= 128:
            break
        cov = row_cov(xl_, xr_, 60, int(xl_) - 20)
        x0c = int(xl_) - 20
        before = an[y, x0c:x0c + 60].copy()
        an[y, x0c:x0c + 60] = np.maximum(an[y, x0c:x0c + 60], cov)
        ys_ = 1076 + (y - 1092) % 14                                  # colour from the leg's own last rows, along its line
        dx = (np.polyval(kl, y) - np.polyval(kl, ys_))
        for x in range(x0c, x0c + 60):
            if cov[x - x0c] > 0:
                xs_ = int(round(x - dx))
                lab[y, x] = lab[ys_, xs_]
                work[y, x] = True
        ext += int((an[y, x0c:x0c + 60] > before).sum())
        y += 1
    legs.update(right_leg_rows=[1092, int(y) - 1], right_leg_px=ext)
    # shadow: the blocks between the legs and the box-ended lobe of the right leg's wall shadow, softened (sigma 9)
    # inside the old shadow region only (no growth), blended in over 15 px at the zone's border
    D = 1 - S.astype(np.float32) / 255
    zone = np.zeros(a.shape, np.float32)
    zone[1030:1270, 2320:2625] = 1
    zone = cv2.GaussianBlur(zone, (0, 0), 6)
    Db = cv2.GaussianBlur(D, (0, 0), 9)
    old_sh = S0 < 255
    Dn = np.where(old_sh, D * (1 - zone) + Db * zone, D)
    S = np.clip(255 * (1 - Dn) + 0.5, 0, 255).astype(np.uint8)
    S[~old_sh] = 255
    an8 = np.clip(an * 255 + 0.5, 0, 255).astype(np.uint8)
    newc = from_lab(lab)
    L[..., :3][work] = newc[work]
    L[..., 3] = an8
    write(fr, st, L, S, dict(op='right0', shade=shade, legs=legs,
                             shadow='the blocks between the legs (2330-2415 x 1130-1255, with a white notch) and the box-ended '
                                    'lobe of the right leg\'s wall shadow (2480-2590 x 1040-1120) softened: sigma 9 inside '
                                    'the old shadow region only, blended over 15 px at the zone border',
                             light='unchanged'))


# ------------------------------------------------------------------ MB0 d-magazine
def op_mag():
    fr, st = 'MB0', 'd-magazine'
    L0, S = load(fr, st)
    L = L0.copy()
    a = L[..., 3].astype(np.float32) / 255
    lab = to_lab(L[..., :3])
    work = np.zeros(a.shape, bool)
    rec = {}
    # 1. the rectangular notch in the basket's right edge (rows 1259-1306; the sun patch showed through): filled to the
    #    edge line between rows 1255 and 1308, colour interpolated between those rows plus the felt's grain from above
    def redge(y):
        xs = np.nonzero(a[y, 2600:2720] > 0.5)[0] + 2600
        return xs.max() + (a[y, xs.max() + 1] if xs.max() + 1 < a.shape[1] else 0)
    yA, yB = 1255, 1308
    eA, eB = redge(yA), redge(yB)
    hp = lab[..., 0] - cv2.GaussianBlur(lab[..., 0], (0, 0), 1.5)
    Lb = cv2.GaussianBlur(lab, (0, 0), 1.0)
    notch = 0
    for y in range(yA + 1, yB):
        e = eA + (eB - eA) * (y - yA) / (yB - yA)
        xs = np.nonzero(a[y, 2600:2720] > 0.5)[0] + 2600
        end = xs.max()
        if e - end < 2:
            continue
        t = (y - yA) / (yB - yA)
        for x in range(end - 1, int(np.ceil(e)) + 1):
            if x >= a.shape[1]:
                break
            lab[y, x] = Lb[yA, min(x, int(eA) - 1)] * (1 - t) + Lb[yB, min(x, int(eB) - 1)] * t
            lab[y, x, 0] += hp[1215 + (y % 20), x - 30]
            work[y, x] = True
            notch += 1
        a[y, end:] = row_cov(-1e9, e, a.shape[1] - end, end)
    rec['notch'] = dict(rows=[yA + 1, yB - 1], px=notch, edge=[round(float(eA), 1), round(float(eB), 1)])
    # 2. the smear on the sunlit lower body: a smooth sunlit tone (normalised blur over the lit felt) plus the felt's own
    #    relative grain, cloned from the clean upper body (rows 1208-1239, x 2525-2694; no handle, no tab)
    body = (a > 0.99)
    body[:1222] = False
    body[1368:] = False
    body[:, :2505] = False
    Lsm = nblur(lab[..., 0], body, 5)
    lit = body & (Lsm > 42)
    lit_core = ndi.binary_erosion(lit, iterations=2)
    w = cv2.GaussianBlur(ndi.binary_dilation(lit, iterations=3).astype(np.float32), (0, 0), 3) * body
    tone = nblur(lab, lit_core, 7)
    src_rel = hp / np.maximum(cv2.GaussianBlur(lab[..., 0], (0, 0), 1.5), 1)
    ref = src_rel[1208:1240, 2525:2695]
    rel_std_src = float(1.4826 * np.median(np.abs(ref - np.median(ref))))          # robust (MAD) level of the felt grain
    rng = np.random.default_rng(1909)
    nz = cv2.GaussianBlur(rng.standard_normal(a.shape).astype(np.float32), (0, 0), 0.6)
    nz *= rel_std_src / float(nz[1208:1368, 2505:2716].std())
    ys, xs = np.nonzero(w > 0.01)
    for y, x in zip(ys, xs):
        new = tone[y, x].copy()
        new[0] = tone[y, x, 0] * (1 + nz[y, x])
        lab[y, x] = lab[y, x] * (1 - w[y, x]) + new * w[y, x]
        work[y, x] = True
    rec['smear'] = dict(lit_px=int(lit.sum()), blended_px=int((w > 0.01).sum()), tone_sigma=7,
                        grain='seeded noise (1909, sigma 0.6) at the robust relative grain level of the clean upper felt '
                              '(MAD of the sigma-1.5 high-pass / tone: %.3f), multiplicative' % rel_std_src)
    # 3. stray cut bits: the ragged wall pieces left of the handle's end (x < 2468, rows 1100-1200), the 1-px sliver above
    #    the rim at x 2499-2506 (rows 1095-1113), thin lines around the handle's end (opening, 1 px)
    m0 = a > 0
    a[1100:1200, :2468] = 0
    a[1095:1114, 2496:2507] = 0
    box = np.zeros(a.shape, bool)
    box[1128:1200, 2466:2512] = True
    op = ndi.binary_opening(a > 0.5, iterations=2)
    a[box & (a > 0) & ~ndi.binary_dilation(op, iterations=1)] = 0
    rec['stray_px_removed'] = int((m0 & ~(a > 0)).sum())
    # 4. the lamp's middle leg below 1255 lives in this layer (a darker bar): recoloured from the lamp's own leg
    #    (d-right r9, rows 1205-1234 at the same x), so the leg reads as one piece down to the floor
    R9 = os.path.join(d_of(fr, 'd-right'), 'r9', 'layer.png')
    Lr = cv2.imread(R9, -1)
    labr = to_lab(Lr[..., :3])
    bar = (a > 0)
    bar[:1250] = False
    bar[1345:] = False
    bar[:, :2400] = False
    bar[:, 2440:] = False
    leg_rows = range(1212, 1236)
    prof = {}
    for x in range(2400, 2440):
        v = [labr[y, x] for y in leg_rows if Lr[y, x, 3] > 200]
        if len(v) >= 5:
            prof[x] = np.median(np.array(v), 0)
    px_ = np.array(sorted(prof))
    hpr = labr[..., 0] - cv2.GaussianBlur(labr[..., 0], (0, 0), 1.2)
    bys, bxs = np.nonzero(bar)
    for y, x in zip(bys, bxs):
        xx = px_[np.argmin(np.abs(px_ - x))]
        lab[y, x] = prof[xx]
        lab[y, x, 0] += hpr[1212 + (y * 7) % 24, xx] if Lr[1212 + (y * 7) % 24, xx, 3] > 200 else 0
        work[y, x] = True
    rec['leg_bar'] = dict(px=int(bar.sum()), src='d-right r9: the leg\'s column profile (median of rows 1212-1235) plus its own grain')
    a8 = np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8)
    newc = from_lab(lab)
    L[..., :3][work] = newc[work]
    L[..., 3] = a8
    write(fr, st, L, S, dict(op='mag', **rec))


# ------------------------------------------------------------------ MB1 d-right (floor lamp): the shade's form
SHADE1 = dict(L_end=86.0, L_hot=96.5, b_end=22.0, b_hot=11.0, a_end=3.0, a_hot=0.5, t_hot=0.5, t_sig=0.30, u_sig=0.45,
              limb_L=4.0, seam_u=0.14, seam_L=2.5, seam_px=1.1, hem_px=5, hem_L=5.0, hem_b=2.0, corner_r=4.0)


def op_right1():
    fr, st = 'MB1', 'd-right'
    L0, S = load(fr, st)
    L = L0.copy()
    P = SHADE1
    a = L[..., 3].astype(np.float32) / 255
    lab = to_lab(L[..., :3])
    SX0, SX1 = 2150, 2370
    yt, yb = shade_rows(a, SX0, SX1, 140)
    le = {y: sub_edges(a, y, SX0, SX1) for y in range(yt, yb + 1)}
    core = list(range(yt + 3, yb - 2))
    cl = robust_line(core, [le[y][0] for y in core])
    cr = robust_line(core, [le[y][1] for y in core])
    an = a.copy()
    work = np.zeros(a.shape, bool)
    r = P['corner_r']
    hp = lab[..., 0] - cv2.GaussianBlur(lab[..., 0], (0, 0), 1.2)
    X = np.arange(SX0, SX1) + 0.5
    for y in range(yt, yb + 1):
        xl, xr = cl[0] * y + cl[1], cr[0] * y + cr[1]
        dy = min(y - yt, yb - y) + 0.5
        inset = r - np.sqrt(max(r * r - (r - dy) ** 2, 0)) if dy < r else 0.0
        cov = row_cov(xl + inset, xr - inset, SX1 - SX0, SX0)
        an[y, SX0:SX1] = np.minimum(a[y, SX0:SX1], cov)             # shrink only
        t = (y + 0.5 - yt) / (yb + 1 - yt)
        u = (X - xl) / (xr - xl)
        hot = np.exp(-((t - P['t_hot']) / P['t_sig']) ** 2) * np.exp(-((u - 0.5) / P['u_sig']) ** 2)
        Lv = P['L_end'] + (P['L_hot'] - P['L_end']) * hot - P['limb_L'] * (2 * u - 1) ** 2
        bv = P['b_end'] + (P['b_hot'] - P['b_end']) * hot
        av = P['a_end'] + (P['a_hot'] - P['a_end']) * hot
        Lv -= P['seam_L'] * np.exp(-(((u - P['seam_u']) * (xr - xl)) / P['seam_px']) ** 2)
        hem = np.clip((P['hem_px'] - min(y - yt, yb - y)) / 2.0, 0, 1)
        Lv -= P['hem_L'] * hem
        bv += P['hem_b'] * hem
        m = an[y, SX0:SX1] > 0
        xs = np.nonzero(m)[0] + SX0
        lab[y, xs, 0] = Lv[m] + hp[y, xs]
        lab[y, xs, 1] = av[m]
        lab[y, xs, 2] = bv[m]
        work[y, xs] = True
    an8 = np.clip(an * 255 + 0.5, 0, 255).astype(np.uint8)
    newc = from_lab(lab)
    L[..., :3][work] = newc[work]
    L[..., 3] = an8
    write(fr, st, L, S, dict(op='right1', shade_rows=[int(yt), int(yb)],
                             left=[round(float(cl[0] * yt + cl[1]), 2), round(float(cl[0] * yb + cl[1]), 2)],
                             right=[round(float(cr[0] * yt + cr[1]), 2), round(float(cr[0] * yb + cr[1]), 2)],
                             params=P, how='white paper shade lit from inside: Lab model, hot centre (gaussian in height and '
                             'width) with fall-off to the rims, cylinder limb darkening across, a vertical seam line at '
                             'u 0.14, darker / warmer 5-px hems; its own grain (sigma-1.2 high-pass) kept; outline on fitted '
                             'sub-pixel straight edges with 4-px rounded corners, shrink only; light row unchanged',
                             reference='our still assets/renders/wheel-studio/nordic/floor-lamp-aliexpress-wabi-sabi-japan-'
                                       'floor-217361.png: ends L* ~94 b* ~21, hot centre L* ~99 b* 6-12'))


# ------------------------------------------------------------------ MB0 d-pillowcases-r (R8-1)
PILL = dict(rows=(772, 892), half_gap=15.0, zone=80, fringe=4, top_blend=(776, 792), edge_sigma=6.0,
            D_top=0.22, D_mid=0.36, D_crease=0.41, y_mid=820, y_crease=900, edge_extra=0.02, D_cap=0.43)


def _remap_row(rowp, x_from, x_to, keep_lo, keep_hi, n):
    """one premultiplied RGBA row: the segment [keep_lo, x_from] is stretched onto [keep_lo, x_to] (keep_lo fixed); a
    reflected version when keep_hi is given (the right pillow: [x_from, keep_hi] onto [x_to, keep_hi])"""
    xs = np.arange(n, dtype=np.float32)
    if keep_hi is None:
        src = np.where(xs <= keep_lo, xs, np.where(xs <= x_to, keep_lo + (xs - keep_lo) * (x_from - keep_lo) / (x_to - keep_lo),
                                                   xs - (x_to - x_from)))
    else:
        src = np.where(xs >= keep_hi, xs, np.where(xs >= x_to, keep_hi - (keep_hi - xs) * (keep_hi - x_from) / (keep_hi - x_to),
                                                   xs + (x_from - x_to)))
    src = np.clip(src, 0, n - 1)
    i0 = np.floor(src).astype(int)
    i1 = np.minimum(i0 + 1, n - 1)
    f = (src - i0)[:, None]
    return rowp[i0] * (1 - f) + rowp[i1] * f


def op_pill():
    fr, st = 'MB0', 'd-pillowcases-r'
    L0, S0 = load(fr, st)
    q7 = os.path.join(d_of(fr, st), 'qa7')
    same_as_r7 = all(sha(os.path.join(q7, fn)) == sha(os.path.join(d_of(fr, st), 'qa8', fn)) for fn in ('layer.png', 'shadow.png'))
    P = PILL
    Lf = L0.astype(np.float32)
    a = Lf[..., 3:4] / 255
    pre = np.concatenate([Lf[..., :3] * a, a], 2)                   # premultiplied
    out = pre.copy()
    Y0, Y1 = P['rows']
    X0, X1 = 1120, 1600
    ys = np.arange(Y0, Y1 + 1)
    eL, sR = [], []
    for y in ys:
        al = L0[y, X0:X1, 3].astype(np.float32) / 255
        xs = np.nonzero(al > 0.5)[0]
        runs = np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1)
        l_end, r_beg = runs[0][-1], runs[1][0]
        eL.append(X0 + l_end + al[l_end + 1])                          # sub-pixel
        sR.append(X0 + r_beg - al[r_beg - 1])
    eL, sR = np.array(eL), np.array(sR)
    cen = (eL + sR) / 2
    half = (sR - eL) / 2
    tgt = np.minimum(half, P['half_gap'])
    w = np.clip((ys - P['top_blend'][0]) / (P['top_blend'][1] - P['top_blend'][0]), 0, 1)
    tgt = half * (1 - w) + tgt * w
    nL = ndi.gaussian_filter1d(cen - tgt, P['edge_sigma'], mode='nearest')
    nR = ndi.gaussian_filter1d(cen + tgt, P['edge_sigma'], mode='nearest')
    nL, nR = np.maximum(nL, eL), np.minimum(nR, sR)                  # only toward the gap
    Z, F = P['zone'], P['fringe']
    # a 2-D displacement field: per row the end's growth g, ramped over the last Z px of the end (0 at the zone start,
    # full at the edge and beyond, so the old gap content moves with it), smoothed along y (sigma 4) so no row shears
    H = L0.shape[0]
    gL = np.zeros(H, np.float32)
    gR = np.zeros(H, np.float32)
    eLf = np.zeros(H, np.float32)
    sRf = np.zeros(H, np.float32)
    cf = np.zeros(H, np.float32)
    gL[ys], gR[ys] = np.maximum(nL - eL, 0), np.maximum(sR - nR, 0)
    eLf[ys], sRf[ys], cf[ys] = eL, sR, cen
    xx = np.arange(X0, X1, dtype=np.float32)[None, :]
    rws = slice(Y0 - 12, Y1 + 13)
    ry = np.arange(H)[rws]
    for arr in (eLf, sRf, cf):                                         # outside the rows: the nearest row's value
        arr[ry] = np.interp(ry, ys, arr[ys])
    rampL = np.clip((xx - (eLf[ry, None] - Z)) / (Z + F), 0, 1)
    rampR = np.clip(((sRf[ry, None] + Z) - xx) / (Z + F), 0, 1)
    DL = gL[ry, None] * rampL * (xx < cf[ry, None] + 2)
    DR = gR[ry, None] * rampR * (xx > cf[ry, None] - 2)
    DL = ndi.gaussian_filter1d(DL, 4.0, axis=0, mode='nearest')
    DR = ndi.gaussian_filter1d(DR, 4.0, axis=0, mode='nearest')
    mapx = (xx - DL + DR).astype(np.float32)
    mapy = np.repeat(ry[:, None].astype(np.float32), X1 - X0, 1)
    sub = cv2.remap(pre, np.ascontiguousarray(mapx), np.ascontiguousarray(mapy), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    out[rws, X0:X1] = sub
    grow = list(gL + gR)
    # inside the new gap only the two edge AA pixels keep alpha: the old gap's half-transparent fringe (it carried the
    # dark mark at the right pillow's end, rows 815-865) is cleared; the shadow shades the gap
    cleared = 0
    for i, y in enumerate(ys):
        a0_, a1_ = int(np.ceil(nL[i])) + 1, int(np.floor(nR[i])) - 1
        if a1_ > a0_:
            cleared += int((out[y, a0_:a1_, 3] > 0).sum())
            out[y, a0_:a1_] = 0
    A = np.clip(out[..., 3], 0, 1)
    rgb = np.where(A[..., None] > 1e-3, out[..., :3] / np.maximum(A[..., None], 1e-3), Lf[..., :3])
    L = np.dstack([np.clip(rgb + 0.5, 0, 255), np.clip(A * 255 + 0.5, 0, 255)]).astype(np.uint8)
    # the gap shadow: one vertical gradient, light at the top, darkest at the crease, a touch darker at the pillow edges
    S = S0.copy().astype(np.float32)
    D0 = 1 - S / 255
    gap = np.zeros(S.shape, bool)
    for i, y in enumerate(ys):
        gap[y, int(np.floor(nL[i])) - 2:int(np.ceil(nR[i])) + 3] = True
    for y in range(Y1 + 1, 908):                                       # the bottom rows down to the crease: their own gap
        al = L[y, 1250:1480, 3]
        xs = np.nonzero(al > 127)[0]
        if not len(xs):
            break
        runs = np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1)
        if len(runs) >= 2:
            gap[y, 1250 + runs[0][-1] - 1:1250 + runs[1][0] + 2] = True
    yy = np.arange(S.shape[0], dtype=np.float32)
    Dv = np.interp(yy, [Y0, P['y_mid'], P['y_crease']], [P['D_top'], P['D_mid'], P['D_crease']])
    Dg = np.repeat(Dv[:, None], S.shape[1], 1)
    alpha_new = L[..., 3].astype(np.float32) / 255
    near = ndi.distance_transform_edt(alpha_new < 0.5)
    Dg = Dg + P['edge_extra'] * np.exp(-near / 4.0)
    Dg = cv2.GaussianBlur(Dg.astype(np.float32), (0, 0), 1.5)
    Dg = np.minimum(Dg, P['D_cap'])                                    # the pasted SHADOW bound: < 0.45 off the product
    wt = cv2.GaussianBlur(gap.astype(np.float32), (0, 0), 2.0)
    wt *= np.clip((yy[:, None] - (Y0 - 6)) / 20.0, 0, 1)                   # blended into the old shadow at the top
    Dn = D0 * (1 - wt) + Dg * wt
    old_sh = S0 < 255
    Sn = np.where(old_sh, 255 * (1 - Dn), 255)
    S = np.clip(Sn + 0.5, 0, 255).astype(np.uint8)
    gaps = (nR - nL)
    write(fr, st, L, S, dict(op='pill', qa8_equals_published_r7=same_as_r7, params={k: list(v) if isinstance(v, tuple) else v for k, v in P.items()},
                             gap_px=dict(before_max=round(float((sR - eL).max()), 1), after_max=round(float(gaps.max()), 1),
                                         after_min=round(float(gaps.min()), 1)),
                             grow_px_max=round(float(max(grow)), 1), gap_fringe_cleared_px=cleared,
                             how='the pinched inner ends of both pillows stretched toward the gap: per row, the last 80 px of '
                                 'each end (premultiplied RGBA, a 2-D displacement field smoothed sigma 4 along y, cv2.remap) moved so the edge moves to the gap centre +- 15 px '
                                 '(sigma 6 along y, never away from the gap), the old gap content moved with it; rows 776-792 '
                                 'blend from the old gap; the widest row (899) is outside the rows, so the card size is '
                                 'unchanged; the gap shadow one vertical gradient (D 0.22 top -> 0.36 at 820 -> 0.41 at the '
                                 'crease (row 900), +0.02 at the pillow edges, sigma 1.5, capped 0.43 (SHADOW: < 0.45 off the product); the rows below 892 by their own gap), inside the old shadow region'))


OPS = dict(vase=op_vase, cand=op_cand, right0=op_right0, mag=op_mag, right1=op_right1, pill=op_pill)

if __name__ == '__main__':
    if sys.argv[1] == 'save':
        print(save(sys.argv[2], sys.argv[3]))
    else:
        for o in sys.argv[1:]:
            OPS[o]()
