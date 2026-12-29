"""fb150_fix11b.py <item> [...] ($0, code only): the last code round on docs/qa/fb150-round11-fix-2026-12-29.* (mediterranean).
HD_SCRATCH/orig holds the manifests as they were before this round. Publish: fb150_fix11_publish.py b write."""
import os
import sys

import cv2
import numpy as np

import fb150_fix11 as X
import fb150_fix11_lib as A
from fb150_fix11 import cutp, drop, soft_poly, spl
from fb150_fix11_lib import H, K1, M0, M1, WD, Xg, Yg, bgr, blur, edgefill, el, fill_cloth, lab, man, orig, over, plate, poly, put, raw, rgba  # noqa: F401


def before(n, s, k='layer'):
    """the first cut of a step: the raw return is brought onto its px"""
    r = man(n)['steps'][s]
    p = ((r.get('fix') or {}).get('previous') or {}).get(k) or r[k]
    return cv2.imread(os.path.join(man(n)['dir'], p), -1)


def raw_as(n, s, k=1.):
    f = A.orig, X.orig
    A.orig = X.orig = before
    try:
        E = A.raw_on(n, s, ks=[k])[0] if k != 1 else raw(n, s)
        return X.toned(n, s, E)
    finally:
        A.orig, X.orig = f


def bedding1():
    s = 'd-bedding'
    L, S = np.float32(orig(M1, s)), orig(M1, s, 'shadow')
    E, P = raw(M1, s), np.float32(plate(M1))
    P_ = [[338, 1018], [343, 1000], [350, 991], [362, 979], [380, 967], [400, 958], [424, 951], [440, 960], [420, 985], [380, 1010], [352, 1022]]
    b = (slice(955, 985), slice(318, 342))
    E = np.clip(E * (P[b].reshape(-1, 3).mean(0) / E[b].reshape(-1, 3).mean(0)), 0, 255)
    out = over(rgba(E, poly(P_, 1.6)), L)
    put(M1, s, out, np.where(out[..., 3] > 250, 255, S), 'the sliver of the blue mattress at the far left is closed with the wall of the return behind the duvet')


def tray0():
    s = 'o3-nightstand-tray'
    P = [[609, 978], [612, 973.5], [620, 969], [632, 966], [641, 965], [688, 964], [705, 963.3], [725, 963.3], [740, 964.5], [752, 967.5], [764, 971.5], [772, 976], [775.5, 981], [775, 984.5], [768, 988.5], [755, 994.5], [742, 999.5],
         [728, 1002.7], [712, 1005], [702, 1005.2], [690, 1003.8], [675, 1002.7], [658, 1002.7], [645, 999.7], [630, 996], [617, 992], [610.5, 987.5], [608.7, 982]]
    E = raw_as(M0, s)
    C = E.copy()
    r = np.random.default_rng(5)
    for y in range(955, 987):
        a, b = E[y, 628:634].mean(0), E[y, 697:703].mean(0)
        t = np.clip((np.arange(634, 698) - 634) / 63., 0, 1)[:, None]
        t = t * t * (3 - 2 * t)
        C[y, 634:698] = a * (1 - t) + b * t
    n = blur(r.normal(size=(H, WD)).astype(np.float32), .7)
    C = C + (n / n.std() * 2.2)[..., None]
    w = poly([[633, 950], [698, 950], [698, 982], [690, 985.5], [660, 986.5], [640, 985], [633, 981]], 1.2)[..., None]
    L = edgefill(rgba(E * (1 - w) + C * w, poly(spl(P, 4), .5)), 1, 1.2)
    a = L[..., 3] / 255
    S = np.where(Yg < 968, 1, drop(a, 3, 4, 3, .4) * drop(a, 8, 5, 6, .15))
    put(M0, s, L, S * 255, 'cut again from the return: its own rim, stone and front are whole; only the foot of the default vase is replaced by one smooth floor')


BUD = [[666.5, 918], [668, 916.8], [672, 917], [675, 919.5], [679, 922.5], [682.5, 923], [685, 921.5], [688, 920.7], [693, 922], [695, 926], [698, 931], [701, 938], [703.5, 947], [705, 957], [706.5, 967], [707.5, 977], [707.7, 985],
       [706, 988.6], [700, 990.2], [688, 990], [675, 988.5], [663, 986.5], [656.5, 984.6], [653.5, 981], [653.5, 975], [655, 967], [656.5, 958], [658.5, 949], [660, 940], [662.5, 931], [664.5, 924]]
PLUM = [[653.5, 780], [655, 778.7], [657, 780.7], [666, 780.3], [679, 780.3], [680, 786], [684, 789.4], [695, 791], [712, 794], [722, 797.5], [729, 802], [734, 809.5], [736.3, 818], [737, 830], [736, 840], [734, 850], [728, 863], [720, 880.5],
        [712, 900], [704, 922], [699, 940], [695, 955], [692, 970], [690, 983], [687, 985.5], [667, 986.5], [648, 985.5], [645, 983], [643, 970], [638, 950], [632, 930], [625, 910], [616, 888], [609.5, 876], [602.5, 858], [598.7, 845],
        [597, 832], [597.5, 820], [599.7, 811.5], [604.7, 803.5], [611.5, 797.2], [620, 793.3], [637, 791.3], [650, 789.3], [653, 786.5]]


def vases0():
    for s, P, k, ef in (('o2-nightstand-vase', BUD, .76, 0), ('o3-nightstand-vase', PLUM, 1.28, 1)):
        a = poly(spl(P, 4), .5)
        L = rgba(raw_as(M0, s, k), a)
        put(M0, s, edgefill(L, 1, 1.3) if ef else L, orig(M0, s, 'shadow'),
            'cut again from the return: the dark rim is whole, no grey corner and no dots; no piece of the tray' if ef == 0 else 'cut again from the return: no dashed line on the shoulder; no piece of the tray')


def throw1():
    s = 'o3-throw'
    L, S = np.float32(orig(M1, s)), orig(M1, s, 'shadow')
    a = L[..., 3] / 255
    z = poly([[1098, 1092], [1118, 1080], [1150, 1080], [1195, 1105], [1198, 1175], [1186, 1190], [1164, 1184], [1140, 1158], [1112, 1124]], 0) > .5
    kn = (cv2.erode((a > .98).astype(np.uint8), el(4)) > 0) & ~z & ((Xg > 1190) | (Yg > 1175))     # the blue in the shade right of it and below
    col = fill_cloth(L[..., :3], z, kn, [(-95, 8), (-85, -10), (-110, 30), (-75, 40), (-130, 0), (-60, -80), (-160, 20)])
    w = blur(z.astype(np.float32), 4)[..., None]
    put(M1, s, np.dstack([L[..., :3] * (1 - w) + col * w, L[..., 3]]), S, 'the torn pale marks near the corner are blue cloth in the shade, with its own weave')


def runner1():
    s = 'o3-table-runner'
    L, S0 = np.float32(orig(K1, s)), np.float32(orig(K1, s, 'shadow')) / 255
    E = raw_as(K1, s)
    far = (Xg > 1150) & (Yg > 925)
    L[far] = 0
    ey = lambda x: np.interp(x, [1172, 1190, 1210, 1240, 1270, 1300, 1330, 1348], [976, 976.5, 976.5, 981, 985.5, 988, 992, 993.5])  # noqa: E731
    body = poly(X.FAR3, .5)
    tas = np.zeros((H, WD), np.float32)
    for x, y in X.KF:
        x = min(x, 1343)
        t = ey(x) - 2.5
        b = y + 30.5
        P = [[x - 2.4, t], [x + 2.4, t], [x + 2.6, y - 4], [x + 4.2, y - 1], [x + 4, y + 2.5], [x + 4.6, y + 6], [x + 6.2, y + 15], [x + 7.4, y + 25], [x + 7, b - .8], [x + 3, b + .4], [x - 3, b + .4], [x - 7.6, b - 1], [x - 8, y + 25],
             [x - 6.8, y + 15], [x - 4.8, y + 6], [x - 4, y + 2.5], [x - 4.2, y - 1], [x - 2.6, y - 4]]
        tas = np.maximum(tas, poly(P, .5, .4))
    # the neck of a tassel runs up into the hem: its px are the cord, not the wall between the two
    C = E.copy()
    for x, y in X.KF:
        x = min(x, 1343)
        c = np.median(E[y - 1:y + 4, x - 2:x + 3].reshape(-1, 3), 0)
        w = poly([[x - 4, ey(x) - 1], [x + 4, ey(x) - 1], [x + 4, y - 1], [x - 4, y - 1]], .8)[..., None]
        C = C * (1 - w) + np.clip(c * .9 + np.sin(Yg * 1.6)[..., None] * 5, 0, 255) * w
    F = over(rgba(C, tas), rgba(E, body))
    out = over(L, F)
    S = np.where(far, drop(tas, 3, 2, 2.5, .28), S0)
    put(K1, s, out, S * 255, 'the tassels of the far end are whole and hang from the hem again')


def vased():
    s = 'd-nightstand-vase'
    L, S = orig(M0, s), np.float32(orig(M0, s, 'shadow')) / 255
    w = np.clip((Yg - 950) / 6, 0, 1) * np.clip((652 - Xg) / 6, 0, 1)
    S = 1 - (1 - S) * (1 - .88 * w)
    put(M0, s, L, S * 255, 'only the shadow: the black patch left of the foot (toward the window) is out; it stained the pale stone of tray 3')


ITEMS = dict(vased=vased, bedding1=bedding1, tray0=tray0, vases0=vases0, throw1=throw1, runner1=runner1)
if __name__ == '__main__':
    for x in sys.argv[1:] or ITEMS:
        cv2.setRNGSeed(11)
        ITEMS[x]()
