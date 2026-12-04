#!/usr/bin/env python3
"""fixB_pendant.py (F3 + F4, 0 tokens): the pendant layer rebuilt from its own pixels.
  python3.12 -I -B fixB_pendant.py <base.png (the cleaned base)> <out_layer.png> <rho> [<report.json>]
 - the SHADE: the refit's scaled shade (refit-m0j.json: x0.905 about the cord point 436,671) with its alpha cut back to the scaled
   silhouette (the hero's shade segment, scaled the same way) plus a 1 px anti-aliased edge: the 7-10 px inpainted ring the refit left
   round it (and the mullion it cut) is gone; the base under it is clean now (fixA_base.py).
 - the CORD: the layer's own cord pixels above the shade, unchanged.
 - the REFLECTION (F4): no longer the hero's glass pixels (the stone wall and sky of the old courtyard with a bright lantern in them,
   L* median 59). It is the layer's own shade, mirrored and fitted into the old reflection's ellipse (its place and size were right:
   192 px against 196 geometric), blurred 1.5 px, laid over the glass as a faint additive glow: alpha = rho x the mirrored shade's
   relative brightness, with a 3 px soft edge. rho is chosen so the light the reflection adds over the clean glass (linear) is 35-45 %
   of what the old one added (the coordinator's decision, the Bible's 'faint reflection')."""
import json
import sys

import cv2
import numpy as np

sys.path.insert(0, "/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/m0j/fix1/tools")
import fixlib as F  # noqa: E402

SP = F.SP
LAYER = "layers/pendant/ceiling-light-aliexpress-flat-oval-paper-lantern-shade-40.png"
S, AX, AY = 0.905, 436.0, 671.0


def build(base_p, rho):
    L = F.rgba(F.M0J + "/" + LAYER).astype(np.float32) / 255
    seg = np.load(F.SEG)
    m = np.load(F.MASKS)
    shade0 = (m["pendant"] & SP.dil(seg["9"], 3)).astype(np.float32)
    M = np.float32([[S, 0, AX - S * AX], [0, S, AY - S * AY]])
    sh = cv2.warpAffine(shade0, M, (F.W, F.H), flags=cv2.INTER_LINEAR)
    shade = sh > 0.5
    a_sh = np.clip(cv2.GaussianBlur(sh, (0, 0), 0.6) * 1.15, 0, 1)
    a_sh = np.where(shade, 1.0, np.where(SP.dil(shade, 1), a_sh, 0.0))
    # its colour: the layer's own; the 1 px edge takes the nearest inner shade pixel (no old-sky fringe)
    inner = cv2.erode(shade.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    rgbL = L[..., :3].copy()
    edge = SP.dil(shade, 1) & ~inner
    src = (rgbL * 255).astype(np.uint8)
    rgb_fill = cv2.inpaint(src, edge.astype(np.uint8), 2, cv2.INPAINT_TELEA).astype(np.float32) / 255
    rgb_sh = np.where(edge[..., None], 0.5 * rgbL + 0.5 * rgb_fill, rgbL)
    # the cord
    top = int(np.nonzero(shade)[0].min())
    cord = np.zeros((F.H, F.W), bool)
    cord[: top + 4, 420:456] = True
    cord &= L[..., 3] > 0
    a_cd = np.where(cord & ~SP.dil(shade, 1), L[..., 3], 0.0)
    # the reflection
    gh = m["ghost"]
    ys, xs = np.nonzero(gh)
    gx0, gy0, gx1, gy1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    ys2, xs2 = np.nonzero(shade)
    sx0, sy0, sx1, sy1 = xs2.min(), ys2.min(), xs2.max() + 1, ys2.max() + 1
    crop = (L[sy0:sy1, sx0:sx1, :3] * shade[sy0:sy1, sx0:sx1, None])[:, ::-1]
    cm = shade[sy0:sy1, sx0:sx1, None][:, ::-1].astype(np.float32)
    # the ghost's own ellipse (moments) gives the box; its top 'knob' (the old top ring) is ignored
    cs, _ = cv2.findContours(gh.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    (ecx, ecy), (ew, eh), ang = cv2.fitEllipse(max(cs, key=cv2.contourArea))
    ew, eh = max(ew, eh), min(ew, eh)
    rw, rh = int(round(ew)), int(round(eh))
    rc = cv2.resize(crop, (rw, rh), interpolation=cv2.INTER_AREA)
    rmk = cv2.resize(cm[..., 0], (rw, rh), interpolation=cv2.INTER_AREA)
    canvas = np.zeros((F.H, F.W, 3), np.float32)
    cmask = np.zeros((F.H, F.W), np.float32)
    x0, y0 = int(round(ecx - rw / 2)), int(round(ecy - rh / 2))
    canvas[y0:y0 + rh, x0:x0 + rw] = rc
    cmask[y0:y0 + rh, x0:x0 + rw] = rmk
    canvas = cv2.GaussianBlur(canvas, (0, 0), 1.0)
    cmask = cv2.GaussianBlur(cmask, (0, 0), 7.0)
    Y = canvas @ np.float32([0.2126, 0.7152, 0.0722])
    lo = cv2.GaussianBlur(Y, (0, 0), 6.0)
    rib = (Y - lo) / max(float(np.percentile(lo[cmask > 0.5], 90)), 1e-3)
    # a lantern, not a disc: a glow that falls off to the rim (elliptical radius), and the ribs of the mirrored shade x2.5
    yy, xx = np.mgrid[0:F.H, 0:F.W].astype(np.float32)
    rr = np.hypot((xx - ecx) / (rw / 2), (yy - ecy) / (rh / 2))
    glow = 0.12 + 0.88 * np.clip(1 - rr ** 2, 0, 1) ** 1.3          # the rim fades out: no disc edge
    a_rf = np.clip(rho * glow * (1 + 2.5 * rib) * np.clip(cmask * 1.05, 0, 1), 0, 1)
    a_rf[rr > 1.35] = 0
    rgb_rf = np.where(cmask[..., None] > 1e-3, canvas / np.maximum(cmask[..., None], 1e-3), 0)
    # union (disjoint)
    a = np.maximum.reduce([a_sh, a_cd, a_rf])
    rgb = np.where((a_sh > 0)[..., None], rgb_sh, np.where((a_cd > 0)[..., None], L[..., :3], rgb_rf))
    out = np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)])
    o8 = np.rint(out * 255).astype(np.uint8)
    o8[o8[..., 3] == 0] = 0
    info = dict(shade_bbox=[int(sx0), int(sy0), int(sx1), int(sy1)], shade_px=int(shade.sum()), reflection_box=[x0, y0, x0 + rw, y0 + rh],
                reflection_ellipse=[round(ecx, 1), round(ecy, 1), round(ew, 1), round(eh, 1)], rho=rho)
    return o8, info, gh


def strength(base, layer8, gh):
    """the light the reflection adds over the glass under it (linear Y, inside the old ghost), and its L*"""
    b = base.astype(np.float32) / 255
    a = layer8[..., 3:4].astype(np.float32) / 255
    c = b * (1 - a) + layer8[..., :3].astype(np.float32) / 255 * a
    lin = lambda x: SP.lin(x) @ np.float32([0.2126, 0.7152, 0.0722])
    ex = (lin(c) - lin(b))[gh]
    Lc = F.lab(np.rint(c * 255).astype(np.uint8))[..., 0][gh]
    Lb = F.lab(base)[..., 0][gh]
    return dict(excess_mean=float(ex.mean()), L_med=float(np.median(Lc)), L_p95=float(np.percentile(Lc, 95)), L_max=float(Lc.max()),
                L_glass_med=float(np.median(Lb)), dL_med=float(np.median(Lc - Lb)))


if __name__ == "__main__":
    base_p, out_p, rho = sys.argv[1], sys.argv[2], float(sys.argv[3])
    base = F.rgb(base_p)
    old = F.rgba(F.M0J + "/" + LAYER)
    m = np.load(F.MASKS)
    o8, info, gh = build(base_p, rho)
    s_old = strength(base, old, gh)
    s_new = strength(base, o8, gh)
    info.update(old=s_old, new=s_new, ratio=round(s_new["excess_mean"] / s_old["excess_mean"], 3))
    F.save(o8, out_p)
    if len(sys.argv) > 4:
        json.dump(info, open(sys.argv[4], "w"), indent=1)
    print(json.dumps(info))
