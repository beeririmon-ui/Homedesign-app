"""vasemask.py <name> '<poly json>' <branch box json> : the vase body (polygon snapped) + the branch (relight-invariant mask, inside the box only)"""
import sys, json, numpy as np, cv2
from PIL import Image
import os as _o; sys.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))  # this folder's tools
import edit as ED
from polycut import snap
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
name = sys.argv[1]; poly = json.loads(sys.argv[2]); bb = json.loads(sys.argv[3])
m = ED.J(ED.meta_path(name)); x0, y0, x1, y1 = m['crop']
E = np.clip(np.load(f'{ED.WR}/ret/{name}-reg.npz')['w1'], 0, 255).astype(np.uint8)
body = snap(E, [[p[0] - x0, p[1] - y0] for p in poly])
full = np.zeros((1530, 2720), bool); full[y0:y1, x0:x1] = body
rm = np.asarray(Image.open(f'{ED.WR}/rooms/{m["room"]}/opt/{name}-rmask.png').convert('L')) > 127
br = np.zeros_like(rm); br[bb[1]:bb[3], bb[0]:bb[2]] = True
full |= rm & br
Image.fromarray(full.astype(np.uint8) * 255).save(f'{ED.WR}/rooms/{m["room"]}/opt/{name}-vmask.png')
ys, xs = np.nonzero(body); print(name, 'body bbox', [int(xs.min() + x0), int(ys.min() + y0), int(xs.max() + x0), int(ys.max() + y0)], 'px', int(full.sum()))
