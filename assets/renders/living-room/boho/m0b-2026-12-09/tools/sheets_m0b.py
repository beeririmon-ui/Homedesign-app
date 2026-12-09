import cv2, numpy as np, os
from PIL import Image, ImageDraw, ImageFont
S3 = '/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/m0-b/s3'; O = f'{S3}/final'; os.makedirs(O, exist_ok=True)
pub = {k: cv2.imread(f'{S3}/comp-public-{k}.png') for k in ('r1', 'r2', 'r3')}; its = {k: cv2.imread(f'{S3}/comp-internal-{k}.png') for k in ('r1', 'r2', 'r3')}
h = cv2.imread(f'{S3}/out/hero-HB.png'); pl = cv2.imread(f'{S3}/out/plate-PB2.png')
cv2.imwrite(f'{O}/default-frame-m0b.png', cv2.resize(pub['r1'], (1920, 1080), interpolation=cv2.INTER_AREA))
cv2.imwrite(f'{O}/default-frame-m0b-internal.png', cv2.resize(its['r1'], (1920, 1080), interpolation=cv2.INTER_AREA))
def cr(im, b, hh=330): c = im[b[1]:b[3], b[0]:b[2]]; return cv2.resize(c, (int(hh * c.shape[1] / c.shape[0]), hh), interpolation=cv2.INTER_AREA)
row1 = np.hstack([cr(im, (1000, 1000, 1700, 1480)) for im in (h, its['r1'], its['r2'], its['r3'])])
row2 = np.hstack([cr(im, b) for im, b in ((h, (1250, 560, 2050, 960)), (pl, (1250, 560, 2050, 960)), (its['r1'], (1250, 560, 2050, 960)), (h, (560, 1250, 1500, 1530)))])
W = max(row1.shape[1], row2.shape[1]); pad = lambda x: np.pad(x, ((0, 0), (0, W - x.shape[1]), (0, 0)))
cv2.imwrite(f'{O}/qa-sheet-m0b.jpg', np.vstack([pad(row1), pad(row2)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
# owner sheet, Hebrew (RTL by token reversal)
def rtl(s): return ' '.join(t if any(c.isdigit() or c.isascii() and c.isalpha() for c in t) else t[::-1] for t in reversed(s.split(' ')))
F = lambda n: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', n); FB = lambda n: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)
img = Image.fromarray(cv2.cvtColor(cv2.resize(pub['r1'], (1600, 900), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)); Wd = 1600
L = [('הסלון הבוהו: פריים הסיור M0-B (גרסת הגיבור, בלי השלישייה)', FB(34), (30, 30, 30)),
 ('למכירה: 14 מוצרים ב-11 עמדות (סט הכריות הוא 4)', F(28), (30, 90, 40)),
 ('וילון קנים, זוג מנורות קיר, קישוט קיר, עציץ, כיסוי ספה, ארבע כריות ושמיכה, סל, ראנר, מגש, פמוטים, קערה', F(22), (60, 60, 60)),
 ('עדיין לא למכירה: 1 (התלויה)    בקרוב: 1 (השטיח, ממלא מקום)    בפנימי בלבד: השלישייה', F(26), (140, 70, 20)),
 ('גלגל הדוגמה: ראנר, 3 וריאציות (מקרמה, פס קפה, קרמל). מצב הדוגמה אינו מוכן: ראו ממצא פתוח', F(24), (150, 30, 30)),
 ('השתנה מול fin7: מראה (דלתות משמאל), 24 מ"מ, שטיח בקרוב, בלי פוף ואגרטל', F(22), (60, 60, 60))]
canvas = Image.new('RGB', (Wd, 900 + 70 + 52 * len(L)), (250, 247, 241)); canvas.paste(img, (0, 0)); d = ImageDraw.Draw(canvas); y = 920
for t, f, c in L:
    s = rtl(t); w = d.textlength(s, font=f); d.text((Wd - 40 - w, y), s, font=f, fill=c); y += 52
canvas.save(f'{O}/owner-sheet-m0b.jpg', quality=90); print('sheets ok')
