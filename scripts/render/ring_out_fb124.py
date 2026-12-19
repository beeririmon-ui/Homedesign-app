"""ring_out_fb124.py: 0 calls. nordic-hall ceiling-lights-2 (FB123 retake, QA borderline): a dark pull-ring hangs under each
lantern where the SKU has a small flat dark disc. The ring rows under each lantern's bottom line are refilled from the
backdrop either side (a linear blend per row, with the backdrop's own grain), then a small flat dark disc (an ellipse seen
from just below, the ring's own colour) is drawn at the bottom centre, anti-aliased. No resize, no stretch.

usage: python3 scripts/render/ring_out_fb124.py <in png> <out png>
"""
import json
import sys

import cv2
import numpy as np

RINGS = [dict(box=(321, 362, 553, 582), disc=(341.5, 555.0, 9.0, 2.6)),    # (x0, x1, y0, y1); disc (cx, cy, rx, ry)
         dict(box=(661, 701, 731, 757), disc=(681.0, 732.0, 9.0, 2.6))]
src, dst = sys.argv[1], sys.argv[2]
im = cv2.imread(src).astype(np.float32)
out = im.copy()
rng = np.random.default_rng(124)
rec = []
for r in RINGS:
    x0, x1, y0, y1 = r['box']
    ring = im[y0:y1, x0:x1].reshape(-1, 3)
    dark = np.median(ring[ring.sum(1) < np.percentile(ring.sum(1), 15)], axis=0)
    side = np.concatenate([im[y0:y1, x0 - 8:x0 - 2], im[y0:y1, x1 + 2:x1 + 8]], axis=1)
    sd = float(side.std(axis=1).mean())
    for y in range(y0, y1):
        L, R = im[y, x0 - 8:x0 - 2].mean(0), im[y, x1 + 2:x1 + 8].mean(0)
        t = np.linspace(0, 1, x1 - x0)[:, None]
        out[y, x0:x1] = L * (1 - t) + R * t + rng.normal(0, sd * 0.6, (x1 - x0, 1))
    # the flat disc, drawn at 8x and averaged down (anti-aliased)
    cx, cy, rx, ry = r['disc']
    S = 8
    pad = 4
    bx0, by0 = int(cx - rx - pad), int(cy - ry - pad)
    w, h = int(2 * (rx + pad)) + 1, int(2 * (ry + pad)) + 1
    m = np.zeros((h * S, w * S), np.uint8)
    cv2.ellipse(m, (int((cx - bx0) * S), int((cy - by0) * S)), (int(rx * S), int(ry * S)), 0, 0, 360, 255, -1)
    a = cv2.resize(m.astype(np.float32) / 255, (w, h), interpolation=cv2.INTER_AREA)[..., None]
    patch = out[by0:by0 + h, bx0:bx0 + w]
    out[by0:by0 + h, bx0:bx0 + w] = patch * (1 - a) + dark * a
    rec.append(dict(box=r['box'], disc=r['disc'], disc_bgr=[round(float(v), 1) for v in dark], backdrop_grain_sd=round(sd, 2)))
cv2.imwrite(dst, np.clip(out + .5, 0, 255).astype(np.uint8))
json.dump(dict(tool='scripts/render/ring_out_fb124.py', src=src, rings=rec), open(dst[:-4] + '.fix.json', 'w'), indent=1)
print('ok', dst)
