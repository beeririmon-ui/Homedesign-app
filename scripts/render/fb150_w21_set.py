"""fb150_w21_set.py [n:step ..] ($0, FB157): pieces of the shelves of the work rooms cut by hand from our own layers, turned to the height of the shelf where they are round, and set on its front
edge: contact line on the board, new shadow on the wall. ROWS: (n, step, edge y, horizon, parts, options); part: {src: (n, step) or path, cut: outline in px of the source, rings: {cx, prof, rs}, at: (x, scale), quad}"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb150_w21_solids as Q  # noqa: E402
from fb150_w21_lib import H, REPO, WD  # noqa: E402
from fb150_w21_mat import spline  # noqa: E402
from fb150_w21_relayer import source  # noqa: E402
from fb150_w21_solid import draw  # noqa: E402
from fb150_w21_solids import save  # noqa: E402
from fb150_w21_turn import turn_layer  # noqa: E402

JW, MW = 'japandi-work-W0', 'mediterranean-work-W0'
NV = 'assets/renders/work/nordic/fb130-2026-12-20/layers/W0/shelf-vase/vase-cj-coarse-sand-white-tall.png'
NB = 'assets/renders/work/nordic/fb130-2026-12-20/layers/W0/bookends/bookends-aliexpress-solid-beech-arch-bookends-with-black-steel.png'
SAND = [[1652, 226.6], [1656, 227], [1670, 231], [1687, 231.8], [1702, 229], [1715, 225.2], [1720.4, 224.4], [1722.2, 237.5], [1726.4, 252], [1735.4, 262.8], [1741.8, 277.2], [1742.2, 302.5], [1739, 331.5], [1734.2, 360.4], [1729.8, 382], [1726, 400.5],
        [1725.4, 408], [1725, 411], [1725, 412], [1700, 412], [1670, 412], [1646.4, 412], [1646.2, 411], [1645.8, 408], [1641.6, 382], [1636, 353], [1630.6, 320.6], [1628, 291.7], [1629.8, 273.6], [1637.8, 257.3], [1648, 246.5], [1651.4, 237.5]]
k_ = 436 / 600
ARCH1 = [[1052 + x * k_, 245 + y * k_] for x, y in ([3, 222], [3, 130], [9, 101], [26, 82], [50, 74], [75, 77], [94, 90], [103, 106], [106, 76], [112, 67], [119, 67], [125, 76], [125, 222])]
ARCH2 = [[1052 + x * k_, 245 + y * k_] for x, y in ([476, 222], [476, 76], [482, 68], [488, 70], [490, 101], [498, 90], [516, 77], [540, 72], [564, 77], [584, 94], [593, 116], [595, 222])]
def arched(P, i, j):
    return [list(map(float, q)) for q in [*P[:i], *spline(np.float32(P[i:j]), False, 8), *P[j:]]]


ARCH1, ARCH2 = arched(ARCH1, 1, 8), arched(ARCH2, 4, 11)
AMPH = [[1494, 217], [1500, 213.6], [1520, 212], [1542, 211.6], [1565, 212.4], [1584, 215], [1589.4, 219], [1588.6, 225], [1586, 230], [1585.6, 243], [1590, 243], [1599, 241], [1609, 244], [1616, 251], [1619, 260], [1617, 271], [1613.4, 282], [1614, 300],
        [1611.4, 322], [1605, 350], [1596, 380], [1589, 400], [1584.6, 411], [1575, 416], [1560, 418.6], [1541, 419.4], [1522, 418], [1507, 414.6], [1497, 410], [1493, 398], [1485.6, 376], [1476, 346], [1469.6, 322], [1467, 300], [1467.6, 280], [1463.6, 270],
        [1461.8, 258], [1464, 247], [1471, 240.6], [1480, 238.6], [1488, 241], [1494, 240], [1496, 230], [1494.4, 224]]
HOLE1, HOLE2 = [[1466, 256], [1470, 249], [1478, 246], [1482, 252], [1480, 262], [1474, 272], [1469, 268]], [[1597, 249], [1604, 247.4], [1610, 252], [1612, 260], [1610, 270], [1606, 264], [1600, 256]]
INK = [[1515, 219.6], [1513.6, 226], [1515.4, 235], [1505.6, 243], [1496.6, 254], [1491.6, 266], [1489.2, 280], [1488.8, 300], [1490.8, 320], [1494.8, 342], [1501.8, 368], [1509.8, 392], [1516.6, 410], [1521.6, 418], [1535, 422.4], [1550, 423.4], [1570, 420.4],
       [1582, 412.6], [1589.4, 395], [1599.4, 365], [1608.4, 335], [1613.2, 305], [1612.2, 280], [1607.2, 262], [1599.4, 250], [1589.4, 241], [1586.4, 234], [1586.4, 228], [1581.6, 220.6], [1570, 215.8], [1553, 215.2], [1535, 217.6]]
CR = (MW, 'd-shelf-boxes')
ROWS = [
    (MW, 'd-shelf-vase', 411, 702, [dict(src=(MW, 'd-shelf-vase'), cut=AMPH, holes=[HOLE1, HOLE2], rings=dict(cx=1541.5, prof=[[219, 48], [232, 44], [290, 74], [411, 45]], rs=[.13, .12, .10, .19]))], dict(wall=[22, 9, 9, .42])),
    (MW, 'o2-shelf-vase', 411, 702, [dict(src=NV, cut=SAND, bot=409.5, at=(1548, 1.17), lab=[2, 1.5, 6])], dict(wall=[22, 9, 9, .42])),
    (MW, 'd-bookends', 411, 702, [dict(src=NB, cut=ARCH1, smooth=0, at=(1312, 1.04)), dict(src=NB, cut=ARCH2, smooth=0, at=(1409, 1.04), lab=[2, 0, 1])], dict(wall=[15, 7, 7, .38])),
    (JW, 'd-shelf-vase', 416, 712, [dict(src=NV, cut=SAND, bot=409.5, at=(1546, 1.0), lab=[-7, 2, 8], side=9)], dict(wall=[26, 10, 10, .52])),
    (JW, 'o2-shelf-vase', 416, 712, [dict(src=(JW, 'o2-shelf-vase'), cut=INK, rings=dict(cx=1551, prof=[[225, 36], [236, 34], [290, 62], [411, 33]], rs=[.19, .2, .14, .28]))], dict(wall=[26, 10, 10, .52])),
    (JW, 'd-bookends', 416, 712, [dict(src=(JW, 'd-bookends'), dy=-6)], dict(wall=[18, 8, 7, .45])),
]


def cutout(p):
    s = p['src']
    L = source(*s, 'layer') if isinstance(s, tuple) else cv2.imread(os.path.join(REPO, s), -1)
    L = L.astype(np.float32)
    if p.get('cut'):
        z_ = 6
        P = np.float32(p['cut'])
        x0, y0 = np.int32(P.min(0)) - 8
        x1, y1 = np.int32(P.max(0)) + 9
        m = cv2.fillPoly(np.zeros(((y1 - y0) * z_, (x1 - x0) * z_), np.uint8), [np.int32((spline(P, True, 6) - (x0, y0) + .5) * z_)] if p.get('smooth', 1) else [np.int32((P - (x0, y0) + .5) * z_)], 255)
        for h in p.get('holes', []):
            m = cv2.fillPoly(m, [np.int32((spline(np.float32(h), True, 6) - (x0, y0) + .5) * z_)], 0)
        m = cv2.resize(cv2.GaussianBlur(m, (0, 0), z_ * .5), (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        r = (slice(y0, y1), slice(x0, x1))
        ok = (cv2.erode((m > .92).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & (L[r][..., 3] > 245)
        c = cv2.inpaint(L[r][..., :3].astype(np.uint8), 1 - ok.astype(np.uint8), 3, cv2.INPAINT_TELEA)
        o = np.zeros_like(L)
        o[r] = np.dstack([c, m * 255])
        L = o
    return L


def warp(L, M):
    P = L.copy()
    P[..., :3] *= P[..., 3:] / 255
    P = cv2.warpAffine(P, np.float32(M), (WD, H), flags=cv2.INTER_CUBIC)
    a = P[..., 3:].clip(0, 255)
    return np.dstack([np.clip(P[..., :3] / np.maximum(a, 1) * 255, 0, 255), a])


def finish(n, step, L, edge, o, by='fb150_w21_set.py', how=None):
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    a = L[..., 3] / 255 * np.clip(edge - yy + .5, 0, 1)
    w = np.clip(edge - yy - .5, 0, 1)
    S = np.ones((H, WD), np.float32)
    dx, dy, b, k = o['wall']
    for ox, oy, bl, kk in ((dx, dy, b, k), (dx * .3, dy * .5, 3, k * .5)):
        S *= 1 - kk * cv2.GaussianBlur(cv2.warpAffine(a, np.float32([[1, 0, ox], [0, 1, oy]]), (WD, H)), (0, 0), bl) * w
    on = ((a * (np.abs(yy - edge + 1.5) < 1.5)).max(0) > .5)[None] & (np.abs(yy - edge) < 1.5)
    S *= 1 - .55 * cv2.GaussianBlur(on.astype(np.float32), (0, 0), 1.0)
    c = L[..., :3] * (1 - .4 * np.clip(1 - (edge - yy) / 5, 0, 1) ** 2)[..., None]
    save(n, step, np.dstack([c, a]), S, by, how or dict(method='our own cut, turned to the height of the shelf and set on its front edge (FB157)'))


def make(n, step, edge, hor, parts, o):
    out = np.zeros((H, WD, 4), np.float32)
    for p in parts:
        L = cutout(p)
        if p.get('rings'):
            q = p['rings']
            ys, xs = np.nonzero(L[..., 3] > 20)
            box = [int(xs.min()) - 8, int(ys.min()) - 22, int(xs.max()) + 9, int(ys.max()) + 14]
            L = turn_layer(L, [dict(box=box, **q)], hor)
        ys, xs = np.nonzero(L[..., 3] > 127)
        if 'dy' in p:
            L = warp(L, [[1, 0, 0], [0, 1, p['dy']]])
        elif p.get('at'):
            x, k = p['at']
            cx = (xs.min() + xs.max() + 1) / 2
            L = warp(L, [[k, 0, x - k * cx], [0, k, edge + 1.5 - k * (min(ys.max() + 1, p.get('bot', 9999)))]])
        else:                                   # the front of the foot, the highest point of its ring, one px behind the edge
            col = L[..., 3][:, int(round(p['rings']['cx']))]
            L = warp(L, [[1, 0, 0], [0, 1, edge + 1.5 - np.nonzero(col > 127)[0].max() - 1]])
        lab = cv2.cvtColor((L[..., :3] / 255).astype(np.float32), cv2.COLOR_BGR2LAB)
        if p.get('lab'):
            lab += np.float32(p['lab'])
        if p.get('side'):
            ys, xs = np.nonzero(L[..., 3] > 127)
            lab[..., 0] -= np.clip((np.arange(WD) - xs.min()) / np.ptp(xs) * 2 - .75, 0, 1.25)[None] ** 1.1 * p['side'] * 2.4
        L[..., :3] = np.clip(cv2.cvtColor(lab, cv2.COLOR_LAB2BGR) * 255, 0, 255)
        a, b = L[..., 3:] / 255, out[..., 3:] / 255
        z = a + b * (1 - a)
        out = np.dstack([(L[..., :3] * a + out[..., :3] * b * (1 - a)) / np.maximum(z, 1e-3), z * 255])
    finish(n, step, out, edge, o)


def crate(n, step, edge=411, x0=932, x1=1131, top=322, hor=702):
    """29 x 20 x 13 cm, front parallel to the shelf: the front face and the strip of the right side the camera sees, from the pixels of our own crate"""
    L = source(*CR, 'layer').astype(np.float32)[..., :3]
    F_, SD = [[985, 337], [1163, 313], [1161, 406], [986, 439]], [[929, 299], [984, 335], [984, 438], [929, 398]]
    f = .915                                    # px of the back over px of the front, 20 cm deeper
    bk = lambda x, y: [1360 + (x - 1360) * f, hor + (y - hor) * f]  # noqa: E731
    out, al = np.zeros((H, WD, 3), np.float32), np.zeros((H, WD), np.float32)
    for src, dst, k in ((SD, [[x1, top], bk(x1, top), bk(x1, edge + 2), [x1, edge + 2]], .50), (F_, [[x0, top], [x1, top], [x1, edge + 2], [x0, edge + 2]], .92)):
        M = cv2.getPerspectiveTransform(np.float32(src), np.float32(dst))
        w = cv2.warpPerspective(L, M, (WD, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        q = 4
        m = cv2.fillPoly(np.zeros((H * q // 2, WD * q // 2), np.uint8), [np.int32(np.float32(dst) * q / 2)], 255)
        m = cv2.resize(cv2.GaussianBlur(m, (0, 0), 1.0), (WD, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        out = out * (1 - m[..., None]) + np.clip(w, 0, 255) * k * m[..., None]
        al = np.maximum(al, m)
    for x in (x0 + 5, x1 - 16):                  # the corner posts stand a little over the top slat
        w = cv2.warpPerspective(L, cv2.getPerspectiveTransform(np.float32([[985, 326], [996, 326], [996, 336], [985, 336]]), np.float32([[x, top - 7], [x + 11, top - 7], [x + 11, top + 1], [x, top + 1]])), (WD, H))
        m = np.zeros((H, WD), np.float32)
        m[top - 7:top + 1, x:x + 11] = 1
        m = cv2.GaussianBlur(m, (0, 0), .5)
        m = np.where(al > .5, 0, m)
        out = out * (1 - m[..., None]) + w * .9 * m[..., None]
        al = np.maximum(al, m)
    finish(n, step, np.dstack([out, al * 255]), edge, dict(wall=[15, 7, 8, .42]))


def stick(n, step, edge=411):
    sp = Q.Spot(1191, edge + 8, 735, 702, (0, edge, WD, edge))
    L = draw([(P, N, C, sp.pos, a) for P, N, C, a in Q.KIND['taper'](0)], sp, light=(-.7, .5, -.55), amb=.5, key=.8, gloss=.07, fill=.7, spec=(.9, .9, .85))
    L[..., 3] *= 255
    finish(n, step, L, edge, dict(wall=[15, 7, 6, .42]), how=dict(method='3D body after our own still and the photo of the SKU, through the camera of the frame (FB157)'))


if __name__ == '__main__':
    w = sys.argv[1:]
    for r in ROWS:
        if not w or f'{r[0]}:{r[1]}' in w or r[0] in w:
            make(*r)
            print(r[0], r[1], flush=True)
    if not w or f'{MW}:d-shelf-boxes' in w or MW in w:
        crate(MW, 'd-shelf-boxes')
    if not w or f'{MW}:d-candle-holder' in w or MW in w:
        stick(MW, 'd-candle-holder')
