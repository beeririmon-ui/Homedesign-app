#!/usr/bin/env python3
"""split_m0med_fix1.py: M0-MED fix1, the layers re-cut from the same hero (hero-c) and plate, with the QA / design-review code fixes
(render-agent, 2026-12-08). 0 tokens. The originals are not touched: every output is a new -fix1 file in <stage> (then published).
  HD_M0MED_SCRATCH=<scratch m0-med> python3.12 -I -B split_m0med_fix1.py <hero-c.png> <plate-reg.png> <masks.npz> <stage> <work>
What changes against split_m0med.py (which stays as it was):
 F2a  the base: inside the lamps' zones and the trio ring the hero/plate ratio is replaced by a smooth 2nd-order plane in (u, v) fitted
      on the back wall around them (log ratio, per channel), so no lamp pool of the hero is left in the base (the left half-disc with
      the hard edge where the trio's frame hung); the lamps' light comes only from the light layer (z 90).
 F2   the sconces' light: one cone, taken from the hero's right lamp (downward only), scaled with its body (x0.70), and the same cone
      under the left lamp at 0.92 (its distance ratio), feathered over 24+ px; no up-light, no cut edge. The refit shadows (all seven
      refits and the rack) are re-solved: the old outline's hole (12 px) is filled smoothly from outside it (no old-size ring, no light
      line, no walnut-block ghost), then the darker of that and the field scaled about the same anchor.
 F2b  the empty room is the base itself: plate-PMED-unlit-fix1.png = plate-PMED-fix1.png (one picture, no light layers).
 F3   the magazine rack cut to the product only (holder_mask_m0med_fix1.py: tube, rails, sling, papers); the wall through the arch and
      the floor between the legs are the base; no toe on the room's pixels (the iron is graded by its own toe); refit x0.81 about the
      floor contact (the full product with its legs was +30 % against the clay).
 F4   every refit part's 2 px fringe takes its own inner colour before the scaling (no pale halo of the hero's old background).
 F1   the grade (grade_m0med_fix1.py) before the shared finish, on the base, every layer, the shadows (re-solved) and the lights.
 F9   the niche vessels whitened after the grade against the graded niche wall (L >= wall + 5, b* <= 4), the red at lips and handles
      kept; the brown crescent (the vessel edge the first pass left beige) is part of the vessel now.
 B2   set A's rust red and olive lumbar measured against their SKU photo medians (step0-sku-eye-check.json, read only), with the shade
      offset of set A's white; shifted in hue / chroma inside their own masks if off by more than 8 deg or outside C* x0.75-1.3.
"""
import hashlib
import importlib.util
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import split_m0med as SP  # noqa: E402
import grade_m0med_fix1 as G  # noqa: E402
import holder_mask_m0med_fix1 as HM  # noqa: E402
import cushcol_m0med_fix1 as CC  # noqa: E402

ORDER, RADIUS, PRODUCT = SP.ORDER, SP.RADIUS, SP.PRODUCT
dil, lab = SP.dil, SP.lab
REFITS = list(SP.REFITS) + [("magazine-holder", "all", 0.81, 0.81, None,
                             "the rack re-cut to the product with its legs and rails: 150 x 188.5 px (1920) against the clay's 112.5 x 144.7; "
                             "x0.81 leaves +8 % in width and +6 % in height for its 16.5 cm depth (QA F3 asked x0.90 on the old cut, whose "
                             "feet were outside it); a downscale of a thin iron object in code, the base behind it: no edit needed")]
SCR = os.environ.get("HD_M0MED_SCRATCH", "")
CUSH_PHOTO = {"rust": "#AA554F", "olive": "#887144", "white": (82.0, 0.0, 9.0)}     # step0-sku-eye-check.json (SKU photo medians)


def hex_lab(hx):
    v = np.array([[[int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)]]], np.float32)
    return lab(v)[0, 0]


def fringe_clean(rgb, a, inner_a=0.99, sigma=1.2):
    """the fringe pixels (alpha < 0.99) take the colour of the product next to them (normalized blur of the opaque pixels)"""
    w = (a >= inner_a).astype(np.float32)
    num = cv2.GaussianBlur(rgb * w[..., None], (0, 0), sigma)
    den = cv2.GaussianBlur(w, (0, 0), sigma)[..., None]
    fill = num / np.maximum(den, 1e-4)
    for _ in range(3):                           # reach a little further where the opaque core is thin
        need = (den[..., 0] < 0.05)
        if not need.any():
            break
        num = cv2.GaussianBlur(fill * (den > 0.05), (0, 0), sigma * 2)
        den2 = cv2.GaussianBlur((den > 0.05).astype(np.float32)[..., 0], (0, 0), sigma * 2)[..., None]
        fill = np.where(need[..., None], num / np.maximum(den2, 1e-4), fill)
        den = np.maximum(den, den2)
    sel = ((a > 0) & (a < inner_a))[..., None]
    return np.where(sel, fill, rgb)


def smooth_fill(S, hole, sigma=8.0):
    """fill a hole in a field from outside it (normalized blur, widened until covered), feathered 4 px at its edge"""
    ys, xs = np.nonzero(hole)
    if len(ys) == 0:
        return S
    y0, y1, x0, x1 = max(ys.min() - 80, 0), ys.max() + 80, max(xs.min() - 80, 0), xs.max() + 80
    sub, hm = S[y0:y1, x0:x1].copy(), hole[y0:y1, x0:x1]
    w = (~hm).astype(np.float32)
    out = sub.copy()
    s = sigma
    done = np.zeros(hm.shape, bool)
    while not done[hm].all() and s < 200:
        num = cv2.GaussianBlur(sub * w[..., None], (0, 0), s)
        den = cv2.GaussianBlur(w, (0, 0), s)[..., None]
        ok = (den[..., 0] > 0.02) & hm & ~done
        out[ok] = (num / np.maximum(den, 1e-5))[ok]
        done |= ok
        s *= 1.6
    f = np.clip(cv2.distanceTransform(hm.astype(np.uint8), cv2.DIST_L2, 5) / 4.0, 0, 1)[..., None]
    sub2 = sub * (1 - f) + out * f
    R = S.copy()
    R[y0:y1, x0:x1] = np.where(hm[..., None], sub2, sub)
    return R


def plane_ratio(R, support, zone, region):
    """log R fitted by a 2nd-order polynomial in (u, v) on the support (per channel); returned inside region"""
    ys, xs = np.nonzero(support)
    sel = np.random.default_rng(1540).choice(len(ys), min(len(ys), 60000), replace=False)
    ys, xs = ys[sel], xs[sel]
    u, v = xs / 2720.0, ys / 1530.0
    A = np.stack([np.ones_like(u), u, v, u * u, u * v, v * v], 1)
    gy, gx = np.nonzero(region)
    U, V = gx / 2720.0, gy / 1530.0
    Ag = np.stack([np.ones_like(U), U, V, U * U, U * V, V * V], 1)
    out = R.copy()
    coefs, resid = [], []
    for c in range(3):
        y = np.log(np.clip(R[ys, xs, c], 1e-3, None))
        co, *_ = np.linalg.lstsq(A, y, rcond=None)
        coefs.append([round(float(t), 5) for t in co])
        resid.append(round(float(np.std(y - A @ co)), 4))
        out[gy, gx, c] = np.exp(Ag @ co)
    return out, dict(coefs=coefs, resid_log_std=resid, support_px=int(support.sum()))


def vessel_mask(Hf, wd):
    """the three niche vessels only (F9 / F4): GrabCut on a lifted crop seeded by the old mask (core sure, a 4 px ring probable,
    beyond it sure niche), then each vessel mirrored about its rim's axis (the shadowed left flank of 13K509 reads as niche otherwise)"""
    x0, y0, x1, y1 = 2300, 820, 2580, 950
    lift = np.clip(np.sqrt(Hf[y0:y1, x0:x1]) * 255, 0, 255).astype(np.uint8)
    gm = np.full(lift.shape[:2], cv2.GC_PR_BGD, np.uint8)
    gm[wd[y0:y1, x0:x1]] = cv2.GC_PR_FGD
    gm[cv2.erode(wd.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool)[y0:y1, x0:x1]] = cv2.GC_FGD
    gm[~cv2.dilate(wd.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)[y0:y1, x0:x1]] = cv2.GC_BGD
    gm[:16, :] = cv2.GC_BGD
    bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(np.ascontiguousarray(lift), gm, None, bg, fg, 8, cv2.GC_INIT_WITH_MASK)
    v = ((gm == cv2.GC_FGD) | (gm == cv2.GC_PR_FGD)).astype(np.uint8)
    v = cv2.morphologyEx(cv2.morphologyEx(v, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    cs = cv2.findContours(v, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
    o = np.zeros_like(v)
    cv2.drawContours(o, [c for c in cs if cv2.contourArea(c) > 300], -1, 1, -1)
    o = cv2.GaussianBlur(o.astype(np.float32), (0, 0), 1.2) > 0.5
    n, lb, st, _ = cv2.connectedComponentsWithStats(o.astype(np.uint8))
    out = o.copy()
    for k in range(1, n):
        m = lb == k
        ys, xs = np.nonzero(m)
        band = m[ys.min():ys.min() + 12]
        bx = np.nonzero(band)[1]
        ax = (bx.min() + bx.max()) / 2.0
        xm = np.round(2 * ax - xs).astype(int)
        ok = (xm >= 0) & (xm < m.shape[1])
        out[ys[ok], xm[ok]] = True
    out = cv2.morphologyEx(out.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool)
    full = np.zeros(wd.shape, bool)
    full[y0:y1, x0:x1] = out
    return full


def recolour_ab(Lab, m, target_ab, w=None):
    """rotate and scale (a*, b*) inside the mask so the lit face's median goes to target_ab (L and texture kept)"""
    ab = Lab[..., 1:3]
    L = Lab[..., 0]
    lit = m & (L >= np.percentile(L[m], 40)) & (L <= np.percentile(L[m], 90))
    a0, b0 = float(np.median(ab[..., 0][lit])), float(np.median(ab[..., 1][lit]))
    h0, C0 = np.arctan2(b0, a0), np.hypot(a0, b0)
    h1, C1 = np.arctan2(target_ab[1], target_ab[0]), np.hypot(*target_ab)
    dh, k = h1 - h0, C1 / max(C0, 1e-3)
    cs, sn = np.cos(dh), np.sin(dh)
    na = (ab[..., 0] * cs - ab[..., 1] * sn) * k
    nb = (ab[..., 0] * sn + ab[..., 1] * cs) * k
    ww = (m.astype(np.float32) if w is None else w)
    out = Lab.copy()
    out[..., 1] = ab[..., 0] * (1 - ww) + na * ww
    out[..., 2] = ab[..., 1] * (1 - ww) + nb * ww
    return out, dict(before_ab=[round(a0, 1), round(b0, 1)], before_hC=[round(float(np.degrees(h0)) % 360, 1), round(C0, 1)],
                     target_hC=[round(float(np.degrees(h1)) % 360, 1), round(float(C1), 1)], dh_deg=round(float(np.degrees(dh)), 1),
                     c_scale=round(float(k), 3))


def main(hero_p, plate_p, masks_p, stage, work):
    H8 = np.asarray(Image.open(hero_p).convert("RGB")).copy()
    P8 = np.asarray(Image.open(plate_p).convert("RGB"))
    h, w = H8.shape[:2]
    Mall = dict(np.load(masks_p))
    M = {k: Mall[k].copy() for k, _ in ORDER}
    ids = np.asarray(Image.open(os.path.join(SCR, "guide/ids16-plate.png"))).astype(int)
    sunm = np.asarray(Image.open(os.path.join(SCR, "guide/sun-plate.png"))) > 127
    fixes = {}
    parts = {}
    for s_, r in SP.SCONCE_BOX.items():
        parts["accent-sconces/" + s_] = SP.rect_grab(H8, r)
    M["accent-sconces"] = parts["accent-sconces/L"] | parts["accent-sconces/R"]
    # the niche vessels (as split_m0med.py), the whitening comes after the grade (F9)
    wd = cv2.erode(M["wall-decor"].astype(np.uint8), np.ones((3, 3), np.uint8))
    wd = cv2.medianBlur(wd * 255, 9) > 127
    Hf = H8.astype(np.float32) / 255
    Lh = lab(Hf)
    wd &= Lh[..., 0] < float(np.median(Lh[..., 0][wd])) + 20.0
    wd = cv2.morphologyEx(wd.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    cs = cv2.findContours(wd, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
    wd = np.zeros((h, w), np.uint8)
    cv2.drawContours(wd, [c for c in cs if cv2.contourArea(c) > 150], -1, 1, -1)
    wd = wd.astype(bool)
    Dn = np.linalg.norm(Lh - lab(P8.astype(np.float32) / 255), axis=-1)
    nbox = np.zeros((h, w), bool)
    nbox[836:944, 2318:2558] = True
    niche_dark = nbox & ~wd & (Dn > 12)
    niche_dark = cv2.morphologyEx(niche_dark.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool) & nbox & ~wd
    # the brown crescent: the vessels' own edge left out of wd (beige, warmer than the niche) belongs to the vessel
    nwall = Lh[790:835, 2335:2530].reshape(-1, 3)
    crescent = niche_dark & (Lh[..., 2] > float(np.median(nwall[:, 2])) + 3.0) & dil(wd, 10)
    vessels = vessel_mask(Hf, wd)
    # the niche interior no longer rides with the vessels (graded, the hero's speckled interior read as a grey halo); the base's
    # niche shows around them and the vessels' contact shading is their shadow layer
    M["wall-decor"] = vessels
    fixes["wall-decor crescent"] = dict(px=int(crescent.sum()), why="QA F4: the vessel edge left beige read as a brown crescent")
    # F3: the rack, product only
    Pf = P8.astype(np.float32) / 255
    hm, _, hinfo = HM.build(Hf, Pf, Mall["magazine-holder"])
    freed = Mall["magazine-holder"] & ~hm
    M["magazine-holder"] = hm
    fixes["magazine-holder re-cut"] = dict(old_px=int(Mall["magazine-holder"].sum()), new_px=int(hm.sum()), freed_px=int(freed.sum()),
                                           freed_on_rug_px=int((freed & dil(Mall["rug"], 2)).sum()), tool="holder_mask_m0med_fix1.py", **hinfo)
    tb = (990, 1035, 1075, 1200)
    sub_h, sub_p = Hf[tb[1]:tb[3], tb[0]:tb[2]], Pf[tb[1]:tb[3], tb[0]:tb[2]]
    lh_, lp_ = lab(sub_h), lab(sub_p)
    rr = float(np.median(lh_[..., 0] - lp_[..., 0]))
    trunk = ((lh_[..., 0] - lp_[..., 0] - rr) < -6) & ((lh_[..., 2] - lp_[..., 2]) > -2)
    trunk = cv2.morphologyEx(trunk.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 3), np.uint8))
    n_, lb_, st_, _ = cv2.connectedComponentsWithStats(trunk)
    tk = np.zeros((h, w), bool)
    if n_ > 1:
        big = 1 + int(np.argmax(st_[1:, 4]))
        tk[tb[1]:tb[3], tb[0]:tb[2]] = lb_ == big
    tk &= ~cv2.fillPoly(np.zeros((h, w), np.uint8), [np.int32(SP.POT)], 1).astype(bool)
    for k_ in M:
        if k_ != "planter":
            tk &= ~M[k_]
    M["planter"] = M["planter"] | tk
    fixes["planter trunk"] = dict(px=int(tk.sum()), box=list(tb), why="QA F4 / designer L8: the trunk between the crown and the soil was "
                                  "missing from the mask (it rode in the shadow as a pale smear); now product, extended into the smaller pot")
    jar24 = np.zeros((h, w), bool)
    jar24[838:942, 2318:2418] = True
    parts["wall-decor/jar24"] = M["wall-decor"] & jar24
    potm = np.zeros((h, w), np.uint8)
    cv2.fillPoly(potm, [np.int32(SP.POT)], 1)
    parts["planter/pot"] = potm.astype(bool) & M["planter"]
    parts["cushions/group"] = M["cushions"] & (np.arange(w)[None, :] < 1960)
    anyp = np.zeros((h, w), bool)
    for k in M:
        anyp |= M[k]
    H, P = Hf, Pf
    # 2. the base (as split_m0med.py) ...
    lampzone = dil(M["pendant"], 120) | dil(M["accent-sconces"], 150)
    room = ~dil(anyp, 3)
    rings = np.zeros((h, w), bool)
    for k_, r_ in SP.RINGS.items():
        rings |= dil(M[k_], r_)
    wbig = (room & ~lampzone & ~rings).astype(np.float32)
    Rbig = np.clip(SP.nblur(H, wbig, 40.0) / np.maximum(SP.nblur(P, wbig, 40.0), 1e-3), 0.35, 2.0)
    sup = np.clip(SP.nden(wbig, 40.0) / 1e-3, 0, 1)[..., None]
    Rfar = np.clip(SP.nblur(H, wbig, 160.0) / np.maximum(SP.nblur(P, wbig, 160.0), 1e-3), 0.35, 2.0)
    Rbig = Rbig * sup + Rfar * (1 - sup)
    # ... F2a: the lamps' zones and the trio ring on the back wall get a smooth plane (no hero pool in the base)
    back = ids == 2
    zoneP = (dil(parts["accent-sconces/L"], 300) | dil(parts["accent-sconces/R"], 300) | dil(M["framed-art"], 80) | dil(M["pendant"], 200)) & back
    zoneP = cv2.morphologyEx(zoneP.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8)).astype(bool) & back
    ringP = dil(zoneP, 140) & ~dil(zoneP, 10) & back & room & ~dil(anyp, 12) & ~rings
    Rplane, pinfo = plane_ratio(Rbig, ringP, zoneP, dil(zoneP, 40) & back)
    wz = cv2.GaussianBlur(zoneP.astype(np.float32), (0, 0), 14.0)[..., None]
    wz = np.where(dil(zoneP, 40)[..., None] & back[..., None], wz, 0.0)
    Rnew = Rbig * (1 - wz) + Rplane * wz
    B = np.clip(P * Rnew, 0, 1)
    fixes["base lamp zones (F2a)"] = dict(zone_px=int(zoneP.sum()), plane=pinfo,
                                          how="log ratio, 2nd order in (u, v), fitted on the back wall 10-140 px around the zone; blended over 14 px")
    wroom = room.astype(np.float32)
    near = dil(anyp, 40)
    den_s = cv2.GaussianBlur(wroom, (0, 0), 3.0)
    lpH_s, lpB_s = SP.nblur(H, wroom, 3.0), SP.nblur(B, wroom, 3.0)
    lpH_l, lpB_l = SP.nblur(H, wroom, 14.0), SP.nblur(B, wroom, 14.0)
    r = np.where(near[..., None], lpH_s / np.maximum(lpB_s, 1e-3), lpH_l / np.maximum(lpB_l, 1e-3))
    r = np.where((den_s < 0.05)[..., None], 1.0, np.clip(r, 0, 8))
    dmul = np.clip(r, 0.2, 1)
    ring3 = dil(anyp, 3) & ~anyp
    dmul_ring = np.clip(H / np.maximum(B, 1e-3), 0.2, 1.0)
    Hl = np.where(near[..., None], lpH_s, lpH_l)
    scr = np.clip((Hl - B) / np.maximum(1 - B, 1e-3), 0, 1) * room[..., None]
    # in the lamp zones the light is the lamps' only (no shadow field there: the plane took the pool out of the base, the light layer
    # carries it); elsewhere as before
    dist = {k: cv2.distanceTransform((~M[k]).astype(np.uint8), cv2.DIST_L2, 5) for k, _ in ORDER}
    stack = np.stack([np.where((dist[k] <= RADIUS[k]) & ~M[k], dist[k] / RADIUS[k], 9.0) for k, _ in ORDER])
    owner, owned = np.argmin(stack, 0), stack.min(0) < 9.0
    fade = lambda k: np.clip(1.0 - (dist[k] / RADIUS[k] - 0.75) / 0.25, 0, 1)
    names = [k for k, _ in ORDER]
    ci = names.index("cushions")
    zoneC = np.zeros((h, w), bool)
    zoneC[SP.CUSHION_ZONE[1]:SP.CUSHION_ZONE[3], SP.CUSHION_ZONE[0]:SP.CUSHION_ZONE[2]] = True
    creg = (dist["cushions"] <= RADIUS["cushions"]) & ~anyp & zoneC & owned & np.isin(owner, [ci, names.index("fixed-furniture"),
                                                                                                   names.index("sofa-cover")])
    owner = np.where(creg, ci, owner)
    np.save(os.path.join(work, "cushion-region.npy"), creg)
    rug, fur = M["rug"], M["fixed-furniture"]
    Yh = (SP.lin(H) @ np.float32([0.2126, 0.7152, 0.0722]))
    dF = dist["fixed-furniture"]
    wf = (rug & (dF > 25)).astype(np.float32)
    field = SP.nblur(Yh, wf, 90.0)
    srug = np.clip(cv2.GaussianBlur(Yh, (0, 0), 6) / np.maximum(field, 1e-4), 0.25, 1.0)
    srug = np.where(rug & (dF < 160), srug, 1.0)
    srug = np.where(srug > 0.98, 1.0, srug)
    srug = np.where(rug, cv2.GaussianBlur(srug.astype(np.float32), (0, 0), 2.0), 1.0)
    srug_s = SP.srgb(np.clip(srug, 0, 1))
    os.makedirs(stage, exist_ok=True)
    os.makedirs(work, exist_ok=True)
    rec = dict(base=dict(ratio_clip=[0.35, 2.0], ratio_p50=round(float(np.median(Rnew[room])), 3)), fixes=fixes, layers={}, lights={}, refits=[])
    LAY, SHD = {}, {}
    for i, (k, z) in enumerate(ORDER):
        a = cv2.GaussianBlur(M[k].astype(np.float32), (0, 0), 0.7)
        a = np.where(M[k], np.maximum(a, 0.5), a)
        a = np.where(dil(M[k], 1) & ~M[k], a, np.where(M[k], 1.0, 0.0))
        rgbk = H.copy()
        if k == "rug":
            rgbk = np.where(rug[..., None], H / np.maximum(srug_s[..., None], 1e-3), H)
        LAY[k] = np.dstack([np.clip(rgbk, 0, 1), a]).astype(np.float32)
        sh = np.ones((h, w, 3), np.float32)
        own = owned & (owner == i) & room
        f = fade(k)[..., None]
        if k == "cushions":
            f = np.where(creg[..., None], 1.0, f)
        sh[own] = (1 - f[own]) + f[own] * dmul[own]
        ownr = owned & (owner == i) & ring3
        sh[ownr] = dmul_ring[ownr]
        sh = np.where(scr.sum(-1, keepdims=True) > 0, np.maximum(sh, 1.0), sh)
        if k == "fixed-furniture":
            sh = sh * srug_s[..., None]
        SHD[k] = sh
    # 5. the refits (F2 / F4: fringe colour from inside; the old outline's hole filled smoothly from outside)
    OLDFOOT = {}
    for slot, part, sx, sy, anc, why in REFITS:
        pm = M[slot] if part == "all" else parts[f"{slot}/{part}"]
        ys, xs = np.nonzero(pm)
        if anc is None:
            if slot == "accent-sconces":
                anc = (float(xs.mean()), float((ys.min() + ys.max()) / 2))
            elif slot == "tray":
                anc = (float(xs.mean()), float(ys.mean()))
            else:
                anc = (float((xs.min() + xs.max()) / 2), float(ys.max()))
        A = SP.affine(sx, sy, anc[0], anc[1])
        L = LAY[slot]
        pa = np.where(pm, L[..., 3], 0.0)
        prgb = fringe_clean(L[..., :3], pa)
        partL = np.dstack([prgb * pa[..., None], pa])
        Wp = cv2.GaussianBlur(SP.warp(partL.astype(np.float32), A), (0, 0), 0.45)
        wa = np.clip(Wp[..., 3], 0, 1)
        wrgb = Wp[..., :3] / np.maximum(wa[..., None], 1e-4)
        rest_a = np.where(dil(pm, 1), 0.0, L[..., 3])
        if slot == "planter":
            new_top = int(round(anc[1] - (anc[1] - 1131) * sy))
            band = slice(1098, 1131)
            tr = M["planter"] & ~pm
            ext_rgb = np.zeros((h, w, 3), np.float32)
            ext_a = np.zeros((h, w), np.float32)
            bh = band.stop - band.start
            # only the trunk's core (+-5 px about its centre line in the band), so no twig of the band repeats down the extension
            tys, txs = np.nonzero(tr[band, 960:1090])
            tcx = int(np.median(txs)) if len(txs) else 65
            core = np.zeros(130, bool)
            core[max(tcx - 5, 0):tcx + 6] = True
            for y in range(1131, new_top + 14):
                src = band.start + (y - 1131) % bh
                row_a = np.where(tr[src, 960:1090] & core, L[src, 960:1090, 3], 0.0)
                ext_a[y, 960:1090] = np.maximum(ext_a[y, 960:1090], row_a)
                ext_rgb[y, 960:1090] = np.where(row_a[:, None] > 0, L[src, 960:1090, :3], ext_rgb[y, 960:1090])
            rest_a = np.maximum(rest_a, ext_a)
            restrgb = np.where(ext_a[..., None] > 0, ext_rgb, L[..., :3])
        else:
            restrgb = L[..., :3]
        a_new = wa + rest_a * (1 - wa)
        rgb_new = (wrgb * wa[..., None] + restrgb * rest_a[..., None] * (1 - wa[..., None])) / np.maximum(a_new[..., None], 1e-4)
        LAY[slot] = np.dstack([np.clip(rgb_new, 0, 1), np.clip(a_new, 0, 1)]).astype(np.float32)
        S = SHD[slot]
        hole = dil(pm, 12)
        Si = smooth_fill(S, hole, 8.0)
        near_p = dil(pm, RADIUS[slot])
        Sp = np.where(near_p[..., None], S, 1.0)
        rim = dil(pm, 25 if slot == "cushions" else 4) & ~pm & ~(anyp & ~M[slot])
        Sp = np.where(rim[..., None], np.minimum(Sp, np.clip(H / np.maximum(B, 1e-3), 0.2, 1.0)), Sp)
        Sw = 1.0 - SP.warp((1.0 - Sp).astype(np.float32), A, cv2.INTER_LINEAR)
        SHD[slot] = np.clip(np.minimum(Si, Sw), 0, 1)
        OLDFOOT[slot + "/" + part] = (pm.copy(), A)
        if slot == "accent-sconces":
            parts[f"refitA/{part}"] = (A, pm)
        rec["refits"].append(dict(slot=slot, part=part, scale=[sx, sy], anchor=[round(anc[0], 1), round(anc[1], 1)], why=why,
                                  bbox_before=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]))
    nbody = np.zeros((h, w), bool)
    for part in ("L", "R"):
        A_, pm_ = parts[f"refitA/{part}"]
        nbody |= SP.warp(pm_.astype(np.float32), A_, cv2.INTER_LINEAR) > 0.5
    dsh = cv2.distanceTransform((~np.roll(np.roll(nbody, 2, 0), 2, 1)).astype(np.uint8), cv2.DIST_L2, 5)
    ao = np.where((dsh > 0) & (dsh <= 14) & ~nbody, 1.0 - 0.14 * np.exp(-dsh / 3.5), 1.0).astype(np.float32)
    SHD["accent-sconces"] = np.dstack([ao] * 3)
    rec["sconce_shadow"] = "a soft contact only (14 px, 14 % at the edge, offset 2 px right / down) from the refit bodies; the hero's " \
                           "old-size block shadow dropped (QA F2; Bible 7: the lamps cast no visible shadow)"
    FF = LAY["fixed-furniture"]
    dom = dil(Mall["clay_table"] | Mall["clay_mattress"], 3)
    filled = 0
    for key in ("tray/all", "cushions/group"):
        pm, A = OLDFOOT[key]
        hole = dil(pm, 5) & dom
        good = (FF[..., 3] > 0.99) & ~hole
        src = np.zeros((h, w, 3), np.float32)
        got = np.zeros((h, w), bool)
        ys, xs = np.nonzero(hole)
        for y in np.unique(ys):
            for x in xs[ys == y]:
                for side in (-1, 1):
                    xe = x
                    while 0 <= xe < w and hole[y, xe]:
                        xe += side
                    xm = xe + (xe - x)
                    if 0 <= xm < w and good[y, xm]:
                        src[y, x] = FF[y, xm, :3]
                        got[y, x] = True
                        break
        f = cv2.GaussianBlur(got.astype(np.float32), (0, 0), 1.2)
        FF[..., :3] = np.where(got[..., None], src * f[..., None] + FF[..., :3] * (1 - f[..., None]), FF[..., :3])
        FF[..., 3] = np.where(got, 1.0, FF[..., 3])
        filled += int(got.sum())
    LAY["fixed-furniture"] = FF
    rec["furniture_hole_fill_px"] = filled
    # every layer's fringe takes its product's colour (the hero's old background out of the 1 px edge; F4)
    for k in LAY:
        LAY[k][..., :3] = fringe_clean(LAY[k][..., :3], LAY[k][..., 3])
    # 4. the lights (pre-grade): the pendant as before; the sconces: the right lamp's cone, twice (F2)
    fk = {}
    for k, m in (("pendant", M["pendant"]), ("accent-sconces", M["accent-sconces"])):
        d = cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5)
        t = np.clip(1.0 - d / SP.LAMP_REACH[k], 0, 1)
        fk[k] = t * t * (3 - 2 * t)
    fsum = np.maximum(fk["pendant"] + fk["accent-sconces"], 1.0)
    LgP = np.clip(scr * (fk["pendant"] / fsum)[..., None], 0, 1)
    AR, pmR = parts["refitA/R"]
    AL, pmL = parts["refitA/L"]
    ysR, xsR = np.nonzero(pmR)
    cxR, ybR, ytR = float(xsR.mean()), float(ysR.max()), float(ysR.min())
    win = np.zeros((h, w), np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # the cone window: below the old body's lower third, 110 px each side, 270 px down; soft on every side (24+ px)
    top = ytR + 0.55 * (ybR - ytR)
    wx = np.clip((110 - np.abs(xx - cxR)) / 34.0, 0, 1)
    wy = np.clip((yy - top) / 26.0, 0, 1) * np.clip((top + 290 - yy) / 60.0, 0, 1)
    win = (wx * wy).astype(np.float32)
    TR = scr * win[..., None] * (~dil(M["pendant"], 30))[..., None]
    TRw = SP.warp(TR.astype(np.float32), AR, cv2.INTER_LINEAR)
    ys2, xs2 = np.nonzero(SP.warp(pmR.astype(np.float32), AR, cv2.INTER_LINEAR) > 0.5)
    ys1, xs1 = np.nonzero(SP.warp(pmL.astype(np.float32), AL, cv2.INTER_LINEAR) > 0.5)
    aR = (float(xs2.mean()), float(ys2.max()))
    aL = (float(xs1.mean()), float(ys1.max()))
    sLR = 0.92
    A2 = np.float32([[sLR, 0, aL[0] - sLR * aR[0]], [0, sLR, aL[1] - sLR * aR[1]]])
    TL = SP.warp(TRw, A2, cv2.INTER_LINEAR)
    LgS = np.clip(TRw + TL, 0, 1)
    rec["lights"]["accent-sconces"] = dict(how="the right lamp's downward cone from the hero (scr over the fixed base), window 220 x 290 px "
                                           "soft 26-60 px, scaled x0.70 with the body; the same cone under the left lamp at x0.92 about its "
                                           "bottom-centre (QA F2: one fixture shape; no up-light; no cut edge)",
                                           anchors=dict(R=[round(aR[0], 1), round(aR[1], 1)], L=[round(aL[0], 1), round(aL[1], 1)]))
    # ---- F1: the grade ----
    outside = (ids == 4)
    outside_f = np.clip(cv2.GaussianBlur(outside.astype(np.float32), (0, 0), 1.2), 0, 1)
    warm = np.clip(cv2.GaussianBlur(np.isin(ids, [1, 7, 13, 14, 21]).astype(np.float32), (0, 0), 2.0), 0, 1)
    lime = np.isin(ids, [2, 3, 6, 9, 11, 12, 15]) & ~dil(anyp, 8) & ~(LgS.max(-1) > 0.01) & ~(LgP.max(-1) > 0.01)
    c, cinfo = G.exposure_field(B, lime, sunm, outside)
    fe = lambda m_, s_: np.clip(cv2.GaussianBlur(m_.astype(np.float32), (0, 0), s_), 0, 1)
    extra = (1.0 + 0.10 * fe(ids == 1, 2.0) + 0.08 * fe(ids == 7, 1.5)).astype(np.float32)
    F = dict(c=c, outside=outside_f, beam_w=None, beam_lut=None, extra=extra)
    Bg0 = G.apply(B, F, "room", warm_w=warm)
    beams = (ids == 13) & ~dil(anyp, 4)
    blut, binfo = G.beam_lut(lab(Bg0)[..., 0][beams])
    F["beam_lut"] = blut
    F["beam_w"] = np.clip(cv2.GaussianBlur((ids == 13).astype(np.float32), (0, 0), 1.5), 0, 1)
    Bg = G.apply(B, F, "room", warm_w=warm, beams=True)
    # the lime's low-pass chroma pulled 60 % toward (0.8, +4.6) in shade, on the base only (ch1 step 1), texture kept
    limec = np.isin(ids, [2, 3, 6, 9, 11, 12, 15])
    lw = fe(limec, 2.0) * (1 - fe(sunm, 3.0)) * (1 - outside_f)
    supp = (limec & ~dil(anyp, 6) & ~sunm).astype(np.float32)
    Lbg = lab(Bg)
    abl = np.dstack([SP.nblur(Lbg[..., 1], supp, 40.0), SP.nblur(Lbg[..., 2], supp, 40.0)])
    tgt = np.float32([0.8, 4.6])
    Lbg[..., 1:] = Lbg[..., 1:] - 0.8 * (abl - tgt) * lw[..., None]
    Bg = G.rgb(Lbg)
    rec["grade"] = dict(tool="tools/grade_m0med_fix1.py", exposure=cinfo, beams=binfo, room_curve=G.ROOM_PTS, product_curve=G.PROD_PTS,
                        iron_curve=G.IRON_PTS, chroma_exponents=G.K_CHROMA)
    KIND = {k: ("room" if k == "fixed-furniture" else "prod") for k, _ in ORDER}
    IRON = ("magazine-holder", "candle-holders")
    del dist, stack

    def solve(acc_, wr_, S):
        """S' = G(S x below) / G(below), on the shadow's own box"""
        m = (S < 0.999).any(-1)
        if not m.any():
            return S
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        sub, wsub = acc_[y0:y1, x0:x1], wr_[y0:y1, x0:x1]
        Fs = {kk: (vv[y0:y1, x0:x1] if isinstance(vv, np.ndarray) else vv) for kk, vv in F.items()}
        Fs["beam_w"] = None
        ws = warm[y0:y1, x0:x1]
        gm_ = lambda X: G.apply(X, Fs, "room", warm_w=ws) * wsub[..., None] + G.apply(X, Fs, "prod") * (1 - wsub[..., None])
        num, den = gm_(np.clip(sub * S[y0:y1, x0:x1], 0, 1)), gm_(sub)
        out = np.ones_like(S)
        out[y0:y1, x0:x1] = np.clip(num / np.maximum(den, 1e-4), 0, 1)
        return np.where(m[..., None], out, 1.0).astype(np.float32)

    # one pass over the pre-grade stack: the shadows re-solved (full stack) and the public composite kept for the lights
    acc, accp = B.copy(), B.copy()
    wr, wrp = np.ones((h, w), np.float32), np.ones((h, w), np.float32)
    for k, _ in ORDER:
        S = SHD[k]
        Sg = solve(acc, wr, S)
        if k == "cushions":
            np.save(os.path.join(work, "below-cushions-pre.npy"), acc.astype(np.float16))
            np.save(os.path.join(work, "below-cushions-wr.npy"), wr.astype(np.float16))
        a = LAY[k][..., 3:4]
        isroom = 1.0 if KIND[k] == "room" else 0.0
        acc = acc * S
        acc = acc * (1 - a) + LAY[k][..., :3] * a
        wr = wr * (1 - a[..., 0]) + a[..., 0] * isroom
        if k != "framed-art":
            accp = accp * S
            accp = accp * (1 - a) + LAY[k][..., :3] * a
            wrp = wrp * (1 - a[..., 0]) + a[..., 0] * isroom
        SHD[k] = Sg
    del acc, wr
    SHDG = SHD
    # the layers graded in place
    for k, _ in ORDER:
        Lk = LAY[k]
        if KIND[k] == "room":
            Lk[..., :3] = G.apply(Lk[..., :3], F, "room", warm_w=warm)
        else:
            iw = G.iron_weight(Lk[..., :3], Lk[..., 3]) if k in IRON else None
            gp = G.apply(Lk[..., :3], F, "prod", iron_w=iw)
            if k == "wall-decor":            # the niche interior that rides with the vessels is room: the base's grade
                rw = (~vessels & (Lk[..., 3] > 0)).astype(np.float32)[..., None]
                gp = gp * (1 - rw) + G.apply(Lk[..., :3], F, "room", warm_w=warm) * rw
            Lk[..., :3] = gp
    LAYG = LAY
    LIGHTS = {}
    for k, Lg in (("pendant", LgP), ("accent-sconces", LgS)):
        m = Lg.max(-1) > 0.001
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        sub = accp[y0:y1, x0:x1]
        wsub = wrp[y0:y1, x0:x1]
        Fs = {kk: (vv[y0:y1, x0:x1] if isinstance(vv, np.ndarray) else vv) for kk, vv in F.items()}
        Fs["beam_w"] = None
        ws = warm[y0:y1, x0:x1]
        gm_ = lambda X: G.apply(X, Fs, "room", warm_w=ws) * wsub[..., None] + G.apply(X, Fs, "prod") * (1 - wsub[..., None])
        lit = 1 - (1 - sub) * (1 - Lg[y0:y1, x0:x1])
        gb, gl = gm_(sub), gm_(lit)
        Lg2 = np.zeros_like(Lg)
        Lg2[y0:y1, x0:x1] = np.clip((gl - gb) / np.maximum(1 - gb, 1e-3), 0, 1)
        LIGHTS[k] = np.where(m[..., None], Lg2, 0.0).astype(np.float32)
    # the cone on the lime: at least 6 L over the wall around it (design review condition), else x1.3 inside the cone only
    cone_check = {}
    accg_pub = Bg.copy()
    for k, _ in ORDER:
        if k == "framed-art":
            continue
        accg_pub = accg_pub * SHDG[k]
        a = LAYG[k][..., 3:4]
        accg_pub = accg_pub * (1 - a) + LAYG[k][..., :3] * a
    for side, (ax, ay) in (("L", aL), ("R", aR)):
        cx, cy = int(ax), int(ay + 70)
        lit = 1 - (1 - accg_pub) * (1 - LIGHTS["accent-sconces"])
        Lc = float(np.median(lab(lit[cy - 8:cy + 8, cx - 8:cx + 8])[..., 0]))
        Lw = float(np.median(lab(accg_pub[cy - 8:cy + 8, cx + 120:cx + 150])[..., 0]))
        cone_check[side] = dict(centre_L=round(Lc, 1), wall_L=round(Lw, 1), lift=round(Lc - Lw, 1))
    if min(v["lift"] for v in cone_check.values()) < 6.0:
        LIGHTS["accent-sconces"] = np.clip(LIGHTS["accent-sconces"] * 1.3, 0, 1)
        cone_check["boost"] = "x1.3 inside the cones (one was under +6 L)"
    rec["lights"]["cone_check"] = cone_check
    # F9: the niche vessels whitened against the graded niche wall; the red at lips / handles kept
    WDg = LAYG["wall-decor"]
    Lw_ = lab(Bg[790:835, 2335:2530]).reshape(-1, 3)
    wallL = float(np.median(Lw_[:, 0]))
    Lv = lab(WDg[..., :3])
    vm = vessels & (WDg[..., 3] > 0)
    m0 = np.median(Lv[vm], 0)
    lip = np.zeros((h, w), bool)                      # the red is kept only on each vessel's lip (its top 8 px)
    n_, lb_, st_, _ = cv2.connectedComponentsWithStats(vessels.astype(np.uint8))
    for k_ in range(1, n_):
        y_top = st_[k_, 1]
        lip |= (lb_ == k_) & (np.arange(h)[:, None] < y_top + 8)
    red = np.clip((Lv[..., 1] - m0[1] - 3.0) / 5.0, 0, 1) * lip
    wv = ((WDg[..., 3] > 0).astype(np.float32) * (1 - red)).astype(np.float32)
    Ln = Lv.copy()
    Ln[..., 0] = np.clip(wallL + 6.0 + cv2.GaussianBlur((Lv[..., 0] - m0[0]).astype(np.float32), (0, 0), 0.8) * 0.55, 0, 98)
    Ln[..., 1] = 1.0 + (Lv[..., 1] - m0[1]) * 0.45
    Ln[..., 2] = 3.0 + (Lv[..., 2] - m0[2]) * 0.45
    WDg[..., :3] = WDg[..., :3] * (1 - wv[..., None]) + G.rgb(Ln) * wv[..., None]
    after = lab(WDg[..., :3])[vm]
    fixes["wall-decor lime-wash (F9, after the grade)"] = dict(niche_wall_L=round(wallL, 1), before_Lab=[round(float(v), 1) for v in m0],
                                                               after_Lab=[round(float(v), 1) for v in np.median(after, 0)],
                                                               red_kept_px=int(((red > 0.5) & vm).sum()), red_kept_where="the lips (top 8 px)")
    # B2: set A's rust and olive against their SKU photo medians, with set A's white as the shade reference (after the grade)
    CA = LAYG["cushions"]
    La = lab(CA[..., :3])
    am = CA[..., 3] > 0.5
    xs_ = np.arange(w)[None, :]
    white = am & (La[..., 0] > 55) & (np.hypot(La[..., 1], La[..., 2]) < 10) & (xs_ < 1960)
    rust = am & (La[..., 1] > 10) & (xs_ < 1960)
    olive = am & ~rust & ~white & (La[..., 2] > 8) & (La[..., 1] < 9) & (xs_ < 1960)
    clean = lambda m: cv2.morphologyEx(cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)),
                                       cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)).astype(bool) & am
    rust, olive, white = clean(rust), clean(olive), clean(white)
    # the white 50 first: a warm off-white in the photo (b* +9); in the room's cool shade at least +3 (brief ch. 6): b* to +4.5
    wmed = CC.lit_median(La, white)
    ws_ = cv2.GaussianBlur(white.astype(np.float32), (0, 0), 1.0) * am
    b2 = dict(white=dict(before=[round(float(v), 1) for v in wmed]))
    if wmed[2] < 4.5:
        La[..., 2] = La[..., 2] + (4.5 - wmed[2]) * ws_
        La[..., 1] = La[..., 1] + (0.8 - wmed[1]) * ws_ * 0.5
    off = CC.white_offset(La, white)
    b2["white"]["after"], b2["offset"] = off["white_room"], off
    for nm, mk in (("rust", rust), ("olive", olive)):
        wsoft = cv2.GaussianBlur(mk.astype(np.float32), (0, 0), 1.0) * am
        La, row = CC.correct(La, mk, nm, off, wsoft)
        b2[nm] = row
    CA[..., :3] = np.where(CA[..., 3:4] > 0, G.rgb(La), CA[..., :3])
    rec["b2_set_A"] = b2
    json.dump(off, open(os.path.join(work, "cush-offset.json"), "w"))
    # B2, the pendant (in the same pass; it is replaced by FB54): the outer weave without the glow toward honey #B98A55
    PD = LAYG["pendant"]
    Lp = lab(PD[..., :3])
    pm_ = (PD[..., 3] > 0.5) & (Lp[..., 0] < 80) & (Lp[..., 2] > 8)
    pm_ = CC.clean(pm_, PD[..., 3] > 0.5)
    Lp2, prow = CC.correct(Lp, pm_, "pendant", off, cv2.GaussianBlur(pm_.astype(np.float32), (0, 0), 1.0) * (PD[..., 3] > 0))
    PD[..., :3] = np.where(PD[..., 3:4] > 0, G.rgb(Lp2), PD[..., :3])
    b2["pendant"] = prow
    np.save(os.path.join(work, "cushA-masks.npy"), np.stack([white, rust, olive]))
    # write (the shared finish baked in: grain seed 1540 and the vignette, as before)
    vig, gfield = SP.finish_fields(h, w)
    base8 = np.clip(np.rint(Bg * 255), 0, 255).astype(np.uint8)
    base_b = SP.bake(base8, vig, gfield)
    Image.fromarray(base_b).save(os.path.join(stage, "plate-PMED-fix1.png"), optimize=True)
    Image.fromarray(base_b).save(os.path.join(stage, "plate-PMED-unlit-fix1.png"), optimize=True)
    layers_files, manifest_layers = [], []
    for k, z in ORDER:
        pid = PRODUCT[k]
        Lk = LAYG[k]
        a = Lk[..., 3]
        rgb8 = np.clip(np.rint(Lk[..., :3] * 255), 0, 255).astype(np.uint8)
        rgba = np.dstack([SP.bake(rgb8, vig, gfield), np.rint(np.clip(a, 0, 1) * 255).astype(np.uint8)])
        rgba[rgba[..., 3] == 0] = 0
        sh8 = np.rint(np.clip(SHDG[k], 0, 1) * 255).astype(np.uint8)
        for sub in ("layers", "shadows"):
            os.makedirs(os.path.join(stage, sub, k), exist_ok=True)
        lp, sp = os.path.join(stage, "layers", k, f"{pid}-fix1.png"), os.path.join(stage, "shadows", k, f"{pid}-fix1.png")
        Image.fromarray(rgba).save(lp, optimize=True)
        Image.fromarray(sh8).save(sp, optimize=True)
        layers_files.append((k, rgba, sh8))
        ys, xs = np.nonzero(rgba[..., 3] > 0)
        manifest_layers.append(dict(slot=k, product=pid, z=z, shadow_z=SP.SHADOW_Z.get(k, z - 1), default=True,
                                    layer=f"layers/{k}/{pid}-fix1.png", shadow=f"shadows/{k}/{pid}-fix1.png",
                                    alpha_px=int((a > 0.5).sum()), shadow_px=int((sh8 < 254).any(-1).sum()),
                                    bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]))
        rec["layers"][k] = dict(z=z, alpha_px=manifest_layers[-1]["alpha_px"], shadow_px=manifest_layers[-1]["shadow_px"],
                                bbox_px=manifest_layers[-1]["bbox_px"])
    os.makedirs(os.path.join(stage, "light"), exist_ok=True)
    lights_files, manifest_lights = [], []
    for k in ("pendant", "accent-sconces"):
        Lg8 = np.rint(np.clip(LIGHTS[k], 0, 1) * 255).astype(np.uint8)
        name = PRODUCT[k]
        Image.fromarray(Lg8).save(os.path.join(stage, "light", f"{name}-fix1.png"), optimize=True)
        lights_files.append((k, Lg8))
        manifest_lights.append(dict(file=f"light/{name}-fix1.png", z=90, blend="screen", lamps=[k], px=int((Lg8 > 0).any(-1).sum()),
                                    reach_px=SP.LAMP_REACH[k]))
    full = SP.compose(base_b, layers_files, lights_files)
    public = SP.compose(base_b, layers_files, lights_files, skip=("framed-art",))
    Image.fromarray(cv2.resize(full, (1920, 1080), interpolation=cv2.INTER_AREA)).save(os.path.join(stage, "default-frame-m0med-internal-fix1.png"), optimize=True)
    Image.fromarray(cv2.resize(public, (1920, 1080), interpolation=cv2.INTER_AREA)).save(os.path.join(stage, "default-frame-m0med-fix1.png"), optimize=True)
    Image.fromarray(full).save(os.path.join(work, "stack-full.png"))
    Image.fromarray(public).save(os.path.join(work, "stack-public.png"))
    rnd2 = {}
    for k, L8, S8 in layers_files:
        c2 = SP.compose(base_b, layers_files, lights_files, skip=(k,))
        ch = np.abs(c2.astype(int) - full.astype(int)).max(-1) > 0
        reg = dil((L8[..., 3] > 0) | (S8 < 255).any(-1), 1)
        rnd2[k] = dict(changed_px=int(ch.sum()), changed_outside_its_region_px=int((ch & ~reg).sum()))
    # the empty room (exposure A) against the full room (exposure B) outside every product, shadow and light: the same picture
    allreg = np.zeros((h, w), bool)
    for k, L8, S8 in layers_files:
        allreg |= (L8[..., 3] > 0) | (S8 < 255).any(-1)
    for k, Lg8 in lights_files:
        allreg |= (Lg8 > 0).any(-1)
    outsideAll = ~dil(allreg, 1)
    dAB = np.abs(public.astype(int) - base_b.astype(int)).max(-1)
    checks = dict(rnd2_hide_one=rnd2, empty_vs_full_outside_regions=dict(px=int(outsideAll.sum()), max_diff=int(dAB[outsideAll].max()),
                                                                          note="exposure A (the base) and B (the stack) differ only inside a product, its shadow or a light"),
                  split=rec)
    json.dump(checks, open(os.path.join(stage, "checks-m0med-fix1.json"), "w"), indent=1)
    json.dump(dict(layers=manifest_layers, light=manifest_lights), open(os.path.join(work, "split-manifest-part-fix1.json"), "w"), indent=1)
    np.savez_compressed(os.path.join(work, "grade-fields.npz"), c=c, outside=outside_f, warm=warm, beam_w=F["beam_w"],
                        beam_lut_x=blut[0], beam_lut_y=blut[1])
    print(json.dumps({k: v["changed_outside_its_region_px"] for k, v in rnd2.items()}), json.dumps(checks["empty_vs_full_outside_regions"]))
    print(json.dumps(dict(grade=rec["grade"]["exposure"], beams=binfo, cones=cone_check, b2=b2), default=str))


if __name__ == "__main__":
    main(*sys.argv[1:6])
