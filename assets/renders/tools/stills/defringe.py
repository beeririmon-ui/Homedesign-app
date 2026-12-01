"""defringe.py <slot>: the post's un-mixing leaves a cool (blue) fringe where a product meets a warm shadow or backdrop. On the edge
band only (alpha > 0.02, within 4 px of the product's interior), b* and a* may not fall more than 3 below the product's own nearby
interior colour (normalised convolution of the interior, sigma 3 px); nothing else changes. 0 tokens."""
import sys, os, json
import numpy as np, cv2
from PIL import Image
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import ST  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
D = _o.path.join(ST, 'out')
slot = sys.argv[1]
rgb = np.asarray(Image.open(f'{D}/{slot}.png').convert('RGB')).astype(np.float32) / 255
A = np.asarray(Image.open(f'{D}/{slot}-alpha.png')).astype(np.float32) / 255
L = cv2.cvtColor(rgb, cv2.COLOR_RGB2Lab)
inner = cv2.erode((A > 0.98).astype(np.uint8), np.ones((7, 7), np.uint8)).astype(np.float32)
num = [cv2.GaussianBlur(L[..., i] * inner, (0, 0), 3) for i in (1, 2)]
den = np.maximum(cv2.GaussianBlur(inner, (0, 0), 3), 1e-4)
ia, ib = num[0] / den, num[1] / den
din = cv2.distanceTransform((inner == 0).astype(np.uint8), cv2.DIST_L2, 5)
band = (A > 0.02) & (din > 0) & (din <= 6) & (den > 0.02)
if os.path.exists(f'{D}/{slot}-gaps.png'):
    band &= ~(np.asarray(Image.open(f'{D}/{slot}-gaps.png')) > 127)
N = L.copy()
fa = band & (L[..., 1] < ia - 3); fb = band & (L[..., 2] < ib - 3)
N[..., 1] = np.where(fa, ia - 3, L[..., 1]); N[..., 2] = np.where(fb, ib - 3, L[..., 2])
out = np.clip(cv2.cvtColor(N, cv2.COLOR_Lab2RGB), 0, 1)
Image.fromarray(np.clip(np.rint(out * 255), 0, 255).astype(np.uint8)).save(f'{D}/{slot}.png', optimize=True)
rec = dict(defringe_px=dict(a=int(fa.sum()), b=int(fb.sum())))
json.dump(rec, open(f'{D}/{slot}-defringe.json', 'w')); print(slot, rec)
