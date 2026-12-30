"""fb158_perm.py ($0): the clean layers of the four living rooms as new default files beside the published ones (suffix --fix20): whole tray, whole table, no pieces of one product in the layer of another.
They take the place of the published files for good, so no option needs "neighbours". fb158_lib.frame() reads a --fix20 file by itself once it is there.
fb158_perm.py show <out.jpg> | write"""
from fb158_near import *  # noqa: F401,F403
from fb158_near import near  # noqa: F401

SKIP = {'living-room.japandi': ('curtains', 'vase')}
MOVE = {('living-room.modern-country', 'bowl'): (9, 11)}
TRIM = {('living-room.modern-country', 'bowl'): [(1240, 1211), (1243, 1207), (1258, 1203.5), (1280, 1202), (1310, 1202), (1335, 1204), (1349, 1208), (1351.5, 1213), (1345, 1219), (1330, 1229), (1318, 1239), (1312, 1242.5), (1298, 1244), (1286, 1242.5), (1278, 1238), (1262, 1226), (1247, 1217)]}
BOX = {'living-room.boho': (1450, 1080, 1950), 'living-room.japandi': (740, 1080, 1440), 'living-room.modern-country': (1080, 1060, 1520), 'living-room.mediterranean': (1440, 1130, 1900)}


def new(f):
    s = {k: v for k, v in near(f, True).items() if k not in SKIP.get(f, ())}
    for (g, sl), d in MOVE.items():
        if g == f:
            M = np.float32([[1, 0, d[0]], [0, 1, d[1]]])
            L, S = im(row(f, sl)['layer']), im(row(f, sl)['shadow'])
            if (f, sl) in TRIM:          # the bowl alone, off the pieces of sofa and table its layer carried
                from fb158_mend import polys
                a = polys([TRIM[f, sl]], .5)
                L = L.copy()
                L[..., 3] = np.uint8(np.minimum(L[..., 3], a * 255) + .5)
                L[L[..., 3] < 3] = 0
                S = np.minimum(S if S.ndim == 2 else S[..., :3].min(2), softshadow(a, ((1, 2, 1.8, .55), (5, 3, 5, .26))))
            s[sl] = (cv2.warpAffine(L, M, (WD, H)), cv2.warpAffine(S, M, (WD, H), borderValue=(255,) * 4) if S is not None else None)
    return s


if __name__ == '__main__':
    R = []
    for f, (x0, y0, x1) in BOX.items():
        s = new(f)
        if sys.argv[1] == 'write':
            for sl, (L, S) in s.items():
                r = row(f, sl)
                for a, v in (('layer', L), ('shadow', S)):
                    if v is None or not r[a]:
                        continue
                    if np.array_equal(v, im(r[a])):
                        continue
                    p = r[a][:-4] + '--fix20.png'
                    assert not os.path.exists(p), p
                    cv2.imwrite(p, v, [cv2.IMWRITE_PNG_COMPRESSION, 9])
                    print(f, sl, a, os.path.relpath(p, REPO))
        else:
            h = (x1 - x0) * 9 // 16
            R.append(np.hstack([cv2.resize(p[y0:y0 + h, x0:x1], (960, 540), interpolation=cv2.INTER_CUBIC).clip(0, 255).astype(np.uint8) for p in (picture(f), picture(f, swap=s))]))
    if R:
        cv2.imwrite(sys.argv[2], np.vstack(R), [1, 90])
