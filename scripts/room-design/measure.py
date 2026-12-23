"""measure.py: what a model did to a visitor's photo (FB134, FB136, FB137; DYR-R1), in code and at $0. Pure: arrays in,
numbers out. BGR uint8 pictures of one size.

The questions of docs/specs/design-your-room.md 7 and design-your-room-r1-prompt.md 5-6, asked of one result:
  align    is it the same framing (SIFT + affine outside the changes), and by how many px did it move
  room     how much changed outside the marked places and the room their shadows and light may take (dE00), and where
  pieces   how big each new piece came out against its outline, before any correction in code
  outs     is what had to leave gone: the thing itself, its outline, its shadow (`ghost`: 0 gone, 1 still there)
  magenta  is any of the guide left in the picture
finish() then puts back the photo's own pixels everywhere but at the changes and their own shadows and light.

Two pictures make the reading surer when we have them:
  truth    the same room without the old things (our own renders only: cases.py). Then `ghost` and the background are exact.
  clean    the room after the first of two passes: what a new piece is compared with. In one pass there is no such picture,
           so a piece that stands where an old one stood is found by its colours (GrabCut), and is marked not sure.

Limits, said in every record: a piece that furniture hides in part reads small (`hidden`); a pale piece on a wall of its
own colour, or a soft thing (a throw), can read wrong (`sure`: false). The eye decides those.
"""
from __future__ import annotations

import cv2
import numpy as np

SIZE_TOL = 0.15          # r1-prompt 5.6: before the correction in code
TEXTILE_TOL = 0.20       # a textile: its width only
SHIFT_PX = 3.0           # at 2048 px on the long side
ROOM_DE = 2.0
RING_DE = 3.0
REFIT = (0.05, 0.25)     # what the code may correct
MARGIN = 0.06
GHOST = 0.15             # how much of the old thing may still be there
GHOST_EDGE = 0.35        # and of its outline
GHOST_SHADOW = 0.35      # and of its shadow (only against a truth)
BACK_DE = 4.0            # the background drawn in its place, against the true one


def K(n):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(1, int(n)) | 1,) * 2)


def grow(m, n):
    return cv2.dilate(m.astype(np.uint8), K(n)) > 0


def blur(x, s):
    return cv2.GaussianBlur(x, (0, 0), s)


def lab(im):
    """sRGB BGR 0-255 -> CIE Lab, float32 (L 0-100)"""
    return cv2.cvtColor(im.astype(np.float32) / 255.0, cv2.COLOR_BGR2Lab)


def de00(p, q):
    """CIEDE2000 of two Lab arrays (..., 3)"""
    p, q = p.astype(np.float64), q.astype(np.float64)
    L1, a1, b1, L2, a2, b2 = p[..., 0], p[..., 1], p[..., 2], q[..., 0], q[..., 1], q[..., 2]
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2)
    cb7 = ((C1 + C2) / 2) ** 7
    G = 0.5 * (1 - np.sqrt(cb7 / (cb7 + 25.0 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1, h2 = np.degrees(np.arctan2(b1, a1p)) % 360, np.degrees(np.arctan2(b2, a2p)) % 360
    grey = C1p * C2p == 0
    dh = h2 - h1
    dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh))
    dh = np.where(grey, 0, dh)
    dL, dC, dH = L2 - L1, C2p - C1p, 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh / 2))
    hs = h1 + h2
    hb = np.where(np.abs(h1 - h2) <= 180, hs / 2, np.where(hs < 360, (hs + 360) / 2, (hs - 360) / 2))
    hb = np.where(grey, hs, hb)
    Lb, Cb = (L1 + L2) / 2, (C1p + C2p) / 2
    T = (1 - 0.17 * np.cos(np.radians(hb - 30)) + 0.24 * np.cos(np.radians(2 * hb)) + 0.32 * np.cos(np.radians(3 * hb + 6))
         - 0.20 * np.cos(np.radians(4 * hb - 63)))
    SL = 1 + 0.015 * (Lb - 50) ** 2 / np.sqrt(20 + (Lb - 50) ** 2)
    SC, SH = 1 + 0.045 * Cb, 1 + 0.015 * Cb * T
    c7 = Cb ** 7
    RT = -2 * np.sqrt(c7 / (c7 + 25.0 ** 7)) * np.sin(np.radians(60 * np.exp(-(((hb - 275) / 25) ** 2))))
    return np.sqrt(np.maximum(0, (dL / SL) ** 2 + (dC / SC) ** 2 + (dH / SH) ** 2 + RT * (dC / SC) * (dH / SH))).astype(np.float32)


def change(a, b, sigma=1.2):
    """dE00 of two pictures, a little blurred: the grain and a half pixel's play are not a change"""
    return de00(lab(blur(a, sigma)), lab(blur(b, sigma)))


def r3(v, n=3):
    return None if v is None else round(float(v), n)


# ---------------------------------------------------------------- where a change may reach
def rect(shape, box):
    h, w = shape[:2]
    x, y, bw, bh = box
    x0, y0 = min(w, max(0, int(np.floor(x)))), min(h, max(0, int(np.floor(y))))
    return x0, y0, max(x0, min(w, int(np.ceil(x + bw)))), max(y0, min(h, int(np.ceil(y + bh))))


def box_mask(shape, box):
    m = np.zeros(shape[:2], bool)
    x0, y0, x1, y1 = rect(shape, box)
    m[y0:y1, x0:x1] = True
    return m


def window(m, pad=0):
    """the slice of a mask's bounding box"""
    ys, xs = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]
    if not len(ys):
        return None
    return slice(max(0, ys[0] - pad), ys[-1] + 1 + pad), slice(max(0, xs[0] - pad), xs[-1] + 1 + pad)


def allowed(shape, t, light):
    """r1-prompt 5.4 "how far": 6% to every side; a shadow on the floor up to half the thing's height, to its own side; one
    shade's width around a lamp that is lit. t: {box, mount, foot?, lamp?}. A mask."""
    x, y, w, h = t['box']
    pad = max(12, MARGIN * max(w, h))
    m = box_mask(shape, (x - pad, y - pad, w + 2 * pad, h + 2 * pad))
    a, b = {'left': (0, 1), 'right': (1, 0)}.get(light, (1, 1))  # the light's side -> the shadow's reach to the left, to the right
    if t['mount'] == 'floor':
        foot = t.get('foot') or [(x, y + h), (x + w, y + h)]
        top = min(p[1] for p in foot)
        s = 0.5 * h
        m |= box_mask(shape, (x - pad - s * a, top - 0.12 * h, w + 2 * pad + s * (a + b), (y + h) - top + 0.12 * h + max(pad, 0.15 * h)))
        m |= box_mask(shape, (x - pad - s * a, y + h * 0.5, w + 2 * pad + s * (a + b), h * 0.5 + pad))
    else:
        s = 0.3 * min(w, h)
        m |= box_mask(shape, (x - pad - s * a, y - pad, w + 2 * pad + s * (a + b), h + 2 * pad + s))
    if t.get('lamp'):
        m |= box_mask(shape, (x - w, y - w, 3 * w, h + 2 * w))
    return m


# ---------------------------------------------------------------- 1. the framing
def fit(raw, size, pad=(0, 0)):
    """a model's file at the size of what was sent, without the border that was added to fit the format; and the squeeze a
    file of another aspect got on the way (a 2K 16:9 file of Gemini is 1.79 wide)"""
    (w, h), (pw, ph) = size, pad
    W, H = w + 2 * pw, h + 2 * ph
    r = (raw.shape[1] / raw.shape[0]) / (W / H)
    im = cv2.resize(raw, (W, H), interpolation=cv2.INTER_AREA if raw.shape[1] >= W else cv2.INTER_CUBIC)
    return im[ph:ph + h, pw:pw + w].copy(), r


def align(photo, result, inside, squeeze=1.0):
    """the result onto the photo by what did not change: SIFT outside the changes, an affine by RANSAC. `shift_px` is how far
    the picture moved, at 2048 px, beyond what the format's own aspect explains."""
    h, w = photo.shape[:2]
    out = dict(method='none', inliers=0, shift_px=None, shift_max_px=None, raw_shift_px=None, residual_px=None)
    sift = cv2.SIFT_create(6000, contrastThreshold=0.02)
    g1, g2 = (cv2.cvtColor(x, cv2.COLOR_BGR2GRAY) for x in (photo, result))
    k1, d1 = sift.detectAndCompute(g1, (~inside).astype(np.uint8) * 255)
    k2, d2 = sift.detectAndCompute(g2, None)
    M = None
    if d1 is not None and d2 is not None and len(k1) > 20 and len(k2) > 20:
        good = [m[0] for m in cv2.BFMatcher().knnMatch(d1, d2, k=2) if len(m) == 2 and m[0].distance < 0.75 * m[1].distance]
        if len(good) >= 20:
            src = np.float32([k2[g.trainIdx].pt for g in good])
            dst = np.float32([k1[g.queryIdx].pt for g in good])
            M, ok = cv2.estimateAffine2D(src, dst, ransacReprojThreshold=3.0, maxIters=5000)
            if M is not None:
                ok = ok.ravel().astype(bool)
                res = np.linalg.norm(src[ok] @ M[:, :2].T + M[:, 2] - dst[ok], axis=1)
                out.update(inliers=int(ok.sum()), matches=len(good), residual_px=r3(np.median(res), 2))
    if M is None or out['inliers'] < 40:
        return result, dict(out, gate='fail', why='the framing cannot be matched to the photo')
    gx, gy = np.meshgrid(np.linspace(0.05, 0.95, 7) * w, np.linspace(0.05, 0.95, 7) * h)
    P, k, c = np.stack([gx.ravel(), gy.ravel()], 1), 2048 / max(w, h), np.array([w / 2, h / 2])
    went = P @ M[:, :2].T + M[:, 2]
    # either nothing moved, or the picture was drawn at the file's own aspect and squeezed on the way back
    moves = [np.linalg.norm(went - ((P - c) * s + c), axis=1) * k for s in ((1, 1), (1, 1 / squeeze), (squeeze, 1), (1 / squeeze, 1), (1, squeeze))]
    best = min(moves, key=np.median)
    out.update(method='sift-affine', shift_px=r3(np.median(best), 2), shift_max_px=r3(best.max(), 2), raw_shift_px=r3(np.median(moves[0]), 2),
               affine=np.round(M, 5).tolist())
    out['gate'] = 'pass' if out['shift_px'] <= SHIFT_PX and out['shift_max_px'] <= 3 * SHIFT_PX else 'fail'
    return cv2.warpAffine(result, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT), out


# ---------------------------------------------------------------- 2. the room outside
def room_change(photo, warped, inside):
    de = change(photo, warped)
    out = ~inside
    b = 6
    out[:b], out[-b:], out[:, :b], out[:, -b:] = False, False, False, False
    v = de[out]
    if v.size < 1000:
        return dict(gate='fail', why='nothing is left outside the changes', dE_median=None, changed=[])
    big = cv2.morphologyEx((out & (de > 8)).astype(np.uint8), cv2.MORPH_OPEN, K(5))
    n, l, st, _ = cv2.connectedComponentsWithStats(big)
    things = [dict(box=[int(q) for q in st[i, :4]], px=int(st[i, 4]), dE=r3(de[l == i].mean(), 1)) for i in range(1, n) if st[i, 4] >= 0.0004 * de.size]
    r = dict(dE_median=r3(np.median(v), 2), dE_p95=r3(np.percentile(v, 95), 2), share_over_6=r3((v > 6).mean(), 4),
             changed=sorted(things, key=lambda t: -t['px'])[:8])
    r['gate'] = 'pass' if r['dE_median'] <= ROOM_DE else 'fail'
    return r


# ---------------------------------------------------------------- 3. the tone around a change
def ring_offset(photo, warped, region, skip):
    """the photo's tone against the result's in a ring around a change: the median Lab offset, and its dE00"""
    s = window(region, 45)
    ring = grow(region[s], 41) & ~skip[s]
    lp, lr = lab(blur(photo[s], 2)), lab(blur(warped[s], 2))
    d = (lp - lr)[ring]
    if len(d) < 200:
        return np.zeros(3), None
    med = np.median(d, 0)
    calm = np.abs(d - med).max(1) < 8  # not a shadow, not a thing that changed
    off = np.median(d[calm], 0) if calm.sum() > 100 else med
    ref = lp[ring].mean(0)
    return off, r3(de00(ref[None], (ref - off)[None])[0], 2)


def shifted(im, off):
    return np.clip(cv2.cvtColor((lab(im) + np.float32(off)).astype(np.float32), cv2.COLOR_Lab2BGR) * 255, 0, 255)


# ---------------------------------------------------------------- 4. the new pieces
def solid_change(base, now, reg):
    """what is new and solid between two pictures of one place: it differs, and it is not only the same place made darker (a
    shadow) or lighter (a lamp's glow). A thing has its own edges and colours; its shadow keeps those of the floor."""
    a, b = base.astype(np.float32), now.astype(np.float32)
    de = change(a, b, 1.0)
    # in light, not in sRGB: a shadow is one factor over the three channels, smooth from pixel to pixel
    lin = lambda x: (np.clip(x, 0, 255) / 255.0) ** 2.2 + 0.002
    r = np.log(blur(lin(b), 1.5) / blur(lin(a), 1.5))
    tint, m = r.max(2) - r.min(2), blur(r.mean(2), 1.0)
    step = np.hypot(cv2.Sobel(m, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(m, cv2.CV_32F, 0, 1, ksize=3)) / 8
    soft = (step < 0.035) & (tint < 0.22) & (m > -1.3) & (m < 0.9)
    solid = (((de > 5) & ~soft) | ((de > 4) & (step > 0.05))) & reg
    def whole(x):
        # a closed outline is filled: the middle of a plain vase can be as soft as a shadow
        x = cv2.morphologyEx(cv2.morphologyEx(x.astype(np.uint8), cv2.MORPH_CLOSE, K(9)), cv2.MORPH_OPEN, K(3))
        cs, _ = cv2.findContours(x, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        full = np.zeros_like(x)
        cv2.drawContours(full, cs, -1, 1, -1)
        return (full > 0) & reg
    solid = whole(solid)
    # the hard edge of a contact shadow is not the thing: a neutral dark rim that is open to the outside is peeled off, unless
    # that would take most of it (then it is a grey thing, and not its shadow)
    dim = solid & (m < -0.02) & (m > -1.3) & (tint < 0.16)
    n, l = cv2.connectedComponents(dim.astype(np.uint8))
    rim = np.unique(l[dim & grow(~solid, 3)])
    left = whole(solid & ~np.isin(l, rim[rim > 0]))
    return left if left.sum() >= 0.6 * solid.sum() else solid


def by_colour(now, box, reg):
    """no picture of the place without the piece (one pass, where an old thing stood): GrabCut from its outline"""
    m = np.full(now.shape[:2], cv2.GC_BGD, np.uint8)
    m[reg] = cv2.GC_PR_BGD
    x, y, w, h = box
    m[box_mask(now.shape, (x - 0.12 * w, y - 0.12 * h, 1.24 * w, 1.24 * h))] = cv2.GC_PR_FGD
    m[box_mask(now.shape, (x + 0.3 * w, y + 0.3 * h, 0.4 * w, 0.4 * h))] = cv2.GC_FGD
    if not (m == cv2.GC_BGD).any() and not (m == cv2.GC_PR_BGD).any():
        return np.zeros(now.shape[:2], bool)
    try:
        cv2.grabCut(np.clip(now, 0, 255).astype(np.uint8), m, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    except cv2.error:
        return np.zeros(now.shape[:2], bool)
    return ((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)) & reg


def main_part(m, box):
    """the parts of a mask that make the piece: the biggest inside its outline, and what is near it"""
    n, l, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    x0, y0, x1, y1 = rect(m.shape, box)
    hit = [int((l[y0:y1, x0:x1] == i).sum()) for i in range(1, n)]
    if not hit or max(hit) == 0:
        return np.zeros(m.shape, bool)
    big = 1 + int(np.argmax(hit))
    near = grow(l == big, 0.12 * max(box[2], box[3]) + 7)
    keep = l == big
    for i in range(1, n):
        if i != big and st[i, 4] >= 0.01 * st[big, 4] and ((l == i) & near).any():
            keep |= l == i
    return keep


def extent(m, thin=False):
    """the bounding box of a mask without a stray hair or a rest of shadow at its foot: a column counts when it holds 6% of the
    thing's height, a row when it holds 6% of its width (1% of a lamp: thin by nature)"""
    cols, rows = m.sum(0), m.sum(1)
    xs, ys = np.nonzero(cols >= max(2, (0.01 if thin else 0.06) * m.any(1).sum()))[0], np.nonzero(rows >= max(2, (0.01 if thin else 0.06) * m.any(0).sum()))[0]
    return None if not len(xs) or not len(ys) else [int(xs[0]), int(ys[0]), int(xs[-1] - xs[0] + 1), int(ys[-1] - ys[0] + 1)]


def measure_piece(base, toned, piece, region, others, has_base):
    x, y, w, h = piece['box']
    # wider than what may be pasted: our edits come out up to 1.55 times too big, and that has to be read, not cut
    g = max(24, 0.45 * max(w, h) if not piece.get('lamp') else 0.35 * w)
    wide = region | box_mask(region.shape, (x - g, y - 0.45 * h, w + 2 * g, 1.6 * h))
    s = window(wide, 8)
    reg = wide[s] & ~others[s]
    at = (x - s[1].start, y - s[0].start, w, h)
    m = np.zeros(region.shape, bool)
    m[s] = main_part(solid_change(base[s], toned[s], reg) if has_base else by_colour(toned[s], at, reg), at)
    ex = extent(m, piece.get('lamp'))
    r = dict(n=piece['n'], kind=piece['kind'], box=[r3(v, 1) for v in piece['box']], by='difference' if has_base else 'colour')
    if ex is None or m.sum() < 0.05 * w * h:
        return dict(r, found=False, gate='fail', why='nothing new in its outline'), m
    rw, rh = ex[2] / w, ex[3] / h
    hits_edge = bool((m & wide & ~(cv2.erode(wide.astype(np.uint8), K(5)) > 0)).any()) or bool((m & ~region).sum() > 0.02 * m.sum() and abs(rw - 1) < SIZE_TOL and abs(rh - 1) < SIZE_TOL)
    fill = float(m[box_mask(region.shape, piece['box'])].mean())
    tex = piece['mount'] == 'textile'
    ok = abs(rw - 1) <= (TEXTILE_TOL if tex else SIZE_TOL) and (tex or abs(rh - 1) <= SIZE_TOL)
    # a lamp is a thin stem: its outline is mostly empty by nature. A thing whose shape came out other than its card's is either read
    # wrong (a pale cushion on a pale sofa) or drawn wrong: both are for the eye
    sure = has_base and not hits_edge and fill >= (0.04 if piece.get('lamp') else 0.5) and (piece['kind'] == 'throw' or 0.82 < rw / max(rh, 1e-3) < 1.22)
    r.update(found=True, measured=ex, w_ratio=r3(rw), h_ratio=r3(rh), fill=r3(fill), hidden=bool(piece.get('hidden')), sure=bool(sure))
    r['gate'] = 'pass' if ok else 'eye' if piece.get('hidden') or not sure else 'fail'
    if hits_edge:
        r['why'] = 'it runs past the room it was given'
    return r, m


# ---------------------------------------------------------------- 5. what had to leave
def still_there(now, photo, truth, m):
    """how much of the old thing is left where m is: the part of (result - truth) that points at (photo - truth). 0: gone,
    1: there. A made-up result with 30% left reads 0.29-0.30"""
    lt = lab(blur(truth, 1.2))
    a, b = (lab(blur(now, 1.2)) - lt)[m], (lab(blur(photo, 1.2)) - lt)[m]
    k = np.linalg.norm(b, axis=1) > 3
    return None if k.sum() < 60 else float((a[k] * b[k]).sum() / (b[k] ** 2).sum())


def edge_along(im, line):
    g = blur(cv2.cvtColor(np.clip(im, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32), 1.5)
    return np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3))[line]


def measure_out(photo, toned, out, region, new, truth):
    """one thing that had to leave, where no new piece stands on its place"""
    s = window(region, 30)
    p, t, m, reg, nw = photo[s], toned[s], out['mask'][s], region[s], new[s]
    tr = None if truth is None else truth[s]
    r = dict(id=out['id'], kind=out['kind'], action=out['action'])
    seen = grow(m, 5) & ~nw
    r['open'] = r3(seen.sum() / max(1, grow(m, 5).sum()), 2)
    if r['open'] < 0.15 or seen.sum() < 150:
        return dict(r, gate='pass', why='the new piece covers its place')
    line = (grow(m, 3) & ~(cv2.erode(m.astype(np.uint8), K(3)) > 0)) & ~nw
    ep = edge_along(p, line)
    strong = ep >= np.median(ep) if ep.size else ep > 0
    et = edge_along(t, line)
    if strong.sum() > 40:
        ref = edge_along(tr, line)[strong].mean() if tr is not None else float(np.median(edge_along(p, grow(m, 45) & ~grow(m, 13) & ~nw))) if (grow(m, 45) & ~grow(m, 13) & ~nw).sum() > 100 else 0.0
        r['ghost_edge'] = r3(max(0.0, (et[strong].mean() - ref) / max(1e-3, ep[strong].mean() - ref)), 3) if ep[strong].mean() - ref > 2 else None
    r['changed_dE'] = r3(np.median(change(p, t)[seen]), 1)
    if tr is not None:
        d = change(t, tr)[seen]
        r['ghost'] = r3(still_there(t, p, tr, seen))
        r['back_dE'], r['back_dE_p90'] = r3(np.median(d), 1), r3(np.percentile(d, 90), 1)
        shade = reg & ~grow(m, 9) & ~nw & (change(p, tr, 2.0) > 1.5)
        r['ghost_shadow'] = r3(still_there(t, p, tr, shade)) if shade.sum() > 300 else None
        bad = [k for k, v, top in (('ghost', r['ghost'], GHOST), ('ghost_edge', r.get('ghost_edge'), GHOST_EDGE), ('ghost_shadow', r['ghost_shadow'], GHOST_SHADOW),
                                   ('back_dE', r['back_dE'], BACK_DE)) if v is not None and v > top]
        return dict(r, gate='fail' if bad else 'pass', **({'why': ', '.join(bad)} if bad else {}))
    # a real room: nobody knows what is behind it. It changed, its outline is gone, and its place has the tone of what is around it
    lt = lab(blur(t, 2))
    inner, outer = m & ~(cv2.erode(m.astype(np.uint8), K(25)) > 0) & ~nw, grow(m, 33) & ~grow(m, 9) & ~nw
    near = []
    ys, xs = np.nonzero(m)
    cy, cx = ys.mean(), xs.mean()
    yy, xx = np.mgrid[:m.shape[0], :m.shape[1]]
    turn = np.degrees(np.arctan2(yy - cy, xx - cx)) % 360
    for k in range(12):
        w = (turn >= 30 * k) & (turn < 30 * (k + 1))
        if (inner & w).sum() > 30 and (outer & w).sum() > 30:
            near.append(float(de00(np.median(lt[inner & w], 0)[None], np.median(lt[outer & w], 0)[None])[0]))
    r['patch_dE'] = r3(np.median(near), 1) if near else None
    # only "it did not change" is sure. Measured on our own rooms: a third of an old thing left behind passes this reading, and the arm
    # of a chair in front of a basket looks like its outline. So a real room's outs are always looked at, and the code says where first
    if r['changed_dE'] < 3:
        return dict(r, gate='fail', why='it did not change')
    first = [k for k, v in (('an edge where its outline was', (r.get('ghost_edge') or 0) > GHOST_EDGE), ('its place is of another tone', (r['patch_dE'] or 0) > 6)) if v]
    return dict(r, gate='eye', **({'why': ', '.join(first)} if first else {}))


def magenta(photo, result):
    """the guide's two colours, where the photo has none: magenta (what comes in) and cyan (what goes out)"""
    def hot(im):
        b, g, r = (im[..., i].astype(int) for i in range(3))
        return ((r > 170) & (g < 110) & (b > 90) & (r - g > 110) & (b - g > 40)) | ((b > 170) & (g > 130) & (r < 90) & (g - r > 80) & (b - r > 120))
    n = int((hot(result) & ~grow(hot(photo), 15)).sum())
    return dict(px=n, gate='pass' if n <= 0.00002 * result.shape[0] * result.shape[1] else 'fail')


# ---------------------------------------------------------------- the whole reading of one result
def measure(photo, result, pieces, outs, light, truth=None, clean=None, squeeze=1.0):
    """pieces: [{n, kind, mount, box, foot, lamp, hidden, replaces}]; outs: [{id, kind, action, mount, box, mask, lamp}].
    Returns the record, and what finish() needs (None when the framing is lost)."""
    regs = [allowed(photo.shape, p, light) for p in pieces]
    oreg = [allowed(photo.shape, o, light) | grow(o['mask'], 13) for o in outs]
    none = np.zeros(photo.shape[:2], bool)
    inside = np.any(regs + oreg, 0) if regs or oreg else none
    warped, al = align(photo, result, inside, squeeze)
    head = dict(align=al, magenta=magenta(photo, result))
    if al['method'] == 'none':
        return dict(head, gate='fail', fails=['align'], eye=[], pieces=[], outs=[], room=None), None
    head['room'] = room_change(photo, warped, inside)
    toned = warped.astype(np.float32)
    rings = {}
    for i, reg in enumerate(regs + oreg):
        off, ring = ring_offset(photo, warped, reg, inside)
        rings[i] = ring
        if ring is not None and 0.3 < ring <= RING_DE:
            s = window(reg)
            toned[s] = np.where(reg[s][..., None], shifted(warped[s], off), toned[s])
    base = truth if truth is not None else clean if clean is not None else photo
    old = np.any([o['mask'] for o in outs], 0) if outs else none
    rows, masks = [], []
    for i, p in enumerate(pieces):
        others = np.any([box_mask(photo.shape, q['box']) for k, q in enumerate(pieces) if k != i] or [none], 0) & ~box_mask(photo.shape, p['box'])
        has = truth is not None or clean is not None or not (old & regs[i]).any()
        r, m = measure_piece(base, toned, p, regs[i], others, has)
        r['ring_dE'] = rings[i]
        r['tone'] = 'n/a' if rings[i] is None else 'pass' if rings[i] <= RING_DE else 'fail'
        rows.append(r)
        masks.append(m)
    # the new pieces, their contact and their own shadow are not the old thing's ghost
    new = np.any([grow(m, 9) for m in masks] or [none], 0)
    gone = []
    for k, o in enumerate(outs):
        near = [p for p in pieces if o['id'] in (p.get('replaces') or [])]
        mine = np.any([new] + [box_mask(photo.shape, p['box']) for p in near], 0)
        r = measure_out(photo, toned, o, oreg[k], mine, truth)
        r['ring_dE'] = rings[len(regs) + k]
        gone.append(r)
    found = sum(r['found'] for r in rows)
    fails = [n for n in ('align', 'room', 'magenta') if head[n]['gate'] == 'fail']
    fails += [f"size {r['n']}" for r in rows if r['gate'] == 'fail'] + [f"tone {r['n']}" for r in rows if r['tone'] == 'fail']
    fails += [f"out {r['id']}" for r in gone if r['gate'] == 'fail']
    eye = [f"piece {r['n']}" for r in rows if r['gate'] == 'eye' or r.get('sure') is False] + [f"out {r['id']}" for r in gone if r['gate'] == 'eye']
    eye += ['outside the changes'] if head['room']['changed'] else []
    rec = dict(head, pieces=rows, outs=gone, count=dict(expected=len(pieces), found=found), fails=fails, eye=eye,
               gate='fail' if fails else 'eye' if eye else 'pass', against='truth' if truth is not None else 'clean pass' if clean is not None else 'the photo alone')
    return rec, dict(warped=warped, toned=toned, masks=masks, regs=regs, oregs=oreg, can_refit=clean is not None or not outs)


# ---------------------------------------------------------------- the photo back, but for the changes
def detail(im, m):
    """(sharpness, grain) of a place: its strong gradients, and the noise where it is flat"""
    s = window(m, 4)
    if s is None or m.sum() < 400:
        return None, None
    g, k = cv2.cvtColor(np.clip(im[s], 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32), m[s]
    hi = np.abs(g - blur(g, 1.2))
    grad = np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1))
    flat = k & (grad <= np.percentile(grad[k], 40))
    return float(np.percentile(hi[k], 98)), float(np.median(hi[flat]) * 1.4826) if flat.sum() > 200 else None


def joined(cur, T, reg, core):
    """where the result really differs from the picture so far (dE00 over 1.5), joined to a thing: its shadow and light too.
    (alpha, the share of the region's limit it touches)"""
    diff = blur(change(cur, np.clip(T, 0, 255), 2.0), 1.5)
    near = (cv2.morphologyEx(((diff > 1.5) & reg | core).astype(np.uint8), cv2.MORPH_OPEN, K(3)) > 0) | core
    _, l = cv2.connectedComponents(near.astype(np.uint8))
    ids = np.unique(l[core])
    zone = np.isin(l, ids[ids > 0])
    rim = reg & ~(cv2.erode(reg.astype(np.uint8), K(9)) > 0)
    # the picture's own edge is not a limit
    rim[:6], rim[-6:], rim[:, :6], rim[:, -6:] = False, False, False, False
    touch = r3((zone & rim).sum() / max(1, rim.sum()))
    zone = cv2.morphologyEx(zone.astype(np.uint8), cv2.MORPH_CLOSE, K(15))
    edge = np.pad(reg, 1, mode='edge').astype(np.uint8)
    inner = np.clip(cv2.distanceTransform(edge, cv2.DIST_L2, 5)[1:-1, 1:-1] / 14.0, 0, 1)  # softer toward the limit: nothing ends in a line
    a = np.maximum(blur(cv2.dilate(zone, K(7)).astype(np.float32), 3.0) * inner, blur(grow(core, 5).astype(np.float32), 0.8) * (inner > 0))
    return np.clip(a, 0, 1), zone > 0, touch


def finish(photo, st, pieces, rows, outs):
    """The photo's own pixels everywhere, and from the result only what changed on purpose, with its shadow and light (7.4). A
    piece 5-25% off is brought to its size around the point where it touches, when the place behind it is known (two passes,
    or a free place): in one pass, where an old thing stood, there is nothing to put behind it. (picture, records)"""
    cur, T, recs = photo.astype(np.float32), st['toned'], []
    for o, reg in zip(outs, st['oregs']):
        s = window(reg, 8)
        A, _, touch = joined(cur[s], T[s], reg[s], o['mask'][s])
        cur[s] = cur[s] * (1 - A[..., None]) + T[s] * A[..., None]
        recs.append(dict(out=o['id'], to_the_limit=touch))
    order = {'wall': 0, 'hang': 0, 'floor': 1, 'surface': 2, 'textile': 3}
    for i in sorted(range(len(pieces)), key=lambda i: order.get(pieces[i]['mount'], 1)):
        p, r, m = pieces[i], rows[i], st['masks'][i]
        rec = dict(n=p['n'], refit=None)
        recs.append(rec)
        if not r['found']:
            continue
        s = window(st['regs'][i], 8)
        c, t, k, reg = cur[s], T[s], m[s], st['regs'][i][s]
        A, zone, rec['to_the_limit'] = joined(c, t, reg, k)
        off = r['h_ratio']
        if p['mount'] != 'textile' and st['can_refit'] and r['sure'] and not r['hidden'] and REFIT[0] < abs(off - 1) <= REFIT[1]:
            x, y, w, h = r['measured']
            ax, ay = x + w / 2 - s[1].start, y - s[0].start + (h / 2 if p['mount'] == 'wall' else 0 if p['mount'] == 'hang' else h)
            z = 1 / off
            M = np.float32([[z, 0, ax * (1 - z)], [0, z, ay * (1 - z)]])
            mv = lambda im, b: cv2.warpAffine(im.astype(np.float32), M, (c.shape[1], c.shape[0]), flags=cv2.INTER_AREA if z < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=b)
            # the piece moves as a layer, its shadow and light as a factor over the photo: the wall behind stays the photo's wall
            f = np.clip((blur(t, 2) + 1) / (blur(c, 2) + 1), 0.3, 2.5)
            wgt = (zone & ~grow(k, 7)).astype(np.float32)
            den = blur(wgt, 6)
            fs = np.dstack([blur(f[..., q] * wgt, 6) / np.maximum(den, 1e-3) for q in range(3)])
            fs = 1 + (np.where(den[..., None] > 0.02, fs, 1) - 1) * A[..., None]
            a2 = np.clip(mv(blur(k.astype(np.float32), 0.8), 0), 0, 1)[..., None]
            cur[s] = c * mv(fs, (1, 1, 1)) * (1 - a2) + mv(t, (0, 0, 0)) * a2
            rec['refit'] = r3(z)
            k = mv(k, 0) > 0.5
            m = np.zeros(m.shape, bool)
            m[s] = k
        else:
            cur[s] = c * (1 - A[..., None]) + t * A[..., None]
        e = extent(m, p.get('lamp'))
        rec['after'] = dict(w_ratio=r3(e[2] / p['box'][2]), h_ratio=r3(e[3] / p['box'][3])) if e else None
        (s1, g1), (s0, g0) = detail(cur, m), detail(photo, grow(m, 61) & ~grow(m, 9))
        rec['sharp'], rec['grain'] = r3(s1 / s0, 2) if s1 and s0 else None, r3(g1 / g0, 2) if g1 and g0 else None
    return np.clip(np.round(cur), 0, 255).astype(np.uint8), recs


def outside_same(photo, final, st):
    """7.4, the promise itself: how many pixels outside every change differ from the photo (must be 0)"""
    inside = np.any(st['regs'] + st['oregs'], 0) if st['regs'] or st['oregs'] else np.zeros(photo.shape[:2], bool)
    return int((np.abs(photo.astype(int) - final.astype(int)).max(2)[~grow(inside, 19)] > 0).sum())


# ---------------------------------------------------------------- a print into the blank sheet the model drew
def put_print(pic, art, box):
    """r1-prompt 5.5: the sheet is the pale four-sided field inside the outline; the print goes in by a homography, times the
    light the model drew on the sheet. (picture, record)"""
    x, y, w, h = box
    x0, y0, x1, y1 = rect(pic.shape, (x - 0.1 * w, y - 0.1 * h, 1.2 * w, 1.2 * h))
    crop = pic[y0:y1, x0:x1]
    cy, cx = crop.shape[0] // 2, crop.shape[1] // 2
    mid = np.median(lab(crop)[cy - 8:cy + 8, cx - 8:cx + 8].reshape(-1, 3), 0)
    if mid[0] < 45 or np.hypot(mid[1], mid[2]) > 22:
        return pic, dict(ok=False, why='no blank sheet in the outline')
    ff = np.zeros((crop.shape[0] + 2, crop.shape[1] + 2), np.uint8)
    cv2.floodFill(blur(crop, 1.0), ff, (cx, cy), 0, (5, 5, 5), (5, 5, 5), 4 | cv2.FLOODFILL_MASK_ONLY | (1 << 8))
    cs, _ = cv2.findContours(cv2.morphologyEx(ff[1:-1, 1:-1], cv2.MORPH_CLOSE, K(9)), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    c = max(cs, key=cv2.contourArea) if cs else None
    if c is None or not 0.45 * w * h <= cv2.contourArea(c) <= 1.25 * w * h:
        return pic, dict(ok=False, why='the sheet is not clear of its frame')
    hull = cv2.convexHull(c)
    quad = next((q[:, 0].astype(np.float32) for e in np.linspace(0.01, 0.08, 15) if len(q := cv2.approxPolyDP(hull, e * cv2.arcLength(hull, True), True)) == 4), None)
    if quad is None:
        return pic, dict(ok=False, why='the sheet has no four corners')
    a, d = quad.sum(1), np.diff(quad, axis=1).ravel()
    q = np.float32([quad[a.argmin()], quad[d.argmin()], quad[a.argmax()], quad[d.argmax()]])
    ah, aw = art.shape[:2]
    up = 4
    H = cv2.getPerspectiveTransform(np.float32([[0, 0], [aw, 0], [aw, ah], [0, ah]]), (q + 0.5) * up - 0.5)
    size = (crop.shape[1] * up, crop.shape[0] * up)
    small = lambda im: cv2.resize(im, (crop.shape[1], crop.shape[0]), interpolation=cv2.INTER_AREA)
    al = small(cv2.warpPerspective(np.ones((ah, aw), np.float32), H, size))[..., None]
    g = small(cv2.warpPerspective(art.astype(np.float32), H, size, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE))
    out = pic.copy()
    out[y0:y1, x0:x1] = np.clip(np.round(crop * (1 - al) + np.clip(g * np.clip(blur(crop.astype(np.float32), 3) / 245.0, 0, 1.05), 0, 255) * al), 0, 255).astype(np.uint8)
    return out, dict(ok=True, quad=[[r3(v[0] + x0, 1), r3(v[1] + y0, 1)] for v in q])


# ---------------------------------------------------------------- the sheet
INK, GOOD, BAD, LOOK, IN = (40, 40, 40), (60, 150, 40), (40, 40, 220), (0, 150, 240), (168, 0, 255)


def text(im, s, at, scale=0.6, color=INK, thick=1):
    cv2.putText(im, s, (int(at[0]), int(at[1])), cv2.FONT_HERSHEY_SIMPLEX, scale, color, thick, cv2.LINE_AA)


def marked(warped, rec, outs):
    im = warped.copy()
    t = max(2, round(max(im.shape[:2]) * 0.0015))
    hue = lambda g: {'pass': GOOD, 'eye': LOOK}.get(g, BAD)
    for o, r in zip(outs, rec.get('outs') or []):
        cs, _ = cv2.findContours(o['mask'].astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(im, cs, -1, hue(r['gate']), t)
    for r in rec.get('pieces') or []:
        x, y, w, h = (int(round(v)) for v in r['box'])
        cv2.rectangle(im, (x, y), (x + w, y + h), IN, t)
        if r.get('measured'):
            x, y, w, h = r['measured']
            cv2.rectangle(im, (x, y), (x + w, y + h), hue(r['gate']), t)
    for b in (rec.get('room') or {}).get('changed') or []:
        x, y, w, h = b['box']
        cv2.rectangle(im, (x, y), (x + w, y + h), LOOK, 1)
    return im


def lines_of(rec):
    a, m = rec['align'], rec.get('room') or {}
    out = [f"gate: {rec['gate']} (against {rec.get('against')})   fails: {', '.join(rec.get('fails') or []) or 'none'}   look: {', '.join(rec.get('eye') or []) or 'none'}",
           f"align {a['gate']}: shift {a.get('shift_px')} px (max {a.get('shift_max_px')}, raw {a.get('raw_shift_px')}), {a['inliers']} points   |   room {m.get('gate')}: "
           f"dE00 median {m.get('dE_median')}, p95 {m.get('dE_p95')}, over 6: {100 * (m.get('share_over_6') or 0):.1f}%, {len(m.get('changed') or [])} places   |   guide left: {rec['magenta']['px']} px"]
    for r in rec.get('pieces') or []:
        out.append(f"IN {r['n']} {r['kind']}: " + (f"width x{r['w_ratio']}, height x{r['h_ratio']}: {r['gate']}{'' if r['sure'] else ' (not sure, by ' + r['by'] + ')'}, ring dE {r['ring_dE']}" if r['found'] else 'NOT FOUND'))
    for r in rec.get('outs') or []:
        out.append(f"OUT {r['id']} {r['kind']}: {r['gate']}  " + ', '.join(f'{k} {r[k]}' for k in ('ghost', 'ghost_edge', 'ghost_shadow', 'back_dE', 'patch_dE', 'changed_dE') if r.get(k) is not None) + (f"  ({r['why']})" if r.get('why') else ''))
    return out


def sheet(cells, title, lines, width=1640):
    """cells: [(name, picture)] in rows of two, and the numbers under them"""
    n = width // 2
    out = []
    for name, im in cells:
        bar = np.full((30, n, 3), 245, np.uint8)
        text(bar, name, (8, 21), 0.52)
        out.append(cv2.vconcat([bar, cv2.resize(im, (n, round(im.shape[0] * n / im.shape[1])), interpolation=cv2.INTER_AREA)]))
    if len(out) % 2:
        out.append(np.full_like(out[-1], 255))
    foot = np.full((25 * (len(lines) + 1) + 18, 2 * n, 3), 255, np.uint8)
    text(foot, title, (10, 26), 0.66, thick=2)
    for i, l in enumerate(lines):
        text(foot, l, (10, 26 + 25 * (i + 1)), 0.5)
    return cv2.vconcat([cv2.hconcat(out[i:i + 2]) for i in range(0, len(out), 2)] + [foot])
