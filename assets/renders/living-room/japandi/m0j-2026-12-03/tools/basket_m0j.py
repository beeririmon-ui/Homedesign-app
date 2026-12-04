#!/usr/bin/env python3
"""basket_m0j.py: the frame's default basket replaced from the E3 edit (render-agent, 2026-12-04). 0 tokens.
  python3.12 -I -B basket_m0j.py <m0j_dir> <edit.jpg> <crop x0,y0,x1,y1> <out_scratch>
The hero drew the seagrass belly basket squat (body h/w ~0.6 against the card's 34/38 = 0.9); E3 (nano-banana-2 2K, text only) redrew it
on a crop of the default frame. Here: the edit registered to the crop (SIFT + RANSAC affine) and tone-fitted on the pixels it left alone;
the body by its colour (warm straw, b* > 12, L* > 18) in a box round the old basket, closed, its largest component, holes filled; the
layer = the body (1 px edge) OVER the old basket's footprint filled from the edit (it painted the platform, pot and wall behind);
the shadow = the edit's luma over the frame without the basket, darkening only, within 70 px of the body. The default basket layer and
shadow (files made in this run) are rewritten; RND2 is checked against the frame with the old basket."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import split_m0j as SP  # noqa: E402


def main(m0j, edit_p, crop, out):
    os.makedirs(out, exist_ok=True)
    man = json.load(open(os.path.join(m0j, "layers", "manifest.json")))
    base = np.asarray(Image.open(os.path.join(m0j, "layers", man["base"])).convert("RGB"))
    lay = [(e["slot"], np.asarray(Image.open(os.path.join(m0j, e["layer"])).convert("RGBA")), np.asarray(Image.open(os.path.join(m0j, e["shadow"])).convert("RGB")))
           for e in man["layers"]]
    li = [(l["lamps"][0], np.asarray(Image.open(os.path.join(m0j, l["file"])).convert("RGB"))) for l in man["light"]]
    e = next(x for x in man["layers"] if x["slot"] == "basket")
    h, w = base.shape[:2]
    full = SP.compose(base, lay, li)
    nob = SP.compose(base, lay, li, skip=("basket",))
    x0, y0, x1, y1 = map(int, crop.split(","))
    C = full[y0:y1, x0:x1]
    ch, cw = C.shape[:2]
    E = np.asarray(Image.open(edit_p).convert("RGB"))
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
    old = next(L for k, L, S_ in lay if k == "basket")
    oa = old[..., 3] > 0
    ys, xs = np.nonzero(oa)
    bx0, by0, bx1, by1 = xs.min() - 30, ys.min() - 60, xs.max() + 30, ys.max() + 15
    zone = np.zeros((h, w), bool)
    zone[by0:by1, bx0:bx1] = True
    zc = zone[y0:y1, x0:x1]
    Cf = C.astype(np.float32)
    same = (np.abs(cv2.GaussianBlur(Ew, (0, 0), 2) - cv2.GaussianBlur(Cf, (0, 0), 2)).mean(-1) < 8) & ~zc
    fit = []
    for i in range(3):
        p = np.polyfit(Ew[..., i][same], Cf[..., i][same], 1)
        Ew[..., i] = np.clip(Ew[..., i] * p[0] + p[1], 0, 255)
        fit.append([round(float(p[0]), 4), round(float(p[1]), 2)])
    Ef = full.astype(np.float32).copy()
    Ef[y0:y1, x0:x1] = Ew
    lab = cv2.cvtColor(np.clip(Ef, 0, 255).astype(np.float32) / 255, cv2.COLOR_RGB2Lab)
    cand = zone & (lab[..., 2] > 12) & (lab[..., 0] > 18)
    body = cv2.morphologyEx(cand.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(body)
    k = 1 + int(np.argmax(st[1:, 4])) if n > 1 else 0
    body = (lb == k).astype(np.uint8)
    cs, _ = cv2.findContours(body, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    body = np.zeros((h, w), np.uint8)
    cv2.drawContours(body, cs, -1, 1, -1)
    body = body.astype(bool)
    a = cv2.GaussianBlur(SP.dil(body, 1).astype(np.float32), (0, 0), 0.8)
    a = np.where(body, 1.0, a)
    rgbE = np.clip(Ef, 0, 255) / 255
    fill_a = old[..., 3].astype(np.float32) / 255
    pm = rgbE * a[..., None] + rgbE * (fill_a * (1 - a))[..., None]
    al = a + fill_a * (1 - a)
    rgb = np.where(al[..., None] > 1e-4, pm / np.maximum(al[..., None], 1e-4), 0)
    L8 = np.dstack([np.rint(np.clip(rgb, 0, 1) * 255).astype(np.uint8), np.rint(np.clip(al, 0, 1) * 255).astype(np.uint8)])
    L8[al <= 0.002] = 0
    Ye = cv2.cvtColor(np.clip(Ef, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32) + 1
    Yn = cv2.cvtColor(nob, cv2.COLOR_RGB2GRAY).astype(np.float32) + 1
    r = np.clip(cv2.GaussianBlur(Ye, (0, 0), 2.5) / cv2.GaussianBlur(Yn, (0, 0), 2.5), 0.35, 1.0)
    dist = cv2.distanceTransform((~body).astype(np.uint8), cv2.DIST_L2, 5)
    z = (dist <= 70) & ~SP.dil(body, 1) & zone
    f = np.clip(1.0 - (dist / 70 - 0.75) / 0.25, 0, 1)
    sh = np.ones((h, w), np.float32)
    sh[z] = (1 - f[z]) + f[z] * r[z]
    S8 = np.repeat(np.rint(np.clip(sh, 0, 1) * 255).astype(np.uint8)[..., None], 3, -1)
    lay2 = [(k_, (L8 if k_ == "basket" else L), (S8 if k_ == "basket" else S_)) for k_, L, S_ in lay]
    newf = SP.compose(base, lay2, li)
    chg = np.abs(newf.astype(int) - full.astype(int)).max(-1) > 0
    olds = next(S_ for k_, L, S_ in lay if k_ == "basket")
    reg = SP.dil((L8[..., 3] > 0) | (S8 < 255).any(-1) | oa | (olds < 255).any(-1), 1)
    Image.fromarray(L8).save(os.path.join(m0j, e["layer"]), optimize=True)
    Image.fromarray(S8).save(os.path.join(m0j, e["shadow"]), optimize=True)
    bys, bxs = np.nonzero(body)
    yb, xb = np.nonzero(body[:, :])
    # the body without the handles: the rows whose width is over 60 % of the widest
    widths = body.sum(1)
    rows = np.nonzero(widths > 0.6 * widths.max())[0]
    rec = dict(edit=os.path.basename(edit_p), crop=[x0, y0, x1, y1], registration=dict(matches=len(good), inliers=int(inl.sum()), residual_px_at_x2=round(res, 3), tone_fit=fit),
               body_bbox_with_handles=[int(bxs.min()), int(bys.min()), int(bxs.max()) + 1, int(bys.max()) + 1],
               body_h_px_without_handles=int(rows.max() - rows.min() + 1), body_w_px=int(widths.max()),
               card_cm=[38, 34], clay_px_for_34cm=199.0, rnd2=dict(changed_px=int(chg.sum()), outside_px=int((chg & ~reg).sum())))
    json.dump(rec, open(os.path.join(out, "basket.json"), "w"), indent=1)
    Image.fromarray(newf[by0 - 40:by1 + 40, bx0 - 60:bx1 + 60]).save(os.path.join(out, "basket-new-x1.png"))
    Image.fromarray(full[by0 - 40:by1 + 40, bx0 - 60:bx1 + 60]).save(os.path.join(out, "basket-old-x1.png"))
    print(json.dumps(rec))


if __name__ == "__main__":
    main(*sys.argv[1:5])
