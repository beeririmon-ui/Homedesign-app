"""Guide collages of the first two rooms ($0). Everything lands where geo2 computes it: the wall by homography from the master view, the real products cut
from the listing photo at their true size, the old product wiped first. They look pasted: the model repaints them (SKILL room-wheel 0, step 3).
python3.12 guides.py med|living -> $HD_PREP/guide-*.png. Contains seller pixels: scratch only, never the repo."""
import os, sys, cv2, numpy as np
from geo2 import Cam, plane_H, warp, quad
from truth import S
import sources
RF = S + 'ref/'


def cut(path, rect=None, white=False, keep='big'):
    """(bgr, alpha) cropped to the product. rect = share of the picture (x0, y0, x1, y1) that holds the whole product; white = plain white ground"""
    im = cv2.imread(path); h, w = im.shape[:2]; k = S + 'cut/' + path.replace(RF, '').replace('/', '-') + f'-{rect}.png'
    if os.path.exists(k): q = cv2.imread(k, -1); return q[..., :3], q[..., 3] / 255.
    x0, y0, x1, y1 = [int(a * b) for a, b in zip(rect or (0, 0, 1, 1), (w, h, w, h))]
    if white:
        a = (im.min(2) < 243).astype(np.uint8); z = np.zeros_like(a); z[y0:y1, x0:x1] = a[y0:y1, x0:x1]; a = cv2.morphologyEx(z, cv2.MORPH_CLOSE, np.ones((9, 9)))
    else:
        g = np.zeros((h, w), np.uint8); cv2.grabCut(im, g, (x0, y0, x1 - x0, y1 - y0), np.zeros((1, 65)), np.zeros((1, 65)), 7, cv2.GC_INIT_WITH_RECT); a = ((g == 1) | (g == 3)).astype(np.uint8); a = cv2.morphologyEx(a, cv2.MORPH_OPEN, np.ones((3, 3)))
    if keep == 'big': n, l, s, _ = cv2.connectedComponentsWithStats(a); a = (l == 1 + s[1:, 4].argmax()).astype(np.uint8)
    ys, xs = np.where(a); a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), .8); r = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; cv2.imwrite(k, np.dstack([im[r], (a[r] * 255).astype(np.uint8)])); return im[r], a[r]


def over(img, c, a, M, tone=(1, 1, 1)):
    h, w = img.shape[:2]; z = max(1e-3, np.sqrt(abs(np.linalg.det(M[:2, :2])))); s = max(.1, .45 / z)
    c = cv2.GaussianBlur(c.astype(np.float32), (0, 0), s); a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)
    g = cv2.warpPerspective(c, M, (w, h), flags=1, borderMode=1); m = cv2.warpPerspective(a, M, (w, h), flags=1)[..., None]
    return (img * (1 - m) + np.clip(g * np.float32(tone), 0, 255) * m).astype(np.uint8)


def stand(img, cam, src, pos, h=None, w=None, tone=(1, 1, 1), flip=False, hang=False, ax=.5):
    """an upright product at its true height (or width) on its foot; hang: pos is the middle"""
    c, a = src; 
    if flip: c, a = c[:, ::-1], a[:, ::-1]
    H, W = a.shape; k = cam.ppm(pos); s = k * h / H if h else k * w / W; u, v = cam.px(pos); v = v + s * H / 2 if hang else v + s * W * .06
    return over(img, c, a, np.float32([[s, 0, u - s * W * ax], [0, s, v - s * H], [0, 0, 1]]), tone)


def lay(img, cam, src, q, tone=(1, 1, 1)):
    c, a = src; h, w = a.shape; return over(img, c, a, cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32(q)), tone)


def clone(img, poly, dx, dy, f=12, src=None):
    """wipe: fill the polygon with the picture shifted by dx, dy, toned to the ring round the hole"""
    m = np.zeros(img.shape[:2], np.uint8); cv2.fillPoly(m, [np.int32(poly)], 255); s = img if src is None else src; o = cv2.warpAffine(s, np.float32([[1, 0, -dx], [0, 1, -dy]]), (img.shape[1], img.shape[0]), borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    r = cv2.dilate(m, np.ones((31, 31))) - m; g = (img[r > 0].mean(0) + 1) / (o[r > 0].mean(0) + 1); a = cv2.GaussianBlur(cv2.dilate(m, np.ones((f, f))), (0, 0), f / 2).astype(np.float32)[..., None] / 255
    return (img * (1 - a) + np.clip(o * np.clip(g, .7, 1.4), 0, 255) * a).astype(np.uint8)


def heal(img, poly, patch, m=None):
    """wipe on plaster: a clean plaster patch, sewn in so its tone follows the edges of the hole"""
    if m is None: m = np.zeros(img.shape[:2], np.uint8); cv2.fillPoly(m, [np.int32(poly)], 255)
    p = 40; I = cv2.copyMakeBorder(img, p, p, p, p, cv2.BORDER_REFLECT); M = cv2.copyMakeBorder(m, p, p, p, p, cv2.BORDER_CONSTANT); ys, xs = np.where(M); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    t = patch
    while t.shape[0] < y1 - y0: t = np.vstack([t, t[::-1]])
    while t.shape[1] < x1 - x0: t = np.hstack([t, t[:, ::-1]])
    o = cv2.seamlessClone(t[:y1 - y0, :x1 - x0].copy(), I, M[y0:y1, x0:x1], (int((x0 + x1) // 2), int((y0 + y1) // 2)), cv2.NORMAL_CLONE); return o[p:-p, p:-p]


def cloth(img, poly, patch, top=1., low=1.):
    """wipe on fabric: the patch mirrored over the hole, darker or lighter from top to bottom"""
    m = np.zeros(img.shape[:2], np.uint8); cv2.fillPoly(m, [np.int32(poly)], 255); t = patch
    while t.shape[0] < img.shape[0]: t = np.vstack([t, t[::-1]])
    while t.shape[1] < img.shape[1]: t = np.hstack([t, t[:, ::-1]])
    ys = np.where(m)[0]; g = np.interp(np.arange(img.shape[0]), [ys.min(), ys.max()], [top, low])[:, None, None]; a = cv2.GaussianBlur(m, (0, 0), 10).astype(np.float32)[..., None] / 255
    return (img * (1 - a) + np.clip(t[:img.shape[0], :img.shape[1]] * g, 0, 255) * a).astype(np.uint8)


def draw_cut(path, polys, scale):
    im = cv2.imread(path); m = np.zeros(im.shape[:2], np.uint8)
    for p in polys: cv2.fillPoly(m, [np.int32(np.float32(p) * scale)], 1)
    ys, xs = np.where(m); r = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; return im[r], cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)[r]


def band(img, cam, tw, y0, y1, tone, zt=.62, zl=.53):
    """a towel across the bed: flat in the middle, falling 12 cm at both sides"""
    al = np.ones(tw.shape[:2], np.float32); W = tw.shape[1]; k = [(0, .085, (-1.62, zl), (-1.47, zt)), (.085, .915, (-1.47, zt), (.07, zt)), (.915, 1, (.07, zt), (.22, zl))]
    for a, b, l, r in k:
        c = np.s_[:, int(a * W):int(b * W)]; img = lay(img, cam, (tw[c], al[c]), cam.px(np.array([[l[0], y0, l[1]], [r[0], y0, r[1]], [r[0], y1, r[1]], [l[0], y1, l[1]]])), tone)
    return img


def blend(a, b, poly, f=8):
    m = np.zeros(a.shape[:2], np.uint8); cv2.fillPoly(m, [np.int32(poly)], 255); m = cv2.GaussianBlur(m, (0, 0), f).astype(np.float32)[..., None] / 255; return (a * (1 - m) + b * m).astype(np.uint8)


def light(img, poly, gain=(1.22, 1.3, 1.36), f=9):
    m = np.zeros(img.shape[:2], np.uint8); cv2.fillPoly(m, [np.int32(poly)], 255); m = cv2.GaussianBlur(m, (0, 0), f).astype(np.float32)[..., None] / 255; return np.clip(img * (1 + (np.float32(gain) - 1) * m), 0, 255).astype(np.uint8)


def box_(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def sku(card, n='sku*'):
    import glob
    f = sorted(glob.glob(f'{RF}{card}/{n}.jpg')); return f[0]


LAMP = 'wall-sconce-aliexpress-handwoven-rattan-wall-lamp-915640'


def lamp_src():
    e = lambda x, y, a, b: [(x + a * np.cos(t), y + b * np.sin(t)) for t in np.linspace(0, 6.3, 40)]
    return draw_cut(RF + LAMP + '/p0.jpg', [e(157, 41, 26, 32), [(76, 27), (150, 27), (150, 51), (76, 51)], [(90, 50), (97, 50), (97, 92), (90, 92)], [(80, 94), (106, 94), (124, 108), (138, 130), (125, 176), (92, 182), (59, 176), (45, 134), (62, 108)]], 1000 / 230)


def med():
    a, b = Cam.load('MB0', 'mediterranean'), Cam.load('MB1', 'mediterranean'); A, B = sources.src('MB0', 'mediterranean'), sources.src('MB1', 'mediterranean'); C = 'open-shelf-ceramics-cj-patina-clay-pitcher-and-jar'
    am = cut(sku('nightstand-vase-cj-unglazed-white-amphora-26'), (.34, .12, .82, .96)); jug = cut(sku(C), (.27, .27, .70, .95), white=True); sill = cut(sku('vase-cj-whitewashed-terracotta-amphora-28'), (.2, .23, .8, .95)); jar = cut(RF + C + '/jar.jpg', (.2, .2, .8, .95), white=True)
    left = draw_cut(RF + 'shelf-vase-left-cj-rustic-pottery-20x31/p2.jpg', [[(87, 66), (113, 63), (139, 66), (141, 78), (158, 92), (163, 112), (151, 160), (139, 212), (115, 216), (95, 214), (86, 200), (74, 140), (70, 108), (76, 88), (86, 79)]], 1000 / 230)
    L = lamp_src(); lw = .17 / .505                                                       # the shade is half the width of the cut lamp
    t = cv2.imread(RF + 'bath-towels-cj-striped-peshtemal-cotton-90x180/p2.jpg'); h, w = t.shape[:2]
    tw = cv2.warpPerspective(t, cv2.getPerspectiveTransform(np.float32([[.10, .085], [.575, .005], [.915, .84], [.315, .985]]) * [w, h] if 0 else np.float32(np.float32([[.10, .085], [.575, .005], [.915, .84], [.315, .985]]) * [w, h]), np.float32([[0, 0], [900, 0], [900, 1800], [0, 1800]])), (900, 1800)); tw = cv2.rotate(tw, cv2.ROTATE_90_CLOCKWISE)
    white = (1.02, .97, .90); lamps = [(-1.875, False), (.475, True)]

    def things(o, c, front):
        for x, r in lamps: o = stand(o, c, L, [x, 17.80, 1.38], w=lw, tone=(.95, .95, .95), flip=r and front, hang=True, ax=.63 if r and front else .37)
        o = stand(o, c, left, [-.86, 17.76, 1.10], h=.29, tone=(1.05, 1.05, 1.05)); o = stand(o, c, am, [-.07, 17.76, 1.10], h=.26, tone=white); o = stand(o, c, am, [-1.95, 17.84, .57], h=.26, tone=white)
        o = stand(o, c, jug, [.42, 17.80, .55], h=.24, tone=(.9, .9, .9)); return stand(o, c, jar, [.57, 17.82, .55], h=.15, tone=(.9, .9, .9))
    # ---- MB1, the master: sconces to one height and true size, sill vase to the bed-side jamb, towel to the width of the bed, real products
    pl = B[330:460, 1400:1720]; P = cv2.resize(pl, None, fx=1.3, fy=1.3); m = B.copy()
    for q in (box_(1050, 368, 1175, 545), box_(1868, 318, 1992, 505), box_(1255, 455, 1400, 606), box_(1572, 482, 1710, 606), [(1830, 748), (1960, 745), (2010, 800), (2008, 905), (1830, 905)], box_(908, 700, 1000, 822)): m = heal(m, q, P)
    m = clone(m, box_(262, 628, 374, 742), 0, -155, f=6); m = clone(m, box_(250, 742, 380, 792), 120, 2, f=6)         # sill vase: glass from above it, frame and sill from beside it
    m = cloth(m, [(690, 985), (1300, 935), (1440, 955), (1550, 1060), (1500, 1190), (1400, 1230), (1240, 1130), (1130, 1090), (1040, 1170), (980, 1270), (720, 1230), (640, 1150), (650, 1010)], B[985:1050, 420:640], 1.02, .62)
    m = clone(m, [(720, 1225), (985, 1265), (930, 1340), (905, 1495), (760, 1400)], -270, 12); m = clone(m, [(1395, 1225), (1505, 1185), (1480, 1360), (1430, 1350)], 95, -52)
    m = things(m, b, False); m = stand(m, b, sill, [-2.42, 18.35, .75], h=.28, tone=(1.0, 1.05, 1.1)); m = band(m, b, tw, 18.70, 19.60, (.78, .86, .92), .56, .45); cv2.imwrite(S + 'guide-med-MB1.png', m)
    # ---- MB0: the wall of MB1 through the homography
    W, ok = warp(B, plane_H(b, a, 'y', 17.66)); hole = (ok < 128).astype(np.uint8); hole = cv2.dilate(hole, np.ones((31, 31))); hole[655:] = 0; P = cv2.resize(W[180:380, 1100:1800], (1050, 300))
    ga = W[250:420, 1000:1500].reshape(-1, 3).mean(0) / A[250:420, 1000:1500].reshape(-1, 3).mean(0); print('tone MB1 / MB0', ga.round(2)); An = np.clip(A * (.35 + .65 * ga), 0, 255).astype(np.uint8)
    sm = cv2.inpaint(cv2.resize(W, (170, 96), interpolation=3), cv2.resize(cv2.dilate(hole, np.ones((41, 41))), (170, 96), interpolation=0), 6, cv2.INPAINT_TELEA); W = np.where(hole[..., None] > 0, cv2.resize(cv2.GaussianBlur(sm, (0, 0), 2), (2720, 1530), interpolation=2), W); W = heal(W, None, P, hole * 255)
    for q in (box_(785, 330, 1045, 575), box_(1965, 360, 2115, 560), box_(1150, 478, 1375, 660), box_(1605, 490, 1795, 660), [(2040, 655), (2180, 470), (2280, 470), (2380, 655)], box_(2350, 430, 2719, 656)): W = heal(W, q, P)
    led = W[656:716, 1890:2010]; W[656:716, 1960:2720] = cv2.resize(np.hstack([led, led[:, ::-1]] * 4), (760, 60)); s = cv2.resize(W[740:940, 2215:2330], (345, 600)); W[716:1290, 1862:2720] = cv2.GaussianBlur(cv2.resize(np.tile(s[250:320], (1, 1, 1)), (858, 574)), (0, 0), 30); W = heal(W, box_(1880, 735, 2719, 1280), P)
    o = blend(An, W, [(556, 0), (2720, 0), (2720, 1262), (2215, 1262), (2215, 975), (2050, 968), (1870, 940), (1862, 775), (1785, 775), (1540, 775), (1380, 790), (950, 765), (872, 780), (872, 716), (556, 716)], 4)
    o = blend(o, An, [(2330, 1262), (2345, 1100), (2440, 1070), (2560, 1085), (2590, 1160), (2600, 1262)], 5)       # the magazine holder stays where it is
    o = heal(o, box_(612, 822, 712, 962), cv2.resize(An[750:800, 700:850], (450, 150))); o = heal(o, [(1965, 830), (2100, 830), (2125, 900), (2120, 975), (1965, 975)], P)

    def own(shape, x0, y0, x1, y1):
        p = np.zeros(B.shape[:2], np.uint8); shape(p); p = p[y0:y1, x0:x1].astype(np.float32); return B[y0:y1, x0:x1], cv2.GaussianBlur(p, (0, 0), .9)

    def tree(p):
        g = cv2.cvtColor(B, 6); z = np.zeros_like(p); cv2.fillPoly(z, [np.int32([(2300, 380), (2720, 380), (2720, 960), (2600, 960), (2560, 1200), (2500, 1200), (2520, 960), (2280, 900)])], 1); bk = cv2.GaussianBlur(g, (0, 0), 25); p[(z > 0) & (g < bk.astype(int) - 12) & (g < 135)] = 1
        cv2.fillPoly(p, [np.int32([(2432, 1183), (2640, 1183), (2636, 1225), (2612, 1385), (2470, 1385), (2440, 1225)])], 1)

    def lamp(p): cv2.fillPoly(p, [np.int32([(2042, 432), (2145, 432), (2222, 572), (1970, 572)])], 1); p[570:1250, 2085:2098] = 1; cv2.ellipse(p, (2091, 1240), (72, 26), 0, 0, 360, 1, -1)
    o = stand(o, a, own(tree, 2275, 370, 2720, 1390), [1.55, 17.98, 0], h=1020 / b.ppm([1.75, 17.95, 0]), ax=(2535 - 2275) / 445); o = stand(o, a, own(lamp, 1965, 420, 2230, 1270), [.90, 17.89, 0], h=1.42, ax=(2091 - 1965) / 265)
    o = cloth(o, [(530, 1290), (600, 1190), (790, 1040), (900, 1020), (2060, 1030), (2190, 1150), (2180, 1330), (2080, 1529), (1960, 1529), (1500, 1230), (760, 1290)], An[1300:1500, 760:1450], 1.05, .95); o = things(o, a, True); o = band(o, a, tw, 18.70, 19.60, (.78, .86, .92))
    # sun, rough: the same window patches as MB1. The headboard and ledge patches come with the wall; these lie in front of it
    F = lambda *p: a.px(np.array(p, float))
    for q in (F([-1.40, 17.85, .95], [-1.12, 17.85, .98], [-.95, 17.9, .72], [-1.2, 17.95, .62]), F([-.92, 18.12, .86], [-.62, 18.12, .84], [-.5, 18.15, .7], [-.8, 18.15, .64]), F([-1.5, 18.3, .6], [-.6, 18.3, .6], [-.9, 18.62, .6], [-1.6, 18.62, .6]), F([.72, 18.5, 0], [1.5, 18.6, 0], [1.75, 18.95, 0], [1.02, 18.8, 0])): o = light(o, q)
    cv2.imwrite(S + 'guide-med-MB0-A.png', o)
    # version B: the wall beam of MB1. At its true 2.43 this frame cannot show it; drawn at 2.22, 21 cm too low
    v = int(a.px([0, 17.80, 2.22])[1]); q0 = b.px(np.array([[-2.0, 17.80, 2.57], [-.75, 17.80, 2.57], [-.75, 17.80, 2.45], [-2.0, 17.80, 2.45]])); O = o.copy()
    O[:v] = cv2.resize(cv2.warpPerspective(B, cv2.getPerspectiveTransform(np.float32(q0), np.float32([[0, 0], [2720, 0], [2720, v], [0, v]])), (2720, v)), (2720, v)); O[v:v + 26] = (O[v:v + 26] * np.linspace(.72, 1, 26)[:, None, None]).astype(np.uint8); O[:, :540] = o[:, :540]; cv2.imwrite(S + 'guide-med-MB0-B.png', O); print('beam to v', v)


def runner():
    t = cv2.imread(RF + 'table-runner-aliexpress-boho-macrame-table-runners-263532/p2.jpg'); k = t.shape[0] / 175.
    q = np.float32([[2, 37], [31, 4], [173, 140], [140, 171]]) * k; return cv2.warpPerspective(t, cv2.getPerspectiveTransform(q, np.float32([[0, 0], [300, 0], [300, 1200], [0, 1200]])), (300, 1200))


def bowl(m, c, zt):
    b = draw_cut(RF + 'bowl-aliexpress-carved-paulownia-dough-bowl-25-223208/p0.jpg', [[(20, 60), (36, 52), (100, 45), (150, 57), (171, 70), (172, 86), (150, 108), (112, 118), (62, 110), (28, 86)]], 1601 / 175.); return stand(m, c, b, [.6, 1.83, zt + .02], w=.25, tone=(.8, .82, .85))


def candles(m, c, zt):
    h = cut(sku('candle-holders-aliexpress-ridged-chamberstick-swan-handle-bronze'), (.10, .28, .92, .84))
    for p in ([.13, 1.58, zt], [.26, 1.67, zt]):
        k = c.ppm(p); u, v = c.px(p); u -= .012 * k; cv2.rectangle(m, (int(u - .011 * k), int(v - .22 * k)), (int(u + .011 * k), int(v - .06 * k)), (178, 208, 226), -1); m = stand(m, c, h, p, w=.13, tone=(1.0, 1.0, 1.0))
    return m


def living():
    c = Cam.load('M0-B', 'boho'); B = sources.src('M0-B', 'boho'); m = B.copy(); P = cv2.resize(B[300:470, 1000:1350], None, fx=1.4, fy=1.4); G = lambda k, n='sku*': sku(k, n)
    # wipe: both sconces, the wall round, the runner, the tray with its bowl, the candles
    for q in (box_(1200, 540, 1320, 690), box_(2040, 470, 2250, 670), box_(2240, 560, 2470, 775)): m = heal(m, q, P)
    zt = .335                                                                                                       # the table is drawn 4.5 cm lower than its card (0.38): the things stand on the drawn top
    wood = B[1254:1270, 1470:1640]
    m = cloth(m, [(1255, 1180), (1470, 1180), (1345, 1255), (1130, 1255)], wood, 1, 1); m = cloth(m, box_(1132, 1255, 1348, 1325), B[1262:1300, 1380:1480], 1, 1); m = cloth(m, box_(1140, 1325, 1345, 1500), cv2.GaussianBlur(B[1340:1375, 1400:1700], (0, 0), 2), .8, .8)
    m = cloth(m, [(1635, 1185), (1880, 1185), (1880, 1262), (1635, 1262)], wood, 1, 1); m = cloth(m, box_(1445, 1175, 1625, 1250), wood, 1, 1); m = clone(m, box_(1466, 1058, 1504, 1110), 40, 0, f=4); m = clone(m, box_(1546, 1058, 1588, 1110), -40, 0, f=4); m = clone(m, box_(1462, 1112, 1600, 1184), 150, 0, f=6)
    pd = cut(RF + 'pendant-aliexpress-dense-woven-rattan-dome-pendant/p1.jpg', (.10, .25, .90, .82)); m = heal(m, box_(1385, 150, 1680, 345), P); m = stand(m, c, pd, [.2, 1.7, 1.9], w=.40, tone=(.9, .95, 1.05))
    for x in (-.85, 1.25): m = stand(m, c, lamp_src(), [x, .14, 1.66], w=.17 / .505, tone=(1.0, 1.0, 1.0), hang=True, ax=.37)
    r = cut(RF + 'wall-decor-cj-water-hyacinth-round-38/p2.jpg', None, white=True); m = lay(m, c, r, quad(c, [1.8, .02, 1.42], .38, .38, 'y'), (1.0, 1.0, 1.0))
    run = runner(); X = (-.33, -.03); n = run.shape[0]; k = int(n * .25 / 1.2); al = np.ones(run.shape[:2], np.float32)
    m = lay(m, c, (run[k:n - k], al[k:n - k]), c.px(np.array([[X[0], 1.37, zt], [X[1], 1.37, zt], [X[1], 2.09, zt], [X[0], 2.09, zt]])), (.8, .86, .92)); m = lay(m, c, (run[n - k:], al[n - k:]), c.px(np.array([[X[0], 2.09, zt], [X[1], 2.09, zt], [X[1], 2.09, zt - .25], [X[0], 2.09, zt - .25]])), (.68, .74, .82))
    tr = cut(G('desk-tray-cj-acacia-organic-tray-30x20'), (.02, .2, 1, .98), white=True); m = lay(m, c, tr, c.px(np.array([[.45, 1.70, zt + .015], [.75, 1.70, zt + .015], [.75, 1.90, zt + .015], [.45, 1.90, zt + .015]])), (.62, .66, .72))
    m = bowl(m, c, zt); m = candles(m, c, zt)
    # the long cushion: olive, not bottle green
    h = cv2.cvtColor(m, cv2.COLOR_BGR2LAB); z = np.zeros(m.shape[:2], np.uint8); cv2.fillPoly(z, [np.int32([(1382, 978), (1625, 978), (1640, 1100), (1390, 1115)])], 1); g = cv2.morphologyEx(((z > 0) & (h[..., 1] < 124)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((15, 15)))
    a = cv2.GaussianBlur(g.astype(np.float32), (0, 0), 1.5)[..., None]; q = h.copy(); q[..., 1] = 125; q[..., 2] = np.clip(134 + h[..., 0] * .11, 0, 158); m = (m * (1 - a) + cv2.cvtColor(q, cv2.COLOR_LAB2BGR) * a).astype(np.uint8); cv2.imwrite(S + 'guide-living.png', m)


if __name__ == '__main__': globals()[sys.argv[1]]()
