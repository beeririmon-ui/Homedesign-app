"""fb150_fix14b.py <item> [...] ($0, code only): the second pass on the fixes of QA round 14 (docs/qa/fb150-round14-fix-2026-12-29.*). The state is the manifests with the
--f14 files; pre() is the layer before that round. Every item changes only the faulty area. Publish: fb150_fix14b_publish.py."""
import json
import os
import sys

import cv2
import numpy as np

import fb150_fix14 as F
from fb150_fix14 import *  # noqa: F401,F403
from fb150_fix14_lib import BB, BG, CB, TB, TG  # noqa: F401


def pre(n, s, k='layer'):
    p = man(n)['steps'][s][k].replace('--f14', '')
    return np.float32(cv2.imread(f'{REPO}/{p}', -1))


def rope(P, w):
    """a rope handle: a stroke along its middle line, w px wide"""
    k = 6
    q = np.float32(P)
    q = np.float32(spl_open(q.tolist(), 6))
    a = np.zeros((220 * k, 420 * k), np.uint8)
    o = np.float32([690, 1030])
    cv2.polylines(a, [np.int32((q - o) * k * 16)], False, 255, int(round(w * k)), cv2.LINE_AA, 4)
    b = blur(np.float32(a) / 255, k * .45)
    r = np.zeros((H, WD), np.float32)
    r[1030:1250, 690:1110] = cv2.resize(b, (420, 220), interpolation=cv2.INTER_AREA)
    return r


def basket1(n, body, hs, w):
    s = 'd-toy-basket'
    L = pre(n, s)
    k = L[..., 3] > 200
    L[..., :3] = np.where(k[..., None], L[..., :3], low(L[..., :3], k, (2, 6, 18)))
    b = poly(spl(body, 4), .5)
    h = np.maximum.reduce([rope(P, w) for P in hs])
    a = np.maximum(b, h)
    C = edgefill(rgba(L[..., :3], a), 1, 1.)[..., :3]
    C = np.where((h > b)[..., None], L[..., :3], C)
    y1 = np.nonzero((a > .5).any(1))[0][-1]
    foot = a * np.clip((Yg - (y1 - 60)) / 30, 0, 1)
    S = drop(foot, 14, 4, 10, .42, 6) * drop(foot, 4, 3, 3, .3)
    out = rgba(C, a)
    put(n, s, out, contact(out, S, .55, .3, 7), 'from the layer before round 14: whole rope handles cut by hand along the rope, the loops are open, the piece of floor by the base is out, contact shade')


TG_K = [(766, 1172), (780, 1164), (800, 1158), (830, 1154), (870, 1151), (905, 1151), (940, 1155), (970, 1161), (995, 1170), (1004, 1180), (1007, 1195), (1010, 1220), (1017, 1250), (1024, 1277), (1036, 1290), (1039, 1303), (1035, 1318), (1026, 1335), (1022, 1360), (1017, 1385), (1010, 1402),
        (998, 1420), (983, 1436), (955, 1450), (925, 1460), (890, 1465), (850, 1462), (815, 1453), (790, 1441), (770, 1427), (757, 1405), (750, 1380), (746, 1350), (740, 1328), (730, 1312), (728.5, 1298), (733, 1288), (745, 1277), (750, 1255), (753, 1230), (757, 1205), (758, 1185), (761, 1177)]
TB_K = [(765, 1153), (778, 1145), (797, 1138), (825, 1134), (856, 1131), (900, 1130.5), (934, 1133), (965.6, 1138), (990.6, 1145.5), (1007, 1153), (1012, 1162), (1015, 1177.5), (1021, 1205.6), (1026, 1240), (1030, 1260), (1038, 1273), (1045, 1285), (1046, 1293), (1041, 1304), (1035, 1318), (1030, 1340),
        (1026.5, 1362), (1018, 1390), (1008, 1412), (996, 1427), (977, 1441), (947, 1453), (912, 1458), (875, 1459), (837, 1456), (803, 1447), (776, 1430), (759, 1412), (749, 1387), (745, 1355), (741.5, 1327), (729, 1305), (726, 1290), (729, 1277.5), (740, 1262.5), (745, 1234), (749.5, 1205.6),
        (756, 1177.5), (757, 1163)]


def tg_basket1():
    basket1(TG, TG_K, [[(764.5, 1184), (762.5, 1173), (758, 1159), (750, 1145), (742.5, 1132.5), (739.5, 1123), (742, 1117.5), (748, 1115), (756, 1117.5), (770, 1128), (784, 1141), (797, 1154), (808, 1168), (818, 1183)],
                       [(936.5, 1174), (937.5, 1160), (940, 1145), (947.5, 1129), (959, 1112.5), (975, 1099), (990.6, 1089.5), (1001.6, 1086), (1012, 1088), (1018, 1094), (1019, 1103), (1015, 1118), (1008, 1137), (1000.5, 1153), (998, 1171)]], 8)


def tb_basket1():
    basket1(TB, TB_K, [[(763, 1164), (761, 1151), (756, 1137), (747.5, 1121), (740, 1107), (738.5, 1100), (741.5, 1095), (748.5, 1093.5), (759, 1098), (773.5, 1110), (787.5, 1124), (800, 1138), (811, 1153), (821, 1168)],
                       [(939, 1157), (943, 1131), (947.5, 1113), (959, 1094), (978, 1077), (997, 1067.5), (1011, 1065), (1020, 1070.6), (1023, 1080.6), (1020.5, 1098), (1013, 1115), (1007, 1130.6), (1004.5, 1146), (1002.5, 1163)]], 8)


# ---- boho boy: the shade stays off the footboard in front of the throw
def bb_front():
    return poly([(1231, 1530), (1231, 999), (1231.5, 994), (1250, 988), (1300, 976), (1360, 964), (1440, 946), (1700, 888), (1700, 1530)], .5)


def bb_throws():
    fb = bb_front()
    for s in ('d-bedspread', 'o2-bedspread', 'o3-bedspread'):
        L, S = np.float32(orig(BB, s)), np.float32(orig(BB, s, 'shadow'))
        near = cv2.dilate(np.uint8(fb > .5), el(4)) > 0            # the dots of wood along the cut
        L = np.where(near[..., None], edgefill(L, 3, 1.4), L)
        put(BB, s, L, S * (1 - fb) + 255 * fb, 'the shade does not fall on the footboard any more: it stands in front of the throw')


def bb_pillow1():
    s = 'd-pillowcase'
    L, P = np.float32(orig(BB, s)), pre(BB, s)
    a = L[..., 3] / 255 * (1 - poly([(440, 838), (453.5, 842), (471, 873), (491.5, 916), (506.5, 951), (516.5, 973), (522.5, 986), (533, 1002), (440, 1010)], .5))
    out = edgefill(rgba(np.where((P[..., 3] > 250)[..., None], P[..., :3], L[..., :3]), a), 1, 1.1)
    S = np.float32(orig(BB, s, 'shadow'))
    put(BB, s, out, S, 'the dashed black line left of the pillow is out: the edge is cut on the cloth')


# ---- a whole cloth from the same product in the sister room (same camera), on the outline of this bed
def graft(sn, ss, n, s, A_, B_, clip, ref, kL=1., ref_m=None, gain=None):
    D = np.float32(orig(sn, ss))
    C, al = whole(D, 2), D[..., 3] / 255
    m = tps(A_, B_)(Xg, Yg)
    mx, my = np.float32(m[..., 0]), np.float32(m[..., 1])
    C = cv2.remap(np.float32(C), mx, my, cv2.INTER_CUBIC)
    a = cv2.remap(np.float32(al), mx, my, cv2.INTER_LINEAR) * (1 - np.maximum.reduce([poly(p, .5) for p in clip]) if clip else 1)
    r = (cv2.erode(np.uint8(ref[..., 3] > 250), el(7)) > 0) if ref_m is None else ref_m
    C = tone_to(np.clip(C, 0, 255), (a > .98) & (Yg > 960), ref, r, kL)
    return C, a


FT_TG = [(1236.5, 1034), (1243.5, 1020), (1262, 1007.5), (1300, 999), (1322, 991), (1600, 960), (1600, 1530), (1236.5, 1530)]          # the footboard in front
FT_TB = [(1239, 1530), (1236.5, 1130), (1236.5, 1070), (1242, 1031), (1256, 1009), (1290, 995), (1330, 983), (1360, 974), (1400, 964), (1440, 954), (1500, 940), (1700, 900), (1700, 1530)]


def tg_spread2():
    s = 'o2-bedspread'
    ref = pre(TG, s)
    A_ = [(695, 1000), (632, 1240), (855, 1268), (1000, 1295), (1190, 1361), (1224, 1012), (1222, 1230), (1440, 961), (1050, 908), (850, 952), (1270, 946), (1290, 1014), (645, 1110)]
    B_ = [(712, 1020), (650, 1236), (870, 1290), (1010, 1332), (1202, 1404), (1236, 1034), (1234, 1262), (1334, 988), (1060, 958), (860, 977), (1262, 977), (1264, 1008), (664, 1122)]
    C, a = graft(BG, 'd-bedspread', TG, s, A_, B_, [FT_TG], ref, 1., (cv2.erode(np.uint8(ref[..., 3] > 250), el(7)) > 0) & (Xg > 1040) & (Yg < 1330))
    S = hem(a)
    ft = poly(FT_TG, .5)
    put(TG, s, edgefill(rgba(C, a), 1, 1.1), (S * (1 - ft) + ft) * 255, 'the same product drawn whole in the boho girl room (same camera), on this bed and in this tone: real folds and a real fringe; no copied squares, no saw teeth, no spike at the far corner')


def tb_spread2():
    s = 'o2-bedspread'
    ref = pre(TB, s)
    A_ = [(684, 1265), (800, 1293), (960, 1303), (1100, 1336), (1198, 1346), (1224, 1005), (1227, 1125), (1376, 954), (1100, 910), (850, 950), (731, 1035), (776, 986), (1230, 933), (1292, 971), (692, 1140)]
    B_ = [(712, 1228), (820, 1254), (975, 1284), (1110, 1318), (1225, 1352), (1241, 1030), (1236, 1140), (1482, 943), (1110, 914), (855, 964), (755, 1040), (795, 993), (1262, 912), (1330, 982), (722, 1132)]
    C, a = graft(BB, 'd-bedspread', TB, s, A_, B_, [FT_TB], ref, 1., (cv2.erode(np.uint8(ref[..., 3] > 250), el(8)) > 0) & (Yg < 1270) & (Xg < 1225) & (Yg > 950))
    q = lab(C)
    t = np.median(lab(ref[..., :3])[(cv2.erode(np.uint8(ref[..., 3] > 250), el(8)) > 0) & (Yg < 1270) & (Xg < 1225) & (Yg > 950)], 0)
    lb_ = poly([(1104, 1236), (1160, 1236), (1160, 1274), (1104, 1274)], 1)[..., None] * np.float32(q[..., :1] > 62)
    c1 = t[1:] * np.clip(q[..., :1] / t[0], .25, 1.6) ** .5
    q[..., 1:] = c1 * (1 - lb_) + q[..., 1:] * lb_
    q[..., 0] = t[0] + (q[..., 0] - t[0]) * np.where(q[..., 0] > t[0], .8, .9)
    C = bgr(q)
    ft = poly(FT_TB, .5)
    put(TB, s, edgefill(rgba(C, a), 1, 1.1), (np.where(Xg > 1212, hem(a) ** .35, hem(a)) * (1 - ft) + ft) * 255, 'the same product drawn whole in the boho boy room (same camera), on this bed and in this tone: real folds and a real fringe; no saw teeth, no flat brown corner')


def tb_bed2():
    s = 'o2-bedding'
    ref = pre(TB, s)
    D = pre(BG, 'd-bedding')
    D[..., 3] *= poly([(452, 1092), (452, 1035), (465, 1000), (600, 960), (800, 930), (1000, 913), (1147, 932), (1380, 968), (1290, 1005), (1222, 1018), (1222, 1180), (1216, 1340), (1110, 1296), (1080, 1290), (950, 1250), (750, 1200), (640, 1180), (560, 1165), (542, 1150), (552, 1112), (500, 1102)], .4)
    A_ = [(450, 1094), (448, 1035), (462, 1000), (540, 1145), (680, 1181), (750, 1205), (950, 1255), (1110, 1300), (1215, 1345), (1224, 1015), (1224, 1200), (1000, 910), (1147, 929), (1384, 966), (800, 940), (600, 985)]
    B_ = [(456, 1098), (451, 1020), (462, 985), (540, 1138), (672, 1168), (750, 1180), (950, 1218), (1110, 1250), (1224, 1284), (1242, 1032), (1236, 1170), (1000, 880), (1150, 905), (1480, 943), (800, 902), (600, 958)]
    m = tps(A_, B_)(Xg, Yg)
    C = cv2.remap(whole(D, 3), np.float32(m[..., 0]), np.float32(m[..., 1]), cv2.INTER_CUBIC)
    P = [(449, 1060), (449.5, 1030), (451, 1010), (456, 995), (466, 984), (482, 976), (520, 968), (600, 945), (700, 915), (800, 893), (880, 886)] + F.TB_BED1[14:21] + [(1390, 933), (1476, 944), (1400, 962), (1330, 981)] + F.TB_BED1[23:]
    a = poly(P, .5, 1.2)
    z = (cv2.erode(np.uint8(ref[..., 3] > 250), el(8)) > 0) & (poly([(560, 1010), (700, 1000), (650, 1180), (540, 1150)], 0) > .5)
    C = tone_to(np.clip(C, 0, 255), z, ref, z, .8)
    ft = poly(FT_TB, .5)
    a = a * (1 - ft)
    put(TB, s, edgefill(rgba(C, a), 1, 1.2), (hem(a) * (1 - ft) + ft) * 255, 'the same product drawn whole in the boho girl room (same camera), on this bed and in this tone: real folds, no streaks of light, no floating fold')


# ---- modern-country boy: the quilt
# modern-country boy quilt 2 and its yellow: two ways tried here (the quilt of the boho room, the folds of the default spread), neither clean. Nothing is published.


# ---- the beddings
BG_HID = [[(440, 800), (512, 1000), (530, 1021), (600, 1004), (640, 994), (700, 975), (760, 957), (800, 947), (980, 912), (980, 780)]] + F.BG_HID[1:]
BG_T = [([(440, 860), (1000, 860), (1000, 935), (800, 962), (640, 1008), (530, 1034), (440, 1046)], -6, 27)] + F.BG_T


def calm(C, a, z):
    """in a filled zone: no scuffs darker than a crease, one colour"""
    q = lab(C)
    zl = np.median(q[..., 0][(z > .5) & (a > .98)])
    m = (a > .98) & (z < .5) & (np.abs(q[..., 0] - zl) < 7) & (Yg < 1200)          # the drawn cloth in the same light
    t = np.median(q[m], 0)
    lp = blur(q[..., 0] * a, 12) / np.maximum(blur(a, 12), 1e-3)
    d = q[..., 0] - lp
    w = blur(z, 7)[..., None]
    o = q.copy()
    o[..., 0] = lp + np.where(d < 0, d * .3, d * .6)
    o[..., 1:] = t[1:] * .75 + q[..., 1:] * .25
    print('   calm', t.round(1), int(m.sum()))
    return bgr(q * (1 - w) + o * w)


def bg_linen():
    C, a = F.linen(BG, F.BG_BED, BG_HID, BG_T, (3., 10.8))
    return calm(C, a, np.maximum(poly(BG_HID[0], 0), poly([(500, 900), (900, 880), (860, 975), (700, 1010), (560, 1040), (500, 1040)], 0))), a


def bg_bed3():
    C, a = bg_linen()
    put(BG, 'o3-bedding', edgefill(rgba(C, a), 2, 1.4), hem(a) * 255, 'the white scrap between the pillow and the throw is out: the linen of the return shows there')


def bg_bed2():
    keep = F.linen
    got = bg_linen()
    F.linen = lambda *q: got
    F.bg_bed2()
    F.linen = keep


def bb_bed3():
    H_ = [F.BB_HID[0], [(793, 922), (797, 950), (850, 968), (930, 1006), (965, 992), (1100, 977), (1200, 960), (1180, 923), (1080, 878), (950, 863), (840, 878)],
          [(670, 1280), (676, 1200), (687, 1110), (715, 1034), (752, 985), (792, 953), (850, 930), (1000, 925), (1130, 905), (1400, 905), (1400, 1100), (1236, 1100), (1230, 1125), (1205, 1200), (1205, 1360), (670, 1360)]]
    C, a = F.linen(BB, [(x, y + 10 * (1040 < x < 1330 and y < 945)) for x, y in F.BB_BED], H_, [([(740, 860), (1000, 860), (1000, 1000), (740, 1000)], -70, 20), (None, -60, 70), (None, -130, 60), (None, -230, 90), (None, -330, 60), (None, -480, 20)], (2.6, 11.5))
    C = calm(C, a, poly([(500, 860), (1000, 860), (1000, 960), (840, 965), (760, 1000), (700, 1000), (640, 990), (500, 1040)], 0))
    fb = bb_front()
    put(BB, 'o3-bedding', edgefill(rgba(C, a), 2, 1.4), (hem(a) * (1 - fb) + fb) * 255, 'the brown strips between the linen and the throw, under cushion 3, are out')


def bb_bed2():
    fb = bb_front()
    L = np.float32(orig(BB, 'o2-bedding'))
    L[..., 3] *= 1 - poly([(1040, 860), (1040, 911), (1060, 914), (1130, 928), (1180, 930), (1240, 941), (1330, 945), (1330, 860)], .5)
    put(BB, 'o2-bedding', L, np.float32(orig(BB, 'o2-bedding', 'shadow')) * (1 - fb) + 255 * fb, 'no shade on the footboard, as on the throws; the cloth did not change')


def tg_bed2():
    keep = F.tg_linen
    C, a = keep()
    R = poly([(535, 1160), (560, 1163), (600, 1172), (700, 1186), (780, 1194), (850, 1228), (930, 1246), (1000, 1256), (1110, 1293), (1180, 1332), (1225, 1355), (1225, 1410), (1150, 1385), (1030, 1345), (900, 1310), (700, 1255), (535, 1225)], 0) > .5
    k = (a > .98) & ~R & (cv2.dilate(np.uint8(R), el(30)) > 0)
    lo = low(C, k, (6, 18, 54))
    w = blur(np.float32(R), 3)[..., None]
    n_ = blur(np.random.default_rng(4).normal(size=(H, WD)).astype(np.float32), 1.4, .6)[..., None] * 2.5
    C = np.clip(C * (1 - w) + (lo * .93 + n_) * w, 0, 255)
    a = a * (1 - poly([(1120, 940), (1120, 972), (1150, 982), (1200, 992), (1240, 998), (1310, 1003), (1310, 940)], .5))
    F.tg_linen = lambda: (C, a)
    F.tg_bed2()
    F.tg_linen = keep


def tg_basket3():
    s = 'o3-toy-basket'
    L = np.float32(orig(TG, s))
    h = [(759.5, 1260), (770, 1253), (780, 1250), (787, 1249), (786, 1258), (772, 1266.5), (761, 1271.5), (758.5, 1265)]
    a = np.where(poly([(740, 1235), (800, 1235), (800, 1280), (740, 1280)], 0) > .5, poly([(735, 1290), (737, 1274), (746, 1260), (765, 1249), (790, 1242), (820, 1239), (870, 1239), (870, 1300), (735, 1300)], .5), L[..., 3] / 255)
    d = cv2.dilate(np.uint8(poly(h, 0) > .5), el(4)) > 0
    k = (L[..., 3] > 250) & ~d
    n_ = blur(np.random.default_rng(3).normal(size=(H, WD)).astype(np.float32), 1.2, .6)[..., None] * 3
    C = np.where(d[..., None], np.clip(low(L[..., :3], k, (2, 5, 12)) + n_, 0, 255), L[..., :3])
    a = a * (1 - poly(h, .45))
    put(TG, s, np.dstack([C, a * 255]), orig(TG, s, 'shadow'), 'the handle hole is cut clean: no dashed line and no black scraps in it')


def bg_bed1():
    s = 'd-bedding'
    L, S = np.float32(orig(BG, s)), np.float32(orig(BG, s, 'shadow'))
    wall = poly([(926, 780), (1700, 780), (1700, 935), (1384, 955), (1330, 944), (1290, 942), (1150, 922), (1100, 907), (1060, 902), (1000, 906), (960, 911), (935, 914)], .7)
    put(BG, s, np.dstack([L[..., :3], L[..., 3] * (1 - wall)]), S * (1 - wall) + 255 * wall, 'the torn patch of shade on the wall right of the pillows is out of the layer and of the shade; nothing else changed')


# ---- the ledge pairs: on the lines of the wall, seen from below
G1 = dict(sl=.016, x0=1345, posts=[(1122, 1131, 1), (1330, 1340, 0), (1350, 1359, 0), (1558, 1567, -1)], inner=[(1131, 1143, 1), (1549, 1558, -1)], top=342, rails=[(1130, 1331, 362.5, 385), (1358, 1559, 364, 386)], plank=[(1122, 1340, 419.5, 434.5), (1350, 1567, 420, 435.5)], clamp=397, under=7)
G2 = dict(sl=-.019, x0=1335, posts=[(1076, 1086, 1), (1318, 1329, 0), (1338.5, 1349, 0), (1580, 1591, -1)], inner=[(1086, 1098, 1), (1568, 1580, -1)], top=412, rails=[(1085, 1319, 427, 442.5), (1348, 1581, 426, 441.5)], plank=[(1076, 1329, 469, 481), (1338.5, 1591, 469, 480)], clamp=452, under=6)


def ledges(n, s, G, xv, yh):
    L = pre(n, s)
    sl, x0 = G['sl'], G['x0']
    fl = cv2.remap(L[..., :3], Xg, np.float32(Yg + sl * (Xg - x0)), cv2.INTER_CUBIC)          # level
    R = lambda a, b, c, d: [(a, c), (b, c), (b, d), (a, d)]  # noqa: E731
    C, a = np.zeros((H, WD, 3), np.float32), np.zeros((H, WD), np.float32)

    def lay(P, col):
        nonlocal C, a
        m = poly(P, .35)
        C = np.where((m > 0)[..., None], C * (1 - m[..., None]) + col * m[..., None] if 0 else np.where((m > .5)[..., None] | (a < .5)[..., None], col, C), C)
        a = np.maximum(a, m)
    cl = cv2.remap(fl, Xg, np.float32(np.clip(np.minimum(Yg, G['clamp']), G['top'] + 6, None)), cv2.INTER_LINEAR)
    for u, v, d in G['inner']:
        t = G['top']
        lay([(u, t + (1 if d > 0 else 8)), (v, t + (8 if d > 0 else 1)), (v, G['plank'][0][2] + 2), (u, G['plank'][0][2] + 2)], cl * .97)
    for u, v, c, d in G['rails']:
        lay(R(u, v, c, d), fl)
    ct = cv2.remap(fl, Xg, np.float32(np.maximum(Yg, G['top'] + 5)), cv2.INTER_LINEAR)
    for u, v, d in G['posts']:
        lay(R(u, v, G['top'], G['plank'][0][2] + 3), ct)
    for u, v, c, d in G['plank']:
        k = G['under']
        shade = cv2.remap(fl, Xg, np.float32(2 * d - Yg - 1), cv2.INTER_LINEAR) * .5
        lay([(u, d - 1), (v, d - 1), (v - 3 * np.sign(v - 1345), d + k), (u - 3 * np.sign(u - 1345), d + k)], shade)
        lay(R(u, v, c, d), cv2.remap(fl, Xg, np.float32(np.clip(Yg, c + 1.5, d - 2)), cv2.INTER_LINEAR))
    C = edgefill(rgba(C, a), 1, .8)[..., :3]
    f = (x0 - xv) / (Xg - xv)
    my = np.float32(yh + (Yg - yh) * f)
    C, a = cv2.remap(np.float32(C), Xg, my, cv2.INTER_CUBIC), cv2.remap(a, Xg, my, cv2.INTER_LINEAR)
    S = drop(a, 20, 26, 13, .38) * drop(a, 7, 9, 5, .22)
    put(n, s, rgba(np.clip(C, 0, 255), a), S * 255, 'warped onto the lines of the wall (the vanishing point of the frames beside it, horizon 680): the pair rises to the right by about 5-7 degrees; above the horizon no top face shows any more, the underside does; the wall is open behind the rail, one soft shade')


def tb_shelf2():
    ledges(TB, 'o2-bookshelf', G1, -1363, 673)


def bb_shelf1():
    ledges(BB, 'd-bookshelf', G1, -1457, 680)


def bg_shelf1():
    ledges(BG, 'd-bookshelf', G2, -1457, 680)


ITEMS = {k: v for k, v in list(globals().items()) if callable(v) and getattr(v, '__module__', '') == __name__ and k[:3] in ('tg_', 'tb_', 'bg_', 'bb_', 'cb_')}
if __name__ == '__main__':
    for x in sys.argv[1:] or ITEMS:
        cv2.setRNGSeed(14)
        ITEMS[x]()
