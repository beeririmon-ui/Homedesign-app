#!/usr/bin/env python3
"""slot_m0med_fix3.py: set A of the cushion wheel after FB57 (render-agent, 2026-12-08). 0 tokens. Nothing of fix1 / fix2 is touched.
  HD_M0MED_SCRATCH=<scratch m0-med> python3.12 -I -B slot_m0med_fix3.py <m0med_dir> <stage> <work> <edit.jpg>
FB57: set A's rust red 50 becomes the washed-cotton Earthy Orange 50 (CJZT218451518RI) and the mustard 'olive green' lumbar becomes the
French-flax avocado-green 30 x 50 (12000048653852253, the lumbar that passed the photo test: H 63 in the Bible's olive band 55-85).
One nano-banana-2 2K in-context edit of the approved fix2 public stack's bench crop (text only), then the room-wheel cut:
 1. the return is registered to the crop (SIFT + RANSAC affine, slot_m0med.register) and tone-fitted per channel on the pixels it left
    alone outside the slot zone, then placed on the canvas (Ecan);
 2. the cushion group (x < 1960: the off-white, the new terracotta and the new olive lumbar) is cut from Ecan over Z (the fix2 stack
    without the cushions layer) as slot_m0med.py cut sets B and C (GrabCut seeded by chroma and by getting lighter; the wall's
    shadow-like pixels kept out; a soft 1 px edge); the flax throw on the bench's right end (x >= 1960) stays the fix1 layer's own
    pixels and shadow, so the default's throw does not move by a pixel;
 3. the group's shadow is the edit's luminance over Z's, darker only, within the default's shadow region and the group's own 90 px;
    right of x 1900 the fix1 shadow is kept (the bench between the group and the throw carries no cushion shadow in either);
 4. sizes against the card (room-wheel ch. 4): the terracotta against the fix1 rust (both 50 x 50, the fix1 group already refit to
    the card) and the lumbar against the fix1 olive (both 30 x 50); a group refit only beyond 5 %;
 5. colours (cushcol_m0med_fix1.correct): the terracotta and the lumbar toward their SKU photo medians moved by the room's offset (set A's
    white), dE00 reported; the off-white measured against fix1;
 6. the black point: a toe on the group (L* < 24 to the plate's p0.5), as fixes.py;
 7. RND2: the new A instead of fix2's A changes nothing outside the union of their regions; B and C against the new A likewise.
Writes <stage>/layers/cushions/set-A-fix3.png, <stage>/shadows/cushions/set-A-fix3.png, <work>/stack-set-A-fix3.png and
<stage>/slot-m0med-fix3.json."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import split_m0med as SP  # noqa: E402
import cushcol_m0med_fix1 as CC  # noqa: E402
from slot_m0med import register  # noqa: E402
from split_m0med_fix1 import fringe_clean  # noqa: E402

CROP = (1240, 820, 2290, 1411)
ZONE = (1290, 900, 2245, 1350)
SPLIT_X = 1960          # the throw on the right end of the bench (fix1's own pixels) / the cushion group
SHADOW_X = 1900         # right of it the fix1 shadow is kept
AVOCADO = "#62643D"     # the avocado-green SKU photo median (work/olive-test.json; balanced = raw)
dil, lab = SP.dil, SP.lab
CC.PHOTO["avocado"] = AVOCADO
CC.WORDS["avocado"] = "French flax avocado green 30 x 50 (photo: olive green, H 63 / S 24 / L 31)"
CC.WORDS["orange"] = "washed cotton Earthy Orange 50 x 50 (photo: terracotta, H 18)"


def rgba8(p):
    return np.asarray(Image.open(p).convert("RGBA")).copy()


def rgb8(p):
    return np.asarray(Image.open(p).convert("RGB")).copy()


def bbox(m):
    ys, xs = np.nonzero(m)
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


def biggest(m, close=9):
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((close, close), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m)
    if n <= 1:
        return m.astype(bool)
    k = 1 + int(np.argmax(st[1:, 4]))
    out = (lb == k).astype(np.uint8)
    ff = np.pad(out, 1).copy()
    cv2.floodFill(ff, None, (0, 0), 1)
    return (out | (1 - ff[1:-1, 1:-1])).astype(bool)


def main(mdir, stage, work, edit_p):
    man = json.load(open(os.path.join(mdir, "layers", "manifest-fix2.json")))
    base = rgb8(os.path.join(mdir, "layers", man["base"]))
    h, w = base.shape[:2]
    layers = [(e["slot"], rgba8(os.path.join(mdir, e["layer"])), rgb8(os.path.join(mdir, e["shadow"]))) for e in man["layers"]]
    lights = [(l["lamps"][0], rgb8(os.path.join(mdir, l["file"]))) for l in man["light"]]
    pub = SP.compose(base, layers, lights, skip=("framed-art",))
    Z = SP.compose(base, layers, lights, skip=("framed-art", "cushions"))
    defL = [L for k, L, S in layers if k == "cushions"][0]
    defS = [S for k, L, S in layers if k == "cushions"][0]
    def_region = dil((defL[..., 3] > 0) | (defS < 255).any(-1), 1)
    scr = os.environ.get("HD_M0MED_SCRATCH", "")
    cushA = np.load(os.path.join(scr, "fix1", "work", "cushA-masks.npy"))      # fix1's white / rust / olive (visible parts)
    off = json.load(open(os.path.join(scr, "fix1", "work", "cush-offset.json")))
    creg = np.load(os.path.join(scr, "fix1", "work", "cushion-region.npy"))
    zone = np.zeros((h, w), bool)
    zone[ZONE[1]:ZONE[3], ZONE[0]:ZONE[2]] = True
    xs_ = np.arange(w)[None, :]
    gauze = [L for k, L, S in layers if k == "sofa-cover"][0][..., 3] > 127
    rec = dict(edit=os.path.basename(edit_p), crop=list(CROP), zone=list(ZONE), offset=off)

    # 1. register and tone-fit
    x0, y0, x1, y1 = CROP
    C = pub[y0:y1, x0:x1]
    E = rgb8(edit_p)
    Ew, reg = register(E, C)
    Ef, Cf = Ew.astype(np.float32), C.astype(np.float32)
    same = np.abs(cv2.GaussianBlur(Ef, (0, 0), 2) - cv2.GaussianBlur(Cf, (0, 0), 2)).mean(-1) < 6
    zc = zone[y0:y1, x0:x1]
    fit = []
    for i in range(3):
        sel = same & ~zc
        p = np.polyfit(Ef[..., i][sel], Cf[..., i][sel], 1)
        Ef[..., i] = Ef[..., i] * p[0] + p[1]
        fit.append([round(float(p[0]), 4), round(float(p[1]), 2)])
    rec["registration"], rec["tone_fit"] = reg, fit
    rec["unchanged_share"] = round(float(same[~zc].mean()), 3)
    Ecan = pub.astype(np.float32).copy()
    Ecan[y0:y1, x0:x1] = np.clip(Ef, 0, 255)

    # 2. the cushion group (x < SPLIT_X). The off-white stays where it was and is as light as the wall behind it, so a cut by colour
    #    against Z cannot find it: its outline is fix1's (the group alpha where the pixel still reads white); the terracotta and the
    #    lumbar are new and distinct from the wall, the mattress and the gauze, so their outline is GrabCut's, seeded by their colour
    lE, lZ = lab(Ecan / 255), lab(Z.astype(np.float32) / 255)
    D = np.linalg.norm(lE - lZ, axis=-1)
    hue = np.degrees(np.arctan2(lE[..., 2], lE[..., 1]))
    Cc = np.hypot(lE[..., 1], lE[..., 2])
    zl = zone & (xs_ < SPLIT_X) & ~(gauze & (D < 14))
    seedO = zl & (lE[..., 1] > 12) & (lE[..., 2] > 12)
    seedV = zl & ~seedO & (hue > 80) & (Cc > 5) & (lE[..., 2] > 6) & (lE[..., 0] < 82)
    seedO, seedV = biggest(seedO, 15), biggest(seedV, 15)
    oldgrp = (defL[..., 3] > 127) & (xs_ < SPLIT_X)
    white_old = cushA[0]
    shadowlike = ((lZ[..., 0] - lE[..., 0]) > 2) & (np.abs(lZ[..., 1] - lE[..., 1]) < 3.5) & (np.abs(lZ[..., 2] - lE[..., 2]) < 3.5) \
        & (xs_ < SPLIT_X)
    shadowlike = cv2.morphologyEx(shadowlike.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    er = lambda m, k: cv2.erode(m.astype(np.uint8), np.ones((k, k), np.uint8)).astype(bool)
    zx0, zy0, zx1, zy1 = ZONE
    sub = np.ascontiguousarray(np.clip(Ecan[zy0:zy1, zx0:zx1], 0, 255).astype(np.uint8))
    cut = lambda m: m[zy0:zy1, zx0:zx1]
    gm = np.full(cut(zone).shape, cv2.GC_PR_BGD, np.uint8)
    gm[cut(dil(seedO | seedV, 8) | oldgrp)] = cv2.GC_PR_FGD
    gm[cut(~dil(oldgrp | seedO | seedV, 30))] = cv2.GC_BGD
    gm[cut(shadowlike & ~(seedO | seedV))] = cv2.GC_BGD
    gm[cut(er(seedO | seedV, 5) | er(white_old, 5))] = cv2.GC_FGD
    gm[:, max(SPLIT_X - zx0, 0):] = cv2.GC_BGD
    bgm, fgm = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(sub, gm, None, bgm, fgm, 6, cv2.GC_INIT_WITH_MASK)
    gc = np.zeros((h, w), bool)
    gc[zy0:zy1, zx0:zx1] = (gm == cv2.GC_FGD) | (gm == cv2.GC_PR_FGD)
    # the pieces: the terracotta and the lumbar by colour inside the GrabCut result (their outline is GrabCut's); the off-white keeps
    # fix1's own soft outline (its frayed edge is as light as the wall, a colour cut notches it), except where the old rust / olive
    # stood and the new pieces do not: there GrabCut decides (white cushion or wall)
    orange = biggest(gc & (lE[..., 1] > 8) & (hue > 15) & (hue < 75), 9)
    lumbar = biggest(gc & ~orange & (hue > 78) & (Cc > 4) & ((lE[..., 2] > 7) | (lE[..., 0] < 60)), 9)
    ol = orange | lumbar
    old_a = np.where(xs_ < SPLIT_X, defL[..., 3].astype(np.float32) / 255, 0.0)
    rust_old, olive_old = cushA[1], cushA[2]
    rev = dil(rust_old | olive_old, 1) & ~ol & (old_a > 0)
    a_ol = cv2.GaussianBlur(ol.astype(np.float32), (0, 0), 0.7)
    a_ol = np.where(ol, 1.0, np.where(dil(ol, 1), a_ol, 0.0))
    a_rev = np.where(rev, (gc & ~(gauze & (D < 14))).astype(np.float32), 0.0)
    a_w = np.where(rev, a_rev, old_a) * ~ol
    a_grp = np.clip(np.maximum(a_ol, a_w), 0, 1) * (xs_ < SPLIT_X)
    # small holes inside the group (where GrabCut called a revealed pixel wall although cushion surrounds it) are cushion
    solid = (a_grp > 0.5).astype(np.uint8)
    ff = np.pad(solid, 1).copy()
    cv2.floodFill(ff, None, (0, 0), 1)
    holes = (1 - ff[1:-1, 1:-1]).astype(bool)
    n_, lb_, st_, _ = cv2.connectedComponentsWithStats(holes.astype(np.uint8))
    small = np.isin(lb_, [k for k in range(1, n_) if st_[k, 4] < 600])
    a_grp = np.where(small | (dil(small, 1) & (a_grp > 0)), 1.0, a_grp)
    rec["holes_filled_px"] = int(small.sum())
    prod = a_grp > 0.5
    white = prod & ~ol
    rec["group_px"] = int(prod.sum())
    rec["group_bbox"] = bbox(prod)
    rec["pieces_px"] = dict(white=int(white.sum()), orange=int(orange.sum()), lumbar=int(lumbar.sum()), revealed=int(rev.sum()),
                            revealed_kept_as_white=int((rev & (a_rev > 0.5)).sum()))
    white_x, orange_x, lumbar_x = white | ((a_grp > 0) & ~ol), orange, lumbar
    rec["revealed_px"] = int(rev.sum())
    La = lE

    # 4. sizes (the whole silhouette of each: the orange behind the lumbar is completed by its fix1 counterpart's extent)
    sz = {}
    for nm, new, old in (("orange_vs_rust", orange, rust_old), ("lumbar_vs_olive", lumbar, olive_old), ("white_vs_white", white, white_old)):
        bn, bo = bbox(new), bbox(old)
        sz[nm] = dict(new_bbox=bn, old_bbox=bo, width_ratio=round((bn[2] - bn[0]) / (bo[2] - bo[0]), 3),
                      height_ratio=round((bn[3] - bn[1]) / (bo[3] - bo[1]), 3), new_px=int(new.sum()), old_px=int(old.sum()))
    rec["sizes"] = sz

    # 3. the shadow: darker only, near the group, Z has no cushion shadow there
    Ye = cv2.GaussianBlur(Ecan.mean(-1), (0, 0), 2.5)
    Yz = cv2.GaussianBlur(Z.astype(np.float32).mean(-1), (0, 0), 2.5)
    r = np.clip(Ye / np.maximum(Yz, 1), 0.25, 1.0)
    r = np.minimum(1.0, r / 0.975)
    near = (creg | (dil(prod, 90) & zone)) & ~prod & (xs_ < SHADOW_X)
    inner = near | prod | ~zone
    fadeN = np.clip(cv2.distanceTransform(inner.astype(np.uint8), cv2.DIST_L2, 5) / 20.0, 0, 1)
    fadeN[creg] = 1.0
    sh_grp = np.where(near, 1.0 - (1.0 - r) * fadeN, 1.0).astype(np.float32)
    S_old = defS.astype(np.float32) / 255
    right = (xs_ >= SHADOW_X) & np.ones((h, 1), bool)
    S_new = np.where(right[..., None], S_old, np.repeat(sh_grp[..., None], 3, -1))
    # where the group's alpha is 1 the shadow under it does not show; keep it 1 there (as the cut of B and C)
    S_new = np.where((a_grp >= 0.999)[..., None], 1.0, S_new)
    rec["old_shadow_min_between"] = round(float(S_old[ZONE[1]:ZONE[3], 1780:SHADOW_X].min()), 4)

    # the layer: the group from the edit, the throw from fix1
    La_old = defL.astype(np.float32) / 255
    rgb = np.where((xs_ < SPLIT_X)[..., None], Ecan / 255, La_old[..., :3])
    a = np.where(xs_ < SPLIT_X, a_grp, La_old[..., 3])
    rgb = np.where((xs_ < SPLIT_X)[..., None], fringe_clean(rgb, a), rgb)

    # 5. colours
    soft = lambda mk: cv2.GaussianBlur(mk.astype(np.float32), (0, 0), 1.0) * (a > 0)
    cols = {}
    # the off-white is the default's own product and did not change, but the edit drew it about 14 L lighter: the whole off-white is the
    # edit's (one source, no seam between fix1 pixels and edit pixels: a mixed version showed a stepped patch where the old rust had
    # been), brought back to fix1's white by one per-channel gain in linear light, measured where both show the white
    keep_old = white & white_old & (La_old[..., 3] > 0.99)
    lin_e, lin_o = SP.lin(rgb), SP.lin(La_old[..., :3])
    ov = er(keep_old, 5)
    gain = np.median(lin_o[ov], 0) / np.maximum(np.median(lin_e[ov], 0), 1e-4)
    revealed_w = white & ~keep_old
    wreg = (white_x | (dil(white_x, 2) & ~orange_x & ~lumbar_x)) & (a > 0)
    rgb = np.where(wreg[..., None], np.clip(SP.srgb(lin_e * gain), 0, 1), rgb)
    cols["white"] = dict(how="the edit's off-white, one linear gain to fix1's", overlap_px=int(ov.sum()), revealed_px=int(revealed_w.sum()),
                         gain_linear=[round(float(v), 3) for v in gain])
    # the terracotta and the lumbar: lightness by a linear-light scale (the darks are not crushed), then hue / chroma (cushcol)
    Yof = lambda L_: ((L_ + 16) / 116) ** 3 if L_ > 8 else L_ / 903.3
    for nm, mk, mx in (("orange", orange, orange_x), ("avocado", lumbar, lumbar_x)):
        t = CC.target_lab(nm)
        tL = t[0] + off["dL"]
        med = CC.lit_median(lab(rgb), mk)
        k = Yof(tL) / max(Yof(med[0]), 1e-4)
        wv = soft(mx)[..., None]
        li = SP.lin(rgb)
        li = li * (1 + (k - 1) * wv)
        rgb = np.clip(np.where(li <= 0.0031308, li * 12.92, 1.055 * np.clip(li, 0, None) ** (1 / 2.4) - 0.055), 0, 1)
        Lg = lab(rgb)
        Lg, cols[nm] = CC.correct(Lg, mk, nm, off, soft(mx))
        cols[nm]["L_linear_scale"] = round(float(k), 3)
        cols[nm]["L_before_scale"] = round(float(med[0]), 1)
        rgb = np.where((mx | (dil(mx, 2) & ~white_x))[..., None] & (a > 0)[..., None], np.clip(cv2.cvtColor(Lg.astype(np.float32), cv2.COLOR_Lab2RGB), 0, 1), rgb)
    Lg = lab(rgb)
    wm_new = CC.lit_median(Lg, white)
    wm_old = CC.lit_median(lab(La_old[..., :3]), white_old & (La_old[..., 3] > 0.99))
    cols["white"].update(new=[round(float(v), 1) for v in wm_new], fix1=[round(float(v), 1) for v in wm_old],
                         dE00_vs_fix1=round(CC.de00(wm_new, wm_old), 2))
    wr_ = CC.lit_median(Lg, revealed_w) if revealed_w.sum() > 30 else None
    if wr_ is not None:
        cols["white"]["revealed_dE00_vs_fix1"] = round(CC.de00(wr_, wm_old), 2)
    # the card's colour-name hex, for information (not a measurement: design review b2)
    for nm, hx, mk in (("avocado", "#5E7D5A", lumbar), ("orange", None, orange)):
        if hx:
            p = CC.lab(np.array([[[int(hx[i:i + 2], 16) / 255 for i in (1, 3, 5)]]], np.float32))[0, 0]
            t = [p[0] + off["dL"], p[1] + 0.5 * off["cast_ab"][0], p[2] + 0.5 * off["cast_ab"][1]]
            cols[nm]["card_hex"] = hx
            cols[nm]["dE00_vs_card_plus_offset"] = round(CC.de00(CC.lit_median(Lg, mk), t), 2)
    rec["colours"] = cols
    # the black point (room-wheel ch. 6, fixes.py toe): the group's L* below 24 lifted linearly to start at the plate's p0.5 (14.1,
    # pasted_test plate_black_p05_L of the fix2 stack); the darkest creases of the darkened olive were at L* 7.6
    TOE_T, TOE_B = 24.0, 14.1
    Lt = lab(rgb)
    gsel = (a > 0) & (xs_ < SPLIT_X) & (Lt[..., 0] < TOE_T)
    Lt[..., 0] = np.where(gsel, TOE_B + (Lt[..., 0] / TOE_T) * (TOE_T - TOE_B), Lt[..., 0])
    rgb = np.where(gsel[..., None], np.clip(cv2.cvtColor(Lt.astype(np.float32), cv2.COLOR_Lab2RGB), 0, 1), rgb)
    rec["black_toe"] = dict(rule=f"L* < {TOE_T} mapped to {TOE_B} + L*/{TOE_T} x {TOE_T - TOE_B} (the plate p0.5), group only",
                            px=int(gsel.sum()))

    # write
    L8 = np.dstack([np.clip(np.rint(rgb * 255), 0, 255).astype(np.uint8), np.rint(np.clip(a, 0, 1) * 255).astype(np.uint8)])
    L8[L8[..., 3] == 0] = 0
    # the throw side is fix1's, byte for byte
    L8[:, SPLIT_X:] = defL[:, SPLIT_X:]
    S8 = np.rint(np.clip(S_new, 0, 1) * 255).astype(np.uint8)
    S8[:, SHADOW_X:] = defS[:, SHADOW_X:]
    os.makedirs(os.path.join(stage, "layers", "cushions"), exist_ok=True)
    os.makedirs(os.path.join(stage, "shadows", "cushions"), exist_ok=True)
    Image.fromarray(L8).save(os.path.join(stage, "layers", "cushions", "set-A-fix3.png"), optimize=True)
    Image.fromarray(S8).save(os.path.join(stage, "shadows", "cushions", "set-A-fix3.png"), optimize=True)

    # 6. RND2
    swap = [(k, (L8 if k == "cushions" else L), (S8 if k == "cushions" else S)) for k, L, S in layers]
    comp = SP.compose(base, swap, lights, skip=("framed-art",))
    full_new = SP.compose(base, swap, lights)
    reg_new = dil((L8[..., 3] > 0) | (S8 < 255).any(-1), 1)
    ch = np.abs(comp.astype(int) - pub.astype(int)).max(-1) > 0
    rec["rnd2_vs_fix2_A"] = dict(changed_px=int(ch.sum()), changed_outside_px=int((ch & ~(def_region | reg_new)).sum()))
    for nm in ("B", "C"):
        Lx = rgba8(os.path.join(mdir, "layers", "cushions", f"set-{nm}-fix1.png"))
        Sx = rgb8(os.path.join(mdir, "shadows", "cushions", f"set-{nm}-fix1.png"))
        sw = [(k, (Lx if k == "cushions" else L), (Sx if k == "cushions" else S)) for k, L, S in layers]
        cx = SP.compose(base, sw, lights, skip=("framed-art",))
        chx = np.abs(cx.astype(int) - comp.astype(int)).max(-1) > 0
        regx = reg_new | dil((Lx[..., 3] > 0) | (Sx < 255).any(-1), 1)
        rec[f"rnd2_{nm}_vs_A_fix3"] = dict(changed_px=int(chx.sum()), changed_outside_px=int((chx & ~regx).sum()))
    hide = SP.compose(base, swap, lights, skip=("cushions",))
    chh = np.abs(hide.astype(int) - full_new.astype(int)).max(-1) > 0
    rec["rnd2_hide_A_fix3"] = dict(changed_px=int(chh.sum()), changed_outside_its_region_px=int((chh & ~reg_new).sum()))
    Image.fromarray(comp).save(os.path.join(work, "stack-set-A-fix3.png"))
    Image.fromarray(full_new).save(os.path.join(work, "stack-full-A-fix3.png"))
    Image.fromarray(np.clip(np.rint(Ecan), 0, 255).astype(np.uint8)).save(os.path.join(work, "Ecan-A-fix3.png"))
    np.save(os.path.join(work, "setA-fix3-pieces.npy"), np.stack([white, orange, lumbar]))
    rec["bbox_px"] = bbox(L8[..., 3] > 0)
    rec["alpha_px"] = int((L8[..., 3] > 127).sum())
    rec["shadow_px"] = int((S8 < 255).any(-1).sum())
    rec["layer"], rec["shadow"] = "layers/cushions/set-A-fix3.png", "shadows/cushions/set-A-fix3.png"
    json.dump(rec, open(os.path.join(stage, "slot-m0med-fix3.json"), "w"), indent=1)
    print(json.dumps({k: rec[k] for k in ("registration", "tone_fit", "unchanged_share", "sizes", "rnd2_vs_fix2_A", "rnd2_B_vs_A_fix3",
                                          "rnd2_C_vs_A_fix3", "rnd2_hide_A_fix3", "old_shadow_min_between")}))
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk in ("before", "after", "dE00_before", "dE00_after", "target_in_room",
                                                                    "dE00_vs_card_plus_offset", "new", "fix1", "dE00_vs_fix1")}
                      for k, v in cols.items()}))


if __name__ == "__main__":
    main(*sys.argv[1:5])
