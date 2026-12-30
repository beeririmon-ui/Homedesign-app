"""fb150_w21_picks.py [chambers|sill|plates|mats ..] ($0): the FB153 picks (status/fb153-picks-2026-12-30.json) that need no room edit: material from our own stills and paid edits, shape and size from the SKU, through the camera of the frame.
chambers: the speckled chambersticks of fb150_fix15 in modern-country MB0, MB1 | sill: the clay vase of MB0 at the scale of MB1, its mouth closed (it stands over the horizon) |
plates: four coiled straw plates on the arch of boho MB0, MB1 | mats: the slatted wood board on the floor of japandi B1, B2"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_fix15_lib import Spot, grain, ground, over, rend, rings, still, strip, tone  # noqa: E402
from fb150_w21_lib import H, REPO, WD, img, room  # noqa: E402
from fb150_w21_solid import lab2lin  # noqa: E402,F401
from fb150_w21_solids import save  # noqa: E402

BY = 'fb150_w21_picks.py'
C0, C1, B0, B1 = 'modern-country-master-MB0', 'modern-country-master-MB1', 'boho-master-MB0', 'boho-master-MB1'
HOR = {C0: 722, C1: 641}


def bgr(L):
    return cv2.cvtColor(np.float32([[L]]), cv2.COLOR_LAB2BGR)[0, 0].clip(0, 1) * 255


def chambers():
    im = cv2.imread(f'{REPO}/assets/renders/fb148-2026-12-25/raw/mediterranean-master-MB1/o3-candle-holders-t1.webp').astype(np.float32)
    im = np.clip(im + 1.3 * np.minimum(im - cv2.GaussianBlur(im, (0, 0), 5), 0), 0, 255)
    inn = [[0, .0290, 716, 1, .3], [.0145, .0290, 716, 17, .36], [.0150, .0410, 706, 20, .37], [.0170, .0425, 705, 24, .37], [.0195, .0415, 707, 27.5, .37], [.0202, .0380, 712, 28, .37], [.0208, .0140, 751, 30, .38], [.0225, .0085, 758, 36, .38], [.0370, .0075, 761, 78, .39], [.0470, .0130, 751, 99, .40], [.0510, .0180, 745, 106, .40], [.0532, .0180, 745, 109, .40]]
    out = [[.0532, .0180, 745, 109, .405], [.0530, .0160, 749, 109, .41], [.0500, .0070, 761, 104, .41], [.0430, .0010, 768, 90, .40], [.0410, 0, 770, 86, .40]]
    a = np.radians(np.linspace(250, -60, 14))
    line = [[1143 + 24.5 * np.cos(t), 712 - 24.5 * np.sin(t)] for t in a]
    path = [[.0190, .0330], [.0260, .0435], [.0350, .0485], [.0460, .0470], [.0560, .0400], [.0600, .0300], [.0570, .0210], [.0500, .0165]]
    for n, at, mid in ((C0, [(1950, 999, 765, 1), (2058, 1001, 765, 0)], [63, 8, 32]), (C1, [(1766, 920, 600, 1), (1847, 928, 600, 0)], [58, 8, 32])):
        L, S = np.zeros((H, WD, 4), np.float32), np.ones((H, WD), np.float32)
        for x, y, ppm, left in at:
            sp = Spot(x, y, ppm, HOR[n])
            p, c = rings(inn, im, 1258, ppm)
            q, d = rings(out, im, 1258, ppm, front=True)
            h, e = strip(im, line, 6, path, .0047, ppm)
            r, G = rend([(p, c, None), (q, d, None), (h, e, (np.pi if left else 0) - sp.phi + (.25 if left else -.25))], sp, shade=.3)
            S *= ground(G, sp, k=.40)
            L = over(L, r)
        save(n, 'o4-candle-holders', grain(tone(L, mid, 1.05)), S, BY, dict(method='body and handle at card size, glaze from our paid edit (fb150_fix15.chambers)', at=at, edit='mediterranean-master-MB1 o3-candle-holders'))


def sill():
    L, S = (img(C0, 'o3-sill-vase', k).astype(np.float32) for k in ('layer', 'shadow'))
    A, C = L[..., 3] / 255, L[..., :3]
    ys, xs = np.nonzero(A > .5)
    cx, y0, y1 = (xs.min() + xs.max()) / 2, ys.min(), ys.max()
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    top = y0 + 10.5 - 4.5 * np.clip(1 - ((xx - cx - 2) / 36) ** 2, 0, 1)             # over the horizon: only the front lip of the mouth, a low arch
    A = A * np.clip(yy - top + .5, 0, 1)
    dark = np.clip(1 - np.abs(yy - top - 2) / 2.5, 0, 1) * (np.abs(xx - cx - 2) < 36)
    C = C * (1 - dark[..., None]) + cv2.warpAffine(C, np.float32([[1, 0, 0], [0, 1, -7]]), (WD, H)) * dark[..., None]
    k, tx, ty = 130 / 219, 700., 757.5
    M = np.float32([[k, 0, tx - k * cx], [0, k, ty - k * y1]])
    w = lambda i, b=0: cv2.warpAffine(cv2.GaussianBlur(i, (0, 0), .4 / k), M, (WD, H), flags=cv2.INTER_LINEAR, borderValue=b)  # noqa: E731
    a = w(A)
    save(C1, 'o3-sill-vase', np.dstack([w(C * A[..., None]) / np.maximum(a, 1e-3)[..., None], a]), w(S / 255, 1), BY, dict(method='our own MB0 layer at the scale of this window (31 cm beside the 24.7 cm column), mouth closed: it stands over the horizon', of=C0 + ' o3-sill-vase'))


def straw():
    """the fibre of our still, unrolled: (coil, along the coil) brightness round 1"""
    im = still('f150-straw-plates4').astype(np.float32)
    a, r = np.meshgrid(np.linspace(0, 2 * np.pi, 2400, endpoint=False), np.linspace(.62, .88, 60))
    p = cv2.remap(im, np.float32(809 + 156 * r * np.cos(a)), np.float32(486 + 182 * r * np.sin(a)), cv2.INTER_CUBIC).mean(2)
    p = p / np.maximum(cv2.GaussianBlur(p, (0, 0), 14), 1)
    q = p - cv2.blur(p, (41, 1))
    return q / q.std()


def plate_px(kind, R, T, g):
    """one plate seen from the front, 24 px per cm: colour and height; patterns read off the SKU photos"""
    k = 24.
    m = int((R + 1) * k)
    y, x = np.mgrid[-m:m + 1, -m:m + 1] / k
    r, th = np.hypot(x, y), np.degrees(np.arctan2(-y, x)) % 360
    r = r * (1 + .008 * np.sin(np.radians(th * 3 + 40)) + .005 * np.sin(np.radians(th * 7)))                   # made by hand: not a perfect circle
    w = {'pin': 1.64, 'flower': 1.41, 'ring': 1.55, 'target': 1.43}[kind]
    n = int(round(R / w))
    c = np.clip((r / R * n), 0, n - 1e-3)
    i, f = np.floor(c), c % 1
    arc = np.radians(th) * r                                                                                   # cm along the coil
    fib = T[(f * 59).astype(int), ((arc * 27 + i * 571) % 2399).astype(int)]
    wrap = np.sin(arc * 2 * np.pi / .33 + i * 2.1 + 1.1 * f)                                                 # grass wound round the coil, one turn 3 mm
    u = (f - .5) * 2
    lx, ly = np.cos(np.radians(th)), np.sin(np.radians(th))
    lit = -.62 * lx + .62 * ly                                                                                  # light from the upper left; the face of a coil that looks outward
    sh = .80 + .20 * np.sqrt(np.clip(1 - u ** 2, 0, 1)) + .16 * u * lit - .10 * (r / R) ** 2 * lit
    sh = sh * (1 - .30 * np.clip(1.25 - np.minimum(f, 1 - f) / .10, 0, 1)) * (1 + .050 * fib + .035 * wrap)
    blk = np.zeros_like(r, bool)
    t = i / n
    if kind == 'pin':
        out = (i >= n * .58) & (i < n - 1)
        inn = (i >= n * .28) & (i < n * .58)
        sec = lambda a, b: ((th - a) % 360) < (b - a) % 360  # noqa: E731
        blk = (out & (sec(116, 194) | sec(285, 392))) | (inn & (sec(32, 116) | sec(194, 285)))
    elif kind == 'ring':
        tick = lambda q, o: ((th / 360 * q + o) % 1) < .085 * 36 / np.maximum(r * 2, 8) * .55  # noqa: E731
        blk = ((i == n - 1) & ~tick(21, .3)) | ((i == n // 2 - 1) & ~tick(11, .1))
    elif kind == 'target':
        blk = np.isin(n - 1 - i, (1, 3, 5))
    else:
        rc = (i + .5) / n
        ph = (th - 8) % 45 - 22.5
        ha = np.where(rc < .5, 21.5 - 3 * np.abs(rc - .4), np.interp(rc, [.5, .95], [20.5, 1.]))
        d = np.radians(np.abs(ph) - ha) * r
        blk = (rc > .2) & (np.abs(np.abs(d) - .28) < .19)
    nat = np.where((np.sin(i * 12.9) > .3)[..., None], bgr([74, 7, 27]), bgr([71, 8.5, 29]))
    if kind == 'flower':
        nat = nat * np.float32([.94, .96, .98])
    ink = bgr([19, 9, 8]) if kind == 'flower' else bgr([15, 1, 0])
    soft = cv2.GaussianBlur(blk.astype(np.float32), (0, 0), 1.6)[..., None]
    col = nat * (1 - soft) + ink * soft
    col = col * sh[..., None] + soft * np.clip(.35 * lit * u + .03 * wrap, 0, 1)[..., None] * 60
    a = np.clip((R - r + .06 * np.cos(np.radians(th * 90))) * k + .5, 0, 1)
    return np.dstack([np.clip(col, 0, 255), a * 255]).astype(np.float32), k, m


def plates():
    T, g = straw(), None
    P = [('pin', 18, 0, 0), ('flower', 15.5, -27.4, 21.6), ('ring', 15.5, 27.2, 21.6), ('target', 10, -.6, 29.4)]      # cm from the middle of the top plate: the group of the SKU photo
    for n, X in ((B0, lambda x, y: (1360 + 5.85 * x, 330 + 5.85 * y)), (B1, lambda x, y: (1412 + 4.85 * x * (1 + .00052 * x), 296 + (5.30 + .00575 * x) * y))):
        L, S = np.zeros((H, WD, 4), np.float32), np.ones((H, WD), np.float32)
        base = room(n, skip=['framed-art'], light=True).astype(np.float32).mean(2)
        lo = cv2.GaussianBlur(base, (0, 0), 28)
        for kind, R, cx, cy in P:
            im, k, m = plate_px(kind, R, T, g)
            q = np.float32([[-m, -m], [m, -m], [m, m], [-m, m]]) / k
            M = cv2.getPerspectiveTransform(np.float32([[0, 0], [2 * m, 0], [2 * m, 2 * m], [0, 2 * m]]), np.float32([X(cx + a, cy + b) for a, b in q]))
            pm = im.copy()
            pm[..., :3] *= pm[..., 3:] / 255
            pm = cv2.GaussianBlur(pm, (0, 0), k / 5.4 * .42)
            o = cv2.warpPerspective(pm, M, (WD, H), flags=cv2.INTER_AREA)
            a = o[..., 3] / 255
            c = o[..., :3] / np.maximum(a, 1e-3)[..., None]
            c *= (np.clip(lo / np.median(lo[a > .5]), .6, 1.5) ** .55)[..., None]              # the light of the wall passes over the straw
            for dx, dy, b, kk in ((9, 11, 7, .42), (3, 4, 2.4, .40)):
                S *= 1 - kk * cv2.GaussianBlur(cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (WD, H)), (0, 0), b)
            L = over(L, np.dstack([c, a]))
        tint = np.float32([.86, .97, 1.03]) * (.93 if n == B0 else .84)
        L[..., :3] *= tint
        save(n, 'o4-framed-art', grain(L, 1.0), S, BY, dict(method='four coiled plates at card size (36, 31, 31, 20 cm) on the plane of the wall; fibre from our still, the patterns of the SKU drawn in code', mat='straw-plates4'))


def mats():
    im = still('f150-slat-mat-long').astype(np.float32)
    s = 1024 / 800
    top = np.float32([[62, 409], [272, 262], [735, 352], [598, 540]]) * s                 # the face of the board in our still: L, T, R, B; its slats go L -> T
    N, W = 900, 640
    tx = cv2.warpPerspective(im, cv2.getPerspectiveTransform(top, np.float32([[0, 0], [N, 0], [N, W], [0, W]])), (N, W), flags=cv2.INTER_CUBIC)
    b = tx.mean(2)[:, 150:750].mean(1)
    gap = [y for y in range(8, W - 8) if b[y] == b[y - 8:y + 9].min() and b[y] < np.median(b) * .8]
    st = [tx[y0 + 9:y1 - 8, 80:820] for y0, y1 in zip(gap[:-1], gap[1:]) if y1 - y0 > 34]
    assert len(st) >= 5, gap
    k = 14.                                                                                 # px per cm of the board
    U, V = int(61 * k), int(45 * k)
    B = np.zeros((V, U, 3), np.float32) + bgr([13, 4, 8])
    put = lambda x0, y0, x1, y1, q, rot=False: B.__setitem__((slice(int(y0 * k), int(y1 * k)), slice(int(x0 * k), int(x1 * k))), cv2.resize(np.rot90(q) if rot else q, (int(x1 * k) - int(x0 * k), int(y1 * k) - int(y0 * k)), interpolation=cv2.INTER_AREA if q.shape[0] > 40 else cv2.INTER_CUBIC))  # noqa: E731
    fw, sl, gp = 4.6, 3.78, .8
    for i in range(8):
        q = st[(i * 2 + 1) % len(st)]
        q = q[:, ::-1] if i % 3 == 1 else q[::-1]
        y = fw + i * (sl + gp)
        put(fw, y, 61 - fw, y + sl, q * (.93 + .05 * ((i * 5) % 4)))
        B[int(y * k):int(y * k) + 4, int(fw * k):int((61 - fw) * k)] *= 1.10
    for x0, y0, x1, y1, i, r in ((0, 0, 61, fw, 0, 0), (0, 45 - fw, 61, 45, 2, 0), (0, fw, fw, 45 - fw, 1, 1), (61 - fw, fw, 61, 45 - fw, 3, 1)):
        put(x0, y0, x1, y1, st[i % len(st)], bool(r))
    for x in (fw, 61 - fw):
        for y0, y1 in ((0, fw), (45 - fw, 45)):
            B[int(y0 * k):int(y1 * k), int(x * k) - 1:int(x * k) + 1] *= .62                 # the joint of the frame
    yy, xx = np.mgrid[0:V, 0:U] / k
    rd = .9
    dx, dy = np.maximum(np.maximum(rd - xx, xx - 61 + rd), 0), np.maximum(np.maximum(rd - yy, yy - 45 + rd), 0)
    al = np.clip((rd - np.hypot(dx, dy)) * k + .5, 0, 1)
    ed = np.minimum(np.minimum(xx, 61 - xx), np.minimum(yy, 45 - yy))
    B *= (1 + .16 * np.clip(1 - np.abs(ed - .25) / .3, 0, 1))[..., None]
    F, h, hor = 1813., 1.5, 707.
    g = lambda u, v, hh=h: np.array([(u - 1360) / F * F * hh / (v - hor), F * hh / (v - hor)])  # noqa: E731
    for n, o, u_, light, ton in (('japandi-bath-B1', None, None, (-13, 7), (.80, .86, .90)), ('japandi-bath-B2', None, None, (13, 5), (.74, .76, .78))):
        if n[-1] == '1':                                                                     # the floor lines of the mat that lies there now
            A_, B_, C_, D_ = [g(*q) for q in ((1375, 1409), (1547, 1379), (1668, 1481), (1466, 1525))]
            e1 = (C_ - B_) + (D_ - A_)
            mid = (A_ + B_ + C_ + D_) / 4 + np.array([.005, -.006])
        else:
            T_, R_ = g(1257, 1430), g(1501, 1505)
            e1 = R_ - T_
            mid = None
        e1 = e1 / np.linalg.norm(e1)
        e2 = np.array([-e1[1], e1[0]])
        e2 = e2 if e2[1] < 0 else -e2                                                         # toward the camera
        if mid is None:
            mid = T_ + e1 * .315 + e2 * .235
        if e1[0] < 0:
            e1 = -e1
        q = lambda a, b, z: (lambda p: (1360 + F * p[0] / p[1], hor + F * (h - z) / p[1]))(mid + e1 * (a - 30.5) / 100 + e2 * (b - 22.5) / 100)  # noqa: E731
        L = np.zeros((H, WD, 4), np.float32)
        Hc = [(0, 0), (61, 0), (61, 45), (0, 45)]
        SS_ = 3
        off = np.float32([[SS_, 0, 0], [0, SS_, 0], [0, 0, 1]])
        side = st[2 % len(st)]

        def lay(tex, a, src, dst):
            nonlocal L
            M = off @ cv2.getPerspectiveTransform(np.float32(src), np.float32(dst))
            x0, y0 = 900, 1250
            M = np.float32([[1, 0, -x0 * SS_], [0, 1, -y0 * SS_], [0, 0, 1]]) @ M
            z = np.dstack([tex * a[..., None], a * 255]).astype(np.float32)
            z = cv2.warpPerspective(z, M, (900 * SS_, 400 * SS_), flags=cv2.INTER_AREA)
            z = cv2.resize(cv2.GaussianBlur(z, (0, 0), SS_ * .42), (900, 400), interpolation=cv2.INTER_AREA)
            f = np.zeros_like(L)
            f[1250:H, 900:1800] = z[:H - 1250]
            a_ = f[..., 3] / 255
            L = over(L, np.dstack([f[..., :3] / np.maximum(a_, 1e-3)[..., None], a_]))
        # the front long side and the near short side: 3 cm, with the notches between the feet
        for (p0, p1, ln) in (((0, 45), (61, 45), 61), ((61, 0), (61, 45), 45), ((0, 0), (0, 45), 45)):
            a0, a1 = q(*p0, .03), q(*p1, .03)
            nrm = np.cross(np.append(np.subtract(a1, a0), 0), np.append(np.subtract(q(30.5, 22.5, .03), a0), 0))[2]
            if ((a0[1] + a1[1]) / 2 < q(30.5, 22.5, .03)[1]) or nrm == 0:
                continue                                                                     # a side that looks away from the camera
            w_ = int(ln * k)
            tt = cv2.resize(side, (w_, int(3 * k)), interpolation=cv2.INTER_AREA) * .60
            a = np.ones(tt.shape[:2], np.float32)
            X_ = np.arange(w_) / k
            nt = ((X_ - 7) % ((ln - 14) / 3.0) > 4) & (X_ > 7) & (X_ < ln - 5)
            a[int(2.2 * k):, nt] = 0
            r_ = int(.35 * k)
            lay(tt, a, [(r_, 0), (w_ - r_, 0), (w_ - r_, 3 * k), (r_, 3 * k)], [q(*(np.array(p0) + (np.array(p1) - p0) * (r_ / w_)), .03), q(*(np.array(p0) + (np.array(p1) - p0) * (1 - r_ / w_)), .03), q(*(np.array(p0) + (np.array(p1) - p0) * (1 - r_ / w_)), 0), q(*(np.array(p0) + (np.array(p1) - p0) * (r_ / w_)), 0)])
        lay(B, al.astype(np.float32), [(0, 0), (U, 0), (U, V), (0, V)], [q(*c, .03) for c in Hc])
        L[..., :3] = np.clip(L[..., :3] * np.float32(ton), 0, 255)
        fl = cv2.GaussianBlur(room(n, skip=['bath-mat'], light=True).astype(np.float32).mean(2), (0, 0), 12)          # light and shade of the floor
        md = L[..., 3] > .5
        L[..., :3] *= (np.clip(fl / np.median(fl[md]), .55, 1.3) ** .7)[..., None]
        ft = np.zeros((H, WD), np.uint8)
        cv2.fillPoly(ft, [np.int32([q(*c, 0) for c in Hc])], 255)
        ft = ft.astype(np.float32) / 255
        S = (1 - .52 * cv2.GaussianBlur(ft, (0, 0), 3)) * (1 - .30 * cv2.GaussianBlur(cv2.warpAffine(ft, np.float32([[1, 0, light[0]], [0, 1, light[1]]]), (WD, H)), (0, 0), 7))
        save(n, 'o3-bath-mat', grain(L, 1.0), S, BY, dict(method='board 61 x 45 x 3 cm with eight long slats through the camera of the frame, wood from our still', mat='slat-mat-long', corners=[[round(float(v), 1) for v in q(*c, .03)] for c in Hc]))


if __name__ == '__main__':
    for f_ in sys.argv[1:] or ('chambers', 'sill', 'plates', 'mats'):
        globals()[f_]()
        print(f_, flush=True)
