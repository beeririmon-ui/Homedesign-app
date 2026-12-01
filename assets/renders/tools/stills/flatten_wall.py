"""flatten.py <slot>: 2.1 'flat (+-1.0) on the sides away from the shadow': the backdrop above and to the left of the product (not at its
base: the contact shadow stays) is lifted to no darker than the field - 0.8 L*, with a soft ramp; never lightened above the field. 0 tokens."""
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
if os.path.exists(f'{D}/{slot}-gaps.png'):
    A = np.maximum(A, (np.asarray(Image.open(f'{D}/{slot}-gaps.png')) > 127).astype(np.float32))
L = cv2.cvtColor(rgb, cv2.COLOR_RGB2Lab)
m = A > 0.5
dist = cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5)
field = float(np.median(L[..., 0][dist > 120]))
ys, xs = np.nonzero(m); yb = ys.max()
H, W = m.shape; yy, xx = np.mgrid[0:H, 0:W]
cy = (ys.min() + ys.max()) / 2; cx = (xs.min() + xs.max()) / 2
ang = np.degrees(np.arctan2(yy - cy, xx - cx))
reg = ((ang > -150) & (ang < -40)) | (((ang > 130) | (ang < -150)) & (yy < yb + 5))   # wall-mounted: up and the whole left side
w = cv2.GaussianBlur((reg & (A < 0.02)).astype(np.float32), (0, 0), 10) * (A < 0.02)
lift = np.clip((field - 0.8) - L[..., 0], 0, None) * w
N = L.copy(); N[..., 0] = L[..., 0] + lift
out = np.clip(cv2.cvtColor(N, cv2.COLOR_Lab2RGB), 0, 1)
Image.fromarray(np.clip(np.rint(out * 255), 0, 255).astype(np.uint8)).save(f'{D}/{slot}.png', optimize=True)
rec = dict(flatten_px=int((lift > 0.05).sum()), max_lift=round(float(lift.max()), 2))
json.dump(rec, open(f'{D}/{slot}-flatten.json', 'w')); print(slot, rec)
