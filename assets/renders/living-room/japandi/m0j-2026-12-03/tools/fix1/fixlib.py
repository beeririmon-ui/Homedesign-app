"""fixlib.py: shared helpers for the M0-J fix1 round (render-agent, 2026-12-04). 0 tokens."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

M0J = "/home/user/homedesign-app/assets/renders/living-room/japandi/m0j-2026-12-03"
SPD = "/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad"
FIX = SPD + "/m0j/fix1"
sys.path.insert(0, os.path.join(M0J, "tools"))
import split_m0j as SP  # noqa: E402

MASKS = SPD + "/m0j/hero/masks.npz"
SEG = SPD + "/m0j/hero/seg-full.npz"
H, W = 1530, 2720


def rgb(p):
    return np.asarray(Image.open(p).convert("RGB"))


def rgba(p):
    return np.asarray(Image.open(p).convert("RGBA"))


def save(a, p):
    Image.fromarray(a).save(p, optimize=True)


def manifest(name="manifest.json"):
    return json.load(open(os.path.join(M0J, "layers", name)))


def load_stack(man, over=None):
    """over: {slot: (layer_path_rel, shadow_path_rel)}, {'__base__': rel to layers/}, {'__light__': {lamp: rel}}"""
    over = over or {}
    base = rgb(os.path.join(M0J, "layers", over.get("__base__", man["base"])))
    lay = []
    for e in man["layers"]:
        lp, sp = over.get(e["slot"], (e["layer"], e["shadow"]))
        lay.append((e["slot"], rgba(os.path.join(M0J, lp)), rgb(os.path.join(M0J, sp))))
    lo = over.get("__light__", {})
    li = [(l["lamps"][0], rgb(os.path.join(M0J, lo.get(l["lamps"][0], l["file"])))) for l in man["light"]]
    return base, lay, li


def pane_polys():
    """the two glass panes of the ribbon window in the canvas (inner frame edges measured on plate-PJ.png, 2 px inset)"""
    top = lambda x: 563 + 0.248 * x + 2
    topR = lambda x: 655 + 0.223 * (x - 375) + 2
    bot = lambda x: 1194 - 0.108 * x - 2
    botR = lambda x: 1154 - 0.109 * (x - 380) - 2
    L = np.float32([[0, top(0)], [325, top(325)], [325, bot(325)], [0, bot(0)]])
    R = np.float32([[370, topR(370)], [617, topR(617)], [617, botR(617)], [370, botR(370)]])
    return L, R


def pane_mask(polys=None):
    m = np.zeros((H, W), np.uint8)
    for p in (polys or pane_polys()):
        cv2.fillPoly(m, [np.round(p).astype(np.int32)], 1)
    return m.astype(bool)


def lab(a8):
    return cv2.cvtColor(a8.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)


def base_for(target8, layers, lights, region, base8):
    """the base values that make the composite equal target8 at region pixels (where the layers above leave the base visible);
    elsewhere base8. compose: per layer acc*=S, acc=acc*(1-a)+L*a; then screen with each light x (1 - every alpha)."""
    t = target8.astype(np.float32) / 255
    aa = np.zeros(t.shape[:2], np.float32)
    for k, L8, S8 in layers:
        aa = 1 - (1 - aa) * (1 - L8[..., 3].astype(np.float32) / 255)
    prod = np.ones_like(t)
    for k, G8 in lights:
        prod *= 1 - G8.astype(np.float32) / 255 * (1 - aa)[..., None]
    acc = 1 - (1 - t) / np.maximum(prod, 1e-3)
    ok = np.ones(t.shape[:2], bool)
    for k, L8, S8 in reversed(layers):
        a = L8[..., 3:4].astype(np.float32) / 255
        acc = (acc - L8[..., :3].astype(np.float32) / 255 * a) / np.maximum(1 - a, 1e-3)
        ok &= a[..., 0] < 0.98
        acc = acc / np.maximum(S8.astype(np.float32) / 255, 1e-3)
    out = base8.astype(np.float32).copy()
    r = region & ok
    out[r] = np.clip(acc[r] * 255, 0, 255)
    return np.clip(np.rint(out), 0, 255).astype(np.uint8), int((region & ~ok).sum())


def continue_along(img, hole, band, d, max_t=260, sides=(1, -1)):
    """fill hole & band by sampling along +-d to the first clean pixel of the band (bilinear, distance-weighted)."""
    out = img.astype(np.float32).copy()
    ys, xs = np.nonzero(hole & band)
    if len(ys) == 0:
        return out, 0
    d = np.float32(d) / np.linalg.norm(d)
    acc = np.zeros((len(ys), img.shape[2]), np.float32)
    wsum = np.zeros(len(ys), np.float32)
    ok = band & ~hole
    src = img.astype(np.float32)
    for s in sides:
        found = np.zeros(len(ys), bool)
        for t in range(1, max_t):
            px, py = xs + s * t * d[0], ys + s * t * d[1]
            xi, yi = np.clip(np.round(px).astype(int), 0, img.shape[1] - 1), np.clip(np.round(py).astype(int), 0, img.shape[0] - 1)
            hit = ~found & ok[yi, xi]
            if hit.any():
                v = cv2.remap(src, px[hit].reshape(-1, 1).astype(np.float32), py[hit].reshape(-1, 1).astype(np.float32),
                              cv2.INTER_LINEAR).reshape(-1, img.shape[2])
                acc[hit] += v / t
                wsum[hit] += 1.0 / t
                found |= hit
            if found.all():
                break
    good = wsum > 0
    out[ys[good], xs[good]] = acc[good] / wsum[good, None]
    return out, int((~good).sum())


def scale_layer_part(rgb, a, scale, about):
    """premultiplied scale of (rgb float 0..1, alpha) about a point, with the 0.45 px blur when it shrinks"""
    pm = np.dstack([rgb * a[..., None], a]).astype(np.float32)
    if scale < 1:
        pm = cv2.GaussianBlur(pm, (0, 0), 0.45)
    ax, ay = about
    M = np.float32([[scale, 0, ax - scale * ax], [0, scale, ay - scale * ay]])
    pw = cv2.warpAffine(pm, M, (pm.shape[1], pm.shape[0]), flags=cv2.INTER_LINEAR, borderValue=0)
    na = pw[..., 3]
    return np.where(na[..., None] > 1e-4, pw[..., :3] / np.maximum(na[..., None], 1e-4), 0), na, M


def hero_layer(mask):
    """a product layer exactly as split_m0j.py cut it: the finished hero in the mask (+3 px fringe), straight alpha"""
    H8 = rgb(M0J + "/hero-HJ.png")
    vig, g = SP.finish_fields(H, W)
    r = SP.bake(H8, vig, g).astype(np.float32) / 255
    a = cv2.GaussianBlur(SP.dil(mask, 3).astype(np.float32), (0, 0), 1.2)
    a = np.where(SP.dil(mask, 1), 1.0, a)
    a[a <= 0.002] = 0
    return r, a


def membrane_ratio(src, target, fixed, free, iters=1500, sigma=2.0, clip=(0.4, 2.5)):
    """a per-channel ratio target/src measured on `fixed` pixels (normalised blur sigma), carried into `free` by a Laplace fill over
    fixed|free only (Neumann elsewhere); returns the full-size ratio field (1 outside free|fixed)"""
    fx = fixed.astype(np.float32)
    r0 = SP.nblur(target.astype(np.float32), fx, sigma) / np.maximum(SP.nblur(src.astype(np.float32), fx, sigma), 1e-3)
    r0 = np.clip(r0, *clip)
    ys_, xs_ = np.nonzero(fixed | free)
    y0, y1, x0, x1 = ys_.min(), ys_.max() + 1, xs_.min(), xs_.max() + 1
    rr = r0[y0:y1, x0:x1].copy()
    fr = free[y0:y1, x0:x1]
    fi = fixed[y0:y1, x0:x1]
    rr[fr] = np.median(rr[fi], 0)
    wv = (fr | fi).astype(np.float32)
    k = np.float32([[0, .25, 0], [.25, 0, .25], [0, .25, 0]])
    den = np.maximum(cv2.filter2D(wv, -1, k, borderType=cv2.BORDER_REPLICATE), 1e-6)[..., None]
    sm = lambda a: cv2.resize(a, (max(1, a.shape[1] // 4), max(1, a.shape[0] // 4)), interpolation=cv2.INTER_AREA)
    for _ in range(iters):
        nb = cv2.filter2D(rr * wv[..., None], -1, k, borderType=cv2.BORDER_REPLICATE) / den
        rr[fr] = nb[fr]
    out = np.ones(src.shape, np.float32)
    out[y0:y1, x0:x1] = rr
    return out


def fill_runs(img, hole, rows, gap=2, K=36):
    """fill each row's runs of `hole` (within `rows`) by MIRRORING the row's clean pixels about each end of the run (at most K px
    deep, repeated): real texture from right beside the run, not one pixel smeared; the two mirrors blended linearly across the run"""
    out = img.astype(np.float32).copy()
    Wd = img.shape[1]
    for y in np.nonzero((hole & rows).any(1))[0]:
        h = hole[y] & rows[y]
        xs = np.nonzero(h)[0]
        br = np.nonzero(np.diff(xs) > 1)[0]
        starts = np.r_[xs[0], xs[br + 1]]
        ends = np.r_[xs[br], xs[-1]]
        for a, b in zip(starts, ends):
            L = b - a + 1
            i = np.arange(L)
            # the left mirror: a+i <- a-gap-1-(i mod K); clean only if those pixels are not hole
            kl = min(K, max(a - gap, 0))
            kr = min(K, max(Wd - (b + 1 + gap), 0))
            vals, wts = [], []
            if kl >= 4 and not hole[y, a - gap - kl:a - gap].any():
                src = a - gap - 1 - (i % kl)
                vals.append(out[y, src]); wts.append(1 - (i + 0.5) / L)
            if kr >= 4 and not hole[y, b + 1 + gap:b + 1 + gap + kr].any():
                src = b + 1 + gap + ((L - 1 - i) % kr)
                vals.append(out[y, src]); wts.append((i + 0.5) / L)
            if not vals:
                continue
            if len(vals) == 1:
                out[y, a:b + 1] = vals[0]
            else:
                w0, w1 = wts
                out[y, a:b + 1] = (vals[0] * w0[:, None] + vals[1] * w1[:, None]) / (w0 + w1)[:, None]
    return out


def pane_mask_aa(ss=4):
    """the two glass panes up to the frame's inner edges as measured on the lit base (sub-pixel gradient peaks: the head at 6 columns,
    the sill at 6, the mullion's two edges and the jamb at 4-8 rows), anti-aliased by 4x supersampling; float 0..1"""
    Hs, Ws = H * ss, W * ss
    yy, xx = np.mgrid[0:Hs, 0:Ws].astype(np.float32)
    x = (xx + 0.5) / ss - 0.5
    y = (yy + 0.5) / ss - 0.5
    left = (x <= 327.5) & (y >= 562.2 + 0.2474 * x) & (y <= 1194.9 - 0.1066 * x)
    jamb = 618.5 + np.clip(y - 1050, 0, None) * 0.04
    right = (x >= 367.4 - 0.0026 * (y - 700)) & (x <= jamb) & (y >= 568.4 + 0.229 * x) & (y <= 1192.1 - 0.101 * x)
    m = (left | right).astype(np.float32)
    return cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA)
