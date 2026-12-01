"""colourfix2.py <png> <L_target> <a_target> <b_target> <reason>: a recorded colour fix toward the SKU on the product only
(FB20 precedent: post.colour_fix): L* scaled so the main colour's L* reaches L_target; a*, b* shifted so the main colour reaches
the targets (the texture's own spread kept); the matte's soft edge blends the fix (no rim)"""
import sys, json, numpy as np, cv2
from PIL import Image
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import CODE as _CODE  # noqa: E402
sys.path.insert(0, _o.path.join(_CODE, 'assets/renders/wheel-studio/warm-modern/tools'))
from common import main_colour
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
p, Lt, at, bt, why = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
o = np.asarray(Image.open(p).convert('RGB')).astype(np.float32) / 255
m = np.asarray(Image.open(p.replace('.png', '-mask.png')).convert('L')) > 127
lab = cv2.cvtColor(o, cv2.COLOR_RGB2Lab)
c0 = main_colour(lab, cv2.erode(m.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool))
k = Lt / float(c0[0]); da, db = at - float(c0[1]), bt - float(c0[2])
new = lab.copy(); new[..., 0] = np.clip(new[..., 0] * k, 0, 100); new[..., 1] += da; new[..., 2] += db
w = cv2.GaussianBlur(cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.0)[..., None]
out = cv2.cvtColor(new, cv2.COLOR_Lab2RGB) * w + o * (1 - w)
Image.fromarray(np.clip(np.rint(out * 255), 0, 255).astype(np.uint8)).save(p)
mp = p.replace('.png', '.json'); d = json.load(open(mp))
d['colour_fix'] = dict(fix=f'L* x {k:.3f} (main L* {c0[0]:.1f} -> {Lt}), a* {c0[1]:+.1f} -> {at}, b* {c0[2]:+.1f} -> {bt} (shift)', reason=why)
json.dump(d, open(mp, 'w'), indent=1)
print(d['colour_fix'])
