#!/usr/bin/env python3
"""fixH_vase.py (0 tokens): the vase slot after the new courtyard, and the design review's findings 4 (the jar) and 5 (589009's mouth).
  python3.12 -I -B fixH_vase.py <base.png (with the new glass)> <out_dir> <jar_lit_p95_target> [rep]
 - THE BRANCH (the same in every option, brief ch. 8): the layers carried it as a blob of the hero's window (old courtyard, white
   wall, frame) round the twigs; over the new courtyard that blob would show. It is keyed: the twigs found as thin dark lines
   (black-hat of the luma over 9 px > 5 levels), the window behind them inpainted from round them (Telea 3 px), alpha = (B - I)/(B - T)
   on the luma with T the twigs' own luma, the colour decontaminated, F = (I - (1 - a) B) / a.
 - THE JAR (default): alpha cut to the jar (grok 20) + a 1 px edge in the jar's own colour (its 3 px fringe was the hero's glass);
   its lit side (left, toward the lantern) lifted by a linear-light gain that fades to the right, to the brief's lit-side p95 >= 35,
   its mean kept in charcoal (<= 20).
 - 589009 L (the option): its body cut to the body; each row's width remapped to the profile of OUR studio still of the same SKU
   (the shoulder rounded in to the 8 cm mouth), the row resampled about its centre (the combed lines stay horizontal); no fill (the
   base under it is the new glass); the same keyed branch."""
import json
import sys

import cv2
import numpy as np

sys.path.insert(0, "/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/m0j/fix1/tools")
import fixlib as F  # noqa: E402

SP = F.SP
JAR = "vase-cj-black-matte-stoneware-jar-30-style4"
OPT = "vase-aliexpress-vintage-distressed-clay-vase-589009-l"
STILL = "/home/user/homedesign-app/assets/renders/wheel-studio/warm-modern/master/sill-vase/" + OPT + ".png"


def key_branch(L, region):
    I = L[..., :3].astype(np.float32)
    Y = I.mean(-1)
    bh = cv2.morphologyEx(Y, cv2.MORPH_BLACKHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    core = region & (bh > 22)
    core = cv2.morphologyEx(core.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(bool) | (region & (bh > 45))
    hole = SP.dil(core, 2) & region
    B = cv2.inpaint(np.clip(I, 0, 255).astype(np.uint8), hole.astype(np.uint8), 3, cv2.INPAINT_TELEA).astype(np.float32)
    BY = B.mean(-1)
    T = float(np.percentile(Y[core], 15)) if core.any() else 30.0
    a = np.clip((BY - Y) / np.maximum(BY - T, 8.0), 0, 1)
    a = np.where(hole, a, 0.0)
    a = np.where(a < 0.06, 0.0, a)
    Fc = (I - (1 - a[..., None]) * B) / np.maximum(a[..., None], 0.25)
    tw = np.median(I[core], 0) if core.any() else np.float32([40, 35, 30])
    Fc = np.where(a[..., None] < 0.25, tw, np.clip(Fc, 0, 255))
    return a, Fc, dict(twig_core_px=int(core.sum()), twig_luma_T=round(float(T), 1), alpha_px=int((a > 0.5).sum()))


def tight(L, body):
    a = np.clip(cv2.GaussianBlur(body.astype(np.float32), (0, 0), 0.6) * 1.15, 0, 1)
    a = np.where(body, 1.0, np.where(SP.dil(body, 1), a, 0.0))
    inner = cv2.erode(body.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    edge = SP.dil(body, 1) & ~inner
    fill = cv2.inpaint(L[..., :3].copy(), edge.astype(np.uint8), 2, cv2.INPAINT_TELEA).astype(np.float32)
    rgb = np.where(edge[..., None], fill, L[..., :3].astype(np.float32))
    return a, rgb


def main(base_p, out_dir, jar_target, rep=None):
    wg = F.pane_mask_aa()                      # over the glass only the object's own pixels remain; elsewhere the layer as it was
    seg = np.load(F.SEG)
    Ld = F.rgba(F.M0J + f"/layers/vase/{JAR}.png")
    Lo = F.rgba(F.M0J + f"/layers/vase/{OPT}.png")
    yy, xx = np.mgrid[0:F.H, 0:F.W]
    jar = seg["20"] & (Ld[..., 3] > 127)
    jar = cv2.morphologyEx(jar.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)
    ys, xs = np.nonzero(jar)
    mouth = ys.min()
    # the branch region: the default layer's alpha above the jar's mouth + 2, and round the branch segment, not the jar
    breg = (Ld[..., 3] > 0) & ~SP.dil(jar, 2) & ((yy < mouth + 2) | SP.dil(seg["22"], 3))
    a_br, F_br, kinfo = key_branch(Ld, breg)
    kinfo = {k_: (float(v_) if isinstance(v_, (np.floating,)) else v_) for k_, v_ in kinfo.items()}
    # the jar: tight, lifted on its lit (left) side
    a_j, rgb_j = tight(Ld, jar)
    lin = SP.lin(np.clip(rgb_j / 255, 0, 1))
    x0, x1 = xs.min(), xs.max()
    wl = np.clip((x1 - xx) / (x1 - x0), 0, 1).astype(np.float32) ** 1.5      # 1 at the left (lantern) edge, 0 at the right
    left = jar & (xx < (x0 + x1) / 2)
    lab0 = F.lab(np.clip(rgb_j, 0, 255).astype(np.uint8))
    p95_0, mean_0 = float(np.percentile(lab0[..., 0][left], 95)), float(lab0[..., 0][jar].mean())
    k = 1.0
    for _ in range(60):
        t = SP.srgb(np.clip(lin * (1 + (k - 1) * wl)[..., None], 0, 1))
        labt = F.lab(np.rint(t * 255).astype(np.uint8))
        if float(np.percentile(labt[..., 0][jar], 95)) >= jar_target or k > 4:     # the whole jar's p95 (the review's 30 -> the brief's 35)
            break
        k *= 1.04
    rgb_j = np.where(jar[..., None], t * 255, rgb_j)
    jinfo = dict(lit_side_p95_before=round(p95_0, 1), mean_before=round(mean_0, 1), gain_at_left_edge=round(k, 3),
                 lit_side_p95_after=round(float(np.percentile(labt[..., 0][left], 95)), 1), mean_after=round(float(labt[..., 0][jar].mean()), 1),
                 p95_whole_before=round(float(np.percentile(lab0[..., 0][jar], 95)), 1), p95_whole_after=round(float(np.percentile(labt[..., 0][jar], 95)), 1))

    def compose_layer(parts):
        pm = np.zeros((F.H, F.W, 3), np.float32)
        al = np.zeros((F.H, F.W), np.float32)
        for rgb_, a_ in parts:              # first = bottom
            pm = rgb_ * a_[..., None] + pm * (1 - a_[..., None])
            al = a_ + al * (1 - a_)
        rgb = np.where(al[..., None] > 1e-4, pm / np.maximum(al[..., None], 1e-4), 0)
        o = np.dstack([np.clip(np.rint(rgb), 0, 255).astype(np.uint8), np.clip(np.rint(al * 255), 0, 255).astype(np.uint8)])
        o[o[..., 3] == 0] = 0
        return o
    def glass_mix(Lold, parts_rgb, parts_a):
        """alpha = old alpha off the glass, the keyed/tight parts on it (by the anti-aliased pane weight)"""
        pm = np.zeros((F.H, F.W, 3), np.float32)
        al = np.zeros((F.H, F.W), np.float32)
        for rgb_, a_ in zip(parts_rgb, parts_a):
            pm = rgb_ * a_[..., None] + pm * (1 - a_[..., None])
            al = a_ + al * (1 - a_)
        ao = Lold[..., 3].astype(np.float32) / 255
        po = Lold[..., :3].astype(np.float32) * ao[..., None]
        PM = po * (1 - wg[..., None]) + pm * wg[..., None]
        AL = ao * (1 - wg) + al * wg
        rgb = np.where(AL[..., None] > 1e-4, PM / np.maximum(AL[..., None], 1e-4), 0)
        o = np.dstack([np.clip(np.rint(rgb), 0, 255).astype(np.uint8), np.clip(np.rint(AL * 255), 0, 255).astype(np.uint8)])
        o[o[..., 3] == 0] = 0
        return o
    LD = glass_mix(Ld, [rgb_j, F_br], [a_j, a_br])
    # the option 589009: its body (cream: L* > 25 and b* > 2.5, below the default's mouth - 8), rows remapped to the still's profile
    labo = F.lab(Lo[..., :3])
    ob = (Lo[..., 3] > 127) & (labo[..., 0] > 25) & (labo[..., 2] > 2.5) & (yy > mouth - 8) & ~SP.dil(seg["22"], 1)
    ob = cv2.morphologyEx(ob.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(ob)
    ob = lb == (1 + int(np.argmax(st[1:, 4])))
    cs, _ = cv2.findContours(ob.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    obf = np.zeros((F.H, F.W), np.uint8)
    cv2.drawContours(obf, cs, -1, 1, -1)
    ob = obf.astype(bool)
    oys = np.nonzero(ob.any(1))[0]
    ot, obm = oys.min(), oys.max()
    S = F.rgba(STILL)
    labs = F.lab(S[..., :3])
    sa = (labs[..., 2] > 9.5) & (labs[..., 0] < 95)          # the cream vase against the cream sweep: by its warmer b*
    sa = cv2.morphologyEx(sa.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n_, lb_, st2, _ = cv2.connectedComponentsWithStats(sa)
    sa = lb_ == (1 + int(np.argmax(st2[1:, 4])))
    cs_, _ = cv2.findContours(sa.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    saf = np.zeros(sa.shape, np.uint8)
    cv2.drawContours(saf, cs_, -1, 1, -1)
    sa = saf.astype(bool)
    sys_ = np.nonzero(sa.any(1))[0]
    st_, sb_ = sys_.min(), sys_.max()
    sw = np.array([sa[y].sum() for y in range(st_, sb_ + 1)], np.float32)
    sw_max = sw.max()
    ow = np.array([ob[y].sum() for y in range(ot, obm + 1)], np.float32)
    ow_max = ow.max()
    Lo_f = Lo.astype(np.float32)
    REMAP = int(__import__("os").environ.get("VASE_REMAP", "1"))
    # smooth edges: each row's left/right edge of the body, smoothed over 9 rows (the mask's rows are ragged)
    rows_ = np.arange(ot, obm + 1)
    xl = np.array([np.nonzero(ob[y])[0].min() if ob[y].any() else np.nan for y in rows_], np.float32)
    xr = np.array([np.nonzero(ob[y])[0].max() + 1 if ob[y].any() else np.nan for y in rows_], np.float32)
    sm = lambda v: np.convolve(np.pad(v, 4, mode="edge"), np.ones(9) / 9, mode="valid")
    xl, xr = sm(xl), sm(xr)
    cc, wo = (xl + xr) / 2, xr - xl
    ow_max = float(wo.max())
    sws = np.convolve(np.pad(sw, 6, mode="edge"), np.ones(13) / 13, mode="valid")
    newL = np.zeros_like(Lo_f)
    a_o = np.zeros((F.H, F.W), np.float32)
    prof = []
    for i, y in enumerate(rows_):
        tnorm = i / max(obm - ot, 1)
        w_t = float(np.interp(tnorm, np.linspace(0, 1, len(sws)), sws)) / float(sws.max()) * ow_max
        w_new = min(wo[i], w_t) if (REMAP and tnorm < 0.45) else wo[i]
        sc = w_new / wo[i]
        xn = np.arange(int(np.floor(cc[i] - w_new / 2)) - 1, int(np.ceil(cc[i] + w_new / 2)) + 1)
        src = cc[i] + (xn - cc[i]) / sc
        for ch in range(3):
            newL[y, xn, ch] = np.interp(src, np.arange(F.W), Lo_f[y, :, ch])
        a_o[y, xn] = np.clip(0.5 + (w_new / 2 - np.abs(xn - cc[i])), 0, 1)       # analytic anti-aliased edge
        prof.append([int(y), round(float(wo[i]), 1), round(float(w_new), 1)])
    # the edge pixels' colour: from 2 px inside (not the old background)
    inner = a_o > 0.99
    edge_px = (a_o > 0) & ~inner
    fillo = cv2.inpaint(np.clip(newL[..., :3], 0, 255).astype(np.uint8), edge_px.astype(np.uint8), 2, cv2.INPAINT_TELEA).astype(np.float32)
    rgb_o = np.where(edge_px[..., None], fillo, newL[..., :3])
    if not REMAP:          # the remap did not hold at x2 (ragged sides, a flat top): the body as the option layer has it, cut tight
        obs = cv2.GaussianBlur(ob.astype(np.float32), (0, 0), 1.6) > 0.5      # the colour mask's notches smoothed
        a_o, rgb_o = tight(Lo, obs)
        prof = [[int(y), round(float(wo[i]), 1), round(float(wo[i]), 1)] for i, y in enumerate(rows_)]
    newm = a_o > 0
    # off the glass the option keeps its layer (the ledge, the jamb, the curtain behind it are unchanged); its remapped body goes over
    Lo_off = Lo.copy()
    LO = glass_mix(Lo_off, [rgb_o, F_br], [a_o, a_br])
    # the remapped body also over the non-glass part of its own old footprint (the narrower shoulder shows the base there)
    ob_old = ob
    nb = (a_o > 0) | ob_old
    LO2 = LO.astype(np.float32)
    pmb = rgb_o * a_o[..., None]
    keep = ob_old & (wg < 0.5)
    LO2[..., :3] = np.where(keep[..., None], np.where(a_o[..., None] > 1e-4, rgb_o, LO2[..., :3]), LO2[..., :3])
    LO2[..., 3] = np.where(keep, a_o * 255, LO2[..., 3])
    LO = np.clip(np.rint(LO2), 0, 255).astype(np.uint8)
    LO[LO[..., 3] == 0] = 0
    F.save(LD, f"{out_dir}/vase-default-L.png")
    F.save(LO, f"{out_dir}/vase-589009-L.png")
    # mouth/body ratios after (the top 8 % rows vs the widest row)
    top_rows = [p for p in prof if 0.02 * (obm - ot) <= (p[0] - ot) <= 0.08 * (obm - ot)]
    oinfo = dict(rows=len(prof), body_rows=[int(ot), int(obm)], widest_px=round(float(ow_max), 1),
                 mouth_ratio_before=round(float(np.mean([p[1] for p in top_rows])) / ow_max, 3),
                 mouth_ratio_after=round(float(np.mean([p[2] for p in top_rows])) / ow_max, 3),
                 still_mouth_ratio=round(float(sws[int(0.02 * len(sws)):max(3, int(0.08 * len(sws)))].mean() / sws.max()), 3), remapped=bool(REMAP))
    info = dict(branch=kinfo, jar=jinfo, option=oinfo)
    if rep:
        json.dump(dict(info, profile=prof), open(rep, "w"), indent=1, default=float)
    print(json.dumps(info, default=float))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4] if len(sys.argv) > 4 else None)
