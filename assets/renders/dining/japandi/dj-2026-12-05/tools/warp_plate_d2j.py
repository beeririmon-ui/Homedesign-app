#!/usr/bin/env python3
"""warp_plate_d2j.py: P-D2J kept the yaw and the materials but not the vertical framing: against the D2-J clay its rows are ~150 px
low and ~0.92x compressed (the counter edge at y 862 vs 730, the hood's underside at 615 vs 455, the niche 369-890 vs 203-754); the
columns match (the hood 397 px wide vs 398). Same centre of projection, other intrinsics: a homography is the exact correction.
0 tokens: 11 corners read off the photo on a 50 px grid (photo -> clay), cv2.findHomography (least squares; the hood and the counter
weighted x3), the warp
(Lanczos); the rows the photo does not reach at the bottom (the floor and the bench end, ~70 px) are filled by reflecting the last rows
(a rough fill: the hero H-D2J redraws the frame). Writes <out> and <out>.json (residuals, the empty band).
  python3.12 -I -B warp_plate_d2j.py <pd2j.png> <out.png>"""
import json
import sys

import cv2
import numpy as np
from PIL import Image

PTS = [  # (photo x, y) -> (clay x, y) at 2720 x 1530; the clay from clay/lines-d2j.json
    ("hood front-left bottom", (781, 615), (802, 456)), ("hood front-right bottom", (1178, 614), (1200, 453)),
    ("niche top-left", (1773, 369), (1782, 203)), ("niche top-right", (2200, 369), (2225, 196)),
    ("niche bottom-left", (1773, 890), (1782, 754)), ("niche bottom-right", (2200, 890), (2225, 756)),
    ("counter front, left end", (169, 873), (152, 730)), ("counter front at the tall units", (1720, 862), (1733, 734)),
    ("table near-right corner", (392, 1027), (386, 892)), ("bench top, right end", (712, 1243), (729, 1115)),
    ("tall units, top-left", (1723, 223), (1733, 37))]
src = np.float32([p for _, p, _ in PTS])
dst = np.float32([q for _, _, q in PTS])
# least squares on every point, the hood's underside and the counter line weighted x3 (the shelf, the hood and the counter carry most
# of the products; the model drew the niche ~5 % taller than the plan, so the niche corners take the residual)
wts = [3 if ("hood" in n or "counter" in n) else 1 for n, _, _ in PTS]
srcw = np.float32([p for (n, p, _), k in zip(PTS, wts) for _ in range(k)])
dstw = np.float32([q for (n, _, q), k in zip(PTS, wts) for _ in range(k)])
Hm, inl = cv2.findHomography(srcw, dstw, 0)
inl = np.ones(len(PTS), np.uint8)
proj = cv2.perspectiveTransform(src.reshape(-1, 1, 2), Hm).reshape(-1, 2)
res = np.linalg.norm(proj - dst, axis=1)
P = np.asarray(Image.open(sys.argv[1]).convert("RGB"))
H, W = P.shape[:2]
out = cv2.warpPerspective(P, Hm, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
valid = cv2.warpPerspective(np.full((H, W), 255, np.uint8), Hm, (W, H), flags=cv2.INTER_NEAREST, borderValue=0) > 0
empty_rows = int((~valid).all(1).sum())
# reflect the last valid rows into the empty band, column by column
o = out.copy()
for x in range(W):
    ys = np.nonzero(valid[:, x])[0]
    if not len(ys):
        continue
    yl = ys.max()
    n = H - 1 - yl
    if n > 0:
        src_rows = np.clip(yl - np.arange(1, n + 1), 0, H - 1)
        o[yl + 1:, x] = out[src_rows, x]
    yt = ys.min()
    if yt > 0:
        src_rows = np.clip(yt + np.arange(yt, 0, -1), 0, H - 1)
        o[:yt, x] = out[src_rows, x]
Image.fromarray(o).save(sys.argv[2])
np.save(sys.argv[2][:-4] + "-valid.npy", valid)
rec = dict(points=[dict(name=n, photo=list(p), clay=list(q), residual_px=round(float(r), 1)) for (n, p, q), r in zip(PTS, res)],
           homography=[[round(float(v), 6) for v in r] for r in Hm], inliers=int(inl.sum()), residual_median_px=round(float(np.median(res)), 1),
           residual_max_px=round(float(res.max()), 1), invalid_px=int((~valid).sum()), fully_empty_rows=empty_rows,
           fill="the last valid rows reflected (bottom band) and the first ones (top, if any)")
json.dump(rec, open(sys.argv[2][:-4] + ".json", "w"), indent=1)
print(json.dumps({k: rec[k] for k in ("residual_median_px", "residual_max_px", "inliers", "invalid_px", "fully_empty_rows")}))
