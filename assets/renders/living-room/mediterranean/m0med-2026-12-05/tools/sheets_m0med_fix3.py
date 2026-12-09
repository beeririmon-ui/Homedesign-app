"""sheets_m0med_fix3.py <m0med_dir> <fix3_scratch>: the cushion wheel sheet of fix3, cushions-wheel-m0med-fix3.jpg (0 tokens).
Row 1: the bench at x1 (canvas 1240-2290 x 820-1411) for the approved fix2 set A, the fix3 set A, B and C (B and C on the fix3 frame);
row 2: the cushions at x2; row 3: the studio tiles (set B made; A and C missing, with the reason). Repo files only, plus the scratch
stacks written by publish_m0med_fix3.py (which are composed from the repo files)."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
M, FX = sys.argv[1], sys.argv[2]
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
INK, MUTE, BG = (34, 30, 26), (110, 100, 90), (250, 247, 242)
f = lambda s: ImageFont.truetype(F, s)
W = os.path.join(FX, "work")
cols = [("set A, fix2 (approved, before FB57)", os.path.join(W, "stack-public-fix2.png")),
        ("set A, fix3 (FB57: Earthy Orange + olive lumbar)", os.path.join(W, "stack-public-fix3.png")),
        ("set B (florals ...795)", os.path.join(W, "stack-set-B-on-fix3.png")),
        ("set C", os.path.join(W, "stack-set-C-on-fix3.png"))]
cw = 640
r1 = (1240, 820, 2290, 1411); r2 = (1320, 930, 1780, 1180)
h1 = round(cw * (r1[3] - r1[1]) / (r1[2] - r1[0])); h2 = round(cw * (r2[3] - r2[1]) / (r2[2] - r2[0]))
sheet = Image.new("RGB", (cw * 4 + 50, 70 + h1 + 40 + h2 + 40 + 420 + 30), BG)
d = ImageDraw.Draw(sheet)
d.text((10, 12), "M0-MED cushion wheel, fix3 (FB57) - not QA'd, HD_PUBLIC=0 only. RND2 0; set A dE00 1.4 / 1.2; pix no copy", fill=INK, font=f(22))
d.text((10, 42), "row 1: the bench x1 / row 2: the cushions x2 / row 3: the studio stills", fill=MUTE, font=f(16))
y = 70
for i, (lab, p) in enumerate(cols):
    im = Image.open(p).convert("RGB")
    x = 10 + i * (cw + 10)
    sheet.paste(im.crop(r1).resize((cw, h1), Image.LANCZOS), (x, y))
    sheet.paste(im.crop(r2).resize((cw, h2), Image.LANCZOS), (x, y + h1 + 40))
    d.text((x, y + h1 + 8), lab, fill=INK, font=f(16))
y3 = y + h1 + 40 + h2 + 40
tiles = [("set A: no still - failed the unit gate twice (r5 flux, r6 nano); stopped", None),
         ("set B: set-B-fix3.png (pair of floral covers, rust cover, blanket)",
          "/home/user/homedesign-app/assets/renders/wheel-studio/mediterranean/living-room/cushions/set-B-fix3.png"),
         ("set C: not shot - the cap 6,060 (6,050 spent)", None)]
for i, (lab, p) in enumerate(tiles):
    x = 10 + (i + 1) * (cw + 10)
    if p:
        sheet.paste(Image.open(p).convert("RGB").resize((400, 400), Image.LANCZOS), (x, y3))
    else:
        d.rectangle((x, y3, x + 400, y3 + 400), outline=MUTE, width=2)
    d.text((x, y3 + 404), lab, fill=INK, font=f(14))
out = os.path.join(M, "cushions-wheel-m0med-fix3.jpg")
assert not os.path.exists(out), out
sheet.save(out, quality=88)
print(out, sheet.size)
