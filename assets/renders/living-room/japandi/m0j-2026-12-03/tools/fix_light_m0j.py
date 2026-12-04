#!/usr/bin/env python3
"""fix_light_m0j.py: remove (or fade) unwanted smooth light from the hero, in code (render-agent, 2026-12-04). 0 tokens.
  python3.12 -I -B fix_light_m0j.py <hero_in.png> <hero_out.png> '<json regions>'
regions: [{"name", "box": [x0, y0, x1, y1], "keep": 0.0..1, "sigma_fill": 40, "sigma_lp": 6, "feather_px": [l, t, r, b],
          "protect": [[x0, y0, x1, y1], ...] (never changed, not used for the fill), "fill_exclude_below": bool}, ...]
For each region: in linear light, the region's low-frequency excess over its surroundings is
  excess = max(lowpass(H, sigma_lp) - fill, 0), fill = normalised blur of H outside the region (sigma_fill),
and H' = H x (1 - (1 - keep) x feather x (1 - fill / lowpass(H))): the light divided out (a rectangular feather inside the box). The texture (stone, plaster grain) is kept, only the
smooth added light goes. Used for: the travertine pair's UPWARD cone (brief ch. 5: down light only) and the over-strong second lantern
the model drew in the glass (brief ch. 6: only a faint reflection). Writes <hero_out>.json with each region's removed energy."""
import json
import sys

import cv2
import numpy as np
from PIL import Image

lin = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - 0.055)


def nblur(img, w, s):
    num = cv2.GaussianBlur(img * w[..., None], (0, 0), s)
    den = cv2.GaussianBlur(w, (0, 0), s)
    return num / np.maximum(den[..., None], 1e-5)


def main(src, dst, regions):
    H8 = np.asarray(Image.open(src).convert("RGB"))
    H = lin(H8.astype(np.float32) / 255)
    h, w = H.shape[:2]
    out = H.copy()
    rec = []
    for r in regions:
        x0, y0, x1, y1 = r["box"]
        keep = float(r.get("keep", 0.0))
        pad = int(3 * r.get("sigma_fill", 40))
        X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(w, x1 + pad), min(h, y1 + pad)
        sub = H[Y0:Y1, X0:X1]
        yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
        inside = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
        fs = r.get("feather_px", [30, 30, 30, 8])            # left, top, right, bottom
        f = np.minimum.reduce([(xx - x0) / fs[0], (yy - y0) / fs[1], (x1 - 1 - xx) / fs[2], (y1 - 1 - yy) / fs[3]])
        feather = np.clip(f, 0, 1)
        feather = feather * feather * (3 - 2 * feather)
        prot = np.zeros_like(inside)
        for q in r.get("protect", []):
            prot |= (xx >= q[0]) & (xx < q[2]) & (yy >= q[1]) & (yy < q[3])
        feather = np.where(prot, 0.0, feather)
        wout = ((~inside) & (~prot)).astype(np.float32)
        if r.get("fill_exclude_below"):
            wout = np.where(yy >= y1, 0.0, wout).astype(np.float32)
        fill = nblur(sub, wout, float(r.get("sigma_fill", 40)))
        lp = cv2.GaussianBlur(sub, (0, 0), float(r.get("sigma_lp", 6)))
        excess = np.clip(lp - fill, 0, None)
        # multiplicative: the light scaled the plaster's texture, so it is divided out (a subtraction leaves the texture's contrast
        # lit while its mean drops: dark speckle)
        ratio = np.clip(fill / np.maximum(lp, 1e-5), 0.02, 1.0)
        k = (1 - keep) * feather[..., None]
        new = sub * (1 - k * (1 - ratio))
        out[Y0:Y1, X0:X1] = np.clip(new, 0, 1)
        rec.append(dict(name=r.get("name"), box=r["box"], keep=keep, removed_lin_sum=round(float((sub - new).sum()), 2),
                        excess_p99=round(float(np.percentile(excess[inside], 99)), 4), ratio_p1=round(float(np.percentile(ratio[inside], 1)), 3)))
    o8 = np.clip(np.rint(srgb(out) * 255), 0, 255).astype(np.uint8)
    Image.fromarray(o8).save(dst)
    json.dump(dict(src=src, regions=rec), open(dst[:-4] + ".json", "w"), indent=1)
    print(json.dumps(rec))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], json.loads(sys.argv[3]))
