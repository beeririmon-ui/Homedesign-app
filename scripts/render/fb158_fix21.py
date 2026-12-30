"""fb158_fix21.py ($0): the four small code fixes of QA round 21. New files beside the old ones, suffix --fix21 (layer and shadow always both, also where only the shadow is new).
bowl(): row 8 without the slab under it -> $W158/opt/8. fb158_fix21.py show <out.jpg> | write"""
from fb158_mend import polys
from fb158_near import softshadow
from fb158_sitefix import white
from fb158_lib import *  # noqa: F401,F403


def bowl():
    p = f'{SC}/opt/8'
    if not os.path.exists(p + '/layer-r20.png'):
        for a in ('layer', 'shadow'):
            os.rename(f'{p}/{a}.png', f'{p}/{a}-r20.png')
    L = cv2.imread(p + '/layer-r20.png', -1)
    m = polys([[(1600, 1100), (1900, 1100), (1900, 1200), (1812, 1203), (1807, 1212), (1802, 1221), (1794, 1230), (1788, 1235.5), (1780, 1240.5), (1771, 1244.5), (1760, 1247.2), (1746, 1248.3), (1732, 1248), (1719, 1246.3), (1709, 1243), (1700, 1239), (1690, 1232), (1600, 1200)]], .45)
    L[..., 3] = np.uint8(L[..., 3] * m + .5)
    L[L[..., 3] < 3] = 0
    S = softshadow(L[..., 3].astype(np.float32) / 255, ((5, 5, 7, .27),))
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    S = np.uint8(S * (1 - .55 * cv2.GaussianBlur((((xx - 1742) / 40) ** 2 + ((yy - 1248) / 6) ** 2 < 1).astype(np.float32), (0, 0), 2.2)) + .5)
    cv2.imwrite(p + '/layer.png', L)
    cv2.imwrite(p + '/shadow.png', S)


pub = lambda f, s, k=None: [p.replace('--fix20', '').replace('--fix21', '') for p in ((row(f, s)['layer'], row(f, s)['shadow']) if k is None else frame(f)['wheels'][s][k])]  # noqa: E731


def cup():
    L, S = map(im, pub('bath.mediterranean', 'toothbrush-cup'))
    return L, white(S, [[(1900, 700), (2300, 700), (2300, 922), (2040, 922), (2040, 1010), (1900, 1010)]])


def vase():
    L, S = map(im, pub('bath.mediterranean', 'vanity-vase'))
    return L, white(S, [[(1900, 700), (2300, 700), (2300, 832), (2140, 832), (2134, 880), (2126, 935), (2122, 944), (2126, 952), (2130, 960), (1900, 1010)], [(2050, 955), (2300, 962), (2300, 1100), (2050, 1100)]])


def oat():          # the faint blot over the cup
    L, S = map(im, pub('bath.mediterranean', 'vanity-vase', 'vanity-vase-aliexpress-sand-oat-bud-vase-g-series'))
    return L, white(S, [[(1900, 700), (2118, 700), (2118, 930), (1900, 930)]])


CUR = {'curtains-cj-linen-yarn-sheer-tab-cream-white': (518, 858, None), 'curtains-cj-diamond-lace-insert-150x300-diamond-plaid-stitching-150x300': (529, 866, 20)}


def curtain(k):
    """the cloth goes on behind the place of the old candle holder down to the edge of the table; the table and the chair there are those of the plate"""
    x0, y0, per = CUR[k]
    L, S = map(im, pub('dining.boho', 'curtains', k))
    o = L.copy()
    for x in range(x0, 557):
        e = 885.5 - .095 * (x - 500)
        for y in range(y0, 900):
            c = np.clip(e - y + .5, 0, 1) * np.clip(555.2 + .15 * max(0, y - 868) - x, 0, 1)
            s = y - per if per else y0 - (y - y0) - 1
            if y > e - 1 or c > 0 or y > 871:
                q = L[s, min(x, 553)]
                o[y, x] = (*q[:3], int(c * 255 + .5))
    w = np.clip((np.arange(WD) - x0) / 8, 0, 1)[None, :, None] * np.clip((np.mgrid[0:H, 0:1][0] - y0) / 6, 0, 1)[..., None]
    a = L.astype(np.float32) * (1 - w) + o.astype(np.float32) * w
    z = polys([[(x0 - 1, y0 - 1), (570, y0 - 1), (570, 910), (x0 - 1, 910)]]) > .5
    r = np.where(z[..., None], np.uint8(np.clip(a + .5, 0, 255)), L)
    if per is None:          # blown white px of the old holder on the chair
        r[871:900, 553:568, 3] = np.uint8(np.minimum(r[871:900, 553:568, 3], np.where(np.arange(553, 568)[None] < 556, o[871:900, 553:568, 3], 0)))
    r[r[..., 3] < 3] = 0
    return r, S


TRIM = {          # pieces of the old bedding that the layer of a cover above it carried
    ('boy.nordic', 'bedspread', None): [[(780, 1120), (806, 1120), (801, 1150), (796, 1175), (795, 1215), (793, 1240), (792, 1283), (730, 1290), (730, 1120)], [(985, 1310), (1000, 1312.5), (1050, 1320), (1085, 1326), (1100, 1333), (1130, 1341), (1160, 1348.5), (1175, 1352), (1187, 1356), (1187, 1376), (1165, 1368), (1130, 1358), (1100, 1346), (1085, 1338), (1050, 1334), (1015, 1325), (985, 1318)]],
    ('boy.nordic', 'bedspread', 'matcha-green'): [[(780, 1120), (806, 1120), (801, 1150), (796, 1175), (795, 1215), (793, 1240), (792, 1283), (730, 1290), (730, 1120)], [(985, 1310), (1000, 1312.5), (1050, 1320), (1085, 1326), (1100, 1333), (1130, 1341), (1160, 1348.5), (1175, 1352), (1187, 1356), (1187, 1376), (1165, 1368), (1130, 1358), (1100, 1346), (1085, 1338), (1050, 1334), (1015, 1325), (985, 1318)]],
    ('master-mb1.nordic', 'throw', 'cotton-linen'): [[(1395, 935), (1525, 935), (1525, 985), (1424, 985), (1420, 981), (1395, 976)]],
    ('master-mb1.mediterranean', 'throw', 'gauze-fringe'): [[(910, 1190), (965, 1190), (965, 1238), (910, 1238)], [(1120, 1365), (1170, 1365), (1170, 1440), (1120, 1440)]],
}


def trim(f, sl, k, ps):
    from fb158_sitefix import cut
    L, S = map(im, pub(f, sl, k))
    return cut(L, ps), S


MB = ('master-mb1.warm-modern', [[(1352, 660), (1404, 660), (1404, 698), (1352, 698)], [(1444, 668), (1476, 668), (1476, 703), (1444, 703)], [(1437, 814), (1516, 825), (1516, 832.5), (1480, 827.3), (1440, 822.3)]])
_t = {}


def crumbs(i):
    """pieces of the default cushion that the bedding carried go to the layer of that cushion; out of the other bedding too"""
    from fb158_mend import transfer
    from fb158_sitefix import cut
    f, ps = MB
    if i == 2:
        k = next(iter(frame(f)['wheels']['bedding']))
        L, S = map(im, pub(f, 'bedding', k))
        L = L.copy()
        z = polys([[(1203, 799), (1222, 803), (1330, 811.5), (1452, 821), (1454, 832), (1440, 831), (1330, 822), (1222, 811), (1203, 812)]]) > .5          # a dark contour of the old cushion on the duvet
        g = L[..., :3].astype(np.float32).mean(2)
        m = cv2.dilate((z & (g < cv2.medianBlur(np.uint8(g), 21) - 9)).astype(np.uint8), np.ones((3, 3), np.uint8))
        L[..., :3] = cv2.inpaint(L[..., :3].copy(), m, 4, cv2.INPAINT_TELEA)
        return cut(L, ps + [[(1212, 790), (1216, 803), (1438, 821.4), (1442, 812), (1330, 800)]]), S
    if not _t:
        _t[0] = transfer(f, 'bedding', 'cushions', ps, '')
    a = ('bedding', 'cushions')[i]
    S = im(row(f, a)['shadow'])
    return _t[0][i], S


full = lambda f, sl, k: k and next(v for v in frame(f)['wheels'][sl] if k in v)  # noqa: E731
JOBS = [('bath.mediterranean', 'toothbrush-cup', None, cup), ('bath.mediterranean', 'vanity-vase', None, vase), ('bath.mediterranean', 'vanity-vase', 'vanity-vase-aliexpress-sand-oat-bud-vase-g-series', oat)] + [('dining.boho', 'curtains', k, lambda k=k: curtain(k)) for k in CUR] + [(f, sl, full(f, sl, k), lambda f=f, sl=sl, k=k, ps=ps: trim(f, sl, full(f, sl, k), ps)) for (f, sl, k), ps in TRIM.items()]
JOBS += [(MB[0], 'bedding', None, lambda: crumbs(0)), (MB[0], 'cushions', None, lambda: crumbs(1)), (MB[0], 'bedding', next(iter(frame(MB[0])['wheels']['bedding'])), lambda: crumbs(2))]

if __name__ == '__main__':
    if sys.argv[1] == 'bowl':
        bowl()
    if sys.argv[1] == 'write':
        for f, sl, k, fn in JOBS:
            for p, v in zip(pub(f, sl, k), fn()):
                if v is None:
                    continue
                q = p[:-4] + '--fix21.png'
                if os.path.exists(q):          # written before: never again
                    assert np.array_equal(cv2.imread(q, -1), v), q
                    continue
                cv2.imwrite(q, v, [cv2.IMWRITE_PNG_COMPRESSION, 9])
                print(f, sl, os.path.relpath(q, REPO))
    if sys.argv[1] == 'show':
        import fb158_opt as O
        R = []
        f, x0, y0, x1, y1 = 'dining.boho', 440, 780, 640, 920
        for k in CUR:
            for ch in ({'candle-holders': O.opt(104)}, {}, {'candle-holders': next(iter(frame(f)['wheels']['candle-holders']))}):
                R.append(cv2.resize(picture(f, swap=dict(ch, curtains=curtain(k)))[y0:y1, x0:x1], None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC).clip(0, 255).astype(np.uint8))
        cv2.imwrite(sys.argv[2], np.vstack([np.hstack(R[:3]), np.hstack(R[3:])]), [1, 92])
