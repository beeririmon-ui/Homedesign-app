"""sheets_m0med_fix5.py <m0med_dir>: the cushion wheel sheet of fix5, cushions-wheel-m0med-fix5.jpg (0 tokens; repo files only).
Row 1: the bench at x1 on the fix4 frame (manifest-fix4.json) with sets A (fix3), B and C; row 2: the cushions at x2; row 3: the studio
stills from manifest-wheels-fix5.json (A missing, with the reason)."""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
M = sys.argv[1]
sys.path.insert(0, os.path.join(M, "tools"))
import split_m0med as SP  # noqa: E402
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
INK, MUTE, BG = (34, 30, 26), (110, 100, 90), (250, 247, 242)
f = lambda s: ImageFont.truetype(F, s)
fm = json.load(open(os.path.join(M, "layers", "manifest-fix4.json")))
wm = json.load(open(os.path.join(M, "layers", "manifest-wheels-fix5.json")))
rgb8 = lambda p: np.asarray(Image.open(p).convert("RGB"))
rgba8 = lambda p: np.asarray(Image.open(p).convert("RGBA"))
base = rgb8(os.path.join(M, "layers", fm["base"]))
layers = [(e["slot"], rgba8(os.path.join(M, e["layer"])), rgb8(os.path.join(M, e["shadow"]))) for e in fm["layers"]]
lights = [(l["lamps"][0], rgb8(os.path.join(M, l["file"]))) for l in fm["light"]]
sets = wm["wheels"]["cushions"]["sets"]
cw = 640
r1 = (1240, 820, 2290, 1411); r2 = (1320, 930, 1780, 1180)
h1 = round(cw * (r1[3] - r1[1]) / (r1[2] - r1[0])); h2 = round(cw * (r2[3] - r2[1]) / (r2[2] - r2[0]))
sheet = Image.new("RGB", (cw * 3 + 40, 70 + h1 + 40 + h2 + 40 + 470), BG)
d = ImageDraw.Draw(sheet)
d.text((10, 12), "M0-MED cushion wheel, fix5 (FB60: the set A still) - not QA'd, HD_PUBLIC=0 only. The fix4 frame (F11: the right candle plate restored)", fill=INK, font=f(20))
d.text((10, 42), "row 1: the bench x1 / row 2: the cushions x2 / row 3: the studio stills (A missing: the wheel stays off the site)", fill=MUTE, font=f(16))
for i, k in enumerate(("set-A", "set-B", "set-C")):
    st = sets[k]
    L8 = rgba8(os.path.join(M, st["layer"])); S8 = rgb8(os.path.join(M, st["shadow"]))
    sw = [(s, (L8 if s == "cushions" else L), (S8 if s == "cushions" else S)) for s, L, S in layers]
    im = Image.fromarray(SP.compose(base, sw, lights, skip=("framed-art",)))
    x = 10 + i * (cw + 10)
    sheet.paste(im.crop(r1).resize((cw, h1), Image.LANCZOS), (x, 70))
    sheet.paste(im.crop(r2).resize((cw, h2), Image.LANCZOS), (x, 70 + h1 + 40))
    d.text((x, 70 + h1 + 8), k + (" (default)" if st.get("default") else ""), fill=INK, font=f(16))
    y3 = 70 + h1 + 40 + h2 + 40
    if st.get("studio"):
        sheet.paste(Image.open(os.path.join("/home/user/homedesign-app", st["studio"])).convert("RGB").resize((420, 420), Image.LANCZOS), (x, y3))
        d.text((x, y3 + 424), os.path.basename(st["studio"]), fill=INK, font=f(14))
    else:
        d.rectangle((x, y3, x + 420, y3 + 420), outline=MUTE, width=2)
        d.text((x, y3 + 424), "no still: failed the unit gate (fix3 r5, r6; fix4 r7)", fill=INK, font=f(14))
out = os.path.join(M, "cushions-wheel-m0med-fix5.jpg")
assert not os.path.exists(out), out
sheet.save(out, quality=88)
print(out, sheet.size)
