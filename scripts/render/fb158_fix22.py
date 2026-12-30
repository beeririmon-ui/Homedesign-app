"""fb158_fix22.py ($0): the last code fixes of QA round 22, made from the published layers of round 21 (hand-over FOR-QA-FB158-4) -> $W158/opt/<n>.
fb158_fix22.py <C13|C21|C26|61|90|91|115|116> ..
Covers: only the cloth stays in the layer, its rim in the colour of the cloth inside; the room behind it is whole."""
import glob

from fb158_mend import polys
from fb158_near import softshadow
from fb158_lib import *  # noqa: F401,F403

PUB = {r['n']: r for r in json.load(open(f'{REPO}/status/render-fb148-verdicts.json', encoding='utf-8'))['FOR-QA-FB158-4']['rows'] if r.get('n')}
el = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1,) * 2)  # noqa: E731
lab = lambda a: cv2.cvtColor(np.float32(a[..., :3] / 255.), cv2.COLOR_BGR2LAB)  # noqa: E731


def published(n):
    return tuple(cv2.imread(f'{REPO}/{PUB[n][a]}', -1) for a in ('layer', 'shadow'))


def nearest(C, k):
    """px outside k take the colour of the nearest px inside"""
    _, lb = cv2.distanceTransformWithLabels(1 - k, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    yx = np.argwhere(k > 0)
    lut = np.zeros((lb.max() + 1, 2), np.int32)
    lut[lb[yx[:, 0], yx[:, 1]]] = yx
    nn = lut[lb]
    return np.where((k > 0)[..., None], C, cv2.GaussianBlur(np.float32(C[nn[..., 0], nn[..., 1]]), (0, 0), .7))


def put(n, L, S, **k):
    p = f'{SC}/opt/{n}'
    os.makedirs(p, exist_ok=True)
    L = np.clip(L + .5, 0, 255).astype(np.uint8)
    L[L[..., 3] < 3] = 0
    cv2.imwrite(p + '/layer.png', L)
    cv2.imwrite(p + '/shadow.png', S)
    print(n, 'alpha px', int((L[..., 3] > 0).sum()))


def fb158_shadow(f, slot, tag):
    g = glob.glob(f'{frame(f)["root"]}/fb158/shadows/{frame(f)["fr"]}/{slot}/*--{tag}.png')
    return im(g[0]) if g else None


def cloth(n, e, g, keep=(), hard=(), sh=0):
    """green cloth: told by its colour; e px off the rim, g px on again; keep: polygons that stay as they are (sheet and pillow); hard: e, g there"""
    L, S = published(n)
    l_ = lab(cv2.GaussianBlur(L, (0, 0), .8))
    m = ((l_[..., 1] < -2.6) & (L[..., 3] > 127)).astype(np.uint8)
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, el(3)), cv2.MORPH_OPEN, el(2))
    k, cc, st, _ = cv2.connectedComponentsWithStats(m)
    m = np.isin(cc, [i for i in range(1, k) if st[i, 4] > 500]).astype(np.uint8)
    inv, cc, st, _ = cv2.connectedComponentsWithStats(1 - m)
    m |= np.isin(cc, [i for i in range(1, inv) if st[i, 4] < 1500]).astype(np.uint8)
    K = cv2.erode(m, el(e))
    a = cv2.dilate(cv2.morphologyEx(K, cv2.MORPH_OPEN, el(3)), el(g))
    if hard:
        z = polys(hard[0]) > .5
        K2 = cv2.erode(m, el(hard[1]))
        K, a = np.where(z, K2, K), np.where(z, cv2.dilate(K2, el(hard[2])) & m, a)
    a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 1.6)
    a = np.clip((a - .5) * 2.2 + .5, 0, 1)
    C = nearest(L[..., :3].astype(np.float32), K)
    o = np.dstack([C, a * 255])
    if keep:
        w = polys(keep, .8) * (1 - a) * L[..., 3] / 255
        A = a + w
        o = np.dstack([(C * a[..., None] + L[..., :3] * w[..., None]) / np.maximum(A, 1e-3)[..., None], A * 255])
    if sh:          # the old shadow was cut for the old outline: a soft one under the edge of this cloth, none on the bars of the foot
        S = softshadow(o[..., 3] / 255, ((1, 2, 2, .3), (2, 4, 3, .34), (3, 8, 8, .22)))
        S = np.uint8(255 - (255 - S.astype(np.float32)) * polys([[(480, 1130), (560, 1165), (1236, 1290), (1236, 1480), (480, 1480)]], 3) + .5)
    return o, S


def r61():
    L, _ = published(61)
    return L.astype(np.float32), fb158_shadow('master.warm-modern', 'cushions', 'w0_cushion1')


def C21():
    o, S = cloth('C21', 5, 1)
    o[..., 3] *= 1 - polys([[(780, 1000), (808, 1008), (806, 1016), (792, 1037), (780, 1042)], [(1884, 970), (1884, 981), (1900, 987), (1920, 1000), (1942, 1016), (1960, 1012), (1960, 970)]], .6)
    return o, S


def C26():
    return cloth('C26', 4, 1, keep=[[(480, 900), (760, 900), (760, 1000), (600, 1130), (480, 1160)]], hard=([[(1262, 1000), (1640, 1000), (1640, 1290), (1262, 1290)]], 1, 1), sh=1)


def C13():
    L, S = published('C13')
    k = .7937
    l = [(230 + (x - 1512) * k, 960 + y * k) for x, y in [(1536, 720), (1541, 690), (1551, 620), (1566, 555), (1587, 515), (1614, 478), (1652, 425), (1702, 350), (1747, 290), (1787, 243), (1832, 196), (1885, 172), (1955, 139), (2015, 114), (2077, 90), (2132, 71), (2150, 58), (2165, 40), (2180, 25), (2210, 8)]]
    r = [(1850 + (x - 1638) * k, 900 + (y - 718) * k) for x, y in [(1705, 790), (1790, 806), (1815, 822), (1850, 854), (1868, 863), (1930, 887), (1980, 907), (2050, 937), (2109, 967), (2148, 1002), (2208, 1067), (2263, 1132), (2318, 1202), (2353, 1262), (2378, 1322), (2396, 1386), (2406, 1441), (2411, 1512)]]
    a = np.minimum(polys([l + [(850, 900), (1900, 900)] + r + [(2519, 1580), (240, 1580)]], .5), L[..., 3] / 255.)
    q = polys([l + [(850, 900), (1900, 900)] + r + [(2519, 1580), (240, 1580)]])
    C = L[..., :3].astype(np.float32)
    K = cv2.erode((q > .5).astype(np.uint8), el(3))
    z = polys([[(200, 1020), (800, 1020), (800, 1530), (200, 1530)], [(1950, 990), (2520, 990), (2520, 1530), (1950, 1530)]]) > .5
    C = np.where(z[..., None], nearest(C, K), C)
    S2 = fb158_shadow('master.warm-modern', 'bedding', 'w0_bedding1')
    return np.dstack([C, a * 255]), S if S2 is None else S2


STRIPE = {          # the drawn single stripe goes in a second time, px over: [its line, (dx, dy)]
    90: [([(1977, 1306.5), (1946.8, 1328.5), (1926, 1342.5), (1913.4, 1357.7), (1907.7, 1374.8), (1908, 1390), (1911.5, 1400.5)], (8, 2)), ([(1914.6, 1405), (1905.9, 1420), (1904, 1435.4), (1907.7, 1454.4)], (8, 2))],
    91: [([(2376, 826), (2456.8, 830), (2502, 833), (2547, 840.6)], (1.6, -11.8)), ([(2371, 878.6), (2456.8, 884.6), (2502, 889), (2541, 898)], (-1.5, 11.6)), ([(2318, 1143.6), (2381, 1156), (2411, 1162.6), (2439, 1170.6)], (2, -11))],
    115: [([(1142, 996.6), (1195, 1008), (1219, 1010.6), (1252.5, 1020.6), (1299, 1030)], (2, -11.5))],
    116: [([(2293, 1121), (2345.8, 1136), (2372, 1142), (2403, 1148)], (2.3, -12.4)), ([(2468, 1168), (2501, 1173.4)], (2.3, -12.4))],
}


def stripes(n):
    L, S = published(n)
    C = L[..., :3].astype(np.float32)
    g = cv2.GaussianBlur(C, (0, 0), .4).mean(2)
    base = cv2.GaussianBlur(cv2.morphologyEx(np.where(L[..., 3] > 200, g, 255).astype(np.float32), cv2.MORPH_CLOSE, el(6)), (0, 0), 3)
    r = np.clip(g / np.maximum(base, 1), 0, 1)
    r = np.where(L[..., 3] > 200, r, 1)
    F = C.copy()
    for line, (dx, dy) in STRIPE[n]:
        m = np.zeros((H, WD), np.uint8)
        cv2.polylines(m, [np.int32(np.float32(line) * 8)], False, 255, 9, cv2.LINE_AA, 3)
        q = 1 - (1 - np.clip((r - .12) / .75, 0, 1)) * cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), .6)
        # where the drawn line is cut off at the rim of the towel, the copy goes on with its own mean depth
        w = lambda x, y: cv2.warpAffine(np.float32(q0), np.float32([[1, 0, x], [0, 1, y]]), (WD, H), flags=cv2.INTER_LINEAR, borderValue=1)  # noqa: E731
        q0, h = q, (0 if n == 90 else .2)
        q = np.minimum(w(dx, dy), w(dx - 3, dy - 3 * h)) if h else w(dx, dy)
        q[:, {115: 1299, 116: 2500}.get(n, WD):] = 1          # not on the drop behind
        q = 1 - (1 - q) * 1.08
        q = np.clip(q, 0, 1)
        F = F * q[..., None] + np.float32([32, 30, 28]) * (1 - q[..., None])
    return np.dstack([F, L[..., 3].astype(np.float32)]), S


A148 = f'{REPO}/assets/renders/fb148-2026-12-25'
BACK = {          # open rows of older rounds (backlog FB150-R15-L): old file -> new file with --fix22
    'bowl': 'boho-work/{}/W0/shelf-object/bowl-aliexpress-kiln-corrugated-raw-rim-bowl-23--fix15.png',
    'jug0': 'modern-country-master/{}/MB0/shelf-vase-left/vase-cj-relief-milk-jug-large--fix15.png',
    'jug1': 'modern-country-master/{}/MB1/shelf-vase-left/vase-cj-relief-milk-jug-large--fix15.png'}


def back(k):
    L, S = (cv2.imread(f'{A148}/{BACK[k].format(a)}', -1) for a in ('layers', 'shadows'))
    if k == 'bowl':          # its foot whole on the shelf
        M = np.float32([[1, 0, -60], [0, 1, 0]])
        return cv2.warpAffine(L, M, (WD, H)), cv2.warpAffine(S, M, (WD, H), borderValue=(255,) * 4)
    # the jug of the same SKU that passed in round 18 (footed, narrow waist), at the height and on the line of the old one
    J = cv2.imread(f'{A148}/modern-country-work/layers/W0/shelf-vase/vase-cj-relief-milk-jug-large--fix18.png', -1).astype(np.float32)
    ys, xs = np.nonzero(J[..., 3] > 127)
    f, cx, base, sl, h = {'jug0': ('master.modern-country', 2312, 335.5, 0., 155), 'jug1': ('master-mb1.modern-country', 2122, 271, -.085, 164)}[k]
    r = h / (ys.max() + 1 - ys.min())
    j0 = (xs[ys > ys.max() - 6].min() + xs[ys > ys.max() - 6].max()) / 2
    P = J.copy()
    P[..., :3] *= P[..., 3:] / 255
    P = cv2.GaussianBlur(P, (0, 0), .42 / r)
    P = cv2.warpAffine(P, np.float32([[r, 0, cx - r * j0], [0, r, base + (4 if sl else 0) - r * (ys.max() + 1)]]), (WD, H), flags=cv2.INTER_LINEAR)
    a = P[..., 3] / 255
    C = P[..., :3] / np.maximum(a, .004)[..., None]
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    cut = np.clip(base + sl * (xx - cx) - yy + .5, 0, 1)
    a = a * cut
    R_ = im(frame(f)['wheels']['shelf-vase-right']['vase-cj-relief-milk-jug-large'][0])          # the same jug, approved on the other end of this shelf: its tone
    t, n_ = np.median(lab(R_)[(R_[..., 3] > 250) & (lab(R_)[..., 0] > 45)], 0), lab(np.clip(C, 0, 255))
    m = np.median(n_[a > .95], 0)
    n_ = n_ + (t - m) * [.8, .8, .8]
    n_[..., 0] = np.clip(n_[..., 0], 0, 95)
    C = cv2.cvtColor(np.float32(n_), cv2.COLOR_LAB2BGR).clip(0, 1) * 255
    print(k, 'tone', m.round(1), '->', t.round(1))
    sh = softshadow(a, ((1, 1, 1.6, .4), (15, 5, 8, .24), (4, 3, 4, .12))).astype(np.float32)
    sh = 255 - (255 - sh) * np.clip(base + sl * (xx - cx) - yy + 1.5, 0, 1)
    return np.dstack([C, a * 255]), np.uint8(sh + .5)


r90, r91, r115, r116 = [lambda n=n: stripes(n) for n in (90, 91, 115, 116)]

def record(n):
    """cut.json of a repaired row, from its entry in the manifest"""
    q = PUB[n]
    e = json.load(open(f'{REPO}/{q["manifest"]}', encoding='utf-8'))['wheels'][q['slot']]['sets'][q['product']]
    d = dict(n=n, by='fb158_fix22.py', job=os.path.basename(e['prompt_record'])[6:-5], fit=e.get('fit'))
    if e.get('colour'):
        d.update(sku_lab=e['colour']['sku_lab'], layer_lab=e['colour']['layer_lab'], drawing_of=e['drawing_of'], recoloured=True)
    else:
        d.update(horizon=e['perspective']['horizon_y'], at=e['perspective']['foot'], kind=e['perspective']['body'])
    json.dump(d, open(f'{SC}/opt/{n}/cut.json', 'w'))


def new_rows():
    """the three old rows: files with --fix22 beside the old ones, rows for the hand-over"""
    from fb158_pub import gate
    o = []
    for k, (f, z, sku) in {'bowl': ('work.boho', 70, '12000057617920298'), 'jug0': ('master.modern-country', 74, 'CJJT276753701AZ'), 'jug1': ('master-mb1.modern-country', 84, 'CJJT276753701AZ')}.items():
        q = {a: f'{A148}/{BACK[k].format(a + "s")}'.replace('--fix15', '--fix22') for a in ('layer', 'shadow')}
        old = {a: BACK[k].format(a + 's') for a in q}
        v = {a: cv2.imread(f'{SC}/opt/{k}/{a}.png', -1) for a in q}
        for a in q:
            if not os.path.exists(q[a]):
                cv2.imwrite(q[a], v[a], [cv2.IMWRITE_PNG_COMPRESSION, 9])
            assert np.array_equal(cv2.imread(q[a], -1), v[a]), q[a]
        sl = 'shelf-object' if k == 'bowl' else 'shelf-vase-left'
        g = gate(sl, v['layer'], v['shadow'])
        o.append(dict(id=f'backlog-{k}', room_file=f, frame=frame(f)['fr'], slot=sl, step=f'o2-{sl}', product=os.path.basename(BACK[k]).split('--')[0], sku=sku, action='option', no_default=k != 'bowl', z=z, layer=os.path.relpath(q['layer'], REPO), shadow=os.path.relpath(q['shadow'], REPO), replaces_failed=os.path.relpath(f'{A148}/{old["layer"]}', REPO), edge_ok=g['ok'],
                      what='60 px to the left: the whole foot stands on the shelf' if k == 'bowl' else 'the footed jug with the narrow waist that passed in work.modern-country (round 18), in the cream of the jug at the other end of this shelf', made='scripts/render/fb158_fix22.py'))
        print(k, 'edge', g['ok'], '' if g['ok'] else g)
    return o


if __name__ == '__main__':
    for n in sys.argv[1:]:
        if n in BACK:
            L, S = back(n)
            put(n, np.float32(L), S)
            continue
        put(num := int(n) if n.isdigit() else n, *globals()[n if n[0] == 'C' else 'r' + n]())
        record(num)
