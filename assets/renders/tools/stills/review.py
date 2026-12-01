"""review.py <room> <out.jpg> [extra raw files...]: the finals at x1 (256 in a 0.48 circle) in one grid, + extra raws (scratch)"""
import sys, glob, os
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 12)
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import ST  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
fs = sorted(f for f in glob.glob(f'{ST}/out/{sys.argv[1]}__*.png') if not f.endswith(('-mask.png', '-alpha.png', '-gaps.png'))) + sys.argv[3:]
T = 256; C = 7
s = Image.new('RGB', (C * T, ((len(fs) + C - 1) // C) * (T + 14)), 'white'); d = ImageDraw.Draw(s)
for i, f in enumerate(fs):
    x, y = (i % C) * T, (i // C) * (T + 14)
    s.paste(Image.open(f).convert('RGB').resize((T, T), Image.LANCZOS), (x, y + 14))
    d.ellipse([x + 5, y + 14 + 5, x + T - 5, y + 14 + T - 5], outline=(210, 200, 190)); d.text((x + 2, y), os.path.basename(f).split('__')[-1][:34], fill=(0, 0, 0), font=F)
s.save(sys.argv[2], quality=88); print(len(fs), s.size)
