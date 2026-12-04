#!/usr/bin/env python3
"""fixD_planter.py (F3 the olive + the design review / M0J-L8 the pot, 0 tokens): the planter layer rebuilt.
  python3.12 -I -B fixD_planter.py <out_layer> <pot_target_L> [report.json]
 1. the scaled planter WITHOUT the refit's fill: the split's layer (the finished hero in the planter mask, its 3 px fringe, the shared
    finish) is rebuilt from hero-HJ.png exactly as split_m0j.py made it, and scaled x0.895 about the pot's floor contact (2506,1322)
    in premultiplied RGBA with the 0.45 px blur, as refit_m0j.py did. The old footprint is NOT filled: the base under it is the clean
    plate (the smudge above the crown, the leaf traces in the corner and the corner line's jog all came from that fill).
 2. the crown keyed to its leaves: in the scaled olive (grok 21, rows above the pot rim) the hero's wall between the leaves (scaled,
    so its corner line sat 12 px off the base's) is keyed out: alpha = leaf-ness from the local wall lightness (the max of L* over
    11 px, blurred) and the leaf's dark green (L* <= 12 full leaf; within 3 of the wall none), the colour decontaminated against the
    local wall colour. The wall between the leaves is then the base's, and the corner line runs straight behind the crown.
 3. the pot (rows from the rim down) keeps its alpha; its visible belly (not under the basket) is lifted toward the brief's product
    rule with a smooth gain in linear light, strongest low on the lamp side (the floor lamp's pool), the ribs' contrast kept."""
import json
import sys

import cv2
import numpy as np

sys.path.insert(0, "/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/m0j/fix1/tools")
import fixlib as F  # noqa: E402

SP = F.SP
PID = "planter-cj-cement-ribbed-belly"
S, AX, AY = 0.895, 2506.0, 1322.0
BASKET = "layers/basket/basket-zendrop-seagrass-belly-38x34.png"


def main(out_l, pot_target, rep=None):
    m = np.load(F.MASKS)
    seg = np.load(F.SEG)
    H8 = F.rgb(F.M0J + "/hero-HJ.png")
    vig, g = SP.finish_fields(F.H, F.W)
    rgb0 = SP.bake(H8, vig, g).astype(np.float32) / 255
    Mk = m["planter"]
    a0 = cv2.GaussianBlur(SP.dil(Mk, 3).astype(np.float32), (0, 0), 1.2)
    a0 = np.where(SP.dil(Mk, 1), 1.0, a0)
    a0[a0 <= 0.002] = 0
    pm = np.dstack([rgb0 * a0[..., None], a0])
    pm = cv2.GaussianBlur(pm, (0, 0), 0.45)
    M = np.float32([[S, 0, AX - S * AX], [0, S, AY - S * AY]])
    pw = cv2.warpAffine(pm, M, (F.W, F.H), flags=cv2.INTER_LINEAR, borderValue=0)
    na = pw[..., 3]
    rgb = np.where(na[..., None] > 1e-4, pw[..., :3] / np.maximum(na[..., None], 1e-4), 0)
    # check against the refit layer where it is the scaled part (na ~ 1)
    cur = F.rgba(F.M0J + f"/layers/planter/{PID}.png").astype(np.float32) / 255
    core = na > 0.995
    chk = float(np.abs(cur[..., :3][core] - rgb[core]).max() * 255)
    # 2. the crown
    olive = cv2.warpAffine(SP.dil(seg["21"], 4).astype(np.float32), M, (F.W, F.H), flags=cv2.INTER_LINEAR) > 0.5
    rim = int(round((1108 - AY) * S + AY))
    crown = olive & (np.arange(F.H)[:, None] < rim - 4)
    lab = F.lab(np.rint(np.clip(rgb, 0, 1) * 255).astype(np.uint8))
    Lw = cv2.dilate(lab[..., 0], np.ones((11, 11), np.uint8))
    Lw = cv2.GaussianBlur(Lw, (0, 0), 4.0)
    leaf_dark = np.clip((Lw - 3.0 - lab[..., 0]) / np.maximum(Lw - 3.0 - 12.0, 4.0), 0, 1)
    green = np.clip((-lab[..., 1] - 0.5) / 4.0, 0, 1) * np.clip((Lw - lab[..., 0]) / 8.0, 0, 1)
    al = np.clip(np.maximum(leaf_dark, green), 0, 1)
    al = cv2.GaussianBlur(al, (0, 0), 0.6)
    al = np.clip((al - 0.08) / 0.84, 0, 1)
    # the wall colour round the leaves (where alpha is low) for the decontamination
    wwall = ((al < 0.15) & (na > 0.5)).astype(np.float32)
    Bw = SP.nblur(rgb, wwall, 6.0)
    fg = (rgb - (1 - al[..., None]) * Bw) / np.maximum(al[..., None], 0.25)
    fg = np.clip(fg, 0, 1)
    fg = np.where(al[..., None] > 0.85, rgb, fg)
    a_new = np.where(crown, al * na, na)
    rgb_new = np.where(crown[..., None], fg, rgb)
    # soften the switch at the rim (4 px)
    # 3. the pot lift
    bas = F.rgba(F.M0J + "/" + BASKET)[..., 3].astype(np.float32) / 255
    pot = (na > 0.5) & ~olive & (np.arange(F.H)[:, None] >= rim) & (bas < 0.5)
    pot &= ~SP.dil(cv2.warpAffine(seg["21"].astype(np.float32), M, (F.W, F.H)) > 0.5, 2)
    Lpot0 = float(lab[..., 0][pot].mean())
    ys, xs = np.nonzero(pot)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    yy, xx = np.mgrid[0:F.H, 0:F.W].astype(np.float32)
    # the floor lamp's pool on the pot: a linear-light gain that peaks on the pot's upper left (the lamp is to the left and higher:
    # the tube's middle is at y ~ 920, x ~ 1990) and falls off to the lower right (Gaussian, sigma 0.75 of the pot's width), found so
    # the visible pot's mean L* meets the target; the ribs and the shading keep their ratios (a gain, not a curve)
    cx, cy = x0 + 0.15 * (x1 - x0), y0 + 0.10 * (y1 - y0)
    sg = 0.75 * (x1 - x0)
    wl = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * sg * sg))).astype(np.float32)
    lin = SP.lin(np.clip(rgb_new, 0, 1))
    k = 1.0
    for _ in range(80):
        gl = 1 + (k - 1) * wl
        t = SP.srgb(np.clip(lin * gl[..., None], 0, 1))
        Lp = float(F.lab(np.rint(np.clip(t, 0, 1) * 255).astype(np.uint8))[..., 0][pot].mean())
        if Lp >= pot_target or k > 8:
            break
        k *= 1.05
    k = round(k, 3)
    potz = cv2.GaussianBlur(SP.dil(pot, 3).astype(np.float32), (0, 0), 2.0)[..., None]
    rgb_new = rgb_new * (1 - potz) + t * potz
    o8 = np.dstack([np.rint(np.clip(rgb_new, 0, 1) * 255).astype(np.uint8), np.rint(np.clip(a_new, 0, 1) * 255).astype(np.uint8)])
    o8[o8[..., 3] == 0] = 0
    F.save(o8, out_l)
    labn = F.lab(o8[..., :3])
    info = dict(recon_vs_refit_layer_max_diff_levels=round(chk, 2), rim_y=rim, crown_px=int(crown.sum()),
                alpha_px_before=int((cur[..., 3] > 0.5).sum()), alpha_px_after=int((a_new > 0.5).sum()),
                pot_visible_px=int(pot.sum()), pot_L_mean_before=round(Lpot0, 1), pot_L_mean_after=round(float(labn[..., 0][pot].mean()), 1),
                pot_L_median_after=round(float(np.median(labn[..., 0][pot])), 1), pot_gain_peak=k)
    if rep:
        json.dump(info, open(rep, "w"), indent=1)
    print(json.dumps(info))


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else None)
