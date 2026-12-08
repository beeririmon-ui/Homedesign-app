#!/usr/bin/env python3
"""fix1_prep_dj.py: fix round 1 of D1-J / D2-J, the hero-side part (render-agent, 2026-12-08). 0 tokens. QA qa-dj-2026-12-05.json and
the design review japandi-dj-design-review-2026-12-05.md. The heroes (and the D2 plate for the niche) are graded HERE, before the
split, so every layer, shadow and light cut from them carries the fix (the M0-J prep_m0j.py way). New files only (-fix1):
  D2-J  B1  the stone block: hue and chroma to the SKU's yellow stone (C* 28 -> 12, h 62 -> 70), pores and L kept
        B1  its up-light: the excess over the wall above the block at most 60 % of the down cone's peak, gone 1.5 block heights up
        B6  the three mugs: a cone (1.0 at the rim -> 0.67 at the foot about each body's axis) and x0.89 high about the base
        M2  the niche interior (seg 39, products and LED lines left out), hero AND plate: smoked oak (C* x0.62, h -> 62, L above 42 compressed)
        M5  the grey towel 10+ L* below the natural one, neutral-warm (a* +2, b* +1); the towel masks trimmed to the linen (L* > 28)
  D1-J  M1  the fixed furniture to lit light oak (C* x1.3, h +7, L +3) and the lanterns' pool on the table top and the runner
        M4  the rug stand-ins warm: b* +4.5 / +2.0, never below 0.5
        B1  the up-light above the (projected) block tamed as in D2-J
  D1-J's three vase states (s7, v2, v3) get the same D1 grading (deterministic, position and masks only).
  python3.12 -I -B fix1_prep_dj.py <scratch dj folder> <repo dj folder>"""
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

dil = MK.dil


def tolab(a8):
    l = cv2.cvtColor(a8, cv2.COLOR_RGB2Lab).astype(np.float32)
    l[..., 0] *= 100 / 255
    l[..., 1:] -= 128
    return l


def torgb(l):
    q = l.copy()
    q[..., 0] *= 255 / 100
    q[..., 1:] += 128
    return cv2.cvtColor(np.clip(q, 0, 255).astype(np.uint8), cv2.COLOR_Lab2RGB)


def recolour(a8, m, cscale=1.0, hshift=0.0, lshift=0.0, w=None, hto=None, cmax=None):
    """Lab edit inside mask m (soft weight w): chroma x cscale (or capped), hue + hshift (or pulled to hto), L + lshift"""
    l = tolab(a8)
    a, b = l[..., 1], l[..., 2]
    Cc, h = np.hypot(a, b), np.arctan2(b, a)
    Cn = Cc * cscale
    if cmax is not None:
        Cn = np.minimum(Cn, cmax)
    hn = h + np.radians(hshift) if hto is None else h + 0.75 * (np.radians(hto) - h)
    n = l.copy()
    n[..., 0] = l[..., 0] + lshift
    n[..., 1], n[..., 2] = Cn * np.cos(hn), Cn * np.sin(hn)
    ww = m.astype(np.float32) if w is None else w * m
    o = l * (1 - ww[..., None]) + n * ww[..., None]
    return torgb(o)


def nblur(img, w, sigma):
    num = cv2.GaussianBlur(img * w[..., None], (0, 0), sigma)
    den = cv2.GaussianBlur(w, (0, 0), sigma)
    return num / np.maximum(den[..., None], 1e-4), den


def tame_uplight(a8, box, avoid):
    """the up wash above a wall block: excess over the wall interpolated from the sides, capped at 60 % of the down cone's peak
    and faded to 0 at 1.5 block heights above the top"""
    x0, y0, x1, y1 = box
    bh = y1 - y0
    H = a8.astype(np.float32)
    zone = np.zeros(a8.shape[:2], bool)
    zx0, zx1 = max(x0 - 70, 0), x1 + 70
    zone[0:y0 + 2, zx0:zx1] = True
    w = (~zone & ~avoid).astype(np.float32)
    w[:, :max(zx0 - 120, 0)] = 0
    w[:, zx1 + 120:] = 0
    W0, _ = nblur(H, w, 30.0)
    E = np.clip(H - W0, 0, None).mean(-1)
    down = E[y1 + 4:y1 + 50, x0:x1].max() if y1 + 50 < H.shape[0] else E.max()
    up = E[max(y0 - int(1.5 * bh), 0):y0 - 2, x0:x1].max() + 1e-3
    g = min(1.0, 0.6 * down / up)
    yy = np.arange(H.shape[0], dtype=np.float32)[:, None]
    t = np.clip((y0 - yy) / (1.5 * bh), 0, 1)
    f = g * (1 - t * t * (3 - 2 * t))
    f = np.where(yy < y0 - 1, f, 1.0)
    out = H.copy()
    zf = cv2.GaussianBlur(zone.astype(np.float32), (0, 0), 8)[..., None]
    excess = np.clip(H - W0, 0, None)
    tamed = H - excess * (1 - f)[..., None]
    out = out * (1 - zf) + tamed * zf
    out[avoid] = H[avoid]
    return np.clip(np.rint(out), 0, 255).astype(np.uint8), dict(box=list(map(int, box)), up_over_down=round(float(up / max(down, 1e-3)), 2), cap=round(g, 3))


def project(cam, X):
    f, r, ku, kv = C.basis(C.CAMS[cam])
    c = np.float32(C.CAMS[cam]["loc"])
    d = np.float32(X) - c
    z = d @ f
    u = C.CAMS[cam]["u0"] + ku * (d @ r) / z
    v = C.CAMS[cam]["v0"] - kv * d[2] / z
    return u * 2720, v * 1530


def d1_grade(a8, M, lamp_box, rec):
    ff = M["fixed-furniture"]
    a8 = recolour(a8, ff, cscale=1.3, hshift=7.0, lshift=3.0)
    # the pool: an elliptical gain centred under the gap between the lanterns on the table top (4.57, 1.62, 0.753)
    cx, cy = project("D1-J", (4.57, 1.62, 0.753))
    ex, ey = project("D1-J", (4.57 + 0.6, 1.62, 0.753))
    fx, fy = project("D1-J", (4.57, 1.62 + 0.45, 0.753))
    yy, xx = np.mgrid[0:a8.shape[0], 0:a8.shape[1]].astype(np.float32)
    u = np.float32([ex - cx, ey - cy])
    vv = np.float32([fx - cx, fy - cy])
    A = np.linalg.inv(np.stack([u, vv], 1))
    p = np.stack([xx - cx, yy - cy], -1) @ A.T
    g = np.exp(-0.5 * (p[..., 0] ** 2 + p[..., 1] ** 2) / 0.55 ** 2)
    top = ff & (yy > cy - 260) & (yy < cy + 200)
    l = tolab(a8)
    l[..., 0] += 12.0 * g * top + 0.15 * l[..., 0] * g * M["table-runner"]
    a8 = torgb(l)
    for k, db in (("dining-rug", 4.5), ("kitchen-runner", 2.0)):
        l = tolab(a8)
        m = M[k]
        l[..., 2] = np.where(m, np.maximum(l[..., 2] + db, 0.5), l[..., 2])
        l[..., 1] = np.where(m, l[..., 1] + 0.8, l[..., 1])
        a8 = torgb(l)
    avoid = np.any([M[k] for k in M if k not in ("kitchen-sconce",)], 0) | dil(M["kitchen-sconce"], 2)
    a8, r = tame_uplight(a8, lamp_box, avoid)
    rec["d1_pool_centre_px"] = [round(float(cx), 1), round(float(cy), 1)]
    rec["d1_uplight"] = r
    return a8


def main(work, repo):
    ret, sp = os.path.join(work, "ret"), os.path.join(work, "split")
    rec = {}
    M1 = dict(np.load(os.path.join(sp, "masks-d1.npz")))
    M2 = dict(np.load(os.path.join(sp, "masks-d2.npz")))
    s2 = dict(np.load(os.path.join(work, "seg", "d2", "seg.npz")))
    # ---- D2-J
    H2 = np.asarray(Image.open(os.path.join(ret, "hd2j-s5.png")).convert("RGB")).copy()
    P2 = np.asarray(Image.open(os.path.join(ret, "pd2j-r1-fix.png")).convert("RGB")).copy()
    e3d = json.load(open(os.path.join(ret, "e3d-input.json")))
    X0, Y0, X1, Y1 = e3d["placed"]
    blk = np.zeros(H2.shape[:2], bool)
    blk[Y0:Y1, X0:X1] = True
    blk &= tolab(H2)[..., 0] > 30
    H2 = recolour(H2, dil(blk, 1), cscale=12.0 / 28.0, hshift=8.0)
    avoid2 = np.any([M2[k] for k in M2], 0)
    H2, rec["d2_uplight"] = tame_uplight(H2, (X0, Y0, X1, Y1), avoid2 & ~dil(blk, 6) | dil(blk, 2))
    # the niche: smoked oak (hero and plate alike), the products and the LED lines left out
    niche = s2["i39"] & ~dil(M2["mug-set"] | M2["tableware-set"], 2)
    for nm in ("H2", "P2"):
        a8 = H2 if nm == "H2" else P2
        L = tolab(a8)[..., 0]
        w = 1 - np.clip((L - 72) / 14, 0, 1)
        a8 = recolour(a8, niche, cscale=0.62, hto=62.0, w=w)
        l = tolab(a8)
        Ln = np.where(l[..., 0] > 42, 42 + (l[..., 0] - 42) * 0.55, l[..., 0])
        l[..., 0] = np.where(niche, l[..., 0] * (1 - w) + Ln * w, l[..., 0])
        a8 = torgb(l)
        if nm == "H2":
            H2 = a8
        else:
            P2 = a8
    # the grey towel: 10+ L* under the natural one, neutral-warm
    nat, grey = s2["i50"], s2["i49"]
    l = tolab(H2)
    Ln, Lg = np.median(l[..., 0][nat & (l[..., 0] > 28)]), np.median(l[..., 0][grey & (l[..., 0] > 28)])
    k = min(1.0, (Ln - 12) / max(Lg, 1))
    gm = grey & ~nat
    l[..., 0] = np.where(gm, l[..., 0] * k, l[..., 0])
    l[..., 1] = np.where(gm, l[..., 1] * 0.4 + 2 * 0.6, l[..., 1])
    l[..., 2] = np.where(gm, l[..., 2] * 0.3 + 1 * 0.7, l[..., 2])
    H2 = torgb(l)
    rec["towels_L_median_before"] = [round(float(Ln), 1), round(float(Lg), 1)]
    L = tolab(H2)[..., 0]
    tw = (M2["tea-towel"] & (L > 28)).astype(np.uint8)
    cn, _ = cv2.findContours(tw, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    tw = np.zeros_like(tw)
    cv2.drawContours(tw, [c for c in cn if cv2.contourArea(c) > 40], -1, 1, -1)
    M2["tea-towel"] = tw.astype(bool)
    # the mugs: a cone, x0.89 high about the base
    newm, vac = np.zeros(H2.shape[:2], bool), np.zeros(H2.shape[:2], bool)
    out = H2.copy()
    for i in (44, 45, 46):
        m = s2[f"i{i:02d}"]
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        rim = np.nonzero(m[y0:y0 + 5].any(0))[0]
        cx = (rim.min() + rim.max()) / 2 + 0.0
        h = y1 - y0
        nh = 0.89 * h
        yy, xx = np.mgrid[0:H2.shape[0], 0:H2.shape[1]].astype(np.float32)
        t = np.clip((yy - (y1 - nh)) / nh, 0, 1)
        s = 1 - 0.33 * t
        sy = y1 - (y1 - yy) / 0.89
        sx = cx + (xx - cx) / s
        box = (yy >= y0 - 4) & (yy < y1 + 2) & (xx >= x0 - 4) & (xx < x1 + 4)
        mx, my = np.where(box, sx, xx).astype(np.float32), np.where(box, sy, yy).astype(np.float32)
        wm = cv2.remap(m.astype(np.float32), mx, my, cv2.INTER_LINEAR) > 0.5
        wimg = cv2.remap(H2, mx, my, cv2.INTER_LINEAR)
        wm &= box
        out[wm] = wimg[wm]
        newm |= wm
        vac |= m & ~wm
        rec[f"mug_{i}"] = dict(old=[int(x0), int(y0), int(x1), int(y1)], height_px=[int(h), round(nh, 1)], axis_x=round(cx, 1))
    H2 = out
    M2["mug-set"] = newm
    Image.fromarray(H2).save(os.path.join(ret, "hd2j-fix1.png"))
    Image.fromarray(P2).save(os.path.join(ret, "pd2j-fix1.png"))
    np.save(os.path.join(sp, "d2-vacated-fix1.npy"), vac)
    np.savez_compressed(os.path.join(sp, "masks-d2-fix1.npz"), **M2)
    # ---- D1-J (the three vase states alike)
    L1 = np.asarray(Image.open(os.path.join(repo, "layers", "D1", "kitchen-sconce", "wall-sconce-aliexpress-wabi-sabi-natural-stone-430468.png")))[..., 3]
    ys, xs = np.nonzero(L1 > 127)
    lamp1 = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    M1l = dict(M1)
    M1l["kitchen-sconce"] = L1 > 127
    for src, dst in (("hd1j-s7.png", "hd1j-fix1.png"), ("hd1j-v2.png", "hd1j-v2-fix1.png"), ("hd1j-v3.png", "hd1j-v3-fix1.png")):
        a8 = np.asarray(Image.open(os.path.join(ret, src)).convert("RGB")).copy()
        Image.fromarray(d1_grade(a8, M1l, lamp1, rec)).save(os.path.join(ret, dst))
    json.dump(rec, open(os.path.join(sp, "fix1-prep.json"), "w"), indent=1, default=float)
    print(json.dumps(rec, default=float))


if __name__ == "__main__":
    main(*sys.argv[1:3])
