"""fb150_w21_solids.py [n:step ..] ($0, FB157): round pieces UNDER the horizon (counter, table, ledge) and on shelves as real 3D bodies at card size (fb150_w21_solid), so that every opening
has exactly the depth of the surface it stands on. KIND: product -> pieces, drawn after the photos and the sizes of the SKU; ROWS: where they stand (x, y of the middle of the foot, px per metre).
Writes $HD_SCRATCH/fb148/<n>/<step>/layer.png, shadow.png, cut.json."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_w21_lib import H, SC, WD  # noqa: E402
from fb150_w21_mat import spline  # noqa: E402
from fb150_w21_solid import F_, Shelf, draw, glaze, lab2lin, revolve, tube  # noqa: E402


class Spot:
    """a level surface: the piece stands with the middle of its foot at (x, y), ppm px per metre there. edge: front top edge of a shelf over the horizon (what is under it is hidden)"""
    def __init__(s, x, y, ppm, hor, edge=None):
        z = F_ / ppm
        s.hor, s.edge = hor, edge
        s.pos = np.array([(x - 1360) / F_ * z, (hor - y) / F_ * z, z])
        s.along, s.inward = np.array([1., 0, 0]), np.array([0, 0, 1.])

    def yedge(s, x):
        if s.edge is None:
            return np.zeros_like(x) + 1e5
        x0, y0, x1, y1 = s.edge
        return y0 + (x - x0) * (y1 - y0) / (x1 - x0)


def flat(l_):
    return lambda P: np.repeat(lab2lin(l_)[None], len(P), 0)


def noise(g, shape, a, b, s=1.6):
    return cv2.resize(cv2.GaussianBlur(g.normal(0, 1, (a, b)).astype(np.float32), (0, 0), s), (shape[1], shape[0]), interpolation=cv2.INTER_CUBIC) * 2 * s


def rings(c0, c1, n, k=.5):
    """thrown rings between two colours, along the wall"""
    def f(R, Z, A, s, g):
        w = np.clip(.5 + k * np.sin(s * n * 6.283 + .8 * noise(g, R.shape, 40, 30)) + .2 * noise(g, R.shape, 60, 50), 0, 1)[..., None]
        return lab2lin(c0) * (1 - w) + lab2lin(c1) * w
    return f


def belly(i):
    P = [[0, .008], [.040, .006], [.043, 0], [.046, 0], [.049, .004], [.068, .020], [.0755, .034], [.077, .0385], [.082, .0415], [.096, .050], [.1055, .0625], [.106, .0638], [.105, .064], [.103, .062], [.092, .050], [.073, .036], [.05, .012], [0, .010]]
    return [(*revolve(P, glaze([83, -1, 7], None, var=.35), wave=.0006, seed=i, phase=.6), 0.)]


def kiln23(i):
    P = [[0, .008], [.047, .006], [.049, 0], [.051, 0], [.0525, .005], [.072, .022], [.098, .052], [.1145, .0738], [.115, .0748], [.114, .075], [.111, .073], [.092, .050], [.06, .016], [0, .012]]
    return [(*revolve(P, glaze([80, 4, 20], [58, 15, 44], .0022, var=.35), wave=.0008, seed=i, phase=1.1), 0.)]


def brushed(R, Z, A, s, g):
    """cream glaze, tan brown brushed on in a spiral, clay rim (SKU 'Large White')"""
    n = noise(g, R.shape, 16, 40, 1.2)
    t = np.clip((np.sin(R * 470 + A + .9 * n) - .05 + .35 * n) * 1.1, 0, .8)[..., None]
    lip = np.clip(1.5 - np.abs(Z - .0515) / .0012, 0, 1)[..., None]
    C = lab2lin([86, 2, 8]) * (1 - t) + lab2lin([62, 11, 25]) * t
    return C * (1 - lip) + lab2lin([82, 4, 11]) * lip


def ivory21(i):
    P = [[0, .006], [.026, .005], [.028, 0], [.0305, 0], [.032, .006], [.055, .018], [.085, .036], [.106, .0508], [.1065, .0517], [.1055, .052], [.103, .0505], [.08, .036], [.04, .012], [0, .008]]
    return [(*revolve(P, brushed, seed=i), 0.)]


def handle19(i):
    P = [[0, .004], [.080, .004], [.083, 0], [.0865, 0], [.089, .004], [.0945, .020], [.0970, .0485], [.0972, .0495], [.0955, .05], [.0935, .049], [.091, .02], [.08, .007], [0, .006]]
    q = [(*revolve(P, glaze([78, -1, 7], [48, 8, 16], .0010, var=.35, speck=.030, bands=[(0, .0065, [55, 5, 12])]), wave=.0004, seed=i), 0.)]
    for s in (0, np.pi):
        C = spline([[.088, .021], [.0965, .025], [.105, .032], [.114, .048], [.1155, .064], [.108, .075], [.098, .071], [.0935, .058], [.088, .046]], False, 12)
        a = tube(C, .0042, lambda p: lab2lin([22, 7, 10]) * (1 + .45 * np.sin(p[:, 0] * 1500 + p[:, 2] * 1500))[:, None], (1, 1))
        q.append((*a, s + .12))
    return q


def rattan25(i):
    """rows of rattan over thin spokes, a thick twisted lip"""
    P = [[0, .004], [.085, .003], [.093, 0], [.098, .003], [.112, .020], [.119, .040], [.121, .0485], [.1245, .052], [.1248, .056], [.122, .0595], [.118, .0595], [.1145, .056], [.1140, .050], [.108, .022], [.092, .008], [0, .007]]

    def f(R, Z, A, s, g):
        row = Z / .0068
        b = .5 + .5 * np.sin(row * 6.283)
        dash = .5 + .5 * np.sin(A * 64 + np.pi * np.floor(row))
        w = .15 + .75 * b * (.55 + .45 * dash) + .10 * noise(g, R.shape, 90, 160, 1)
        w = np.where(Z > .0505, .5 + .42 * np.sin(A * 46 + Z * 420), w)
        w = np.clip(w, 0, 1)[..., None]
        return lab2lin([26, 20, 24]) * (1 - w) + lab2lin([68, 26, 40]) * w
    return [(*revolve(P, f, seed=i, na=5200), 0.)]


def lowpillar(i):
    P = [[0, .003], [.026, .002], [.0275, 0], [.0285, .001], [.0287, .004], [.0287, .046], [.0292, .048], [.036, .049], [.0375, .0505], [.0385, .053], [.0465, .054], [.0475, .0555], [.0475, .0715], [.0468, .073], [.0452, .073], [.0445, .0715], [.044, .060], [.042, .058], [0, .058]]
    return [(*revolve(P, glaze([68, 1, 10], None, var=.5, speck=.006), seed=i), 0.)]


def footcup(lab):
    def f(i):
        P = [[0, .004], [.029, .003], [.0305, 0], [.032, 0], [.0325, .003], [.0318, .014], [.033, .017], [.046, .0205], [.0545, .024], [.0575, .029], [.0583, .036], [.0585, .072], [.0578, .074], [.0562, .074], [.0553, .072], [.055, .066], [.0548, .064], [0, .064]]

        def g(R, Z, A, s, r):
            c = glaze(lab, None, var=.3)(R, Z, A, s, r)
            w = ((s > .55) & (np.abs(Z - .064) < .0012) & (R < .0545))[..., None]
            return np.where(w, lab2lin([88, 1, 6]), c)
        return [(*revolve(P, g, seed=i), 0.)]
    return f


def ribcup(lab):
    def f(i):
        P = [[0, .003], [.032, .002], [.0335, 0], [.035, 0], [.0365, .003], [.0395, .010], [.0432, .016], [.0447, .023], [.0448, .030], [.045, .094], [.0447, .097], [.0435, .098], [.042, .097], [.0412, .090], [.041, .082], [0, .082]]

        def g(R, Z, A, s, r):
            rib = .5 + .5 * np.sin(A * 62)
            c = glaze(lab, None, var=.2)(R, Z, A, s, r) * (1 - .16 * (rib * ((Z > .016) & (Z < .095) & (s < .5))))[..., None]
            w = ((s > .5) & (np.abs(Z - .082) < .0012) & (R < .0405))[..., None]
            return np.where(w, lab2lin([90, 0, 7]), c)
        return [(*revolve(P, g, seed=i, na=5200), 0.)]
    return f


def ball(r, at, lab):
    a, b = np.meshgrid(np.linspace(0, 2 * np.pi, 500), np.linspace(0, np.pi, 260))
    N = np.stack([np.cos(a) * np.sin(b), np.sin(a) * np.sin(b), np.cos(b)], -1).reshape(-1, 3)
    return N * r + np.float64(at), N, np.repeat(lab2lin(lab)[None], len(N), 0)


def slab(out, holes, th, paint, lean=0., at=(0, 0, 0), step=.00022):
    """a flat piece of wood: outline and holes [[x, z], ..] in metres, th thick, standing on z = 0, its top leaning back by lean (radians)"""
    k = 1 / step
    O = np.float64(out)
    x0, z0 = O.min(0) - .002
    w, h = ((O.max(0) + .002 - (x0, z0)) * k).astype(int) + 1
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.int32((O - (x0, z0)) * k)], 1)
    for q in holes:
        cv2.fillPoly(m, [np.int32((np.float64(q) - (x0, z0)) * k)], 0)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    d = cv2.distanceTransform(m, cv2.DIST_L2, 5) * step
    gx, gz = cv2.Sobel(d, cv2.CV_64F, 1, 0, ksize=5), cv2.Sobel(d, cv2.CV_64F, 0, 1, ksize=5)
    n_ = np.hypot(gx, gz) + 1e-9
    V, U = np.nonzero(m)
    X, Z = x0 + U * step, z0 + V * step
    C = paint(X, Z) * (1 - .45 * np.clip(1.6 - d[V, U] / .0016, 0, 1))[:, None]
    e = np.clip(1 - d[V, U] / .0016, 0, 1)           # a softened edge
    ex, ez = -gx[V, U] / n_[V, U] * e, -gz[V, U] / n_[V, U] * e
    P = [np.stack([X, -th / 2 + .0008 * e ** 2, Z], 1), np.stack([X, th / 2 - .0008 * e ** 2, Z], 1)]
    N = [np.stack([ex, -np.sqrt(np.clip(1 - ex ** 2 - ez ** 2, 0, 1)), ez], 1), np.stack([ex, np.sqrt(np.clip(1 - ex ** 2 - ez ** 2, 0, 1)), ez], 1)]
    r = d[V, U] < step * 1.6
    for t in np.arange(-th / 2, th / 2, step * 1.5):
        P.append(np.stack([X[r], np.full(r.sum(), t), Z[r]], 1))
        N.append(np.stack([-gx[V, U][r] / n_[V, U][r], np.zeros(r.sum()), -gz[V, U][r] / n_[V, U][r]], 1))
    C = np.vstack([C, C] + [C[r] * .86] * (len(P) - 2))
    P, N = np.vstack(P), np.vstack(N)
    c, s_ = np.cos(lean), np.sin(lean)
    R = np.array([[1, 0, 0], [0, c, s_], [0, -s_, c]])
    return P @ R.T + np.float64(at), N @ R.T, C


def wood(a, b, f=170, seed=0, up=True, dim=1.):
    """long streaks of many widths along z (up) or x, a few dark veins, slow bend"""
    r = np.random.default_rng(seed)
    T = np.zeros((300, 900), np.float32)
    for sx, w in ((1.2, .55), (4, .8), (14, 1.)):
        q = cv2.GaussianBlur(r.normal(0, 1, T.shape).astype(np.float32), (0, 0), sigmaX=sx, sigmaY=sx * 9)
        T += q / q.std() * w
    T = np.clip(.5 + T / T.std() * .24, 0, 1)
    bend = r.random(3) * 6.283

    def g(X, Z):
        u, v = (X, Z) if up else (Z, X)
        x = (u + .15) * f * 15 + 3 * np.sin(v * 13 + bend[0]) + 1.2 * np.sin(v * 41 + bend[1])
        w_ = T[((v + .2) * 420 % 299).astype(int), (x % 899).astype(int)]
        w = w_[:, None]
        return (lab2lin(a) * (1 - w) + lab2lin(b) * w) * dim
    return g


def arc(cx, cz, r, a0, a1, n=24):
    t = np.radians(np.linspace(a0, a1, n))
    return [[cx + r * np.cos(q), cz + r * np.sin(q)] for q in t]


def roll(z0, d, h=.225):
    """a plain white paper roll, filling as in the supplier photos (not sold)"""
    r = d / 2
    P = [[.021, 0], [r - .0015, 0], [r - .0004, .0004], [r, .002], [r, .02], [r, h / 2], [r, h - .02], [r, h - .002], [r - .0004, h - .0004], [r - .0015, h], [.021, h]]

    def g(R, Z, A, s, q):
        e = noise(q, R.shape, 60, 90, 1.) + .8 * np.sin(A * 5 + 1)
        c = lab2lin([85, .6, 5]) * ((1 - .022 * e) * (1 - .42 * (1 - np.abs(np.sin(A))) ** 1.4))[..., None]
        ln = np.clip(1.4 - np.abs(((A - 4.95 + np.pi) % (2 * np.pi)) - np.pi) * r / .0009, 0, 1)      # the loose end of the paper
        return c * (1 - .16 * ln)[..., None]
    p, n, c = revolve(P, g, seed=3, nt=1500)
    return p + [0, 0, z0], n, c, 0.


def rod(i):
    """bamboo rod 28.5 cm on a round base 11.5 cm"""
    a, b = [58, 11, 29], [76, 6, 27]
    g, q = wood(a, b, 90, 4, False), wood([62, 10, 28], [75, 7, 28], 150, 6)
    D = revolve([[0, 0], [.054, 0], [.0565, .001], [.0575, .003], [.0575, .012], [.0565, .0142], [.054, .015], [0, .015]], lambda R, Z, A, s, r: g((R * np.cos(A)).ravel(), (R * np.sin(A)).ravel()).reshape(*R.shape, 3))
    T = revolve([[.0095, .013], [.0100, .0145], [.0100, .03], [.0100, .15], [.0100, .27], [.0100, .283], [.0095, .2848], [0, .285]], lambda R, Z, A, s, r: q((R * np.sin(A)).ravel(), Z.ravel()).reshape(*R.shape, 3), nt=1300)
    return [(*D, 0.), (*T, 0.), roll(.0155, .105, .215)]


def towel(base, post):
    def f(i):
        P = [[0, 0], [.060, 0], [.0635, .001], [.065, .004], [.065, .015], [.0635, .0185], [.060, .020], [0, .020]]
        g = wood(*base, 90, 4, False)
        D = revolve(P, lambda R, Z, A, s, r: g((R * np.cos(A)).ravel(), (R * np.sin(A)).ravel()).reshape(*R.shape, 3), seed=i)
        w = .0175
        out = [[-w, .018], [w, .018]] + arc(0, .31 - w, w, 0, 180)
        hole = arc(0, .283, .0078, 0, 180) + arc(0, .085, .0078, 180, 360)
        return [(*D, 0.), (*slab(out, [hole], .020, wood(*post, 160, 2)), .10), roll(.0205, .11)]
    return f


def boards(i):
    """three mini paddles 23 x 11.2 x 0.7 cm leaning on the wall, one next to the other, feet level"""
    b = .056
    out = [[-b + .008, 0], [b - .008, 0]] + arc(b - .008, .008, .008, -90, 0, 8) + arc(b - .010, .138, .010, 0, 60, 8) + [[.030, .161], [.018, .176], [.0135, .195]] + arc(0, .215, .0145, 0, 180) + [[-.0135, .195], [-.018, .176], [-.030, .161]] + arc(-b + .010, .138, .010, 120, 180, 8) + arc(-b + .008, .008, .008, 180, 270, 8)
    hole = arc(0, .214, .0042, 0, 360)
    r = []
    for j, (x, y) in enumerate(((-.040, 0), (.002, .010), (.044, .020))):
        r.append((*slab(out, [hole], .007, wood([36, 16, 27], [58, 15, 34], 130, 10 + j, dim=(1.05, .74, .60)[j]), lean=.17, at=(x, y, .001)), 0.))
        c = spline([[0, .214], [.012, .212], [.020, .200], [.021, .184], [.017, .168], [.022, .150]], False, 12)
        t, n_, k = tube(c, .0011, flat([14, 0, 0]))
        t = t * [1, 1, 1] + [x, y + .5 * .17 * 0, 0]
        t[:, 1] += np.tan(.17) * t[:, 2] - .0055
        r.append((t, n_, k, 0.))
    return r


def swan(i):
    """ridged saucer, ridged socket with a wide lip, handle that swings up to a swan's head"""
    P = [[0, .004], [.030, .002], [.0335, 0], [.0355, 0], [.040, .004], [.050, .0105], [.0555, .0155], [.0565, .0165], [.0560, .0175], [.0545, .017], [.048, .0125], [.036, .0065], [.020, .006], [.0145, .009], [.0095, .016], [.0085, .022], [.0105, .029], [.0135, .040], [.0150, .052], [.0155, .058], [.0225, .0615], [.0232, .063], [.0225, .0642], [.0165, .0625], [.0125, .061], [.0115, .045], [0, .044]]

    def g(R, Z, A, s, r):
        k = np.where(R > .030, 72, 26)
        rib = .5 + .5 * np.sin(A * k)
        on = ((R > .034) & (R < .054) & (Z < .017)) | ((R > .0088) & (Z > .024) & (Z < .057) & (s < .85))
        C = lab2lin([26, 6, 16]) * (1 + .12 * noise(r, R.shape, 40, 60))[..., None]
        C = C * (1 - .55 * (rib * on))[..., None]
        lip = np.clip(1.4 - np.abs(R - .0563) / .0010, 0, 1) * (Z > .014) + np.clip(1.4 - np.abs(R - .0228) / .0010, 0, 1) * (Z > .058)
        return C * (1 - np.clip(lip, 0, 1)[..., None]) + lab2lin([48, 7, 22]) * np.clip(lip, 0, 1)[..., None]
    h = spline([[.011, .030], [.022, .027], [.036, .027], [.050, .033], [.0600, .044], [.0625, .056], [.058, .066], [.051, .0665], [.0485, .060], [.052, .055]], False, 14)
    return [(*revolve(P, g, seed=i, na=4200), 0.), (*tube(h, .0026, flat([33, 7, 18]), (1.1, 1.3)), .15)]


def paulownia(i):
    P = [[0, .004], [.048, .003], [.051, 0], [.053, .001], [.0535, .012], [.051, .017], [.050, .024], [.052, .027], [.051, .030], [.062, .036], [.090, .054], [.108, .073], [.1148, .086], [.115, .089], [.1135, .09], [.111, .089], [.09, .06], [0, .034]]
    return [(*revolve(P, glaze([14, 1, 3], None, var=2.), seed=i), 0.)]


def hiba(i):
    P = [[0, .003], [.045, .002], [.050, 0], [.062, .005], [.080, .020], [.0885, .036], [.0895, .048], [.085, .060], [.078, .068], [.0755, .070], [.073, .069], [.072, .062], [.0715, .058], [0, .058]]

    def g(R, Z, A, s, r):
        c = glaze([76, 4, 17], None, var=.8)(R, Z, A, s, r)
        return np.where(((s > .6) & (np.abs(Z - .058) < .0015) & (R < .071))[..., None], lab2lin([92, 0, 6]), c)
    return [(*revolve(P, g, seed=i), 0.)]


TAPER = [[415, 0], [419, 38], [417, 39.6], [412, 39.8], [408, 37], [405, 31], [402, 28], [400, 21], [397, 18.5], [393, 15], [386, 9.5], [381, 8], [376, 6], [369, 10], [363, 13], [355, 12], [349, 6], [344, 10], [341, 10], [336, 6], [330, 6.5], [322, 11], [314, 11], [305, 9],
         [297, 6], [292, 10.4], [288, 10], [284, 5], [280, 9.5], [276, 9], [272, 5], [268, 10.4], [264, 10], [261, 5], [258, 9.4], [254, 9], [251, 5], [248.6, 13], [247.4, 28], [246, 28.6], [245, 28], [243.6, 12], [241, 9.6], [231, 9.6], [226, 10], [223.6, 10.6], [223, 10], [223, 8], [226, 7], [240, 7], [241, 0]]


def taper(i):
    P = [[r / 735, max(0, (419 - y) / 735)] for y, r in TAPER]
    return [(*revolve(P, glaze([15, 0, 0], None, var=1.4), seed=i, nt=1100), 0.)]


def chamber(i):
    P = [[0, .004], [.036, .003], [.040, 0], [.043, 0], [.049, .006], [.0525, .016], [.053, .0175], [.0515, .018], [.049, .016], [.044, .007], [.030, .005], [.0125, .006], [.0115, .010], [.0112, .034], [.0108, .0355], [.0092, .0355], [.009, .030], [0, .028]]
    c = spline([[.0535, .018], [.0535, .027], [.060, .034], [.068, .032], [.072, .025], [.068, .018], [.060, .0155], [.053, .0145]], False, 14)
    return [(*revolve(P, glaze([66, 9, 29], None, var=.7, speck=.012), seed=i), 0.), (*tube(c, .0033, flat([64, 9, 29]), (1, 1.1)), np.pi if i == 0 else 0.)]


def dish(d, h, out, ins, lip, speck=0, lipw=.0016):
    """small round dish: colour outside, inside, raw rim"""
    def f(i):
        k, m = d / .085, h / .025
        P = [[x * k, y * m] for x, y in [[0, .003], [.022, .002], [.024, 0], [.026, 0], [.033, .006], [.0405, .018], [.0425, .0245], [.042, .025], [.0405, .0245], [.036, .014], [.026, .006], [0, .005]]]

        def g(R, Z, A, s, r):
            c = np.where((s < .52)[..., None], glaze(out, None, var=.8, speck=speck)(R, Z, A, s, r), glaze(ins, None, var=.8, speck=speck)(R, Z, A, s, r))
            w = np.clip(1.5 - np.abs(Z - h) / lipw, 0, 1)[..., None]
            return c * (1 - w) + lab2lin(lip) * w
        return [(*revolve(P, g, seed=i), 0.)]
    return f


KIND = {'dish-amber': dish(.085, .025, [46, 17, 42], [48, 18, 48], [72, 10, 26]), 'dish-cream': dish(.085, .025, [70, 5, 24], [74, 4, 22], [58, 10, 28]), 'dish-speck': dish(.09, .028, [55, -1, 5], [62, -1, 5], [66, 16, 34], .02, .0026),
        'chamber': chamber, 'taper': taper, 'paulownia': paulownia, 'hiba': hiba, 'belly': belly, 'kiln23': kiln23, 'ivory21': ivory21, 'handle19': handle19, 'rattan25': rattan25, 'lowpillar': lowpillar,
        'footcup-beige': footcup([80, 6, 17]), 'footcup-black': footcup([27, 0, -1]), 'ribcup-white': ribcup([84, -1, 5]),
        'towel-red': towel(([12, 16, 14], [31, 23, 22]), ([18, 19, 18], [37, 24, 25])), 'towel-oak': towel(([22, 13, 19], [54, 14, 30]), ([36, 13, 26], [58, 13, 31])), 'rod': rod, 'boards3': boards, 'swan': swan}
GLOSS = {'taper': .07, 'paulownia': .0, 'rattan25': .0, 'belly': .05, 'kiln23': .14, 'ivory21': .10, 'lowpillar': .0, 'footcup-beige': .02, 'footcup-black': .03, 'ribcup-white': .03, 'towel-red': .05, 'towel-oak': .03, 'boards3': .02, 'swan': .42}
SPEC = {'swan': (.36, .66, .95)}
M1, M2, B1, B2 = 'mediterranean-kitchen-D1', 'mediterranean-kitchen-D2', 'boho-kitchen-D1', 'boho-kitchen-D2'
HOR = {M1: 666, M2: 756, B1: 661, B2: 663}
W_ = dict(fill=.95, warm=(.86, .96, 1.06))          # light that comes back from the board under the piece
LT = {M1: dict(light=(-.80, .55, -.45), amb=.50, key=.66, **W_), M2: dict(light=(.75, .55, -.50), amb=.52, key=.66, **W_),
      B1: dict(light=(-.80, .55, -.45), amb=.46, key=.60, **W_), B2: dict(light=(.75, .55, -.50), amb=.46, key=.58, **W_)}
ROOM = dict(light=(-.70, .60, -.50), amb=.46, key=.62, **W_)
BM0, BM1, CM0, CM1 = 'boho-master-MB0', 'boho-master-MB1', 'modern-country-master-MB0', 'modern-country-master-MB1'
# (n, step, kind, [(x, y, px per m), ..], extra)
ROWS = [
    (M1, 'd-bowl', 'belly', [(2446, 779, 402)], {}), (M1, 'o2-bowl', 'kiln23', [(2446, 779, 402)], {}), (M1, 'o3-bowl', 'ivory21', [(2446, 779, 402)], {}),
    (M2, 'd-bowl', 'belly', [(1386, 843, 443)], {}), (M2, 'o2-bowl', 'kiln23', [(1386, 843, 443)], {}), (M2, 'o3-bowl', 'ivory21', [(1386, 843, 443)], {}),
    (B1, 'd-bowl', 'handle19', [(2531, 771, 404)], {}), (B1, 'o2-bowl', 'rattan25', [(2531, 771, 404)], {}), (B1, 'o3-bowl', 'kiln23', [(2531, 771, 404)], {}),
    (B2, 'd-bowl', 'handle19', [(1452, 759, 455)], {}), (B2, 'o2-bowl', 'rattan25', [(1452, 759, 455)], {}), (B2, 'o3-bowl', 'kiln23', [(1452, 759, 455)], {}),
    (M2, 'd-paper-towel-holder', 'towel-oak', [(1511, 842, 443, 0)], dict(wall=[-16, 6, 6, .22])), (M2, 'o2-paper-towel-holder', 'towel-red', [(1511, 842, 443, 0)], dict(wall=[-16, 6, 6, .22])),
    (BM0, 'd-candle-holders', 'swan', [(1986, 983, 775, 0), (2110, 984, 775, 0)], dict(cast=.25)), (BM1, 'd-candle-holders', 'swan', [(1844, 910, 690, 0), (1941, 914, 690, 0)], {}),
    (CM0, 'o2-candle-holders', 'swan', [(1946, 999, 765, 0), (2044, 1001, 765, 0)], {}), (CM1, 'o2-candle-holders', 'swan', [(1763, 919, 600, 0), (1836, 928, 600, 0)], {}),
    ('mediterranean-master-MB0', 'o3-candle-holders', 'chamber', [(2003, 1000, 600), (2126, 1001, 600)], dict(hor=688)), ('mediterranean-master-MB1', 'o3-candle-holders', 'chamber', [(1823, 921, 690), (1911, 927, 690)], dict(hor=654)),
    ('mediterranean-master-MB0', 'o2-trinket-dish', 'dish-amber', [(738, 985, 733)], dict(hor=688)), ('mediterranean-master-MB0', 'o3-trinket-dish', 'dish-speck', [(735, 985, 733)], dict(hor=688)),
    ('mediterranean-master-MB1', 'o2-trinket-dish', 'dish-amber', [(1021, 836, 650)], dict(hor=654)), ('mediterranean-master-MB1', 'o3-trinket-dish', 'dish-speck', [(1021, 836, 650)], dict(hor=654)),
    ('japandi-master-MB1', 'o3-trinket-dish', 'dish-cream', [(1012, 838, 612)], dict(hor=646, lt=dict(amb=.36, key=.5))),
    (B1, 'd-paper-towel-holder', 'rod', [(2665, 769, 440, 0)], dict(wall=[12, 5, 6, .3])), (B1, 'o2-paper-towel-holder', 'towel-oak', [(2665, 769, 440, 0)], dict(wall=[12, 5, 6, .3])),
    (B2, 'd-paper-towel-holder', 'rod', [(1672, 756, 470, 0)], dict(wall=[-12, 5, 6, .3])), (B2, 'o2-paper-towel-holder', 'towel-oak', [(1672, 756, 470, 0)], dict(wall=[-12, 5, 6, .3])),
    (B1, 'd-candle-holders', 'swan', [(557, 920, 740, 0), (703, 905, 700, 0)], dict(edge=None)), (B2, 'o2-cutting-boards', 'boards3', [(572, 756, 455, 0)], dict(wall=[5, 4, 4, .4])), (B1, 'o2-cutting-boards', 'boards3', [(1486, 742, 455, 0)], dict(wall=[7, 4, 4, .4])),
]


def cast(P, spot, light):
    """the px of the shadow a body throws on its own surface"""
    lt = np.array(light) / np.linalg.norm(light)
    G = P - lt * (P[:, 1:2] - spot.pos[1]) / max(lt[1], .2)
    u, v = 1360 + F_ * G[:, 0] / G[:, 2], spot.hor - F_ * G[:, 1] / G[:, 2]
    m = np.zeros((H, WD), np.uint8)
    ok = (u > 0) & (u < WD - 1) & (v > 0) & (v < H - 1) & (G[:, 2] > .1)
    m[v[ok].astype(int), u[ok].astype(int)] = 1
    return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(np.float32)


def make(n, step, kind, at, x, by='fb150_w21_solids.py'):
    L, S = np.zeros((H, WD, 4), np.float32), np.ones((H, WD), np.float32)
    lt = {**LT.get(n, ROOM), **x.get('lt', {})}
    g = np.random.default_rng(3).normal(0, x.get('grain', 1.1), (H, WD, 1)).astype(np.float32)
    for i, (px, py, ppm, *r) in enumerate(sorted(at, key=lambda q: -q[1] if False else q[1])):
        sp = Spot(px, py, ppm, x.get('hor', HOR.get(n, 700)), x.get('edge'))
        pc = [(P, N, C, sp.pos, a + (r[0] if r else 0)) for P, N, C, a in KIND[kind](i)]
        q = draw(pc, sp, gloss=GLOSS.get(kind, .05), spec=SPEC.get(kind, (1, 1, 1)), floor_dark=.62, **lt)
        a = q[..., 3:]
        c = np.clip(q[..., :3] + g, 0, 255)
        T = np.vstack([p[0] for p in pc])
        an = pc[0][4]
        T = np.stack([T[:, 0] * np.cos(an) - T[:, 1] * np.sin(an), T[:, 2], T[:, 0] * np.sin(an) + T[:, 1] * np.cos(an)], 1) + sp.pos
        m = cast(T, sp, lt['light'])
        low = cast(T[T[:, 1] < sp.pos[1] + .006], sp, (0, 1, 0))
        k = x.get('cast', .5)
        s = np.maximum(cv2.GaussianBlur(m, (0, 0), x.get('sb', 4)) * k, np.clip(cv2.GaussianBlur(low, (0, 0), 1.8) * 1.25, 0, 1) * x.get('foot', .7))
        if x.get('surf'):          # the back line of the surface: the shadow does not climb the wall
            s *= cv2.GaussianBlur((np.mgrid[0:H, 0:WD][0] > x['surf']).astype(np.float32), (0, 0), 1)
        if x.get('wall'):
            dx, dy, b, k = x['wall']
            s = np.maximum(s, cv2.GaussianBlur(cv2.warpAffine(a[..., 0], np.float32([[1, 0, dx], [0, 1, dy]]), (WD, H)), (0, 0), b) * k * (np.mgrid[0:H, 0:WD][0] < py))
        S *= 1 - s
        L[..., :3] = (c * a + L[..., :3] * L[..., 3:] * (1 - a)) / np.maximum(a + L[..., 3:] * (1 - a), 1e-3)
        L[..., 3:] = a + L[..., 3:] * (1 - a)
    save(n, step, L, S, by, dict(kind=kind, at=at, method='3D body at card size through the camera of the frame (FB157)'))


def save(n, step, L, S, by, how):
    d = f'{SC}/fb148/{n}/{step}'
    os.makedirs(d, exist_ok=True)
    for f in ('light.png',):
        if os.path.exists(f'{d}/{f}') and '3D' in how.get('method', ''):
            os.remove(f'{d}/{f}')
    q = np.dstack([np.clip(L[..., :3], 0, 255), np.where(L[..., 3] < .02, 0, L[..., 3]).clip(0, 1) * 254.99]) + .5
    q[q[..., 3] < 1] = 0
    cv2.imwrite(f'{d}/layer.png', q.astype(np.uint8))
    s = np.clip(S * 255 + .5, 0, 255).astype(np.uint8)
    s[s > 252] = 255
    cv2.imwrite(f'{d}/shadow.png', s)
    ys, xs = np.nonzero(q[..., 3] > 127)
    json.dump(dict(by=by, solid=how, bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]), open(f'{d}/cut.json', 'w'))


if __name__ == '__main__':
    w = sys.argv[1:]
    for r in ROWS:
        if not w or f'{r[0]}:{r[1]}' in w or r[0] in w or r[2] in w:
            make(*r)
            print(r[0], r[1], r[2], flush=True)
