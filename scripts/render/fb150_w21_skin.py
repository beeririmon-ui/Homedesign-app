"""fb150_w21_skin.py [n:k ..] ($0, FB157): the dishes of the kitchen shelves: silhouette, size and angle of the 3D body (fb150_w21_shelf), material (glaze, shade, highlights, grain) from the
paid shelf edits. Every body is a unit: rows of the body, straightened along the shelf, are laid on the rows of the same body in the edit (SRC); then the colour goes to the SKU photo (LAB).
Writes the scratch steps d-/o2-/o3-tableware-set and -mug-set with a contact line on the board and the shadow on the wall."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_w21_lib import H, SC, WD, room  # noqa: E402
from fb150_w21_shelf import AT, B1, B2, LIGHT, M1, M2, SET, SH, SLOTS, mugs, ware  # noqa: E402
from fb150_w21_solid import draw  # noqa: E402
from fb150_w21_solids import save  # noqa: E402

Z = 4
S1 = -.071          # slope of the board in the two D1 frames
# material -> edit it comes from, slope of its board, outline of the body in px of the frame
SRC = {
 'M1': (M1 + '-0', S1, [[2643, 382.5], [2650, 380.8], [2660, 379.6], [2675, 378.8], [2688, 378.9], [2696.3, 380], [2696.5, 385], [2695.2, 400], [2693.6, 415], [2692, 425.3], [2680, 426.6], [2665, 428], [2649.5, 429], [2647.6, 415], [2645.6, 400], [2643.8, 388]]),
 'M2g': (M2 + '-1', 0, [[1357, 490.6], [1370, 491.4], [1385, 491.6], [1400, 491], [1406.3, 490.4], [1409, 505], [1411, 525], [1412, 540], [1411.5, 544], [1408, 547.6], [1354.5, 547.6], [1351, 544], [1350.7, 541], [1352.7, 520], [1354.8, 505]]),
 'M2w': (B2 + '-1', 0, [[1306.3, 437.6], [1320, 438.2], [1335, 437.8], [1339.8, 437.4], [1342, 450], [1343.6, 465], [1343.4, 474], [1340.5, 476.5], [1304.5, 476.5], [1302.4, 474], [1302, 471], [1303.6, 455]]),
 'M3': (M2 + '-2', 0, [[1312, 514.6], [1330, 514.4], [1345.5, 514.8], [1347.6, 522], [1348, 530], [1346.4, 537], [1342, 542.6], [1335, 544], [1322, 544], [1315.4, 542], [1311, 537], [1309.6, 530], [1310, 522]]),
 'SA': (M2 + '-2', 0, [[1303.4, 543.6], [1316, 544], [1330, 544.6], [1345, 544], [1357, 543.8], [1356, 546], [1350, 548.6], [1340, 549], [1318, 549], [1310, 548.6], [1305, 546.4]]),
 'M4': (B2 + '-2', 0, [[1307.4, 439.8], [1320, 439], [1340.6, 439.8], [1341, 455], [1342.4, 465], [1343.4, 474.6], [1340, 475.4], [1320, 476], [1304.4, 475.8], [1304, 470], [1306.4, 455], [1308, 445]]),
 'T3': (M2 + '-2', 0, [[1240.4, 518], [1250, 519.8], [1265, 520.3], [1280, 520.2], [1292, 519], [1300.4, 517.8], [1298.8, 525], [1295.2, 532], [1289.4, 539], [1284.6, 544], [1283, 547.2], [1257.6, 547.2], [1254.4, 544], [1249.6, 539], [1244.2, 530], [1241.6, 524]]),
 'B1': (B1 + '-1', S1, [[2399.6, 362.4], [2410, 359.6], [2425, 357.6], [2445, 356.4], [2460, 356.8], [2470.6, 359.6], [2470.4, 369], [2470, 371], [2469.6, 380], [2467, 391.6], [2440, 393], [2406.4, 394.8], [2402.6, 388], [2399.8, 377], [2399.4, 374.4], [2401, 373], [2399.8, 366]]),
 'P1': (B1 + '-1', S1, [[2379, 404], [2387, 400], [2405, 396.2], [2440, 394.2], [2470, 394.6], [2485, 396], [2493, 400], [2505, 406], [2511, 411], [2510.6, 418.6], [2490, 420.6], [2450, 423.6], [2410, 427], [2385, 429], [2373, 429.4], [2365, 427], [2360.4, 423], [2362, 419], [2369, 412.6], [2378, 408.4]]),
 'B2': (B1 + '-0', S1, [[2400.6, 376.4], [2410, 372], [2425, 369.2], [2440, 367.8], [2460, 367], [2470.4, 368.6], [2470.6, 376], [2471, 382], [2468, 392], [2464, 396.4], [2440, 397.4], [2407.6, 399.6], [2403, 393], [2401.2, 385], [2401.6, 381]]),
}
SRC['P2'] = SRC['P1']
# the colour of the SKU photo in the light of the room: middle L, a, b; contrast of the shade
LAB = {'M1': ([66, 2.5, 15], 1.), 'M2g': ([30, 1, 11], .95), 'M2w': ([79, .5, 8.5], .95), 'M3': ([62, 4, 17], 1.), 'SA': ([38, 14, 25], 1.), 'M4': ([52, 14, 40], 1.), 'T3': ([70, 1.5, 17], .95),
       'B1': ([75, 5, 21], 1.), 'P1': ([63, 5, 19], .8), 'B2': ([62, 7, 22], 1.), 'P2': ([48, 8, 25], .8)}
DL = {M1: -2, M2: 0, B1: -4, B2: -5}
WALL = {M1: (15, 6), B1: (15, 6), M2: (-13, 5), B2: (-12, 5)}


def straight(a, x, s):
    """rows along the board: shift every column by the slope"""
    M = np.float32([[1, 0, 0], [-s, 1, s * x]])
    return cv2.warpAffine(a, M, (a.shape[1], a.shape[0]), flags=cv2.INTER_CUBIC)


def ext(m):
    """left and right end of every row of a mask"""
    ys = np.nonzero(m.sum(1) > 2)[0]
    l_, r_ = m.argmax(1).astype(np.float32), (m.shape[1] - 1 - m[:, ::-1].argmax(1)).astype(np.float32)
    y = np.arange(m.shape[0])
    return ys.min(), ys.max(), np.interp(y, ys, l_[ys]), np.interp(y, ys, r_[ys])


def rim(m, top):
    """the line of the front rim, column by column, not deeper than a rim curves"""
    y = np.where(m.any(0), m.argmax(0), 1e6).astype(np.float32)
    y = np.minimum(y, top + 4.5 * Z)
    return cv2.GaussianBlur(y[None], (0, 0), 3)[0]


_c = {}
HANDLE = {'M1': [59, 2.5, 15], 'M2g': [31, 13, 17], 'M2w': [47, 13, 29], 'M3': [60, 4, 17], 'M4': [48, 14, 36]}


def grip(c, a, k, dl):
    """a handle: the shade of the 3D body in the colour of the mug"""
    lab = cv2.cvtColor(cv2.GaussianBlur(c, (0, 0), .6) / 255, cv2.COLOR_BGR2LAB)
    md, w = np.median(lab[a > .6], 0), HANDLE[k]
    lab[..., 0] = np.clip(w[0] + dl + (lab[..., 0] - md[0]) * 1.5, 4, 95)
    lab[..., 1:] += np.float32(w[1:]) - md[1:]
    return np.clip(cv2.cvtColor(lab, cv2.COLOR_LAB2BGR) * 255, 0, 255)




def source(k):
    if k not in _c:
        f, s, P = SRC[k]
        P = np.float32(P)
        x0, y0, x1, y1 = int(P[:, 0].min()) - 12, int(P[:, 1].min()) - 12, int(P[:, 0].max()) + 12, int(P[:, 1].max()) + 12
        i = cv2.imread(f'{SC}/shelf/{f}-edit.png')[y0:y1, x0:x1]
        i = cv2.resize(i, None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC)
        m = cv2.fillPoly(np.zeros(i.shape[:2], np.uint8), [np.int32((P - (x0, y0) + .5) * Z)], 1)
        near = cv2.inpaint(i, 1 - cv2.erode(m, np.ones((5, 5), np.uint8)), 3, cv2.INPAINT_TELEA)
        xc = i.shape[1] / 2
        _c[k] = straight(near, xc, s), straight(m * 255, xc, s) > 127
    return _c[k]


def skin(a, k, s, mirror, dl):
    """a: alpha of one body (frame) -> its picture"""
    ys, xs = np.nonzero(a > .02)
    x0, y0, x1, y1 = xs.min() - 6, max(ys.min() - 12, 0), min(xs.max() + 7, WD), ys.max() + 12
    A = cv2.resize(a[y0:y1, x0:x1], None, fx=Z, fy=Z, interpolation=cv2.INTER_LINEAR)
    xc = A.shape[1] / 2
    m = straight((A > .5).astype(np.uint8) * 255, xc, s) > 127
    I, sm = source(k)
    t0, t1, l0, r0 = ext(m)
    s0, s1, l1, r1 = ext(sm)
    yy, xx = np.mgrid[0:A.shape[0], 0:A.shape[1]].astype(np.float32)
    tc, ts = rim(m, t0), rim(sm, s0)
    v = np.clip((yy - tc[None]) / (t1 - tc[None]), 0, 1)
    yi = np.clip(yy, 0, A.shape[0] - 1).astype(int)
    l0, r0 = cv2.GaussianBlur(np.float32(l0)[:, None], (1, 0) if False else (0, 0), 2)[:, 0], cv2.GaussianBlur(np.float32(r0)[:, None], (0, 0), 2)[:, 0]
    u = np.clip((xx - l0[yi]) / np.maximum(r0[yi] - l0[yi], 1), .012, .988)
    if mirror:
        u = 1 - u
    if k[0] == 'M':
        u = u * .945 + .005           # the right end of the source carries the root of its own handle
    mi = (s0 + v * (s1 - s0)).astype(int)
    l1, r1 = cv2.GaussianBlur(np.float32(l1)[:, None], (0, 0), 2)[:, 0], cv2.GaussianBlur(np.float32(r1)[:, None], (0, 0), 2)[:, 0]
    mx = l1[mi] + u * (r1[mi] - l1[mi])
    tx = ts[np.clip(mx, 0, len(ts) - 1).astype(int)]
    my = tx + v * (s1 - tx)
    o = cv2.remap(I, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC)
    lab = cv2.cvtColor(o.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    w, c = LAB[k]
    md = np.median(lab[m], 0)
    lab[..., 0] = w[0] + dl + (lab[..., 0] - md[0]) * c
    lab[..., 1] += w[1] - md[1]
    lab[..., 2] += w[2] - md[2]
    if k == 'M1':              # the cream glaze runs over the rim in one soft line, with one window in it
        e = .115
        t = np.clip((e - v) * (t1 - t0) / 4 + .5, 0, 1)
        sh_ = 86 + dl - 16 * np.clip(u - .45, 0, 1) ** 1.2 * 1.6 + 11 * np.exp(-((u - .24) / .05) ** 2) * np.clip((.095 - v) / .02, 0, 1)
        for i, q in enumerate((sh_, np.full_like(v, 1.5), np.full_like(v, 10))):
            lab[..., i] = lab[..., i] * (1 - t) + q * t
        ln = np.exp(-((v - e) * (t1 - t0) / 3.5) ** 2) * .5      # the thin tan edge of the glaze
        lab += ln[..., None] * np.float32([-9, 4, 9])
    if k == 'P2':              # brushed slip: cream and brown streaks along the plate
        g = np.random.default_rng(5).normal(0, 1, (A.shape[0], A.shape[1] // 40 + 2)).astype(np.float32)
        g = cv2.GaussianBlur(g, (0, 0), sigmaX=.8, sigmaY=1.6)
        g = cv2.resize(g / g.std(), (A.shape[1], A.shape[0]), interpolation=cv2.INTER_CUBIC)
        lab += (g * .9)[..., None] * np.float32([8, -2.4, -5])
    lab[..., 0] = np.clip(lab[..., 0], 3, 97)
    o = np.clip(cv2.cvtColor(lab, cv2.COLOR_LAB2BGR) * 255, 0, 255)
    o = straight(o, xc, -s)
    out = np.zeros((H, WD, 3), np.float32)
    out[y0:y1, x0:x1] = cv2.resize(o, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    return out


def over(L, c, a):
    a = a[..., None]
    n = a + L[..., 3:] * (1 - a)
    L[..., :3] = (c * a + L[..., :3] * L[..., 3:] * (1 - a)) / np.maximum(n, 1e-3)
    L[..., 3:] = n


def units(kind, sh, x, xs):
    """bodies from back to front: (pieces, material or None for the plain shading)"""
    if kind in ('T1', 'T2'):
        p = ware(kind, sh, x)
        return [(p[4:], 'B' + kind[1]), (p[:4], 'P' + kind[1])]        # over the horizon the front of the plates hides the foot of the bowls
    if kind == 'T3':
        return [([q], 'T3') for q in ware(kind, sh, x)]
    q = mugs(kind, sh, xs)
    n = len(q) // 3
    o = []
    for i in range(3):
        g = q[i * n:(i + 1) * n]
        if kind == 'M3':
            o += [([g[2]], None), ([g[1]], 'M3'), ([g[0]], 'SA')]
        else:
            o += [([g[1]], None), ([g[0]], kind)]
    return o


def make(n, k):
    sh = SH[n]
    a, b = SET[n][k]
    x, xs = AT[n]
    if b == 'M3':
        d = xs[1] - xs[0]
        xs = [xs[0] - 6, xs[0] + int(d * 1.13) - 6, xs[0] + int(d * 2.26) - 6]
    s = S1 if n[-1] == '1' else 0
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    ed = sh.yedge(xx)
    for sl, kd in zip(SLOTS, (a, b)):
        L, S = np.zeros((H, WD, 4), np.float32), np.ones((H, WD), np.float32)
        U = [(m, draw(pc, sh, gloss=.10, fill=.5, **LIGHT[n])) for pc, m in units(kd, sh, x, xs)]
        for i, (m, q) in enumerate(U):
            al = q[..., 3]
            if m in ('B1', 'B2', 'M3'):
                al = al * (1 - U[i + 1][1][..., 3])
            c = grip(q[..., :3], al, kd, DL[n]) if m is None else skin(al, m, s, n[-1] == '2', DL[n])
            if m not in (None, 'B1', 'B2'):       # what touches the board gets dark at the foot
                foot = np.clip(1 - (ed - yy) / 5, 0, 1) ** 2
                c = c * (1 - .45 * foot)[..., None]
                col = np.nonzero((al * (np.abs(yy - ed + 1.5) < 1.5)).max(0) > .5)[0]
                if len(col):
                    e = ((xx >= col.min() - 1) & (xx <= col.max() + 1) & (yy > ed - 1.6) & (yy < ed + 1.6)).astype(np.float32)
                    S *= 1 - .62 * cv2.GaussianBlur(e, (0, 0), 1.0)
            over(L, c, al)
        dx, dy = WALL[n]
        A = L[..., 3]
        w = np.clip(ed - yy - .5, 0, 1)
        for ox, oy, bl, kk in ((dx, dy, 7, .46), (dx * .35, dy * .6, 3, .26)):
            S *= 1 - kk * cv2.GaussianBlur(cv2.warpAffine(A, np.float32([[1, 0, ox], [0, 1, oy]]), (WD, H)), (0, 0), bl) * w
        step = ('d-', 'o2-', 'o3-')[k] + sl
        save(n, step, L, S, 'fb150_w21_skin.py', dict(kind=kd, method='3D body at card size through the camera of the frame, material of the paid shelf edits laid on it (FB157)'))
        print(n, step, kd, flush=True)


if __name__ == '__main__':
    w = sys.argv[1:]
    for n in SH:
        for k in range(3):
            if not w or f'{n}:{k}' in w or n in w:
                make(n, k)
