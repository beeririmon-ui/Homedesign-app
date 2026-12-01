"""branchmask.py <name> <box json canvas> <mouth [x,y]> : the whole filler branch of a vase edit (pre-refit, canvas coords): green leaves
(Lab a* below the wall's by > da) that differ from the room, closed to bridge the stems, the components that reach the mouth; added to the
current vmask (the body). The wall shadows the edit drew are grey (no a* shift) and stay out."""
import sys, json, numpy as np, cv2
from PIL import Image
import os as _o; sys.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))  # this folder's tools
import edit as ED
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
name = sys.argv[1]; bb = json.loads(sys.argv[2]); mouth = json.loads(sys.argv[3]); da = float(sys.argv[4]) if len(sys.argv) > 4 else 3.0
m = ED.J(ED.meta_path(name)); x0, y0, x1, y1 = m['crop']
E = np.clip(np.load(f'{ED.WR}/ret/{name}-reg.npz')['w1'], 0, 255).astype(np.uint8)
full = np.zeros((1530, 2720, 3), np.uint8); full[y0:y1, x0:x1] = E
lab = cv2.cvtColor(full.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)
bx = np.zeros((1530, 2720), bool); bx[bb[1]:bb[3], bb[0]:bb[2]] = True
a_wall = float(np.median(lab[..., 1][bx]))
green = bx & (lab[..., 1] < a_wall - da)
if len(sys.argv) > 5:       # changed against the room without the slot (the trees through a window stay out)
    r_, pre_, disp_ = ED.room_cache(m['room'])
    i_ = r_.idx(m['slot'])[0]
    _, dwo = r_.compose(drop=(i_,))
    dif = np.abs(cv2.GaussianBlur(full.astype(np.float32), (0, 0), 1.0) - cv2.GaussianBlur(dwo.astype(np.float32), (0, 0), 1.0)).max(2) / 255
    changed = dif > float(sys.argv[5])
    green &= changed
# the stems: darker than the wall and thin; bridge them by closing the green mask
dark = bx & (lab[..., 0] < np.median(lab[..., 0][bx]) - 12)
if len(sys.argv) > 5:
    dark &= changed
g = (green | (dark & cv2.dilate(green.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool))).astype(np.uint8)
g = cv2.morphologyEx(g, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
n, lb, st, _ = cv2.connectedComponentsWithStats(g, 8)
keep = np.zeros_like(g, bool)
mx, my = mouth
for i in range(1, n):
    ys, xs = np.nonzero(lb == i)
    if st[i, cv2.CC_STAT_AREA] >= 15:
        keep |= lb == i
keep = cv2.dilate(keep.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & bx
vp = f'{ED.WR}/rooms/{m["room"]}/opt/{name}-vmask.png'
vm = np.asarray(Image.open(vp).convert('L')) > 127
out = vm | keep
Image.fromarray(out.astype(np.uint8) * 255).save(vp.replace('-vmask.png', '-bmask.png'))
ys, xs = np.nonzero(keep); print(name, 'a_wall', round(a_wall, 2), 'branch px', int(keep.sum()), 'bbox', [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], 'components', n - 1)
