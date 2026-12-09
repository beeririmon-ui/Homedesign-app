"""check_fix1_m0b.py (stage 5, 0 tokens): ghost count per runner variant, changed files vs the repo, default frames, qa sheet, owner sheet (Hebrew shaped by raqm, direction='rtl')."""
from c3lib_m0b import *
from PIL import Image, ImageDraw, ImageFont
S5 = f'{SP}/s5'; O = f'{S5}/final'; os.makedirs(O, exist_ok=True); REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pub = {k: rd(f'{S5}/comp-public-{k}.png') for k in ('r1', 'r2', 'r3')}; its = {k: rd(f'{S5}/comp-internal-{k}.png') for k in ('r1', 'r2', 'r3')}
hg = rd(f'{S5}/out/hero-HB.png'); M = lambda p: mk(cv2.imread(p, 0) > 127)
RUo = M(f'{S3}/masks/runner-union-t.png'); ROo = dil(M(f'{S2}/runner/union-mask.png'), 6); ROo[1285:, 1340:1480] = 1; old = mk(RUo | ROo); old[:1150] = 0
def fringe(im, m):
    L = lab(im); C = np.hypot(L[..., 1] - 128, L[..., 2] - 128); return int(((L[..., 0] > 175) & (C < 16) & (m > 0)).sum())
rep = dict(move=json.load(open(f'{S5}/move.json')), split=json.load(open(f'{S5}/split-part.json'))['checks'], ghosts={})
for i, k in enumerate(('r1', 'r2', 'r3')):
    al = cv2.imread(f'{S5}/runner-v{i + 1}-fix1.png', -1)[..., 3] > 20; G = mk(old & (1 - dil(mk(al), 4)))
    d = np.abs(its[k].astype(int) - hg.astype(int)).mean(2)
    rep['ghosts'][k] = dict(zone_px=int(G.sum()), fringe_px=fringe(its[k], G), fringe_px_in_hero4=fringe(hg, G), mean_diff_vs_hero4=round(float(d[G > 0].mean()), 2), p99=round(float(np.percentile(d[G > 0], 99)), 1))
# changed files vs the repo copy
ch = {}
for dp, _, fs in os.walk(f'{S5}/out'):
    for f in fs:
        rel = os.path.relpath(f'{dp}/{f}', f'{S5}/out'); a = cv2.imread(f'{dp}/{f}', -1); rp = f'{REPO}/{rel}'
        if not os.path.exists(rp): ch[rel] = 'new'; continue
        b = cv2.imread(rp, -1); dd = np.abs(a.astype(int) - b.astype(int)) if a.shape == b.shape else None
        if dd is None or dd.max() > 0: ch[rel] = 'changed' if dd is None else f'changed: {int((dd.max(-1) if dd.ndim == 3 else dd) .astype(bool).sum())} px, max {int(dd.max())}'
rep['changed_vs_repo'] = ch
json.dump(rep, open(f'{S5}/checks-fix1.json', 'w'), indent=1)
cv2.imwrite(f'{O}/default-frame-m0b-fix1.png', cv2.resize(pub['r1'], (1920, 1080), interpolation=cv2.INTER_AREA))
cv2.imwrite(f'{O}/default-frame-m0b-internal-fix1.png', cv2.resize(its['r1'], (1920, 1080), interpolation=cv2.INTER_AREA))
def cr(im, b, hh, t=None):
    c = im[b[1]:b[3], b[0]:b[2]]; c = cv2.resize(c, (int(hh * c.shape[1] / c.shape[0]), hh), interpolation=cv2.INTER_AREA if hh < c.shape[0] else cv2.INTER_LANCZOS4)
    if t: cv2.putText(c, t, (8, 26), cv2.FONT_HERSHEY_SIMPLEX, .75, (0, 0, 255), 2)
    return c
r1 = np.hstack([cr(im, (1000, 1000, 1700, 1480), 260, t) for im, t in ((hg, 'hero4 graded'), (its['r1'], 'v1'), (its['r2'], 'v2'), (its['r3'], 'v3'))])
r2 = np.hstack([cr(its['r1'], (1040, 1170, 1330, 1450), 560, 'v1 x2 table end'), cr(its['r1'], (1330, 1150, 1700, 1430), 560, 'v1 x2 right of runner, candles')])
r3 = np.hstack([cr(its[k], (1040, 1170, 1500, 1450), 420, f'{k[1:] and "v" + k[1:]} x1.5') for k in ('r2', 'r3')])
Wd = max(x.shape[1] for x in (r1, r2, r3)); pad = lambda x: np.pad(x, ((0, 4), (0, Wd - x.shape[1]), (0, 0)), constant_values=255)
cv2.imwrite(f'{O}/qa-sheet-m0b-fix1.jpg', np.vstack([pad(r1), pad(r2), pad(r3)]), [cv2.IMWRITE_JPEG_QUALITY, 88])
# owner sheet: Hebrew laid out by raqm (the method of modern-country publish_m0mc.py: direction='rtl', language='he', anchor='ra')
F = lambda n, b=False: ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{"-Bold" if b else ""}.ttf', n)
def rtl(d, xy, t, f, fill): d.text(xy, t, font=f, fill=fill, anchor='ra', direction='rtl', language='he')
Wd = 1600; top = Image.fromarray(cv2.cvtColor(cv2.resize(pub['r1'], (1600, 900), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB))
strip = [Image.fromarray(cv2.cvtColor(cr(pub[k], (1000, 1000, 1700, 1480), 360), cv2.COLOR_BGR2RGB)) for k in ('r1', 'r2', 'r3')]
L = [('הסלון הבוהו: פריים הסיור M0-B, אחרי תיקון 1', F(34, True), (30, 30, 30)),
 ('למכירה: 14 מוצרים ב-11 עמדות (סט הכריות הוא 4)', F(28), (30, 90, 40)),
 ('וילון קנים, זוג מנורות קיר, קישוט קיר, עציץ, כיסוי ספה, ארבע כריות ושמיכה, סל, ראנר, מגש, פמוטים, קערה', F(22), (60, 60, 60)),
 ('עדיין לא למכירה: 1 (התלויה)    בקרוב: 1 (השטיח, ממלא מקום)    בפנימי בלבד: השלישייה', F(26), (140, 70, 20)),
 ('גלגל הדוגמה, ראנר: 3 וריאציות על אותו שולחן נקי (למטה)', F(24), (30, 90, 40)),
 ('תיקון 1: השולחן מתחת לראנר נקי, והפמוטים זזו 7 ס"מ ימינה כדי שלא ייגעו בראנר', F(22), (60, 60, 60)),
 ('השתנה מול fin7: מראה (דלתות משמאל), 24 מ"מ, שטיח בקרוב, בלי פוף ואגרטל', F(22), (60, 60, 60))]
sw = sum(s.width for s in strip) + 2 * 20; sx = (Wd - sw) // 2; sh = strip[0].height
canvas = Image.new('RGB', (Wd, 900 + 30 + sh + 50 + 52 * len(L) + 20), (250, 247, 241)); canvas.paste(top, (0, 0)); d = ImageDraw.Draw(canvas)
x = sx + sw
for s, cap in zip(strip, ('מקרמה (ברירת המחדל)', 'פס קפה', 'קרמל')):   # right to left, like the page
    x -= s.width; canvas.paste(s, (x, 930)); rtl(d, (x + s.width - 6, 930 + sh + 10), cap, F(24), (30, 30, 30)); x -= 20
y = 930 + sh + 60
for t, f, c in L: rtl(d, (Wd - 40, y), t, f, c); y += 52
canvas.save(f'{O}/owner-sheet-m0b-fix1.jpg', quality=90)
print(json.dumps(dict(ghosts=rep['ghosts'], split=rep['split'], gaps_cm=rep['move']['gaps_cm_v123'], n_changed=len(ch))))
for k, v in sorted(ch.items()): print(' ', k, '|', v)
