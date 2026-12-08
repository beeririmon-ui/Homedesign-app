#!/usr/bin/env python3
"""grade_m0med_fix1.py: the fix1 grade of M0-MED (QA M0MED-F1 = design review ח1; render-agent, 2026-12-08). 0 tokens.
Measured first (tools/measure in the hand-off): the lime in shade L* 47 (the three wall windows 50 / 38 / 50), the cotto 18, the beams
10, the reeds 23; the Bible (ch. 3, 7) and the brief (ch. 6): lime in shade 78-86, cotto 45-58, reeds 52-62, sun lime 95-97 with a
roll-off from 94, iron 10-22, the black point 12-15 only in the slit. The lime reads dark grey (b* +3..+7, not blue), so the lift is in L.
One function, run before the shared finish on the base (= the empty room), on every layer and (from the baked layers) on sets B and C:
 1. an exposure field c(x, y): a smooth multiplier in display space (it commutes with the multiply shadows and the straight-alpha
    'over'), from the lime's own low-pass L in shade, that takes 65 % of its spatial spread out (the upper right was 12 L under the rest);
 2. a tone curve on L* (monotone PCHIP, chroma scaled by (L'/L)^k so the lift does not grey the colours):
      room (the base and the fixed furniture): the lime 50 -> 81.5, toe 0 -> 11, shoulder 90 -> 96.3, 100 -> 98.5;
      products: a milder lift (50 -> 61), so a product keeps its SKU value under the brighter room (the white linen 66 -> 77, the rust
      31 -> 42) instead of being bleached with the lime;
      iron (the dark neutral pixels of the rack and the candle plates): no exposure, a toe only (0 -> 10, 20 -> 21);
 3. the beams (the base only, in the clay's beam ids): a further curve to median 41 and p05 >= 14 (ch1 step 3), the veins kept;
    the room's floor (cotto) x1.10 and reeds x1.08 more exposure (their own targets: 45-58 and 52-62); on the base only, the lime's
    low-pass (a*, b*) is pulled 60 % toward (0.8, +4.6) in shade (ch1 step 1: b* +3..+6, a* 0..+1.5), its texture kept;
 4. the view outside the window glass is not graded (Bible 7: up to 97, no burn).
Shadows are re-solved exactly: S' = G(S x below) / G(below) over the pre-grade composite below each layer; the lights the same way:
L' = (G(below + light, screen) - G(below)) / (1 - G(below)).
"""
import numpy as np
import cv2
from scipy.interpolate import PchipInterpolator

ROOM_PTS = [(0, 12), (5, 19.5), (10, 27.5), (20, 44), (30, 59), (40, 73), (46, 80.5), (52, 84.5), (60, 88.5), (70, 92), (80, 94.5),
            (90, 96.3), (96, 97.3), (100, 98.5)]
PROD_PTS = [(0, 12), (10, 19.5), (20, 30), (30, 41), (40, 51.5), (50, 61.5), (60, 70.5), (70, 78.5), (80, 86), (90, 92.5), (100, 98.5)]
IRON_PTS = [(0, 11), (5, 13), (10, 15.5), (20, 21), (30, 30.5), (40, 40), (100, 100)]
K_CHROMA = {"room": 0.5, "warm": 0.75, "prod": 0.6, "iron": 0.3}


def lut(points):
    x, y = zip(*points)
    f = PchipInterpolator(np.array(x, float), np.array(y, float))
    xs = np.linspace(0, 100, 2001)
    return xs, f(xs).astype(np.float32)


LUTS = {k: lut(v) for k, v in (("room", ROOM_PTS), ("prod", PROD_PTS), ("iron", IRON_PTS))}


def lab(a):
    return cv2.cvtColor(np.clip(a, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab)


def rgb(Lab):
    return np.clip(cv2.cvtColor(Lab.astype(np.float32), cv2.COLOR_Lab2RGB), 0, 1)


def curve(rgb01, kind, k=None):
    """the tone curve on L*, chroma scaled by (L'/L)^k (hue kept)"""
    Lab = lab(rgb01)
    L = Lab[..., 0]
    xs, ys = LUTS[kind]
    L2 = np.interp(L, xs, ys).astype(np.float32)
    kk = K_CHROMA[kind] if k is None else k
    s = np.power(np.maximum(L2, 0.5) / np.maximum(L, 0.5), kk)
    s = np.clip(s, 0.6, 3.0)
    if isinstance(kk, np.ndarray):
        pass
    out = np.dstack([L2, Lab[..., 1] * s, Lab[..., 2] * s])
    return rgb(out)


def apply(rgb01, F, kind, iron_w=None, warm_w=None, beams=False):
    """G on a display-space RGB (float 0..1, canvas size): exposure field, then the curve of its class.
    F: the fields (c, outside, beam_w, beam_lut); kind: 'room' or 'prod'; iron_w: per-pixel iron weight (0..1) for the iron layers;
    warm_w: the floor / beams / reeds weight (their chroma exponent 0.75 instead of 0.5) for the room."""
    c = F["c"] * (F["extra"] if (kind == "room" and F.get("extra") is not None) else 1.0)
    x = np.clip(rgb01 * c[..., None], 0, 1)
    if kind == "room":
        if warm_w is not None:
            k = K_CHROMA["room"] + (K_CHROMA["warm"] - K_CHROMA["room"]) * warm_w
            y = curve(x, "room", k)
        else:
            y = curve(x, "room")
        if beams and F.get("beam_w") is not None:
            bw = F["beam_w"][..., None]
            Lb = lab(y)
            Lb2 = Lb.copy()
            Lb2[..., 0] = np.interp(Lb[..., 0], F["beam_lut"][0], F["beam_lut"][1])
            sc = np.clip(np.power(np.maximum(Lb2[..., 0], 0.5) / np.maximum(Lb[..., 0], 0.5), 0.75), 0.6, 3)
            Lb2[..., 1] *= sc
            Lb2[..., 2] *= sc
            y = y * (1 - bw) + rgb(Lb2) * bw
    else:
        y = curve(x, "prod")
        if iron_w is not None:
            yi = curve(np.clip(rgb01, 0, 1), "iron")           # no exposure on the iron
            w = iron_w[..., None]
            y = y * (1 - w) + yi * w
    ow = F["outside"][..., None]
    return np.clip(y * (1 - ow) + np.clip(rgb01, 0, 1) * ow, 0, 1)


def iron_weight(rgb01, alpha):
    """the dark, neutral pixels of an iron product (the tube, the rails, the plates): L < 22 and C < 9, soft"""
    Lab = lab(rgb01)
    L, C = Lab[..., 0], np.hypot(Lab[..., 1], Lab[..., 2])
    w = np.clip((24 - L) / 8, 0, 1) * np.clip((11 - C) / 5, 0, 1)
    return (w * (alpha > 0)).astype(np.float32)


def exposure_field(B, lime, sun, outside, spread_keep=0.2, sigma=90):
    """c(x, y) from the lime in shade: its low-pass L (normalized blur) is pulled 65 % toward its median; c is the display-space
    multiplier that does it (via the sRGB luminance), spread over the frame by a wide normalized blur; 1 in the view outside"""
    L = lab(B)[..., 0]
    w = (lime & ~sun & ~outside).astype(np.float32)

    def nb(img, wt, s):
        f = 4
        h, ww = img.shape
        im = cv2.resize(img * wt, (ww // f, h // f), interpolation=cv2.INTER_AREA)
        wi = cv2.resize(wt, (ww // f, h // f), interpolation=cv2.INTER_AREA)
        num, den = cv2.GaussianBlur(im, (0, 0), s / f), cv2.GaussianBlur(wi, (0, 0), s / f)
        r = num / np.maximum(den, 1e-5)
        return cv2.resize(r, (ww, h), interpolation=cv2.INTER_LINEAR), cv2.resize(den, (ww, h), interpolation=cv2.INTER_LINEAR)

    m, den = nb(L.astype(np.float32), w, sigma)
    med = float(np.median(m[w > 0]))
    t = med + spread_keep * (m - med)

    def enc(Lv):
        Y = np.where(Lv > 8, ((Lv + 16) / 116) ** 3, Lv / 903.3)
        return np.where(Y <= 0.0031308, 12.92 * Y, 1.055 * np.power(np.maximum(Y, 0), 1 / 2.4) - 0.055)

    c_l = enc(t) / np.maximum(enc(m), 1e-3)
    c_far, _ = nb(c_l.astype(np.float32), np.clip(den / max(float(den.max()), 1e-6), 0, 1).astype(np.float32), 260)
    sup = np.clip(den / (0.5 * float(np.median(den[w > 0]))), 0, 1)
    c = c_l * sup + c_far * (1 - sup)
    c = np.clip(c, 0.85, 1.6).astype(np.float32)
    c = np.where(outside, 1.0, c)
    return c.astype(np.float32), dict(lime_median_L=round(med, 1), spread_keep=spread_keep, sigma_px=sigma,
                                      c_p05=round(float(np.percentile(c, 5)), 3), c_p50=round(float(np.median(c)), 3),
                                      c_p95=round(float(np.percentile(c, 95)), 3))


def beam_lut(Lvals, target_med=41.0, target_p05=15.0):
    """a monotone curve that takes the beams' graded median to 41 and their p05 to 15 (ch1 step 3), identity from 75"""
    m, p5 = float(np.median(Lvals)), float(np.percentile(Lvals, 5))
    pts = sorted({(0.0, min(target_p05 - 4, 12.0)), (max(p5, 1.0), target_p05), (m, target_med), (75.0, 75.0), (100.0, 100.0)})
    xs, ys = zip(*pts)
    ys = np.maximum.accumulate(np.array(ys))
    f = PchipInterpolator(np.array(xs), ys)
    gx = np.linspace(0, 100, 2001)
    return [gx.astype(np.float32), f(gx).astype(np.float32)], dict(before_median=round(m, 1), before_p05=round(p5, 1))
