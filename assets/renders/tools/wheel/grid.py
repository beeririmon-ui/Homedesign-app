"""grid.py <name> <out> x0 y0 x1 y1 [k] [step]: the registered edit (or 'canvas:<room>' for the current stack) at xk with a canvas-px grid"""
import sys, json, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import WR  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
name, out = sys.argv[1:3]; bx = list(map(int, sys.argv[3:7])); k = int(sys.argv[7]) if len(sys.argv) > 7 else 3; step = int(sys.argv[8]) if len(sys.argv) > 8 else 10
m = json.load(open(f'{WR}/send/{name}.json')); x0, y0 = m['crop'][:2]
E = np.clip(np.load(f'{WR}/ret/{name}-reg.npz')['w1'], 0, 255).astype(np.uint8)
sub = E[bx[1] - y0:bx[3] - y0, bx[0] - x0:bx[2] - x0]
im = Image.fromarray(cv2.resize(sub, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC))
d = ImageDraw.Draw(im)
f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 11)
for X in range((bx[0] // step + 1) * step, bx[2], step):
    c = (0, 120, 255) if X % 50 else (255, 0, 0)
    d.line([((X - bx[0]) * k, 0), ((X - bx[0]) * k, im.height)], fill=c + (0,), width=1)
    if X % 50 == 0: d.text(((X - bx[0]) * k + 2, 2), str(X), fill=(255, 0, 0), font=f)
for Y in range((bx[1] // step + 1) * step, bx[3], step):
    c = (0, 120, 255) if Y % 50 else (255, 0, 0)
    d.line([(0, (Y - bx[1]) * k), (im.width, (Y - bx[1]) * k)], fill=c, width=1)
    if Y % 50 == 0: d.text((2, (Y - bx[1]) * k + 2), str(Y), fill=(255, 0, 0), font=f)
im.save(out)
