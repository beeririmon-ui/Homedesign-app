"""trim_returns_fb124.py: 0 calls. Mediterranean W0 (FB124): the edit drew the two lunette corner returns down to about row
112 of 1530; the clay draws their bottom (2.40 m) at row 30. Each return strip (with a margin) is moved up by `shift` px:
out[y] = edit[y + shift] in the strip, feathered back into the untouched image below row `y1` and at the strip's sides.
The wall under a return is plain plaster with a vertical corner line, so the moved strip stays continuous. No stretch.

usage: python3 scripts/render/trim_returns_fb124.py <in png> <out png> [--shift 82] [--y1 130]
"""
import argparse
import json

import cv2
import numpy as np

STRIPS = [(545, 722), (2005, 2175)]   # x ranges (2720 wide) round the two returns, measured on plate-fb124-e1.png

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('dst')
ap.add_argument('--shift', type=int, default=82)
ap.add_argument('--y1', type=int, default=130)
a = ap.parse_args()
im = cv2.imread(a.src).astype(np.float32)
out = im.copy()
h, w = im.shape[:2]
mv = np.empty_like(im)
mv[:h - a.shift] = im[a.shift:]
mv[h - a.shift:] = im[-1:]
al = np.zeros((h, w), np.float32)
for x0, x1 in STRIPS:
    al[:a.y1, x0:x1] = 1
al = cv2.GaussianBlur(al, (0, 0), 6)
al[:a.y1 - 20] = np.where(al[:a.y1 - 20] > 0.5, 1, al[:a.y1 - 20])
out = im * (1 - al[..., None]) + mv * al[..., None]
cv2.imwrite(a.dst, np.clip(out + .5, 0, 255).astype(np.uint8))
json.dump(dict(tool='scripts/render/trim_returns_fb124.py', src=a.src, shift=a.shift, y1=a.y1, strips=STRIPS),
          open(a.dst[:-4] + '.json', 'w'), indent=1)
print('ok', a.dst)
