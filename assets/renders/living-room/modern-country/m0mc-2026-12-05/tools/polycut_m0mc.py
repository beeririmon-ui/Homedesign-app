"""polycut_m0mc.py: masks of M0-MC from hand polygons (read off a 50 px grid of the final hero) snapped by GrabCut in a band, 0 tokens.
  python3.12 -I -B polycut_m0mc.py <hero.png> <masks_dir>
sure FG = the polygon eroded by `e` px, sure BG = outside the polygon dilated by `d` px, the band between: probable FG inside, probable
BG outside; GrabCut 6 iterations on the polygon's box plus a margin. Overwrites <masks_dir>/<name>.png for the names below, keeps the
others from masks_m0mc.py, and rewrites review.jpg."""
import json, sys
import numpy as np, cv2

W, H = 2720, 1530
P = {  # name: ([polygons], erode, dilate)
    'floor-lamp': ([[(345, 610), (482, 610), (524, 772), (303, 772)], [(393, 772), (449, 772), (449, 1352), (393, 1352)],
                    [(342, 1366), (372, 1349), (470, 1349), (502, 1368), (497, 1394), (347, 1394)]], 6, 12),
    'curtain-L': ([[(1698, 138), (1862, 138), (1868, 600), (1890, 1356), (1705, 1362), (1699, 800)]], 10, 12),
    'curtain-R': ([[(2236, 138), (2410, 138), (2413, 1140), (2236, 1140)]], 10, 12),
    'floral-L': ([[(608, 921), (872, 904), (856, 1125), (650, 1141)]], 10, 10),
    'chenille': ([[(839, 977), (1078, 977), (1117, 1140), (859, 1143)]], 10, 10),
    'floral-R': ([[(1411, 899), (1644, 921), (1611, 1138), (1328, 1127)]], 10, 10),
    'waffle': ([[(583, 1150), (600, 1100), (878, 943), (1394, 943), (1640, 1090), (1655, 1160), (1688, 1352), (1500, 1342),
                 (600, 1322), (578, 1302), (575, 1190)]], 10, 10),
    'throw': ([[(2156, 1040), (2205, 985), (2260, 975), (2330, 985), (2440, 1000), (2468, 1040), (2445, 1080), (2432, 1160),
                (2650, 1160), (2690, 1250), (2680, 1490), (2340, 1490), (2330, 1290), (2232, 1346), (2160, 1342)]], 8, 10),
    'runner': ([[(859, 1221), (1156, 1221), (1150, 1500), (853, 1502)]], 8, 10),
    'candles': ([[(917, 1193), (1003, 1193), (1003, 1268), (917, 1268)], [(945, 1106), (972, 1106), (972, 1205), (945, 1205)],
                 [(1015, 1193), (1110, 1193), (1110, 1251), (1015, 1251)], [(1050, 1074), (1080, 1074), (1080, 1200), (1050, 1200)]], 4, 8),
    'tray': ([[(1167, 1240), (1200, 1220), (1410, 1218), (1446, 1250), (1420, 1284), (1190, 1286)]], 5, 8),
    'bowl': ([[(1206, 1195), (1250, 1185), (1360, 1185), (1402, 1196), (1350, 1254), (1255, 1254)]], 5, 8),
    'rug': ([[(344, 1436), (2000, 1436), (2045, 1530), (294, 1530)]], 10, 14),
    'sofa': ([[(506, 1050), (520, 1016), (583, 1010), (610, 935), (1400, 930), (1640, 925), (1700, 1010), (1722, 1040), (1722, 1360),
               (1705, 1432), (1672, 1432), (1660, 1380), (560, 1380), (561, 1432), (528, 1432), (506, 1360)]], 8, 12),
    'table': ([[(617, 1222), (1520, 1222), (1520, 1386), (617, 1386)], [(648, 1380), (702, 1380), (702, 1530), (648, 1530)],
               [(737, 1380), (780, 1380), (780, 1518), (737, 1518)], [(1415, 1380), (1446, 1380), (1446, 1518), (1415, 1518)],
               [(1437, 1380), (1491, 1380), (1491, 1530), (1437, 1530)]], 6, 10),
    'armchair': ([[(2208, 990), (2420, 990), (2470, 1120), (2720, 1100), (2720, 1530), (2290, 1530), (2270, 1440), (2212, 1420)]], 10, 14),
}


def cut(im, polys, e, d):
    pm = np.zeros((H, W), np.uint8)
    for p in polys: cv2.fillPoly(pm, [np.int32(p)], 1)
    ys, xs = np.nonzero(pm); m = 30
    x0, y0, x1, y1 = max(xs.min() - m, 0), max(ys.min() - m, 0), min(xs.max() + m, W), min(ys.max() + m, H)
    sub = pm[y0:y1, x0:x1]
    g = np.full(sub.shape, cv2.GC_PR_BGD, np.uint8); g[sub > 0] = cv2.GC_PR_FGD
    g[cv2.erode(sub, np.ones((2 * e + 1, 2 * e + 1), np.uint8)) > 0] = cv2.GC_FGD
    g[cv2.dilate(sub, np.ones((2 * d + 1, 2 * d + 1), np.uint8)) == 0] = cv2.GC_BGD
    bg, fg = np.zeros((1, 65)), np.zeros((1, 65))
    try:
        cv2.grabCut(im[y0:y1, x0:x1].copy(), g, None, bg, fg, 6, cv2.GC_INIT_WITH_MASK)
    except cv2.error:
        pass
    out = np.zeros((H, W), np.uint8); out[y0:y1, x0:x1] = np.isin(g, [cv2.GC_FGD, cv2.GC_PR_FGD])
    out = cv2.morphologyEx(out, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(out)
    if n > 2:
        big = st[1:, cv2.CC_STAT_AREA].max(); out = np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 0.01 * big]).astype(np.uint8)
    ff = np.pad(out, 1).copy(); cv2.floodFill(ff, None, (0, 0), 1); return out | (1 - ff[1:-1, 1:-1])


if __name__ == '__main__':
    hero, md = sys.argv[1:3]; im = cv2.imread(hero); res = {}
    for k, (polys, e, d) in P.items():
        m = cut(im, polys, e, d); cv2.imwrite(f'{md}/{k}.png', m * 255); res[k] = int(m.sum())
    for k in ('floral-L', 'floral-R'):   # the chenille lies over the left floral's right edge: the floral is what the chenille leaves
        pass
    ch = cv2.imread(f'{md}/chenille.png', 0) > 0
    fl = cv2.imread(f'{md}/floral-L.png', 0) > 0; cv2.imwrite(f'{md}/floral-L.png', (fl & ~ch).astype(np.uint8) * 255)
    rv = im.copy(); names = ['pendant', 'floor-lamp', 'sconce-L', 'sconce-R', 'picture-light', 'frames', 'wall-decor', 'curtain-L',
                             'curtain-R', 'vase', 'basket'] + [k for k in P if k not in ('floor-lamp', 'curtain-L', 'curtain-R')]
    for i, k in enumerate(names):
        m = (cv2.imread(f'{md}/{k}.png', 0) > 0).astype(np.uint8)
        c = [(0, 0, 255), (0, 255, 0), (255, 0, 0), (0, 255, 255), (255, 0, 255), (255, 255, 0)][i % 6]
        cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(rv, cs, -1, c, 2)
    cv2.imwrite(f'{md}/review.jpg', cv2.resize(rv, (1360, 765), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(json.dumps(res))
