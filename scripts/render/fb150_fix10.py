"""fb150_fix10.py <item> [...] ($0, code only): the fixes of QA round 10 (docs/qa/fb150-round10-2026-12-29.*), on the work state of fb148_run.py.

Every item starts from the raw return (reg.png) with a hand silhouette, or from the layer that QA saw (kept as layer.r9.png / shadow.r9.png), so a
rerun gives the same file. HD_SCRATCH/fb148/<frame> holds the state; publish with fb150_fix10_publish.py."""
import json
import os
import shutil
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_cut as FC  # noqa: E402
import fb148_edge as ED  # noqa: E402
import fb148_run as F  # noqa: E402
import wheel_fb128 as W  # noqa: E402

H, WD = 1530, 2720
Yg, Xg = np.mgrid[0:H, 0:WD].astype(np.float32)
B1, B2, MB0, MB1, MC2 = 'japandi-bath-B1', 'japandi-bath-B2', 'japandi-master-MB0', 'japandi-master-MB1', 'modern-country-bath-B2'
blur = lambda a, s, sy=None: cv2.GaussianBlur(a, (0, 0), sigmaX=s, sigmaY=sy or s)  # noqa: E731
lab = lambda i: cv2.cvtColor(i.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)  # noqa: E731
bgr = lambda q: np.clip(cv2.cvtColor(q.astype(np.float32), cv2.COLOR_LAB2BGR) * 255, 0, 255)  # noqa: E731
el = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))  # noqa: E731


def cfg(n):
    return FC.load(n, None)


def old(c, s):
    """the layer and the shadow QA saw in round 10 (kept once, never written again)"""
    d = W.sdir(c, s)
    for k in ('layer', 'shadow', 'light'):
        p, q = os.path.join(d, k + '.png'), os.path.join(d, k + '.r9.png')
        if os.path.exists(p) and not os.path.exists(q):
            shutil.copy(p, q)
    return cv2.imread(d + '/layer.r9.png', -1), cv2.imread(d + '/shadow.r9.png', -1)


def recut(n, s, **o):
    """fb148_cut with other options, from the raw return"""
    c = cfg(n)
    old(c, s)
    o.setdefault('auto_box', None)
    if 'poly' in o:
        o.setdefault('box', None)
    FC.cut(FC.load(n, s, o), s)
    return W.lay(cfg(n), s)


def put(n, s, L, S, note, light=None):
    c = cfg(n)
    old(c, s)
    d = W.sdir(c, s)
    L = np.clip(np.asarray(L, np.float32) + .5, 0, 255).astype(np.uint8)
    S = np.clip(np.asarray(S, np.float32) + .5, 0, 255).astype(np.uint8)
    L[L[..., 3] == 0] = 0
    cv2.imwrite(d + '/layer.png', L)
    cv2.imwrite(d + '/shadow.png', S)
    if light is not None:
        cv2.imwrite(d + '/light.png', light)
    ys, xs = np.nonzero(L[..., 3] > 127)
    g = ED.gates(c['steps'][s]['slot'], L, S)
    j = dict(alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int((S < 255).sum()),
             bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], by='fb150_fix10.py', fix=note, edge_gates=g)
    json.dump(j, open(d + '/cut.json', 'w'), indent=1)
    print(n, s, j['bbox_px'], 'gates', g['ok'], '' if g['ok'] else g)


def poly(pts, soft=.7, smooth=0):
    """a hand polygon (frame px, or a list of them) as a soft 0-1 mask"""
    P = pts if isinstance(pts[0][0], (list, tuple)) else [pts]
    o = np.zeros((H, WD), np.float32)
    for p in P:
        p = np.float32(p)
        x0, y0 = np.floor(p.min(0)).astype(int) - 12
        x1, y1 = np.ceil(p.max(0)).astype(int) + 12
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, WD), min(y1, H)
        m = np.zeros(((y1 - y0) * 4, (x1 - x0) * 4), np.uint8)
        cv2.fillPoly(m, [np.round((p - [x0, y0]) * 4 * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        m = m.astype(np.float32) / 255
        if smooth:
            m = np.clip((blur(m, smooth * 4) - .5) * 3 + .5, 0, 1)
        if soft:
            m = blur(m, soft * 4)
        o[y0:y1, x0:x1] = np.maximum(o[y0:y1, x0:x1], cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA))
    return o


def tight(L, r=1):
    """the edge of the cut drawn in by r px, so no rim of the old background is left on a small piece"""
    L = np.float32(L)
    a = L[..., 3]
    e = cv2.erode(a, el(r) if r > 1 else np.ones((3, 3), np.uint8))
    e = np.where(a < 250, e, np.minimum(a, e * .5 + a * .5 if r == 1 else e))
    return np.dstack([L[..., :3], blur(e, .55)])


def tuck(S, a, r=5):
    """the shadow goes on under the edge of the piece: no light line between the two"""
    S = np.float32(S)
    near = blur(cv2.dilate((a > .3).astype(np.float32), el(r)), 1.5)
    return S * (1 - near) + blur(cv2.erode(S, el(r)), 2) * near


def rgba(col, a):
    return np.dstack([col, np.clip(a, 0, 1) * 255]).astype(np.float32)


def over(A, B):
    """B over A, straight alpha float"""
    A, B = np.float32(A), np.float32(B)
    a, b = A[..., 3:] / 255, B[..., 3:] / 255
    o = b + a * (1 - b)
    return np.dstack([(B[..., :3] * b + A[..., :3] * a * (1 - b)) / np.maximum(o, 1e-4), o * 255])


def warp(L, M):
    pm = np.float32(L).copy()
    pm[..., :3] *= pm[..., 3:] / 255
    pm = cv2.warpAffine(pm, np.float32(M), (WD, H), flags=cv2.INTER_AREA if abs(M[0][0]) < 1 else cv2.INTER_CUBIC)
    a = np.clip(pm[..., 3:], 0, 255)
    return np.dstack([np.clip(pm[..., :3] / np.maximum(a, 1) * 255, 0, 255), a])


def scaled(L, S, k, about, move=(0, 0)):
    M = [[k, 0, about[0] * (1 - k) + move[0]], [0, k, about[1] * (1 - k) + move[1]]]
    return warp(L, M), cv2.warpAffine(np.float32(S), np.float32(M), (WD, H), flags=cv2.INTER_LINEAR, borderValue=255)


def extend(E, seam, x1, y0, y1, dxs, slope, strip=14):
    """a woven cloth goes on past the seam (hidden behind a curtain in the edit): its own weave from dx px to the left, the row offset fitted per band"""
    o = np.float32(E).copy()
    e = np.float32(E)
    best = None
    for dx in dxs:
        c, dys = 0, []
        for y in range(y0 + 20, y1 - 14, 24):
            xs = int(seam(y))
            t = e[y - 12:y + 12, xs - strip:xs]
            v = [(np.abs(t - e[y - 12 - d:y + 12 - d, xs - strip - dx:xs - dx]).mean(), d) for d in range(int(round(slope(y) * dx)) - 5, int(round(slope(y) * dx)) + 6)]
            c += min(v)[0]
            dys.append((y, min(v)[1]))
        if best is None or c < best[0]:
            best = (c, dx, dys)
    _, dx, dys = best
    f = np.polyfit(*np.float32(dys).T, 1)
    dy = np.clip(np.polyval(f, Yg[:, 0]), *(lambda v: (min(v) - 1, max(v) + 1))([q[1] for q in dys]))
    src = cv2.remap(e, Xg - dx, Yg - dy[:, None].astype(np.float32), cv2.INTER_CUBIC)
    xs = np.array([seam(y) for y in range(H)], np.float32)[:, None]
    ref = np.zeros((H, 3), np.float32)
    ref2 = np.zeros((H, 3), np.float32)
    for y in range(y0, y1):
        x = int(xs[y, 0])
        ref[y], ref2[y] = e[y, x - 26:x - 1].mean(0), src[y, x - 26:x - 1].mean(0)
    g = blur(ref, .1, 40) / np.maximum(blur(ref2, .1, 40), 1)
    w = np.clip((Xg - xs + 4) / 5, 0, 1)[..., None]
    w[:y0], w[y1:], w[:, x1:] = 0, 0, 0
    print('   extend dx', dx, 'dy', [round(float(dy[y]), 1) for y in (y0, (y0 + y1) // 2, y1)])
    return o * (1 - w) + src * np.clip(g, .7, 1.4)[:, None] * w


def reorder(n, s, before):
    p = os.path.join(F.scr(), 'fb148', n, 'cfg.json')
    c = json.load(open(p))
    k = [q for q in c['steps'] if q != s]
    k.insert(k.index(before), s)
    c['steps'] = {q: c['steps'][q] for q in k}
    json.dump(c, open(p, 'w'), indent=1, ensure_ascii=False)


# ------------------------------------------------------------------ japandi bath B1
TOWEL = dict(
    d=[[1707, 1044], [1712, 1040], [1760, 1037], [1800, 1033], [1828, 1031], [1840, 1032], [1855, 1040], [1882, 1047], [1896, 1052], [1909, 1062], [1916, 1070], [1921, 1082], [1924, 1100],
       [1926, 1130], [1927, 1200], [1928, 1245], [1931, 1266], [1929, 1270], [1890, 1281], [1860, 1288], [1830, 1292], [1824, 1291], [1820, 1284], [1790, 1286], [1762, 1285], [1742, 1280],
       [1741, 1276], [1752, 1220], [1758, 1170], [1764, 1125], [1766, 1108], [1764, 1090], [1757, 1078], [1735, 1065], [1712, 1053], [1707, 1049]],
    o2=[[1705, 1050], [1712, 1046], [1770, 1045], [1830, 1041], [1845, 1036], [1855, 1034], [1860, 1039], [1870, 1046], [1884, 1050], [1900, 1056], [1911, 1064], [1919, 1074], [1923, 1086],
        [1925, 1110], [1925, 1200], [1925, 1235], [1928, 1255], [1925, 1258], [1870, 1263], [1830, 1270], [1790, 1276], [1768, 1277], [1764, 1272], [1764, 1200], [1762, 1130], [1760, 1096],
        [1756, 1089], [1740, 1077], [1715, 1060], [1706, 1055]])


def b1_towels():
    """the towels go UNDER the shower curtain, whole; the sheer default curtain lets 22% of them through; the short curtains hang in front of them"""
    c = cfg(B1)
    c['steps'] = {k: v for k, v in c['steps'].items() if v['slot'] != 'bath-towels'}
    P = W.under_of(c, 'd-shower-curtain').astype(np.float32)
    reorder(B1, 'd-bath-towels', 'd-shower-curtain')
    for s, k in (('d-bath-towels', 'd'), ('o2-bath-towels', 'o2')):
        L, S = recut(B1, s, poly=TOWEL[k], under_up=False, unshade=False, smooth=1.2)
        E = FC.edit_full(cfg(B1), s)[0]
        sm = lambda y: np.interp(y, [1040, 1130, 1200, 1300], [1880, 1879, 1875, 1872])  # noqa: E731
        sl = (lambda y: np.interp(y, [1050, 1100, 1280], [.02, -.02, -.2])) if k == 'd' else (lambda y: np.interp(y, [1050, 1100, 1260], [0, -.02, -.12]))
        for i in (0, 1):                 # in two steps: the panel is not wide enough for one
            E = extend(E, lambda y: sm(y) + 29 * i, 1940, 1040, 1296, range(33, 41), sl)
        m = L[..., 3:].astype(np.float32)
        w = np.clip((Xg - 1866) / 6, 0, 1)[..., None] * (m > 0)
        L = np.dstack([L[..., :3] * (1 - w) + E * w, m])
        a = L[..., 3] / 255
        dr = np.clip(blur(cv2.warpAffine(a, np.float32([[1, 0, 3], [0, 1, 11]]), (WD, H)), 8), 0, 1) * .42
        r = np.clip((Xg - 1850) / 20, 0, 1)
        S = S * (1 - r) + 255 * (1 - dr) * r
        S[(Xg > 1990)] = 255
        put(B1, s, L, S, 'cut again from the raw return with a hand silhouette; the part behind the curtain goes on in its own weave; the towel now lies under the curtain')
    L, S = old(c, 'd-shower-curtain')
    L = np.float32(L)
    z = blur(((Xg > 1840) & (Xg < 1946) & (Yg > 1026) & (Yg < 1306)).astype(np.float32), 5) * (Xg > 1840) * .22
    a = 1 - z[..., None]
    K = (L[..., :3] - (1 - a) * P) / a
    b = (L[..., 3:] > 254)
    L = np.dstack([np.where(b, np.clip(K, 0, 255), L[..., :3]), np.where(b, 255 * a, L[..., 3:])])
    S = S.astype(np.float32)
    S[(Xg < 1880) & (Yg < 1330)] = 255
    put(B1, 'd-shower-curtain', L, S, 'the same cut; 22% sheer where a towel hangs behind it, its look over the bare tub unchanged')


CURT = dict(
    o2=[[1841, 69], [1896, 54], [1899, 55], [1900, 73], [1938, 60], [1942, 62], [1943, 86], [1999, 72], [2004, 72], [2006, 97], [2060, 83], [2066, 83], [2067, 107], [2122, 92], [2127, 92],
        [2128, 115], [2178, 104], [2183, 104], [2185, 180], [2187, 260], [2189, 420], [2192, 580], [2194.5, 740], [2195, 1060], [2194, 1174], [2190, 1178], [2178, 1179], [2137, 1176],
        [2136, 1192], [2125, 1194], [2100, 1191], [2067, 1185], [2066, 1197], [2055, 1200], [2030, 1196], [2003, 1190], [2002, 1206], [1990, 1209], [1975, 1206], [1955, 1199], [1954, 1215],
        [1940, 1217.5], [1920, 1214], [1900, 1210], [1888, 1211], [1878, 1217], [1868, 1221.5], [1855, 1221], [1835, 1215], [1820, 1206], [1815, 1200], [1817, 1140], [1822, 980], [1826.5, 820],
        [1830, 660], [1833.5, 500], [1837, 340], [1840, 180]],
    o3=[[1880, 72], [1935, 60], [1944, 60], [1948, 64], [1948, 82], [1992, 65], [1998, 68], [1999, 90], [2037, 75], [2043, 76], [2044, 98], [2088, 85], [2094, 86], [2095, 103], [2133, 93],
        [2139, 93], [2141, 111], [2178, 104], [2184, 105], [2185, 180], [2187, 260], [2190, 420], [2192, 580], [2194.5, 740], [2194.5, 980], [2192, 1153], [2180, 1155], [2150, 1153],
        [2149, 1166], [2138, 1169], [2120, 1165], [2101, 1158], [2099, 1172], [2092, 1175], [2075, 1171], [2046, 1163], [2044, 1176], [2035, 1180], [2007, 1172], [2005, 1184], [1990, 1188],
        [1975, 1185], [1960, 1180], [1944, 1177], [1934, 1179], [1929, 1184], [1928, 1191], [1915, 1195], [1900, 1194], [1870, 1189], [1870, 1100], [1872, 960], [1874, 820], [1876.5, 660],
        [1877, 500], [1878, 340], [1880, 180]])


def b1_curtains():
    """the short curtains again from the raw returns, now in front of the towels"""
    for k in ('o2', 'o3'):
        s = k + '-shower-curtain'
        L, S = recut(B1, s, poly=[[[int(round(x)), int(round(y))] for x, y in CURT[k]]], under_up=False, unshade=False)
        L = np.float32(L)
        wide = cv2.dilate(L[..., 3], el(1))
        L[..., 3] = np.minimum(wide, poly(CURT[k], .5) * 255)
        E = np.float32(FC.edit_full(cfg(B1), s)[0])
        L[..., :3] = np.where(L[..., 3:] > 0, np.where(L[..., :3].sum(2, keepdims=True) > 0, L[..., :3], E), 0)
        keep = ((Xg > 2170) & (Yg < 1170)) | (Yg < 125)
        S = np.where(blur(keep.astype(np.float32), 6) > .5, S, 255).astype(np.float32)
        S = 255 - (255 - S) * np.clip((1180 - Yg) / 60, 0, 1)
        put(B1, s, L, S, 'cut again from the raw return with a hand silhouette, in front of the towels (z order changed)')


def b1_stand():
    c = cfg(B1)
    L, S = old(c, 'd-toilet-paper-stand')
    L, S = np.float32(L), np.float32(S)
    E = np.float32(FC.edit_full(c, 'd-toilet-paper-stand')[0])
    pm = L.copy()
    pm[..., :3] *= pm[..., 3:] / 255
    rows = np.arange(1185, 1330)
    cx = [(L[y, 985:1020, 3] * np.arange(985, 1020)).sum() / L[y, 985:1020, 3].sum() for y in rows]
    f = np.polyfit(rows, cx, 1)
    f = [min(max(f[0], 0), .02), 0]
    f[1] = np.mean(cx) - f[0] * rows.mean()
    prof = np.median(np.stack([np.stack([np.interp(np.arange(-14, 14.01, .5) + f[0] * y + f[1], np.arange(980, 1026), pm[y, 980:1026, k]) for k in range(4)], 1) for y in rows]), 0)
    out = L.copy()
    out[:1175] = 0
    keep = L.copy()
    d = (Xg - (f[0] * Yg + f[1]))
    post = np.dstack([np.interp(d, np.arange(-14, 14.01, .5), prof[:, k]) for k in range(4)]).astype(np.float32)
    post[..., :3] = post[..., :3]
    post[(Yg < 1052) | (Yg > 1200) | (np.abs(d) > 13)] = 0
    post[..., :3] = post[..., :3] / np.maximum(post[..., 3:], 1) * 255
    g = np.clip((Yg - 1175) / 20, 0, 1)[..., None]
    out = np.where(Yg[..., None] < 1200, post * (1 - g) + keep * g, keep)
    # the arm: one straight tube on top of the post, its axis from the raw return
    A0, A1, r = np.array([995., 1053.5]), np.array([1096., 1045.]), 5.2
    u = (A1 - A0) / np.linalg.norm(A1 - A0)
    ln = np.linalg.norm(A1 - A0)
    t = (Xg - A0[0]) * u[0] + (Yg - A0[1]) * u[1]
    n = -(Xg - A0[0]) * u[1] + (Yg - A0[1]) * u[0]
    core = np.median(L[1200:1320, int(f[0] * 1260 + f[1]) - 2:int(f[0] * 1260 + f[1]) + 3, :3].reshape(-1, 3), 0)

    def tube(t0, t1, rr):
        bow = 1.6 * np.sqrt(np.clip(1 - (n / rr) ** 2, 0, 1))
        a = np.clip(rr + .5 - np.abs(n), 0, 1) * np.clip(t - t0 + bow + .5, 0, 1) * np.clip(t1 + bow - t + .5, 0, 1)
        sh = 20 * np.exp(-((n + 1.8) / 1.5) ** 2) + 6 * np.exp(-((n - 3.4) / 1.) ** 2) - 6 * np.clip(np.abs(n) - 3.6, 0, 2)
        return rgba(np.clip(core + sh[..., None], 4, 255), blur(a.astype(np.float32), .45))
    arm = over(tube(-4, ln, r), tube(ln, ln + 2.5, r + 1.4))
    pa = np.clip(6.1 + .5 - np.abs(d), 0, 1)
    psh = 13 * np.exp(-((d + 2.6) / 1.6) ** 2) - 5 * np.clip(np.abs(d) - 4, 0, 2)
    pa = blur(np.where((Yg > 1052) & (Yg < 1353), pa, 0).astype(np.float32), .45)
    wide = (np.abs(d) < 16) & (Yg > 1040) & (Yg < 1337)
    out[wide] = 0
    out = over(out, rgba(np.clip(core + psh[..., None], 4, 255), pa))
    # the roll of the return, smaller (11 cm across, 10 cm long), its core on the arm
    P = [[1019, 1073], [1094, 1066.5], [1104, 1069.5], [1112, 1079], [1116, 1092], [1117.5, 1116], [1115, 1121], [1113, 1133], [1108, 1141], [1102, 1144], [1031, 1153], [1023, 1150.5],
         [1014.5, 1138], [1009.5, 1120], [1009, 1096], [1012.5, 1081]]
    q = E.copy()
    hm = (poly([[1004, 1089], [1022, 1098], [1034, 1096], [1034, 1107], [1022, 1108], [1004, 1103]], 0) > 0).astype(np.uint8)
    hole = poly([[1018, 1108], [1020, 1100], [1024, 1096.5], [1028, 1098], [1031, 1105], [1032, 1114], [1030, 1124], [1026, 1128.5], [1021, 1124], [1018.5, 1116]], .5)[..., None]
    q = cv2.inpaint(np.clip(q, 0, 255).astype(np.uint8), hm, 6, cv2.INPAINT_TELEA).astype(np.float32)
    face = np.median(E[1112:1130, 1011:1016].reshape(-1, 3), 0)
    fm = blur(((Xg > 1008) & (Xg < 1022) & (Yg > 1086) & (Yg < 1110)).astype(np.float32), 1.5)[..., None]
    q = q * (1 - fm) + (face + (q - blur(q, 4)) * .3) * fm
    ht = np.float32([48, 56, 66]) + (Yg[..., None] - 1100) * 1.1
    q = q * (1 - hole) + np.clip(ht, 30, 110) * hole
    R = rgba(q, poly(P, .5, .6))
    sx, sy = .72, .88
    hx, hy = 1010 + (1025 - 1009) * sx, None
    hy = 1053.5 + (hx - 995) * (1045 - 1053.5) / (1096 - 995)
    M = [[sx, 0, 1010 - 1009 * sx], [0, sy, hy + 1.5 - 1103.5 * sy]]
    R = warp(np.dstack([blur(R[..., :3], .4), R[..., 3]]), M)
    out = over(over(out, arm), R)
    front = arm.copy()
    front[..., 3] *= np.clip(hx + 2.5 - Xg, 0, 1)
    out = over(out, front)
    S[:1175] = 255
    S = np.where(Yg < 1200, S * g[..., 0] + 255 * (1 - g[..., 0]), S)
    wall = blur(cv2.warpAffine((R[..., 3] / 255), np.float32([[1, 0, 10], [0, 1, 12]]), (WD, H)), 9) * .16
    put(B1, 'd-toilet-paper-stand', out, S * (1 - wall), 'one arm on top of the post with the roll on it, as in the product; the second arm is gone')


def b1_candle():
    c = cfg(B1)
    L, S = old(c, 'd-ledge-planter')
    L, S = L.copy(), S.copy()
    n, lb, st, _ = cv2.connectedComponentsWithStats((L[..., 3] > 40).astype(np.uint8))
    m = cv2.dilate((lb == 1 + st[1:, 4].argmax()).astype(np.uint8), el(3)) > 0
    L[~m] = 0
    S[(Xg < 938) & ~m] = 255
    z = (Xg < 950) & (Yg < 812)
    L[z] = 0
    S[z | ((Yg < 800) & ~m)] = 255
    put(B1, 'd-ledge-planter', L, S, 'the black stick and the grey bar beside the candle are taken out of this layer (the planter itself waits on its paid edit)')


def shorten(L, S, y0, rim, d, yc, h=14):
    """a container drawn too tall: rows are taken out of its middle, the handle grows by the same length; the base and the top stay"""
    def mp(sy):
        return lambda i: cv2.remap(np.float32(i), Xg, np.repeat(sy[:, None], WD, 1).astype(np.float32), cv2.INTER_LINEAR)
    y = np.arange(H, dtype=np.float32)
    up = np.where(y < y0, y, np.where(y < rim + d, y0 + (y - y0) * (rim - y0) / (rim + d - y0), y - d))
    pm = np.float32(L).copy()
    pm[..., :3] *= pm[..., 3:] / 255
    w = np.clip((y - yc + h) / (2 * h), 0, 1)[:, None, None]
    o = mp(up)(pm) * (1 - w) + pm * w
    o[..., :3] = o[..., :3] / np.maximum(o[..., 3:], 1) * 255
    return o, np.where(Yg < yc - 20, 255, S)


def b1_brushes():
    e = lambda cx, cy, rx, ry, a, b: [[cx + rx * np.cos(t), cy + ry * np.sin(t)] for t in np.linspace(a, b, 25)]  # noqa: E731
    pi = np.pi
    P = [[[1335.3, 1195], [1337, 1193.5], [1342.5, 1193.5], [1344.3, 1195], [1344.6, 1306], [1335.3, 1306]], e(1339.8, 1309, 28, 10.5, pi, 2 * pi) + e(1340.2, 1454.5, 26.6, 10.5, 0, pi)]
    fl = lambda p: [[[float(x), float(y)] for x, y in q] for q in p]  # noqa: E731
    L, S = recut(B1, 'd-toilet-brush', poly=[[[round(x), round(y)] for x, y in q] for q in fl(P)], scale=None)
    E = L.astype(np.float32)
    L = rgba(E[..., :3], poly(fl(P), .5))
    L, S = shorten(L, S, 1200, 1298, 50, 1400)
    put(B1, 'd-toilet-brush', L, S, 'to the card: container 14.5 of 38 cm, a longer handle; clean silhouette from the raw return')
    Q = [[[1335, 1195], [1337, 1193.5], [1342.5, 1193.5], [1345, 1195], [1345.5, 1320], [1335, 1320]],
         e(1340, 1316, 37.6, 11, pi, 2 * pi) + [[1377.4, 1325], [1377.3, 1420], [1376, 1436], [1371, 1450]] + e(1341, 1452, 24, 13.5, 0, pi) + [[1311, 1450], [1305.5, 1436], [1303, 1418], [1302.5, 1325]]]
    L, S = recut(B1, 'o2-toilet-brush', poly=[[[round(x), round(y)] for x, y in q] for q in fl(Q)], under_up=False, unshade=False)
    E = np.float32(FC.edit_full(cfg(B1), 'o2-toilet-brush')[0])
    L, S = shorten(rgba(E, poly(fl(Q), .5, 1)), S, 1200, 1303, 42, 1392)
    put(B1, 'o2-toilet-brush', L, S, 'to the card: container 15 of 40 cm, a longer handle; clean silhouette from the raw return')


def b1_bin():
    c = cfg(B1)
    L, S = old(c, 'o2-bin')
    L = np.float32(L)
    ed = np.interp(Yg[:, 0], [1190, 1232, 1262, 1395], [1330, 1322.5, 1318, 1313.5])
    src = L[:, :, :3].copy()
    for y in range(1262, 1400):
        x = int(np.nonzero(L[y, :1310, 3] > 250)[0].max(initial=0))
        if x > 1290:
            src[y, x - 3:1330] = L[y, np.arange(x - 5, x - 5 - (1330 - x + 3), -1), :3]
    src = np.where((Yg[..., None] > 1255) & (Xg[..., None] > 1300), src, L[..., :3])
    a = L[..., 3].copy()
    lo = (Yg > 1262) & (Yg < 1377.5 - (Xg - 1300) * .22) & (Xg > 1300)
    a[lo] = 255
    a = a * np.where(Yg > 1236, np.clip(ed[:, None] - Xg + .5, 0, 1), 1)
    put(B1, 'o2-bin', np.dstack([src, a]), S, 'the brown patch beside the bag is gone; its right edge goes on behind the brush')


# ------------------------------------------------------------------ japandi bath B2
def ints(p):
    return [[[int(round(x)), int(round(y))] for x, y in q] for q in p]


def clean(n, s, P, soft=.5, **o):
    """a cut on a hand silhouette: the px, the colour and the shadow from fb148_cut, the edge from the polygon"""
    L, S = recut(n, s, poly=ints(P), **o)
    return L, S


def b2_towels():
    P = [[477.5, 1086], [483, 1080], [500, 1072.5], [560, 1062], [600, 1054], [619, 1051], [634, 1053], [660, 1060], [690, 1067], [708, 1074], [722, 1082], [730, 1092], [735, 1106], [738, 1130],
         [741, 1170], [743, 1210], [745.5, 1250], [746, 1261], [744, 1265], [715, 1272], [690, 1278], [672, 1284], [655, 1299], [645, 1308], [634, 1311], [626, 1308.5], [622, 1300], [619, 1294],
         [600, 1298.5], [584, 1303], [580, 1296], [578, 1296], [573, 1297.5], [571.5, 1290], [574, 1260], [573, 1180], [570, 1140], [566, 1130], [556, 1121], [530, 1112], [505, 1105], [484, 1096]]
    L, S = clean(B2, 'd-bath-towels', [P], texture=None, smooth=1.2)
    S = S.astype(np.float32)
    S = 255 - (255 - S) * np.clip((1378 - (Xg - 560) * .16 - Yg) / 14, 0, 1)
    put(B2, 'd-bath-towels', L, blur(S, .8), 'cut again from the raw return with a hand silhouette: whole edges, the shadow apart')


SOAP = [[2063, 821], [2059, 830], [2054, 850], [2050, 870], [2049, 890], [2051, 905], [2056, 918], [2064, 927], [2077, 932.5], [2100, 934], [2122, 932], [2135, 926], [2144, 915], [2149, 902],
        [2150, 880], [2148, 862], [2144, 842], [2139, 828], [2136, 820], [2133, 816], [2130, 815], [2130, 797], [2127, 792], [2117, 788], [2100, 787], [2083, 788], [2072, 792], [2069, 798],
        [2049, 801], [2049, 805], [2054, 808], [2075, 806.5], [2069.5, 808], [2069.5, 815], [2064, 818]]


def b2_small():
    """the pieces that stand on the tray, each without the tray that was baked round its foot"""
    L, S = clean(B2, 'd-soap-dispenser', [SOAP], keep=None, smooth=.8)
    put(B2, 'd-soap-dispenser', tight(L), S, 'cut again with a hand silhouette: no px of the default tray round the foot')
    t = np.linspace(np.pi, 2 * np.pi, 25)
    P = [[2130 + 41 * np.cos(q), 812.5 + 8 * np.sin(q)] for q in t] + [[2130 + 40.6 * np.cos(q), 904 + 24.5 * np.sin(q)] for q in np.linspace(0, np.pi, 25)]
    L, S = clean(B2, 'd-toothbrush-cup', [P], smooth=.8)
    # the stone of the SKU photo: cloudy taupe grey with dark grains, not coloured bands
    L = np.float32(L)
    q = lab(L[..., :3])
    m = L[..., 3] > 0
    ys, xs = np.nonzero(L[..., 3] > 127)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    b = (slice(y0 - 3, y1 + 4), slice(x0 - 3, x1 + 4))
    Q = q[b]
    M = (L[b][..., 3:] > 200).astype(np.float32)
    row = lambda i, sx, sy: blur(i * M, sx, sy) / np.maximum(blur(M, sx, sy), 1e-3).reshape(M.shape[0], M.shape[1], 1)  # noqa: E731
    low = row(Q, 5, 26)                       # the light round the body, the bands averaged out
    top = np.clip((Yg[b] - (y0 + 11)) / 8, 0, 1)[..., None]
    r = np.random.default_rng(7)
    h, w = Q.shape[:2]
    no = lambda sx, sy: (lambda z: (z - z.mean()) / z.std())(blur(r.normal(size=(h + 40, w + 40)).astype(np.float32), sx, sy)[20:-20, 20:-20])  # noqa: E731
    cloud = .9 * no(6, 3.2) + .8 * no(2.6, 1.6) + .5 * no(1, .8)
    gr = np.clip(no(.75, .6) - 1.55, 0, 1.5)
    body = low.copy()
    bx = (Xg[b] - (x0 + x1) / 2) / ((x1 - x0) / 2)
    body[..., 0] = np.median(low[..., 0][M[..., 0] > 0]) + 3.5 - 7.5 * (bx + .35) ** 2 - 5 * np.clip((Yg[b] - (y1 - 14)) / 14, 0, 1) ** 2
    body[..., 0] += -3.5 + 2.6 * cloud - 13 * gr * np.clip(.8 - .4 * no(8, 5), 0, 1.4)
    body[..., 1] = 2.0 + .35 * no(5, 4)
    body[..., 2] = 7.2 + 1.2 * no(7, 4) + .5 * cloud
    body += (Q - low) * .22
    rim = Q.copy()
    rim[..., 1] = rim[..., 1] * .5 + 1
    rim[..., 2] = rim[..., 2] * .5 + 3
    rim[..., 0] += -2 + 1.4 * cloud
    q[b] = body * top + rim * (1 - top)
    L[..., :3] = np.where(m[..., None], bgr(q), 0)
    put(B2, 'd-toothbrush-cup', tight(L), S, 'cut again whole from the raw return, no tray px round the foot; the stone as on the SKU photo (cloudy taupe grey, dark grains) instead of bands')
    L, S = old(cfg(B2), 'd-vanity-vase')
    c = cfg(B2)
    L, S = recut(B2, 'd-vanity-vase', smooth=1.0)
    put(B2, 'd-vanity-vase', tight(L, 2), S, 'cut again: no haze beside the foot')


def b2_small2():
    P = [[2027, 828], [2030, 825.5], [2045.5, 824.5], [2045.5, 812], [2049, 811], [2049.5, 801], [2047.5, 800], [2047.5, 788], [2030, 788], [2026, 788.5], [2024.5, 786], [2026, 783.5],
         [2032, 782], [2047, 782], [2048, 779.5], [2053, 778], [2066, 777.5], [2071, 779.5], [2072, 800], [2069.5, 801], [2069.5, 811], [2074, 812], [2074, 825], [2088, 825.5], [2092.5, 829],
         [2092.5, 915], [2090, 922], [2085, 928], [2075, 932], [2060, 933], [2045, 932], [2034, 928], [2028, 920], [2027, 912]]
    L, S = clean(B2, 'o2-soap-dispenser', [P], under_up=False, unshade=False, smooth=.8)
    put(B2, 'o2-soap-dispenser', tight(L), np.where(Yg < 900, 255, S), 'cut again: no px of the default tray round the foot (seen on the other trays)')
    P = [[2106, 838], [2110, 834], [2122, 832], [2142, 831.5], [2160, 832.5], [2172, 835], [2179, 839], [2179, 905], [2178, 916], [2172, 926], [2160, 931], [2142, 933], [2124, 930], [2112, 921], [2106.5, 908]]
    L, S = clean(B2, 'o2-toothbrush-cup', [P], under_up=False, unshade=False, smooth=.8)
    put(B2, 'o2-toothbrush-cup', tight(L), np.where(Yg < 900, 255, S), 'cut again: no px of the default tray round the foot (seen on the other trays)')


def b2_trays():
    P = [[2030, 901.5], [2213.5, 913.5], [2213.5, 926.5], [2164, 961], [1967, 946], [1967, 925]]
    L, S = recut(B2, 'o2-vanity-tray', poly=ints([P]), under_up=False, unshade=False, smooth=.8)
    put(B2, 'o2-vanity-tray', L, S, 'cut again whole, also under the pieces that stand on it')
    ex, ey, rx, ry = 2099, 925.7, 97.7, 18.4
    t = np.linspace(0, 2 * np.pi, 90)
    ax = lambda x: ey + (x - ex) * .035  # noqa: E731
    top = [[ex + rx * np.cos(q), ax(ex + rx * np.cos(q)) + ry * np.sin(q)] for q in t]
    hull = cv2.convexHull(np.float32(top + [[ex + (x - ex) * .975, y + 14.3] for x, y in top]))[:, 0].tolist()
    L, S = recut(B2, 'o3-vanity-tray', poly=ints([hull]), under_up=False, unshade=False, smooth=.8)
    # an oval was drawn; the product is an egg: the right end narrows, the wall keeps its height
    xs = np.arange(WD, dtype=np.float32)
    u = np.clip((xs - ex) / rx, -1, 1)
    hf = ry * np.sqrt(1 - u ** 2)
    f = np.where(np.abs(xs - ex) < rx + 6, 1.07 - .30 * u - .10 * u * u, 1)
    a = ax(xs)[None]
    v = Yg - a
    nh = np.maximum(hf * f, .01)[None]
    src = np.where(v > nh, v - nh + hf[None], np.where(v < -nh, v + nh - hf[None], v / f[None]))
    pm = np.float32(L).copy()
    pm[..., :3] *= pm[..., 3:] / 255
    my = (a + src).astype(np.float32)
    pm = cv2.remap(pm, Xg, my, cv2.INTER_CUBIC)
    A = np.clip(pm[..., 3:], 0, 255)
    L = np.dstack([np.clip(pm[..., :3] / np.maximum(A, 1) * 255, 0, 255), A])
    S = cv2.remap(S.astype(np.float32), Xg, my, cv2.INTER_LINEAR, borderValue=255)
    put(B2, 'o3-vanity-tray', L, S, 'cut again whole; the oval is warped to the egg shape of the product')


def b2_handtowel():
    T = [[2368, 932], [2400, 932], [2420, 931.5], [2445, 932], [2458, 930], [2480, 933], [2488, 931], [2500, 937], [2520, 939], [2545, 942], [2556, 944], [2558, 980], [2556.5, 1020], [2558, 1050],
         [2562, 1090], [2568, 1130], [2574, 1180], [2577.5, 1212], [2560, 1215], [2530, 1217], [2519.5, 1216], [2520, 1250], [2526, 1300], [2528, 1376], [2525, 1384], [2505, 1402], [2480, 1417],
         [2475, 1410], [2467, 1380], [2459.5, 1350], [2459, 1333], [2440, 1332], [2425, 1334], [2415, 1342], [2400, 1348], [2380, 1345], [2355, 1335], [2346.5, 1322], [2347, 1290], [2350, 1240],
         [2353, 1170], [2357, 1100], [2362, 1030], [2367, 970]]
    R = [[2323, 936], [2325, 933.5], [2329, 930.5], [2337, 927], [2346, 929], [2348, 934.5], [2626, 947.5], [2628, 943.5], [2636, 941], [2643, 944.5], [2643, 955], [2640, 958.5], [2636, 959],
         [2326, 943], [2323, 940]]
    L, S = recut(B2, 'd-hand-towel', poly=ints([T, R]), smooth=.8, noshadow=None)
    E = np.float32(L)
    t = rgba(E[..., :3], np.minimum(E[..., 3] / 255, poly(T, .5)))
    rod = rgba(np.float32(FC.edit_full(cfg(B2), 'd-hand-towel')[0]), poly(R, .5))
    # the colour: moss green, sold under the card's SKU; the folds stay
    q = lab(t[..., :3])
    m = t[..., 3] > 250
    med = np.median(q[m], 0)
    print('   drawn Lab', med.round(1))
    q[..., 0] = np.clip(q[..., 0] + (26.5 - med[0]), 0, 99)
    q[..., 1] = q[..., 1] * .5 + (-5.5 - med[1] * .5)
    q[..., 2] = q[..., 2] + (17.0 - med[2])
    q[..., 2] *= np.clip(q[..., 0] / 30, .35, 1.05)
    q[..., 1] *= np.clip(q[..., 0] / 30, .35, 1.05)
    t[..., :3] = bgr(q)
    # the length: 55 cm over the rod is about 35 in front and 20 behind; it was drawn 58 in front
    k, y0 = .62, 950
    my = np.where(Yg < y0, Yg, y0 + (Yg - y0) / k).astype(np.float32)
    pm = t.copy()
    pm[..., :3] *= pm[..., 3:] / 255
    pm = cv2.remap(blur(pm, .1, .5), Xg, my, cv2.INTER_LINEAR)
    t = np.dstack([pm[..., :3] / np.maximum(pm[..., 3:], 1) * 255, pm[..., 3]])
    S = S.astype(np.float32)
    Sc = cv2.remap(S, Xg, my, cv2.INTER_LINEAR, borderValue=255)
    w = np.maximum(np.clip((2358 - Xg) / 6, 0, 1), np.clip((Xg - 2570) / 6, 0, 1)) * np.clip((1030 - Yg) / 10, 0, 1)
    S = Sc * (1 - w) + S * w
    S = 255 - (255 - S) * np.clip((Xg - 2306) / 12, 0, 1) * np.clip((2668 - Xg) / 20, 0, 1) * np.clip((Yg - 922) / 6, 0, 1) * np.clip((1285 - Yg) / 40, 0, 1)
    out = over(rod, t)
    back = (Xg > 2366) & (Xg < 2557)
    out = np.where(back[..., None], over(rgba(rod[..., :3], rod[..., 3] / 255 * 0), t), out)
    put(B2, 'd-hand-towel', out, S, 'cut again; colour moss-green (a colour the card sells); 38x55 over the rod: about 35 cm in front, 20 behind')


def b2_sconces():
    c = cfg(B2)
    L, S = old(c, 'o2-vanity-sconces')
    L = np.float32(L)
    q = lab(L[..., :3])
    q[..., 0] = np.clip(q[..., 0] + 5.5 * np.clip(q[..., 0] / 60, 0, 1), 0, 97)
    q[..., 1] = q[..., 1] * .62
    q[..., 2] = q[..., 2] * .66
    L[..., :3] = np.where(L[..., 3:] > 0, bgr(q), 0)
    src = cv2.imread(os.path.join(F.scr(), 'fb148', B1, 'o2-wall-sconce', 'light.png')).astype(np.float32)
    LB = W.lay(cfg(B1), 'o2-wall-sconce')[0]
    ys, xs = np.nonzero(LB[..., 3] > 127)
    b0 = [xs.min(), ys.min(), xs.max(), ys.max()]
    n, lb, st, _ = cv2.connectedComponentsWithStats((L[..., 3] > 127).astype(np.uint8))
    g = np.zeros((H, WD, 3), np.float32)
    for i in range(1, n):
        x, y, w, h = st[i, :4]
        if st[i, 4] < 400:
            continue
        k = h / (b0[3] - b0[1])
        M = np.float32([[k, 0, x + w / 2 - k * (b0[0] + b0[2]) / 2], [0, k, y + h / 2 - k * (b0[1] + b0[3]) / 2]])
        g = np.maximum(g, cv2.warpAffine(src, M, (WD, H)) * 1.15)
        # the lamp is lit: its open top glows
        op = (lb == i) & (Yg < y + 9) & (Yg > y + 1)
        dk = blur((op & (q[..., 0] < 62)).astype(np.float32), 1.0)[..., None]
        L[..., :3] = L[..., :3] * (1 - dk) + np.float32([150, 205, 246]) * dk
    print('   lamp Lab', np.median(lab(L[..., :3])[L[..., 3] > 250], 0).round(1), 'light max', g.max())
    put(B2, 'o2-vanity-sconces', L, S, 'the travertine to the light beige of the SKU photo and of B1; the glow up and down as in B1', np.clip(g + .5, 0, 255).astype(np.uint8))


# ------------------------------------------------------------------ japandi master
def refine(E, pts, band=7, soft=.6, smooth=1.2, it=4):
    """a hand outline drawn onto the true edge: GrabCut only inside a band round it"""
    a = (poly(pts, 0) > .5).astype(np.uint8)
    ys, xs = np.nonzero(a)
    y0, y1, x0, x1 = max(ys.min() - 40, 0), min(ys.max() + 40, H), max(xs.min() - 40, 0), min(xs.max() + 40, WD)
    b = (slice(y0, y1), slice(x0, x1))
    q = np.pad(a, 1, mode='edge')
    gm = np.full(a[b].shape, cv2.GC_BGD, np.uint8)
    gm[cv2.dilate(a, el(band))[b] > 0] = cv2.GC_PR_BGD
    gm[a[b] > 0] = cv2.GC_PR_FGD
    gm[cv2.erode(q, el(band))[1:-1, 1:-1][b] > 0] = cv2.GC_FGD
    cv2.grabCut(np.ascontiguousarray(np.clip(E[b], 0, 255).astype(np.uint8)), gm, None, np.zeros((1, 65)), np.zeros((1, 65)), it, cv2.GC_INIT_WITH_MASK)
    m = ((gm == 1) | (gm == 3)).astype(np.uint8)
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, el(2)), cv2.MORPH_CLOSE, el(2))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m)
    k = np.isin(lb, [i for i in range(1, n) if st[i, 4] > .1 * st[1:, 4].max()])
    k = 1 - k.astype(np.uint8)
    n, lb, st, _ = cv2.connectedComponentsWithStats(k, connectivity=4)
    for i in range(1, n):
        if st[i, 4] < 3000 and st[i, 0] > 0 and st[i, 1] > 0:
            k[lb == i] = 0
    f = cv2.resize(1 - k.astype(np.float32), None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR)
    f = np.clip((cv2.GaussianBlur(f, (0, 0), 2 * smooth, borderType=cv2.BORDER_REPLICATE) - .52) * 5 + .5, 0, 1)
    f = cv2.resize(cv2.GaussianBlur(f, (0, 0), 2 * soft), (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    o = np.zeros((H, WD), np.float32)
    o[b] = f
    return o


def fill_cloth(E, m, known, shifts):
    """the cloth goes on where something stands in front of it: its low tone from the px round the hole, its weave from a shifted clean part"""
    e = np.float32(E)
    k = known.astype(np.float32)
    n, d = 0, 0
    for sg, w in ((6, 1), (18, 1e-2), (55, 1e-4), (160, 1e-6)):
        n, d = n + w * blur(e * k[..., None], sg), d + w * blur(k, sg)
    low = n / np.maximum(d, 1e-9)[..., None]
    hf = np.zeros_like(e)
    done = np.zeros(m.shape, bool)
    core = blur(e * k[..., None], 6) / np.maximum(blur(k, 6), 1e-3)[..., None]
    for dx, dy in shifts:
        M = np.float32([[1, 0, dx], [0, 1, dy]])
        src = cv2.warpAffine(np.where(known[..., None], e - core, 0).astype(np.float32), M, (WD, H))
        ks = cv2.warpAffine(cv2.erode(known.astype(np.uint8), el(3)), M, (WD, H)) > 0
        t = ks & ~done
        hf[t] = src[t]
        done |= t
    f = low + hf * .9
    w = cv2.GaussianBlur((~cv2.erode(known.astype(np.uint8), el(1)).astype(bool)).astype(np.float32), (0, 0), 1.2)[..., None]
    w = np.where(known[..., None], w, 1)
    return e * (1 - w) + f * w


def raw(n, s):
    return np.float32(FC.edit_full(cfg(n), s)[0])


def curtains0(k):
    left = dict(
        o2=[[0, 0], [107, 0], [107, 200], [110, 400], [111, 600], [113, 700], [115, 800], [117, 900], [118, 1000], [121, 1150], [122, 1300], [120, 1340], [118, 1380], [113, 1405], [108, 1414],
            [99, 1420], [62, 1425], [61, 1449], [52, 1457], [5, 1459], [3, 1478], [0, 1480]],
        o3=[[0, 0], [111, 0], [112, 200], [113, 400], [116, 600], [120, 800], [122, 950], [129, 1100], [133, 1200], [135.5, 1300], [135, 1340], [138.5, 1380], [136, 1395], [125, 1408], [118, 1410],
            [72, 1417], [72, 1438], [60, 1443], [40, 1446], [8, 1448], [6, 1466], [0, 1468]])[k]
    right = dict(
        o2=[[337, 98], [338, 85], [345, 89], [355, 93], [375, 97], [382, 102], [383, 113], [405, 116], [410, 119], [410, 132], [430, 132], [433, 137], [433, 144], [445, 144], [448, 147], [448, 154],
            [458, 155], [461, 158], [461, 167], [485, 173], [488, 176], [488, 181], [500, 181], [501, 240], [504, 400], [507, 500], [510, 650], [513, 800], [514, 960], [514, 1120], [513, 1187],
            [500, 1190], [489, 1192], [489, 1210], [480, 1212], [456, 1213], [455, 1227], [445, 1229], [432, 1229], [431, 1232], [429, 1238], [400, 1240], [385, 1241], [370, 1246], [364, 1252],
            [360, 1260], [350, 1264], [330, 1266], [313, 1270], [312, 1200], [314, 1120], [316, 960], [319, 800], [321, 700], [323, 600], [326, 480], [328, 300], [329, 200], [331.5, 135], [333, 118]],
        o3=[[345, 95], [356, 104], [375, 112], [381, 118], [396, 126], [397, 132], [411, 138], [413, 146], [432, 152], [447, 160], [460, 168], [475, 178], [488, 188], [500, 196], [505, 203],
            [502, 240], [503, 300], [506, 500], [510, 700], [513, 900], [519, 1100], [523, 1178], [495, 1188], [494, 1203], [470, 1211], [445, 1219], [429, 1220], [428, 1234], [400, 1238],
            [377, 1240], [376, 1250], [370, 1254], [350, 1258], [314, 1262], [313, 1200], [314, 1120], [315, 1000], [316, 850], [318, 680], [322, 500], [327, 300], [329, 200], [331, 160],
            [336, 135], [341, 115]])[k]
    s = k + '-curtains'
    c = cfg(MB0)
    old(c, s)
    E = raw(MB0, s)
    L, S = recut(MB0, s, poly=ints([left, right]), under_up=False, unshade=False)
    a = np.maximum(poly(left, .7), poly(right, .7))
    S = S.astype(np.float32)
    w = np.clip((Xg - 498) / 8, 0, 1) * np.clip((640 - Xg) / 60, 0, 1) * np.clip((Yg - 190) / 60, 0, 1)
    fl = np.clip((Yg - 1190) / 30, 0, 1) * np.clip((560 - Xg) / 40, 0, 1)
    S = 255 - (255 - blur(S, 12, 20)) * w * np.clip((1200 - Yg) / 40, 0, 1) * .8 - (255 - blur(S, 5)) * fl * .7
    S[a > .6] = 255
    put(MB0, s, rgba(E, a), S, 'cut again from the raw return with a hand silhouette: whole cloth, the wall shadow smooth')


def m0_curtains():
    curtains0('o2')
    curtains0('o3')


def m0_planter():
    c = cfg(MB0)
    old(c, 'd-planter')
    E = raw(MB0, 'd-planter')
    t = np.linspace(np.pi, 2 * np.pi, 31)
    P = [[2494 + 100 * np.cos(q), 1164 + 25 * np.sin(q)] for q in t] + [[2599, 1214], [2605, 1250], [2608, 1282], [2605, 1307], [2591, 1336], [2566, 1361], [2530, 1375], [2494, 1379], [2448, 1375],
         [2419, 1365], [2398, 1343], [2387, 1318], [2382, 1286], [2383, 1257], [2389, 1205]]
    A = np.minimum(refine(E, P, band=4), cv2.dilate(poly(P, .5), el(1)))
    _, S = recut(MB0, 'd-planter', poly=ints([P]))
    L = rgba(E, A)
    S = blur(tuck(S, A), 2.5)
    S = 255 - (255 - S) * np.clip((2715 - Xg) / 60, 0, 1)
    a = L[..., 3] > 200
    ys, xs = np.nonzero(a)
    b = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    q = lab(L[..., :3])
    r = np.random.default_rng(11)
    sh = a[b].shape
    no = lambda s: (lambda z: (z - z.mean()) / z.std())(blur(r.normal(size=(sh[0] + 40, sh[1] + 40)).astype(np.float32), s)[20:-20, 20:-20])  # noqa: E731
    lum = np.clip(blur(q[..., 0], 3)[b] / 55, .15, 1.1)
    dark = np.clip(no(.62) - 1.6, 0, 1.3) + .7 * np.clip(no(1.1) - 2.2, 0, 1.2)
    light = np.clip(no(.6) - 1.8, 0, 1.2)
    d = (-17 * dark + 8 * light + .9 * no(.7)) * lum
    w = cv2.erode(a.astype(np.uint8), el(1))[b].astype(np.float32) * (blur(q[..., 0], 4)[b] > 24)
    q[b][..., 0] = np.clip(q[b][..., 0] + d * w, 1, 97)
    q[b][..., 1:] *= (1 - .35 * np.clip(dark, 0, 1) * w)[..., None]
    L[..., :3] = np.where(L[..., 3:] > 0, bgr(q), 0)
    put(MB0, 'd-planter', L, S, 'the cement is flecked with dark and light grains, as the product and as in MB1')


t = np.linspace(np.pi, 2 * np.pi, 31)
VASE = [[959.5 + 40.3 * np.cos(q), 719 + 4.8 * np.sin(q)] for q in t]
VASE += [[996, 725], [988, 742], [981, 760], [976.5, 775], [974.5, 787], [976, 790], [984, 794], [991, 801], [995, 810], [995.5, 818], [992, 827], [984, 836], [973, 841.5], [958, 844], [945, 842.5],
         [935, 836], [927.5, 826], [924, 815], [925, 806], [930, 798], [937, 793], [943, 790.5], [945, 788], [944, 777], [939, 762], [932, 744], [924, 727]]


def m0_nightstand():
    """a 16 cm dish needs room: the tray and the vase (default and options) stand 36 px further left; the dish is the one of take 1, which was drawn large and whole"""
    c = cfg(MB0)
    T = [[-0 + 622, 991.4], [657, 975.4], [661.4, 974.4], [784.3, 975.4], [786.9, 977], [786.4, 980], [768.6, 995.7], [761.4, 1000.7], [754, 1002], [628.6, 1000], [625.7, 998]]
    old(c, 'o2-nightstand-tray')
    E = raw(MB0, 'o2-nightstand-tray')
    L = rgba(E, poly(T, .5))
    S = ED.contact_shadow(np.clip(L, 0, 255).astype(np.uint8), np.full((H, WD), 255, np.uint8), .5, .22, 7).astype(np.float32)
    M = np.float32([[1, 0, -36], [0, 1, 0]])
    mv = lambda i, bv=0: cv2.warpAffine(np.float32(i), M, (WD, H), borderValue=bv)  # noqa: E731
    put(MB0, 'o2-nightstand-tray', mv(L), mv(S, 255), 'cut again: only the tray and its contact shadow, no px of the wall; 36 px to the left')
    V = dict(
        d=[[665 + (x - 919.5) * 1.02, 852 + (y - 714.5) * 1.045] for x, y in VASE],
        o2=[[679 + (x - 937) * 1.153, 834 + (y - 700) * 1.147] for x, y in
            [[961, 700], [969, 700], [969, 742], [973, 755], [981, 765], [988, 780], [992, 800], [993, 825], [992, 832], [985, 836], [945, 836], [938, 834], [937, 830], [937, 810], [939, 790],
             [943, 775], [950, 762], [958, 750], [961, 740]]])
    for s in ('d-nightstand-tray', 'd-nightstand-vase', 'o2-nightstand-vase'):
        L, S = old(c, s)
        if 'vase' in s:
            P = V[s.split('-')[0]]
            E = raw(MB0, s)
            a = np.minimum(L[..., 3] / 255., blur(cv2.dilate((poly(P, 0) > .5).astype(np.float32), el(3)), .8)).astype(np.float32)
            _, S = recut(MB0, s, poly=ints([P]), under_up=False)
            S = blur((lambda t_: tuck(S, a, 6) * t_ + S * (1 - t_))(np.clip((Yg - 865) / 25, 0, 1)).astype(np.float32), 1.6)
            S = np.where((Xg > 640) & (Yg < 1003), S, 255)
            S = 255 - (255 - S) * np.clip((Xg - 640) / 30, 0, 1)
            L = tight(rgba(E, a), 2)
        put(MB0, s, mv(L), mv(S, 255), 'the same px, 36 px to the left, to make room for the 16 cm dish')
    old(c, 'd-trinket-dish')
    im = cv2.imread(os.path.join(F.REPO, 'assets/renders/fb148-2026-12-25/raw/japandi-master-MB0/d-trinket-dish-t1.webp'))
    x0, y0, x1, y1 = 282, 716, 1182, 1222
    E = np.zeros((H, WD, 3), np.float32)
    k = 101 / 133.5
    P = np.float32([[404, 291], [410, 281], [420, 268], [430, 267], [450, 265], [465, 262], [480, 260], [520, 263], [550, 266], [552, 269], [545, 281], [535, 297], [520, 305], [500, 311],
                    [478, 314], [450, 312], [425, 303]])
    big = cv2.resize(im, (2752, 1536))
    f = .9 * 1000 / 2752 * k                        # frame px per take px, at the card size
    ox, oy = 795 - 478 * 2.752 * f, 1000.5 - 314 * 2.752 * f
    # the outline on the take itself, at its full size
    sub = big[620:920, 1050:1580]
    a = np.zeros(sub.shape[:2], np.uint8)
    cv2.fillPoly(a, [np.round(P * 2.752 - [1050, 620]).astype(np.int32)], 1)
    gm = np.full(a.shape, cv2.GC_BGD, np.uint8)
    gm[cv2.dilate(a, el(14)) > 0] = cv2.GC_PR_BGD
    gm[a > 0] = cv2.GC_PR_FGD
    gm[cv2.erode(a, el(14)) > 0] = cv2.GC_FGD
    cv2.grabCut(np.ascontiguousarray(sub), gm, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK)
    g = ((gm == 1) | (gm == 3)).astype(np.uint8)
    g = cv2.morphologyEx(cv2.morphologyEx(g, cv2.MORPH_OPEN, el(5)), cv2.MORPH_CLOSE, el(5))
    n, lb, st, _ = cv2.connectedComponentsWithStats(g)
    g = (lb == 1 + st[1:, 4].argmax()).astype(np.float32)
    g = np.clip((cv2.GaussianBlur(g, (0, 0), 3) - .55) * 3 + .5, 0, 1)
    pm = np.dstack([sub.astype(np.float32) * g[..., None], g * 255])
    pm = cv2.GaussianBlur(pm, (0, 0), .45 / f)
    pm = cv2.warpAffine(pm, np.float32([[f, 0, ox + 1050 * f], [0, f, oy + 620 * f]]), (WD, H), flags=cv2.INTER_LINEAR)
    L = np.dstack([pm[..., :3] / np.maximum(pm[..., 3:], 1) * 255, pm[..., 3]])
    S = ED.contact_shadow(np.clip(L, 0, 255).astype(np.uint8), np.full((H, WD), 255, np.uint8), .55, .3, 7).astype(np.float32)
    put(MB0, 'd-trinket-dish', L, S, 'the dish of take 1 of the same edit (drawn whole and large), at the card size: 16 cm next to the 25 cm tray')


def m0_dishes():
    """the two other dishes, without the px of the default tray that was baked round them"""
    c = cfg(MB0)
    for s, P, k in (('o2-trinket-dish', [[740, 980], [755, 973.5], [768, 967], [800, 969], [825, 972.5], [828, 975], [828, 981], [815, 990], [801, 998], [785, 996.5], [755, 992.5], [741, 991], [738, 986]], .74),
                    ('o3-trinket-dish', [[773.5, 978], [776, 973], [783, 970], [800, 967.5], [815, 969.5], [824, 974], [828, 979], [828, 986], [823, 991], [812, 995.5], [800, 997], [786, 994.5],
                                         [776, 989], [773.5, 984]], 1)):
        old(c, s)
        L = tight(rgba(raw(MB0, s), poly(P, .5, .5)))
        if k != 1:
            pm = L.copy()
            pm[..., :3] = blur(pm[..., :3], .4)
            L, _ = scaled(pm, np.full((H, WD), 255, np.float32), k, (801, 998), (0, 0))
        S = ED.contact_shadow(np.clip(L, 0, 255).astype(np.uint8), np.full((H, WD), 255, np.uint8), .5, .28, 6)
        put(MB0, s, L, S, 'cut again from the raw return: only the dish and its contact shadow' + (', at the card size (10 cm)' if k != 1 else ''))


def m1_planter():
    t = np.linspace(np.pi, 2 * np.pi, 41)
    P = [[2177 + 126 * np.cos(q), 1052 + 32.5 * np.sin(q)] for q in t]
    P += [[2306, 1075], [2309.5, 1100], [2315, 1130], [2319, 1160], [2320, 1185], [2319.5, 1205], [2316, 1225], [2311, 1240], [2300, 1259], [2287, 1277], [2270, 1292], [2252, 1302], [2230, 1308.5],
          [2205, 1312.5], [2175, 1314], [2145, 1311.5], [2120, 1306], [2100, 1298.5], [2082, 1287], [2065, 1271], [2051, 1250], [2041.5, 1228], [2037, 1207], [2035.3, 1185], [2037, 1155], [2041, 1120],
          [2046, 1090], [2050, 1062]]
    E = raw(MB1, 'd-planter')
    a = refine(E, P, band=5, soft=.6, smooth=1.6)
    L = np.roll(rgba(E, a), 285, 1)
    S = ED.contact_shadow(np.clip(L, 0, 255).astype(np.uint8), np.full((H, WD), 255, np.uint8), .6, .42, 20).astype(np.float32)
    dr = np.clip(blur(np.roll(L[..., 3] / 255, (14, 26), (0, 1)), 16), 0, 1) * np.clip((Yg - 1240) / 60, 0, 1) * .35
    put(MB1, 'd-planter', L, S * (1 - dr), 'cut again on a whole round silhouette; a contact shadow under the base')
    # the light patch under it was not the planter's: the glow of the floor lamp still carried the planter of an older picture
    c = cfg(MB1)
    L, S = old(c, 'd-floor-lamp')
    g = cv2.imread(W.sdir(c, 'd-floor-lamp') + '/light.r9.png').astype(np.float32)
    lum = g.max(2)
    top = np.nanmedian(np.where((lum > 0)[900:950], lum[900:950], np.nan), 0)
    top = np.nan_to_num(top, nan=0)
    cx = 2206
    d = np.arange(WD) - cx
    ok = (np.abs(d) > 75) & (np.abs(d) < 420) & (top > 3)
    pk, sg = np.exp(np.polyfit(d[ok] ** 2, np.log(top[ok]), 1)[::-1]) if ok.sum() > 50 else (60, 1)
    sg = np.sqrt(-1 / np.log(sg)) if sg < 1 else 180
    print('   glow model', round(float(pk), 1), round(float(sg), 1))
    fall = np.exp(-np.clip(Yg - 925, 0, None) ** 2 / (2 * 95. ** 2))
    model = min(pk, 120) * np.exp(-(Xg - cx) ** 2 / min(sg, 190) ** 2) * fall
    pool = 15 * np.exp(-((Xg - cx - 5) / 190) ** 2 - ((Yg - 1330) / 60) ** 2)
    col = np.float32([82, 117, 144]) / 144
    new = np.maximum(model, pool)[..., None] * col
    lamp = 1 - cv2.dilate((L[..., 3] > 60).astype(np.uint8), el(2)).astype(np.float32)
    w = np.clip((Yg - 905) / 45, 0, 1)[..., None]
    g = g * (1 - w) + new * w
    g = np.where(L[..., 3:] > 250, 0, g)
    put(MB1, 'd-floor-lamp', L, S, 'the same lamp; its glow below the shade drawn again, without the shape of the old planter', np.clip(blur(g, .8) + .5, 0, 255).astype(np.uint8))


def m1_vase():
    P = VASE
    c = cfg(MB1)
    L0, S0 = old(c, 'd-nightstand-vase')
    E = raw(MB1, 'd-nightstand-vase')
    L = rgba(E, poly(P, .5, .6))
    S = blur(np.where(L0[..., 3] > 100, 255, S0).astype(np.float32), 1.5)
    S = np.where((Xg > 990) & (Yg < 835), S, 255)
    S = ED.contact_shadow(np.clip(L, 0, 255).astype(np.uint8), np.clip(S, 0, 255).astype(np.uint8), .5, .28, 8)
    put(MB1, 'd-nightstand-vase', L, S, 'cut again from the raw return: solid, the cloth no longer shows through')


PILLOW = dict(
    o2=[[[1131.7, 709], [1138, 708.5], [1168, 722], [1223, 728], [1279, 728], [1334, 724], [1373, 714], [1375.5, 716], [1369, 743], [1358, 800], [1345, 890], [1084, 875], [1084, 854.5], [1101, 821],
         [1112, 782], [1123, 743], [1129, 715.5]],
        [[1400, 718], [1406.7, 715.6], [1429, 726.7], [1462, 735], [1517.8, 740], [1573, 741], [1629, 739], [1667.8, 732], [1692, 727], [1694, 731], [1687, 760], [1676, 793], [1666.7, 832],
         [1657.8, 871], [1654.4, 893], [1657.8, 915.6], [1655.6, 923], [1629, 918], [1595.6, 916], [1540, 920], [1400, 895], [1388, 830], [1393, 760], [1398, 730]]],
    o3=[[[1130, 704.4], [1139.4, 709], [1170, 716.7], [1214, 721], [1270, 722], [1325.6, 720], [1359, 715.6], [1384.4, 710.6], [1385.6, 715.6], [1378, 743], [1370, 760], [1352, 830], [1338, 890],
         [1086, 875], [1086.7, 853], [1103, 815.6], [1114, 782], [1126.7, 743], [1127.8, 715.6]],
        [[1404.4, 710], [1411.7, 712], [1436.7, 721], [1481, 728], [1536.7, 732.8], [1603, 733], [1647.8, 731], [1681, 726.7], [1697.8, 724], [1698, 728], [1686.7, 760], [1675.6, 793], [1665.6, 832],
         [1657.8, 871], [1656.7, 893], [1659, 910], [1657, 922.8], [1636.7, 920], [1614.4, 917], [1540, 920], [1400, 895], [1390, 830], [1396, 760], [1400, 725]]])


def m1_pillows():
    c = cfg(MB1)
    cu, _ = old(c, 'd-cushions')
    be, _ = old(c, 'd-bedding')
    front = cv2.dilate(((cu[..., 3] > 20) | (be[..., 3] > 20)).astype(np.uint8), el(4)) > 0
    front |= (cv2.dilate((cu[..., 3] > 20).astype(np.uint8), el(11)) > 0) & (Xg < 1395)
    for k in ('o2', 'o3'):
        s = k + '-pillowcases'
        old(c, s)
        E = raw(MB1, s)
        out = np.zeros((H, WD, 4), np.float32)
        for i, P in enumerate(PILLOW[k]):
            fw = blur(front.astype(np.float32), 5)
            rf = refine(E, P, band=6)
            a = np.where(cv2.erode(front.astype(np.uint8), el(9)) > 0, poly(P, .7), rf * (1 - fw) + poly(P, .7) * fw)
            a = np.clip((blur(a, 1.2) - .5) * 1.8 + .5, 0, 1)
            kn = (cv2.erode((rf > .95).astype(np.uint8), el(4)) > 0) & ~front
            sh = [(60, 0), (-60, 0), (110, 5), (-110, 5), (0, 60), (0, -60), (160, 0), (-160, 0)] if i == 0 else [(-90, 0), (90, 0), (-150, 0), (-60, -50), (-120, -60), (0, -70), (0, 60)]
            # the shade of the cushion on the right pillow stays out: the cushion brings its own
            col = fill_cloth(E, a > 0, kn, sh)
            if i == 1:           # the lower corner goes on to the edge of the mattress
                z = (Xg > 1655) & (Xg < 1661) & (Yg > 906) & (Yg < 926)
                col = np.where(z[..., None], np.roll(col, 6, 1), col)
                a = np.where(z, np.clip(1660.5 - Xg, 0, 1) * np.clip(925 - Yg, 0, 1), a)
            out = over(out, rgba(col, a))
        dr = np.clip(blur(np.roll(out[..., 3] / 255, (8, 14), (0, 1)), 9), 0, 1) * .45
        S = 255 * (1 - dr * (Yg < 905))
        put(MB1, s, out, S, 'cut again from the raw return: two whole pillowcases, nothing of the default under them')


def m1_cushions():
    Q = dict(
        o2=[[1263, 704], [1269, 703], [1292, 711], [1331, 720], [1359, 719.5], [1392, 719.5], [1425.5, 717], [1453, 713], [1468, 708], [1470, 711], [1464.5, 738], [1453, 771], [1439.5, 804], [1431, 832],
            [1424.5, 881], [1370, 874.4], [1325.6, 869.4], [1281, 865], [1226, 862.5], [1237, 832], [1248, 793], [1256, 754], [1260.5, 721]],
        o3=[[1273, 716.7], [1279, 714], [1292, 721], [1331, 731], [1364.5, 736.7], [1392, 737.8], [1425.6, 733], [1453, 724.4], [1465.6, 724], [1467, 737.8], [1456, 771], [1445, 804], [1436.7, 837.8],
            [1431, 882], [1370, 875], [1326, 870], [1281, 866], [1247.8, 864.2], [1253.3, 832], [1263.3, 793], [1267, 760], [1269, 732]])
    c = cfg(MB1)
    D0, S0 = old(c, 'd-cushions')
    put(MB1, 'd-cushions', D0, np.where((Xg < 1395) & (Yg < 790), 255, S0), 'the same cushion; a dark mark of its shadow file above it is gone')
    for k, P in Q.items():
        s = k + '-cushions'
        old(c, s)
        E = raw(MB1, s)
        a = refine(E, P, band=6 if k == 'o2' else 8, smooth=.9)
        lb_ = np.interp(Xg[0], [1226, 1281, 1326, 1370, 1431], [863.3, 866, 870.3, 875.3, 882.5])[None]
        a = np.maximum(a, np.where((Yg > lb_ - 12) & (Yg < lb_ + 4) & (Xg < (1423 if k == 'o2' else 1430)), np.roll(a, 9, 0), 0))
        E = np.where((Yg > lb_ - 4)[..., None], np.roll(E, 9, 0), E)
        a = a * np.clip(np.interp(Xg[0], [1226, 1281, 1326, 1370, 1431], [865.3, 868, 872.3, 877.3, 884.5])[None] - Yg + .5, 0, 1)
        dr = np.clip(blur(np.roll(a, (12, 22), (0, 1)), 9), 0, 1) * .5
        cl = np.clip(blur(np.roll(a, (4, 7), (0, 1)), 3), 0, 1) * .35
        S = 255 * (1 - dr) * (1 - cl)
        lim = np.interp(Xg[0], [1226, 1281, 1326, 1370, 1431, 1520], [863, 866, 870, 875, 882, 893])[None] - 1
        S = np.where(Yg < lim, S, 255)
        put(MB1, s, rgba(E, a), S, 'cut again from the raw return: only the cushion; its shade on the pillow in code, one soft tone')


DUV = dict(d=[[1040, 854.4], [1095.6, 857], [1206.7, 861], [1295.6, 866.7], [1351, 872], [1429, 880.5], [1484.4, 887.8], [1540, 897], [1584.4, 910], [1595.6, 914.4], [1629, 919], [1657.8, 923.3]],
           o2=[[1040, 853.9], [1095.6, 856], [1223, 861], [1306.7, 867], [1429, 881.7], [1484, 889], [1540, 900.5], [1573, 910.5], [1595.6, 914.4], [1629, 917.8], [1656.7, 920]])


def m1_duvets():
    """the default and the second duvet carried the pillow bottoms, a button and headboard shade above their top edge: taken off along the edge itself"""
    c = cfg(MB1)
    mat = [[1658, 905.5], [1679, 909], [1698, 918], [1704, 927], [1702, 1016], [1690, 1032]]
    for k in ('d', 'o2'):
        s = k + '-bedding'
        L, S = old(c, s)
        L = np.float32(L)
        S = np.float32(S)
        E = raw(MB1, s)
        ln = np.interp(Xg[0], *np.float32(DUV[k]).T)[None].repeat(H, 0)
        ln = ln + 1.5 * np.clip((Xg - 1040) / 60, 0, 1)
        ln = np.where(Xg > 1657.5, np.interp(Xg[0], *np.float32(mat[:4]).T)[None], ln)
        up = np.clip(Yg - ln + .5, 0, 1) * np.where((Yg < 1035) & (Yg > 900), np.clip(1704 - Xg, 0, 1), 1)
        up = np.where(Xg < 1040, np.where((Xg > 850) & (Yg < 846), 0, 1), up)
        near = np.clip((18 - (Yg - ln)) / 6, 0, 1) * (Xg > 1040) * (Xg < 1658) * (Yg > ln - 2)
        L[..., :3] = L[..., :3] * (1 - near[..., None]) + E * near[..., None]
        L[..., 3] = np.minimum(np.where(near > 0, np.maximum(L[..., 3], 255 * near * (Yg > ln)), L[..., 3]), up * 255)
        S = np.where((up < 1) | ((Xg > 1640) & (Yg < 1035)), 255, S)
        S = np.where((Xg < 1110) & (Xg > 1035) & (Yg < 856), 255, S)
        put(MB1, s, L, S, 'the pillow bottoms, a button and the headboard shade that were baked above the top edge are taken off')
    for s in ('d-throw', 'o2-throw'):
        L, S = old(c, s)
        a = L[..., 3] / 255.
        m = cv2.dilate((L[..., 3] > 100).astype(np.uint8), el(3)) > 0
        S = np.where((Xg > 1190) | ((Yg < 960) & (Xg > 470)), 255, S).astype(np.float32)
        dr = np.clip(blur(np.roll(a, (7, 5), (0, 1)).astype(np.float32), 4), 0, 1) * .3 * (Xg > 1150)
        a2 = np.where(~m, 0, L[..., 3])
        put(MB1, s, np.dstack([L[..., :3], a2]), S * (1 - dr), 'the same layer; the torn shadow marks beside it are gone')


def m1_bedding():
    P = [[366.7, 964], [389, 942], [489, 923], [600, 909], [711, 892], [844, 878], [933, 862], [1044, 857], [1155.6, 858], [1266.7, 864], [1378, 875.6], [1489, 889], [1578, 904], [1633, 920],
         [1661, 942], [1678, 1009], [1693, 1090], [1644, 1114], [1594, 1131], [1555.6, 1145.6], [1433, 1203], [1322, 1259], [1255.6, 1286.7], [1205.6, 1322], [1198, 1322], [1187, 1286.7],
         [1164.4, 1240], [1089, 1255.6], [933, 1220], [711, 1159], [489, 1098], [364, 1073], [362, 1059], [364, 1009]]
    c = cfg(MB1)
    old(c, 'o3-bedding')
    E = raw(MB1, 'o3-bedding')
    a = refine(E, P, band=10, smooth=1.6)
    ln = np.interp(Xg[0], *np.float32(DUV['d']).T)[None] - .5          # the top edge on the line of the default duvet, so the pillows and the cushions sit on it
    own = np.interp(Xg[0], *np.float32(P[6:15]).T)[None]
    top = (Xg > 1040) & (Xg < 1600) & (Yg < 925)
    w_ = blur((top & (Yg < own + 11)).astype(np.float32), 1)[..., None]
    E = E * (1 - w_) + np.roll(E, -18, 0) * w_
    a = np.where(top, np.clip(Yg - np.minimum(ln, own) + .5, 0, 1), a)
    q = lab(E)
    q[..., 1] = q[..., 1] * .8 + .6
    q[..., 2] = q[..., 2] * .62
    q[..., 0] = np.clip(q[..., 0] - 2.0, 0, 98)
    S = ED.contact_shadow(np.dstack([E, a * 255]).clip(0, 255).astype(np.uint8), np.full((H, WD), 255, np.uint8), .35, .2, 10).astype(np.float32)
    dr = np.clip(blur(np.roll(a, (9, 4), (0, 1)), 6), 0, 1) * .4
    put(MB1, 'o3-bedding', rgba(bgr(q), a), S * (1 - dr), 'cut again from the raw return: a whole hem, no slits; the tone nearer to the SKU photo (less yellow)')


def m1_throw():
    P = [[361, 971], [378, 957], [422, 938], [522, 920], [633, 904], [755.6, 890], [889, 900], [1044, 910], [1200, 923], [1322, 945.6], [1411, 973], [1444, 1006.7], [1478, 1073], [1494, 1129],
         [1510, 1164], [1478, 1176.7], [1378, 1212], [1300, 1251], [1244, 1279], [1200, 1313], [1192, 1306.7], [1178, 1262], [1155.6, 1195.6], [1133, 1140], [1100, 1106.7], [1044, 1084],
         [933, 1056.7], [822, 1029], [711, 1012], [600, 995.6], [489, 975.6], [411, 968], [372, 973]]
    c = cfg(MB1)
    old(c, 'o3-throw')
    E = raw(MB1, 'o3-throw')
    a = refine(E, P, band=7, smooth=1.4)
    a = np.where(blur(poly(P, 0), 5) > .98, 1, a)
    dr = np.clip(blur(np.roll(a, (7, 5), (0, 1)), 4), 0, 1) * .42
    dr = np.maximum(dr, np.clip(blur(np.roll(a, (14, 9), (0, 1)), 9), 0, 1) * .25)
    put(MB1, 'o3-throw', rgba(E, a), 255 * (1 - dr), 'cut again from the raw return: one solid blanket')


# ------------------------------------------------------------------ modern-country bath B2
def fall(a, right, floor_y, top=0, foot=.34):
    """the shade of a hanging cloth: soft on the wall to its right, short on the floor under the hem"""
    w = np.clip(blur(np.roll(a, 22, 1), 13), 0, 1) * .30 * np.clip((Xg - right) / 6 + 1, 0, 1) * np.clip((Yg - top) / 80, 0, 1)
    f = np.clip(blur(np.roll(a, (15, 16), (0, 1)), 9), 0, 1) * foot
    k = np.clip((Yg - floor_y) / 8, 0, 1)
    return 255 * (1 - (w * (1 - k) + f * k))


def mc_curtain():
    """the default curtain: the return of 2026-12-26 had the first mat behind the sheer cloth and its cut kept that mat, the floor and wall strips.
    That return is not in the repo any more, so the lower part of the cloth is drawn again from the clean cloth above it, 20% sheer: the real mat shows through"""
    s = 'd-shower-curtain'
    c = cfg(MC2)
    L, _ = old(c, s)
    L = np.float32(L)
    right = np.interp(Yg[:, 0], [268, 700, 1302], [1041.5, 1048, 1054.5])[:, None]
    hem = [[1054.5, 1302], [1040, 1312], [1010, 1327], [1008.5, 1345], [1006, 1353], [990, 1354.5], [960, 1353], [942, 1350], [941.5, 1368], [935, 1375], [920, 1376], [900, 1372], [880, 1368],
           [874, 1367], [873.5, 1392], [862, 1400], [845, 1401], [830, 1396], [806, 1388], [803.5, 1412], [795, 1424], [780, 1425], [760, 1419], [730, 1412], [728.5, 1440], [722, 1450],
           [700, 1456], [690, 1454], [665, 1446], [645, 1446], [628, 1452], [622, 1462], [617, 1472], [600, 1481], [580, 1486], [560, 1488], [535, 1479], [510, 1464], [480, 1446], [455.5, 1430]]
    cloth = poly([[455.5, 1430], [457, 1300], [460, 1230], [460, 1000], [1052, 1000], [1054.5, 1302]] + hem[1:-1], .6)
    y0 = np.interp(Xg[0], [456, 600, 760, 1060], [1335, 1280, 1248, 1300])[None].repeat(H, 0)
    lean = np.interp(Xg, [456, 600], [-.045, 0])                              # the left edge leans out as it falls
    sy = np.where(Yg > y0, 2 * y0 - Yg, Yg).astype(np.float32)
    sx = (Xg - lean * (Yg - sy)).astype(np.float32)
    src = cv2.remap(L[..., :3], sx, sy, cv2.INTER_CUBIC)
    lo = blur(src, 1.2, 40)                                                   # the long slubs of the mirrored part are softened, the weave stays
    src = src * .72 + lo * .28 + (src - blur(src, 1.2)) * .25
    w = np.clip((Yg - y0 + 8) / 16, 0, 1)[..., None]
    rgb = L[..., :3] * (1 - w) + src * w
    # the double hem, 15 px, a stitch line above it
    d = cv2.distanceTransform((cloth > .5).astype(np.uint8), cv2.DIST_L2, 5)
    pts = np.float32(hem)
    line = np.zeros((H, WD), np.uint8)
    cv2.polylines(line, [np.round(pts).astype(np.int32)], False, 1, 1)
    d = cv2.distanceTransform(1 - line, cv2.DIST_L2, 5)
    h = np.clip((15 - d) / 1.5, 0, 1) * (cloth > .5)
    st_ = np.exp(-((d - 15.5) / 1.1) ** 2)
    rgb = rgb * (1 - .045 * h - .05 * st_)[..., None]
    sheer = np.clip((Yg - y0) / 45, 0, 1)
    a = cloth * (1 - sheer * (.20 - .10 * h))
    a = np.where(Yg < 1100, L[..., 3] / 255, a)
    a = a * np.where(Yg > 262, np.clip(right - Xg + .5, 0, 1), 1)
    side = np.interp(Yg[:, 0], [128, 200, 300, 1230, 1430], [514, 506, 501, 460, 455.5])[:, None]
    a = a * np.where(Yg > 215, np.clip(Xg - side + .5, 0, 1), 1)
    a = np.where((Yg < 1000) & (Yg > 230), np.maximum(a, np.clip(right - Xg - 1, 0, 1) * np.clip(Xg - side - 2, 0, 1) * (Yg > np.interp(Xg, [510, 1041], [140, 272]))), a)
    put(MC2, s, rgba(rgb, a), fall(a.astype(np.float32), right, np.interp(Xg, [456, 754, 1100], [1360, 1262, 1348]), 270),
        'the old mat, the floor and the torn wall strips are taken out; the lower cloth drawn again from its own weave, slightly sheer')


def mc_curtain2():
    s = 'o2-shower-curtain'
    c = cfg(MC2)
    L0, _ = old(c, s)
    E = raw(MC2, s)
    M = [[513, 128], [530, 131], [582, 142], [634, 158], [672, 168], [715, 181], [756, 191], [797, 201], [829, 210], [866, 221], [899, 229], [930, 237], [956, 245], [998, 257], [1034, 264],
         [1034, 300], [1040, 620], [1049, 1000], [1055, 1312], [1010, 1322], [1009, 1340], [985, 1346], [945, 1339], [944, 1360], [925, 1367], [874, 1362], [874, 1382], [855, 1390], [805, 1384],
         [805, 1406], [785, 1414], [731, 1402], [731, 1432], [700, 1442], [640, 1434], [628, 1450], [610, 1466], [570, 1472], [530, 1476], [478, 1488], [468, 1490], [482, 1100], [495, 640],
         [508, 300], [514, 165]]
    a = poly(M, .6)
    T = [[468, 1484], [470, 1500], [484, 1500], [492, 1511], [510, 1513], [533, 1507], [562, 1504], [587, 1504], [608, 1501], [630, 1492], [642, 1476], [660, 1464], [676, 1469],
         [697, 1470], [717, 1467], [738, 1459], [745, 1440], [780, 1442], [806, 1439], [826, 1417], [866, 1416], [881, 1408], [905, 1393], [927, 1393], [953, 1384], [972, 1369], [992, 1370],
         [1013, 1367], [1020, 1351], [1047, 1342], [1064, 1336], [1060, 1310], [1040, 1300], [900, 1330], [700, 1400], [500, 1470]]
    # the tassels of the two sides stand before the green wall: told apart by light; those of the hem keep the few px of mat and tile between them
    q = lab(blur(E, .6))
    g = np.float32(W.all_defaults(c, {'shower-curtain': '__none__'}))
    wall = lab(blur(g, 6))
    lt = np.clip((q[..., 0] - np.minimum(wall[..., 0], 62) - 7) / 9, 0, 1)
    sideL = np.interp(Yg[:, 0], [130, 300, 640, 1100, 1490], [514, 508, 495, 482, 468])[:, None]
    sideR = np.interp(Yg[:, 0], [264, 620, 1000, 1312], [1034, 1040, 1049, 1055])[:, None]
    band = ((Xg < sideL + 2) & (Xg > sideL - 22) & (Yg > 150) & (Yg < 1345)) | ((Xg > sideR - 2) & (Xg < sideR + 13) & (Yg > 262) & (Yg < 1325))
    rw = np.stack([np.median(q[max(y - 6, 0):y + 7, int(sideR[y, 0]) + 16:int(sideR[y, 0]) + 26, 0]) for y in range(H)])[:, None]
    ltR = np.clip((q[..., 0] - rw - 3.5) / 7, 0, 1)
    tas = np.where(Xg > 800, ltR, lt) * band
    lowl = np.zeros((H, WD), np.float32)
    for (tx, ty), (bx, by), (rx, ry) in (((471, 1348), (458.7, 1367), (470, 1371)), ((470, 1372), (454, 1393), (468.7, 1396)), ((469, 1398), (453.7, 1418), (468, 1422)),
                                         ((468, 1425), (455, 1445), (466.7, 1447)), ((468, 1450), (454.7, 1469), (465, 1472)), ((468, 1475), (455.7, 1494), (465.3, 1496)),
                                         ((476, 1491), (467, 1518), (480.5, 1521))):
        lowl = np.maximum(lowl, poly([[tx - 2, ty], [tx + 2, ty], [tx + 2, ty + 8], [rx + .5, (ty + ry) / 2 + 4], [rx, ry], [(bx + rx) / 2, by + 3], [bx, by], [(tx + bx) / 2 - 1, (ty + by) / 2 - 1]], .8))
    band_ = poly(T, 1.4)
    a = np.maximum(np.maximum(a, tas), np.maximum(band_, lowl))
    S = fall(a.astype(np.float32), sideR, np.interp(Xg, [456, 754, 1100], [1360, 1262, 1348]), 270, .13)
    pole = (Yg < 212) & (Xg > 775) & (Xg < 825)
    a = np.where(pole, np.maximum(a, L0[..., 3] / 255. * (np.abs(Xg - 799) < 14)), a)
    rgb = np.where((pole & (a > 0))[..., None] & (L0[..., 3:] > 0), np.float32(L0[..., :3]), E)
    put(MC2, s, rgba(rgb, a), S,
        'cut again from the raw return: the cloth, its rings and tassels; the green wall patches and the torn shade are gone, a soft shade on the wall')


ITEMS = {k: v for k, v in globals().items() if callable(v) and k[:3] in ('b1_', 'b2_', 'm0_', 'm1_', 'mc_')}
if __name__ == '__main__':
    for a in sys.argv[1:]:
        ITEMS[a]()
