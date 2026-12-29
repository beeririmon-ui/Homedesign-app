"""wheel_color.py: more colours for the wheels, in code ($0, FB151, WHEEL-COLOR 2026-12-29).

An option of the same product in another colour the supplier sells is made from an approved layer of that product in the frame:
  target = the SKU's colour (the card's measured hex) x the light of the frame at that spot (K: an approved layer's colour / its own SKU colour)
  pixel  = target x (pixel / the layer's main colour) ^ g, in linear light: the folds, the weave and the shade stay. g < 1 only when the cloth
           gets lighter (light cloth fills its own folds); a soft shoulder keeps the highlights under the clip.
The alpha and the shadow are the source layer's, so RND2 is 0 outside the source's own region. product_mask keeps the px of the room
that the cut left in the layer (a margin, a chair, a ring, a label) as they are, so the colour does not run onto them."""
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import fb148_edge as ED  # noqa: E402

lin = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)  # noqa: E731
srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - 0.055)  # noqa: E731
YW = np.array([0.0722, 0.7152, 0.2126])                                      # BGR


def lab(bgr8):
    return cv2.cvtColor(bgr8.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)


def lab_lin(c):
    return np.clip(lin(cv2.cvtColor(np.float32(c)[None, None], cv2.COLOR_LAB2BGR)[0, 0].astype(np.float64)), 1e-4, 1)


def lin_lab(v):
    return cv2.cvtColor(np.float32(srgb(np.clip(v, 0, 1)))[None, None], cv2.COLOR_BGR2LAB)[0, 0].astype(np.float64)


def main_colour(bgr8, m):
    """the median Lab of the lit body: the 30-80 L* percentile band of the region"""
    px = lab(bgr8)[m]
    lo, hi = np.percentile(px[:, 0], [30, 80])
    return np.median(px[(px[:, 0] >= lo) & (px[:, 0] <= hi)], 0).astype(np.float64)


def core(L, band=6):
    a = (L[..., 3] > 250).astype(np.uint8)
    d = cv2.distanceTransform(a, cv2.DIST_L2, 5)
    m = d > band
    return m if m.sum() > 400 else a > 0


def product_mask(L, under, cur, exclude=(), include=(), tol=1.0, outline=None):
    """1 = the product, 0 = what the cut kept of the room round it (margins, baked shade, a chair, a ring, a sewn label).
    GrabCut in Lab, seeded by two facts: a px equal to the room under the layer is room, a px of the product's own hue is product."""
    a = L[..., 3]
    im = np.where(a[..., None] > 0, L[..., :3], under).astype(np.uint8)
    q, u = lab(cv2.GaussianBlur(im, (0, 0), 1.0)), lab(cv2.GaussianBlur(under, (0, 0), 1.0))
    dr = cv2.GaussianBlur(np.linalg.norm(q - u, axis=2), (0, 0), 1.5)
    # hue and saturation against the product's own, the lightness free inside a wide band
    l_ = np.clip(q[..., 0] / max(cur[0], 1), .35, 1.8)
    dc = np.linalg.norm(q[..., 1:] - cur[1:] * l_[..., None], axis=2) / (4.5 + 0.18 * np.hypot(*cur[1:])) / tol
    dl = np.where(q[..., 0] < cur[0], (cur[0] - q[..., 0]) / (0.62 * cur[0]), (q[..., 0] - cur[0]) / max(30, .5 * (100 - cur[0])))
    dc = cv2.GaussianBlur(np.maximum(dc, dl), (0, 0), 1.2)
    g = np.full(a.shape, cv2.GC_PR_BGD, np.uint8)
    g[(dc < 1.0) & (dr > 5)] = cv2.GC_PR_FGD
    g[(dc < 0.6) & (dr > 11)] = cv2.GC_FGD
    g[(dc > 2.2) | (dr < 2.0)] = cv2.GC_BGD
    g[a < 12] = cv2.GC_BGD
    if outline:                                              # the product's outline by eye: only a narrow band round it stays open
        polys, er, di = outline
        m = np.zeros(a.shape, np.uint8)
        for P in polys:
            cv2.fillPoly(m, [np.array(P, np.int32)], 1)
        el = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))  # noqa: E731
        out_ = cv2.dilate(m, el(di)) == 0
        g[(g == cv2.GC_FGD) & (m == 0)] = cv2.GC_PR_FGD
        g[(m > 0) & (g == cv2.GC_BGD)] = cv2.GC_PR_FGD
        g[(cv2.erode(m, el(er)) > 0) & (a >= 12)] = cv2.GC_FGD
        g[out_ | (a < 12)] = cv2.GC_BGD
    for P in include:
        m = np.zeros(a.shape, np.uint8)
        cv2.fillPoly(m, [np.array(P, np.int32)], 1)
        g[(m > 0) & (a >= 12)] = cv2.GC_FGD
    for P in exclude:
        m = np.zeros(a.shape, np.uint8)
        cv2.fillPoly(m, [np.array(P, np.int32)], 1)
        g[m > 0] = cv2.GC_BGD
    if (g == cv2.GC_FGD).sum() + (g == cv2.GC_PR_FGD).sum() > 200:
        cv2.grabCut(cv2.cvtColor(im, cv2.COLOR_BGR2LAB), g, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    m = ((g == 1) | (g == 3)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m)
    if n > 1:
        big = st[1:, 4].max()
        m = np.isin(lb, 1 + np.nonzero(st[1:, 4] > max(60, .01 * big))[0]).astype(np.uint8)
    hard = out_.astype(np.uint8) if outline else np.zeros(a.shape, np.uint8)
    for P in exclude:
        cv2.fillPoly(hard, [np.array(P, np.int32)], 1)
    n, lb, st, _ = cv2.connectedComponentsWithStats((1 - m) * (a > 0).astype(np.uint8), connectivity=4)
    for i in range(1, n):                                    # the holes of the weave are the product's own shade; a bright patch (the label) is not
        x, y, w, h, s_ = st[i]
        c = lb[y:y + h, x:x + w] == i
        if s_ < 900 and not hard[y:y + h, x:x + w][c].any():
            ring = cv2.dilate(c.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~c
            inside = m[y:y + h, x:x + w][ring].mean() if ring.any() else 0
            if inside > .8 and (s_ < 60 or np.median(q[y:y + h, x:x + w, 0][c]) < cur[0] + 12):
                m[y:y + h, x:x + w][c] = 1
    # the soft alpha rim beside the product goes with it
    rim = (a > 0) & (a < 250) & (cv2.dilate(m, np.ones((7, 7), np.uint8)) > 0) & (hard == 0)
    m[rim] = 1
    af = (a > 0).astype(np.float32)
    w = cv2.GaussianBlur(m.astype(np.float32) * af, (0, 0), .9) / np.maximum(cv2.GaussianBlur(af, (0, 0), .9), 1e-3)
    return np.where(a > 0, np.clip(w, 0, 1), 0.0)


def dye(L, cur, target, weight, gamma=None):
    """L BGRA uint8; cur, target: linear BGR of the main colour now and wanted"""
    rgb = L[..., :3].astype(np.float64) / 255
    I = np.maximum(lin(rgb), 1e-5)
    yc, yt = float(cur @ YW), float(target @ YW)
    up = yt / yc
    g = gamma if gamma is not None else (float(np.clip(1 - 0.22 * np.log2(up), .55, 1)) if up > 1 else 1.0)
    Y = I @ YW
    r = Y / yc
    chroma = (I / cur) / np.maximum(r, 1e-5)[..., None]                        # the warm and cool sides of the folds
    a = (L[..., 3] > 0).astype(np.float32)
    s = 2.0 if up > 1.3 else 0.8
    n = np.maximum(cv2.GaussianBlur(a, (0, 0), s), 1e-3)[..., None]
    chroma = cv2.GaussianBlur((np.clip(chroma, .3, 3) * a[..., None]).astype(np.float32), (0, 0), s) / n
    dist = cv2.distanceTransform((weight > .5).astype(np.uint8), cv2.DIST_L2, 5)
    chroma = np.clip(chroma, .6, 1.6) ** (0.25 * np.clip((dist - 2) / 6, 0, 1))[..., None]      # none in the rim, where the px is a mix with the room
    o = target * (r ** g)[..., None] * chroma
    yo = o @ YW
    k, top = 0.62, 0.88
    ys = np.where(yo > k, k + (top - k) * (1 - np.exp(-(yo - k) / (top - k))), yo)
    o = np.clip(o * (ys / np.maximum(yo, 1e-6))[..., None], 0, 1)
    new = srgb(o) * weight[..., None] + rgb * (1 - weight[..., None])
    out = L.copy()
    out[..., :3] = np.where(L[..., 3:4] > 0, np.clip(np.rint(new * 255), 0, 255), 0).astype(np.uint8)
    return out, round(g, 3), int(((o > 0.995).any(2) & (L[..., 3] > 0)).sum())


def read(p):
    im = cv2.imread(os.path.join(REPO, p), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise FileNotFoundError(p)
    return im


def plate(m):
    im = read(m['plate'])[..., :3]
    W, H = m['canvas']
    return im if im.shape[:2] == (H, W) else cv2.resize(im, (W, H), interpolation=cv2.INTER_LANCZOS4)


def compose(base, items, lights=(), skip_light=()):
    o = base.astype(np.float64)
    T = np.zeros(base.shape[:2])
    for L, S in items:
        s = S.astype(np.float64) / 255
        o *= s[..., None] if s.ndim == 2 else s[..., :3]
        a = L[..., 3:4].astype(np.float64) / 255
        o = L[..., :3] * a + o * (1 - a)
    for G in lights:
        g = G[..., :3].astype(np.float64)
        if G.shape[2] == 4:
            g = g * (G[..., 3:4] / 255.0)
        o = 255 - (255 - o) * (255 - g) / 255
    return np.clip(o + .5, 0, 255).astype(np.uint8)


gates = ED.gates
