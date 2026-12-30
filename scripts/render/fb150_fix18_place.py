"""fb150_fix18_place.py [name ..] ($0): the four paid returns of fb150_fix18_draw.py cut out and laid in their frames; the second frame of each product takes the same cut-out."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_fix18_draw import BOX  # noqa: E402
from fb150_fix18_flat import CW, cast, closed, el, light, over, put_light  # noqa: E402,F401
from fb150_fix18_lib import B, H, WD, bgr, g, lab, near, old, poly, xx, yy  # noqa: E402,F401
from fb150_fix18_lib import save as _save  # noqa: E402

HT, HX, CH, JB, JG = 'boho-hall-HT', 'boho-hall-HDx', 'modern-country-hall-H0', 'japandi-boy-K-boy', 'japandi-girl-K-girl'
Z = 2.15            # working scale of a cut-out: px for one px of its first frame


def save(n, s, c, a, S, how):
    _save(n, s, c, a, S, how, 'fb150_fix18_place.py')


def cut(name, grow=9, shrink=7):
    n = {'rack': HT, 'lamp': CW, 'pumpkin': JB, 'jug': CW}[name]
    im = cv2.imread(f'{B.REPO}/assets/renders/fb148-2026-12-25/raw/{n}/f18-{name}-t1.webp')
    x0, y0, x1, y1 = BOX[name]
    w, h = int((x1 - x0) * Z), int((y1 - y0) * Z)
    im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
    d = cv2.resize(cv2.imread(f'{B.SC}/draw/{name}-mask.png', 0), (w, h), interpolation=cv2.INTER_AREA)
    m = (d > 127).astype(np.uint8)
    q = np.full(m.shape, 0, np.uint8)
    q[cv2.dilate(m, el(grow * 2 + 1)) > 0] = 2
    if name == 'jug':                                    # beside the foot the contact shadow is not the jug
        b = int((860 - y0) * Z)
        q[b:][cv2.dilate(m, el(5))[b:] == 0] = 0
    q[m > 0] = 3
    q[cv2.erode(m, el(shrink)) > 0] = 1
    cv2.setRNGSeed(1)
    cv2.grabCut(im, q, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
    o = ((q == 1) | (q == 3)).astype(np.uint8)
    o = cv2.morphologyEx(cv2.morphologyEx(o, cv2.MORPH_OPEN, el(3)), cv2.MORPH_CLOSE, el(3))
    c_, lb, st, _ = cv2.connectedComponentsWithStats(o)
    o = np.isin(lb, [i for i in range(1, c_) if st[i, 4] > 250]).astype(np.uint8)
    cv2.imwrite(f'{B.SC}/draw/{name}-cut.jpg', np.where(o[..., None] > 0, im, np.uint8([255, 0, 255])))
    core = cv2.erode(o, el(5)).astype(np.float32)
    c = im.astype(np.float32)
    f = cv2.GaussianBlur(c * core[..., None], (0, 0), 3) / np.maximum(cv2.GaussianBlur(core, (0, 0), 3), 1e-3)[..., None]
    ok = cv2.erode(o, el(3))[..., None] > 0
    c = np.where(ok | (cv2.GaussianBlur(core, (0, 0), 3) < .02)[..., None], c, f)
    a = np.clip((cv2.GaussianBlur(o.astype(np.float32), (0, 0), 1.4) - .5) * 1.7 + .42, 0, 1)
    return c, a


def lay(c, a, box, M=None):
    """cut-out -> frame. M: 3x3, px of the first frame -> px of this frame"""
    T = np.float64([[1 / Z, 0, box[0]], [0, 1 / Z, box[1]], [0, 0, 1]])
    M = (np.eye(3) if M is None else np.float64(M)) @ T
    k = np.sqrt(abs(np.linalg.det(M[:2, :2])))
    p = np.dstack([c * a[..., None], a]).astype(np.float32)
    p = cv2.GaussianBlur(p, (0, 0), .24 / k) if k < .9 else p
    o = cv2.warpPerspective(p, M, (WD, H), flags=cv2.INTER_LINEAR)
    al = np.clip(o[..., 3], 0, 1)
    return np.clip(o[..., :3] / np.maximum(o[..., 3:], 1e-3), 0, 255), al


def sim(k, x, y, X, Y):
    return [[k, 0, X - k * x], [0, k, Y - k * y], [0, 0, 1]]


def rack():
    c, a = cut('rack', 7, 5)
    C, A = lay(c, a, BOX['rack'])
    C = bgr(lab(C) + np.float32([-4, .5, 1]))
    save(HT, 'f18-wall-hooks', C, A, cast(A, [(6, 7, 6, .36), (2, 3, 2, .28)]), 'one thick cane, hanging loop, bound joints and three hooks, 40 cm: drawn in code from the SKU, one paid edit made it rattan')
    u, o = 6.35, (1488, 404)
    f = lambda x, y: (o[0] + x * u, o[1] + y * u)  # noqa: E731
    src = np.float32([f(-20, -15.8), f(20, -15.8), f(20, 15.0), f(-20, 15.0)])
    dst = np.float32([[137, 184], [343, 250], [343, 434], [137, 412]])
    C, A = lay(c, a, BOX['rack'], cv2.getPerspectiveTransform(src, dst))
    C = bgr(lab(C) + np.float32([-3, 1.5, 4]))
    save(HX, 'f18-wall-hooks', C, A, cast(A, [(8, 9, 7, .34), (3, 4, 2.4, .26)]), 'the same rack on the wall of this frame')


def lamp():
    c, a = cut('lamp', 7, 7)
    q = lab(c)
    q[int(124 * Z):] += np.float32([0, -2.2, 3])               # cream, not pink
    c = bgr(q)
    C, A = lay(c, a, BOX['lamp'])
    save(CW, 'f18-wall-sconce', C, A, cast(A, [(9, 7, 8, .24), (3, 3, 3, .18)]), 'the almost straight shade with big lozenges and ribbon bows, 17 cm: drawn in code from the SKU, one paid edit made it glazed ceramic')
    G = closed(CW, 'o2-wall-sconce')
    put_light(CW, 'f18-wall-sconce', cv2.warpAffine(G, np.float32(sim(.72, 2048, 390, 2026, 350))[:2], (WD, H)) * .9)
    k = 1.2
    C, A = lay(c, a, BOX['lamp'], sim(k, 1968, 285, 439, 184))
    save(CH, 'f18-wall-sconce', C, A, cast(A, [(9, 7, 8, .24), (3, 3, 3, .18)]), 'the same lamp in this frame')
    put_light(CH, 'f18-wall-sconce', closed(CH, 'o3-wall-sconce'))


def pumpkin():
    c, a = cut('pumpkin', 8, 7)
    for n, X, Y, k, y0 in ((JB, 900, 372, 1., 235), (JG, 897.5, 368, .95, 244)):
        C, A = lay(c, a, BOX['pumpkin'], sim(k, 900, 372, X, Y))
        cord = np.clip(1.35 - np.abs(xx - X + .3) + .5, 0, 1) * (yy < y0 + 14)
        C, A = over(C, np.where(yy < y0 + 6, 0, A), np.ones_like(C) * np.float32([28, 30, 33]), cord)
        save(n, 'f18-pendant', C, A, np.ones((H, WD), np.float32), 'the pumpkin lantern with full round sides, thin close ribs and a black ring, 30 cm: drawn in code from the SKU, one paid edit made it silk')
        body = (A > .3) & (yy > y0 + 60)
        d = cv2.distanceTransform(1 - body.astype(np.uint8), cv2.DIST_L2, 5)
        glow = g(.20 * np.exp(-d / 34) + .10 * np.exp(-d / 120), 5) * np.clip(1.2 - d / 430, 0, 1)
        put_light(n, 'f18-pendant', glow[..., None] * np.float32([.74, .93, 1.04]) * 255)


def jug():
    c, a = cut('jug', 8, 9)
    q = lab(c)
    q[..., 1] = q[..., 1] * .55
    q[..., 2] += 2.5
    c = bgr(q)
    C, A = lay(c, a, BOX['jug'])
    low = A * (yy > 905)
    save(CW, 'f18-desk-vase', C, A, cast(low, [(9, 0, 6, .34), (2, 3, 2.2, .42)]) * cast(A * (yy < 900), [(12, 4, 11, .14)]), 'wide spout, short neck, high belly and high foot, cream: drawn in code from the SKU photos, one paid edit made it glazed relief')
    # on the shelf, over the horizon: no upper side, the foot on the front edge in a straight line
    b = np.array([np.nonzero(a[:, i] > .5)[0].max() if (a[:, i] > .5).any() else -1 for i in range(a.shape[1])], np.float32)
    y1 = b.max()
    foot = np.nonzero(b > y1 - 14 * Z)[0]
    d = np.zeros(a.shape[1], np.float32)
    d[foot] = y1 - b[foot]
    d = cv2.GaussianBlur(d[None], (0, 0), 2)[0]
    Y, X = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32)
    w = np.clip((Y - (y1 - 26 * Z)) / (26 * Z), 0, 1)
    c2, a2 = [cv2.remap(np.float32(v), X, np.float32(Y - d[None] * w), cv2.INTER_LINEAR) for v in (c, a)]
    C, A = lay(c2, a2, BOX['jug'], sim(.93, 976, 934, 1012, 418.5))
    A = A * np.clip(418.5 - yy + .5, 0, 1)
    f = np.exp(-((yy - 416.5) / 1.6) ** 2) * (A > .5)
    save(CW, 'f18-shelf-vase', C * (1 - .18 * f)[..., None], A, cast(A, [(13, 5, 9, .26), (4, 3, 3, .18)]) * np.where(yy > 418, 1, 1), 'the same jug seen from below: no inside of the spout, a flat foot line on the front edge of the shelf')


if __name__ == '__main__':
    for k in sys.argv[1:]:
        globals()[k]()
        print(k, flush=True)
