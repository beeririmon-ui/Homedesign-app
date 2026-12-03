#!/usr/bin/env python3
"""
ged9_jar.py: G-ED.9 clean-up of the code traces round the sill jar of japandi-A-ed5 (render-agent, 2026-12-03; brief
briefs/scene-japandi-living-room-2026-12-03.md ch. 1 item 6). 0 var2 tokens. Library: clean(img) -> (img, record); run alone it
writes a x4 before/after crop:  python3.12 -I -B ged9_jar.py <in.png> <out_dir>

The traces are codefix3's (2026-11-07: the jar narrowed x0.76 about x 666, the strips behind it filled by shifting the background in):
  A. the right strip (x ~712-738, glass rows y 925-1028): a lighter vertical band with a straight outer edge at x ~730-738;
  B. the left strip (x ~596-618, glass rows y 930-1068): a straight vertical edge at x ~607 in the garden reflection;
  C. a grey wing of the old rim right of the new rim (x ~699-708, y ~924-933);
  D. a blotchy ghost of the old base on the sill under the new base (x ~622-716, y ~1128-1145), and a hard contact-shadow band.
The fix per trace (conservative, for what shows at x1-x2; EFF1.3):
  A, B: the straight outer edge of each strip (x 737, rows 925-1029; x 597, rows 930-1068) softened: a horizontal Gaussian (sigma 2)
        over a 10-px band on a wavy line (+-3 px), then the band's own grain level re-laid as matched noise;
  C: the rim's grey wing inpainted (Telea, r 3) from the glass round it;
  D: the blotchy ghost under the base (rows below the contact shadow) inpainted (Telea, r 5) from the clean sill and the shadow above,
     with the sill's grain re-laid as matched noise; the contact shadow itself is codefix3's, kept.
Only pixels inside these four zones change.
"""
import json
import sys

import cv2
import numpy as np
from PIL import Image

ZONE = dict(A=(728, 925, 747, 1029), B=(588, 930, 607, 1068), C=(700, 924, 710, 933), D=(620, 1130, 716, 1147))
SILL_GRAIN = (725, 1080, 765, 1098)          # a clean patch of the sill top, right of the jar
SILL_EDGE = (1160.0, -0.552)                 # the sill's front edge: y = 1160 - 0.552 (x - 665), measured on ed5


def lum(a):
    return cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2LAB)[..., 0].astype(np.float32) * 100 / 255


def soften_seam(f, x_edge, rows, rng, sigma_grain):
    """blur a 10-px band round a straight vertical seam on a wavy line, then re-lay matched grain"""
    y0, y1 = rows
    band = f[y0:y1, x_edge - 9:x_edge + 10].copy()
    blur = cv2.GaussianBlur(band, (0, 0), sigmaX=2.0, sigmaY=0.6)
    yy = np.arange(y1 - y0)[:, None]
    xx = np.arange(band.shape[1])[None, :] - 9
    wave = 3.0 * np.sin(yy / 7.0) + 1.5 * np.sin(yy / 2.3 + 1.0)
    w = np.clip(1 - np.abs(xx - wave) / 6.0, 0, 1)[..., None]
    noise = rng.normal(0, 1, band.shape[:2])[..., None] * sigma_grain
    f[y0:y1, x_edge - 9:x_edge + 10] = band * (1 - w) + (blur + noise) * w
    return int((w[..., 0] > 0).sum())


def clean(img):
    rng = np.random.default_rng(20261203)
    f = img.astype(np.float32).copy()
    rec = {"zones_xyxy": ZONE}
    x0, y0, x1, y1 = SILL_GRAIN
    patch = f[y0:y1, x0:x1]
    sg = float(np.std(patch - cv2.GaussianBlur(patch, (0, 0), 1.5)))
    gx0, gy0, gx1, gy1 = 760, 935, 800, 1000                   # a clean patch of the garden reflection, right of the strip
    gp = f[gy0:gy1, gx0:gx1]
    gg = float(np.std(gp - cv2.GaussianBlur(gp, (0, 0), 1.5)))
    rec.update(grain_sigma_sill=round(sg, 2), grain_sigma_glass=round(gg, 2))
    rec["A_px"] = soften_seam(f, 737, (925, 1029), rng, gg)
    rec["B_px"] = soften_seam(f, 597, (930, 1068), rng, gg)
    u8 = np.clip(f + 0.5, 0, 255).astype(np.uint8)
    m = np.zeros(img.shape[:2], np.uint8)
    x0, y0, x1, y1 = ZONE["C"]
    m[y0:y1, x0:x1] = 1
    u8 = cv2.inpaint(u8, m, 3, cv2.INPAINT_TELEA)
    rec["C_px"] = int(m.sum())
    m[:] = 0
    x0, y0, x1, y1 = ZONE["D"]
    m[y0:y1, x0:x1] = 1
    # only the sill top: above its front edge, the line (665, 1160)-(770, 1102), less 8 px (the face must not feed the fill)
    yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
    m[yy >= SILL_EDGE[0] + SILL_EDGE[1] * (xx - 665) - 8] = 0
    u8 = cv2.inpaint(u8, m, 5, cv2.INPAINT_TELEA)
    f = u8.astype(np.float32)
    f += rng.normal(0, 1, m.shape)[..., None] * sg * m[..., None]
    rec["D_px"] = int(m.sum())
    res = np.clip(f + 0.5, 0, 255).astype(np.uint8)
    changed = np.abs(res.astype(int) - img.astype(int)).sum(2) > 0
    zone = np.zeros(changed.shape, bool)
    for (a, b, c, d) in ZONE.values():
        zone[b:d, a:c] = True
    rec["px_changed"] = int(changed.sum())
    rec["px_changed_outside_zones"] = int((changed & ~zone).sum())
    return res, rec


if __name__ == "__main__":
    im = np.array(Image.open(sys.argv[1]).convert("RGB"))
    res, rec = clean(im)
    box = (570, 900, 770, 1160)
    a = Image.fromarray(im).crop(box)
    b = Image.fromarray(res).crop(box)
    W, H = a.size
    sheet = Image.new("RGB", (W * 8 + 10, H * 4), (255, 255, 255))
    sheet.paste(a.resize((W * 4, H * 4), Image.NEAREST), (0, 0))
    sheet.paste(b.resize((W * 4, H * 4), Image.NEAREST), (W * 4 + 10, 0))
    sheet.save(sys.argv[2] + "/ged9-jar-x4.png")
    print(json.dumps(rec))
