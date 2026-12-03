#!/usr/bin/env python3
"""owner_sheet.py <ed5.png> <ed6.png> <out.jpg>: the one-page sheet for the owner (brief ch. 1): ed5 and ed6 side by side, three
close-ups of ed6, the question and the three points to judge. Hebrew set right to left (Pillow with raqm). 0 tokens."""
import sys
from PIL import Image, ImageDraw, ImageFont

ed5, ed6, out = sys.argv[1:4]
W = 2400
M = 40
BG = (246, 243, 238)
INK = (34, 31, 29)
MUTE = (110, 104, 98)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
f_t, f_h, f_b, f_s = ImageFont.truetype(FB, 44), ImageFont.truetype(FB, 32), ImageFont.truetype(F, 30), ImageFont.truetype(F, 24)
a = Image.open(ed5).convert("RGB")
b = Image.open(ed6).convert("RGB")
iw = (W - 3 * M) // 2
ih = round(iw * a.height / a.width)
crops = [((150, 430, 650, 830), "הפנס"), ((900, 860, 1870, 1200), "הכריות"), ((1500, 1180, 2752, 1536), "השטיח והעציץ")]
cw = (W - 4 * M) // 3
ch = 330
H = 150 + ih + 70 + ch + 60 + 520
sheet = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(sheet)
R = W - M


def rtl(y, text, font, fill=INK):
    d.text((R, y), text, font=font, fill=fill, anchor="ra", direction="rtl", language="he")


rtl(40, "הסלון היפני · פריים השער · 2026-12-03", f_t)
rtl(100, "עריכה אחת של ed5 ותיקון אחד (800 טוקנים). ed5 נשאר כמו שהוא.", f_s, MUTE)
y = 150
sheet.paste(b.resize((iw, ih), Image.LANCZOS), (M, y))                 # ed6 on the left of the page = second in reading order (RTL)
sheet.paste(a.resize((iw, ih), Image.LANCZOS), (2 * M + iw, y))        # ed5 on the right = first in reading order
d.text((2 * M + iw + iw - 10, y + ih + 12), "לפני: ed5", font=f_h, fill=INK, anchor="ra", direction="rtl", language="he")
d.text((M + iw - 10, y + ih + 12), "אחרי: ed6, השער", font=f_h, fill=INK, anchor="ra", direction="rtl", language="he")
y += ih + 70
for k, (box, lab) in enumerate(crops[::-1]):                           # right to left: lantern first
    c = b.crop(box)
    s = min(cw / c.width, ch / c.height)
    c = c.resize((round(c.width * s), round(c.height * s)), Image.LANCZOS)
    x = M + k * (cw + M)
    sheet.paste(c, (x + (cw - c.width) // 2, y))
    d.text((x + (cw + c.width) // 2 - 6, y + c.height + 8), lab, font=f_s, fill=MUTE, anchor="ra", direction="rtl", language="he")
y += ch + 60
rtl(y, "שאלה אחת: האם זו השפה? אם כן, הפלייט מתחיל.", f_h)
y += 60
pts = [
    "(א) פנס נייר אורז אובלי שטוח, 40×22, במקום פנס הקפלים: לפנס הקפלים ולפנס המשי אין CE מוצהר ואין מרווח, ולכן הם לא לקנייה (FB43).",
    "(ב) ממלא המקום של השטיח: אריגה שטוחה בגוון אבן, בלי מסגרת ובלי דוגמה, 240×340. באתר הוא מסומן \"בקרוב\", והעמדה בנויה כגלגל לשטיחי שותפים.",
    "(ג) פריים הסיור יהיה רחב יותר, לפי תוכנית הבית. ה-clay מראה שהקיר הימני יוצא מהפריים, ולכן השלישייה תעבור לקיר שמעל הספה.",
    "     עד שיהיו זכויות בכתב, באתר הציבורי אין עליה תמונה.",
]
for p in pts:
    rtl(y, p, f_b)
    y += 50
y += 10
rtl(y, "עוד בשער: סט הכריות A (פשתן, אפור כהה ומותנית בטחב), סט התה יצא, והעציץ הוא כד הבטון המצולע שלנו. השמיכה על המשענת נשארת.", f_s, MUTE)
y += 40
rtl(y, "בפנס ובכריות לא השתמשנו בתמונת ספק: הם נוצרו מתיאור בכתב בלבד. העציץ מצילום הסטודיו שלנו. בדיקת פיקסלים של ספק: נקי.", f_s, MUTE)
sheet = sheet.crop((0, 0, W, y + 60))
sheet.save(out, quality=90)
print(out, sheet.size)
