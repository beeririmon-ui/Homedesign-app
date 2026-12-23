"""measure.py: what a model did to a visitor's photo (FB134, FB136, FB137; DYR-R1), in code and at $0. Pure: arrays in,
numbers out. BGR uint8 pictures of one size.

The questions of docs/specs/design-your-room.md 7 and design-your-room-r1-prompt.md 5-6, asked of one result:
  align    is it the same framing (SIFT + affine outside the changes), and by how many px did it move
  tone     one curve for the whole result, fitted where nothing changed: a room that came back a little darker or warmer is
           brought to the photo's tone before anything is read or pasted. A thing gets that curve and nothing more
  room     how much changed outside what was planned and the room its shadow and light may take (dE00), and where
  pieces   how big each new piece came out against its outline, and how far from its place it stands (r1-prompt 10.2 and 10.3),
           read in the result itself: one pass is enough. A cushion corner to corner, a tall lamp by its height alone
  hides    does a new piece cover a thing that stays: it fails at any distance
  outs     is what had to leave gone: the thing itself, its outline, its shadow (`ghost`: 0 gone, 1 still there)
  magenta  is any of the guide left in the picture (a hard gate)
  reach    does the change stay near what was planned, or does it run on (a whole wall made warm)
  unasked  what came with a piece and nobody asked for: a hard shadow, a cord (a remark, not a gate)
finish() then puts back the photo's own pixels everywhere but where the result really differs from it around what was planned.

Two pictures make the reading surer when we have them:
  truth    the same room without the old things (our own renders only: cases.py). Then `ghost` and the background are exact.
  clean    the room after the first of two passes: what a new piece is compared with.

Limits, said in every record: a piece that furniture hides in part reads small (`hidden`); a pale piece on a wall of its
own colour, or a soft thing (a throw), can read wrong (`sure`: false). The eye decides those.
"""
from __future__ import annotations

import cv2
import numpy as np

from prompt import middle

SIZE_TOL = 0.15          # r1-prompt 5.6: before the correction in code
TEXTILE_TOL = 0.20       # a textile: its width only
SHIFT_PX = 3.0           # at 2048 px on the long side
ROOM_DE = 2.0            # dE00 median outside the changes, after the curve of the whole picture
REFIT = (0.05, 0.25)     # what the code may correct
MARGIN = 0.06
GHOST = 0.15             # how much of the old thing may still be there
GHOST_EDGE = 0.35        # and of its outline
GHOST_SHADOW = 0.35      # and of its shadow (only against a truth)
BACK_DE = 4.0            # the background drawn in its place, against the true one

TONE_BINS = 24
TONE_MAX = 10.0          # dE00: a result this far from the photo's tone is another picture, not the photo a little off
LO, HI = 2.5, 5.0        # dE00 at the scale of a shadow: under LO nothing changed, over HI something did
PAST = (0.004, 0.15)     # a change may run past its neighbourhood by this share of the picture, or of itself
# r1-prompt 10.3 (master-designer, 2026-12-23): beside its place, in cm by the piece's own scale: (passes, fails over). A cushion's
# two numbers hold also for how far its lower edge is from the seat's line: over them it does not sit on the seat
PLACE = {'floor': (10, 25), 'cushions': (8, 15), 'surface': (5, 10), 'wall': (3, 8)}
LINE = (0.01, 0.02)      # the line it stands on, on the floor, up or down: shares of the picture's height
TALL, TALL_W = 2.5, 0.20 # a lamp this many times as high as it is wide is held to its height; its width over 20% off is a remark
HIDES = (0.02, 0.05)     # this share of a thing that stays, or of the piece itself: look, and fail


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


# ---------------------------------------------------------------- 3. the tone of the whole picture
def tone_curve(photo, warped, out):
    """One curve for the whole result, fitted on pairs of pixels where nothing changed (`out`): for every lightness of the
    result the photo's own lightness there (rising, it never folds), and how far a* and b* stand off at that lightness. A model
    that gives the room back a little darker or warmer is brought home by it. It knows nothing of places: a thing gets the
    room's correction and nothing of its own. Fitted twice: the second time without what still differs after the first (a
    thing that changed outside the plan is not the room's tone). None when too little of the room is left to fit it on."""
    lp, lw = lab(blur(photo, 1.2)), lab(blur(warped, 1.2))

    def fit(where):
        if where.sum() < 5000:
            return None
        x, y = lw[where], lp[where]
        k = max(1, len(x) // 400000)
        x, y = x[::k], y[::k]
        edges = np.percentile(x[:, 0], np.linspace(0, 100, TONE_BINS + 1))
        idx = np.clip(np.searchsorted(edges, x[:, 0], side='right') - 1, 0, TONE_BINS - 1)
        rows = []
        for i in range(TONE_BINS):
            b = idx == i
            if b.sum() >= 50:
                rows.append([np.median(x[b, 0]), np.median(y[b, 0]), np.median(y[b, 1] - x[b, 1]), np.median(y[b, 2] - x[b, 2])])
        rows = np.float64([r for i, r in enumerate(rows) if i == 0 or r[0] > rows[i - 1][0] + 1e-3])
        if len(rows) < 4:
            return None
        return dict(L=np.round(rows[:, 0], 2).tolist(), to=np.round(np.maximum.accumulate(rows[:, 1]), 2).tolist(), a=np.round(rows[:, 2], 2).tolist(), b=np.round(rows[:, 3], 2).tolist())

    first = fit(out)
    if first is None:
        return None
    calm = out & (de00(lab(blur(photo, 3.0)), lab(blur(toned_by(blur(warped, 3.0), first), 3.0))) < 8)
    return fit(calm) or first


def toned_by(im, curve):
    """a picture under the curve, float32 BGR 0-255. Lighter or darker than anything the curve saw: the end's own offset"""
    if curve is None:
        return im.astype(np.float32)
    l = lab(im)
    L = l[..., 0].copy()
    xs, to = np.float32(curve['L']), np.float32(curve['to'])
    l[..., 0] = np.where(L < xs[0], L + (to[0] - xs[0]), np.where(L > xs[-1], L + (to[-1] - xs[-1]), np.interp(L, xs, to)))
    l[..., 1] += np.interp(L, xs, np.float32(curve['a'])).astype(np.float32)
    l[..., 2] += np.interp(L, xs, np.float32(curve['b'])).astype(np.float32)
    return np.clip(cv2.cvtColor(l.astype(np.float32), cv2.COLOR_Lab2BGR) * 255, 0, 255)


def tone_of(photo, warped, out):
    """(the result at the photo's tone, the record). `by_dE` is how far the curve moved the picture: over TONE_MAX it fails"""
    curve = tone_curve(photo, warped, out)
    toned = toned_by(warped, curve)
    if curve is None:
        return toned, dict(gate='n/a', why='too little of the room is left to fit a curve on')
    by = float(np.median(change(warped, toned, 0.8)[out])) if out.any() else 0.0
    x, y = np.float32(curve['L']), np.float32(curve['to'])
    rec = dict(by_dE=r3(by, 2), dark_dL=r3(y[0] - x[0], 1), mid_dL=r3(np.interp(60, x, y) - 60, 1), light_dL=r3(y[-1] - x[-1], 1),
               da=r3(np.median(curve['a']), 1), db=r3(np.median(curve['b']), 1), curve=curve)
    rec['gate'] = 'pass' if by <= TONE_MAX else 'fail'
    return toned, rec


# ---------------------------------------------------------------- 4. the new pieces, read in the result itself
def light_of(a, b):
    """b against a in light, not in sRGB: (the log of the gain, how unlike it is over the three channels, how fast it steps).
    A shadow or a lamp's light is one gain over the three channels, smooth from pixel to pixel; a thing is not"""
    lin = lambda x: (np.clip(x.astype(np.float32), 0, 255) / 255.0) ** 2.2 + 0.002
    r = np.log(blur(lin(b), 1.5) / blur(lin(a), 1.5))
    tint, m = r.max(2) - r.min(2), blur(r.mean(2), 1.0)
    step = np.hypot(cv2.Sobel(m, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(m, cv2.CV_32F, 0, 1, ksize=3)) / 8
    return m, tint, step


def soft_field(m, tint, step, changed, far):
    """shadow and light: where the result is the photo made darker or lighter without an edge (a warm light may tint it), in
    one field with what lies far from the piece. The plain middle of a white lamp is as soft as its light on the wall, but its
    own edge closes it off from that field: it is not taken for light"""
    soft = (step < 0.035) & (m > -1.3) & (m < 0.9) & (tint < np.where(m > 0, 0.45, 0.22)) & changed
    _, l = cv2.connectedComponents(soft.astype(np.uint8))
    ids = np.unique(l[soft & far])
    return np.isin(l, ids[ids > 0])


def guide_px(im):
    """the guide's two colours: magenta (what comes in) and cyan (what goes out), by their hue, pale or thin as a model may
    leave them"""
    hsv = cv2.cvtColor(np.clip(im, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV_FULL).astype(np.float32)
    h, s, v = hsv[..., 0] * (360 / 255.0), hsv[..., 1] / 255.0, hsv[..., 2] / 255.0
    return ((np.abs(h - 320) < 22) & (s > 0.55) & (v > 0.55)) | ((np.abs(h - 190) < 14) & (s > 0.55) & (v > 0.7))


def main_part(m, box):
    """the parts of a mask that make the piece: the biggest inside its outline, and what is near it"""
    n, l, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    x0, y0, x1, y1 = rect(m.shape, box)
    hit = [int((l[y0:y1, x0:x1] == i).sum()) for i in range(1, n)]
    if not hit or max(hit) == 0:
        return np.zeros(m.shape, bool)
    big = 1 + int(np.argmax(hit))
    near_ = grow(l == big, 0.12 * max(box[2], box[3]) + 7)
    keep = l == big
    for i in range(1, n):
        if i != big and st[i, 4] >= 0.01 * st[big, 4] and ((l == i) & near_).any():
            keep |= l == i
    return keep


def extent(m, thin=False):
    """the bounding box of a mask without a stray hair or a rest of shadow at its foot: a column counts when it holds 6% of the
    thing's height, a row when it holds 6% of its width (1% of a lamp: thin by nature)"""
    cols, rows = m.sum(0), m.sum(1)
    xs, ys = np.nonzero(cols >= max(2, (0.01 if thin else 0.06) * m.any(1).sum()))[0], np.nonzero(rows >= max(2, (0.01 if thin else 0.06) * m.any(0).sum()))[0]
    return None if not len(xs) or not len(ys) else [int(xs[0]), int(ys[0]), int(xs[-1] - xs[0] + 1), int(ys[-1] - ys[0] + 1)]


def on_edges(im, m):
    """the share of a mask's outline that lies on an edge of the picture: a piece has an outline of its own, a guess has not"""
    g = blur(cv2.cvtColor(np.clip(im, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32), 1.2)
    mag = cv2.dilate(np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)), K(9))
    rim = m & ~(cv2.erode(m.astype(np.uint8), K(3)) > 0)
    rim[:2], rim[-2:], rim[:, :2], rim[:, -2:] = False, False, False, False
    return float((mag[rim] > 24).mean()) if rim.sum() > 20 else 0.0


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


def lit_core(p, t, bx, bad, old):
    """The shade of a lamp that is lit: the lightest new thing around its outline, and so where the lamp really stands (a
    model may put it half a width aside). New: lighter than the photo was there, or where an old thing stood; a patch of sun
    on the wall was there before. The mask of its brightest part, or None when nothing new there is lit"""
    x, y, w, h = bx
    L, Lp = lab(blur(t, 1.0))[..., 0], lab(blur(p, 1.0))[..., 0]
    look = box_mask(t.shape, (x - 0.6 * w, y - 0.3 * h, 2.2 * w, 1.15 * h)) & ~bad & ((L - Lp > 4) | old)
    if look.sum() < 200:
        return None
    top = float(np.percentile(L[look], 99.5))
    if top < 90:
        return None
    n, l, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx((look & (L >= top - 2.5)).astype(np.uint8), cv2.MORPH_OPEN, K(5)))
    if n < 2:
        return None
    big = 1 + int(np.argmax(st[1:, 4]))
    return l == big if st[big, 4] >= 0.02 * w * h else None


def stand_of(p, t, shade, bx, bad, old):
    """What holds a lamp's shade: what is new, solid and thin in the shade's own columns and joined to it, from its foot down.
    Its shadow on the floor is wide, and its light is not solid. Where an old thing stood near, everything is new there, also
    a brown leg in the place of a brown throw: then only what is dark counts. Limits: a stand of pale metal is missed
    there, and so are legs before a wall as dark as they are, or legs that meet in one thick knot: the lamp then reads short."""
    ys, xs = np.nonzero(shade)
    sx, sw, foot = xs.min(), xs.max() - xs.min() + 1, ys.max()
    band = box_mask(t.shape, (sx - 0.45 * sw, foot - 6, 1.9 * sw, max(8, bx[1] + 1.3 * bx[3] - foot))) & ~bad
    if old.any():
        L, Lp = lab(blur(t, 1.0))[..., 0], lab(blur(p, 1.0))[..., 0]
        new = (L < 50) & ((Lp - L > 8) | (change(p, t, 1.0) > 6) | old) & band
    else:
        new = solid_change(p, t, band)
    thin = new & ~(cv2.morphologyEx(new.astype(np.uint8), cv2.MORPH_OPEN, K(max(9, 0.22 * bx[2]))) > 0)
    thin = cv2.morphologyEx(thin.astype(np.uint8), cv2.MORPH_CLOSE, K(5)) > 0
    _, l = cv2.connectedComponents((grow(shade, 9) | thin).astype(np.uint8))
    ids = np.unique(l[shade])
    return thin & np.isin(l, ids[ids > 0])


def piece_mask(photo, toned, piece, old, others):
    """One new piece, found in the result itself: no picture of the room without it is needed, so one pass is enough.
    What is known for sure goes in first: what did not change is the room as it was and not the piece (but where an old thing
    stood, where everything changed); its shadow and light are the photo made darker or lighter without an edge; the middle
    of its outline is the piece (of a lit lamp: its shade, wherever it stands). Between those, colour and the picture's own
    edges decide (GrabCut). Where no old thing stood near it, the photo is the room without the piece and the difference
    is the piece. (mask of the whole picture, how it was read, the share of its outline that lies on an edge)"""
    x, y, w, h = piece['box']
    lamp = bool(piece.get('lamp'))
    # wide: our edits come out up to 1.55 times too big, and that has to be read, not cut
    g = max(40, 1.4 * w if lamp else 0.6 * max(w, h))
    x0, y0, x1, y1 = rect(photo.shape, (x - g, y - 0.5 * h, w + 2 * g, 1.75 * h))
    s = (slice(y0, y1), slice(x0, x1))
    p, t, oldm = photo[s], np.ascontiguousarray(np.clip(toned[s], 0, 255).astype(np.uint8)), old[s]
    bad = others[s] | guide_px(t)
    bx = [x - x0, y - y0, w, h]
    full, by = np.zeros(photo.shape[:2], bool), 'colour and edges'
    core = box_mask(p.shape, (bx[0] + 0.3 * w, bx[1] + 0.3 * h, 0.4 * w, 0.4 * h))
    lit = lit_core(p, t, bx, bad, oldm) if lamp else None
    if lit is not None:
        core, by = lit, 'its light'
        bx[0] += float(np.nonzero(lit.any(0))[0].mean()) - (bx[0] + w / 2)
    changed = (change(p, t, 1.2) > 5) | (change(p, t, 3.0) > 3.5)
    gain, tint, step = light_of(p, t)
    shade = soft_field(gain, tint, step, changed & ~oldm, ~box_mask(p.shape, (bx[0] - 0.32 * w, bx[1] - 0.32 * h, 1.64 * w, 1.64 * h)))
    known = ~changed & ~oldm
    # the first guess of the piece has to be pure: its outline and no more (of a lit lamp: a rim around its lit shade)
    near_ = box_mask(p.shape, bx) if lit is None else near(lit, 0.12 * w)
    tri = np.full(p.shape[:2], cv2.GC_PR_BGD, np.uint8)
    tri[near_] = cv2.GC_PR_FGD
    tri[known & near_] = cv2.GC_PR_BGD
    tri[(known & ~near_) | shade | bad] = cv2.GC_BGD
    core = core & ~bad & (~shade if lit is None else True)
    tri[core] = cv2.GC_FGD
    def read(m, how):
        full[s] = m
        # it runs to the window's limit (which is not the picture's own edge): it was not read whole
        cut = (m[:2].any() and y0 > 0) or (m[-2:].any() and y1 < photo.shape[0]) or (m[:, :2].any() and x0 > 0) or (m[:, -2:].any() and x1 < photo.shape[1])
        return full, how, 0.0 if cut else on_edges(t, m)

    if not oldm.any():
        # no old thing stood anywhere near: the photo is the room without the piece, and what is new and solid is the piece.
        # (A lit lamp's warm light can read as solid: then its outline lies on no edge, and the lamp is read by its light)
        got = read(main_part(solid_change(p, t, ~bad), [x - x0, y - y0, w, h]), 'difference')
        if lit is None or got[2] >= 0.5:
            return got
    if core.sum() < 20 or not (tri == cv2.GC_BGD).any():
        return full, by, 0.0
    if lit is not None:
        # a lit shade is not of one colour (bright in its middle, dim at its foot), but it has an edge all around and its
        # light on the wall has none: it is flooded from its brightest part up to the picture's own edges (watershed). In
        # its own columns nothing is taken for the room or for light beforehand: a dim foot can look like the wall that was there
        ys, xs = np.nonzero(lit)
        cols = box_mask(p.shape, (xs.min() - 0.2 * w, 0, xs.max() - xs.min() + 0.4 * w, p.shape[0]))
        mk = np.where(((known | shade) & ~cols) | bad, 2, 0).astype(np.int32)
        mk[0], mk[-1], mk[:, 0], mk[:, -1] = 2, 2, 2, 2
        mk[lit] = 1
        cv2.watershed(cv2.GaussianBlur(t, (0, 0), 1.0), mk)
        m = cv2.morphologyEx((mk == 1).astype(np.uint8), cv2.MORPH_OPEN, K(5)) > 0
        m = main_part(m | lit, bx)
        m |= stand_of(p, t, m, bx, bad, oldm)
    else:
        cv2.setRNGSeed(7)
        try:
            cv2.grabCut(t, tri, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK)
        except cv2.error:
            return full, by, 0.0
        m = cv2.morphologyEx(((tri == cv2.GC_FGD) | (tri == cv2.GC_PR_FGD)).astype(np.uint8), cv2.MORPH_OPEN, K(3 if lamp else 5)) > 0
        m = main_part(m | core, bx)
    return read(m, by)


def corners(m, ex):
    """a cushion's width from corner to corner along its lower edge, and its tilt: a tilted one is wider in its upright box
    than it is. Under 4 degrees the box is the width"""
    x, y, w, h = ex
    cs, _ = cv2.findContours(m[y:y + h, x:x + w].astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    q = cv2.boxPoints(cv2.minAreaRect(np.vstack(cs)))
    side = min((q[1] - q[0], q[2] - q[1]), key=lambda v: abs(v[1]) / (abs(v[0]) + 1e-6))
    tilt = float(np.degrees(np.arctan2(abs(side[1]), abs(side[0]))))
    return (float(w), 0.0) if tilt < 4 else (float(np.hypot(*side)) + 1, tilt)


def foot_middle(piece):
    f = piece.get('foot')
    return middle(f)[0] if f else None


def place_of(m, ex, piece, H):
    """How far a piece stands from its place (10.3). Sideways: the middle of its mass (a cord or a handle to one side does not
    move a thing) against the middle of its foot, which is what the text asks for; of a foot that is hidden the text says
    nothing, so anywhere between that and the outline's middle is right. Up and down: the line it stands on; a foot that is
    round ends between the middle of the outline's front edge and its lowest corner. {px, cm, line_pct, gate, why}"""
    x, y, w, h = piece['box']
    mount, kind = piece['mount'], piece['kind']
    out = lambda v, a, b: v - max(a, b) if v > max(a, b) else v - min(a, b) if v < min(a, b) else 0.0
    cx, foot = float(np.nonzero(m)[1].mean()) + 0.5, foot_middle(piece) if mount == 'floor' else None
    dx = out(cx, x + w / 2, foot) if foot is not None and piece.get('foot_hidden') else cx - (x + w / 2 if foot is None else foot)
    if mount == 'wall':
        dy = ex[1] + ex[3] / 2 - (y + h / 2)
    elif mount == 'hang':
        dy = ex[1] - y
    else:
        face = sorted((q[1] for q in piece.get('face') or []), reverse=True)[:2]
        dy = out(ex[1] + ex[3], y + h, sum(face) / 2 if mount == 'floor' and len(face) == 2 else y + h)
    k = piece.get('px_cm')
    r = dict(px=[r3(dx, 1), r3(dy, 1)], cm=[r3(dx / k, 1), r3(dy / k, 1)] if k else None, line_pct=r3(100 * dy / H, 2) if mount == 'floor' else None, gate='pass')
    lim, why, worst = PLACE.get(kind if mount == 'textile' else mount), [], 0
    # nothing was ruled for a lamp that hangs or a throw: it is said, and never fails
    lo, hi = lim or (10, float('inf'))
    level = lambda v, a, b: 0 if v <= a else 1 if v <= b else 2
    if k:
        n = level(abs(dx) / k, lo, hi)
        if n:
            why.append(f"it stands {abs(dx) / k:.0f} cm to the {'right' if dx > 0 else 'left'} of its place")
        worst = max(worst, n)
        if mount != 'floor':
            n = level(abs(dy) / k, lo, hi)
            if n:
                why.append(f"it is {abs(dy) / k:.0f} cm {'under' if dy > 0 else 'over'} its place" + (': does it sit on the seat?' if kind == 'cushions' else ''))
            worst = max(worst, n)
    if mount == 'floor':
        n = level(abs(dy) / H, *LINE)
        if n:
            why.append(f"it stands {100 * abs(dy) / H:.1f}% of the picture {'under' if dy > 0 else 'over'} its line: {'nearer' if dy > 0 else 'farther'} than asked")
        worst = max(worst, n)
    # what furniture hides in part is read from the part that is seen: too far is then for the eye to say
    r['gate'] = ('pass', 'eye', 'eye' if piece.get('hidden') else 'fail')[worst]
    return dict(r, why='; '.join(why)) if why else r


def hides(photo, toned, m, piece, stays, old):
    """The things that stay and that a new piece covers (10.3: it fails at any distance): the place was seen in the photo as that
    thing, it is the piece now, and it changed. What holds the piece is not hidden by it (a cushion on the sofa, a thing on its
    table), and a rug and a curtain go on behind what stands before them. Inside its own outline the plan put it there, so that
    is for the eye; and so is a thing known only by its box. stays: [{id, kind, mask, exact}]"""
    holds = {'textile': ('sofa', 'armchair', 'bed'), 'surface': ('table', 'shelf')}.get(piece['mount'], ())
    look = [o for o in stays if o['kind'] not in holds + ('rug', 'curtain') and (o['mask'] & m).any()]
    if not look:
        return []
    s = window(m, 8)
    moved, asked = change(photo[s], toned[s]) > 5, box_mask(m.shape, piece['box'])[s]
    out = []
    for o in look:
        t = cv2.erode(o['mask'][s].astype(np.uint8), K(5)) > 0
        c = t & m[s] & moved & ~old[s]
        beside = c & ~asked
        share = lambda z: max(z.sum() / max(1, o['mask'].sum()), z.sum() / max(1, m.sum()))
        n, part = int((beside if share(beside) >= HIDES[1] else c if o['exact'] else beside).sum()), share(c if o['exact'] else beside)
        if n >= 150 and part >= HIDES[0]:
            out.append(dict(id=o['id'], kind=o['kind'], px=n, share=r3(part, 2), gate='fail' if o['exact'] and share(beside) >= HIDES[1] else 'eye'))
    return out


def worse(*g):
    return max(g, key=('pass', 'eye', 'fail').index)


def measure_piece(photo, toned, piece, old, others, stays=()):
    x, y, w, h = piece['box']
    lamp, tex = bool(piece.get('lamp')), piece['mount'] == 'textile'
    m, by, edges = piece_mask(photo, toned, piece, old, others)
    ex = extent(m, lamp)
    r = dict(n=piece['n'], kind=piece['kind'], box=[r3(v, 1) for v in piece['box']], by=by)
    if ex is None or m.sum() < 0.05 * w * h:
        return dict(r, found=False, gate='fail', why='nothing new in its outline'), np.zeros(m.shape, bool)
    wide, tilt = corners(m, ex) if piece['kind'] == 'cushions' else (ex[2], 0.0)
    rw, rh = wide / w, ex[3] / h
    fill = float(m[ex[1]:ex[1] + ex[3], ex[0]:ex[0] + ex[2]].mean())
    # a tall lamp is thin by nature and its light blurs its sides: its height is what is held to; a textile: its width
    tall = lamp and h >= TALL * w
    ok_w, ok_h = abs(rw - 1) <= (TEXTILE_TOL if tex else SIZE_TOL), abs(rh - 1) <= SIZE_TOL
    ok = ok_w if tex else ok_h if tall else ok_w and ok_h
    big = (rw > 1 + (TEXTILE_TOL if tex else SIZE_TOL) and not tall) or (rh > 1 + SIZE_TOL and not tex)
    # sure: it has a body (a lamp is mostly air) and an outline that lies on edges of the picture. A soft thing has no shape to hold it to
    sure = edges >= 0.5 and (lamp or fill >= 0.5) and piece['kind'] != 'throw'
    hidden = bool(piece.get('hidden'))
    at = place_of(m, ex, piece, photo.shape[0])
    covers = hides(photo, toned, m, piece, stays, old)
    r.update(found=True, measured=ex, w_ratio=r3(rw), h_ratio=r3(rh), by_height=bool(tall), fill=r3(fill), outline_on_edges=r3(edges, 2), moved_px=at['px'], place=at, hides=covers, hidden=hidden, sure=bool(sure))
    if tilt:
        r['tilt_deg'] = r3(tilt, 1)
    # what furniture hides can only read smaller: too big is too big, and a size that is right is right
    r['size_gate'] = 'eye' if not sure else 'pass' if ok else 'fail' if big or not hidden else 'eye'
    if not sure:  # nor is its place, then
        at['gate'] = 'pass' if at['gate'] == 'pass' else 'eye'
        for c in covers:
            c['gate'] = 'eye'
    wide_lamp = sure and tall and abs(rw - 1) > TALL_W
    r['gate'] = worse(r['size_gate'], at['gate'], 'eye' if wide_lamp else 'pass', *(c['gate'] for c in covers))
    why = [] if sure else ['its outline is not clear in the picture']
    why += [at['why']] if at.get('why') else []
    why += [f'its shade reads x{rw:.2f} wide: against its studio photo, by eye'] if wide_lamp else []
    why += [f"it covers {c['kind']} {c['id']}, which stays ({100 * c['share']:.0f}%)" for c in covers]
    if why:
        r['why'] = '; '.join(why)
    return r, m


# ---------------------------------------------------------------- 5. what had to leave
def ring_offset(now, truth, m, skip):
    """the result's tone against the truth's in a ring around a place that was emptied: the median Lab offset (truth - result)
    and its dE00. A new lamp lights the sofa beside it and a new cushion shades it: that is around the place too, and it is
    not what stands in it"""
    ring = grow(m, 61) & ~grow(m, 13) & ~skip
    d = (lab(blur(truth, 2)) - lab(blur(now, 2)))[ring]
    if len(d) < 300:
        return np.zeros(3), None
    med = np.median(d, 0)
    calm = np.abs(d - med).max(1) < 8  # not a shadow's edge, not a thing that changed
    off = np.median(d[calm], 0) if calm.sum() > 100 else med
    ref = lab(blur(truth, 2))[ring].mean(0)
    return off, r3(de00(ref[None], (ref - off)[None])[0], 2)


def shifted(im, off):
    return np.clip(cv2.cvtColor((lab(im) + np.float32(off)).astype(np.float32), cv2.COLOR_Lab2BGR) * 255, 0, 255)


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


def measure_out(photo, toned, out, region, new, truth, others=None):
    """one thing that had to leave, where no new piece stands on its place. others: where the other old things stood"""
    s = window(region, 45)
    p, t, m, reg, nw = photo[s], toned[s], out['mask'][s], region[s], new[s]
    tr = None if truth is None else truth[s]
    r = dict(id=out['id'], kind=out['kind'], action=out['action'])
    if tr is not None:
        off, r['ring_dE'] = ring_offset(t, tr, m, nw | (others[s] if others is not None else False))
        if r['ring_dE'] is not None and 0.3 < r['ring_dE'] <= 8:
            t = shifted(t, off)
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
    """The guide's two colours where the photo has none: magenta (what comes in) and cyan (what goes out). A hard gate: a
    picture with a mark of ours in it is not shown to anybody. `marks` says where the biggest are"""
    left = guide_px(result) & ~grow(guide_px(photo), 15)
    left = cv2.morphologyEx(left.astype(np.uint8), cv2.MORPH_OPEN, K(3))
    n, l, st, _ = cv2.connectedComponentsWithStats(left)
    marks = sorted(([int(v) for v in st[i, :4]] + [int(st[i, 4])] for i in range(1, n) if st[i, 4] >= 12), key=lambda b: -b[4])
    px = int(sum(b[4] for b in marks))
    return dict(px=px, marks=[b[:4] for b in marks[:6]], gate='pass' if px <= 0.00002 * result.shape[0] * result.shape[1] else 'fail')


# ---------------------------------------------------------------- 6. where the result really differs, around what was planned
def near(m, r):
    """within r px of a mask: round, as a shadow is, never a rectangle's corner"""
    return cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5) <= r if m.any() else np.zeros(m.shape, bool)


def hood(shape, t, mask=None):
    """How far the change of one planned thing may run from it: a soft limit, 1 at the thing and 0 where its neighbourhood
    ends. A lamp's light reaches 0.6 of its height or one and a half of its width; the shadow of any other thing 0.6 of its
    long side (a cushion shades the sofa's back a third of its width away, measured). Wide on purpose: what is pasted is
    the change itself, and the neighbourhood only says where a change still belongs to the thing.
    t: {box, mount, lamp?}; mask: where it really is."""
    x, y, w, h = t['box']
    core = box_mask(shape, t['box'])
    if mask is not None:
        core = core | mask
    r = max(0.6 * h, 1.5 * w) if t.get('lamp') else max(24.0, 0.6 * max(w, h))
    d = cv2.distanceTransform((~core).astype(np.uint8), cv2.DIST_L2, 5)
    return np.clip((r - d) / min(48.0, 0.6 * r), 0, 1).astype(np.float32)


def feather(zone, seeds, limit):
    """how much of the result each pixel takes: all of it inside the zone, none 12 px outside, and nothing ends in a line"""
    a = blur(near(zone, 4).astype(np.float32), 4.0)
    if seeds.any():
        a = np.maximum(a, blur(near(seeds, 3).astype(np.float32), 0.8))
    return np.clip(a, 0, 1) * limit


def changed_zone(photo, toned, seeds, limit):
    """Where the result really differs from the photo, around what was planned: the things themselves (`seeds`), and every
    change in their neighbourhood (`limit`, hood()) that is more than the grain: a shadow, a light, the wall behind a thing
    that left. Not a rectangle: the zone ends where the change ends. (zone, the same change where it runs on past the
    neighbourhood, the record)"""
    fine, coarse = change(photo, toned, 1.2), change(photo, toned, 4.0)
    weak = cv2.morphologyEx(((coarse > LO) | (fine > 3 * LO)).astype(np.uint8), cv2.MORPH_OPEN, K(3)) > 0
    strong = (coarse > HI) | (fine > 3 * HI)
    inside = limit > 0
    n, l = cv2.connectedComponents(((weak & inside) | seeds).astype(np.uint8))
    hits = np.bincount(l[strong & inside], minlength=n)
    ids = np.union1d(np.unique(l[seeds]), np.nonzero(hits >= 30)[0])
    zone = np.isin(l, ids[ids > 0])
    zone = cv2.morphologyEx(zone.astype(np.uint8), cv2.MORPH_CLOSE, K(7)) > 0
    # the same change, followed past the neighbourhood: a whole wall made warm is a failure of the result, not a thing to hide
    n, l = cv2.connectedComponents((weak | zone).astype(np.uint8))
    ids = np.unique(l[zone])
    past = np.isin(l, ids[ids > 0]) & ~inside
    b = 6
    past[:b], past[-b:], past[:, :b], past[:, -b:] = False, False, False, False
    px, share = int(past.sum()), float(past.sum() / max(1, zone.sum() + past.sum()))
    rec = dict(zone_px=int(zone.sum()), past_px=px, past_share=r3(share), past_of_picture=r3(px / past.size, 4))
    rec['gate'] = 'fail' if px > PAST[0] * past.size and share > PAST[1] else 'pass'
    if rec['gate'] == 'fail':
        ys, xs = np.nonzero(past)
        rec.update(why='the change runs far past what was planned', past_box=[int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)])
    return zone, past, rec


def unasked(photo, toned, zone, masks, old, pieces):
    """What came with the pieces and nobody asked for, inside the zone. A dark patch with a hard edge: the photo made darker
    by a third or more (a shadow in a lamp's warm light is warm too), flat inside, with a rim that steps: a hard shadow, where
    a soft one was asked for. A thin dark line by a lamp, on what was seen in the photo: a cord (where an old thing stood,
    nobody can tell a cord from a seam of the floor). Remarks for the eye, never a gate."""
    none = np.zeros(photo.shape[:2], bool)
    got = np.any(masks or [none], 0)
    if not zone.any() or not got.any():
        return []
    s = window(zone, 6)
    p, t, zn = photo[s], toned[s], zone[s]
    gain, tint, step = light_of(p, t)
    oldn = near(old, 5)[s]
    small = min((q['box'][2] * q['box'][3] for q in pieces), default=1e9)
    at = lambda st, i: [int(st[i, 0] + s[1].start), int(st[i, 1] + s[0].start), int(st[i, 2]), int(st[i, 3])]
    out = []
    dim = cv2.morphologyEx((zn & ~near(got, 5)[s] & ~oldn & (gain < -0.35) & (gain > -2.0) & (tint < 0.9)).astype(np.uint8), cv2.MORPH_OPEN, K(9))
    n, l, st, _ = cv2.connectedComponentsWithStats(dim)
    for i in range(1, n):
        if st[i, 4] < max(900, 0.12 * small):
            continue
        c = l == i
        rim = grow(c, 7) & ~(cv2.erode(c.astype(np.uint8), K(7)) > 0) & ~near(got, 9)[s] & ~oldn
        hard = float((step[rim] > 0.03).mean()) if rim.sum() > 50 else 0.0
        flat = float(np.median(step[cv2.erode(c.astype(np.uint8), K(9)) > 0])) if st[i, 4] > 400 else 1.0
        if hard >= 0.15 and flat < 0.02:
            out.append(dict(what='a dark patch with a hard edge (a hard shadow?)', box=at(st, i), px=int(st[i, 4]), darker=r3(1 - float(np.exp(np.median(gain[c]))), 2), hard_rim=r3(hard, 2)))
    L, Lp = lab(blur(t, 0.8))[..., 0], lab(blur(p, 0.8))[..., 0]
    for m, q in zip(masks, pieces):
        if not q.get('lamp') or not m.any():
            continue
        by = near(m, 1.5 * q['box'][2])[s]
        dark = (zn & by & ~oldn & (Lp - L > 12) & (L < 45)).astype(np.uint8)
        thick = cv2.morphologyEx(dark, cv2.MORPH_OPEN, K(7))
        seam = (blur(Lp, 3.0) - Lp > 2.5).astype(np.uint8)  # a line the photo had already, made darker by a shadow
        hair = cv2.morphologyEx(dark & ~cv2.dilate(thick, K(9)) & ~cv2.dilate(seam, K(3)), cv2.MORPH_CLOSE, K(3))  # nor the thin end of a leg
        n, l, st, _ = cv2.connectedComponentsWithStats(hair)
        low = np.nonzero(m.any(1))[0]
        low = low[-1] - 0.04 * (low[-1] - low[0]) - s[0].start  # (the dark line where a base meets the floor is no cord)
        bits = [i for i in range(1, n) if max(st[i, 2], st[i, 3]) >= 15 and st[i, 4] <= 5 * max(st[i, 2], st[i, 3]) and st[i, 1] < low]  # a few px wide at most
        # a lamp on a thin stem has nothing but thin lines under its shade, and that is no cord: only beside a stand that is thick
        if int(thick.sum()) >= 150 and sum(max(st[i, 2], st[i, 3]) for i in bits) >= 45:
            x0, y0 = min(st[i, 0] for i in bits), min(st[i, 1] for i in bits)
            x1, y1 = max(st[i, 0] + st[i, 2] for i in bits), max(st[i, 1] + st[i, 3] for i in bits)
            out.append(dict(what='a thin dark line by the lamp (a cord?)', box=[int(x0 + s[1].start), int(y0 + s[0].start), int(x1 - x0), int(y1 - y0)], px=int(sum(st[i, 4] for i in bits))))
    return sorted(out, key=lambda o: -o['px'])[:6]


# ---------------------------------------------------------------- the whole reading of one result
def measure(photo, result, pieces, outs, light, truth=None, clean=None, squeeze=1.0, stays=()):
    """pieces: [{n, kind, mount, box, foot, lamp, hidden, foot_hidden, px_cm, replaces}]; outs: [{id, kind, action, mount, box, mask, lamp}];
    stays: [{id, kind, mask, exact}], what is kept (exact: False when only its box is known).
    Returns the record, and what finish() needs (None when the framing is lost)."""
    regs = [allowed(photo.shape, p, light) for p in pieces]
    oreg = [allowed(photo.shape, o, light) | grow(o['mask'], 13) for o in outs]
    none = np.zeros(photo.shape[:2], bool)
    inside = np.any(regs + oreg, 0) if regs or oreg else none
    warped, al = align(photo, result, inside, squeeze)
    head = dict(align=al, magenta=magenta(photo, result if al['method'] == 'none' else warped))
    if al['method'] == 'none':
        return dict(head, gate='fail', fails=['align'], eye=[], pieces=[], outs=[], room=None), None
    toned, head['tone'] = tone_of(photo, warped, ~inside)
    # a piece is read against the picture it was drawn on: the photo, where the old things still stand (`old`), or a clean pass
    base = clean if clean is not None else photo
    gone_from = np.any([o['mask'] for o in outs], 0) if outs else none
    old = none if clean is not None else gone_from
    rows, masks = [], []
    for i, p in enumerate(pieces):
        others = np.any([box_mask(photo.shape, q['box']) for k, q in enumerate(pieces) if k != i] or [none], 0) & ~box_mask(photo.shape, p['box'])
        r, m = measure_piece(base, toned, p, old, others, stays)
        rows.append(r)
        masks.append(m)
    # what is pasted: the things, and every real change around them
    seeds = np.any(masks + [grow(o['mask'], 5) for o in outs] or [none], 0)
    limits = [hood(photo.shape, p, m) for p, m in zip(pieces, masks)] + [hood(photo.shape, o, o['mask']) for o in outs]
    limit = np.max(limits, 0) if limits else np.zeros(photo.shape[:2], np.float32)
    zone, past, head['reach'] = changed_zone(photo, toned, seeds, limit)
    around = inside | (limit > 0)
    head['room'] = room_change(photo, toned, around)
    head['room']['dE_median_as_it_came'] = room_change(photo, warped, around).get('dE_median')
    head['unasked'] = unasked(photo, toned, zone, masks, gone_from, pieces)
    # the new pieces, their contact and their own shadow are not the old thing's ghost
    new = np.any([near(m, 9 + 0.12 * max(q['box'][2:])) for m, q in zip(masks, pieces)] or [none], 0)
    gone = []
    for k, o in enumerate(outs):
        here = [p for p in pieces if o['id'] in (p.get('replaces') or [])]
        mine = np.any([new] + [box_mask(photo.shape, p['box']) for p in here], 0)
        r = measure_out(photo, toned, o, oreg[k], mine, truth, np.any([q['mask'] for q in outs if q is not o] or [none], 0))
        # under the light of a new lamp the truth, which has no such lamp, cannot say what the wall's tone should be
        if r['gate'] == 'fail' and r.get('why') == 'back_dE' and r['back_dE'] <= 2 * BACK_DE and any(q.get('lamp') and (limits[i][o['mask']] > 0).any() for i, q in enumerate(pieces)):
            r.update(gate='eye', why='back_dE: a new lamp lights the place, and the truth has no such light')
        gone.append(r)
    found = sum(r['found'] for r in rows)
    fails = [n for n in ('align', 'tone', 'room', 'magenta', 'reach') if head[n]['gate'] == 'fail']
    fails += [f"size {r['n']}" for r in rows if (r['size_gate'] if r['found'] else 'fail') == 'fail']
    fails += [f"place {r['n']}" for r in rows if r['found'] and r['place']['gate'] == 'fail'] + [f"hides {r['n']}" for r in rows if r['found'] and any(c['gate'] == 'fail' for c in r['hides'])]
    fails += [f"out {r['id']}" for r in gone if r['gate'] == 'fail']
    eye = [f"piece {r['n']}" + (f": {r['why']}" if r.get('why') else '') for r in rows if r['gate'] == 'eye' or (r['found'] and r.get('why'))] + [f"out {r['id']}" for r in gone if r['gate'] == 'eye']
    eye += ['outside the changes'] if head['room']['changed'] else []
    eye += [f"not asked for: {u['what']}" for u in head['unasked']]
    if head['reach']['gate'] == 'pass' and head['reach']['past_px'] > 0.001 * past.size:
        eye.append(f"the change runs on past its neighbourhood ({head['reach']['past_px']} px)")
    rec = dict(head, pieces=rows, outs=gone, count=dict(expected=len(pieces), found=found), fails=fails, eye=eye,
               gate='fail' if fails else 'eye' if eye else 'pass', against='truth' if truth is not None else 'clean pass' if clean is not None else 'the photo alone')
    return rec, dict(warped=warped, toned=toned, masks=masks, zone=zone, past=past, seeds=seeds, limit=limit, limits=limits, can_refit=not outs)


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


def finish(photo, st, pieces, rows, outs):
    """The photo's own pixels everywhere, and from the result only where it really differs around what was planned: the
    things, their shadow and light, the wall behind what left (7.4). The limit follows the change and is soft; no rectangle.
    A piece 5-25% off is brought to its size around the point where it touches, when the place behind it is known (two
    passes, or a free place): in one pass, where an old thing stood, there is nothing to put behind it. (picture, records)"""
    cur, T = photo.astype(np.float32), st['toned']
    zone, seeds, limit = st['zone'], st['seeds'], st['limit']
    refit = [i for i, (p, r) in enumerate(zip(pieces, rows)) if r['found'] and p['mount'] != 'textile' and st['can_refit'] and r['sure'] and not r['hidden']
             and REFIT[0] < abs(r['h_ratio'] - 1) <= REFIT[1]]
    own = {}
    if refit:  # such a piece is kept out of the common paste and put in by itself, at its size
        _, l = cv2.connectedComponents(zone.astype(np.uint8))
        for i in refit:
            ids = np.unique(l[st['masks'][i] & zone])
            own[i] = np.isin(l, ids[ids > 0]) & (st['limits'][i] > 0)
        mine = np.any(list(own.values()), 0)
        zone, seeds = zone & ~mine, seeds & ~mine
    A = feather(zone, seeds, limit)[..., None]
    cur = cur * (1 - A) + T * A
    recs, masks = [], list(st['masks'])
    st['refitted'] = np.zeros(photo.shape[:2], bool)
    order = {'wall': 0, 'hang': 0, 'floor': 1, 'surface': 2, 'textile': 3}
    for i in sorted(range(len(pieces)), key=lambda i: order.get(pieces[i]['mount'], 1)):
        p, r = pieces[i], rows[i]
        rec = dict(n=p['n'], refit=None)
        recs.append(rec)
        if not r['found']:
            continue
        if i in own:
            x, y, w, h = r['measured']
            s = window(own[i] | masks[i], int(0.3 * max(w, h)) + 8)
            s = (slice(max(0, s[0].start), min(photo.shape[0], s[0].stop)), slice(max(0, s[1].start), min(photo.shape[1], s[1].stop)))
            c, t, k, zn = cur[s], T[s], masks[i][s], own[i][s]
            a = feather(own[i], masks[i], st['limits'][i])[s]
            ax, ay = x + w / 2 - s[1].start, y - s[0].start + (h / 2 if p['mount'] == 'wall' else 0 if p['mount'] == 'hang' else h)
            z = 1 / r['h_ratio']
            M = np.float32([[z, 0, ax * (1 - z)], [0, z, ay * (1 - z)]])
            mv = lambda im, b: cv2.warpAffine(im.astype(np.float32), M, (c.shape[1], c.shape[0]), flags=cv2.INTER_AREA if z < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=b)
            # the piece moves as a layer, its shadow and light as a factor over the photo: the wall behind stays the photo's wall
            f = np.clip((blur(t, 2) + 1) / (blur(c, 2) + 1), 0.3, 2.5)
            wgt = (zn & ~grow(k, 7)).astype(np.float32)
            den = blur(wgt, 6)
            fs = np.dstack([blur(f[..., q] * wgt, 6) / np.maximum(den, 1e-3) for q in range(3)])
            fs = 1 + (np.where(den[..., None] > 0.02, fs, 1) - 1) * a[..., None]
            a2 = np.clip(mv(blur(k.astype(np.float32), 0.8), 0), 0, 1)[..., None]
            cur[s] = np.where((limit[s] > 0)[..., None], c * mv(fs, (1, 1, 1)) * (1 - a2) + mv(t, (0, 0, 0)) * a2, c)
            rec['refit'] = r3(z)
            st['refitted'][s] = True
            m = np.zeros(masks[i].shape, bool)
            m[s] = mv(k, 0) > 0.5
            masks[i] = m
        m = masks[i]
        e = extent(m, p.get('lamp'))
        rec['after'] = dict(w_ratio=r3(e[2] / p['box'][2]), h_ratio=r3(e[3] / p['box'][3])) if e else None
        (s1, g1), (s0, g0) = detail(cur, m), detail(photo, near(m, 30) & ~near(m, 4))
        rec['sharp'], rec['grain'] = r3(s1 / s0, 2) if s1 and s0 else None, r3(g1 / g0, 2) if g1 and g0 else None
    final = np.clip(np.round(cur), 0, 255).astype(np.uint8)
    return final, recs


def straight_seams(photo, toned, final, skip=None):
    """Our own cut, if one shows: px on straight lines, 41 px or longer along the picture's axes, where the pasted picture
    steps and neither the result nor the photo does. A limit that follows the change leaves none (must be 0). skip: where
    a piece was brought to its size, and so stands on purpose where the result has none"""
    L = lambda im: blur(lab(im)[..., 0], 1.5)
    grad = lambda g: (np.abs(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)) / 8, np.abs(cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)) / 8)
    lp = L(photo)
    (dx, dy), (rx, ry), (px, py) = grad(L(final) - lp), grad(L(toned) - lp), grad(lp)
    n = 0
    for d, r, p, k in ((dx, rx, px, (1, 41)), (dy, ry, py, (41, 1))):  # a step across x runs along y, and the other way
        cut = (((d - r - 0.5 * p) > 0.3) & (True if skip is None else ~skip)).astype(np.uint8)
        n += int(cv2.morphologyEx(cut, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, k)).sum())
    return n


def outside_same(photo, final, st):
    """7.4, the promise itself: how many pixels outside every neighbourhood of a change differ from the photo (must be 0)"""
    return int((np.abs(photo.astype(int) - final.astype(int)).max(2)[st['limit'] <= 0] > 0).sum())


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
    for b in ((rec.get('room') or {}).get('changed') or []) + (rec.get('unasked') or []):
        x, y, w, h = b['box']
        cv2.rectangle(im, (x, y), (x + w, y + h), LOOK, 1)
    for x, y, w, h in rec['magenta'].get('marks') or []:
        cv2.rectangle(im, (x - 3, y - 3), (x + w + 3, y + h + 3), BAD, 1)
    return im


def lines_of(rec):
    a, m, t, z = rec['align'], rec.get('room') or {}, rec.get('tone') or {}, rec.get('reach') or {}
    out = [f"gate: {rec['gate']} (against {rec.get('against')})   fails: {', '.join(rec.get('fails') or []) or 'none'}   look: {', '.join(rec.get('eye') or []) or 'none'}",
           f"align {a['gate']}: shift {a.get('shift_px')} px (max {a.get('shift_max_px')}, raw {a.get('raw_shift_px')}), {a['inliers']} points   |   tone {t.get('gate')}: moved by dE {t.get('by_dE')} (dark {t.get('dark_dL')}, "
           f"mid {t.get('mid_dL')}, light {t.get('light_dL')} L*)   |   guide left: {rec['magenta']['px']} px",
           f"room {m.get('gate')}: dE00 median {m.get('dE_median')} (as it came {m.get('dE_median_as_it_came')}), p95 {m.get('dE_p95')}, over 6: {100 * (m.get('share_over_6') or 0):.1f}%, {len(m.get('changed') or [])} places   |   "
           f"reach {z.get('gate')}: {z.get('zone_px')} px pasted, {z.get('past_px')} px of the same change run past it ({100 * (z.get('past_share') or 0):.0f}%)   |   straight seams: {rec.get('straight_seam_px')} px"]
    for r in rec.get('pieces') or []:
        out.append(f"IN {r['n']} {r['kind']}: " + (f"width x{r['w_ratio']}, height x{r['h_ratio']}{' (held to its height)' if r['by_height'] else ''}: {r['size_gate']}{'' if r['sure'] else ' (not sure)'}, by {r['by']}, outline on edges {r['outline_on_edges']}, "
                                                    f"beside its place {r['place']['cm'] or r['moved_px']} {'cm' if r['place']['cm'] else 'px'}{'' if r['place']['line_pct'] is None else ', its line ' + format(r['place']['line_pct'], '+.1f') + '%'}: {r['place']['gate']}{', partly hidden' if r['hidden'] else ''}" + (f"  ({r['why']})" if r.get('why') else '') if r['found'] else 'NOT FOUND'))
    for r in rec.get('outs') or []:
        out.append(f"OUT {r['id']} {r['kind']}: {r['gate']}  " + ', '.join(f'{k} {r[k]}' for k in ('ghost', 'ghost_edge', 'ghost_shadow', 'back_dE', 'patch_dE', 'changed_dE') if r.get(k) is not None) + (f"  ({r['why']})" if r.get('why') else ''))
    for u in rec.get('unasked') or []:
        out.append(f"NOT ASKED FOR: {u['what']} at {u['box']}, {u['px']} px")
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
