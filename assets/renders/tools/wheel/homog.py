"""homog.py <name> <new name> '<json src pts canvas>' '<json dst pts canvas>' <mask file>: a flat object on the floor drawn at the wrong size,
warped by the homography src quad -> dst quad (the default's outline) over the room without the slot; the result is a new registered
edit (ret/<new>-reg.npz) and its warped mask, cut as usual. Recorded in the meta."""
import sys, json, shutil, numpy as np, cv2
from PIL import Image
import os as _o; sys.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))  # this folder's tools
import edit as ED
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
name, new, src, dst, mf = sys.argv[1], sys.argv[2], json.loads(sys.argv[3]), json.loads(sys.argv[4]), sys.argv[5]
m = ED.J(ED.meta_path(name)); x0, y0, x1, y1 = m['crop']
r, pre, disp = ED.room_cache(m['room']); i = r.idx(m['slot'])[0]
_, wo = r.compose(drop=(i,))
E = np.load(f'{ED.WR}/ret/{name}-reg.npz')['w1']
Ef = wo.astype(np.float32).copy(); Ef[y0:y1, x0:x1] = E
M = (np.asarray(Image.open(mf).convert('L')) > 127).astype(np.float32)
H = cv2.getPerspectiveTransform(np.float32(src), np.float32(dst))
ca = cv2.GaussianBlur(M, (0, 0), 0.6)
prem = np.concatenate([Ef * ca[..., None], ca[..., None]], 2)
wp = cv2.warpPerspective(prem, H, (2720, 1530), flags=cv2.INTER_LINEAR, borderValue=0)
wa = np.clip(wp[..., 3], 0, 1)
out = wo.astype(np.float32) * (1 - wa[..., None]) + wp[..., :3]
core = (wa > 0.5).astype(np.uint8) * 255
np.savez_compressed(f'{ED.WR}/ret/{new}-reg.npz', w1=out[y0:y1, x0:x1].astype(np.float32), A=np.load(f'{ED.WR}/ret/{name}-reg.npz')['A'])
Image.fromarray(core).save(f'{ED.WR}/rooms/{m["room"]}/opt/{new}-hmask.png')
for ext in ('.png', '-crop.png'):
    shutil.copyfile(f'{ED.WR}/send/{name}{ext}', f'{ED.WR}/send/{new}{ext}')
m2 = dict(m); m2['name'] = new; m2['homography'] = dict(from_edit=name, src_quad=src, dst_quad=dst, H=[[round(float(v), 6) for v in row] for row in H],
                                                       why='the edit drew the 40 x 60 mat about 1.5x the default\'s footprint; warped onto the default\'s outline (same card, same size)')
json.dump(m2, open(ED.meta_path(new), 'w'), indent=1)
ys, xs = np.nonzero(core); print('warped mat bbox', [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], 'px', int((core > 0).sum()))
