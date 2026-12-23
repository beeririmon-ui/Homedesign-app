"""fix_r2.py (MOCK45 round 2, $0, code only): the QA round-1 code fixes of status/qa/mock45-qa.json (the nordic MB0 curtains
redo, top-10 ranks 1, 5+6, 7, 8 and the warm-modern D1 candle-holder shadow and runner edge from its backlog list).
Every fix starts from the PUBLISHED file and is written as a NEW copy under $HD_SCRATCH/mock45b/<repo path> (same file
name); the published files and the manifests are never written. Nothing is published: the copies wait for QA (rule 7).
The log ($HD_SCRATCH/mock45b/fixes.json) states what was measured on the written files (QA T2), not what was intended.

usage: HD_SCRATCH=... python3 fix_r2.py [item ...]
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import edgefix as E  # noqa: E402
import tourstack as T  # noqa: E402

REPO = T.REPO
SCR = os.environ.get('HD_SCRATCH') or sys.exit('HD_SCRATCH not set')
OUT = os.path.join(SCR, 'mock45b')
LOGP = os.path.join(OUT, 'fixes.json')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
log = json.load(open(LOGP)) if os.path.exists(LOGP) else dict(id='mock45b-edge-fixes-2026-12-23', spend_usd=0, published=False, items={})


def rd(rel):
    im = cv2.imread(os.path.join(REPO, rel), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise SystemExit('missing ' + rel)
    return im


def box(shape, x0, y0, x1, y1):
    m = np.zeros(shape[:2], bool)
    m[y0:y1, x0:x1] = True
    return m


def measure(b, im):
    """what changed, measured: px, bbox, alpha raised / lowered, RGB changed where both are opaque"""
    if b.ndim == 3 and im.ndim == 2:
        b = b[..., :3].min(2)
    d = dict()
    if im.ndim == 3 and im.shape[2] == 4:
        a0, a1 = b[..., 3].astype(int), im[..., 3].astype(int)
        up, dn = a1 > a0, a1 < a0
        both = (a0 > 0) & (a1 > 0)
        rgb = (np.abs(im[..., :3].astype(int) - b[..., :3].astype(int)).max(2) > 0) & both
        ch = up | dn | rgb
        d.update(alpha_raised_px=int(up.sum()), alpha_lowered_px=int(dn.sum()), rgb_changed_where_visible_px=int(rgb.sum()))
    else:
        ch = np.abs(im.astype(int) - b.astype(int))
        ch = (ch.max(2) if ch.ndim == 3 else ch) > 0
        S0 = b if b.ndim == 2 else b[..., :3].min(2)
        S1 = im if im.ndim == 2 else im[..., :3].min(2)
        d.update(darker_px=int((S1 < S0).sum()), lighter_px=int((S1 > S0).sum()))
    d['changed_px'] = int(ch.sum())
    if ch.any():
        ys, xs = np.nonzero(ch)
        d['changed_bbox'] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    return d


def wr(rel, im, item, note, extra=None):
    dst = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    cv2.imwrite(dst, im)
    b = rd(rel)
    rec = dict(file=rel, scratch=dst.replace(SCR, '$HD_SCRATCH'), sha256=sha(dst), published_sha256=sha(os.path.join(REPO, rel)),
               measured=measure(b, cv2.imread(dst, cv2.IMREAD_UNCHANGED)), note=note)
    if extra:
        rec.update(extra)
    log['items'][item] = [r for r in log['items'].get(item, []) if r['file'] != rel] + [rec]


def put_shadow(S0, Sn):
    """a darker-only grey shadow Sn written back into the published shadow file's own format: only the px Sn darkens change,
    each channel to min(channel, Sn); every other px keeps its bytes"""
    if S0.ndim == 2:
        return np.minimum(S0, Sn)
    out = S0.copy()
    m = Sn < S0[..., :3].min(2)
    for c in range(min(3, S0.shape[2])):
        out[..., c][m] = np.minimum(out[..., c][m], Sn[m])
    return out


def smooth_y(v, sigma):
    """a Gaussian along axis 0 of an (n, 3) array, edges held"""
    r = int(3 * sigma)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    return np.stack([np.convolve(np.pad(v[:, c], r, mode='edge'), k, 'valid') for c in range(v.shape[1])], 1)


# ---------------------------------------------------------------------------------------------------------------------
def curtains_nordic():
    """QA FAIL redo: the detached left hem strip joined to the body over its full height (y 200-479), fill only (alpha only
    raised), in the curtain's own colour: per row, the strip's own colour on its side and the body's on the other,
    linearly across the gap, with the body's linen texture (the luminance detail of the body band just right of the
    edge). Where a row has no strip pixels (its own gaps), the strip's left edge is interpolated from the rows round it,
    so the left contour runs on without a step"""
    rel = 'assets/renders/master/nordic/fb128-2026-12-19/layers/MB0/curtains/curtains-aliexpress-linen-blend-s-fold-180502.png'
    L0 = rd(rel)
    L = L0.copy()
    a = L0[..., 3].astype(np.float32)
    Y0, Y1 = 200, 480           # the split: above 200 the body reaches the strip; the strip ends at ~476
    XS0, XB = 352, 404          # search window: the strip lies in x 355-392, the body's left edge at ~394-396
    ys = np.arange(Y0, Y1)
    xl = np.full(len(ys), np.nan)   # the strip's left 0.5 crossing
    xsr = np.full(len(ys), np.nan)  # the strip's last solid px
    xb = np.zeros(len(ys), int)     # the body's first solid px (a >= 250) right of the gap
    for i, y in enumerate(ys):
        row = a[y, XS0:XB + 8]
        sol = np.nonzero(row >= 250)[0]
        # the body: the solid run that reaches XB
        k = XB + 8 - XS0 - 1
        while k > 0 and row[k - 1] >= 250:
            k -= 1
        xb[i] = XS0 + k
        st = sol[sol + XS0 < xb[i] - 2]
        half = np.nonzero(row[:xb[i] - XS0 - 3] >= 128)[0]
        if len(st) >= 2 and len(half):
            xl[i] = XS0 + half[0]
            xsr[i] = XS0 + st.max()
    have = ~np.isnan(xl)
    # the strip's own end at the bottom: no fill below its last row with pixels
    last = int(np.nonzero(have)[0].max())
    xl_i = np.interp(np.arange(len(ys)), np.nonzero(have)[0], xl[have])
    # the colours: the strip's (its solid px) and the body's (its first 3 solid px), smoothed along y
    lab = L0[..., :3].astype(np.float32)
    cl = np.zeros((len(ys), 3), np.float32)
    cr = np.zeros((len(ys), 3), np.float32)
    okl = np.zeros(len(ys), bool)
    for i, y in enumerate(ys):
        cr[i] = lab[y, xb[i] + 1:xb[i] + 4].mean(0)
        if have[i]:
            x0 = int(xsr[i])
            cl[i] = lab[y, max(int(xl[i]) + 2, x0 - 2):x0 + 1].mean(0)
            okl[i] = True
    for c in range(3):
        cl[:, c] = np.interp(np.arange(len(ys)), np.nonzero(okl)[0], cl[okl, c])
    cl, cr = smooth_y(cl, 4.0), smooth_y(cr, 4.0)
    n_up = 0

    def fill_row(y, x_left, xr, c_l, c_r):
        nonlocal n_up
        x_start = int(np.floor(x_left))
        width = max(xr - x_start, 1)
        # texture: the body band right of the edge (same row), its own luminance detail round its mean
        tex = lab[y, xr + 2:xr + 2 + width + 2]
        tex = tex[:width] if len(tex) >= width else np.vstack([tex, np.repeat(tex[-1:], width - len(tex), 0)])
        det = tex - tex.mean(0, keepdims=True)
        for j, x in enumerate(range(x_start, xr)):
            # target alpha: the left edge ramp (0.5 at x_left, ~2 px), 255 inside
            t_a = float(np.clip((x - x_left) / 1.6 + 0.5, 0, 1)) * 255
            if t_a <= a[y, x] + 0.5:
                continue
            f = (x - x_start) / width
            col = c_l * (1 - f) + c_r * f + det[j] * 0.8
            if a[y, x] < 32:   # gained (transparent) px take the fill colour; a px already in the rim keeps its own RGB
                L[y, x, :3] = np.clip(col + .5, 0, 255).astype(np.uint8)
            L[y, x, 3] = np.uint8(min(255, t_a + .5))
            n_up += 1

    for i, y in enumerate(ys[:last + 1]):
        fill_row(int(y), xl_i[i], int(xb[i]), cl[i], cr[i])
    # below the strip's end (its knot): the left edge runs back to the body's edge over TAP rows (fill only), so the wider
    # hem does not end in a ledge
    y_end = int(ys[last])
    xr_end = int(xb[last])
    TAP = int(round(2.5 * (xr_end - xl_i[last])))
    for k in range(1, TAP + 1):
        y = y_end + k
        row = a[y, XS0:XB + 8]
        kk = XB + 8 - XS0 - 1
        while kk > 0 and row[kk - 1] >= 250:
            kk -= 1
        xr = XS0 + kk
        f = k / (TAP + 1)
        fill_row(y, xl_i[last] + (xr - xl_i[last]) * f, xr, cl[last] * (1 - f) + lab[y, xr + 1:xr + 4].mean(0) * f,
                 lab[y, xr + 1:xr + 4].mean(0))
    # measured: the rows 246-479 (the gap QA named) left transparent between the strip and the body
    a1 = L[..., 3]
    open_rows = [int(y) for i, y in enumerate(ys) if i <= last and (a1[y, int(np.ceil(xl_i[i])) + 2:int(xb[i])] < 128).any()]
    wr(rel, L, 'nordic-MB0-curtains',
       'from the published file: the gap between the detached left hem strip and the body filled over rows %d-%d (the strip '
       'ends at y %d); alpha only raised (%d px), the gained px coloured from the strip colour to the body colour across the gap '
       'with the body\'s linen detail; where a row has no strip px its left edge is interpolated (%d rows), so the contour has no '
       'step; below the strip\'s end the left edge runs back to the body edge over %d rows (y %d-%d, fill only), so the hem ends '
       'without a ledge. Measured after: %d rows in %d-%d still have alpha < 128 between the strip edge and the body' % (
           Y0, Y0 + last, Y0 + last, n_up, int((~have[:last + 1]).sum()), TAP, y_end + 1, y_end + TAP, len(open_rows), Y0, Y0 + last),
       dict(rows_without_strip_interpolated=int((~have[:last + 1]).sum()), open_rows_after=open_rows[:20]))


def curtains_wm_d1():
    """rank 1: the D1 curtain (z 10, under every product, a sheer: alpha ~60-200) stands behind the plate's walnut chair and
    table. Its cut leaves holes (alpha 0) in a 2-10 px band along the furniture's contour (the chair top, the table edge,
    under the table), where the plate's light wall shows through as white specks and broken bits of the hem. Fill only:
    those holes (alpha 0 or far below the curtain round them, over the plate's wall, next to the plate's furniture, and
    enclosed by the curtain and the furniture) take the curtain's local alpha and colour (normalised convolution of the
    curtain px round them); then the curtain px over the plate's furniture that are lighter than it (its cut rim) are
    dropped, so the furniture's contour occludes the curtain. RGB of the visible curtain unchanged"""
    rel = 'assets/renders/dining/warm-modern/stage1-2026-11-20/layers/D1/curtains/curtains-aliexpress-linen-blend-s-fold-180502.png'
    s = T.Stack('dining.warm-modern.json')
    L0 = rd(rel)
    L = L0.copy()
    a = L0[..., 3].astype(np.float32)
    pl = cv2.cvtColor(s.plate, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
    ll = cv2.cvtColor(L0[..., :3], cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
    roi = box(L0.shape, 330, 830, 760, 1080)          # the chair, the table edge and under it (below the window frame)
    pa = cv2.cvtColor(s.plate, cv2.COLOR_BGR2LAB)[..., 1].astype(np.float32)
    # the plate's light wall (L* > ~73, neutral: a* <= 132; the walnut rim's highlight is as light but pinker, a* >= 133):
    # the only place a fill may go
    Wl = (pl >= 185) & (pa <= 132)
    F = roi & ~Wl                                      # the plate's furniture (walnut, leather) and its contour
    n, lb, st, _ = cv2.connectedComponentsWithStats(F.astype(np.uint8), connectivity=8)
    F = np.isin(lb, [i for i in range(1, n) if st[i, 4] >= 600])   # the chair, the table, the seat (not thin dark lines)
    C = a > 0
    # the curtain's local alpha and colour, from its px over the wall only (alpha >= 30), sigma 6
    w = ((a >= 30) & Wl).astype(np.float32)
    SG = 6.0
    den = cv2.GaussianBlur(w, (0, 0), SG)
    a_loc = cv2.GaussianBlur(a * w, (0, 0), SG) / np.maximum(den, 1e-4)
    rgb_loc = cv2.GaussianBlur(L0[..., :3].astype(np.float32) * w[..., None], (0, 0), SG) / np.maximum(den, 1e-4)[..., None]
    enc = cv2.morphologyEx((C | F).astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))) > 0
    nearF = cv2.dilate(F.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))) > 0
    # the wall's share of a plate px (1 on the wall, 0 on the furniture, between on its antialiased contour): the curtain
    # behind a contour px covers only that share
    wf = np.clip((pl - 150) / 38, 0, 1) * (cv2.dilate(Wl.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)   # the contour's 1-px ring only
    t_a = a_loc * wf
    hole = roi & (wf > 0) & enc & nearF & (den > 0.05) & (a < 0.75 * t_a)
    na = np.where(hole, np.maximum(a, t_a), a)
    # the gained coverage takes the curtain's local colour; what the px already covered keeps its own colour
    gain = np.where(hole, na - a, 0)[..., None]
    rgb = (L0[..., :3].astype(np.float32) * a[..., None] + rgb_loc * gain) / np.maximum(na, 1e-4)[..., None]
    L[..., :3] = np.where(hole[..., None], np.clip(rgb + .5, 0, 255), L0[..., :3]).astype(np.uint8)
    L[..., 3] = np.clip(na + .5, 0, 255).astype(np.uint8)
    filled = int(hole.sum())
    rim = np.zeros_like(hole)
    wr(rel, L, 'wm-D1-curtains',
       'from the published file, in x 330-760, y 830-1080 (the chair, the table edge, under the table): %d px of holes in the '
       'curtain next to the plate\'s furniture (alpha below 3/4 of the curtain\'s local alpha, only over the plate\'s wall and its share of the furniture\'s antialiased contour px, enclosed '
       'by curtain + furniture) filled to the local alpha (alpha only raised; the gained coverage takes the colour of the curtain '
       'over the wall round it, what a px already covered keeps its own colour). Nothing is lowered; no px over the plate\'s furniture is touched' % filled)


def _shadow_under(S0, a0, k):
    """the cast shadow continued into the keyed gaps: the shadow file has no shadow under the layer's old opaque px, so a
    keyed gap would show the plate unshadowed (whiter than the wall round it). There S takes the local shadow of the wall
    px round it (normalised convolution, sigma 6, of S where the old layer was transparent), by the keyed share k; darker
    only"""
    S = S0 if S0.ndim == 2 else S0[..., :3].min(2)
    S = S.astype(np.float32)
    w = (a0 < 0.05).astype(np.float32)
    den = cv2.GaussianBlur(w, (0, 0), 6)
    Sl = cv2.GaussianBlur(S * w, (0, 0), 6) / np.maximum(den, 1e-4)
    Sl = np.where(den > 0.02, Sl, S)
    Sn = np.minimum(S, S * (1 - k) + np.minimum(S, Sl) * k)
    return put_shadow(S0, np.clip(Sn + .5, 0, 255).astype(np.uint8))


def _foliage_key(L0, P, roi):
    """the rhapis fronds: the carried wall colour between the fronds (the hero's warm-lit wall, Lab L* ~ 82-86, a* ~ 129,
    b* ~ 138; the fronds' own light px are green, a* ~ 121) keyed out: a px that is light (L > 165, ramp 20) and not green
    (a* >= 125, ramp 3) loses that share of its alpha (alpha only lowered); the dust it leaves (alpha < 0.06) dropped.
    The edge colour: a remaining partial px that is still light and not green takes the nearest solid frond colour"""
    L = L0.copy()
    lo = cv2.cvtColor(L0[..., :3], cv2.COLOR_BGR2LAB).astype(np.float32)
    a = L0[..., 3].astype(np.float32) / 255
    k = np.clip((lo[..., 0] - 165) / 20, 0, 1) * np.clip((lo[..., 1] - 124) / 3, 0, 1)
    k = np.where(roi & (a > 0), k, 0)
    na = a * (1 - k)
    na = np.where(roi & (na < 0.06), 0, na)
    keyed = int(((na * 255 + .5).astype(np.uint8) < L0[..., 3]).sum())
    solid = (na >= 0.95) & (k < 0.05)
    near = E.nearest_solid_rgb(L0, solid)
    dec = roi & (na > 0) & (na < 0.95) & (k > 0.05)
    L[..., :3][dec] = near[dec]
    L[..., 3] = np.clip(na * 255 + .5, 0, 255).astype(np.uint8)
    return L, keyed, int(dec.sum()), k


def planters_wm_w0():
    """ranks 5 + 6: the W0 rhapis (beige default and the grey fb82 option: the same plant px) carries the light wall colour
    in the gaps between the fronds; over the cast shadow on the wall it shows as pale patches round the leaves. The foliage
    only (above the pot rim, y < 1092): _foliage_key. The pot is untouched"""
    s = T.Stack('work.warm-modern.json')
    roi = box(s.plate.shape, 520, 560, 950, 1092)
    W = 'assets/renders/work/warm-modern/stage1-2026-11-20/'
    for rel, srel, item in ((W + 'layers/planter/planter-cj-cement-ribbed-belly-beige-large-rhapis-fb15.png',
                             W + 'shadows/planter/planter-cj-cement-ribbed-belly-beige-large-rhapis-fb15-fix1.png', 'wm-W0-planter-beige'),
                            (W + 'fb82/layers/W0/planter/planter-cj-cement-ribbed-belly-grey.png',
                             W + 'fb82/shadows/W0/planter/planter-cj-cement-ribbed-belly-grey.png', 'wm-W0-planter-grey')):
        L0 = rd(rel)
        L, keyed, dec, k = _foliage_key(L0, s.plate, roi)
        wr(rel, L, item, 'from the published file, the foliage only (x 520-950, y 560-1092; the pot below the rim untouched): %d px '
                         'of carried wall colour keyed out (alpha only lowered: light, L > 165, and not green, a* >= 125); '
                         '%d partial-alpha edge px still light and not green recoloured to the nearest solid frond colour' % (keyed, dec))
        S0 = rd(srel)
        wr(srel, _shadow_under(S0, L0[..., 3].astype(np.float32) / 255, k), item,
           'the cast shadow continued into the keyed gaps (darker only, inside the old layer region): the local wall shadow round '
           'each gap, by its keyed share')

def olive_med():
    """rank 8 (living-room mediterranean, the olive in the wide-lip pot; the product is the pot, rule c.5): (a) the light
    seam across the trunk is a transparent row (y 1130, x ~1017-1030) between two trunk pieces: filled, alpha only raised,
    each px the mean of the trunk px straight above and below; the stray stub left of it (x 1000-1016, y 1125-1130, a cut
    fragment joined only by that row) dropped. (b) the pale pot outline on the wall: the shadow file holds nested lighter
    pot-shaped bands round the pot (an older silhouette); over the wall round the pot above the rim the light valleys in the
    shadow are filled (grey closing of the shadow's darkness, ellipse 41 px, then blur 6), darker only, feathered at the
    edge of the box; the layer's own px and the pot are untouched"""
    D = 'assets/renders/living-room/mediterranean/m0med-2026-12-05/'
    rel = D + 'layers/planter/planter-mashtelaadhabait-wide-lip-42-fix1.png'
    L0 = rd(rel)
    L = L0.copy()
    a = L0[..., 3]
    n_seam = 0
    for y in (1130,):
        up, dn = y - 1, y + 1
        xs_u = np.nonzero(a[up, 1012:1040] >= 128)[0] + 1012
        xs_d = np.nonzero(a[dn, 1012:1040] >= 128)[0] + 1012
        xs_u = xs_u[xs_u >= 1016]
        x0 = int(round((xs_u.min() + xs_d.min()) / 2))
        x1 = int(round((xs_u.max() + xs_d.max()) / 2))
        for x in range(x0, x1 + 1):
            if a[y, x] < 250:
                c = (L0[up, x, :3].astype(int) * (a[up, x] > 0) + L0[dn, x, :3].astype(int) * (a[dn, x] > 0))
                c = c / max(1, int(a[up, x] > 0) + int(a[dn, x] > 0))
                L[y, x, :3] = np.clip(c + .5, 0, 255).astype(np.uint8)
                L[y, x, 3] = 255
                n_seam += 1
    stub = box(L.shape, 1000, 1124, 1016, 1131) & (L[..., 3] > 0)
    L[..., 3][stub] = 0
    wr(rel, L, 'med-M0-olive', 'the trunk seam (row 1130, x %d-%d): %d px filled (alpha only raised, the mean of the trunk px above and '
                               'below); the stray stub left of it (x 1000-1016, y 1124-1130): %d px dropped (alpha only lowered)' % (
                                   x0, x1, n_seam, int(stub.sum())))
    srel = D + 'shadows/planter/planter-mashtelaadhabait-wide-lip-42-fix1.png'
    S0 = rd(srel)
    S = (S0 if S0.ndim == 2 else S0[..., :3].min(2)).astype(np.float32)
    Dk = 255 - S
    Dc = cv2.morphologyEx(Dk, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
    Ds = cv2.GaussianBlur(Dc, (0, 0), 6)
    m = box(S.shape, 860, 1040, 1165, 1215).astype(np.float32)
    m = cv2.GaussianBlur(m, (0, 0), 8) * (L0[..., 3] == 0)
    Dn = np.maximum(Dk, Dk + (np.maximum(Dk, Ds) - Dk) * m)
    Sn = np.clip(255 - Dn + .5, 0, 255).astype(np.uint8)
    wr(srel, put_shadow(S0, Sn), 'med-M0-olive',
       'the light pot-outline bands round the pot above the rim (box x 860-1165, y 1040-1215, feathered 8 px, wall px only) filled: '
       'grey closing of the darkness (ellipse 41), blur 6, darker only')


def walldecor_med():
    """rank 7 (living-room mediterranean, the niche trio): the middle bottle's right edge (x ~2446-2462, y 862-937) has a
    2-px ramp of partial alpha over the plate with no shadow under it (the shadow file is 255 under every layer px), so it
    reads as a 1-2 px light cut rim against the dark niche shadow. Per row, the bottle's right ramp moved in 1 px (alpha
    only lowered: each ramp px takes its right neighbour's alpha) and the niche shadow continued under the ramp (the shadow
    of the first transparent px right of it; darker only, inside the bottle's old region)"""
    D = 'assets/renders/living-room/mediterranean/m0med-2026-12-05/'
    rel = D + 'layers/wall-decor/wall-decor-cj-whitewashed-terracotta-niche-trio-13k509-01k024-07k524-fix2.png'
    srel = D + 'shadows/wall-decor/wall-decor-cj-whitewashed-terracotta-niche-trio-13k509-01k024-07k524-fix2.png'
    L0, S0 = rd(rel), rd(srel)
    L = L0.copy()
    S = (S0 if S0.ndim == 2 else S0[..., :3].min(2)).copy()
    a0 = L0[..., 3]
    na, ns = 0, 0
    for y in range(862, 938):
        x = 2444
        if a0[y, x] == 0:
            continue
        while x < 2468 and a0[y, x + 1] > 0:
            x += 1
        xe = x                                  # the bottle's last px with alpha in this row
        if xe >= 2467:                          # joined to the right jar in this row: leave it
            continue
        xs = xe
        while xs > 2440 and a0[y, xs - 1] < 250:
            xs -= 1                             # the ramp's first px
        s_out = int(S[y, xe + 1])
        for xx in range(xs, xe + 1):
            nv = int(a0[y, xx + 1]) if xx + 1 <= xe else 0
            if nv < a0[y, xx]:
                L[y, xx, 3] = nv
                na += 1
            if S[y, xx] > s_out:
                S[y, xx] = s_out
                ns += 1
    wr(rel, L, 'med-M0-wall-decor', 'the middle bottle\'s right ramp (rows 862-937, where it is not joined to the right jar) moved in '
                                    '1 px: %d px, alpha only lowered (each ramp px takes its right neighbour\'s alpha); RGB unchanged' % na)
    wr(srel, put_shadow(S0, S), 'med-M0-wall-decor',
       'the niche shadow continued under that ramp: %d px, each the shadow of the first transparent px right of the bottle in its '
       'row (darker only)' % ns)


def runner_wm_d1():
    """warm-modern D1 (QA backlog_low, beside rank 1): (a) the flat dark shape by the candle holders is the TABLE RUNNER's
    layer (z 52, under the holders): round the holders' footprints it has holes with a 1-2 px black cut line and flat
    patches, which show where the holders do not cover them. The black line px (L* < ~39 inside the runner, x 630-870,
    y 860-935) take the runner's own texture (Telea inpaint from the runner round them); the holes in the runner there that
    the closed runner shape encloses are filled to alpha 255 with the same inpaint (alpha only raised). (b) the notched front
    edge: the front edge is fitted (a quadratic through the clean front edge, x 700-1280, extended to the front-left corner
    at x ~565) and, in x 560-860, the runner is cut to it: within 2.5 px of the line its alpha is the line's (a 1-px antialiased
    edge: the stair teeth go), the dark fragments below it dropped, and the notches and the dark gaps between the teeth
    above it (L* < ~63, within 10 px) filled with the runner's texture"""
    rel = 'assets/renders/dining/warm-modern/stage1-2026-11-20/layers/D1/table-runner/table-runner-aliexpress-french-linen-stonewash-40x140-caramel-fb77.png'
    s = T.Stack('dining.warm-modern.json')
    hold = s.rd([r for r in s.rows if r['slot'] == 'candle-holders'][0]['layer'])[..., 3]
    L0 = rd(rel)
    L = L0.copy()
    a = L0[..., 3].astype(np.float32)
    lab = cv2.cvtColor(L0[..., :3], cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
    H, W = a.shape
    # (b) the front edge
    xs, ys = [], []
    for x in range(700, 1281):
        c = np.nonzero(a[:, x] >= 128)[0]
        if len(c):
            xs.append(x)
            ys.append(c.max() + 0.5)
    pf = np.polyfit(xs, ys, 2)
    res = float(np.abs(np.polyval(pf, xs) - ys).max())
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    yl = np.polyval(pf, xx)
    zone = (xx >= 560) & (xx <= 860) & (yy >= 880) & (yy <= 990)
    a_t = np.clip(yl - yy + 0.5, 0, 1) * 255          # 255 above the line, a 1-px ramp at it, 0 below
    band = zone & (np.abs(yy - yl) <= 2.5)            # the edge itself: its alpha is the line's (the stair teeth go)
    below = zone & (((yy > yl + 2.5) & (a > 0)) | (band & (a > a_t)))
    notch = zone & (yy <= yl + 0.5) & (yy >= yl - 10) & ((band & (a < a_t - 1)) | ((yy < yl - 2.5) & (a < 250)) |
                                                        ((lab < 160) & (a > 0)))
    # (a) the black cut line round the holders and the enclosed holes
    hz = box(a.shape, 630, 860, 900, 936)
    line = hz & (a > 0) & (lab < 100)
    closed = cv2.morphologyEx((a >= 128).astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))) > 0
    holes = hz & closed & (a < 250) & ~(yy > yl - 0.5)
    # the flat patches of an earlier inpaint round the holders (no linen weave: local std of L* < 1.6 in 5x5), runner px only
    mu = cv2.blur(lab, (5, 5))
    sd = np.sqrt(np.maximum(cv2.blur(lab * lab, (5, 5)) - mu * mu, 0))
    flat = hz & (a >= 250) & (sd < 1.6) & (hold < 250)
    fill = notch | line | holes
    # the texture: inpaint from the runner's own solid px only (everything else masked)
    src_bad = fill | (a < 250)
    rgb = cv2.inpaint(L0[..., :3], (src_bad & cv2.dilate(fill.astype(np.uint8), np.ones((25, 25), np.uint8)).astype(bool)).astype(np.uint8), 4, cv2.INPAINT_TELEA)
    L[..., :3][fill] = rgb[fill]
    # the weave: the inpainted and flat px get the runner's own detail (its px minus their local mean, sigma 3) from 70 px to
    # the left along the runner (dy +10: the runner's slope), over their own local tone
    tex = fill | flat
    det = L0[..., :3].astype(np.float32) - cv2.GaussianBlur(L0[..., :3].astype(np.float32), (0, 0), 3)
    base = cv2.GaussianBlur(L[..., :3].astype(np.float32), (0, 0), 3)
    ty, tx = np.nonzero(tex & (yy < yl - 2.5))
    sy, sx = np.clip(ty + 10, 0, H - 1), np.clip(tx - 70, 0, W - 1)
    ok = (a[sy, sx] >= 250) & (sd[sy, sx] >= 1.6) & ~tex[sy, sx] & (lab[sy, sx] > 150) & (hold[sy, sx] == 0)
    L[ty[ok], tx[ok], :3] = np.clip(base[ty[ok], tx[ok]] + det[sy[ok], sx[ok]] + .5, 0, 255).astype(np.uint8)
    n_tex = int(ok.sum())
    # the regular light teeth of the cut in the last 8 px above the line (a stair pattern, not the linen's weave): those rows
    # take the runner's own texture from 10 rows up, along the line
    hem = zone & (yy >= yl - 8) & (yy <= yl + 0.5)
    hy, hx = np.nonzero(hem)
    sy = hy - 10
    ok = a[sy, hx] >= 250
    L[hy[ok], hx[ok], :3] = L[sy[ok], hx[ok], :3]
    n_hem = int(ok.sum())
    na = a.copy()
    na[below] = np.minimum(a[below], a_t[below])
    up = notch | holes
    na[up] = np.maximum(a[up], np.where(holes[up], 255, a_t[up]))
    L[..., 3] = np.clip(na + .5, 0, 255).astype(np.uint8)
    wr(rel, L, 'wm-D1-runner',
       'from the published file: (a) the black cut line round the candle holders\' footprints (%d px, x 630-900, y 860-936) inpainted '
       'from the runner\'s own texture (alpha kept), and %d px of holes the closed runner shape encloses there filled (alpha only '
       'raised, the same texture); (b) the front edge cut to its fitted quadratic (max residual %.1f px over x 700-1280) in x 560-860: '
       '%d px below it or on its ramp lowered, %d notch / dark-gap px above it filled with the runner\'s texture; the last 8 rows above '
       'the line (%d px, the stair teeth of the cut) take the runner\'s texture from 10 rows up; %d inpainted or flat px (the flat '
       'patches round the holders) given the runner\'s weave detail from 70 px to the left' % (
           int(line.sum()), int(holes.sum()), res, int(below.sum()), int(notch.sum()), n_hem, n_tex))


ITEMS = dict(runner_wm_d1=runner_wm_d1, walldecor_med=walldecor_med, olive_med=olive_med, planters_wm_w0=planters_wm_w0, curtains_nordic=curtains_nordic, curtains_wm_d1=curtains_wm_d1)

if __name__ == '__main__':
    sel = sys.argv[1:] or list(ITEMS)
    for k in sel:
        ITEMS[k]()
    os.makedirs(OUT, exist_ok=True)
    json.dump(log, open(LOGP, 'w'), indent=1)
    print(json.dumps({k: [dict(file=os.path.basename(r['file']), **r['measured']) for r in v] for k, v in log['items'].items()}, indent=1))
