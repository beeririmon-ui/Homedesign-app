#!/usr/bin/env python3
"""pixprep_fix1.py: the crops for the supplier-pixel gate of every changed product layer (x1, a x3 Lanczos crop, the raw return)."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fixlib as F  # noqa: E402

OUT = sys.argv[1]
man = F.manifest("manifest-fix1.json")
E = {e["slot"]: e for e in man["layers"]}
CARD = {"pendant": "ceiling-light-aliexpress-flat-oval-paper-lantern-shade-40", "accent-sconces": "accent-sconces-aliexpress-travertine-cylinder-walnut-choice",
        "planter": "planter-cj-cement-ribbed-belly", "floor-lamp": "floor-lamp-aliexpress-wenyun-walnut-tripod-tube-415208",
        "tray": "nightstand-tray-cj-black-walnut-rect-tray", "candle-holders": "candle-holders-aliexpress-matte-black-iron-pillar-set2",
        "bowl": "bowl-cj-burnt-paulownia-footed-bowl-23-living", "cushions": "cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master",
        "vase": "vase-cj-black-matte-stoneware-jar-30-style4", "vase-589009": "vase-aliexpress-vintage-distressed-clay-vase-589009-l"}
items = []
for slot, card in CARD.items():
    p = E["vase"]["layer"].replace("vase-cj-black-matte-stoneware-jar-30-style4", "vase-aliexpress-vintage-distressed-clay-vase-589009-l") if slot == "vase-589009" else E[slot]["layer"]
    L = F.rgba(os.path.join(F.M0J, p))
    ys, xs = np.nonzero(L[..., 3] > 0)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    c = L[y0:y1, x0:x1]
    F.save(c, f"{OUT}/{slot}-x1.png")
    F.save(cv2.resize(c, None, fx=3, fy=3, interpolation=cv2.INTER_LANCZOS4), f"{OUT}/{slot}-x3.png")
    items.append([slot, card, [int(x0), int(y0), int(x1), int(y1)]])
# the raw returns: the region of each product in the edit's own pixels (no alpha: the whole crop)
raws = {"floor-lamp": ("dl/f1-r1.jpg", (1520, 680, 1200), (1880, 700, 2110, 1330)),
        "tray": ("dl/f2-r1.jpg", (640, 960, 960), (1100, 1230, 1370, 1295)),
        "candle-holders": ("dl/f2-r1.jpg", (640, 960, 960), (1140, 1150, 1340, 1275)),
        "bowl": ("dl/f2-r1.jpg", (640, 960, 960), (780, 1170, 980, 1275))}
for slot, (f, (cx, cy, cw), (bx0, by0, bx1, by1)) in raws.items():
    R = F.rgb(os.path.join(F.FIX, f))
    s = R.shape[1] / cw
    r = R[int((by0 - cy) * s):int((by1 - cy) * s), int((bx0 - cx) * s):int((bx1 - cx) * s)]
    F.save(r, f"{OUT}/{slot}-raw.png")
json.dump(items, open(f"{OUT}/items.json", "w"))
print(len(items), "layers +", len(raws), "raw crops")
