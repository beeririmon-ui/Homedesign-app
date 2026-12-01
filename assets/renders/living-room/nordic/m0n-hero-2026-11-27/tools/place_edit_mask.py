#!/usr/bin/env python3
"""place_edit_mask.py: as place_edit.py, but the paste zone is a mask (npy, bool, canvas size) instead of rectangles
(render-agent, 2026-12-01: the S1 sun on the floor and the rug only).
  python3 place_edit_mask.py <hero_in.png> <edit.jpg> <crop x0,y0,x1,y1> <zone.npy> <hero_out.png> [<diff_thr>] [<scale_sent>]"""
import json
import sys

import cv2
import numpy as np
from PIL import Image


def main(hero_p, edit_p, crop, zone_p, out_p, thr=6.0, s=1.0):
    x0, y0, x1, y1 = map(int, crop.split(","))
    Hh = np.asarray(Image.open(hero_p).convert("RGB")).copy()
    C = Hh[y0:y1, x0:x1].copy()
    ch, cw = C.shape[:2]
    E = np.asarray(Image.open(edit_p).convert("RGB"))
    Cb = cv2.resize(C, (int(cw * s), int(ch * s)), interpolation=cv2.INTER_CUBIC) if s != 1.0 else C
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
    Ef = cv2.warpAffine(E, A2, (cw, ch), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    Cf = C.astype(np.float32)
    zone = np.load(zone_p)[y0:y1, x0:x1]
    same = (np.abs(cv2.GaussianBlur(Ef, (0, 0), 2) - cv2.GaussianBlur(Cf, (0, 0), 2)).mean(-1) < 8) & ~zone
    for i in range(3):
        p = np.polyfit(Ef[..., i][same], Cf[..., i][same], 1)
        Ef[..., i] = Ef[..., i] * p[0] + p[1]
    # the light only: the edit's low-passed brightening over the hero, applied as a gain on the hero's own pixels (its texture kept)
    gain = cv2.GaussianBlur(Ef, (0, 0), 2.0) / np.maximum(cv2.GaussianBlur(Cf, (0, 0), 2.0), 1.0)
    gain = np.clip(gain, 0.85, 2.2)
    a = cv2.GaussianBlur(zone.astype(np.float32), (0, 0), 1.0)
    yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
    edge = np.minimum(np.minimum(xx, cw - 1 - xx), np.minimum(yy, ch - 1 - yy))
    fade = np.clip(edge / 140.0, 0, 1)                 # no seam at the crop's borders: the gain fades out over 140 px
    fade = fade * fade * (3 - 2 * fade)
    a = (a * fade)[..., None]
    out = Cf * (1 - a) + np.clip(Cf * gain, 0, 255) * a
    Hh[y0:y1, x0:x1] = np.clip(np.rint(out), 0, 255).astype(np.uint8)
    Image.fromarray(Hh).save(out_p)
    full = np.zeros(Hh.shape[:2], np.float32)
    full[y0:y1, x0:x1] = (a[..., 0] * (np.abs(gain - 1).max(-1) > 0.02))
    np.save(out_p[:-4] + "-gainzone.npy", full > 0.5)
    print(json.dumps(dict(matches=len(good), inliers=int(inl.sum()), residual_px=round(res, 3), zone_px=int(zone.sum()), changed_px=int((full > 0.5).sum()))))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], *(float(x) for x in sys.argv[6:8]))
