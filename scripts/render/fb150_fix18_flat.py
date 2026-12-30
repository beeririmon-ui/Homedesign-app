"""fb150_fix18_flat.py [name ..] ($0): code rows of QA round 18 that are not beds or bodies: two curtains, clean cuts, sizes and shadows of published layers."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_fix18_lib import B, H, WD, before, bgr, clear_shadow, fill, g, lab, near, old, poly, smooth, xx, yy  # noqa: E402,F401
from fb150_fix18_lib import save as _save  # noqa: E402

BW, JW, MW, NW, CW = 'boho-work-W0', 'japandi-work-W0', 'mediterranean-work-W0', 'nordic-work-W0', 'modern-country-work-W0'
el = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))  # noqa: E731


def save(n, s, c, a, S, how):
    _save(n, s, c, a, S, how, 'fb150_fix18_flat.py')


def cast(a, P):
    S = np.ones((H, WD), np.float32)
    for dx, dy, b, k in P:
        S *= 1 - k * g(cv2.warpAffine(np.float32(a), np.float32([[1, 0, dx], [0, 1, dy]]), (WD, H)), b)
    return S


def jw_curtain():
    c, a, S = old(JW, 'o3-curtains')
    P = poly([[380, -5], [499, -5], [500, 6], [508, 17], [522, 22], [544, 36], [560.5, 53], [578, 64], [594, 83], [610, 97], [609, 119], [607, 144], [609, 244], [612.5, 319], [614, 500], [617, 700], [622, 900], [627, 1050], [631, 1150], [631.5, 1267], [625, 1300], [640, 1316], [635, 1324.5], [585, 1329], [596, 1352], [590, 1356.5], [552, 1359], [553, 1383], [546, 1388],
              [520, 1389], [519, 1407], [513, 1410.5], [489, 1407], [487, 1435], [479.5, 1439.5], [414, 1445], [380, 1445]], .7)
    a2 = a * P
    S = cast(a2, [(16, 4, 13, .30), (5, 3, 4, .18)])
    save(JW, 'f18-curtains', c, a2, S, 'the wall, the ceiling, the floor and the plant that lay in the layer cut away by hand; a soft shadow of the cloth')


def bw_curtain():
    c, a, S = old(BW, 'o3-curtains')
    q = lab(c)
    braid = np.interp(yy[:, 0], [0, 300, 680, 1090, 1190, 1290, 1390, 1440], [373, 362, 352, 346, 343, 340, 337, 336])[:, None]
    side = xx < braid
    ok = ((q[..., 0] < 69) & ~((q[..., 1] > 10.5) & (q[..., 2] > 29.5))).astype(np.float32)
    ok = cv2.morphologyEx((ok * (a > .5)).astype(np.uint8), cv2.MORPH_OPEN, el(3))
    a = np.where(side, np.minimum(a, g(ok, .6)), a)
    x = xx[0]
    line = np.interp(x, [330, 451, 600], [1416, 1364, 1299.5]) + 2.2 * np.sin((x - 340) / 9.5)
    tz = poly([[319, 1171], [337, 1171], [341, 1174], [341, 1190], [334, 1195], [319, 1195]], .4)
    tc, ta = near(c, a * tz, .9, 2), a * tz
    o, al = c.copy(), a * np.clip(line[None] - yy + .5, 0, 1) * np.where(xx > 334, 1, (yy < 1441))
    # the lower band of the cloth comes from higher up, whole and opaque
    k = np.clip((yy - line[None] + 34) / 6, 0, 1) * (xx > braid)
    up = cv2.warpAffine(c, np.float32([[1, 0, 0], [0, 1, 34]]), (WD, H), borderMode=cv2.BORDER_REPLICATE)
    lu, lo = lab(up), lab(c)
    o = o * (1 - k[..., None]) + bgr(np.dstack([lu[..., 0] - 1.5, lu[..., 1:]])) * k[..., None]
    al = np.maximum(al, (xx > braid) * (xx < 600) * (yy > 1240) * np.clip(line[None] - yy + .5, 0, 1))
    del lo
    X = [345.]
    while X[-1] < 588:
        X.append(X[-1] + 15.5 - 3.5 * (X[-1] - 345) / 250)
    for i, X0 in enumerate(X):
        k = 1.0 - .22 * (X0 - 345) / 250                           # the cloth goes away from the camera
        Y0 = float(np.interp(X0, x, line)) - 1
        M = np.float32([[k * (.94 if i % 2 else 1.04), .05 * (-1) ** i, 0], [0, k, 0]])
        M[:, 2] = np.float32([X0, Y0]) - M[:, :2] @ np.float32([337, 1174])
        t, m = cv2.warpAffine(tc, M, (WD, H), flags=cv2.INTER_AREA), cv2.warpAffine(ta, M, (WD, H), flags=cv2.INTER_LINEAR)
        m = np.clip(m, 0, 1)[..., None]
        t = t * (.80 + .1 * ((i * 7) % 3 - 1) / 2)
        o, al = o * (1 - m) + t * m, np.maximum(al, m[..., 0])
    b = np.exp(-((yy - line[None] + 1.5) / 2.0) ** 2) * (xx > 338) * (xx < 600)            # the braid the tassels hang from
    bead = .82 + .18 * np.sin(x * 2 * np.pi / 5.2)[None]
    o = o * (1 - b[..., None]) + np.float32([62, 98, 122]) * bead[..., None] * b[..., None]
    al = np.maximum(al, b * (b > .3))
    S = cast(al * (xx > 330), [(13, 5, 9, .28)]) * cast(al * (yy > 1290), [(4, 9, 6, .3)])
    save(BW, 'f18-curtains', o, al, S, 'the tassels and the braid of the side carried along the whole hem; the glass between the side tassels taken out')


def light(n, s):
    q = before(n, s, 'light')
    return None if q is None else (q if q.ndim == 3 else np.dstack([q] * 3)).astype(np.float32)


def closed(n, s):
    """the light with the hole of the old lamp filled from round it"""
    L = light(n, s)
    m = cv2.dilate((old(n, s)[1] > .02).astype(np.uint8), el(15))
    w = (1 - m).astype(np.float32)
    o, done = L.copy(), w > 0
    for k in (5, 12, 30):
        d = g(w, k)
        z = ~done & (d > .04)
        o[z] = (g(L * w[..., None], k) / np.maximum(d, 1e-3)[..., None])[z]
        done |= z
    f = g(m.astype(np.float32), 3)[..., None]
    return L * (1 - f) + g(o, 4) * f


def put_light(n, s, L):
    cv2.imwrite(f'{B.SC}/fb148/{n}/{s}/light.png', np.clip(L + .5, 0, 255).astype(np.uint8))


def scaled(c, a, M, size=(WD, H)):
    """premultiplied warp"""
    p = np.dstack([c * a[..., None], a])
    M = np.float32(M)
    k = np.hypot(M[0, 0], M[1, 0])
    if k < .95:
        p = g(p, .42 / k * .8)
    o = cv2.warpAffine(p, M, size, flags=cv2.INTER_CUBIC)
    al = np.clip(o[..., 3], 0, 1)
    return np.clip(o[..., :3] / np.maximum(o[..., 3:], 1e-3), 0, 255), al


def about(k, cx, cy, x=None, y=None):
    x, y = cx if x is None else x, cy if y is None else y
    return np.float32([[k, 0, x - k * cx], [0, k, y - k * cy]])


def over(c, a, c2, a2):
    n = a2 + a * (1 - a2)
    return (c2 * a2[..., None] + c * (a * (1 - a2))[..., None]) / np.maximum(n, 1e-3)[..., None], n


def small(n, s, new, k, cx, cy, how):
    """a wall lamp to its card size round its own middle, with its shadow and its light"""
    c, a, S = old(n, s)
    M = about(k, cx, cy)
    c2, a2 = scaled(c, a, M)
    S2 = cv2.warpAffine(S, M, (WD, H), flags=cv2.INTER_AREA, borderValue=1)
    save(n, new, c2, a2, S2, how)
    G = light(n, s)
    if G is not None:
        put_light(n, new, cv2.warpAffine(G, M, (WD, H), borderValue=0))


def nh_hooks():
    n = 'nordic-hall-H0'
    c, a, S = old(n, 'o3-wall-hooks')
    C, A, T = np.zeros_like(c), np.zeros_like(a), np.ones_like(S)
    lab_, k = cv2.connectedComponents(cv2.dilate((a > .4).astype(np.uint8), el(5)))[1], .6
    for i in range(1, lab_.max() + 1):
        ys, xs = np.nonzero(lab_ == i)
        if len(xs) < 300:
            continue
        cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
        w = poly([[xs.min() - 34, ys.min() - 25], [xs.max() + 5, ys.min() - 25], [xs.max() + 5, ys.max() + 32], [xs.min() - 34, ys.max() + 32]], 1.5)
        M = about(k, cx, cy)
        c2, a2 = scaled(c, a * (lab_ == i), M)
        C, A = over(C, A, c2, a2)
        T *= cv2.warpAffine(1 - (1 - S) * w, M, (WD, H), flags=cv2.INTER_AREA, borderValue=1)
        print('hook', round(cx), round(cy), xs.max() - xs.min(), ys.max() - ys.min())
    T = cast(A, [(-8, 5, 4.5, .34), (-3, 2, 1.8, .22)])
    save(n, 'f18-wall-hooks', C, A, T, 'each hook to 60 % round its own middle: 10-11 cm; four units')


def hx_lamp():
    n = 'boho-hall-HDx'
    c, a, S = old(n, 'o3-wall-sconce')
    hc, ha, _ = old('boho-hall-HT', 'o3-wall-sconce')
    head = poly([[1926, 208], [1980.5, 208], [1980.5, 238], [1990, 238], [1990, 251], [1981, 252], [1981, 262], [1991, 263.5], [2010, 277], [2024, 297], [2029.5, 318], [2026.5, 340], [2016.5, 360], [2004, 375], [2003, 385], [1955, 389], [1905, 386], [1904, 376], [1889, 358], [1881, 337], [1879, 316], [1885, 295], [1899, 277], [1919, 263], [1926, 262]], .4)
    k = .8
    M = np.float32([[-k, 0, 574 + 1981 * k], [0, k, 367 - 244 * k]])
    c2, a2 = scaled(hc, ha * head, M)
    o = lab(c)
    q = lab(c2)
    m0, m1 = np.median(o[(a > .9) & (yy > 430)], 0), np.median(q[(a2 > .9) & (yy > 385)], 0)
    c2 = bgr(q + (m0 - m1) * (.6, .8, .8))
    rest = a * (1 - poly([[566, 300], [700, 300], [700, 560], [500, 560], [500, 429], [560, 429], [566, 400]], .5))
    # the low knob on the socket
    M2 = np.float32([[-k * .46, 0, 574 + 27 * k + 1954 * k * .46], [0, k * .22, 367 - 34 * k - 9.4 - 210 * k * .22]])
    kc, ka = scaled(hc, ha * poly([[1928, 211], [1980, 211], [1980, 262], [1928, 262]], .3), M2)
    C, A = over(c, rest, bgr(lab(kc) + (m0 - m1) * (.6, .8, .8)), ka)
    C, A = over(C, A, c2, a2)
    save(n, 'f18-wall-sconce', C, A, cast(A, [(11, 9, 10, .30), (4, 4, 4, .22)]), 'the head as drawn for the other hall frame, mirrored: the arm goes into the socket, a low knob on top')
    G = closed(n, 'o3-wall-sconce')
    put_light(n, 'f18-wall-sconce', cv2.warpAffine(G, np.float32([[1, 0, 9], [0, 1, -44]]), (WD, H)))


def jt_cube():
    n = 'japandi-hall-HT'
    c, a, S = old(n, 'o3-wall-sconce')
    q = lab(near(c, a))
    d = [g(cv2.dilate(q[..., 0], el(17)), 3)]
    k = np.clip((d[0] - q[..., 0] - 9) / 8, 0, 1)
    f = 1 - k
    ab = [g(q[..., i] * f, 5) / np.maximum(g(f, 5), 1e-3) for i in (1, 2)]
    edge = d[0] - 3.5 - 2.5 * (k > .9)                       # thin white frame, a touch darker than the lit cloth
    o = np.dstack([q[..., 0] * (1 - k) + edge * k, q[..., 1] * (1 - k) + ab[0] * .7 * k, q[..., 2] * (1 - k) + ab[1] * .62 * k])
    save(n, 'f18-wall-sconce', bgr(o), a, S, 'the dark frame made thin and white, as sold')
    put_light(n, 'f18-wall-sconce', light(n, 'o3-wall-sconce'))


def c0_lights():
    n = 'modern-country-hall-C0'
    c, a, S = old(n, 'o3-picture-lights')
    save(n, 'f18-picture-lights', c, a, clear_shadow(S, 1 - poly([[770, 325], [1010, 345], [1010, 460], [770, 460]], 4)), 'the ghost of an old picture frame under the second lamp out of the shadow file')
    put_light(n, 'f18-picture-lights', light(n, 'o3-picture-lights'))


def swing(n, ball, rel=.78):
    import fb150_w21_diff as X
    body_ = X.D[(n, 'o2-wall-sconce')]['body']
    c, a, S = old(n, 'o2-wall-sconce')
    e = next(p for p in body_ if p[0] == 'e')
    cx, cy, r = e[1], e[2], (e[3] + e[4]) / 2
    arms = np.clip(sum(X.shape(p).astype(np.float32) for p in body_ if p is not e and not (p[0] == 'e' and abs(p[1] - cx) < 12)), 0, 1)
    nr = ball * rel
    bar = poly([[cx - 12, cy - 47], [cx + 12, cy - 47], [cx + 12, cy - nr * .8], [cx - 12, cy - nr * .8]], .5) + poly([[cx - 12, cy + nr * .8], [cx + 12, cy + nr * .8], [cx + 12, cy + 47], [cx - 12, cy + 47]], .5)
    arms = arms * (1 - np.clip(bar, 0, 1))
    disc = (np.hypot(xx - cx, yy - cy) < r - 1).astype(np.uint8)
    x0, y0 = int(cx) - 70, int(cy) - 70
    s_ = (slice(y0, y0 + 140), slice(x0, x0 + 140))
    m = cv2.dilate(arms.astype(np.uint8) | (1 - disc), el(7))
    pc = c.copy()
    pc[s_] = cv2.inpaint(np.clip(c[s_], 0, 255).astype(np.uint8), m[s_], 5, cv2.INPAINT_TELEA)
    k = nr / r
    pc = cv2.warpAffine(g(pc, .5), about(k, cx, cy), (WD, H), flags=cv2.INTER_AREA)
    pa = np.clip(nr - np.hypot(xx - cx, yy - cy) + .5, 0, 1)
    rim = np.clip(1 - np.abs(np.hypot(xx - cx, yy - cy) - nr + 1.2) / 1.3, 0, 1)
    pc = pc * (1 - .22 * rim * ((xx - cx) + (yy - cy) > 0) + .10 * rim * ((xx - cx) + (yy - cy) < 0))[..., None]
    aa = np.minimum(a, g(arms, .55))
    hand = cast(aa, [(2, 3, 1.6, .38)])                                   # the arms lay their shadow on the plate
    C, A = over(pc * hand[..., None], pa, c, aa)
    save(n, 'f18-wall-sconce', C, A, cast(A, [(9, 7, 8, .30), (3, 3, 3, .22)]), 'the wall plate to three quarters of the globe, as in the photo of the SKU; arms and globe as they were')
    put_light(n, 'f18-wall-sconce', closed(n, 'o2-wall-sconce'))


def nw_swing():
    swing(NW, 30)


def jw_swing():
    swing(JW, 38.5)


def jw_cube():
    small(JW, 'o3-wall-sconce', 'f18-wall-sconce~3', .667, 811, 349, 'to 12 cm round its own middle')


def mw_block():
    small(MW, 'o3-wall-sconce', 'f18-wall-sconce', .77, 526, 291, 'to 16 cm, measured on the 12 cm cube of the same wall')


def ng_cable():
    n = 'nordic-girl-K-girl'
    c, a, S = old(n, 'o2-wall-sconce')
    y = np.interp(xx[0], [1300, 1534, 1556, 1580, 1590], [990, 925.5, 919.5, 914, 912])[None]
    k = np.clip(y - yy + .5, 0, 1)
    save(n, 'f18-wall-sconce', c, a * k, clear_shadow(S, k), 'the cable and its shadow end behind the top edge of the board')
    put_light(n, 'f18-wall-sconce', light(n, 'o2-wall-sconce'))


def mw_tray():
    from fb150_w21_relayer import flatten
    n = MW
    L = before(n, 'o3-desk-tray', 'layer').astype(np.float32)
    q = dict(back=[[1175.5, 891], [1178, 886], [1186, 882.5], [1200, 879.8], [1222, 878.4], [1290, 878.2], [1310, 880.5], [1324, 884.5], [1330, 889], [1331.5, 892]],
             front=[[1175.5, 892.5], [1178, 895], [1186, 898.5], [1200, 901.8], [1222, 902.8], [1290, 901.6], [1310, 899.8], [1324, 896.5], [1330, 893.5], [1331.5, 892.4]],
             bottom=[[1175.5, 900], [1178, 904], [1186, 908.4], [1200, 912], [1222, 913.4], [1290, 912], [1310, 909.4], [1324, 904.6], [1330, 899.6], [1331.5, 896]], mid=[891, 890.5], y=893, f=.40, t=1.25)
    o = flatten(L, q)
    c, a = scaled(near(o[..., :3], o[..., 3] / 255), o[..., 3] / 255, about(.68, 1253, 893, 1253, 896))
    low = a * np.clip((yy - 896) / 4, 0, 1)
    save(n, 'f18-desk-tray', c, a, cast(a, [(9, 3, 4, .28)]) * cast(low, [(1, 2.5, 1.6, .45)]), '19 cm, and flat as a tray is seen from this height')


def nb_ring():
    n = 'nordic-bath-B2'
    c, a, S = old(n, 'o3-towel-ring')
    P = smooth([[2350, 1022], [2367, 1037.7], [2384, 1048], [2398, 1053], [2420, 1055.2], [2444, 1056.2], [2470, 1056.6], [2490, 1056.5], [2502, 1054.6], [2512, 1050.5], [2524, 1042], [2536, 1030]], 12)[12:-24]
    m, hi = np.zeros((H * 4, WD * 4), np.uint8), np.zeros((H * 4, WD * 4), np.uint8)
    cv2.polylines(m, [np.int32(P * 4)], False, 255, 21)
    cv2.polylines(hi, [np.int32((P - (0, 1.4)) * 4)], False, 255, 7)
    m, hi = [cv2.resize(v, (WD, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 for v in (m, hi)]
    k = 1 - poly([[2380, 1040], [2512, 1040], [2512, 1075], [2380, 1075]], .4)
    q = lab(c)
    light_ = ((q[..., 0] > 45) & (a > 0)).astype(np.float32)                       # pale wall along the inside of the ring
    a = a * k * (1 - g(light_, .5))
    ring = np.ones_like(c) * np.float32([34, 36, 38]) + g(hi, .8)[..., None] * 26
    c, a = over(c, a, ring, np.clip(m, 0, 1))
    c2, a2 = scaled(near(c, a), a, about(.667, 2446, 925))
    save(n, 'f18-towel-ring', c2, a2, cast(a2, [(6, 7, 5, .30), (2, 3, 1.8, .20)]), 'the lower bar drawn again as one smooth line, the ring to 20 cm')


def nb_soap():
    c, a, S = old('mediterranean-bath-B2', 'o3-soap-dispenser')
    n = 'nordic-bath-B2'
    c2, a2 = scaled(near(c, a), a, about(.9, 2011, 947, 2070, 957))
    q = lab(c2)
    st = (yy > 851)[..., None]
    c2 = np.where(st, bgr(q + np.float32([-3, 1.2, 1])), c2)
    low = a2 * np.clip((yy - 935) / 8, 0, 1)
    save(n, 'f18-soap-dispenser', c2, a2, cast(a2 * (yy > 930), [(12, 1, 7, .32)]) * cast(low, [(2, 3, 2.2, .4)]), 'the same bottle as drawn for the Mediterranean bath: a whole pump with its spout, cream stone')


def cb_bin():
    n = 'modern-country-bath-B1'
    c, a, S = old(n, 'o2-bin')
    cx = 1161.5
    M = np.float32([[-1, 0, 2 * cx], [0, 1, 0]])
    mc, ma = cv2.warpAffine(near(c, a), M, (WD, H)), cv2.warpAffine(a, M, (WD, H))
    fr = 1236 + 16.5 * np.sqrt(np.clip(1 - ((xx - cx) / 66.3) ** 2, 0, 1))              # front rim: the inside of the basket stays
    k = np.clip((1122 - xx) / 5, 0, 1) * np.clip((yy - fr + 3) / 2, 0, 1)
    b = a * (1 - k) + ma * k
    b = np.maximum(b, poly(smooth([[1100, 1240], [1112, 1250], [1130, 1256], [1130, 1330], [1100, 1330]], 8), .5) * (xx < 1131))
    # both sides end in one clean line
    y = np.arange(H, dtype=np.float32)
    hw = np.interp(y, [1215, 1232, 1240, 1300, 1370, 1392, 1408, 1418, 1424, 1431], [0, 66, 67, 66.5, 66.2, 64, 59, 52, 42, 0])
    side = np.clip(hw[:, None] - np.abs(xx - cx) + .5, 0, 1)
    b = np.where(yy > 1236, np.minimum(np.maximum(b, np.where(np.abs(xx - cx) > 60, side * (yy < 1392), 0)), side + (yy > 1414)), b)
    el_ = np.clip((1 - np.hypot((xx - cx) / 66.3, (yy - 1236) / 16.5)) * 16 + .5, 0, 1)
    b = np.where(yy < 1236, np.minimum(b, el_), b)
    z = ((yy > 1265) & (yy < 1390)).astype(np.float32)
    pr = lambda v, w: np.stack([g((v[..., i] * w).sum(0)[None], 7)[0] / np.maximum(g(w.sum(0)[None], 7)[0], 1e-3) for i in range(3)], -1)  # noqa: E731
    lc, lm = lab(c), lab(mc)
    d = pr(lc, z * (a > .9))[1125][None] - pr(lm, z * (ma > .9))
    d[:, 0] -= np.interp(xx[0], [1094, 1104, 1122], [9, 4, 0])
    mc = bgr(lm + np.float32(np.clip(d, -14, 14))[None])
    b = b * np.clip(66.3 - np.abs(xx - cx) + .5, 0, 1)
    f = near(c, a * (1 - k) * (cv2.erode((a > .97).astype(np.uint8), el(3))))
    o = np.where((a > .9)[..., None], c, f) * (1 - k[..., None]) + mc * k[..., None]
    low = b * np.clip((yy - 1395) / 14, 0, 1)
    S = cast(low, [(13, 1, 9, .34), (3, 4, 3, .40)])
    save(n, 'f18-bin', o, b, S, 'the torn left side and the notch in the rim closed with the same weave from the other side')


SPOTS = {'boho-bath-B2': ([(706, 1091, .97), (760, 1081, .95), (813, 1070, .92)])}


def bb_soaps(n='boho-bath-B2', at=None):
    c, a, S = old('boho-bath-B2', 'o3-shower-dispensers')
    n_, lb, st, ce = cv2.connectedComponentsWithStats((a > .5).astype(np.uint8))
    ids = sorted([i for i in range(1, n_) if st[i, 4] > 400], key=lambda i: st[i, 0])
    C, A = np.zeros_like(c), np.zeros_like(a)
    print([st[i].tolist() for i in ids])
    for i, (x, y, k) in list(zip(ids, at or SPOTS[n]))[::-1]:
        m = a * (cv2.dilate((lb == i).astype(np.uint8), el(5)))
        q = lab(c)
        m = m * np.where(yy < st[i, 1] + 34, 1 - np.clip((q[..., 1] - 9) / 4, 0, 1), 1)            # red tile beside the neck of the pump
        ys, xs = np.nonzero((lb == i) & (yy > st[i, 1] + 45))
        c2, a2 = scaled(near(c, m), m, about(k, (xs.min() + xs.max()) / 2, st[i, 1] + st[i, 3], x, y))
        C, A = over(C, A, c2, a2)
    return C, A


def b2_soaps():
    C, A = bb_soaps()
    seat = poly([[596, 1070], [750, 1047], [880, 1064], [684, 1101], [596, 1120]], 1.2)
    low = A * (yy > 1062)
    S = 1 - (1 - cast(low, [(7, -2, 5, .38), (2, 2, 2, .4)])) * seat
    save('boho-bath-B2', 'f18-shower-dispensers', C, A, S, 'all three bottles stand on the seat, behind its front edge')


def b1_soaps():
    n = 'boho-bath-B1'
    C, A = bb_soaps(at=[(1801, 1092.5, .955), (1851.5, 1092.5, .985), (1902.5, 1092.5, 1.01)])
    c, a, _ = old(n, 'o3-shower-dispensers')
    t, q = lab(c), lab(C)
    m = lambda v, w: np.median(v[(w > .9) & (yy > 1045) & (yy < 1085)], 0)  # noqa: E731
    d = m(t, a) - m(q, A)
    C = bgr(q + d * (1, .9, .9) * np.where((yy > 1019)[..., None], 1, (.5, 0, 0)))
    low = A * (yy > 1080)
    save(n, 'f18-shower-dispensers', C, A, cast(A, [(9, 3, 7, .30)]) * cast(low, [(2, 3, 2.4, .42)]), 'the straight bottle with the flat top, as drawn for the other bath frame')


def tulip(n, s, new, L):
    """L: (plate centre x, y, D, side, [arch, cone, shade, rim] now, head x now, tube x, head x wanted, width top, rim)"""
    c, a, S = old(n, s)
    C, A = np.zeros_like(c), np.zeros_like(a)
    for px, py, D, m, (t0, t1, t2, t3), hx, tx, hw, w0, w1 in L:
        q = .90
        X, Y = (xx - px) * m / (D * q), (yy - py) / (D * q)
        u = lambda P: poly([(px + m * D * x, py + D * y) for x, y in P], .35)  # noqa: E731
        head = u([[hx - .13, t1], [hx + .15, t1], [hx + .30, t2 - .0], [hx + 1.1, t3 + .3], [hx - .62, t3 + .3], [hx - .30, t2 + .5], [hx - .27, t2]])
        box = u([[-.7, -1.9], [2.2, -1.9], [2.2, 2.1], [-.7, 2.1]])
        T1, T2, T3, T0 = -.60, -.19, 1.68, -1.31
        # plate, tube and arch: only the arch gets lower and, if wanted, wider
        ys = np.interp(Y, [-3, T0, -.42, 3], [t0 - (3 + T0), t0, -.42, 3])
        ys2 = np.interp(Y, [-3, T0, T1, 3], [t0 - (3 + T0), t0, t1, 3])
        r = np.clip((X - tx) / max(hw - tx, .1), 0, 1)
        ys = ys * (1 - r) + ys2 * r
        xs = np.where(X > tx, tx + (X - tx) * (hx - tx) / (hw - tx), X)
        f = lambda xs, ys, w: [cv2.remap(np.dstack([near(c, a) * (a * w)[..., None], a * w]).astype(np.float32), np.float32(px + m * D * xs), np.float32(py + D * ys), cv2.INTER_CUBIC, borderValue=0)][0]  # noqa: E731
        b = f(xs, ys, box * (1 - head))
        # cone and shade
        yh = np.interp(Y, [-3, T1, T2, T3, 4], [t1 - (3 + T1), t1, t2, t3, t3 + 4 - T3])
        k = np.where(Y < T2, 1.04, np.interp(Y, [T2, T3], [w0, w1]))
        e = f(hx + (X - hw) / k, yh, head)
        for v in (b, e):
            va = np.clip(v[..., 3], 0, 1)
            C, A = over(C, A, np.clip(v[..., :3] / np.maximum(v[..., 3:], 1e-3), 0, 255), va)
    save(n, new, C, A, cast(A, [(L[0][3] * 0 + 9, 7, 8, .24), (3, 3, 3, .16)]), 'the arch lower and the bell wide as in the photo of the SKU (width to height 0.8); 29 cm')
    put_light(n, new, closed(n, s))


def cm_tulip():
    P = ([-1.50, -.55, -.10, 1.565], .95, .37, .97, 1.44, 1.40)
    tulip('modern-country-master-MB0', 'o4-bedside-sconces', 'f18-bedside-sconces', [(679, 418, 62, 1, *P), (2050, 418, 62, -1, *P)])


def cw_tulip():
    tulip(CW, 'o4-wall-sconce', 'f18-wall-sconce~4', [(1937, 309, 58, 1, [-1.55, -.59, -.14, 1.57], .84, .40, .93, 1.40, 1.50)])


def stem(c, a, S, low, src, hem, w, rs):
    """a stem of three balls: the lowest one stays, the two over it are balls of the same picture at the size of the SKU, a short collar under the shade"""
    lx, ly, lr = low
    hx = np.hypot(xx - lx, yy - ly)
    zone = (yy < ly) * (yy > hem) * (np.abs(xx - lx) < lr + 12)
    c0, a0 = near(c, a), a.copy()
    edge = np.clip(lr - hx + .2, 0, 1)
    a = np.where(zone, a * edge, a)
    a = np.where((yy >= ly) & (yy < ly + lr * .5) & (np.abs(xx - lx) < lr + 10), a * edge, a)
    S = np.where(zone, 1, S)
    y = ly - lr
    C, A = np.zeros_like(c), np.zeros_like(a)
    P = []
    for (bx, by, br), r in zip(src, rs):
        cy = y - r + 2.2
        M = about(r / (br - .8), bx, by, lx, cy)
        b = cv2.warpAffine(g(c0, .3), M, (WD, H), flags=cv2.INTER_CUBIC)
        d = np.hypot(xx - lx, yy - cy)
        k = np.clip((r - .2 - d) / 1.0, 0, 1)
        dy = (yy - cy) / r
        b = b * (1 - .30 * np.clip((dy - .72) / .28, 0, 1) - .24 * np.clip((-dy - .80) / .20, 0, 1))[..., None]
        C, A = over(C, A, np.clip(b, 0, 255), k)
        P.append((cy, r))
        y = cy - r
    # collar
    t = np.clip((yy - hem + 6) / (y + 4 - hem + 6), 0, 1)
    k = np.clip(w * (1 - .12 * t) - np.abs(xx - lx) + .5, 0, 1) * np.clip(y + 3 - yy + .5, 0, 1) * (yy > hem - 8)
    u = (xx - lx) / w
    m = np.median(c0[(hx < lr * .5)], 0)
    col = m[None, None] * (.70 + .30 * np.sqrt(np.clip(1 - (u + .25) ** 2, 0, 1)) - .18 * np.clip(1 - (yy - hem) / 5, 0, 1))[..., None]
    C2, A2 = over(col, k, C, A)
    A2 = np.where(yy < hem, 0, A2) if False else A2
    # shade over the collar, balls over the rest
    o, al = over(C2, A2, c, a)
    k = (yy > hem) * A2 * (1 - np.clip(lr - hx + .2, 0, 1))
    return o * (1 - k[..., None]) + C2 * k[..., None], np.maximum(al, A2), S


def cw_lamp():
    c, a, S = old(CW, 'd-desk-lamp')
    C, A, T = stem(c, a, S, (1671.5, 873.5, 24), [(1671, 832, 20.5), (1671, 794.5, 18.8)], 750.5, 12, (23.6, 23.2))
    save(CW, 'f18-desk-lamp', C, A, T, 'three balls of one size and a short collar, as sold; shade, base and shadow as they were')


def jw_lamp():
    c, a, S = old(JW, 'o2-desk-lamp')
    C, A, T = stem(c, a, S, (1720.7, 861.5, 21.6), [(1720.7, 821, 19.5), (1720.7, 787, 17.5)], 743.5, 11, (21.8, 21.6))
    q = lab(C)
    k = (np.clip((744 - yy) / 2, 0, 1))[..., None]
    C = C * (1 - k) + bgr(q + np.float32([-1, -3.2, 5.5])) * k
    save(JW, 'f18-desk-lamp', C, A, T, 'three balls of one size and a short collar, as sold; the shade cream and not pink')
    put_light(JW, 'f18-desk-lamp', light(JW, 'o2-desk-lamp'))


def nw_lamp():
    c, a, _ = old(CW, 'f18-desk-lamp')
    P = np.maximum(poly([[1631, 620], [1707, 620], [1712, 632], [1773, 736], [1771, 741], [1755, 747], [1700, 754], [1640, 754], [1585, 748], [1570, 743], [1567, 737], [1626, 632]], .5), poly([[1645, 750], [1698, 750], [1698, 889], [1712, 891], [1713, 914], [1690, 920], [1650, 920], [1630, 914], [1630, 891], [1645, 889]], .5))
    e = np.where(yy < 748, g(cv2.erode((a * P > .97).astype(np.uint8), el(3)).astype(np.float32), .5), a * P)
    c2, a2 = scaled(near(c, e, .97), e, about(1.04, 1671.5, 918, 1002, 904))
    q = lab(c2)
    c2 = bgr(np.dstack([q[..., 0] + np.where(yy < 730, 0, 1.5), q[..., 1] * .9, q[..., 2] * .92]))
    low = a2 * (yy > 890)
    save(NW, 'f18-desk-lamp', c2, a2, cast(a2, [(16, 8, 14, .13)]) * cast(low, [(5, 1, 4, .3), (1, 2.5, 1.8, .35)]), 'the lamp of the modern-country study: whole pleated shade, three balls of one size, collar, round base')


def bw_tray2():
    c, a, S = old(BW, 'o2-desk-tray')
    k = 1 - np.clip(poly([[1121, 870], [1190, 870], [1190, 940], [1145.5, 940], [1145.5, 909], [1137, 899], [1121, 892.5]], .5), 0, 1)
    save(BW, 'f18-desk-tray~2', c, a * k, clear_shadow(S, 1 - poly([[1140, 850], [1200, 850], [1200, 902], [1140, 902]], 2)), 'the strip of the old cup taken out')


def jt_cushion2():
    n = 'japandi-hall-HT'
    c, a, S = old(n, 'o2-bench-cushion')
    z = poly([[1660, 1163.5], [2042, 1164], [2125, 1214], [1990, 1226], [1985, 1212], [1660, 1185]], 2) * (a > .9)
    lo = g(c * z[..., None], 14) / np.maximum(g(z, 14), 1e-3)[..., None]
    lo = lo + np.random.default_rng(4).normal(0, 2.2, (H, WD, 1)).astype(np.float32)
    save(n, 'f18-bench-cushion~2', c * (1 - z[..., None]) + lo * z[..., None], a, S, 'the see-through streaks in the top of the cushion closed')


if __name__ == '__main__':
    for k in sys.argv[1:]:
        globals()[k]()
        print(k, flush=True)
