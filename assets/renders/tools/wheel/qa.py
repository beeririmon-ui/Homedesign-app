"""qa.py <room> <out.jpg> '<json>': the QA sheet: per slot, the default and each option, the display canvas at x1 (frame scale: 1920/2565)
and x2 (canvas x ~1.5) around the slot; json: {"slots": [{"slot": s, "box": [x0,y0,x1,y1], "opts": [name...]}], "title": str}"""
import sys, json, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import os as _o; sys.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))  # this folder's tools
import edit as ED
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
F_ = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 14)
room, out, J = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
r, pre, disp = ED.room_cache(room)
fs = 1920 / (r.frame_box[2] - r.frame_box[0])
rows = []
for s in J['slots']:
    x0, y0, x1, y1 = s['box']
    cols = [('default', disp)]
    for n in s['opts']:
        cols.append((n, np.load(f'{ED.WR}/rooms/{room}/frames/{n}-canvas.npz')['disp']))
    tiles = []
    for lab, c in cols:
        sub = c[y0:y1, x0:x1]
        t1 = cv2.resize(sub, None, fx=fs, fy=fs, interpolation=cv2.INTER_AREA)
        t2 = cv2.resize(sub, None, fx=fs * 2, fy=fs * 2, interpolation=cv2.INTER_CUBIC)
        h = t2.shape[0] + 22
        im = Image.new('RGB', (t1.shape[1] + t2.shape[1] + 8, h), (250, 248, 244))
        im.paste(Image.fromarray(t1), (0, 22)); im.paste(Image.fromarray(t2), (t1.shape[1] + 8, 22))
        ImageDraw.Draw(im).text((2, 2), f"{s['slot']}: {lab}   x1 | x2", fill=(0, 0, 0), font=F_)
        tiles.append(im)
    w = sum(t.width for t in tiles) + 10 * len(tiles); h = max(t.height for t in tiles)
    row = Image.new('RGB', (w, h), (255, 255, 255)); x = 0
    for t in tiles:
        row.paste(t, (x, 0)); x += t.width + 10
    rows.append(row)
W = max(r_.width for r_ in rows)
sheet = Image.new('RGB', (W, sum(r_.height for r_ in rows) + 40 + 10 * len(rows)), (236, 232, 226))
ImageDraw.Draw(sheet).text((8, 10), J.get('title', room), fill=(0, 0, 0), font=F_)
y = 40
for r_ in rows:
    sheet.paste(r_, (0, y)); y += r_.height + 10
sheet.save(out, quality=88)
print(out, sheet.size)
