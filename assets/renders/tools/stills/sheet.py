"""sheet.py <room> <out.jpg> <x2grid.jpg>: the room's contact sheet (x1 512 in the 0.48 circle | x2 crop at the product's upper-left edge, the
numbers) and a compact x2 grid of edge crops for the eye check (scratch)"""
import sys, glob, os, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 15); FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import ST  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
room = sys.argv[1]
fs = sorted(f for f in glob.glob(f'{ST}/out/{room}__*.png') if not f.endswith(('-mask.png', '-alpha.png', '-gaps.png')))
W, H = 1054, 582; C = 3
s = Image.new('RGB', (W * C + 20, H * ((len(fs) + C - 1) // C) + 60), (236, 232, 226)); d = ImageDraw.Draw(s)
d.text((12, 14), f'Warm-modern studio stills, {room}, 2026-12-01: x1 (512, the 0.48 circle) | x2 detail. Not QA\'d.', fill=(0, 0, 0), font=FB)
g = Image.new('RGB', (6 * 260, ((len(fs) + 5) // 6) * 274), 'white'); gd = ImageDraw.Draw(g)
for i, f in enumerate(fs):
    stem = os.path.basename(f)[:-4]; ck = json.load(open(f'{ST}/out/{stem}-check.json')); im = Image.open(f).convert('RGB')
    m = np.asarray(Image.open(f'{ST}/out/{stem}-mask.png')) > 127; ys, xs = np.nonzero(m)
    cx, cy = int(xs.min() + (xs.max() - xs.min()) * 0.25), int(ys.min() + (ys.max() - ys.min()) * 0.2)
    x0, y0 = min(max(cx - 128, 0), 768), min(max(cy - 128, 0), 768)
    crop = im.crop((x0, y0, x0 + 256, y0 + 256))
    cell = Image.new('RGB', (W - 10, H - 10), 'white'); cd = ImageDraw.Draw(cell)
    cell.paste(im.resize((512, 512), Image.LANCZOS), (0, 50)); cd.ellipse([10, 60, 502, 552], outline=(205, 195, 185))
    cell.paste(crop.resize((512, 512), Image.LANCZOS), (522, 50))
    cd.text((4, 4), stem.split('__')[1], fill=(20, 20, 20), font=FB)
    cd.text((4, 27), f"dE00 {ck['de00_exposure_matched']} (exp.)  edge {ck['edge_10_90_px']} px  ring>+1L {ck['ring_px_lighter_1L']}  r {ck['product_rmax']}  shadow {ck['shadow_rmax_p999']}", fill=(90, 90, 90), font=F)
    s.paste(cell, (10 + (i % C) * W, 50 + (i // C) * H))
    gx, gy = (i % 6) * 260, (i // 6) * 274
    g.paste(crop.resize((256, 256), Image.NEAREST) if False else crop, (gx, gy + 16)); gd.text((gx + 2, gy + 1), stem.split('__')[1][:30], fill=(0, 0, 0), font=F)
s.save(sys.argv[2], quality=88); g.save(sys.argv[3], quality=90); print(len(fs), s.size, g.size)
