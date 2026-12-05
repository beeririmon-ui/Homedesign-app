#!/usr/bin/env python3
"""seg_dj.py: a free grok segment map onto the canvas (render-agent, 2026-12-05). 0 tokens. var2 returns each segment as an RGBA crop
of its bounding box (RGB = the image's own pixels, A = the mask); each crop is placed by an exact template match (masked SQDIFF, 0 at
the right place) on the image that was segmented.
  python3.12 -I -B seg_dj.py <image.png|jpg> <segment_map_id> <n_segments> <names.json> <out.npz>
names.json: the list of the segment names in index order. Writes <out.npz> (one bool mask per index, key 'iNN') and <out>.json."""
import json
import os
import sys
import urllib.request

import cv2
import numpy as np
from PIL import Image

img, sid, n, names_p, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5]
names = json.load(open(names_p))
I = np.asarray(Image.open(img).convert("RGB")).astype(np.float32)
H, W = I.shape[:2]
base = f"https://api.var2.ai/storage/v1/object/public/generated-images/segment-maps/09acbcfd-5936-4b44-9775-f842f767bcef/{sid}/"
tmp = os.path.join(os.path.dirname(out), f"seg-{sid[:8]}")
os.makedirs(tmp, exist_ok=True)
masks, rec = {}, []
for i in range(n):
    p = os.path.join(tmp, f"{i}.png")
    if not os.path.exists(p):
        urllib.request.urlretrieve(base + f"{i}.png", p)
    m = np.asarray(Image.open(p)).astype(np.float32)
    rgb, a = m[..., :3], m[..., 3] > 127
    h, w = a.shape
    full = np.zeros((H, W), bool)
    if h == H and w == W:
        full = a
        x = y = 0
        score = 0.0
    else:
        res = cv2.matchTemplate(I, rgb, cv2.TM_SQDIFF_NORMED, mask=np.repeat(a[..., None], 3, 2).astype(np.float32))
        score, _, (x, y), _ = cv2.minMaxLoc(res)
        full[y:y + h, x:x + w] = a
    masks[f"i{i:02d}"] = full
    ys, xs = np.nonzero(full)
    rec.append(dict(i=i, name=names[i], x=int(x), y=int(y), w=int(w), h=int(h), score=round(float(score), 5), px=int(full.sum()),
                    bbox=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else None))
np.savez_compressed(out, **masks)
json.dump(dict(segment_map_id=sid, image=img, segments=rec), open(out[:-4] + ".json", "w"), indent=1)
for r in rec:
    print(r["i"], r["name"], r["bbox"], r["px"], r["score"])
