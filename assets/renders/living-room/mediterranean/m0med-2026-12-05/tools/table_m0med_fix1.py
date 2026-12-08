#!/usr/bin/env python3
"""table_m0med_fix1.py: the table group in the sun (design review ב1, E-sun; QA F2b / F4; render-agent, 2026-12-08). 0 tokens here.
  HD_M0MED_SCRATCH=<scratch m0-med> python3.12 -I -B table_m0med_fix1.py <stage> <work> <esun-raw.png> <esun-in.png>
E-sun (nano 2K, 400) placed our four table layers (as a reference: our own fix1 stack crop) on the table crop of the fix1 base, where
the table top is in the 17:00 sun. Here, in display space (the base is graded and baked, so the edit is too after the tone fit):
 1. the return is registered to the input (SIFT + RANSAC affine at 2560, then to the 800 x 450 crop with INTER_AREA) and tone-fitted
    per channel on the pixels it left alone;
 2. the fixed-furniture layer's table is the base itself (the plate in the sun): the empty room (exposure A) and the full room (B) show
    one table; the mattress part of the layer is unchanged;
 3. the products = the return where it differs from the base (dE 10+; the darker pixels with the base's chroma are shadow, not product),
    each pixel given to the nearest of the four fix1 masks (within 36 px): the runner, the tray, the candle plates with the candles, the
    bowl with the figs; a 0.7 px soft edge, the fringe from inside; sizes against the fix1 cut (the card sizes), +-5 %;
 4. their shadows = the return over the base, darker only (sigma 2.5), within 40 px of each product and owned by the nearest;
 5. the four layers, their shadows and the furniture layer are written over the split's -fix1 table files in the stage (the split's
    shade versions are kept in the work dir); the frames, RND2 and the empty-against-full check are rebuilt.
"""
import json
import os
import shutil
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import split_m0med as SP  # noqa: E402
from split_m0med_fix1 import fringe_clean  # noqa: E402

BOX = (1100, 1080, 1900, 1530)
SLOTS = ["table-runner", "tray", "candle-holders", "bowl"]
lab, dil = SP.lab, SP.dil


def register(E, C):
    sift = cv2.SIFT_create(12000)
    g = lambda a: cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    k1, d1 = sift.detectAndCompute(g(E), None)
    k2, d2 = sift.detectAndCompute(g(C), None)
    m = cv2.BFMatcher().knnMatch(d1, d2, k=2)
    good = [a for a, b in m if a.distance < 0.7 * b.distance]
    src = np.float32([k1[a.queryIdx].pt for a in good])
    dst = np.float32([k2[a.trainIdx].pt for a in good])
    A, inl = cv2.estimateAffine2D(src, dst, ransacReprojThreshold=2.0, maxIters=5000)
    res = float(np.median(np.linalg.norm((src @ A[:, :2].T + A[:, 2]) - dst, axis=1)[inl.ravel() > 0]))
    Ew = cv2.warpAffine(E, A, (C.shape[1], C.shape[0]), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return Ew, dict(matches=len(good), inliers=int(inl.sum()), residual_px_at_2560=round(res, 3), affine=[[round(float(v), 5) for v in r] for r in A])


def main(stage, work, raw_p, in_p):
    scr = os.environ.get("HD_M0MED_SCRATCH", "")
    man = json.load(open(os.path.join(work, "split-manifest-part-fix1.json")))
    rgb8 = lambda p: np.asarray(Image.open(p).convert("RGB"))
    rgba8 = lambda p: np.asarray(Image.open(p).convert("RGBA"))
    base = rgb8(os.path.join(stage, "plate-PMED-fix1.png"))
    h, w = base.shape[:2]
    x0, y0, x1, y1 = BOX
    E = rgb8(raw_p)
    Cin = rgb8(in_p)
    if E.shape[:2] != Cin.shape[:2]:
        E = cv2.resize(E, (Cin.shape[1], Cin.shape[0]), interpolation=cv2.INTER_AREA)
    Ew, reg = register(E, Cin)
    Ec = cv2.resize(Ew, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32)
    Bc = base[y0:y1, x0:x1].astype(np.float32)
    Mall = np.load(os.path.join(scr, "split", "masks.npz"))
    table = np.zeros((h, w), bool)
    table[:] = Mall["clay_table"]
    old = {e["slot"]: rgba8(os.path.join(stage, e["layer"]))[..., 3] > 127 for e in man["layers"] if e["slot"] in SLOTS}
    region = dil(table | np.logical_or.reduce([old[k] for k in SLOTS]), 24)[y0:y1, x0:x1]
    same = (np.abs(cv2.GaussianBlur(Ec, (0, 0), 2) - cv2.GaussianBlur(Bc, (0, 0), 2)).mean(-1) < 5) & ~region
    fit = []
    for i in range(3):
        p = np.polyfit(Ec[..., i][same], Bc[..., i][same], 1)
        Ec[..., i] = Ec[..., i] * p[0] + p[1]
        fit.append([round(float(p[0]), 4), round(float(p[1]), 2)])
    Ec = np.clip(Ec, 0, 255)
    reg["tone_fit"] = fit
    reg["unchanged_share"] = round(float(same.mean()), 3)
    lE, lB = lab(Ec / 255), lab(Bc / 255)
    dE = np.linalg.norm(lE - lB, axis=-1)
    shadowlike = ((lB[..., 0] - lE[..., 0]) > 2) & (np.hypot(lE[..., 1] - lB[..., 1], lE[..., 2] - lB[..., 2]) < 4.5)
    prod = (dE > 10) & region & ~shadowlike
    prod = cv2.morphologyEx(prod.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    prod = cv2.morphologyEx(prod, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(prod)
    keep = np.zeros_like(prod)
    for k in range(1, n):
        if st[k, 4] >= 150:
            cs = cv2.findContours((lb == k).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
            cv2.drawContours(keep, cs, -1, 1, -1)
    prodc = keep.astype(bool)
    full = np.zeros((h, w), bool)
    full[y0:y1, x0:x1] = prodc
    # per product, GrabCut on the registered return, seeded by its own fix1 mask (the edit kept 'same size and same place'): sure =
    # the fix1 mask eroded 3 px and differing from the base; probable = the fix1 mask grown 5 px or the difference; sure background
    # beyond 14 px; then exclusive in z (the higher product wins)
    Ecan8 = base.copy()
    Ecan8[y0:y1, x0:x1] = np.clip(np.rint(Ec), 0, 255).astype(np.uint8)
    masks = {}
    taken = np.zeros((h, w), bool)
    for k in ["bowl", "candle-holders", "tray", "table-runner"]:
        om = old[k]
        ys_, xs_ = np.nonzero(dil(om, 20))
        a0, b0, a1, b1 = xs_.min(), ys_.min(), xs_.max() + 1, ys_.max() + 1
        gm = np.full((b1 - b0, a1 - a0), cv2.GC_BGD, np.uint8)
        sub = lambda m: m[b0:b1, a0:a1]
        gm[sub(dil(om, 14))] = cv2.GC_PR_BGD
        gm[sub(dil(om, 5) | (full & dil(om, 8)))] = cv2.GC_PR_FGD
        gm[sub(cv2.erode(om.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool) & full)] = cv2.GC_FGD
        bgm, fgm = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
        cv2.grabCut(np.ascontiguousarray(Ecan8[b0:b1, a0:a1]), gm, None, bgm, fgm, 6, cv2.GC_INIT_WITH_MASK)
        mk = np.zeros((h, w), np.uint8)
        mk[b0:b1, a0:a1] = ((gm == cv2.GC_FGD) | (gm == cv2.GC_PR_FGD)).astype(np.uint8)
        mk = cv2.morphologyEx(mk, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        n_, lb_, st_, _ = cv2.connectedComponentsWithStats(mk)
        keep_ = np.zeros((h, w), bool)
        for j in range(1, n_):
            if st_[j, 4] >= 120:
                keep_ |= lb_ == j
        masks[k] = keep_ & ~taken
        taken |= masks[k]
    Ecan = base.astype(np.float32).copy()
    Ecan[y0:y1, x0:x1] = Ec
    Ecan /= 255.0
    rec = dict(registration=reg, products={})
    # the furniture: the table is the base (the plate in the sun)
    ffe = [e for e in man["layers"] if e["slot"] == "fixed-furniture"][0]
    FF = rgba8(os.path.join(stage, ffe["layer"])).copy()
    tb = table & (FF[..., 3] > 0)
    FF[..., :3] = np.where(tb[..., None], base, FF[..., :3])
    os.makedirs(os.path.join(work, "shade-table"), exist_ok=True)
    for e in man["layers"]:
        if e["slot"] in SLOTS + ["fixed-furniture"]:
            for key in ("layer", "shadow"):
                src = os.path.join(stage, e[key])
                dst = os.path.join(work, "shade-table", e[key].replace("/", "__"))
                if not os.path.exists(dst):
                    shutil.copy2(src, dst)
    Image.fromarray(FF).save(os.path.join(stage, ffe["layer"]), optimize=True)
    rec["fixed_furniture_table_px"] = int(tb.sum())
    # the products and their shadows
    Ye = cv2.GaussianBlur(Ecan.mean(-1), (0, 0), 2.5)
    Yb = cv2.GaussianBlur(base.astype(np.float32).mean(-1) / 255.0, (0, 0), 2.5)
    ratio = np.clip(Ye / np.maximum(Yb, 1e-3), 0.25, 1.0)
    ratio = np.minimum(1.0, ratio / 0.975)
    anyp = np.logical_or.reduce([masks[k] for k in SLOTS])
    pd = np.stack([cv2.distanceTransform((~masks[k]).astype(np.uint8), cv2.DIST_L2, 5) for k in SLOTS])
    sown = np.argmin(pd, 0)
    snear = (pd.min(0) <= 40) & ~anyp
    inbox = np.zeros((h, w), bool)
    inbox[y0 + 2:y1 - 2, x0 + 2:x1 - 2] = True
    for i, k in enumerate(SLOTS):
        m = masks[k]
        e = [x for x in man["layers"] if x["slot"] == k][0]
        a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.7)
        a = np.where(m, np.maximum(a, 0.5), a)
        a = np.where(dil(m, 1) & ~m, a, np.where(m, 1.0, 0.0))
        rgb = fringe_clean(Ecan, a)
        L8 = np.dstack([np.clip(np.rint(rgb * 255), 0, 255).astype(np.uint8), np.rint(a * 255).astype(np.uint8)])
        L8[L8[..., 3] == 0] = 0
        sh = np.where(snear & (sown == i) & inbox, ratio, 1.0).astype(np.float32)
        S8 = np.dstack([np.rint(sh * 255).astype(np.uint8)] * 3)
        Image.fromarray(L8).save(os.path.join(stage, e["layer"]), optimize=True)
        Image.fromarray(S8).save(os.path.join(stage, e["shadow"]), optimize=True)
        ys, xs = np.nonzero(m)
        yo, xo = np.nonzero(old[k])
        Lm = lab(rgb)[m]
        rec["products"][k] = dict(px=int(m.sum()), bbox=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1],
                                  size_vs_fix1=[round(float((xs.max() - xs.min() + 1) / (xo.max() - xo.min() + 1)), 3),
                                                round(float((ys.max() - ys.min() + 1) / (yo.max() - yo.min() + 1)), 3)],
                                  L_median=round(float(np.median(Lm[:, 0])), 1), L_p05=round(float(np.percentile(Lm[:, 0], 5)), 1))
    json.dump(rec, open(os.path.join(work, "table-fix1.json"), "w"), indent=1)
    print(json.dumps(rec))


if __name__ == "__main__":
    main(*sys.argv[1:5])
