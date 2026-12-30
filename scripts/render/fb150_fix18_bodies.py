"""fb150_fix18_bodies.py [name ..] ($0): rows of QA round 18 drawn again as 3D bodies at card size through the camera of the frame; colour baked from our own published layers (fb150_fix15_lib)."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb150_fix15_lib as F  # noqa: E402
from fb150_fix18_flat import CW, MW, about, cast, el, over, scaled  # noqa: E402,F401
from fb150_fix18_lib import B, H, WD, bgr, fill, g, lab, near, old, poly, xx, yy  # noqa: E402,F401
from fb150_fix18_lib import save as _save  # noqa: E402

CH, BB = 'modern-country-hall-H0', 'boho-bath-B1'


def save(n, s, c, a, S, how):
    _save(n, s, c, a, S, how, 'fb150_fix18_bodies.py')


def src(n, s, win=None):
    """our own layer as a picture whose colour runs on past its edge"""
    c, a, _ = old(n, s)
    if win is not None:
        a = a * poly(win, 0)
    return near(c, cv2.erode((a > .97).astype(np.uint8), el(3)).astype(np.float32), .9)


def vase():
    im = src(CH, 'o3-console-vessel')
    a = old(CH, 'o3-console-vessel')[1]
    cx = 2080.5
    hw = lambda y: float((a[int(y)] > .5).sum()) / 2 - 1.5  # noqa: E731
    k, u = .1025 / 77, .35 / 241
    P = [(404, 52, 772), (411, 51, 776), (425, 40, 790), (440, 35, 803), (446, 36, 815), (449, 39, 819), (454, 39, 823), (458, 37, 827), (463, 46, 836), (470, 62, 846), (478, 74, 856), (484, 77, 866), (500, 77.5, 882), (530, 73.5, 905), (560, 65, 930), (590, 53.5, 958), (618, 41, 984), (631, 35, 1000),
         (634, 36, 1004), (639, 36, 1012), (643, 33, 1020)]
    R = [[r * k, (643 - y) * u, yp, hw(yp) * .97, .0] for y, r, yp in P]
    sp = F.Spot(2079, 1017, 757, 722)
    p, c = F.rings(R, im, cx, sp.ppm, front=True, fmax=86)
    q, d = F.rings([[.020, .30, 771, 30, 0], [.040, .325, 771, 40, 0], [.0655, .3465, 771, 55, 0], [.0692, .3472, 773, 58, 0]], im, cx, sp.ppm)
    d = d * .80
    L, G = F.rend([(p, c, None), (q, d, None)], sp)
    S = F.ground(G, sp, light=(.75, .55, .35), k=.34, sb=6, foot=.6, fb=2.4)
    S = S * np.where(yy < 985, 1, 1) * np.minimum(1, cast(L[..., 3] * (yy < 990), [(15, 6, 12, .16)]) + (yy > 995))
    save(CH, 'f18-console-vessel', L[..., :3], L[..., 3], S, 'the profile of the SKU photo (sharp shoulder, wide collar neck, 35 cm) seen from this height; matte white of our own drawing')


def ferns():
    C, A, T = np.zeros((H, WD, 3), np.float32), np.zeros((H, WD), np.float32), np.ones((H, WD), np.float32)
    for x, cx, w in ((797, 790.3, [[740, 730], [833.5, 730], [833.5, 835], [740, 835]]), (861, 878.2, [[835, 730], [925, 730], [925, 835], [835, 835]])):
        im = src(BB, 'o2-ledge-planter', w)
        k = .055 / 107
        P = [(1112, 106, 762, 41.5), (1150, 107, 772, 41.5), (1185, 106.5, 781, 41), (1220, 104, 790, 40), (1255, 99, 799, 37), (1290, 89.5, 808, 33), (1315, 79, 815, 28), (1328, 71, 819, 25)]
        R = [[r * k, (1328 - y) / 222 * .105, yp, hw, .17] for y, r, yp, hw in P]
        sp = F.Spot(x, 824, 515, 712)
        p, c = F.rings(R, im, cx, sp.ppm, front=True, fmax=84)
        lip = [[.0545, .1022, 762, 41, .17], [.0550, .1035, 760, 41, .17], [.0545, .1048, 759, 41, .17], [.0520, .1050, 758, 41, .17], [.0505, .1040, 757, 41, .17]]
        q, d = F.rings(lip, im, cx, sp.ppm)
        d = np.where((q[:, 2] < .1046)[:, None], np.float32([[30, 38, 52]]), np.float32([[44, 66, 104]]))           # the thin dark rim of the SKU
        i, e = F.rings([[.0505, .1040, 746, 34, .1], [.0495, .080, 748, 34, .1], [.047, .05, 750, 32, .1]], im, cx, sp.ppm)
        L, G = F.rend([(p, c, None), (q, d, None), (i, e * .8, None)], sp)
        C, A = over(C, A, L[..., :3], L[..., 3])
        T *= F.ground(G, sp, light=(.7, .55, .3), k=.30, sb=4, foot=.6, fb=1.8)
    save(BB, 'f18-ledge-planter', C, A, T, 'the straight pot of the SKU, 11 cm, with its dark rim, seen from this height; the ferns of our own drawing')


def cup():
    im = src('boho-work-W0', 'd-desk-organizer', [[1119, 845], [1159.5, 845], [1159.5, 906], [1119, 906]])
    cx = 1141.5
    R = [[.0400, .0905, 866, 19, .15], [.0402, .070, 875, 19, .16], [.0402, .040, 886, 19, .17], [.0400, .010, 897, 18.6, .18], [.0392, .003, 900, 18.4, .18], [.0380, 0, 901, 18, .18]]
    sp = F.Spot(1071, 909.5, 675, 700)
    p, c = F.rings(R, im, cx, sp.ppm, front=True, fmax=86)
    rim = [[.0402, .0890, 861, 19, .14], [.0415, .0915, 861.5, 19, .14], [.0420, .0950, 861, 19, .14], [.0415, .0985, 860.5, 19, .14], [.0400, .1000, 860, 19, .14], [.0375, .0990, 860, 18.5, .14], [.0360, .0955, 859.5, 18, .14]]
    q, d = F.rings(rim, im, cx, sp.ppm)
    A_ = np.arctan2(q[:, 1], q[:, 0])
    d = np.float32([[60, 112, 150]]) * (1 + .13 * np.sin(A_ * 44 + q[:, 2] * 520))[:, None] * (.86 + .14 * np.cos(A_ + 2.2))[:, None]            # a thin cane wound round the rim
    i, e = F.rings([[.0362, .096, 855, 15, .1], [.036, .07, 856, 15, .1], [.036, .02, 857, 15, .1]], im, cx, sp.ppm)
    L, G = F.rend([(p, c, None), (i, e * np.interp(i[:, 2], [.05, .096], [.35, .7])[:, None], None), (q, np.float32(d), None)], sp)
    t = L.copy()
    t[..., :3] = bgr(lab(L[..., :3]) + np.float32([5, 0, -3]))
    S = F.ground(G, sp, light=(.7, .5, .4), k=.36, sb=4, foot=.65, fb=2)
    save(CW, 'f18-desk-organizer', t[..., :3], t[..., 3], S, 'the fine stepped weave and the wound rim of the SKU (our layer of the boho study) on a body of 8 x 10 cm')


def pegs():
    c, a, _ = old(CH, 'o3-wall-hooks')
    q = lab(cv2.GaussianBlur(c, (0, 0), 1))
    wood = cv2.morphologyEx(((q[..., 2] > 19) & (a > .6)).astype(np.uint8), cv2.MORPH_OPEN, el(5))
    n_, lb, st, _ = cv2.connectedComponentsWithStats(wood)
    C, A = np.zeros_like(c), np.zeros_like(a)
    for i in range(1, n_):
        x0, y0, w, h, ar = st[i]
        if ar < 800:
            continue
        m = cv2.morphologyEx((lb == i).astype(np.uint8), cv2.MORPH_CLOSE, el(9)).astype(np.float32)
        cy, xw, R = y0 + h / 2 - 1, x0 + w * .22, h / 2
        s = near(c, cv2.erode(m.astype(np.uint8), el(3)).astype(np.float32), .9)
        ky, kx, sl = .60, .74, .52
        X, Y = (xx - xw) / kx, (yy - cy) / ky
        f = np.clip((X - w * .10) / (w * .34), 0, 1)
        mx, my = np.float32(xw + X - f * sl * Y / kx * ky), np.float32(cy + Y)
        o = cv2.remap(cv2.GaussianBlur(s, (0, 0), .6), mx, my, cv2.INTER_CUBIC)
        k = np.clip((cv2.remap(cv2.GaussianBlur(m, (0, 0), 1), mx, my, cv2.INTER_LINEAR) - .5) * 1.6 + .5, 0, 1)
        C, A = over(C, A, np.clip(o, 0, 255), k)
        print('peg', x0, y0, w, h)
    save(CH, 'f18-wall-hooks', C, A, cast(A, [(-9, 9, 6, .30), (-4, 4, 2.6, .25)]), 'pegs 3 cm thick with a slanted end, as sold (Wood Medium); four units')


def linen():
    c, a, S = old(MW, 'o3-curtains')
    l = lab(c)
    w = np.maximum(a > .5, 1e-4).astype(np.float32)
    bl = lambda v, sx, sy: cv2.GaussianBlur(np.float32(v * w), (0, 0), sigmaX=sx, sigmaY=sy) / np.maximum(cv2.GaussianBlur(w, (0, 0), sigmaX=sx, sigmaY=sy), 1e-4)  # noqa: E731
    z = np.clip((yy - 104) / 16, 0, 1)
    top = l[60:215]                                                   # the folds as they fall over the window-free head of the cloth
    col = np.stack([(top[..., i] * w[60:215]).sum(0) / np.maximum(w[60:215].sum(0), 1) for i in range(3)], -1)
    low = l[900:1180]
    wl = w[900:1180]
    col2 = np.stack([(low[..., i] * wl).sum(0) / np.maximum(wl.sum(0), 1) for i in range(3)], -1)
    ok2 = wl.sum(0) > 120
    d = cv2.GaussianBlur(np.float32(col[None]), (0, 0), sigmaX=1.6, sigmaY=.01)[0]
    m0 = np.median(d[(a[140] > .9)], 0)
    fold = (d - m0) * (1.15, .6, .6)
    tone = np.median(l[(a > .9) & (yy > 60) & (yy < 215)], 0)
    hf = l - np.stack([bl(l[..., i], 2.2, 2.2) for i in range(3)], -1)                # the weave
    for y0, y1 in ((276, 306), (420, 462), (632, 672), (836, 880)):                       # the edges of the lit panes are in the weave too: other rows of the same cloth
        r = np.clip(np.minimum(np.arange(y0, y1) - y0, y1 - 1 - np.arange(y0, y1)) / 6, 0, 1)[:, None, None]
        hf[y0:y1] = hf[y0:y1] * (1 - r) + hf[y0 - 70:y1 - 70] * r
    t = np.dstack([np.broadcast_to(fold[None, :, i], (H, WD)) + tone[i] for i in range(3)])
    t = t + np.dstack([(3.5 * np.sin(yy / H * 3.0)) + 2, 0 * yy, 0 * yy])
    f = bgr(np.float32(t + np.clip(hf, -5, 5)))
    c2 = c * (1 - z[..., None]) + f * z[..., None]
    del col2, ok2
    # a straight right side
    e = np.array([np.nonzero(a[y] > .5)[0].max() if (a[y] > .5).any() else 0 for y in range(H)], np.float32)
    ys = np.arange(H)
    ok = (e > 850) & (ys > 60) & (ys < 860)
    P = np.polyfit(ys[ok], e[ok], 1)
    ln = np.polyval(P, ys) - 1.5 + 1.2 * np.sin(ys / 90)
    a2 = np.where((yy > 25) & (yy < 872), a * np.clip(ln[:, None] - xx + .5, 0, 1), a)
    print('right side', P, tone)
    save(MW, 'f18-curtains', near(c2, a2), a2, S, 'the lit window that has no place behind this wall taken out of the cloth; folds of its own head, weave of the paid edit')


if __name__ == '__main__':
    for k in sys.argv[1:]:
        globals()[k]()
        print(k, flush=True)
