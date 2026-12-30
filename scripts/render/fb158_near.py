"""fb158_near.py ($0): neighbour layers. A clean surface (or a whole tray) from a paid tile goes, px by px, into the topmost layer that shows there, so that every option of the slot above stands on a whole surface.
NEAR: frame -> [dict(tile=(job, id), skip = slots that were off in the tile, area = polygon that may change, onto = the layer that takes px where only the plate shows, tray = slot whose own layer is made again)]
near(f) -> {slot: (layer, shadow)} for picture(swap=..); files in $W158/near/<frame>/."""
from fb158_lib import *  # noqa: F401,F403

NEAR = {
    'living-room.boho': [dict(pare='bowl', px=2, what='the pale fringe of the old background off the bowl'), dict(erase='candle-holders', area=[[1560, 1238], [1588, 1228], [1599, 1205], [1660, 1180], [1660, 1290], [1500, 1290], [1500, 1244], [1540, 1244]], what='the white patch beside the candlestick, which its layer carried'),
                         dict(tile=('c1', 'boho-table'), skip=('tray', 'bowl'), area=[[1505, 1180], [1880, 1190], [1885, 1240], [1870, 1296], [1505, 1280]], onto='fixed-furniture'),
                         dict(tile=('c2', 'boho-tray'), skip=('bowl',), made='tray', P=[(1635.0, 1246.9), (1636.1, 1242.0), (1642.5, 1237.5), (1655.6, 1233.0), (1676.2, 1229.2), (1725.0, 1226.2), (1785.0, 1229.2), (1815.0, 1233.7), (1827.0, 1239.7), (1831.1, 1246.9), (1828.5, 1253.2), (1815.0, 1261.1), (1788.7, 1269.7), (1773.7, 1272.0), (1725.0, 1270.5), (1683.7, 1265.6), (1653.7, 1259.2), (1638.7, 1252.5)])],
    'living-room.modern-country': [dict(tile=('c1', 'mc-table'), skip=('tray', 'bowl'), area=[[1166, 1165], [1430, 1165], [1430, 1294], [1166, 1294]], onto='fixed-furniture'),
                                   dict(tile=('c1', 'mc-tray'), skip=('bowl',), made='tray', scale=(1.15, 1305, 1249), solid=('scallop23', [(1305, 1252, 657, 0)]))],
    'living-room.japandi': [dict(file='curtains', layer='fb154/layers/M0-J/curtains/curtains-aliexpress-linen-blend-s-fold-180502-whole--fix17.png', shadow='fb154/shadows/M0-J/curtains/curtains-aliexpress-linen-blend-s-fold-180502-whole--fix17.png', what='the whole curtain of fb154 (waits on QA there)'),
                            dict(file='vase', layer='fb154/layers/M0-J/vase/vase-cj-black-matte-stoneware-jar-30-style4--fix17.png', shadow='fb154/shadows/M0-J/vase/vase-cj-black-matte-stoneware-jar-30-style4--fix17.png', what='the clean twigs of fb154 (waits on QA there)'),
                            dict(trim='candle-holders', what='the candles and their dishes alone, without the pieces of sofa and table their layer carried',
                                 P=[[(1177.5, 1186.5), (1182, 1184.8), (1194, 1183.8), (1208, 1184.8), (1214, 1187.5), (1214.3, 1241), (1221, 1243), (1227, 1246.5), (1222, 1253), (1212.5, 1257), (1212.5, 1261.5), (1203.5, 1261.5), (1201, 1257.5), (1180, 1256.8), (1176.5, 1260), (1172.5, 1258), (1171, 1254.5), (1165.5, 1249.5), (1165, 1246), (1171, 1242.5), (1177.5, 1241)],
                                    [(1252.5, 1199), (1258, 1197), (1270, 1196), (1282, 1197), (1287, 1200), (1287.3, 1243.5), (1296, 1245.5), (1302.5, 1249.5), (1298, 1254.5), (1291, 1258), (1291, 1262.5), (1283, 1262.5), (1281, 1261), (1265, 1260), (1254, 1259), (1253, 1262.5), (1249.5, 1262), (1249, 1258), (1243, 1253.5), (1240.5, 1249), (1246, 1244.5), (1252.5, 1243)]],
                                 glow=[(1195.5, 1178, 5.5, 9), (1268, 1190.5, 5.5, 8.5)]),
                            dict(tile=('c1', 'ja-table'), skip=('tray', 'candle-holders'), area=[[1100, 1140], [1390, 1140], [1390, 1300], [1100, 1300]], onto='fixed-furniture'),
                            dict(tile=('c6', 'ja-tray'), skip=('candle-holders',), made='tray', P=[(1146.8, 1262), (1148, 1258.5), (1172, 1251.5), (1178, 1250.5), (1316, 1254), (1322, 1255.5), (1324.5, 1260), (1324, 1264.5), (1307, 1275.5), (1302, 1277), (1298, 1276.8), (1153, 1271), (1148, 1269.5)])],
    'living-room.mediterranean': [dict(tile=('c2', 'med-table'), skip=('tray', 'candle-holders', 'bowl'), area=[[1520, 1200], [1810, 1225], [1815, 1376], [1520, 1352]], onto='fixed-furniture'),
                                  dict(tile=('c6', 'med-tray2'), skip=('candle-holders', 'bowl'), made='tray', scale=(.75, 1588, 1309), P=[(1480 + .3125 * x, 1180 + .3125 * (y - 727)) for x, y in [(203, 1130), (213, 1115), (235, 1098), (280, 1085), (345, 1081), (450, 1084), (900, 1112), (940, 1124), (962, 1145), (966, 1165), (962, 1190), (940, 1212), (895, 1228), (830, 1234), (760, 1234), (270, 1192), (225, 1172), (206, 1150)]])],
    'dining-d2.modern-country': [dict(tile=('c3', 'mcd2-board'), skip=('cutting-boards',), auto=9, area=[[562, 568], [790, 568], [790, 772], [562, 772]]),
                                 dict(tile=('c3', 'mcd2-counter'), skip=('counter-vessel', 'paper-towel-holder'), auto=9, area=[[1330, 580], [1575, 580], [1575, 776], [1330, 776]]),
                                 dict(tile=('c3', 'mcd2-shelf'), skip=('open-shelf-ceramics',), auto=9, area=[[416, 345], [530, 345], [530, 461], [416, 461]])],
    'dining.modern-country': [dict(tile=('c3', 'mcd1-table'), skip=('bowl',), auto=9, area=[[930, 785], [1175, 785], [1175, 905], [960, 905]]),
                              dict(tile=('c3', 'mcd1-table'), skip=('centerpiece-vase',), auto=9, area=[[795, 548], [970, 548], [970, 938], [790, 938]]),
                              dict(tile=('c3', 'mcd1-table'), skip=('candle-holders',), auto=9, area=[[595, 690], [812, 690], [812, 956], [595, 956]])],
    'master.warm-modern': [dict(tile=('c4', 'wm0-pillow'), skip=('cushions',), auto=9, area=[[1235, 762], [1602, 762], [1602, 928], [1235, 928]])],
    'master-mb1.warm-modern': [dict(tile=('c4', 'wm1-pillow'), skip=('cushions',), auto=7, area=[[1300, 690], [1580, 690], [1580, 868], [1300, 850]])],
    'dining-d2.nordic': [dict(tile=('c4', 'nd2-shelf'), skip=('open-shelf-ceramics',), auto=5, area=[[376, 346], [515, 346], [545, 457], [376, 457]]),
                         dict(tile=('c4', 'nd2-sink'), skip=('sink-set',), auto=9, area=[[478, 650], [560, 650], [560, 760], [478, 760]])],
    'dining.nordic': [dict(tile=('c5', 'nd1-table'), skip=('centerpiece-vase',), auto=9, area=[[770, 460], [1060, 460], [1060, 898], [770, 898]])],
    'dining-d2.japandi': [dict(tile=('k1', 'jd2-wall'), skip=('bowl', 'bowl-pears'), auto=9, area=[[1370, 665], [1440, 665], [1450, 720], [1370, 720]])],
    'dining.japandi': [dict(tile=('k1', 'jd1-wall'), skip=('bowl', 'bowl-pears'), auto=9, area=[[2410, 670], [2510, 670], [2510, 725], [2410, 725]]),
                       dict(tile=('k1', 'jd1-runner'), skip=('candle-holders',), auto=9, area=[[540, 880], [800, 860], [800, 925], [540, 955]])],
    'bath-b1.warm-modern': [dict(tile=('c5', 'wb1-brush'), skip=('toilet-brush',), area=[[1205, 1112], [1330, 1112], [1330, 1308], [1200, 1308]])],
    'boy.warm-modern': [dict(tile=('c5', 'boy-basket'), skip=('toy-basket',), area=[[690, 1185], [1060, 1185], [1060, 1525], [690, 1525]])],
    'girl.warm-modern': [dict(tile=('c5', 'girl-basket'), skip=('toy-basket',), area=[[670, 1015], [1080, 1015], [1080, 1525], [670, 1525]])],
}
_n, _w = {}, {}
BACKDROP = ('dining-d2.modern-country', 'dining.modern-country', 'dining-d2.nordic', 'dining.nordic', 'dining-d2.japandi', 'dining.japandi')      # the repaired surface travels in the layer of the option: plate and defaults stay as they are


def tilepic(job, k):
    """a paid tile on the canvas (float BGR) and its box"""
    t = next(t for t in json.load(open(f'{SC}/edit/{job}/tiles.json')) if t['id'] == k)
    x0, y0, x1, y1 = t['box']
    o = np.zeros((H, WD, 3), np.float32)
    o[y0:y1, x0:x1] = cv2.imread(f'{SC}/edit/{job}/{k}.png').astype(np.float32)
    return o, (x0, y0, x1, y1)


def poly(p, soft=2.):
    m = np.zeros((H, WD), np.uint8)
    cv2.fillPoly(m, [np.int32(p)], 255)
    return cv2.GaussianBlur(cv2.erode(m, np.ones((5, 5), np.uint8)), (0, 0), soft).astype(np.float32) / 255


def fill(d, known):
    """a smooth field that equals d where known, carried on between (push and pull over halves)"""
    if min(d.shape[:2]) < 6:
        n = known.sum()
        return np.broadcast_to((d * known[..., None]).sum((0, 1)) / max(n, 1e-6), d.shape).astype(np.float32)
    h, w = d.shape[:2]
    k = cv2.GaussianBlur(known, (0, 0), 1.)
    q = cv2.GaussianBlur(d * known[..., None], (0, 0), 1.)
    k2, q2 = cv2.resize(k, (w // 2, h // 2), interpolation=cv2.INTER_AREA), cv2.resize(q, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    lo = fill(q2 / np.maximum(k2, 1e-6)[..., None] * (k2 > 1e-4)[..., None], (k2 > 1e-4) * np.minimum(k2 * 4, 1).astype(np.float32))
    lo = cv2.resize(lo, (w, h), interpolation=cv2.INTER_LINEAR)
    a = np.clip(k * 1.0, 0, 1)[..., None]
    o = lo * (1 - a) + q / np.maximum(k, 1e-6)[..., None] * a
    return np.where(known[..., None] > .9, d, o).astype(np.float32)


def local_tone(T, B, w, thr=60, ring=5):
    """the tile meets the room at the edge of the area with no step: the difference on a thin ring just outside it is carried on smoothly inside"""
    m = (w > .01).astype(np.uint8)
    r = (cv2.dilate(m, np.ones((2 * ring + 1,) * 2, np.uint8)) - m) * (T.sum(2) > 0)
    d = cv2.GaussianBlur(B, (0, 0), 1.2) - cv2.GaussianBlur(T, (0, 0), 1.2)
    k = (r * (np.abs(d).max(2) < thr)).astype(np.float32)
    ys, xs = np.nonzero(cv2.dilate(m, np.ones((41, 41), np.uint8)))
    z = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    o = T.copy()
    o[z] += cv2.GaussianBlur(fill(d[z], k[z]), (0, 0), 3)
    return o


def surface(f, q, swap):
    T, bx = tilepic(*q['tile'])
    B = picture(f, swap=swap, skip=q['skip'], light=False)
    w = poly(q['area']) if 'area' in q else np.zeros((H, WD), np.float32)
    if 'auto' in q:          # the outline of the old layers and a few px round it
        m = np.zeros((H, WD), np.uint8)
        for k in q['skip']:
            m |= (im(row(f, k)['layer'])[..., 3] > 0).astype(np.uint8)
        w = np.maximum(w, cv2.GaussianBlur(cv2.dilate(m, np.ones((2 * q['auto'] + 1,) * 2, np.uint8)).astype(np.float32), (0, 0), 1.2))
    for p in q.get('minus', []):
        w = w * (1 - poly(p, 1.))
    w = w * (cv2.erode((T.sum(2) > 0).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0)
    T = local_tone(T, B, w, q.get('thr', 60))
    for k in q['skip']:
        _w[(f, k)] = np.maximum(_w.get((f, k), 0), w)
    rows = [r for r in frame(f)['rows'] if r['slot'] not in q['skip']]
    zt = min(r['z'] for r in frame(f)['rows'] if r['slot'] in q['skip'])
    low, high = [r for r in rows if r['z'] < zt], [r for r in rows if r['z'] >= zt]
    D = np.ones((H, WD, 3), np.float32)
    get = lambda r: pair_of(f, r['slot'], swap[r['slot']]) if r['slot'] in swap else (im(r['layer']), im(r['shadow']))  # noqa: E731
    sh = lambda S: 1. if S is None else (S.astype(np.float32) / 255)[..., None] if S.ndim == 2 else S[..., :3].astype(np.float32) / 255  # noqa: E731
    for r in high:
        L, S = get(r)
        w = w * (L[..., 3] == 0)
        D = D * sh(S)
    want = B * (1 - w[..., None]) + T * w[..., None]
    left = w > .02
    out = dict(swap)
    for r in sorted(low, key=lambda r: -r['z']):
        L, S = get(r)
        t = left & ((L[..., 3] > 20) | (r['slot'] == q.get('onto')))
        if t.any():
            L = L.copy()
            L[..., :3][t] = np.clip(want / np.maximum(D, .3), 0, 255)[t] + .5
            L[..., 3][t] = 255
            out[r['slot']] = (L, S)
            left &= ~t
        D = D * sh(S)
        if r['slot'] == q.get('onto'):
            left &= False
            break
    if left.any():          # only the plate shows there: a repaired plate
        L = (out['_plate'][0] if '_plate' in out else im(frame(f)['plate'])[..., :3]).copy()
        L[left] = np.clip(want / np.maximum(D, .3), 0, 255)[left] + .5
        out['_plate'] = (L, None)
    return out


def again(f, q, swap):
    """a tray whose layer carried pieces of the old bowl, whole again: cut by what differs from the clean surface"""
    sl = q['made']
    T, _ = tilepic(*q['tile'])
    B = picture(f, swap=swap, skip=q['skip'] + (sl,), light=False)
    old, S = im(row(f, sl)['layer']), im(row(f, sl)['shadow'])
    k_ = ((T.sum(2) > 0) & (np.abs(T - B).max(2) < 25))
    T = np.where(T.sum(2, keepdims=True) > 0, T + np.median((B - T)[k_], 0), 0).clip(0, 255)
    if q.get('scale'):          # to the size of its card
        k, cx, cy = q['scale']
        T = cv2.warpAffine(T, np.float32([[k, 0, cx * (1 - k)], [0, k, cy * (1 - k)]]), (WD, H), flags=cv2.INTER_CUBIC)
    if q.get('solid'):
        from fb158_solids import stand
        A, S = stand(f, *q['solid'])
        a = A[..., 3].astype(np.float32) / 255
    elif q.get('P'):
        m = np.zeros((H * 4, WD * 4), np.uint8)
        k, cx, cy = q.get('scale', (1, 0, 0))
        cv2.fillPoly(m, [np.int32((np.float32(q['P']) * k + [cx * (1 - k), cy * (1 - k)]) * 4)], 255)
        a = cv2.GaussianBlur(cv2.resize(m, (WD, H), interpolation=cv2.INTER_AREA), (0, 0), .6).astype(np.float32) / 255
        S = softshadow(a, ((1, 2, 1.6, .5), (6, 3, 4, .3)))
    else:
        z = cv2.dilate((old[..., 3] > 0).astype(np.uint8), np.ones((q.get('grow', 61),) * 2, np.uint8)) > 0
        d = np.abs(cv2.GaussianBlur(T, (0, 0), .8) - cv2.GaussianBlur(B, (0, 0), .8)).max(2) * z * (T.sum(2) > 0)
        m = cv2.morphologyEx((d > q.get('t', 16)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        n, c, st, _ = cv2.connectedComponentsWithStats(m)
        c = (c == 1 + int(np.argmax(st[1:, 4]))).astype(np.uint8)
        h = cv2.convexHull(cv2.findContours(c, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0][0])
        a = cv2.GaussianBlur(cv2.fillPoly(np.zeros((H, WD), np.uint8), [h], 255), (0, 0), .8).astype(np.float32) / 255
        ys = np.nonzero((a > .5).any(1))[0]
        yy = np.mgrid[0:H, 0:WD][0]
        foot = a * np.clip((yy - (ys.min() + .55 * np.ptp(ys))) / 6, 0, 1)
        S = np.ones((H, WD), np.float32)
        for dx, dy, b_, k in ((1, 2, 1.6, .5), (8, 3, 4, .3)):
            S *= 1 - k * cv2.GaussianBlur(cv2.warpAffine(foot, np.float32([[1, 0, dx], [0, 1, dy]]), (WD, H)), (0, 0), b_)
        S = np.clip(S * 255 + .5, 0, 255).astype(np.uint8)
        S[S > 252] = 255
    L = np.dstack([np.clip(T, 0, 255), a * 255]).astype(np.uint8)
    L[L[..., 3] < 3] = 0
    return dict(swap, **{sl: (L, S)})


def renew(f, q, s):
    """the default piece alone, off the background its layer carried (a pale rim, pieces of wall), with a plain soft shadow: it stands on the repaired surface like every option.
    P: outline by eye, settled within a few px; without P the old outline is the start. sh: [(dx, dy, blur, strength), ..], foot: only the lowest part throws the first one"""
    sl = q['renew']
    L, S = im(row(f, sl)['layer']), im(row(f, sl)['shadow'])
    full = picture(f, light=False)
    m = np.zeros((H, WD), np.uint8)
    for p in q.get('P', []):
        cv2.fillPoly(m, [np.int32(p)], 1)
    if 'P' not in q:
        m = cv2.erode((L[..., 3] > 127).astype(np.uint8), np.ones((3, 3), np.uint8))
    for p in q.get('off', []):
        cv2.fillPoly(m, [np.int32(p)], 0)
    b = q.get('band', 4)
    e = np.ones((2 * b + 1,) * 2, np.uint8)
    if b:
        ys, xs = np.nonzero(m)
        r = (slice(max(ys.min() - 40, 0), ys.max() + 40), slice(max(xs.min() - 40, 0), xs.max() + 40))
        z = np.where(cv2.erode(m, e) > 0, 1, np.where(cv2.dilate(m, np.ones((3, 3), np.uint8)) > 0, np.where(m > 0, 3, 2), 0)).astype(np.uint8)[r].copy()
        cv2.grabCut(np.uint8(full[r]).copy(), z, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
        m[r] = ((z == 1) | (z == 3)).astype(np.uint8)
    a = cv2.GaussianBlur((cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2) > .5).astype(np.float32), (0, 0), .7)
    core = cv2.erode((a > .95).astype(np.float32), np.ones((3, 3)))
    w = cv2.GaussianBlur(core, (0, 0), 1.3)[..., None]
    C = np.where((core > 0)[..., None] | (w < 1e-3), full, cv2.GaussianBlur(full * core[..., None], (0, 0), 1.3) / np.maximum(w, 1e-3))
    s[sl] = (np.clip(np.dstack([C, a * 255]) * (a > .01)[..., None] + .5, 0, 255).astype(np.uint8), softshadow(a, q.get('sh', ((1, 2, 1.6, .5), (9, 3, 5, .3)))))
    return s


def softshadow(a, sh, only=None):
    ys = np.nonzero((a > .5).any(1))[0]
    yy = np.mgrid[0:H, 0:WD][0]
    S = np.ones((H, WD), np.float32)
    for i, (dx, dy, b_, k) in enumerate(sh):
        q = a * np.clip((yy - (ys.max() - max(8, .08 * np.ptp(ys)))) / 4, 0, 1) if i == 0 else a
        S *= 1 - k * cv2.GaussianBlur(cv2.warpAffine(q, np.float32([[1, 0, dx], [0, 1, dy]]), (WD, H)), (0, 0), b_)
    S = np.clip(S * 255 + .5, 0, 255).astype(np.uint8)
    S[S > 252] = 255
    return S


def _near(f):
    if True:
        s = {}
        for q in NEAR.get(f, []):
            if 'file' in q:
                s[q['file']] = tuple(im(os.path.join(frame(f)['root'], q[a])) for a in ('layer', 'shadow'))
                continue
            if 'renew' in q:
                s = renew(f, q, s)
                continue
            if 'trim' in q:
                L, S = s.get(q['trim']) or (im(row(f, q['trim'])['layer']), im(row(f, q['trim'])['shadow']))
                m = np.zeros((H * 4, WD * 4), np.uint8)
                for p in q['P']:
                    cv2.fillPoly(m, [np.int32((np.float32(p) + .5) * 4)], 255)
                m = cv2.GaussianBlur(cv2.resize(m, (WD, H), interpolation=cv2.INTER_AREA), (0, 0), .5).astype(np.float32) / 255
                yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
                for x, y, a, b in q.get('glow', []):
                    m = np.maximum(m, np.clip(1.6 - 1.2 * (((xx - x) / a) ** 2 + ((yy - y) / b) ** 2), 0, 1))
                L = L.copy()
                L[..., 3] = np.uint8(L[..., 3] * m + .5)
                L[L[..., 3] < 3] = 0
                s[q['trim']] = (L, S)
                continue
            if 'pare' in q:          # n px off the outline: a pale fringe of the old background
                L, S = s.get(q['pare']) or (im(row(f, q['pare'])['layer']), im(row(f, q['pare'])['shadow']))
                a = L[..., 3].astype(np.float32) / 255
                k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * q['px'] + 1,) * 2)
                L = L.copy()
                L[..., 3] = np.uint8(np.minimum(a, cv2.GaussianBlur(cv2.erode((a > .5).astype(np.float32), k), (0, 0), .7)) * 255 + .5)
                L[L[..., 3] < 3] = 0
                s[q['pare']] = (L, S)
                continue
            if 'erase' in q:
                L, S = s.get(q['erase']) or (im(row(f, q['erase'])['layer']), im(row(f, q['erase'])['shadow']))
                m = np.zeros((H, WD), np.uint8)
                cv2.fillPoly(m, [np.int32(q['area'])], 1)
                L = L.copy()
                L[m > 0] = 0
                s[q['erase']] = (L, S)
                continue
            if not os.path.exists(f'{SC}/edit/{q["tile"][0]}/{q["tile"][1]}.png'):
                continue
            s = again(f, q, s) if 'made' in q else surface(f, q, s)
    return s


PERM = ('living-room.boho', 'living-room.modern-country', 'living-room.japandi', 'living-room.mediterranean')          # their clean layers became new default files (--fix20, fb158_perm.py): no option needs a neighbour there


NOT = ('master.warm-modern', 'master-mb1.warm-modern', 'bath-b1.warm-modern', 'boy.warm-modern')          # QA round 20b: the rows are cleaner without these neighbours


def near(f, build=False):
    if f in (*PERM, *NOT) and not build:
        return {}
    return near_(f)


def near_(f):
    """the clean neighbours of a frame, kept as PNG in $W158/near/<frame> until their recipe changes"""
    if f not in _n:
        import hashlib
        t = [os.path.getmtime(f'{SC}/edit/{q["tile"][0]}/{q["tile"][1]}.png') if 'tile' in q and os.path.exists(f'{SC}/edit/{q["tile"][0]}/{q["tile"][1]}.png') else 0 for q in NEAR.get(f, [])]
        k = hashlib.sha1(repr((NEAR.get(f), t, 2)).encode()).hexdigest()[:12]
        d = f'{SC}/near/{f}'
        if os.path.exists(f'{d}/{k}.json'):
            m = json.load(open(f'{d}/{k}.json'))
            _n[f] = {sl: (cv2.imread(f'{d}/{sl}-l.png', -1), cv2.imread(f'{d}/{sl}-s.png', -1) if b else None) for sl, b in m['slots'].items()}
            for sl in m['w']:
                _w[(f, sl)] = cv2.imread(f'{d}/{sl}-w.png', -1).astype(np.float32) / 255
        else:
            import shutil
            s = _near(f) if f in NEAR else {}
            shutil.rmtree(d, ignore_errors=True)
            os.makedirs(d)
            for sl, (L, S) in s.items():
                cv2.imwrite(f'{d}/{sl}-l.png', L)
                if S is not None:
                    cv2.imwrite(f'{d}/{sl}-s.png', S)
            ws = [a[1] for a in _w if a[0] == f]
            for sl in ws:
                cv2.imwrite(f'{d}/{sl}-w.png', np.uint8(_w[(f, sl)] * 255 + .5))
            json.dump(dict(slots={sl: v[1] is not None for sl, v in s.items()}, w=ws), open(f'{d}/{k}.json', 'w'))
            _n[f] = s
    return dict(_n[f])


if __name__ == '__main__':
    o = []
    for a in sys.argv[2:]:
        f, x0, y0, x1, sk = a.split(':')
        x0, y0, x1 = int(x0), int(y0), int(x1)
        h = (x1 - x0) * 9 // 16
        c = lambda **k: cv2.resize(picture(f, light=False, **k)[y0:y0 + h, x0:x1], (640, 360), interpolation=cv2.INTER_CUBIC)  # noqa: E731
        o.append(np.hstack([c(swap=near(f)), c(swap=near(f), skip=sk.split(','))]))
    if len(o) % 2:
        o.append(o[-1] * 0)
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(o[i:i + 2]) for i in range(0, len(o), 2)]).clip(0, 255).astype(np.uint8), [1, 88])
