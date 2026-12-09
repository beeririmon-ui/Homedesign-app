"""geo_m0b.py: tray, bowl, candle masks from the hero geometry (the nano contrast is too low for GrabCut) and the 3 runner masks. 0 tokens."""
from c3lib_m0b import *
hero = rd(f'{S2}/hero-s2.png'); Pg = rd(f'{S3}/Pg-pre.png'); union = mk(cv2.imread(f'{S2}/runner/union-mask.png', 0) > 127)
def ell(c, ax, a=0):
    m = np.zeros((H, W), np.uint8); cv2.ellipse(m, (int(c[0]), int(c[1])), (int(ax[0]), int(ax[1])), a, 0, 360, 1, -1); return m
def rect(x0, y0, x1, y1):
    m = np.zeros((H, W), np.uint8); m[y0:y1, x0:x1] = 1; return m
ox, oy = 1100, 1000
tray = ell((ox + 632, oy + 252), (140, 33), 1)
bowl = ell((ox + 648, oy + 227), (102, 37), -3)
cA = ell((ox + 385, oy + 208), (42, 18)) | rect(ox + 370, oy + 158, ox + 400, oy + 206) | rect(ox + 377, oy + 36, ox + 395, oy + 160)
cB = ell((ox + 452, oy + 222), (50, 19)) | ell((ox + 485, oy + 205), (20, 19)) | rect(ox + 436, oy + 172, ox + 464, oy + 214) | rect(ox + 438, oy + 80, ox + 456, oy + 176)
cand = cA | cB
def tight(m, img, k=6):   # a GrabCut tightening inside a narrow band
    return biggest(gc_band(img, m, k, k))
tray = mk(tray & ~dil(cand, 1)); bowl = mk(bowl)
tray = tight(tray, hero, 8); bowl = tight(bowl, hero, 8)
cand = mk(cand)
for k, m in (('tray', tray), ('bowl', bowl), ('candles', cand)): cv2.imwrite(f'{S3}/masks/{k}.png', m * 255)
V = {'v1': f'{S2}/runner/v1-macrame.png', 'v2': f'{S2}/runner/v2-coffee.png', 'v3': f'{S2}/runner/v3-caramel.png'}
R = {}
for k, p in V.items():
    im = rd(p); D = np.linalg.norm(lab(Pg) - lab(im), axis=2); D = cv2.GaussianBlur(D, (0, 0), 1.2)
    seed = clos(mk((D > 22) & (union > 0)), 3)
    seed = biggest(seed); R[k] = biggest(gc_band(im, mk(seed & union), 6, 10)) & union if False else mk(biggest(gc_band(im, seed, 6, 10)) & dil(union, 2))
    cv2.imwrite(f'{S3}/masks/runner-{k}.png', R[k] * 255)
    print(k, int(R[k].sum()), bb(R[k]))
print('union', int(union.sum()), bb(union), 'cand', bb(cand), 'tray', bb(tray), 'bowl', bb(bowl))
o = hero.copy(); sheets = []
for k, p in V.items():
    im = rd(p).copy()
    for cc in cv2.findContours(R[k], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]: cv2.drawContours(im, [cc], -1, (0, 0, 255), 2)
    sheets.append(im[1150:1470, 1060:1480])
for k, m, c in (('tray', tray, (0, 0, 255)), ('bowl', bowl, (0, 255, 0)), ('cand', cand, (0, 255, 255))):
    for cc in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]: cv2.drawContours(o, [cc], -1, c, 2)
sheets.append(o[1100:1420, 1060:1480]); cv2.imwrite(f'{S3}/geo-sheet.jpg', np.hstack(sheets[:2] + sheets[2:3] + sheets[3:]), [cv2.IMWRITE_JPEG_QUALITY, 88])
