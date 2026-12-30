"""fb150_fix18_beds.py [name ..] ($0): the children's beds of QA round 18: six bedding options, one pillow pair, and the neighbour layers (bedspreads, basket, pillowcase) that showed old cloth."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_fix18_lib import B, H, WD, bgr, clear_shadow, fill, g, lab, near, old, poly, save, smooth, xx, yy  # noqa: E402,F401
import wheel_fb128 as W  # noqa: E402

JB, JG, NB, NG, CB, CG = 'japandi-boy-K-boy', 'japandi-girl-K-girl', 'nordic-boy-K-boy', 'nordic-girl-K-girl', 'modern-country-boy-K-boy', 'modern-country-girl-K-girl'
el = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))  # noqa: E731


def body(a, k=31):
    """the outline without its spikes"""
    return g(cv2.morphologyEx((a > .5).astype(np.uint8), cv2.MORPH_OPEN, el(k)).astype(np.float32), 1.2)


def jb_basket():
    c, a, S = old(JB, 'd-toy-basket')
    body_ = poly([[768, 1176], [772, 1166], [790, 1153], [830, 1143], [904, 1136.6], [992, 1141], [1040, 1152], [1055, 1164], [1055.5, 1190], [1053.5, 1366], [1051, 1530], [700, 1530], [700, 1440], [772.6, 1440], [771, 1221]], .5)
    ears = [([[762.5, 1180], [763, 1143], [765, 1130], [771, 1118], [781, 1113], [791.5, 1113], [804, 1121], [815, 1133.5], [826, 1156], [800, 1180]], [[776, 1160], [774.5, 1143], [776, 1132], [782, 1124], [790, 1121.5], [798, 1126], [805, 1136.6], [810, 1147], [791.5, 1152.5]]),
            ([[987, 1150], [988, 1140], [992, 1114.6], [1002, 1089.5], [1014, 1077.6], [1025, 1075.7], [1036, 1080], [1047, 1092.7], [1053, 1111.5], [1054.5, 1170], [1000, 1170]], [[1002.5, 1141.5], [1004, 1121], [1008, 1102], [1016, 1088], [1024, 1083], [1033, 1086], [1041, 1097], [1046.5, 1111.5], [1047, 1155], [1030, 1148]])]
    k = body_
    for o, i in ears:
        k = np.maximum(k * 1, poly(o, .5)) if i is None else np.maximum(k, poly(o, .5)) * (1 - poly(i, .5) * (1 - 0 * k))
    z = poly([[1050, 1040], [1330, 1040], [1330, 1392], [1050, 1392]], 4)                  # the shadow had the torn edge of the old hem
    f = poly([[1040, 1385], [1330, 1385], [1330, 1530], [905, 1530], [905, 1484]], 5)
    fl = g(poly([[1050, 1385], [1052, 1440], [990, 1484], [915, 1490], [1000, 1500], [1085, 1470], [1110, 1425]], 0), 12)
    S = S * (1 - f) + (1 - .55 * fl) * f
    S = S * (1 - z) + (1 - .34 * np.exp(-np.clip(xx - 1054, 0, None) / 26) * np.clip((yy - 1120) / 120, 0, 1)) * z
    save(JB, 'f18-toy-basket', c, a * k, S, 'the old green cloth in and round the handles taken out')


def jb_spread2():
    c, a, S = old(JB, 'd-bedspread')
    oc, oa, _ = old(JB, 'o2-bedspread')
    z = (xx > 1080) & (xx < 1600) & (yy > 990) & (yy < 1330)
    q, o = lab(c), lab(oc)
    m, t = np.median(q[z & (a > .95)], 0), np.median(o[z & (oa > .95)], 0)
    print('green', m, 'beige', t)
    f = bgr(np.dstack([q[..., 0] - min(m[0] - t[0], 7), t[1] + (q[..., 1] - m[1]) * .3, t[2] + (q[..., 2] - m[2]) * .4]))
    cloth = g(np.clip((6 - g(q[..., 1], 1.5)) / 2.5, 0, 1) * np.clip((g(q[..., 0], 2) - 20) / 8, 0, 1), 1)[..., None]                # only the cloth, not the wood that lies in the layer
    save(JB, 'f18-bedspread~2', c * (1 - cloth) + f * cloth, a, S, 'the whole default drape in the colour of this cloth: no hole behind the basket, no gap in the fold')


def jb_bedding():
    c, a, S = old(JB, 'o3-bedding')
    D = body(old(JB, 'd-bedding')[1])
    D = g((cv2.erode((D > .5).astype(np.uint8), el(5))).astype(np.float32), 1)
    left = poly([[420, 930], [760, 930], [760, 1100], [664, 1147], [655, 1143], [420, 1100]], 1)
    a = a * np.maximum(D, left) * np.where(yy > 1100, np.where(xx < 700, left, 1), 1)
    keep = np.clip(g((D > .3) | (xx < 660), 4), 0, 1)
    save(JB, 'f18-bedding', c, a, clear_shadow(S, keep), 'the linen ends where the bed ends: no strip on the wall, nothing under the hem of the cover')


def jg_spread():
    c, a, S = old(JG, 'd-bedspread')
    bc, ba, bS = old(JG, 'd-bedding')
    u = bc * S[..., None]                                                 # the picture as it stands today: cover over the default bedding
    m = np.maximum(a, ba * poly([[760, 1000], [830, 970], [1000, 930], [1300, 945], [1500, 1000], [1660, 1130], [1665, 1190], [1330, 1290], [1265, 1430], [1150, 1330], [760, 1215]]))
    f = cv2.morphologyEx((m > .5).astype(np.uint8), cv2.MORPH_CLOSE, el(25))
    f = cv2.morphologyEx(f, cv2.MORPH_OPEN, el(9))
    # left edge of the cover = left edge of its own layer
    y0 = np.where((a > .5).any(1), np.argmax(a > .5, 1), WD).astype(np.float32)
    y0 = cv2.medianBlur(np.float32(y0)[:, None], 5)[:, 0]
    f = f * (xx >= y0[:, None] - .5)
    f = np.maximum(g(f.astype(np.float32), 1), 0)
    col = c * a[..., None] + near(u, ba) * (1 - a[..., None])
    save(JG, 'f18-bedspread', col, np.maximum(a, f), S, 'the default cover closed: the same picture, no longer see-through')


def jg_pillow2():
    c, a, S = old(JG, 'o2-pillowcase')
    c0 = c
    c = near(c, a)
    R = poly(smooth([[772, 800], [905, 776], [945, 880], [952, 912], [900, 924], [840, 937], [797, 944]], 12), .8) * (yy > 870)
    Lp = poly(smooth([[700, 880], [781, 880], [792, 922], [800, 944], [770, 951], [735, 957], [690, 966]], 12), .8) * (yy > 900)
    ok_ = np.clip(cv2.dilate(np.maximum(R, Lp), el(15)) * 1, 0, 1)[..., None]
    del ok_
    o, al = c0.copy(), a.copy()
    sure = cv2.erode((a > .97).astype(np.uint8), el(7))
    for m, cut in ((R, 925 - (xx - 790) * .294), (Lp, 936 - (xx - 755) * .42)):                 # the cloth goes on as the mirror of what is above the cut
        k = m * (1 - sure)
        mx, my = xx - .40 * np.maximum(yy - cut + 5, 0), np.where(yy > cut - 5, 2 * (cut - 5) - yy, yy)
        sh = cv2.remap(c, np.float32(mx), np.float32(my), cv2.INTER_LINEAR)
        dark = 1 - (.22 if m is R else .05) * np.clip((yy - 925) / 26, 0, 1)
        k = np.clip(k, 0, 1)[..., None]
        o = o * (1 - k) + sh * np.float32(dark)[..., None] * k
        al = np.maximum(al, m)
    scrap = poly([[790, 948], [860, 940], [860, 975], [790, 975]])
    al = np.where((scrap > .4) & (R < .2) & (Lp < .2), 0, al)
    S = np.where(al > .5, 1, S)
    save(JG, 'f18-pillowcase~2', o, al, S, 'the corner under the old cushion drawn out: both pillows whole down to the sheet')


def jg_bedding():
    c, a, S = old(JG, 'o3-bedding')
    save(JG, 'f18-bedding', c, a, S, 'the published linen (the cover over it was the fault)')


def nb_bedding():
    c, a, S = old(NB, 'o3-bedding')
    D = body(old(NB, 'pub-bedding')[1], 21)
    K = np.maximum(D, (xx < 1090).astype(np.float32))
    a2 = a * g(K, .8)
    save(NB, 'f18-bedding', c, a2, clear_shadow(S, g(K, 3)), 'no cloth on the wall behind the cover')


def ng_bedding():
    c, a, S = old(NG, 'o3-bedding')
    K = poly([[400, 880], [1290, 880], [1300, 935], [1234, 960], [1234, 1330], [1080, 1280], [960, 1255], [860, 1225], [790, 1205], [620, 1240], [600, 1140], [400, 1130]], 1)
    save(NG, 'f18-bedding', c, a * K, clear_shadow(S, g(K, 3)), 'the linen ends inside the hem of the cover')


def ng_spread2():
    c, a, S = old(NG, 'o2-bedspread')
    bc, ba, bS = old(NG, 'pub-bedding')
    P = B.plate(NG).astype(np.float32)
    u = (P * bS[..., None] * (1 - ba[..., None]) + bc * ba[..., None]) * S[..., None]
    m = poly([[690, 975], [760, 958], [850, 957], [930, 930], [1000, 915], [1130, 912], [1300, 925], [1300, 935], [1262, 960], [1262, 1440], [1233, 1440], [1218, 1372], [1170, 1360], [1130, 1384], [1000, 1348], [985, 1335], [965, 1361], [845, 1338], [848, 1262], [800, 1266], [622, 1228]], .8)
    m = m * (1 - poly([[1000, 860], [1300, 860], [1300, 914], [1100, 905], [1000, 908]]))
    col = c * a[..., None] + u * (1 - a[..., None])
    al = np.maximum(a, m)
    S = np.minimum(S, np.where(m > .5, 1, 1))
    save(NG, 'f18-bedspread~2', col, al, S, 'the second cover closed: the same picture, no longer see-through')


def cb_spread(src='d-bedspread', name='f18-bedspread', E=((1236, 1123), (1216, 1165), (1206, 1204), (1197, 1243), (1191, 1287), (1187, 1345))):
    c, a, S = old(CB, src)
    out = poly([*E, (1330, 1345), (1330, 1123)], .7)
    z = poly([(E[0][0] - 6, 1110), *[(x - 4, y) for x, y in E[1:]], (1330, 1345), (1330, 1100)], 3)
    if src[0] == 'o':                                # the notch by the old basket at the hem
        m = poly([[1050, 1290], [1130, 1290], [1150, 1354], [1050, 1334]], .8)
        ho = m * np.clip(1 - a, 0, 1)
        a0 = cv2.erode((a > .97).astype(np.uint8), el(7)).astype(np.float32)
        c, a = fill(near(c, a0), a, cv2.warpAffine(near(c, a0), np.float32([[1, 0, 0], [0, 1, 70]]), (WD, H)), np.maximum(ho, m * (1 - a0)), 20)
        z = np.maximum(z, g(m, 2))
    save(CB, name, c, a * (1 - out), clear_shadow(S, 1 - z), 'pieces of the old striped bedding beside the hem taken out of the cover')


def cb_spread2():
    cb_spread('o2-bedspread', 'f18-bedspread~2', ((1247, 1120), (1234, 1158), (1225, 1196), (1215, 1230), (1207, 1250), (1204, 1286), (1202, 1345)))


def cb_bedding():
    c, a, S = old(CB, 'o3-bedding')
    K = poly([[400, 880], [1300, 880], [1238, 1030], [1232, 1125], [1240, 1140], [1240, 1180], [1243, 1200], [1240, 1250], [1235, 1270], [1230, 1300], [1100, 1330], [400, 1330]], 1)
    add = poly([[1200, 1100], [1232, 1125], [1240, 1140], [1240, 1180], [1243, 1200], [1240, 1250], [1235, 1270], [1232, 1312], [1170, 1300], [1180, 1240]], .8)
    ok = a * (1 - np.clip(poly([[1222, 1100], [1700, 1100], [1700, 1530], [1222, 1530]], 0), 0, 1))
    a2 = np.maximum(ok * K, a * K * (xx < 1222))
    a2 = np.maximum(np.where(yy < 1100, a * K, a2), add)
    c = np.where(((add > 0) & (xx > 1188))[..., None], near(c, ok * (xx < 1188) * (xx > 1080), .95, 9), c)
    dark = 1 - .30 * np.clip((xx - 1205) / 36, 0, 1) * add
    c = c * dark[..., None]
    # between the bars the plain sheet of the room takes the colour of the linen
    P = B.plate(CB).astype(np.float32)
    q = lab(cv2.GaussianBlur(P, (0, 0), .8))
    z = poly([[1284, 1112], [1360, 1062], [1430, 1032], [1500, 1024], [1560, 1050], [1586, 1090], [1590, 1150], [1450, 1200], [1284, 1240]], 1.5)
    t = np.median(lab(c)[(a > .9) & (xx > 700) & (xx < 1000) & (yy > 1000) & (yy < 1100)], 0)
    k = g(np.clip((14.5 - q[..., 2]) / 4, 0, 1), .8) * z
    lp = lab(P)
    pc = bgr(np.dstack([np.minimum(lp[..., 0] * .97, 84), lp[..., 1] * .3 + t[1] * .8, lp[..., 2] * .35 + t[2] * .75]))
    al = np.where(xx > 1262, k, a2)
    c = np.where((xx > 1262)[..., None], pc, c)
    save(CB, 'f18-bedding', c, al, clear_shadow(S, g(K, 3)), 'the stripes of the old bedding between the bars, on the post and on the floor taken out')


def cb_pillow():
    c, a, S = old(CB, 'o3-pillowcase')
    P = [[[472, 806], [520, 795], [600, 783], [690, 773], [745, 790], [750, 960], [640, 984], [535, 984], [515, 940], [497, 890]]]
    m = poly(smooth([[508, 860], [535, 822], [580, 812], [650, 800], [688, 800], [702, 850], [700, 935], [640, 945], [520, 950], [500, 905]], 12), 2)
    out = near(c, a * (1 - np.clip(m * 1.4, 0, 1)))
    hp = c - cv2.GaussianBlur(c, (0, 0), 9)
    hp = cv2.warpAffine(hp, np.float32([[1, 0, -232], [0, 1, 20]]), (WD, H))
    lo = cv2.GaussianBlur(out, (0, 0), 14)
    f = lo + hp
    k = m[..., None]
    save(CB, 'f18-pillowcase', c * (1 - k) + f * k, a, S, 'the outline of the teddy bear gone from the left pillow')
    del P


HEM = [[738, 1231], [760, 1229], [790, 1232], [820, 1238], [860, 1247], [900, 1256], [935, 1262], [960, 1269], [1000, 1276], [1030, 1286], [1052, 1296], [1068, 1309], [1078, 1322], [1100, 1335], [1125, 1348], [1160, 1372], [1190, 1394], [1212, 1403], [1240, 1360]]


def cg_whole():
    """the default cover: colour with the notch at the hem closed, outline without lace"""
    c, a, S = old(CG, 'd-bedspread')
    y = np.interp(xx[0], *np.float32(HEM).T)[None]
    m = np.clip(y - yy + .5, 0, 1)
    a2 = a * np.where((xx > 700) & (xx < 1236), m, 1)
    notch = poly([[1066, 1300], [1096, 1290], [1140, 1330], [1140, 1356], [1100, 1334], [1076, 1320]], .8) * m
    d = cv2.warpAffine(c, np.float32([[1, 0, 24], [0, 1, 42]]), (WD, H))       # weave of the same fold, higher up
    c2, a2 = fill(near(c, a2), a2, d, notch * (1 - a2), 14)
    c = np.where((a2 > a - .02)[..., None] & (notch > .01)[..., None], c2, c)
    top = poly([[740, 900], [835, 900], [835, 976], [812, 990], [800, 1006], [792, 1016], [787, 1040], [780, 1080], [776, 1100], [764, 1150], [749, 1190], [745, 1232], [700, 1240], [700, 900]])             # strip of the old bedding over the edge
    a2 = a2 * (1 - top) * (1 - poly([[1236, 1290], [1260, 1290], [1260, 1420], [1222, 1420], [1225, 1376]], .5))
    return c, a2, S


def cg_spread():
    c, a, S = cg_whole()
    S = clear_shadow(S, 1 - np.clip(poly([[1230, 1190], [1330, 1190], [1330, 1530], [1230, 1530]], 1) + poly([[600, 930], [840, 930], [840, 1000], [770, 1240], [600, 1240]], 1), 0, 1))
    save(CG, 'f18-bedspread', c, a, S, 'lace and strips of the old bedding taken out of the default cover')


def cg_spread2():
    c, a, S = old(CG, 'o2-bedspread')
    dc, da, _ = cg_whole()
    dc = near(dc, da)
    cut = poly([[400, 900], [840, 900], [842, 972], [800, 990], [772, 1010], [757, 1035], [742, 1080], [730, 1130], [722, 1190], [713, 1246], [713, 1262], [765, 1283], [765, 1330], [400, 1330]], .7)
    a2 = a * (1 - cut) * (1 - poly([[1060, 1394], [1085, 1380], [1160, 1409], [1200, 1429], [1226, 1444], [1233, 1455], [1233, 1530], [1060, 1530]], .5)) * (1 - poly([[1224, 1441], [1262, 1436], [1262, 1530], [1224, 1530]], .5))
    a2 = a2 * np.where((xx < 1041) & (xx > 700) & (yy > 1040), g((cv2.erode((a > .95).astype(np.uint8), el(9)) > 0).astype(np.float32), 1), 1)       # the light rim round the old basket
    hem = [[713, 1258], [765, 1272], [850, 1294], [940, 1316], [1036, 1335], [1050, 1337]]
    y = np.interp(xx[0], *np.float32(hem).T)[None]
    m = poly([[748, 1090], [800, 1040], [1000, 1030], [1044, 1060], [1050, 1337], [748, 1337]]) * np.clip(y - yy + .5, 0, 1)
    m = g(((m > .5) & (a2 < .98)).astype(np.float32), .8) * np.clip(y - yy + .5, 0, 1)
    # and the hole of the old cushion on top of the bed
    up = poly([[800, 1002], [850, 968], [980, 945], [1000, 941], [1120, 930], [1215, 940], [1215, 990], [1100, 1010], [1000, 1062], [900, 1030]], .8) * (da > .9)
    a2 = np.where(poly([[890, 960], [1240, 925], [1240, 1000], [1100, 1010], [1000, 1060], [890, 1030]], 0) > .5, np.minimum(a2, g((cv2.erode((a2 > .95).astype(np.uint8), el(9)) > 0).astype(np.float32), 1)), a2)
    m = np.maximum(m, g(((up > .5) & (a2 < .98)).astype(np.float32), .8) * (up > .2))
    c2, a3 = fill(near(c, a2), a2, dc, m, 30)
    f2, _ = fill(near(c, a2), a2, dc, np.ones_like(m), 30)                      # the join runs out over 40 px and not on a line
    w = np.clip(1 - cv2.distanceTransform(1 - (m > .5).astype(np.uint8), cv2.DIST_L2, 5) / 40, 0, 1)
    w = (w * w * (3 - 2 * w) * (yy > 940) * (yy < 1290) * (a2 > .5))[..., None]
    c2 = np.where((m > .5)[..., None], c2, c2 * (1 - w) + f2 * w)
    line = np.exp(-((yy - y + 9) / 1.2) ** 2) * (m > .5) * (yy > 1200) * .14                  # the stitch line of the hem
    S = clear_shadow(S, 1 - np.clip(poly([[0, 900], [738, 900], [738, 1530], [0, 1530]], 1) + poly([[1226, 1190], [1330, 1190], [1330, 1530], [1226, 1530]], 1) + poly([[1040, 1392], [1240, 1440], [1240, 1530], [1040, 1530]], 1), 0, 1))
    save(CG, 'f18-bedspread~2', c2 * (1 - line)[..., None], a3, S, 'the hole the default basket left closed with the weave of the same cloth; the ruffle and the floor shadow of the old bedding out')


def cg_bedding():
    c, a, S = old(CG, 'o3-bedding')
    K = poly([[400, 880], [1290, 880], [1300, 935], [1232, 960], [1232, 1330], [1205, 1378], [1130, 1335], [1060, 1296], [1000, 1262], [900, 1238], [762, 1214], [735, 1226], [690, 1236], [660, 1275], [400, 1230]], 1)
    M = np.maximum.reduce([poly([[752, 1012], [800, 985], [880, 962], [880, 1290], [742, 1290], [738, 1150], [745, 1060]], 4), poly([[470, 970], [650, 940], [780, 915], [880, 885], [1100, 868], [1290, 880], [1300, 1010], [880, 1010], [880, 958], [815, 952], [750, 962], [690, 985], [600, 985], [560, 1012], [470, 1016]], 4)])
    lo = cv2.GaussianBlur(c, (0, 0), 11)
    hp = c - cv2.GaussianBlur(c, (0, 0), 7)
    t = hp[1110:1170, 590:640] - hp[1110:1170, 590:640].mean((0, 1))                 # clean weave -> the same weave with no repeat (random phase)
    A = np.abs(np.fft.fft2(np.hanning(60)[:, None] * np.hanning(50)[None] * t.mean(2)))
    A = cv2.resize(np.float32(np.fft.fftshift(A)), (WD, H), interpolation=cv2.INTER_LINEAR)
    ph = np.fft.fft2(np.random.default_rng(5).normal(0, 1, (H, WD)))
    tile = np.real(np.fft.ifft2(np.fft.ifftshift(A) * ph))
    tile = np.float32(tile / tile.std() * t.mean(2).std())[..., None]
    lq = lab(lo)
    lq[..., 1] = np.minimum(lq[..., 1], 4.5)
    f = bgr(lq) + tile * .9
    c = c * (1 - M[..., None]) + f * M[..., None]
    a2 = a * K
    save(CG, 'f18-bedding', c, a2, clear_shadow(S, g(K, 3)), 'nothing under the hem of the cover, no smear by the pillow, no old cloth between the bars')


def cg_pillow():
    c, a, S = old(CG, 'd-pillowcase')
    k = 1 - poly([[752, 938], [900, 916], [985, 912], [1700, 912], [1700, 1530], [660, 1530], [660, 1010]], .8)
    save(CG, 'f18-pillowcase', c, a * k, clear_shadow(S, k), 'scraps of an old picture of the set, lying on the bed under the cover, taken out')


def cg_bedding2():
    c, a, S = old(CG, 'o2-bedding')
    k = (1 - poly([[1000, 1000], [1800, 1000], [1800, 1530], [1000, 1530]], .8)) * (1 - poly([[700, 1270], [1000, 1270], [1000, 1530], [500, 1530], [500, 1270]], .8)) * (1 - poly([[400, 700], [880, 700], [872, 893], [640, 962], [600, 962], [400, 880]], .8))
    # the bite in the fold beside the doll closed with the cloth round it
    m = poly([[600, 985], [640, 968], [720, 940], [850, 935], [870, 960], [830, 990], [760, 1000], [640, 1000]], .8)
    b = a * k
    sure = cv2.erode((b > .97).astype(np.uint8), el(7)).astype(np.float32)
    h = g(((m > .5) & (sure < .5)).astype(np.float32), .8)
    n_ = near(c, sure, .5, 5)
    c2 = c * (1 - h[..., None]) + n_ * h[..., None]
    save(CG, 'f18-bedding~2', c2, np.maximum(b, h), clear_shadow(S, g(k, 3)), 'white scraps of the ruffle round the post and under the covers taken out; the bite in the fold closed')


def cg_basket2():
    c, a, S = old(CG, 'o2-toy-basket')
    bod = poly([[731.6, 1219], [736, 1212], [745, 1208], [880, 1174], [892, 1172.6], [905, 1175], [1040, 1208], [1047, 1212], [1049, 1219], [1046, 1424], [1042, 1432], [900, 1530], [880, 1530], [741, 1439], [734, 1431]], .5)
    ear = poly([[950, 1212], [951, 1179], [954.6, 1164], [964, 1155], [975, 1152.5], [986, 1155], [996, 1164], [1000.6, 1179], [1002, 1225], [960, 1218]], .5)
    hole = poly([[958, 1212], [959.5, 1183], [962, 1169.6], [969.7, 1162], [977, 1160.5], [986, 1163], [992, 1172], [994.5, 1187], [994.5, 1222]], .5)
    k = np.maximum(bod, ear) * (1 - hole)
    S = np.where((xx > 1030) | (yy < 1240) | (xx < 733) & (yy < 1430), 1, S)
    S = S * (1 - .5 * g(poly([[1049, 1410], [1049, 1430], [900, 1522], [1000, 1522], [1110, 1470], [1120, 1450]], 0), 9)) * (1 - .55 * g(poly([[1049, 1424], [1049, 1432], [905, 1524], [905, 1515]], 0), 3))
    save(CG, 'f18-toy-basket~2', c, a * k, S, 'scraps of the old bedding round the basket and in its handle taken out; a soft floor shadow instead of the cut piece of floor')


def cg_basket():
    """the published basket has a bite out of its lower left side: the whole one of the japandi room, at the size and in the tone of this one"""
    c, a, _ = old(JB, 'f18-toy-basket')
    oc, oa, S = old(CG, 'd-toy-basket')
    y0, rx = 1424, 142.
    bottom = np.where(yy > y0, np.clip((1 - np.hypot((xx - 913) / rx, (yy - y0) / 57)) * 40 + .5, 0, 1), 1)
    a = a * bottom * (xx < 1055.8) * np.where(yy > 1235, np.clip(137.5 - np.abs(xx - 913.5) + .5, 0, 1), 1)
    q, o = lab(c), lab(oc)
    z = (yy > 1240) & (yy < 1390)
    d = np.median(o[z & (oa > .95) & (xx > 800) & (xx < 1000)], 0) - np.median(q[z & (a > .95) & (xx > 800) & (xx < 1020)], 0)
    c = bgr(q + d)
    M = np.float32([[.968, 0, 764 - .968 * 771], [0, .968, 1123.5 - .968 * 1137]])
    p = cv2.warpAffine(np.dstack([near(c, a) * a[..., None], a]).astype(np.float32), M, (WD, H), flags=cv2.INTER_CUBIC)
    A = np.clip(p[..., 3], 0, 1)
    C = np.clip(p[..., :3] / np.maximum(p[..., 3:], 1e-3), 0, 255)
    low = g(cv2.ellipse(np.zeros((H, WD), np.float32), (914, 1430), (142, 50), 0, 0, 360, 1, -1), 7)
    S = (1 - .42 * cv2.warpAffine(low, np.float32([[1, 0, 16], [0, 1, 8]]), (WD, H))) * (1 - .4 * g(low > .6, 3) * (yy > 1400))
    save(CG, 'f18-toy-basket', C, A, S, 'the whole basket: the bite in its lower side closed, no old cloth in the handles')


if __name__ == '__main__':
    for k in sys.argv[1:] or [k for k, v in list(globals().items()) if callable(v) and k[:3] in ('jb_', 'jg_', 'nb_', 'ng_', 'cb_', 'cg_')]:
        globals()[k]()
        print(k, flush=True)
