#!/usr/bin/env python3
"""fix2_m0med.py: M0-MED fix2, the open part of QA M0MED-F4 (docs/qa/qa-m0med-fix1-2026-12-08.json; render-agent, 2026-12-08). 0 tokens.
  HD_M0MED_SCRATCH=<scratch m0-med> python3.12 -I -B fix2_m0med.py <stage> <work> <esun-raw> <esun-in>
New -fix2 files next to the fix1 ones (nothing of fix1 is overwritten):
 (a) the table group
   - fixed-furniture: the table top is the base wherever no table product covers it (the fix1 layer kept hero pixels outside the clay's
     table silhouette: the old objects' ring around the bowl and the tray); inside the layer's table part, 3 px off its outer outline and right up to its inner holes and the hero objects' old footprints (+10 px: the hero's contact shadows were left there);
   - the bowl and the tray: the E-sun contact shadow was inside their cut (opaque). Inside each fix1 alpha the product is found by colour
     (the wood C* > 22, the figs), grown 8 px into the wood in shade but not into the sunlit oak or the edit's near-black blot; the rest
     leaves the alpha and its darkening (the re-registered return over the table, sigma 2.5, at most 45 %, the blot filled from around
     it) goes to the product's own shadow layer (multiply); the alpha is the product with a soft 1 px edge;
 (b) the niche trio: the vessel alpha re-traced anti-aliased (a sigma 2.4 smoothed field, not a stepped mask), the stub on 13K509's left taken
     off with a 7 px opening per vessel, and a soft contact at each foot (22 % at the foot, 5 px) in the wall-decor shadow.
Writes work/split-manifest-part-fix2.json (the fix1 part with the changed slots pointing at -fix2) and work/fix2.json."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import split_m0med as SP  # noqa: E402
from split_m0med_fix1 import fringe_clean, smooth_fill  # noqa: E402
from table_m0med_fix1 import BOX, register  # noqa: E402

dil, lab = SP.dil, SP.lab


def rgba8(p):
    return np.asarray(Image.open(p).convert("RGBA")).copy()


def rgb8(p):
    return np.asarray(Image.open(p).convert("RGB")).copy()


def soft_alpha(m):
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.7)
    a = np.where(m, np.maximum(a, 0.5), a)
    return np.where(dil(m, 1) & ~m, a, np.where(m, 1.0, 0.0))


def main(stage, work, raw_p, in_p):
    scr = os.environ.get("HD_M0MED_SCRATCH", "")
    part = json.load(open(os.path.join(work, "split-manifest-part-fix1.json")))
    E = {e["slot"]: e for e in part["layers"]}
    base = rgb8(os.path.join(stage, "plate-PMED-fix1.png"))
    h, w = base.shape[:2]
    Mall = np.load(os.path.join(scr, "split", "masks.npz"))
    rec = {}
    out = {}
    # (a) 1. the furniture's table = the base off the products
    FF = rgba8(os.path.join(stage, E["fixed-furniture"]["layer"]))
    ffa = FF[..., 3] > 0
    tpart = ffa & dil(Mall["clay_table"], 30) & ~dil(Mall["clay_mattress"], 4)
    # 3 px off the layer's outer outline (the table against the rug and the floor), but right up to the edges of its inner holes (the
    # old objects' footprints, where the fix1 oak shoulder weighted the layer and the base differently: the jagged ring)
    cs_, _ = cv2.findContours(ffa.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    filled_ = np.zeros((h, w), np.uint8)
    cv2.drawContours(filled_, cs_, -1, 1, -1)
    holes = filled_.astype(bool) & ~ffa
    oldfoot = Mall["tray"] | Mall["candle-holders"] | Mall["bowl"] | Mall["table-runner"]
    tpart &= cv2.erode((ffa | dil(oldfoot, 12) | holes).astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    prods = np.zeros((h, w), bool)
    for k in ("table-runner", "tray", "candle-holders", "bowl"):
        prods |= rgba8(os.path.join(stage, E[k]["layer"]))[..., 3] > 0
    Lf, Lb = lab(FF[..., :3].astype(np.float32) / 255)[..., 0], lab(base.astype(np.float32) / 255)[..., 0]
    diff_before = int((tpart & ~prods & (np.abs(Lf - Lb) > 3)).sum())
    # hard (no feather): the layer's soft edge pixels at the footprints carried the hero's contact shadow (the jagged dark line)
    tpart |= ffa & dil(oldfoot, 12) & dil(Mall["clay_table"], 30) & ~dil(Mall["clay_mattress"], 4)
    wt = tpart[..., None].astype(np.float32)
    FF[..., :3] = np.clip(np.rint(FF[..., :3] * (1 - wt) + base * wt), 0, 255).astype(np.uint8)
    Lf2 = lab(FF[..., :3].astype(np.float32) / 255)[..., 0]
    rec["fixed-furniture"] = dict(table_part_px=int(tpart.sum()), off_products_diff_gt3L_before=diff_before,
                                  off_products_diff_gt3L_after=int((tpart & ~prods & (np.abs(Lf2 - Lb) > 3)).sum()))
    # its shadow: the split gave the hero's darkening around the old objects (their contact shadows on the table top, between the
    # furniture's holes) to the furniture's shadow layer; on the table top the furniture casts nothing: 1 there
    FS = rgb8(os.path.join(stage, E["fixed-furniture"]["shadow"]))
    tz = (dil(oldfoot, 14) | holes | tpart) & dil(Mall["clay_table"], 30) & ~dil(Mall["clay_mattress"], 4)
    rec["fixed-furniture"]["shadow_cleared_px"] = int((tz & (FS < 250).any(-1)).sum())
    FS = np.where(tz[..., None], 255, FS).astype(np.uint8)
    out["fixed-furniture"] = (FF, FS)
    # (a) 2. the bowl and the tray: the contact shadow out of the alpha, into the shadow layer
    x0, y0, x1, y1 = BOX
    Ein = rgb8(in_p)
    Er = rgb8(raw_p)
    if Er.shape[:2] != Ein.shape[:2]:
        Er = cv2.resize(Er, (Ein.shape[1], Ein.shape[0]), interpolation=cv2.INTER_AREA)
    Ew, reg = register(Er, Ein)
    Ec = cv2.resize(Ew, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32)
    old = rgba8(os.path.join(stage, E["bowl"]["layer"]))[..., 3] > 0
    for k in ("tray", "candle-holders", "table-runner"):
        old |= rgba8(os.path.join(stage, E[k]["layer"]))[..., 3] > 0
    region = dil(Mall["clay_table"] | old, 24)[y0:y1, x0:x1]
    Bc = base[y0:y1, x0:x1].astype(np.float32)
    same = (np.abs(cv2.GaussianBlur(Ec, (0, 0), 2) - cv2.GaussianBlur(Bc, (0, 0), 2)).mean(-1) < 5) & ~region
    for i in range(3):
        p = np.polyfit(Ec[..., i][same], Bc[..., i][same], 1)
        Ec[..., i] = Ec[..., i] * p[0] + p[1]
    Ecan = base.astype(np.float32).copy()
    Ecan[y0:y1, x0:x1] = np.clip(Ec, 0, 255)
    # the table under the products is the furniture layer now (the base); the ratio of the return over it
    under = FF[..., :3].astype(np.float32)
    r = (Ecan + 2) / (under + 2)
    rmean = r.mean(-1)
    spread = r.max(-1) / np.maximum(r.min(-1), 1e-3)
    shadowlike = (rmean < 0.95) & (spread < 1.12)
    Y = lambda a: cv2.GaussianBlur(a.mean(-1), (0, 0), 1.0)
    ratio = np.clip(Y(Ecan) / np.maximum(Y(under), 1.0), 0.25, 1.0)
    for k in ("bowl", "tray"):
        L8 = rgba8(os.path.join(stage, E[k]["layer"]))
        S8 = rgb8(os.path.join(stage, E[k]["shadow"]))
        m = L8[..., 3] > 127
        # the product by colour inside its fix1 alpha: the wood (C* > 22, L < 80) and the figs (purple, or yellow-green tops), closed,
        # filled, then grown 8 px into the wood in shade but never into the sunlit oak (L > 60, C* < 22) or the near-black blot of the
        # edit's cast shadow (L < 35, C* < 10); the rest of the old alpha is the contact shadow, which goes to the shadow layer
        Lk = lab(L8[..., :3].astype(np.float32) / 255)
        Lc, ac, bc = Lk[..., 0], Lk[..., 1], Lk[..., 2]
        Cc = np.hypot(ac, bc)
        wood = m & (Cc > 22) & (Lc < 80)
        fig = m & (Cc > 8) & (Lc < 75) & (((ac > 4) & (bc < 16)) | ((bc > 16) & (ac < 5) & (Lc > 40)))
        kk = cv2.morphologyEx((wood | fig).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        cs = [c for c in cv2.findContours(kk, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0] if cv2.contourArea(c) >= 60]
        f0 = np.zeros((h, w), np.uint8)
        cv2.drawContours(f0, cs, -1, 1, -1)
        core = cv2.morphologyEx(f0, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool) & m
        oak, blot = (Lc > 60) & (Cc < 22), (Lc < 35) & (Cc < 10)
        grow = cv2.dilate(core.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17))).astype(bool)
        f1 = cv2.morphologyEx((core | (m & grow & ~oak & ~blot)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        cs = cv2.findContours(f1, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
        f2 = np.zeros((h, w), np.uint8)
        cv2.drawContours(f2, [c for c in cs if cv2.contourArea(c) >= 60], -1, 1, -1)   # the tray is in parts under the plates
        core = cv2.morphologyEx(f2, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))).astype(bool) & m
        blotm = m & ~core & blot
        a = soft_alpha(core)
        rgb = fringe_clean(L8[..., :3].astype(np.float32) / 255, a)
        N8 = np.dstack([np.clip(np.rint(rgb * 255), 0, 255).astype(np.uint8), np.rint(a * 255).astype(np.uint8)])
        N8[N8[..., 3] == 0] = 0
        moved = m & ~core
        S = S8.astype(np.float32) / 255
        # the moved contact shadow: soft (sigma 2.5), at most 45 % dark, the black blot of the edit replaced by its surroundings
        rr = np.where(blotm, np.nan, ratio)
        rr = np.where(np.isnan(rr), cv2.GaussianBlur(np.nan_to_num(rr, nan=1.0), (0, 0), 4.0), rr)
        rr = np.clip(cv2.GaussianBlur(rr.astype(np.float32), (0, 0), 2.5), 0.55, 1.0)
        wv = cv2.GaussianBlur(dil(moved, 2).astype(np.float32), (0, 0), 1.5)[..., None]
        S = np.minimum(S, 1 - (1 - rr[..., None]) * wv)
        # then the field over the freed pixels is filled smoothly from around them (no patch in the old alpha's shape), and a soft
        # contact (25 % at the product's edge, 3 px) is laid around the new outline
        S = smooth_fill(S, dil(moved, 2) & ~core, 5.0)
        dd = cv2.distanceTransform((~core).astype(np.uint8), cv2.DIST_L2, 5)
        contact = np.where((dd > 0) & (dd <= 9), 1 - 0.25 * np.exp(-dd / 3.0), 1.0).astype(np.float32)
        S = np.minimum(S, contact[..., None])
        S = np.where((N8[..., 3:4] > 0) & ~dil(moved, 2)[..., None], S8.astype(np.float32) / 255, S)
        out[k] = (N8, np.rint(np.clip(S, 0, 1) * 255).astype(np.uint8))
        ys, xs = np.nonzero(core)
        rec[k] = dict(alpha_px_before=int(m.sum()), alpha_px_after=int(core.sum()), shadow_moved_px=int(moved.sum()),
                      bbox_after=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1])
    # the four table products' shadows: the fix1 field (the return over the base within 40 px, by ownership) had hard edges where the
    # ownership ended and inside the old alphas; softened (sigma 3) and faded over the last 15 px of each product's 40 px zone
    for k in ("bowl", "tray", "candle-holders", "table-runner"):
        if k in out:
            L8, S8 = out[k]
        else:
            L8, S8 = rgba8(os.path.join(stage, E[k]["layer"])), rgb8(os.path.join(stage, E[k]["shadow"]))
        S = S8.astype(np.float32) / 255
        pa = L8[..., 3] > 0
        dk = cv2.distanceTransform((~pa).astype(np.uint8), cv2.DIST_L2, 5)
        fade = np.clip((40.0 - dk) / 15.0, 0, 1)[..., None]
        Sb = cv2.GaussianBlur(S, (0, 0), 3.0)
        S2 = 1 - (1 - np.minimum(Sb, 1.0)) * fade
        dd = cv2.distanceTransform((~pa).astype(np.uint8), cv2.DIST_L2, 5)
        contact = np.where((dd > 0) & (dd <= 9), 1 - 0.25 * np.exp(-dd / 3.0), 1.0).astype(np.float32)[..., None]
        S2 = np.maximum(S2, 0.6)                    # the edit's near-black blot never reads as a hole in the table
        S2 = np.minimum(S2, contact) if k in ("bowl", "tray") else S2
        S2 = np.where(pa[..., None], S, S2)
        out[k] = (L8, np.rint(np.clip(S2, 0, 1) * 255).astype(np.uint8)) if k in ("bowl", "tray") else (None, np.rint(np.clip(S2, 0, 1) * 255).astype(np.uint8))
    rec["table_shadows"] = "the four table products' shadows softened (sigma 3) and faded over the last 15 px of their 40 px zone"
    rec["registration"] = {k: reg[k] for k in ("inliers", "residual_px_at_2560")}
    # (b) the niche trio
    WD = rgba8(os.path.join(stage, E["wall-decor"]["layer"]))
    WS = rgb8(os.path.join(stage, E["wall-decor"]["shadow"]))
    m = WD[..., 3] > 127
    n, lb, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    clean = np.zeros((h, w), bool)
    feet = []
    for j in range(1, n):
        if st[j, 4] < 150:
            continue
        v = (lb == j).astype(np.uint8)
        v = cv2.morphologyEx(v, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
        clean |= v.astype(bool)
        ys, xs = np.nonzero(v)
        yb = ys.max()
        bx = xs[ys >= yb - 2]
        feet.append((int(bx.min()), int(bx.max()), int(yb)))
    field = cv2.GaussianBlur(clean.astype(np.float32), (0, 0), 2.4)
    a = np.clip((field - 0.5) * 2.0 + 0.5, 0, 1)
    a = np.where(a < 0.04, 0.0, a)
    keep_core = clean | (a > 0)
    rgb = fringe_clean(WD[..., :3].astype(np.float32) / 255, np.where(clean, 1.0, a * 0.98))
    N8 = np.dstack([np.clip(np.rint(rgb * 255), 0, 255).astype(np.uint8), np.rint(a * 255).astype(np.uint8)])
    N8[N8[..., 3] == 0] = 0
    S = WS.astype(np.float32) / 255
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for xa, xb, yb in feet:
        cx, rx = (xa + xb) / 2.0, max((xb - xa) / 2.0 + 3, 4)
        d = np.clip(1 - ((xx - cx) / rx) ** 2, 0, 1) * np.exp(-np.clip(yb + 1 - yy, 0, None) / 2.5) * (yy <= yb + 2) * (yy >= yb - 6)
        S = np.minimum(S, (1 - 0.22 * d)[..., None])
    S = np.where((N8[..., 3:4] >= 250), WS.astype(np.float32) / 255, S)
    out["wall-decor"] = (N8, np.rint(np.clip(S, 0, 1) * 255).astype(np.uint8))
    rec["wall-decor"] = dict(alpha_px_before=int(m.sum()), alpha_px_after=int((N8[..., 3] > 127).sum()), feet=feet,
                             how="anti-aliased re-trace (gaussian 2.4 field, slope 2.0), 7 px opening per vessel, a 22 % contact at each foot")
    # write -fix2 and the manifest part
    p2 = json.loads(json.dumps(part))
    for e in p2["layers"]:
        k = e["slot"]
        if k not in out:
            continue
        L8, S8 = out[k]
        if L8 is not None:
            lp = e["layer"].replace("-fix1.png", "-fix2.png")
            Image.fromarray(L8).save(os.path.join(stage, lp), optimize=True)
            e["layer"] = lp
        else:
            L8 = rgba8(os.path.join(stage, e["layer"]))
        if S8 is not None:
            sp = e["shadow"].replace("-fix1.png", "-fix2.png")
            Image.fromarray(S8).save(os.path.join(stage, sp), optimize=True)
            e["shadow"] = sp
        ys, xs = np.nonzero(L8[..., 3] > 0)
        e["alpha_px"] = int((L8[..., 3] > 127).sum())
        e["bbox_px"] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
    json.dump(p2, open(os.path.join(work, "split-manifest-part-fix2.json"), "w"), indent=1)
    json.dump(rec, open(os.path.join(work, "fix2.json"), "w"), indent=1)
    print(json.dumps(rec))


if __name__ == "__main__":
    main(*sys.argv[1:5])
