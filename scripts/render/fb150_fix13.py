"""fb150_fix13.py <item> [...] ($0, code only): the code fixes of QA round 13 (docs/qa/fb150-round13-2026-12-29.*) for the modern-country and nordic master.
Every item starts from the layer QA saw, so a rerun gives the same file. Publish: fb150_fix13_publish.py."""
import sys

import cv2
import numpy as np

from fb150_fix13_lib import *  # noqa: F401,F403
from fb150_fix13_lib import A


def slub(seed, sg=.6, long=4.):
    """linen: short threads across and along, -1..1 rms 1"""
    r = np.random.default_rng(seed)
    g = lambda: r.normal(size=(H, WD)).astype(np.float32)  # noqa: E731
    a, b = blur(g(), long, sg), blur(g(), sg, long)
    o = a / a.std() + b / b.std()
    return o / o.std()


# ---- 1. allowed options that broke with their neighbours
def p0_bedding2():
    s = 'v-bedding-2'
    L = np.float32(orig(P0, s))
    b, k = (480, 860, 2280, 1530), .7
    f = lambda p, c=1, r=1: V(p, b, k, c, r)  # noqa: E731
    right = f([(2221, 552), (2262, 590), (2322, 632), (2366, 672), (2412, 738)])
    left = f([(1382, 740), (1400, 705), (1436, 656), (1498, 602), (1535, 566), (1560, 548)])
    top = f([(1600, 545), (1700, 550), (1800, 547), (1900, 543), (2000, 541), (2100, 540), (2180, 541)])
    y1 = 1262
    P = spl_open(left, 4) + top + spl_open(right, 4) + [[right[-1][0], y1], [left[0][0], y1]]
    f_ = poly(P, .6)
    a0 = L[..., 3] / 255
    low = Yg > 1236                                   # the foot edge, behind the bed rail, keeps its px
    a = np.where(low, a0 * poly([[640, 1200], [2125, 1200], [2125, 1300], [640, 1300]], .5), f_)
    q = lab(blur(L[..., :3], 1))
    kn = (cv2.erode((a0 > .98).astype(np.uint8), el(5)) > 0) & (f_ > .98) & (q[..., 0] > 42)
    kn &= ~((Yg > 1095) & (Yg < 1122)) & ~((Xg < 760) & (Yg < 1112))        # the seam of the throw of the edit
    col = fill_cloth(L[..., :3], a > 0, kn, [(0, 150), (0, -125), (60, 140), (-60, 140), (120, 130), (-120, 130), (-200, 120), (0, 110), (-300, 60), (200, 130)])
    w = blur(((a > 0) & ~kn & ~low).astype(np.float32), 2)[..., None]
    out = edgefill(rgba(L[..., :3] * (1 - w) + col * w, a), 1, 1.4)
    put(P0, s, out, orig(P0, s, 'shadow'), 'one whole duvet: the cloth goes on where the default throw lay in the edit, up to the right edge (it was a white gap with throws 2 and 3); no wall or tray scraps in the layer')


QB = (1060, 660, 1780, 1000)
QL = [(118, 636), (140, 632), (200, 650), (290, 662), (360, 660), (420, 650), (472, 645), (470, 700), (462, 780), (455, 866), (300, 852), (180, 843), (60, 836), (85, 790), (105, 730), (112, 680)]
QR = [(540, 651), (562, 650), (610, 665), (690, 680), (780, 682), (880, 681), (930, 672), (960, 680), (945, 720), (925, 780), (906, 840), (916, 901), (800, 892), (650, 884), (525, 873), (535, 800), (543, 720)]


def q1_pillows2():
    s = 'v-pillowcases-2r'
    L = np.float32(orig(Q1, s))
    a0 = L[..., 3] / 255
    E = np.float32(over(rgba(np.float32(plate(Q1)), ONE), L))[..., :3]
    pl, pr = (poly(V(p, QB, 1.5, 0, 1), .6, .8) for p in (QL, QR))
    P = np.maximum(pl, pr)
    cu = poly(V([(292, 640), (722, 640), (724, 696), (800, 690), (782, 760), (784, 850), (845, 902), (640, 902), (290, 868)], QB, 1.5, 0, 1), 0) > .5      # the old cushion, its green rim and its baked shade
    q = lab(blur(E, 1))
    kn = (cv2.erode((np.minimum(a0, P) > .98).astype(np.uint8), el(4)) > 0) & ~cu & (q[..., 0] > 45)
    br = np.abs(q[..., 0] - blur(q[..., 0], 9)) > 9                  # buttons stay out of the copied weave
    k2 = kn & (cv2.dilate(br.astype(np.uint8), el(4)) == 0)
    # each pillow is filled from itself only
    col = np.zeros_like(E)
    for p, sh in ((pl, [(70, 0), (100, 0), (130, 6), (160, 10), (40, 0), (190, 10)]), (pr, [(-60, -4), (-90, -8), (-120, -10), (-150, -12), (-30, 0), (-180, -15)])):
        c = fill_cloth(E, p > 0, k2 & (p > .98), sh)
        col = np.where(p[..., None] > 0, c, col)
    # the volume: light on the crown, darker toward the low edge
    v = 1.03 - .13 * np.clip((Yg - 1120 + 1060 - 760) / 160, 0, 1)
    col = np.clip(col * np.where(cu, v, 1)[..., None], 0, 255)
    w = blur((~kn & cu).astype(np.float32), 3)[..., None]
    N = edgefill(rgba(E * (1 - w) + col * w, P), 1, 1.4)
    # of the old layer only the sheet and the headboard on the right stay
    keep = a0 * (Xg > 1500) * (1 - poly(V([(290, 600), (790, 600), (790, 700), (700, 905), (290, 870)], QB, 1.5, 0, 1), 1))
    out = over(np.dstack([L[..., :3], keep * 255]), N)
    S = drop(P, 7, 3, 6, .34) * drop(P, 2, 1.5, 2, .16)
    put(Q1, s, out, S * 255, 'two whole pillows: the green rim and the baked shade of the default cushion are out, the cloth goes on behind any cushion; one soft shade')


VB = (890, 680, 1090, 880)
JAR = [(158, 672), (172, 660), (200, 657), (245, 656), (290, 657), (318, 660), (332, 672), (346, 685), (360, 708), (364, 745), (361, 800), (355, 860), (347, 940), (338, 1010), (331, 1062), (325, 1092), (303, 1104), (243, 1109), (183, 1104), (161, 1090), (155, 1050),
       (146, 990), (139, 930), (131, 860), (125, 800), (122, 745), (126, 710), (140, 686)]
DISH = [(692, 1080), (698, 1066), (722, 1054), (760, 1048), (805, 1045), (845, 1046), (872, 1052), (882, 1066), (886, 1080), (877, 1098), (852, 1112), (815, 1121), (780, 1124), (745, 1118), (716, 1105), (699, 1092)]


def q1_vase2():
    s = 'o2-nightstand-vase'
    L = np.float32(orig(Q1, s))
    a = poly(spl(V(JAR, VB, 3, 0, 1), 3), .5)
    E = L[..., :3].copy()
    y0 = 680 + (1020 - 606) / 3                     # below it the return had the dish in front: the rows go on from here, narrower and darker
    cx = 890 + 243 / 3
    hw = lambda y: np.interp(y, [y0, 846], [100 / 3, 82 / 3])  # noqa: E731
    X_ = cx + (Xg - cx) * hw(y0) / np.maximum(hw(Yg), 1)
    src = cv2.remap(blur(L[..., :3], .4), np.float32(X_), np.float32(np.where(Yg > y0, y0 - 1 - np.clip(Yg - y0, 0, 40) * .5, Yg)), cv2.INTER_LINEAR)
    t = np.clip((Yg - y0 + 3) / 6, 0, 1)[..., None]
    dk = np.interp(Yg, [y0, 838, 848], [1, .86, .6])[..., None]
    C = E * (1 - t) + src * dk * t
    out = edgefill(rgba(C, a), 1, 1.2)
    wall = np.clip((842 - Yg) / 3, 0, 1)
    S = 1 - (1 - drop(a, 74, 34, 5, .24)) * wall
    S = S * (1 - .42 * blur(poly([[962, 842], [1000, 838], [1040, 838], [1050, 842], [1000, 850], [970, 850]], 0), 5, 2))
    put(Q1, s, out, contact(out, S, .5, .2, 5), 'the whole jar: no hole in the shape of the default dish and no piece of wall in the layer; its own shade on the wall and the table')


# ---- 2. the default dish
def q1_dish():
    s = 'd-trinket-dish'
    L = np.float32(orig(Q1, s))
    a0 = L[..., 3] / 255
    a = poly(spl(V(DISH, VB, 3, 1, 1), 3), .45)
    q = lab(L[..., :3])
    hole = poly(V([(690, 1075), (700, 1050), (760, 1040), (812, 1040), (814, 1066), (780, 1074), (735, 1082), (706, 1092)], VB, 3, 1, 1), 0) > .5
    kn = (cv2.erode((a0 > .98).astype(np.uint8), el(1)) > 0) & (a > .9) & (cv2.dilate(hole.astype(np.uint8), el(1)) == 0) & (np.abs(q[..., 0] - np.median(q[..., 0][a0 > .98])) < 13)
    n = d = 0
    for sg, w in ((2, 1), (6, 1e-3), (18, 1e-6)):
        n, d = n + w * blur(L[..., :3] * kn[..., None], sg), d + w * blur(kn.astype(np.float32), sg)
    f = n / np.maximum(d, 1e-9)[..., None]
    w = blur((~kn & (a > 0)).astype(np.float32), .8)[..., None]
    C = L[..., :3] * (1 - w) + f * w
    rim = spl(V(DISH, VB, 3, 1, 1), 3)
    ln = cv2.polylines(np.zeros((H, WD), np.float32), [np.int32(np.float32(rim[24:40]) * 16)], False, 1, 1, cv2.LINE_AA, 4)          # the far lip, a thin light line
    C = C * (1 + .16 * blur(ln, .5)[..., None])
    out = edgefill(rgba(np.clip(C, 0, 255), a), 1, .9)
    put(Q1, s, out, contact(out, drop(a, 4, 1.5, 3, .2), .45, .2, 4), 'one whole dish: the inside is closed where the default vase showed through, no dashed line, no grey sliver on the right; a contact shadow')


# ---- 3. modern country
def p_cushions3():
    for n, sd in ((P0, 5), (P1, 6)):
        s = 'o3-cushions'
        L = np.float32(orig(n, s))
        q = lab(L[..., :3])
        k = 1.0 if n == P0 else 1.12
        l_ = np.interp(q[..., 0] * k, [0, 12, 33.5, 46, 56, 75, 95], [0, 28, 56, 63, 71, 83, 94])
        g = np.clip((3 - q[..., 1]) / 9, 0, 1)
        q[..., 1] = np.where(q[..., 1] < 0, q[..., 1] * 1.2, q[..., 1]) - 1.5 * g
        q[..., 2] = q[..., 2] * 1.1 + 15 * g
        t = slub(sd, .55, 2.6 if n == P0 else 2.1)
        q[..., 0] = l_ + t * 3.4 * np.clip(l_ / 55, .4, 1.1)
        q[..., 1] += t * .5
        out = edgefill(np.dstack([bgr(q), L[..., 3]]), 1, 1.1)
        m = L[..., 3] > 250
        r = lab(out[..., :3])
        print('   green', np.median(r[m & (g > .9)], 0).round(1))
        put(n, s, out, orig(n, s, 'shadow'), 'the greens and yellows of the SKU photo (green L about 50 in this light, was 33 / 26), and a coarse heathered weave in place of the smooth print')


def p0_curtain3():
    s = 'o3-curtains'
    L = np.float32(orig(P0, s))
    q = lab(L[..., :3])
    m = L[..., 3] > 250
    r = np.array([np.median(q[y][m[y]], 0) if m[y].sum() > 20 else [np.nan] * 3 for y in range(H)], np.float32)      # the yellow upper half and the grey lower one: one cloth
    for c in range(3):
        v = r[:, c]
        ok = ~np.isnan(v)
        r[:, c] = np.interp(np.arange(H), np.nonzero(ok)[0], v[ok])
    r = cv2.GaussianBlur(r, (1, 0 or 241), 0, sigmaY=60)
    med = np.median(q[m], 0)
    q -= (r - med)[:, None] * np.float32([.35, 1, 1])
    out = recol(np.dstack([bgr(q), L[..., 3]]), (61., 3.2, 15.5), keepL=1, kL=.78, kab=.25)
    z = lab(out[..., :3])
    t = slub(8, .5, 7)
    z[..., 0] += np.where(t < -.9, (t + .9) * 4.5, t * .7)                     # the brown slub threads
    z[..., 2] += np.where(t < -.9, 1.2, 0)
    put(P0, s, np.dstack([bgr(z), L[..., 3]]), orig(P0, s, 'shadow'), 'the warm natural linen of the SKU (Lab about 60 / 3 / 15, was 72 / 1 / 10), one tone from top to floor, brown slub threads')


PB = (1040, 690, 1700, 960)
PL = [(1183, 62), (1200, 59), (1232, 67), (1290, 84), (1360, 90), (1440, 84), (1500, 72), (1557, 63), (1561, 72), (1550, 120), (1534, 195), (1514, 262), (1508, 318), (1420, 311), (1300, 300), (1200, 290), (1113, 283), (1132, 245), (1152, 195), (1166, 145), (1174, 100)]
PR = [(1572, 66), (1590, 62), (1620, 66), (1670, 82), (1740, 94), (1850, 98), (1950, 90), (2008, 76), (2030, 79), (2026, 105), (2012, 150), (1994, 215), (1980, 275), (1986, 335), (1990, 369), (1900, 361), (1750, 340), (1600, 323), (1497, 318), (1522, 278), (1545, 220),
      (1560, 150)]


def p1_pillows3():
    s = 'o3-pillowcases'
    L = np.float32(orig(P1, s))
    D = np.float32(over(rgba(np.float32(plate(P1)), ONE), orig(P1, 'd-pillowcases')))[..., :3]         # the same cloth in linen: its edge against the white headboard is clear
    a = np.maximum(*(seg(D, V(p, PB, 1.6, 1), 4, smooth=1.2) for p in (PL, PR)))
    a = np.minimum(a, 1)
    out = edgefill(rgba(L[..., :3], a), 2, 1.4)
    S = drop(a, 9, 3, 7, .34) * drop(a, 2.5, 1, 2.2, .18)
    put(P1, s, out, S * 255, 'cut again to the two pillows: no green strip on the headboard, no green wedge and no white hole on the left; one soft shade')


def p1_cushion2():
    s = 'o2-cushions'
    L = np.float32(orig(P1, s))
    P = V([(337, 200), (343, 194), (356, 199), (480, 222), (560, 222), (640, 205), (646, 208), (641, 235), (629, 292), (634, 392), (520, 378), (400, 364), (322, 358), (332, 300)], (1040, 690, 1700, 960), 1.8)
    a = np.minimum(poly(P, .5, .5), L[..., 3] / 255)
    out = edgefill(rgba(L[..., :3], a), 1, 1.3)
    put(P1, s, out, drop(a, 7, 3, 5, .34) * drop(a, 1.5, 2, 2, .25) * 255, 'not in the QA list, found in the combinations: a sliver of the default floral cushion stood right of it; out')


def p1_bench3():
    s = 'o3-bench-throw'
    L = np.float32(orig(P1, s))
    o = L[..., 3] / 255
    f = lambda p: V(p, (120, 1010, 800, 1510), 1.2, 1)  # noqa: E731
    P = f([(853, 285), (862, 235), (880, 178), (903, 140), (960, 108), (1040, 90), (1130, 78), (1200, 66), (1262, 52), (1320, 56), (1380, 70), (1450, 84), (1510, 104), (1562, 128), (1566, 140), (1530, 146), (1420, 180), (1300, 216), (1215, 238), (1198, 262),
           (1199, 340), (1197, 444), (1150, 448), (1112, 437), (1110, 550), (1062, 556), (1030, 540), (960, 440), (985, 408), (956, 380), (962, 340), (935, 312)])
    a = np.minimum(seg(np.float32(over(rgba(np.float32(plate(P1)), ONE), L))[..., :3], P, 5, smooth=1.2), o)
    m = (a > .5).astype(np.uint8)
    dark = (lab(blur(L[..., :3], 1))[..., 0] < 40) & (cv2.erode(m, el(8)) == 0)          # the shade of option 2 on the bench and the floor
    m = cv2.morphologyEx(m & ~dark, cv2.MORPH_OPEN, el(4))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, el(3))
    a = m.astype(np.float32)
    a = np.clip((blur(cv2.erode((a > .5).astype(np.uint8), el(2)).astype(np.float32), 1.2) - .42) * 1.7 + .42, 0, 1)
    out = edgefill(rgba(L[..., :3], a), 3, 1.6)
    q = lab(out[..., :3])                                   # what is left of the green along the hem takes the hue of the cloth
    q[..., 1] = np.maximum(q[..., 1], 1.5)
    S = drop(a, 6, 6, 6, .4) * drop(a, 1, 2.5, 2.2, .22)
    put(P1, s, np.dstack([bgr(q), out[..., 3]]), S * 255, 'the green rim of option 2 and the scraps of floor are out; one soft shade')


ITEMS = {k: v for k, v in list(globals().items()) if k[:3] in ('p0_', 'p1_', 'p_c', 'q1_') and callable(v)}
if __name__ == '__main__':
    for x in sys.argv[1:] or ITEMS:
        cv2.setRNGSeed(13)
        ITEMS[x]()
