"""leafalpha.py <name> '<json {"body_mask": png (pre-refit) or null, "box": [x0,y0,x1,y1]}>': the branch of a vase option layer given a soft,
unmixed alpha (QA 2026-12-01, 'ghost leaves'): outside the vase body, each pixel's alpha from its darkness between the room behind it
(pre-grade, the room without the slot) and the leaf colour (a = (L_bg - L) / (L_bg - L_leaf)); the colour un-mixed with that alpha. Pixels
as light as the wall get no alpha (no pale patches of the edit's own wall around the leaves); the leaves keep their own soft edge."""
import sys, json, numpy as np, cv2
from PIL import Image
import os as _o; sys.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))  # this folder's tools
import edit as ED
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
name = sys.argv[1]; J = json.loads(sys.argv[2])
m = ED.J(ED.meta_path(name)); r, pre, disp = ED.room_cache(m['room']); i = r.idx(m['slot'])[0]
pre_wo, _ = r.compose(drop=(i,))
lp = f'{ED.WR}/rooms/{m["room"]}/opt/{name}-layer.png'
L = np.asarray(Image.open(lp).convert('RGBA')).astype(np.float64)
core = np.asarray(Image.open(f'{ED.WR}/rooms/{m["room"]}/opt/{name}-core.png').convert('L')) > 127
# the body after the refit: the largest solid part of the core below the mouth (rows y >= J['mouth_y'])
body = core.copy(); body[:J['mouth_y']] = False
n, lb, st, _ = cv2.connectedComponentsWithStats(body.astype(np.uint8), 8); body = lb == 1 + int(np.argmax(st[1:, 4]))
body = cv2.dilate(body.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
x0, y0, x1, y1 = J['box']
reg = np.zeros(core.shape, bool); reg[y0:y1, x0:x1] = True; reg &= ~body & (L[..., 3] > 0)
lab = lambda x: cv2.cvtColor((np.clip(x, 0, 255) / 255).astype(np.float32), cv2.COLOR_RGB2Lab)[..., 0].astype(np.float64)
Lpx = lab(L[..., :3]); Lbg = lab(pre_wo.astype(np.float64))
leaf = reg & (L[..., 3] > 250)
L_leaf = float(np.percentile(Lpx[leaf], 8))
a_old = L[..., 3] / 255
a_new = np.clip((Lbg - Lpx) / np.maximum(Lbg - L_leaf, 1), 0, 1)
a_new = np.where(reg, np.minimum(a_new * 1.15, 1) * np.minimum(a_old * 1.0 + 0.0, 1), a_old)
a_new[reg & (a_new < 0.22)] = 0
bg = pre_wo.astype(np.float64)
mix = L[..., :3] * a_old[..., None] + bg * (1 - a_old[..., None])          # what the pixel shows now over the room
rgb = np.where(a_new[..., None] > 0.05, (mix - bg * (1 - a_new[..., None])) / np.maximum(a_new[..., None], 0.05), L[..., :3])
out = L.copy(); out[..., :3] = np.where(reg[..., None], np.clip(rgb, 0, 255), L[..., :3]); out[..., 3] = np.where(reg, a_new * 255, L[..., 3])
out[..., :3] = np.where(out[..., 3:4] > 0, out[..., :3], 0)
Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8), 'RGBA').save(lp)
mm = ED.J(ED.meta_path(name)); mm['cut'].setdefault('fixes', []).append(dict(fix='QA 2026-12-01: the branch alpha unmixed by darkness against the room (tools/leafalpha.py); pale pixels of the edit\'s own wall between the leaves get none', leaf_L=round(L_leaf, 1), branch_px_before=int(reg.sum()), branch_px_after=int((reg & (a_new > 0)).sum())))
json.dump(mm, open(ED.meta_path(name), 'w'), indent=1)
print(json.dumps(mm['cut']['fixes'][-1]))
