"""edgefix.py (MOCK45, $0, code only): the edge operations of the MOCK45 layer fixes. Every function takes a straight-
alpha BGRA layer (uint8, the canvas) and returns a new array; nothing is written here.

  clean_edge   de-stair / de-tear: the 0.5 contour closed (fills notches, tears and holes up to `close_r` px), detached
               pieces under `min_px` dropped, then smoothed (Gaussian `sigma`, re-thresholded) and re-antialiased from the
               signed distance (a `ramp` px ramp). Only inside `roi`, and only within `max_move` px of the old contour.
               Pixels that gain coverage take the colour of the nearest solid pixel of the layer (alpha >= 0.95), so a
               new edge carries the product's own colour, never the plate's or black.
  decontam     a light or dark line in the alpha rim: the colour of the rim (inside `width` px of the contour, and the
               outer partial alpha) is replaced by the nearest interior colour (>= width px inside), its luminance moved
               to the local interior tone; alpha unchanged
  keep_shape   alpha lowered to an analytic shape (circles and polygons, 4x supersampled): drops what lies outside it
  fill_core    alpha raised to 255 inside an analytic shape where the layer already has coverage (a notched opaque core)
  one_sided_shadow  a cast shadow from the layer's silhouette: offset along the light direction, blurred, with a peak
               deficit; nothing on the side the light comes from
"""
from __future__ import annotations

import cv2
import numpy as np


def _sd(mask):
    """signed distance to the boundary of a bool mask, + inside (px)"""
    m = mask.astype(np.uint8)
    din = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    dout = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)
    return np.where(mask, din - 0.5, -(dout - 0.5))


def nearest_solid_rgb(L, solid):
    _, lab = cv2.distanceTransformWithLabels((~solid).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(solid)
    tab = np.zeros((lab.max() + 1, 3), np.uint8)
    tab[lab[ys, xs]] = L[ys, xs, :3]
    return tab[lab]


def clean_edge(L, roi, close_r=3, sigma=1.2, ramp=1.2, min_px=40, max_move=4, open_r=0):
    L = L.copy()
    a = L[..., 3].astype(np.float32) / 255
    inside = a >= 0.5
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * close_r + 1,) * 2)
    M = cv2.morphologyEx(inside.astype(np.uint8), cv2.MORPH_CLOSE, k) > 0
    if open_r:
        M = cv2.morphologyEx(M.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * open_r + 1,) * 2)) > 0
    n, lb, st, _ = cv2.connectedComponentsWithStats(M.astype(np.uint8), connectivity=8)
    for i in range(1, n):
        if st[i, 4] < min_px:
            M[lb == i] = False
    Ms = cv2.GaussianBlur(M.astype(np.float32), (0, 0), sigma) > 0.5
    sd = _sd(Ms)
    a_t = np.clip(0.5 + sd / ramp, 0, 1)
    # where to apply: inside the roi, near the old or the new contour, and not farther than max_move from the old one
    sd_old = _sd(inside)
    near = (np.abs(sd) <= ramp + 1) | (np.abs(sd_old) <= ramp + 1) | (Ms != inside)
    near &= np.abs(sd_old) <= max_move + ramp + 1
    # dropped pieces are dropped wherever they are in the roi
    dropped = inside & ~M
    sel = roi & (near | dropped)
    # also the partial-alpha pixels outside the new shape (the old soft rim) inside the roi
    sel |= roi & (a > 0) & (sd < -(ramp + 1)) & (np.abs(sd_old) <= max_move + ramp + 1)
    new_a = np.where(sel, a_t, a)
    new_a = np.where(roi & dropped & (sd < 0), 0, new_a)
    gain = (new_a > a + 1e-3) & (a < 0.95)
    if gain.any():
        rgb = nearest_solid_rgb(L, a >= 0.95)
        L[..., :3][gain] = rgb[gain]
    L[..., 3] = np.clip(new_a * 255 + .5, 0, 255).astype(np.uint8)
    return L


def decontam(L, roi, width=2.5, Lstar=None):
    L = L.copy()
    a = L[..., 3].astype(np.float32) / 255
    inside = a >= 0.5
    din = cv2.distanceTransform(inside.astype(np.uint8), cv2.DIST_L2, 5)
    core = din >= width + 0.5
    rim = roi & (a > 0) & ~core & (din <= width + 0.5)
    if not rim.any():
        return L
    near = nearest_solid_rgb(L, core).astype(np.float32)
    lum = lambda im: cv2.cvtColor(np.clip(im, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
    Lc = lum(L[..., :3].astype(np.float32))
    w = ((din > width + 0.5) & (din <= width + 6)).astype(np.float32)
    I = cv2.GaussianBlur(Lc * w, (0, 0), 4) / np.maximum(cv2.GaussianBlur(w, (0, 0), 4), 1e-4)
    Ln = lum(near)
    g = np.clip((I + 1) / (Ln + 1), 0.85, 1.18)[..., None]
    new = np.clip(near * g, 0, 255)
    L[..., :3][rim] = (new[rim] + .5).astype(np.uint8)
    return L


def shape_mask(shape, circles=(), polys=(), ss=4):
    H, W = shape
    big = np.zeros((H * ss, W * ss), np.uint8)
    for cx, cy, r in circles:
        cv2.circle(big, (int(round((cx + .5) * ss - .5)), int(round((cy + .5) * ss - .5))), int(round(r * ss)), 255, -1, cv2.LINE_8)
    for p in polys:
        pts = np.array([[(x + .5) * ss - .5, (y + .5) * ss - .5] for x, y in p], np.int32)
        cv2.fillPoly(big, [pts], 255)
    return cv2.resize(big.astype(np.float32) / 255, (W, H), interpolation=cv2.INTER_AREA)


def keep_shape(L, keep, roi):
    L = L.copy()
    a = L[..., 3].astype(np.float32)
    L[..., 3] = np.where(roi, np.minimum(a, keep * 255), a).round().astype(np.uint8)
    return L


def fill_core(L, core, roi):
    L = L.copy()
    a = L[..., 3].astype(np.float32)
    m = roi & (a > 0)
    L[..., 3] = np.where(m, np.maximum(a, core * 255), a).round().astype(np.uint8)
    return L


def one_sided_shadow(L, roi, dx, dy, sigma, peak, contact=0.0, contact_sigma=1.0):
    """S (uint8, 255 = no shadow): the silhouette shifted by (dx, dy), blurred, peak deficit `peak` (0-255 units), and an
    optional tight contact term (`contact` deficit, blur `contact_sigma`, shifted by a third of the offset)"""
    a = L[..., 3].astype(np.float32) / 255
    a = np.where(roi, a, 0)
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    sh = cv2.warpAffine(a, M, (a.shape[1], a.shape[0]), flags=cv2.INTER_LINEAR)
    d = cv2.GaussianBlur(sh, (0, 0), sigma) * peak
    if contact:
        M2 = np.float32([[1, 0, dx / 3], [0, 1, dy / 3]])
        c = cv2.GaussianBlur(cv2.warpAffine(a, M2, (a.shape[1], a.shape[0]), flags=cv2.INTER_LINEAR), (0, 0), contact_sigma) * contact
        d = 1 - (1 - d / 255) * (1 - c / 255)
        d = d * 255
    S = np.clip(255 - d + .5, 0, 255).astype(np.uint8)
    S[S >= 254] = 255
    return S


def local_rgb(L, solid, sigma=2.0):
    """the layer's own colour round each pixel: normalised convolution of the solid pixels (nearest solid where none)"""
    w = solid.astype(np.float32)
    rgb = L[..., :3].astype(np.float32)
    num = cv2.GaussianBlur(rgb * w[..., None], (0, 0), sigma)
    den = cv2.GaussianBlur(w, (0, 0), sigma)[..., None]
    out = np.where(den > 0.05, num / np.maximum(den, 1e-6), nearest_solid_rgb(L, solid).astype(np.float32))
    return np.clip(out + .5, 0, 255).astype(np.uint8)


def fill_gaps(L, roi, r=3, sigma=0.8, kernel=None):
    """fill-only: notches, tears and holes of the 0.5 contour up to r px closed; alpha only raised, only next to what was
    closed; the gained pixels take the layer's local solid colour. A good edge elsewhere is not touched"""
    L = L.copy()
    a = L[..., 3].astype(np.float32) / 255
    inside = a >= 0.5
    k = kernel if kernel is not None else cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
    M = cv2.morphologyEx(inside.astype(np.uint8), cv2.MORPH_CLOSE, k) > 0
    gain = M & ~inside & roi
    if not gain.any():
        return L, 0
    zone = (cv2.dilate(gain.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & roi
    a_t = cv2.GaussianBlur((inside | gain).astype(np.float32), (0, 0), sigma)
    a_t = np.where(inside | gain, np.maximum(a_t, 0.5 if sigma else 1.0), a_t)
    a_t = np.where(gain, 1.0, a_t)
    new_a = np.where(zone, np.maximum(a, a_t), a)
    up = (new_a > a + 1e-3) & (a < 0.9)
    rgb = local_rgb(L, a >= 0.9)
    L[..., :3][up] = rgb[up]
    L[..., 3] = np.clip(new_a * 255 + .5, 0, 255).astype(np.uint8)
    return L, int(gain.sum())


def drop_specks(L, roi, min_px=60):
    """alpha pieces not connected to the main body, inside the roi and smaller than min_px: dropped (alpha 0)"""
    L = L.copy()
    a = L[..., 3]
    n, lb, st, _ = cv2.connectedComponentsWithStats((a > 0).astype(np.uint8), connectivity=8)
    if n <= 2:
        return L, 0
    main = 1 + int(np.argmax(st[1:, 4]))
    k = 0
    for i in range(1, n):
        if i != main and st[i, 4] < min_px:
            m = (lb == i)
            if (m & roi).sum() == m.sum():
                a[m] = 0
                k += int(m.sum())
    L[..., 3] = a
    return L, k


def open_trim(L, roi, r=3, sigma=0.7):
    """lower-only: ragged fragments and spurs on the 0.5 contour up to r px opened away (erode, then dilate), inside the
    roi; the edge re-antialiased where it was cut. Alpha only lowered"""
    L = L.copy()
    a = L[..., 3].astype(np.float32) / 255
    inside = a >= 0.5
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
    M = cv2.morphologyEx(inside.astype(np.uint8), cv2.MORPH_OPEN, k) > 0
    cut = inside & ~M & roi
    frag = (a > 0) & ~inside & roi & ~(cv2.dilate(M.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
    zone = (cv2.dilate((cut | frag).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & roi
    a_t = cv2.GaussianBlur(M.astype(np.float32), (0, 0), sigma)
    a_t = np.where(M, np.maximum(a_t, 0.5), a_t)
    new_a = np.where(zone, np.minimum(a, a_t), a)
    L[..., 3] = np.clip(new_a * 255 + .5, 0, 255).astype(np.uint8)
    return L, int((cut | frag).sum())
