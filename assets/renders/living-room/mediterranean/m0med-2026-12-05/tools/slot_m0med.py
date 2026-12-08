#!/usr/bin/env python3
"""slot_m0med.py: the cushions sample slot of M0-MED, sets B and C as wheel options (render-agent, 2026-12-05). 0 tokens.
  python3.12 -I -B slot_m0med.py <m0med_dir> <work_dir> <set>:<edit.jpg> ...
The room-wheel method (.claude/skills/room-wheel ch. 3), for a frame that has no tour file yet:
 1. Z = the stack without the default cushions layer (set A) and its shadow: what the option sits on;
 2. the edit (an in-context nano edit of the bench crop of the final public stack) is registered to the crop (SIFT + RANSAC affine)
    and tone-fitted per channel on the pixels it left alone, then placed on the canvas;
 3. the option's product = edit over Z where it differs (dE00-ish Lab distance > 14) inside the slot's zone, cleaned and filled, with
    the wall's shadow-like pixels (darker than Z with the same chroma) kept out of it; a soft 1 px alpha edge; its shadow = the edit's
    luminance over Z's, darker only, over the default's shadow region (split's cushion-region.npy) and its own 90 px (multiply);
 4. sizes: each cushion against the clay silhouette at its card size (the 50 square = 193 x 178 px, a 45 square x0.9, the 30 x 50 lumbar
    204 x 118), refit as one group affine about the seat line when off by more than 5 %;
 5. RND2: the option instead of the default changes nothing outside the union of their regions; the composite is written for the sheet.
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import split_m0med as SP  # noqa: E402

CROP = (1240, 820, 2290, 1411)
REFIT = {"B": [("group", 0.93, 0.95)],      # the floral pair 190 px against 174 (45 cm); the rust lumbar 210 against 204
         "C": []}                           # the Aegean cushion (180 px against 193, -7 %) left as drawn: growing it behind its
                                            # neighbours tore the set (tried, dropped); reported as low
ZONE = (1290, 900, 2245, 1350)
dil = SP.dil


def rgba(p):
    return np.asarray(Image.open(p).convert("RGBA"))


def rgb(p):
    return np.asarray(Image.open(p).convert("RGB"))


def register(E, C):
    s = 2.0
    ch, cw = C.shape[:2]
    Cb = cv2.resize(C, (int(cw * s), int(ch * s)), interpolation=cv2.INTER_CUBIC)
    sift = cv2.SIFT_create(12000)
    g = lambda a: cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    k1, d1 = sift.detectAndCompute(g(E), None)
    k2, d2 = sift.detectAndCompute(g(Cb), None)
    m = cv2.BFMatcher().knnMatch(d1, d2, k=2)
    good = [a for a, b in m if a.distance < 0.7 * b.distance]
    src = np.float32([k1[a.queryIdx].pt for a in good])
    dst = np.float32([k2[a.trainIdx].pt for a in good])
    A, inl = cv2.estimateAffine2D(src, dst, ransacReprojThreshold=2.0, maxIters=5000)
    res = float(np.median(np.linalg.norm((src @ A[:, :2].T + A[:, 2]) - dst, axis=1)[inl.ravel() > 0]))
    Ew = cv2.warpAffine(E, A / s, (cw, ch), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    return Ew, dict(matches=len(good), inliers=int(inl.sum()), residual_px_at_x2=round(res, 3))


def main(mdir, work, *sets):
    man = json.load(open(os.path.join(work, "split-manifest-part.json")))
    base = rgb(os.path.join(mdir, "plate-PMED.png"))
    h, w = base.shape[:2]
    layers = [(e["slot"], rgba(os.path.join(mdir, e["layer"])), rgb(os.path.join(mdir, e["shadow"]))) for e in man["layers"]]
    lights = [(l["lamps"][0], rgb(os.path.join(mdir, l["file"]))) for l in man["light"]]
    pub = SP.compose(base, layers, lights, skip=("framed-art",))
    Z = SP.compose(base, layers, lights, skip=("framed-art", "cushions"))
    defL = [L for k, L, S in layers if k == "cushions"][0]
    defS = [S for k, L, S in layers if k == "cushions"][0]
    def_region = dil((defL[..., 3] > 0) | (defS < 255).any(-1), 1)
    x0, y0, x1, y1 = CROP
    C = pub[y0:y1, x0:x1]
    zone = np.zeros((h, w), bool)
    zone[ZONE[1]:ZONE[3], ZONE[0]:ZONE[2]] = True
    gauze = [L for k, L, S in layers if k == "sofa-cover"][0][..., 3] > 127
    rec = {}
    for spec in sets:
        name, path = spec.split(":")
        E = rgb(path)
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
        Ecan = pub.astype(np.float32).copy()
        Ecan[y0:y1, x0:x1] = np.clip(Ef, 0, 255)
        D = np.linalg.norm(SP.lab(Ecan / 255) - SP.lab(Z.astype(np.float32) / 255), axis=-1)
        # GrabCut seeded by the difference strength inside the zone; the throw end of the bench: set A's throw footprint is the option's
        # throw too (a beige blanket on the beige mattress barely differs from Z)
        zx0, zy0, zx1, zy1 = ZONE
        sub = np.ascontiguousarray(np.clip(Ecan[zy0:zy1, zx0:zx1], 0, 255).astype(np.uint8))
        # the seeds by chroma (and by getting lighter), not by getting darker: the edit's own deep, warm shadow beside the florals
        # (L 32-50 against Z's 72, b* +7) is not the option; a Lab distance with L in it made it product (a 50 px wedge of wall)
        lE_, lZ_ = SP.lab(Ecan / 255), SP.lab(Z.astype(np.float32) / 255)
        Dseed = 1.4 * np.hypot(lE_[..., 1] - lZ_[..., 1], lE_[..., 2] - lZ_[..., 2]) + np.maximum(lE_[..., 0] - lZ_[..., 0], 0)
        d = Dseed[zy0:zy1, zx0:zx1]
        gm = np.full(d.shape, cv2.GC_PR_BGD, np.uint8)
        gm[d < 6] = cv2.GC_BGD
        gm[d >= 12] = cv2.GC_PR_FGD
        gm[d >= 24] = cv2.GC_FGD
        athrow = dil((defL[..., 3] > 127) & (np.arange(w)[None, :] > 1960), 3)[zy0:zy1, zx0:zx1]
        gm[athrow & (gm != cv2.GC_FGD)] = cv2.GC_PR_FGD
        # the wall's shadow is not the option: darker than Z with Z's chroma (left of the throw end) is background, whatever its dE
        lE, lZ = SP.lab(Ecan / 255), SP.lab(Z.astype(np.float32) / 255)
        shadowlike = ((lZ[..., 0] - lE[..., 0]) > 2) & (np.abs(lZ[..., 1] - lE[..., 1]) < 3.5) & (np.abs(lZ[..., 2] - lE[..., 2]) < 3.5) \
            & (np.arange(w)[None, :] < 1960)
        shadowlike = cv2.morphologyEx(shadowlike.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
        gm[shadowlike[zy0:zy1, zx0:zx1]] = cv2.GC_BGD
        bgm, fgm = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
        cv2.grabCut(sub, gm, None, bgm, fgm, 6, cv2.GC_INIT_WITH_MASK)
        prod = np.zeros((h, w), np.uint8)
        prod[zy0:zy1, zx0:zx1] = ((gm == cv2.GC_FGD) | (gm == cv2.GC_PR_FGD)).astype(np.uint8)
        prod[shadowlike] = 0
        prod = cv2.morphologyEx(prod, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        prod = cv2.morphologyEx(prod, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        n, lb, st, _ = cv2.connectedComponentsWithStats(prod)
        keep = np.zeros((h, w), np.uint8)
        comps = []
        for k in range(1, n):
            if st[k, 4] >= 3000:
                cs = cv2.findContours((lb == k).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
                cv2.drawContours(keep, cs, -1, 1, -1)
                comps.append([int(v) for v in st[k, :4]])
        prod = keep.astype(bool)
        # a gauze pixel the edit only re-shaded is not the option's (the cushions sit over it only where they cover it)
        prod &= ~(gauze & (D < 14))
        a = cv2.GaussianBlur(prod.astype(np.float32), (0, 0), 0.7)
        a = np.where(prod, 1.0, np.where(dil(prod, 1), a, 0.0))
        # the shadow: darker only, within 40 px of the option, outside it
        Ye = cv2.GaussianBlur(Ecan.mean(-1), (0, 0), 2.5)
        Yz = cv2.GaussianBlur(Z.astype(np.float32).mean(-1), (0, 0), 2.5)
        r = np.clip(Ye / np.maximum(Yz, 1), 0.25, 1.0)
        tol = lambda v: np.minimum(1.0, v / 0.975)   # a continuous 2.5 % tolerance (a hard 0.96 / 0.985 cut drew stepped outlines)
        r = tol(r)
        # the region the default's shadow owns in the slot (split_m0med.py: within 90 px of set A, in the zone, no fade) plus this
        # option's own 90 px: Z has no cushion shadow anywhere in it, so the option's shadow is the edit over Z there at full strength;
        # beyond the default's region it fades over its last 20 px toward the zone's inside only (outside the zone the frame is the
        # default's own, unchanged)
        creg = np.load(os.path.join(work, "cushion-region.npy"))
        near = (creg | (dil(prod, 90) & zone)) & ~prod
        inner = near | prod | ~zone
        fadeN = np.clip(cv2.distanceTransform(inner.astype(np.uint8), cv2.DIST_L2, 5) / 20.0, 0, 1)
        fadeN[creg] = 1.0                       # never inside the default's region: Z has no cushion shadow there (a faded rim
                                                # left a thin light crack along the region's edge)
        sh = np.where(near, 1.0 - (1.0 - r) * fadeN, 1.0).astype(np.float32)
        shi = sh.copy()
        refits = []
        La = np.dstack([Ecan / 255.0, a]).astype(np.float32)
        for part, sx, sy in REFIT.get(name, []):
            if part == "group":
                pm = prod & (np.arange(w)[None, :] < 1960)
            else:                                   # "blue": the Aegean cushion, by its hue
                labE = SP.lab(Ecan / 255)
                pm = prod & (np.arange(w)[None, :] < 1960) & (labE[..., 2] < -4)
                pm = cv2.morphologyEx(pm.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)).astype(bool)
                n_, lb_, st_, _ = cv2.connectedComponentsWithStats(pm.astype(np.uint8))
                pm = lb_ == 1 + int(np.argmax(st_[1:, 4])) if n_ > 1 else pm
            ys, xs = np.nonzero(pm)
            anc = (float((xs.min() + xs.max()) / 2), float(ys.max())) if part == "group" else (float(xs.max()), float(ys.max()))
            A = SP.affine(sx, sy, anc[0], anc[1])
            pa = np.where(pm, La[..., 3], 0.0)
            Wp = cv2.GaussianBlur(SP.warp(np.dstack([La[..., :3] * pa[..., None], pa]).astype(np.float32), A), (0, 0), 0.45)
            wa = np.clip(Wp[..., 3], 0, 1)
            wrgb = Wp[..., :3] / np.maximum(wa[..., None], 1e-4)
            rest_a = np.where(dil(pm, 1), 0.0, La[..., 3])
            if sx * sy > 1:                          # grown: under the rest of the set (its hidden parts stay hidden)
                a_new = rest_a + wa * (1 - rest_a)
                rgb_new = (La[..., :3] * rest_a[..., None] + wrgb * wa[..., None] * (1 - rest_a[..., None])) / np.maximum(a_new[..., None], 1e-4)
            else:
                a_new = wa + rest_a * (1 - wa)
                rgb_new = (wrgb * wa[..., None] + La[..., :3] * rest_a[..., None] * (1 - wa[..., None])) / np.maximum(a_new[..., None], 1e-4)
            La = np.dstack([np.clip(rgb_new, 0, 1), np.clip(a_new, 0, 1)]).astype(np.float32)
            # the shadow around the group moves with it: the whole field (with a 25 px band of the edit over Z at the old edge) is
            # scaled about the same point, used as is within 40 px of the new group and blended back to the field over the next 30 px
            # (Telea in the old silhouette left a flat block with a jagged, stepped outline)
            rim = dil(pm, 25) & ~pm
            sp_ = np.where(rim, tol(np.clip(Ye / np.maximum(Yz, 1), 0.2, 1.0)), np.where(near, sh, 1.0)).astype(np.float32)
            sw = 1.0 - SP.warp((1.0 - sp_).astype(np.float32), A, cv2.INTER_LINEAR)
            dn = cv2.distanceTransform((~(wa > 0.5)).astype(np.uint8), cv2.DIST_L2, 5)
            wb = np.clip((dn - 40.0) / 30.0, 0, 1)
            shi = sw * (1 - wb) + shi * wb
            refits.append(dict(part=part, scale=[sx, sy], anchor=[round(anc[0], 1), round(anc[1], 1)],
                               bbox_before=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]))
        if refits:
            sh = np.where(zone, shi, 1.0).astype(np.float32)
            a = La[..., 3]
            Ecan = La[..., :3] * 255
        L8 = np.dstack([np.clip(np.rint(Ecan), 0, 255).astype(np.uint8), np.rint(a * 255).astype(np.uint8)])
        L8[L8[..., 3] == 0] = 0
        S8 = np.dstack([np.rint(sh * 255).astype(np.uint8)] * 3)
        # sizes: the components (cushions and the throw), the clay targets at card size
        rec[name] = dict(registration=reg, tone_fit=fit, components=comps, alpha_px=int((a > 0.5).sum()), refits=refits)
        out_l = os.path.join(mdir, "layers", "cushions", f"set-{name}.png")
        out_s = os.path.join(mdir, "shadows", "cushions", f"set-{name}.png")
        Image.fromarray(L8).save(out_l, optimize=True)
        Image.fromarray(S8).save(out_s, optimize=True)
        swap = [(k, (L8 if k == "cushions" else L), (S8 if k == "cushions" else S)) for k, L, S in layers]
        comp = SP.compose(base, swap, lights, skip=("framed-art",))
        ch_ = np.abs(comp.astype(int) - pub.astype(int)).max(-1) > 0
        reg_ = def_region | dil((L8[..., 3] > 0) | (S8 < 255).any(-1), 1)
        rec[name]["rnd2"] = dict(changed_px=int(ch_.sum()), changed_outside_px=int((ch_ & ~reg_).sum()))
        Image.fromarray(comp).save(os.path.join(work, f"stack-set-{name}.png"))
        ys, xs = np.nonzero(L8[..., 3] > 0)
        rec[name]["bbox_px"] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        rec[name]["layer"], rec[name]["shadow"] = f"layers/cushions/set-{name}.png", f"shadows/cushions/set-{name}.png"
    json.dump(rec, open(os.path.join(work, "slot.json"), "w"), indent=1)
    print(json.dumps(rec))


if __name__ == "__main__":
    main(*sys.argv[1:])
