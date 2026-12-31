"""Boho living room, one view (M0-B). The things on the table stand on the drawn table top (0.335 m, 4.5 cm under its card)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from med import tile, slab
F0 = R + 'assets/renders/room-whole-b1-2026-12-30/boho-living-room--v2.png'; P0 = R + 'assets/renders/living-room/boho/m0b-2026-12-09/plate-PB2.png'
C = Cam.load('M0-B', 'boho'); ZT = .335; NOSH = ('curtains', 'sofa-cover', 'throw', 'cushion-rust', 'wall-decor', 'accent-sconces', 'pendant', 'planter-plant')
BLIND = [[(201, 98), (467, 214), (467, 560), (484, 598), (470, 620), (201, 576)], [(39, 42), (141, 82), (141, 352), (39, 367)], [(39, 406), (141, 392), (141, 568), (39, 546)]]
THROW = [(1835, 1175), (1960, 1120), (2060, 1130), (2060, 1040), (2090, 1020), (2150, 1028), (2205, 1075), (2222, 1180), (2236, 1290), (2232, 1362), (2205, 1362), (2196, 1300), (2180, 1080), (2110, 1062), (2085, 1090), (2090, 1140), (2070, 1165), (1990, 1350), (2140, 1375), (2120, 1398), (2020, 1385), (1890, 1360), (1880, 1240), (1840, 1220)]
COVER = [[(1615, 1000), (1622, 960), (1660, 946), (1710, 943), (1760, 952), (1840, 958), (1835, 990), (1800, 1080), (1770, 1100), (1610, 1105), (1625, 1085)], [(1228, 1165), (1240, 1130), (1340, 1096), (1480, 1100), (1540, 1105), (1480, 1200), (1460, 1200), (1440, 1190), (1330, 1185), (1260, 1185)], [(1530, 1130), (1560, 1110), (1700, 1100), (1755, 1095), (1745, 1115), (1620, 1130), (1560, 1150)]]
RUST = [(1238, 932), (1300, 925), (1400, 918), (1475, 900), (1490, 1000), (1385, 990), (1392, 1100), (1262, 1108), (1262, 1000)]
GREEN = [(1385, 988), (1500, 996), (1616, 986), (1612, 1040), (1626, 1098), (1500, 1100), (1396, 1110), (1398, 1040)]


def plant_mask(F):
    lab = cv2.cvtColor(F, cv2.COLOR_BGR2LAB).astype(int); p = poly([(660, 600), (1000, 600), (1000, 880), (930, 1000), (920, 1112), (790, 1112), (740, 960), (655, 900)]) * ((lab[..., 1] < 125) | (lab[..., 0] < 85)); return cv2.GaussianBlur(cv2.morphologyEx(p.astype(np.float32), cv2.MORPH_CLOSE, np.ones((3, 3))), (0, 0), .8)


def empty(F):
    P = cv2.resize(cv2.imread(P0), (W, H), interpolation=cv2.INTER_CUBIC); o = F.copy()
    # runner and small things: the bare table of the plate, whole; the rug and floor beside the leg from this picture
    table = [(1240, 1181), (1600, 1197), (1893, 1215), (1893, 1300), (1130, 1300), (1088, 1300), (1088, 1252)]; tb = poly(table, 2); T = toned(F, P, poly([[(1128, 1180), (1450, 1180), (1340, 1500), (1128, 1500)], [(1440, 1190), (1870, 1180), (1870, 1265), (1440, 1265)]]), 60)
    q = cv2.warpAffine(F, np.float32([[1, 0, -78], [0, 1, -12]]), (W, H), borderMode=cv2.BORDER_REFLECT); o = mix(o, q, poly(rect(1262, 1296, 1352, 1502), 4))
    o = mix(o, T, poly([(1128, 1290), (1282, 1290), (1282, 1494), (1128, 1494)], 2)); o = mix(o, T, tb)
    m = (poly([rect(1472, 1062, 1500, 1200), rect(1548, 1078, 1580, 1210), rect(1498, 1160, 1534, 1202), rect(1583, 1160, 1614, 1206)]) * 255).astype(np.uint8); m[(tb > .5)] = 0; o = cv2.inpaint(o, m, 9, cv2.INPAINT_TELEA)
    wall = [rect(1195, 545, 1325, 700), rect(2035, 480, 2215, 700), rect(2240, 560, 2465, 780), [(1500, 0), (1545, 0), (1545, 130), (1680, 200), (1680, 345), (1385, 345), (1385, 200), (1500, 130)]]
    o = wipe(o, P, wall, 7, 60)
    # basket and planter: floor, skirting and wall of the plate; the plant leaves stay, its pot is pasted again
    o = wipe(o, P, [[(740, 1052), (900, 1045), (985, 1100), (1005, 1290), (735, 1270)]], 7, 60); pm = cv2.dilate(plant_mask(F), np.ones((19, 19))); pm[1050:] = 0; o = heal(o, pm, flat(F[250:470, 1000:1350], 30)); return heal(o, rect(708, 630, 752, 668), flat(F[250:470, 1000:1350], 30))


def runners():
    weave = tile(cloth(LIN, 'sku-12000044133070183', (.2, .5, .8, .85)), 400, 1400).astype(np.float32); weave /= weave.mean((0, 1)); linen = lambda p: np.clip(weave * np.percentile(p.reshape(-1, 3), 82 if p.mean() < 60 and np.ptp(p.reshape(-1, 3).mean(0)) < 15 else 50, 0), 0, 255).astype(np.uint8)   # one plain weave, the colour of each SKU
    f1 = lambda card, name, body, fr, n, wd=300, ln=1200, fh=95: (lambda b, f: np.vstack([f[::-1], cv2.resize(np.vstack([b[::-1] if i % 2 else b for i in range(n)]), (wd, ln - 2 * fh), interpolation=cv2.INTER_AREA), f]))(cloth(card, name, body), cv2.resize(cloth(card, name, fr), (wd, fh), interpolation=cv2.INTER_AREA))
    A1 = 'table-runner-aliexpress-boho-macrame-table-runners-263532'; CJ = 'table-runner-cj-woven-crochet-coffee-stripe-120'
    o = {A1 + ':A-1': (f1(A1, 'sku-12000049664148451', (.337, .43, .664, .695), (.337, .70, .664, .79), 4), .30, 1.20), CJ: (f1(CJ, 'm1', (.262, .30, .748, .835), (.255, .85, .752, .902), 3), .30, 1.20)}
    for n, s, a in (('caramel', '12000044133070215', (.26, .50, .41, .68)), ('olive-green', '12000044133070199', (.14, .62, .72, .80)), ('dark-grey', '12000044133070167', (.59, .40, .69, .80)), ('sage-green', '12000044133070183', (.2, .5, .8, .85))): o[LIN + ':' + n] = (linen(cloth(LIN, 'sku-' + s, a)), .40, 1.40)
    return o


def scene():
    F = cv2.imread(F0); E = empty(F); c = C; A = {}; q = lambda p: c.px(np.array(p, float)); st = lambda key, pos, **k: (lambda i, l: stand(i, c, key, pos, log=l, **k))
    def dyed(area, ref, keep, gain=1., f=1.2, pick=None):
        m = poly(area, f)
        if pick is not None: m = m * cv2.GaussianBlur(pick.astype(np.float32), (0, 0), 1)
        def g(i, l): l.append(m); return dye(i, m, ref, keep, gain)
        return g
    lab = cv2.cvtColor(F, cv2.COLOR_BGR2LAB).astype(int)
    def cur(card, name, area, tone):
        """no blind: sky above the balcony, one stack at each side of the doorway, on the line of the blind"""
        def g(i, l):
            i0 = i; s = cloth(card, name, area); sky = np.repeat(np.median(F[640:660, 215:440], (0, 1), keepdims=True), H, 0) * np.linspace(.94, 1.0, H)[:, None, None]; i = mix(i, np.broadcast_to(np.clip(sky, 0, 255), F.shape).astype(np.uint8), poly(BLIND, 1)); n = []
            for p in ([(388, 178), (467, 213), (467, 1202), (388, 1236)], [(39, 42), (120, 74), (120, 1282), (39, 1340)]): i = lay(i, (s, np.ones(s.shape[:2], np.float32)), p, tone, n)
            keep = 1 - poly([(38, 366), (142, 352), (142, 390), (38, 405)]) * 1; keep = keep * (1 - poly([(38, 884), (142, 884), (142, 916), (38, 916)])); l.append(np.max(n, 0) * keep); return mix(i0, i, np.maximum(l[-1], poly(BLIND, 1) * keep))
        return g
    A['curtains'] = {'curtains-aliexpress-natural-reed-roller-blind': dyed(BLIND, np.full((8, 8, 3), cloth('curtains-aliexpress-natural-reed-roller-blind', 'm1', (.1, .4, .8, .88)).reshape(-1, 3).mean(0), np.uint8), 1.0, .72), 'pool-cj-linen-look-tassel-curtain': cur('pool-cj-linen-look-tassel-curtain', 'p2', (.42, .02, .74, .48), (.95, .97, 1.0)), 'curtains-cj-linen-yarn-sheer-tab': cur('curtains-cj-linen-yarn-sheer-tab', 'sku-CJYD190543830DW', (.13, .045, .40, .965), (.98, 1.0, 1.02))}
    wd = lambda k, d, t=(1, 1, 1): (lambda i, l: lay(i, k, quad(c, [1.8, .02, 1.42], d, d, 'y'), t, l))
    A['wall-decor'] = {'wall-decor-cj-water-hyacinth-round-38': wd('wd1', .38, (.95, .95, .97)), 'wall-decor-cj-corn-husk-round-38': wd('wd2', .38, (.95, .96, .97)), 'wall-decor-aliexpress-natural-raffia-woven-bohemian-763597': wd('wd3', .30)}
    def two(f1, f2): return lambda i, l: f2(f1(i, l), l)
    lamp = lambda x, r: st('lamp', [x, .14, 1.50], w=.235, foot=.66 if r else .34, flip=r); cane = lambda x, r: st('cane', [x, .16, 1.37], w=.22, foot=.38 if r else .62, flip=r)
    A['accent-sconces'] = {LAMP: two(lamp(-.85, False), lamp(1.25, True)), 'kitchen-sconce-aliexpress-natural-woven-bohemian-rattan-778712': two(cane(-.85, True), cane(1.25, False))}
    def pend(key, w, h, capx=.5):
        def g(i, l):
            u, v = c.px([.2, 1.7, 1.9]); k = c.ppm([.2, 1.7, 1.9]); j = i.copy(); top = int(v - h * k + 4); cv2.rectangle(j, (int(u) - 2, 0), (int(u) + 1, top), (52, 62, 78), -1); m = np.zeros((H, W), np.float32); m[:top, int(u) - 2:int(u) + 2] = 1; l.append(m); return stand(j, c, key, [.2, 1.7, 1.9], w=w, tone=(.93, .96, 1.02), foot=capx, log=l)
        return g
    A['pendant'] = {'pendant-aliexpress-dense-woven-rattan-dome-pendant': pend('pend1', .40, .29), 'pendant-aliexpress-handwoven-bamboo-wave-pendant': pend('pend2', .50, .20, .47), 'pendant-aliexpress-rustic-woven-pendant-light-200914': pend('pend3', .17, .19)}
    plant = plant_mask(F)
    def planter(key, w, rim, **k):
        def g(i, l):   # the plant is a filler: it moves down into the real rim
            p = [-1.78, .62, 0]; i = stand(i, c, key, p, w=w, log=l, tone=(.92, .95, 1.0), **k); rv = c.px([-1.78, .62, rim])[1] + .02 * c.ppm(p); dy = rv - 1094; T = np.float32([[1, 0, 0], [0, 1, dy]]); f = cv2.warpAffine(F, T, (W, H), borderMode=cv2.BORDER_REPLICATE); m = cv2.warpAffine(plant, T, (W, H))
            m[int(rv) + 5:] = 0; l.append(m); return mix(i, f, m)
        return g
    A['planter'] = {'planter-cj-seagrass-belly': planter('pl1', .35, .335), 'planter-aliexpress-tall-natural-seagrass-planter-basket-with-rope': planter('pl2', .33, .395, foot=.44)}
    A['basket'] = {'basket-cj-seagrass-belly-xl': st('bk1', [-1.42, .8, 0], w=.38, tone=(.95, .98, 1.02)), 'basket-cj-jute-rope-cylinder': st('bk2', [-1.42, .8, 0], w=.35, tone=(.95, .97, 1.0)), 'basket-cj-seagrass-linen-band-basket-large-32': st('bk3', [-1.42, .8, 0], w=.40, tone=(1.05, 1.05, 1.05))}
    pick = (lab[..., 2] > 134) & (lab[..., 0] < 200)
    A['sofa-cover'] = {'bedspread-cj-waffle-gauze-fringe-150x200': dyed(COVER, cloth('bedspread-cj-waffle-gauze-fringe-150x200', 'sku-CJZW264585004DW', (.30, .55, .45, .75)), .8), 'throw-cj-cotton-gauze-fringe-200x230-linen': dyed(COVER, cloth('throw-cj-cotton-gauze-fringe-200x230-linen', 'p2', (.56, .585, .78, .665)), .1, 1.05)}
    A['throw'] = {'sofa-cover-cj-cotton-muslin-fringe:pecan': dyed(THROW, cloth('sofa-cover-cj-cotton-muslin-fringe', 'sku-CJYD205807508HS', (.35, .6, .6, .8)), .55, 1.05, pick=cv2.morphologyEx(((lab[..., 1] > 136) & (lab[..., 0] < 130)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9))))}
    A['cushion-rust'] = {'cushions-cj-washed-cotton-frayed:rust-orange-50x50': dyed(RUST, cloth('cushions-cj-washed-cotton-frayed', 'sku-CJZT218451524XC', (.3, .45, .7, .62)), .8)}
    gm = poly(GREEN, 1)
    def green(i, l): ct, al = cut('green'); h, w = al.shape; i = dye(i, gm, ct[60:-60, 60:-60], .7); return shaded(i, ct, al, cv2.getPerspectiveTransform(np.float32([[4, 4], [w - 4, 4], [w - 4, h - 4], [4, h - 4]]), np.float32([(1387, 990), (1617, 988), (1626, 1098), (1396, 1107)])), F, gm, l)
    A['cushion-green'] = {FLAX + ':avocado-green': green}
    cq = [(1896, 928), (2116, 950), (2076, 1152), (1842, 1112)]; cm = poly(cq)
    def cream(i, l): ct, al = cut('cream'); h, w = al.shape; i = cv2.inpaint(i, (poly([rect(1876, 940, 1912, 984), [(2095, 950), (2142, 950), (2142, 1012), (2108, 1012)], rect(1774, 1096, 1850, 1122), [(2030, 1118), (2084, 1118), (2084, 1160), (2030, 1160)]]) * 255).astype(np.uint8), 9, cv2.INPAINT_TELEA); return shaded(i, ct, al, cv2.getPerspectiveTransform(np.float32([[4, 4], [w - 4, 4], [w - 4, h - 4], [4, h - 4]]), np.float32(cq)), F, cv2.erode(cm, np.ones((25, 25))), l)
    A['cushion-cream'] = {'cushions-cj-cream-cotton-tassel-45': cream}
    def run(t, w, ln):
        def g(i, l):
            x0, x1 = -.18 - w / 2, -.18 + w / 2; k = len(t); d = (ln - .70) / 2; a, b = int(k * d / ln), int(k * (1 - d / ln)); al = np.ones(t.shape[:2], np.float32); f = 4
            i = lay(i, (t[a:b], al[a:b]), q([[x0, 1.38, ZT + .004], [x1, 1.38, ZT + .004], [x1, 2.075, ZT + .004], [x0, 2.075, ZT + .004]]), (.92, .95, .98), l); return lay(i, (t[b - f:], al[b - f:]), q([[x0, 2.076, ZT + .006], [x1, 2.076, ZT + .006], [x1, 2.08, ZT - d], [x0, 2.08, ZT - d]]), (.76, .80, .84), l)
        return g
    A['table-runner'] = {k: run(*v) for k, v in runners().items()}
    A['tray'] = {'desk-tray-cj-acacia-organic-tray-30x20': lambda i, l: slab(i, c, 'tray1', .6, 1.8, .30, .20, .02, ZT, l, (.8, .82, .85)), 'nightstand-tray-aliexpress-acacia-rounded-rect-tray-30x20-454644': lambda i, l: slab(i, c, 'tray2', .6, 1.8, .30, .20, .02, ZT, l, (.75, .78, .8))}
    bp = [.6, 1.85, ZT + .02]; A['bowl'] = {'bowl-aliexpress-carved-paulownia-dough-bowl-25-223208': st('bowl1', bp, w=.25, sq=.8, tone=(.9, .92, .95)), 'bowl-cj-speckled-stoneware-rattan-handle-bowl-19': st('bowl2', bp, w=.225, sq=.95, tone=(.95, .95, .95)), 'bowl-cj-vietnam-rattan-fruit-plate-23-living': st('bowl3', bp, w=.23, sq=.62, tone=(.85, .86, .88))}
    def ch(i, l):
        for p in ([.13, 1.58, ZT], [.26, 1.67, ZT]): k = c.ppm(p); u, v = c.px(p); i = stand(i, c, 'chamber', p, w=.10, sq=.85, tone=(.92, .94, .97), foot=.55, log=l); m = np.zeros((H, W), np.float32); cv2.rectangle(m, (int(u - .011 * k), int(v - .215 * k)), (int(u + .011 * k), int(v - .043 * k)), 1, -1); i = mix(i, np.full_like(i, (182, 212, 230)), m); l.append(m)
        return i
    A['candle-holders'] = {'candle-holders-cj-ceramic-chamberstick-beige-pair': ch}
    return E, A


if __name__ == '__main__': cv2.imwrite(S + 'empty/M0-B.png', scene()[0])
