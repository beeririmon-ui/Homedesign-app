"""fb158_cover.py: the plain cotton duvet cover in the rooms of rows C13-C34. One paid edit per room, drawn in burnt orange in every room: against sheet, pillow and frame that colour gives a clean mask; every sold colour is then the same drawing in code, at the colour measured on the photo of the SKU.
The outline is the outline of the default bedding of the room (its alpha, holes closed), its shadow stays: posts, boards and bench in front of the cloth are respected, and nothing beside the bed changes.
fb158_cover.py edit <row> .. [--live] | cut <row> .. | look <out.jpg> <row> .."""
import os

os.environ.setdefault('HD_SCRATCH', os.environ.get('W158', ''))
from fb158_bed import CAST, COL, HOLE, TXT, UP, crop, hexof, src, up
from fb158_edit import sheet
from fb158_mend import polys
from fb158_near import fill, tilepic
from fb158_lib import *  # noqa: F401,F403

BYN = {q['n']: q for q in ORDER}
CAST = dict(CAST, nordic=(.4, 2.6))          # QA: the neutral greys read cold in the warm light of these rooms
TORN = ('master.warm-modern', 'master-mb1.warm-modern', 'boy.warm-modern')
ROOMS = ('C13', 'C14', 'C15', 'C17', 'C19', 'C20', 'C21', 'C22', 'C23', 'C24', 'C26', 'C27', 'C29', 'C31', 'C33')


def tile(n):
    f = BYN[n]['frame']
    x0, y0, x1, y1 = crop(f)
    lab, w = COL['Kumquat']
    return dict(id=n, img=picture(f, skip=up(f), light=False)[y0:y1, x0:x1], box=[x0, y0, x1, y1], text=TXT.format(w=w, hx=hexof(lab), x=HOLE if f in TORN else ''))


def lab_(q):
    return cv2.cvtColor(np.float32(q) / 255, cv2.COLOR_BGR2LAB)


EX = {
    'C14': dict(add=[[(1090, 1475), (1085, 1440), (1150, 1400), (1225, 1365), (1230, 1390), (1105, 1482)], [(893, 1290), (912, 1290), (912, 1425), (893, 1410)], [(775, 837), (800, 831), (862, 829), (862, 850), (780, 851)]]),
    'C21': dict(cut=[[(1948, 985), (2110, 985), (2110, 1165), (2050, 1132), (2000, 1075), (1955, 1018)], [(541, 1485), (2172, 1485), (2172, 1530), (541, 1530)]], drop=[[(541, 1485), (2172, 1485), (2172, 1530), (541, 1530)]]),
    'C22': dict(add=[[(425, 952), (527, 908), (676, 888), (660, 935), (590, 960), (430, 966)]]),
    'C23': dict(add=[[(480, 1000), (560, 960), (690, 905), (1000, 885), (1420, 882), (1480, 930), (1500, 1080), (1200, 1220), (880, 1150), (806, 1137), (622, 1098), (480, 1068)]]),
    'C17': dict(wood=[[(240, 1100), (420, 1090), (900, 1195), (1110, 1285), (1110, 1430), (240, 1430)]]),
    'C26': dict(soft=[[(1240, 990), (1625, 990), (1625, 1200), (1250, 1300)]], cut=[[(1232, 970), (1282, 970), (1282, 1046), (1232, 1046)]], gaps=[
        [(1506, 1024), (1530, 1030), (1530, 1045), (1532, 1060), (1530, 1085), (1528, 1110), (1529, 1140), (1531, 1171), (1504, 1184), (1505, 1150), (1506, 1110), (1505, 1090), (1505, 1060), (1506, 1050)],
        [(1541, 1030), (1551, 1035), (1563, 1044), (1563, 1080), (1561, 1110), (1561, 1135), (1562, 1159), (1541, 1168), (1543, 1140), (1543, 1110), (1542, 1085), (1541, 1060), (1543, 1045)],
        [(1575, 1049), (1584, 1058), (1589, 1070), (1591, 1085), (1591, 1100), (1587, 1118), (1586, 1135), (1583, 1150), (1574, 1155), (1576, 1135), (1576, 1080)]]),
    'C27': dict(keep=[[(1262, 965), (1290, 900), (1720, 880), (1720, 1270), (1262, 1300)]]),
    'C29': dict(wood=[[(755, 1273), (1000, 1319), (1085, 1332), (1185, 1364), (1232, 1415), (700, 1415)]]),
    'C31': dict(keep=[[(1229, 1005), (1250, 980), (1290, 965), (1290, 1010), (1262, 1030), (1262, 1210), (1229, 1210)]]),
    'C33': dict(add=[[(530, 1135), (575, 1132), (592, 1155), (570, 1166), (550, 1161)]], keep=[[(1225, 985), (1242, 985), (1242, 1125), (1225, 1125)]]),
}          # row of the drawing -> dict(cut=[polygons, canvas: never cloth], add=[polygons: always cloth], drop=[polygons: the layer ends there], gaps=[polygons: cloth between spindles, by hand], keep=[polygons: the px of the default layer stay], wood=[polygons: not a sheet, no whitening])


def parts(e):
    """drawing on the canvas with the tone of the room, weight of the cloth, alpha of the whole layer; kept in the job folder"""
    f = BYN[e]['frame']
    k = f'{SC}/edit/cov-{e}/parts.npz'
    key = repr(EX.get(e)) + '7'
    if os.path.exists(k):
        z = np.load(k, allow_pickle=False)
        if str(z['key']) == key:
            return z['T'].astype(np.float32), z['m'].astype(np.float32) / 255, z['A'].astype(np.float32) / 255
    big = cv2.imread(f'{SC}/edit/cov-{e}/{e}-big.png')
    x0, y0, x1, y1 = json.load(open(f'{SC}/edit/cov-{e}/tiles.json'))[0]['box']
    r = (x1 - x0) / big.shape[1]
    B = picture(f, skip=up(f), light=False)
    Bb = cv2.resize(B[y0:y1, x0:x1], (big.shape[1], big.shape[0]), interpolation=cv2.INTER_CUBIC)
    l_ = lab_(cv2.GaussianBlur(big, (0, 0), 1.2))
    c, h = np.hypot(l_[..., 1], l_[..., 2]), np.degrees(np.arctan2(l_[..., 2], l_[..., 1]))
    d = np.abs(cv2.GaussianBlur(big.astype(np.float32), (0, 0), 2) - cv2.GaussianBlur(Bb, (0, 0), 2)).max(2)
    m = ((c > 17) & (h > 30) & (h < 68) & (d > 16) & (l_[..., 1] > 11)).astype(np.uint8)
    el = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1,) * 2)  # noqa: E731
    pl = lambda P: cv2.fillPoly(np.zeros(m.shape, np.uint8), [np.int32((np.float32(p) - [x0, y0]) / r) for p in P], 1)  # noqa: E731
    q = EX.get(e, {})
    loose = (c > 11) & (h > 22) & (h < 70) & (l_[..., 1] > 7)
    if q.get('soft'):
        m |= ((pl(q['soft']) > 0) & loose).astype(np.uint8)
    if q.get('cut'):
        m[pl(q['cut']) > 0] = 0
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, el(3)), cv2.MORPH_CLOSE, el(6))
    n, cc, st, _ = cv2.connectedComponentsWithStats(m)
    m = np.isin(cc, [i for i in range(1, n) if st[i, 4] > .004 * m.size and st[i, 4] > .01 * st[1:, 4].max()]).astype(np.uint8)
    if q.get('add'):
        m |= pl(q['add'])
    inv = 1 - m          # holes in the cloth
    n, cc, st, _ = cv2.connectedComponentsWithStats(inv)
    m |= np.isin(cc, [i for i in range(1, n) if st[i, 4] < .0035 * m.size]).astype(np.uint8)
    g = np.where(cv2.erode(m, el(6)) > 0, 1, np.where(cv2.dilate(m, el(6)) > 0, np.where(m > 0, 3, 2), 0)).astype(np.uint8)
    cv2.grabCut(big, g, None, np.zeros((1, 65)), np.zeros((1, 65)), 2, cv2.GC_INIT_WITH_MASK)
    m = ((g == 1) | (g == 3)).astype(np.uint8)
    for _ in range(3):          # the last orange px at the rim are cloth too
        m |= ((cv2.dilate(m, el(4)) > 0) & loose & (d > 10)).astype(np.uint8)
    if q.get('soft'):
        m |= ((pl(q['soft']) > 0) & loose & (d > 8)).astype(np.uint8)
    if q.get('cut'):
        m[pl(q['cut']) > 0] = 0
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, el(2))
    n, cc, st, _ = cv2.connectedComponentsWithStats(m)
    m = np.isin(cc, [i for i in range(1, n) if st[i, 4] > .004 * m.size]).astype(np.float32)
    if q.get('gaps'):
        for p in q['gaps']:
            m[pl([[(min(a[0] for a in p) - 2, 990), (max(a[0] for a in p) + 2, 990), (max(a[0] for a in p) + 2, 1200), (min(a[0] for a in p) - 2, 1200)]]) > 0] = 0
        m = np.maximum(m, pl(q['gaps']).astype(np.float32))
    m = np.clip((cv2.GaussianBlur(m, (0, 0), 2.) - .5) * 1.6 + .5, 0, 1)
    M = np.float32([[r, 0, x0], [0, r, y0]])
    on = lambda v: cv2.warpAffine(cv2.GaussianBlur(v, (0, 0), max(.3, .35 / r)), M, (WD, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)  # noqa: E731
    T, mc = on(big.astype(np.float32)), on(m)
    box = np.zeros((H, WD), np.float32)
    box[y0:y1, x0:x1] = 1
    mc = mc * box
    a = im(row(f, 'bedding')['layer'])[..., 3].astype(np.uint8)
    a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, el(4)).astype(np.float32) / 255 * box
    A = np.maximum(a, mc)
    if q.get('drop'):
        A = A * (1 - polys(q['drop'], .7))
    from fb158_near import local_tone
    T2 = local_tone(T, B, A, 60, 9)
    w = cv2.GaussianBlur((mc > .5).astype(np.float32), (0, 0), 25)[..., None]          # only near the rim of the layer, never in the middle of the cloth
    T = np.clip(T2 * (1 - w) + T * w, 0, 255)
    np.savez_compressed(k, T=np.uint8(T + .5), m=np.uint8(mc * 255 + .5), A=np.uint8(A * 255 + .5), key=key)
    return T, mc, A


def cut(n):
    q, e = BYN[n], src(n)
    f = q['frame']
    T, m, A = parts(e)
    l_ = lab_(T)
    L = l_[..., 0]
    c = m > .97
    p = np.percentile(L[c], [50, 90])
    lit = c & (L > p[0]) & (L < p[1])
    now = np.array([np.median(l_[..., j][lit]) for j in range(3)])
    tg = np.float32(COL[q['colour']][0]) + [0, *CAST[f.split('.')[1]]]
    # the room has its own light: the lit cloth of the drawing is the measure of it, orange 60 on the photo of the SKU
    ev = np.clip(now[0] / COL['Kumquat'][0][0], .72, 1.03)
    t0 = min(tg[0] * ev, 88)
    r = t0 / now[0]
    ct = min(1.15, r ** -.25) if r < 1 else max(.78, r ** -.6)
    nl = t0 + (L - now[0]) * r * ct
    nl = np.where(nl > 88, 88 + (nl - 88) * .45, nl)
    sh = np.clip(L / now[0], .2, 1.)
    kc = min(1., np.hypot(*tg[1:]) / 34)
    ra, rb = [tg[j] * (.72 + .28 * sh) + (l_[..., j] - cv2.GaussianBlur(l_[..., j], (0, 0), 30)) * .25 * kc for j in (1, 2)]
    rec = np.dstack([np.clip(nl, 2, 98), ra, rb])
    # sheet and filler pillow: white, without the orange that the drawing threw on them
    d = cv2.GaussianBlur((m > .5).astype(np.float32), (0, 0), 30) * (L > 45) * (np.hypot(l_[..., 1], l_[..., 2]) < 26)
    rest = l_.copy()
    k = np.clip(d * 2.5, 0, 1)
    if EX.get(e, {}).get('wood'):
        k = k * (1 - polys(EX[e]['wood'], 2.))
    rest[..., 1] = l_[..., 1] * (1 - k) + np.minimum(l_[..., 1], 1.) * k
    rest[..., 2] = l_[..., 2] * (1 - k) + np.minimum(l_[..., 2], 7.) * k
    w = m[..., None]
    # the rim of the cloth: no orange fringe
    out = cv2.cvtColor(np.float32(rest * (1 - w) + rec * w), cv2.COLOR_LAB2BGR).clip(0, 1) * 255
    D = im(row(f, 'bedding')['layer']).astype(np.float32)          # px of the room that the default layer carries (wall, floor, frame) stay the px of the default
    B = picture(f, skip=up(f), light=False)
    same = (np.abs(cv2.GaussianBlur(T, (0, 0), 1.5) - cv2.GaussianBlur(B, (0, 0), 1.5)).max(2) < 14).astype(np.uint8)
    same = cv2.morphologyEx(same, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)) & (cv2.dilate((m > .02).astype(np.uint8), np.ones((9, 9), np.uint8)) == 0)
    g = cv2.GaussianBlur(same.astype(np.float32), (0, 0), 1.5)[..., None] * (D[..., 3:] > 0)
    out = out * (1 - g) + D[..., :3] * g
    A = A * (1 - g[..., 0]) + D[..., 3] / 255 * g[..., 0]
    if EX.get(e, {}).get('keep'):
        g = polys(EX[e]['keep'], 1.2)[..., None]
        out = out * (1 - g) + D[..., :3] * g
        A = A * (1 - g[..., 0]) + D[..., 3] / 255 * g[..., 0]
    o = np.dstack([out, A * 255])
    o[o[..., 3] < 3] = 0
    S = im(row(f, 'bedding')['shadow'])
    p_ = f'{SC}/opt/{n}'
    os.makedirs(p_, exist_ok=True)
    cv2.imwrite(p_ + '/layer.png', np.clip(o + .5, 0, 255).astype(np.uint8))
    cv2.imwrite(p_ + '/shadow.png', S if S is not None else np.full((H, WD), 255, np.uint8))
    ys, xs = np.nonzero(A > .5)
    fl = lab_(out)
    d = dict(n=n, by='fb158_cover.py', job='cov-' + e, drawing_of=e, colour=q['colour'], sku_lab=list(COL[q['colour']][0]), edit_lab=[round(float(v), 1) for v in now], layer_lab=[round(float(np.median(fl[..., j][lit])), 1) for j in range(3)], recoloured=True, light=round(float(ev), 2), bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1])
    json.dump(d, open(p_ + '/cut.json', 'w'))
    print(d)


def opt(n):
    return cv2.imread(f'{SC}/opt/{n}/layer.png', -1), cv2.imread(f'{SC}/opt/{n}/shadow.png', -1)


def look(out, N, swaps=({},), w=800):
    import fb158_lib
    R = []
    for n in N:
        f = BYN[n]['frame']
        x0, y0, x1, y1 = crop(f)
        for sw in swaps:
            q = cv2.resize(picture(f, swap=dict(sw, bedding=opt(n)))[y0:y1, x0:x1], (w, w * 9 // 16), interpolation=cv2.INTER_AREA).clip(0, 255).astype(np.uint8)
            cv2.putText(q, f"{n} {f} {BYN[n]['colour']}", (4, 14), 0, .42, (0, 0, 255), 1)
            R.append(q)
        fb158_lib._i.clear()
    while len(R) % 3:
        R.append(R[-1] * 0)
    cv2.imwrite(out, np.vstack([np.hstack(R[i:i + 3]) for i in range(0, len(R), 3)]), [1, 90])


if __name__ == '__main__':
    c, N = sys.argv[1], [a for a in sys.argv[2:] if a[0] == 'C']
    if c == 'edit':
        for n in N:
            if not os.path.exists(f'{SC}/edit/cov-{n}/raw.png'):
                sheet('cov-' + n, [tile(n)], live='--live' in sys.argv)
            import fb158_lib
            fb158_lib._i.clear()
    if c == 'cut':
        for n in N:
            cut(n)
            import fb158_lib
            fb158_lib._i.clear()
    if c == 'look':
        look(sys.argv[2], N)
