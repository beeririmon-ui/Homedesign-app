"""fb150_fix15.py <name ..> ($0, FB157): the rows that failed QA round 15, material baked from our own pictures on 3D bodies (fb150_fix15_lib). Writes $HD_SCRATCH/fb148/<n>/<step>/."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_fix15_lib import (H, WD, Spot, ball, bgr, face, grain, ground, lab, onwall, over, refmid, rend, rings, save, still, strip, tone)  # noqa: E402,F401
from fb150_w21_relayer import source  # noqa: E402

BK, B0, B1, C0, C1 = 'boho-kitchen-D1', 'boho-master-MB0', 'boho-master-MB1', 'modern-country-master-MB0', 'modern-country-master-MB1'
T0, T1 = 'mediterranean-master-MB0', 'mediterranean-master-MB1'
JW, JM, MW, NW, CW, BW = 'japandi-work-W0', 'japandi-master-MB1', 'mediterranean-work-W0', 'nordic-work-W0', 'modern-country-work-W0', 'boho-work-W0'
HOR = {BK: 661, 'boho-kitchen-D2': 663, B0: 680, B1: 651, C0: 722, C1: 641, T0: 688, T1: 654, JW: 712, JM: 646, MW: 702, NW: 712, CW: 700, BW: 712}


def cap(c, l0):
    """a sample that caught the cream backdrop takes the middle of the lit side of the piece"""
    q = lab(c[None])[0]
    b = q[:, 0] > l0
    if b.any():
        c = c.copy()
        c[b] = np.median(c[(q[:, 0] > l0 - 18) & ~b], 0) if ((q[:, 0] > l0 - 18) & ~b).any() else np.median(c[~b], 0)
    return c


def low(P, c, k, h):
    """under the horizon of the light: the wall gets darker to the foot"""
    return c * (1 - k * np.clip(1 - P[:, 2] / h, 0, 1) ** 1.5)[:, None]


def swan_body(ppm):
    im = still('f150-scroll-chamberstick').copy()
    m = im[:, ::-1]                                  # the scroll of that handle on the socket: covered with the other side of the socket
    w = np.zeros(im.shape[:2], np.float32)
    w[424:475, 306:345], w[505:575, 282:345] = 1, 1
    w = cv2.GaussianBlur(w, (0, 0), 2)[..., None]
    sh = cv2.warpAffine(m, np.float32([[1, 0, 2 * 267 - 1023], [0, 1, 0]]), (im.shape[1], im.shape[0]))
    im = (im * (1 - w) + sh * w).astype(np.uint8)
    # r, h (SKU) | y, half width, ratio in the still
    body = [[0, .0600, 401, 1, .2], [.0112, .0600, 401, 42, .20], [.0118, .0640, 398, 46, .20], [.0170, .0645, 392, 66, .24], [.0228, .0645, 389, 82, .25], [.0230, .0628, 393, 83, .25],
            [.0180, .0612, 405, 68, .24], [.0160, .0585, 416, 63, .24], [.0154, .0545, 430, 58, .25], [.0148, .0480, 462, 55, .26], [.0135, .0400, 488, 51, .27], [.0112, .0335, 508, 43, .28], [.0085, .0290, 522, 32, .29], [.0072, .0250, 540, 25, .29],
            [.0078, .0200, 566, 25, .30], [.0092, .0170, 582, 33, .30], [.0094, .0155, 592, 34, .30], [.0105, .0135, 604, 36, .30], [.0135, .0095, 618, 50, .30], [.0190, .0065, 630, 72, .29], [.0300, .0055, 636, 112, .27], [.0370, .0062, 637, 139, .26]]
    dish = [[.0370, .0062, 637, 139, .26], [.0400, .0072, 632, 148, .28], [.0545, .0160, 613, 204, .315], [.0560, .0170, 611, 214, .32]]
    out = [[.0560, .0170, 611, 214, .325], [.0565, .0160, 613, 215, .33], [.0540, .0120, 625, 204, .33], [.0470, .0065, 644, 176, .325], [.0400, .0022, 657, 150, .31], [.0370, 0, 661, 138, .30]]
    p = [rings(body, im, 268, ppm), rings(dish, im, 268, ppm), rings(out, im, 268, ppm, front=True)]
    # handle of the SKU: out of the foot of the socket, up in an S, over the top and down in a curl with a spur
    lv = still('f150-swan-level')
    line = [[545, 652], [575, 648], [605, 630], [635, 590], [665, 535], [690, 480], [720, 435], [760, 408], [800, 397]]
    path = [[.0085, .0270], [.0180, .0262], [.0280, .0290], [.0370, .0380], [.0450, .0540], [.0560, .0680], [.0670, .0690], [.0735, .0600], [.0715, .0480], [.0635, .0430], [.0580, .0465], [.0600, .0510]]
    p.append(strip(lv, line, 9, path, [.0028, .0024, .0023, .0024, .0026, .0029, .0030, .0028, .0026, .0023, .0021, .0022], ppm))
    p.append(strip(lv, line[4:], 9, [[.0650, .0695], [.0690, .0725], [.0700, .0775]], [.0022, .0017, .0008], ppm))
    p[3:] = [(q, cap(c, 60)) for q, c in p[3:]]
    p.append(ball([.0602, 0, .0510], .0028, [40, 72, 98]))
    return [(a, c, None) for a, c in p]


# (n, step, [(x, y, ppm), ..], surface line, front edge, middle L of the piece)
SWAN = [(BK, 'd-candle-holders', [(557, 920, 740), (703, 905, 700)], {}), (B0, 'd-candle-holders', [(1986, 983, 775), (2110, 984, 775)], {}), (B1, 'd-candle-holders', [(1844, 910, 690), (1941, 914, 690)], {}),
        (C0, 'o2-candle-holders', [(1946, 999, 765), (2044, 1001, 765)], {}), (C1, 'o2-candle-holders', [(1763, 919, 600), (1836, 928, 600)], {})]


def swans():
    for n, s, at, x in SWAN:
        L, S = np.zeros((H, WD, 4), np.float32), np.ones((H, WD), np.float32)
        for px, py, ppm in sorted(at, key=lambda q: q[1]):
            sp = Spot(px, py, ppm, HOR[n])
            q, G = rend(swan_body(ppm), sp, shade=.35)
            S *= ground(G, sp, k=.38)
            L = over(L, q)
        mid = [x.get('L', 38), 6, 19]
        save(n, s, grain(tone(L, mid, 1.05)), S, dict(mat='f150-scroll-chamberstick (body), f150-swan-level (handle)', at=at))


def nearest(L, y0=0):
    """a cut layer as a source: the colour runs on over its own edge"""
    a = cv2.erode((L[..., 3] > 235).astype(np.uint8), np.ones((3, 3), np.uint8))
    ys, xs = np.nonzero(a)
    s = (slice(max(ys.min() - 12, 0), ys.max() + 13), slice(max(xs.min() - 12, 0), xs.max() + 13))
    o = L[..., :3].copy()
    o[s] = cv2.inpaint(L[..., :3][s].copy(), 1 - a[s], 3, cv2.INPAINT_TELEA)
    return o


def pub(n, slot, name):
    from fb150_w21_lib import man
    d = man(n)['dir']
    f = n.rsplit('-', 1)[1]
    return cv2.imread(f'{d}/layers/{f}/{slot}/{name}.png', -1)


def raw(n, s, t=1):
    from fb150_fix15_lib import REPO
    return cv2.imread(f'{REPO}/assets/renders/fb148-2026-12-25/raw/{n}/{s}-t{t}.webp')


def onshelf(x, back, ppm, hor, edge, x2=None):
    """ppm at the front edge -> the spot back metres behind it"""
    x0, y0, x1, y1 = edge
    ye = y0 + (x - x0) * (y1 - y0) / (x1 - x0)
    z = 1813 / ppm
    k = z / (z + back)
    return Spot(1360 + (x - 1360) * k, hor - (hor - ye) * k, ppm * k, hor, edge)


def by_line(im, line, cx, yc, rx, q, y1):
    """the front rim of the picture is not an ellipse: columns are moved so that it is one; full at the rim, nothing at y1"""
    x = np.arange(im.shape[1], dtype=np.float32)
    e = yc + rx * q * np.sqrt(np.clip(1 - ((x - cx) / rx) ** 2, 0, 1))
    d = np.interp(x, *np.float32(line).T) - e
    d *= np.abs(x - cx) < rx
    yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]].astype(np.float32)
    w = np.clip((y1 - yy) / np.maximum(y1 - e[None], 1), 0, 1) * np.clip((yy - yc) / np.maximum(e[None] - yc, 1), 0, 1)
    return cv2.remap(im, xx, np.float32(yy + cv2.GaussianBlur(np.float32(d)[None], (0, 0), 6)[0][None] * np.minimum(w, 1)), cv2.INTER_LINEAR)


def bowls():
    im = still('f150-satin-bowl')
    line = [[118, 452], [140, 478], [160, 492], [200, 507], [240, 519], [300, 531], [360, 541], [420, 549], [480, 554], [520, 554], [560, 552], [620, 543], [680, 533], [740, 523], [800, 507], [840, 490], [870, 470], [897, 450]]
    im = by_line(im, line, 508, 443, 390, .283, 640)
    R = [[443, 386], [446, 390], [452, 389], [500, 350], [560, 305], [620, 252], [660, 205], [676, 172], [682, 168], [699, 165]]
    q = [.283, .283, .283, .28, .28, .28, .28, .27, .27, .27]
    hh = [.075, .0742, .0730, .060, .045, .030, .018, .0095, .0085, 0]
    rr = [.1140, .1150, .1150, .1115, .1020, .0865, .0690, .0540, .0505, .0490]
    body = [[r, h, y, rx, k] for (y, rx), k, h, r in zip(R, q, hh, rr)]
    for n, x, ppm, edge, mid, sh in ((CW, 1698, 774, (1500, 418, 1790, 418), [70, 4, 20], [(12, 4, 8, .30), (4, 3, 3, .22)]), (BW, 1808, 788, (1600, 410, 1900, 410), [62, 5, 21], [(9, 5, 7, .42), (3, 3, 3, .28)])):
        sp = onshelf(x, .055, ppm, HOR[n], edge)
        p, c = rings(body, im, 508, sp.ppm, front=True, wave=.0007)
        c = low(p, c, .20, .05)
        L, G = rend([(p, c, None)], sp)
        L = tone(L, mid, 1.15)
        S = onwall(L[..., 3], sh, sp.yedge) * foot(L, sp)
        save(n, 'o2-shelf-object', grain(L), S, dict(mat='f150-satin-bowl', x=x, ppm=ppm))


def foot(L, sp, k=.6):
    """contact line on the front edge of a shelf over the horizon, and the piece darker where it stands"""
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    ed = sp.yedge(xx)
    f = np.clip(1 - (ed - yy) / 5, 0, 1) ** 2 * (yy <= ed)
    L[..., :3] *= (1 - .4 * f)[..., None]
    c = np.nonzero((L[..., 3] * (np.abs(yy - ed + 2) < 1.5)).max(0) > .5)[0]
    e = ((xx >= c.min()) & (xx <= c.max()) & (np.abs(yy - ed) < 1.6)).astype(np.float32)
    return 1 - k * cv2.GaussianBlur(e, (0, 0), 1.0)


def belly():
    im = nearest(pub(JW, 'shelf-object', 'bowl-cj-glutinous-white-belly-bowl-21'))
    im = np.where((np.arange(WD) > 1762)[None, :, None], im, im)
    body = [[.1045, .0645, 361.5, 83, .255], [.106, .0635, 362, 85, .255], [.1052, .0610, 364, 84, .25], [.1015, .0540, 369, 81, .25], [.0940, .0450, 378, 74, .25], [.0855, .0370, 387, 66, .25], [.0815, .0310, 393, 63, .25], [.0785, .0220, 397, 59, .25], [.0710, .0110, 401, 50, .25], [.0600, .0025, 404, 40, .25], [.0560, 0, 405, 37, .25]]
    sp = onshelf(1718, .075, 775, 712, (1500, 417, 1805, 417))
    p, c = rings(body, im, 1717, sp.ppm, front=True, fmax=76, wave=.0004)
    c = low(p, c, .30, .045)
    L, G = rend([(p, c, None)], sp)
    L = tone(L, [57, 1.5, 11], 1.0, .7, kc=.6)
    S = onwall(L[..., 3], [(13, 5, 8, .42), (4, 3, 3, .28)], sp.yedge) * foot(L, sp)
    save(JW, 'o2-shelf-object', grain(L), S, dict(mat='the paid edit of this row (outer wall)', x=1718, ppm=775))


def crock():
    im = raw(BK, 'd-utensil-crock')
    R = [[.0340, .060, 700, 96, .20], [.0345, .0960, 641, 97, .235], [.0360, .0995, 636, 106, .255], [.0385, .1, 636, 112, .265], [.0400, .0975, 640, 116, .27], [.0400, .0945, 647, 115.5, .27], [.0393, .0925, 652, 114, .27], [.0395, .05, 775, 113, .27], [.0388, .010, 886, 110, .27], [.0375, .003, 902, 106, .27], [.0360, 0, 908, 101, .27]]
    for n, x, y, ppm in ((BK, 1690, 741, 430), ('boho-kitchen-D2', 393, 757, 430)):
        sp = Spot(x, y, ppm, HOR[n])
        a, c = rings(R[:5], im, 796, sp.ppm)
        b, d = rings(R[4:], im, 796, sp.ppm, front=True, fmax=86)
        L, G = rend([(a, c, None), (b, d, None)], sp, soft=.36)
        L = tone(L, [48, 13, 35], 1.15)
        S = ground(G, sp, k=.35, sb=3, fb=1.5) * onwall(L[..., 3], [(9, 3, 5, .30), (3, 2, 2.5, .2)], lambda q: np.full_like(q, y - 4))
        save(n, 'd-utensil-crock', grain(L), S, dict(mat='the paid edit of this row, boho-kitchen D1', x=x, y=y, ppm=ppm))


def tapers():
    im = still('sku-taper')
    K = 785.
    P = [[18, 182, 218, 106, .17], [24, 182, 221, 104, .17], [31, 100, 224, 60, .17], [36, 87, 165, 38, .10], [140, 82, 205, 38, .10], [150, 72, 262, 33, .1], [165, 64, 272, 33, .1], [176, 80, 283, 38, .1], [187, 100, 296, 43, .1], [198, 100, 306, 44, .1], [209, 69, 322, 35, .1], [242, 60, 425, 34, .1], [275, 78, 462, 40, .1], [319, 86, 500, 47, .1],
         [363, 81, 520, 45, .1], [396, 62, 540, 34, .1], [407, 65, 555, 36, .1], [418, 87, 573, 43, .1], [429, 86, 585, 44, .1], [440, 67, 602, 36, .1], [451, 62, 612, 33, .1], [473, 68, 440, 35, .1], [528, 82, 480, 44, .1], [594, 89, 505, 47, .1], [612, 88, 520, 45, .1], [622, 60, 540, 34, .1], [633, 58, 618, 33, .1],
         [650, 68, 650, 46, .1], [671, 89, 668, 53, .1], [682, 91, 678, 54, .1], [693, 88, 690, 52, .1], [715, 64, 712, 36, .1], [726, 66, 735, 37, .1], [735, 88, 768, 46, .12], [743, 122, 776, 58, .13], [752, 178, 800, 95, .14], [764, 224, 826, 128, .15], [778, 258, 845, 143, .16], [792, 280, 868, 150, .17], [800, 287, 880, 152, .18], [803, 284, 886, 151, .18]]
    R = [[d / 2 / 2880, (803 - y) / K * .26, a, b * .86, q] for y, d, a, b, q in P]
    sp = onshelf(1201, .062, 740, HOR[MW], (900, 412, 1300, 412))
    p, c = rings(R, im, 511, sp.ppm, front=True, fmax=82)
    c = cap(c, 48)
    L, G = rend([(p, c, None)], sp)
    L = tone(L, [18, .3, 2.5], 1.1, 1.3)
    S = onwall(L[..., 3], [(12, 4, 7, .30), (4, 3, 3, .2)], sp.yedge) * foot(L, sp)
    save(MW, 'd-candle-holder', grain(L), S, dict(mat='sku-taper', x=1201, ppm=740, size='M, 26 cm'))


def dish_pieces(kind, ppm):
    if kind == 'white':            # raw beige rim, fine dots: 8.5 x 2.5 cm
        im = still('f150-white-speck-dish')
        inn = [[0, .0055, 560, 1, .38], [.0385, .0055, 560, 258, .38], [.0395, .0100, 530, 280, .39], [.0397, .0235, 476, 285, .40], [.0405, .0250, 473, 290, .40], [.0418, .0250, 473, 298, .40], [.0425, .0242, 475, 300, .40]]
        out = [[.0425, .0242, 475, 300, .405], [.0425, .0225, 482, 301, .41], [.0422, .0120, 536, 297, .42], [.0405, .0050, 580, 290, .42], [.0365, .0010, 604, 278, .42], [.0350, 0, 607, 274, .42]]
        cx = 515
    else:                          # dense dark specks, brown clay rim: 9 x 2.8 cm
        im = still('f150-cream-dish').copy()
        q = lab(im)
        clay = cv2.GaussianBlur((q[..., 1] > 9.5).astype(np.float32), (0, 0), 1.2)[..., None]
        g = np.random.default_rng(11)
        D = np.zeros(im.shape[:2], np.uint8)
        for x, y, r in zip(g.uniform(230, 790, 3600), g.uniform(360, 740, 3600), 1.0 + g.gamma(1.2, .95, 3600)):
            cv2.ellipse(D, (int(x), int(y)), (max(1, int(r * 1.15)), max(1, int(r * .85))), 0, 0, 360, 255, -1)
        D = cv2.GaussianBlur(D.astype(np.float32) / 255, (0, 0), 1.2)[..., None]
        glz = np.dstack([q[..., 0] * .94 - 2, q[..., 1] * 0 - .4, q[..., 2] * .28])
        glz = glz * (1 - .85 * D) + np.float32([24, 1, 3]) * .85 * D
        rim = np.dstack([q[..., 0] - 7, q[..., 1] * .72, q[..., 2] * .78])
        im = bgr(glz * (1 - clay) + rim * clay)
        inn = [[0, .0060, 545, 1, .40], [.0400, .0060, 545, 206, .40], [.0418, .0110, 520, 226, .42], [.0420, .0262, 482, 233, .43], [.0432, .0280, 479, 240, .435], [.0445, .0280, 479, 244, .435], [.0450, .0272, 481, 245, .435]]
        out = [[.0450, .0272, 481, 245, .435], [.0450, .0255, 487, 246, .44], [.0448, .0140, 535, 246, .445], [.0435, .0070, 566, 243, .45], [.0380, .0040, 574, 240, .45], [.0340, .0025, 575, 236, .45], [.0325, 0, 576, 232, .45]]
        cx = 509
    a, c = rings(inn, im, cx, ppm)
    b, d = rings(out, im, cx, ppm, front=True)
    return [(a, c, None), (b, d, None)]


def dishes():
    for n, s, k, x, y, ppm, mid, x_ in ((T0, 'o3-trinket-dish', 'speck', 735, 985, 733, [60, 0, 4], {}), (T1, 'o3-trinket-dish', 'speck', 1021, 836, 650, [58, 0, 4], {}), (JM, 'o3-trinket-dish', 'white', 1049, 838, 612, [66, 0, 6], dict(light=(-.8, .6, -.2)))):
        sp = Spot(x, y, ppm, HOR[n])
        L, G = rend(dish_pieces(k, ppm), sp, soft=.34)
        L = tone(L, mid, .95)
        save(n, s, grain(L, .8), ground(G, sp, k=.40, sb=3, fb=1.6, foot=.75, **x_), dict(mat='f150-cream-dish, dots of the SKU' if k == 'speck' else 'f150-white-speck-dish', x=x, y=y, ppm=ppm))


def chambers():
    im = raw(T1, 'o3-candle-holders').astype(np.float32)
    im = np.clip(im + 1.3 * np.minimum(im - cv2.GaussianBlur(im, (0, 0), 5), 0), 0, 255)          # the dots of the glaze stay readable at this size
    inn = [[0, .0290, 716, 1, .3], [.0145, .0290, 716, 17, .36], [.0150, .0410, 706, 20, .37], [.0170, .0425, 705, 24, .37], [.0195, .0415, 707, 27.5, .37], [.0202, .0380, 712, 28, .37], [.0208, .0140, 751, 30, .38], [.0225, .0085, 758, 36, .38], [.0370, .0075, 761, 78, .39], [.0470, .0130, 751, 99, .40], [.0510, .0180, 745, 106, .40], [.0532, .0180, 745, 109, .40]]
    out = [[.0532, .0180, 745, 109, .405], [.0530, .0160, 749, 109, .41], [.0500, .0070, 761, 104, .41], [.0430, .0010, 768, 90, .40], [.0410, 0, 770, 86, .40]]
    a = np.radians(np.linspace(250, -60, 14))
    line = [[1143 + 24.5 * np.cos(t), 712 - 24.5 * np.sin(t)] for t in a]
    path = [[.0190, .0330], [.0260, .0435], [.0350, .0485], [.0460, .0470], [.0560, .0400], [.0600, .0300], [.0570, .0210], [.0500, .0165]]
    for n, at, mid in ((T0, [(2003, 1000, 600, 1), (2126, 1001, 600, 0)], [60, 8, 29]), (T1, [(1823, 921, 690, 1), (1911, 927, 690, 0)], [60, 9, 30])):
        L, S = np.zeros((H, WD, 4), np.float32), np.ones((H, WD), np.float32)
        for x, y, ppm, left in at:
            sp = Spot(x, y, ppm, HOR[n])
            p, c = rings(inn, im, 1258, ppm)
            q, d = rings(out, im, 1258, ppm, front=True)
            h, e = strip(im, line, 6, path, .0047, ppm)
            r, G = rend([(p, c, None), (q, d, None), (h, e, (np.pi if left else 0) - sp.phi + (.25 if left else -.25))], sp, shade=.3)
            S *= ground(G, sp, k=.40)
            L = over(L, r)
        L = tone(L, mid, 1.05)
        save(n, 'o3-candle-holders', grain(L), S, dict(mat='the paid edit of this row, MB1', at=at))


def mugs():
    from fb150_w21_shelf import AT, SH
    K1, K2, Q1, Q2 = 'mediterranean-kitchen-D1', 'mediterranean-kitchen-D2', 'boho-kitchen-D1', 'boho-kitchen-D2'
    gi, wi = still('f150-square-mug-green'), still('f150-square-mugs-white')
    G_ = [[.0370, .0895, 317, 176, .262], [.0390, .0885, 320, 181, .262], [.0484, .0220, 655, 226, .27], [.0490, .0170, 674, 228, .27], [.0475, .0120, 690, 223, .27], [.0410, .0072, 718, 195, .27], [.0400, .0060, 730, 166, .27], [.0393, 0, 746, 161, .27]]
    W_ = [[.0370, .0895, 407, 88, .20], [.0390, .0885, 409, 89.5, .20], [.0484, .0220, 590, 110, .21], [.0490, .0170, 599, 111, .21], [.0475, .0120, 607, 109, .21], [.0410, .0072, 620, 100, .21], [.0400, .0060, 625, 95, .21], [.0393, 0, 636, 93, .21]]
    gl = [[690, 372], [730, 369], [770, 367], [800, 373], [820, 392], [830, 425], [837, 520], [834, 595], [816, 632], [775, 647], [730, 652]]
    wl = [[288, 437], [312, 436], [334, 434], [348, 440], [355, 460], [359, 500], [363, 540], [360, 557], [344, 570], [312, 575]]
    hd = [[.0385, .0750], [.0500, .0765], [.0590, .0755], [.0645, .0700], [.0655, .0600], [.0655, .0470], [.0625, .0370], [.0540, .0335], [.0440, .0330]]
    WALL = {K1: (15, 6), Q1: (15, 6), K2: (-13, 5), Q2: (-12, 5)}
    for n, im, R, cx, ln, hw, mid, kk in ((K1, gi, G_, 492, gl, 13, [26, 1.5, 11.5], 1.0), (K2, gi, G_, 492, gl, 13, [29, 1.5, 11.5], 1.0), (Q1, wi, W_, 189, wl, 9.5, [73, 1, 11], 1.1), (Q2, wi, W_, 189, wl, 9.5, [69, 1.5, 12], 1.1)):
        sh = SH[n]
        L, foot_ = np.zeros((H, WD, 4), np.float32), 1
        for i, x in enumerate(AT[n][1]):
            o = sh.at(x, .058)
            ppm = 1813 / o[2]
            sp = Spot(1360 + 1813 * o[0] / o[2], sh.hor - 1813 * o[1] / o[2], ppm, sh.hor, sh.e)
            p, c = rings(R, im, cx, ppm, front=True, mirror=n[-1] == '2')
            h, e = strip(im, ln, hw, hd, .0042, ppm, 1.4)
            q = lab(cap(e, 46 if im is gi else 97)[None])
            q[..., 1:] = np.float32([1.5, 11]) * .55 + q[..., 1:] * .45 if im is gi else q[..., 1:] * .8
            r, G = rend([(p, c, None), (h, bgr(q)[0], -.1)], sp, soft=.36)
            foot_ = foot_ * foot(r, sp, .55)
            L = over(L, r)
        L = tone(L, mid, kk)
        dx, dy = WALL[n]
        S = onwall(L[..., 3], [(dx, dy, 7, .46), (dx * .35, dy * .6, 3, .26)], sh.yedge) * foot_
        save(n, 'o2-mug-set', grain(L), S, dict(mat='f150-square-mug-green' if im is gi else 'f150-square-mugs-white'))


def slab():
    im = raw(JM, 'o2-trinket-dish')
    sp = Spot(1038, 837.5, 612, HOR[JM])
    a, h = .05, .010
    c = [[-a, -a], [a, -a], [a, a], [-a, a]]                    # front left, front right, back right, back left; then turned
    t = np.radians(54.7)
    c = [[x * np.cos(t) - y * np.sin(t), x * np.sin(t) + y * np.cos(t)] for x, y in c]
    P = lambda i, z: [c[i][0], c[i][1], z]
    # after the turn: 0 = front corner, 1 = right, 2 = back, 3 = left
    top = face([P(3, h), P(2, h), P(1, h), P(0, h)], im, [[1246, 772], [1360, 743], [1484, 770], [1383, 803]], 612)
    lf = face([P(3, h), P(0, h), P(0, 0), P(3, 0)], im, [[1244, 773], [1383, 806], [1381, 830], [1246, 792]], 612, .9)
    rt = face([P(0, h), P(1, h), P(1, 0), P(0, 0)], im, [[1383, 806], [1487, 772], [1489, 786], [1383, 830]], 612, .8)
    L, G = rend([(*q, -sp.phi) for q in (top, lf, rt)], sp, soft=.40)
    L = tone(L, [62, 3, 15], .9)
    S = ground(G, sp, light=(-.8, .6, -.2), k=.45, sb=3, fb=1.8, foot=.85)
    save(JM, 'o2-trinket-dish', grain(L), S, dict(mat='the paid edit of this row', x=1038, y=837.5, ppm=612))


def blackdish():
    from fb150_w21_relayer import tilt
    im = raw(JM, 'd-trinket-dish', 2)
    out = [[1367, 816], [1373, 805], [1381, 789], [1391, 775], [1406, 767], [1425, 764], [1445, 760], [1460, 750], [1471, 743], [1495, 740], [1525, 739], [1560, 742], [1590, 746], [1604, 749], [1610, 754], [1610, 762], [1607, 770], [1610, 777], [1609, 784], [1599, 796], [1580, 812], [1550, 827], [1520, 837], [1490, 841], [1455, 841], [1420, 836], [1390, 828], [1372, 821]]
    m = cv2.fillPoly(np.zeros(im.shape[:2], np.uint8), [np.int32(out)], 255)
    m = cv2.erode(m, np.ones((3, 3), np.uint8))
    src = cv2.inpaint(im[700:880, 1330:1650], 255 - cv2.erode(m, np.ones((5, 5), np.uint8))[700:880, 1330:1650], 4, cv2.INPAINT_TELEA)
    im = im.copy()
    im[700:880, 1330:1650] = src
    k = 900 / im.shape[1]
    # raw -> frame, with the registration of the row
    A_ = np.float32([[1.00059, 1e-5, -.20741], [8e-5, .9919, 1.91642]])
    M = A_ @ np.float32([[k, 0, 0], [0, 506 / im.shape[0], 0], [0, 0, 1]])
    M[:, 2] += (522, 567)
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.4)
    q = np.dstack([cv2.GaussianBlur(im.astype(np.float32), (0, 0), 1.2), a])
    L = cv2.warpAffine(q, M, (WD, H), flags=cv2.INTER_LINEAR)
    L = tilt(L, [.76, .13, 1008, 844])
    L[..., 3] /= 255
    L = tone(L, [15, .5, 1], 1.2)
    a = L[..., 3]
    ys = np.nonzero((a > .5).any(1))[0]
    yy = np.mgrid[0:H, 0:WD][0]
    S = onwall(a * np.clip((yy - (ys.max() - 9)) / 3, 0, 1), [(2, 1.5, 1.8, .55), (7, 2, 4, .30)])
    save(JM, 'd-trinket-dish', grain(L, .8), S, dict(mat='the paid edit of this row (t2), cut again by hand'))


def bookends():
    """two boards 10 x 15.3 x 1.2 cm, turned to the camera; over the horizon the metal feet and the lower ends lie behind the front edge of the shelf"""
    im = still('qa-walnut')
    F1, E1 = [[176, 284], [371, 313], [374, 742], [184, 696]], [[374, 315], [394, 317], [394, 736], [376, 742]]
    F2, E2 = [[559, 292], [771, 320], [768, 762], [560, 708]], [[773, 322], [792, 325], [790, 756], [772, 762]]
    L, S = np.zeros((H, WD, 4), np.float32), np.ones((H, WD), np.float32)
    w, h, th, t = .10, .153, .012, np.radians(56)
    for x, f, e, l0 in ((1403, F1, E1, 1), (1463, F2, E2, .94)):
        sp = onshelf(x, .085, 775, 712, (1300, 417, 1805, 417))
        c, s = np.cos(t), np.sin(t)
        A = lambda u, v, z: [u * c + v * s, -u * s + v * c, z]          # u along the face, v into the board; the right edge is the near one
        P = [face([A(-w / 2, 0, h), A(w / 2, 0, h), A(w / 2, 0, 0), A(-w / 2, 0, 0)], im, f, sp.ppm, l0), face([A(w / 2, 0, h), A(w / 2, th, h), A(w / 2, th, 0), A(w / 2, 0, 0)], im, e, sp.ppm, l0 * 1.1)]
        r, G = rend([(*q, 0) for q in P], sp, soft=.38)
        S *= onwall(r[..., 3], [(10, 4, 7, .34), (3, 3, 2.5, .26)], sp.yedge) * foot(r, sp)
        L = over(L, r)
    L = tone(L, [31, 11, 16], 1.0)
    save(JW, 'd-bookends', grain(L), S, dict(mat='qa-walnut', x=[1403, 1463], ppm=775))


def crate():
    im = still('sku-crate')
    SL = [[[364, 472], [905, 364], [903, 444], [364, 556]], [[364, 600], [904, 482], [900, 552], [364, 680]], [[364, 718], [900, 594], [896, 680], [364, 796]]]
    PO, SD = [[610, 250], [660, 250], [660, 395], [610, 395]], [[132, 598], [346, 712], [346, 806], [132, 684]]
    w, d, h, pw, th = .29, .205, .13, .032, .010
    sp = onshelf(1039, d / 2 + .02, 685, HOR[MW], (900, 412, 1300, 412))
    g, X, Y = sp.ppm, w / 2, d / 2
    P = []

    def q(c, t, k, hole=None):
        P.append((*face(c, im, t, g, k, hole), 0))
    sub = lambda Q, a, b: [[Q[0][0] + (Q[1][0] - Q[0][0]) * a, Q[0][1] + (Q[1][1] - Q[0][1]) * a], [Q[0][0] + (Q[1][0] - Q[0][0]) * b, Q[0][1] + (Q[1][1] - Q[0][1]) * b], [Q[3][0] + (Q[2][0] - Q[3][0]) * b, Q[3][1] + (Q[2][1] - Q[3][1]) * b], [Q[3][0] + (Q[2][0] - Q[3][0]) * a, Q[3][1] + (Q[2][1] - Q[3][1]) * a]]
    zs = [(.127, .091), (.081, .047), (.037, .003)]
    for i, (z1, z0) in enumerate(zs):
        a = X - .004
        q([[-a, -Y + .004, z1], [a, -Y + .004, z1], [a, -Y + .004, z0], [-a, -Y + .004, z0]], SL[i], 1.)                   # front
        q([[-a, -Y + .004, z0], [a, -Y + .004, z0], [a, -Y + .004 + th, z0], [-a, -Y + .004 + th, z0]], sub(SL[i], .1, .9), .42)      # its lower side
        q([[-a, Y - .012, z1], [a, Y - .012, z1], [a, Y - .012, z0], [-a, Y - .012, z0]], SL[(i + 1) % 3], .42)                 # the back wall, inside
        b = Y - .004
        q([[X - .004, -b, z1], [X - .004, b, z1], [X - .004, b, z0], [X - .004, -b, z0]], sub(SL[(i + 1) % 3], .15, .8), .80, [.33, .28, .67, .72, 5.4] if i == 0 else None)     # right side
        for k in (-1, 1):
            q([[k * (X - .015), -b, z1], [k * (X - .015), b, z1], [k * (X - .015), b, z0], [k * (X - .015), -b, z0]], sub(SL[i], .3, .9), .34)              # sides from inside
        q([[X - .004, -b, z0], [X - .004, b, z0], [X - .014, b, z0], [X - .014, -b, z0]], sub(SL[i], .3, .8), .36)
    for k in (-1, 1):                                                                                            # corner posts, outside of the boards, a little higher
        x0, x1 = sorted((k * X, k * (X - pw)))
        q([[x0, -Y, h], [x1, -Y, h], [x1, -Y, 0], [x0, -Y, 0]], PO, 1.06 if k < 0 else 1.0)
        q([[x0, Y - .012, h], [x1, Y - .012, h], [x1, Y - .012, 0], [x0, Y - .012, 0]], PO, .45)
    for y0, y1 in ((-Y, -Y + pw), (Y - pw, Y)):
        q([[X, y0, h], [X, y1, h], [X, y1, 0], [X, y0, 0]], PO, .84)
    q([[-X + pw, -Y, h], [-X + pw, -Y + .004, h], [-X + pw, -Y + .004, 0], [-X + pw, -Y, 0]], PO, .7)
    L, G = rend(P, sp, soft=.38)
    L = tone(L, [54, 11, 28], 1.0)
    S = onwall(L[..., 3], [(12, 5, 8, .34), (4, 3, 3, .24)], sp.yedge) * foot(L, sp)
    save(MW, 'd-shelf-boxes', grain(L), S, dict(mat='sku-crate', x=1039, ppm=685))


def tray():
    """organic travertine tray 24 x 17 x 1.8 cm: thick rounded rim, sunk floor; stone of our own travertine still, the form shaded softly"""
    im = still('f150-travertine-disc')[300:740, 310:690].astype(np.float32)
    im = im / np.maximum(cv2.GaussianBlur(im, (0, 0), 45), 1) * 200
    im = 200 + (im - 200) * .62
    from fb150_w21_mat import spline
    O = np.float64([[130, 290], [165, 235], [225, 203], [290, 200], [370, 215], [450, 235], [520, 270], [570, 330], [600, 390], [600, 440], [560, 490], [490, 520], [410, 532], [350, 535], [310, 505], [260, 485], [205, 455], [185, 410], [150, 365]])
    O[:, 1] *= -1.2
    O -= O.mean(0)
    v = np.linalg.svd(O, full_matrices=False)[2]
    O = O @ v.T
    O = (O - (O.max(0) + O.min(0)) / 2) / np.ptp(O, 0) * (.24, .17)
    O = np.float64(spline(O, True, 60))
    if np.sum(O[:, 0] * np.roll(O[:, 1], -1) - np.roll(O[:, 0], -1) * O[:, 1]) < 0:
        O = O[::-1]
    a = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([O, O[:1]]), axis=0).T))]
    ppm = 450
    n = int(a[-1] * ppm * 5 * 1.8)
    s = np.linspace(0, a[-1], n, endpoint=False)
    O = np.stack([np.interp(s, a, np.r_[O[:, i], O[0, i]]) for i in (0, 1)], 1)
    T = np.roll(O, -3, 0) - np.roll(O, 3, 0)
    N = np.stack([-T[:, 1], T[:, 0]], 1) / np.linalg.norm(T, axis=1, keepdims=True)              # to the inside
    sec = np.float64([[.006, 0], [.0015, .0025], [0, .0075], [.0010, .0125], [.0045, .0165], [.0095, .0180], [.0150, .0168], [.0210, .0130], [.0280, .0105], [.0340, .0100]])
    ds = np.r_[0, np.cumsum(np.hypot(*np.diff(sec, axis=0).T))]
    q = np.linspace(0, ds[-1], 260)
    d, h = np.interp(q, ds, sec[:, 0]), np.interp(q, ds, sec[:, 1])
    dd, dh = np.gradient(cv2.GaussianBlur(d[None], (0, 0), 7)[0]), np.gradient(cv2.GaussianBlur(h[None], (0, 0), 7)[0])
    k = np.hypot(dd, dh) + 1e-12
    P = (O[None] + N[None] * d[:, None, None]).reshape(-1, 2)
    nz, nn = np.repeat(dd / k, n), np.repeat(-dh / k, n)                                  # normal: outwards is -N
    M = np.stack([np.tile(N[:, 0], 260) * nn, np.tile(N[:, 1], 260) * nn, nz], 1)
    P = np.column_stack([P, np.repeat(h, n)])
    x, y = np.meshgrid(np.arange(-.12, .12, .00025), np.arange(-.085, .085, .00025))
    f = (cv2.fillPoly(np.zeros(x.shape, np.uint8), [np.int32((O + N * .033 + (.12, .085)) / .00025)], 1) > 0).ravel()
    P = np.vstack([P, np.column_stack([x.ravel()[f], y.ravel()[f], np.full(f.sum(), .0100)])])
    M = np.vstack([M, np.tile([[0, 0, 1.]], (f.sum(), 1))])
    lt = np.float64([-.55, .35, .75])
    lt /= np.linalg.norm(lt)
    ao = np.clip(.55 + P[:, 2] / .010, .55, 1) * np.where(P[:, 2] < .0125, np.where(M[:, 2] > .8, .93, 1), 1)
    sh = (.36 + .34 * (.5 + .5 * M[:, 2]) + .44 * np.clip(M @ lt, 0, 1)) * ao
    from fb150_fix15_lib import samp
    C = samp(im, (P[:, 0] + .125) * 1500, (P[:, 1] * 1.0 + .10 + P[:, 2] * .8) * 1500 + 60) * sh[:, None]
    sp = Spot(1117, 902, ppm, HOR[NW])
    L, G = rend([(P, C, np.radians(178))], sp, soft=.36)
    L = tone(L, [78, 4, 13], .9)
    S = ground(G, sp, light=(-.6, .75, -.1), k=.30, sb=3.5, fb=1.5, foot=.55)
    save(NW, 'd-desk-tray', grain(L, .8), S, dict(mat='f150-travertine-disc', x=1117, y=902, ppm=ppm))


def closed(L, line, goal, y1):
    """the open mouth of a cut vase shut: the front lip goes up from line to goal, fading out to y1 on the wall; what is over the lip goes"""
    h, w = L.shape[:2]
    Q = L.astype(np.float32).copy()
    x = np.arange(w)
    a, b = [cv2.GaussianBlur(np.interp(x, *np.float64(q).T).astype(np.float32)[None], (0, 0), 1.2)[0] for q in (line, goal)]
    in_ = (x >= line[0][0]) & (x <= line[-1][0])
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    my = a[None] + (yy - b[None]) * (y1 - a[None]) / (y1 - b[None])
    my = np.where(in_[None] & (yy < y1), my, yy).astype(np.float32)
    Q[..., :3] *= Q[..., 3:] / 255
    o = cv2.remap(Q, xx, my, cv2.INTER_LINEAR)
    v = np.where(in_[None], np.clip(yy - b[None] + .5, 0, 1), np.clip(yy - np.where(x < line[0][0], b[line[0][0]], b[line[-1][0]])[None] + .5, 0, 1))
    o *= v[..., None]
    a_ = o[..., 3:]
    return np.dstack([o[..., :3] / np.maximum(a_, 1) * 255, a_ / 255])


def sills():
    for n, f, line, goal, y1 in (
            (B0, 'vase-cj-coarse-sand-white-tall', [[202, 731], [205, 737], [210, 742], [217, 746.5], [226, 748.5], [234, 747], [242, 743], [250, 739.5], [257, 736], [262, 733], [264, 734]], [[202, 731], [207, 729.5], [216, 730], [226, 731], [236, 730.5], [248, 729], [258, 729], [264, 731]], 805),
            (B1, 'vase-cj-coarse-sand-white-tall--v2', [[480, 657], [484, 660], [490, 665], [496, 667.5], [502, 668], [508, 666], [514, 662.5], [520, 658.5], [524, 655.5], [526, 656]], [[480, 657], [486, 655], [494, 655], [502, 656], [510, 655.5], [518, 654], [526, 655]], 712)):
        L = closed(pub(n, 'sill-vase', f), line, goal, y1)
        S = cv2.imread(pubfile(n, 'sill-vase', f).replace('/layers/', '/shadows/'), -1)
        S = (S[..., 0] if S.ndim == 3 else S).astype(np.float32) / 255
        save(n, 'd-sill-vase', L, S, dict(mat='the pixels of the published layer; the mouth shut at the height of the frame'))


def pubfile(n, slot, name):
    from fb150_w21_lib import man
    return f"{man(n)['dir']}/layers/{n.rsplit('-', 1)[1]}/{slot}/{name}.png"


def jugs():
    """body of the squat milk jug still, handle of the relief jug still, seen from under the shelf"""
    from fb150_w21_mat import spline
    im, hi = still('f150-milk-jug-squat')[..., :3], still('sku-relief-jug')[..., :3]
    rim = [[198, 252], [215, 236], [240, 225], [275, 222], [310, 228], [350, 244], [400, 266], [440, 284], [480, 302], [520, 317], [560, 326], [600, 327], [640, 319], [665, 307], [684, 292]]
    out = rim + [[676, 306], [664, 330], [661, 355], [665, 382], [690, 401], [720, 430], [745, 470], [756, 520], [754, 570], [741, 620], [714, 670], [679, 714], [640, 744], [617, 759], [621, 775], [617, 790], [634, 805], [659, 825], [675, 845], [679, 862], [660, 884], [610, 899], [550, 907], [490, 909], [420, 905], [360, 894], [326, 875], [319, 858], [331, 830], [361, 806], [376, 790], [371, 765], [346, 740], [291, 690], [251, 630], [231, 570], [227, 500], [239, 440], [266, 395], [301, 375], [319, 360], [316, 330], [296, 300], [266, 276], [231, 263]]
    m = cv2.fillPoly(np.zeros((2048, 2048), np.uint8), [np.int32(np.float32(out) * 2)], 255)
    m = cv2.GaussianBlur(cv2.resize(m, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32), (0, 0), 1.2)
    for n, x, ybase, ppm, rt, edge, mid in ((C0, 2332, 335, None, (.30, .213), (2233, 335, 2720, 335), [79, 2, 15]), (C1, 2147, 268, None, (.285, .204), (2053, 276.3, 2230, 257.6), [78, 2, 13])):
        a0, b0 = rt
        k = 163 / 760.                                      # the size of the row: 163 px from the handle to the foot
        ppm = 765.
        mm = k / ppm
        O = [[346, 316, 680, .19], [358, 319, 661, .19], [372, 312, 662, .19], [386, 284, 668, .19], [400, 261, 689, .18], [430, 243, 719, .175], [470, 231, 744, .17], [520, 228, 756, .17], [570, 231, 754, .175], [620, 247, 740, .18], [670, 276, 714, .20], [715, 319, 678, .22], [744, 352, 640, .23], [760, 371, 617, .24], [775, 375, 620, .24], [790, 373, 618, .25], [806, 356, 635, .25], [826, 334, 658, .26], [845, 321, 675, .26], [860, 318, 679, .26]]
        body = [[(r - l) / 2 * mm, (862 - y) * mm, y, (r - l) / 2 - (12 if 600 < y < 800 else 2), q, (l + r) / 2 - 498, ((l + r) / 2 - 498) * mm] for y, l, r, q in O]
        e = lambda u: edge[1] + (u - edge[0]) * (edge[3] - edge[1]) / (edge[2] - edge[0])
        sp = onshelf(x, 181 * mm + .012, ppm, HOR[n], edge)
        sm = cv2.GaussianBlur(im, (0, 0), 1.2)
        P, C = rings(body, sm, 498, ppm, front=True, fmax=84)
        F0, G = rend([(P, C, None)], sp, soft=.40)
        yb = sp.hor - (sp.hor - sp.yedge(np.float64(x))) * 0 - 0
        # the lip: over the neck ring, pushed up as much as that ring turns
        yy, xx = np.mgrid[0:1024, 0:1024].astype(np.float32)
        u = np.clip(1 - ((xx[0] - 498) / 178) ** 2, 0, 1)
        rl = np.interp(xx[0], *np.float32(rim).T)
        c0 = 350 + 178 * .19 * np.sqrt(u)                          # the neck ring in the picture
        Dn, Dr = 178 * (.19 + a0) * np.sqrt(u), 178 * (.19 + a0) * u ** 1.0 * .92
        tn, tr = c0 - Dn, rl - Dr
        w_ = (yy - tr[None]) / np.maximum(tn - tr, 1)[None]
        my = rl[None] + w_ * (c0 - rl)[None]
        cut = np.clip(yy - tr[None] + .5, 0, 1) * np.clip((tn[None] + 16 - yy) / 12, 0, 1) * ((xx > 196) & (xx < 686))
        m2 = m.copy()
        B = cv2.remap(np.dstack([im * (m2 / 255)[..., None], m2]).astype(np.float32), xx, my.astype(np.float32), cv2.INTER_LINEAR) * cut[..., None]
        # the handle: from the rim over the top down to the belly
        hp = [[616, 372], [630, 345], [640, 312], [648, 285], [650, 245], [662, 215], [685, 190], [715, 173], [745, 166], [754, 153], [764, 156], [767, 173], [795, 196], [819, 231], [837, 281], [841, 320], [834, 370], [814, 415], [787, 446], [782, 462], [779, 476], [761, 490], [745, 490], [735, 510], [732, 545], [750, 560], [759, 575], [757, 592], [744, 602], [722, 599], [703, 585], [697, 560], [700, 525], [712, 497], [727, 470], [722, 455], [717, 440], [719, 423], [738, 418], [752, 423], [767, 420], [789, 400], [807, 365], [816, 320], [811, 270], [794, 236], [770, 216], [735, 208], [706, 213], [693, 230], [697, 250], [708, 256], [717, 275], [711, 291], [698, 299], [694, 325], [672, 349], [642, 368]]
        hm = cv2.fillPoly(np.zeros((2048, 2048), np.uint8), [np.int32(np.float32(hp) * 2)], 255)
        hm = cv2.GaussianBlur(cv2.resize(hm, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32), (0, 0), 1.2)
        q, w = lab(hi), lab(im)
        a, b = np.median(q[hm > 250], 0), np.median(w[m > 250], 0)
        q = bgr((q - a) * np.float32([1.25, 1, 1]) + b + np.float32([-1, 0, 0]))
        Hn = np.dstack([q, hm]).astype(np.float32)
        Hn[..., :3] *= Hn[..., 3:] / 255
        M = cv2.getAffineTransform(np.float32([[652, 312], [712, 560], [842, 320]]), np.float32([[668, 292], [745, 548], [866, 286]]))
        Hn = cv2.warpAffine(Hn, M, (1024, 1024), flags=cv2.INTER_LINEAR)
        f = Hn[..., 3:] / 255
        J = Hn + B * (1 - f)
        kk = sp.ppm / ppm * k
        z0 = sp.hor - 1813 * sp.pos[1] / sp.pos[2]                   # the level of the foot in the frame
        A_ = np.float32([[kk, 0, 1360 + 1813 * sp.pos[0] / sp.pos[2] - 498 * kk], [0, kk, z0 - 862 * kk]])
        F = cv2.warpAffine(cv2.GaussianBlur(J, (0, 0), .40 / kk), A_, (WD, H), flags=cv2.INTER_LINEAR)
        al = F[..., 3:]
        L = over(F0, np.dstack([F[..., :3] / np.maximum(al, 1) * 255, al / 255]))
        L = tone(L, mid, 1.0)
        S = onwall(L[..., 3], [(11, 6, 8, .28), (4, 3, 3, .2)], e) 
        class sp_: yedge = staticmethod(e)
        S = S * foot(L, sp_, .55)
        save(n, 'o2-shelf-vase-left', grain(L, .8), S, dict(mat='f150-milk-jug-squat (body), sku-relief-jug (handle)', x=x))


if __name__ == '__main__':
    for a in sys.argv[1:]:
        f, *r = a.split(':')
        globals()[f](*r)
