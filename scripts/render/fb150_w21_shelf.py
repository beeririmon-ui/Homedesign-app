"""fb150_w21_shelf.py draw [n ..] ($0): FB157, the dishes of the kitchen shelves as 3D bodies at card size (fb150_w21_solid), one picture per option set, the input of the room edit.
Writes $HD_SCRATCH/shelf/<n>-<set>.png (Image 1) and <n>-<set>-<slot>.png (alpha of every slot, to cut the edit and to measure its sizes)."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_w21_lib import H, SC, WD, room  # noqa: E402
from fb150_w21_mat import spline  # noqa: E402
from fb150_w21_solids import save  # noqa: E402
from fb150_w21_solid import Shelf, draw, glaze, lab2lin, plate, revolve, tube  # noqa: E402

M1, M2, B1, B2 = 'mediterranean-kitchen-D1', 'mediterranean-kitchen-D2', 'boho-kitchen-D1', 'boho-kitchen-D2'
SH = {M1: Shelf(2270, 455, 2720, 423, 666, .457), M2: Shelf(1152, 546, 1640, 549, 756, .465),
      B1: Shelf(2272, 437, 2720, 402.5, 661, .455), B2: Shelf(1107, 476, 1612, 476.01, 663, .40)}
# option sets: default, 2, 3 -> tableware, mugs
SET = {M1: [('T1', 'M1'), ('T2', 'M2g'), ('T3', 'M3')], M2: [('T1', 'M1'), ('T2', 'M2g'), ('T3', 'M3')],
       B1: [('T2', 'M1'), ('T1', 'M2w'), ('T3', 'M4')], B2: [('T2', 'M1'), ('T1', 'M2w'), ('T3', 'M4')]}
AT = {M1: (2412, (2538, 2600, 2663)), M2: (1236, (1336, 1392, 1448)), B1: (2418, (2546, 2604, 2663)), B2: (1222, (1322, 1382, 1442))}


def swirl(R, Z, A, s, g):
    """cream slip brushed in rings over brown clay"""
    b = g.normal(0, 1, (R.shape[0] // 3 + 1, R.shape[1] // 60 + 1)).astype(np.float32)
    n = cv2.resize(cv2.GaussianBlur(b, (0, 0), 1.1), (R.shape[1], R.shape[0]), interpolation=cv2.INTER_CUBIC)
    w = np.clip(.60 + n * .55 - .5 * np.clip((s - .30) / .12, 0, 1) * np.clip((Z - .6 * Z.max()) / (.4 * Z.max() + 1e-6), 0, 1), 0, 1)[..., None]
    c = lab2lin([84, 1, 7]) * w + lab2lin([57, 9, 26]) * (1 - w)
    lip = np.clip(1.5 - np.abs(Z - Z.max()) / .002, 0, 1)[..., None]
    return c * (1 - lip) + lab2lin([46, 11, 26]) * lip


def rust(R, Z, A, s, g):
    """matt mustard caramel, rust brown at the rim, the foot and in drips"""
    b = cv2.resize(cv2.GaussianBlur(g.normal(0, 1, (40, 60)).astype(np.float32), (0, 0), 1.6), (R.shape[1], R.shape[0]), interpolation=cv2.INTER_CUBIC) * 2.2
    h = Z / Z.max()
    w = np.clip(np.clip((h - .80 + .06 * b) / .10, 0, 1) + np.clip((.26 - h + .09 * b) / .14, 0, 1) + np.clip(b - 1.5, 0, 1) * .6, 0, 1)[..., None]
    return lab2lin([62, 13, 42]) * (1 - w) + lab2lin([32, 16, 22]) * w


def flat(l_):
    return lambda P: np.repeat(lab2lin(l_)[None], len(P), 0)


WHITE, GREEN, OAT = [83, 0, 9], [33, 0, 10], [71, 2, 15]
CREAM = glaze([86, 4, 20], [52, 14, 40], .0019, var=.35)
SPECK = glaze([79, 1, 17], [58, 9, 25], .0012, var=.4, speck=.02, bands=[(0, .0125, [34, 6, 10])])
CLAY = glaze([72, 3, 14], [47, 13, 26], .0012, var=.5, speck=.010, bands=[(0, .0182, [79, 3, 14]), (.0812, .089, [89, 0, 8])])
MUG1 = [[0, .004], [.031, .004], [.033, 0], [.0345, 0], [.036, .004], [.0372, .018], [.0378, .0185], [.0485, .0885], [.049, .0895], [.0475, .09], [.0455, .0885], [.036, .02], [.0, .012]]
MUG2 = [[0, .004], [.036, .003], [.038, 0], [.0395, 0], [.0405, .006], [.0475, .012], [.049, .017], [.0485, .022], [.0385, .0885], [.0385, .0895], [.037, .09], [.0355, .088], [.044, .02], [0, .014]]
CUP3 = [[0, .019], [.022, .019], [.027, .0165], [.034, .024], [.0415, .038], [.045, .052], [.0435, .068], [.039, .083], [.0385, .0845], [.037, .085], [.0355, .083], [.040, .05], [.03, .025], [0, .021]]
SAUCER = [[0, 0], [.038, 0], [.046, .002], [.060, .010], [.0632, .0155], [.0635, .017], [.062, .0175], [.058, .014], [.040, .009], [0, .009]]
MUG4 = [[0, .004], [.040, .003], [.0425, 0], [.0445, .002], [.045, .012], [.0435, .024], [.0405, .034], [.0400, .042], [.0378, .052], [.0372, .060], [.0355, .068], [.0358, .076], [.0375, .087], [.0372, .0895], [.0355, .09], [.0345, .086], [.034, .06], [.038, .02], [0, .012]]


def BOWL(d, h, base):
    r, b = d / 2, base / 2
    return [[0, .005], [b - .003, .003], [b - .002, 0], [b, 0], [b + .001, .006], [b + (r - b) * .50, h * .22], [b + (r - b) * .82, h * .48], [r * .985, h * .80], [r, h - .001], [r - .001, h], [r - .004, h - .002], [r * .9, h * .5], [b * .9, h * .2], [0, .012]]


def ware(kind, sh, x):
    p = []

    def add(P, g, z, dx=0., back=None, **k):
        a = revolve(P, g, **{q: v for q, v in k.items()})
        p.append((*a, sh.at(x + dx, back) + np.array([0, z, 0]), k.get('phase', 0)))
    w = dict(wave=.0006)
    if kind == 'T1':
        for i, (P, z) in enumerate([(plate(.267, .028, .173), 0), (plate(.267, .028, .173), .009), (plate(.203, .030, .12), .021), (plate(.203, .030, .12), .030)]):
            add(P, CREAM, z, back=.15, seed=i, phase=.3 + 1.7 * i, **w)
        for i, z in enumerate((.043, .060)):
            add(BOWL(.12, .058, .055), CREAM, z, back=.15, seed=9 + i, phase=.7 + 2 * i, wave=.0005)
    if kind == 'T2':
        for i, (P, z) in enumerate([(plate(.23, .030, .13), 0), (plate(.23, .030, .13), .010), (plate(.20, .025, .11), .022), (plate(.20, .025, .11), .031)]):
            add(P, swirl, z, back=.14, seed=20 + i)
        for i, z in enumerate((.042, .060)):
            add(BOWL(.125, .058, .055), swirl, z, back=.14, seed=30 + i)
    if kind == 'T3':
        P = [[0, .008], [.020, .006], [.0225, 0], [.025, 0], [.0265, .0125], [.044, .021], [.060, .038], [.0665, .054], [.068, .0592], [.0672, .06], [.065, .058], [.055, .036], [.03, .02], [0, .016]]
        for i, dx in enumerate((-37, 38)):
            add(P, SPECK, 0, dx, back=.09, seed=40 + i)
    return p


def mugs(kind, sh, xs):
    q = []
    for i, x in enumerate(xs):
        o = sh.at(x, .10)
        if kind == 'M1':
            hd = spline([[.040, .069], [.054, .075], [.068, .070], [.0735, .056], [.069, .042], [.056, .031], [.039, .026]], False, 12)
            q += [(*revolve(MUG1, CLAY, seed=10 + i), o, 0.), (*tube(hd, .0042, flat([70, 3, 14]), (1.0, 1.5)), o, -.15)]
        if kind[:2] == 'M2':
            w = kind[2] == 'w'
            g = glaze(WHITE if w else GREEN, [54, 14, 32] if w else [22, 10, 14], .0016, var=.5, speck=.016 if w else .004, bands=[(0, .0078, [52, 7, 14])])
            hd = spline([[.036, .076], [.050, .0775], [.061, .076], [.0655, .070], [.0655, .046], [.0625, .035], [.054, .032], [.041, .033]], False, 12)
            q += [(*revolve(MUG2, g, seed=50 + i), o, 0.), (*tube(hd, .0040, flat([54, 13, 30] if w else [27, 8, 13]), (.9, 1.5)), o, -.15)]
        if kind == 'M3':
            hd = spline([[.036, .083], [.050, .080], [.064, .069], [.070, .053], [.066, .037], [.052, .025], [.030, .0205]], False, 12)
            g = glaze(OAT, None, var=.6, speck=.006)

            def wood(R, Z, A, s, r):
                n = np.sin(R * np.sin(A) * 900 + 3 * np.sin(R * np.cos(A) * 60))
                return lab2lin([46, 14, 26]) * (1 + .16 * n)[..., None]
            q += [(*revolve(SAUCER, wood, seed=60 + i), o, 0.), (*revolve(CUP3, g, seed=70 + i), o, 0.), (*tube(hd, .0045, flat(OAT), (.8, 1.7)), o, -.15)]
        if kind == 'M4':
            hd = spline([[.034, .066], [.050, .074], [.066, .069], [.072, .055], [.066, .041], [.052, .035], [.040, .038]], False, 12)
            q += [(*revolve(MUG4, rust, seed=80 + i, wave=.0008, phase=i), o, 0.), (*tube(hd, .0046, flat([52, 14, 34]), (.8, 2.2)), o, -.15)]
    return q


LIGHT = {M1: dict(light=(-.93, .32, -.30), amb=.30, key=.84), M2: dict(light=(.85, .35, -.45), amb=.36, key=.84), B1: dict(light=(-.93, .32, -.30), amb=.26, key=.74), B2: dict(light=(.80, .40, -.50), amb=.30, key=.66)}
SLOTS = ['tableware-set', 'mug-set']


def scene(n, k):
    sh = SH[n]
    a, b = SET[n][k]
    x, xs = AT[n]
    if b == 'M3':
        d = xs[1] - xs[0]
        xs = [xs[0] - 6, xs[0] + int(d * 1.13) - 6, xs[0] + int(d * 2.26) - 6]
    im = room(n, skip=SLOTS, light=False).astype(np.float32)
    g = np.random.default_rng(1).normal(0, 1.1, (H, WD, 1)).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    os.makedirs(SC + '/shelf', exist_ok=True)
    al = []
    for sl, pc in ((SLOTS[0], ware(a, sh, x)), (SLOTS[1], mugs(b, sh, xs))):
        L = draw(pc, sh, gloss={'T1': .16, 'T2': .06, 'T3': .10}[a] if sl == SLOTS[0] else .05, fill=.62 if sl == SLOTS[0] else .42, **LIGHT[n])
        s = 1 - .42 * cv2.GaussianBlur(cv2.warpAffine(L[..., 3], np.float32([[1, 0, 11 if n[-1] == '1' else -7], [0, 1, 5]]), (WD, H)), (0, 0), 8) * np.clip(sh.yedge(xx) - yy - 1, 0, 1)
        step = ('d-', 'o2-', 'o3-')[k] + sl
        save(n, step, np.dstack([np.clip(L[..., :3] + g, 0, 255), L[..., 3]]), s, 'fb150_w21_shelf.py', dict(kind=a if sl == SLOTS[0] else b, method='3D body at card size through the camera of the frame (FB157)'))
        im = im * s[..., None]
        im = im * (1 - L[..., 3:]) + np.clip(L[..., :3] + g, 0, 255) * L[..., 3:]
        cv2.imwrite(f'{SC}/shelf/{n}-{k}-{sl}.png', np.dstack([np.clip(L[..., :3] + g, 0, 255), L[..., 3] * 255]).astype(np.uint8))
        al.append(L[..., 3] > .5)
    print(n, k, a, b, 'overlap px', int((al[0] & al[1]).sum()), [(int(np.nonzero(q)[1].min()), int(np.nonzero(q)[0].min()), int(np.nonzero(q)[1].max()), int(np.nonzero(q)[0].max())) for q in al], flush=True)
    im = im.clip(0, 255).astype(np.uint8)
    cv2.imwrite(f'{SC}/shelf/{n}-{k}.png', im)
    c = im[380 if n[-1] == '1' else 420 if n == B2 else 490:, :][:80 if n[-1] == '1' else 70, 2330 if n[-1] == '1' else 1140:][:, :390]
    cv2.imwrite(f'{SC}/shelf/{n}-{k}-big.png', cv2.resize(c, None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC))
    return im


if __name__ == '__main__':
    T = []
    for n in sys.argv[2:] or list(SH):
        for k in range(3):
            i = scene(n, k)
            x0, y0 = (2230, 320) if n in (M1, B1) else (1110, 390 if n == B2 else 440)
            T.append(cv2.resize(i[y0:y0 + 160, x0:x0 + 490], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC))
    cv2.imwrite(SC + '/shelf/sheet.jpg', np.vstack([np.hstack(T[i:i + 3]) for i in range(0, len(T), 3)]), [1, 90])
