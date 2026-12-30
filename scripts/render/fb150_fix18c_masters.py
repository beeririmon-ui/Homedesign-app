"""fb150_fix18c_masters.py [name ..] ($0, code only): the master bedrooms of the six houses: options of the bed that showed a hole, a scrap or a neighbour when another cushion, throw or bedding was chosen.
Pictures come only from our own layers. Results go to $HD_SCRATCH/out/<name>/ and are published by fb150_fix18c_publish.py."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_fix18_lib import H, WD, bgr, clear_shadow, fill, g, lab, near, poly, xx, yy  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SC = os.environ['HD_SCRATCH']
F = 'assets/renders/fb148-2026-12-25/'
J0, J1, N8, B1 = F + 'japandi-master/%s/MB0/', F + 'japandi-master/%s/MB1/', F + 'nordic-master/%s/MB1/', F + 'boho-master/%s/MB1/'
C3, N3, W0, W1 = 'assets/renders/master/modern-country/fb130-2026-12-20/%s/MB1/', 'assets/renders/master/nordic/fb128-2026-12-19/%s/MB1/', 'assets/renders/master/warm-modern/stage1-2026-11-17/%s/', 'assets/renders/master/warm-modern/mb1-2026-11-19/%s/'
el = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))  # noqa: E731
er = lambda a, k: cv2.erode((a > .97).astype(np.uint8), el(k)).astype(np.float32)  # noqa: E731
P_COCO, P_FLAX, P_PURE = 'pillowcases/pillowcases-cj-linen-pair-coconut-button', 'pillowcases/pillowcases-aliexpress-french-flax-linen-envelope-50x70', 'pillowcases/pillowcases-cj-pure-linen-envelope-pair-48x74'
B_GAUZE, B_SHEET, B_DUNE = 'bedding/bedding-cj-cotton-linen-gauze-cover-natural-220x240', 'bedding/bedding-cj-plain-linen-flat-sheet-raw-jute-260x280', 'bedding/bedding-cj-muslin-cotton-duvet-dune'


def rd(root, name, sh=None):
    L = cv2.imread(f'{REPO}/{root % "layers"}{name}.png', -1).astype(np.float32)
    S = cv2.imread(f'{REPO}/{root % "shadows"}{sh or name}.png', -1)
    S = S[..., 0] if S.ndim == 3 else S
    return L[..., :3].copy(), L[..., 3] / 255, S.astype(np.float32) / 255


def save(key, frame, slot, root, name, c, a, S, how, step=None, sh=None):
    d = f'{SC}/out/{key}'
    os.makedirs(d, exist_ok=True)
    q = np.dstack([np.clip(c, 0, 255), np.where(a < .02, 0, a).clip(0, 1) * 254.99]) + .5
    q[q[..., 3] < 1] = 0
    cv2.imwrite(d + '/layer.png', q.astype(np.uint8))
    s = np.clip(S * 255 + .5, 0, 255).astype(np.uint8)
    s[s > 252] = 255
    cv2.imwrite(d + '/shadow.png', s)
    json.dump(dict(frame=frame, slot=slot, step=step, source=f'{root % "layers"}{name}.png', source_shadow=f'{root % "shadows"}{sh or name}.png', what=how), open(d + '/row.json', 'w'))


def japandi_pillow(key, name, step, extra=None, detail=1.):
    """hole behind the default cushion closed with the inner halves of the default pair (they have no buttons there), in the colour and light of this cloth"""
    c, a, S = rd(J0, name)
    dc, da, _ = rd(J0, P_COCO)
    zone = poly([[1165, 770], [1290, 770], [1355, 735], [1395, 735], [1500, 770], [1660, 770], [1660, 1045], [1165, 1045]], 0)
    sure = er(a, 13)
    q, d = lab(c), lab(dc)
    cloth = lambda x: (sure > 0) & (q[..., 0] > 25) & x  # noqa: E731
    gap = poly([[1361, 780], [1353, 850], [1353, 930], [1368, 1015], [1378, 1015], [1390, 940], [1390, 860], [1378, 780]], 1.5)     # the wood between the pillows
    on = ((da > .97) & (d[..., 0] > 38) & (gap < .1)).astype(np.float32)
    lo = g(d[..., 0] * on, 9) / np.maximum(g(on, 9), 1e-3)
    d[..., 0] = np.where((gap < .5) & (g(on, 9) > .05), np.maximum(d[..., 0], lo - 17), d[..., 0])
    o = d.copy()
    seam = 1364.
    for side in (xx < seam, xx >= seam):
        ref = cloth(side) & (yy > 850) & (yy < 955) & ((xx < 1140) & (xx > 1020) if side[0, 0] else (xx > 1635) & (xx < 1700))
        m, t = np.median(d[ref], 0), np.median(q[ref], 0)
        s = np.clip(t[0] / m[0], .3, 1.) * detail
        v = np.dstack([(d[..., 0] - m[0]) * s + t[0], t[1] + (d[..., 1] - m[1]) * .5, t[2] + (d[..., 2] - m[2]) * .5])
        cl = np.maximum(np.clip((d[..., 0] - 30) / 12, 0, 1), 1 - gap)[..., None]                    # not the wood between the pillows
        o = np.where(side[..., None], v * cl + d * (1 - cl), o)
    f = bgr(o)
    hole = cv2.morphologyEx(((zone > 0) & (da > .97) & (a < .97)).astype(np.uint8), cv2.MORPH_OPEN, el(9))
    k = cv2.dilate(hole, el(21)).astype(np.float32) * (zone > 0) * (1 - sure * (cv2.dilate(hole, el(13)) < 1))
    if extra is not None:
        k = np.maximum(k, poly(extra, 6) * da)
    bad = g(k, 1.2) * da
    scrap = poly([[930, 988], [1018, 988], [1018, 1040], [930, 1040]], .5)               # a loose scrap on the duvet
    al = np.where(k > .02, np.maximum(a * (1 - k), da), a)
    c2 = c * (1 - bad[..., None]) + f * bad[..., None]
    c2 = np.where(((a < .5) & (k > .02))[..., None], f, c2)
    w = np.clip(1 - cv2.distanceTransform((k < .5).astype(np.uint8), cv2.DIST_L2, 5) / 26, 0, 1)[..., None] * (sure > 0)[..., None] * da[..., None]
    c2 = c2 * (1 - w) + f * w                                                    # the join runs out over 26 px
    al = al * (1 - scrap)
    save(key, 'japandi-master-MB0', 'pillowcases', J0, name, c2, al, S, 'both pillows whole behind any cushion', step)


def j0_pillow2():
    japandi_pillow('j0_pillow2', P_FLAX, 'o2-pillowcases')


def j0_pillow3():
    japandi_pillow('j0_pillow3', P_PURE, 'o3-pillowcases', [[1535, 830], [1625, 830], [1625, 925], [1535, 925]], .7)


def japandi_bedding(key, name, step, fine):
    c, a, S = rd(J0, name)
    dc, da, _ = rd(J0, B_GAUZE)
    body = cv2.morphologyEx((np.maximum(da, a * (yy > 1000)) > .5).astype(np.uint8), cv2.MORPH_CLOSE, el(61)).astype(np.float32)
    dn = lab(near(dc, er(da, 5), .5, 5))
    q = lab(c)
    glow = cv2.dilate((q[..., 0] * (a > .5) > 90).astype(np.uint8), el(31)) > 0
    core = poly([[1175, 930], [1690, 930], [1690, 1075], [1175, 1075]], 0) > 0
    sure = er(a, 15) * (1 - (glow & core)) * (yy > 950)
    top = (yy < 1062) & (yy > 940)
    k = top * (1 - sure) * body * (poly([[900, 930], [1840, 930], [1840, 1075], [900, 1075]], 0) > 0)
    ref = (sure > 0) & (da > .97) & (yy > 965) & (yy < 1045) & (xx > 1000) & (xx < 1160)
    m, t = np.median(dn[ref], 0), np.median(q[ref], 0)
    lo = np.dstack([g(dn[..., i], 4) for i in range(3)])
    v = t + (lo - m) * np.float32([.95, .5, .5]) + (dn - lo) * np.float32([fine, .3, .3])
    f = bgr(v)
    al = np.where((yy < 1062), a * (body > 0) * (yy > 940), a)
    al = np.where(yy < 1062, np.maximum(al, k * body), al)
    al = al * np.where(yy < 1062, g(body, .8), 1)
    w = np.clip(1 - cv2.distanceTransform((k < .5).astype(np.uint8), cv2.DIST_L2, 5) / 22, 0, 1) * top * (al > .5)
    w = np.maximum(w, g(k, 1))[..., None]
    S = clear_shadow(S, 1 - g(poly([[1130, 700], [1700, 700], [1700, 1000], [1130, 1000]], 0), 5) * (yy < 990))
    save(key, 'japandi-master-MB0', 'bedding', J0, name, c * (1 - w) + f * w, al, S, 'the turned edge of the duvet whole behind any cushion: no white scraps, no hole, no loose pieces on the pillows', step)


def j0_bedding1():
    c, a, S = rd(J0, B_GAUZE)
    m = poly([[960, 955], [1040, 955], [1040, 1035], [960, 1035]], 0) + poly([[1360, 955], [1460, 955], [1460, 1035], [1360, 1035]], 0)
    b = cv2.morphologyEx((a > .5).astype(np.uint8), cv2.MORPH_CLOSE, el(75)).astype(np.float32)
    s = er(a, 5)
    y = np.interp(xx[0], [900, 963, 1020, 1040, 1360, 1460], [992, 983, 977.5, 976, 971.5, 971.5])[None]
    h = np.clip(m, 0, 1) * np.maximum(b, 0) * (1 - s) * np.clip(yy - y + .5, 0, 1)
    don = cv2.warpAffine(near(c, s), np.float32([[1, 0, -62], [0, 1, 1]]), (WD, H))
    c2, a2 = fill(near(c, s), a, don, h, 25)
    a2 = np.where((np.clip(m, 0, 1) > .5) & (yy < y - .5), 0, a2)
    save('j0_bedding1', 'japandi-master-MB0', 'bedding', J0, B_GAUZE, c2, a2, S, 'two small holes in the turned edge, where the default pillows lay, closed', 'd-bedding')


def j0_bedding2():
    japandi_bedding('j0_bedding2', B_SHEET, 'o2-bedding', .55)


def j0_bedding3():
    japandi_bedding('j0_bedding3', B_DUNE, 'o3-bedding', 1.)


def japandi_cushion(key, name, step, box):
    """the piece of the default pillow that lay beside the cushion becomes a shadow"""
    c, a, S = rd(J0, name)
    m = poly(box, .7) * a
    m = np.where(g(a, 1) > .99, poly(box, 0), m)
    p = np.clip(a - m, 0, 1) * (xx > box[1][0] - 12) * (yy < 1000)
    sh = 1 - .42 * g((p > .4).astype(np.float32), 5)
    ground = 1 - .45 * g(cv2.warpAffine(m, np.float32([[1, 0, 7], [0, 1, 6]]), (WD, H)), 6) * np.clip((yy - 985) / 15, 0, 1)
    save(key, 'japandi-master-MB0', 'cushions', J0, name, c, m, np.where(m > .5, 1, sh * ground), 'the piece of the default pillow beside the cushion is a shadow now, so it lies right on every pillow', step)


def j0_cushion2():
    X = lambda x, y: [640 + x / .68, 740 + (y - 858) / .68]  # noqa: E731
    japandi_cushion('j0_cushion2', 'cushions/cushions-cj-linen-look-charcoal', 'o2-cushions', [X(420, 905), X(589, 905), X(580, 960), X(579, 1010), X(584, 1040), X(593, 1064), X(418, 1064), X(428, 1030), X(431, 980)])


def j0_cushion3():
    X = lambda x, y: [640 + (x - 966) / .68, 740 + (y - 858) / .68]  # noqa: E731
    japandi_cushion('j0_cushion3', 'cushions/cushions-cj-washed-cotton-frayed', 'o3-cushions', [X(1362, 895), X(1572, 895), X(1562, 960), X(1561, 1030), X(1579, 1055), X(1578, 1066), X(1360, 1066), X(1366, 1045), X(1374, 1000)])


def j1_bedding3():
    c, a, S = rd(J1, B_DUNE + '--v2')
    _, da, _ = rd(J1, B_GAUZE + '--v3', B_GAUZE + '--v2')
    b = cv2.dilate((da > .5).astype(np.uint8), el(5)).astype(np.float32)
    k = np.where((yy > 1130) & (xx > 1080), g(b, .8), 1)
    save('j1_bedding3', 'japandi-master-MB1', 'bedding', J1, B_DUNE + '--v2', c, a * k, S, 'no pale rim under the corner of the throws', 'o3-bedding')


def c1_throw2():
    n = 'throw/throw-cj-cotton-gauze-fringe-200x230-linen--v2'
    c, a, S = rd(F + 'modern-country-master/%s/MB1/', n)
    m = poly([[1372, 965], [1425, 958], [1452, 1000], [1484, 1060], [1503, 1092], [1512, 1135], [1420, 1135], [1385, 1060]], .8)
    s = er(a, 9)
    don = cv2.remap(near(c, s), np.float32(1446 + .45 * (xx - 1372)), np.float32(yy + 122), cv2.INTER_LINEAR)
    h = np.maximum(m * (1 - s), 0)
    c2, a2 = fill(near(c, s), a, don, h, 26)
    a2 = np.maximum(a, m) * (1 - poly([[1503, 1075], [1530, 1075], [1530, 1105], [1509, 1105]], .5))
    save('c1_throw2', 'modern-country-master-MB1', 'throw', F + 'modern-country-master/%s/MB1/', n, c2, a2, np.where(a2 > .5, 1, S), 'the torn side of the throw closed with its own weave', 'o2-throw')


def c1_bedding2():
    n = 'bedding/bedding-cj-cotton-linen-gauze-cover-natural-220x240-b1'
    c, a, S = rd(C3, n)
    k = 1 - poly([[1590, 850], [1780, 850], [1780, 935], [1690, 924], [1660, 919.5], [1622, 917], [1590, 915]], .8)
    save('c1_bedding2', 'modern-country-master-MB1', 'bedding', C3, n, c, a * k, S, 'the scrap of the duvet on the headboard taken out')


def c1_pillow1():
    c, a, S = rd(C3, P_COCO)
    k = 1 - poly([[1040, 700], [1112, 700], [1110, 732], [1103, 750], [1092, 788], [1081, 830], [1073, 862], [1040, 866]], .8)
    save('c1_pillow1', 'modern-country-master-MB1', 'pillowcases', C3, P_COCO, c, a * k, S, 'the scrap of green wall on the headboard beside the left pillow taken out')


def c0_pillow3():
    n = P_FLAX
    c, a, S = rd(F + 'modern-country-master/%s/MB0/', n)
    top = [[900, 757], [949, 757], [965, 758], [1000, 765], [1080, 771], [1192, 773], [1260, 770], [1300, 763], [1330, 754], [1364, 752], [1378, 752], [1405, 760], [1450, 770], [1500, 775], [1620, 774], [1690, 766], [1740, 759], [1790, 757]]
    y = np.interp(xx[0], *np.float32(top).T)[None]
    k = np.where(yy < 790, np.clip(yy - y + .5, 0, 1), 1)
    save('c0_pillow3', 'modern-country-master-MB0', 'pillowcases', F + 'modern-country-master/%s/MB0/', n, c, a * g(k, .6), S, 'the green band above the pillows, headboard that was dyed with them, taken out', 'o3-pillowcases')


def c0_throw2():
    n = 'throw/throw-cj-cotton-gauze-fringe-200x230-linen'
    c, a, S = rd(F + 'modern-country-master/%s/MB0/', n)
    y = np.interp(xx[0], [1240, 1318, 1361, 1430, 1497, 1583, 1640], [1020, 1026, 1028, 1024.5, 1022, 1023, 1020])[None]
    k = 1 - np.clip(y - yy, 0, 1) * (xx > 1260) * (xx < 1630)
    save('c0_throw2', 'modern-country-master-MB0', 'throw', F + 'modern-country-master/%s/MB0/', n, c, a * k, clear_shadow(S, 1 - (1 - k) * .0), 'brown and white scraps on the bed above the throw taken out', 'o2-throw')


def n1_pillow3():
    n = 'pillowcases/pillowcases-cj-washed-linen-envelope-pair-48x74-half-white'
    c, a, S = rd(N8, n)
    dc, da, _ = rd(N3, P_PURE)
    X = lambda P: [[1080 + x, 700 + y - 546] for x, y in P]  # noqa: E731
    k = np.maximum(poly(X([[84, 577], [110, 583], [160, 590], [240, 588], [300, 582], [327, 577], [322, 620], [300, 680], [281, 735], [150, 724], [10, 718], [40, 670], [66, 610]]), 1.2),
                   poly(X([[329, 583], [350, 590], [400, 597], [480, 600], [560, 600], [600, 597], [626, 592], [619, 630], [602, 690], [583, 762], [480, 750], [380, 742], [282, 737], [300, 690], [320, 630]]), 1.2))[..., None]
    save('n1_pillow3', 'nordic-master-MB1', 'pillowcases', N8, n, c * k + dc * (1 - k), np.maximum(a, da), S, 'the headboard and the mattress beside the pillows keep their own colour: only the cloth is half white', 'o3-pillowcases')


def w0_pillow():
    n, sh = 'pillowcases/pillowcases-cj-pure-linen-envelope-pair-48x74-caramel-pairs-fb77', 'pillowcases/pillowcases-cj-pure-linen-envelope-pair-48x74-caramel-pairs'
    c, a, S = rd(W0, n, sh)
    whole = np.maximum(poly([[1373, 750], [1390, 748], [1430, 758], [1500, 767], [1600, 771], [1640, 772], [1692, 962], [1386, 962], [1378, 860]], .8), poly([[1200, 771], [1250, 768], [1290, 761], [1338, 749], [1344, 790], [1335, 955], [1200, 955]], .8))
    torn = poly([[1370, 740], [1425, 740], [1440, 800], [1500, 800], [1500, 835], [1590, 842], [1655, 925], [1695, 968], [1370, 968]], 0) + poly([[1215, 775], [1345, 740], [1345, 965], [1215, 965]], 0)
    z = whole * np.clip(torn + (a < .97), 0, 1)
    s = er(a, 7) * (torn < .5)
    x0, y0, x1, y1 = 1150, 700, 1720, 980
    v, m, k = near(c, s, .5, 4)[y0:y1, x0:x1], (s < .5)[y0:y1, x0:x1], 0
    act = np.maximum(whole, a)[y0:y1, x0:x1] > .5
    ker = np.float32([[0, 1, 0], [1, 0, 1], [0, 1, 0]])
    w = np.maximum(cv2.filter2D(act.astype(np.float32), -1, ker), 1e-3)[..., None]
    for k in range(6000):                                                          # the cloth runs on smoothly from what is whole
        f = cv2.filter2D(v * act[..., None], -1, ker) / w
        v = np.where((m & act)[..., None], f, v)
    o = c.copy()
    o[y0:y1, x0:x1] = v
    hp = c - cv2.GaussianBlur(c, (0, 0), 2)
    t = hp[790:850, 1000:1060]                                                    # a clean piece of the same weave
    o += np.tile(np.block([[[t], [t[:, ::-1]]], [[t[::-1]], [t[::-1, ::-1]]]]), (13, 23, 1))[:H, :WD] * (s < .5)[..., None]
    kk = g(np.maximum(z, (whole > 0) * (s < .5)), 1.5)[..., None]
    al = np.maximum(a * (1 - torn * (whole < .02)), whole)
    # the light the cushion takes from the right pillow
    sh_ = 1 - .30 * g(poly([[1460, 800], [1575, 806], [1560, 960], [1460, 960]], 0), 11) * (whole > 0)
    c2 = (c * (1 - kk) + o * kk) * np.where(kk[..., 0] > .02, sh_, 1)[..., None]
    save('w0_pillow', 'warm-modern-master-MB0', 'pillowcases', W0, n, c2, al, np.where(al > .5, 1, S), 'the pillows whole behind the cushion: the torn corner and the dark gaps closed', sh=sh)


def wm_throw(key, n):
    """the rim of the pecan throw that stands in the picture below gets the colour of this throw"""
    c, a, S = rd(W1, n)
    pc, pa, _ = rd(W1, 'throw/sofa-cover-cj-cotton-muslin-fringe-pecan-150x200')
    P = cv2.imread(f'{SC}/w1_under.png').astype(np.float32)                    # the room with this throw, written by the look tool
    q = lab(P)
    z = poly([[560, 800], [760, 800], [1160, 850], [1420, 900], [1420, 1010], [1160, 960], [560, 900]], 0) > 0
    r = (g(q[..., 1], .7) > 9) & (q[..., 2] > 11) & z & (cv2.dilate((a > .5).astype(np.uint8), el(25)) > 0) & (a < .98)
    r = cv2.dilate(r.astype(np.uint8), el(3)).astype(np.float32) * z
    ref = er(a, 5) > 0
    m, t = np.median(lab(pc)[(pa > .97) & (xx > 700) & (xx < 1100)], 0), np.median(lab(c)[ref & (xx > 700) & (xx < 1100)], 0)
    f = bgr(np.dstack([np.clip(q[..., 0] - m[0] + t[0], 3, 97), np.full_like(xx, t[1]), np.full_like(xx, t[2])]))
    k = g(r, .7) * (1 - a)
    al = np.clip(a + k, 0, 1)
    o = (c * a[..., None] + f * k[..., None]) / np.maximum(a + k, 1e-3)[..., None]
    print(key, 'px', int(r.sum()), m, t)
    save(key, 'warm-modern-master-MB1', 'throw', W1, n, o, al, S, 'the pecan rim of the default throw along the back edge in the colour of this one')


def w1_throw2():
    wm_throw('w1_throw2', 'throw/sofa-cover-cj-cotton-muslin-fringe-flax-brown-150x200')


def w1_throw3():
    wm_throw('w1_throw3', 'throw/sofa-cover-cj-cotton-muslin-fringe-clay-150x200')


def b1_pillow3():
    n = P_COCO + '--v2'
    c, a, S = rd(B1, n)
    z = poly([[1668, 889], [1683, 889], [1683, 920], [1668, 920]], 0) > 0
    k = z & (g(lab(c)[..., 0], .5) < 52)
    k = g(cv2.dilate(k.astype(np.uint8), el(5)).astype(np.float32), .5) * z
    save('b1_pillow3', 'boho-master-MB1', 'pillowcases', B1, n, c, a * (1 - k), S, 'a black line at the corner of the right pillow taken out', 'o3-pillowcases')


if __name__ == '__main__':
    for k in sys.argv[1:] or [k for k, v in list(globals().items()) if callable(v) and k[:2] in ('j0', 'j1', 'c0', 'c1', 'n1', 'w0', 'w1', 'b1') and k[2] == '_']:
        globals()[k]()
        print(k, flush=True)
