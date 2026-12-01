"""tightmask.py <name> <body_poly_mask_png> <out_png> [dE_body] [dL_leaf] [da_leaf]: a vase-and-branch mask without the pale 'ghost' leaves and
without the wall rim: the body = its mask AND the edit differs from the room (dE76 > dE_body), holes filled; the branch = the components of the
current mask outside the body whose mean colour is a real leaf (darker than the wall by dL_leaf and greener by da_leaf); pre-refit coords"""
import sys, json, numpy as np, cv2
from PIL import Image
import os as _o; sys.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))  # this folder's tools
import edit as ED
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
name, bodyf, outf = sys.argv[1], sys.argv[2], sys.argv[3]
dEb = float(sys.argv[4]) if len(sys.argv) > 4 else 6.0; dLl = float(sys.argv[5]) if len(sys.argv) > 5 else 8.0; dal = float(sys.argv[6]) if len(sys.argv) > 6 else 3.0
m = ED.J(ED.meta_path(name)); x0, y0, x1, y1 = m['crop']
r, pre, disp = ED.room_cache(m['room']); i = r.idx(m['slot'])[0]
_, dwo = r.compose(drop=(i,))
E = np.clip(np.load(f'{ED.WR}/ret/{name}-reg.npz')['w1'], 0, 255).astype(np.float32) / 255
B = dwo[y0:y1, x0:x1].astype(np.float32) / 255
lE = cv2.cvtColor(E, cv2.COLOR_RGB2Lab); lB = cv2.cvtColor(B, cv2.COLOR_RGB2Lab)
dE = np.sqrt(((cv2.GaussianBlur(lE, (0, 0), 0.8) - cv2.GaussianBlur(lB, (0, 0), 0.8)) ** 2).sum(2))
cur = np.asarray(Image.open(f'{ED.WR}/rooms/{m["room"]}/opt/{name}-bmask.png').convert('L'))[y0:y1, x0:x1] > 127
body0 = np.asarray(Image.open(bodyf).convert('L'))[y0:y1, x0:x1] > 127
if dEb < 0:     # a light vase on a light wall: the colour test cuts into it; the snapped body eroded by |dEb| px instead
    body0 = cv2.erode(body0.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=int(-dEb)).astype(bool)
    body = body0.copy()
else:
    body = body0 & (dE > dEb)
body = cv2.morphologyEx(body.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
n, lb, st, _ = cv2.connectedComponentsWithStats(body, 8); body = (lb == 1 + int(np.argmax(st[1:, 4]))).astype(np.uint8)
ff = np.pad(body.copy(), 1); cv2.floodFill(ff, None, (0, 0), 1); body = (body | (1 - ff[1:-1, 1:-1])).astype(bool)
br = cur & ~cv2.dilate(body0.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
ring = cv2.dilate(cur.astype(np.uint8), np.ones((25, 25), np.uint8)).astype(bool) & ~cv2.dilate(cur.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
Lw, aw = float(np.median(lB[..., 0][ring])), float(np.median(lB[..., 1][ring]))
# pixel level: a real leaf (or stem) is darker than the wall; the ghosts the edit drew are pale
Lb_ = cv2.GaussianBlur(lE[..., 0], (0, 0), 0.7)
# darker than its own local wall in the edit (a black top-hat, 11 px): a thin leaf is, a broad cast shadow is not
bgl = cv2.morphologyEx(Lb_.astype(np.float32), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
br = br & ((bgl - Lb_) > dLl)
br = cv2.morphologyEx(br.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(bool)
n, lb, st, _ = cv2.connectedComponentsWithStats(br.astype(np.uint8), 8)
keep = np.zeros_like(br); dropped = []
for k in range(1, n):
    q = lb == k
    Lm, am = float(lE[..., 0][q].mean()), float(lE[..., 1][q].mean())
    core = q & cv2.erode(q.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    Lc = float(lE[..., 0][core].mean()) if core.any() else Lm
    if q.sum() >= 12 and (aw - am) > dal:
        keep |= q
    else:
        ys, xs = np.nonzero(q); dropped.append(dict(px=int(q.sum()), at=[int(xs.mean() + x0), int(ys.mean() + y0)], L=round(Lc, 1), a=round(am, 1)))
keep = cv2.dilate(keep.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & cur
out = np.zeros((1530, 2720), np.uint8); out[y0:y1, x0:x1] = ((body | keep) * 255).astype(np.uint8)
Image.fromarray(out).save(outf)
print(json.dumps(dict(wall_L=round(Lw, 1), wall_a=round(aw, 1), body_px=int(body.sum()), body0_px=int(body0.sum()), branch_kept_px=int(keep.sum()), dropped=dropped)))
