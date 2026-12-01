"""ovl.py <name> <maskfile canvas> <out> x0 y0 x1 y1 [scale]: the registered edit with the mask outline (red), canvas box"""
import sys, json, numpy as np, cv2
from PIL import Image
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import WR  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
name, mf, out = sys.argv[1:4]; bx = list(map(int, sys.argv[4:8])); k = float(sys.argv[8]) if len(sys.argv) > 8 else 3
m = json.load(open(f'{WR}/send/{name}.json')); x0, y0 = m['crop'][:2]
E = np.clip(np.load(f'{WR}/ret/{name}-reg.npz')['w1'], 0, 255).astype(np.uint8)
mk = np.asarray(Image.open(mf).convert('L')) > 127
if mk.shape[0] != 1530:
    full = np.zeros((1530, 2720), bool); full[y0:y0 + mk.shape[0], x0:x0 + mk.shape[1]] = mk; mk = full
sub = E[bx[1] - y0:bx[3] - y0, bx[0] - x0:bx[2] - x0].copy()
ms = mk[bx[1]:bx[3], bx[0]:bx[2]].astype(np.uint8)
big = cv2.resize(sub, None, fx=k, fy=k, interpolation=cv2.INTER_NEAREST)
mb = cv2.resize(ms, None, fx=k, fy=k, interpolation=cv2.INTER_NEAREST)
edge = mb - cv2.erode(mb, np.ones((3, 3), np.uint8))
big[edge > 0] = [255, 0, 0]
Image.fromarray(big).save(out)
