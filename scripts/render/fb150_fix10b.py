"""fb150_fix10b.py <item> [...] ($0, code only): the second and last code round on docs/qa/fb150-round10-fix-2026-12-29.*, on the work state of
fb150_fix10.py. The layers of the first round are kept as layer.r10.png, so a rerun gives the same file. Publish: fb150_fix10_publish.py write."""
import os
import shutil
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_edge as ED  # noqa: E402
import wheel_fb128 as W  # noqa: E402
import fb150_fix10 as A  # noqa: E402
from fb150_fix10 import B2, H, MB0, MB1, WD, Xg, Yg, bgr, blur, cfg, el, fill_cloth, lab, old, over, poly, put, raw, refine, rgba, warp  # noqa: E402


def prev(n, s):
    """the layer and the shadow of the first fix round"""
    d = W.sdir(cfg(n), s)
    for k in ('layer', 'shadow'):
        q = f'{d}/{k}.r10.png'
        if not os.path.exists(q):
            shutil.copy(f'{d}/{k}.png', q)
    return np.float32(cv2.imread(d + '/layer.r10.png', -1)), np.float32(cv2.imread(d + '/shadow.r10.png', -1))


def edgefill(L, r=2, sig=1.6):
    """the px of the rim take the colour of the piece just inside: no rim of the old background, no fringe after a recolour"""
    L = np.float32(L)
    core = cv2.erode((L[..., 3] > 250).astype(np.uint8), el(r)).astype(np.float32)
    n = d = 0
    for s, w in ((sig, 1), (3 * sig, 1e-3), (8 * sig, 1e-6)):
        n, d = n + w * blur(L[..., :3] * core[..., None], s), d + w * blur(core, s)
    f = n / np.maximum(d, 1e-10)[..., None]
    return np.dstack([np.where((core[..., None] == 0) & (L[..., 3:] > 0) & (d[..., None] > 1e-9), f, L[..., :3]), L[..., 3]])


def under(S, a, r=5, sig=4):
    """the shadow goes on under the piece with the tone it has just outside it: no light line along the edge"""
    S = np.float32(S)
    far = (cv2.dilate((a > .03).astype(np.uint8), el(r)) == 0).astype(np.float32)
    n = blur(S * far, sig) + 1e-3 * blur(S * far, 4 * sig)
    d = blur(far, sig) + 1e-3 * blur(far, 4 * sig)
    return np.where(far > 0, S, np.where(d > 1e-6, n / np.maximum(d, 1e-7), 255))


def cup():
    L, S = prev(B2, 'd-toothbrush-cup')
    q = lab(L[..., :3])
    ys, xs = np.nonzero(L[..., 3] > 127)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    b = (slice(y0 - 3, y1 + 4), slice(x0 - 3, x1 + 4))
    Q = q[b]
    h, w = Q.shape[:2]
    r = np.random.default_rng(41)
    no = lambda sx, sy: (lambda z: (z - z.mean()) / z.std())(blur(r.normal(size=(h + 60, w + 60)).astype(np.float32), sx, sy)[30:-30, 30:-30])  # noqa: E731
    bx = (Xg[b] - (x0 + x1) / 2) / ((x1 - x0) / 2)
    by = (Yg[b] - y0) / (y1 - y0)
    patch = np.clip(no(6, 4) * .75 + no(2.6, 1.9) * .6, -2, 2)            # the clouds of the stone
    fine = no(.62, .5)                                                    # its dense, sharp mottle, thicker inside the dark clouds
    dark = np.clip(fine * .85 + patch * .32 - .6, 0, 1.1)
    pit = np.clip(no(.7, .55) - 2.15, 0, 1)
    light = np.clip(no(.8, .6) - 1.2, 0, 1.2)
    band = np.exp(-((by - .74 - .02 * no(9, 4)) / .10) ** 2)              # the denser belt low on the body
    Lm = 79.5 - 7.5 * np.clip(bx + .25, -1.3, 1.3) ** 2 - 3 * np.clip((by - .9) / .1, 0, 1) ** 2
    body = np.dstack([Lm - 2.6 * patch - (6.0 + 3 * band) * dark - 13 * pit + 2.5 * light + .9 * fine, 1.6 + .5 * dark + .3 * no(4, 3), 7.6 + 1.0 * no(6, 4) - 1.2 * dark])
    # the form: the measured cylinder, its rim ring and the opening, as clean curves
    e = lambda cx, cy, rx, ry, t0, t1: [[cx + rx * np.cos(t), cy + ry * np.sin(t)] for t in np.linspace(t0, t1, 40)]  # noqa: E731
    pi = np.pi
    al = poly(e(2143, 834, 33.6, 7.3, pi, 2 * pi) + e(2143, 908.5, 33.4, 20.3, 0, pi), .45)
    ring = poly(e(2143, 834, 33.6, 7.3, 0, 2 * pi), .4)[b]
    hole = poly(e(2143.6, 833.6, 27.2, 4.9, 0, 2 * pi), .4)[b]
    rg = body.copy()
    rg[..., 0] = 82 - 2.5 * dark + .7 * fine
    ins = body.copy()
    ins[..., 0] = np.clip(50 + 14 * np.clip(bx + .35, -.4, 1.2) - 5 * dark + 1.5 * fine - 6 * np.clip((831.5 - Yg[b]) / 3, 0, 1), 20, 75)
    lip = np.exp(-((Yg[b] - (834 + 7.3 * np.sqrt(np.clip(1 - ((Xg[b] - 2143) / 33.6) ** 2, 0, 1)) + 1.2)) / 1.3) ** 2)
    body[..., 0] -= 5 * lip                                                 # the soft turn under the front lip
    v = body * (1 - ring[..., None]) + rg * ring[..., None]
    q[b] = v * (1 - hole[..., None]) + ins * hole[..., None]
    P = np.dstack([np.where(al[..., None] > 0, bgr(q), 0), al * 255])
    m = P[..., 3] > 250
    print('   cup Lab', np.median(lab(P[..., :3])[m], 0).round(1))
    put(B2, 'd-toothbrush-cup', P, S, 'the stone at the lightness of the SKU photo (L 76), its mottle dense and sharp')


def towel():
    L, S = prev(B2, 'd-hand-towel')
    L0, _ = old(cfg(B2), 'd-hand-towel')
    q = lab(L[..., :3])
    rod = (Yg < 962) & ((Xg < 2366) | (Xg > 2556.5))
    tw = (L[..., 3] > 0) & ~rod
    m = (L[..., 3] > 250) & tw
    med = np.median(q[m][:, 0])
    t = q.copy()
    t[..., 0] = np.clip(62 + (q[..., 0] - med) * 1.12, 24, 84)
    t[..., 1] = 2.5 + (t[..., 0] - 62) * -.01
    t[..., 2] = 7.2 + (t[..., 0] - 62) * .03
    T = np.dstack([np.where(tw[..., None], bgr(t), L[..., :3]), np.where(tw, L[..., 3], 0)])
    T = edgefill(T, 1, 1.4)
    R = np.dstack([L[..., :3], np.where(rod, L[..., 3], 0)])
    out = over(R, T)
    # the shadow in code: the rod with its two brackets on the wall, whole behind the towel, and the towel's own
    P = [[[2326, 971], [2650, 988], [2650, 1003], [2326, 986]], [[2327, 944], [2343, 942], [2344, 984], [2327, 984]], [[2632, 953], [2648, 955], [2650, 1001], [2634, 1000]]]
    rs = blur(poly(P, 1.2), 2.2) * .17
    a = T[..., 3] / 255
    ts = np.clip(blur(np.roll(a, (20, 9), (0, 1)), 8), 0, 1) * .27
    cl = np.clip(blur(np.roll(a, (4, 3), (0, 1)), 2.5), 0, 1) * .18
    put(B2, 'd-hand-towel', out, 255 * (1 - np.maximum(rs, ts)) * (1 - cl),
        'colour linen, sold under the card (coordinator, 2026-12-29); clean edge; the shadow of the rod in one straight piece; 38x55 over the rod as before')
    print('   linen Lab', np.median(lab(out[..., :3])[m], 0).round(1))


def vases0():
    for s in ('d-nightstand-vase', 'o2-nightstand-vase'):
        L, S = prev(MB0, s)
        F_ = edgefill(L, 1, 1.4)                                    # the light rim that the cut kept on the round body (never on the thin neck or the rim)
        w = (np.clip((Yg - 884) / 8, 0, 1) * np.clip((978 - Yg) / 8, 0, 1))[..., None]
        L = np.dstack([L[..., :3] * (1 - w) + F_[..., :3] * w, L[..., 3]])
        a = L[..., 3] / 255
        U = under(S, a, 5, 5)
        ring = blur(cv2.dilate((a > .03).astype(np.uint8), el(10)).astype(np.float32), 3)
        U = U * (1 - ring) + blur(U, 2.2) * ring
        if s[0] == 'd':                                             # above the neck nothing falls on the wall beside the rim
            k = np.clip((Yg - 858) / 16, 0, 1)
            U = 255 - (255 - U) * k
        put(MB0, s, L, U, 'the shadow goes on under the edge of the body: no light line between the two')


def woodvase():
    P = [[2199.5, 813], [2204, 812], [2210, 816], [2218, 822.5], [2222, 823], [2228, 821], [2233, 820], [2239, 821], [2241, 825], [2246, 836], [2252, 850], [2256, 868], [2259, 885], [2261, 900],
         [2262, 918], [2260, 926], [2254, 930], [2240, 931.5], [2225, 931], [2205, 929.5], [2190, 927], [2181, 922], [2177, 914], [2177.5, 905], [2181, 885], [2185, 868], [2188, 848], [2193, 838],
         [2196, 825]]
    prev(B2, 'o2-vanity-vase')
    E = raw(B2, 'o2-vanity-vase')
    a = poly(P, .5, .7)
    tray = poly([[2160, 910], [2178, 911], [2188, 917], [2196, 925], [2198, 940], [2160, 940]], 0) > 0
    E = fill_cloth(E, a > 0, (a > .9) & ~tray & (cv2.erode((a > .9).astype(np.uint8), el(2)) > 0), [(0, -26), (24, 0), (0, -40), (0, 26)])
    L = edgefill(rgba(E, a), 1, 1)
    k = .92                                                        # 12 cm on the scale of the cup beside it
    M = [[k, 0, 2265 - 2262 * k], [0, k, 931.5 * (1 - k)]]
    L = warp(L, M)
    S = ED.contact_shadow(np.clip(L, 0, 255).astype(np.uint8), np.full((H, WD), 255, np.uint8), .5, .3, 7).astype(np.float32)
    dr = np.clip(blur(np.roll(L[..., 3] / 255, (2, 22), (0, 1)), 9), 0, 1) * .3 * np.clip((Yg - 885) / 25, 0, 1)
    put(B2, 'o2-vanity-vase', L, S * (1 - dr), 'whole foot, no cut of the default tray; at the card size')


def pillows():
    c = cfg(MB1)
    cu, _ = old(c, 'd-cushions')
    be, _ = prev(MB1, 'd-bedding')
    Ld, Sd = old(c, 'd-pillowcases')
    cd = cv2.dilate((cu[..., 3] > 20).astype(np.uint8), el(5)) > 0
    front = cd | (cv2.dilate((be[..., 3] > 20).astype(np.uint8), el(2)) > 0)
    front |= np.roll(be[..., 3] > 20, -6, 0) & (Xg < 1600)
    front &= ~((Xg > 1585) & (Yg < 922) & (Yg > 700))
    shade = poly([[1425, 750], [1476, 741], [1512, 758], [1506, 800], [1496, 850], [1522, 912], [1400, 900]], 0) > 0          # the shade of the default cushion on the right pillow
    for k in ('o2', 'o3'):
        s = k + '-pillowcases'
        prev(MB1, s)
        E = raw(MB1, s)
        out = np.zeros((H, WD, 4), np.float32)
        for i, P in enumerate(A.PILLOW[k]):
            f_ = front | (shade if i else False)
            fw = blur(front.astype(np.float32), 5)
            rf = refine(E, P, band=6)
            a = np.where(cv2.erode(front.astype(np.uint8), el(9)) > 0, poly(P, .7), rf * (1 - fw) + poly(P, .7) * fw)
            a = np.clip((blur(a, 1.2) - .5) * 1.8 + .5, 0, 1)
            kn = (cv2.erode((rf > .95).astype(np.uint8), el(4)) > 0) & ~f_
            sh = [(60, 0), (-60, 0), (110, 5), (0, -40), (0, -70), (160, 0)] if i == 0 else [(-95, 0), (-140, -8), (-60, 0), (0, -40), (-190, 0), (0, -80), (90, 0)]
            col = fill_cloth(E, a > 0, kn, sh)
            us = blur(cv2.dilate(f_.astype(np.uint8), el(3)).astype(np.float32), 1.5)[..., None]      # only the covered part is new cloth, the rim is the return's own
            col = col * us + E * (1 - us)
            if i:                                                     # the hem goes down to the sheet: no gap above the edge of the bedding
                bt = np.interp(Xg[0], [1590, 1629, 1658, 1662], [915, 921.5, 925.5, 925.5])[None]
                z = (Xg > 1588) & (Xg < 1660) & (Yg > 896)
                ys_ = np.where((a > .97).any(0), H - 1 - np.argmax((a > .97)[::-1], 0), 0)[None]
                yy = np.where(Yg > ys_ - 2, 2 * (ys_ - 2) - Yg, Yg).astype(np.float32)
                col = np.where(z[..., None], cv2.remap(col, np.minimum(Xg, 1656), yy, cv2.INTER_LINEAR), col)
                xe = 1640 + np.nonzero(a[894, 1640:1690] > .5)[0].max() + .5
                er_ = np.interp(Yg, [895, 926], [xe, 1658.5])
                a = np.where(z & (Xg > 1590), np.where(Yg > ys_ - 2, np.clip(bt - Yg + .5, 0, 1) * np.clip(er_ - Xg + .5, 0, 1), np.minimum(a, np.clip(er_ - Xg + .5, 0, 1))), a)
            out = over(out, rgba(col, a))
        a = out[..., 3] / 255
        dr = np.clip(blur(np.roll(a, (8, 14), (0, 1)), 9), 0, 1) * .45
        S = 255 * (1 - dr * (Yg < 905))
        # right of the pair the bed head lies in the deep shade that the default layer brings: the same px, on under the edge of this pair
        qd = lab(np.float32(Ld[..., :3]))[..., 0]
        dk = (Ld[..., 3] > 200) & (qd < 26) & (Xg > 1652) & (Yg > 735) & (Yg < np.interp(Xg, [1652, 1679, 1698, 1704, 1712], [905, 909, 918, 926, 926]))
        dk = cv2.morphologyEx(dk.astype(np.uint8), cv2.MORPH_OPEN, el(2)) > 0
        reach = dk.copy()
        for i in range(1, 27):                                       # only to the left, under this pair
            reach |= np.roll(dk, -i, 1)
        reach = cv2.morphologyEx(reach.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((41, 1), np.uint8)) > 0
        reach &= (Xg > 1640) & ((Yg < 903) | (Xg > 1660))
        for i in (1, 2, 3):
            reach |= np.roll(reach, 1, 1) & ~dk & (Xg < 1712) & (Yg > 740) & (Yg < 903)
        n = d = 0
        for sg, w in ((3, 1), (10, 1e-3), (30, 1e-6)):
            n, d = n + w * blur(np.float32(Ld[..., :3]) * dk[..., None], sg), d + w * blur(dk.astype(np.float32), sg)
        sd = np.where(dk[..., None], np.float32(Ld[..., :3]), n / np.maximum(d, 1e-9)[..., None])
        rl = cv2.dilate((reach & ~dk).astype(np.uint8), np.ones((3, 11), np.uint8)) > 0
        ra = np.where(dk, np.maximum(Ld[..., 3] / 255., rl & reach), reach).astype(np.float32)
        low = rgba(sd, ra * (Yg < 926))
        cor = (Xg > 1656) & (Yg > 898) & (Yg < 960) & (Ld[..., 3] > 0)               # the mattress corner and its shade, as the default brings them
        low = np.where(cor[..., None], np.float32(Ld), low)
        z = (Xg > 1656) & (Xg < 1666) & (Yg > 898) & (Yg < 940)
        low = np.where(z[..., None], np.roll(low, -10, 1), low)
        for y in range(738, 900):                                    # row by row: from under this pair to well inside the shade one even tone
            x_ = np.nonzero(dk[y, 1652:1730])[0]
            if len(x_) > 12:
                x0 = 1652 + x_[0]
                low[y, max(x0 - 26, 1640):x0 + 6, :3] = np.median(low[y, x0 + 6:x0 + 13, :3], 0)
                low[y, max(x0 - 26, 1640):x0 + 6, 3] = 255
        out = over(low, out)
        w = np.clip((Xg - 1640) / 12, 0, 1)
        S = np.where(Xg > 1640, S * (1 - w) + np.minimum(S, Sd) * w, S)
        put(MB1, s, out, S, 'the shade of the default cushion is out of the cloth, every cushion lays its own; the deep shade right of the pair as with the default; no line at the mattress corner')
    for s in ('d-bedding', 'o2-bedding'):
        L, S = prev(MB1, s)
        if s == 'o2-bedding':
            # the default throw was baked into this sheet: under it the sheet goes on in its own cloth, inside the outline of the bed
            E = raw(MB1, s)
            th, _ = prev(MB1, 'd-throw')
            t = cv2.dilate((th[..., 3] > 20).astype(np.uint8), el(9)).astype(bool)
            t |= np.roll(t, 14, 0) | np.roll(t, 7, 0)
            bed = be[..., 3] / 255 * poly([[355, 1080], [360, 964], [389, 939], [489, 926], [600, 914], [711, 903], [755, 898], [844, 885], [933, 867], [1044, 853], [1700, 852], [1760, 1340], [1000, 1340]], .6)
            kn = (L[..., 3] > 250) & ~t & (Xg < 1650) & (Yg > 860) & (cv2.erode((L[..., 3] > 250).astype(np.uint8), el(5)) > 0)
            zone = blur(cv2.dilate(t.astype(np.uint8), el(3)).astype(np.float32), 3)
            col = fill_cloth(E, bed > 0, kn, [(0, 60), (0, -60), (120, 40), (-120, -40), (0, 110), (0, -110), (250, 60), (-250, -60), (400, 100)])
            # the front face is darker than the top: the tone of the face from its own px, column by column
            zw = zone[..., None]
            L = np.dstack([L[..., :3] * (1 - zw) + col * zw, 255 * np.where(zone > 0, L[..., 3] / 255 * (1 - zone) + bed * zone, L[..., 3] / 255)])
        z = (Xg > 1656) & (Xg < 1664) & (Yg > 906) & (Yg < 930)
        L[..., :3] = np.where(z[..., None], np.roll(L[..., :3], -8, 1), L[..., :3])
        L[..., 3] = np.where(z, np.maximum(L[..., 3], 255 * np.clip(Yg - 906.5, 0, 1)), L[..., 3])
        put(MB1, s, L, S, 'the default throw is out of the sheet, its own cloth goes on under every blanket' if s[0] == 'o' else 'the same duvet; the dark line at the mattress corner is gone')


def curtains1():
    G = dict(
        o2=[[798, 18], [832, 28], [880, 42], [930, 52], [987, 66], [989, 150], [992, 300], [996, 500], [997, 600], [999, 800], [1000, 838], [851, 843], [851, 890], [786, 896], [788, 400], [792, 200]],
        o3=[[805, 8], [850, 22], [900, 42], [950, 60], [996, 72], [1000, 200], [1005, 350], [1008, 500], [1010, 600], [1014, 800], [1015, 838], [851, 843], [851, 890], [785, 896], [788, 600],
            [793, 400], [800, 150]])
    for k, P in G.items():
        s = k + '-curtains'
        L, S = old(cfg(MB1), s)
        prev(MB1, s)
        L, S = np.float32(L), np.float32(S)
        E = raw(MB1, s)
        a = refine(E, P, band=5, smooth=1.4)
        a = np.where((Yg > 575) & (Xg > 880) | (Yg > 820), poly(P, .8), a)
        # what stood in front of it (the lamp, the vase, the dish) is not a hole: the folds hang straight, so the cloth goes on down its own columns
        C = E.copy()
        yv = 594
        er = np.interp(np.arange(H), [66, 300, 600, 838], [987, 992, 997, 1000] if k == 'o2' else [996, 1004, 1010, 1015])
        sy = np.where(Yg > yv, 2 * yv - Yg, Yg).astype(np.float32)
        sx = (Xg - (er[:, None] - np.interp(sy[:, 0], np.arange(H), er)[:, None]) * np.clip((Xg - 900) / 100, 0, 1)).astype(np.float32)
        mir = cv2.remap(C, sx, sy, cv2.INTER_LINEAR)
        f = (np.clip((Xg - 900) / 8, 0, 1) * np.clip((Yg - yv) / 4, 0, 1))[..., None]
        C = C * (1 - f) + mir * f
        R = rgba(C, a)
        lft = np.dstack([L[..., :3], np.where(Xg < 740, L[..., 3], 0)])
        out = np.where((Xg < 740)[..., None], lft, edgefill(R, 1, 1.2))
        ed = np.interp(Yg[:, 0], [66, 300, 600, 838], [987, 992, 997, 1000] if k == 'o2' else [996, 1004, 1010, 1015])[:, None]
        sh = np.clip(blur(np.roll(a, 26, 1), 15, 20), 0, 1) * .42 * np.clip((Xg - ed) / 5 + 1, 0, 1) * np.clip((Yg - 60) / 60, 0, 1) * np.clip((842 - Yg) / 6, 0, 1)
        S1 = np.where(Xg < 740, S, 255 * (1 - sh))
        put(MB1, s, out, S1, 'the right panel cut again: whole cloth behind the lamp and the vase, one smooth shade on the wall')


def bottle1():
    s = 'o2-nightstand-vase'
    L, S = prev(MB1, s)
    P = [[961, 700], [969, 700], [969, 742], [973, 755], [981, 765], [988, 780], [992, 800], [993, 825], [992, 832], [985, 836], [945, 836], [938, 834], [937, 830], [937, 810], [939, 790], [943, 775],
         [950, 762], [958, 750], [961, 740]]
    E = raw(MB1, s)
    a = np.maximum(poly(P, .5, .3), 0)
    w = np.clip(blur(np.roll(a, (4, 50), (0, 1)), 10), 0, 1) * .26 * np.clip((Xg - 1000) / 8, 0, 1) * np.clip((834 - Yg) / 4, 0, 1)
    S = ED.contact_shadow(np.clip(rgba(E, a), 0, 255).astype(np.uint8), np.clip(255 * (1 - w), 0, 255).astype(np.uint8), .4, .2, 7)
    put(MB1, s, rgba(E, a), S, 'cut again whole: with the other curtains its foot was see-through')


ITEMS = dict(bottle1=bottle1, cup=cup, towel=towel, vases0=vases0, woodvase=woodvase, pillows=pillows, curtains1=curtains1)
if __name__ == '__main__':
    for x in sys.argv[1:] or ITEMS:
        ITEMS[x]()
