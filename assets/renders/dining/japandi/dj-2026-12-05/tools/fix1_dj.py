#!/usr/bin/env python3
"""fix1_dj.py: fix round 1 of D1-J / D2-J, the split side (render-agent, 2026-12-08). 0 tokens, no var2 call, no supplier image.
QA docs/qa/qa-dj-2026-12-05.json (DJ-B1..B7, DJ-M1) and the design review japandi-dj-design-review-2026-12-05.md (DJD-B1, M1-M6 and the
2026-12-08 addendum: the 10 % rule waived for B2-B6, one code attempt each, at the designer's scales). Runs after fix1_prep_dj.py
(the hero-side grading: B1 colour, M2 niche, B6 mugs, M5 towels, M1/M4 tone). New files only (-fix1); nothing existing is overwritten.

  B7   the lit bases rebuilt as the unlit plate x a multi-scale light-ratio field (split_dj.ratio_ms / split_ms), no hero_zone: every
       hero and edit footprint, every projected, swapped or vacated footprint and the old E3 square are holes interpolated across;
       the projected cruet and mills cut at their counter line.
  B1   the stone block's up-wash capped in the ratio field (<= 60 % of the down cone, gone 1.5 block heights up). fix1_prep_dj.py
       had tamed it in the hero's pixels, which flattened the plaster above the block; that zone of the hero is taken back from the
       ungraded hero here (the block's colour stays fix1's).
  B2   the lava holders x0.81 / x0.70 about their foot contacts, resampled from the e1b raw return; the tapers keep their size and
       drop into the lowered cups.
  B3   the front walnut board x1.25 wide, x1.19 high about its bottom centre, from the e3c raw return; D1-J projected from D2-J.
  B4   the moon jar: D2-J's jar, rows remapped to the SKU profile (widest 41 % from the top, foot 0.48 of the width, rim and
       shoulder x0.91), its lit side lifted (p95 >= 35, mean not raised); D1-J takes it projected.
  B5   the rice bowls x0.85 wide, x0.80 high about each foot.
  B6   the mugs' shadow follows fix1_prep's cone warp.
  every refit object gets a new shadow: its old shadow field warped with the object.
  M1a  fixed-furniture completed under the runner, holders, vase and bench pad from its own grain (plane clones in the clay's
       geometry), the table runner completed under the holders and the vase.
  M3   the right lantern's reflection in the D1-J glass, in the dining-pendant layer.
  M5   every layer's alpha clipped to its silhouette + 2 px; the moon jar's side and bottom rim ring trimmed.
  python3.12 -I -B fix1_dj.py <scratch dj folder> <repo dj folder>"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clay_dj as C  # noqa: E402
import masks_dj as MK  # noqa: E402
import split_dj as SD  # noqa: E402

dil, ero = MK.dil, MK.ero
rd = SD.rd
q8 = SD.q8
f32 = lambda a8: a8.astype(np.float32) / 255


def lab(a8):
    l = cv2.cvtColor(a8, cv2.COLOR_RGB2Lab).astype(np.float32)
    l[..., 0] *= 100 / 255
    l[..., 1:] -= 128
    return l


def boxmask(shape, b):
    m = np.zeros(shape, bool)
    x0, y0, x1, y1 = map(int, b)
    m[max(y0, 0):y1, max(x0, 0):x1] = True
    return m


def bbox(m):
    ys, xs = np.nonzero(m)
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


# ---- 0. the heroes, with fix1_prep's tamed zone above the block taken back -------------------------------------------------------
def heroes(work):
    ret, sp = os.path.join(work, "ret"), os.path.join(work, "split")
    prep = json.load(open(os.path.join(sp, "fix1-prep.json")))
    rec = {}
    out = {}
    # D2-J: the zone fix1_prep tamed (rows above the block, +-70 px) back from hd2j-s5, the recoloured block (and 1 px) kept
    H2f, H2s = rd(os.path.join(ret, "hd2j-fix1.png")), rd(os.path.join(ret, "hd2j-s5.png"))
    x0, y0, x1, y1 = prep["d2_uplight"]["box"]
    blk = boxmask(H2f.shape[:2], (x0, y0, x1, y1)) & (lab(H2s)[..., 0] > 30)
    z = boxmask(H2f.shape[:2], (x0 - 70, 0, x1 + 70, y0 + 2))
    z = dil(z, 24) & ~dil(blk, 1)
    zf = np.where(dil(blk, 1), 0.0, cv2.GaussianBlur(z.astype(np.float32), (0, 0), 5.0))[..., None]   # fix1's 8-bit Lab round trip
    H2 = np.clip(np.rint(H2s * zf + H2f * (1 - zf)), 0, 255).astype(np.uint8)                       # differs by a few levels: feathered
    out["zone2"] = z
    rec["d2_reverted_px"] = int((H2 != H2f).any(-1).sum())
    # fix2 (DJ-B8 a): the old E3 block's top is still drawn above the new block's left half (a pale cap at x 618-645, y 224-247):
    # those few pixels are the clean right half of the cone's base mirrored about the block's axis (the washer is symmetric
    # there), feathered 2 px; left of the block the old square stays a hole (run())
    e3d = json.load(open(os.path.join(ret, "e3d-input.json")))
    axis = (e3d["placed"][0] + e3d["placed"][2]) / 2
    cap = boxmask(H2.shape[:2], (e3d["drawn"][0] - 4, e3d["drawn"][1] - 5, e3d["drawn"][2] + 4, e3d["placed"][1] + 3)) & ~dil(blk, 1)
    yy, xx = np.mgrid[0:H2.shape[0], 0:H2.shape[1]].astype(np.float32)
    mir = cv2.remap(H2, (2 * axis - xx).astype(np.float32), yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    cf = np.where(dil(blk, 1), 0.0, cv2.GaussianBlur(dil(cap, 1).astype(np.float32), (0, 0), 1.0))[..., None]
    H2 = np.clip(np.rint(mir * cf + H2 * (1 - cf)), 0, 255).astype(np.uint8)
    rec["d2_cap_mirrored_px"] = int(cap.sum())
    out["H2"], out["blk2"] = H2, blk
    # D1-J: the same zone back from the three ungraded vase states (fix1_prep graded nothing else there)
    x0, y0, x1, y1 = prep["d1_uplight"]["box"]
    z1 = dil(boxmask(H2f.shape[:2], (x0 - 70, 0, x1 + 70, y0 + 2)), 30)
    for key, src, fx in (("H1", "hd1j-s7.png", "hd1j-fix1.png"), ("H1v2", "hd1j-v2.png", "hd1j-v2-fix1.png"), ("H1v3", "hd1j-v3.png", "hd1j-v3-fix1.png")):
        Hs, Hf = rd(os.path.join(ret, src)), rd(os.path.join(ret, fx))
        ring = dil(z1, 6) & ~z1
        rec[f"{key}_seam_levels"] = int(np.abs(Hs[ring].astype(int) - Hf[ring].astype(int)).max())   # 0: fix1 == ungraded round the zone
        zf = cv2.GaussianBlur(z1.astype(np.float32), (0, 0), 5.0)[..., None]
        out[key] = np.clip(np.rint(Hs * zf + Hf * (1 - zf)), 0, 255).astype(np.uint8)
    out["H1u"] = rd(os.path.join(ret, "hd1j-s7.png"))                 # ungraded, for the furniture clones (graded after)
    out["P1"] = rd(os.path.join(ret, "pd1j-r1-jamb.png"))
    out["P2"] = rd(os.path.join(ret, "pd2j-fix1.png"))
    if TAG not in ("fix1", "fix2"):                               # fix3 (DJ-B8 b): one grade over the whole niche of the plate
        import fix1_prep_dj as FP
        P0 = rd(os.path.join(ret, "pd2j-r1-fix.png"))
        l0 = FP.tolab(P0)
        niche = boxmask(P0.shape[:2], (1780, 380, 2240, 770)) & (np.hypot(l0[..., 1], l0[..., 2]) > 10)
        niche = cv2.morphologyEx(niche.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0
        wgt = 1 - np.clip((l0[..., 0] - 72) / 14, 0, 1)
        a8 = FP.recolour(P0, niche, cscale=0.62, hto=62.0, w=wgt)
        l = FP.tolab(a8)
        Ln = np.where(l[..., 0] > 42, 42 + (l[..., 0] - 42) * 0.55, l[..., 0])
        l[..., 0] = np.where(niche, l[..., 0] * (1 - wgt) + Ln * wgt, l[..., 0])
        out["P2"] = np.where(niche[..., None], FP.torgb(l), out["P2"])
        out["P2_regraded"] = True
        rec["d2_plate_niche_graded_px"] = int(niche.sum())
    return out, rec


def masks(work, H2, H1):
    sp = os.path.join(work, "split")
    M1 = dict(np.load(os.path.join(sp, "masks-d1.npz")))
    M2 = dict(np.load(os.path.join(sp, "masks-d2-fix1.npz")))
    M2o = dict(np.load(os.path.join(sp, "masks-d2.npz")))
    e3d = json.load(open(os.path.join(work, "ret", "e3d-input.json")))
    x0, y0, x1, y1 = e3d["drawn"]
    X0, Y0, X1, Y1 = e3d["placed"]
    h, w = H2.shape[:2]
    prior = np.zeros((h, w), bool)
    prior[Y0:Y1, X0:X1] = cv2.resize(M2o["kitchen-sconce"][y0:y1, x0:x1].astype(np.uint8), (X1 - X0, Y1 - Y0), interpolation=cv2.INTER_NEAREST) > 0
    M2["kitchen-sconce"] = MK.refine(H2, prior, 2, 5) & dil(prior, 3)
    M2o["kitchen-sconce"] = M2["kitchen-sconce"]
    # DJD-M5, the towels: fix1_prep cut the towel mask at L* > 28 AFTER darkening the grey towel, which cut the grey towel's own
    # folds away; the cut is made on the hero before the darkening (it still drops the oven front seen inside the old alpha)
    s2 = dict(np.load(os.path.join(work, "seg", "d2", "seg.npz")))
    Ls5 = lab(rd(os.path.join(work, "ret", "hd2j-s5.png")))[..., 0]
    tw = (s2["i49"] | s2["i50"]) & (Ls5 > 28)
    tw = cv2.morphologyEx(tw.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
    tw &= s2["i49"] | s2["i50"]
    cn, _ = cv2.findContours(tw.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    tw2 = np.zeros(tw.shape, np.uint8)
    cv2.drawContours(tw2, [c for c in cn if cv2.contourArea(c) > 40], -1, 1, -1)
    M2["tea-towel"] = (tw2 > 0) & (s2["i49"] | s2["i50"])
    return M1, M2, M2o, dict(e3_old_square=list(map(int, (x0, y0, x1, y1))), e3d_block=list(map(int, (X0, Y0, X1, Y1))))


# ---- 1. the splits (D2-J pass 1 -> D1-J -> D2-J pass 2), the M0-J order of split_dj.main, with split_ms -------------------------
PROJ_D2_D1 = {"cutting-boards": ((1690, 500, 1990, 790), 10, True), "kitchen-sconce": ((1520, 200, 1760, 480), 6, False),
              "open-shelf-ceramics": ((1500, 300, 1760, 520), 6, False)}   # the jar keeps D2-J's tone: both heroes drew it alike
PROJ_D1_D2 = ("condiment-cruet", "condiment-mills", "bowl", "bowl-pears")
ZONE_D1_D2 = (1150, 560, 1560, 800)


def layer_of(S, k):
    return next(L for L in S["layers"] if L[0] == k)


def set_layer(S, k, rgba8, sh8):
    for L in S["layers"]:
        if L[0] == k:
            L[1], L[2] = rgba8, sh8
            return
    raise KeyError(k)


def counter_cut(rgba, ids_obj, name):
    """the projected cruet / mills: alpha below the object's foot (its clay foot line, aligned to the layer's own silhouette) is cut:
    those rows are D1-J's counter (QA DJ-B7 d)"""
    a = rgba[..., 3]
    core = a > 0.5
    ys, xs = np.nonzero(core)
    out = rgba.copy()
    cut = np.zeros(a.shape, bool)
    cols = np.nonzero(ids_obj.any(0))[0]
    for x in range(xs.min() - 3, xs.max() + 4):
        col = np.nonzero(ids_obj[:, x])[0]
        if not len(col):                                          # beside the clay silhouette: the nearest clay column's foot
            xn = cols[np.argmin(np.abs(cols - x))]
            col = np.nonzero(ids_obj[:, xn])[0]
        cut[col.max() + 1:, x] = True
    rec = dict(cut_px=int((cut & (a > 0.1)).sum()))
    out[cut] = 0
    return out, rec


def regrade_niche(R, M2o, M2, seg2, rec):
    """DJD-M2 completed: fix1_prep graded the niche to smoked oak but left out 2 px round the mugs and rice bowls (hero and plate);
    the refits uncover that ring and the old footprints, so the same grade is applied there now (the plate: the whole ring; the
    hero: the ring less the products as they are now)"""
    import fix1_prep_dj as FP
    prod = M2o["mug-set"] | M2o["tableware-set"]
    box = boxmask(prod.shape, (1780, 380, 2240, 770))                # the niche
    out = {}
    for nm, keep in (("P2", np.zeros_like(prod)), ("H2", M2["mug-set"] | M2o["tableware-set"])):
        a8 = R[nm]
        l0 = FP.tolab(a8)
        honey = np.hypot(l0[..., 1], l0[..., 2]) > 20               # the segment's margin round the products, never graded
        m = dil(prod, 24) & box & honey & ~keep & (l0[..., 0] < 72)
        m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
        m &= ~keep
        L = FP.tolab(a8)[..., 0]
        wgt = 1 - np.clip((L - 72) / 14, 0, 1)
        a8 = FP.recolour(a8, m, cscale=0.62, hto=62.0, w=wgt)
        l = FP.tolab(a8)
        Ln = np.where(l[..., 0] > 42, 42 + (l[..., 0] - 42) * 0.55, l[..., 0])
        l[..., 0] = np.where(m, l[..., 0] * (1 - wgt) + Ln * wgt, l[..., 0])
        R[nm] = np.where(m[..., None], FP.torgb(l), R[nm])
        out[nm] = int(m.sum())
    rec["M2_niche_ring_regraded_px"] = out


def run(work, repo, refit_d2=None, refit_d1=None, post=None, dump=None):
    R, rec = heroes(work)
    H1, H2, P1, P2 = R["H1"], R["H2"], R["P1"], R["P2"]
    M1, M2, M2o, rm = masks(work, H2, H1)
    rec.update(rm)
    if R.get("P2_regraded"):                                   # fix3: the plate is graded whole; the hero ring still needs it
        P2keep = R["P2"]
        regrade_niche(R, M2o, M2, dict(np.load(os.path.join(work, "seg", "d2", "seg.npz"))), rec)
        R["P2"] = P2keep
    else:
        regrade_niche(R, M2o, M2, dict(np.load(os.path.join(work, "seg", "d2", "seg.npz"))), rec)
    H2, P2 = R["H2"], R["P2"]
    h, w = H2.shape[:2]
    sp = os.path.join(work, "split")
    vac2 = np.load(os.path.join(sp, "d2-vacated-fix1.npy"))
    seg1 = dict(np.load(os.path.join(work, "seg", "d1", "seg.npz")))
    seg2 = dict(np.load(os.path.join(work, "seg", "d2", "seg.npz")))
    win1 = np.any([seg1[f"i{i:02d}"] for i in (26, 28, 29, 30)], 0)
    sq = boxmask((h, w), rm["e3_old_square"])
    old2 = np.any([M2o[k] for k in M2o], 0)                    # the hero's own drawings (mugs and towels before fix1_prep)
    lamp2_ = rm["e3d_block"]
    left_of_block = boxmask((h, w), (0, 0, lamp2_[0] + 1, h))
    below_top = boxmask((h, w), (0, lamp2_[1] + 2, w, h))
    holes2 = (dil(sq, 3) & left_of_block & below_top) | old2 | vac2   # the old E3 square beside the block (QA DJ-B7 c; fix2 DJ-B8 a:
                                                                # above the block the hero's cone base is clean and stays)
    shz2 = np.zeros((h, w), bool)
    for k in ("mug-set", "tea-towel"):
        shz2 |= dil(M2o[k], SD.RADIUS[k])
    lamp2 = tuple(rm["e3d_block"])
    beside2 = np.zeros((h, w), bool)
    beside2[lamp2[1] + 2:lamp2[3] - 2] = True
    blk2b = boxmask((h, w), lamp2)
    leftof = boxmask((h, w), (0, 0, lamp2[0] - 6, h))
    row2 = dil(seg2["i27"], 2) | (dil(sq, 4) & beside2 & leftof)   # the counter top; the old square beside the block, by rows
    col2 = dil(blk2b, 10) & ~beside2 & ~leftof                  # straight above and below the block (its cones)
    holes2 |= dil(M2o["open-shelf-ceramics"], 8)                # the hero drew a lit rim round the jar: out of the light field
    # pass 1, D2-J: the home of the boards, the stone block and the moon jar
    S2a = SD.split_ms("D2-J", H2, P2, M2, holes=holes2, rowfill=row2, lamp_box=lamp2, shadow_holes=shz2, colfill=col2)
    S2a["masks"] = M2
    if refit_d2:
        rec["refit_d2_pass1"] = refit_d2(S2a, R, M2, M2o, pass_=1)
    # D1-J: the boards, the block and the jar from D2-J
    M1b, inj1, excl1, prec = dict(M1), {}, np.zeros((h, w), bool), {}
    for k, (zone, r_ex, gain) in PROJ_D2_D1.items():
        L2 = layer_of(S2a, k)
        pj, pjs, prec[k] = SD.project_layer(f32(L2[1]), f32(L2[2]), f32(H1), S2a["H"], zone, apply_gain=gain)
        if k == "kitchen-sconce":
            pjs = np.ones_like(pjs)
        excl1 |= dil(M1[k], r_ex)
        M1b[k] = pj[..., 3] > 0.5
        inj1[k] = (pj, pjs)
    newp = np.any([M1b[k] for k in inj1], 0)
    excl1 &= ~newp
    hero1 = np.any([M1[k] for k in inj1], 0)
    holes1 = (dil(M1["cutting-boards"], 20) | dil(M1["open-shelf-ceramics"], 12) | dil(M1["kitchen-sconce"], 6)) & ~newp
    shz1 = dil(M1["cutting-boards"], 40) | dil(M1["open-shelf-ceramics"], 40)
    bx = bbox(M1b["kitchen-sconce"])
    beside = np.zeros((h, w), bool)
    beside[bx[1] + 2:bx[3] - 2] = True                         # the wall lamp's sides only (its cones above and below: isotropic)
    row1 = ((dil(M1["kitchen-sconce"], 8) & beside) | dil(M1["cutting-boards"], 22)) & ~newp
    col1 = dil(M1["kitchen-sconce"] | M1b["kitchen-sconce"], 10) & ~beside
    S1 = SD.split_ms("D1-J", H1, P1, M1b, window=win1, inject=inj1, exclude=excl1, holes=holes1, rowfill=row1, lamp_box=tuple(bx),
                     shadow_holes=shz1, colfill=col1)
    S1["masks"] = M1b
    S1["hero_masks"] = M1
    if refit_d1:
        rec["refit_d1"] = refit_d1(S1, R, M1b)
    # pass 2, D2-J: the cruet, the mills, the bowl and its pears from D1-J
    ids2 = MK.clay_ids("d2j")
    M2b, inj2, excl2 = dict(M2), {}, np.zeros((h, w), bool)
    for k in PROJ_D1_D2:
        L1 = layer_of(S1, k)
        pj, pjs, prec[k] = SD.project_layer(f32(L1[1]), f32(L1[2]), f32(H2), S1["H"], ZONE_D1_D2, src="D1-J", dst="D2-J")
        if k in ("condiment-cruet", "condiment-mills"):
            cid = 50 if k == "condiment-cruet" else 51
            pj, prec[k]["counter_cut"] = counter_cut(pj, dil(ids2 == cid, 1), k)
        excl2 |= dil(M2[k], 4)
        M2b[k] = pj[..., 3] > 0.5
        inj2[k] = (pj, pjs)
    newp2 = np.any([M2b[k] for k in inj2], 0)
    excl2 &= ~newp2
    hero2 = np.any([M2[k] for k in inj2], 0)
    tops = np.zeros((h, w), bool)                               # the hero drew the cruet and mills taller: their tops too
    for k in ("condiment-cruet", "condiment-mills"):
        b = bbox(M2[k])
        tops |= boxmask((h, w), (b[0] - 4, b[1] - 22, b[2] + 4, b[3]))
    holes2b = holes2 | ((dil(hero2, 12) | tops) & ~newp2)
    shz2b = shz2 | dil(hero2, 30) | tops
    S2 = SD.split_ms("D2-J", H2, P2, M2b, inject=inj2, exclude=excl2, holes=holes2b, rowfill=row2, lamp_box=lamp2, shadow_holes=shz2b,
                     colfill=col2)
    S2["masks"] = M2b
    S2["hero_masks"] = M2
    if refit_d2:
        rec["refit_d2"] = refit_d2(S2, R, M2b, M2o, pass_=2)
    rec["projections"] = prec
    rec["tame"] = {"D1-J": S1["tame"], "D2-J": S2["tame"]}
    rec["registration"] = {"D1-J": S1["reg"], "D2-J": S2["reg"]}
    if post:
        rec["post"] = post(S1, S2, R)
    if dump:
        for tag, S in (("d1", S1), ("d2", S2)):
            for nm in ("B", "T"):
                Image.fromarray(np.clip(np.rint(S[nm] * 255), 0, 255).astype(np.uint8)).save(os.path.join(dump, f"{nm}-{tag}.png"))
    return S1, S2, R, rec


# ---- 2. refits (QA DJ-B2..B6, the designer's waiver of 2026-12-08: one code attempt each) ----------------------------------------
class Raw:
    """a raw nano return mapped onto the canvas exactly as edit_dj.paste placed it (the crop box, the return resized to the crop,
    the ECC affine), sampled with an anti-alias prefilter for the target scale, then calibrated per channel against the hero"""

    def __init__(self, work, name, ret_name):
        crop = json.load(open(os.path.join(work, "edits", f"{name}-crop.json")))
        paste = json.load(open(os.path.join(work, "edits", f"{name}-paste.json")))
        self.box = crop["box"]
        self.A = np.float32(paste["warp"])
        self.img = f32(rd(os.path.join(work, "ret", ret_name)))
        x0, y0, x1, y1 = self.box
        self.sx, self.sy = self.img.shape[1] / (x1 - x0), self.img.shape[0] / (y1 - y0)
        self.cache = {}
        self.cal = None
        self.name = ret_name

    def coords(self, qx, qy):
        x0, y0 = self.box[:2]
        xc, yc = qx - x0, qy - y0
        A = self.A
        u = A[0, 0] * xc + A[0, 1] * yc + A[0, 2]
        v = A[1, 0] * xc + A[1, 1] * yc + A[1, 2]
        return ((u + 0.5) * self.sx - 0.5).astype(np.float32), ((v + 0.5) * self.sy - 0.5).astype(np.float32)

    def sample(self, qx, qy, scale=1.0):
        f = max(self.sx, self.sy) / max(scale, 1e-3)               # raw px per target px
        sig = round(0.42 * f, 2) if f > 1 else 0.0
        if sig not in self.cache:
            self.cache[sig] = cv2.GaussianBlur(self.img, (0, 0), sig) if sig > 0 else self.img
        rx, ry = self.coords(qx, qy)
        out = cv2.remap(self.cache[sig], rx, ry, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if self.cal is not None:
            g, o = self.cal
            out = np.clip(out * g + o, 0, 1)
        return out

    def calibrate(self, H, m):
        """per-channel linear fit raw(scale 1) -> hero on the object's pixels (robust: the middle 90 %); returns the residual"""
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        r = self.sample(xx, yy, 1.0)
        mm = m[y0:y1, x0:x1]
        g, o = np.ones(3, np.float32), np.zeros(3, np.float32)
        for c in range(3):
            a, b = r[..., c][mm], H[y0:y1, x0:x1, c][mm]
            lo, hi = np.percentile(a, 5), np.percentile(a, 95)
            s = (a > lo) & (a < hi)
            A = np.vstack([a[s], np.ones(s.sum())]).T
            g[c], o[c] = np.linalg.lstsq(A, b[s], rcond=None)[0]
        self.cal = (g, o)
        r2 = np.clip(r * g + o, 0, 1)
        return dict(gain=[round(float(v), 3) for v in g], offset=[round(float(v) * 255, 1) for v in o],
                    resid_levels=round(float(np.abs(r2[mm] - H[y0:y1, x0:x1][mm]).mean() * 255), 2))


def remap_rgba(rgba, mx, my):
    """straight-alpha RGBA remapped through premultiplied values"""
    pre = np.dstack([rgba[..., :3] * rgba[..., 3:4], rgba[..., 3:4]]).astype(np.float32)
    o = cv2.remap(pre, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    a = o[..., 3:4]
    return np.dstack([o[..., :3] / np.maximum(a, 1e-4), a])


def remap_shadow(sh, mx, my):
    return 1 - cv2.remap((1 - sh).astype(np.float32), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def over(top, bot):
    """straight-alpha 'over'"""
    at, ab = top[..., 3:4], bot[..., 3:4]
    a = at + ab * (1 - at)
    rgb = (top[..., :3] * at + bot[..., :3] * ab * (1 - at)) / np.maximum(a, 1e-4)
    return np.dstack([rgb, a])


def scale_maps(shape, c, sx, sy, box):
    """inverse maps of a scale (sx, sy) about c = (x, y), identity outside box"""
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    inb = boxmask(shape, box)
    mx = np.where(inb, c[0] + (xx - c[0]) / sx, xx).astype(np.float32)
    my = np.where(inb, c[1] + (yy - c[1]) / sy, yy).astype(np.float32)
    return mx, my


def close_gap(sh, sil, r=5):
    """after a warp the old 'no shadow at the edge' ring moves out with the object: the ring between the silhouette and r px
    takes the darkest shadow within r px (a min filter), so the shadow meets the object"""
    ring = dil(sil, r) & ~sil
    mn = cv2.erode(sh.astype(np.float32), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    out = sh.copy()
    out[ring] = np.minimum(sh[ring], mn[ring])
    return out


def comps(m, min_px=60):
    n, l, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    out = [l == i for i in range(1, n) if st[i, 4] >= min_px]
    return sorted(out, key=lambda c: np.nonzero(c)[1].mean())


def foot(m):
    ys, xs = np.nonzero(m)
    yb = ys.max()
    sel = ys >= yb - 3
    return float(xs[sel].min() + xs[sel].max() + 1) / 2, float(yb) + 0.5


def refit_holders(S, R, work, targets=((86, 47), (53, 45))):
    """DJ-B2: each lava holder scaled about its foot contact to the card (height 11 / 7 cm, diameter 6 cm at its contact depth:
    tall 86 x 47, short 53 x 45 px, alpha size = core + 2), resampled from the e1b raw return; its taper keeps its size (15 cm)
    and drops into the lowered cup; the old shadow field warped with each holder"""
    k = "candle-holders"
    L = layer_of(S, k)
    rgba, sh = f32(L[1]), f32(L[2])
    M = S["masks"][k]
    H = f32(R["H1"])
    Lh = lab(R["H1"])[..., 0]
    raw = Raw(work, "e1b-table", "e1b-table-r1.jpg")
    rec = dict(raw=raw.name, calibration=raw.calibrate(H, ero(M, 2)))
    h, w = M.shape
    new = np.zeros((h, w, 4), np.float32)
    newm = np.zeros((h, w), bool)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    parts = comps(M)
    vor = np.argmin(np.stack([cv2.distanceTransform((~p).astype(np.uint8), cv2.DIST_L2, 5) for p in parts]), 0)
    mxs, mys = xx.copy(), yy.copy()
    for i, (p, (th, tw)) in enumerate(zip(parts, targets)):
        ys, xs = np.nonzero(p)
        widths = np.array([p[y].sum() for y in range(ys.min(), ys.max() + 1)])
        cup = ys.min() + int(np.nonzero(widths > 0.6 * widths.max())[0][0])          # the cup's top row
        body = p & (yy >= cup - 1) & ~((Lh > 42) & (yy < cup + 8))                   # the cream taper inside the cup rows is the taper's
        taper = p & ~body
        cx, fy = foot(body)
        bh = fy - (cup - 0.5)
        bw = max(body[y].sum() for y in range(cup, int(fy)))
        sy, sx = (th - 2) / bh, (tw - 2) / bw
        dy = (1 - sy) * bh
        bx = (int(cx - bw), int(cup - 30), int(cx + bw + 1), int(fy + 30))
        mx, my = scale_maps((h, w), (cx, fy), sx, sy, bx)
        rgb_b = raw.sample(mx, my, min(sx, sy))
        a_b = cv2.remap((rgba[..., 3] * dil(body, 3)).astype(np.float32), mx, my, cv2.INTER_LINEAR, borderValue=0)
        a_b = np.where(boxmask((h, w), bx), a_b, 0)
        tx, ty = xx, (yy - dy).astype(np.float32)
        rgb_t = raw.sample(tx, ty, 1.0)
        a_t = cv2.remap((rgba[..., 3] * dil(taper, 3) * ~dil(body, 1)).astype(np.float32), tx, ty, cv2.INTER_LINEAR, borderValue=0)
        part = over(np.dstack([rgb_t, a_t]), np.dstack([rgb_b, a_b]))
        new = over(part, new)
        nb = cv2.remap(body.astype(np.float32), mx, my, cv2.INTER_LINEAR) > 0.5
        nt = cv2.remap(taper.astype(np.float32), tx, ty, cv2.INTER_LINEAR) > 0.5
        nb &= boxmask((h, w), bx)
        newm |= nb | nt
        sel = vor == i
        mxs[sel], mys[sel] = mx[sel], my[sel]
        nbh = np.nonzero(nb.any(1))[0]
        rec[f"holder_{i}"] = dict(old_body_px=[int(bw), round(bh, 1)], scale_xy=[round(sx, 3), round(sy, 3)], foot=[round(cx, 1), fy],
                                  cup_drop_px=round(dy, 1), new_body_wh=[int(max(nb[y].sum() for y in nbh)), int(nbh.max() - nbh.min() + 1)],
                                  taper_px=int(taper.sum()))
    shn = close_gap(remap_shadow(sh, mxs, mys), newm)
    new[new[..., 3] <= 0.002] = 0
    set_layer(S, k, q8(new), q8(shn))
    rec["vacated_px"] = int((M & ~newm).sum())
    S.setdefault("vacated", {})[k] = M & ~newm
    S["masks"][k] = newm
    return rec


def refit_boards(S, R, work, sx=1.25, sy=1.19):
    """DJ-B3: the front rounded walnut board x1.25 wide, x1.19 high about its bottom centre, resampled from the e3c raw return (a
    downscale from the raw); it covers its old footprint (no fill); the paddle's head and hole stay seen; its shadow: the old field
    and the old field scaled with the board, the darker of the two"""
    k = "cutting-boards"
    L = layer_of(S, k)
    rgba, sh = f32(L[1]), f32(L[2])
    M = S["masks"][k]
    H = f32(R["H2"])
    Lh = lab(R["H2"])[..., 0]
    h, w = M.shape
    ys, xs = np.nonzero(M)
    # the front board: the boards' pixels right of its side face (a straight vertical edge at x 843 in the hero: the dark band
    # 843-849 is the board's own edge, its face starts at 850) and below the paddle's handle (y >= 604)
    yy0, xx0 = np.mgrid[0:h, 0:w]
    front = M & (xx0 >= 843) & (yy0 >= 604)
    front = comps(front, 500)[-1]
    fb = bbox(front)
    cx, fy = (fb[0] + fb[2]) / 2, fb[3] - 0.5
    raw = Raw(work, "e3c-boards", "e3c-boards-r2.jpg")
    rec = dict(raw=raw.name, calibration=raw.calibrate(H, ero(front, 2)), front_old_box=fb, front_old_wh=[fb[2] - fb[0], fb[3] - fb[1]])
    bx = (int(cx - 70), int(fy - 180), int(cx + 70), int(fy + 6))
    mx, my = scale_maps((h, w), (cx, fy), sx, sy, bx)
    rgb_f = raw.sample(mx, my, min(sx, sy))
    a_old = front.astype(np.float32)                              # its core only: no backsplash pixels travel with it
    a_f = np.where(boxmask((h, w), bx), cv2.remap(a_old.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderValue=0), 0)
    # the board's edge stays the board's (the old layer's 1-2 px fringe over the backsplash is where its alpha is soft)
    new = over(np.dstack([rgb_f, a_f]), rgba)
    nf = (cv2.remap(front.astype(np.float32), mx, my, cv2.INTER_LINEAR) > 0.5) & boxmask((h, w), bx)
    nf_pre = nf
    shs = remap_shadow(sh, mx, my)
    paddle = M & ~front
    side = cv2.distanceTransform((~nf_pre).astype(np.uint8), cv2.DIST_L2, 5) < cv2.distanceTransform((~paddle).astype(np.uint8), cv2.DIST_L2, 5)
    side &= boxmask((h, w), (bx[0] - 30, bx[1] - 30, bx[2] + 30, bx[3] + 30))
    shn = np.minimum(sh, np.where(side[..., None], shs, 1.0))   # fix2 (DJ-B8 d): no plume above the paddle's head
    shn = np.where(nf[..., None], 1.0, close_gap(shn, M | nf))
    new[new[..., 3] <= 0.002] = 0
    set_layer(S, k, q8(new), q8(shn))
    nm = M | nf
    nb = bbox(nf)
    rec.update(front_new_box=nb, front_new_wh=[nb[2] - nb[0], nb[3] - nb[1]], paddle_visible_px=int((M & ~nf).sum()))
    S["masks"][k] = nm
    S.setdefault("front_board", {})["mask"] = nf
    return rec


def jar_profile(t, tw=0.41, foot=0.48):
    """DJ-B4 / SKU photo 06 (Style G): the lower belly from the widest row (41 % from the top) down to a foot 0.48 of the width,
    a long convex taper (1 - s^2)"""
    s = np.clip((t - tw) / (1 - tw), 0, 1)
    return foot + (1 - foot) * (1 - s * s)


def refit_jar(S, R, Himg, tw=0.41, top_scale=0.91, foot_frac=0.48, ink_p95=35.6):
    """DJ-B4: the moon jar's rows remapped: the rows shift down (a smooth bump, the lip kept) so the widest row is 41 % from the top;
    the rim and shoulder keep the drawn widths x0.91; below the widest row the width follows jar_profile to a foot 0.48 of the
    width; each row resampled about the axis (shading kept, compressed); the lit side lifted to p95 L* >= 35 with the mean kept;
    its shadow warped the same way"""
    k = "open-shelf-ceramics"
    L = layer_of(S, k)
    rgba, sh = f32(L[1]), f32(L[2])
    M = S["masks"][k]
    h, w = M.shape
    ys, xs = np.nonzero(M)
    wid = {y: np.nonzero(M[y])[0] for y in range(ys.min(), ys.max() + 1)}
    rows = [y for y in wid if len(wid[y]) >= 10]
    y_top, y_bot = min(rows), max(rows) + 1
    Hh = y_bot - y_top
    ctr = np.array([(wid[y].min() + wid[y].max() + 1) / 2 if len(wid[y]) else np.nan for y in range(y_top, y_bot)], np.float32)
    hw = np.array([(wid[y].max() + 1 - wid[y].min()) / 2 if len(wid[y]) else 0 for y in range(y_top, y_bot)], np.float32)
    told = (np.arange(Hh) + 0.5) / Hh
    tw_old = float(told[int(np.argmax(np.convolve(hw, np.ones(5) / 5, mode="same")))])
    kb = (tw_old - tw) / np.sin(np.pi * tw)
    tn = (np.arange(Hh) + 0.5) / Hh
    t_src = tn + kb * np.sin(np.pi * tn)                               # new row -> old row (monotone: |k pi| < 1)
    hw_o = np.interp(t_src, told, hw)
    c_o = np.interp(t_src, told, ctr)
    Wmax = top_scale * hw.max()
    hw_n = np.where(tn <= tw, top_scale * hw_o, Wmax * jar_profile(tn, tw, foot_frac))
    # the last rows keep the drawn rounding of the foot
    tail = tn > 0.965
    ref = np.interp(0.965 + kb * np.sin(np.pi * 0.965), told, hw)
    hw_n = np.where(tail, hw_n * np.clip(hw_o / max(ref, 1), 0, 1), hw_n)
    axis = float(np.nanmedian(ctr[int(0.3 * Hh):int(0.6 * Hh)]))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    mx, my = xx.copy(), yy.copy()
    for i in range(Hh):
        y = y_top + i
        ys_ = y_top + t_src[i] * Hh - 0.5
        ratio = hw_o[i] / max(hw_n[i], 1e-3)
        dx = xx[y] - axis
        inside = np.abs(dx) <= hw_n[i] + 2
        far = np.clip((np.abs(dx) - hw_n[i] - 2) / 26.0, 0, 1)             # outside: the displacement fades over 26 px
        src_in = c_o[i] + dx * ratio
        edge = c_o[i] + np.sign(dx) * (hw_n[i] + 2) * ratio
        src_out = edge + (dx - np.sign(dx) * (hw_n[i] + 2)) * 1.0
        sx_ = np.where(inside, src_in, src_out * (1 - far) + xx[y] * far)
        mx[y] = sx_
        my[y] = ys_ * (1 - far) + y * far if True else ys_
    # below the foot: the foot's horizontal squeeze fading out over 12 px (the contact shadow on the shelf)
    rf = hw_o[-1] / max(hw_n[-1], 1e-3)
    for j in range(1, 13):
        y = y_bot - 1 + j
        if y >= h:
            break
        f = 1 - j / 12
        dx = xx[y] - axis
        mx[y] = xx[y] + (c_o[-1] + dx * rf - xx[y]) * f * (np.abs(dx) < hw_o[-1] + 30)
    Hs = cv2.GaussianBlur(Himg, (0, 0), sigmaX=0.45, sigmaY=0.01)        # a light horizontal prefilter: the rows are compressed
    rgb = cv2.remap(Hs, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    a = cv2.remap(rgba[..., 3], mx, my, cv2.INTER_LINEAR, borderValue=0)
    nm = cv2.remap(M.astype(np.float32), mx, my, cv2.INTER_LINEAR) > 0.5
    region = dil(M, 40)
    a = np.where(region, a, rgba[..., 3])
    # the lit side (DJ-L10): a soft sheen on the shoulder, which faces the block above it: a lift in L* that is 1 at 12 % from
    # the top, 0 below 55 %, a little less toward the sides; the texture kept (an offset in L*); the unlit body gives back what it
    # can (at most a third of its L*) so the mean rises as little as possible
    l = lab(q8(rgb))
    core = ero(nm, 2)
    Lc = l[..., 0][core]
    rec = dict(p95_before=round(float(np.percentile(Lc, 95)), 1), mean_before=round(float(Lc.mean()), 1))
    tt = np.clip((yy - y_top) / Hh, 0, 1)
    wv = np.exp(-0.5 * ((tt - 0.17) / 0.065) ** 2)                 # the shoulder's top, facing the block above it
    hwr = np.interp(np.clip(yy - y_top, 0, Hh - 1), np.arange(Hh), hw_n)
    wh = np.clip(1 - np.abs(xx - axis) / np.maximum(hwr, 1), 0, 1) ** 0.7
    wgt = wv * wh * nm
    if np.percentile(Lc, 95) < ink_p95:
        for kk in np.linspace(1, 60, 236):
            Ln = l[..., 0] + kk * wgt
            ex = Ln[core].mean() - Lc.mean()
            give = (1 - wgt) * l[..., 0] / 2
            Ln = Ln - give * min(1.0, ex / max(give[core].mean(), 1e-3))
            if np.percentile(Ln[core], 95) >= ink_p95:
                break
        l2 = l.copy()
        l2[..., 0] = np.where(nm, np.clip(Ln, 0, 100), l[..., 0])
        q = l2.copy()
        q[..., 0] *= 255 / 100
        q[..., 1:] += 128
        rgb = np.where(nm[..., None], f32(cv2.cvtColor(np.clip(q, 0, 255).astype(np.uint8), cv2.COLOR_Lab2RGB)), rgb)
        l3 = lab(q8(rgb))[..., 0][core]
        rec.update(sheen_lift=round(float(kk), 1), sheen_area_share=round(float((wgt[core] > 0.5).mean()), 3), p95_after=round(float(np.percentile(l3, 95)), 1), mean_after=round(float(l3.mean()), 1))
    new = np.dstack([rgb, a])
    new = np.where(region[..., None], new, rgba)
    shn = np.where(region[..., None], remap_shadow(sh, mx, my), sh)
    shn = np.where(nm[..., None], 1.0, close_gap(shn, nm))
    new[new[..., 3] <= 0.002] = 0
    set_layer(S, k, q8(new), q8(shn))
    nys = np.nonzero(nm.any(1))[0]
    nw = np.array([nm[y].sum() for y in nys])
    wrow = int(np.argmax(np.convolve(nw, np.ones(3) / 3, mode="same")))
    rec.update(old_wh=[int(2 * hw.max()), Hh], old_widest_t=round(tw_old, 3), new_wh=[int(nw.max()), int(len(nys))],
               new_widest_t=round(float(wrow / len(nys)), 3), foot_frac=round(float(nw[-4:].mean() / nw.max()), 3),
               lip_w=int(nw[3]), axis=round(axis, 1))
    S["masks"][k] = nm
    S.setdefault("vacated", {})[k] = M & ~nm
    rec["M5_rim"] = trim_rim(S, None, k)
    L = layer_of(S, k)
    L[1] = clip_alpha(L[1], S["masks"][k])                       # clipped here so D1-J's projection carries the trimmed edge
    return rec


def refit_bowls(S, R, sx=0.85, sy=0.80):
    """DJ-B5: each rice bowl x0.85 wide, x0.80 high about its foot (the card's 13.6 x 6), from the hero's pixels; the gap and the
    brief's points kept (the centres stay); the old shadow field scaled with each bowl"""
    k = "tableware-set"
    L = layer_of(S, k)
    rgba, sh = f32(L[1]), f32(L[2])
    M = S["masks"][k]
    h, w = M.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    parts = comps(M)
    vor = np.argmin(np.stack([cv2.distanceTransform((~p).astype(np.uint8), cv2.DIST_L2, 5) for p in parts]), 0)
    mxs, mys = xx.copy(), yy.copy()
    rec = {}
    for i, p in enumerate(parts):
        cx, fy = foot(p)
        b = bbox(p)
        bx = (b[0] - 30, b[1] - 30, b[2] + 30, b[3] + 24)
        mx, my = scale_maps((h, w), (cx, fy), sx, sy, bx)
        sel = vor == i
        mxs[sel], mys[sel] = mx[sel], my[sel]
        rec[f"bowl_{i}"] = dict(old_wh=[b[2] - b[0], b[3] - b[1]], foot=[round(cx, 1), fy])
    Hs = cv2.GaussianBlur(f32(R["H2"]), (0, 0), 0.4)
    rgb = cv2.remap(Hs, mxs, mys, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    a = cv2.remap(rgba[..., 3], mxs, mys, cv2.INTER_LINEAR, borderValue=0)
    nm = cv2.remap(M.astype(np.float32), mxs, mys, cv2.INTER_LINEAR) > 0.5
    zone = dil(M, 34)
    new = np.where(zone[..., None], np.dstack([rgb, a]), rgba)
    shn = np.where(zone[..., None], remap_shadow(sh, mxs, mys), sh)
    shn = np.where(nm[..., None], 1.0, close_gap(shn, nm))
    new[new[..., 3] <= 0.002] = 0
    set_layer(S, k, q8(new), q8(shn))
    for i, p in enumerate(comps(nm)):
        b = bbox(p)
        rec[f"bowl_{i}"]["new_wh"] = [b[2] - b[0], b[3] - b[1]]
    S["masks"][k] = nm
    S.setdefault("vacated", {})[k] = M & ~nm
    return rec


def refit_mug_shadow(S, R, M2o, prep):
    """DJ-B6: fix1_prep warped the mugs (a cone, x0.89 high); their shadow = the old mugs' shadow field (T / B owned within the
    radius of the OLD mugs) warped with the same cone map, below the foot the foot's squeeze fading out over 10 px"""
    k = "mug-set"
    L = layer_of(S, k)
    rgba = f32(L[1])
    old = M2o[k]
    h, w = old.shape
    T, B = S["T"], S["B"]
    dmul = np.clip(T / np.maximum(B, 1e-3), 0.15, 1)
    d = cv2.distanceTransform((~old).astype(np.uint8), cv2.DIST_L2, 5)
    rad = SD.RADIUS[k]
    f = np.clip(1.0 - (d / rad - 0.75) / 0.25, 0, 1)[..., None]
    others = np.any([m for kk, m in S["masks"].items() if kk != k], 0)
    own = (d <= rad) & ~old & ~others
    sh_old = np.ones((h, w, 3), np.float32)
    sh_old[own] = (1 - f[own]) + f[own] * dmul[own]
    sh_old = np.where(S["scr"].sum(-1, keepdims=True) > 0, np.maximum(sh_old, 1.0), sh_old)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    mx, my = xx.copy(), yy.copy()
    for i in (44, 45, 46):
        r = prep[f"mug_{i}"]
        x0, y0, x1, y1 = r["old"]
        cx = r["axis_x"]
        nh = 0.89 * (y1 - y0)
        box = (yy >= y0 - 4) & (yy < y1 + 2) & (xx >= x0 - 4) & (xx < x1 + 4)
        t = np.clip((yy - (y1 - nh)) / nh, 0, 1)
        s = 1 - 0.33 * t
        mx = np.where(box, cx + (xx - cx) / s, mx)
        my = np.where(box, y1 - (y1 - yy) / 0.89, my)
        below = (yy >= y1 + 2) & (yy < y1 + 12) & (xx >= x0 - 8) & (xx < x1 + 8)
        fb = np.clip(1 - (yy - y1 - 2) / 10, 0, 1)
        mx = np.where(below, xx + (cx + (xx - cx) / 0.67 - xx) * fb, mx)
    shn = remap_shadow(sh_old, mx.astype(np.float32), my.astype(np.float32))
    nm = S["masks"][k]
    shn = np.where(nm[..., None], 1.0, close_gap(shn, nm))
    set_layer(S, k, L[1], q8(shn))
    return dict(shadow_px=int((shn < 0.995).any(-1).sum()), method="the old mugs' shadow warped with fix1_prep's cone map")


def niche_vacated(S, M2o, prep, rec):
    """fix2 (DJ-B8 b, c): (1) the honey wood seen through each mug's handle loop is the hero's pixels: out of the mug layer;
    (2) everything the old (larger) mugs and bowls covered and the new ones do not, plus those loops, rebuilt in the base and in
    T from the niche's own grain right round them, mirrored along the columns (the grain is vertical): no old silhouette, no
    second rim, no plate texture"""
    k = "mug-set"
    L = layer_of(S, k)
    l = lab(L[1][..., :3])
    Cc = np.hypot(l[..., 1], l[..., 2])
    hh = np.degrees(np.arctan2(l[..., 2], l[..., 1]))
    h, w = Cc.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    hole = np.zeros((h, w), bool)
    for i in (44, 45, 46):
        x0, y0, x1, y1 = prep[f"mug_{i}"]["old"]
        cx = prep[f"mug_{i}"]["axis_x"]
        nh = 0.89 * (y1 - y0)
        t = np.clip((yy - (y1 - nh)) / nh, 0, 1)
        right = xx > cx + 0.5 * 41 * (1 - 0.33 * t) + 1
        hole |= boxmask((h, w), (x0, y0, x1 + 4, y1)) & right
    hole &= S["masks"][k] & (hh < 68) & (Cc > 20) & (l[..., 0] < 45)
    hole = cv2.morphologyEx(hole.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0
    # the honey seen through the loops: graded to the niche's smoked oak in the mug layer (the handle's shape kept)
    import fix1_prep_dj as FP
    L[1] = L[1].copy()
    rgb = np.ascontiguousarray(L[1][..., :3])
    g = FP.recolour(rgb, hole, cscale=0.62, hto=62.0)
    lg = FP.tolab(g)
    lg[..., 0] = np.where(hole & (lg[..., 0] > 42), 42 + (lg[..., 0] - 42) * 0.55, lg[..., 0])
    L[1][hole, :3] = FP.torgb(lg)[hole]
    hole = np.zeros_like(hole)                                    # nothing cut from the mugs
    old = M2o["mug-set"] | (M2o["tableware-set"] if TAG in ("fix1", "fix2") else np.zeros_like(hole))
    new = S["masks"]["mug-set"] | S["masks"]["tableware-set"]
    vac = (dil(old, 2) & ~new) | hole
    if TAG not in ("fix1", "fix2"):                               # fix3: the orange shard between the rice bowls: alpha 0
        Lb = layer_of(S, "tableware-set")
        lb = lab(Lb[1][..., :3])
        core = ero(S["masks"]["tableware-set"], 1)
        shard = (Lb[1][..., 3] > 0) & ~core & (np.hypot(lb[..., 1], lb[..., 2]) > 22) & \
                (np.degrees(np.arctan2(lb[..., 2], lb[..., 1])) < 70)
        bb = bbox(S["masks"]["tableware-set"])
        shard &= boxmask(shard.shape, bb)
        Lb[1] = Lb[1].copy()
        Lb[1][shard] = 0
        S["masks"]["tableware-set"] = S["masks"]["tableware-set"] & ~shard
        rec["bowl_shard_px"] = int(shard.sum())
    allm = np.any([m for m in S["masks"].values()], 0) | old
    ys, xs = np.nonzero(vac)
    bx = (max(xs.min() - 20, 0), max(ys.min() - 60, 0), min(xs.max() + 20, w), min(ys.max() + 30, h))
    sl = (slice(bx[1], bx[3]), slice(bx[0], bx[2]))
    vis = ~dil(allm, 2)[sl]
    vc = vac[sl]
    unknown = (vc | ~vis).astype(np.uint8)                       # the objects too, so none of their colour bleeds in
    for key in ("B", "T"):
        X = S[key].copy()
        c8 = q8(X[sl])
        inp = f32(cv2.inpaint(np.ascontiguousarray(c8), unknown, 4, cv2.INPAINT_TELEA))
        sub = X[sl]
        sub[vc] = inp[vc]
        S[key] = X
    rec["niche_vacated"] = dict(rebuilt_px=int(vac.sum()))


def make_refit_d2(work):
    prep = json.load(open(os.path.join(work, "split", "fix1-prep.json")))

    def refit(S, R, M, M2o, pass_):
        rec = {}
        S["masks"] = dict(S["masks"])
        rec["B3_boards"] = refit_boards(S, R, work)
        rec["B4_jar"] = refit_jar(S, R, f32(R["H2"]))
        if pass_ == 2:
            rec["B5_bowls"] = refit_bowls(S, R)
            niche_vacated(S, M2o, prep, rec)
            rec["B6_mug_shadow"] = refit_mug_shadow(S, R, M2o, prep)
        return rec
    return refit


# ---- 3. M1a: fixed-furniture and the table runner completed under the products, in the clay's geometry (texture space) ----------
FACES = {  # name: (prim id, origin, axis a, axis b, length a, length b, fill axis)
    "table-top": (30, (3.80, 1.225, 0.75), (1, 0, 0), (0, 1, 0), 1.60, 0.85, "b"),
    "bench-top": (32, (3.90, 2.30, 0.45), (1, 0, 0), (0, 1, 0), 1.40, 0.35, "table"),
    "runner": (55, (3.90, 1.45, 0.753), (1, 0, 0), (0, 1, 0), 1.40, 0.40, "a"),
}
for _i, (_x0, _x1) in enumerate(((3.98, 4.42), (4.78, 5.22))):
    FACES[f"chair{_i}-top-rail"] = (31, (_x0, 0.71, 0.71), (1, 0, 0), (0, 0, 1), _x1 - _x0, 0.05, "a")
    FACES[f"chair{_i}-second-rail"] = (31, (_x0, 0.71, 0.56), (1, 0, 0), (0, 0, 1), _x1 - _x0, 0.04, "a")
    for _j, _lx in enumerate((_x0, _x1 - 0.035)):
        FACES[f"chair{_i}-post{_j}"] = (31, (_lx, 0.715, 0.42), (1, 0, 0), (0, 0, 1), 0.035, 0.34, "b")
GRID = 0.0015


def face_pixels(cam, W, H, shift, face, ids_plate, relax=0.0, allowed=None):
    """the hero pixels where the clay's empty room shows this face (the face plane hit inside its extent, the plate ids agreeing),
    and each pixel's face coordinates (a, b) in metres"""
    pid, o, ea, eb, La, Lb, _ = FACES[face]
    o, ea, eb = np.float64(o), np.float64(ea), np.float64(eb)
    n = np.cross(ea, eb)
    dx, dy = shift
    D = C.rays(cam, W, H)
    O = np.float64(cam["loc"])
    den = D @ n
    with np.errstate(divide="ignore", invalid="ignore"):
        t = ((o - O) @ n) / den
    Pw = O + t[..., None] * D
    a = (Pw - o) @ ea
    b = (Pw - o) @ eb
    ok = (t > 0) & (a >= -relax) & (a <= La + relax) & (b >= -relax) & (b <= Lb + relax)
    if ids_plate is not None:
        ok &= ids_plate == pid
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    sh = lambda arr, fl=cv2.INTER_NEAREST: cv2.warpAffine(arr, M, (W, H), flags=fl, borderValue=0)
    fm = sh(ok.astype(np.uint8)) > 0
    if allowed is not None:
        fm &= allowed
    return fm, sh(np.clip(a, 0, La).astype(np.float32), cv2.INTER_LINEAR), sh(np.clip(b, 0, Lb).astype(np.float32), cv2.INTER_LINEAR)


def fill_1d(tex, vis, axis):
    """hidden cells filled along one axis by mirroring the visible run on each side, switching sides at the middle of the gap
    (a 3-cell crossfade: a seam along the grain, like a plank joint)"""
    t = np.moveaxis(tex, axis, 0).copy()
    v = np.moveaxis(vis, axis, 0).copy()
    n = t.shape[0]
    filled = v.copy()
    for j in range(t.shape[1]):
        col, cv_ = t[:, j], v[:, j]
        if cv_.all() or not cv_.any():
            continue
        idx = np.nonzero(~cv_)[0]
        runs = np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1)
        for r in runs:
            a0, b0 = r[0], r[-1] + 1
            left = a0 > 0 and cv_[a0 - 1]
            right = b0 < n and cv_[b0]
            ll = 0
            while left and a0 - 1 - ll >= 0 and cv_[a0 - 1 - ll]:
                ll += 1
            rl = 0
            while right and b0 + rl < n and cv_[b0 + rl]:
                rl += 1
            for i in r:
                dl, dr = i - a0 + 1, b0 - i
                vals, wts = [], []
                if left:
                    k = (dl - 1) % (2 * ll) if ll else 0
                    k = k if k < ll else 2 * ll - 1 - k
                    vals.append(col[a0 - 1 - k])
                    wts.append(np.clip((dr - dl) / 3.0 + 0.5, 0, 1) if right else 1.0)
                if right:
                    k = (dr - 1) % (2 * rl) if rl else 0
                    k = k if k < rl else 2 * rl - 1 - k
                    vals.append(col[b0 + k])
                    wts.append(1 - wts[0] if left else 1.0)
                col[i] = sum(w_ * v_ for w_, v_ in zip(wts, vals))
            filled[r, j] = True
        t[:, j] = col
    return np.moveaxis(t, 0, axis), np.moveaxis(filled, 0, axis)


def fill_shift(tex, vis, axis, skip=10, fade=6):
    """fix2: hidden runs filled by TRANSLATING the visible texture from beyond each side (skipping `skip` cells next to the gap,
    where the object's contact shadow lies), the near half from its own side, a `fade`-cell crossfade at the middle: no mirror
    seam, no outline"""
    t = np.moveaxis(tex, axis, 0).copy()
    v = np.moveaxis(vis, axis, 0).copy()
    n = t.shape[0]
    filled = v.copy()
    for j in range(t.shape[1]):
        col, cv_ = t[:, j].copy(), v[:, j]
        if cv_.all() or not cv_.any():
            continue
        idx = np.nonzero(~cv_)[0]
        for r in np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1):
            a0, b0 = r[0], r[-1] + 1
            Lr = b0 - a0
            vals = []
            for i in r:
                cand = []
                for src, wgt in ((i - Lr - skip, (b0 - i) - (i - a0)), (i + Lr + skip, (i - a0) - (b0 - i))):
                    if 0 <= src < n and cv_[src]:
                        cand.append((src, np.clip(wgt / fade + 0.5, 0, 1)))
                if not cand:
                    nb = np.nonzero(cv_)[0]
                    cand = [(nb[np.argmin(np.abs(nb - i))], 1.0)]
                tot = sum(c[1] for c in cand)
                if tot <= 1e-6:                                     # only a far side is there: take it as it is
                    vals.append(sum(col[c[0]] for c in cand) / len(cand))
                else:
                    vals.append(sum(col[c[0]] * c[1] for c in cand) / tot)
            for i, val in zip(r, vals):
                t[i, j] = val
            filled[r, j] = True
    return np.moveaxis(t, 0, axis), np.moveaxis(filled, 0, axis)


def unwrap(img, cam, W, H, shift, face, vis_mask):
    """the face's texture (GRID metres per cell) sampled from the hero; a cell is visible where it lands on vis_mask"""
    pid, o, ea, eb, La, Lb, _ = FACES[face]
    na, nb = int(np.ceil(La / GRID)), int(np.ceil(Lb / GRID))
    aa, bb = np.meshgrid((np.arange(na) + 0.5) * GRID, (np.arange(nb) + 0.5) * GRID)
    o, ea, eb = np.float64(o), np.float64(ea), np.float64(eb)
    Pw = o + aa[..., None] * ea + bb[..., None] * eb
    u, v, d = C.plan_uv(cam, Pw[..., 0], Pw[..., 1], Pw[..., 2])
    px = (u * W - 0.5 + shift[0]).astype(np.float32)
    py = (v * H - 0.5 + shift[1]).astype(np.float32)
    tex = cv2.remap(img, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    vis = cv2.remap(vis_mask.astype(np.float32), px, py, cv2.INTER_LINEAR, borderValue=0) > 0.99
    return tex, vis


def rewrap(tex, a, b):
    return cv2.remap(tex, (a / GRID - 0.5).astype(np.float32), (b / GRID - 0.5).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def lowpass_fill(tex, vis, sig=18):
    """the texture's smooth brightness, interpolated across the hidden cells (normalized blur, coarse to fine)"""
    out = None
    for s in (sig * 8, sig * 4, sig * 2, sig):
        num = cv2.GaussianBlur(tex * vis[..., None], (0, 0), s)
        den = cv2.GaussianBlur(vis.astype(np.float32), (0, 0), s)
        cur = num / np.maximum(den[..., None], 1e-4)
        c = np.clip(den / 0.3, 0, 1)[..., None]
        out = cur if out is None else out * (1 - c) + cur * c
    return out


def complete_faces(img, cam, shift, faces, ff_vis, hidden, ids_plate, rec, table_tex=None, relax=0.0):
    """every face in `faces`: its hidden pixels (hidden by a product above, the face seen in the clay's empty room) rebuilt from
    the face's own visible texture: unwrapped, filled along the grain axis (mirror), brightness interpolated, rewrapped"""
    H_, W_ = img.shape[:2]
    out = img.copy()
    fill = np.zeros((H_, W_), bool)
    tex_keep = {}
    for face in faces:
        fm, a, b = face_pixels(cam, W_, H_, shift, face, ids_plate, relax=relax, allowed=hidden & ~fill)
        tgt = fm
        if not tgt.any():
            continue
        tex, vis = unwrap(img, cam, W_, H_, shift, face, ff_vis)
        mode = FACES[face][6]
        if mode == "table" and table_tex is not None:
            src, svis = table_tex
            nb_ = tex.shape[0]
            band = src[-int(0.215 / GRID):]                           # the table's front band (Y 1.86-2.075), seen in front of the runner
            reps = np.concatenate([band, band[::-1]] * 3, 0)[:nb_]
            na_ = tex.shape[1]
            off = int((FACES[face][1][0] - FACES["table-top"][1][0]) / GRID)
            texf = reps[:, off:off + na_]
            # its brightness: the bench's own visible cells where there are any, else the table band's x 0.82
            lp = lowpass_fill(texf, np.ones(texf.shape[:2], bool))
            target = lp * 0.82
            if vis.sum() > 400:
                target = lowpass_fill(tex, vis) * 1.0
            texf = texf / np.maximum(lp, 1e-3) * target
            filled = np.ones(vis.shape, bool)
        else:
            axis = 0 if mode == "b" else 1
            lp = lowpass_fill(tex, vis)
            norm = tex / np.maximum(lp, 1e-3)
            nf, filled = (fill_shift if face == "table-top" else fill_1d)(norm, vis, axis)
            texf = np.where(vis[..., None], tex, nf * lp)
            if face == "table-top":
                tex_keep["table-top"] = (texf, filled)
        val = rewrap(texf.astype(np.float32), a, b)
        okp = tgt & (cv2.remap(filled.astype(np.float32), (a / GRID - 0.5).astype(np.float32), (b / GRID - 0.5).astype(np.float32),
                                cv2.INTER_NEAREST, borderValue=0) > 0.5)
        out[okp] = val[okp]
        fill |= okp
        rec[face] = dict(target_px=int(tgt.sum()), filled_px=int(okp.sum()), visible_cells=int(vis.sum()), cells=int(vis.size))
    return out, fill, tex_keep


def best_shift(mask, ids, ids_want, rng=8):
    """the hero's offset from the clay for one object (IoU over integer shifts)"""
    c = np.isin(ids, ids_want)
    best = (-1, 0, 0)
    for dy in range(-rng, rng + 1):
        for dx in range(-rng, rng + 1):
            s = np.roll(np.roll(c, dy, 0), dx, 1)
            iou = (mask & s).sum() / max((mask | s).sum(), 1)
            if iou > best[0]:
                best = (float(iou), dx, dy)
    return best


def d1_ff_grade(a8, ff, runner, rec=None):
    """fix1_prep_dj.d1_grade's furniture part (DJD-M1) on newly built pixels: lit light oak (C* x1.3, h +7, L +3) and the lanterns'
    pool (an elliptical gain under the gap between the lanterns), +15 % L on the runner under the same pool"""
    import fix1_prep_dj as FP
    a8 = FP.recolour(a8, ff, cscale=1.3, hshift=7.0, lshift=3.0)
    cx, cy = FP.project("D1-J", (4.57, 1.62, 0.753))
    ex, ey = FP.project("D1-J", (4.57 + 0.6, 1.62, 0.753))
    fx, fy = FP.project("D1-J", (4.57, 1.62 + 0.45, 0.753))
    yy, xx = np.mgrid[0:a8.shape[0], 0:a8.shape[1]].astype(np.float32)
    A = np.linalg.inv(np.stack([np.float32([ex - cx, ey - cy]), np.float32([fx - cx, fy - cy])], 1))
    p = np.stack([xx - cx, yy - cy], -1) @ A.T
    g = np.exp(-0.5 * (p[..., 0] ** 2 + p[..., 1] ** 2) / 0.55 ** 2)
    top = ff & (yy > cy - 260) & (yy < cy + 200)
    l = FP.tolab(a8)
    l[..., 0] += 12.0 * g * top + 0.15 * l[..., 0] * g * runner
    return FP.torgb(l)


def row_class(classes, hidden, box, sampling=(10.0, 1.0)):
    """each hidden pixel takes the class of the nearest seen pixel, the distance counted mostly along its row: what stands behind a
    vertical object continues from its left and its right"""
    from scipy import ndimage
    x0, y0, x1, y1 = box
    ds = [ndimage.distance_transform_edt(~m[y0:y1, x0:x1], sampling=sampling) for m in classes]
    out = np.full(hidden.shape, -1, np.int32)
    out[y0:y1, x0:x1] = np.argmin(np.stack(ds), 0)
    out[~hidden] = -1
    return out


def complete_d1(S, R, rec):
    """M1a: D1-J's fixed furniture (table top, chair rails and posts, bench top) and the table runner, rebuilt under the products
    above them from their own grain, in the ungraded hero (fix1_prep's furniture grade then applied to the new pixels). What stands
    behind each hidden pixel: the clay's geometry (the table top under the runner, the bench top under the pad) and, round the
    vertical objects (holders, vase), the seen class to its left and right along the row"""
    cam = C.CAMS["D1-J"]
    Hu = R["H1u"]
    h, w = Hu.shape[:2]
    M = S["masks"]
    Mh = S["hero_masks"]
    ids_p = np.asarray(Image.open(os.path.join(MK.CLAY, "ids16-plate-d1j.png"))).astype(np.int32)
    ids_h = MK.clay_ids("d1j").astype(np.int32)
    ff = M["fixed-furniture"]
    run = Mh["table-runner"]
    hi_ff = [k for k in M if MK.Z[k] > MK.Z["fixed-furniture"] and k in Mh]
    above_ff = np.any([Mh[k] | M[k] for k in hi_ff], 0) & ~ff
    above_run = np.any([Mh[k] | M[k] for k in M if MK.Z[k] > MK.Z["table-runner"] and k in Mh], 0) & ~run
    anyobj = np.any([Mh[k] | M[k] for k in M if k in Mh], 0)
    seen_ff = ff & ~above_ff
    seen_run = run & ~above_run
    seen_bg = ~anyobj
    ys, xs = np.nonzero(above_ff)
    box = (max(xs.min() - 120, 0), max(ys.min() - 60, 0), min(xs.max() + 120, w), min(ys.max() + 60, h))
    cls = row_class([seen_ff, seen_run, seen_bg], above_ff | above_run, box)
    sft = best_shift(ff, ids_h, [30, 31, 32])
    rsft = best_shift(run, ids_h, [55])
    rec["ff_shift_vs_clay"], rec["runner_shift_vs_clay"] = sft, rsft
    shift, rshift = (sft[1], sft[2]), (rsft[1], rsft[2])
    C.build()
    rface, _, _ = face_pixels(cam, w, h, rshift, "runner", None, relax=0.0)
    # the furniture behind: the table top under the runner (clay), anything whose row neighbours are furniture or runner, the
    # bench top under the pad (clay)
    ff_tgt = above_ff & (rface | (cls == 0) | (cls == 1))
    # the table's back edge: the hero's segment cut it raggedly (wall bits inside the table top, grey after the oak grade: the
    # 'lump' of QA DJ-M1 a); inside the clay's table top (+-0), whatever no object covers is table top
    tface, _, _ = face_pixels(cam, w, h, shift, "table-top", None, relax=0.0)
    extra = tface & ~anyobj & ~ff
    ff_tgt |= extra | (above_ff & tface)                         # fix2: the table top behind the holders' and the vase's feet too
    near_run = ff & tface & dil(run, 10) & ~run                   # fix2: the runner's contact shadow on the table (moved below)
    ff_tgt |= near_run
    vis_ff_excl = near_run
    rec["table_edge_px"] = int(extra.sum())
    vis = ero(ff, 2) & ~dil(above_ff, 2) & ~dil(vis_ff_excl, 4)
    img = f32(Hu)
    out, fill, tk = complete_faces(img, cam, shift, ["table-top"], vis, ff_tgt, None, rec, relax=0.03)
    chairs = [f for f in FACES if f.startswith("chair")]
    out, f2, _ = complete_faces(out, cam, shift, chairs, vis | fill, ff_tgt & ~fill, None, rec, relax=0.02)
    fill |= f2
    # fix2 (DJ-M1 new): no bench-top fill: it came out half black; alpha 0 there as before fix1, the plate's clean bench shows
    rest = ff_tgt & ~fill
    if rest.any():                                               # what no face claims: inpainted from the furniture round it
        o8 = q8(out)
        o8 = cv2.inpaint(o8, (rest | (~ff & ~fill & dil(rest, 6))).astype(np.uint8), 4, cv2.INPAINT_TELEA)
        out[rest] = f32(o8)[rest]
        fill |= rest
    rec["inpainted_px"] = int(rest.sum())
    # the runner under the vase, the sprig and the holders (old and new footprints): its own texture along its length
    run_tgt = above_run & (rface | (cls == 1))
    out_r, fill_r, _ = complete_faces(f32(R["H1"]), cam, rshift, ["runner"], ero(run, 2) & ~dil(above_run, 2), run_tgt, None, rec, relax=0.02)
    rec["runner_rest_px"] = int((run_tgt & ~fill_r).sum())
    o8 = q8(out)
    g8 = d1_ff_grade(o8, fill, np.zeros_like(fill))
    # the runner's contact shadow: the graded hero over the clean graded fill (luminance), for the runner's own shadow layer
    old_ff = layer_of(S, "fixed-furniture")[1][..., :3].astype(np.float32)
    yl = lambda a: a @ np.float32([0.2126, 0.7152, 0.0722])
    ao = np.clip(yl(SD.lin(old_ff / 255)) / np.maximum(yl(SD.lin(g8.astype(np.float32) / 255)), 1e-4), 0.25, 1.0)
    ao = np.where(near_run & fill, ao, 1.0).astype(np.float32)
    S["runner_ao"] = SD.srgb(ao)
    rec["runner_contact_shadow_px"] = int((ao < 0.98).sum())
    # the base behind the table objects (holders, vase, sprig): where their row neighbours are wall, the base's own wall carried
    # along the row (the plate under them has its own table and chair a few px off the hero's: QA DJ-M1 a)
    tab = np.any([Mh[k] | M[k] for k in ("candle-holders", "centerpiece-vase", "vase-sprig") if k in Mh], 0)
    tgt_bg = tab & (cls == 2)
    ys, xs = np.nonzero(tab)
    bx = (max(xs.min() - 160, 0), max(ys.min() - 4, 0), min(xs.max() + 160, w), min(ys.max() + 4, h))
    Bc = S["B"][bx[1]:bx[3], bx[0]:bx[2]].astype(np.float32)
    vb = seen_bg[bx[1]:bx[3], bx[0]:bx[2]]
    lp = lowpass_fill(Bc, vb, sig=10)
    nf_, _ = fill_1d(Bc / np.maximum(lp, 1e-3), vb, 1)
    Bf = S["B"].copy()
    sub = Bf[bx[1]:bx[3], bx[0]:bx[2]]
    t_ = tgt_bg[bx[1]:bx[3], bx[0]:bx[2]]
    sub[t_] = (nf_ * lp)[t_]
    S["B"] = Bf
    rec["base_wall_behind_table_objects_px"] = int(tgt_bg.sum())
    return g8, fill, q8(out_r), fill_r


def C_render_face_ids(cam, W, H, face):
    """pixels where the face plane is hit inside its extent (the runner is not in the plate ids)"""
    pid, o, ea, eb, La, Lb, _ = FACES[face]
    fm, _, _ = face_pixels(cam, W, H, (0, 0), face, np.full((H, W), pid, np.int32))
    return fm


# ---- 4. M3: the right lantern's reflection in the D1-J glass (in the dining-pendant layer, so it swaps with the lanterns) --------
def reflection(S, rec, centre=(139.0, 510.0), size=(153, 84), strength=0.40, p95_max=50.0, over_glass=8.0):
    """DJD-M3: the right lantern's mirror image about the glass plane (Y 0): centre about (98, 360) at 1920 = (139, 510), about
    108 x 59 at 1920 = 153 x 84; 35-45 % of the shade's light, blurred 1.5 px, added over the glass (the view seen through it);
    capped so its median L* is at most the glass's + 8 and its p95 at most 50. As straight alpha over this frame's base"""
    k = "dining-pendant"
    L = layer_of(S, k)
    rgba = f32(L[1])
    B = S["B"]
    h, w = B.shape[:2]
    Lp = lab(q8(rgba[..., :3]))[..., 0]
    shades = comps(S["masks"][k] & (Lp > 55), 400)
    sh = shades[-1]
    x0, y0, x1, y1 = bbox(sh)
    crop = rgba[y0:y1, x0:x1].copy()
    crop[..., 3] *= dil(sh, 1)[y0:y1, x0:x1]
    tw, th = size
    lin = SD.lin
    src = cv2.resize(lin(crop[..., :3]) * crop[..., 3:4], (tw, th), interpolation=cv2.INTER_AREA)
    a_s = cv2.resize(crop[..., 3], (tw, th), interpolation=cv2.INTER_AREA)
    src = cv2.GaussianBlur(src, (0, 0), 1.5)
    a_s = cv2.GaussianBlur(a_s, (0, 0), 1.5)
    X0, Y0 = int(round(centre[0] - tw / 2)), int(round(centre[1] - th / 2))
    add = np.zeros((h, w, 3), np.float32)
    am = np.zeros((h, w), np.float32)
    add[Y0:Y0 + th, X0:X0 + tw] = src
    am[Y0:Y0 + th, X0:X0 + tw] = a_s
    ids = MK.clay_ids("d1j")
    glass = dil(ids == 7, 1) & ~dil(np.isin(ids, [8, 9]), 1)
    am *= glass
    base_lin = lin(B)
    def target(s):
        return SD.srgb(np.clip(base_lin + s * add * glass[..., None], 0, 1))
    zone = am > 0.25
    lb = lab(q8(B))[..., 0]
    Lg = float(np.median(lb[dil(zone, 12) & ~zone & glass]))
    p95cap = max(p95_max, float(np.percentile(lb[zone], 95)) + 4.0)    # where the sky seen through it is already above 50
    s = strength
    for _ in range(40):
        t = target(s)
        lt = lab(q8(t))[..., 0][zone]
        if np.median(lt) <= Lg + over_glass and np.percentile(lt, 95) <= p95cap:
            break
        s *= 0.92
    t = target(s)
    a = np.clip(am * 0.6, 0, 0.6)                                   # the view keeps >= 40 % (the branches read through it)
    c = np.where(a[..., None] > 1e-3, B + (t - B) / np.maximum(a[..., None], 1e-3), 0)
    c = np.clip(c, 0, 1)
    refl = np.dstack([c, a])
    refl[a < 0.01] = 0
    new = over(rgba, refl)
    new[new[..., 3] <= 0.002] = 0
    set_layer(S, k, q8(new), L[2])
    lt = lab(q8(t))[..., 0][zone]
    rec["M3_reflection"] = dict(centre=list(centre), size=list(size), strength=round(s, 3), glass_L_median=round(Lg, 1), p95_cap=round(p95cap, 1),
                                refl_L_median=round(float(np.median(lt)), 1), refl_L_p95=round(float(np.percentile(lt, 95)), 1),
                                alpha_max=round(float(a.max()), 2), px=int((a > 0.01).sum()))
    S.setdefault("extra_alpha", {})[k] = a > 0.01


# ---- 5. M5: every layer's alpha clipped to its silhouette + 2 px -----------------------------------------------------------------
def clip_alpha(rgba8, sil, decon=True):
    d = cv2.distanceTransform((~sil).astype(np.uint8), cv2.DIST_L2, 5)
    ramp = np.clip(1.0 - (d - 1.0) / 1.6, 0, 1)                  # 1 up to 1 px out, ~0.4 at 2 px, 0 beyond 2.6 px
    a = rgba8[..., 3].astype(np.float32) / 255 * ramp
    out = rgba8.copy()
    if decon:                                                     # the fringe's colour = the object's own edge colour (the room
        inner = ero(sil, 1)                                       # seen round it stays out of the layer: no ring over any base)
        if inner.sum() > 20:
            rgb = rgba8[..., :3].astype(np.float32)
            num = cv2.GaussianBlur(rgb * inner[..., None], (0, 0), 1.6)
            den = cv2.GaussianBlur(inner.astype(np.float32), (0, 0), 1.6)
            ext = num / np.maximum(den[..., None], 1e-4)
            fr = (a > 0) & ~inner & (den > 0.02)
            out[..., :3][fr] = np.clip(np.rint(ext[fr]), 0, 255).astype(np.uint8)
    out[..., 3] = np.rint(np.clip(a, 0, 1) * 255).astype(np.uint8)
    out[out[..., 3] == 0] = 0
    return out


def trim_rim(S, R_img, k="open-shelf-ceramics", shoulder=0.25, dl=22.0):
    """the moon jar's pale ring (DJD-M5): silhouette pixels in the outer 3 px below the shoulder that are lighter than the jar's
    body by dl L* are not the jar (they are the lit wall drawn round it): out of the silhouette; the rim light at the shoulder and
    the top stays"""
    m = S["masks"][k]
    L = layer_of(S, k)
    l = lab(L[1][..., :3])[..., 0]
    ys = np.nonzero(m.any(1))[0]
    y0, y1 = ys.min(), ys.max() + 1
    band = m & ~ero(m, 3)
    rows = np.arange(m.shape[0])[:, None]
    low = (rows - y0) / max(y1 - y0, 1) > shoulder
    body = float(np.median(l[ero(m, 4)]))
    cut = band & low & (l > body + dl)
    cut = cv2.morphologyEx(cut.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
    m2 = m & ~(cut & band)
    m2 = cv2.morphologyEx(m2.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
    m2 = comps(m2, 200)[0] if comps(m2, 200) else m2
    S["masks"][k] = m2
    return dict(body_L=round(body, 1), ring_px_cut=int(cut.sum()))


def m5_all(S, frame, rec):
    out = {}
    hm = S.get("hero_masks", S["masks"])
    for L in S["layers"]:
        k = L[0]
        sil = S["masks"][k] | S.get("extra_alpha", {}).get(k, np.zeros_like(S["masks"][k]))
        before = int((L[1][..., 3] > 25).sum())
        L[1] = clip_alpha(L[1], sil)
        # its fringe over a higher object's footprint (as drawn in the hero, and as it is now) is that object's pixels: cut, so
        # nothing of it shows when the object above is hidden or swapped (QA DJ-B2 / DJD-M5)
        hi = [m for kk, m in list(hm.items()) + list(S["masks"].items()) if kk != k and MK.Z[kk] > MK.Z[k]]
        if hi:
            above = np.any(hi, 0) & ~sil
            L[1] = L[1].copy()
            L[1][above] = 0
        out[k] = dict(alpha_gt_0p1_before=before, after=int((L[1][..., 3] > 25).sum()))
    rec[f"M5_{frame}"] = out


def table_ends(S, dl=24.0, inner=0.40, outer=0.80, centre_x=4.57):
    """DJD-M1: the lanterns' pool reads only if the table's ends are darker than its middle (the review: the ends >= 10 L* under
    the top by the runner). The table top in the fixed-furniture layer darkened along its length (the clay's face coordinate),
    0 within 0.40 m of the pool's centre (X 4.57), dl L* at 0.8 m (the ends), smoothstep between"""
    import fix1_prep_dj as FP
    C.build()
    L = layer_of(S, "fixed-furniture")
    rgba = L[1]
    fm, a, b = face_pixels(C.CAMS["D1-J"], rgba.shape[1], rgba.shape[0], (-1, -3), "table-top", None)
    m = fm & (rgba[..., 3] > 0)
    t = np.clip((np.abs(a + 3.80 - centre_x) - inner) / (outer - inner), 0, 1)
    wgt = (t * t * (3 - 2 * t)) * m
    l = FP.tolab(np.ascontiguousarray(rgba[..., :3]))
    l[..., 0] = l[..., 0] - dl * wgt
    out = rgba.copy()
    out[..., :3] = np.where(m[..., None], FP.torgb(l), rgba[..., :3])
    L[1] = out
    return dict(table_top_px=int(m.sum()), darkened_px=int((wgt > 0.01).sum()), dl=dl)


def make_refit_d1(work):
    def refit(S, R, M):
        rec = {}
        S["masks"] = dict(S["masks"])
        rec["B2_holders"] = refit_holders(S, R, work)
        g8, fill, r8, fill_r = complete_d1(S, R, rec.setdefault("M1a", {}))
        for k, img, fm in (("fixed-furniture", g8, fill), ("table-runner", r8, fill_r)):
            L = layer_of(S, k)
            L[1] = L[1].copy()
            L[1][fm, :3] = img[fm]
            L[1][fm, 3] = 255
            S["masks"][k] = S["masks"][k] | fm
        S["m1a_fill"] = fill
        S["runner_fill"] = fill_r
        if TAG not in ("fix1", "fix2"):                       # fix3: the bench top under the pad: alpha 0 (the plate's bench)
            C.build()
            ids_p = np.asarray(Image.open(os.path.join(MK.CLAY, "ids16-plate-d1j.png"))).astype(np.int32)
            Lf = layer_of(S, "fixed-furniture")
            sft = best_shift(S["masks"]["fixed-furniture"], MK.clay_ids("d1j").astype(np.int32), [30, 31, 32])
            bt, _, _ = face_pixels(C.CAMS["D1-J"], Lf[1].shape[1], Lf[1].shape[0], (sft[1], sft[2]), "bench-top", ids_p, relax=0.01)
            bt |= dil(S["hero_masks"]["bench-pad"], 2) & ~S["hero_masks"]["fixed-furniture"]
            Lf[1] = Lf[1].copy()
            Lf[1][bt] = 0
            S["masks"]["fixed-furniture"] = S["masks"]["fixed-furniture"] & ~bt
            rec["bench_top_alpha0_px"] = int(bt.sum())
        Lr = layer_of(S, "table-runner")                       # fix2: the runner's contact shadow on the table, in its own shadow
        Lr[2] = q8(np.minimum(f32(Lr[2]), S["runner_ao"][..., None]))
        rec["DJD_M1_ends"] = table_ends(S)
        reflection(S, rec)
        return rec
    return refit


def post(S1, S2, R):
    rec = {}
    m5_all(S1, "D1-J", rec)
    m5_all(S2, "D2-J", rec)
    return rec


# ---- 6. write: new -fix1 files only where the pixels changed; RND2; the vase options; the default frames -------------------------
def fx(path):
    b, e = os.path.splitext(path)
    return f"{b}-fix1{e}"


TAG = os.environ.get("HD_FIX_TAG", "fix1")


def save_new(repo, rel, arr, rec):
    """the newest existing version (-fix1 for a fix2 round, else the original) when identical in pixels, else a new
    <name>-<TAG>.png (FB39: new files)"""
    b_, e_ = os.path.splitext(rel)
    rounds = {"fix1": [""], "fix2": ["-fix1", ""], "fix3": ["-fix2", "-fix1", ""]}.get(TAG, [""])
    cands = [f"{b_}{r}{e_}" for r in rounds]
    for c in cands:
        p = os.path.join(repo, c)
        if os.path.exists(p):
            old = np.asarray(Image.open(p))
            if old.shape == arr.shape and np.array_equal(old, arr):
                rec.setdefault("unchanged", []).append(c)
                return c
            break
    b, e = os.path.splitext(rel)
    rel2 = f"{b}-{TAG}{e}"
    assert not os.path.exists(os.path.join(repo, rel2)) or os.environ.get("HD_FIX1_REWRITE") == "1", rel2
    Image.fromarray(arr).save(os.path.join(repo, rel2), optimize=True)
    rec.setdefault("new", []).append(rel2)
    return rel2


def option_layers(S1, R, work, vig, g):
    """the D1-J vase options from their own (fix1-graded) hero states: split_dj.option over the fix1 base, the olive stem down into
    each mouth as split_dj.main, alpha clipped to the silhouette + 2 px (M5)"""
    sp = os.path.join(work, "split")
    Hv = {"tapered": R["H1v2"], "egg": R["H1v3"]}
    Vm = {"tapered": np.load(os.path.join(sp, "vase-v2.npy")), "egg": np.load(os.path.join(sp, "vase-v3.npy"))}
    h, w = R["H1"].shape[:2]
    Yb = SD.lin(S1["B"]) @ np.float32([0.2126, 0.7152, 0.0722])
    out, rec = {}, {}
    for v in Vm:
        top = int(np.nonzero(Vm[v].any(1))[0].min())
        Yv = SD.lin(f32(Hv[v])) @ np.float32([0.2126, 0.7152, 0.0722])
        stem = np.zeros((h, w), bool)
        stem[650:top + 6, 862:922] = (Yv < Yb * 0.8)[650:top + 6, 862:922]
        stem &= ~S1["masks"]["vase-sprig"]
        stem = cv2.morphologyEx(stem.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)) > 0
        vm = Vm[v] | dil(stem, 1)
        rgba8, sh8 = SD.option(S1, Hv[v], vm, "centerpiece-vase")
        rgba8 = clip_alpha(rgba8, vm)
        out[v] = SD.to8(rgba8, sh8, vig, g)
        rec[v] = dict(stem_px=int(stem.sum()), vessel_px=int(Vm[v].sum()))
    return out, rec


def finalize(work, repo, S1, S2, R, rec):
    h, w = R["H1"].shape[:2]
    vig, g = SD.finish_fields(h, w)
    files, wrec = {}, {}
    for fr, S, tag in (("D1-J", S1, "D1"), ("D2-J", S2, "D2")):
        base8 = np.clip(np.rint(S["B"] * 255), 0, 255).astype(np.uint8)
        f_base = save_new(repo, f"plate-{tag}J.png", SD.bake(base8, vig, g), wrec)
        f_unlit = save_new(repo, f"plate-{tag}J-unlit.png", SD.bake(S["P"], vig, g), wrec)
        L8s, rows = [], []
        for k, rgba, sh in S["layers"]:
            L8, S8 = SD.to8(rgba, sh, vig, g)
            pid = SD.PRODUCT[k]
            lp = save_new(repo, f"layers/{tag}/{k}/{pid}.png", L8, wrec)
            spp = save_new(repo, f"shadows/{tag}/{k}/{pid}.png", S8, wrec)
            L8s.append((k, L8, S8))
            ys, xs = np.nonzero(L8[..., 3] > 0)
            rows.append(dict(slot=k, product=pid, z=MK.Z[k], shadow_z=SD.SHADOW_Z.get(k, MK.Z[k] - 1), default=True, layer=lp, shadow=spp,
                             alpha_px=int((L8[..., 3] > 127).sum()), shadow_px=int((S8 < 254).any(-1).sum()),
                             bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1], sold=SD.SOLD.get(k, "yes / to price (brief ch. 5)"),
                             changed_in_fix1=lp != f"layers/{tag}/{k}/{pid}.png" or spp != f"shadows/{tag}/{k}/{pid}.png"))
        G8s, lrows = [], []
        for k, Lg in S["lights"].items():
            G8 = np.rint(np.clip(Lg, 0, 1) * 255).astype(np.uint8)
            fp = save_new(repo, f"light/{tag}/{SD.PRODUCT[k]}.png", G8, wrec)
            G8s.append((k, G8))
            lrows.append(dict(file=fp, z=90, blend="screen", lamps=[k], px=int((G8 > 0).any(-1).sum()), reach_px=SD.LAMPS[k]))
        baseF = np.asarray(Image.open(os.path.join(repo, f_base)).convert("RGB"))
        full = SD.compose(baseF, L8s, G8s)
        df = save_new(repo, f"default-frame-{tag.lower()}j.png", cv2.resize(full, (1920, 1080), interpolation=cv2.INTER_AREA), wrec)
        Image.fromarray(full).save(os.path.join(work, "split", f"stack-{tag.lower()}-{TAG}.png"))
        rnd2 = {}
        for k, L8, S8 in L8s:
            c2 = SD.compose(baseF, L8s, G8s, skip=(k,))
            ch = np.abs(c2.astype(int) - full.astype(int)).max(-1) > 0
            reg = dil((L8[..., 3] > 0) | (S8 < 255).any(-1), 1)
            rnd2[k] = dict(changed_px=int(ch.sum()), changed_outside_its_region_px=int((ch & ~reg).sum()))
        Hb = SD.bake(np.clip(np.rint(S["H"] * 255), 0, 255).astype(np.uint8), vig, g).astype(int)
        d = np.abs(full.astype(int) - Hb).max(-1)
        files[tag] = dict(base=f_base, unlit=f_unlit, rows=rows, lights=lrows, default_frame=df, L8s=L8s, G8s=G8s, baseF=baseF, full=full)
        rec.setdefault(fr, {}).update(rnd2_hide_one=rnd2, stack_vs_hero=dict(mean=round(float(d.mean()), 2), p99=float(np.percentile(d, 99))))
    # the vase options (D1-J)
    D1 = files["D1"]
    opts, orec = option_layers(S1, R, work, vig, g)
    vdef = next((L8, S8) for k, L8, S8 in D1["L8s"] if k == "centerpiece-vase")
    wrows = {}
    for v, (L8, S8) in opts.items():
        pid = SD.OPTIONS[v]
        lp = save_new(repo, f"layers/D1/centerpiece-vase/{pid}.png", L8, wrec)
        spp = save_new(repo, f"shadows/D1/centerpiece-vase/{pid}.png", S8, wrec)
        c = SD.compose(D1["baseF"], D1["L8s"], D1["G8s"], swap={"centerpiece-vase": (L8, S8)})
        Image.fromarray(c).save(os.path.join(work, "split", f"stack-d1-{v}-{TAG}.png"))
        ch = np.abs(c.astype(int) - D1["full"].astype(int)).max(-1) > 0
        regn = dil((L8[..., 3] > 0) | (S8 < 255).any(-1) | (vdef[0][..., 3] > 0) | (vdef[1] < 255).any(-1), 1)
        ys, xs = np.nonzero(L8[..., 3] > 0)
        # every combination with the other D1 slots hidden one at a time (the options' region overlaps the runner and the sprig)
        worst = 0
        for k, _, _ in D1["L8s"]:
            if k == "centerpiece-vase":
                continue
            a_ = SD.compose(D1["baseF"], D1["L8s"], D1["G8s"], skip=(k,), swap={"centerpiece-vase": (L8, S8)})
            b_ = SD.compose(D1["baseF"], D1["L8s"], D1["G8s"], skip=(k,))
            Lk, Sk = next((L_, S_) for kk, L_, S_ in D1["L8s"] if kk == k)
            regk = regn | dil((Lk[..., 3] > 0) | (Sk < 255).any(-1), 1)
            worst = max(worst, int(((np.abs(a_.astype(int) - b_.astype(int)).max(-1) > 0) & ~regn).sum()))
        wrows[pid] = dict(layer=lp, shadow=spp, alpha_px=int((L8[..., 3] > 127).sum()), alpha_255_px=int((L8[..., 3] == 255).sum()),
                          shadow_px=int((S8 < 254).any(-1).sum()), bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1],
                          source=f"ret hd1j-{'v2' if v == 'tapered' else 'v3'}-fix1 (nano 2K, E1b way; fix1_prep's D1 grade) cut in code (split_dj.option over the fix1 base)",
                          rnd2=dict(changed_px=int(ch.sum()), changed_outside_option_and_default_px=int((ch & ~regn).sum()),
                                    with_each_other_slot_hidden_worst_outside_px=worst))
    rec["D1-J"]["vase_options"] = {k: v["rnd2"] for k, v in wrows.items()}
    rec["vase_options_build"] = orec
    rec["files"] = wrec
    out = dict(rec=rec, files={t: dict(base=f["base"], unlit=f["unlit"], rows=f["rows"], lights=f["lights"], default_frame=f["default_frame"])
                               for t, f in files.items()}, vase_options=wrows)
    json.dump(out, open(os.path.join(work, "split", f"split-out-{TAG}.json"), "w"), indent=1, default=str)
    return out, files


def main(work, repo):
    S1, S2, R, rec = run(work, repo, refit_d2=make_refit_d2(work), refit_d1=make_refit_d1(work), post=post)
    out, files = finalize(work, repo, S1, S2, R, rec)
    print(json.dumps({fr: dict(rnd2_out={k: v["changed_outside_its_region_px"] for k, v in rec[fr]["rnd2_hide_one"].items()
                                         if v["changed_outside_its_region_px"]}, stack=rec[fr]["stack_vs_hero"]) for fr in ("D1-J", "D2-J")}),
          json.dumps(rec["D1-J"]["vase_options"]), json.dumps({k: len(v) for k, v in rec["files"].items()}))


if __name__ == "__main__":
    main(*sys.argv[1:3])
