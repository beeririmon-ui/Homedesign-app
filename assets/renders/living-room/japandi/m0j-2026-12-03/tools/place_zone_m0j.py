#!/usr/bin/env python3
"""place_zone_m0j.py: paste a nano-banana edit of a hero crop back into the hero, WHOLE zones (render-agent, 2026-12-04). 0 tokens.
  python3.12 -I -B place_zone_m0j.py <hero_in.png> <edit.jpg> <crop x0,y0,x1,y1> <zones x0,y0,x1,y1;...> <hero_out.png> [feather_px]
As the M0-N place_edit.py (SIFT + RANSAC affine to the crop, a per-channel linear tone fit on the pixels the edit left alone), but each
zone is pasted whole with a soft edge (Gaussian, feather_px), not only where the edit changed: a large textile change (the sofa sheet)
left a patchy changed-mask. The zone edges run through wall, table and rug, where the registered and tone-fitted edit equals the hero."""
import json
import sys

import cv2
import numpy as np
from PIL import Image


def main(hero_p, edit_p, crop, zones, out_p, feather=8.0):
    x0, y0, x1, y1 = map(int, crop.split(","))
    Hh = np.asarray(Image.open(hero_p).convert("RGB")).copy()
    C = Hh[y0:y1, x0:x1].copy()
    ch, cw = C.shape[:2]
    E = np.asarray(Image.open(edit_p).convert("RGB"))
    s = 2.0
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
    A2 = A / s
    Ew = cv2.warpAffine(E, A2, (cw, ch), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    Ef, Cf = Ew.astype(np.float32), C.astype(np.float32)
    zone = np.zeros((ch, cw), np.float32)
    for z in zones.split(";"):
        a, b, c, d = map(int, z.split(","))
        zone[max(b - y0, 0):max(d - y0, 0), max(a - x0, 0):max(c - x0, 0)] = 1
    same = (np.abs(cv2.GaussianBlur(Ef, (0, 0), 2) - cv2.GaussianBlur(Cf, (0, 0), 2)).mean(-1) < 8) & (zone < 0.5)
    fit = []
    for i in range(3):
        p = np.polyfit(Ef[..., i][same], Cf[..., i][same], 1)
        Ef[..., i] = Ef[..., i] * p[0] + p[1]
        fit.append([round(float(p[0]), 4), round(float(p[1]), 2)])
    a = cv2.GaussianBlur(zone, (0, 0), feather)
    a = np.minimum(a * 2, 1) * zone + a * (1 - zone)          # full inside, soft just outside and inside the edge
    a = cv2.GaussianBlur(a, (0, 0), feather / 2)[..., None]
    Hh[y0:y1, x0:x1] = np.clip(Cf * (1 - a) + Ef * a, 0, 255).astype(np.uint8)
    Image.fromarray(Hh).save(out_p)
    full = np.zeros(Hh.shape[:2], np.uint8)
    full[y0:y1, x0:x1] = np.rint(a[..., 0] * 255).astype(np.uint8)
    Image.fromarray(full).save(out_p[:-4] + "-mask.png")
    rec = dict(matches=len(good), inliers=int(inl.sum()), residual_px_at_x2=round(res, 3), tone_fit=fit, pasted_px=int((a[..., 0] > 0.5).sum()),
               unchanged_px_used=int(same.sum()))
    json.dump(rec, open(out_p[:-4] + ".json", "w"), indent=1)
    print(json.dumps(rec))


if __name__ == "__main__":
    main(*sys.argv[1:6], *(float(x) for x in sys.argv[6:7]))
