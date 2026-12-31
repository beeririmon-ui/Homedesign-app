"""Mediterranean bathroom: B2 is the first view. Both cameras stand on one point, so the shared half of B1 (shower, curtain, ladder, left mirror lamp) IS base-B2, turned (geo2.pan_H).
HD_C71=<scratch>/collage72. python3.12 -I bath.py -> empty/B2.png; run.py med-bath builds B2, then B1 from it. After B2 is painted: HD_BASE_B2=<painted B2>: B1 is computed from the painted one.
Coordinates: docs/briefs/two-view-truth-2026-12-31.json + truth_fix.json; sizes: the cards. To change a product: put another line first in its slot in items()."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib; from lib import *
from geo2 import pan_H
AS = R + 'assets/renders/'; rd = lambda p: cv2.resize(cv2.imread(p), (W, H), interpolation=cv2.INTER_CUBIC)
PLATE = {f: AS + f'fb119-rooms-2026-12-18/bath-gemini/plate-mediterranean-bath-{f}-t0.jpg' for f in ('B1', 'B2')}; FULL = {'B2': AS + 'room-whole-b1-2026-12-30/mediterranean-bath--v2.png', 'B1': AS + 'room-whole-b1-2026-12-30/mediterranean-bath-b1--v2.png'}
C = {f: Cam.load(f, 'mediterranean') for f in ('B1', 'B2')}
SLAB = 'vanity-sconces-aliexpress-travertine-slab-updown-ip65-22-pair-483334'; TOW = 'bath-towels-cj-striped-peshtemal-cotton-90x180'; HAND = 'hand-towel-aliexpress-pure-linen-towel-38x55'; MAT = 'bath-mat-cj-tufted-cotton-frame-beige-40x60'
CUTS = {
 'slab': (SLAB, 'sku-12000060916947632', 'p', [[(.459, .277), (.592, .290), (.592, .698), (.459, .698)]]), 'cube': ('wall-sconce-aliexpress-wabi-sabi-natural-stone-430468', 'p1', 'p', [[(.487, .235), (.56, .226), (.655, .235), (.655, .505), (.56, .515), (.487, .503)]]),
 'rib': ('shower-dispensers-cj-ribbed-terracotta-pump-bottle-set3', 'sku-CJYD200489403CX', 'w', (.335, .215, .66, .855)), 'sandp': ('shower-dispensers-aliexpress-sand-coarse-pottery-pump-bottle-set3', 'sku-12000055889954680', 'w', (.28, .17, .69, .93)),
 'soapR': ('soap-dispenser-cj-sand-ribbed-ceramic-pump-bottle', 'sku-CJYD301460604DW', 'w', (.33, .075, .72, .785)), 'soapC': ('soap-dispenser-cj-matte-ceramic-cream-black-pump', 'sku-CJYD223975406FU', 'w', (.175, .22, .60, .80)), 'soapT': ('soap-dispenser-aliexpress-beige-travertine-bathroom-accessorie-528496', 'sku-12000038628966829', 'w', (.325, .115, .70, .85)),
 'cup': ('toothbrush-cup-cj-silver-travertine-cup', 'sku-CJYD284387902BY', 'p', [[(.287, .29), (.33, .272), (.48, .263), (.62, .27), (.665, .29), (.668, .40), (.668, .70), (.66, .83), (.62, .868), (.48, .878), (.34, .868), (.296, .83), (.285, .70), (.284, .40)]]), 'g3': ('vanity-vase-aliexpress-sand-oat-bud-vase-g-series', 'sku-12000045761673321', 'p', [[(.355, .36), (.40, .355), (.50, .357), (.515, .37), (.495, .40), (.50, .435), (.55, .48), (.575, .52), (.577, .72), (.565, .88), (.53, .905), (.36, .905), (.315, .885), (.30, .72), (.30, .54), (.32, .49), (.375, .435), (.38, .40), (.355, .375)]]),
 'glaze': ('vanity-vase-cj-textured-white-glaze-bud-vase-10', 'sku-CJYD195676504DW', 'g', (.24, .16, .82, .885)), 'pot': ('ledge-planter-aliexpress-terracotta-rim-pot-4pk-14x12', 'p1', 'w', (.10, .19, .84, .895)), 'fern': ('herb-pots-cj-fern-print-terracotta-pot-11-pair', 'sku-CJYL220079603CX', 'g', (.33, .35, .90, .92)),
 'ribC': ('candle-cj-ribbed-matte-ceramic-candle-cup-9', 'sku-CJJT120250201AZ', 'p', [[(.316, .565), (.34, .55), (.40, .543), (.52, .543), (.58, .55), (.606, .565), (.604, .70), (.598, .83), (.56, .86), (.52, .895), (.48, .903), (.44, .903), (.40, .895), (.365, .86), (.322, .83), (.318, .70)]]), 'foot': ('candle-cj-matte-footed-ceramic-cup-12', 'sku-CJJT137211302BY', 'p', [[(.366, .60), (.372, .575), (.41, .55), (.47, .54), (.55, .54), (.60, .555), (.628, .58), (.63, .60), (.628, .68), (.61, .70), (.575, .715), (.572, .745), (.55, .765), (.50, .775), (.45, .77), (.42, .75), (.418, .73), (.41, .715), (.375, .695), (.366, .67)]]),
 'stand': ('toilet-paper-stand-aliexpress-matte-black-freestanding-toilet-paper-stand-with', 'sku-12000053061878471', 'w', (.362, .084, .665, .915)),
 'brush': ('toilet-brush-cj-fluted-ceramic-holder-black-handle', 'sku-CJYD254508501AZ', 'p', [[(.481, .028), (.517, .028), (.517, .60), (.58, .605), (.62, .625), (.63, .66), (.635, .80), (.628, .91), (.605, .945), (.55, .958), (.45, .958), (.40, .945), (.378, .91), (.375, .80), (.385, .66), (.395, .62), (.43, .605), (.481, .60)]]),
 'brushA': ('toilet-brush-aliexpress-striped-ceramic-holder-165620', 'sku-10000002847316285', 'p', [[(.477, .073), (.505, .073), (.505, .61), (.55, .62), (.585, .635), (.605, .69), (.608, .75), (.595, .82), (.565, .865), (.50, .88), (.42, .87), (.385, .83), (.368, .76), (.37, .69), (.39, .635), (.44, .62), (.477, .61)]]), 'brushS': ('toilet-brush-aliexpress-striped-ceramic-holder-165620', 'sku-12000026302309039', 'p', [[(.477, .073), (.505, .073), (.505, .61), (.55, .62), (.585, .635), (.605, .69), (.608, .75), (.595, .82), (.565, .865), (.50, .88), (.42, .87), (.385, .83), (.368, .76), (.37, .69), (.39, .635), (.44, .62), (.477, .61)]]),
 'bin': ('waste-basket-aliexpress-hyacinth-taper-19x28', 'p0', 'w', (.15, .02, .85, .98))}
CUT.update(CUTS)
CURT = {'shower-curtain-aliexpress-linen-blend-slub-panel-200x270': ('p1', (.135, .10, .33, .955)), 'shower-curtain-aliexpress-beige-flax-sheer-panel-200x270': ('p2', (.02, .02, .70, .98))}
CURQ = [(876, 196), (960, 207), (1050, 236), (1178, 268), (1172, 600), (1150, 1100), (1136, 1366), (1060, 1366), (1012, 1396), (940, 1420), (930, 1444), (858, 1446), (866, 800)]
VAN = [(1320, 908), (1490, 880), (2256, 922), (2256, 965), (2240, 1010), (2240, 1530), (1330, 1530), (1330, 945), (1318, 940)]


def soft(p, k=.5, s=25): f = flat(p, s).astype(np.float32); m = f.reshape(-1, 3).mean(0); return (m + (f - m) * k).astype(np.uint8)


def fill(img, area, patch, f=2.):
    """a hole in one material, in the patch's own colour (no colour taken from the edge)"""
    p = np.vstack([np.hstack([patch, patch[:, ::-1]]), np.hstack([patch, patch[:, ::-1]])[::-1]]); p = np.tile(p, (H // p.shape[0] + 1, W // p.shape[1] + 1, 1))[:H, :W]; return mix(img, p, area if isinstance(area, np.ndarray) else poly(area, f))


def shift(i, dx, dy): return cv2.warpAffine(i, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H), borderMode=cv2.BORDER_REFLECT)


def plant(F):
    """ficus in its pot, not for sale: the whole one of B1, used in both views"""
    x0, y0, x1, y1 = 1100, 905, 1500, 1385; c = F[y0:y1, x0:x1].copy(); a = np.zeros(c.shape[:2], np.uint8); h = cv2.cvtColor(c, cv2.COLOR_BGR2HSV); g = ((h[..., 0] > 28) & (h[..., 0] < 88) & (h[..., 1] > 60)) | (c.max(2) < 58); g[320:] = 0; g[225:, :80] = 0; g[:, 330:] &= (h[..., 1] > 90)[:, 330:]; g[:330, :80] &= (h[..., 1] > 60)[:330, :80]
    a[g] = 1; a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((3, 3))); n, l, s, _ = cv2.connectedComponentsWithStats(a)
    for i in range(1, n):
        if s[i, 4] < 400: a[l == i] = 0
    cv2.fillPoly(a, [np.int32([(116, 312), (150, 300), (235, 300), (270, 312), (268, 336), (256, 440), (240, 466), (140, 466), (128, 440), (118, 336)])], 1); return c, cv2.GaussianBlur(a.astype(np.float32), (0, 0), .8)


def e2(F):
    """B2 without products: one wall instead of the second window, no spot track (vault and mirror), no kerb; rod, ladder, brass ring as drawn"""
    P = rd(PLATE['B2']); c = C['B2']
    m = [rect(395, 700, 690, 868), [(1300, 740), (1480, 740), (1480, 620), (1650, 560)], [(1995, 770), (2075, 770), (2225, 795), (2230, 945), (1980, 945)], [(2330, 895), (2510, 895), (2550, 1160), (2330, 1160)]]
    G = toned(F, P, poly([rect(800, 120, 1320, 1530), rect(1330, 300, 1520, 620), rect(2230, 180, 2480, 560), rect(1950, 740, 2260, 960), rect(2300, 860, 2580, 1180), rect(380, 690, 700, 870), rect(0, 900, 360, 1530), rect(780, 1340, 1340, 1530)]), 170)
    lad = np.maximum.reduce([poly([[(1229, 572), (1252, 572), (1166, 1418), (1148, 1418)], [(1400, 562), (1424, 562), (1398, 900), (1372, 900)], [(1220, 748), (1385, 748), (1385, 768), (1220, 768)], [(1178, 1226), (1332, 1252), (1332, 1273), (1178, 1246)], [(1326, 1270), (1336, 1270), (1332, 1466), (1320, 1466)]], .8)]); rod = poly([(330, 0), (375, 0), (905, 168), (1178, 250), (1178, 268), (895, 186)], .8)
    ringm = np.zeros((H, W), np.uint8); cv2.ellipse(ringm, (2430, 872), (72, 72), 0, 0, 360, 1, 9); cv2.circle(ringm, (2432, 812), 19, 1, -1); ringm = cv2.GaussianBlur(ringm.astype(np.float32), (0, 0), .9); keep = np.maximum.reduce([lad, rod, poly(VAN, 1) * (1 - poly([(1980, 700), (2240, 700), (2240, 955), (1980, 955)], 2))]); o = mix(G, F, keep)
    z = (cv2.dilate(lad, np.ones((9, 9))) > .3) & (o[..., 2].astype(int) - o[..., 1] > 30); o[z] = np.uint8(np.median(F[600:720, 1212:1236].reshape(-1, 3), 0))                                                    # the old towel on rung and rail
    wh = soft(G[660:880, 1235:1480], .8, 40); wh = np.clip(wh * (F[60:150, 60:180].reshape(-1, 3).mean(0) / wh.reshape(-1, 3).mean(0)), 0, 255).astype(np.uint8)
    mp = np.float32(np.meshgrid(330 + (330 - np.arange(332)) * .85, np.arange(H))); o[:, :332] = cv2.remap(G, mp[0], mp[1], 1); o = fill(o, [(0, 0), (215, 0), (215, 1412), (0, 1480)], wh, 1.2)
    o = fill(o, [(215, 57), (334, 91), (334, 150), (215, 150)], soft(G[150:300, 335:425], .7, 40), 1.5)
    o = mix(o, G, poly([(0, 1484), (215, 1412), (345, 1378), (345, 1530), (0, 1530)], 1.5)); o = fill(o, [(0, 1484), (205, 1412), (242, 1531), (0, 1531)], np.uint8(soft(G[1450:1520, 1080:1300], .8, 60)), 1.5)
    o = mix(o, F, poly([(0, 0), (212, 0), (212, 52), (0, 52)], 12)); o = np.clip(o * (1 - .22 * np.exp(-((np.arange(W)[None, :, None] - 215) / 3.) ** 2) * poly(rect(209, 60, 221, 1412), 0)[..., None]), 0, 255).astype(np.uint8)       # the edge between plaster and tadelakt, as drawn above the old window
    # vault: the track goes; mirror: blank wall and vault
    o[:5, 690:1200] = np.median(F[20:130, 1230:1500].reshape(-1, 3), 0); o = mix(heal(o, [(700, 3), (1190, 3), (1190, 62), (880, 145), (705, 100)], soft(F[20:130, 1230:1500], .6, 40)), F, rod); o[:7, 690:1200] = o[7, 690:1200]; o = mix(o, F, rod); bl = soft(F[430:560, 1700:2100], .7, 40); o = heal(o, [(1565, 230), (1700, 208), (2147, 138), (2147, 276), (1880, 352), (1660, 378), (1660, 446), (1565, 430)], bl)
    # floor: no kerb. Sand to the line Y 11.15, terracotta behind it
    fl = soft(F[1380:1480, 420:760], .7, 50); a, b, e = c.px([6.25, 11.15, 0]), c.px([5.72, 11.15, 0]), c.px([5.2, 9.95, 0])
    o = fill(o, [(1192, 1352), (1192, 1364), (a[0], a[1]), (b[0], b[1]), (380, 1640), (380, 1500), (700, 1462), (860, 1440), (1000, 1398), (1120, 1355)], fl, 2.5); o = mix(o, G, poly([(a[0] + 2, a[1]), (1326, 1392), (1326, 1530), (900, 1530)], 1.5) * (1 - poly([(780, 1530), (1090, 1395), (1200, 1348), (1212, 1366), (1090, 1424), (838, 1530)], 1)))
    k = shift(G, -64, -46); o = mix(o, k, poly([(a[0], a[1]), (1215, 1366), (1092, 1424), (1100, 1440), (900, 1530), (820, 1530), (b[0], b[1])], 1.5)); return mix(o, F, np.maximum(lad, poly(VAN, 1) * (1 - poly([(1980, 700), (2240, 700), (2240, 955), (1980, 955)], 2)))), lad, ringm


def tilefloor(F, c, area):
    """terracotta tiles of B1 in metres, laid again over the floor in the same grid"""
    k = 300; x0, y0, x1, y1 = area; w, h = int((x1 - x0) * k), int((y1 - y0) * k); G = np.float64([[k, 0, -x0 * k], [0, k, -y0 * k], [0, 0, 1]]); return cv2.warpPerspective(F, G @ np.linalg.inv(c.plane('z', 0)), (w, h), flags=cv2.INTER_CUBIC), G


def e1(base2, F):
    a, b = C['B2'], C['B1']; P = rd(PLATE['B1']); off = poly([rect(1080, 430, 1330, 640), rect(370, 700, 1080, 1030), rect(980, 1050, 1200, 1450), rect(1100, 900, W, H), rect(1290, 0, W, H)]); G = toned(F, P, off, 170); pn, ok = warp(base2, pan_H(a, b)); ok = cv2.erode(ok, np.ones((13, 13))); ok[:3] = ok[-3:] = 255 * (ok[3:4] > 0)
    # the cool half takes the light of B2 (no blue cast): plaster next to the seam
    s, t = np.s_[640:860, 1100:1300], np.s_[640:860, 1345:1440]; g = np.clip((pn[t].reshape(-1, 3).mean(0) / G[s].reshape(-1, 3).mean(0)), .8, 1.2); rmp = np.clip(np.arange(W) / 1300., 0, 1)[None, :, None] * .15 + .85; G = np.clip(G * (1 + (g - 1) * rmp), 0, 255).astype(np.uint8); wh = soft(G[640:860, 1100:1300], .4, 60)
    # plain end wall and one barrel vault: at this height the frame ends under the vault, only the right corner shows its spring line at 2.20
    o = G.copy(); nic = [(450, 118), (560, 96), (700, 90), (830, 106), (960, 176), (960, 800), (450, 800)];
    up = G[np.clip(660 - np.arange(H), 0, H - 1)]; o = mix(o, up, poly([(-60, -60), (446, -60), (446, 330), (-60, 330)], 8)); o = mix(o, up, poly([(966, -60), (1400, -60), (1400, 330), (966, 330)], 8)); o = heal(o, [(436, 3), (978, 3), (978, 118), (835, 58), (700, 44), (560, 48), (436, 86)], wh); o[:6] = o[6]; o = mix(o, G, poly(nic, 1)); o = np.clip(o * (1 - .12 * np.exp(-((np.arange(W)[None, :, None] - 332) / 5.) ** 2) * poly(rect(300, 0, 360, 340), 3)[..., None]), 0, 255).astype(np.uint8)
    o = fill(o, [(1130, -60), (1420, -60), (1420, 1330), (1130, 1338)], wh, 26); o = mix(o, G, poly([(1000, 940), (1080, 940), (1090, 1345), (1000, 1360)], 1)); o = fill(o, [(1400, -60), (W + 60, -60), (W + 60, 330), (1400, 330)], wh, 30)
    # floor
    T, M = tilefloor(o, b, (3.3, 9.9, 6.6, 12.0)); k = 300; q = T[int(.17 * k):int(.70 * k), int(1.22 * k):int(1.70 * k)]; big = np.tile(np.vstack([np.hstack([q, q[:, ::-1]]), np.hstack([q, q[:, ::-1]])[::-1]]), (4, 5, 1))[:T.shape[0], :T.shape[1]]; tl = cv2.warpPerspective(big, b.plane('z', 0) @ np.linalg.inv(M), (W, H), flags=cv2.INTER_LINEAR)
    f = lambda *ps: [tuple(np.clip(b.px([x, y, 0]), -4000, 7000)) for x, y in ps]; o = mix(o, tl, poly([(1330, 1322), (1470, 1286), (1960, 1286), (1960, 1392), (1500, 1392), (1330, 1350)], 2)); sh = soft(pn[1330:1400, 1650:1900], .7, 40); o = fill(o, f((5.2, 9.95), (6.25, 9.95), (6.25, 11.15), (5.2, 11.15)), sh, 1.5)
    # right of the seam everything is B2, turned
    al = cv2.GaussianBlur(cv2.erode(ok, np.ones((25, 25))), (0, 0), 6).astype(np.float32) / 255; o = mix(o, pn, al)
    # the free end of the rod, outside B2: it runs on to X 5.2 and hangs from the vault on one thin bar
    p, q = apply(pan_H(a, b), [(380, 8), (700, 113)]); k = [tuple(p + (q - p) * t) for t in (-.55, .6)]; col = np.median(base2[106:120, 696:704].reshape(-1, 3), 0).astype(np.uint8); z = np.zeros((H, W), np.uint8); cv2.line(z, tuple(int(v) for v in k[0]), tuple(int(v) for v in k[1]), 1, 13, cv2.LINE_AA); cv2.line(z, tuple(int(v) for v in k[0]), (int(k[0][0]), 0), 1, 7); z = cv2.GaussianBlur(z.astype(np.float32), (0, 0), .9); return mix(o, np.full_like(o, col), z)


def rot(card, name, q, w, h):
    im = photo(card, name); H_, W_ = im.shape[:2]; return cv2.warpPerspective(im, cv2.getPerspectiveTransform(np.float32(np.float32(q) * [W_, H_]), np.float32([[0, 0], [w, 0], [w, h], [0, h]])), (w, h))


def items(f, F, extra):
    c = C[f]; A = {}; st = lambda key, pos, **k: (lambda i, l: stand(i, c, key, pos, log=l, **k)); lad, ringm = extra
    def glow(i, p, r=.3, s=1.):
        u, v = c.px(p); k = c.ppm(p); y, x = np.mgrid[:H, :W]; g = np.maximum(np.exp(-(((x - u) / (r * .55 * k)) ** 2 + ((y - v - .2 * k) / (r * .7 * k)) ** 2)), np.exp(-(((x - u) / (r * .55 * k)) ** 2 + ((y - v + .2 * k) / (r * .7 * k)) ** 2)))[..., None] * s; return np.clip(i * (1 + np.float32([.02, .15, .26]) * g), 0, 255).astype(np.uint8)
    if f == 'B2':
        vm = poly(VAN, 1); cm = poly(CURQ, 1.2); L0 = F
        def curtain(card, name, area):
            def g(i, l):
                s = (cloth(card, name, area)[:, ::-1] * np.float32([.80, .87, .91])).astype(np.uint8); h, w = s.shape[:2]; o = shaded(i, flat(s, 60), np.ones((h, w), np.float32), cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32([(872, 190), (1182, 262), (1140, 1372), (852, 1452)])), L0, cm, None, .93); m = cm * (1 - lad); l.append(m); return mix(i, o, m)
            return g
        A['shower-curtain'] = {k: curtain(k, *v) for k, v in CURT.items()}
        bs = [list(c.on('y', 9.88, (u, 850))[:2]) + [.87] for u in (474, 541, 606)];                 # where B2 has them, inside the opening of the niche
        tr = lambda key, h, **k: (lambda i, l: [i := stand(i, c, key, p, h=h, log=l, **k) for p in bs][-1])
        A['shower-dispensers'] = {'shower-dispensers-cj-ribbed-terracotta-pump-bottle-set3': tr('rib', .18, flip=True, tone=(.86, .88, .90)), 'shower-dispensers-aliexpress-sand-coarse-pottery-pump-bottle-set3': tr('sandp', .17, tone=(.90, .90, .90)), 'shower-dispensers-cj-sand-ribbed-ceramic-pump-bottle': tr('soapR', .165, tone=(.86, .86, .86))}
        def pair(i, l):
            for y in (11.62, 12.98):
                i = glow(i, [6.25, y, 1.65]); q = lambda xa, xb, ya, yb, z0, z1: c.px(np.array([[xa, ya, z1], [xb, yb, z1], [xb, yb, z0], [xa, ya, z0]], float)); sq = lambda b, g: (np.full((20, 20, 3), b, np.uint8), np.ones((20, 20), np.float32)); X = 6.25 - .06
                i = lay(i, sq((26, 26, 28), 1), q(X + .02, 6.25, y + .025, y + .025, 1.61, 1.69), log=l); i = lay(i, sq((118, 140, 156), 1), q(X, X + .02, y + .04, y + .04, 1.54, 1.76), log=l); i = lay(i, 'slab', q(X, X, y - .04, y + .04, 1.54, 1.76), (.98, .98, .98), l)
            return i
        A['vanity-sconces'] = {SLAB: pair}
        def towel(card, name, body, fringe, tone=(.92, .92, .92)):
            def g(i, l):
                # 90 x 180, folded lengthwise to 30, over the upper rung: 70 down in front with the twisted fringe
                n = rot(card, name, body, 420, 760); fr = rot(card, name, fringe, 420, 130); t = np.vstack([n, fr]); a = np.ones(t.shape[:2], np.float32); y, x = np.mgrid[:130, :420]; s = fr.astype(int); bg = np.abs(s - np.median(s[-6:].reshape(-1, 3), 0)).max(2) < 26; a[760:][bg & (y > 34)] = 0; sd = np.linspace(0, 1, 420); t = np.clip(t * (1 - .20 * np.exp(-((sd - .42) / .03) ** 2) - .14 * np.exp(-((sd - .70) / .05) ** 2) + .05 * np.sin(sd * 9))[None, :, None], 0, 255).astype(np.uint8)
                n = []; o = lay(i, (t, a), [(1224, 742), (1382, 742), (1342, 1196), (1184, 1190)], tone, n); m = n[0] * (1 - vm); l.append(m); return mix(i, o, m)
            return g
        TB, TF = [(.525, .03), (.955, .265), (.59, .81), (.145, .54)], [(.145, .54), (.59, .81), (.50, .975), (.03, .70)]
        A['bath-towels'] = {TOW + '-red': towel(TOW, 'sku-CJJT314741704DW', TB, TF), TOW + '-green': towel(TOW, 'sku-CJJT314741708HS', TB, TF), 'bath-towels-cj-diamond-peshtemal-cotton-90x180': towel('bath-towels-cj-diamond-peshtemal-cotton-90x180', 'sku-CJYD190473330DW', [(.45, .10), (.82, .18), (.665, .77), (.215, .70)], [(.215, .70), (.665, .77), (.635, .96), (.14, .80)])}
        A['soap-dispenser'] = {'soap-dispenser-cj-sand-ribbed-ceramic-pump-bottle': st('soapR', [6.07, 12.52, .88], h=.165, flip=True, tone=(.92, .92, .92)), 'soap-dispenser-cj-matte-ceramic-cream-black-pump': st('soapC', [6.07, 12.52, .88], h=.125, tone=(.92, .93, .94)), 'soap-dispenser-aliexpress-beige-travertine-bathroom-accessorie-528496': st('soapT', [6.07, 12.52, .88], h=.175, tone=(.93, .93, .93))}
        vv = [6.1, 12.775, .88]; A['vanity-vase'] = {'vanity-vase-cj-wood-fired-stoneware-bud-vase-12': st('bud', vv, h=.116), 'vanity-vase-aliexpress-sand-oat-bud-vase-g-series': st('g3', vv, h=.128, tone=(.95, .97, .99)), 'vanity-vase-cj-textured-white-glaze-bud-vase-10': st('glaze', vv, h=.10, tone=(.93, .93, .94))}
        A['toothbrush-cup'] = {'toothbrush-cup-cj-silver-travertine-cup': st('cup', [6.03, 12.64, .88], h=.11, tone=(.95, .96, .98))}
        hm = poly([(2368, 903), (2400, 905), (2440, 912), (2492, 900), (2500, 960), (2512, 1040), (2528, 1112), (2524, 1124), (2440, 1126), (2342, 1118), (2350, 1050), (2362, 980)], 1.)
        def hand(ref, keep):
            def g(i, l):
                o = mix(i, F, hm); o = mix(o, F, ringm); m = hm * (1 - ringm * poly(rect(2340, 700, 2520, 903), 0)); l.append(hm); return dye(o, hm, ref, keep)
            return g
        A['hand-towel'] = {HAND + '-caramel': hand(cloth(HAND, 'sku-12000059652536005', (.27, .42, .36, .62)), .8), HAND + '-moss-green': hand(cloth(HAND, 'sku-12000059652536003', (.36, .35, .43, .62)), .8)}
        pl = plant(cv2.imread(S + 'src/B1.png')); A['fixed-plant'] = {'ficus in its pot, not for sale': st(pl, [4.95, 10.2, 0], h=480 / C['B1'].ppm([4.95, 10.2, 0]), foot=193 / 400)}
    else:
        A['wall-sconce'] = {'wall-sconce-aliexpress-wabi-sabi-natural-stone-430468': lambda i, l: stand(glow(i, [4.70, 9.95, 1.70], .3, .9), c, 'cube', [4.70, 10.0, 1.70], h=.16, hang=True, tone=(1., 1., 1.), log=l)}
        cd = [3.86, 9.86, 1.0]; A['candle'] = {'candle-cj-ribbed-matte-ceramic-candle-cup-9': st('ribC', cd, h=.098, tone=(1.12, 1.1, 1.08)), 'candle-cj-matte-footed-ceramic-cup-12': st('foot', cd, h=.080, tone=(.92, .93, .95))}
        pp = [[3.45, 10.06, .95], [3.60, 10.06, .95], [4.12, 10.06, .95], [4.28, 10.06, .95]]; A['ledge-planter'] = {'ledge-planter-aliexpress-terracotta-rim-pot-4pk-14x12': lambda i, l: [i := stand(i, c, 'pot', p, h=.12, tone=(.80, .84, .86), log=l) for p in pp][-1], 'herb-pots-cj-fern-print-terracotta-pot-11-pair': lambda i, l: [i := stand(i, c, 'fern', p, h=.105, tone=(.90, .90, .90), log=l) for p in (pp[1], pp[2])][-1]}
        A['toilet-paper-stand'] = {'toilet-paper-stand-aliexpress-matte-black-freestanding-toilet-paper-stand-with-black': lambda i, l: stand(i, c, 'stand', [4.50, 10.14, 0], h=.63, foot=.5, tone=(.95, .95, .95), log=l)}
        A['bin'] = {'waste-basket-aliexpress-hyacinth-taper-19x28': st('bin', [4.73, 10.14, 0], h=.30, tone=(.86, .88, .90))}
        bp = [4.565, 10.34, 0]; A['toilet-brush'] = {'toilet-brush-cj-fluted-ceramic-holder-black-handle': st('brush', bp, h=.40, tone=(.95, .95, .95)), 'toilet-brush-aliexpress-striped-ceramic-holder-165620-stripes-cream-sand': st('brushS', bp, h=.37), 'toilet-brush-aliexpress-striped-ceramic-holder-165620-carved-brown': st('brushA', bp, h=.37)}
        pl = plant(cv2.imread(S + 'src/B1.png')); A['fixed-plant'] = {'ficus in its pot, not for sale': st(pl, [4.95, 10.2, 0], h=480 / c.ppm([4.95, 10.2, 0]), foot=193 / 400)}
        mt = rot(MAT, 'sku-CJYD289719807GT', [(.115, .715), (.905, .715), (.965, .945), (.04, .945)], 600, 400); wd = rot('bath-mat-cj-solid-wood-slatted-61x45', 'p0', [(.04, .413), (.39, .212), (.957, .445), (.65, .808)], 450, 610); md = cv2.GaussianBlur(np.median(wd, 0)[None], (3, 1), 0); fl = cv2.dilate((np.abs(wd.astype(int) - md).max(2) > 42).astype(np.uint8), np.ones((9, 9))); fl[:26] = fl[-26:] = 0; wd = np.where(fl[..., None] > 0, md, wd).astype(np.uint8);   # the seller's flowers off the slats
        wd = cv2.rotate(wd, cv2.ROTATE_90_CLOCKWISE)
        def flat_(tex, x, y, w, d, t, tone):
            def g(i, l):
                q = lambda z: c.px(np.array([[x - w / 2, y - d / 2, z], [x + w / 2, y - d / 2, z], [x + w / 2, y + d / 2, z], [x - w / 2, y + d / 2, z]])); v = cv2.rotate(tex, cv2.ROTATE_90_CLOCKWISE); a = np.ones(v.shape[:2], np.float32)
                for j in range(6): i = lay(i, (np.full_like(v, np.median(v.reshape(-1, 3), 0)), a), q(t * j / 6), [k * .74 for k in tone], l)
                return lay(i, (v, a), q(t), tone, l)
            return g
        A['bath-mat'] = {MAT + '-return-frame-khaki': flat_(mt, 4.97, 10.65, .40, .60, .02, (.85, .86, .88)), 'bath-mat-cj-solid-wood-slatted-61x45': flat_(wd, 4.955, 10.65, .45, .61, .03, (.9, .9, .9))}
    return A


VIEWS = ('B2', 'B1'); NOSH = ('shower-curtain', 'vanity-sconces', 'wall-sconce', 'hand-towel')


def src():
    os.makedirs(S + 'src', exist_ok=True); os.makedirs(S + 'empty', exist_ok=True)
    for v in FULL:
        if not os.path.exists(S + f'src/{v}.png'): cv2.imwrite(S + f'src/{v}.png', cv2.imread(FULL[v]))
    return {v: cv2.imread(S + f'src/{v}.png') for v in FULL}


def scene(v):
    F = src(); E2, lad, ringm = e2(F['B2'])
    if v == 'B2': E = E2
    else: E = e1(cv2.imread(os.environ.get('HD_BASE_B2') or S + 'med-bath/base-B2.png'), F['B1'])   # built after B2
    cv2.imwrite(S + f'empty/{v}.png', E); return E, items(v, F[v], (lad, ringm))


if __name__ == '__main__': scene('B2')
