"""fb150_w21_curt.py [n:step ..] ($0): the curtains of FB154-FB156 cut from their bought room edits: a hand outline, its edge settled by GrabCut inside a narrow band, colour moved to the
SKU photo, a soft shadow on the wall. The short pair of the children's rooms ends at its sold length (213 cm, hem 0.69 m over the floor) with a hem drawn in code."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_w21_lib import H, SC, W, WD  # noqa: E402
from fb150_w21_solids import save  # noqa: E402

M0, M1, KB = 'modern-country-master-MB0', 'modern-country-master-MB1', 'boho-kitchen-D1'
C1, C2, O1, O2, J1, J2 = 'modern-country-bath-B1', 'modern-country-bath-B2', 'boho-bath-B1', 'boho-bath-B2', 'japandi-bath-B1', 'japandi-bath-B2'
# (n, step): cloth outline, other outlines taken as they are (rod), Lab of the cloth (None: keep) and where to measure it, shadow [dx, dy, blur, k], band
CUT = {
 (M0, 'o4-curtains'): dict(p=[[348, -5], [345, 60], [341, 130], [350, 190], [342, 270], [345, 330], [339, 440], [341, 520], [345, 600], [341, 680], [345, 760], [343, 830], [350, 890], [344, 930], [349, 1000], [349, 1050], [346, 1120], [350, 1180], [355, 1240], [352, 1300], [358, 1340], [372, 1365], [395, 1378], [430, 1376], [463, 1368], [466, 1356], [490, 1351], [512, 1346], [515, 1326], [522, 1320], [526, 1250], [530, 1180], [526, 1128], [517, 1124], [516, 1004], [534, 998], [534, 880], [532, 700], [530, 500], [528, 300], [526, 100], [525, -5]],
                          lab=[None, 1, 14], at=[400, 200, 500, 900], sh=[14, 6, 10, .3], band=6),
 (M1, 'o4-curtains'): dict(p=[[759, -5], [756, 60], [757, 200], [755, 300], [757, 400], [756, 500], [759, 600], [758, 700], [760, 770], [759, 840], [765, 880], [770, 896], [848, 893], [848, 842], [858, 838], [898, 838], [902, 826], [935, 822], [964, 816], [969, 800], [964, 700], [967, 600], [963, 500], [961, 400], [956, 300], [951, 200], [946, 100], [939, 30], [936, -5]],
                          lab=[None, 0, 12.5], at=[790, 100, 930, 800], sh=[13, 5, 9, .3], band=6),
 (KB, 'o4-curtains'): dict(p=[[340, -5], [336, 100], [332, 300], [327, 500], [325, 700], [324, 858], [345, 862], [350, 895], [420, 898], [555, 893], [558, 850], [600, 846], [668, 832], [676, 800], [670, 600], [668, 400], [662, 200], [655, -5]], holes=[[[370, 1047], [450, 1054], [500, 1056], [571, 1057], [570, 1100], [568, 1144], [560, 1147], [545, 1155], [529, 1160], [527, 1101], [520, 1096], [500, 1093], [440, 1083], [383, 1076], [372, 1074]],
                                 [[495, 1145], [498, 1166], [480, 1166], [460, 1161], [440, 1166], [420, 1175], [410, 1168], [430, 1160]], [[601, 1077], [660, 1092], [665, 1095], [603, 1108]], [[633, 1117], [674, 1107], [676, 1130]],
                                 [[597, 1125], [604, 1122], [640, 1134], [652, 1138], [625, 1143], [603, 1150], [592, 1157], [591, 1150]], [[327, 1052], [342, 1050], [346, 1073], [333, 1076], [328, 1077]]],
                          tassels=[[529, 1143, 567, 1180], [420, 1160, 498, 1180], [590, 1136, 677, 1176]], lab=[None, 2.4, 10], at=[360, 100, 640, 800], sh=[13, 5, 9, .3], band=8),
 (C1, 'o4-shower-curtain'): dict(p=[[1543, 230], [1580, 228], [1583, 212], [1615, 210], [1618, 190], [1658, 188], [1661, 165], [1717, 160], [1720, 135], [1770, 133], [1774, 105], [1842, 95], [1848, 300], [1855, 500], [1862, 800], [1868, 1000], [1873, 1250], [1877, 1384], [1795, 1372], [1791, 1341], [1716, 1341], [1711, 1308], [1660, 1306], [1655, 1286], [1612, 1282], [1608, 1261], [1592, 1256], [1583, 1241], [1550, 1217], [1543, 1100], [1541, 800], [1541, 500]],
                                rod=[[1543, 215], [1700, 140], [1840, 62], [1858, 56], [1864, 72], [1852, 84], [1840, 88], [1700, 160], [1550, 232], [1543, 230]], lab=[None, -4.2, 10], at=[1580, 300, 1840, 1100], sh=[10, 5, 9, .25], band=6),
 (C2, 'o4-shower-curtain'): dict(p=[[510, 156], [580, 160], [628, 170], [632, 188], [716, 190], [720, 214], [800, 214], [805, 232], [880, 232], [885, 250], [930, 250], [940, 262], [990, 265], [1000, 279], [1040, 283], [1045, 500], [1050, 800], [1053, 1100], [1050, 1296], [1034, 1306], [1010, 1326], [1005, 1356], [950, 1356], [945, 1374], [885, 1376], [880, 1399], [806, 1401], [800, 1426], [732, 1423], [728, 1453], [665, 1458], [605, 1457], [600, 1486], [468, 1488], [470, 1300], [480, 1000], [490, 700], [500, 400]],
                                bar=[[245, 201, 7], [480, 141, 7.6], [505, 137, 7.8], [540, 138, 7.8], [700, 171, 7], [1050, 273, 6], [1060, 276, 6]], flange=[0, 1], hooks=[[549, 173], [662, 201], [750, 224], [829, 245], [894, 261], [948, 276], [999, 289], [1036, 296]], inset=2, lab=[None, -4.4, 9.6], at=[520, 300, 1030, 1200], sh=[10, 5, 9, .25], band=7),
 (O1, 'o4-shower-curtain'): dict(p=[[1482, 241], [1518, 240], [1520, 222], [1553, 220], [1556, 201], [1595, 200], [1598, 184], [1645, 182], [1650, 159], [1717, 151], [1718, 400], [1722, 700], [1722, 1000], [1728, 1200], [1735, 1378], [1664, 1373], [1660, 1353], [1585, 1346], [1582, 1329], [1535, 1326], [1532, 1307], [1503, 1304], [1500, 1284], [1466, 1276], [1464, 1150], [1466, 1000], [1470, 800], [1474, 500]],
                                rod=[[1463, 232], [1500, 222], [1955, -5], [1992, -5], [1985, 12], [1500, 246], [1482, 253], [1466, 254]], lab=[None, 4, 24.5], at=[1500, 300, 1700, 1200], sh=[12, 5, 10, .28], band=6, dark=1),
 (O1, 'o5-shower-curtain'): dict(p=[[1487, 243], [1520, 241], [1522, 223], [1556, 222], [1560, 203], [1600, 200], [1603, 180], [1645, 178], [1650, 158], [1718, 157], [1718, 300], [1722, 600], [1722, 1000], [1728, 1200], [1734, 1366], [1664, 1363], [1660, 1344], [1587, 1343], [1585, 1323], [1541, 1321], [1538, 1307], [1508, 1298], [1502, 1281], [1467, 1272], [1463, 1100], [1468, 900], [1475, 700], [1482, 400]],
                                rod=[[1463, 232], [1500, 222], [1955, -5], [1992, -5], [1985, 12], [1500, 246], [1482, 253], [1466, 254]], lab=[None, -2.8, 12.5], at=[1500, 300, 1700, 1200], sh=[12, 5, 10, .28], inset=5, hi=.999, band=7, dark=1),
 (O2, 'o4-shower-curtain'): dict(p=[[282, 5], [340, 5], [375, 19], [385, 18], [435, 44], [440, 42], [478, 60], [500, 70], [520, 65], [573, 88], [580, 500], [586, 800], [590, 1000], [595, 1376], [585, 1383], [520, 1377], [484, 1386], [478, 1411], [430, 1403], [398, 1406], [393, 1438], [345, 1438], [330, 1425], [300, 1300], [236, 1200], [240, 1100], [255, 800], [270, 400]],
                                bar=[[388, -4, 10.5], [592, 71, 7.5]], flange=[1], hooks=[[301, 21], [372, 30], [408, 51], [434, 58], [476, 71], [509, 80], [558, 95]], lab=[None, 1.3, 22.5], at=[290, 200, 560, 1100], sh=[12, 5, 10, .28], band=5),
 (O2, 'o5-shower-curtain'): dict(p=[[258, -5], [325, -5], [330, 12], [398, 15], [400, 38], [465, 34], [472, 45], [475, 40], [531, 58], [536, 300], [541, 500], [548, 800], [553, 1000], [555, 1355], [548, 1371], [520, 1377], [484, 1376], [482, 1413], [440, 1413], [405, 1401], [378, 1404], [370, 1438], [352, 1436], [300, 1300], [236, 1200], [240, 1000], [247, 700], [255, 300]],
                                bar=[[388, -4, 10.5], [592, 71, 7.5]], flange=[1], hooks=[[283, 12], [347, 28], [418, 49], [488, 71]], inset=2, lab=[None, -3.6, 10.5], at=[270, 200, 530, 1100], sh=[12, 5, 10, .28], band=7),
 (J1, 'o4-shower-curtain'): dict(p=[[1896, 66], [1950, 70], [2000, 78], [2190, 106], [2202, 112], [2200, 600], [2197, 1244], [2100, 1254], [2100, 1310], [2050, 1313], [1985, 1306], [1980, 1333], [1930, 1339], [1900, 1331], [1877, 1282], [1876, 1200], [1880, 1000], [1886, 600], [1893, 300]], lab=[None, 1.8, 5.2], at=[1910, 200, 2180, 1100], sh=[13, 5, 10, .28], band=7),
 (J2, 'o4-shower-curtain'): dict(p=[[1116, 58], [1170, 62], [1240, 82], [1263, 95], [1275, 500], [1285, 900], [1290, 1300], [1293, 1392], [1246, 1391], [1240, 1415], [1205, 1413], [1200, 1429], [1162, 1433], [1160, 1426], [1115, 1429], [1112, 1448], [1085, 1441], [1083, 1400], [1085, 1300], [1090, 1200], [1098, 1000], [1105, 700], [1112, 300]],
                                rod=[[1085, 26], [1100, 26], [1264, 84], [1264, 97], [1110, 62]], lab=[None, 1.6, 4.8], at=[1120, 200, 1260, 1100], sh=[11, 5, 9, .28], band=7, dark=1),
 ('japandi-work-W0', 'o3-curtains'): dict(p=[[412, -5], [406, 150], [401, 500], [402, 900], [405, 1250], [415, 1420], [430, 1497], [475, 1480], [480, 1452], [570, 1440], [575, 1410], [612, 1410], [610, 1385], [645, 1385], [650, 1350], [690, 1355], [695, 1330], [740, 1310], [735, 1260], [725, 1200], [712, 900], [705, 450], [708, 130], [705, 98], [650, 68], [600, 48], [540, 24], [500, 12], [480, -5]], lab=[None, None, None], at=[420, 400, 690, 1200], sh=[13, 5, 10, .28], band=6),
 ('boho-work-W0', 'o3-curtains'): dict(p=[[374, -5], [352, 700], [345, 1200], [341, 1432], [440, 1394], [600, 1326], [600, 1200], [598, 700], [590, -5]], under=[[430, 1190], [606, 1190], [606, 1440], [430, 1440]], tassels=[[325, 0, 372, 700], [318, 700, 350, 1440]], hemline=[[346, 1432], [440, 1392], [600, 1324]], lab=[None, None, None], at=[380, 100, 560, 1100], sh=[13, 5, 10, .28], band=5, calm=1),
 ('mediterranean-work-W0', 'o3-curtains'): dict(p=[[603, 22], [620, 12], [655, 14], [665, 22], [690, 14], [725, 20], [740, 12], [790, 18], [812, 14], [850, 20], [870, 13], [905, 16], [924, 24], [925, 870], [905, 884], [886, 891], [858, 912], [852, 925], [855, 942], [877, 952], [877, 1296], [840, 1303], [800, 1297], [780, 1304], [735, 1298], [700, 1303], [660, 1296], [620, 1294], [594, 1284], [596, 900]], lab=[None] * 3, at=[620, 100, 900, 800], sh=[10, 5, 9, .25], band=5),
 ('modern-country-work-W0', 'o3-curtains'): dict(p=[[430, -5], [415, 505], [407, 734], [399, 1071], [396, 1300], [410, 1461], [480, 1446], [502, 1407], [567, 1395], [586, 1354], [618, 1361], [624, 1328], [664, 1316], [667, 1300], [649, 1262], [640, 918], [633, 459], [621, 69], [613, 23], [590, 10], [560, -5]], lab=[None] * 3, at=[430, 100, 610, 1200], calm=2, sh=[12, 5, 9, .25], band=5),
 (O1, 'o3-shower-curtain'): dict(p=[[1475, 247], [1471, 520], [1462, 910], [1455, 1259], [1484, 1274], [1486, 1294], [1530, 1298], [1534, 1324], [1582, 1326], [1586, 1346], [1654, 1350], [1658, 1368], [1680, 1372], [1725, 1365], [1719, 1040], [1717, 650], [1712, 153], [1702, 153], [1651, 156], [1649, 178], [1608, 176], [1605, 192], [1578, 195], [1556, 202], [1553, 218], [1524, 224], [1514, 240]],
                                 rod=[[1463, 232], [1500, 222], [1955, -5], [1992, -5], [1985, 12], [1500, 246], [1482, 253], [1466, 254]], lab=[None] * 3, at=[1500, 300, 1700, 1200], sh=[12, 5, 10, .28], band=5, dark=1, inset=2),
 (C1, 'o3-shower-curtain'): dict(p=[[1542, 247], [1537, 429], [1540, 910], [1549, 1229], [1585, 1233], [1588, 1252], [1608, 1252], [1610, 1268], [1654, 1270], [1657, 1294], [1706, 1295], [1709, 1324], [1778, 1326], [1782, 1359], [1872, 1382], [1865, 975], [1852, 650], [1845, 260], [1839, 101], [1819, 117], [1787, 120], [1767, 137], [1722, 143], [1715, 163], [1670, 172], [1657, 189], [1611, 205], [1579, 221], [1553, 237]],
                                 rod=[[1535, 226], [1700, 140], [1840, 62], [1858, 52], [1866, 66], [1852, 84], [1840, 88], [1700, 164], [1550, 245], [1535, 245]], lab=[None] * 3, at=[1580, 300, 1840, 1100], sh=[10, 5, 9, .25], band=5, inset=1),
 ('mediterranean-bath-B2', 'o3-shower-curtain'): dict(p=[[751, 48], [842, 64], [843, 89], [910, 87], [912, 115], [982, 122], [985, 147], [1051, 150], [1054, 172], [1115, 175], [1118, 191], [1170, 204], [1174, 893], [1175, 1333], [1120, 1348], [1066, 1360], [1065, 1386], [994, 1384], [992, 1409], [918, 1409], [916, 1441], [840, 1439], [836, 1479], [740, 1479], [737, 893], [748, 255]],
                                 rod=[[700, -5], [728, -5], [1180, 186], [1180, 198], [1172, 198]], lab=[None] * 3, at=[760, 200, 1150, 1300], sh=[-12, 5, 10, .24], band=5),
}


def edit(n, s):
    import fb148_cut as FC
    return FC.edit_full(W.load_cfg(f'{SC}/fb148/{n}/cfg.json'), s)[0].astype(np.uint8)


def poly(P, q=2):
    m = np.zeros(((H + 80) * q, WD * q), np.uint8)
    cv2.fillPoly(m, [np.int32((np.float32(P) + (0, 40)) * q)], 255)
    return cv2.resize(m, (WD, H + 80), interpolation=cv2.INTER_AREA)[40:-40] > 127


def settle(E, m, b):
    """the edge of a hand outline moved to the edge in the picture, at most b px"""
    ys, xs = np.nonzero(m)
    r = (slice(max(ys.min() - 3 * b, 0), min(ys.max() + 3 * b, H)), slice(max(xs.min() - 3 * b, 0), min(xs.max() + 3 * b, WD)))
    k = np.ones((2 * b + 1, 2 * b + 1), np.uint8)
    a = m[r].astype(np.uint8)
    pad = cv2.copyMakeBorder(a, 60, 60, 60, 60, cv2.BORDER_REPLICATE)
    fg, bg = cv2.erode(pad, k)[60:-60, 60:-60], 1 - cv2.dilate(pad, k)[60:-60, 60:-60]
    g = np.where(fg > 0, 1, np.where(bg > 0, 0, np.where(a > 0, 3, 2))).astype(np.uint8)
    cv2.setRNGSeed(1)
    # colour models from the neighbourhood only
    cv2.grabCut(E[r].copy(), g, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    o = np.zeros_like(m)
    q = ((g == 1) | (g == 3)).astype(np.uint8)
    q = cv2.morphologyEx(cv2.morphologyEx(q, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    o[r] = q > 0
    return o


def calm(m, inset=0, hi_=.90):
    ys = np.nonzero(m.sum(1) > 40)[0]
    y0, y1 = ys.min(), ys.max()
    n = y1 - y0 + 1
    out = m.copy()
    for side in (0, 1):
        e = np.float32([(np.nonzero(m[y])[0][0] if side == 0 else np.nonzero(m[y])[0][-1]) if m[y].any() else np.nan for y in range(y0, y1 + 1)])
        lo, hi = int(n * .10), int(n * (hi_ if side else .90))                    # not the stepped top and hem
        t = np.arange(lo, hi)
        w = np.ones(len(t), bool)
        for _ in range(4):                                      # one smooth curve through the edge, teeth left out
            p = np.polyfit(t[w], e[lo:hi][w], 4)
            w = np.abs(np.polyval(p, t) - e[lo:hi]) < 3.5
            if w.sum() < 60:
                w[:] = True
                break
        for i in t:
            x = int(round(np.polyval(p, i))) + (inset if side == 0 else -inset)
            r = out[y0 + i]
            if side == 0:
                r[:x] = False
                r[x:x + 30] = True
            else:
                r[x + 1:] = False
                r[max(x - 30, 0):x + 1] = True
    return out


def tone(c, a, lab, at, con=1.):
    L = cv2.cvtColor(c / 255, cv2.COLOR_BGR2LAB)
    x0, y0, x1, y1 = at
    md = np.median(L[y0:y1, x0:x1][a[y0:y1, x0:x1] > .9], 0)
    for i in range(3):
        if lab[i] is not None:
            L[..., i] += lab[i] - md[i]
    if con != 1:                       # softer folds: a dark cloth taken as the ground of a light one
        for i in range(3):
            L[..., i] = lab[i] + (L[..., i] - lab[i]) * con
    print('   cloth', md.round(1), '->', lab)
    return np.clip(cv2.cvtColor(L, cv2.COLOR_LAB2BGR) * 255, 0, 255)


def shade(a, sh):
    dx, dy, b, k = sh
    S = 1 - k * cv2.GaussianBlur(cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (WD, H), borderMode=cv2.BORDER_REPLICATE), (0, 0), b)
    return S * (1 - .35 * k * cv2.GaussianBlur(cv2.warpAffine(a, np.float32([[1, 0, 3], [0, 1, 2]]), (WD, H), borderMode=cv2.BORDER_REPLICATE), (0, 0), 3))


def bar(c, a, q):
    """the rod whole from end to end, its wall plates, and a hook from every hole of the cloth up to a ring on the rod, in code (4x)"""
    k, P = 4, np.float32(q['bar'])
    hh = 340
    T, A = np.zeros((hh * k, WD * k, 3), np.float32), np.zeros((hh * k, WD * k), np.float32)
    pad = 40 * k                                                     # what lies over the upper margin is drawn too, then cut off
    T, A = np.pad(T, ((pad, 0), (0, 0), (0, 0))), np.pad(A, ((pad, 0), (0, 0)))
    pt = lambda x, y: (int(round(x * k)), int(round(y * k + pad)))  # noqa: E731
    def line(p0, p1, w, col):
        cv2.line(T, pt(*p0), pt(*p1), col, max(int(round(w * k)), 1), cv2.LINE_AA)
        cv2.line(A, pt(*p0), pt(*p1), 1., max(int(round(w * k)), 1), cv2.LINE_AA)
    N = 900
    s_ = np.r_[0, np.cumsum(np.hypot(*np.diff(P[:, :2], axis=0).T))]
    t = np.linspace(0, s_[-1], N)
    X, Y, R = (np.interp(t, s_, P[:, i]) for i in range(3))
    X, Y = (np.convolve(np.pad(v, 12, mode='reflect', reflect_type='odd'), np.ones(25) / 25, 'valid') for v in (X, Y))
    for e in (-.0,):
        for v, col in ((0, (17, 20, 23)),):
            for i in range(N):
                cv2.circle(T, pt(X[i], Y[i]), int(R[i] * k), col, -1, cv2.LINE_AA)
                cv2.circle(A, pt(X[i], Y[i]), int(R[i] * k), 1., -1, cv2.LINE_AA)
    for off, w, col in ((-.55, .42, (44, 50, 56)), (-.42, .16, (92, 100, 108)), (.6, .35, (30, 36, 44))):     # the light on a round bronze-black bar: from above, a little back from the wall
        for i in range(N - 1):
            line((X[i], Y[i] + off * R[i]), (X[i + 1], Y[i + 1] + off * R[i + 1]), w * R[i], col)
    for e in q.get('flange', []):
        x, y, r = P[-1 if e else 0]
        for g, col in ((2.0, (16, 19, 22)), (1.65, (38, 43, 48)), (1.35, (20, 23, 26))):
            for Z, cc in ((T, col), (A, 1.)):
                cv2.ellipse(Z, pt(x, y), (int(r * .62 * g * k), int(r * g * k)), 0, 0, 360, cc, -1, cv2.LINE_AA)
    for x, y in q['hooks']:
        i = int(np.argmin(np.abs(X - x)))
        yr, r = (Y[i], R[i]) if X.min() <= x <= X.max() else (P[0, 1] + (x - P[0, 0]) * (P[1, 1] - P[0, 1]) / (P[1, 0] - P[0, 0]), P[0, 2])
        for Z, cc in ((T, (70, 78, 86)), (A, 1.)):
            cv2.ellipse(Z, pt(x, yr), (int(r * .42 * k), int((r + 2) * k)), 0, 0, 360, cc, int(1.7 * k), cv2.LINE_AA)
        line((x, yr + r + 1), (x + .6, y - 1), 1.9, (46, 52, 58))
        line((x - .5, yr + r + 1), (x + .1, y - 1), .7, (120, 128, 136))
    T, A = T[pad:], A[pad:]
    A = cv2.resize(np.clip(A, 0, 1), (WD, hh), interpolation=cv2.INTER_AREA)[..., None]
    T = cv2.resize(T, (WD, hh), interpolation=cv2.INTER_AREA) / np.maximum(A, 1e-3)
    c, a = c.copy(), a.copy()
    al = a[:hh, :, None]
    z = A + al * (1 - A)
    c[:hh] = (np.clip(T, 0, 255) * A + c[:hh] * al * (1 - A)) / np.maximum(z, 1e-3)
    a[:hh] = z[..., 0]
    return c, a


def curtain(n, s):
    q = CUT[(n, s)]
    E = edit(n, s)
    if q.get('under'):                   # a basket stands before the cloth: the folds go on down behind it
        u = cv2.GaussianBlur(poly(q['under']).astype(np.float32), (0, 0), 3)[..., None]
        yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
        E = (E * (1 - u) + cv2.remap(E, xx, 2 * 1185 - yy, cv2.INTER_LINEAR) * u * .93).astype(np.uint8)
    m = settle(E, poly(q['p']), q['band'])
    if 'shower' in s or q.get('calm') == 2:                    # a side edge of a hanging cloth is a calm line: no teeth
        keep = cv2.dilate(poly(q['p']).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
        m = calm(m, q.get('inset', 0), q.get('hi', .90)) & keep          # the calm side edge never runs past the hem or over the floor
        m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)) > 0
    for h in q.get('holes', []):         # what is seen of the cloth under a table, between the legs: each opening by hand
        m |= poly(h)
    if q.get('tassels'):                 # light tassels on the dark floor
        from fb150_w21_lib import room
        R = room(n, skip=['curtains'], light=False)
        d = cv2.cvtColor(E.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)[..., 0] - cv2.cvtColor(R.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)[..., 0]
        for x0, y0, x1, y1 in q['tassels']:
            dd = cv2.GaussianBlur(np.abs(d) if 'work' in n else d, (0, 0), .6)
            m[y0:y1, x0:x1] |= dd[y0:y1, x0:x1] > 13
    if q.get('under'):
        m = np.where(poly(q['under']), poly(q['p']), m)
        yy, xx = np.mgrid[0:H, 0:WD]
        P = np.float32(q['hemline'])
        y = np.interp(xx[0], P[:, 0], P[:, 1])[None] + 2.5 * np.sin(xx / 6.)
        m &= (yy < y) | (xx < P[0, 0])
        E = (E * (1 - .16 * np.clip((yy - y + 26) / 2 + .5, 0, 1) * (xx > P[0, 0]))[..., None]).astype(np.uint8)
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), .8)
    c = tone(E.astype(np.float32), a, q['lab'], q['at'])
    if q.get('bar'):
        c, a = bar(c, a, q)
    if q.get('rod'):
        r = poly(q['rod'])
        if q.get('dark'):            # a dark rod on a light ceiling, and its hooks
            g = cv2.cvtColor(E.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)[..., 0]
            rr = r & (g < np.median(g[cv2.dilate(r.astype(np.uint8), np.ones((41, 41), np.uint8)).astype(bool) & ~r & ~m]) - 11)
            rr = cv2.morphologyEx(rr.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)) > 0
        else:
            rr = settle(E, r, 4)
        ra = cv2.GaussianBlur((rr & ~m).astype(np.float32), (0, 0), .7)
        c = np.where((a < .5)[..., None], E, c)
        a = np.maximum(a, ra)
    save(n, s, np.dstack([c, a]), shade(a, q['sh']), 'fb150_w21_curt.py', dict(method='hand outline on the bought room edit, edge settled in the picture', edit=s))


def hem(x, x0, y0, k):
    return y0 + k * (x - x0)


def pair(n):
    """the short pair: left panel to its sold length, right panel straight beside the window, its lower end behind the pillows; nordic: the window that the old blind covered comes from the edit"""
    s = 'o4-roman-blind'
    B_ = 'boho-boy-K-boy'
    E, R = edit(n, s).astype(np.float32), edit(B_, s).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    L, S = np.zeros((H, WD, 4), np.float32), np.ones((H, WD), np.float32)
    nordic = n != B_
    a0, a1 = 290, 545                  # the lamp of the boho room out of the cloth: the fine weave from above it on the light that runs from over it to under it
    lo = cv2.GaussianBlur(R, (0, 0), sigmaX=1.2, sigmaY=16)
    t = np.linspace(0, 1, a1 - a0)[:, None, None]
    base = lo[a0 - 40, 760:850][None] * (1 - t) + lo[a1 + 40, 760:850][None] * t
    fine = (R - lo)[a0 - 40 - (a1 - a0):a0 - 40, 760:850] if a0 - 40 - (a1 - a0) >= 0 else (R - lo)[2:2 + (a1 - a0), 760:850]
    R[a0:a1, 760:850] = np.clip(base + fine, 0, 255)
    left = [[-5, -5], [246, -5], [248, 200], [251, 600], [254, 880], [254, 900], [-5, 900]] if not nordic else [[-5, -5], [303, -5], [308, 200], [312, 500], [316, 800], [318, 900], [-5, 900]]
    right = [[619, -5], [617, 200], [613, 500], [608, 814], [608, 900], [835, 900], [833, 780], [832, 560], [828, 300], [826, -5]]
    y = hem(xx, 0, 878, -.07)                                             # 0.69 m over the floor along the window wall
    y = y + 2.2 * np.sin(xx / 17.) + 1.2 * np.sin(xx / 7.3 + 1)            # the folds
    for k, P in ((0, left), (1, right)):
        src = R if k else E
        m = poly(P)
        if k:
            c = src.copy()                                                 # the pillows of the edit cover its lower end: the cloth goes on down
            c[806:900, 590:850] = src[790:806, 590:850].mean(0)[None] * (1 + np.random.default_rng(2).normal(0, .012, (94, 260, 1)))
        else:
            c = src
            m = settle(src.astype(np.uint8), m, 5) & poly([[-5, -5], [340, -5], [340, 905], [-5, 905]])
            e = [int(np.nonzero(r[:360])[0].max()) if r[:360].any() else 0 for r in m[:905]]
            e = np.polyval(np.polyfit(np.arange(150, 850), e[150:850], 2), np.arange(H))
            m = m | ((xx > 20) & (xx < e[:, None]) & (xx > e[:, None] - 40) & (yy < 905))
            m &= xx <= e[:, None] + .5
        a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), .8) * np.clip(y - yy + .5, 0, 1)
        a[:, :3] = a[:, 3:4]
        lab = [[None, 7, 21], [None, 7, 21]][k] if not nordic else [[None, 2.6, 9.5], [72, 3, 10.5]][k]
        at = [20, 60, 230, 780] if not k else [625, 60, 820, 780]
        c = tone(c.astype(np.float32), m.astype(np.float32), lab, at, .5 if nordic and k else 1.)
        band = np.clip((yy - (y - 27)) / 2 + .5, 0, 1)                     # the double cloth of the 5 cm hem and its seam
        c = c * (1 - .10 * band - .10 * np.exp(-((yy - y + 27) / 1.2) ** 2))[..., None]
        S *= shade(a, [10, 5, 9, .22]) if k else 1 - .2 * cv2.GaussianBlur(cv2.warpAffine(a, np.float32([[1, 0, 9], [0, 1, 4]]), (WD, H), borderMode=cv2.BORDER_REPLICATE), (0, 0), 8) * np.clip((yy - 760) / 30, 0, 1)
        A = a[..., None]
        z = A + L[..., 3:] * (1 - A)
        L[..., :3] = (c * A + L[..., :3] * L[..., 3:] * (1 - A)) / np.maximum(z, 1e-3)
        L[..., 3:] = z
    # nordic: the slot now lies UNDER the bed (z 5): the cloth goes on down behind whatever pillows stand there
    save(n, s, L, S, 'fb150_w21_curt.py', dict(method='panels of the bought room edits at the sold length, hem in code' + ('; right panel from the boho boy edit in this colour' if nordic else ''), edit=s))


if __name__ == '__main__':
    w = sys.argv[1:]
    for n, s in [k for k in CUT if k[0] not in (J1, J2)]:          # charcoal dropped by QA round 16: the SKU has eyelets
        if not w or f'{n}:{s}' in w or n in w:
            print(n, s, flush=True)
            curtain(n, s)
    for n in ('boho-boy-K-boy', 'nordic-girl-K-girl'):
        if not w or n in w or f'{n}:o4-roman-blind' in w:
            print(n, 'pair', flush=True)
            pair(n)
