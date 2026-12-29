"""fb150_fix14.py <item> [...] ($0, code only): the fixes of QA round 14 (docs/qa/fb150-round14-2026-12-29.*), of the faults live on the preview, and of the last code
fails of rounds 12 and 13. Every item starts from the archived return or from the layer QA saw, so a rerun gives the same file. Publish: fb150_fix14_publish.py."""
import json
import os
import sys

import cv2
import numpy as np

from fb150_fix14_lib import *  # noqa: F401,F403


# ------------------------------------------------------------------ tools
def low(E, kn, s=(2, 6, 18, 54, 160)):
    """the light and colour of the known cloth carried over a gap"""
    n = d = 0
    k = np.float32(kn)
    for i, g in enumerate(s):
        w = 1e-3 ** i
        n, d = n + w * blur(E * k[..., None], g), d + w * blur(k, g)
    return n / np.maximum(d, 1e-12)[..., None]


def infill(E, a, kn, D=None, gain=.9, fine=1.2, sig=26, seed=1, weave_=1.1, dk=None):
    """the cloth of E goes on over a gap: its own light, the folds of D (another drawing of the same bed), a fine weave. kn = the px of E that are the cloth"""
    kn = kn & (a > .02)
    base = low(E, kn)
    if D is not None:
        g = lab(D)[..., 0]
        k = np.float32(a > .02) if dk is None else np.float32(dk)
        lp = blur(g * k, sig) / np.maximum(blur(k, sig), 1e-3)
        f = (blur(g, fine) - lp) * gain * np.clip(blur(k, 3) * 2 - 1, 0, 1)
        q = lab(base)
        q[..., 0] += f
        base = bgr(q)
    r = np.random.default_rng(seed).normal(size=(H, WD)).astype(np.float32)
    t = blur(r, 1.6, .5) * 2 + blur(r[::-1], .5, 1.6) * 2
    base = np.clip(base + (t * weave_)[..., None], 0, 255)
    w = blur(np.float32(~kn), 2.2)
    w = np.where(kn, np.clip(w * 2 - .0, 0, 1) * (w > .02), 1)[..., None]
    return E * (1 - w) + base * w


def whole(L, r=3):
    """the colour of a layer also outside it and in its holes"""
    k = cv2.erode(np.uint8(L[..., 3] > 250), el(r)) > 0
    f = low(L[..., :3], k)
    w = blur(np.float32(k), 1)[..., None] * k[..., None]
    return L[..., :3] * w + f * (1 - w)


def sh(a, dx, dy):
    return cv2.warpAffine(np.float32(a), np.float32([[1, 0, -dx], [0, 1, -dy]]), (WD, H))


def clone(E, a, kn, tiles, sig=22, base=None, soft=3., seed=1, D=None, gain=.5, dk=None):
    """a gap in a cloth: its light from the known px round it, its folds and weave from the same cloth beside it. tiles = [(polygon or None, dx, dy)], the first one wins"""
    kn = kn & (a > .02)
    k = np.float32(kn)
    lo = low(E, kn, (12, 30, 90, 250)) if base is None else base
    lp = blur(E * k[..., None], sig) / np.maximum(blur(k, sig), 1e-3)[..., None]
    hp = (E - lp) * k[..., None]
    in_ = np.clip(blur(np.float32(cv2.erode(np.uint8(kn), el(int(soft)))), soft) * 1.6 - .3, 0, 1)
    F, cov = np.zeros_like(E), np.zeros((H, WD), np.float32)
    for P, dx, dy in tiles:
        w = sh(in_, dx, dy) * (1 if P is None else poly(P, soft * 1.3))
        w = w * (1 - cov)
        F += sh(hp, dx, dy) * w[..., None]
        cov += w
    if D is not None:
        g = lab(D)[..., 0]
        d_ = np.float32(dk)
        F += ((blur(g, 3) - blur(g * d_, 30) / np.maximum(blur(d_, 30), 1e-3)) * gain * 2.55 * np.clip(blur(d_, 4) * 2 - 1, 0, 1))[..., None]
    r = np.random.default_rng(seed).normal(size=(H, WD)).astype(np.float32)
    t = (blur(r, 1.6, .5) * 2 + blur(r[::-1], .5, 1.6) * 2) * 1.5
    C = np.clip(lo + F + (t * (1 - np.clip(cov, 0, 1)))[..., None], 0, 255)
    w = np.clip(blur(np.float32(cv2.erode(np.uint8(kn), el(2))), 1.8) * 1.3 - .15, 0, 1) * kn
    return E * w[..., None] + C * (1 - w[..., None])


def bear(n, note):
    """the toy only: its fur by hue, no pillow between the legs, no rim, no piece of sheet; its own contact shade"""
    s = 'd-soft-toy'
    L = np.float32(orig(n, s))
    q = lab(blur(L[..., :3], .6))
    m = ((L[..., 3] > 128) & (q[..., 1] > 7) & (q[..., 2] > 14)).astype(np.uint8)
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, el(3)), cv2.MORPH_OPEN, el(3))
    c, _ = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    k = 1 - m
    nn, lb, st, _ = cv2.connectedComponentsWithStats(k, connectivity=4)
    for i in range(1, nn):
        g = lb == i
        if st[i, 4] < 3000 and (q[..., 1][g].mean() > 1):         # the bow and the eyes, not the gap between the legs
            m[g] = 1
    nn, lb, st, _ = cv2.connectedComponentsWithStats(m)
    m = np.uint8(lb == 1 + st[1:, 4].argmax())
    a = np.clip((blur(np.float32(cv2.erode(m, el(1))), 1.1) - .5) * 2 + .5, 0, 1)
    out = edgefill(rgba(L[..., :3], a), 3, 1.4)
    put(n, s, out, contact(out, drop(a, 7, 5, 8, .2), .5, .3, 8), note)


def hem(a, k=.34, tight_=.3):
    """the soft shade a cloth throws just under its hem"""
    return drop(a, 3, 7, 6, k) * drop(a, 1, 2, 1.6, tight_)


def tone_to(C, m, L, m2, kL=1.):
    """median and spread of Lab of C (over m) brought to those of L (over m2)"""
    q, t = lab(C), lab(L[..., :3])
    a, b = np.median(q[m], 0), np.median(t[m2], 0)
    s = np.clip(t[m2][:, 0].std() / max(q[m][:, 0].std(), .1), .7, 1.3) * kL
    q[..., 0] = b[0] + (q[..., 0] - a[0]) * s
    q[..., 1:] += b[1:] - a[1:]
    print('   Lab', a.round(1), '->', b.round(1), 'spread', round(float(s), 2))
    return bgr(q)


def onplate(n, s):
    return np.float32(over(rgba(np.float32(plate(n)), ONE), np.float32(orig(n, s))))[..., :3]


# ------------------------------------------------------------------ mediterranean girl
TG_SPREAD = [(600, 1013), (645, 1001), (700, 993), (760, 985), (830, 966), (900, 953), (960, 956), (1000, 961), (1100, 971), (1200, 984), (1240, 989), (1300, 995), (1296, 1006), (1262, 1019), (1243, 1033), (1236, 1050), (1235, 1100), (1236, 1170), (1234, 1200),
             (1234, 1240), (1228, 1290), (1222, 1340), (1215, 1378), (1200, 1372), (1180, 1355), (1150, 1340), (1110, 1315), (1050, 1298), (1000, 1278), (930, 1268), (850, 1250), (760, 1225), (700, 1208), (640, 1190), (585, 1180), (525, 1150), (540, 1120), (560, 1080), (580, 1042)]


def tg_spread_a():
    return seg(onplate(TG, 'd-bedding'), TG_SPREAD, 3, smooth=1.4) * 1.


def tg_spread1():
    s = 'd-bedspread'
    L, D = np.float32(orig(TG, s)), np.float32(orig(TG, 'd-bedding'))
    a = tg_spread_a()
    m = (a > .98) & (L[..., 3] > 250) & (Yg > 1090)
    C = tone_to(whole(D), m, L, m)
    out = edgefill(rgba(C, a), 2, 1.4)
    put(TG, s, out, hem(a) * 255, 'one whole muslin cloth from the turned edge to the foot: the smeared plane under the pillows is out, and the bedding shows beside the pillows')


def tg_spread3():
    s = 'o3-bedspread'
    L, D = np.float32(orig(TG, s)), np.float32(orig(TG, 'd-bedding'))
    a = tg_spread_a()
    q = lab(L[..., :3])
    m = (a > .98) & (L[..., 3] > 250) & (Yg > 1090) & (q[..., 2] < -8)
    q0 = lab(whole(D))
    md, mt = np.median(q0[m], 0), np.median(q[m], 0)
    o = q0.copy()
    o[..., 0] = np.clip(mt[0] + (q0[..., 0] - md[0]) * .95, 5, 95)
    f = np.clip(o[..., 0] / mt[0], .3, 1) ** .5 * np.clip(1 - (o[..., 0] - mt[0]) / 60, .55, 1)
    o[..., 1], o[..., 2] = mt[1] * f, mt[2] * f
    print('   blue', mt)
    out = edgefill(rgba(bgr(o), a), 2, 1.4)
    put(TG, s, out, hem(a) * 255, 'one whole lake-blue cloth: no beige of the old bedspread round the pillows or in the basket handle, no blurred box by the cushion')


TG_BED = [(452, 1012), (470, 1004), (520, 1001), (560, 1000), (600, 975), (700, 962), (800, 949), (840, 947), (930, 955), (1040, 965), (1145, 974), (1230, 985), (1300, 996), (1297, 1008), (1262, 1020), (1244, 1032), (1237, 1050), (1236, 1200), (1238, 1232), (1237, 1290), (1229, 1340),
          (1218, 1396), (1202, 1392), (1150, 1368), (1100, 1350), (1060, 1336), (1030, 1326), (930, 1298), (840, 1272), (745, 1246), (700, 1235), (640, 1222), (592, 1207), (553, 1190), (566, 1140), (583, 1105), (560, 1102), (500, 1092), (453, 1080)]
TG_HIDE = [[(545, 860), (560, 1030), (585, 1035), (700, 1015), (835, 958), (835, 860)], [(790, 930), (780, 975), (930, 1035), (950, 1055), (1160, 1030), (1150, 940), (1100, 860), (900, 860)],
           [(722, 1290), (745, 1180), (725, 1105), (745, 1095), (830, 1150), (920, 1145), (950, 1090), (990, 1076), (1032, 1085), (1030, 1130), (1016, 1190), (1050, 1300), (1035, 1430), (740, 1430)]]


def tg_linen():
    E = raw(TG, 'o3-bedding')
    hid = np.maximum.reduce([poly(h, 0) for h in TG_HIDE]) > .01
    P = poly(TG_BED, .5)
    a = seg(E, TG_BED, 3, smooth=1.4)
    b = hid | (cv2.dilate(np.uint8(hid), el(14)) > 0)
    a = np.where(b, P, a)
    kn = ~hid & (cv2.erode(np.uint8(a > .98), el(2)) > 0)
    D = np.float32(orig(TG, 'd-bedding'))[..., :3]
    T = [([(850, 1060), (1060, 1060), (1060, 1400), (850, 1400)], 176, 58), ([(700, 1060), (870, 1060), (870, 1400), (700, 1400)], 345, 112), ([(700, 1000), (1060, 1060), (1060, 1200), (700, 1200)], 0, -62), (None, -40, 88), (None, 60, 80), (None, 170, 60)]
    C = clone(E, a, kn, T, D=D, gain=.12, dk=poly(TG_SPREAD, 0) > .5)
    return C, a


def tg_bed3():
    s = 'o3-bedding'
    C, a = tg_linen()
    L = np.float32(orig(TG, s))
    q = lab(C)
    q[..., 1] += .3
    q[..., 2] += 2.
    out = edgefill(rgba(bgr(q), a), 2, 1.4)
    put(TG, s, out, hem(a) * 255, 'cut again from the return: the real folds of the linen everywhere they were drawn, the gaps of the basket and the cushions closed with the folds of the same bed; no smears, no strip by the bed leg')


def stripes(C, li, dk, far, edge, per):
    """two yarns on the drawn folds of a bed: v counts the stripes from the edge of the mattress, over the top to the far side and down the drop"""
    x = np.arange(WD)
    yf, ye, per = (np.interp(x, *q)[None] for q in (far, edge, per))
    t = np.clip((Yg - yf) / np.maximum(ye - yf, 1), 0, None)
    v = np.where(Yg < ye, 26 * (t ** 1.12) - 26, (Yg - ye) / per)
    v = blur(np.float32(v), 1, 5)
    g = lab(C)[..., 0]
    f = blur(g, 3.5) - blur(g, 16)
    v = v + np.clip(f * .035, -.4, .4) * np.clip((Yg - ye + 40) / 60, .3, 1)
    w = np.abs(((v % 1) - .5) * 2)                       # 0 in the middle of a coloured stripe
    dv = np.maximum(np.abs(cv2.Sobel(np.float32(v), cv2.CV_32F, 0, 1, ksize=3)) / 8, 1e-3)
    m = np.clip((.5 - w) / (dv * 3) + .5, 0, 1)          # an edge of about 1.5 px
    m = blur(m, .5)[..., None]
    return C * (li * (1 - m) + dk * m)


def tg_bed2():
    s = 'o2-bedding'
    L = np.float32(orig(TG, s))
    C, a = tg_linen()
    # the two yarns and the cloth under the same light, read off the mattress side
    z = (poly([(455, 1006), (482, 1002), (470, 1040), (456, 1052)], 0) > .5) & (L[..., 3] > 250)
    l_ = lab(L[..., :3])[..., 0]
    md = np.median(l_[z])
    lin = np.median(C[z], 0)
    li, dk = np.median(L[..., :3][z & (l_ > md + 5)], 0) / lin, np.median(L[..., :3][z & (l_ < md - 5)], 0) / lin
    li = np.float32([.97, 1., 1.03]) * li.mean() * 1.04
    dk = np.maximum(dk, .32)
    C = stripes(C, li, dk, ([452, 600, 840, 1145, 1300], [998, 972, 947, 974, 996]), ([452, 580, 700, 850, 1000, 1100, 1236, 1300], [1012, 1040, 1058, 1072, 1092, 1112, 1150, 1170]), ([452, 1236], [13., 17.]))
    out = edgefill(rgba(np.clip(C, 0, 255), a), 1, 1.)
    put(TG, s, out, hem(a) * 255, 'a whole bed in the striped cotton (it was only scraps round the default bedspread, with grey and black patches): the drawn folds of the same bed, the two yarns read off the edit, stripes along the bed')


def tg_bear():
    bear(TG, 'the toy only: no white rim and no piece of the default pillow between the legs')


TG_THROW = [(788, 1058), (830, 1034), (900, 1010), (970, 988), (1045, 968), (1100, 960), (1150, 957), (1175, 960), (1195, 966), (1235, 967), (1262, 976), (1300, 971), (1318, 978), (1331, 986), (1322, 993), (1300, 998), (1262, 1006), (1244, 1020), (1237, 1035), (1236, 1130), (1235, 1240),
            (1229, 1290), (1221, 1340), (1215, 1400), (1120, 1372), (1030, 1352), (900, 1310), (745, 1262), (752, 1180), (768, 1110)]


def tg_spread2():
    s = 'o2-bedspread'
    L = np.float32(orig(TG, s))
    a0 = L[..., 3] / 255
    clean = poly([(797, 1062), (890, 1022), (960, 1033), (1000, 1028), (1080, 990), (1062, 972), (1150, 960), (1240, 970), (1316, 978), (1316, 992), (1262, 1004), (1233, 1036), (1233, 1128), (1204, 1170), (1200, 1400), (1030, 1352), (1036, 1300), (1016, 1200),
                  (1008, 1150), (1026, 1100), (1003, 1078), (935, 1108), (925, 1146), (806, 1150), (772, 1112)], 0) > .5
    kn = clean & (a0 > .98)
    t1, t2 = (152, 50), (330, 112)
    T = [([(872, 1060), (1050, 1060), (1050, 1400), (872, 1400)], *t1), ([(700, 1060), (884, 1060), (884, 1400), (700, 1400)], *t2), ([(1190, 1100), (1240, 1100), (1240, 1400), (1190, 1400)], -46, -14),
         ([(1190, 1100), (1240, 1100), (1240, 1400), (1190, 1400)], -92, -28), (None, -10, 52), (None, 70, 40), (None, -60, 60)]
    a = ragged(poly(TG_THROW, .5), 1255, 10)
    C = clone(np.float32(L[..., :3]), a, kn & (Yg < 1318 + (Xg - 1036) * .38), T, sig=30)
    out = edgefill(rgba(C, a), 2, 1.4)
    put(TG, s, out, hem(a) * 255, 'one whole throw: the bite of the default basket handle, the grey slab and the scraps by the bed leg are out, and the fringe goes on along the whole hem')


TG_PIL = [[(520, 867), (540, 870), (570, 874), (600, 875), (640, 876), (670, 866), (690, 851), (700, 849), (709, 860), (735, 915), (750, 945), (763, 974), (772, 980), (720, 985), (680, 991), (640, 1000), (612, 1012), (598, 1020), (588, 1030), (580, 1024), (572, 1005), (562, 975), (548, 935),
           (535, 900), (524, 878)],
          [(710, 840), (735, 846), (780, 850), (808, 851), (835, 841), (848, 831), (858, 828), (868, 838), (880, 862), (895, 893), (910, 925), (924, 947), (900, 953), (860, 959), (830, 967), (800, 976), (778, 980), (763, 976), (750, 945), (735, 905), (720, 868)]]
TB_PIL = [[(434, 816), (445, 813), (500, 815), (560, 809), (600, 804), (640, 799), (660, 791), (676, 788), (690, 808), (705, 838), (722, 866), (737, 890), (752, 918), (720, 926), (690, 935), (655, 945), (630, 953), (610, 963), (590, 972), (565, 978), (549, 984), (535, 978), (525, 965),
           (505, 935), (480, 900), (460, 865), (445, 838)],
          [(682, 791), (700, 789), (760, 790), (815, 787), (845, 796), (858, 799), (872, 815), (890, 840), (905, 865), (918, 887), (880, 898), (840, 905), (800, 912), (752, 919), (740, 893), (725, 868), (708, 840), (694, 812)]]


def two_pillows(n, s, PP, k, ref='d-pillowcase', one=False):
    """the pair only: no headboard, no wall and no strip of the default bedding in the layer"""
    L, D = np.float32(orig(n, s)), onplate(n, ref)
    a = np.maximum(*(np.minimum(seg(D, P, 3, smooth=1.3), poly(P, 1.2, 1) * 1.6 + poly(P, .4)) for P in PP))
    a = np.minimum(a, 1)
    out = edgefill(rgba(L[..., :3], a), 2, 1.4)
    if one:                                    # the recolour stopped short of the lower edge: one dye
        q = lab(out[..., :3])
        t = np.median(q[a > .98], 0)
        f = np.clip(q[..., :1] / t[0], .3, 1.2) ** .5
        q[..., 1:] = t[1:] * f + (q[..., 1:] - t[1:] * f) * .15
        out = np.dstack([bgr(q), out[..., 3]])
    S = drop(a, 6, 4, 6, k) * drop(a, 1, 2, 2, .22)
    put(n, s, out, S * 255, 'cut again to the two pillows: the strip of the default bedding under them, the headboard and the wall scraps are out; one soft shade')


def tg_pillows():
    for s in ('d-pillowcase', 'o3-pillowcase'):
        two_pillows(TG, s, TG_PIL, .34)


def tb_pillows():
    for s in ('d-pillowcase', 'o3-pillowcase'):
        two_pillows(TB, s, TB_PIL, .34)


def stand(n, s, C, a, note, tight_=.55):
    """a basket on the floor: its own shade to the right and the dark line under it"""
    out = edgefill(rgba(C, a), 2, 1.4)
    ys = np.nonzero((a > .5).any(1))[0]
    y1 = ys[-1]
    foot = a * np.clip((Yg - (y1 - 60)) / 30, 0, 1)
    S = drop(foot, 14, 4, 10, .42, 6) * drop(foot, 4, 3, 3, .3)
    put(n, s, out, contact(out, S, tight_, .3, 7), note)


def tg_basket3():
    s = 'o3-toy-basket'
    L = np.float32(orig(TG, s))
    P = [(735, 1290), (737, 1274), (746, 1260), (765, 1249), (790, 1242), (820, 1239), (870, 1239), (940, 1244), (990, 1252), (1015, 1260), (1029, 1270), (1035, 1284), (1036, 1350), (1036, 1425), (1031, 1448), (1019, 1465), (1000, 1477), (970, 1484), (920, 1483), (850, 1476), (790, 1465),
         (755, 1454), (741, 1440), (736, 1420), (735, 1350)]
    a = poly(spl(P, 5), .5) * (1 - poly([(760, 1259), (786, 1250), (788, 1256), (785, 1262), (763, 1272)], .5))
    C = whole(L)
    q = lab(C)
    w = np.clip((blur(q[..., 2], 1.2) - 13) / 6, 0, 1) * np.float32(Yg < 1390)
    m = (w > .95) & (L[..., 3] > 250) & (q[..., 0] > 45)
    b0 = np.median(q[m], 0)
    q[..., 1] = q[..., 1] * (1 - w) + (q[..., 1] * .5 + 5.2) * w
    q[..., 2] = q[..., 2] * (1 - w) + q[..., 2] * (19 / b0[2]) * w
    q[..., 0] = q[..., 0] - 2.5 * w
    print('   rim', b0.round(1), '->', np.median(q[m], 0).round(1))
    stand(TG, s, bgr(q), a, 'the rim in the pinkish brown of the SKU (b 19, was 32), the light rim round the base is out, the floor shows through the handle, contact shade under the basket')


TG_B2 = [[(740, 1150), (750, 1126), (775, 1109), (820, 1097), (880, 1090), (940, 1091), (990, 1101), (1015, 1115), (1027, 1135), (1028, 1200), (1025, 1280), (1020, 1350), (1015, 1400), (1005, 1424), (985, 1444), (955, 1458), (920, 1466), (880, 1468), (840, 1463), (805, 1451), (780, 1432),
          (764, 1408), (757, 1380), (750, 1320), (745, 1250), (740, 1190)],
         [(734, 1074), (742, 1079), (745, 1092), (741, 1110), (738, 1135), (741, 1160), (743, 1185), (736, 1187), (730, 1165), (724, 1140), (722, 1120), (724, 1095), (728, 1080)],
         [(1027, 1067), (1036, 1072), (1042, 1090), (1043, 1120), (1040, 1150), (1036, 1180), (1028, 1185), (1026, 1170), (1033, 1140), (1033, 1110), (1030, 1092), (1027, 1082), (1022, 1095), (1019, 1113), (1013, 1112), (1014, 1095), (1018, 1072)]]


def tg_basket2():
    s = 'o2-toy-basket'
    L = np.float32(orig(TG, s))
    a = np.maximum.reduce([poly(spl(P, 4), .5) for P in TG_B2])
    kn = (cv2.erode(np.uint8(L[..., 3] > 250), el(2)) > 0) & (poly(TG_B2[0], 0) > .5)
    b = poly(TG_B2[0], .5)
    C = clone(np.float32(L[..., :3]), b, kn, [(None, 0, -48), (None, 60, -44), (None, 0, -96)])
    w = np.float32(b > .02)[..., None]
    stand(TG, s, C * w + whole(L) * (1 - w), a, 'found with the other options: the scraps of the default basket and of the floor are out, the bitten base is whole, contact shade')


def tb_basket3():
    s = 'o3-toy-basket'
    L = np.float32(orig(TB, s))
    P = [(749, 1165), (752, 1200), (757, 1255), (763, 1320), (768, 1370), (772, 1402), (781, 1424), (797, 1440), (822, 1451), (860, 1458), (900, 1460), (940, 1456), (965, 1447), (984, 1432), (995, 1410), (999, 1380), (1004, 1330), (1011, 1265), (1017, 1205), (1020, 1165)]
    b = poly(P, .5)
    a = np.where(Yg < 1188, L[..., 3] / 255, b)
    stand(TB, s, whole(L), a, 'one straight side from the rim to the base: the step at half height is out, and the light rim at the base; contact shade')


TB_B2 = [([(748, 1160), (760, 1150), (790, 1139), (840, 1130), (900, 1126), (960, 1128), (1000, 1134), (1020, 1146), (1028, 1160), (1027, 1250), (1024, 1340), (1020, 1400), (1010, 1428), (990, 1445), (950, 1459), (890, 1464), (830, 1457), (790, 1444), (765, 1424), (755, 1400), (750, 1320), (747, 1240),
           (746, 1190)], None),
         ([(741, 1165), (740, 1140), (744, 1122), (753, 1112), (766, 1110), (780, 1118), (790, 1135), (797, 1160), (803, 1185), (808, 1225), (795, 1225), (790, 1195), (770, 1180), (748, 1180)], [(752, 1160), (749, 1145), (752, 1129), (760, 1121), (771, 1129), (781, 1155), (786, 1180), (765, 1178)]),
         ([(964, 1142), (968, 1110), (978, 1088), (993, 1078), (1008, 1080), (1020, 1095), (1026, 1120), (1027, 1155), (995, 1150)], [(975, 1139), (977, 1115), (985, 1096), (994, 1087), (1007, 1093), (1017, 1118), (1019, 1148), (995, 1142)])]


def tb_basket2():
    s = 'o2-toy-basket'
    L = np.float32(orig(TB, s))
    b = poly(spl(TB_B2[0][0], 4), .5)
    a = b
    for P, h in TB_B2[1:]:
        q = poly(spl(P, 4), .5)
        a = np.maximum(a, q * (1 - poly(spl(h, 4), .5)))
    stand(TB, s, L[..., :3], a, 'found with the other options: the scraps of the default bedspread in and round the handles are out; contact shade')


def tb_bear():
    bear(TB, 'the toy only: the green rim of the default pillows and the piece of sheet are out')


def tb_cushion1(s='d-cushions'):
    L = np.float32(orig(TB, s))
    q = lab(blur(L[..., :3], .5))
    m = np.uint8((L[..., 3] > 128) & (q[..., 1] > 13))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, el(3))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m)
    m = np.uint8(lb == 1 + st[1:, 4].argmax())
    a = np.clip((blur(np.float32(m), .8) - .5) * 1.8 + .5, 0, 1)
    out = edgefill(rgba(L[..., :3], a), 1, 1.)
    put(TB, s, out, drop(a, 5, 6, 6, .3) * drop(a, 1, 3, 2.2, .35) * 255, 'the cushion only: the strip of striped sheet and the beige rim are out; one soft shade')


def tb_cushion2():
    tb_cushion1('o2-cushions')


def ragged(a, y0, amp=8, seed=2, w=1.1):
    """a fringe along the lower edge: threads of uneven length"""
    r = np.random.default_rng(seed).random(WD).astype(np.float32)
    r = cv2.GaussianBlur(r[None], (0, 0), w)
    r = np.clip((r - r.mean()) / r.std() * .3 + .5, 0, 1) * amp
    m = cv2.remap(np.float32(a), Xg, np.float32(Yg + np.where(Yg > y0, r, 0)), cv2.INTER_LINEAR)
    return m


TB_SPREAD = [(730, 1231), (728, 1215), (733, 1170), (742, 1110), (750, 1060), (765, 1020), (782, 1000), (810, 984), (850, 972), (900, 957), (960, 944), (1050, 929), (1100, 915), (1150, 904), (1200, 905), (1260, 913), (1322, 923), (1390, 932), (1430, 938), (1482, 944), (1440, 954), (1400, 963), (1360, 973), (1330, 982), (1290, 994), (1256, 1008),
             (1241, 1030), (1236, 1070), (1235, 1120), (1237, 1150), (1240, 1180), (1240, 1240), (1239, 1300), (1240, 1352), (1225, 1354), (1180, 1343), (1140, 1331), (1108, 1315), (1080, 1300), (1040, 1290), (1000, 1284), (960, 1277), (930, 1268), (890, 1255), (850, 1243), (800, 1241),
             (760, 1235)]
TB_BED = [(456, 1000), (462, 985), (480, 975), (520, 970), (600, 950), (700, 925), (760, 905), (800, 893), (900, 884), (980, 882), (1040, 888), (1100, 901), (1200, 908), (1300, 921), (1390, 933), (1430, 939), (1478, 944), (1440, 953), (1400, 962), (1360, 972), (1330, 981), (1290, 993), (1256, 1008), (1241, 1030), (1236, 1070), (1235, 1130),
          (1235, 1300), (1100, 1285), (1050, 1268), (900, 1246), (740, 1229), (700, 1218), (642, 1223), (620, 1208), (559, 1191), (566, 1150), (572, 1122), (500, 1108), (466, 1092), (457, 1060)]


def tb_spread_a(E, thr=3):
    a = seg(E, TB_SPREAD, thr, smooth=1.3)
    return a


def tb_spread1():
    s = 'd-bedspread'
    L = np.float32(orig(TB, s))
    a = tb_spread_a(onplate(TB, s))
    q = lab(blur(L[..., :3], 2))
    ok = (L[..., 3] > 250) & (cv2.erode(np.uint8(L[..., 3] > 250), el(3)) > 0) & (a > .02)
    C = clone(L[..., :3], a, ok, [(None, 0, 22), (None, 26, 0), (None, -26, 0)])
    out = edgefill(rgba(C, a), 2, 1.4)
    put(TB, s, out, hem(a) * 255, 'cut again to the cloth: the torn plaster of the bed and the scraps of the striped sheet are out; a soft shade under the hem')


def tb_spread3():
    s = 'o3-bedspread'
    L = np.float32(orig(TB, s))
    a = tb_spread_a(onplate(TB, 'd-bedspread'))
    q = lab(blur(L[..., :3], 2))
    ok = (cv2.erode(np.uint8(L[..., 3] > 250), el(3)) > 0) & (q[..., 2] < -4) & (poly([(760, 890), (1080, 890), (1080, 936), (900, 975), (800, 1000)], 0) < .5)
    C = clone(L[..., :3], a, ok, [(None, 0, 30), (None, 0, 60), (None, 26, 0), (None, -26, 0)])
    q = lab(C)
    m = ok & (a > .98)
    t = np.median(q[m], 0)
    q[..., 1:] = t[1:] * (np.clip(q[..., :1] / t[0], .35, 1) ** .5 * np.clip(1 - (q[..., :1] - t[0]) / 60, .55, 1))        # one blue
    out = edgefill(rgba(bgr(q), a), 2, 1.4)
    put(TB, s, out, hem(a) * 255, 'the torn plaster on the side of the bed came from the shade: it is one soft shade now; no beige by the cushion or in the basket handles')


TB_FR = [(1036, 1288), (1060, 1294), (1078, 1298), (1098, 1303), (1110, 1316), (1128, 1318), (1160, 1326), (1185, 1338), (1205, 1348), (1230, 1355), (1250, 1356), (1244, 1330), (1239, 1300)]


def tb_spread2():
    s = 'o2-bedspread'
    L = np.float32(orig(TB, s))
    a0 = L[..., 3] / 255
    P = [(735, 1228), (733, 1180), (742, 1115), (751, 1062), (765, 1028), (785, 1006), (815, 991), (860, 978), (910, 966), (960, 954), (1040, 936), (1110, 916), (1190, 904), (1235, 914), (1280, 909), (1310, 921), (1390, 932), (1482, 943), (1440, 953), (1400, 962), (1360, 973), (1330, 982), (1290, 994), (1256, 1009), (1241, 1032),
         (1236, 1070), (1235, 1130), (1236, 1200), (1238, 1260)] + TB_FR[::-1] + [(960, 1276), (880, 1256), (800, 1240)]
    P = P[:P.index((1238, 1260)) + 1] + [(1239, 1300), (1244, 1330), (1250, 1356), (1230, 1356), (1205, 1350), (1185, 1340), (1160, 1329), (1128, 1320), (1108, 1316), (1078, 1301), (1036, 1292), (960, 1275), (880, 1256), (800, 1241), (735, 1229)]
    a = ragged(poly(P, .5), 1215, 9)
    clean = poly([(765, 1040), (800, 1002), (860, 982), (920, 978), (1010, 958), (1060, 950), (1115, 944), (1118, 920), (1190, 908), (1235, 918), (1280, 913), (1385, 935), (1476, 943), (1440, 950), (1385, 964), (1290, 990), (1246, 1014), (1231, 1060), (1230, 1140), (1222, 1190), (1236, 1260), (1236, 1300), (1190, 1325),
                  (1130, 1300), (1115, 1310), (1100, 1285), (1050, 1284), (1034, 1250), (1062, 1215), (1062, 1200), (1022, 1198), (1010, 1140), (1024, 1090), (1012, 1060), (985, 1058), (950, 1082), (934, 1124), (805, 1130), (758, 1092)], 0) > .5
    kn = clean & (a0 > .98)
    t1, t2 = (150, 40), (302, 75)
    T = [([(888, 1040), (1070, 1040), (1070, 1400), (888, 1400)], *t1), ([(700, 1040), (900, 1040), (900, 1400), (700, 1400)], *t2), (None, 12, -34), (None, -30, -8), (None, 0, 44), (None, 60, 30), (None, 90, 60)]
    C = clone(L[..., :3], a, kn, T, sig=26)
    out = edgefill(rgba(C, a), 1, 1.2)
    put(TB, s, out, hem(a) * 255, 'found with the other options: one whole throw, the bite and the rim of the default basket handle, the white rim and the torn plaster are out, the fringe goes on along the whole hem')


def tb_bed3():
    s = 'o3-bedding'
    E = raw(TB, s)
    hid = np.maximum.reduce([poly(h, 0) for h in ([(490, 860), (520, 972), (560, 990), (640, 985), (660, 962), (762, 922), (770, 860)], [(748, 922), (800, 942), (850, 966), (900, 975), (960, 966), (1125, 940), (1110, 915), (1040, 888), (960, 860), (850, 860)],
                                                  [(735, 1228), (740, 1100), (752, 1050), (775, 1008), (830, 976), (900, 960), (1120, 902), (1400, 900), (1400, 1500), (730, 1500)])]) > .01
    a = poly(TB_BED, .5)
    g = seg(E, TB_BED, 2.5, smooth=1.4)
    a = np.where(cv2.dilate(np.uint8(hid), el(12)) > 0, a, g)
    kn = ~hid & (cv2.erode(np.uint8(a > .98), el(2)) > 0)
    C = clone(E, a, kn, [([(700, 880), (900, 880), (900, 1000), (700, 1000)], -110, 60), (None, -60, 70), (None, -130, 60), (None, -230, 90), (None, -330, 60)], sig=30)
    q = lab(C)
    m = kn & (Yg > 1000)
    print('   linen', np.median(q[m], 0).round(1))
    q[..., 1] += .4
    q[..., 2] += 2.6
    out = edgefill(rgba(bgr(q), a), 2, 1.4)
    put(TB, s, out, hem(a) * 255, 'cut again from the return: the real turned linen and its folds, the cloth goes on round the toy and the cushion without white smears or see-through lines')


def tb_bed2():
    s = 'o2-bedding'
    L = np.float32(orig(TB, s))
    P = [(448, 1010), (452, 990), (475, 976), (520, 970), (600, 950), (700, 925), (760, 905)] + TB_BED[7:-10] + [(740, 1227), (700, 1216), (655, 1206), (640, 1200), (560, 1187), (525, 1173), (521, 1162), (537, 1117), (500, 1108), (455, 1096), (449, 1060)]
    a = poly(P, .5, 1)
    q = lab(blur(L[..., :3], 1))
    kn = (cv2.erode(np.uint8(L[..., 3] > 250), el(5)) > 0) & (q[..., 0] < 88) & (q[..., 0] > 30) & (Yg < 1212) & (Xg < 860)
    kn &= ~((Xg > 640) & (Xg < 860) & (Yg < 985) & (q[..., 0] > 84))
    C = clone(L[..., :3], a, kn, [([(690, 880), (1000, 880), (1000, 1010), (690, 1010)], -130, 90), ([(440, 940), (700, 900), (700, 1010), (440, 1010)], 0, 44), (None, -100, 60), (None, -230, 90), (None, -330, 60)], sig=26)
    out = edgefill(rgba(C, a), 2, 1.4)
    put(TB, s, out, hem(a) * 255, 'found with the other options: a whole bed in the dune muslin, no burnt white edge round the toy, no pieces of floor and bed wall')


TB_BED1 = [(449, 1060), (450, 1005), (462, 987), (490, 976), (520, 968), (505, 958), (497, 948), (530, 930), (600, 903), (680, 882), (750, 874), (800, 875), (850, 882), (880, 890), (930, 884), (980, 881), (1040, 887), (1092, 900), (1100, 906), (1200, 916), (1265, 922), (1300, 924), (1340, 930),
           (1340, 986), (1290, 996), (1256, 1009), (1242, 1030), (1236, 1070), (1235, 1150), (1234, 1190), (1233, 1250), (1230, 1274), (1222, 1279), (1190, 1272), (1150, 1256), (1130, 1252), (1110, 1245), (1000, 1222), (880, 1196), (780, 1172), (700, 1156), (640, 1138), (630, 1128),
           (560, 1112), (500, 1104), (462, 1096)]


def tb_bed1():
    s = 'd-bedding'
    L = np.float32(orig(TB, s))
    a = seg(onplate(TB, s), TB_BED1, 3, smooth=1.3)
    kn = cv2.erode(np.uint8(L[..., 3] > 250), el(3)) > 0
    C = clone(L[..., :3], a, kn, [(None, -90, 2), (None, 90, 2), (None, 0, 44)])
    out = edgefill(rgba(C, a), 1, 1.2)
    put(TB, s, out, hem(a) * 255, 'the striped bed only: the torn pieces of bed wall and floor are out, the hole at the far corner is closed')


TG_CUSH = [[(799, 971), (820, 953), (850, 939), (880, 928), (910, 919), (930, 915), (945, 960), (953, 1000), (952, 1022), (935, 1027), (905, 1023), (870, 1008), (830, 992), (806, 981)],
           [(905, 863), (920, 864), (960, 864), (1000, 861), (1050, 851), (1085, 839), (1104, 835), (1112, 838), (1111, 870), (1116, 910), (1125, 950), (1134, 985), (1148, 1010), (1153, 1021), (1130, 1025), (1080, 1029), (1020, 1038), (975, 1046), (953, 1047), (946, 1044), (953, 1022), (950, 985),
            (944, 950), (931, 917), (917, 888)]]


def tg_cushion1():
    s = 'd-cushions'
    L = np.float32(orig(TG, s))
    E = onplate(TG, s)
    a = np.maximum(*(np.minimum(seg(E, P, 2, smooth=1.1), blur(cv2.dilate(poly(P, .3), el(1)), .5)) for P in TG_CUSH))
    put(TG, s, edgefill(rgba(L[..., :3], a), 1, 1.1), drop(a, 7, 6, 7, .3) * drop(a, 1, 3, 2.4, .32) * 255, 'found with the other options: the scraps of the default bedspread round the two cushions are out, so they go with every bedspread; one soft shade')


def tb_shelf2():
    s = 'o2-bookshelf'
    L, S0 = np.float32(orig(TB, s)), np.float32(orig(TB, s, 'shadow')) / 255
    P = [[(1122, 345), (1130, 336.5), (1138, 335), (1141, 341), (1141, 360.5), (1330, 363), (1330.5, 341), (1335, 339), (1340, 341), (1340, 434.5), (1122, 431)], [(1350, 341), (1354, 339), (1359, 341), (1360, 364.5), (1548.5, 367), (1549, 345), (1555, 343), (1562, 346), (1567, 353), (1567, 438.5), (1350, 435)]]
    a = np.maximum(*(poly(q, .5) for q in P))
    S = drop(a, 20, 26, 13, .38) * drop(a, 7, 9, 5, .22)
    put(TB, s, edgefill(rgba(L[..., :3], a), 1, 1.3), S * 255, 'the shelves only, and one soft shade on the wall (it was torn into patches under and beside the right one)')


# ------------------------------------------------------------------ mediterranean bath and hall
def b1_bin():
    s = 'o2-bin'
    L = np.float32(orig(B1, s))
    P = [(2060, 1190), (2240, 1190), (2235, 1300), (2204, 1345), (2198.5, 1368), (2192, 1381), (2181, 1389.5), (2166, 1395.5), (2151, 1398), (2134, 1396.5), (2116, 1390.5), (2105, 1382), (2099, 1370), (2080, 1300)]
    a = np.minimum(L[..., 3] / 255, poly(P, .5))
    stand(B1, s, L[..., :3], a, 'the light crescent of the studio floor by the base is out; contact shade')


def pumps(n, x0, y0, step, hw):
    s = 'o3-shower-dispensers'
    L = np.float32(orig(n, s))
    q = lab(L[..., :3])
    B = [(0, 4), (3, .8), (18, -1.6), (43, -1.6), (58, .8), (61, 4), (61.2, 45), (60.4, 69), (57, 76.5), (47, 81.3), (30.5, 83), (14, 81.3), (4, 76.5), (.8, 69), (-.2, 45)]
    a = np.zeros((H, WD), np.float32)
    for i in range(3):
        d = -1 if i == 2 else 0
        a = np.maximum(a, poly([(x0 + step * i + x * hw / 61, y0 + d + y) for x, y in B], .5))
    top = (Yg < y0 + 3) & (L[..., 3] > 8)
    m = np.clip((62 - q[..., 0]) / 22, 0, 1) * np.minimum(L[..., 3] / 160, 1) * top          # the black pump against its light rim
    xl = np.min([np.where(Xg < x0 + step * i - 2, 1e4, Xg - x0 - step * i) for i in range(3)], 0)
    m = m * np.where(Yg > y0 - 11, np.float32((xl > 14) & (xl < 49)), 1)
    k = cv2.dilate(np.uint8(m > .5), el(1))
    m = blur(m * k, .35)
    pu = edgefill(rgba(L[..., :3], m), 1, .8)
    C = np.where((m > a)[..., None], pu[..., :3], whole(L, 2))
    dark = top & (q[..., 0] < 45)
    C = np.where(dark[..., None], L[..., :3], C)
    al = np.maximum(a, m)
    out = np.dstack([C, al * 255])
    S = drop(a, 7, 3, 6, .3, 3)
    S = np.where(Yg < y0 + 55, 1 - (1 - S) * .5, S)
    put(n, s, out, contact(out, S, .5, .28, 6), 'the pink-white rim round the pumps and at the feet of the bottles is out; round feet with a contact shade')


def b1_pumps():
    pumps(B1, 2022, 804.5, 65, 61)


def b2_pumps():
    pumps(B2, 440, 761, 67, 61.5)


def b2_vase():
    s = 'o3-vanity-vase'
    L = np.float32(orig(B2, s))
    al = L[..., 3] / 255
    cx = 2165.5
    w0 = np.array([al[y].sum() / 2 if al[y].sum() > 4 else np.nan for y in range(H)], np.float32)
    w0 = np.interp(np.arange(H), np.nonzero(~np.isnan(w0))[0], w0[~np.isnan(w0)])
    ys = [863.5, 902, 905, 907.5, 910, 913.5, 921, 927, 933, 942.5, 948.7, 953, 955.4]
    hw = [11.3, 11.4, 13, 15.6, 18.4, 21.7, 26.5, 29, 31, 33.2, 33.4, 31, 24.]
    y = np.arange(H, dtype=np.float32)
    w1 = np.interp(y, ys, hw)
    w1 = np.where(y < 899, w0, cv2.GaussianBlur(np.float32(w1)[:, None], (1, 5), 0).ravel())
    k = np.where(w1 > 1, (w0 - 1.2) / w1, 1)
    mx = np.float32(cx + (Xg - cx) * k[:, None])
    C = cv2.remap(whole(L, 1), mx, Yg, cv2.INTER_CUBIC)
    P = [(cx + b, a) for a, b in zip(ys, hw)] + [(cx - b, a) for a, b in list(zip(ys, hw))[::-1]]
    a = np.where(Yg < 899, al, poly(P, .5))
    # the clay runs a little way down the shoulder, as in the photo
    out = edgefill(rgba(np.clip(C, 0, 255), a), 1, .9)
    S0 = np.float32(orig(B2, s, 'shadow')) / 255
    put(B2, s, out, contact(out, S0, .5, .25, 6), 'the shoulder of the SKU photo: a round bell that flows into the neck, no lip with two points; same height and width')


HT_THROW = [(1307, 1233), (1315, 1226), (1345, 1216), (1400, 1209), (1500, 1202), (1550, 1192), (1600, 1185), (1640, 1186), (1690, 1194), (1760, 1197), (1850, 1198), (1900, 1195), (1945, 1193), (1985, 1198), (2005, 1205), (2020, 1222), (2040, 1237), (2075, 1252), (2105, 1265), (2111, 1274),
            (2105, 1280), (2060, 1284), (2000, 1284), (1960, 1282), (1900, 1277), (1860, 1286), (1840, 1296), (1800, 1335), (1750, 1380), (1700, 1422), (1650, 1465), (1600, 1503), (1588, 1513), (1582, 1508), (1550, 1455), (1510, 1400), (1480, 1345), (1455, 1300), (1440, 1291), (1400, 1281),
            (1360, 1266), (1335, 1252), (1318, 1251), (1308, 1242)]


def ht_throw3(s='o3-bench-throw'):
    L = np.float32(orig(HT, s))
    a = seg(onplate(HT, 'o2-bench-throw'), HT_THROW, 3, smooth=1.3)
    out = edgefill(rgba(L[..., :3], a), 2, 1.4)
    S = drop(a, 14, 10, 12, .34) * drop(a, 2, 3, 2.5, .3)
    put(HT, s, out, S * 255, 'the throw only: the bluish pieces of bench and wall and the brown patch on the wall are out; one soft shade')


def ht_throw2():
    ht_throw3('o2-bench-throw')


# ------------------------------------------------------------------ boho girl and boy
BG_P2 = [[(456, 822), (470, 825), (530, 826), (600, 825), (650, 818), (690, 804), (712, 793), (722, 790), (727, 798), (740, 830), (755, 870), (772, 910), (785, 935), (796, 947), (750, 952), (700, 964), (650, 981), (620, 993), (590, 997), (560, 1005), (540, 1018), (531, 1022), (522, 1010), (518, 985),
          (505, 950), (490, 905), (478, 870), (465, 840)],
         [(729, 799), (790, 803), (850, 797), (900, 784), (912, 779), (922, 790), (935, 830), (950, 865), (977, 895), (950, 898), (900, 906), (850, 923), (818, 940), (792, 947), (780, 925), (765, 890), (750, 850), (738, 820)]]
BG_P3 = [[(455, 826), (475, 828), (540, 829), (600, 826), (650, 820), (690, 804), (715, 792), (726, 797), (735, 825), (750, 870), (770, 915), (787, 940), (750, 951), (700, 966), (640, 985), (600, 995), (560, 1004), (527, 1017), (522, 1010), (515, 985), (500, 945), (485, 900), (470, 860), (458, 835)],
         [(730, 799), (790, 804), (850, 800), (890, 786), (915, 782), (928, 792), (945, 830), (960, 865), (986, 911), (940, 914), (880, 924), (830, 934), (788, 941), (772, 915), (755, 880), (740, 840)]]
BB_P = [[(452, 838), (480, 837), (540, 836), (600, 830), (640, 822), (664, 818), (674, 822), (686, 845), (705, 875), (725, 905), (739, 922), (700, 934), (650, 949), (620, 968), (595, 983), (560, 992), (535, 999), (522, 994), (505, 965), (485, 920), (465, 870)],
        [(680, 816), (740, 817), (800, 812), (845, 804), (856, 808), (875, 830), (895, 860), (908, 884), (880, 887), (850, 893), (800, 904), (742, 921), (735, 905), (715, 870), (695, 840)]]


def bg_pillows():
    two_pillows(BG, 'o2-pillowcase', BG_P2, .3, 'o2-pillowcase')
    two_pillows(BG, 'o3-pillowcase', BG_P3, .3, one=True)
    two_pillows(BG, 'd-pillowcase', BG_P3, .3)


def bb_pillows():
    for s in ('d-pillowcase', 'o2-pillowcase', 'o3-pillowcase'):
        two_pillows(BB, s, BB_P, .3, s, one=s[0] == 'o')


BG_BED = [(447, 1030), (450, 1010), (458, 1000), (480, 988), (560, 985), (600, 968), (700, 940), (800, 925), (900, 912), (1000, 903), (1060, 903), (1100, 912), (1147, 929), (1200, 936), (1260, 945), (1310, 949), (1362, 956), (1430, 963), (1400, 972), (1360, 983), (1340, 990), (1320, 1003), (1290, 1014), (1283, 1014), (1279, 1004), (1262, 1000), (1240, 1001), (1225, 1010),
          (1224, 1100), (1224, 1250), (1222, 1330), (1212, 1338), (1100, 1308), (1000, 1286), (930, 1274), (860, 1266), (750, 1252), (700, 1247), (642, 1236), (632, 1240), (600, 1225), (575, 1208), (528, 1203), (535, 1180), (550, 1140), (553, 1119), (500, 1105), (450, 1096), (448, 1060)]
BG_HID = [[(440, 800), (512, 1000), (530, 1026), (640, 1004), (800, 958), (980, 912), (980, 780)], [(803, 940), (815, 966), (870, 992), (930, 1016), (985, 1018), (1100, 992), (1180, 986), (1178, 966), (1130, 935), (1050, 902), (950, 888), (850, 905)],
          [(842, 1278), (850, 1230), (870, 1140), (890, 1070), (920, 1026), (980, 1000), (1060, 990), (1140, 968), (1240, 940), (1400, 920), (1400, 1100), (1236, 1100), (1232, 1240), (1222, 1330), (1205, 1360), (1140, 1348), (1100, 1330), (1000, 1306), (950, 1296), (880, 1290)]]
BB_BED = [(449, 1035), (450, 1010), (460, 998), (490, 990), (560, 985), (600, 960), (700, 925), (800, 902), (900, 886), (1000, 890), (1060, 904), (1130, 918), (1180, 920), (1240, 931), (1300, 940), (1362, 946), (1400, 958), (1300, 979), (1250, 991), (1232, 995), (1230, 1100), (1230, 1230), (1229, 1312),
          (1190, 1310), (1000, 1272), (800, 1234), (690, 1208), (650, 1201), (600, 1195), (555, 1178), (530, 1165), (524, 1152), (540, 1120), (538, 1112), (500, 1105), (452, 1097)]
BB_HID = [[(440, 800), (505, 985), (535, 1006), (600, 1000), (690, 948), (750, 930), (920, 895), (880, 800)], [(803, 930), (810, 950), (870, 966), (930, 1004), (965, 990), (1100, 975), (1200, 958), (1180, 925), (1080, 880), (950, 865), (840, 880)],
          [(680, 1275), (685, 1200), (697, 1110), (725, 1040), (765, 990), (830, 958), (880, 948), (1000, 940), (1130, 910), (1400, 910), (1400, 1100), (1236, 1100), (1230, 1125), (1205, 1200), (1205, 1360), (680, 1360)]]


def linen(n, PB, PH, T, warm, D=None, gain=0., dk=None):
    """the bed in linen from the return: the drawn cloth where it was in sight, the same cloth carried on under pillows, cushion and throw"""
    E = raw(n, 'o3-bedding')
    hid = np.maximum.reduce([poly(h, 0) for h in PH]) > .01
    P = poly(PB, .5)
    a = np.where(cv2.dilate(np.uint8(hid), el(12)) > 0, P, np.minimum(seg(E, PB, 2.5, smooth=1.4), blur(cv2.dilate(P, el(2)), .6)))
    kn = ~hid & (cv2.erode(np.uint8(a > .98), el(2)) > 0)
    C = clone(E, a, kn, T, sig=30, D=D, gain=gain, dk=dk)
    q = lab(C)
    m = kn & (Yg > 990)
    b = np.median(q[m], 0)
    q[..., 1] += warm[0] - b[1]
    q[..., 2] += warm[1] - b[2]
    print('   linen', b.round(1), '->', warm)
    return bgr(q), a


BG_T = [([(840, 1000), (1000, 1000), (1000, 1420), (840, 1420)], -160, -46), ([(990, 1000), (1120, 1000), (1120, 1420), (990, 1420)], -310, -88), ([(1110, 1000), (1240, 1000), (1240, 1420), (1110, 1420)], -420, -122),
        ([(780, 890), (1200, 890), (1200, 1030), (780, 1030)], -40, 90), (None, -150, 90), (None, -260, 60), (None, 60, 50), (None, -400, 0)]


def bg_bed3():
    s = 'o3-bedding'
    C, a = linen(BG, BG_BED, BG_HID, BG_T, (3., 10.8))
    put(BG, s, edgefill(rgba(C, a), 2, 1.4), hem(a) * 255, 'cut again from the return: the real folds of the linen, one straight hem over the rail instead of the ragged purple strip, the warm natural of the SKU')


def bb_bed3():
    s = 'o3-bedding'
    C, a = linen(BB, BB_BED, BB_HID, [([(690, 880), (900, 880), (900, 1010), (690, 1010)], -110, 60), (None, -60, 70), (None, -130, 60), (None, -230, 90), (None, -330, 60), (None, -480, 20)], (2.6, 11.5))
    put(BB, s, edgefill(rgba(C, a), 2, 1.4), hem(a) * 255, 'cut again from the return: the sheet, the turned linen and the bed between the pillows and the throw are whole; no strip of wood, no dark tears')


def bg_bed2():
    s = 'o2-bedding'
    L = np.float32(orig(BG, s))
    C, a = linen(BG, BG_BED, BG_HID, BG_T, (3., 10.8))
    z = (poly([(600, 1050), (690, 960), (720, 950), (640, 1050), (610, 1110), (570, 1130)], 0) > .5) & (L[..., 3] > 250) & (a > .98)
    q = L[..., :3][z]
    l_ = lab(L[..., :3])[..., 0][z]
    lin = np.median(C[z], 0)
    li, dk = np.median(q[l_ > np.percentile(l_, 70)], 0) / lin, np.median(q[l_ < np.percentile(l_, 30)], 0) / lin
    print('   yarns', li.round(2), dk.round(2))
    dk = np.minimum(dk, li * np.float32([.80, .86, .90]))
    C = stripes(C, li, dk, ([450, 600, 800, 1000, 1150, 1360], [985, 968, 925, 903, 930, 950]), ([450, 580, 700, 850, 1000, 1224, 1360], [1010, 1030, 1040, 1060, 1080, 1130, 1160]), ([452, 1236], [13., 17.]))
    put(BG, s, edgefill(rgba(np.clip(C, 0, 255), a), 1, 1.), hem(a) * 255, 'a whole bed in the striped cotton: the smudges on the wall over the pillow, the scraps of rail and floor are out, and the bed goes on under the pillows and the throw')


def bb_bed2():
    s = 'o2-bedding'
    L = np.float32(orig(BB, s))
    E, ae = linen(BB, BB_BED, BB_HID, [(None, -60, 70), (None, -130, 60), (None, -230, 90), (None, -330, 60), (None, -480, 20)], (2.6, 11.5))
    q = lab(blur(L[..., :3], 1))
    m0 = (cv2.erode(np.uint8(L[..., 3] > 250), el(4)) > 0) & (poly([(540, 1150), (560, 1090), (600, 985), (700, 935), (860, 900), (870, 920), (800, 950), (740, 1000), (715, 1060), (700, 1140), (690, 1190), (640, 1186), (560, 1170)], 0) > .5)
    C = tone_to(E, (ae > .98) & m0, L, m0)
    w = np.clip(blur(np.float32(m0), 4) * 2 - 1, 0, 1)[..., None]
    C = L[..., :3] * w + C * (1 - w)
    a = np.maximum(ae, w[..., 0])
    put(BB, s, edgefill(rgba(np.clip(C, 0, 255), a), 2, 1.4), hem(a) * 255, 'found with the other options: a whole bed in the dune muslin, no scraps of wall, rail and floor in the layer')


BG_SP3 = [(630, 1242), (633, 1195), (640, 1130), (655, 1080), (680, 1030), (700, 1003), (740, 980), (800, 962), (830, 954), (900, 940), (1000, 925), (1060, 918), (1100, 920), (1150, 924), (1190, 931), (1240, 937), (1262, 940), (1270, 946), (1310, 945), (1340, 948), (1380, 955), (1440, 961), (1400, 972), (1360, 983), (1340, 990), (1320, 1003), (1290, 1014), (1283, 1014),
          (1279, 1004), (1262, 1000), (1240, 1001), (1225, 1010), (1224, 1100), (1224, 1180), (1221, 1215), (1228, 1250), (1231, 1275), (1228, 1310), (1221, 1348), (1140, 1348), (1100, 1330), (1000, 1302), (985, 1290), (900, 1274), (845, 1269), (835, 1264), (755, 1253), (745, 1265), (700, 1257), (670, 1246)]
BB_SP3 = [(690, 1267), (690, 1230), (695, 1150), (705, 1100), (720, 1060), (745, 1020), (775, 1000), (800, 985), (850, 965), (950, 943), (1050, 928), (1130, 918), (1190, 928), (1235, 929), (1250, 936), (1300, 938), (1335, 936), (1360, 941), (1380, 950), (1410, 957), (1360, 967), (1300, 979), (1250, 991), (1232, 995), (1231, 1100), (1231, 1180), (1234, 1200),
          (1230, 1260), (1225, 1320), (1217, 1372), (1200, 1370), (1150, 1357), (1100, 1335), (1050, 1320), (1000, 1308), (950, 1309), (940, 1305), (850, 1298), (810, 1285), (800, 1296), (780, 1290), (730, 1275)]


def quilt(n, P, H_, T, note):
    s = 'o3-bedspread'
    E, L = raw(n, s), np.float32(orig(n, s))
    hid = poly(H_, 0) > .01
    p = poly(P, .5)
    a = np.where(cv2.dilate(np.uint8(hid), el(12)) > 0, p, np.minimum(seg(E, P, 2.5, smooth=1.4), blur(cv2.dilate(p, el(2)), .6)))
    q = lab(blur(E, 1.5))
    kn = ~hid & (cv2.erode(np.uint8(a > .98), el(2)) > 0)
    C = clone(E, a, kn, T, sig=26)
    m = (a > .98) & (L[..., 3] > 250) & (Yg > 1060)
    C = tone_to(C, m, L, m)
    q = lab(C)
    t = np.median(q[m], 0)
    q[..., 1] = t[1] + (q[..., 1] - t[1]) * .5
    q[..., 2] = t[2] + (q[..., 2] - t[2]) * .5
    put(n, s, edgefill(rgba(bgr(q), a), 2, 1.4), hem(a) * 255, note)


NQ = 'cut again from the return: the outline, the tassel and the dark line of the default cushion are out, the quilt goes on under any cushion'


def bg_spread3():
    quilt(BG, BG_SP3, [(800, 945), (815, 970), (870, 1000), (925, 1022), (975, 1022), (1010, 1012), (1100, 994), (1190, 990), (1178, 966), (1140, 940), (1095, 918), (1000, 890), (850, 900)], [(None, -60, 60), (None, 90, 40), (None, -160, 80), (None, 0, 90)], NQ)


def bb_spread3():
    quilt(BB, BB_SP3, [(800, 925), (810, 945), (860, 968), (925, 1002), (945, 1000), (965, 990), (1060, 980), (1200, 960), (1186, 930), (1080, 885), (950, 860), (840, 880)], [(None, -60, 60), (None, 90, 40), (None, -160, 80), (None, 0, 90)], NQ)


BB_THROW = [(682, 1270), (684, 1235), (687, 1180), (692, 1140), (700, 1108), (713, 1073), (731, 1035), (751, 1010), (776, 986), (806, 966), (850, 950), (950, 925), (1040, 912), (1095, 910), (1130, 916), (1195, 921), (1230, 933), (1290, 939), (1340, 938), (1362, 943), (1395, 955), (1400, 959),
            (1360, 967), (1300, 979), (1250, 991), (1233, 996), (1232, 1100), (1231, 1125), (1228, 1160), (1220, 1200), (1217, 1250), (1210, 1290), (1204, 1330), (1198, 1346), (1165, 1352), (1130, 1343), (1100, 1337), (1050, 1319), (1030, 1312), (960, 1304), (940, 1300), (880, 1299), (840, 1296),
            (800, 1294), (760, 1281), (720, 1270)]
BG_THROW = [(560, 1260), (560, 1000), (700, 900), (1500, 900), (1500, 955), (1440, 961), (1400, 972), (1360, 983), (1340, 990), (1320, 1003), (1290, 1014), (1283, 1014), (1279, 1004), (1262, 1000), (1240, 1001), (1225, 1010), (1224, 1100), (1222, 1230), (1216, 1262), (1210, 1300), (1208, 1340), (1203, 1359),
            (1190, 1361), (1150, 1345), (1100, 1325), (1065, 1311), (1050, 1306), (1000, 1295), (940, 1279), (900, 1272), (855, 1268), (815, 1253), (790, 1250), (770, 1252), (740, 1265), (700, 1256), (632, 1241)]


def throws(n, P):
    for s in ('d-bedspread', 'o2-bedspread'):
        L = np.float32(orig(n, s))
        a = np.minimum(L[..., 3] / 255, poly(P, .5))
        q = lab(blur(L[..., :3], .6))
        edge = (cv2.erode(np.uint8(a > .5), el(4)) == 0) & (Yg > 1150)
        a = np.where(edge & (q[..., 0] < 9), 0, a) if n == BG else a           # the dark rail between the threads
        a = blur(a, .5)
        put(n, s, edgefill(rgba(L[..., :3], a), 1, 1.1), hem(a) * 255, 'found with the other options: the scraps of rail, post and sheet round the throw are out, so it goes with every bedding; one soft shade')


def bb_throws():
    throws(BB, BB_THROW)


def bg_throws():
    throws(BG, BG_THROW)


def bb_cushion2():
    s = 'o2-cushions'
    L = np.float32(orig(BB, s))
    q = lab(blur(L[..., :3], .5))
    m = np.uint8((L[..., 3] > 128) & (q[..., 1] < -1))
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, el(7)), cv2.MORPH_OPEN, el(3))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m)
    m = np.uint8(lb == 1 + st[1:, 4].argmax())
    a = np.clip((blur(np.float32(m), 1.4) - .5) * 1.8 + .5, 0, 1)
    put(BB, s, edgefill(rgba(L[..., :3], a), 1, 1.), drop(a, 5, 6, 6, .3) * drop(a, 1, 3, 2.2, .35) * 255, 'the cushion only: the brown patch of the default throw is out, so it goes with throws 2 and 3; one soft shade')


def straw(n, s, rim, body, cut=(), hue=True):
    """the default basket: nothing but straw and rope over the rim; body = its outline below"""
    L = np.float32(orig(n, s))
    q = lab(blur(L[..., :3], .7))
    m = np.uint8((L[..., 3] > 100) & ((q[..., 2] > 17.5) | (q[..., 0] < 26)))
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, el(2)), cv2.MORPH_OPEN, el(2))
    nn, lb, st, _ = cv2.connectedComponentsWithStats(m)
    m = np.uint8(lb == 1 + st[1:, 4].argmax())
    in_ = cv2.erode(np.uint8(poly(body, 0) > .5), el(3)) > 0
    m = np.where(in_, 1, m)
    a = np.clip((blur(np.float32(m), .9) - .5) * 1.8 + .5, 0, 1)
    if not hue:
        a = L[..., 3] / 255
    for h in cut:
        a = a * (1 - poly(h, .6))
    a = a * (L[..., 3] > 0)
    stand(n, s, L[..., :3], a, 'found with the other options: the default bedspread in the loops of the handles and round the rim is out, so it goes with every bedspread')


def tg_basket1():
    straw(TG, 'd-toy-basket', 1165, [(768, 1185), (790, 1170), (840, 1158), (900, 1156), (960, 1165), (995, 1185), (1003, 1205), (1010, 1230), (1010, 1400), (770, 1400), (765, 1230)],
          [[(745, 1122), (757, 1120), (764, 1130), (766, 1160), (760, 1160), (753, 1140)], [(945, 1138), (992, 1140), (991, 1163), (946, 1155)], [(730, 1185), (757, 1185), (756, 1212), (750, 1225), (725, 1225)], [(925, 1100), (935, 1100), (936, 1135), (930, 1150), (922, 1150)]])


def tb_basket1():
    straw(TB, 'd-toy-basket', 1145, [(768, 1165), (790, 1150), (840, 1138), (900, 1136), (960, 1145), (1000, 1165), (1008, 1190), (1010, 1230), (1010, 1390), (770, 1390), (765, 1230)],
          [[(1021, 1070), (1040, 1060), (1040, 1090), (1029, 1088)], [(1017, 1108), (1035, 1105), (1035, 1130), (1014, 1130)], [(730, 1125), (750, 1130), (755, 1145), (756, 1165), (757, 1185), (752, 1200), (730, 1200)], [(845, 1115), (938, 1115), (938, 1130.5), (870, 1131.5), (845, 1134)],
           [(950, 1070), (978, 1070), (978, 1077), (955, 1092)], [(972, 1060), (988, 1060), (985, 1070), (975, 1074)], [(1000, 1045), (1022, 1045), (1022, 1060), (1000, 1061)], [(953, 1125), (1000, 1140), (998, 1147), (952, 1134)],
           [(742, 1101), (756, 1101), (772, 1112), (786, 1128), (795, 1139), (780, 1143), (767, 1150), (760, 1135), (750, 1117)]], hue=False)


# ------------------------------------------------------------------ modern-country boy: the quilt and its light yellow; boho girl: the forest green
CB_Q = [(747, 1259), (752, 1200), (765, 1140), (780, 1085), (796, 1050), (826, 1026), (860, 1011), (900, 998), (950, 986), (1000, 975), (1040, 965), (1080, 957), (1120, 953), (1160, 951), (1200, 953), (1242, 958), (1242, 1060), (1240, 1118), (1236, 1140), (1223, 1180), (1213, 1220),
        (1208, 1260), (1205, 1310), (1204, 1345), (1209, 1362), (1202, 1376), (1185, 1378), (1165, 1371), (1140, 1363), (1110, 1352), (1070, 1338), (1000, 1315), (930, 1290), (850, 1274), (800, 1263)]


def cb_basket1():
    s = 'd-toy-basket'
    L = np.float32(orig(CB, s))
    q = lab(blur(L[..., :3], .7))
    m = np.uint8((L[..., 3] > 100) & (q[..., 1] > 1.5) & (q[..., 2] > 6))
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, el(2)), cv2.MORPH_OPEN, el(2))
    nn, lb, st, _ = cv2.connectedComponentsWithStats(m)
    m = np.uint8(lb == 1 + st[1:, 4].argmax())
    m = np.where((cv2.erode(np.uint8(L[..., 3] > 100), el(9)) > 0) & (Yg > 1175), 1, m)
    a = np.clip((blur(np.float32(m), .9) - .5) * 1.8 + .5, 0, 1)
    stand(CB, s, L[..., :3], a, 'found with the other options: the green of the default quilt in the loops and round the basket is out')


def cream_cushion(n, P, core):
    s = 'd-cushions'
    L = np.float32(orig(n, s))
    E = onplate(n, s)
    a0 = L[..., 3] / 255
    a = np.minimum(seg(E, P, 3, smooth=.9), blur(cv2.dilate(poly(P, .3), el(2)), .5))
    in_ = poly(core, .8)
    a = np.maximum(a, in_)
    kn = (cv2.erode(np.uint8(a0 > .98), el(2)) > 0)
    C = L[..., :3] * kn[..., None] + low(L[..., :3], kn & (in_ > .5), (3, 9, 27)) * ~kn[..., None]
    w = np.float32((in_ > .02) & ~kn | (a > .01) & (a0 < .6))[..., None]
    C = L[..., :3] * (1 - w) + C * w
    put(n, s, edgefill(rgba(C, a), 1, 1.), drop(a, 5, 6, 6, .32) * drop(a, 1, 3, 2.4, .4) * 255, 'found with the other options: the strip of the default throw under the cushion is out; one soft shade')


def bg_cushion1():
    cream_cushion(BG, [(812, 946), (830, 933), (850, 924), (900, 907), (950, 896), (980, 895), (1010, 899), (1050, 914), (1100, 937), (1145, 963), (1163, 976), (1158, 981), (1140, 976), (1100, 984), (1050, 992), (1000, 1000), (978, 1012), (958, 1016), (930, 1004), (890, 987), (850, 969), (828, 957)],
                  [(850, 930), (950, 903), (1040, 916), (1110, 950), (1040, 985), (980, 996), (930, 985), (860, 955)])


def bb_cushion1():
    cream_cushion(BB, [(812, 918), (830, 915), (850, 901), (880, 888), (930, 877), (980, 871), (1010, 872), (1060, 887), (1100, 901), (1150, 921), (1172, 935), (1178, 949), (1166, 953), (1150, 949), (1100, 958), (1050, 969), (1000, 976), (957, 975), (944, 971), (933, 986), (915, 975), (880, 957),
                      (850, 945), (812, 940)], [(850, 908), (900, 888), (980, 877), (1060, 893), (1140, 922), (1150, 944), (1050, 963), (960, 971), (945, 960), (900, 938), (845, 918)])


def cb_quilt(yellow=None):
    s = 'o2-bedspread'
    L = np.float32(orig(CB, s)) if yellow is None else yellow
    a0 = np.float32(orig(CB, s))[..., 3] / 255
    p = poly(CB_Q, .5)
    far = np.float32(Xg >= 1236) * (Yg < 1062)
    a = np.where(far > 0, np.maximum(a0, p * (Xg < 1240)), p)
    kn = (cv2.erode(np.uint8(a0 > .98), el(5)) > 0) & (a > .98) & ~((cv2.erode(np.uint8(a0 > .98), el(11)) == 0) & (Yg > 1070) & (Xg < 1075) & (Xg > 786)) & ~((Xg > 1040) & (Xg < 1078) & (Yg > 1090)) & ~((Xg < 1130) & (Yg > 1305)) & ~((Xg > 1200) & (Yg > 1225))
    t1, t2 = (128, 36), (262, 76)
    T = [([(790, 940), (1260, 940), (1260, 975), (1100, 985), (950, 1010), (830, 1050), (780, 1110)], -8, 16), ([(944, 1060), (1080, 1060), (1080, 1400), (944, 1400)], *t1), ([(780, 1080), (900, 1080), (900, 1165), (780, 1165)], 14, -58), ([(780, 1090), (956, 1090), (956, 1400), (780, 1400)], *t2), (None, 40, -14), (None, -30, -6), (None, 0, -46), (None, 0, 40), (None, 70, 20), (None, -90, -26)]
    C = clone(L[..., :3], np.maximum(a, a0 * far), kn | ((far > 0) & (a0 > .5)), T, sig=26)
    q = lab(C)
    t = np.median(q[kn & (Yg > 1060)], 0)
    g = blur(np.float32(~kn & (far == 0)), 2)[..., None]
    q[..., 1:] = q[..., 1:] * (1 - g) + t[1:] * np.clip(q[..., :1] / t[0], .3, 1.1) ** .2 * g
    C = bgr(q)
    out = np.where((far > 0)[..., None], np.dstack([L[..., :3], a0 * 255]), edgefill(rgba(C, a), 2, 1.4))
    if yellow is not None:
        m = kn & (far == 0)
        q = lab(out[..., :3])
        t = np.median(q[m], 0)
        w = np.float32((far == 0) & (a > 0))[..., None]
        q[..., 1:] = q[..., 1:] * (1 - w) + (t[1:] * np.clip(q[..., :1] / t[0], .3, 1.1) ** .5) * w
        out = np.dstack([bgr(q), out[..., 3]])
    return out, hem(np.where(far > 0, 0, a)) * 255


def cb_spread2():
    out, S = cb_quilt()
    put(CB, 'o2-bedspread', out, S, 'the live source of the yellow: one whole quilt, the bite of the default basket, the scraps under the hem, on the rail and on the floor are out')


def tint(room, rel, n, s, L, S, note):
    """a colour that lives outside the manifest"""
    d = f'{SC}/out-colour/{room}'
    os.makedirs(d, exist_ok=True)
    cv2.imwrite(f'{d}/layer.png', np.clip(L + .5, 0, 255).astype(np.uint8))
    cv2.imwrite(f'{d}/shadow.png', np.clip(S + .5, 0, 255).astype(np.uint8))
    json.dump(dict(previous=rel, frame=n, step=s, note=note, gates=F12.ED.gates('bedspread', np.uint8(np.clip(L, 0, 255)), np.uint8(np.clip(S, 0, 255)))) if hasattr(F12, 'ED') else dict(previous=rel, frame=n, step=s, note=note), open(f'{d}/cut.json', 'w'), indent=1)
    print(room, 'colour done')


WCD = 'assets/renders/wheel-color-2026-12-29/'


def cb_yellow():
    rel = WCD + 'modern-country-boy/layers/K-boy/bedspread/bedspread-cj-six-layer-gauze-quilt--wc-light-yellow-v2.png'
    out, S = cb_quilt(np.float32(cv2.imread(f'{REPO}/{rel}', -1)))
    tint('modern-country-boy', rel, CB, 'o2-bedspread', out, S, 'one whole quilt in the same yellow: the scraps under the hem by the basket, on the rail and on the floor are out')


def bg_green():
    rel = WCD + 'boho-girl/layers/K-girl/bedspread/bedspread-cj-waffle-gauze-fringe-150x200--wc-green-v2.png'
    G, D = np.float32(cv2.imread(f'{REPO}/{rel}', -1)), np.float32(orig(BG, 'd-bedspread'))
    base = np.float32(cur(BG, 'd-bedspread'))
    lb_ = poly([(1141.5, 1226.5), (1160, 1236), (1183, 1242.5), (1180.5, 1258), (1178, 1275), (1158, 1270), (1134.5, 1260), (1137, 1244)], .5)
    q = lab(G[..., :3])
    ok = (G[..., 3] > 250) & (lb_ < .01) & (q[..., 1] < -2)
    t = np.median(q[ok], 0)
    l0 = lab(D[..., :3])[..., 0]
    k = np.polyfit(l0[ok][::50], q[..., 0][ok][::50], 1)
    q[..., 0] = np.where(ok, q[..., 0], np.clip(np.polyval(k, l0), 2, 95))
    f = np.clip(q[..., :1] / t[0], .2, 1.3) ** .5
    q[..., 1:] = np.where(ok[..., None], q[..., 1:], t[1:] * f)
    C = bgr(q) * (1 - lb_[..., None]) + D[..., :3] * lb_[..., None]
    tint('boho-girl', rel, BG, 'd-bedspread', edgefill(np.dstack([C, base[..., 3]]), 1, 1.1), np.float32(cur(BG, 'd-bedspread', 'shadow')), 'the white cloth label is whole again, and the brown threads at the edge are green')


# ------------------------------------------------------------------ modern-country work: the baskets
CW_B = [[(1095.5, 288), (1342, 288), (1345.5, 292), (1346, 330), (1342, 400), (1338, 412), (1331, 418), (1113, 418), (1105, 408), (1101, 395), (1098, 330), (1096.5, 300)],
        [(1398, 288), (1640, 288), (1642, 294), (1637.5, 330), (1635, 395), (1632, 408), (1625, 418), (1408, 418), (1402, 405), (1397.5, 380), (1394, 330), (1396, 300)]]
CW_P = 'assets/renders/fb148-2026-12-25/persp-2026-12-29/work-modern-country/shelf-boxes/shelf-boxes-cj-lined-straw-basket-28x21x17-pair'


def cw_baskets():
    s = 'd-shelf-boxes'
    L = np.float32(cv2.imread(f'{REPO}/{CW_P}.png', -1))
    b = np.maximum(*(poly(P, .5) for P in CW_B))
    C, a = whole(np.dstack([L[..., :3], np.where(b > .5, L[..., 3], 0)]), 1), b
    q = lab(L[..., :3])
    lea = np.uint8((L[..., 3] > 60) & (q[..., 1] > 7) & (((Yg < 289) | (((Xg > 1336) & (Xg < 1352)) | ((Xg > 1390) & (Xg < 1402)))) & (Yg < 323)))
    H_ = np.zeros((H, WD), np.float32)
    HC = np.zeros_like(C)
    for x0, x1, dy in ((1080, 1120, 13), (1330, 1366, 4), (1376, 1408, 4), (1605, 1660, 15)):
        m = lea * np.uint8((Xg > x0) & (Xg < x1))
        nn, lb, st, _ = cv2.connectedComponentsWithStats(m)
        m = np.isin(lb, [i for i in range(1, nn) if st[i, 4] > 60])
        h = np.clip((blur(np.float32(m), .7) - .5) * 1.8 + .5, 0, 1)
        e = edgefill(rgba(L[..., :3], h), 1, 1.)[..., :3]
        h, e = sh(h, 0, -dy), cv2.warpAffine(e, np.float32([[1, 0, 0], [0, 1, dy]]), (WD, H))
        HC = np.where((h > H_)[..., None], e, HC)
        H_ = np.maximum(H_, h)
    inner = np.float32((Xg > 1336) & (Xg < 1406))               # the inner straps run down the outside of the ends, the outer ones go in behind the rim
    out = over(rgba(HC, H_ * (1 - inner)), rgba(C, a))
    out = over(out, rgba(HC, H_ * inner))
    A_ = out[..., 3] / 255
    wall = np.float32(Yg < 418)
    S = 1 - (1 - drop(A_, 26, 8, 16, .3) * drop(A_, 8, 4, 6, .22)) * wall
    S = S * (1 - .45 * np.clip(blur(poly([(1108, 417), (1336, 417), (1336, 420), (1108, 420)], 0) + poly([(1404, 417), (1632, 417), (1632, 420), (1404, 420)], 0), 3, 1.3), 0, 1))
    put(CW, s, out, S * 255, 'the leather straps come down to the rim (they hung 8 px over it); the piece of wall is out of the layer, so no seam on the wall; one soft shade, a contact line on the shelf')


# ------------------------------------------------------------------ boho master MB1: the bed beside the pouf
def bm_bed(s):
    L = np.float32(orig(BM, s))
    a0 = L[..., 3] / 255
    hid = poly([(1470, 1300), (1500, 1272), (1545, 1236), (1576, 1226), (1598, 1172), (1622, 1132), (1655, 1118), (1700, 1108), (1800, 1096), (1820, 1200), (1560, 1310)], 0) > .5
    dark = lab(blur(L[..., :3], 1))[..., 0] < 22
    kn = (cv2.erode(np.uint8(a0 > .98), el(2)) > 0) & ~hid & ~dark & (Xg > 1300) & (Yg > 860)
    cl = poly([(1470, 1000), (1700, 1000), (1745, 1055), (1761, 1100), (1766.5, 1140), (1764, 1157), (1700, 1188), (1620, 1226), (1585, 1241), (1555, 1254), (1520, 1275), (1490, 1293), (1470, 1303)], .5)          # the bed goes on to one hem
    z = np.clip((Xg - 1478) / 6, 0, 1) * np.clip((Yg - 1060) / 20, 0, 1)
    a = a0 * (1 - z) + cl * z
    C = clone(L[..., :3], np.maximum(a, a0), kn, [(None, -38, -95), (None, -52, -130), (None, -100, -60)], sig=45, soft=4.)
    w = blur(np.float32(cv2.dilate(np.uint8(hid), el(3))), 3)[..., None]
    C = L[..., :3] * (1 - w) + C * w
    # the dark under the bed stays as it was, on its own
    under_ = rgba(np.where((dark & (Yg > 1120))[..., None], L[..., :3], np.float32([18, 22, 26])), a0 * z)
    top = rgba(C, a)
    out = over(under_, edgefill(top, 1, 1.2) * np.dstack([np.ones((H, WD, 3), np.float32), np.ones((H, WD), np.float32)]))
    put(BM, s, out, orig(BM, s, 'shadow'), 'beside the pouf the cloth and its fold go on from the part above, down to one straight hem: no smear, no brown stain, also with the low poufs')


def bm_beds():
    bm_bed('o2-bedding')
    bm_bed('o3-bedding')


# ------------------------------------------------------------------ modern-country master MB1 cushion 2 (and its ivory), nordic master MB1 pillowcases 2
CM_C = [(1219, 888), (1219, 884), (1224, 870), (1226.5, 840), (1227.5, 812), (1227.5, 801), (1231, 798.5), (1255, 806), (1290, 811.5), (1300, 813), (1352, 813), (1380, 807), (1392, 804.5), (1396.5, 806), (1396, 813), (1391.5, 828), (1388, 846), (1386, 862), (1384.5, 880), (1384, 893), (1388, 901),
        (1390, 906.5), (1370, 905), (1310, 898), (1260, 892)]


def lumbar(L):
    a = poly(CM_C, .5)
    kn = (cv2.erode(np.uint8(L[..., 3] > 250), el(1)) > 0) & (poly(CM_C, 0) > .5) & (Xg < 1384 - np.clip((Yg - 812) * .05, 0, 4)) & ~((Xg > 1360) & (Yg > 894))
    C = clone(L[..., :3], a, kn, [(None, 7, 0), (None, 0, -9), (None, 13, 0)], sig=9, soft=1.5, base=low(L[..., :3], kn, (2, 6, 18)))
    return edgefill(rgba(C, a), 1, 1.), drop(a, 7, 3, 5, .34) * drop(a, 1.5, 2, 2, .25) * 255


def cm_cushion2():
    out, S = lumbar(np.float32(orig(CM, 'o2-cushions')))
    put(CM, 'o2-cushions', out, S, 'the dots of the default floral cushion on the right edge and the brown strip under it are out: the cloth goes on to one clean edge')


def cm_ivory():
    rel = WCD + 'modern-country-master/layers/MB1/cushions/cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master--wc-ivory.png'
    out, S = lumbar(np.float32(cv2.imread(f'{REPO}/{rel}', -1)))
    tint('modern-country-master-MB1', rel, CM, 'o2-cushions', out, S, 'the same source as cushion 2: the brown scraps on the right and the dark line underneath are out')


def nm_pillows2():
    s = 'v-pillowcases-2r'
    L, D = np.float32(orig(NM, s)), np.float32(orig(NM, 'd-pillowcases'))
    PP = [[(1097, 1019), (1106, 1000), (1124, 955), (1138, 905), (1140, 737 + 160), (1140, 737)], ]
    k = 1.2
    f = lambda q: [[1040 + (x - 916) / k / 1., 640 + (y - 461) / k] for x, y in q]  # noqa: E731
    left = f([(980, 738), (1000, 715), (1030, 660), (1055, 610), (1071, 575), (1085, 572), (1130, 580), (1200, 585), (1290, 583), (1350, 574), (1353, 585), (1340, 630), (1322, 690), (1295, 757), (1230, 752), (1140, 743)])
    right = f([(1300, 762), (1320, 735), (1340, 680), (1355, 620), (1362, 580), (1380, 580), (1440, 590), (1520, 595), (1620, 596), (1690, 592), (1708, 590), (1700, 620), (1680, 700), (1665, 785), (1662, 791), (1600, 788), (1480, 778), (1380, 768)])
    E = onplate(NM, 'd-pillowcases')
    a = np.minimum(np.maximum(*(seg(E, P, 5, smooth=1.2) for P in (left, right))), 1)
    m = cv2.erode(np.uint8((a > .98) & (L[..., 3] > 250)), el(4)) > 0
    q = lab(blur(L[..., :3], 1))
    m &= (q[..., 0] > 55)
    C = tone_to(D[..., :3], (a > .98) & (D[..., 3] > 250), L, m, .8)
    but = np.zeros((H, WD), np.float32)          # the coconut buttons of the edit, each on its own
    z = np.uint8((lab(blur(L[..., :3], .5))[..., 1] > 7) & (a > .9) & ((Xg < 1160) | (Xg > 1630)))
    nn, lb, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(z, cv2.MORPH_CLOSE, el(1)))
    for i in range(1, nn):
        if 30 < st[i, 4] < 260 and .5 < st[i, 2] / st[i, 3] < 2:
            but[lb == i] = 1
            print('   button', st[i])
    for x, y in ((1133.5, 770.5), (1127, 807.5), (1113, 848)):
        but = np.maximum(but, np.float32((Xg - x) ** 2 / 16 + (Yg - y) ** 2 / 20 < 1))
    b = blur(np.float32(cv2.dilate(np.uint8(but > .5), el(1))), .7)[..., None]
    C = C * (1 - b) + L[..., :3] * b
    put(NM, s, edgefill(rgba(C, a), 2, 1.4), drop(a, 7, 3, 6, .34) * drop(a, 2, 1.5, 2, .16) * 255, 'no copied cloth: the two whole pillows drawn in this room carry the tone of the SKU, with its own coconut buttons at the ends; no green frame, no headboard')


ITEMS = {k: v for k, v in list(globals().items()) if k.split('_')[0] in ('tg', 'tb', 'bg', 'bb', 'b1', 'b2', 'ht', 'cb', 'cw', 'bm', 'cm', 'nm') and callable(v) and k not in ('bm_bed', 'cb_quilt', 'tg_spread_a', 'tg_linen', 'tb_spread_a')}
if __name__ == '__main__':
    for x in sys.argv[1:] or ITEMS:
        cv2.setRNGSeed(14)
        ITEMS[x]()
