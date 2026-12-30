"""fb158_masters.py ($0 but for its tiles): what QA round 19 left open in the master bedrooms, and the torn far end of the three throws of warm-modern MB1. Files in $W158/opt/m-<id>/ (layer.png, shadow.png).
fb158_masters.py make | look <out.jpg>"""
from fb158_bed import settle
from fb158_near import local_tone, near, softshadow, tilepic
from fb158_lib import *  # noqa: F401,F403

MB1, MC1 = 'master-mb1.warm-modern', 'master-mb1.modern-country'
THROW = [(36, 103), (57, 91), (120, 77), (180, 65), (240, 59.6), (312, 61), (360, 63), (420, 73), (480, 82), (555, 86), (639, 91), (722, 102), (778, 106), (822, 119), (878, 131), (917, 149), (939, 175), (955, 209), (970, 239), (978, 278), (960, 290), (900, 318), (833, 345), (833, 320), (822, 281), (800, 231),
         (778, 206), (744, 195), (694, 185.6), (611, 173), (540, 162), (480, 154), (420, 149), (342, 139), (270, 128), (198, 116), (120, 107), (60, 101.6)]


def poly_(P, soft=.6):
    m = cv2.fillPoly(np.zeros((H * 4, WD * 4), np.uint8), [np.int32((np.float32(p) + .5) * 4) for p in P], 255)
    return cv2.GaussianBlur(cv2.resize(m, (WD, H), interpolation=cv2.INTER_AREA), (0, 0), soft).astype(np.float32) / 255


def put(i, L, S):
    d = f'{SC}/opt/m-{i}'
    os.makedirs(d, exist_ok=True)
    L[L[..., 3] < 3] = 0
    cv2.imwrite(d + '/layer.png', L)
    cv2.imwrite(d + '/shadow.png', S)


def get(i):
    return cv2.imread(f'{SC}/opt/m-{i}/layer.png', -1), cv2.imread(f'{SC}/opt/m-{i}/shadow.png', -1)


def pillow1():
    r = row(MC1, 'pillowcases')
    L, S = im(r['layer']).copy(), im(r['shadow'])
    w = poly_([[(1050, 715), (1113.5, 715), (1113.5, 744), (1109, 765), (1104, 783), (1100, 800), (1094.5, 815), (1088, 838), (1082, 849), (1075, 856), (1050, 856)], [(1155, 715), (1168, 715), (1168, 733.5), (1155, 733.5)]])
    L[..., 3] = np.uint8(L[..., 3] * (1 - w) + .5)
    put('c1_pillow1', L, S)


def throw2():
    p = frame(MC1)['wheels']['throw']['throw-cj-cotton-gauze-fringe-200x230-linen']
    N = im(p[0]).astype(np.float32)
    O, S = [cv2.imread(q.replace('--fix18c', ''), -1) for q in p]
    O = O.astype(np.float32)
    w = poly_([[(1384, 1034), (1412, 988), (1434, 984), (1446, 1008), (1457, 1030), (1481, 1053), (1494, 1076), (1501, 1094), (1503, 1112), (1503, 1130), (1416, 1130), (1398, 1085)]], .8)
    a = O[..., 3] / 255
    a2 = np.maximum(a, w)
    # the closed part takes the colour of the third fix and the weave of the whole cloth beside it
    hp = O[..., :3] - cv2.GaussianBlur(O[..., :3], (0, 0), 4)
    hp = cv2.warpAffine(hp, np.float32([[1, 0, 126], [0, 1, 24]]), (WD, H))
    f = cv2.GaussianBlur(N[..., :3], (0, 0), 4) + hp
    k = cv2.GaussianBlur((a > .98).astype(np.float32), (0, 0), 1.2)[..., None]
    k = np.where(w[..., None] > .02, k, 1)
    C = O[..., :3] * k + f * (1 - k)
    off = poly_([[(1499.5, 1070), (1525, 1070), (1525, 1105), (1503.5, 1105)]])
    a2 = a2 * (1 - off)
    d_ = (O[..., :3].sum(2) < N[..., :3].sum(2) - 90) & (np.mgrid[0:H, 0:WD][1] > 1455) & (np.mgrid[0:H, 0:WD][0] > 1040) & (np.mgrid[0:H, 0:WD][0] < 1110)
    d_ = cv2.GaussianBlur(cv2.dilate(d_.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), .8)[..., None]
    C = C * (1 - d_) + f * d_
    put('c1_throw2', np.uint8(np.clip(np.dstack([C, a2 * 255]) + .5, 0, 255)), S)


def pillow0():
    """the two pillows whole behind the cushion: the drawing of FB158-c4 (tile wm0-pillow, cushion off) between their outer thirds, which stay the published px"""
    f = 'master.warm-modern'
    r = row(f, 'pillowcases')
    L, S = im(r['layer']).astype(np.float32), im(r['shadow'])
    T, _ = tilepic('c4', 'wm0-pillow')
    T[913:] = T[912]          # under the turned edge of the duvet
    xx = np.mgrid[0:H, 0:WD][1].astype(np.float32)
    A = poly_([[(1120, 768.5), (1160, 769.5), (1230, 767.5), (1290, 762), (1330, 755), (1342.5, 754), (1336, 787), (1330, 820), (1326.5, 855), (1327.5, 872), (1330.5, 900), (1330, 940), (1120, 940)],
               [(1362, 754), (1378, 754.5), (1390, 760), (1420, 764.5), (1450, 768.5), (1490, 770), (1550, 769), (1600, 768.5), (1625, 767.5), (1625, 940), (1377, 940), (1377, 885), (1379, 867), (1381, 855), (1375, 820), (1368, 785)]], .6)
    w = np.clip((xx - 1140) / 50, 0, 1) * np.clip((1606 - xx) / 14, 0, 1)
    ring = (np.abs(w - .5) < .45) & (L[..., 3] > 250) & (A > .98) & (np.mgrid[0:H, 0:WD][0] < 905)
    for side in (xx < 1366, xx >= 1366):          # each pillow meets its published third in the same tone
        k = ring & side
        T = np.where(side[..., None], T + (np.median((L[..., :3] - T)[k], 0) if k.sum() > 300 else 0), T)
    # the old smear goes on to the right of the drawing: its slow part is taken from the drawing at the seam and dies out over 90 px
    g = lambda v: cv2.GaussianBlur(v, (0, 0), 7)  # noqa: E731
    d = np.median((g(T.astype(np.float32)) - g(L[..., :3]))[:, 1580:1592], 1)
    d = cv2.GaussianBlur(d.astype(np.float32)[:, None], (1, 0), 5) if False else cv2.blur(d.astype(np.float32).reshape(H, 1, 3), (1, 15)).reshape(H, 1, 3)
    d[:775], d[925:] = d[775], d[925]
    L[..., :3] += np.where((xx >= 1570)[..., None], d * np.clip((1690 - xx) / 90, 0, 1)[..., None] ** 1.2, 0)
    a = L[..., 3] / 255 * (1 - w) + A * w
    C = L[..., :3] * (1 - w[..., None]) + T.clip(0, 255) * w[..., None]
    a = a * (np.mgrid[0:H, 0:WD][0] < 945)
    put('w0_pillow', np.uint8(np.clip(np.dstack([C, a * 255]) + .5, 0, 255)), S)


def shadows0():
    """two torn shadows beside the cushion of warm-modern MB0: a wedge in the shadow of both beddings and a loose blot beside the cushion. The cushion gets a soft contact shadow of its own"""
    f = 'master.warm-modern'
    r, c = row(f, 'bedding'), row(f, 'cushions')
    w = poly_([[(1490, 868), (1640, 868), (1660, 935), (1490, 935)]], 2)
    for i, (l_, s_) in enumerate([(r['layer'], r['shadow']), *frame(f)['wheels']['bedding'].values()]):
        S = im(s_).astype(np.float32)
        w_ = w if S.ndim == 2 else w[..., None]
        put(f'w0_bedding{i + 1}', im(l_).copy(), np.uint8(S * (1 - w_) + 255 * w_ + .5))
    L = im(c['layer'])
    a = L[..., 3].astype(np.float32) / 255
    S = 1 - .34 * cv2.GaussianBlur(cv2.warpAffine(a, np.float32([[1, 0, 7], [0, 1, 4]]), (WD, H)), (0, 0), 6)
    S = np.clip(S * 255 + .5, 0, 255).astype(np.uint8)
    S[S > 252] = 255
    put('w0_cushion1', L.copy(), S)


def throws():
    T, (x0, y0, x1, y1) = tilepic('e3', 'mb1-throw')
    big = cv2.imread(f'{SC}/edit/e3/mb1-throw-big.png')
    k = big.shape[1] / 1000
    m = settle(big, THROW, 9, k)
    rr = (x1 - x0) / big.shape[1]
    core = cv2.erode(m, np.ones((3, 3), np.uint8)).astype(np.float32)
    w = cv2.GaussianBlur(core, (0, 0), 2)[..., None]
    c = np.where((core > 0)[..., None] | (w < 1e-3), big, cv2.GaussianBlur(big * core[..., None], (0, 0), 2) / np.maximum(w, 1e-3)).astype(np.float32)
    M = np.float32([[rr, 0, x0], [0, rr, y0]])
    a = cv2.warpAffine(cv2.GaussianBlur(m.astype(np.float32), (0, 0), .5), M, (WD, H))
    c = cv2.warpAffine(c, M, (WD, H), borderMode=cv2.BORDER_REPLICATE)
    S = softshadow(a, ((1, 3, 2.2, .45), (5, 5, 6, .25)))
    lab = cv2.cvtColor(c / 255, cv2.COLOR_BGR2LAB)
    d = row(MB1, 'throw')
    old = im(d['layer'])[..., 3] > 250
    both = (a > .98) & old
    me = np.array([np.median(lab[..., j][both]) for j in range(3)])
    for i, pr, q in (('w1_throw1', d['product'], d['layer']), *[(f'w1_throw{j + 2}', p, v[0]) for j, (p, v) in enumerate(frame(MB1)['wheels']['throw'].items())]):
        l_ = cv2.cvtColor(im(q)[..., :3].astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
        t = np.array([np.median(l_[..., j][both]) for j in range(3)])
        sd = np.array([l_[..., 0][both].std() / max(lab[..., 0][both].std(), 1)])
        n = np.dstack([t[0] + (lab[..., 0] - me[0]) * float(np.clip(sd[0], .8, 1.15)), t[1] * np.clip(lab[..., 1] / me[1], .3, 1.6), t[2] * np.clip(lab[..., 2] / me[2], .3, 1.6)]).astype(np.float32)
        o = np.dstack([np.clip(cv2.cvtColor(n, cv2.COLOR_LAB2BGR), 0, 1) * 255, a * 255])
        put(i, np.uint8(np.clip(o + .5, 0, 255)), S)
        print(i, pr, [round(float(v), 1) for v in t])


if __name__ == '__main__':
    if sys.argv[1] == 'make':
        pillow1(), throw2(), pillow0(), shadows0(), throws()
    if sys.argv[1] == 'look':
        R = []

        def add(f, sw, box, t, skip=()):
            x0, y0, x1 = box
            h = (x1 - x0) * 9 // 16
            q = cv2.resize(picture(f, swap=sw, skip=skip)[y0:y0 + h, x0:x1], (960, 540), interpolation=cv2.INTER_CUBIC).clip(0, 255).astype(np.uint8)
            cv2.putText(q, t, (5, 530), 0, .5, (0, 0, 255), 1)
            R.append(q)
        add(MC1, dict(pillowcases=get('c1_pillow1')), (1030, 690, 1310), 'c1_pillow1')
        add(MC1, dict(throw=get('c1_throw2')), (1100, 880, 1700), 'c1_throw2')
        f = 'master.warm-modern'
        add(f, dict(pillowcases=get('w0_pillow')), (1080, 700, 1660), 'w0_pillow')
        add(f, dict(pillowcases=get('w0_pillow')), (1080, 700, 1660), 'w0_pillow, cushion off', ('cushions',))
        for i in (1, 2, 3):
            for b in (None, *frame(MB1)['wheels']['bedding']):
                add(MB1, dict(throw=get(f'w1_throw{i}'), **({'bedding': b} if b else {})), (460, 780, 1520), f'w1_throw{i} {b}')
        cv2.imwrite(sys.argv[2], np.vstack([np.hstack(R[i:i + 2]) for i in range(0, len(R), 2)]), [1, 90])
