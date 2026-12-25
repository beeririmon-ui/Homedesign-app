"""fb148_edge.py: two automatic gates on every FB148 layer, and the two code repairs behind them ($0).

jag(L)            a silhouette with stairs: soft = share of the contour px with a partial alpha (a binary cut has almost none);
                  rough = RMS distance of the alpha 0.5 contour from its own 3 px smoothing. FAIL: soft < 0.5 or rough > 1.1 px (leaves, pleats and hems reach 0.7-1.1 by shape)
contact(L, S)     a standing object with no shadow where it meets the floor: the darkening (1 - shadow) in the band 1-7 px under the
                  lowest contour, the mean of its darker half. FAIL: < 0.08
smooth_alpha(L)   the stairs taken off: the contour smoothed, a 1 px soft edge, the edge px take the colour of the nearest inner px
contact_shadow()  a contact shadow that follows the base curve (tight + wide), light from the upper left: it falls right and to the camera
"""
from __future__ import annotations

import cv2
import numpy as np

JAG_SOFT, JAG_ROUGH, CONTACT_MIN = 0.5, 1.1, 0.08
STANDING = {'basket', 'toy-basket', 'storage-boxes', 'table-lamp', 'desk-organizer', 'pen-cup', 'bookends', 'planter', 'floor-planter', 'console-vessel',
            'umbrella-stand', 'soap-dispenser', 'toothbrush-cup', 'vanity-vase', 'bin', 'toilet-brush', 'candle', 'ledge-planter', 'gallery-stool',
            'toilet-paper-stand', 'doll-pram', 'key-tray', 'towel-ladder', 'toy-cars'}


def jag(L):
    A = L[..., 3].astype(np.float32) / 255
    m = (A > 0.5).astype(np.uint8)
    if m.sum() < 50:
        return dict(ok=False, why='empty')
    g = cv2.dilate(m, np.ones((3, 3), np.uint8)) - cv2.erode(m, np.ones((3, 3), np.uint8))
    g[0], g[-1], g[:, 0], g[:, -1] = 0, 0, 0, 0
    e = g > 0
    soft = float(((A[e] > 0.03) & (A[e] < 0.97)).mean())
    dev = []
    for ct in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
        p = ct[:, 0].astype(np.float32)
        if len(p) < 60:
            continue
        n = 6                                           # pairs of px steps are normal; what is left after 6 px is a stair
        k = cv2.getGaussianKernel(6 * n + 1, n)[:, 0]
        q = np.stack([np.convolve(np.r_[p[-3 * n:, i], p[:, i], p[:3 * n, i]], k, 'valid') for i in (0, 1)], 1)
        s = np.linalg.norm(p - q, axis=1)
        dev.append(s[s < np.percentile(s, 90)])        # corners are not stairs
    rough = float(np.sqrt(np.mean(np.concatenate(dev) ** 2))) if dev else 0.0
    return dict(soft=round(soft, 3), rough=round(rough, 3), ok=soft >= JAG_SOFT and rough <= JAG_ROUGH)


def base_curve(m):
    """per column, the lowest px of the object, where it is within the bottom 14% of the object"""
    ys, xs = np.nonzero(m)
    y0, y1 = ys.min(), ys.max()
    H = m.shape[0]
    low = H - 1 - np.argmax(m[::-1] > 0, axis=0)
    ok = (m.max(0) > 0) & (low > y1 - 0.14 * (y1 - y0) - 2)
    return np.nonzero(ok)[0], low


def contact(L, S):
    m = (L[..., 3] > 127).astype(np.uint8)
    cols, low = base_curve(m)
    H = m.shape[0]
    v = []
    for x in cols:
        y = low[x]
        if y + 7 < H:
            v.append(1 - S[y + 1:y + 8, x].astype(np.float32).mean() / 255)
    if len(v) < 5:
        return dict(ok=True, why='the base is out of the frame')
    v = np.sort(v)[len(v) // 2:]
    return dict(dark=round(float(np.mean(v)), 3), ok=float(np.mean(v)) >= CONTACT_MIN)


def smooth_alpha(L, sigma=3.0, shrink=0.55, core_px=9):
    m = (L[..., 3] > 127).astype(np.uint8)
    f = cv2.resize(m.astype(np.float32), None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR)
    f = (cv2.GaussianBlur(f, (0, 0), 2 * sigma) > shrink).astype(np.float32)
    a = cv2.resize(cv2.GaussianBlur(f, (0, 0), 1.6), (m.shape[1], m.shape[0]), interpolation=cv2.INTER_AREA)
    core = (cv2.erode(m, np.ones((core_px, core_px), np.uint8)) > 0).astype(np.uint8)
    _, ix = cv2.distanceTransformWithLabels(1 - core, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(core)
    t = np.zeros((ix.max() + 1, 3), np.uint8)
    t[ix[ys, xs]] = L[ys, xs, :3]
    rgb = np.where(core[..., None] > 0, L[..., :3], t[ix])
    out = np.dstack([rgb, (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)])
    out[out[..., 3] == 0] = 0
    return out


def contact_shadow(L, S, tight=0.55, wide=0.28, reach=None):
    """multiplies a base contact shadow into S; returns the new S"""
    m = (L[..., 3] > 127).astype(np.uint8)
    cols, low = base_curve(m)
    h = np.nonzero(m)[0].max() - np.nonzero(m)[0].min()
    r = reach or max(5.0, 0.055 * h)
    pts = np.array([[x, low[x]] for x in cols], np.float32)
    k = min(31, len(pts) // 4 * 2 + 1)
    if k > 3:
        pts[:, 1] = cv2.GaussianBlur(np.pad(pts[:, 1], k, mode='edge')[None], (k, 1), 0)[0][k:-k]
    line = np.zeros(m.shape, np.uint8)
    cv2.polylines(line, [pts.round().astype(np.int32)], False, 1, 1)
    band = lambda up, dn, dx: np.float32(cv2.dilate(cv2.warpAffine(line, np.float32([[1, 0, dx], [0, 1, dn / 2 - up / 2]]), (m.shape[1], m.shape[0])),  # noqa: E731
                                                 cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(up + dn) | 1, int(up + dn) | 1))))
    t = cv2.GaussianBlur(band(3, 0.35 * r, 0.1 * r), (0, 0), max(1.2, 0.18 * r))
    w = cv2.GaussianBlur(band(4, 1.5 * r, 0.5 * r), (0, 0), 0.75 * r)
    s = (1 - tight * np.clip(t, 0, 1)) * (1 - wide * np.clip(w, 0, 1))
    return np.clip(np.minimum(S.astype(np.float32) / 255, 1) * s * 255 + 0.5, 0, 255).astype(np.uint8)


def gates(slot, L, S):
    r = dict(jag=jag(L))
    if slot in STANDING:
        r['contact'] = contact(L, S)
    h = hard_shadow(L, S)                # measured on the 209 layers QA judged: on small standing pieces a cut shadow was a fault; on textiles it is mostly a bed rail: a note, by eye
    h['ok'] = h['cut'] < 8 or slot not in STANDING
    r['shadow'] = h
    r['ok'] = all(v['ok'] for v in r.values() if isinstance(v, dict))
    return r


# ---- QA 2026-12-25: why the first two gates missed 30 layers. They look at one layer alone; the faults were BETWEEN layers (a piece of the
# default baked into the layer above it, or left in the option) and in the shadow file, which neither gate read beyond the contact band.
_lab = lambda im: cv2.cvtColor(cv2.GaussianBlur(im.astype(np.float32) / 255, (0, 0), 1.2), cv2.COLOR_BGR2LAB)  # noqa: E731


def hard_shadow(L, S, far=5):
    """two faults of a shadow, both more than `far` px away from the product:
    cut   a straight upright or level border (a clipped box): a jump of 12 levels in 1 px along 30 px of ONE row or column. FAIL
    torn  a border of any shape with a jump of 40 levels, 60 px or longer. A true shadow may do it at the edge of a rail or a board: NOTE, by eye"""
    m = (L[..., 3] > 20).astype(np.uint8)
    d = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5) > far
    s = S.astype(np.float32)
    gx, gy = np.abs(np.diff(s, axis=1, prepend=s[:, :1])), np.abs(np.diff(s, axis=0, prepend=s[:1]))
    cut = 0
    for g, k in ((gx, np.ones((30, 1), np.uint8)), (gy, np.ones((1, 30), np.uint8))):
        e = ((g > 12) & d).astype(np.uint8)
        e[:4], e[-4:], e[:, :4], e[:, -4:] = 0, 0, 0, 0
        cut += int(cv2.erode(e, k).sum())
    e = cv2.dilate(((np.maximum(gx, gy) > 40) & d).astype(np.uint8), np.ones((3, 3), np.uint8))
    n, _, st, _ = cv2.connectedComponentsWithStats(e)
    torn = int(max([max(st[i, 2], st[i, 3]) for i in range(1, n)] or [0]))
    return dict(cut=cut, torn=torn, note=torn >= 60 or cut >= 30, ok=cut == 0)


def residue(im_opt, im_def, im_rest, own, min_px=160):
    """an option in the room: px that still show the OLD product. im_opt / im_def / im_rest = the room with the option, with the default, and
    with the slot empty; own = the old product's alpha > .5. A px is a leftover when the room with the option keeps the default's look (lab
    distance < 5) where the default changed the empty room by more than 12. Same-coloured pairs cannot be told and pass. FAIL: a clump over min_px"""
    a, d, r = _lab(im_opt), _lab(im_def), _lab(im_rest)
    dod, ddr = np.linalg.norm(a - d, axis=2), np.linalg.norm(d - r, axis=2)
    big = own & (ddr > 12)
    if big.sum() < 200 or np.median(dod[big]) < 12:
        return dict(px=0, ok=True, why='the two products have one colour: by eye' if big.sum() >= 200 else 'no old px')
    m = cv2.morphologyEx((big & (dod < 5)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, _, st, _ = cv2.connectedComponentsWithStats(m)
    i = int(np.argmax(st[1:, 4])) + 1 if n > 1 else 0
    px = int(st[i, 4]) if i else 0
    return dict(px=px, at=[int(v) for v in st[i, :4]] if i else None, ok=px < min_px)


def baked(L, sent, box, tol=3.0, min_px=350):
    """px of a layer that the edit never changed: they still show the picture that was sent, so they are a neighbour (a spread under a cushion,
    the lace under a basket) or the old product, not this one. sent = crop.png in frame px at box. FAIL: a clump over min_px. A product drawn
    in the colour of what lies behind it can be caught too: by eye"""
    x0, y0, x1, y1 = box
    q = L[y0:y1, x0:x1]
    g = lambda i: cv2.GaussianBlur(i.astype(np.float32), (0, 0), 1.0)  # noqa: E731
    e = ((np.abs(g(q[..., :3]) - g(sent)).max(2) < tol) & (cv2.erode((q[..., 3] > 200).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)).astype(np.uint8)
    e = cv2.morphologyEx(cv2.morphologyEx(e, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, _, st, _ = cv2.connectedComponentsWithStats(e)
    hits = sorted([[int(st[i, 4]), int(st[i, 0] + x0), int(st[i, 1] + y0), int(st[i, 2]), int(st[i, 3])] for i in range(1, n) if st[i, 4] >= min_px], reverse=True)
    return dict(px=int(st[1:, 4].max()) if n > 1 else 0, at=hits[:4], ok=not hits)
