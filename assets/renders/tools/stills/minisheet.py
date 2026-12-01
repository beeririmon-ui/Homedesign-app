"""minisheet.py <out.jpg> <TH> <card:i,j,k> ...: a compact sheet of supplier photos (scratch only)"""
import sys, json, os
from PIL import Image, ImageDraw, ImageFont
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import ST as WR  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 12)
out, TH = sys.argv[1], int(sys.argv[2]); rows = []
for a in sys.argv[3:]:
    c, ids = a.split(':'); ids = [int(x) for x in ids.split(',')]
    tiles = []
    for i in ids:
        f = f'{WR}/sup/{c}/{i:02d}.jpg'
        if not os.path.exists(f): continue
        im = Image.open(f).convert('RGB'); im.thumbnail((TH, TH)); tiles.append((i, im))
    w = max(240, sum(t.width + 4 for _, t in tiles)); r = Image.new('RGB', (w, TH + 16), 'white'); d = ImageDraw.Draw(r)
    d.text((2, 1), c[:60], fill=(0, 0, 0), font=F); x = 0
    for i, t in tiles:
        r.paste(t, (x, 16)); d.text((x + 2, 18), f'#{i}', fill=(200, 0, 0), font=F); x += t.width + 4
    rows.append(r)
cols = 2; W = max(r.width for r in rows) + 10
H = (TH + 22) * ((len(rows) + 1) // cols)
s = Image.new('RGB', (W * cols, H), (230, 226, 220))
for k, r in enumerate(rows):
    s.paste(r, ((k % cols) * W, (k // cols) * (TH + 22)))
s.save(out, quality=84); print(s.size)
