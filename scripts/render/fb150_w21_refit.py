"""fb150_w21_refit.py [n:step ..] ($0): the bought curtain edits of the first houses (warm-modern, Mediterranean living) set into the place of the curtain that hangs there now.
A cloth hangs straight, so each row of the edit is carried between the two side edges of the new place; the hem goes to the sold height; the colour to the SKU photo through the room's grade."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb150_w21_lib as B  # noqa: E402
from fb150_w21_curt import edit, poly, settle, shade  # noqa: E402
from fb150_w21_curtold import bgr, grade, lab  # noqa: E402
from fb150_w21_solids import save  # noqa: E402

H, WD = B.H, B.WD
RAW = f'{B.REPO}/assets/renders/fb148-2026-12-25/raw'
WALNUT, CHAR, BROWN = (31, 8, 14.5), (38, .8, 4), (23, 7, 8)
K_, M0, M1, B1, B2 = 'warm-modern-kitchen-D1', 'warm-modern-master-MB0', 'warm-modern-master-MB1', 'warm-modern-bath-B1', 'warm-modern-bath-B2'
MED = 'mediterranean-living-M0-MED'
# L, R: side edges in the edit [y, x]; DL, DR: in the room; hs, hd: hem line left, right (edit, room); hem: a hem drawn in code (its band in px); ys: rows of the edit by row of the room (hem = 1.)
JOBS = {
 (K_, 'o4-curtains'): dict(L=[[0, 476], [400, 457], [820, 453]], R=[[0, 953], [400, 961], [820, 975]], DL=[[0, 369], [1110, 366]], DR=[[0, 676], [1060, 683]], hd=[1108, 1044], turn=815, hem=30, lab=WALNUT,
                           clip=[[[360, -5], [366, 858], [440, 861], [505, 866], [509, 922], [560, 910], [620, 899], [690, 889], [690, -5]], [[360, 984], [387, 988], [387, 1040], [360, 1043]], [[415, 992], [470, 998], [556, 1002], [556, 1061], [500, 1048], [440, 1038], [415, 1038]]]),
 (M0, 'o5-curtains'): dict(L=[[0, 383], [600, 371], [1080, 370]], R=[[0, 594], [600, 598], [940, 598], [1080, 598]], DL=[[0, 372], [1200, 368]], DR=[[0, 512], [1200, 515]], hd=[1197, 1110], turn=930, hem=30, lab=WALNUT, bed=1),
 (M1, 'o5-curtains'): dict(L=[[0, 203], [500, 192], [876, 189]], R=[[0, 434], [500, 447], [848, 458]], DL=[[0, 164], [985, 160]], DR=[[0, 280], [985, 283]], hs=[876, 849], hd=[985, 966],
                           ys=[[0, 0], [790, 790], [832, 832], [874, 792], [916, 832], [947, 838], [985, 876]], lab=WALNUT, mask=1),
 (B1, 'o4-shower-curtain'): dict(raw=1, L=[[0, 1539], [700, 1544], [1100, 1551], [1330, 1553]], R=[[0, 1784], [400, 1791], [1000, 1796], [1480, 1804]], DL=[[0, 1762], [1480, 1734]], DR=[[0, 1979], [1480, 1984]], hs=[1337, 1480], hd=[1462, 1466], lab=CHAR,
                                 mask=[[1530, 1326], [1571, 1331], [1577, 1368], [1650, 1369], [1654, 1417], [1690, 1420], [1735, 1417], [1750, 1435], [1765, 1460], [1808, 1484]]),
 (B1, 'o5-shower-curtain'): dict(raw=1, L=[[0, 1614], [500, 1606], [1340, 1606]], R=[[0, 1845], [700, 1849], [1455, 1852]], DL=[[0, 1762], [1480, 1734]], DR=[[0, 1979], [1480, 1984]], hs=[1343, 1458], hd=[1462, 1466], lab=BROWN,
                                 mask=[[1590, 1335], [1610, 1346], [1640, 1351], [1698, 1344], [1701, 1384], [1720, 1392], [1770, 1398], [1775, 1428], [1800, 1444], [1857, 1456]]),
 (B2, 'o4-shower-curtain'): dict(raw=1, L=[[0, 938], [500, 929], [1000, 919], [1420, 916]], R=[[0, 1186], [600, 1193], [1330, 1208]], DL=[[0, 618], [1480, 608]], DR=[[0, 881], [1480, 892]], hs=[1430, 1340], hd=[1478, 1470], lab=CHAR,
                                 mask=[[905, 1419], [935, 1427], [965, 1433], [995, 1425], [1010, 1412], [1064, 1406], [1066, 1383], [1112, 1386], [1115, 1367], [1142, 1366], [1146, 1340], [1215, 1336]]),
 (B2, 'o5-shower-curtain'): dict(raw=1, L=[[0, 803], [500, 796], [1000, 788], [1465, 782]], R=[[0, 1063], [1385, 1090]], DL=[[0, 618], [1480, 608]], DR=[[0, 881], [1480, 892]], hs=[1468, 1388], hd=[1478, 1470], lab=BROWN,
                                 mask=[[775, 1462], [820, 1470], [870, 1469], [889, 1458], [892, 1431], [930, 1428], [960, 1434], [976, 1428], [979, 1402], [1000, 1402], [1025, 1408], [1036, 1402], [1038, 1379], [1070, 1384], [1095, 1382]]),
 (MED, 'o4-curtains'): dict(L=[[0, 212], [1529, 212]], R=[[0, 336], [150, 340], [400, 342], [700, 345], [1000, 350], [1300, 355], [1460, 361], [1529, 362]], DL=[[0, 0], [1529, 0]], DR=[[0, 124], [1529, 150]], hs=[1503, 1503], hd=[1503, 1503], lab=None, shift=1,
                            mask=[[200, 1492], [225, 1500], [230, 1500], [300, 1506], [330, 1497], [363, 1486]]),
}


def src(n, s, q):
    if q.get('raw'):          # take 1 (the whole picture); take 2 was sent with a wrong crop
        return cv2.resize(cv2.imread(f'{RAW}/{n}/{s}-t1.webp'), (WD, H), interpolation=cv2.INTER_AREA)
    return edit(n, s)


def line(P, y):
    P = np.float32(P)
    return np.interp(y, P[:, 0], P[:, 1]).astype(np.float32)


def fit(n, s, q=None, E=None, ret=False):
    q = q or JOBS[(n, s)]
    E = src(n, s, q) if E is None else E
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    dl, dr = line(q['DL'], yy), line(q['DR'], yy)
    u = (xx - dl) / (dr - dl)
    uc = np.clip(u, -.05, 1.05)
    hd = q['hd'][0] + (q['hd'][1] - q['hd'][0]) * uc
    if q.get('turn'):                       # the edit is hidden lower down: the same folds go on, turned back at this row
        t = q['turn']
        sy = np.where(yy < t, yy, t - np.abs((yy - t) % 400 - 200) + 200 - 200)
        sy = np.where(yy < t, yy, t - (200 - np.abs(200 - (yy - t) % 400)))
    elif q.get('ys'):
        Y = np.float32(q['ys'])
        sy = np.interp(yy * Y[-1, 0] / hd, Y[:, 0], Y[:, 1], right=Y[-1, 1] + 60).astype(np.float32) * ((q['hs'][0] + (q['hs'][1] - q['hs'][0]) * uc) / q['hs'][0])
    else:
        hs = q['hs'][0] + (q['hs'][1] - q['hs'][0]) * uc
        sy = yy + (hs - hd) * np.clip(yy / hd, 0, 1.2) if not q.get('shift') else yy
    sl, sr = line(q['L'], sy), line(q['R'], sy)
    sx = sl + (sr - sl) * u if not q.get('shift') else xx + (sr - dr)
    k = max(float(np.median((sr - sl) / (dr - dl))), 1.) if not q.get('shift') else 1.
    I = cv2.GaussianBlur(E, (0, 0), sigmaX=.35 * k, sigmaY=.3) if k > 1.15 else E      # no moire from the narrower cloth
    c = cv2.remap(I, sx.astype(np.float32), sy.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    edge = np.clip((xx - dl) + .5, 0, 1) * np.clip((dr - xx) + .5, 0, 1)
    if q.get('shift'):
        edge = np.clip((dr - xx) + .5, 0, 1)
    if q.get('hem'):
        t = q['hem']
        y = hd + 2.2 * np.sin(u * 2 * np.pi * 7) + .8 * np.sin(xx / 3.)
        band = np.clip((yy - (y - t)) / 2 + .5, 0, 1)
        c *= (1 - .14 * band - .14 * np.exp(-((yy - y + t) / 1.3) ** 2))[..., None]
        a = edge * np.clip(y - yy + .5, 0, 1)
    elif q.get('mask') == 1:
        a = edge * np.clip(hd + 1.5 * np.sin(u * 2 * np.pi * 8) - yy - 1, 0, 1)
    else:                                   # the wavy hem of the edit itself
        P = q['mask']
        m = poly([[P[0][0], -5], *P, [P[-1][0], -5]])
        m = settle(E, m | False, 4)
        m[:int(min(p[1] for p in P)) - 40] = True
        a = edge * np.clip(cv2.remap(cv2.GaussianBlur(m.astype(np.float32), (0, 0), .7), sx.astype(np.float32), sy.astype(np.float32), cv2.INTER_LINEAR), 0, 1)
    S = shade(a, [12, 5, 10, .26])
    if q.get('clip'):
        z = sum(cv2.GaussianBlur(poly(p).astype(np.float32), (0, 0), .7) for p in q['clip'])
        a, S = a * np.clip(z, 0, 1), 1 - (1 - S) * np.clip(z + (xx > 684) * (yy < 850), 0, 1)
    if q.get('bed'):                        # behind the bed of the plate: as the curtain that hangs there now is cut
        d = B.img(n, 'pub-curtains')[..., 3].astype(np.float32) / 255
        z = np.where(yy > 1060, cv2.dilate(d, np.ones((3, 3), np.uint8)), 1)
        a, S = a * z, np.where((yy > 1060) & (z < .5), 1, S)
    if q['lab']:
        G = grade(n)
        core = a > .9
        md = np.median(lab(c)[core], 0)
        now = np.float32(q['lab'])
        want = np.float32(q['lab'])
        for turn in (0, 1, 2):              # the window glow of the frame lies over the whole picture: counted at the place of this cloth
            for _ in range(40):
                g = lab(G(bgr(now[None, None]).astype(np.float32)))[0, 0]
                now = now + .6 * (want - g)
                now[0] = np.clip(now[0], 3, 97)
            full = np.median(lab(G(np.broadcast_to(bgr(now[None, None]), (H, WD, 3))))[core], 0)
            want = want + .9 * (np.float32(q['lab']) - full)
        l = lab(c)
        r = now[0] / md[0]
        l[..., 0] = l[..., 0] * min(r, 1.6) + max(0, now[0] - 1.6 * md[0])
        t = now[0] + 16                       # a dark cloth keeps no white highlights
        l[..., 0] = np.where(l[..., 0] > t, t + 20 * (1 - np.exp(-(l[..., 0] - t) / 20)), l[..., 0])
        l[..., 1:] = (l[..., 1:] - md[1:]) * q.get('ab', .7) + now[1:]
        c = bgr(l)
        print(n, s, 'edit', md.round(1), 'layer', now.round(1), 'seen', np.median(lab(G(c[core][None]))[0], 0).round(1), flush=True)
    if ret:
        return c, a, S
    save(n, s, np.dstack([c, a]), S, 'fb150_w21_refit.py', dict(method='the cloth of the bought room edit set between the side edges of the curtain of this place, hem at the sold height', edit=s))


def pair(n):
    """the short pair of the children's rooms of the warm-modern house: both rooms have the same window and camera, so the girl's pair is the boy's edit in her colour"""
    b, s = 'warm-modern-boy-K-boy', 'o4-roman-blind'
    E = edit(b, s)
    girl = n != b
    hy = lambda x: 865 - .056 * x      # noqa: E731    0.69 m over the floor: the camera stands at 1.00 m, the sill (0.75 m) is measured in the picture
    ks = lambda h0, h1: [[0, 0], [h1 - 40, h0 - 40], [h1, h0]]  # noqa: E731
    P = [dict(L=[[0, -6], [940, -6]], R=[[0, 219], [400, 226], [912, 233]], DL=[[0, -6], [900, -6]], DR=[[0, 219], [400, 225], [855, 229]], hs=[938, 912], hd=[hy(0), hy(229)], ys=ks(938, hy(0)), lab=(68, 4, 12.5) if girl else (66, 7, 21), ab=.35 if girl else .7, mask=1),
         dict(L=[[0, 803], [300, 795], [856, 791]], R=[[0, 948], [400, 959], [843, 965]], DL=[[0, 676], [830, 671]], DR=[[0, 826], [820, 834]], hs=[856, 844], hd=[hy(671), hy(834)], ys=ks(856, hy(671)), lab=(62, 4.5, 13) if girl else (45, 8, 20.5), ab=.5 if girl else .7, mask=1)]
    A, C, S = np.zeros((H, WD), np.float32), np.zeros((H, WD, 3), np.float32), np.ones((H, WD), np.float32)
    for q in P:
        c, a, sh = fit(n, s, q, E, True)
        z = a[..., None]
        C, A, S = c * z + C * (1 - z), np.maximum(A, a), S * sh
    S[:, 834:] = 1 - (1 - S[:, 834:]) * np.clip((845 - np.arange(834, WD)) / 8, 0, 1)[None]          # the shadow stays on its wall
    save(n, s, np.dstack([C, A]), S, 'fb150_w21_refit.py', dict(method="the two panels of the bought edit of the boy's room at the sold length" + (', in milk tea' if girl else ''), edit=s))


if __name__ == '__main__':
    w = [x for x in sys.argv[1:] if ':' in x]
    for n, s in JOBS:
        if not w or f'{n}:{s}' in w:
            fit(n, s)
    for n in ('warm-modern-boy-K-boy', 'warm-modern-girl-K-girl'):
        if not w or f'{n}:o4-roman-blind' in w:
            pair(n)
