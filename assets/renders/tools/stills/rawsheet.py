"""rawsheet.py <dir> <out.jpg> [T]: the raws of a room in one grid, labelled (scratch)"""
import sys, glob, os
from PIL import Image, ImageDraw, ImageFont
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
fs = sorted(glob.glob(os.path.join(sys.argv[1], '*-r[0-9]*.*'))); T = int(sys.argv[3]) if len(sys.argv) > 3 else 300; C = 6
s = Image.new('RGB', (C * T, ((len(fs) + C - 1) // C) * (T + 16)), 'white'); d = ImageDraw.Draw(s)
for i, f in enumerate(fs):
    x, y = (i % C) * T, (i // C) * (T + 16)
    s.paste(Image.open(f).convert('RGB').resize((T, T)), (x, y + 16)); d.text((x + 3, y + 1), os.path.basename(f)[:40], fill=(0, 0, 0), font=F)
s.save(sys.argv[2], quality=85); print(len(fs), s.size)
