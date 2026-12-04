#!/usr/bin/env python3
"""masks_m0j.py: the product masks of H-J (render-agent, 2026-12-04). 0 tokens.
  python3.12 -I -B masks_m0j.py <hero.png> <seg-full.npz> <out.npz>
seg-full.npz: the free grok segment map of the edited hero (segment_map_id c1f9e9e2-cc32-4660-b463-3b8054f1af0f, 37 segments), each
bbox crop placed on the canvas by template matching (as the M0-N masks.py). Grouped into slots; what grok did not split is cut here:
  - the sofa cover: the sofa segment inside the sheet's outline (read off the hero at x2), minus the cushions;
  - the throw (cushions set A): its outline over the right arm (read at x2);
  - the tray and the iron plates: the dark pixels (L* < 30) of the tray box; the plates are the two ellipses under the candles;
  - the pendant's cord: the darkest thin column above the lantern, up to the ceiling;
  - the fixed furniture (plan B): the sofa and the table segments, minus the sheet.
Exclusive in z order (a higher layer wins its pixels). Writes <out>.npz, <out>.json and <out>-vis.jpg."""
import json
import sys

import cv2
import numpy as np
from PIL import Image

Z = [("curtains", 10), ("framed-art", 12), ("accent-sconces", 12), ("vase", 16), ("rug", 20), ("floor-lamp", 30), ("planter", 32),
     ("fixed-furniture", 40), ("sofa-cover", 50), ("cushions", 55), ("basket", 60), ("tray", 63), ("candle-holders", 65), ("bowl", 65),
     ("pendant", 80)]
SHEET = [(884, 1158), (990, 1138), (1150, 1052), (1471, 1050), (1466, 1160), (1432, 1178), (1408, 1250), (884, 1250)]
THROW = [(1730, 1127), (1740, 1110), (1780, 1104), (1815, 1119), (1845, 1160), (1865, 1220), (1871, 1260), (1845, 1286), (1830, 1281),
         (1817, 1225), (1812, 1160), (1805, 1141), (1745, 1141), (1730, 1135)]
PLATES = [((1191, 1248), (41, 12)), ((1271, 1249), (43, 11))]
TRAY_BOX = (1122, 1238, 1338, 1276)


def poly(h, w, pts):
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.int32(pts)], 1)
    return m.astype(bool)


def main(hero_p, seg_p, out_p):
    H = np.asarray(Image.open(hero_p).convert("RGB"))
    h, w = H.shape[:2]
    S = {int(k): v for k, v in np.load(seg_p).items()}
    U = lambda *ks: np.any([S[k] for k in ks], 0)
    L = cv2.cvtColor(H.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)[..., 0]
    M = {}
    M["curtains"] = S[23]
    M["framed-art"] = U(27, 28, 29, 35)
    M["accent-sconces"] = U(24, 25)
    M["vase"] = U(20, 22)
    M["rug"] = S[16]
    M["floor-lamp"] = U(26, 10)
    M["planter"] = U(30, 21)
    cush = U(12, 13, 14)
    sheet = poly(h, w, SHEET) & S[11] & ~cush
    sheet = cv2.morphologyEx(sheet.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    M["sofa-cover"] = sheet
    M["cushions"] = cush | poly(h, w, THROW)
    M["fixed-furniture"] = (S[11] | S[15]) & ~sheet
    M["basket"] = S[31]
    pl = np.zeros((h, w), np.uint8)
    for c, ax in PLATES:
        cv2.ellipse(pl, c, ax, 0, 0, 360, 1, -1)
    x0, y0, x1, y1 = TRAY_BOX
    box = np.zeros((h, w), bool)
    box[y0:y1, x0:x1] = True
    dark = box & (L < 30)
    dark = cv2.morphologyEx(dark.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool)
    candles = U(17, 18)
    plates = pl.astype(bool) & (dark | box) & ~candles
    M["candle-holders"] = plates | candles
    M["tray"] = dark & ~plates & ~candles
    M["bowl"] = S[19]
    # the pendant: the lantern segment + its thin black cord straight up to the ceiling
    lan = S[9]
    ys, xs = np.nonzero(lan)
    cx, top = int(np.median(xs[ys < ys.min() + 6])), int(ys.min())
    cord = np.zeros((h, w), bool)
    g = cv2.cvtColor(H, cv2.COLOR_RGB2GRAY).astype(np.float32)
    xprev = cx
    for y in range(top + 2, -1, -1):
        lo, hi = max(xprev - 4, 0), min(xprev + 5, w)
        x = lo + int(np.argmin(g[y, lo:hi]))
        cord[y, max(x - 1, 0):x + 2] = True
        xprev = x
    M["pendant"] = lan | cord
    taken = np.zeros((h, w), bool)
    for k, _ in reversed(Z):
        M[k] = M[k] & ~taken
        taken |= M[k]
    np.savez_compressed(out_p, **{k: M[k] for k, _ in Z}, ghost=S[8], glass=U(5, 6, 7, 8))
    json.dump(dict(segments="c1f9e9e2-cc32-4660-b463-3b8054f1af0f", px={k: int(M[k].sum()) for k, _ in Z},
                   cord=dict(x_top=cx, y_from=top), plates=[list(c) + list(a) for c, a in PLATES], tray_box=TRAY_BOX, sheet=SHEET, throw=THROW),
              open(out_p[:-4] + ".json", "w"), indent=1)
    vis = H.astype(np.float32) * 0.35
    rng = np.random.default_rng(7)
    for k, _ in Z:
        vis[M[k]] = vis[M[k]] * 0.3 + rng.uniform(70, 255, 3) * 0.7
    Image.fromarray(vis.astype(np.uint8)).resize((1360, 765)).save(out_p[:-4] + "-vis.jpg", quality=86)
    print({k: int(M[k].sum()) for k, _ in Z})


if __name__ == "__main__":
    main(*sys.argv[1:4])
