#!/usr/bin/env python3
"""
gate_ed6.py: the Japandi gate frame ed6 from ed5 and one nano-banana-2 2K edit (render-agent, 2026-12-03; brief
briefs/scene-japandi-living-room-2026-12-03.md ch. 1). The finishing is code only (0 var2 tokens):
  1. the return is registered onto ed5 (SIFT + RANSAC affine) and tone-fitted per channel in linear light on the unchanged pixels;
  2. the lantern is refitted to the card's 40 x 22 (w/h 1.82): squashed in height about its own centre (the return drew 1.53), the
     glass behind the two crescents it uncovers inpainted from the return's own background, the cord carried down to the new top;
  3. only five zones are taken from the return, each feathered: the lantern (the old egg's area grown 20 px and the new lantern grown
     10 px, left of x 125 excluded: the return drew a second lantern at the left edge, which is dropped), the cushions band (ed5's
     folded throw kept on top: the brief keeps the throw), the tea-set patch, the rug (ed5's floor pixels the return turned into rug)
     and the planter; everything else stays ed5's own pixels;
  4. colour: the rug and the pot are moved in a*/b* only to the brief's stone family under the room's own cast (measured on the sofa:
     #DCD3C4 reads a* 6 / b* 4 here), L* untouched;
  5. G-ED.9 on the sill jar: ged9_jar.clean (four zones, see that file).
  python3.12 -I -B gate_ed6.py <ed5.png> <return.jpg> <out.png> <record.json>
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ged9_jar  # noqa: E402

CARD_WH = 40.0 / 22.0
THROW_POLY = [(1543, 1099), (1555, 1104), (1770, 1105), (1795, 1108), (1812, 1118), (1830, 1140), (1842, 1186), (1543, 1186)]
CUSHION_RECT = (900, 875, 1862, 1182)
TEA_RECT = (1505, 1268, 1786, 1416)
RUG_BAND = (600, 1380, 2420, 1536)
STONE_AB_SCENE = (3.5, 3.0)          # #A39D93 (a* 1, b* 5) as a warm stone in the room's light (the sofa #DCD3C4 reads a* 6 b* 4 here;
POT_AB_SCENE = (3.5, 3.0)            # the full a* cast read pink on the rug and the pot, and taupe must not turn pink: Bible 7)


def lab(a):
    l = cv2.cvtColor(np.clip(a, 0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)
    return np.stack([l[..., 0] * 100 / 255, l[..., 1] - 128, l[..., 2] - 128], -1)


def unlab(L):
    l = np.stack([L[..., 0] * 255 / 100, L[..., 1] + 128, L[..., 2] + 128], -1)
    return cv2.cvtColor(np.clip(l + 0.5, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB).astype(np.float32)


def register(base, ret):
    H, W = base.shape[:2]
    g1 = cv2.cvtColor(base, cv2.COLOR_RGB2GRAY)
    r0 = cv2.resize(ret, (W, H), interpolation=cv2.INTER_LANCZOS4) if ret.shape[:2] != (H, W) else ret
    g2 = cv2.cvtColor(r0, cv2.COLOR_RGB2GRAY)
    sift = cv2.SIFT_create(nfeatures=20000)
    k1, d1 = sift.detectAndCompute(g1, None)
    k2, d2 = sift.detectAndCompute(g2, None)
    good = [a for a, b in cv2.BFMatcher().knnMatch(d2, d1, k=2) if a.distance < 0.75 * b.distance]
    src = np.float32([k2[a.queryIdx].pt for a in good])
    dst = np.float32([k1[a.trainIdx].pt for a in good])
    A, inl = cv2.estimateAffine2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=2.0, maxIters=20000)
    inl = inl.ravel().astype(bool)
    res = np.linalg.norm((src[inl] @ A[:, :2].T + A[:, 2]) - dst[inl], axis=1)
    reg = cv2.warpAffine(r0, A, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    de = np.sqrt(((lab(base) - lab(reg)) ** 2).sum(2))
    un = de < 6
    lin = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    srgb = lambda x: np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - 0.055)
    b, r = lin(base / 255.0), lin(reg / 255.0)
    fit = []
    for c in range(3):
        G = np.vstack([r[..., c][un], np.ones(int(un.sum()))]).T
        gk, ok = np.linalg.lstsq(G, b[..., c][un], rcond=None)[0]
        fit.append([round(float(gk), 5), round(float(ok), 5)])
        r[..., c] = r[..., c] * gk + ok
    out = np.clip(srgb(np.clip(r, 0, 1)), 0, 1) * 255
    rec = dict(matches=len(good), inliers=int(inl.sum()), residual_median_px=round(float(np.median(res)), 3),
               affine=np.round(A, 5).tolist(), tone_fit_linear=fit, unchanged_share=round(float(un.mean()), 4))
    return out.astype(np.float32), rec


def biggest(mask):
    n, lbl, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    if n < 2:
        return np.zeros(mask.shape, bool)
    return lbl == 1 + int(np.argmax(st[1:, 4]))


def fill_holes(m):
    m8 = m.astype(np.uint8)
    ff = m8.copy()
    h, w = m8.shape
    cv2.floodFill(ff, np.zeros((h + 2, w + 2), np.uint8), (0, 0), 1)
    return (m8 | (1 - ff)).astype(bool)


def refit_lantern(ret, rec):
    """squash the return's lantern to the card's w/h about its centre; inpaint the glass it uncovers; carry the cord down"""
    L = lab(ret)[..., 0]
    box = np.zeros(L.shape, bool)
    box[470:820, 150:640] = True
    m = fill_holes(biggest((L > 62) & box))
    ys, xs = np.nonzero(m)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    w, h = x1 - x0, y1 - y0
    h2 = w / CARD_WH
    s = h2 / h
    cy = (y0 + y1) / 2.0
    # the background without the lantern
    hole = cv2.dilate(m.astype(np.uint8), np.ones((9, 9), np.uint8))
    u8 = np.clip(ret + 0.5, 0, 255).astype(np.uint8)
    bg = cv2.inpaint(u8, hole, 9, cv2.INPAINT_TELEA).astype(np.float32)
    rng = np.random.default_rng(1203)
    ring = (cv2.dilate(hole, np.ones((25, 25), np.uint8)) > 0) & (hole == 0)
    hp = ret - cv2.GaussianBlur(ret, (0, 0), 1.5)
    sg = float(np.std(hp[ring]))
    bg += rng.normal(0, 1, L.shape)[..., None] * sg * hole[..., None]
    # the cord, carried down from above the old top to the new top
    top_new = int(round(cy - h2 / 2))
    cx = int(np.argmin(L[y0 - 40:y0 - 5, x0:x1].mean(0))) + x0
    seg = bg[y0 - 22:y0, cx - 5:cx + 6].copy()
    for yy in range(y0, top_new + 3):
        bg[yy, cx - 5:cx + 6] = seg[(yy - y0) % seg.shape[0]]
    # the squashed lantern (premultiplied), with a 0.45 blur after the reduction (room-wheel 4)
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.0)
    pad = 6
    ya, yb = y0 - pad, y1 + pad
    crop_rgb = (ret * a[..., None])[ya:yb]
    crop_a = a[ya:yb]
    nh = int(round((yb - ya) * s))
    rs_rgb = cv2.resize(crop_rgb, (crop_rgb.shape[1], nh), interpolation=cv2.INTER_AREA)
    rs_a = cv2.resize(crop_a, (crop_a.shape[1], nh), interpolation=cv2.INTER_AREA)
    rs_rgb = cv2.GaussianBlur(rs_rgb, (0, 0), 0.45)
    rs_a = cv2.GaussianBlur(rs_a, (0, 0), 0.45)
    ny0 = int(round(cy - nh / 2.0))
    out = bg.copy()
    sl = slice(ny0, ny0 + nh)
    out[sl] = out[sl] * (1 - rs_a[..., None]) + rs_rgb
    new_mask = np.zeros(L.shape, bool)
    new_mask[sl] = rs_a > 0.5
    rec.update(lantern_return_bbox=[int(x0), int(y0), int(x1), int(y1)], lantern_return_wh=round(w / h, 3),
               lantern_card_wh=round(CARD_WH, 3), lantern_scale_y=round(float(s), 4), lantern_new_bbox=[int(x0), ny0 + pad, int(x1), ny0 + nh - pad],
               lantern_new_wh=round(w / (nh - 2 * pad), 3), cord_x=int(cx), inpaint_grain_sigma=round(sg, 2))
    return out, new_mask, m


def feather(mask, sigma):
    return cv2.GaussianBlur(mask.astype(np.float32), (0, 0), sigma)


def main():
    ed5_p, ret_p, out_p, rec_p = sys.argv[1:5]
    base = np.array(Image.open(ed5_p).convert("RGB")).astype(np.float32)
    ret = np.array(Image.open(ret_p).convert("RGB"))
    rec = {"base": ed5_p, "return": ret_p}
    reg, rr = register(base.astype(np.uint8), ret)
    rec["registration"] = rr
    lan, new_lantern, old_ret_lantern = refit_lantern(reg, rec)
    H, W = base.shape[:2]
    Le = lab(base)[..., 0]
    # 1. the lantern zone
    eb = np.zeros((H, W), bool)
    eb[270:880, 140:615] = True
    egg = fill_holes(biggest((Le > 50) & eb))
    zl = cv2.dilate(egg.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41))) > 0
    zl |= cv2.dilate((new_lantern | old_ret_lantern).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))) > 0
    zl[:, :125] = False
    zl[:240] = False
    # the cord between the old egg's top and the new lantern: the return's (same column, x 384)
    cxl = rec["cord_x"]
    zl[240:rec["lantern_new_bbox"][1] + 4, cxl - 8:cxl + 9] = True
    a_l = feather(zl, 6)
    a_l[:, :118] = 0
    # 2. the cushions band, ed5's folded throw kept
    zc = np.zeros((H, W), bool)
    x0, y0, x1, y1 = CUSHION_RECT
    zc[y0:y1, x0:x1] = True
    throw = np.zeros((H, W), np.uint8)
    cv2.fillPoly(throw, [np.array(THROW_POLY, np.int32)], 1)
    a_c = feather(zc, 6) * (1 - feather(throw > 0, 1.2))
    # 3. the tea set
    zt = np.zeros((H, W), bool)
    x0, y0, x1, y1 = TEA_RECT
    zt[y0:y1, x0:x1] = True
    a_t = feather(zt, 5)
    # 4. the rug: where the refitted return differs from ed5 in the floor band (the table, its legs and the bowl match in both and stay ed5's)
    de = cv2.GaussianBlur(np.sqrt(((lab(base) - lab(lan)) ** 2).sum(2)), (0, 0), 2.0)
    zr = np.zeros((H, W), bool)
    x0, y0, x1, y1 = RUG_BAND
    zr[y0:y1, x0:x1] = True
    zr &= de > 7
    zr = cv2.morphologyEx(zr.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    zr = cv2.morphologyEx(zr, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)) > 0
    a_r = feather(zr, 1.5)
    # 5. the planter: the old urn (ed5) and the new pot (return) grown 15 px, below the olive's crown (y 1185), feathered
    Lp = lab(lan)
    ub = np.zeros((H, W), bool)
    ub[1195:H, 2430:2730] = True
    urn = fill_holes(biggest((Le < 14) & ub))
    pb = np.zeros((H, W), bool)
    pb[1200:H, 2400:2752] = True
    pot = fill_holes(biggest(pb & (Lp[..., 0] > 16) & (np.abs(Lp[..., 1]) < 10)))
    zp = cv2.dilate((urn | pot).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))) > 0
    zp[:1185] = False
    # on the left, the zone hugs the pot row by row (5 px): the platform's step edge left of it stays ed5's, unbroken
    up = urn | pot
    for y in range(1185, H):
        xs = np.nonzero(up[y])[0]
        if len(xs):
            zp[y, :max(0, xs.min() - 5)] = False
    a_p = feather(zp, 3)
    # colour: a*/b* only
    lan_lab = lab(lan)
    for name, msk, target in (("rug", zr, STONE_AB_SCENE), ("pot", pot, POT_AB_SCENE)):
        cur = np.median(lan_lab[msk][:, 1:], 0)
        d = np.array(target) - cur
        soft = feather(msk, 1.5)[..., None]
        shifted = lan_lab.copy()
        shifted[..., 1] += d[0]
        shifted[..., 2] += d[1]
        lan = lan * (1 - soft) + unlab(shifted) * soft
        rec[f"colour_{name}"] = dict(ab_before=np.round(cur, 2).tolist(), ab_target=list(target), shift_ab=np.round(d, 2).tolist(),
                                     L_median=round(float(np.median(lan_lab[msk][:, 0])), 1), px=int(msk.sum()))
        lan_lab = lab(lan)
    # composite: ed5 (after G-ED.9) under the five zones of the refitted return
    cleaned, g9 = ged9_jar.clean(base.astype(np.uint8))
    rec["ged9"] = g9
    out = cleaned.astype(np.float32)
    alpha = np.clip(np.maximum.reduce([a_l, a_c, a_t, a_r, a_p]), 0, 1)
    out = out * (1 - alpha[..., None]) + lan * alpha[..., None]
    res = np.clip(out + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(res).save(out_p, optimize=True)
    # checks: nothing changed outside the zones (vs ed5) except G-ED.9's zones
    zone_any = alpha > 0
    g9z = np.zeros((H, W), bool)
    for (a, b, c, d) in ged9_jar.ZONE.values():
        g9z[b:d, a:c] = True
    ch = np.abs(res.astype(int) - base.astype(int)).sum(2) > 0
    rec["zones_px"] = dict(lantern=int((a_l > 0.5).sum()), cushions=int((a_c > 0.5).sum()), tea=int((a_t > 0.5).sum()),
                           rug=int(zr.sum()), planter=int((a_p > 0.5).sum()))
    rec["px_changed"] = int(ch.sum())
    rec["px_changed_outside_zones_and_ged9"] = int((ch & ~zone_any & ~g9z).sum())
    # the lantern's burn in the frame
    Lo = lab(res.astype(np.float32))[..., 0]
    nm = new_lantern & (cv2.erode(new_lantern.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
    rec["lantern_L"] = dict(p50=round(float(np.percentile(Lo[nm], 50)), 1), p95=round(float(np.percentile(Lo[nm], 95)), 1),
                            burnt_pct_L99=round(float((Lo[nm] >= 99).mean() * 100), 3),
                            clipped_channel_pct=round(float((res[nm].max(1) >= 255).mean() * 100), 3))
    rec["dropped_from_return"] = "the second lantern drawn at the left edge (x 0-100, y 549-748); the return's throw (ed5's kept); everything outside the five zones"
    json.dump(rec, open(rec_p, "w"), indent=1)
    print(json.dumps({k: rec[k] for k in ("registration", "lantern_return_wh", "lantern_new_wh", "lantern_L", "zones_px", "px_changed_outside_zones_and_ged9")}))


if __name__ == "__main__":
    main()
