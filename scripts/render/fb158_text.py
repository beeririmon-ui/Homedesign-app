"""fb158_text.py: the textiles and wall hooks of step 4 of the thin-wheel round. No supplier picture is ever sent: the SKU goes in as words, its colour is set in code after measuring the photo.
SKIN rows keep the outline of the default piece (same fold, same place, another cloth): its alpha and its shadow stay, only the cloth is new.
CUSH rows: a square cushion where a lumbar one lay: a plain body at true size on the clean bed, then the cloth. HOOK rows: on a clean wall, told from it by the difference.
fb158_text.py edit <job> <n,n,n,n> [--live] | cut <job> <n,..> | look <out.jpg> <n,..>"""
from fb158_edit import sheet
from fb158_mend import polys
from fb158_near import local_tone, softshadow, tilepic
from fb158_lib import *  # noqa: F401,F403

BYN = {q['n']: q for q in ORDER}
slot = lambda n: (BYN[n]['frame'], BYN[n]['slot'])  # noqa: E731
MEL = ('a cushion cover of coarse, thick woven linen-look cloth in warm grey taupe: a melange of cream, beige, grey and dark brown threads in a small irregular basket weave, with a flat flange border about 2 cm wide along all four sides in a slightly darker taupe, sewn off with one line of stitching. No print, no stripes, no tassels.')
GAU = ('a light cotton and linen gauze throw in greige beige (warm grey-beige): two thin layers with a fine waffle rib in the weave, soft and dry, and short frayed threads along every edge. No stripes, no pattern, no label.')
TER = 'thick plush white terry cotton with a fine loop pile, and near its end a woven band across the whole width: two thin black stripes close together, then a narrow flat white braided band, then four thin black stripes one beside the other. Nothing else on it.'
CHA = 'soft matte double-gauze linen and cotton in one plain charcoal grey, with a fine crinkled weave and a narrow hem. No pattern, no label.'
KEEP = ' It keeps exactly the same place, the same outline, the same folds and the same size as now. Everything else stays exactly the same.'
SKIN = {
    16: dict(box=(1093, 1055, 1575), text='Only the cream throw that hangs over the daybed changes its cloth: it becomes ' + GAU + KEEP),
    129: dict(box=(977, 1017, 1795), text='Only the throw that lies over the seat of the chair changes its cloth: it becomes ' + GAU + KEEP),
    61: dict(box=(1149, 731, 1570), text='Only the small cream cushion in front of the two brown pillows changes its cloth: it becomes ' + MEL + KEEP),
    63: dict(box=(1129, 634, 1545), text='Only the small cream cushion in front of the two brown pillows changes its cloth: it becomes ' + MEL + KEEP),
    148: dict(box=(659, 772, 1262), text='Only the pink cushion that lies on the bed changes its cloth: it becomes ' + MEL + KEEP),
    89: dict(box=(2020, 880, 2720), text='Only the pale hand towel that hangs on the black rail changes its cloth: it becomes ' + CHA + ' The black rail stays black and whole.' + KEEP),
    30: dict(box=(2171, 504, 2560), text='The two towels that hang side by side on the black rail become ONE single tea towel, folded once lengthwise and hung over the rail, which fills exactly the place and the outline that the two towels have together now: ' + CHA + ' It is clearly lighter than the black oven door behind it. Everything else stays exactly the same.'),
    90: dict(box=(1687, 1241, 2201), text='Only the two folded towels on the slatted shelf change their cloth: they become two folded bath towels of ' + TER + ' The stripes run over the top of each towel and down over its front fold.' + KEEP),
    91: dict(box=(1386, 600, 2720), text='Only the pale waffle towel that hangs on the wooden ladder changes its cloth: it becomes one bath towel of ' + TER + ' The band lies level across the towel, a hand above its lower edge.' + KEEP),
    115: dict(box=(680, 565, 1871), text='Only the pale waffle towel that hangs on the wooden ladder changes its cloth: it becomes one bath towel of ' + TER + ' The band lies level across the towel, a hand above its lower edge.' + KEEP),
    116: dict(box=(1511, 690, 2720), text='Only the pale waffle towel that hangs on the wooden ladder changes its cloth: it becomes one bath towel of ' + TER + ' The band lies level across the towel, a hand above its lower edge.' + KEEP),
    103: dict(box=(215, 640, 1400), text='Only the table runner on the round table changes its cloth: it becomes a woven and crocheted cotton runner in cream white, with a crocheted chain of ovals in sand brown along its middle, one woven band in sand brown along each long side, open lace holes between them, and a short cream fringe at both ends. The candle holders and the vase stay on it.' + KEEP),
}
WIND = ('a square cushion cover of soft cream corduroy with broad raised ribs, sewn from four triangles or squares like a windmill: in each quarter of the front the ribs run in another direction, two quarters across and two quarters upright, and they meet in the middle. One plain colour, cream white. No print, no tassels.')
JUTE = ('a square cushion cover of cream white cotton weave with a small raised diamond texture, and one broad upright band of sand-brown jute weave, about 12 cm wide, down the middle of the front, with a narrow open lace border on both sides of the band. No print, no tassels.')
SQ = 'stands a plain computer model of a square cushion. Turn the model into a real soft filled cushion in exactly the same place, with the same outline and size, gently full in the middle, with four soft pointed corners and natural creases: '
SQ2 = ' The pillows behind it and the bed stay exactly as they are; a soft natural shadow round it.'
CUSH = {          # P: the outline of the model; base: y under which the duvet hides it
    60: dict(box=(1120, 660, 1600), P=[(1247, 716), (1300, 724), (1361, 726), (1422, 724), (1475, 716), (1470, 780), (1468, 850), (1472, 923), (1250, 923), (1254, 850), (1252, 780)], text=WIND),
    62: dict(box=(1100, 580, 1580), P=[(1236, 634), (1290, 645), (1340, 650), (1390, 652), (1447, 650), (1440, 710), (1436, 770), (1436, 827), (1390, 820), (1330, 812), (1270, 808), (1226, 807), (1232, 750), (1236, 690)], text=WIND),
    76: dict(box=(1060, 660, 1640), P=[(1240, 716), (1295, 728), (1350, 732), (1405, 732), (1464, 726), (1456, 790), (1454, 860), (1458, 938), (1400, 930), (1340, 924), (1285, 918), (1230, 912), (1238, 850), (1242, 780)], text=JUTE),
    105: dict(box=(1080, 700, 1660), P=[(1238, 752), (1300, 763), (1369, 766), (1438, 763), (1500, 752), (1494, 830), (1492, 910), (1498, 1006), (1430, 1002), (1369, 1001), (1308, 1002), (1240, 1006), (1246, 910), (1244, 830)], text=JUTE),
}
RAIL = 'a coat rail: one straight board of dark walnut wood with fully rounded ends, about 5.5 cm high and 40 cm long, screwed flat on the wall, with FOUR identical double hooks of dark aged brass at equal distances: every hook has a long curved upper arm that ends in a small ball and stands out above the board, and a short curved lower arm with a small ball below it.'
HOOK = {
    121: dict(box=(180, 380, 620), stad=[((292, 482), 45, 17), ((381, 494), 41, 15), ((458, 507), 37, 14), ((487, 512), 34, 11)], col=(196, 170, 140), text='On the white wall are four small plain wooden models of a chunky wall peg. Turn each one into a photo of the real peg in exactly the same place, with exactly the same outline, height and width: it is SHORT and THICK, no taller than now. A thick round foot, half as high as the whole peg, comes out of the wall, and at its front stands a short flat bar with fully rounded ends. Light natural rubberwood with fine pale grain, matte, soft edges. Each throws a small soft shadow on the wall to its left. No slim bars, no rail, no metal, nothing hangs on them.'),
    122: dict(box=(0, 150, 560), rail=(134, 364), text='On the wall is a plain computer model of a board. Turn it into ' + RAIL + ' The board keeps exactly the place, the length, the height and the slant of the model. A soft shadow on the wall. Nothing hangs on it. The lamp stays as it is.'),
    124: dict(box=(0, 40, 320), default=1, text='The black rail with its hooks goes away. In its place hang FIVE separate hooks, each screwed straight on the wall, at the same five places and at the same height as the five hooks now, each exactly as tall as those hooks are now: hand-forged matte black cast iron, a flat straight shank against the wall with two small screws, its upper end bends forward to a plain blunt square head, its lower end curls up into a deep round J. No rail and no board joins them. A soft small shadow of each on the clean white wall.'),
    125: dict(box=(1386, 300, 1812), default=1, text='The black rail with its hooks goes away. In its place hang FIVE separate hooks, each screwed straight on the wall, at the same five places and at the same height as the five hooks now, each exactly as tall as those hooks are now: hand-forged matte black cast iron, a flat straight shank against the wall with two small screws, its upper end bends forward to a plain blunt square head, its lower end curls up into a deep round J. No rail and no board joins them. A soft small shadow of each on the clean wall.'),
    126: dict(box=(40, 130, 500), quad=[(135, 212), (346, 286), (346, 321), (135, 254)], text='On the rough wall is a plain computer model of a board. Turn it into ' + RAIL + ' The board keeps exactly the place, the length, the height and the slant of the model. A soft shadow on the wall. Nothing hangs on it.'),
    127: dict(box=(1270, 270, 1706), quad=[(1358, 399), (1618, 399), (1618, 435), (1358, 435)], text='On the wall is a plain computer model of a board. Turn it into ' + RAIL + ' The board keeps exactly the place, the length and the height of the model; it hangs level. A soft shadow on the wall. Nothing hangs on it.'),
}
W0P = 'assets/renders/master/warm-modern'


def room(n):
    """neighbours that are already on their way to the site"""
    f = slot(n)[0]
    if f == 'master.warm-modern':
        import glob
        g = lambda s, a: next(iter(sorted(glob.glob(f'{frame(f)["root"]}/fb158/{a}/{frame(f)["fr"]}/{s}/*--w0_*.png'))), None)  # noqa: E731
        return {s: (cv2.imread(g(s, 'layers'), -1), cv2.imread(g(s, 'shadows'), -1)) for s in ('pillowcases', 'bedding') if g(s, 'layers')}
    return {}


def bare(n):
    f, sl = slot(n)
    if n == 62:
        from fb158_fix20 import FIX
        from fb158_mend import backdrop
        FIX[62] = [dict(mode='default', over=('pillowcases',)), dict(mode='tile', tile=('c4', 'wm1-pillow'), area=[[(1200, 655), (1585, 655), (1585, 862), (1470, 838), (1330, 815), (1195, 812)]], edge=2)]
        return backdrop(62, f, sl)[0]
    return picture(f, swap=room(n), skip=(sl,))


def guide(B, n):
    q = CUSH.get(n) or HOOK[n]
    B = B.copy()
    if 'P' in q:
        P = np.float32(q['P'])
        from fb150_w21_mat import spline  # noqa: F401
        m = polys([P], .8)
        yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
        c = P.mean(0)
        k = 1 - .16 * np.clip(np.hypot((xx - c[0]) / np.ptp(P[:, 0]), (yy - c[1]) / np.ptp(P[:, 1])) * 1.6, 0, 1) ** 2
        col = np.dstack([k * v for v in (205, 220, 230)])
        if q['text'] == JUTE:
            b = polys([[(c[0] - .13 * np.ptp(P[:, 0]), P[:, 1].min()), (c[0] + .13 * np.ptp(P[:, 0]), P[:, 1].min()), (c[0] + .13 * np.ptp(P[:, 0]), P[:, 1].max()), (c[0] - .13 * np.ptp(P[:, 0]), P[:, 1].max())]], 1)[..., None]
            col = col * (1 - b) + np.dstack([k * v for v in (110, 150, 180)]) * b
        S = softshadow(m, ((1, 2, 2, .4), (6, 4, 9, .35))).astype(np.float32)[..., None] / 255
        return B * S * (1 - m[..., None]) + col * m[..., None]
    if 'rail' in q or 'quad' in q:
        if 'quad' in q:
            Q = q['quad']
        else:
            L = im(row(*slot(n))['layer'])[..., 3] > 127
            t = lambda x: np.percentile(np.nonzero(L[:, x - 3:x + 4].any(1))[0], [4, 96])  # noqa: E731
            a, b = t(q['rail'][0]), t(q['rail'][1])
            Q = [(q['rail'][0], a[0]), (q['rail'][1], b[0]), (q['rail'][1], b[1]), (q['rail'][0], a[1])]
            print('rail', Q)
        m = polys([Q], .6)
        S = softshadow(m, ((1, 2, 2, .2), (4, 5, 5, .3))).astype(np.float32)[..., None] / 255
        return B * S * (1 - m[..., None]) + np.float32([42, 58, 88]) * m[..., None]
    from fb158_near import softshadow as sh_
    for (x, y), h, w in q['stad']:
        def part(x0, x1, y0, y1, r, k):
            m = np.zeros((H * 4, WD * 4), np.uint8)
            X0, X1, Y0, Y1, r = [int(round(v * 4)) for v in (x0, x1, y0, y1, r)]
            cv2.rectangle(m, (X0 + r, Y0), (X1 - r, Y1), 255, -1)
            cv2.rectangle(m, (X0, Y0 + r), (X1, Y1 - r), 255, -1)
            for cx in (X0 + r, X1 - r):
                for cy in (Y0 + r, Y1 - r):
                    cv2.circle(m, (cx, cy), r, 255, -1)
            m = cv2.resize(m, (WD, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
            return m, np.float32(q['col'][::-1]) * k
        P = [part(x - w * 1.45, x + w * .2, y + h * .5 - .52 * h, y + h * .5, .26 * h * .8, .8), part(x - w * .86, x + w * .3, y - h * .5, y + h * .5, w * .5, .72), part(x - w * .5, x + w * .5, y - h * .5, y + h * .5, w * .5, 1.06)]
        B = B * (sh_(np.max([m for m, _ in P], 0), ((-3, 2, 2, .2), (-7, 3, 5, .28))).astype(np.float32)[..., None] / 255)
        for m, c in P:
            B = B * (1 - m[..., None]) + c * m[..., None]
    return B


def tile(n):
    q = SKIN.get(n) or CUSH.get(n) or HOOK[n]
    x0, y0, x1 = q['box']
    h = (x1 - x0) * 9 // 16
    y0 = min(y0, H - h)
    if n in SKIN or q.get('default'):
        B = picture(slot(n)[0], swap=room(n))
    else:
        B = guide(bare(n), n)
    t = q['text'] if n not in CUSH else 'In the middle of the picture ' + SQ + q['text'] + SQ2
    return dict(id=str(n), img=B[y0:y0 + h, x0:x1], box=[x0, y0, x1, y0 + h], text=t)


OPT = {          # row -> how its outline is found: band px at the drawing (0: the alpha of the default as it is), start from 'alpha' | 'diff' | 'guide'; thr of the difference; no, only: polygons on the canvas; lab: colour of the SKU in this light
    16: dict(start='diff', thr=13, fill=1, no=[[(1170, 1180), (1201.5, 1180), (1201.5, 1228), (1170, 1228)], [(1464, 1190), (1492, 1190), (1492, 1282), (1464, 1282)]]), 129: dict(start='diff', thr=13, fill=1), 103: dict(start='diff', thr=12),
    121: dict(start='diff', thr=16, shade=1), 122: dict(start='diff', thr=26, shade=1, zone=[(92, 265), (165, 215), (390, 255), (390, 368), (92, 336)]), 124: dict(start='diff', thr=60, shade=1), 125: dict(start='diff', thr=30, shade=1), 126: dict(start='diff', thr=20, shade=1, solid=[(133.7, 239.5), (135.1, 228.7), (141.6, 220.4), (152.5, 218.2), (163.3, 220.8), (249.9, 246.7), (343.6, 276.7), (352.7, 281.0), (357.0, 291.8), (356.3, 306.2), (353.7, 316.3), (347.2, 321.8), (340.0, 321.8), (249.9, 293.6), (156.1, 265.1), (143.4, 260.1), (136.2, 251.4)], zone=[(125.4, 216.1), (192.1, 172.8), (213.8, 172.8), (271.5, 198.0), (322.0, 217.9), (372.5, 237.7), (372.5, 327.9), (336.4, 329.7), (125.4, 268.4)]), 127: dict(start='diff', thr=17, shade=1, solid=[(1356.6, 416.6), (1358.4, 405.8), (1366.7, 397.5), (1379.3, 396.8), (1606.6, 396.8), (1617.4, 402.2), (1622.4, 414.8), (1621.0, 427.5), (1613.8, 434.7), (1603.0, 436.5), (1375.7, 439.0), (1363.1, 434.7), (1357.7, 427.5)], zone=[(1335, 448), (1335, 385), (1395, 340), (1640, 340), (1650, 385), (1650, 450)]),
}
LAD = ((3, 3, 3, .2), (9, 12, 9, .26), (3, 4, 4, .22))          # soft shadow of a towel on the wall, light from the left
OPT.update({          # the drop behind the right pole of the ladder is left out: the room behind it is whole
    91: dict(no=[[(2597, 560), (2590, 640), (2552, 925), (2475, 962), (2475, 1420), (2720, 1420), (2720, 560)]], sh=LAD, only=[[(2416, 640), (2592, 640), (2552, 921), (2425, 933), (2437, 966), (2437, 1340), (2288, 1340), (2305, 1270), (2349, 990)]]),
    76: dict(rim=3, trace=[(1233.5, 719.4), (1238.0, 716.8), (1255.9, 723.9), (1282.0, 729.8), (1308.1, 732.4), (1345.3, 733.2), (1378.9, 732.4), (1408.7, 729.1), (1434.8, 724.6), (1453.4, 719.4), (1460.9, 718.3), (1463.9, 722.4), (1460.1, 737.3), (1456.4, 755.9), (1451.6, 778.3), (1448.9, 804.3), (1448.2, 830.4), (1448.2, 860.3), (1449.7, 886.3), (1453.4, 906.8), (1461.6, 917.3), (1463.9, 925.5), (1461.6, 931.8), (1449.7, 931.8), (1419.9, 929.6), (1386.3, 927.7), (1352.8, 927.0), (1323.0, 927.3), (1293.2, 928.1), (1263.4, 929.6), (1233.5, 928.8), (1227.6, 926.6), (1229.1, 920.6), (1236.5, 912.4), (1241.0, 893.8), (1245.5, 864.0), (1247.3, 834.2), (1247.7, 804.3), (1244.7, 774.5), (1240.2, 752.2), (1235.0, 731.7)]),
    105: dict(rim=3, trace=[(1236.5, 754.0), (1240.9, 751.0), (1259.6, 757.0), (1285.7, 764.4), (1311.7, 768.5), (1345.3, 769.7), (1378.8, 769.3), (1416.1, 768.2), (1449.6, 763.3), (1479.4, 757.0), (1499.9, 752.1), (1505.5, 753.3), (1506.6, 758.9), (1501.8, 779.3), (1496.2, 805.4), (1491.4, 839.0), (1487.6, 872.5), (1486.9, 906.1), (1488.4, 939.6), (1491.4, 969.4), (1495.1, 984.3), (1503.7, 992.5), (1505.9, 1001.1), (1501.8, 1007.4), (1479.4, 1007.4), (1453.4, 1005.6), (1419.8, 1003.3), (1382.5, 1002.6), (1345.3, 1002.6), (1315.5, 1003.3), (1285.7, 1004.8), (1259.6, 1005.9), (1237.2, 1005.6), (1229.4, 1002.2), (1230.9, 992.5), (1240.9, 986.2), (1243.9, 969.4), (1248.4, 939.6), (1252.9, 906.1), (1253.6, 872.5), (1252.1, 839.0), (1249.1, 809.2), (1243.2, 781.2), (1238.3, 762.6)]),
    89: dict(lab=(34, .8, 0)), 148: dict(lab=(56, 2.2, 6.5), band=0, rim=2, grow=2),
    30: dict(lab=(34, 1.2, -1.5), no=[[(2364, 692), (2410, 692), (2410, 710), (2364, 710)]]),
    116: dict(no=[[(2350, 934), (2470, 925), (2585, 916), (2640, 912), (2640, 990), (2380, 990), (2350, 965)], [(2597, 680), (2562, 915), (2562, 950), (2520, 1140), (2495, 1270), (2478, 1420), (2720, 1420), (2720, 680)]], sh=LAD, only=[[(2374, 700), (2597, 700), (2562, 912), (2350, 933), (2350, 965), (2380, 968), (2380, 1400), (2255, 1400), (2278, 1300), (2306, 1100)]]),
    115: dict(no=[[(1345, 560), (1319, 910), (1285, 1240), (1400, 1240), (1400, 560)]], sh=LAD, only=[[(1216, 600), (1345, 600), (1321, 905), (1310, 910), (1310, 1240), (1130, 1240), (1169, 900)]]),
    60: dict(trace=[(1246.6, 716.3), (1250.2, 713.4), (1257.5, 717.4), (1279.1, 724.6), (1304.3, 728.5), (1333.1, 729.3), (1361.9, 729.3), (1390.7, 728.5), (1419.5, 726.4), (1444.7, 721.7), (1466.3, 714.5), (1471.4, 713.8), (1472.1, 719.9), (1468.1, 739.7), (1462.7, 764.9), (1458.4, 793.7), (1456.2, 822.5), (1457.7, 847.7), (1459.5, 873), (1460.5, 892), (1463, 905), (1471, 913), (1474.2, 914.3), (1472.8, 921.5), (1451.9, 923.3), (1361.9, 922.6), (1253.8, 924.1), (1245.9, 921.5), (1246.6, 914.3), (1253.8, 907.1), (1254.9, 887.3), (1259.3, 862.1), (1261.8, 836.9), (1262.1, 808.1), (1260.3, 779.3), (1255.6, 754.1), (1250.2, 732.5)], lab=(81.5, 2.6, 10.2), mill=[(1360, 821.5), (1361, 729), (1456, 821), (1361, 921), (1262, 821), (1247, 714.5), (1471.5, 714.5), (1473.5, 923), (1246.6, 923)], strip=[([(1212, 916.5), (1512, 916.5), (1512, 924.5), (1212, 924.5)], 10, 1)]),
    61: dict(lab=(56, 2.2, 6.5), trace=[(1220, 781), (1224.6, 774.5), (1237.6, 777.5), (1275, 785), (1312, 788.6), (1349.6, 788.6), (1387, 787.5), (1424, 784), (1461.6, 778), (1487.7, 774), (1497, 774.5), (1502, 779), (1499, 800), (1492.5, 820), (1487.5, 835), (1486, 850), (1486, 868), (1488.5, 885), (1490.5, 900), (1496, 912), (1501, 924), (1218, 924), (1221, 908), (1225, 889), (1229.5, 872), (1229.5, 845), (1225, 818.5), (1221.5, 796)], strip=[([(1212, 916.5), (1512, 916.5), (1512, 924.5), (1212, 924.5)], 10, 1)]),
    63: dict(lab=(59, 2.2, 6.5), grow=2, strip=[([(1180, 797), (1212, 798), (1240, 799.5), (1300, 805), (1360, 809.5), (1440, 818.5), (1500, 824), (1500, 829), (1440, 823.5), (1360, 814.5), (1300, 810), (1240, 804.5), (1212, 803), (1180, 802)], 6, 0)], no=[[(1383, 670), (1422, 670), (1420, 682), (1383, 685.5)], [(1180, 802), (1212, 803), (1240, 804.5), (1300, 810), (1360, 814.5), (1440, 823.5), (1500, 829), (1500, 845), (1180, 845)], [(1437, 811), (1465, 815), (1465, 828), (1441, 824)]], grow_in=[[(1190, 640), (1480, 640), (1480, 826), (1446, 816), (1330, 806), (1190, 799)]]),
    62: dict(lab=(83.5, 2.6, 10.2), mill=[(1334, 736), (1334, 649.5), (1432, 737), (1336, 830), (1246.5, 737), (1236, 638), (1446, 637), (1444, 835), (1230, 830)], rim=2, trace=[(1236, 638), (1247, 643), (1267, 647), (1292, 649.6), (1313.5, 650), (1335, 649.6), (1360, 649), (1385.5, 647.5), (1411, 643.5), (1429, 639), (1443, 635.3), (1446.4, 638), (1444.6, 649.6), (1439.5, 667.6), (1436, 689), (1433, 714), (1432, 736), (1432, 761), (1433.4, 783), (1435, 804.5), (1437.4, 816), (1444.5, 826), (1444.2, 833.5), (1436, 835.6), (1414, 834), (1385.5, 832), (1357, 830), (1335, 829.6), (1313.5, 830.7), (1288, 832), (1263, 832.3), (1241.5, 831.2), (1230.4, 829), (1230.6, 824), (1237, 816.7), (1240, 804.5), (1243.6, 783), (1246, 761), (1246.5, 736), (1245.6, 711), (1244.5, 682), (1240, 657)]),
})
el = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(n) + 1,) * 2)  # noqa: E731


def cut(job, n):
    q = SKIN.get(n) or CUSH.get(n) or HOOK[n]
    o_ = dict(start='alpha' if n in SKIN else 'guide', band=7, thr=14)
    o_.update(OPT.get(n, {}))
    f, sl = slot(n)
    r0 = row(f, sl)
    big = cv2.imread(f'{SC}/edit/{job}/{n}-big.png')
    x0, y0, x1, y1 = next(t for t in json.load(open(f'{SC}/edit/{job}/tiles.json')) if t['id'] == str(n))['box']
    r = (x1 - x0) / big.shape[1]
    size = (big.shape[1], big.shape[0])
    up_ = lambda v: cv2.resize(np.float32(v[y0:y1, x0:x1]), size, interpolation=cv2.INTER_CUBIC)  # noqa: E731
    B = bare(n)
    Bb = up_(B)
    t = big.astype(np.float32)
    da = im(r0['layer'])[..., 3].astype(np.float32) / 255
    zone = cv2.dilate(np.float32(up_(da) > .3), el(26 / r)) if n not in CUSH else cv2.dilate(np.float32(up_(polys([q['P']])) > .5), el(14 / r))
    if n in HOOK and not q.get('default'):
        G = np.abs(up_(guide(B, n)) - Bb).max(2) > 25
        zone = cv2.dilate(G.astype(np.float32), el(34 / r))
    if o_.get('zone'):
        zone = np.float32(up_(polys([o_['zone']])) > .5)
    # tone and light of the drawing against the bare room, from everything round the piece
    out_ = (zone < .5) & (np.abs(cv2.GaussianBlur(t, (0, 0), 3) - cv2.GaussianBlur(Bb, (0, 0), 3)).max(2) < 26)
    from fb158_near import fill
    d = cv2.GaussianBlur(Bb, (0, 0), 4) - cv2.GaussianBlur(t, (0, 0), 4)
    sm = lambda v: cv2.resize(v, (size[0] // 4, size[1] // 4), interpolation=cv2.INTER_AREA)  # noqa: E731
    F = cv2.GaussianBlur(cv2.resize(fill(sm(d), (sm(out_.astype(np.float32)) > .9).astype(np.float32)), size), (0, 0), 20)
    t = np.clip(t + F, 0, 255)
    df = np.abs(cv2.GaussianBlur(t, (0, 0), 1.2) - cv2.GaussianBlur(Bb, (0, 0), 1.2)).max(2) * (zone > .5)
    if o_['start'] == 'alpha':
        m = (up_(da) > .5).astype(np.uint8)
    elif o_['start'] == 'guide':
        m = (up_(polys([q['P']])) > .5).astype(np.uint8)
    else:
        m = cv2.morphologyEx((df > o_['thr']).astype(np.uint8), cv2.MORPH_CLOSE, el(2))
    for p in o_.get('no', []):
        cv2.fillPoly(m, [np.int32((np.float32(p) - [x0, y0]) / r)], 0)
    m0 = m.copy()
    if o_['band']:
        b = o_['band'] if o_['start'] != 'diff' else 3
        g = np.where(cv2.erode(m, el(b)) > 0, 1, np.where(cv2.dilate(m, el(b)) > 0, np.where(m > 0, 3, 2), 0)).astype(np.uint8)
        if (g == 1).sum() > 200:
            cv2.grabCut(np.uint8(t), g, None, np.zeros((1, 65)), np.zeros((1, 65)), 3, cv2.GC_INIT_WITH_MASK)
            m = ((g == 1) | (g == 3)).astype(np.uint8)
    for p in o_.get('no', []):
        cv2.fillPoly(m, [np.int32((np.float32(p) - [x0, y0]) / r)], 0)
    k, cc, st, _ = cv2.connectedComponentsWithStats(m)
    m = np.isin(cc, [i for i in range(1, k) if st[i, 4] > o_.get('min', .02) * st[1:, 4].max()]).astype(np.float32)
    if o_.get('solid'):
        m = np.maximum(m, (up_(polys([o_['solid']])) > .5).astype(np.float32))
    if o_.get('fill'):
        k, cc, st, _ = cv2.connectedComponentsWithStats(np.uint8(m < .5))
        m = np.maximum(m, np.isin(cc, [i for i in range(1, k) if st[i, 4] < .006 * m.size])).astype(np.float32)
    if o_.get('trace'):
        big_ = cv2.resize(polys([[(x * 1., y * 1.) for x, y in o_['trace']]])[y0:y1, x0:x1], size, interpolation=cv2.INTER_CUBIC)
        m = (big_ > .5).astype(np.float32)
    a = np.clip((cv2.GaussianBlur(m, (0, 0), 1.3) - .5) * 1.8 + .5, 0, 1)
    core = cv2.erode((a > .97).astype(np.float32), np.ones((3, 3)))
    w = cv2.GaussianBlur(core, (0, 0), 2)[..., None]
    C = np.where((core > 0)[..., None] | (w < 1e-3), t, cv2.GaussianBlur(t * core[..., None], (0, 0), 2) / np.maximum(w, 1e-3))
    M = np.float32([[r, 0, x0], [0, r, y0]])
    lin = cv2.GaussianBlur(np.dstack([C * a[..., None], a * 255]).astype(np.float32), (0, 0), max(.3, .36 / r))
    o = cv2.warpAffine(lin, M, (WD, H), flags=cv2.INTER_LINEAR)
    A = o[..., 3] / 255
    C = np.clip(o[..., :3] / np.maximum(A, .004)[..., None], 0, 255)
    if o_.get('rim'):          # the last px of the outline take the cloth beside them, not the bed
        k = cv2.erode((A > .9).astype(np.uint8), el(o_['rim']))
        _, lb = cv2.distanceTransformWithLabels(1 - k, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        yx = np.argwhere(k > 0)
        lut = np.zeros((lb.max() + 1, 2), np.int32)
        lut[lb[yx[:, 0], yx[:, 1]]] = yx
        nn = lut[lb]
        C = np.where((k > 0)[..., None], C, cv2.GaussianBlur(C[nn[..., 0], nn[..., 1]], (0, 0), .6))
    if o_.get('grow'):          # a hair wider: the rim that the old piece left in the pillows goes under
        k = (A > .9).astype(np.uint8)
        _, lb = cv2.distanceTransformWithLabels(1 - k, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        yx = np.argwhere(k > 0)
        lut = np.zeros((lb.max() + 1, 2), np.int32)
        lut[lb[yx[:, 0], yx[:, 1]]] = yx
        nn = lut[lb]
        C = np.where((A > .9)[..., None], C, cv2.GaussianBlur(C[nn[..., 0], nn[..., 1]], (0, 0), .6))
        A = np.maximum(A, np.clip(cv2.GaussianBlur(cv2.dilate((A > .5).astype(np.float32), el(o_['grow'])), (0, 0), .7), 0, 1) * (polys(o_['grow_in']) if o_.get('grow_in') else 1))
    if o_.get('lab'):
        l_ = cv2.cvtColor(np.float32(C / 255), cv2.COLOR_BGR2LAB)
        med = np.median(l_[A > .9], 0)
        g = np.float32(o_['lab'])
        l_ = np.dstack([np.clip(l_[..., 0] + g[0] - med[0], 0, 98), l_[..., 1] + g[1] - med[1], l_[..., 2] + g[2] - med[2]]).astype(np.float32)
        C = np.clip(cv2.cvtColor(l_, cv2.COLOR_LAB2BGR), 0, 1) * 255
    # shadow: what the drawing darkened round the piece
    if o_['start'] == 'alpha':
        S = im(r0['shadow'])
        S = S if S is not None else np.full((H, WD), 255, np.uint8)
    else:
        q_ = cv2.GaussianBlur(t, (0, 0), 3).mean(2) / np.maximum(cv2.GaussianBlur(Bb, (0, 0), 3).mean(2), 1)
        near_ = cv2.GaussianBlur(cv2.erode(zone, el(10 / r)), (0, 0), 8 / r)
        v = (cv2.dilate(m, el(3)) == 0).astype(np.float32)
        q_ = np.clip(q_ + .012, .35, 1)
        q_ = np.where(v > 0, q_, 1)
        num, den = cv2.GaussianBlur(q_ * v, (0, 0), 3), cv2.GaussianBlur(v, (0, 0), 3)
        q_ = np.where(v > 0, q_, np.where(den > .02, num / np.maximum(den, .02), 1))
        s = 1 - (1 - q_) * near_
        S = cv2.warpAffine(np.float32(cv2.GaussianBlur(s, (0, 0), 2)), M, (WD, H), flags=cv2.INTER_LINEAR, borderValue=1)
        S = np.clip(S * 255 + .5, 0, 255).astype(np.uint8)
        S[S > 252] = 255
        if n in CUSH:          # the plain soft shadow of a cushion, not the changes in the pillows
            S = softshadow(A, ((1, 3, 3, .4), (7, 4, 9, .32)))
    if o_.get('mill'):          # the four fields meet like the sails of a windmill, as on the SKU: the seams lean, each field goes with its own two seams
        def near_px(C, g):
            k = cv2.erode((A > .9).astype(np.uint8), el(g))
            _, lb = cv2.distanceTransformWithLabels(1 - k, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
            yx = np.argwhere(k > 0)
            lut = np.zeros((lb.max() + 1, 2), np.int32)
            lut[lb[yx[:, 0], yx[:, 1]]] = yx
            nn = lut[lb]
            return np.where((k > 0)[..., None], C, cv2.GaussianBlur(C[nn[..., 0], nn[..., 1]], (0, 0), .5))
        C = near_px(C, 3)
        O, T_, R_, B_, L_, tl, tr, br, bl = [np.float32(v) for v in o_['mill']]
        k = .115
        T2, R2, B2, L2 = T_ + (tr - tl) * k, R_ + (br - tr) * k, B_ + (bl - br) * k, L_ + (tl - bl) * k
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        side = lambda q: (q[0] - O[0]) * (yy - O[1]) - (q[1] - O[1]) * (xx - O[0]) > 0  # noqa: E731    right of the seam, clockwise
        st, sr, sb, sl_ = side(T2), side(R2), side(B2), side(L2)
        N = C[y0:y1, x0:x1].copy()
        for w, src_, dst in ((st & ~sr, (O, T_, tr, R_), (O, T2, tr, R2)), (sr & ~sb, (O, R_, br, B_), (O, R2, br, B2)), (sb & ~sl_, (O, B_, bl, L_), (O, B2, bl, L2)), (sl_ & ~st, (O, L_, tl, T_), (O, L2, tl, T2))):
            G = cv2.perspectiveTransform(np.dstack([xx, yy]).reshape(-1, 1, 2), cv2.getPerspectiveTransform(np.float32(dst), np.float32(src_))).reshape(*xx.shape, 2)
            N[w] = cv2.remap(np.float32(C), G[..., 0].astype(np.float32), G[..., 1].astype(np.float32), cv2.INTER_CUBIC)[w]
        C[y0:y1, x0:x1] = np.where((A[y0:y1, x0:x1] > .02)[..., None], np.clip(N, 0, 255), C[y0:y1, x0:x1])
    for ps, dy, room_ in o_.get('strip', []):          # the edge of the bedding: the cloth goes on behind it (its own px, dy higher), and beside it the pillow, over the crumbs of the old cushion
        w = polys([ps], .5)
        v = w * np.roll(A, dy, 0)
        C = np.where((v > .02)[..., None], np.roll(C, dy, 0), C)
        A = A * (1 - w) + v
        if room_:
            k = w * (1 - A)
            C = np.where((k > 0)[..., None], (C * A[..., None] + np.roll(B, dy, 0) * k[..., None]) / np.maximum(A + k, 1e-3)[..., None], C)
            A = A + k
    if o_.get('sh'):
        S = softshadow(A, o_['sh'])
        S = np.uint8(255 - (255 - S.astype(np.float32)) * polys(o_['only'], .8) + .5)
    L = np.dstack([C, A * 255])
    L[L[..., 3] < 3] = 0
    L = np.clip(L + .5, 0, 255).astype(np.uint8)
    if n == 62:
        from fb158_mend import apply
        L, S = apply(62, f, sl, L, S)
    p_ = f'{SC}/opt/{n}'
    os.makedirs(p_, exist_ok=True)
    cv2.imwrite(p_ + '/layer.png', L)
    cv2.imwrite(p_ + '/shadow.png', S)
    ys, xs = np.nonzero(A > .5)
    fl = cv2.cvtColor(np.float32(C / 255), cv2.COLOR_BGR2LAB)
    c = dict(n=n, job=job, by='fb158_text.py', fit=f'outline from {o_["start"]}', bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1], lab=[round(float(v), 1) for v in np.median(fl[A > .9], 0)], at=q.get('P') or [[int(xs.mean()), int(ys.max())]], kind='skin' if n in SKIN else 'cushion' if n in CUSH else 'hooks', horizon=round(float(horizon(f)[0] or 0), 1))
    json.dump(c, open(p_ + '/cut.json', 'w'))
    print(c)


def opt(n):
    return cv2.imread(f'{SC}/opt/{n}/layer.png', -1), cv2.imread(f'{SC}/opt/{n}/shadow.png', -1)


def look(out, N, w=0):
    import fb158_lib
    R = []
    for n in N:
        f, sl = slot(n)
        L = opt(n)[0]
        q = SKIN.get(n) or CUSH.get(n) or HOOK[n]
        x0, y0, x1 = q['box']
        h = (x1 - x0) * 9 // 16
        y0 = min(y0, H - h)
        c = lambda p: cv2.resize(p[y0:y0 + h, x0:x1], (720, 405), interpolation=cv2.INTER_AREA if x1 - x0 > 720 else cv2.INTER_CUBIC).clip(0, 255).astype(np.uint8)  # noqa: E731
        P = np.hstack([c(picture(f, swap=room(n))), c(picture(f, swap=dict(room(n), **{sl: opt(n)})))])
        cv2.putText(P, f'{n} {f} {sl}', (4, 14), 0, .45, (0, 0, 255), 1)
        R.append(P)
        fb158_lib._i.clear()
    if len(R) % 2:
        R.append(R[-1] * 0)
    cv2.imwrite(out, np.vstack([np.hstack(R[i:i + 2]) for i in range(0, len(R), 2)]), [1, 90])


if __name__ == '__main__':
    c, a = sys.argv[1:3]
    N = [int(v) for v in sys.argv[3].split(',')]
    if c == 'edit':
        sheet(a, [tile(n) for n in N], live='--live' in sys.argv)
    if c == 'cut':
        import fb158_lib
        for n in N:
            cut(a, n)
            fb158_lib._i.clear()
    if c == 'look':
        look(a, N)
