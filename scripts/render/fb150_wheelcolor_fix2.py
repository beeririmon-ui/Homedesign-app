"""fb150_wheelcolor_fix2.py [n ...] [write] ($0, code only): the 15 CJ wheel recolours that failed in docs/qa/wheel-color-2026-12-29.json, once more.
The target is the Lab of the SKU photo (measured by QA). The dye goes only where the layer differs from the scene under it, inside a hand outline of the cloth: so every fringe
is dyed and the floor, the wall and the bed posts between them are not. New files get -v2; nothing is written over."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SC = os.environ['HD_SCRATCH']                    # its parent holds wc/wheels.json
os.environ['HD_SCRATCH'] = os.path.dirname(SC)
sys.path[:0] = [HERE, HERE + '/wheel_color_2026_12_29']
import cv2  # noqa: E402
import numpy as np  # noqa: E402
import run as RN  # noqa: E402
import fb148_edge as ED  # noqa: E402

lab = lambda i: cv2.cvtColor(np.float32(i) / 255, cv2.COLOR_BGR2LAB)  # noqa: E731
bgr = lambda q: np.clip(cv2.cvtColor(np.float32(q), cv2.COLOR_LAB2BGR) * 255, 0, 255)  # noqa: E731
blur = lambda a, s: cv2.GaussianBlur(np.float32(a), (0, 0), s)  # noqa: E731
el = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))  # noqa: E731
Q = [[(768, 470), (775, 450), (835, 385), (880, 348), (910, 346), (930, 360), (1040, 358), (1080, 380), (1105, 440), (1132, 518), (1100, 524), (1075, 542), (1018, 542), (1015, 495), (985, 475), (955, 440), (900, 462), (830, 478), (785, 470)]]
T3 = [[(755, 698), (800, 688), (890, 672), (960, 683), (1030, 688), (1128, 692), (1129, 740), (1112, 800), (1082, 888), (1060, 888), (1030, 864), (960, 826), (920, 786), (860, 762), (800, 746), (755, 726)]]
# row: (target L a b in this room, contrast, outlines read off the contact sheet)
D = {1: ((80, .2, 8.5), .8, [[(756, 188), (757, 120), (775, 60), (800, 28), (850, 14), (960, 12), (1066, 18), (1062, 36), (1010, 64), (985, 78), (980, 130), (962, 208), (940, 209), (870, 187), (780, 194)], [(1068, 46), (1095, 38), (1131, 40), (1130, 60), (1070, 62)]]),
     2: ((75, -.8, 17), .95, [[(1511, 162), (1513, 100), (1530, 58), (1590, 28), (1640, 26), (1792, 36), (1792, 52), (1745, 74), (1732, 110), (1714, 207), (1700, 214), (1652, 207), (1648, 110), (1630, 83), (1614, 110), (1547, 102), (1537, 162)], [(1780, 77), (1800, 53), (1850, 48), (1882, 56), (1880, 77)]]),
     3: ((69, 2.2, 12), .9, [[(0, 378), (15, 350), (90, 345), (180, 345), (195, 357), (235, 361), (300, 391), (308, 405), (301, 470), (291, 560), (323, 640), (300, 646), (230, 621), (159, 591), (167, 571), (110, 554), (73, 556), (72, 470), (20, 420), (0, 407)]]),
     4: ((47, 4.4, 14), 1, Q), 5: ((27, -6, 14), .95, Q),
     6: ((54, 8, 45), .95, [[(6, 768), (20, 756), (90, 718), (150, 679), (170, 684), (200, 694), (225, 690), (240, 685), (300, 686), (347, 713), (362, 780), (377, 840), (362, 852), (300, 884), (266, 884), (248, 822), (233, 802), (228, 767), (130, 767), (13, 796)]]),
     7: ((44, 4.4, 14), .85, T3), 8: ((25, -6, 13.5), .95, T3),
     9: ((47, 8.5, 42), .95, [[(2, 1030), (80, 1020), (140, 1013), (200, 1004), (240, 1010), (342, 1016), (347, 1050), (327, 1100), (297, 1186), (228, 1186), (188, 1154), (108, 1086), (58, 1064), (2, 1038)]]),
     10: ((27, -6, 14), .95, [[(755, 1162), (763, 1080), (788, 1023), (850, 1006), (960, 1003), (1132, 1020), (1080, 1052), (1029, 1052), (1027, 1209), (1000, 1203), (900, 1173), (758, 1168)]]),
     11: ((68, -.6, 17), .95, [[(1528, 1118), (1533, 1040), (1550, 1030), (1650, 1028), (1677, 1045), (1667, 1077), (1600, 1072), (1592, 1120)],
                               [(1678, 1060), (1700, 1038), (1790, 1006), (1857, 1010), (1817, 1027), (1762, 1050), (1752, 1080), (1755, 1174), (1748, 1180), (1681, 1147)], [(1755, 1050), (1870, 1018), (1873, 1072), (1765, 1107)]]),
     12: ((27, -6, 14), .95, [[(12, 1345), (60, 1334), (150, 1336), (177, 1345), (167, 1370), (160, 1400), (152, 1480), (148, 1566), (102, 1574), (107, 1600), (92, 1648), (70, 1642), (45, 1584), (12, 1574)]]),
     13: ((72, -.6, 17), .95, [[(830, 1340), (850, 1334), (968, 1336), (987, 1400), (999, 1582), (920, 1590), (916, 1617), (834, 1642), (833, 1500), (828, 1420)]]),
     14: ((37, -7, 6.5), .85, [[(1580, 1345), (1610, 1335), (1720, 1338), (1730, 1400), (1740, 1580), (1660, 1590), (1656, 1607), (1580, 1637), (1570, 1600), (1578, 1480)], [(1543, 1450), (1580, 1400), (1584, 1560), (1560, 1580), (1540, 1560)]])}
ROWS = json.load(open(f'{SC}/wcrows.json'))
GREEN = 'CJZW264585024XC'


def one(n):
    r, s = ROWS[n], ROWS[n]['_src']
    fr = s['frame']
    m, base, rows, its, lg = RN.frame(fr)
    i = [q['slot'] for q in rows].index(s['slot'])
    L = cv2.imread(f"{REPO}/{s['source_layer']}", -1).astype(np.float32)
    S = its[i][1]
    w = m['wheels'].get(s['slot'])
    for x in (w['sets'].values() if w else []):
        if x['layer'].split('/')[-1] == s['source_layer'].split('/')[-1]:
            S = RN.WC.read(x['shadow'])
    old = cv2.imread(f"{REPO}/{r['layer']}", -1).astype(np.float32)
    H, WD = L.shape[:2]
    ys, xs = np.nonzero(L[..., 3] > 20)
    b = [xs.min(), ys.min(), xs.max() + 1, ys.max() + 1]
    if n == 0:                                   # the colour passed in B1: only the gnawed far edge is made straight
        N = old.copy()
        a = N[..., 3]
        m_ = (a > 127).astype(np.uint8)
        top = np.where(m_.any(0), m_.argmax(0), -1).astype(np.float64)
        gx = np.nonzero(top >= 0)[0]
        px, py = gx, top[gx]
        apex = px[np.argmin(blur(py[None], 6)[0])]
        Y = np.arange(H)[:, None]
        line = np.full(WD, -1.)
        for sel in (px <= apex, px > apex):
            X_, Y_ = px[sel], py[sel]
            if len(X_) < 40:
                continue
            c = np.polyfit(X_, Y_, 2)
            for _ in range(8):                       # the line lies on the outer points: bites pull it less
                d = Y_ - np.polyval(c, X_)
                c = np.polyfit(X_, Y_, 2, w=np.where(d > 1, .15, 1.) * np.where(np.abs(d) > 12, .05, 1))
            line[X_] = np.polyval(c, X_)
        up = np.clip(Y - line[None] + .5, 0, 1)
        band = (line[None] >= 0) & (Y < line[None] + 26)
        a2 = np.where(band, np.maximum(up, 0) * 255 * (Y > line[None] - 2), a)
        a2 = np.where(line[None] >= 0, np.where(Y < line[None] - 1, 0, a2), a)
        core = (cv2.erode((a > 250).astype(np.uint8), el(4)) > 0).astype(np.float32)
        nn = dd = 0
        for sg, q in ((3, 1), (9, 1e-3), (25, 1e-6)):
            nn, dd = nn + q * blur(N[..., :3] * core[..., None], sg), dd + q * blur(core, sg)
        f = nn / np.maximum(dd, 1e-9)[..., None] + (blur(np.random.default_rng(3).normal(size=(H, WD)), .8) * 9)[..., None]
        N = np.dstack([np.where(((core == 0) & band)[..., None], f, N[..., :3]), a2])
        return r, s, rows, i, L, S, old, N, 'the far edge of the mat is straight and whole; the colour is the one that passed in B1'
    t, k, polys = D[n]
    kk = min(500 / (b[2] - b[0]), 420 / (b[3] - b[1])) * .75
    c_ = n - 1 if n in (5, 8) else n                       # 5 and 8 share the outline read on 4 and 7
    col, row = (c_ * 2 % 6), c_ * 2 // 6
    P = np.zeros((H, WD), np.uint8)
    for p in polys:
        cv2.fillPoly(P, [np.int32([[b[0] + (x - col * 378) / kk, b[1] + (y - row * 330 - 13.5) / kk] for x, y in p])], 1)
    U = RN.WC.compose(base, its[:i] + [(np.zeros_like(its[i][0]), S)])
    ql, qu, qo = lab(blur(L[..., :3], .5)), lab(blur(U, .5)), lab(old[..., :3])
    a = L[..., 3] / 255
    d = np.sqrt((((ql - qu) * [.8, 1, 1]) ** 2).sum(2))
    w0 = np.clip(np.abs(lab(old[..., :3]) - lab(L[..., :3])).max(2) / 5, 0, 1) * (a > 0)       # where the first dye went
    w0 = np.maximum(w0, cv2.morphologyEx(w0, cv2.MORPH_CLOSE, el(2)))
    body = cv2.morphologyEx((w0 > .5).astype(np.uint8), cv2.MORPH_OPEN, el(9))
    core = (cv2.erode(body, el(4)) > 0) & (a > .98)
    q = lab(L[..., :3])
    med = np.median(ql[core], 0)
    # what the first dye missed: px beside it in the colour of the source cloth, unlike the scene under it
    add = (P > 0) & (a > .3) & (w0 < .6) & (np.abs(ql[..., 1] - med[1]) < 5) & (np.abs(ql[..., 2] - med[2]) < 8) & (ql[..., 0] < med[0] + 26) & (d > 7) & (cv2.dilate((w0 > .5).astype(np.uint8), el(12 if n != 14 else 40)) > 0)
    # what it should not have touched: px that are the scene itself (floor between fringes, posts, wall)
    same = np.clip((d - 4) / 5, 0, 1)
    c, lb, st, _ = cv2.connectedComponentsWithStats(((same < .5) & (body > 0)).astype(np.uint8))
    for z in range(1, c):
        if st[z, 4] < (900 if n in (4, 5, 6, 7, 8, 9, 10, 12) else 60):
            same[lb == z] = 1
    if n in (10, 12, 13, 14):
        same = np.maximum(same, body)
    w_ = np.clip(np.maximum(w0 * same * np.clip(blur(cv2.dilate(P, el(3)), 1), 0, 1), blur(add, .6)), 0, 1)
    # lightness: the relief of the first dye, which was right; for the new px the same curve from the source
    B_ = np.clip(q[..., 0], 0, 99).astype(int)
    cur = np.full(100, np.nan)
    for v in range(100):
        t_ = core & (B_ == v)
        if t_.sum() > 30:
            cur[v] = np.median(qo[..., 0][t_])
    ok = np.nonzero(~np.isnan(cur))[0]
    cur = np.interp(np.arange(100), ok, cur[ok])
    l1 = np.where(w0 > .7, qo[..., 0], cur[B_])
    lm = np.median(l1[core])
    l2 = np.clip(t[0] * (np.maximum(l1, 1) / lm) ** k, 1, 97)
    f = np.clip(l2 / t[0], .2, 1.25) ** .6 * np.clip((100 - l2) / (100 - t[0]), .3, 1) ** .4
    C = bgr(np.dstack([l2, t[1] * f, t[2] * f]))
    M = (w0 > .5).astype(np.uint8)
    N = np.dstack([L[..., :3] * (1 - w_[..., None]) + C * w_[..., None], L[..., 3]])
    note = 'dyed again to the SKU photo, only where there is cloth: every fringe is in the colour, nothing beside it is'
    if n == 3:                                     # the dark outline and the scraps round the throw go
        m2 = cv2.morphologyEx(cv2.erode((P > 0).astype(np.uint8) & M, el(2)), cv2.MORPH_OPEN, el(4)).astype(np.float32)
        aa = np.minimum(a, np.clip((blur(m2, 1.6) - .5) * 2.2 + .5, 0, 1))
        co = cv2.erode((aa > .98).astype(np.uint8), el(2)).astype(np.float32)
        g = (blur(N[..., :3] * co[..., None], 1.5) + 1e-3 * blur(N[..., :3] * co[..., None], 6)) / np.maximum(blur(co, 1.5) + 1e-3 * blur(co, 6), 1e-7)[..., None]
        N = np.dstack([np.where((co == 0)[..., None], g, N[..., :3]), aa * 255])
        S = np.clip(255 * (1 - .34 * blur(cv2.warpAffine(np.float32(aa), np.float32([[1, 0, 6], [0, 1, 6]]), (WD, H)), 6)) * (1 - .2 * blur(aa, 2)), 0, 255).astype(np.uint8)
        note = 'no dark outline and no scraps of the room round the throw; khaki of the SKU photo; one soft shade'
    return r, s, rows, i, L, S, old, N, note


if __name__ == '__main__':
    GO = 'write' in sys.argv
    T, res = [], []
    for n in [int(x) for x in sys.argv[1:] if x.isdigit()] or range(len(ROWS)):
        r, s, rows, i, L, S, old, N, note = one(n)
        N = np.clip(N + .5, 0, 255).astype(np.uint8)
        N[N[..., 3] == 0] = 0
        fr = s['frame']
        full = (0, 0, N.shape[1], N.shape[0])
        A, B = RN.scene(fr, i, (N, S), full), RN.scene(fr, i, (old.astype(np.uint8), S), full)
        S0 = RN.scene(fr, i, (L.astype(np.uint8), RN.frame(fr)[3][i][1]), full)
        ys, xs = np.nonzero(L[..., 3] > 20)
        p = 30
        x0, y0, x1, y1 = max(xs.min() - p, 0), max(ys.min() - p, 0), min(xs.max() + p, N.shape[1]), min(ys.max() + p, N.shape[0])
        for im in (B, A):
            c = im[y0:y1, x0:x1]
            k = min(900 / c.shape[1], 620 / c.shape[0])
            c = cv2.resize(c, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
            o = np.zeros((640, 904, 3), np.uint8)
            o[16:16 + c.shape[0], :c.shape[1]] = c
            cv2.putText(o, f'{n} {fr} {r["option"]["color"]}', (3, 12), 0, .42, (255, 255, 255), 1)
            T.append(o)
        g = ED.gates(s['slot'], N, S)
        q = lab(N[..., :3])[(np.abs(N[..., :3].astype(int) - L[..., :3]).max(2) > 3) & (N[..., 3] > 250)]
        md = np.median(q, 0).round(1).tolist()
        out = int(((A != S0).any(2) & ~((L[..., 3] > 0) | (N[..., 3] > 0) | (S < 255) | (RN.frame(fr)[3][i][1] < 255))).sum()) if S.ndim == 2 else None
        print(n, fr, r['option'], 'median', md, 'sku', r['colour']['sku_photo_lab'], 'gate', g['ok'], 'rnd2', out, flush=True)
        name = r['layer'][:-4] + '-v2.png'
        sh = None
        if n == 3:
            sh = name.replace('/layers/', '/shadows/')
        if GO:
            for f, im in ((name, N), (sh, S)):
                if f:
                    if os.path.exists(f'{REPO}/{f}') and not np.array_equal(cv2.imread(f'{REPO}/{f}', -1), im):
                        raise SystemExit('exists: ' + f)
                    os.makedirs(os.path.dirname(f'{REPO}/{f}'), exist_ok=True)
                    cv2.imwrite(f'{REPO}/{f}', im, [cv2.IMWRITE_PNG_COMPRESSION, 9])
        res.append(dict(n=n, frame=fr, slot=s['slot'], card_id=s['card_id'], colour='forest green' if r['sku'] == GREEN else r['option']['color'], colour_label_was=r['option']['color'] if r['sku'] == GREEN else None, sku=r['sku'], layer=name, shadow=sh,
                        replaces_failed=r['layer'], source_layer=s['source_layer'], what_was_wrong=r['reason'], what_changed=note, median_lab=md, sku_photo_lab=r['colour']['sku_photo_lab'], sku_photo_lit_lab=r['colour']['sku_photo_lit_lab'],
                        edge_gate_ok=g['ok'], rnd2_outside_px=out, on_site_allowed=False, waits_on='qa-agent'))
    for h in range(0, len(T), 8):
        t = T[h:h + 8]
        while len(t) % 4:
            t.append(np.zeros_like(t[0]))
        cv2.imwrite(f'{SC}/v/wc-{h // 8}.jpg', np.vstack([np.hstack(t[j:j + 4]) for j in range(0, len(t), 4)]), [cv2.IMWRITE_JPEG_QUALITY, 90])
    json.dump(res, open(f'{SC}/wcres.json', 'w'), indent=1, ensure_ascii=False)
