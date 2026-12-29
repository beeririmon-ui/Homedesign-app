"""fb150_fix12.py <item> [...] ($0, code only): the fixes of QA round 12 (docs/qa/fb150-round12-2026-12-29.*) for the boho kitchen (D1/D2) and master (MB0/MB1).
Every item starts from the archived return or from the layer QA saw, so a rerun gives the same file. Publish: fb150_fix12_publish.py."""
import sys

import cv2
import numpy as np

from fb150_fix12_lib import *  # noqa: F401,F403


def V(pts, box, k, col=0, row=0, f=1.):
    """points read off a sheet() picture (px of the picture as shown; f = its shrink) in frame px"""
    x0, y0, x1, y1 = box
    sx, sy = int(round((x1 - x0) * k)) + 6, int(round((y1 - y0) * k)) + 6
    return [[x0 + (x * f - col * sx) / k, y0 + (y * f - row * sy) / k] for x, y in pts]


def seg(E, P, band=3, holes=(), up=3, soft=.55, smooth=1.2, core=None):
    """the piece itself: the hand outline says where, grabCut finds its edge within +-band px, then one smooth soft contour"""
    P = np.float32(P)
    x0, y0 = np.maximum(np.floor(P.min(0)).astype(int) - 14, 0)
    x1, y1 = np.ceil(P.max(0)).astype(int) + 14
    x1, y1 = min(x1, WD), min(y1, H)
    c = cv2.resize(np.clip(E[y0:y1, x0:x1], 0, 255).astype(np.uint8), None, fx=up, fy=up, interpolation=cv2.INTER_CUBIC)
    g = np.zeros(c.shape[:2], np.uint8)
    q = lambda p: np.int32((np.float32(p) - [x0, y0]) * up)  # noqa: E731
    cv2.fillPoly(g, [q(P)], 1)
    for h in holes:
        cv2.fillPoly(g, [q(h)], 0)
    b = int(round(band * up))
    fg, bg = cv2.erode(g, el(b)), cv2.dilate(g, el(b)) == 0
    m = np.where(g > 0, cv2.GC_PR_FGD, cv2.GC_PR_BGD).astype(np.uint8)
    if core is not None:                       # a fringe outside the body: P holds it all, core is sure cloth
        fg = cv2.fillPoly(np.zeros_like(g), [q(core)], 1)
        m = np.where((g > 0) & (cv2.dilate(fg, el(3 * up)) == 0), cv2.GC_PR_BGD, m).astype(np.uint8)
        bg = cv2.dilate(g, el(up)) == 0
    m[fg > 0], m[bg] = cv2.GC_FGD, cv2.GC_BGD
    cv2.grabCut(c, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
    s = ((m == 1) | (m == 3)).astype(np.uint8)
    n, lb, st, _ = cv2.connectedComponentsWithStats(s)
    s = np.isin(lb, [i for i in range(1, n) if st[i, 4] > .05 * st[1:, 4].max()]).astype(np.float32)
    s = np.clip((blur(s, smooth * up) - .5) * 4 + .5, 0, 1)
    s = blur(s, soft * up)
    o = np.zeros((H, WD), np.float32)
    o[y0:y1, x0:x1] = cv2.resize(s, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    return o


def on(n, s, take=None, ks=None):
    """the return in the place, scale and tone of the layer QA saw"""
    E = A_.raw_on(n, s, take, *(() if ks is None else (ks,)))[0]
    return toned(n, s, E)


def cut_many(E, Ps, **o):
    a = np.zeros((H, WD), np.float32)
    for P, h in Ps:
        a = np.maximum(a, seg(E, P, holes=h, **o))
    return a


def hand(Ps, soft=.45, k=3):
    """small hard ware: the outline read off the picture, as one smooth curve"""
    a = np.zeros((H, WD), np.float32)
    for P, hs in Ps:
        q = poly(spl(P, k), soft)
        for h in hs:
            q = q * (1 - poly(spl(h, k), soft))
        a = np.maximum(a, q)
    return a


def foot_shade(P, k=.6, s=2., sy=1.2):
    return 1 - k * np.clip(blur(poly(P, 0), s, sy), 0, 1)


# ------------------------------------------------------------------ kitchen
BM1 = (2500, 320, 2720, 440)
MUG1 = [([(1022, 203), (1060, 193), (1150, 193), (1186, 208), (1215, 210), (1238, 228), (1245, 255), (1235, 285), (1210, 310), (1174, 328), (1170, 345), (1163, 368), (1120, 374), (1065, 369), (1050, 340), (1035, 270)],
         [(1185, 226), (1212, 225), (1228, 245), (1225, 275), (1205, 297), (1175, 314)]),
        ([(1252, 185), (1290, 172), (1380, 172), (1418, 188), (1445, 192), (1468, 205), (1475, 235), (1462, 268), (1435, 295), (1402, 309), (1398, 330), (1390, 351), (1340, 356), (1290, 351), (1278, 320), (1262, 250)],
         [(1414, 208), (1440, 207), (1457, 225), (1455, 250), (1435, 275), (1405, 293)]),
        ([(1480, 170), (1510, 158), (1610, 158), (1642, 172), (1670, 177), (1692, 192), (1700, 220), (1690, 250), (1665, 275), (1630, 294), (1628, 310), (1620, 332), (1570, 338), (1515, 335), (1505, 300), (1490, 230)],
         [(1640, 192), (1665, 192), (1683, 208), (1682, 235), (1662, 258), (1632, 277)])]
BM2 = (1290, 410, 1480, 490)
MUG2 = ([(829, 100), (860, 88), (960, 88), (992, 104), (1015, 107), (1035, 125), (1040, 150), (1030, 180), (1005, 205), (971, 223), (966, 250), (962, 268), (915, 271), (862, 267), (852, 230), (838, 160)],
        [(987, 122), (1010, 120), (1026, 138), (1024, 165), (1003, 190), (973, 206)])


def mugs(n, Ps, sh):
    s = 'd-mug-set'
    E = on(n, s)
    a = hand(Ps)
    L = edgefill(rgba(E, a), 1, 1.2)
    S = drop(a, 6, 2, 4, .34) * drop(a, 2, 1, 1.6, .16)
    S = np.where(sh > .5, 1, S)               # the wall only; the shelf gets its contact line
    S = contact(L, S, .45, .18, 5)
    put(n, s, L, S, 'cut again from the return: whole rims and handles, the wall shows through the handles; one soft shade on the wall instead of the lines')


def k1_mugs():
    mugs(K1, [(V(p, BM1, 4, 1, 0, 1.0318), [V(h, BM1, 4, 1, 0, 1.0318)]) for p, h in MUG1], Yg > 420 - (Xg - 2540) * .075)


def k2_mugs():
    mugs(K2, [([[x + d, y] for x, y in V(MUG2[0], BM2, 4, 1)], [[[x + d, y] for x, y in V(MUG2[1], BM2, 4, 1)]]) for d in (0, 53.25, 106.5)], Yg > 478)


def tassel(x, y, r, sc=1.):
    """one small cotton tassel at (x, y) on a short cord: (alpha, light) 0-1, drawn at x6"""
    k, w, h = 6, 24, 30
    a, v = np.zeros((h * k, w * k), np.float32), np.ones((h * k, w * k), np.float32)
    ox, oy = 8 * k, 4 * k
    q = lambda p: np.int32(np.float32(p) * k * sc + [ox, oy])  # noqa: E731
    lean = r.uniform(-.5, .5)
    cv2.polylines(a, [q([[-3, -.6], [-1.2, .2], [0, 1.6]])], False, 1, max(1, int(.9 * k * sc)), cv2.LINE_AA)
    cv2.ellipse(a, tuple(int(t) for t in q([[0, 2.9]])[0]), (int(1.7 * k * sc), int(1.8 * k * sc)), 0, 0, 360, 1, -1, cv2.LINE_AA)
    cv2.fillPoly(a, [q([[-1.1, 4], [1.1, 4], [1.9, 6], [2.5 + lean, 9], [2.9 + lean, 12.6], [1.4 + lean, 13.2], [0 + lean, 12.8], [-1.5 + lean, 13.3], [-2.8 + lean, 12.4], [-2.4 + lean, 9], [-1.8, 6]])], 1, cv2.LINE_AA)
    for i in range(9):
        t = -1 + i / 4
        cv2.line(v, tuple(int(z) for z in q([[t * 1.1, 4.4]])[0]), tuple(int(z) for z in q([[t * 2.8 + lean, 13]])[0]), float(r.uniform(.72, 1.12)), 2, cv2.LINE_AA)
    cv2.line(v, tuple(int(z) for z in q([[-1.5, 4.3]])[0]), tuple(int(z) for z in q([[1.5, 4.3]])[0]), .6, int(.7 * k), cv2.LINE_AA)
    xx = (np.arange(w * k)[None] - ox) / k / sc
    v = v * np.clip(1.06 - .07 * xx, .7, 1.25)
    M = np.float32([[1 / k, 0, x - ox / k], [0, 1 / k, y - oy / k]])
    f = lambda i, b=0: cv2.warpAffine(blur(i, k * .42), M, (WD, H), flags=cv2.INTER_LINEAR, borderValue=b)  # noqa: E731
    return f(a), f(np.float32(v), 1)


EY, EX = [0, 20, 60, 100, 200, 300, 350, 400, 460, 900], [637.5, 639, 641.8, 644.2, 647.8, 649.4, 651.6, 654, 655, 656]


def k1_curtain():
    s = 'd-curtains'
    L0, S0 = np.float32(orig(K1, s)), np.float32(orig(K1, s, 'shadow')) / 255
    E = toned(K1, s)
    e = np.interp(np.arange(H), EY, EX)[:, None]          # the side hem of the panel
    a = L0[..., 3] / 255 * np.clip(e - Xg + .5, 0, 1)
    fill = (Xg > e - 14) & (Yg < 834)
    a = np.where(fill, np.clip(e - Xg + .5, 0, 1), a)
    L = rgba(np.where((Xg > e - 24)[..., None] & (Yg < 834)[..., None], E, L0[..., :3]), a)
    L = edgefill(L, 1, 1.2)
    r = np.random.default_rng(12)
    T, v = np.zeros((H, WD), np.float32), np.ones((H, WD), np.float32)
    for y in np.arange(-6, 812, 31.):
        t, w = tassel(float(np.interp(y, EY, EX)) + 2.6, y + r.uniform(-1.2, 1.2), r)
        v = np.where(t > T, w, v)
        T = np.maximum(T, t)
    base = np.zeros((H, 3), np.float32)
    base[:836] = np.median(E[:836, 630:652], 1)
    base = cv2.GaussianBlur(base, (1, 0 or 61), 0, sigmaY=20)[:, None]
    q = lab(np.clip(base, 0, 255))
    q[..., 0] = q[..., 0] * 1.1 + 5
    tc = np.clip(bgr(q) * v[..., None], 0, 255)
    out = over(L, rgba(tc, T))
    P = np.where(Yg < 834, 1., 0) * (Xg > e - 8)
    S = np.where(P > 0, drop(T, 3, 1.5, 1.6, .3) * (1 - .22 * np.clip(blur((Xg < e).astype(np.float32), 3), 0, 1) * (Xg > e - 4)), S0)
    put(K1, s, out, S * 255, 'the row of grey triangles is out: a straight side hem and small cotton tassels on cords (knot, skirt, threads) in the tone of the cloth, with their own soft shade')


def scale_about(L, S, k, foot, to):
    M = np.float32([[k, 0, to[0] - k * foot[0]], [0, k, to[1] - k * foot[1]]])
    return warp(np.dstack([L[..., :3], L[..., 3]]), M)


CRK1 = [(1024, 240), (1030, 228), (1060, 218), (1100, 213.5), (1140, 213), (1190, 217), (1230, 225), (1249, 238), (1251, 300), (1249, 400), (1246, 500), (1235, 521), (1200, 537), (1140, 545), (1090, 542), (1050, 530), (1032, 512), (1028, 400)]
CRK2 = [(790, 238), (797, 224), (830, 211), (870, 206), (905, 206), (950, 210), (995, 218), (1017, 235), (1018, 300), (1017, 400), (1014, 490), (1005, 513), (970, 532), (910, 542), (870, 541), (825, 528), (800, 510), (794, 495), (792, 400)]


def crock(n, P, foot, to):
    """10 cm tall by its card; the soap dispenser beside it is about 18 cm"""
    s = 'd-utensil-crock'
    L = np.float32(orig(n, s))
    a = np.minimum(poly(spl(P), .5), L[..., 3] / 255)
    L = edgefill(rgba(L[..., :3], a), 1, 1.3)
    q = lab(L[..., :3])                       # the olive straw of the SKU photo, not orange
    q[..., 1] = q[..., 1] * .62 + 1
    q[..., 2] = q[..., 2] * .92
    L = np.dstack([bgr(q), L[..., 3]])
    out = scale_about(L, None, .42, foot, to)
    b = out[..., 3] / 255
    S = contact(out, drop(b, 7, 1.5, 4, .34) * drop(b, 2.5, 1, 1.6, .16), .5, .25, 6)
    put(n, s, out, S, 'drawn at 10 cm, its size in the listing (it was 25 cm); clean outline, the straw tone of the SKU, a contact shadow')


def k1_crock():
    crock(K1, V(CRK1, (1560, 560, 1800, 780), 3, 1), (1697, 741.5), (1690, 740.5))


def k2_crock():
    crock(K2, V(CRK2, (290, 580, 480, 780), 3, 1), (399.5, 760.8), (393, 759))


BB = (470, 540, 700, 780)
BRD = [([(887, 78), (900, 61), (915, 57), (935, 62), (945, 80), (943, 110), (935, 150), (935, 190), (950, 222), (985, 240), (1015, 255), (1032, 280), (1040, 330), (1040, 600), (1000, 632), (960, 636), (850, 636), (810, 625), (790, 590),
         (780, 500), (778, 400), (780, 330), (790, 285), (820, 262), (865, 245), (890, 215), (898, 180), (895, 130)], []),
       ([(1088, 178), (1100, 167), (1118, 167), (1128, 180), (1127, 220), (1122, 280), (1130, 300), (1170, 305), (1205, 315), (1222, 345), (1226, 420), (1224, 520), (1215, 600), (1200, 632), (1150, 642), (1060, 642), (1010, 635), (995, 610),
         (988, 520), (990, 400), (1000, 335), (1020, 315), (1060, 305), (1092, 297), (1097, 250)], [])]


def k2_boards():
    s = 'd-cutting-boards'
    E = on(K2, s)
    a = hand([(V(p, BB, 3, 1), h) for p, h in BRD], .55)
    L = edgefill(rgba(E, a), 1, 1.3)
    S = drop(a, 9, 3, 7, .36) * drop(a, 3, 1.5, 2, .16)
    S = np.where(Yg > 755, 1 - (1 - S) * .4, S)
    put(K2, s, L, contact(L, S, .5, .22, 6), 'cut again to the two boards: no patch of the return wall in the layer; one soft shade on the tiles')


def k2_roll():
    s = 'd-paper-towel-holder'
    E = on(K2, s)
    b = (1610, 580, 1740, 780)
    rod_ = V([(754, 112), (760, 107), (777, 105), (794, 107), (800.5, 112), (799, 666), (752.5, 666)], b, 4, 1)
    base = V(spl([(634, 667), (655, 651), (700, 643), (777, 640), (850, 643), (900, 652), (918, 667), (917, 684), (895, 698), (850, 705), (777, 708), (700, 704), (655, 696), (635, 684)], 6), b, 4, 1)
    a = np.maximum(poly(rod_, .5), poly(base, .5))
    L = edgefill(rgba(E, a), 1, 1.2)
    S = contact(L, drop(a, 7, 2, 4, .28) * drop(a, 2.5, 1, 1.6, .12), .45, .22, 6)
    put(K2, s, L, S, 'cut again from the return: no light rim beside the head of the post, one soft shade')


def k1_roll2():
    s = 'o2-paper-towel-holder'
    E = np.float32(orig(K1, s))[..., :3]
    b = (2600, 590, 2720, 790)
    r_ = V([(717, 170), (720, 148), (733, 134), (750, 129.5), (763, 134), (772, 148), (774, 170), (774, 640), (774, 654), (717, 660)], b, 4, 1)
    slot = V([(747, 188), (750, 185), (760, 185), (762.5, 188), (762.5, 528), (758, 534), (751, 534), (747, 528)], b, 4, 1)
    base = V(spl([(620, 660), (645, 640), (690, 628), (748, 624), (810, 628), (855, 640), (876, 660), (875, 685), (852, 704), (810, 717), (750, 724), (690, 718), (645, 705), (622, 685)], 6), b, 4, 1)
    a = np.maximum(poly(r_, .5) * (1 - poly(slot, .45)), poly(base, .5))
    a = np.minimum(a, 1)
    L = edgefill(rgba(E, a), 1, .8)
    L[..., :3] = np.where((orig(K1, s)[..., 3] > 250)[..., None], E, L[..., :3])          # the right bar is 4 px wide: it keeps its own px
    L = warp(L, [[1, 0, -14], [0, 1, 0]])           # beside the grout line, not on it
    a = L[..., 3] / 255
    S = contact(L, drop(a, 9, 3, 5, .3), .45, .22, 6)
    put(K1, s, L, S, 'cut again from the return: a smooth round base and post, a clean slot that shows the tiles, no white strip; the shade falls right and no longer makes a spike above the head')


BS = (1370, 90, 1530, 320)
ARM = [(672, 87), (683, 80), (695, 88), (720, 101), (729, 98), (726, 75), (736, 66), (747, 74), (765, 110), (800, 175), (835, 255), (855, 320), (865, 390), (874, 470), (875, 618), (862, 629), (850, 624), (849, 480), (840, 390), (825, 320),
       (795, 240), (760, 175), (738, 138), (718, 128), (700, 112)]
SHD = [(588, 485), (600, 440), (625, 412), (660, 396), (678, 388), (681, 370), (694, 361), (707, 359), (720, 362), (731, 372), (734, 388), (765, 397), (805, 425), (825, 465), (826, 505), (800, 550), (778, 572), (750, 580), (680, 580), (640, 570),
       (610, 545), (592, 512)]


def k1_sconce3():
    s = 'o3-kitchen-sconce'
    E = on(K1, s)
    x = V([(709, 128), (707, 365)], BS, 3, 1)
    # where the cord hangs in the return: the darkest and brownest column near the line
    c = np.clip(1.6 - np.abs(Xg - np.interp(Yg, [x[0][1], x[1][1]], [x[0][0], x[1][0]])), 0, 1) * ((Yg > x[0][1]) & (Yg < x[1][1]))
    tw = .5 + .5 * np.sin(Yg * 1.7 + (Xg - x[0][0]) * 1.4)
    cc = np.float32([70, 104, 146]) * (.62 + .5 * tw[..., None])          # the twisted jute cord of the return, a little stronger
    a = np.maximum(poly(V(ARM, BS, 3, 1), .5, .5), poly(spl(V(SHD, BS, 3, 1), 3), .5))
    L = over(rgba(cc, blur(c.astype(np.float32), .35)), edgefill(rgba(E, a), 1, 1.2))
    S = drop(L[..., 3] / 255, 9, 5, 5, .3)
    put(K1, s, L, S * 255, 'the twisted cord from the fork to the wood cap is back, no wall in the layer; one soft shade on the wall')


def k_sconce2():
    P = [(850, 117), (870, 109), (900, 103), (960, 99.5), (1030, 101), (1062, 106), (1078, 114), (1080, 205), (1110, 211), (1135, 220), (1146, 235), (1146, 487), (1100, 494), (1087, 505), (1087, 606), (1060, 615), (970, 622), (880, 615),
         (852, 603), (850, 506), (820, 503), (796, 490), (790, 470), (790, 235), (810, 215), (849, 206)]
    P2 = [(203, 100), (212, 93), (260, 90), (420, 90), (465, 93), (473, 100), (473, 214), (520, 217), (541, 226), (541, 498), (530, 505), (473, 509), (473, 630), (440, 635), (350, 637), (240, 634), (204, 628), (204, 507), (150, 505), (134, 498),
          (134, 226), (150, 218), (203, 214)]
    for n, Q, b, col in ((K1, P, (1380, 140, 1540, 330), 1), (K2, P2, (220, 150, 390, 340), 0)):
        s = 'o2-kitchen-sconce'
        E = np.float32(over(rgba(np.float32(plate(n)), ONE), orig(n, s)))[..., :3]
        a = np.minimum(poly(V(Q, b, 4, col), .5), 1)
        L = edgefill(rgba(E, a), 1, 1.3)
        q = lab(L[..., :3])                              # a step toward the pale rope of the card (#BFA27F)
        q[..., 1] *= .82
        q[..., 2] *= .84
        L = np.dstack([bgr(q), L[..., 3]])
        S = drop(a, 7, 4, 7, .26) * drop(a, 2.5, 1.5, 2.2, .12)
        put(n, s, L, S * 255, 'the default now: cut to the lamp itself (the strip of the return wall on its left read as a hard shade), one soft shade to the right, a step paler toward the rope of the card')


def tps(src, dst):
    """thin plate spline: frame px of the result -> px of the source"""
    s, d = np.float64(src), np.float64(dst)
    n = len(s)
    U = lambda r2: np.where(r2 > 0, r2 * np.log(np.maximum(r2, 1e-9)), 0)  # noqa: E731
    K = U(((d[:, None] - d[None]) ** 2).sum(2))
    P = np.c_[np.ones(n), d]
    W_ = np.linalg.solve(np.block([[K + np.eye(n) * 2., P], [P.T, np.zeros((3, 3))]]), np.r_[s, np.zeros((3, 2))])

    def f(X, Y):
        o = W_[n] + W_[n + 1] * X[..., None] + W_[n + 2] * Y[..., None]
        for i in range(n):
            o = o + W_[i] * U((X - d[i, 0]) ** 2 + (Y - d[i, 1]) ** 2)[..., None]
        return np.float32(o)
    return f


def k2_towel():
    s = 'd-tea-towel'
    E = toned(K2, s)
    b = (2040, 640, 2260, 800)
    f = 1.0318
    P = V([(200, 213), (240, 193), (300, 172), (395, 138), (470, 155), (560, 180), (610, 205), (630, 220), (650, 262), (632, 290), (638, 312), (650, 340), (642, 362), (683, 396), (640, 425), (580, 460), (520, 498), (482, 510), (455, 492),
           (438, 470), (380, 445), (300, 414), (225, 385), (165, 365), (148, 352), (165, 332), (208, 298), (202, 275), (200, 250), (203, 236)], b, 4, 0, 0, f)
    a = seg(E, P, 1.8, smooth=.7)
    L = edgefill(rgba(E, a), 1, 1.2)
    src = V([(200, 213), (395, 138), (615, 208), (450, 282), (203, 298), (150, 353), (300, 414), (440, 470), (482, 508), (455, 415), (640, 330), (650, 262), (683, 396), (580, 460)], b, 4, 0, 0, f)
    Y = [719.5, 711.5, 717, 724.5, 742, 753.5, 756.5, 758.8, 761, 750, 742, 727, 754.5, 758.5]
    dst = [[2146 + (x - 2146) * .92, y] for (x, _), y in zip(src, Y)]
    M = tps(src, dst)(Xg[690:780, 2050:2240], Yg[690:780, 2050:2240])
    pm = L.copy()
    pm[..., :3] *= pm[..., 3:] / 255
    pm = cv2.GaussianBlur(pm, (1, 3), 0)
    r = cv2.remap(pm, M[..., 0], M[..., 1], cv2.INTER_LINEAR)
    out = np.zeros((H, WD, 4), np.float32)
    al = np.clip(r[..., 3:], 0, 255)
    out[690:780, 2050:2240] = np.dstack([np.clip(r[..., :3] / np.maximum(al, 1) * 255, 0, 255), al])
    c = out[..., 3] / 255
    S = drop(c, 9, 2, 5, .4, 2) * drop(c, 2, 1.5, 1.4, .35)
    S = np.where(Yg > 763.5, 1 - (1 - S) * .35, S)
    S = np.where(Yg < 745, 1 - (1 - S) * .5, S)
    put(K2, s, out, S * 255, 'the pile now lies on the counter: turned to the low eye level of this camera, its whole foot inside the worktop (y 746-763), a contact shadow under it')


# ------------------------------------------------------------------ master MB0
B0P = (910, 690, 1930, 960)
O2P0 = [[(62, 68), (120, 85), (200, 95), (320, 97), (450, 95), (580, 85), (680, 68), (722, 57), (718, 100), (705, 180), (695, 260), (705, 325), (700, 344), (66, 365), (80, 300), (88, 230), (78, 150)],
        [(746, 56), (790, 68), (880, 88), (980, 97), (1070, 100), (1200, 92), (1320, 75), (1405, 56), (1400, 110), (1388, 180), (1385, 250), (1392, 310), (1393, 360), (1200, 345), (1050, 342), (760, 344), (768, 280), (765, 200), (750, 120)]]
O3P0 = [[(50, 940), (125, 940), (200, 955), (330, 964), (480, 965), (600, 950), (704, 926), (700, 1000), (690, 1100), (684, 1150), (684, 1218), (500, 1224), (300, 1226), (150, 1232), (60, 1242), (62, 1180), (75, 1100), (62, 1020)],
        [(760, 925), (850, 952), (1000, 965), (1150, 965), (1270, 958), (1340, 942), (1412, 942), (1400, 1000), (1385, 1060), (1395, 1150), (1412, 1238), (1300, 1226), (1100, 1218), (960, 1216), (783, 1218), (783, 1150), (775, 1050)]]


def reg(P, d=4.5, k=.9924):
    """read off a return before its registration"""
    return [[x, y * k + d] for x, y in P]


def pillows(n, s, Ps, hide, dy, note, k=(9, 3, 7, .4), band=2.5):
    E = toned(n, s)
    a = cut_many(E, [(P, []) for P in Ps], band=band, smooth=1.2)
    kn = (cv2.erode((a > .98).astype(np.uint8), el(4)) > 0)
    for h in hide:
        kn &= poly(h, 0) < .3
    full = np.maximum.reduce([np.maximum(seg(E, P, band, smooth=1.2), poly(P, .5) * np.maximum.reduce([poly(h, 0) for h in hide] + [np.zeros((H, WD), np.float32)])) for P in Ps])
    low = np.zeros((H, WD), np.float32)
    for P in Ps:                                  # straight down from the seen edge
        p = poly(P, .5)
        k_ = np.zeros((2 * dy + 1, 1), np.uint8)
        k_[:dy + 1] = 1
        up7 = cv2.warpAffine(poly(P, 0), np.float32([[1, 0, 0], [0, 1, -7]]), (WD, H))
        y_ = np.float32(P)[:, 1]
        q_ = np.float32(P)[y_ > y_.min() + .55 * (y_.max() - y_.min())]          # between its two bottom corners only
        xl, xr = q_[:, 0].min(), q_[np.argmax(q_[:, 1] + .2 * q_[:, 0]), 0]
        low = np.maximum(low, cv2.dilate(p, k_) * (up7 < .5) * (Xg > xl - .5) * (Xg < xr + .5) * (Yg > y_.min() + (.72 if n == M0 else .55) * (y_.max() - y_.min())))
    q = lab(E)[..., 0]
    odd = (np.abs(q - blur(q, 12)) > 7) | (cv2.dilate((low > .3).astype(np.uint8), el(7 if n == M0 else 11)) > 0)      # buttons, the old hem line
    kn &= cv2.dilate((odd & (cv2.erode((full > .98).astype(np.uint8), el(1)) > 0)).astype(np.uint8), el(3)) == 0
    keep = (cv2.erode((a > .98).astype(np.uint8), el(4)) > 0) & (cv2.dilate((low > .3).astype(np.uint8), el(6 if n == M0 else 10)) == 0)
    for h in hide:
        keep &= poly(h, 0) < .3
    full = np.maximum(full, low)
    col = fill_cloth(E, full > 0, kn, [(0, -dy - 8), (0, -dy - 24), (90, 0), (-90, 0), (140, 0), (-140, 0), (0, -70), (180, -20), (-180, -20), (230, 0), (-230, 0)])
    w = blur(cv2.dilate((~keep & (cv2.erode((full > .98).astype(np.uint8), el(4)) > 0) | (cv2.dilate((low > .3).astype(np.uint8), el(6 if n == M0 else 10)) > 0) & (full > 0)).astype(np.uint8), el(2)).astype(np.float32), 2.5)[..., None]
    L = edgefill(rgba(E * (1 - w) + col * w, full), 1, 1.4)
    S = drop(full, *k) * drop(full, 3, 1, 2.5, .18)
    put(n, s, L, S * 255, note)


CUT = 'cut again to the two pillows only: no headboard, wall or cushion in the layer; whole behind the cushion and 26 px down behind the duvet, so no gap opens with another duvet or cushion; one soft shade'


def m0_pillows():
    pillows(M0, 'o2-pillowcases', [V(p, B0P, 1.6) for p in O2P0], [], 26, CUT)
    pillows(M0, 'o3-pillowcases', [reg(V(p, B0P, 1.6, 0, 2)) for p in O3P0], [V([(490, 1095), (980, 1095), (1030, 1240), (490, 1240)], B0P, 1.6, 0, 2)], 26, CUT)


BD0B = (660, 880, 2160, 1110)
TOP0 = {'o2-bedding': [(0, 851), (50, 805), (100, 770), (130, 733), (190, 703), (250, 688), (380, 668), (540, 661), (710, 656), (960, 653), (1200, 659), (1460, 668), (1550, 677), (1650, 706), (1720, 752), (1790, 806), (1850, 858), (1902, 909)],
        'o3-bedding': [(0, 851), (60, 792), (130, 733), (210, 692), (300, 675), (405, 667), (740, 656), (1100, 653), (1440, 667), (1560, 680), (1660, 712), (1740, 766), (1830, 840), (1902, 907)]}


def m0_bedding():
    for s, t in TOP0.items():
        L, S = np.float32(orig(M0, s)), orig(M0, s, 'shadow')
        E = toned(M0, s)
        T = reg(V(t, BD0B, 1.3, 0, 2))
        P = [[T[0][0] - 600, 1530]] + [[T[0][0] - 600, T[0][1] + 1], [T[0][0], T[0][1]]] + spl_open(T, 5) + [[T[-1][0], T[-1][1]], [T[-1][0] + 700, T[-1][1] + 1], [T[-1][0] + 700, 1530]]
        up = poly(P, .6)
        for x0, x1 in ((640, 905), (1840, 2140)):           # the two shoulders: the real edge of the fold in the return
            Q = [q for q in spl_open(T, 5) if x0 - 30 <= q[0] <= x1 + 30]
            Q = Q + [[Q[-1][0], 1160], [Q[0][0], 1160]]
            g = seg(E, Q, 6, up=2, smooth=2)
            t = blur(((Xg > x0) & (Xg < x1)).astype(np.float32), 6) * (Yg < 1104)
            up = up * (1 - t) + g * t
        z = (Yg < 1112).astype(np.float32)
        a = np.where(z > 0, np.maximum(L[..., 3] / 255 * up, up * (Yg < 1100) * (Xg > T[0][0]) * (Xg < T[-1][0])), L[..., 3] / 255)
        mix = blur(((Yg < 1080) & (up > .5)).astype(np.float32), 8)[..., None] * (cv2.dilate((L[..., 3] > 0).astype(np.uint8), el(1)) > 0)[..., None]
        mix = np.where((L[..., 3:] < 252) & (Yg < 1112)[..., None], 1, mix)
        C = L[..., :3] * (1 - mix) + E * mix
        # the printed grey dots of the return: small dark marks on plain cloth go to the tone round them
        zone = poly([[760, 968], [900, 950], [1900, 950], [1990, 1000], [2000, 1075], [720, 1075]], 6)
        q = lab(C)
        lo = blur(q[..., 0], 9)
        d = q[..., 0] - lo
        q[..., 0] = lo + np.where(d < -1.6, -1.6 + (d + 1.6) * .15, d)
        C = C * (1 - zone[..., None]) + bgr(q) * zone[..., None]
        out = edgefill(rgba(C, a), 1, 1.4) if s else 0
        put(M0, s, out, S, 'the top edge follows its own fold: no strip of the old pillows, headboard or nightstand; the grey dots on the plain cloth are evened out')


def spl_open(P, k=5):
    from scipy.interpolate import PchipInterpolator as I
    P = np.float64(P)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    u = np.linspace(0, t[-1], len(P) * k)
    return np.c_[I(t, P[:, 0])(u), I(t, P[:, 1])(u)].tolist()


def m0_throws():
    """the dots, white flecks and the grey line on the duvet came from the shadow of the throw, not from the duvet"""
    for s in ('d-throw', 'o2-throw', 'o3-throw'):
        L = np.float32(orig(M0, s))
        a = L[..., 3] / 255
        if s != 'o3-throw':                       # a peach line of the old duvet runs along the upper edge
            q = lab(blur(L[..., :3], .6))
            cloth_ = (q[..., 1] < 3) if s[0] == 'd' else (q[..., 0] < 52)
            bad = (a > 0) & ~cloth_ & (Yg < 1330) & (cv2.erode((a > .5).astype(np.uint8), el(9)) == 0)
            m = blur(((a > .5) & ~bad).astype(np.float32), 1.6)
            a2 = np.minimum(a, np.clip((m - .5) * 2.4 + .5, 0, 1))
            a = np.where(Yg < 1330, a2, a)
            L = edgefill(rgba(L[..., :3], a), 1, 1.3)
        S = drop(a, 2, 7, 6, .34) * drop(a, 0, 2, 2, .2)
        S = np.where(Yg < 1060, 1 - (1 - S) * .6, S)
        put(M0, s, L, S * 255, 'one soft shade under the hem instead of the noisy one, which printed grey dots and white flecks on every duvet' + ('' if s == 'o3-throw' else '; the peach line along the upper edge is out'))


def m0_cushions():
    for s in ('d-cushions', 'o3-cushions'):
        L = np.float32(orig(M0, s))
        a = L[..., 3] / 255
        S = drop(a, 5, 5, 7, .3) * drop(a, 1, 3, 2.5, .28)
        S = np.where(Yg < 900, 1 - (1 - S) * .6, S)
        put(M0, s, L, S * 255, 'a tight shade where the cushion rests, instead of the wide grey blur that lay on the duvet below it')


def m0_magazine():
    s = 'd-magazine-holder'
    L = tight(np.float32(orig(M0, s)))
    L = edgefill(L, 1, 1.2)
    a = L[..., 3] / 255
    fl = np.clip((Yg - (1385 + (Xg - 2480) * .16)) / 10, 0, 1)
    S = 1 - .42 * blur(poly([[2505, 1428], [2575, 1420], [2712, 1455], [2716, 1470], [2650, 1500], [2628, 1494]], 0), 11, 7) * fl
    for x, y in ((2635, 1495), (2703, 1458.5), (2502, 1427.5), (2570.5, 1426)):
        S = S * (1 - .55 * blur(poly([[x - 9, y - 2.5], [x + 11, y - 2.5], [x + 13, y + 2], [x - 8, y + 2]], 0), 3, 1.8))
    S = S * (1 - (1 - drop(a, 5, 4, 5, .22)) * fl)
    put(M0, s, L, S * 255, 'the dark ears on the basket behind it are out: the shade lies on the floor only, with a contact shadow under each foot')


def m0_curtain3():
    s = 'o3-curtains'
    E = toned(M0, s)
    b, k = (0, 0, 700, 260), 1.3
    b9, k9 = (330, 30, 580, 1160), .9
    left = V([(508, 40), (496, 80), (490, 160), (486, 250), (480, 338)], b, k) + [[366, 330], [362, 420], [359, 520], [358, 640], [358, 760], [359, 860], [360, 960], [362, 1112]]
    body = [[394, 40], [392, 200], [390, 330], [386, 520], [384, 700], [384, 1105], [505, 1105], [520, 900], [518, 600], [512, 330], [508, 120], [450, 60]]
    right = [[518, 1112], [545, 1112], [545, 900], [540, 700], [534, 520], [530, 330]] + V([(688, 250), (684, 180), (681, 132)], b, k)
    head = V([(676, 104), (640, 82), (600, 60), (560, 38), (530, 24), (514, 22)], b, k)
    P = left + right + head
    a = seg(E, P, 4, smooth=.5, core=body)
    a = np.maximum(a, poly(head + [[508, 140], [396, 140]], .5) * (Yg > 16))
    rod_ = V([(449, 0), (478, 0), (520, 22), (520, 40), (470, 14)], b, k), V([(676, 104), (690, 109), (695, 120), (690, 134), (677, 134)], b, k)
    a = np.maximum(a, seg(E, rod_[1], 1.5, smooth=.8))
    ns = np.maximum(poly([[516, 1002], [522, 995], [600, 985], [600, 1200], [514, 1200]], .5), 0)
    a = a * (1 - ns * (Xg > 512))
    y0 = 1100                                        # the return ends here: the panel goes on to the floor
    hem = 1212 - (Xg - 370) * .06
    hp = lambda q: q - blur(q, 14)  # noqa: E731
    bd = E[1050:1096, 384:512]
    dx = min(range(-9, 10), key=lambda d: np.abs(hp(bd) - hp(E[925:971, 384 - d:512 - d])).mean())       # the folds lean: the copy is slid onto them
    print('   folds dx', dx)
    src = cv2.warpAffine(E, np.float32([[1, 0, dx], [0, 1, 125]]), (WD, H), flags=cv2.INTER_LINEAR)
    sa = cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, 125]]), (WD, H), flags=cv2.INTER_LINEAR)
    T = np.where(Xg > 380, np.clip((Yg - 1052) / 44, 0, 1), np.clip((Yg - y0) / 4, 0, 1))
    T = T * T * (3 - 2 * T)
    sa = sa * (1 - ns)
    g = blur(E[1084:1098].mean(0)[None], 9, .1) / np.maximum(blur(src[1104:1118].mean(0)[None], 9, .1), 1)
    C = E * (1 - T[..., None]) + src * np.clip(g, .4, 1.5) * T[..., None] * np.interp(Yg, [1050, 1215], [1, .82])[..., None]
    a = np.where(Yg < y0, a, np.where(Yg < y0 + 8, np.maximum(a * (Yg < 1112), sa), sa)) * np.clip(hem - Yg + .5, 0, 1)
    C = C * (1 - .3 * np.clip((Yg - hem + 7) / 2, 0, 1) * np.clip((hem - 5 - Yg) / 1 + 1, 0, 1))[..., None]
    L = edgefill(rgba(C, a), 1, 1.2)
    rr = X.rod((338, -13), (528, 92), 4.6)
    q = lab(rr[..., :3])
    q[..., 0], q[..., 1], q[..., 2] = q[..., 0] * .9, 4, 15
    L = over(np.dstack([bgr(q), rr[..., 3]]), L)
    a = L[..., 3] / 255
    S = drop(a, 11, 3, 8, .3) * drop(a, 3, 2, 3, .14)
    S = np.where(Xg < 400, 1 - (1 - S) * .5, S)
    S = S * (1 - .4 * blur(poly([[368, 1210], [512, 1201], [520, 1208], [372, 1219]], 0), 4, 2.5))
    S = np.where(ns > .5, 1, S)
    put(M0, s, L, S * 255, 'cut again from the return with its whole heading and its wooden rod, which leaves the frame at the top; no wall along the right edge; the panel goes down to the floor behind the nightstand')


def m0_tray2():
    s = 'o2-nightstand-tray'
    E = toned(M0, s)
    f = lambda x, y: [550 + x / 3, 930 + (y - 306) / 3]  # noqa: E731
    d = 71
    src = cv2.warpAffine(E, np.float32([[1, 0, d], [0, 1, .8]]), (WD, H), flags=cv2.INTER_CUBIC)      # rim and floor go on behind the vase of the return
    src2 = cv2.warpAffine(E, np.float32([[1, 0, 2 * d - 8], [0, 1, 1.6]]), (WD, H), flags=cv2.INTER_CUBIC)
    t1, t2 = np.clip((Xg - 701) / 5, 0, 1)[..., None], np.clip((Xg - 786) / 6, 0, 1)[..., None]
    up = np.clip((985.5 - Yg) / 3, 0, 1)[..., None]
    C = E * (1 - t1 * up) + src * t1 * up
    C = C * (1 - t2) + src2 * t2
    fr = np.clip((Yg - 984) / 2, 0, 1) * np.clip((Xg - 700) / 8, 0, 1)
    src3 = cv2.warpAffine(E, np.float32([[1, 0, 110], [0, 1, 2.6]]), (WD, H), flags=cv2.INTER_CUBIC)
    C = C * (1 - fr[..., None]) + src3 * fr[..., None]
    P = [f(61, 463), f(110, 432), f(175, 397), f(230, 390.5), f(330, 392), f(500, 397), [806, 962.8], [810, 1006], f(640, 541), f(470, 536), f(300, 530), f(97, 524), f(76, 514), f(61, 505)]
    a = poly(P, .5)
    L = edgefill(rgba(C, a), 1, 1.1)
    S = np.where(Yg < 975, 1, drop(a, 3, 4, 3, .4) * drop(a, 8, 5, 6, .15))
    put(M0, s, L, S * 255, 'cut again from the return: one unbroken back rim and floor (the foot of the vase of the return is replaced by the tray itself); whole under the dish and the duvet')


# ------------------------------------------------------------------ master MB1
def m1_sillvase():
    s = 'd-sill-vase'
    L = np.float32(orig(M1, s))
    P = V([(771, 113), (784, 98), (802, 96.5), (830, 99), (850, 102), (885, 99), (915, 96), (935, 98), (948, 112), (953, 145), (972, 185), (995, 230), (1004, 270), (1004, 310), (993, 390), (973, 470), (960, 540), (953, 588), (946, 605), (915, 619),
           (860, 626), (800, 621), (767, 610), (750, 594), (744, 540), (728, 450), (711, 360), (703, 290), (707, 235), (727, 190), (757, 150)], (430, 640, 570, 820), 4, 1)
    a = np.minimum(poly(spl(P, 4), .5), 1)
    C = edgefill(rgba(L[..., :3], a), 1, .8)
    out = warp(C, [[1, 0, 0], [0, 1, -13]])
    b = out[..., 3] / 255
    S = 1 - .5 * blur(poly([[474, 780], [528, 778], [540, 781], [530, 786], [480, 786]], 0), 3, 1.6)
    S = S * (1 - .25 * blur(poly([[500, 778], [556, 774], [566, 777], [536, 785]], 0), 5, 2.2))
    S = S * np.where(Yg > 770, drop(b, 1, 1.5, 1.5, .3), 1)
    put(M1, s, out, S * 255, 'no black outline; the foot stands on the lit top of the sill (it hung over the front edge), with a contact shadow')


def m1_pouf():
    s = 'd-pouf'
    L = tight(np.float32(orig(M1, s)))
    a = L[..., 3] / 255
    fl = blur(poly([[1500, 1300], [1592, 1312], [1700, 1370], [1786, 1412], [1870, 1372], [1966, 1318], [1990, 1300], [2120, 1290], [2120, 1500], [1500, 1500]], 0), 3)
    S = 1 - (1 - drop(a, 16, 5, 10, .5) * drop(a, 3, 4, 3, .45)) * np.maximum(fl, 0)
    put(M1, s, edgefill(L, 1, 1.2), S * 255, 'the shade lies on the floor only: the grey stains on the duvet and on its fold were part of this shadow')
    for s in ('o2-pouf', 'o3-pouf'):
        S = np.float32(orig(M1, s, 'shadow')) / 255
        y = 1330 if s[1] == '2' else 1340
        S = 1 - (1 - S) * np.clip((Yg - y) / 25, 0, 1)
        put(M1, s, orig(M1, s), S * 255, 'the shade no longer marks the duvet beside it (layer px unchanged)')


BP1 = (1080, 580, 1780, 970)
O2P1 = [[(1018, 156), (1060, 172), (1130, 185), (1210, 185), (1290, 180), (1334, 169), (1330, 200), (1312, 250), (1302, 300), (1290, 354), (1200, 346), (1100, 339), (978, 332), (990, 280), (1008, 210)],
        [(1362, 166), (1400, 182), (1480, 200), (1570, 208), (1660, 200), (1729, 184), (1725, 215), (1700, 280), (1685, 340), (1682, 400), (1677, 427), (1600, 405), (1500, 380), (1400, 365), (1320, 357), (1335, 300), (1345, 250), (1358, 200)]]
O3P1 = [[(102, 678), (180, 685), (300, 695), (425, 685), (417, 715), (408, 760), (398, 810), (392, 866), (300, 858), (180, 850), (68, 844), (85, 790), (92, 740), (103, 700)],
        [(455, 683), (520, 700), (600, 708), (700, 713), (809, 704), (805, 740), (785, 800), (775, 860), (772, 944), (700, 925), (600, 905), (500, 887), (430, 876), (440, 830), (455, 780), (458, 730)]]


def m1_pillows():
    pillows(M1, 'o2-pillowcases', [reg(V(p, BP1, 1.3, 1), 3.2) for p in O2P1], [], 24, CUT, (9, 3, 6, .42))
    pillows(M1, 'o3-pillowcases', [V(p, BP1, 1.3, 0, 1) for p in O3P1], [V([(175, 715), (525, 715), (520, 1000), (170, 1000)], BP1, 1.3, 0, 1)], 24, CUT, (9, 3, 6, .42))


def m1_cushion():
    s = 'd-cushions'
    L = np.float32(orig(M1, s))
    a = L[..., 3] / 255
    m = cv2.morphologyEx((a > .5).astype(np.uint8), cv2.MORPH_OPEN, el(5))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m)
    m = blur((lb == 1 + int(np.argmax(st[1:, 4]))).astype(np.float32), 1.4)
    a = np.minimum(a, np.clip((m - .5) * 2.4 + .55, 0, 1))
    S = drop(a, 6, 4, 6, .34) * drop(a, 1, 2.5, 2.5, .28)
    put(M1, s, edgefill(rgba(L[..., :3], a), 1, 1.3), S * 255, 'the loose thread right of it is out; one tight shade where it rests')


def bed_top():
    """the default duvets carry a thin red and dark rim of the default pillowcases along the top fold"""
    for n, y1, x0, x1 in ((M0, 960, 760, 1980), (M1, 990, 800, 1720)):
        s = 'd-bedding'
        L = np.float32(orig(n, s))
        a = L[..., 3] / 255
        q = lab(blur(L[..., :3], .5))
        body = (a > .5).astype(np.uint8)
        rim = (cv2.erode(body, np.ones((25, 1), np.uint8)) == 0) & (a > 0) & (Yg < y1) & (Xg > x0) & (Xg < x1)
        med = np.median(q[(a > .98) & ~rim & (Yg < y1 + 20)], 0)
        bad = rim & ((q[..., 1] > med[1] + 7) | (q[..., 0] < med[0] - 26))
        m = cv2.morphologyEx(((a > .5) & ~bad).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 9), np.uint8)).astype(np.float32)
        m = np.where((Yg < y1) & (Xg > x0) & (Xg < x1), np.clip((blur(m, 2, 1.2) - .5) * 2.2 + .5, 0, 1), 1)
        L2 = edgefill(rgba(L[..., :3], np.minimum(a, m)), 1, 1.3)
        top = ((Yg < y1) & (Xg > x0) & (Xg < x1))[..., None]
        put(n, s, np.where(top, L2, L), orig(n, s, 'shadow'), 'the thin red and dark rim of the default pillowcases along the top fold is out (seen with pillowcases 2 and 3). The stains QA saw on this duvet were in the shadows of '
            + ('the throw and the cushion' if n == M0 else 'the pouf and the cushion') + ', fixed there')


BR = (1080, 820, 1900, 1530)
R1 = {'o2-bedding': dict(top=[(0, 19), (170, 33), (300, 42), (420, 56), (540, 80), (600, 98), (632, 114)], side=[(655, 140), (680, 175), (713, 235), (735, 285), (747, 325), (755, 356), (752, 368)],
                         hem=[(700, 394), (640, 425), (575, 456), (520, 485), (490, 505), (430, 523), (395, 552), (350, 575), (316, 592)]),
      'o3-bedding': dict(top=[(0, 14), (170, 25), (300, 36), (420, 47), (540, 72), (600, 92), (640, 110)], side=[(668, 140), (700, 190), (728, 245), (746, 290), (754, 330), (762, 360), (757, 372)],
                         hem=[(705, 398), (640, 428), (570, 457), (520, 485), (480, 508), (420, 530), (385, 550), (340, 575), (322, 590)])}


def m1_bedding():
    for s, q in R1.items():
        L, S = np.float32(orig(M1, s)), orig(M1, s, 'shadow')
        E, D = toned(M1, s), np.float32(orig(M1, 'd-bedding'))
        c = 0
        top, side, hem = (V(q[k], BR, 1.1) for k in ('top', 'side', 'hem'))
        P = spl_open(top + side, 4) + spl_open(hem, 4) + [[hem[-1][0], 1600], [1080, 1600]]
        f = poly(P, .6)
        x_ = np.clip((Xg - 1086) / 6, 0, 1)
        pf = poly(V([(548, 372), (630, 338), (690, 316), (800, 306), (910, 340), (910, 640), (560, 640)], BR, 1.1), 0) > .5     # the pouf of the return and its shade
        kn = (cv2.erode((f > .98).astype(np.uint8), el(3)) > 0) & ~pf & (Xg > 1100)
        col = fill_cloth(E, f > 0, kn, [(62, 58), (40, 80), (90, 30), (25, 110), (120, 10), (15, 60), (-40, 90), (-60, 110), (-20, 130), (150, 60), (0, 150)])
        w = blur(cv2.dilate((pf & (f > 0)).astype(np.uint8), el(2)).astype(np.float32), 3)[..., None]
        C = E * (1 - w) + col * w
        sh = blur(poly(hem + [[hem[-1][0], hem[-1][1] - 14], [hem[0][0], hem[0][1] - 14]], 0), 6)[..., None]
        C = C * (1 - .25 * sh)
        old = L[..., 3] / 255
        old = old * np.where((Xg > 1036) & (Xg < 1100) & (Yg < 836) & (s[1] == '2'), 0, 1)
        a = old * (1 - x_) + f * x_ * np.maximum(old, (Xg > 1500) * (Yg < 1300))
        # under the hem: the dark gap over the bed base, as in the default duvet
        gap = D[..., 3] / 255 * x_ * (Yg > 1130)
        r = np.random.default_rng(3)
        g = np.float32([20, 24, 30]) + blur(r.normal(size=(H, WD)).astype(np.float32), 2)[..., None] * 14
        low = np.clip((Yg - 1390) / 20, 0, 1) * (Xg < 1420)             # the front corner keeps its px
        cl = rgba(C * x_[..., None] + L[..., :3] * (1 - x_[..., None]), a)
        o1, o2 = over(rgba(np.clip(g, 0, 255), gap), edgefill(cl, 1, 1.4)), L.copy()
        o1[..., :3] *= o1[..., 3:] / 255
        o2[..., :3] *= o2[..., 3:] / 255
        out = o1 * (1 - low[..., None]) + o2 * low[..., None]
        out[..., :3] = out[..., :3] / np.maximum(out[..., 3:], 1) * 255
        put(M1, s, out, orig(M1, 'd-bedding', 'shadow'), 'cut again from the return: the fold and the side hem are whole beside the pouf and the nightstand (its own weave where the pouf of the return stood); no strip of the old cushion on the top edge')


def m1_throws():
    for s in ('d-throw', 'o2-throw', 'o3-throw'):
        L = np.float32(orig(M1, s))
        a = L[..., 3] / 255
        put(M1, s, L, drop(a, 3, 7, 6, .34) * drop(a, .5, 2.5, 2.2, .2) * 255, 'one soft shade under the hem instead of the torn grey one, which read as a dark line on the plain duvets (layer px unchanged)')


def m1_benchthrow():
    s = 'd-bench-throw'
    L = np.float32(orig(M1, s))
    q = lab(blur(L[..., :3], .9))
    o = L[..., 3] / 255
    core = cv2.erode((o > .5).astype(np.uint8), el(16)) > 0
    hue = q[..., 1] - .115 * (q[..., 2] - 20)               # honey stays near or above, green falls under
    m = (o > .5) & (core | ((q[..., 1] > -3.2) & (q[..., 2] > 17)))
    m = cv2.morphologyEx(cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, el(3)), cv2.MORPH_OPEN, el(2))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m)
    m = (lb == 1 + int(np.argmax(st[1:, 4]))).astype(np.uint8)
    n, lb, st, _ = cv2.connectedComponentsWithStats(1 - m, connectivity=4)
    for i in range(1, n):
        if st[i, 4] < 1500:
            m[lb == i] = 1
    a = np.minimum(o, np.clip((blur(m.astype(np.float32), 1.3) - .5) * 2.4 + .5, 0, 1))
    S = drop(a, 5, 7, 6, .4) * drop(a, 1, 2.5, 2.2, .22)
    put(M1, s, edgefill(rgba(L[..., :3], a), 1, 1.4), S * 255, 'the green strip of the default throw is out of the layer; one soft shade on the bench and the duvet instead of the grey smear')


def m1_curtain3():
    s = 'o3-curtains'
    E = toned(M1, s)
    b, k = (230, 0, 860, 260), 1.8
    b9, k9 = (200, 0, 880, 910), .9
    head = V([(630, 57), (700, 82), (760, 98), (830, 118), (900, 145), (960, 168), (1010, 188), (1072, 212)], b, k)
    f9 = lambda p: V(p, b9, k9, 0, 1)  # noqa: E731
    right = f9([(566, 975), (566, 1060), (562, 1150), (557, 1230), (552, 1310), (548, 1370), (545, 1400), (549, 1440), (556, 1500), (562, 1560), (566, 1612)])
    left = f9([(478, 1628), (482, 1560), (486, 1500), (490, 1456), (512, 1440), (480, 1428), (455, 1395), (438, 1370), (420, 1330), (405, 1285), (394, 1230), (384, 1170), (374, 1110), (364, 1050), (356, 990), (350, 930), (343, 885)])
    grow = lambda Q, d: [[x + d, y] for x, y in Q]  # noqa: E731
    a = seg(E, head + grow(right, 9) + grow(left, -9), 3, smooth=.45, core=head[1:-1] + grow(right, -8) + grow(left, 9))
    a = np.maximum(a, poly(head + [[822, 150], [585, 90]], .5))
    a = a * (1 - np.clip((Yg - 886) / 3, 0, 1))
    rr = X.rod(V([(425, -12)], b, k)[0], V([(1086, 228)], b, k)[0], 4.2)
    q = lab(rr[..., :3])
    q[..., 0] -= 4
    q[..., 1], q[..., 2] = 4, 14
    rr = np.dstack([bgr(q), rr[..., 3]])
    kn = seg(E, V([(1072, 214), (1100, 224), (1113, 236), (1110, 248), (1092, 250), (1072, 240)], b, k), 2, smooth=.8)
    out = over(over(rr, rgba(E, kn)), edgefill(rgba(E, a), 1, 1.2))
    bd = out[..., 3] / 255
    S = drop(bd, 10, 3, 7, .3) * drop(bd, 3, 2, 3, .14)
    S = np.where(Xg < 640, 1 - (1 - S) * .35, S)
    put(M1, s, out, S * 255, 'cut again from the return to the panel and its tassels: no window, beam or wall in the layer; it hangs on a straight wooden rod with its end knob')


def m1_planter2():
    s = 'o2-planter'
    E = on(M1, s)
    b = (2340, 1030, 2720, 1450)
    body = [(893, 187), (910, 165), (960, 148), (1010, 141), (1050, 133), (1130, 134), (1205, 142), (1290, 160), (1318, 180), (1325, 215), (1315, 235), (1308, 250), (1295, 400), (1275, 560), (1260, 640), (1256, 720), (1235, 763), (1170, 784), (1100, 789),
            (1030, 783), (975, 755), (960, 715), (950, 600), (925, 400), (905, 250), (895, 215)]
    h1 = [(893, 190), (892, 130), (905, 95), (930, 70), (960, 63), (985, 75), (1003, 105), (1015, 150), (995, 160), (910, 180)]
    H1 = [(910, 150), (913, 120), (927, 93), (948, 79), (968, 84), (987, 110), (996, 140), (960, 146), (930, 153)]
    h2 = [(1200, 215), (1200, 185), (1225, 145), (1255, 115), (1285, 101), (1312, 110), (1326, 135), (1327, 190), (1310, 200)]
    H2 = [(1246, 158), (1262, 136), (1284, 119), (1301, 127), (1308, 150), (1308, 170), (1290, 163), (1262, 157)]
    a = cut_many(E, [(V(body, b, 2, 1), []), (V(h1, b, 2, 1), [V(H1, b, 2, 1)]), (V(h2, b, 2, 1), [V(H2, b, 2, 1)])], band=1.6, smooth=.8)
    a = a * (1 - poly(V(H1, b, 2, 1), .5)) * (1 - poly(V(H2, b, 2, 1), .5))
    L = edgefill(rgba(E, a), 1, 1.3)
    fl = np.clip((Yg - 1275) / 40, 0, 1)
    S = 1 - .45 * blur(poly([[2440, 1405], [2570, 1385], [2625, 1392], [2600, 1420], [2520, 1430], [2460, 1424]], 0), 10, 6)
    S = S * (1 - (1 - drop(a, 12, 3, 9, .34)) * (.45 + .55 * fl))
    put(M1, s, L, contact(L, S, .4, .2, 7), 'cut again from the return: the wall shows through both rope handles; one soft shade on the floor and the wall instead of the torn one')


def m0_planter2():
    """the orange patch was a lift that hid the old shadow of the magazine holder; that shadow is gone now"""
    s = 'o2-planter'
    E = toned(M0, s)
    b = (2350, 1060, 2620, 1420)
    f = lambda p: V(p, b, 1.6, 1)  # noqa: E731
    body = f([(486, 132), (500, 110), (560, 98), (640, 93.5), (720, 98), (790, 112), (805, 126), (805, 148), (797, 162), (789, 230), (777, 330), (760, 440), (743, 505), (700, 523), (640, 526), (580, 519), (546, 500), (535, 450), (520, 330), (500, 190), (488, 155)])
    hd = [(f([(488, 135), (487, 95), (500, 65), (525, 46), (545, 48), (565, 70), (580, 108), (560, 125)]), f([(499, 112), (500, 92), (512, 69), (530, 58), (548, 69), (561, 97), (530, 102)])),
          (f([(710, 178), (712, 130), (735, 95), (765, 72), (790, 70), (807, 90), (807, 140), (790, 150), (738, 178)]), f([(748, 101), (765, 88), (785, 81), (796, 92), (796, 110), (775, 104)]))]
    a = np.maximum(poly(spl(body, 3), .5), hand([(p, [h]) for p, h in hd], .5))
    for _, h in hd:
        a = a * (1 - poly(spl(h, 3), .5))
    hold = poly(f([(638, 312), (900, 300), (900, 620), (668, 620), (690, 495), (662, 485), (662, 360)]), 0) > .5
    kn = (cv2.erode((a > .98).astype(np.uint8), el(2)) > 0) & ~hold
    col = fill_cloth(E, a > 0, kn, [(60, 0), (0, 82), (50, 60), (90, 20), (0, 130), (30, 110), (100, 60)])
    w = blur((hold & (a > 0)).astype(np.float32), 1.5)[..., None]
    L = edgefill(rgba(E * (1 - w) + col * w, a), 1, 1.2)
    fl = np.clip((Yg - 1300) / 40, 0, 1)
    S = 1 - .45 * blur(poly([[2425, 1375], [2520, 1378], [2560, 1360], [2580, 1368], [2540, 1396], [2440, 1396]], 0), 9, 6)
    S = S * (1 - (1 - drop(a, 20, 3, 11, .36)) * (.75 + .25 * fl))
    put(M0, s, L, contact(L, S, .4, .2, 7), 'no orange patch and no white line where the magazine holder stood in the return; the basket is whole behind it, the wall shows through the handles; one soft shade')


def m1_tray3():
    s = 'o3-nightstand-tray'
    L = np.float32(orig(M1, s))
    E = L[..., :3].copy()
    a0 = L[..., 3] / 255
    P = V([(95, 556), (120, 549), (200, 527), (325, 498), (345, 498), (480, 511), (640, 527), (785, 541), (793, 549), (793, 600), (793, 660), (560, 658), (320, 631), (105, 604), (96, 596)], (860, 780, 1090, 870), 4, 0, 1)
    P = [[x, y] for x, y in P]
    a = poly(P, .5)
    a = a * np.where(Yg < 829, np.clip(a0 * 1.02, 0, 1), 1)
    miss = (a > 0) & (cv2.erode((a0 > .98).astype(np.uint8), el(2)) == 0)
    kn = (cv2.erode((a0 > .98).astype(np.uint8), el(2)) > 0)
    C = E.copy()
    for d in (24, 40, 60, 90, 120, 150):
        M = np.float32([[1, 0, d], [0, 1, d * .125]])
        sk = cv2.warpAffine(kn.astype(np.float32), M, (WD, H)) > .99
        t = miss & sk
        C[t] = cv2.warpAffine(E, M, (WD, H), flags=cv2.INTER_LINEAR)[t]
        miss &= ~t
    k_ = ((a > 0) & ~miss).astype(np.float32)
    f = (blur(C * k_[..., None], 1.5) + 1e-3 * blur(C * k_[..., None], 7)) / np.maximum(blur(k_, 1.5) + 1e-3 * blur(k_, 7), 1e-6)[..., None]
    big = rgba(np.where(miss[..., None], f, C), a)
    k = .775                                       # 25 cm beside the 30 cm default (157 px): 131 px
    out = warp(big, [[k, 0, 884 - k * 884 + 10], [0, k, 836 - k * 836 - 1]])
    b = out[..., 3] / 255
    S = np.where(Yg < 826, 1, drop(b, 3, 3, 2.5, .4) * drop(b, 7, 4, 5, .15))
    put(M1, s, out, S * 255, 'drawn at 25 cm, its size in the listing: 131 px beside the 157 px of the 30 cm default')


def m1_candles2():
    s = 'o2-candle-holders'
    E = on(M1, s)
    b = (1780, 840, 2010, 940)
    one = [(1162, 138), (1172, 116), (1205, 101), (1280, 95), (1355, 100), (1390, 114), (1398, 135), (1396, 158), (1382, 172), (1342, 184), (1341, 262), (1330, 273), (1280, 280), (1232, 274), (1221, 262), (1221, 187), (1180, 174), (1164, 160)]
    a = cut_many(E, [(V(spl(one, 3), b, 4, 1), []), (V(spl([(x + 270.5, y + 6) for x, y in one], 3), b, 4, 1), [])], band=1.3, smooth=.7)
    L = edgefill(rgba(E, a), 1, 1.2)
    tb = np.clip((Yg - 896) / 3, 0, 1)
    S = 1 - .4 * blur(poly([[1868, 900], [1900, 898], [1912, 902], [1900, 908], [1870, 909]], 0), 4, 2) - .4 * blur(poly([[1936, 902], [1972, 899], [1986, 903], [1970, 910], [1938, 911]], 0), 4, 2)
    S = S * (1 - (1 - drop(a, 5, 3, 3, .2)) * (.5 + .5 * tb))
    put(M1, s, L, contact(L, S, .45, .15, 5), 'cut again from the return: the broken dark line on the left rim is out; a soft shade to the right')


ITEMS = {k: v for k, v in list(globals().items()) if k[:3] in ('k1_', 'k2_', 'k_s', 'm0_', 'm1_', 'bed') and callable(v)}
if __name__ == '__main__':
    for x in sys.argv[1:] or ITEMS:
        cv2.setRNGSeed(12)
        ITEMS[x]()
