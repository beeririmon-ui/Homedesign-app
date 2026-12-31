"""Nordic master bedroom: MB0 is the first view, the bed wall, headboard and sun grid of MB1 are computed from it. python3.12 -I nordic.py -> empties; run.py nordic-master builds the rest.
HD_C71=<scratch>/collage72. Coordinates: docs/briefs/two-view-truth-2026-12-31.json + truth_fix.json; sizes: the cards. After MB0 is painted: HD_BASE_MB0=<painted MB0>.
To change a product: put another line first in its slot in items() (the first line is what the base shows) and its cut in CUTS."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib; from lib import *
from med import band, tile, slab
AS = R + 'assets/renders/'; rd = lambda p: cv2.resize(cv2.imread(p), (W, H), interpolation=cv2.INTER_CUBIC)
PLATE = {'MB0': AS + 'fb119-rooms-2026-12-18/master-prep/plate-nordic-master-MB0.jpg', 'MB1': AS + 'fb119-rooms-2026-12-18/master/plate-nordic-master-MB1.jpg'}
C = {f: Cam.load(f, 'nordic') for f in ('MB0', 'MB1')}
DRUM = 'bedside-sconces-cj-linen-half-drum-black-trim'; PURE = 'pillowcases-cj-pure-linen-envelope-pair-48x74'; WAF = 'throw-cj-waffle-blanket-200x230-beige'
CUTS = {
 'drum': (DRUM, 'sku-CJYD270865301AZ', 'p', [[(.307, .222), (.36, .214), (.50, .214), (.60, .222), (.695, .228), (.699, .25), (.699, .57), (.695, .585), (.60, .592), (.50, .598), (.36, .597), (.307, .59)]]), 'wave': ('bedside-sconces-cj-linen-wave-flush', 'sku-CJYD272955702BY', 'w', (.25, .28, .75, .72)),
 'jar30': ('vase-cj-black-matte-stoneware-jar-30', 'sku-CJJT198137605EV', 'p', [[(.345, .083), (.36, .075), (.5, .07), (.65, .075), (.665, .085), (.66, .105), (.70, .14), (.728, .19), (.733, .26), (.725, .4), (.70, .62), (.672, .82), (.655, .925), (.63, .94), (.5, .945), (.36, .94), (.335, .925), (.32, .82), (.288, .62), (.263, .4), (.255, .26), (.262, .19), (.295, .14), (.35, .105)]]),
 'bottle': ('nightstand-vase-aliexpress-handmade-wabi-sabi-vase-665862', 'sku-12000045681158503', 'g', (.36, .24, .64, .80)), 'black': ('trinket-dish-cj-organic-ceramic-tray-black', 'p1', 'w', (.49, .29, .89, .52)),
 'dishB': ('trinket-dish-aliexpress-retro-raw-rim-dish-8-5', 'sku-12000043383204411', 'g', (.10, .20, .91, .86)), 'cone': ('candle-holders-cj-travertine-pedestal', 'sku-CJYD201648001AZ', 'w', (.33, .25, .67, .885)), 'coal': ('candle-holders-aliexpress-charcoal-stoneware-candle-plate-9-pair', 'sku-12000036735506414', 'p', [[(.18, .49), (.20, .455), (.28, .42), (.37, .405), (.46, .402), (.56, .405), (.66, .425), (.73, .46), (.752, .49), (.745, .57), (.72, .62), (.62, .665), (.47, .687), (.32, .665), (.22, .62), (.19, .57)]]),
 'lampF': ('floor-lamp-aliexpress-wabi-sabi-japan-floor-217361', 'sku-12000040566517689', 'p', [[(.443, .147), (.555, .147), (.555, .663), (.443, .663)], [(.437, .445), (.452, .445), (.457, .60), (.455, .70), (.434, .912), (.421, .912), (.434, .66)], [(.546, .445), (.561, .445), (.566, .62), (.586, .912), (.572, .912), (.545, .70), (.543, .60)], [(.495, .66), (.511, .66), (.510, .862), (.495, .862)]]),
 'bag': ('magazine-holder-cj-felt-log-basket', 'p1', 'w', (0, 0, 1, 1)), 'bagF': ('magazine-holder-cj-felt-log-basket', 'sku-CJYD276054802BY', 'g', (.05, .11, .985, .885)),
 'pea': (FLAX, 'sku-12000048653852325', 'p', [[(.105, .277), (.16, .305), (.25, .335), (.40, .36), (.55, .375), (.70, .375), (.85, .365), (.935, .355), (.945, .365), (.93, .42), (.90, .50), (.885, .60), (.885, .70), (.90, .78), (.925, .85), (.90, .862), (.80, .855), (.70, .83), (.55, .80), (.40, .785), (.25, .775), (.12, .765), (.085, .765), (.075, .745), (.10, .70), (.11, .60), (.115, .50), (.115, .40)]]), 'coalC': ('cushions-cj-linen-look-charcoal', 'sku-CJZT113551672TG', 'g', (.03, .05, .955, .945)), 'boucle': ('cushions-cj-boucle-teddy', 'sku-CJZT228600103CX', 'g', (.12, .19, .89, .90))}
CUT.update(CUTS)
CLOTH = {'natural': (PURE, 'sku-CJYD223749801AZ', (.42, .72, .72, .86)), 'button': ('pillowcases-cj-linen-pair-coconut-button', 'p1', (.45, .38, .7, .5)), 'half': ('pillowcases-cj-washed-linen-envelope-pair-48x74-half-white', 'sku-CJYD223749804DW', (.25, .52, .75, .62)),
 'bed1': ('bedding-cj-washed-linen-natural-set', 'sku-CJCS278387611KP', (.40, .27, .60, .40)), 'bed2': ('bedding-cj-cotton-linen-gauze-cover-natural-220x240', 'p3', (.38, .50, .66, .72)), 'bed3': ('bedding-cj-plain-linen-flat-sheet-raw-jute-260x280', 'p0', (.60, .55, .85, .70)),
 'waf': (WAF, 'sku-CJCS275531425YB', (.70, .665, .80, .715)), 'wafG': ('throw-cj-waffle-blanket-200x230-light-grey', 'sku-CJCS275531428BY', (.43, .72, .52, .80)), 'plain': ('throw-cj-cotton-linen-light-gray-200x230', 'p1', (.41, .595, .60, .64)),
 'ivory': ('sofa-cover-cj-cotton-muslin-fringe', 'sku-CJYD205807526ZA', (.44, .41, .49, .53)), 'mus': ('bench-throw-aliexpress-muslin-6-layer-light-gray-130x150-556353', 'sku-12000058941431812', (.42, .65, .58, .86))}
CUR = {'curtains-aliexpress-linen-blend-s-fold-180502': ('p1', (.135, .10, .33, .955), (.90, .90, .90)), 'curtains-cj-japanese-linen-half-shade': ('sku-CJYD218713946TG', (.02, .02, .70, .52), (1., 1., 1.)), 'curtains-aliexpress-cotton-linen-curtain-look-902882': ('p0', (.53, .20, .76, .74), (.90, .92, .96))}
BED0 = [(880, 985), (930, 972), (1790, 978), (1935, 1045), (2080, 1120), (2180, 1215), (2245, 1300), (2310, 1400), (2372, 1500), (2395, 1530), (335, 1530), (355, 1500), (455, 1300), (530, 1200), (600, 1140), (715, 1075), (800, 1035)]
PIL0 = [[(955, 806), (1100, 806), (1345, 803), (1338, 830), (1290, 832), (1205, 818), (1232, 900), (1225, 968), (1100, 970), (1000, 978), (930, 981), (965, 930), (985, 880), (972, 830)], [(1375, 805), (1500, 806), (1640, 809), (1768, 808), (1750, 850), (1745, 880), (1770, 940), (1795, 982), (1650, 975), (1515, 966), (1498, 880), (1495, 812), (1390, 835)]]
CUSH0 = [(1205, 818), (1290, 832), (1370, 838), (1495, 812), (1498, 880), (1515, 965), (1370, 969), (1225, 968), (1232, 900)]
PIL1 = [[(1165, 732), (1280, 738), (1402, 737), (1395, 760), (1292, 747), (1280, 810), (1263, 885), (1180, 876), (1100, 868), (1128, 800)], [(1412, 740), (1520, 756), (1610, 757), (1702, 745), (1688, 800), (1665, 914), (1580, 905), (1500, 897), (1508, 810), (1518, 757), (1420, 760)]]
CUSH1 = [(1292, 746), (1400, 763), (1518, 757), (1506, 820), (1496, 909), (1380, 897), (1262, 885), (1280, 810)]
TABL0 = [(503, 1032), (505, 1018), (583, 984), (850, 984), (850, 1060), (700, 1085), (600, 1140), (530, 1210), (512, 1262)]
TABL1 = [(826, 843), (900, 832), (1078, 840), (1078, 858), (1070, 880), (835, 905), (834, 858)]; TABR1 = [(1713, 916), (1795, 890), (2032, 910), (2030, 925), (2024, 1255), (1950, 1260), (1722, 1222)]


def e0(F):
    """MB0 as one empty room: walls, headboard, tables and floor of the empty plate in the light of the furnished picture; window, duvet, two pillows and the cushion as drawn (a pose, dyed later). Also returns the room without the bed"""
    P = rd(PLATE['MB0']); off = np.maximum.reduce([poly([rect(330, 0, 590, 1430), rect(560, 330, 975, 800), rect(1780, 330, 2170, 800), rect(2140, 420, W, H), rect(560, 780, 850, 1040), rect(1960, 850, 2140, 1040)]), poly(BED0, 0, 61), poly(PIL0, 0, 41)])
    B = toned(F, P, off, 170)
    # the floor right of the bed is the one of MB1, seen from here: the same boards and the same sun in both views
    ff, _ = warp(rd(PLATE['MB1']), plane_H(C['MB1'], C['MB0'], 'z', 0)); z = np.s_[1300:1420, 2560:2710]; ff = np.clip(ff * (B[z].reshape(-1, 3).mean(0) / ff[z].reshape(-1, 3).mean(0)) * .74, 0, 255).astype(np.uint8); v = int(C['MB0'].px([0, 17.66, 0])[1]); B = mix(B, ff, poly([(2140, v), (W, v), (W, H), (2140, H)], 2))
    lf = flat(F[1430:1520, 170:320], 40); lf = np.tile(np.vstack([lf, lf[::-1]]), (9, 20, 1))[:H, :W]; B = mix(B, lf, poly([(330, 1378), (560, 1262), (700, 1262), (700, 1530), (330, 1530)], 2.5))
    sh = lambda i, dx, dy: cv2.warpAffine(i, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H)); B = mix(B, sh(F, 90, -45), poly([(330, 1270), (428, 1225), (428, 1330), (330, 1378)], 1.5)); B = mix(B, sh(B, -130, 0), poly([(2140, 1180), (2275, 1180), (2275, v), (2140, v)], 1.5))   # skirting where the white mattress stood
    o = mix(B, F, poly([(0, 0), (338, 0), (338, 1530), (0, 1530)], 3)); o = mix(o, F, np.maximum(poly(BED0, 1.5), np.maximum(poly(PIL0, 1), poly(CUSH0, 1)))); t = poly(TABL0, 1) * (1 - poly(BED0, 1)); o = mix(o, B, t)
    old = [(790, 1036), (1300, 1034), (1900, 1044), (2085, 1115), (2205, 1250), (2175, 1252), (2060, 1178), (1900, 1160), (1400, 1176), (700, 1176), (570, 1218), (505, 1258), (550, 1170), (680, 1080)]
    return heal(o, old, soft(F[1380:1500, 1500:2150])), B


def soft(p, k=.35): f = flat(p, 18).astype(np.float32); m = f.reshape(-1, 3).mean(0); return (m + (f - m) * k).astype(np.uint8)


def wall(E0):
    """the bed wall in metres, 500 px each, from MB0: X -2.25..2.05, Z 2.90..0; above the frame of MB0 the moulding closes at 2.45 and the plaster runs on"""
    k = 500; X0, X1, Z1 = -2.25, 2.05, 2.90; w, h = int((X1 - X0) * k), int(Z1 * k); a = C['MB0']; M = np.linalg.inv(a.plane('y', 17.66)); G = np.float64([[k, 0, -X0 * k], [0, -k, Z1 * k], [0, 0, 1]]); T = cv2.warpPerspective(E0, G @ M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    r = lambda z: int(round((Z1 - z) * k)); c = lambda x: int(round((x - X0) * k)); t = r(2.33); T[:t] = T[t:2 * t][::-1][:t]; n = r(2.45); m = cv2.GaussianBlur(np.median(T[t:t + 50], 0)[None].astype(np.float32), (0, 0), 70); m = np.minimum(m, np.median(m[0], 0) * 1.03); src = flat(T[r(2.30):r(1.95), c(.6):c(1.4)], 60).astype(np.float32); src -= src.reshape(-1, 3).mean(0)
    while src.shape[1] < w: src = np.hstack([src, src[:, ::-1]])
    while src.shape[0] < n: src = np.vstack([src, src[::-1]])
    T[:n] = np.clip(m + src[:n, :w], 0, 255); y = r(1.50); b = np.hstack([T[y:y + 50, c(.0):c(.30)][:, ::k_] for k_ in (1, -1) * 4])[::-1, :c(.44) - c(-1.80)].astype(np.float32); y = r(2.50); al = np.minimum(1, np.minimum(np.arange(50), np.arange(50)[::-1]) / 8.)[:, None, None]; q = np.s_[y:y + 50, c(-1.80):c(.44)]; T[q] = T[q] * (1 - al) + b * al
    g, n = c(.99), c(.99) - c(.66); T[r(.62):r(.25), c(.66):g] = np.median(T[r(.72):r(.63), c(.66):g], 0)[None]; T[r(.25):, c(.66):g] = T[r(.25):, g:g + n][:, ::-1]   # behind the bedside table
    e = c(1.83); T[:, e:] = T[:, 2 * e - w - 1:e - 1][:, ::-1]; return T, G


def e1(E0, F, B0):
    """MB1: window side, bed, bench and floor of its own picture; wall, moulding, sun and headboard computed from MB0. B0 = MB0 without the bed"""
    a, b = C['MB0'], C['MB1']; P = rd(PLATE['MB1']); T, G = wall(B0); o = F.copy()
    # one light in both views: the whole of MB1 takes the greige of the wall of MB0
    V = cv2.warpPerspective(T, b.plane('y', 17.66) @ np.linalg.inv(G), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); s = np.s_[120:460, 915:1040]; g = V[s].reshape(-1, 3).mean(0) / P[s].reshape(-1, 3).mean(0); g = g / g.mean() * .97; tn = lambda i: np.clip(i * g, 0, 255).astype(np.uint8); F, P, o = tn(F), tn(P), tn(o)
    fl = lambda x: tuple(b.px([x, 17.66, 0])); m = [[(745, 30), (940, 60), (940, 880), (745, 920)], [(815, 680), (1095, 680), (1095, 866), (990, 880), (815, 905)], rect(1835, 800, 1960, 922), rect(1945, 1060, 2370, 1500), rect(2430, 1130, W, 1530)]; o = wipe(o, P, m)
    # the bench is the clean one of the plate; behind the old throw run duvet and rug
    lin = soft(F[1090:1180, 960:1160], .5); rug = flat(F[1380:1490, 1230:1420], 30)
    o = heal(o, [(385, 1048), (520, 1056), (700, 1088), (900, 1150), (925, 1290), (840, 1290), (560, 1180)], lin); o = heal(o, [(140, 1190), (480, 1230), (440, 1330), (345, 1518), (295, 1518), (150, 1240)], rug)
    BN = [[(0, 1096), (268, 1036), (880, 1164), (866, 1200), (866, 1530), (812, 1530), (800, 1275), (612, 1335), (612, 1530), (538, 1530), (536, 1338), (52, 1180), (48, 1412), (0, 1412)], [(218, 1235), (270, 1250), (270, 1342), (222, 1342)]]; o = mix(o, P, poly(BN, 1))
    # old throw out: duvet to a hem over the rail, rail of the plate, rug under it
    o = mix(o, P, poly([(1245, 1335), (1500, 1190), (1665, 1095), (1722, 1020), (1722, 1120), (1500, 1225), (1250, 1345)], 1.5)); o = heal(o, [(1215, 1360), (1530, 1215), (1545, 1262), (1400, 1330), (1300, 1395), (1255, 1390)], rug)
    o = mix(o, P, poly([(290, 860), (830, 860), (830, 900), (600, 935), (330, 990), (290, 990)], 1)); D = heal(F, [(455, 925), (560, 885), (720, 880), (1330, 940), (1430, 985), (1470, 1090), (1535, 1255), (1400, 1330), (1290, 1395), (1245, 1385), (1225, 1180), (1190, 1080), (1050, 1020)], lin)
    hem = [(1215, 1345), (1250, 1318), (1330, 1282), (1440, 1236), (1500, 1208), (1560, 1170), (1500, 1000), (1420, 960), (1330, 930), (1000, 895), (800, 888), (600, 914), (440, 947), (400, 975), (1050, 1040), (1190, 1100)]; o = mix(o, D, poly(hem, 1.5))
    bed = np.maximum(np.maximum(poly(PIL1, 1), poly(CUSH1, 1)), poly([(1090, 862), (1480, 893), (1722, 905), (1722, 1130), (1500, 1230), (440, 990), (440, 950), (600, 914), (800, 888)], 1.2)); tb = np.maximum(poly(TABL1, 1), poly(TABR1, 1))
    wl = poly([(905, 84), (1300, 0), (W, 0), (W, int(fl(1.86)[1])), (int(fl(.6)[0]), int(fl(.6)[1])), (905, 1010)], 1.2); wl *= (1 - np.maximum(bed, tb)); U = mix(o, V, wl)
    # headboard of MB0 on its own plane, 6 cm off the wall
    hx = [-1.615, .215]; hq = lambda c: np.float32(c.px(np.array([[hx[0], 17.72, 1.15], [hx[1], 17.72, 1.15], [hx[1], 17.72, .45], [hx[0], 17.72, .45]]))); q0 = np.float32(a.px(np.array([[hx[0], 17.66, 1.152], [hx[1], 17.66, 1.152], [hx[1], 17.66, .45], [hx[0], 17.66, .45]])))
    hb = cv2.warpPerspective(B0, cv2.getPerspectiveTransform(q0, hq(b)), (W, H), flags=cv2.INTER_CUBIC); hm = poly([tuple(p) for p in hq(b)], 1) * (1 - np.maximum(bed, tb)); sd = poly([tuple(b.px([hx[1], 17.72, 1.15])), tuple(b.px([hx[1], 17.66, 1.15])), tuple(b.px([hx[1], 17.66, .4])), tuple(b.px([hx[1], 17.72, .4]))], 1) * (1 - np.maximum(bed, tb))
    U = mix(mix(U, hb, hm), np.full_like(U, np.uint8(np.median(hb[640:660, 1500:1700].reshape(-1, 3), 0) * .75)), sd)
    U = mix(U, np.clip(U * .86, 0, 255).astype(np.uint8), poly(TABR1, 1))
    # bedside table as MB0: a drawer over an open shelf, no door
    d = np.float32([(1746, 994), (1934, 1010), (1933, 1194), (1746, 1166)]); r = np.zeros((184, 188, 3), np.float32); col = np.median(U[1000:1160, 1980:2015].reshape(-1, 3), 0); r[:] = col * .30; r *= np.linspace(.75, 1.2, 184)[:, None, None]; r[:, :26] = col * .55; r[158:] = col * .72; r[156:158] = col * .4; r[:5] *= .6; return lay(U, (np.clip(r, 0, 255).astype(np.uint8), np.ones((184, 188), np.float32)), d)


def bagcut():
    """the felt bag of p1 (its short end to the left, as MB0 sees it), in the dark grey of its SKU photo. The logs are the seller's prop: out; two plain booklets stand in it"""
    c, al = cut('bag'); c = np.where(np.ptp(c, 2)[..., None] > 45, c * .85, c * np.float32([.66, .74, .78])).astype(np.uint8); al = al.astype(np.float32).copy(); h, w = al.shape; f = lambda p: np.int32((np.float32(p) - [.015, .11]) / [.97, .785] * [w, h]); z = lambda p: cv2.fillPoly(np.zeros((h, w), np.uint8), [f(p)], 1) > 0
    rim = [(.235, .35), (.29, .41), (.34, .46), (.40, .502), (.48, .53), (.60, .537), (.70, .53), (.80, .495), (.86, .44)]; back = [(.86, .30), (.76, .33), (.68, .36), (.58, .40), (.46, .41), (.34, .385), (.24, .33), (.15, .29)]
    al[z([(.125, .26), (.22, .235), (.40, .18), (.50, .17), (.66, .19), (.69, .24), (.755, .30), (.85, .37), (.86, .44)] + rim[::-1] + [(.225, .33)])] = 0; al[z([(.10, .24), (.155, .265), (.20, .295), (.245, .335), (.30, .40), (.30, .2), (.12, .2)])] = 0; q = z(rim + back); c[q] = (34, 33, 33); al[q] = 1; up = z([(.0, .11)] + [(.235, .11)] + rim + [(.86, .11)])
    for b, t in (([(.42, .17), (.66, .145), (.70, .54), (.48, .54)], .90), ([(.34, .20), (.58, .175), (.63, .54), (.41, .54)], 1.)):
        q = z(b) & up; c[q] = np.uint8(np.float32([206, 218, 224]) * t); al[q] = 1; e = cv2.polylines(np.zeros((h, w), np.uint8), [f(b)], True, 1, 3) > 0; c[e & up] = (150, 160, 166)
    return c, al


def items(f, F, cl):
    c = C[f]; m0 = f == 'MB0'; A = {}; zl, zr = (.55, .55) if m0 else (.525, .54); st = lambda key, pos, **k: (lambda i, l: stand(i, c, key, pos, log=l, **k))
    def both(*fs):
        def g(i, l):
            for q in fs: i = q(i, l)
            return i
        return g
    TB = poly(TABL0 if m0 else TABL1, 1) if m0 else np.maximum(poly(TABL1, 1), poly([(300, 990), (600, 914), (800, 888), (1000, 860), (1000, 1300), (300, 1300)], 1))
    def curt(card, name, area, tone):
        def g(i, l):
            s = cloth(card, name, area); yn, yf = 18.30, 17.74; q = c.px(np.array([[-2.12, yn, 2.72], [-2.12, yf, 2.72], [-2.12, yf, .01], [-2.12, yn, .01]]))
            n = []; o = paste(i, s, np.ones(s.shape[:2], np.float32), cv2.getPerspectiveTransform(np.float32([[0, 0], [s.shape[1], 0], [s.shape[1], s.shape[0]], [0, s.shape[0]]]), np.float32(q)), tone, n); x = n[0] * (1 - TB); l.append(x); return mix(i, o, 1 - TB)
        return g
    A['curtains'] = {k: curt(k, *v) for k, v in CUR.items()}
    def glow(i, p, r=.33): u, v = c.px(p); k = c.ppm(p); y, x = np.mgrid[:H, :W]; g = np.exp(-(((x - u) / (r * k)) ** 2 + ((y - v) / (r * 1.1 * k)) ** 2))[..., None]; return np.clip(i * (1 + np.float32([.02, .10, .17]) * g), 0, 255).astype(np.uint8)
    SC = [[-1.875, 17.76, 1.27], [.475, 17.76, 1.27]]; sc = lambda key, w, h: (lambda i, l: [i := stand(glow(i, p), c, key, p, w=w * (1 if m0 else .93), hang=True, tone=(.93, .96, .98), log=l, sq=h) for p in SC][-1])
    A['bedside-sconces'] = {DRUM: sc('drum', .25, 1.), 'bedside-sconces-cj-linen-wave-flush': sc('wave', .24, 1.)}
    nv = [-1.95, 17.84, zl]; DK = (.92, .92, .92) if m0 else (1., 1., 1.)
    A['nightstand-vase'] = {'vase-cj-white-plum-hand-thrown': st('plum', nv, h=.33, tone=(1.0, .99, .98)), 'vase-cj-black-matte-stoneware-jar-30': st('jar30', nv, h=.30, tone=(1.25, 1.25, 1.25)), 'nightstand-vase-aliexpress-handmade-wabi-sabi-vase-665862': st('bottle', nv, h=.245, tone=(1.05, 1.02, .98))}
    dp = [-1.73, 17.985, zl]; A['trinket-dish'] = {'trinket-dish-cj-organic-ceramic-tray-black': st('black', dp, w=.16, sq=.62, tone=(1.0, 1.08, 1.15)), 'trinket-dish-aliexpress-retro-raw-rim-dish-8-5-1pcs-style-b': st('dishB', dp, w=.085, sq=.5, tone=DK), 'trinket-dish-cj-travertine-rough-edge-10x10': lambda i, l: slab(i, c, 'tile', dp[0], dp[1], .10, .10, .018, zl, l, (1.05, 1.05, 1.05)), 'trinket-dish-aliexpress-retro-raw-rim-dish-8-5-1pcs-style-a': st('dish2', dp, w=.085, sq=.5, tone=DK)}
    cp = [[.58, 17.84, zr], [.42, 17.92, zr]]
    def candle(i, p, top, d, h, l):
        k = c.ppm(p); u, v = c.px([p[0], p[1], p[2] + top]); w, t = max(6, int(d * k)), int(h * k); e = max(2, int(w * .13)); q = np.zeros((t + 2 * e, w, 3), np.uint8); a = np.zeros(q.shape[:2], np.float32); cv2.rectangle(a, (0, e), (w - 1, t + e), 1, -1); cv2.ellipse(a, (w // 2, e), (w // 2, e), 0, 0, 360, 1, -1); cv2.ellipse(a, (w // 2, t + e), (w // 2, e), 0, 0, 180, 1, -1)
        q[:] = (198, 218, 226); q = (q * np.linspace(1.04, .82, w)[None, :, None]).clip(0, 255).astype(np.uint8); cv2.ellipse(q, (w // 2, e), (w // 2 - 1, e - 1), 0, 0, 360, (212, 230, 238), -1); return paste(i, q, a, np.float32([[1, 0, u - w / 2], [0, 1, v - t - e], [0, 0, 1]]), log=l)
    def cones(i, l):
        for p in cp: i = candle(i, p, .098, .045, .05, l); i = stand(i, c, 'cone', p, h=.11, tone=(.95, .96, .97), log=l)
        return i
    pr = lambda key, w, sq: both(*[st(key, p, w=w, sq=sq) for p in cp]); A['candle-holders'] = {'candle-holders-cj-travertine-pedestal': cones, 'candle-holders-aliexpress-charcoal-stoneware-candle-plate-9-pair': pr('coal', .09, .8), 'candle-holders-cj-black-iron-ball-foot-plate-11': pr('plate', .11, 1.)}
    # bedding, pillows and the lumbar keep the drawn pose, the cloth is the seller's
    pm = poly(PIL0 if m0 else PIL1, 1.2); cm = poly(CUSH0 if m0 else CUSH1, 1.); pm = pm * (1 - cm); dv = poly(BED0, 1.5) * (1 - np.maximum(pm, cm)) if m0 else poly([(1090, 868), (1262, 885), (1495, 909), (1600, 960), (1662, 1112), (1600, 1140), (1560, 1172), (1500, 1208), (1330, 1282), (1250, 1318), (1240, 1345), (1195, 1392), (1010, 1390), (965, 1330), (900, 1290), (905, 1250), (880, 1162), (292, 1045), (300, 1000), (312, 968), (400, 948), (470, 928), (800, 885), (900, 870)], 1.5) * (1 - np.maximum(pm, cm))
    if not m0: dv = dv * (1 - poly([(0, 1096), (268, 1036), (880, 1164), (866, 1330), (0, 1330)], 1))
    A['bedding'] = {k: (lambda r, kp: lambda i, l: (l.append(dv), dye(i, dv, r, kp))[1])(cl[k2], kp) for k, k2, kp in (('bedding-cj-washed-linen-natural-set', 'bed1', .8), ('bedding-cj-cotton-linen-gauze-cover-natural-220x240', 'bed2', .8), ('bedding-cj-plain-linen-flat-sheet-raw-jute-260x280', 'bed3', .8))}
    def pil(ref, keep, buttons=False):
        def g(i, l):
            l.append(pm); o = dye(i, pm, ref, keep)
            if buttons:
                for p in ([[(990, 838), (1000, 872), (988, 906), (972, 940)], [(1738, 838), (1728, 872), (1742, 906), (1758, 940)]] if m0 else [[(1160, 762), (1148, 788), (1137, 815), (1126, 840)], [(1682, 770), (1674, 805), (1665, 840), (1656, 878)]]):
                    for q in p: cv2.circle(o, q, 6 if m0 else 5, (62, 88, 118), -1, cv2.LINE_AA); cv2.circle(o, q, 1, (180, 195, 205), -1)
            return o
        return g
    A['pillowcases'] = {PURE + '-a-pair-of-rain-and-dew-hemp': pil(cl['natural'], .7), 'pillowcases-cj-linen-pair-coconut-button': pil(cl['button'], .75, True), 'pillowcases-cj-washed-linen-envelope-pair-48x74-half-white': pil(cl['half'], .55)}
    q4 = [(1203, 816), (1497, 811), (1516, 968), (1223, 970)] if m0 else [(1291, 745), (1520, 756), (1497, 910), (1261, 886)]
    def lumbar(i, l): ct, al = cut('pea'); ct = flat(ct, 35); h, w = al.shape; i = dye(i, cm, ct[int(.35 * h):int(.65 * h), int(.3 * w):int(.8 * w)], .7); return shaded(i, ct, al, cv2.getPerspectiveTransform(np.float32([[.02 * w, .01 * h], [.985 * w, .14 * h], [.97 * w, .985 * h], [.005 * w, .84 * h]]), np.float32(q4)), F, cm, l, .86)
    sq5 = [(1204, 668), (1500, 668), (1516, 972), (1212, 972)] if m0 else [(1296, 628), (1535, 644), (1500, 912), (1258, 886)]
    def square(key, tone):
        def g(i, l): i = dye(i, cm * poly([(1200, 760), (1540, 760), (1540, 985), (1200, 985)] if m0 else rect(1240, 700, 1560, 930)), cl['natural'], .7); n = []; o = lay(i, key, sq5, tone, n); l.append(np.maximum(n[0], cm)); return o
        return g
    A['cushions'] = {FLAX + '-pea-green-1pcs': lumbar, 'cushions-cj-linen-look-charcoal': square('coalC', (1.05, 1.05, 1.05)), 'cushions-cj-boucle-teddy': square('boucle', (.96, .99, 1.0))}
    zb = .60 if m0 else .50; tx = lambda k, w=1000, h=290: tile(soft(cv2.resize(cl[k], None, fx=1.7, fy=1.7, interpolation=2), .45 if k == 'waf' else .9), w, h); on = poly(BED0, 1.5, 9) if m0 else poly([tuple(p) for p in c.px(np.array([[-1.5, 18.74, zb + .01], [.2, 18.74, zb + .03], [.32, 18.74, .15], [.32, 19.27, .15], [.05, 19.27, .15], [.0, 19.27, zb - .06], [-1.5, 19.27, zb]]))], 1.5)
    def thr(tex, tone, fold=True):
        def g(i, l):
            n = []; o = band(i, c, tex, -1.85, .45, 18.75, 19.25, n, tone=tone, z=zb)
            if fold: o = band(o, c, (tex * .62).astype(np.uint8)[:8], -1.85, .45, 18.985, 19.0, n, tone=tone, z=zb + .012)        # the fold line: 200 folded in four
            l.append(np.max(n, 0) * on); return mix(i, o, on)
        return g
    A['throw'] = {WAF: thr(tx('waf'), (1.12, 1.14, 1.14)), 'throw-cj-cotton-linen-light-gray-200x230': thr(tx('plain'), (.90, .90, .92)), 'throw-cj-waffle-blanket-200x230-light-grey': thr(tx('wafG'), (1.25, 1.25, 1.25))}
    bc = bagcut(); lf = st('lampF', [1.10, 17.95, 0], h=1.28, foot=.5, tone=(1.0, 1.0, 1.0)); A['floor-lamp'] = {'floor-lamp-aliexpress-wabi-sabi-japan-floor-217361': lambda i, l: lf(glow(i, [1.10, 17.80, .95], .45), l)}
    A['planter'] = {'planter-cj-seagrass-belly': st('pl1', [1.45, 17.86, 0], h=.50, tone=(.92, .95, .96))}                    # 37 high, about 50 with the handles standing
    bag = st(bc, [.87, 18.30, 0], w=.55, flip=not m0)
    A['magazine-holder'] = {'magazine-holder-cj-felt-log-basket': bag}
    if m0:
        bd = poly(BED0, 1.5)
        def behind(g):
            def q(i, l): n = []; o = g(i, n); l.append(np.max(n, 0) * (1 - bd)); return mix(o, i, bd)
            return q
        for s in ('floor-lamp', 'planter', 'magazine-holder'): A[s] = {k: behind(g) for k, g in A[s].items()}
    else:
        # the bench as drawn: back edge, front edge; the throw folded to 50 lies over it and falls 25 at the front
        HB = cv2.getPerspectiveTransform(np.float32([[0, 0], [1.3, 0], [1.3, .38], [0, .38]]), np.float32([(268, 1036), (878, 1163), (570, 1268), (-52, 1092)])); bp = lambda x, y: apply(HB, np.float32([[x, y]]))[0]
        def bth(tex, tone, fringe):
            def g(i, l):
                a, b = .48, .98; t = tex; i = lay(i, (t[:360], np.ones(t[:360].shape[:2], np.float32)), [bp(a, -.005), bp(b, -.005), bp(b, .385), bp(a, .385)], tone, l); p, q = bp(b, .385), bp(a, .385); d1, d0 = 262, 232; fr = t[360:].copy(); al = np.ones(fr.shape[:2], np.float32)
                if fringe:
                    rg = np.random.default_rng(2); q_ = np.repeat(rg.uniform(4, 22, fr.shape[1] // 3 + 1), 3)[:fr.shape[1]]; al[np.arange(len(al))[:, None] > len(al) - q_[None]] = 0; al[-24:, ::3] = 0
                return lay(i, (fr, al), [q, p, (p[0] + 4, p[1] + d1), (q[0] - 4, q[1] + d0)], [v * .8 for v in tone], l)
            return g
        A['bench-throw'] = {'sofa-cover-cj-cotton-muslin-fringe-white': bth(tx('ivory', 500, 610), (1.24, 1.21, 1.17), True), 'bench-throw-aliexpress-muslin-6-layer-light-gray-130x150-556353': bth(tx('mus', 500, 610), (.96, .96, .97), False), 'bench-throw-cj-waffle-blanket-200x230-light-grey': bth(tx('wafG', 500, 610), (1.25, 1.25, 1.25), False)}
    return A


VIEWS = ('MB0', 'MB1'); NOSH = ('bedding', 'pillowcases', 'cushions', 'bedside-sconces', 'curtains'); F_ = lambda v: cv2.imread(S + f'src/{v}.png')


def scene(v): return cv2.imread(S + f'empty/{v}.png'), items(v, F_(v), {k: (cloth(*q) * np.float32((.93, .97, 1.) if k == 'half' else (1, 1, 1))).astype(np.uint8) for k, q in CLOTH.items()})


if __name__ == '__main__':
    import shutil; os.makedirs(S + 'empty', exist_ok=True); os.makedirs(S + 'src', exist_ok=True)
    for v in VIEWS:
        if not os.path.exists(S + f'src/{v}.png'):
            sys.path.insert(0, os.path.dirname(D)); import sources; cv2.imwrite(S + f'src/{v}.png', cv2.imread(R + 'assets/renders/room-whole-b2-2026-12-30/nordic-master.png') if v == 'MB0' else sources.stack('MB1', 'nordic'))
    E0, B0 = e0(F_('MB0')); cv2.imwrite(S + 'empty/MB0.png', E0); pt = os.environ.get('HD_BASE_MB0')
    if pt:   # MB0 is painted: its real wall, headboard and sun go to MB1; behind the bed and the products, the empty room in the painted tone
        F = cv2.imread(pt); d = np.abs(cv2.imread(S + 'nordic-master/base-MB0.png').astype(int) - E0).max(2) > 5; d = cv2.dilate(cv2.morphologyEx(d.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3))), np.ones((41, 41))).astype(np.float32)
        d = np.maximum(d, np.maximum(poly(BED0, 0, 31), poly(PIL0 + [CUSH0], 0, 31))); B0 = mix(F, toned(F, B0, d), cv2.GaussianBlur(d, (0, 0), 6))
    cv2.imwrite(S + 'empty/MB1.png', e1(E0, F_('MB1'), B0))
