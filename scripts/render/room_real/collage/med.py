"""Mediterranean master bedroom, MB1 (first view) and MB0 (its bed wall is computed from MB1). python3.12 -I med.py -> empties; run.py builds the rest.
Coordinates: docs/briefs/two-view-truth-2026-12-31.json + truth_fix.json. Sizes: the cards, corrected by docs/qa/variants-truth-2026-12-31.md."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
P0 = R + 'assets/renders/fb119-rooms-2026-12-18/master/plate-mediterranean-master-'; F0 = R + 'assets/renders/room-whole-b1-2026-12-30/mediterranean-master'
C = {f: Cam.load(f, 'mediterranean') for f in ('MB0', 'MB1')}
rd = lambda p: cv2.resize(cv2.imread(p), (W, H), interpolation=cv2.INTER_CUBIC)
TABR = [(1868, 985), (1900, 973), (2130, 973), (2188, 994), (2214, 1015), (2216, 1127), (1868, 1127)]
TABL = [(519, 1127), (520, 1015), (545, 995), (615, 974), (850, 974), (862, 990), (862, 1127)]
BED0 = [(955, 942), (1190, 938), (1766, 944), (1850, 962), (1960, 1000), (2040, 1060), (2110, 1112), (2180, 1192), (2240, 1268), (2304, 1360), (2362, 1450), (2405, 1530), (160, 1530), (225, 1420), (330, 1295), (480, 1180), (650, 1095), (740, 1000), (810, 965)]
PIL0 = [[(953, 772), (975, 769), (1100, 787), (1250, 783), (1347, 772), (1343, 800), (1330, 948), (972, 948)], [(1392, 778), (1415, 772), (1500, 785), (1650, 786), (1766, 774), (1768, 800), (1762, 950), (1400, 950)]]
CUSH0 = [(1255, 790), (1380, 825), (1546, 830), (1520, 900), (1490, 985), (1440, 975), (1300, 942), (1188, 942), (1225, 880)]
PIL1 = [[(1135, 731), (1250, 741), (1384, 732), (1376, 775), (1233, 757), (1180, 872), (1092, 866)], [(1402, 738), (1500, 750), (1697, 755), (1650, 926), (1560, 915), (1443, 893), (1489, 768), (1398, 775)]]
CUSH1 = [(1233, 757), (1300, 768), (1400, 776), (1489, 768), (1470, 800), (1440, 893), (1300, 885), (1180, 872), (1200, 830)]
CURT = {'MB1': [(772, 118), (870, 140), (880, 905), (768, 890)], 'MB0': [(408, 46), (536, 118), (560, 1150), (372, 1256)]}   # the drawn stack: rod to hem


def e1(F):
    """MB1 without products: walls, bed, lamp and olive tree stay"""
    P = rd(P0 + 'MB1.jpg'); lin = flat(F[985:1060, 420:640], 12); lin = (lin * .45 + lin.reshape(-1, 3).mean(0) * .55).astype(np.uint8); wall = flat(F[180:380, 1100:1700], 30)
    E = wipe(F, P, [rect(1045, 370, 1180, 548), rect(1862, 315, 2000, 512), rect(1248, 460, 1405, 607), rect(1565, 462, 1720, 610), [(905, 705), (1005, 705), (1010, 822), (1062, 832), (1062, 850), (905, 850)], [(1795, 740), (2020, 740), (2025, 912), (2012, 950), (1735, 930), (1745, 902), (1790, 895)], rect(250, 625, 392, 796), [(2120, 1150), (2130, 1010), (2210, 985), (2310, 990), (2410, 1060), (2420, 1330), (2250, 1370), (2100, 1300)]]); E = heal(E, [(2124, 990), (2412, 990), (2412, 1246), (2124, 1216)], wall)
    # bed without the old towel: linen down to a hem line, the wooden base and the tiles of the empty plate under it
    hem = [(600, 1205), (690, 1230), (800, 1262), (900, 1288), (965, 1300), (1035, 1290)]; hem2 = [(1235, 1302), (1310, 1262), (1400, 1212), (1520, 1165), (1600, 1150)]
    low = [hem + [(1035, 1400), (930, 1500), (600, 1500), (560, 1200)], hem2 + [(1600, 1360), (1235, 1420)]]
    old = [(640, 970), (740, 960), (1140, 948), (1440, 960), (1560, 1050), (1560, 1180), (1470, 1360), (1430, 1360), (1240, 1080), (1130, 1068), (1070, 1072), (1010, 1130), (975, 1290), (925, 1490), (850, 1480), (640, 1190)]
    om = poly(old, e=41); lw = poly(low); T = toned(F, P, np.maximum(om, poly(rect(560, 960, 1620, 1500)))); T = mix(F, T, cv2.GaussianBlur(om * lw, (0, 0), 3))
    up = om * (1 - lw); c, _ = cv2.findContours((up * 255).astype(np.uint8), 0, 2); T2 = T
    for q in c:
        if cv2.contourArea(q) > 500: T2 = heal(T2, [tuple(p[0]) for p in q], lin)
    z = cv2.cvtColor(T2, cv2.COLOR_BGR2LAB); r = np.median(z[985:1060, 420:640].reshape(-1, 3), 0); g = z.copy(); g[..., 1] = r[1]; g[..., 2] = r[2]; T2 = mix(T2, cv2.cvtColor(g, cv2.COLOR_LAB2BGR), cv2.GaussianBlur(cv2.dilate(up, np.ones((15, 15))), (0, 0), 5))   # no red left in the linen
    return mix(E, T2, cv2.GaussianBlur(om, (0, 0), 1.5))


def bare(F, E):
    """the bed wall of MB1 alone, for the way to MB0: no lamp, tree, curtain, pillows"""
    P = rd(P0 + 'MB1.jpg'); m = [rect(760, 100, 900, 930), [(1100, 700), (1400, 700), (1730, 730), (1730, 960), (1080, 905)], rect(1960, 420, 2235, 1290), [(2260, 370), (2720, 370), (2720, 1400), (2400, 1400), (2280, 960)], [(2080, 980), (2450, 980), (2450, 1400), (2080, 1400)]]
    B = wipe(E, P, m, s=60); return heal(B, [(1965, 668), (2715, 674), (2715, 1262), (2340, 1238), (2030, 1200), (2030, 880), (1965, 860)], flat(F[180:380, 1100:1700], 30))


def e0(E1, F1, F, beam=False):
    """MB0 without products: window side, bedding and floor of its own picture; bed wall, ledge, headboard, tables from MB1"""
    a, b = C['MB0'], C['MB1']; P = rd(P0 + 'MB0.jpg'); w, ok = warp(bare(F1, E1), plane_H(b, a, 'y', 17.66)); A = F
    # tone: the plaster of MB1 leads, a third of this picture's own tone stays
    s = np.s_[250:420, 1000:1500]; g = (w[s].reshape(-1, 3).mean(0) / A[s].reshape(-1, 3).mean(0)) ** .65; A = np.clip(A * g, 0, 255).astype(np.uint8); Pt = np.clip(toned(F, P, poly(rect(0, 0, W, 60))) * g, 0, 255).astype(np.uint8)
    # where the wall of MB1 is outside its picture: plaster and ledge run on
    hole = cv2.dilate((ok < 200).astype(np.uint8), np.ones((25, 25))); cols = np.where(hole[500] == 0)[0]; print('MB1 wall covers x', cols.min(), cols.max(), 'top row full from', [int(np.where(hole[:, x] == 0)[0].min()) for x in (700, 1200, 1700, 2200, 2600)])
    src = Pt.copy(); src[:140] = Pt[140:280][::-1]; src[60:1262, 2470:] = src[60:1262, 2220:2470][:, ::-1]
    own = toned(w, src, hole.astype(np.float32), 90); hm = cv2.GaussianBlur(cv2.dilate(hole, np.ones((15, 15))).astype(np.float32), (0, 0), 18); w = mix(w, own, np.clip(hm * 1.6, 0, 1))
    l0, l1 = int(a.px([0, 17.86, 1.10])[1]) - 16, int(a.px([0, 17.86, 1.05])[1]) + 14; led = flat(w[l0:l1, 1330:1880], 200); k = np.hstack([led, led[:, ::-1]] * 2)[:, :W - 1840]; edge = np.minimum(1, np.minimum(np.arange(l1 - l0), np.arange(l1 - l0)[::-1]) / 6.)[:, None, None]; rmp = np.minimum(1, np.arange(k.shape[1]) / 40.)[None, :, None] * edge
    w[l0:l1, 1840:] = (w[l0:l1, 1840:] * (1 - rmp) + k * rmp).astype(np.uint8)                                        # one straight ledge to the right edge
    A = mix(A, toned(A, Pt, poly(rect(170, 730, 330, 920))), poly(rect(176, 735, 326, 916), 4))                       # the old sill vase
    o = mix(A, w, poly([(556, 0), (W, 0), (W, 1262), (556, 1262)], 3))                                              # wall over everything, then the bed, curtain and floor of this picture come back
    o = heal(o, rect(2360, 3, W - 3, 190), wl := flat(F1[180:380, 1100:1700], 30)); o = heal(o, rect(2630, 990, W - 3, 1258), wl)
    o = heal(o, rect(500, 3, 575, 52), wl) if not beam else o; fl = int(a.px([0, 17.66, 0])[1]); ff, okf = warp(np.where(np.arange(H)[:, None, None] > 0, bare(F1, E1), 0).astype(np.uint8), plane_H(b, a, 'z', 0)); o = mix(o, Pt, poly(rect(1700, fl, W, H), 3)); o = mix(o, ff, cv2.GaussianBlur(cv2.erode(okf, np.ones((25, 25))).astype(np.float32) / 255, (0, 0), 8) * poly(rect(1700, fl, W, H), 2))   # the tiles and the sun on them, seen from MB1
    # bedside tables stand on the floor, as in MB1: front face, top and the thin side from the right table of MB1
    f1 = lambda x0, x1, y, z0, z1: np.array([[x0, y, z1], [x1, y, z1], [x1, y, z0], [x0, y, z0]], float)
    fr = E1; q1 = b.px(f1(.25, .70, 18.06, 0, .55)); n = np.float32([[0, 0], [450, 0], [450, 550], [0, 550]]); face = cv2.warpPerspective(fr, cv2.getPerspectiveTransform(np.float32(q1), n), (450, 550))
    low = face[int(550 * .36):]; Pn = toned(o, Pt, np.zeros((H, W), np.float32)); Pn = np.clip(Pt * 1.0, 0, 255).astype(np.uint8)
    for x0, fl_, top in ((.25, False, TABR), (-2.10, True, TABL)):                                                  # top and drawer as drawn in the empty MB0, the open part below runs down to the tiles as in MB1
        L = []; o = lay(o, (low[:, ::-1] if fl_ else low, np.ones(low.shape[:2], np.float32)), a.px(f1(x0, x0 + .45, 18.06, 0, .55 * .64)), log=L); m = poly(top, 1); L.append(m); o = contact(mix(o, Pn, m), L, .4, 14, 14, 4)
    cur = [(556, 0), (548, 200), (566, 700), (556, 1130), (520, 1290), (300, 1530), (0, 1530), (0, 0)]; o = mix(o, A, poly(cur, 2))
    # the bed of this picture, without its towel
    lin = flat(A[1330:1500, 860:1450], 18); lin = (lin * .5 + lin.reshape(-1, 3).mean(0) * .5).astype(np.uint8); B = A.copy(); old = [(520, 1335), (520, 1220), (600, 1150), (790, 1035), (870, 1022), (1000, 1026), (1950, 1050), (2060, 1072), (2110, 1110), (2160, 1170), (2180, 1200), (2168, 1300), (2060, 1470), (2010, 1522), (1965, 1522), (1920, 1455), (1530, 1262), (1200, 1245), (640, 1310)]
    B = heal(B, old, lin); z = cv2.cvtColor(B, cv2.COLOR_BGR2LAB); r = np.median(z[1330:1500, 860:1450].reshape(-1, 3), 0); g = z.copy(); g[..., 1] = r[1]; g[..., 2] = r[2]; B = mix(B, cv2.cvtColor(g, cv2.COLOR_LAB2BGR), poly(old, 6, 15)); bed = BED0
    pw = np.maximum(poly(PIL0), poly(CUSH0))
    o = mix(o, B, np.maximum(poly(bed, 1.5), cv2.GaussianBlur(pw, (0, 0), 1.2)))
    if beam:   # fallback: the beam of MB1, parallel to the wall. At its true 2.43 this frame cannot show it: drawn at 2.22
        v = int(a.px([0, 17.80, 2.22])[1]); q0 = b.px(np.array([[-2.0, 17.80, 2.56], [-1.0, 17.80, 2.56], [-1.0, 17.80, 2.45], [-2.0, 17.80, 2.45]])); T = cv2.warpPerspective(F1, cv2.getPerspectiveTransform(np.float32(q0), np.float32([[0, 0], [W, 0], [W, v], [0, v]])), (W, v)); n = o.copy(); n[:v] = T; n[v:v + 26] = (n[v:v + 26] * np.linspace(.72, 1, 26)[:, None, None]).astype(np.uint8); n[:, :540] = o[:, :540]; o = n
    return o


TT = .57;                                                                                                           # the top of the tray on the table
SC = {'sconce': [(-1.875, False), (.475, True)]}; WHITE = (1.0, .985, .95); DIM = (.9, .9, .9)


def band(img, c, tex, x0, x1, y0, y1, log, tone=(1, 1, 1), z=.60, drop=.10):
    """cloth across the bed: flat on the linen, its two ends falling over the soft edge. tex runs along X. The length is measured along the fall"""
    m = (x0 + x1) / 2; e = (x1 - x0) / 2; pr = [(0, 0), (.78, 0), (.86, -.025), (.92, -.07), (.955, -.14), (.97, -.22), (.975, -.42)]; pts = [(0., 0., 0.)]; s = 0.
    for (a, b), (p, q) in zip(pr, pr[1:]): s += np.hypot(p - a, q - b); pts.append((s, p, q))
    al = np.ones(tex.shape[:2], np.float32); wd = tex.shape[1]; sg = []
    for (s0, a, b), (s1, p, q) in zip(pts, pts[1:]):
        if s0 >= e: break
        k = min(1, (e - s0) / (s1 - s0)); sg.append((s0, min(s1, e), a, b, a + (p - a) * k, b + (q - b) * k))
    for side in (-1, 1):
        for s0, s1, a, b, p, q in sg:
            i = sorted((int(wd * (.5 + side * s0 / (2 * e))), int(wd * (.5 + side * s1 / (2 * e))))); i[1] += 1; cu = np.s_[:, max(0, i[0]):i[1]]; l, r = ((a, b), (p, q)) if side > 0 else ((p, q), (a, b)); xx = lambda v: m + side * v; g = 1 - .28 * min(1, -q / .2)
            img = lay(img, (tex[cu], al[cu]), c.px(np.array([[xx(l[0]), y0, z + l[1]], [xx(r[0]), y0, z + r[1]], [xx(r[0]), y1, z + r[1]], [xx(l[0]), y1, z + l[1]]])), [t * g for t in tone], log)
    return img


def towel():
    """90 x 180: the weave of the exact SKU photo (red and cream across), its twisted fringe at both short ends"""
    im = photo('bath-towels-cj-striped-peshtemal-cotton-90x180', 'sku-CJJT314741704DW'); h, w = im.shape[:2]
    q = np.float32([[.525, .03], [.955, .265], [.59, .81], [.145, .54]]) * [w, h]; n = cv2.warpPerspective(im, cv2.getPerspectiveTransform(np.float32(q), np.float32([[0, 0], [450, 0], [450, 700], [0, 700]])), (450, 700))
    fr = np.float32([[.14, .56], [.555, .825], [.50, .95], [.065, .68]]) * [w, h]; f = cv2.warpPerspective(im, cv2.getPerspectiveTransform(np.float32(fr), np.float32([[0, 0], [450, 0], [450, 90], [0, 90]])), (450, 90))
    n = np.vstack([n[::-1], n, n[::-1]])[:, 6:-6]; n = cv2.resize(np.hstack([n, n[:, ::-1]]), (900, 1640), interpolation=cv2.INTER_AREA); f = cv2.resize(np.hstack([f, f[:, ::-1]]), (900, 80))   # 57 red stripes on 164 cm, one every 2.9, as in the whole-towel photo
    return cv2.rotate(np.vstack([f[::-1], n, f]), cv2.ROTATE_90_CLOCKWISE)


def tile(cl, w, h, fringe=None):
    t = flat(cl, 60)
    while t.shape[1] < w: t = np.hstack([t, t[:, ::-1]])
    while t.shape[0] < h: t = np.vstack([t, t[::-1]])
    return t[:h, :w].copy()


def slab(img, c, key, x, y, w, d, t, z, log, tone=(1, 1, 1)):
    """a flat tray or tile with its true thickness"""
    q = lambda s: c.px(np.array([[x - w / 2, y - d / 2, s], [x + w / 2, y - d / 2, s], [x + w / 2, y + d / 2, s], [x - w / 2, y + d / 2, s]]))
    ct, al = cut(key); side = (np.full_like(ct, np.median(ct[al > .9], 0)), al)
    for i in range(10): img = lay(img, side, q(z + t * i / 10), [v * (.55 + .02 * i) for v in tone], log)
    return lay(img, key, q(z + t), tone, log)


def dish(img, c, key, x, y, z, d, h, log, tone=(1, 1, 1)):
    """a round low dish whose photo looks down on it: its inside on the rim circle, its wall in the photo's own rim colour"""
    ct, al = cut(key); col = np.median(ct[int(.86 * len(ct)):int(.95 * len(ct)), int(.4 * ct.shape[1]):int(.6 * ct.shape[1])].reshape(-1, 3), 0); L = []; n = 8
    disc = (np.full((60, 60, 3), col, np.uint8), cv2.circle(np.zeros((60, 60), np.float32), (30, 30), 29, 1, -1))
    for i in range(n): r = d / 2 * (.6 + .4 * min(1, i / 3)); p = z + h * i / n; img = lay(img, disc, c.px(np.array([[x - r, y - r, p], [x + r, y - r, p], [x + r, y + r, p], [x - r, y + r, p]])), [v * (.75 + .25 * i / n) for v in tone], log)
    r = d / 2; return lay(img, (ct[:int(.9 * len(ct))], al[:int(.9 * len(ct))]), c.px(np.array([[x - r, y - r, z + h], [x + r, y - r, z + h], [x + r, y + r, z + h], [x - r, y + r, z + h]])), tone, log)


def items(f, F, cloths):
    """slot -> option -> function(picture, log). The first option is the one painted in the base. Order of the dict = far to near"""
    c = C[f]; m0 = f == 'MB0'; A = {}; zl, zr = (.55, .55) if m0 else (.522, .54); TT = zl + .02                        # table tops as drawn: MB1 has them 2 and 1 cm lower
    st = lambda key, pos, **k: (lambda i, l: stand(i, c, key, pos, log=l, **k))
    def both(*fs):
        def g(i, l):
            for q in fs: i = q(i, l)
            return i
        return g
    TB = poly([TABL, rect(511, 1092, 784, 1345)] if m0 else [(856, 856), (900, 838), (1090, 838), (1090, 905), (856, 905)], 1)   # the bedside table stands in front of the curtain
    def crt(i, s, al, q, tone, l):
        n = []; o = paste(i, s, al, cv2.getPerspectiveTransform(np.float32([[0, 0], [s.shape[1], 0], [s.shape[1], s.shape[0]], [0, s.shape[0]]]), np.float32(q)), tone, n); l.append(n[0] * (1 - TB)); return mix(o, i, TB)
    # curtain: one stack, 25 cm deep, the same strip of the seller's curtain in both views
    def curt(card, name, area, tone=(.9, .92, .95)):
        def g(i, l):
            s = cloth(card, name, area); return crt(i, s if m0 else s[:, ::-1], np.ones(s.shape[:2], np.float32), CURT[f], tone, l)
        return g
    A['curtains'] = {'curtains-aliexpress-beige-linen-sheer-curtains-554205': curt('curtains-aliexpress-beige-linen-sheer-curtains-554205', 'm1', (.158, .076, .335, .925), (.84, .93, .98)), 'curtains-aliexpress-linen-blend-s-fold-180502': curt('curtains-aliexpress-linen-blend-s-fold-180502', 'p1', (.135, .10, .33, .955), (.88, .92, .94))}
    A['bedside-sconces'] = {LAMP: both(*[st('lamp', [x, 17.80, 1.215], w=.235, foot=.66 if r and m0 else .34, flip=r and m0, tone=(.95, .95, .95)) for x, r in SC['sconce']])}
    def block(i, l):
        for x, _ in SC['sconce']:
            q = lambda p: c.px(np.array(p, float)); s = 1 if not m0 or x < -.7 else -1
            i = lay(i, 'block', q([[x + s * .04, 17.74, 1.38], [x + s * .04, 17.66, 1.38], [x + s * .04, 17.66, 1.22], [x + s * .04, 17.74, 1.22]]), (.6, .62, .64), l); i = lay(i, 'block', q([[x - .04, 17.74, 1.38], [x + .04, 17.74, 1.38], [x + .04, 17.74, 1.22], [x - .04, 17.74, 1.22]]), (.92, .92, .92), l)
        return i
    A['bedside-sconces']['accent-sconces-cj-travertine-block-updown-8x16'] = block
    A['bedside-sconces']['wall-sconce-cj-travertine-dome-15-alt'] = lambda i, l: [i := lay(i, 'dome', quad(c, [x, 17.72, 1.32], .15, .15, 'y'), (.9, .9, .9), l) for x, _ in SC['sconce']][-1]
    sv = [-2.42, 18.35, .75]; A['sill-vase'] = {'vase-cj-whitewashed-terracotta-amphora-28': st('sill1', sv, h=.28, tone=(1.02, 1.03, 1.05)), 'vase-aliexpress-vintage-distressed-clay-vase-589009': st('clay', sv, h=.31, tone=DIM), 'vase-cj-coarse-sand-white-tall': st('sand', sv, h=.30, tone=(.99, 1.01, .98))}
    A['shelf-vase-left'] = {'shelf-vase-left-cj-rustic-pottery-20x31': st('shelfL', [-.86, 17.76, 1.10], h=.29)}
    sr = [-.07, 17.76, 1.10]; A['shelf-vase-right'] = {'nightstand-vase-cj-unglazed-white-amphora-26': st('amph', sr, h=.26, tone=WHITE), 'vase-aliexpress-vintage-distressed-clay-vase-589009': st('clay', sr, h=.31, tone=DIM)}
    A['nightstand-tray'] = {'desk-tray-cj-acacia-organic-tray-30x20': lambda i, l: slab(i, c, 'tray1', -1.88, 17.84, .30, .20, .02, zl, l, DIM), 'nightstand-tray-aliexpress-acacia-rounded-rect-tray-30x20-454644': lambda i, l: slab(i, c, 'tray2', -1.88, 17.84, .30, .20, .02, zl, l, (.8, .8, .8)), 'pool-cj-travertine-organic-tray-24': lambda i, l: slab(i, c, 'tray3', -1.88, 17.84, .24, .17, .018, zl, l, (1.05, 1.05, 1.05))}
    nv = [-1.95, 17.84, TT]; A['nightstand-vase'] = {'nightstand-vase-cj-unglazed-white-amphora-26': st('amph', nv, h=.26, tone=WHITE), 'vanity-vase-cj-wood-fired-stoneware-bud-vase-12': st('bud', nv, h=.116), 'vase-cj-white-plum-hand-thrown': st('plum', nv, h=.33, tone=(1.02, 1.02, 1.02))}
    A['trinket-dish'] = {'trinket-dish-cj-travertine-rough-edge-10x10': lambda i, l: slab(i, c, 'tile', -1.79, 17.90, .10, .10, .018, TT, l, (1.1, 1.1, 1.1)), 'trinket-dish-aliexpress-retro-raw-rim-dish-8-5': lambda i, l: dish(i, c, 'dish2', -1.79, 17.90, TT, .085, .025, l, DIM), 'trinket-dish-aliexpress-speckled-clay-rim-dish-9': st('dish3', [-1.79, 17.90, TT], w=.09)}
    A['bedside-carafe'] = {CLAY: both(st('jug', [.42, 17.80, zr], h=.24, tone=DIM), st('jar', [.57, 17.82, zr], h=.15, tone=DIM))}
    cp = [[.40, 17.98, zr], [.55, 17.98, zr]]; pr = lambda key, w, **k: both(*[st(key, p, w=w, **k) for p in cp])
    A['candle-holders'] = {'candle-holders-cj-black-iron-ball-foot-plate-11': pr('plate', .11), 'candle-holders-cj-ceramic-chamberstick-beige-pair': pr('chamber', .10, sq=.65), 'candle-holders-aliexpress-matte-black-iron-pillar-set2': pr('iron', .105, sq=.55)}
    # soft things keep the pose of the bed they lie on; the cloth is the seller's
    pm = poly(PIL0 if m0 else PIL1, 1.2); cm = poly(CUSH0 if m0 else CUSH1, 1.0); pm = pm * (1 - cm)
    def pil(ref, keep, buttons=False):
        def g(i, l):
            l.append(pm); o = dye(i, pm, ref, keep)
            if buttons:
                ln = [[(968, 800), (972, 838), (975, 876), (977, 914)], [(1757, 800), (1755, 838), (1753, 876), (1750, 914)]] if m0 else [[(1132, 765), (1124, 790), (1115, 815), (1106, 840)], [(1682, 782), (1674, 815), (1665, 850), (1656, 885)]]
                for p in ln:
                    for q in p: cv2.circle(o, q, 6 if m0 else 5, (62, 88, 118), -1, cv2.LINE_AA); cv2.circle(o, q, 1, (180, 195, 205), -1)
            return o
        return g
    A['pillowcases'] = {'pillowcases-cj-pure-linen-envelope-pair-48x74': pil(cloths['caramel'], .85), 'pillowcases-aliexpress-french-flax-linen-envelope-50x70': pil(cloths['rustred'], .75), 'pillowcases-cj-linen-pair-coconut-button': pil(cloths['natural'], .35, True)}
    q4 = [(1258, 788), (1548, 829), (1492, 987), (1186, 944)] if m0 else [(1229, 752), (1492, 766), (1442, 897), (1174, 876)]
    def cush(ref=None):
        def g(i, l):
            ct, al = cut('green'); h, w = al.shape; i = dye(i, cm, ct[60:-60, 60:-60] if ref is None else ref, .7); o = shaded(i, ct, al, cv2.getPerspectiveTransform(np.float32([[4, 4], [w - 4, 4], [w - 4, h - 4], [4, h - 4]]), np.float32(q4)), F, cm, l); return o if ref is None else dye(o, l[-1], ref, .55)
        return g
    if m0:
        sun = apply(plane_H(C['MB1'], c, 'y', 17.88), np.float32([(1150, 742), (1236, 756), (1208, 800), (1138, 835)]))
        for k, g in list(A['pillowcases'].items()): A['pillowcases'][k] = (lambda g: lambda i, l: light(g(i, l), sun, (1.18, 1.24, 1.3), 7))(g)
    A['cushions'] = {FLAX + ':avocado-green': cush(), FLAX + ':rust-red': cush(cloths['rustred']), FLAX + ':orange': cush(cloths['orange'])}
    zb = .60 if m0 else .51                                                                                          # the linen as drawn: 9 cm flatter in MB1
    tw = towel(); gz = tile(cloth('throw-cj-cotton-gauze-fringe-200x230-linen', 'p2', (.56, .585, .78, .665)), 1000, 420); bl = tile(cloth('throw-aliexpress-muslin-6-layer-dark-blue-200x230-556353', 'sku-12000058941431810', (.14, .64, .39, .88)), 1000, 420)
    gz[:, :22] = (gz[:, :22] * .5 + 128 * .5 * np.random.default_rng(1).uniform(.8, 1.3, (420, 22, 1))).clip(0, 255).astype(np.uint8); gz[:, -22:] = gz[:, 21::-1]
    onbed = poly(BED0, 1.5, 9) if m0 else np.ones((H, W), np.float32)
    def thr(*a, **k):
        def g(i, l): n = []; o = band(i, *a, n, **k); l.append(np.max(n, 0) * onbed); return mix(i, o, onbed)
        return g
    A['throw'] = {'bath-towels-cj-striped-peshtemal-cotton-90x180': thr(c, tw, -1.6, .2, 18.55, 19.45, tone=(.80, .83, .86), z=zb), 'throw-cj-cotton-gauze-fringe-200x230-linen': thr(c, gz, -1.7, .3, 18.62, 19.39, tone=(.92, .94, .96), z=zb), 'throw-aliexpress-muslin-6-layer-dark-blue-200x230-556353': thr(c, bl, -1.7, .3, 18.62, 19.39, tone=(.85, .85, .85), z=zb)}
    if m0:  # lamp and olive tree are not products: the ones of MB1, at their place in this view
        def own(shape, x0, y0, x1, y1):
            p = np.zeros((H, W), np.uint8); shape(p); return cloths['F1'][y0:y1, x0:x1], cv2.GaussianBlur(p[y0:y1, x0:x1].astype(np.float32), (0, 0), .9)
        def tree(p):
            F1 = cloths['F1']; g = cv2.cvtColor(F1, 6); z = np.zeros_like(p); cv2.fillPoly(z, [np.int32([(2275, 380), (2720, 380), (2720, 960), (2600, 960), (2560, 1200), (2500, 1200), (2520, 960), (2275, 900)])], 1); bk = cv2.GaussianBlur(g, (0, 0), 25); p[(z > 0) & (g < bk.astype(int) - 12) & (g < 135)] = 1; p[560:665, :2420] &= (g[560:665, :2420] < 92).astype(np.uint8); cv2.fillPoly(p, [np.int32([(2432, 1183), (2640, 1183), (2636, 1225), (2612, 1385), (2470, 1385), (2440, 1225)])], 1)
        def lamp(p): cv2.fillPoly(p, [np.int32([(2040, 432), (2147, 432), (2222, 574), (1970, 574)])], 1); p[570:1250, 2085:2098] = 1; cv2.ellipse(p, (2091, 1240), (72, 26), 0, 0, 360, 1, -1)
        lc = own(lamp, 1965, 420, 2230, 1270); ft = lc[0].copy(); lit = ft.copy(); cv2.ellipse(ft, (126, 822), (74, 27), 0, 0, 360, (22, 24, 27), -1); cv2.ellipse(ft, (126, 817), (71, 24), 0, 0, 360, (34, 37, 41), -1); ft[:800, 118:135] = lit[:800, 118:135]; lc = (ft, lc[1]);  # the foot whole: the old magazine holder stood over it
        tc = own(tree, 2275, 370, 2720, 1390); A['fixed-lamp'] = {'floor lamp, not for sale': lambda i, l: stand(i, c, lc, [.90, 17.89, 0], h=1.42, foot=(2091 - 1965) / 265, log=l)}
        A['fixed-tree'] = {'olive tree, not for sale': lambda i, l: stand(i, c, tc, [1.55, 17.98, 0], h=1020 / C['MB1'].ppm([1.75, 17.95, 0]), foot=(2535 - 2275) / 445, log=l)}
    A['magazine-holder'] = {'magazine-holder-cj-arch-iron-cane': st('mag', [1.22, 18.20, 0], h=.47, tone=(.92, .93, .95))}
    if m0:
        bd = poly(BED0, 1.5)
        def behind(g):
            def q(i, l): n = []; o = g(i, n); l.append(np.max(n, 0) * (1 - bd)); return mix(o, i, bd)
            return q
        for s in ('fixed-lamp', 'fixed-tree', 'magazine-holder'): A[s] = {k: behind(g) for k, g in A[s].items()}
    return A


HOLD = {'accent-sconces-cj-travertine-block-updown-8x16': 'no CE stated', 'wall-sconce-cj-travertine-dome-15-alt': 'voltage not confirmed', 'candle-holders-aliexpress-matte-black-iron-pillar-set2': '5 sets left'}


def cloths():
    return {'caramel': cloth('pillowcases-cj-pure-linen-envelope-pair-48x74', 'sku-CJYD223749802BY', (.35, .40, .6, .5)), 'rustred': cloth(FLAX, 'sku-12000048653852397', (.45, .27, .8, .42)), 'natural': cloth('pillowcases-cj-linen-pair-coconut-button', 'm1', (.45, .38, .7, .5)), 'orange': cloth(FLAX, 'sku-12000048653852333', (.35, .42, .65, .52)), 'F1': cv2.imread(os.environ.get('HD_BASE_MB1') or F0 + '-mb1--v2.png')}


if __name__ == '__main__':
    F1, Fz = cv2.imread(F0 + '-mb1--v2.png'), cv2.imread(F0 + '--v2.png'); os.makedirs(S + 'empty', exist_ok=True)
    E1 = e1(F1); cv2.imwrite(S + 'empty/MB1.png', E1); pt = os.environ.get('HD_BASE_MB1')
    if pt:  # MB1 is painted: its real wall, ledge, headboard, tables, floor and light go to MB0; where products stand, the empty collage in the painted tone
        F1 = cv2.imread(pt); d = np.abs(cv2.imread(S + 'med/base-MB1.png').astype(int) - E1).max(2) > 5; d = cv2.dilate(cv2.morphologyEx(d.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3))), np.ones((41, 41))).astype(np.float32); E1 = mix(F1, toned(F1, E1, d), cv2.GaussianBlur(d, (0, 0), 6))
    for n, k in (('MB0-A', False), ('MB0-B', True)): cv2.imwrite(S + f'empty/{n}.png', e0(E1, F1, Fz, k))
