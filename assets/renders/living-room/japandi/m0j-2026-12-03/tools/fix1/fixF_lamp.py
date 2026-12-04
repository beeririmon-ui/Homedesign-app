#!/usr/bin/env python3
"""fixF_lamp.py (F1, after one text-only nano edit): the floor lamp layer and shadow cut from the edit. 0 tokens.
  python3.12 -I -B fixF_lamp.py <edit.jpg> <crop x0,y0,x1,y1> <out_layer> <out_shadow> <out_dir> [<base.png>]
As basket_m0j.py: the edit registered to the crop (SIFT + RANSAC affine) and tone-fitted per channel on the pixels it left alone;
the lamp by its parts, in a zone round the old lamp: the shade (bright, L* > 70), the walnut legs and the cord (darker than the
lamp-less frame by dE76 > 9 and L* < 40, thin), closed and filled per part; the layer = the lamp (1 px edge) OVER the old lamp's
footprint filled from the edit (the edit painted the wall, its glow and the platform where the old tripod was); the shadow = the
edit's luma over the frame without the lamp, darkening only, on the platform (below the shade), within 90 px of the lamp."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, "/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/m0j/fix1/tools")
import fixlib as F  # noqa: E402

SP = F.SP
PID = "floor-lamp-aliexpress-wenyun-walnut-tripod-tube-415208"


def register(E, C):
    ch, cw = C.shape[:2]
    s = 2.0
    Cb = cv2.resize(C, (int(cw * s), int(ch * s)), interpolation=cv2.INTER_CUBIC)
    sift = cv2.SIFT_create(12000)
    g = lambda a: cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    k1, d1 = sift.detectAndCompute(g(E), None)
    k2, d2 = sift.detectAndCompute(g(Cb), None)
    mt = cv2.BFMatcher().knnMatch(d1, d2, k=2)
    good = [a for a, b in mt if a.distance < 0.7 * b.distance]
    src = np.float32([k1[a.queryIdx].pt for a in good])
    dst = np.float32([k2[a.trainIdx].pt for a in good])
    A, inl = cv2.estimateAffine2D(src, dst, ransacReprojThreshold=2.0, maxIters=5000)
    res = float(np.median(np.linalg.norm((src @ A[:, :2].T + A[:, 2]) - dst, axis=1)[inl.ravel() > 0]))
    Ew = cv2.warpAffine(E, A / s, (cw, ch), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    return Ew, dict(matches=len(good), inliers=int(inl.sum()), residual_px_at_x2=round(res, 3))


LEG_TOP = (879, 958)          # the edit's leg tops -> the SKU's (00.jpg: the legs' tops at 60.4 % of the lamp's height, 0.604 x 576 px)
LEGS = [((1929, 1944), 1937, +14, -14), ((2039, 2054), 2047, -14, +14)]   # columns, the shade's edge, offsets to clean shade / wall


def shorten_legs(Ef):
    """the edit's walnut legs climb the shade to 59 % of its height (the SKU: 41 %): the top 79 px of each outer leg are replaced by
    the shade (or the wall) beside them, row by row (real texture), matched to the column's own edge profile (the ratio of the
    column to its source over the 17 clean rows above the leg), and the leg's top end (2 rows) is moved down to the new top."""
    ya, yb = LEG_TOP
    out = Ef.copy()
    for (xa, xb), edge, d_shade, d_wall in LEGS:
        for x in range(xa, xb + 1):
            src = x + (d_shade if (x >= edge if d_shade > 0 else x <= edge) else d_wall)
            ref = slice(ya - 19, ya - 2)
            ratio = Ef[ref, x].mean(0) / np.maximum(Ef[ref, src].mean(0), 1.0)
            out[ya:yb, x] = np.clip(Ef[ya:yb, src] * ratio, 0, 255)
        out[yb:yb + 2, xa:xb + 1] = Ef[ya:ya + 2, xa:xb + 1]
    return out, dict(rows=[ya, yb], legs=[[a, b] for (a, b), *_ in LEGS])


def main(edit_p, crop, out_l, out_s, out_dir, base_p=None):
    os.makedirs(out_dir, exist_ok=True)
    man = F.manifest()
    base, lay, li = F.load_stack(man)
    if base_p:
        base = F.rgb(base_p)
    full = SP.compose(base, lay, li, skip=("framed-art",))
    nol = SP.compose(base, lay, li, skip=("framed-art", "floor-lamp"))
    x0, y0, x1, y1 = map(int, crop.split(","))
    C = full[y0:y1, x0:x1]
    E = F.rgb(edit_p)
    Ew, reg = register(E, C)
    old = next(L for k, L, S_ in lay if k == "floor-lamp")
    olds = next(S_ for k, L, S_ in lay if k == "floor-lamp")
    oa = old[..., 3] > 0
    ys, xs = np.nonzero(oa)
    zx0, zy0, zx1, zy1 = xs.min() - 40, ys.min() - 20, xs.max() + 40, ys.max() + 25
    zone = np.zeros((F.H, F.W), bool)
    zone[zy0:zy1, zx0:zx1] = True
    zc = zone[y0:y1, x0:x1]
    Cf = C.astype(np.float32)
    same = (np.abs(cv2.GaussianBlur(Ew, (0, 0), 2) - cv2.GaussianBlur(Cf, (0, 0), 2)).mean(-1) < 8) & ~zc
    fit = []
    for i in range(3):
        p = np.polyfit(Ew[..., i][same], Cf[..., i][same], 1)
        Ew[..., i] = np.clip(Ew[..., i] * p[0] + p[1], 0, 255)
        fit.append([round(float(p[0]), 4), round(float(p[1]), 2)])
    reg.update(tone_fit=fit, unchanged_share=round(float(same.sum() / (~zc).sum()), 3))
    Ef = full.astype(np.float32).copy()
    Ef[y0:y1, x0:x1] = Ew
    Ef, short = shorten_legs(Ef)
    reg["legs_shortened"] = short
    labE = F.lab(np.clip(Ef, 0, 255).astype(np.uint8))
    labN = F.lab(nol)
    dE = np.linalg.norm(cv2.GaussianBlur(labE, (0, 0), 0.8) - cv2.GaussianBlur(labN, (0, 0), 0.8), axis=-1)
    # the shade: bright, a big component in the zone
    sh = zone & (labE[..., 0] > 70)
    sh = cv2.morphologyEx(sh.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(sh)
    k = 1 + int(np.argmax(st[1:, 4]))
    shade = (lb == k)
    cs, _ = cv2.findContours(shade.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    shade = np.zeros((F.H, F.W), np.uint8)
    cv2.drawContours(shade, cs, -1, 1, -1)
    shade = shade.astype(bool)
    sy = np.nonzero(shade.any(1))[0]
    sx = np.nonzero(shade.any(0))[0]
    # the legs and the cord: darker than their row's surround (L* < 0.65 x the 41 px horizontal median and < 32), from 30 % down
    # the shade to the feet, within 25 px of the shade's sides; the cord also where it runs right along the wall's foot to the basket
    Lb = labE[..., 0]
    med = cv2.blur(Lb, (41, 1))
    dark = (Lb < 0.65 * med) & (Lb < 32)
    legz = np.zeros((F.H, F.W), bool)
    legz[int(sy.min() + 0.3 * (sy.max() - sy.min())):int(ys.max()) + 12, int(sx.min()) - 25:int(sx.max()) + 26] = True
    cordz = np.zeros((F.H, F.W), bool)
    cordz[1255:1300, int(sx.min()):2205] = True
    dark &= (legz | cordz)
    dark = cv2.morphologyEx(dark.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 1), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(dark)
    keep = np.zeros((F.H, F.W), bool)
    for i in range(1, n):
        x, y, w, h, ar = st[i]
        if (h >= 30 and ar >= 60) or (w >= 60 and ar >= 40):       # tall legs, or the long cord; not the platform's grain
            keep |= lb == i
    body = shade | keep
    body = cv2.morphologyEx(body.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)
    a = cv2.GaussianBlur(SP.dil(body, 1).astype(np.float32), (0, 0), 0.7)
    a = np.where(body, 1.0, a)
    # the old lamp's footprint: HARD alpha over the old alpha + 2 px (the light layers are zero there, dil(mask, 2)): a soft edge
    # there let the unlit base through and drew the old tripod as dark ghost lines; a 1.5 px feather outside it, where the light is
    old_core = SP.dil(old[..., 3] > 0, 2)
    fill_a = np.where(old_core, 1.0, np.clip(cv2.GaussianBlur(old_core.astype(np.float32), (0, 0), 1.0) * 2, 0, 1))
    # the fill (the edit's wall and platform where the old lamp was) toned to the frame round it: the edit lit the wall under the new
    # shade a little brighter than the frame's light layer does, so the old tripod's footprint read as a light ghost. A ratio
    # (the lamp-less frame / the edit) on a 25 px ring outside the footprint, carried into it by a membrane; the lamp itself keeps the edit's
    FR = SP.dil(old_core, 3) & ~body                       # the footprint and its feather (and the lamp's 1 px edge)
    ring = SP.dil(old_core, 25) & ~SP.dil(old_core, 3) & ~SP.dil(body, 2) & zone
    rr = F.membrane_ratio(Ef, nol.astype(np.float32), ring, FR, iters=2500, sigma=2.0)
    Ef = np.where(FR[..., None], Ef * rr, Ef)
    rgbE = np.clip(Ef, 0, 255) / 255
    pm = rgbE * a[..., None] + rgbE * (fill_a * (1 - a))[..., None]
    al = a + fill_a * (1 - a)
    rgb = np.where(al[..., None] > 1e-4, pm / np.maximum(al[..., None], 1e-4), 0)
    L8 = np.dstack([np.rint(np.clip(rgb, 0, 1) * 255).astype(np.uint8), np.rint(np.clip(al, 0, 1) * 255).astype(np.uint8)])
    L8[al <= 0.002] = 0
    # the shadow: on the platform (from the shade's bottom down), within 90 px of the lamp
    Ye = cv2.cvtColor(np.clip(Ef, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32) + 1
    Yn = cv2.cvtColor(nol, cv2.COLOR_RGB2GRAY).astype(np.float32) + 1
    r = np.clip(cv2.GaussianBlur(Ye, (0, 0), 2.5) / cv2.GaussianBlur(Yn, (0, 0), 2.5), 0.35, 1.0)
    dist = cv2.distanceTransform((~body).astype(np.uint8), cv2.DIST_L2, 5)
    z = (dist <= 90) & ~SP.dil(body, 1) & zone & (np.arange(F.H)[:, None] > sy.max()) & (L8[..., 3] < 255)
    f = np.clip(1.0 - (dist / 90 - 0.75) / 0.25, 0, 1)
    shw = np.ones((F.H, F.W), np.float32)
    shw[z] = (1 - f[z]) + f[z] * r[z]
    S8 = np.repeat(np.rint(np.clip(shw, 0, 1) * 255).astype(np.uint8)[..., None], 3, -1)
    lay2 = [(k_, (L8 if k_ == "floor-lamp" else L), (S8 if k_ == "floor-lamp" else S_)) for k_, L, S_ in lay]
    newf = SP.compose(base, lay2, li, skip=("framed-art",))
    chg = np.abs(newf.astype(int) - full.astype(int)).max(-1) > 0
    reg_ = SP.dil((L8[..., 3] > 0) | (S8 < 255).any(-1) | oa | (olds < 255).any(-1), 1)
    F.save(L8, out_l)
    F.save(S8, out_s)
    legs = keep & ~shade
    lys = np.nonzero(legs.any(1))[0]
    rec = dict(edit=os.path.basename(edit_p), crop=[x0, y0, x1, y1], registration=reg,
               shade_bbox=[int(sx.min()), int(sy.min()), int(sx.max()) + 1, int(sy.max()) + 1], shade_w_px=int(sx.max() + 1 - sx.min()),
               shade_h_px=int(sy.max() + 1 - sy.min()), legs_top_y=int(lys.min()) if len(lys) else None, feet_y=int(lys.max()) if len(lys) else None,
               alpha_px=int((L8[..., 3] > 127).sum()), shadow_px=int((S8 < 254).any(-1).sum()),
               rnd2_vs_old_frame=dict(changed_px=int(chg.sum()), outside_px=int((chg & ~reg_).sum())))
    json.dump(rec, open(os.path.join(out_dir, "lamp.json"), "w"), indent=1)
    np.save(os.path.join(out_dir, "lamp-body.npy"), body)
    bx0, by0, bx1, by1 = zx0 - 60, zy0 - 20, zx1 + 60, zy1 + 20
    F.save(newf[by0:by1, bx0:bx1], os.path.join(out_dir, "lamp-new-x1.png"))
    F.save(full[by0:by1, bx0:bx1], os.path.join(out_dir, "lamp-old-x1.png"))
    print(json.dumps(rec))


if __name__ == "__main__":
    main(*sys.argv[1:6], *(sys.argv[6:7]))
