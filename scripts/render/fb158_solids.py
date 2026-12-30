"""fb158_solids.py ($0): the products of the thin-wheel round as plain 3D bodies at the size of the SKU, drawn after measures taken by eye from the supplier photos (no photo pixel is used).
body(kind, i) -> pieces for fb150_w21_solid.draw; stand(f, kind, at, ..) -> (layer, shadow) at canvas size through the camera of the frame: right size, right ellipse, right place.
The body is only the guide of the edit and its outline: the material comes from the paid edit (fb158_opt.py)."""
import os

os.environ.setdefault('HD_SCRATCH', '/tmp/claude-0/s/413234451779/scratchpad/w158')
import fb150_w21_solid as SO  # noqa: E402
from fb150_w21_mat import spline  # noqa: E402
from fb150_w21_solid import draw, glaze, lab2lin, revolve, tube  # noqa: E402
from fb150_w21_solids import Spot, ball, cast, flat, noise, rings, slab, wood  # noqa: E402,F401
from fb158_lib import *  # noqa: E402,F401,F403

SO.SS, SO.DENS = 3, 1.
STEP = .0004
_tube, _rev = tube, revolve


def tube(C, rad, paint, nb=(1.0, 1.0)):  # noqa: F811
    """the tube of fb150_w21_solid, also left of the axis"""
    p, n, c = _tube([[x + 10, z] for x, z in np.float64(C)], rad, lambda q: paint(q - [10, 0, 0]), nb)
    return p - [10, 0, 0], n, c


def revolve(P, paint, wave=0, phase=0, seed=0, na=2000, nt=1500):  # noqa: F811
    return _rev(P, paint, wave, phase, seed, na, nt)


def rounded(w, d, r, n=16):
    P = []
    for cx, cy, a in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180), (w / 2 - r, -d / 2 + r, 270)):
        for t in np.radians(np.linspace(a, a + 90, n)):
            P.append([cx + r * np.cos(t), cy + r * np.sin(t)])
    return P


def field(out, top, paint, z0=0., under=0., step=STEP, wave=None):
    """a lying piece: outline [[x, y], ..] in metres, top(d) = height of the upper face d metres in from the edge, side wall from z0 to top(0); under: the wall leans in by that much at the foot.
    paint(x, y, d) -> linear BGR for the face; the wall takes the colour of its edge"""
    O = np.float64(out)
    lo = O.min(0) - .004
    w, h = ((O.max(0) + .004 - lo) / step).astype(int) + 1
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.int32(np.round((O - lo) / step * 16))], 1, 8, 4)
    d = cv2.distanceTransform(m, cv2.DIST_L2, 5) * step
    Z = top(d).astype(np.float32)
    gx, gy = cv2.Sobel(Z, cv2.CV_64F, 1, 0, ksize=3) / (8 * step), cv2.Sobel(Z, cv2.CV_64F, 0, 1, ksize=3) / (8 * step)
    inner = cv2.erode(m, np.ones((3, 3), np.uint8)) > 0
    gx, gy = np.where(inner, gx, 0), np.where(inner, gy, 0)
    V, U = np.nonzero(m)
    X, Y, D = lo[0] + U * step, lo[1] + V * step, d[V, U]
    N = np.stack([-gx[V, U], -gy[V, U], np.ones(len(V))], 1)
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    P, C = [np.stack([X, Y, Z[V, U]], 1)], [paint(X, Y, D)]
    Q = [N]
    # steep parts of the face (the inside of a rim) get their own points
    r = d[V, U] < step * 1.6
    ex, ey = cv2.Sobel(d, cv2.CV_64F, 1, 0, ksize=5)[V, U], cv2.Sobel(d, cv2.CV_64F, 0, 1, ksize=5)[V, U]
    e = np.hypot(ex, ey) + 1e-9
    zt = float(top(np.zeros(1) + step)[0])
    for z in np.arange(z0, zt, step):
        k = under * (1 - (z - z0) / max(zt - z0, 1e-6))
        P.append(np.stack([X[r] + ex[r] / e[r] * k, Y[r] + ey[r] / e[r] * k, np.full(r.sum(), z)], 1))
        Q.append(np.stack([-ex[r] / e[r], -ey[r] / e[r], np.zeros(r.sum())], 1))
        C.append(C[0][r])
    steep = np.hypot(gx, gy)[V, U] > 1
    if steep.any():
        for t in np.linspace(-.5, .5, 7):
            P.append(np.stack([X[steep] + t * step, Y[steep], (Z[V, U] + t * step * gx[V, U])[steep]], 1))
            P.append(np.stack([X[steep], Y[steep] + t * step, (Z[V, U] + t * step * gy[V, U])[steep]], 1))
            Q += [N[steep]] * 2
            C += [C[0][steep]] * 2
    return np.vstack(P), np.vstack(Q), np.vstack(C)


def rimtray(h, floor, w0, w1, rnd=.002):
    """height over the distance from the edge: a rim w0 wide at h, down to the floor at w1"""
    return lambda d: np.where(d < rnd, h - rnd * (1 - np.sqrt(np.clip(1 - (1 - d / rnd) ** 2, 0, 1))), np.where(d < w0, h, np.where(d < w1, h + (floor - h) * (.5 - .5 * np.cos(np.pi * np.clip((d - w0) / (w1 - w0), 0, 1))), floor)))


def turned(P, fn):
    """revolve, then every point through fn(points, angle) (a spout, lobes, an oval)"""
    def f(pnc):
        p, n, c = pnc
        return fn(p, np.arctan2(p[:, 1], p[:, 0])), n, c
    return f(P)


def box3(x0, y0, z0, x1, y1, z1, col, step=.0007):
    P, N, C = [], [], []
    g = lambda a, b: np.arange(a, b + step, step)  # noqa: E731
    for ax, v, s in ((0, x0, -1), (0, x1, 1), (1, y0, -1), (1, y1, 1), (2, z0, -1), (2, z1, 1)):
        r = [(x0, x1), (y0, y1), (z0, z1)]
        a, b = [i for i in range(3) if i != ax]
        A, B = np.meshgrid(g(*r[a]), g(*r[b]))
        q = np.zeros((A.size, 3))
        q[:, a], q[:, b], q[:, ax] = A.ravel(), B.ravel(), v
        n = np.zeros((A.size, 3))
        n[:, ax] = s
        P.append(q)
        N.append(n)
    P, N = np.vstack(P), np.vstack(N)
    return P, N, col(P[:, 0], P[:, 1] + P[:, 2])


# ---------------------------------------------------------------- the products
def octagon(i):
    r = .125 / np.cos(np.pi / 8)
    out = [[r * np.cos(t), r * np.sin(t)] for t in np.radians(np.arange(8) * 45 + 22.5)]
    g = wood([40, 17, 26], [60, 17, 33], 90, 3, False)
    return [(*field(out, rimtray(.020, .008, .006, .016), lambda x, y, d: g(x, y), under=.006), 0.)]


def footed30(i):
    """30 x 20 x 4: a framed tray 2.8 cm high on two cross bars"""
    g = wood([19, 5, 7], [33, 8, 13], 120, 5, False)
    t = field(rounded(.30, .20, .003), lambda d: np.where(d < .009, .040, .024), lambda x, y, d: g(x, y), z0=.012)
    b = lambda x: (*box3(x - .013, -.085, 0, x + .013, .085, .0122, lambda a, c: g(a, c) * .7), 0.)  # noqa: E731
    return [(*t, 0.), b(-.095), b(.095)]


def compote(i):
    """23 x 12: a shallow bowl under a wide, almost flat lace brim, a waisted stem, a beaded round foot (photo of the SKU)"""
    P = [[0, .004], [.044, .003], [.0485, 0], [.0505, .001], [.0505, .005], [.045, .010], [.032, .020], [.0215, .034], [.0195, .046], [.024, .055], [.040, .0585], [.060, .065], [.075, .080], [.0825, .098], [.0845, .1055],
         [.094, .1085], [.106, .1135], [.1135, .1185], [.115, .1200], [.1135, .1210], [.104, .1160], [.092, .1110], [.0815, .1075], [.077, .098], [.066, .080], [.046, .068], [0, .066]]

    def scal(p, a):
        r = np.hypot(p[:, 0], p[:, 1])
        k = np.clip((r - .100) / .012, 0, 1) * (p[:, 2] > .10)
        f = np.clip(1 - p[:, 2] / .010, 0, 1) * (r > .04)
        q = p.copy()
        q[:, :2] *= (1 + (.016 * np.abs(np.cos(a * 12)) - .010) * k + .022 * np.abs(np.cos(a * 9)) * f - .01 * f)[:, None]
        return q
    return [(*turned(revolve(P, glaze([92, .5, 5], None, var=.4)), scal), 0.)]


def milkjug(i):
    P = [[0, .004], [.046, .003], [.050, 0], [.053, .001], [.057, .008], [.069, .045], [.0755, .085], [.076, .110], [.072, .145], [.0635, .180], [.054, .208], [.0485, .226], [.047, .240], [.050, .254], [.054, .264], [.0545, .267], [.053, .268], [.046, .250], [.043, .235], [.044, .22], [0, .21]]

    def spout(p, a):
        k = np.clip((p[:, 2] - .215) / .053, 0, 1) ** 1.6 * np.exp(-((np.abs(np.abs(a) - np.pi)) / .55) ** 2)
        q = p.copy()
        q[:, 0] -= .034 * k
        q[:, 2] += .012 * k
        b = np.clip((p[:, 2] - .215) / .053, 0, 1) * np.exp(-(a / .6) ** 2)
        q[:, 2] -= .002 * b
        return q
    c = spline([[.044, .247], [.062, .256], [.086, .250], [.104, .228], [.109, .196], [.100, .160], [.084, .134], [.070, .120]], False, 14)
    g = glaze([88, -1, 3], None, var=.3)
    return [(*turned(revolve(P, g), spout), 0.), (*tube(c, .0065, flat([88, -1, 3]), (.75, 1.25)), 0.)]


def scallop23(i):
    t = np.linspace(0, 2 * np.pi, 720, endpoint=False)
    r = .1135 + .0018 * np.abs(np.cos(t * 22))
    g = wood([74, 6, 26], [80, 5, 28], 90, 3, False)
    return [(*field(np.stack([r * np.cos(t), r * np.sin(t)], 1), rimtray(.020, .007, .004, .009), lambda x, y, d: g(x, y)), 0.)]


def relief(out, holes, half, col, step=STEP, soft=0):
    """an upright flat body: outline [[x, z], ..] and holes in metres, half(d) = half its thickness d metres in from an edge; front and back faces"""
    O = np.float64(out)
    lo = O.min(0) - .004
    w, h = ((O.max(0) + .004 - lo) / step).astype(int) + 1
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.int32(np.round((O - lo) / step * 16))], 1, 8, 4)
    for q in holes:
        cv2.fillPoly(m, [np.int32(np.round((np.float64(q) - lo) / step * 16))], 0, 8, 4)
    if soft:
        m = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), soft / step) > .5).astype(np.uint8)
    d = cv2.distanceTransform(m, cv2.DIST_L2, 5) * step
    T = half(d)
    gx, gz = cv2.Sobel(T, cv2.CV_64F, 1, 0, ksize=3) / (8 * step), cv2.Sobel(T, cv2.CV_64F, 0, 1, ksize=3) / (8 * step)
    V, U = np.nonzero(m)
    X, Z, t = lo[0] + U * step, lo[1] + V * step, T[V, U]
    gx, gz = gx[V, U].clip(-4, 4), gz[V, U].clip(-4, 4)
    P, N = [], []
    for s_ in (-1, 1):
        P.append(np.stack([X, s_ * t, Z], 1))
        N.append(np.stack([-gx, np.full(len(X), float(s_)), -gz], 1))
    r = d[V, U] < step * 2.2
    for q in np.linspace(-1, 1, 41):
        P.append(np.stack([X[r], t[r] * q, Z[r]], 1))
        N.append(np.stack([-gx[r], np.full(r.sum(), q), -gz[r]], 1))
    P, N = np.vstack(P), np.vstack(N)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    return P, N, col(P[:, 0], P[:, 2])


plain = lambda l_: (lambda x, z: np.repeat(lab2lin(l_)[None], len(x), 0))  # noqa: E731
rnd = lambda r, t: (lambda d: t * np.sqrt(np.clip(1 - (1 - np.clip(d / r, 0, 1)) ** 2, 0, 1)))  # noqa: E731
flat_ = lambda th, r=.002: (lambda d: th / 2 - r * (1 - np.sqrt(np.clip(1 - (1 - np.clip(d / r, 0, 1)) ** 2, 0, 1))))  # noqa: E731


def turn_(prof, lab, var=.5, speck=0, rib=None, lobes=None, lip=None, waves=0, seed=0):
    """a turned pot: profile, colour, ribs round it (number per metre), lobes (n, depth, twist)"""
    def paint(R, Z, A, s, g):
        c = glaze(lab, lip, var=var, speck=speck)(R, Z, A, s, g)
        if rib:
            c = c * (1 - .22 * (.5 + .5 * np.sin(Z * rib * 6.283 + .7 * np.sin(A * 3))))[..., None]
        return c
    q = revolve(prof, paint, seed=seed, wave=waves)
    if lobes:
        n, k, tw, zt = lobes

        def f(p, a):
            o = p.copy()
            u = np.clip(p[:, 2] / .02, 0, 1)
            o[:, :2] *= (1 + k * u * np.cos(n * a + tw * p[:, 2]))[:, None]
            o[:, 2] += zt * np.cos(n * a + tw * p[:, 2] + 1) * np.clip(p[:, 2] / p[:, 2].max(), 0, 1) ** 6
            return o
        q = turned(q, f)
    return [(*q, 0.)]


def spiraldisc(lab):
    def f(i):
        P = [[0, .001], [.055, .0005], [.058, 0], [.0598, .0012], [.0592, .0035], [.040, .0058], [.0195, .0075], [.0165, .010], [.0162, .033], [.0155, .035], [.0130, .035], [.0118, .033], [.0115, .012], [0, .011]]

        def g(R, Z, A, s, r):
            c = glaze(lab, None, var=.3)(R, Z, A, s, r)
            k = .5 + .5 * np.cos(R * 6.283 / .0032 + A)
            return c * (1 - .30 * k * ((R > .02) & (Z < .009)))[..., None]
        T = revolve([[0, .012], [.0112, .012], [.0110, .10], [.0095, .20], [.0085, .206], [0, .208]], glaze([89, 1, 13], None, var=.2))
        return [(*revolve(P, g, seed=i), 0.), (*T, 0.), (*tube([[0, .205], [0, .213]], .0009, flat([25, 2, 4])), 0.)]
    return f


def claylow(i):
    P = [[0, .003], [.026, .002], [.0275, 0], [.0285, .001], [.0287, .004], [.0287, .046], [.0292, .048], [.036, .049], [.0375, .0505], [.0385, .053], [.0465, .054], [.0475, .0555], [.0475, .0715], [.0468, .073], [.0452, .073], [.0445, .0715], [.044, .060], [.042, .058], [0, .058]]
    C = revolve([[0, .058], [.0355, .058], [.0360, .062], [.0360, .124], [.0345, .1275], [0, .128]], glaze([90, 1, 12], None, var=.2))
    return [(*revolve(P, glaze([72, 1.5, 9], None, var=.5, speck=.006), seed=i), 0.), (*C, 0.), (*tube([[0, .127], [0, .135]], .0009, flat([25, 2, 4])), 0.)]


def ringvase(i):
    t = np.radians(np.linspace(-125, 305, 160))
    c = [[.1035 * np.cos(a), .0975 + .1005 * np.sin(a)] for a in np.radians(np.linspace(-62, 74, 70))]
    neck = [[.0285, .196], [.0268, .205], [.0272, .222], [.0285, .235]]
    out = [[-.052, .0], [.052, .0]] + c + neck + [[-x, z] for x, z in neck[::-1]] + [[-x, z] for x, z in c[::-1]]
    hole = [[.037 * np.cos(a), .0935 + .0385 * np.sin(a)] for a in t]
    th = lambda d: .045 * np.sqrt(np.clip(1 - (1 - np.clip(d / .033, 0, 1)) ** 2, 0, 1))  # noqa: E731
    g = lambda x, z: lab2lin([84, 1.5, 7])[None] * (1 - .13 * (.5 + .5 * np.sin(np.hypot(x, z - .0935) * 6.283 / .0024)))[:, None]  # noqa: E731
    return [(*relief(out, [hole], th, g), 0.)]


def beadjug(i):
    P = [[0, .003], [.036, .002], [.0385, 0], [.0405, .001], [.041, .004], [.040, .007], [.050, .014], [.063, .032], [.069, .055], [.067, .080], [.056, .101], [.043, .112], [.0385, .117], [.0375, .125], [.0380, .172], [.0388, .178], [.0375, .18], [.0355, .178], [.035, .125], [0, .12]]

    def sp(p, a):
        k = np.clip((p[:, 2] - .155) / .025, 0, 1) * np.exp(-((np.abs(np.abs(a) - np.pi)) / .38) ** 2)
        q = p.copy()
        q[:, 0] -= .014 * k
        q[:, 2] += .003 * k
        return q
    B = [(.0485, .1705), (.0640, .1690), (.0770, .1610), (.0850, .1485), (.0855, .1335), (.0785, .1205), (.0670, .1110)]
    q = [(*turned(revolve(P, glaze([17, .5, .5], None, var=.4)), sp), 0.)]
    return q + [(*ball(.0092, (x, 0, z), [17, .5, .5]), 0.) for x, z in B]


def soapround(lab):
    def f(i):
        P = [[0, .003], [.036, .002], [.039, 0], [.0415, .002], [.0440, .010], [.0450, .025], [.0448, .050], [.0430, .085], [.0410, .108], [.0395, .1135], [.036, .1155], [.032, .116], [0, .116]]
        H_ = [[.0290, .1155], [.0300, .1165], [.0300, .1205], [.0280, .1212], [.0280, .1225], [.0300, .1235], [.0305, .1255], [.0305, .1415], [.0290, .1440], [.024, .1450], [0, .1450]]
        n = box3(-.066, -.0055, .1365, -.02, .0055, .1435, lambda a, b: np.repeat(lab2lin(lab)[None], len(a), 0), step=.0004)
        g = glaze(lab, None, var=.2)
        return [(*revolve(P, g, seed=i), 0.), (*revolve(H_, g), 0.), (*n, 0.)]
    return f


def bamboopump(i):
    g = wood([66, 9, 30], [75, 7, 28], 150, 4)
    b = box3(-.0335, -.0335, 0, .0335, .0335, .108, lambda a, c: g(a, c), step=.0004)
    k = [14, 0, 0]
    C = revolve([[0, .108], [.0165, .108], [.0168, .1085], [.0168, .1245], [.0155, .126], [.0075, .1265], [.0070, .128], [.0070, .160], [.0110, .1605], [.0118, .162], [.0118, .172], [.0105, .1755], [0, .178]], flatpaint(k))
    n = tube([[-.004, .169], [-.022, .1685], [-.038, .1655], [-.047, .159]], .0046, flat(k), (1, 1.05))
    return [(*b, np.pi / 4), (*C, 0.), (*n, 0.)]


def flatpaint(lab):
    return glaze(lab, None, var=.2)


def postroll(i):
    g, q = wood([66, 6, 26], [78, 4, 24], 90, 4, False), wood([68, 6, 26], [78, 4, 24], 150, 6)
    D = revolve([[0, 0], [.064, 0], [.068, .001], [.070, .004], [.070, .015], [.068, .0185], [.064, .020], [0, .020]], lambda R, Z, A, s, r: g((R * np.cos(A)).ravel(), (R * np.sin(A)).ravel()).reshape(*R.shape, 3))
    T = revolve([[.011, .019], [.0112, .022], [.0112, .288], [.0100, .291], [.0092, .296], [.0098, .300], [.0118, .306], [.0118, .314], [.0100, .319], [.006, .32], [0, .32]], lambda R, Z, A, s, r: q((R * np.sin(A)).ravel(), Z.ravel()).reshape(*R.shape, 3), nt=1300)
    from fb150_w21_solids import roll
    return [(*D, 0.), (*T, 0.), roll(.0205, .11)]


def twoear(i):
    P = [[0, .004], [.030, .003], [.0345, 0], [.037, .001], [.0405, .010], [.050, .035], [.0555, .062], [.0545, .088], [.045, .110], [.032, .125], [.0255, .136], [.0235, .148], [.024, .162], [.027, .177], [.0305, .187], [.0300, .190], [.0280, .189], [.022, .165], [.021, .15], [0, .14]]

    def dent(p, a):
        q = p.copy()
        r = np.random.default_rng(4)
        d = sum(np.sin(a * n_ + z_ * p[:, 2] + f_) for n_, z_, f_ in zip(r.integers(3, 9, 6), r.uniform(-180, 180, 6), r.uniform(0, 6, 6))) / 6
        q[:, :2] *= (1 + .035 * d * np.clip(p[:, 2] / .02, 0, 1) * np.clip((.13 - p[:, 2]) / .02, 0, 1))[:, None]
        return q
    o = [(*turned(revolve(P, glaze([86, 1, 10], None, var=.5)), dent), 0.)]
    for a in (0, np.pi):
        o.append((*tube(spline([[.0235, .166], [.034, .1695], [.0405, .160], [.038, .148], [.0285, .142], [.0245, .1435]], False, 14), .0042, flat([86, 1, 10]), (1, 1.2)), a))
    return o


def archbottle(i):
    """10 x 6 x 24 after the photo of the SKU: round shoulders, a foot a little narrower than the shoulders, an oval hole"""
    R = [[.0410, 0], [.0430, .002], [.0455, .030], [.0488, .070], [.0503, .100], [.0496, .122], [.0465, .139], [.0405, .151], [.0315, .1585], [.0215, .1630], [.0165, .1690], [.0150, .178], [.0143, .205], [.0148, .225], [.0180, .2365], [.0195, .240]]
    R = [[.0410, 0], [.0430, .002]] + spline(R[2:], False, 8).tolist() if hasattr(spline(R[2:], False, 8), 'tolist') else R
    out = [[-x, z] for x, z in R[::-1]] + R
    t = np.linspace(0, 2 * np.pi, 80, endpoint=False)
    hole = [[.0158 * np.cos(a) * (1 - .10 * np.sin(a) * -1), .080 + .0375 * np.sin(a)] for a in t]
    return [(*relief(np.float64(out), [hole], lambda d: .030 * np.sqrt(np.clip(1 - (1 - np.clip(d / .016, 0, 1)) ** 2, 0, 1)), plain([88, 0, 6])), 0.)]


def footdish(i):
    """12.9 x 4.4: a round walnut tray with a thick low rim on small light wood balls"""
    P = [[0, .0165], [.0600, .0165], [.0638, .0185], [.0648, .023], [.0648, .0405], [.0640, .0435], [.0622, .044], [.0600, .0435], [.0588, .041], [.0583, .034], [.056, .0318], [0, .0318]]
    g = wood([27, 9, 13], [40, 12, 19], 110, 8, False)
    o = [(*revolve(P, lambda R, Z, A, s, r: g((R * np.cos(A)).ravel(), (R * np.sin(A)).ravel()).reshape(*R.shape, 3)), 0.)]
    for a in np.radians([225, 315, 45, 135]):
        u, v = np.meshgrid(np.linspace(0, 2 * np.pi, 160), np.linspace(0, np.pi, 90))
        n = np.stack([np.sin(v) * np.cos(u), np.sin(v) * np.sin(u), np.cos(v)], -1).reshape(-1, 3)
        o.append((n * .0100 + [.043 * np.cos(a), .043 * np.sin(a), .0100], n, np.repeat(lab2lin([72, 8, 27])[None], len(n), 0), 0.))
    return o


def ovaldish(brown):
    def f(i):
        P = [[0, .003], [.018, .002], [.020, 0], [.022, .001], [.0225, .005], [.031, .012], [.042, .022], [.0472, .029], [.0470, .030], [.0455, .0295], [.040, .022], [.028, .012], [.016, .008], [0, .008]]

        def g(R, Z, A, s, r):
            out_ = glaze([24, 5, 7] if brown else [22, 0, 1], None, var=1.2, speck=.02)(R, Z, A, s, r)
            n = .0035 * noise(r, R.shape, 14, 26, 1.2)
            ins = s > .56
            if brown:
                band = np.clip((R + n - .0315) / .002, 0, 1) * np.clip((.0445 - R - n * .3) / .0015, 0, 1)
                return np.where(ins[..., None], out_ * (1 - band[..., None]) + lab2lin([66, 3, 26]) * band[..., None], out_)
            sp_ = np.clip(noise(r, R.shape, 300, 420, .8) - .9, 0, 1)[..., None]
            return out_ * (1 - .5 * sp_) + lab2lin([58, 2, 8]) * .5 * sp_

        def ov(p, a):
            q = p.copy()
            q[:, 1] *= .885
            r_ = np.hypot(p[:, 0], p[:, 1]) / .0472
            q[:, 2] += .0028 * np.cos(2 * a) * r_ ** 3
            return q
        return [(*turned(revolve(P, g), ov), 0.)]
    return f


def pebbletray(i):
    c = spline([[.135, .012], [.118, .058], [.066, .087], [-.004, .090], [-.074, .079], [-.122, .044], [-.135, -.008], [-.118, -.056], [-.066, -.083], [.010, -.090], [.078, -.078], [.122, -.040]], True, 40)
    g = wood([28, 13, 18], [44, 18, 28], 60, 9, False)
    return [(*field(c, rimtray(.020, .007, .005, .016, .003), lambda x, y, d: g(x, y), under=.010), 0.)]


def drumcup(i):
    P = [[0, .001], [.0285, .0005], [.030, .002], [.030, .113], [.0290, .115], [.0235, .115], [.0220, .1135], [.0215, .05], [0, .045]]
    return [(*revolve(P, glaze([85, 3, 9], None, var=.4, speck=.004)), 0.)]


def toiletbrush(i):
    k = [20, 0, -1]
    P = revolve([[0, 0], [.047, 0], [.0495, .001], [.050, .003], [.050, .247], [.0495, .249], [.0505, .250], [.0520, .251], [.0520, .255], [.0505, .256], [.0120, .2565], [.0095, .259], [.0090, .262], [.0090, .397], [.0080, .400], [0, .400]], flatpaint(k))
    return [(*P, 0.)]


def ropebasket(i):
    out = rounded(.34, .28, .06)
    col = lab2lin([85, 2, 9])

    def wall(h, z0):
        return h
    O = np.float64(out)
    P, N, C = [], [], []
    per = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([O, O[:1]]), axis=0).T))]
    t = np.linspace(0, per[-1], 5200, endpoint=False)
    Q = np.vstack([O, O[:1]])
    X, Y = np.interp(t, per, Q[:, 0]), np.interp(t, per, Q[:, 1])
    tx, ty = np.gradient(X), np.gradient(Y)
    n_ = np.stack([ty, -tx], 1) / np.hypot(tx, ty)[:, None]
    for z in np.arange(0, .15, .0004):
        row_ = z / .0125
        u = t / .021 + .5 * (np.floor(row_) % 2)
        b = np.sqrt(np.clip(1 - (2 * (row_ % 1) - 1) ** 2, .02, 1)) * np.sqrt(np.clip(1 - .8 * (2 * (u % 1) - 1) ** 2, .05, 1))
        k = .93 + .07 * z / .15
        for s_, r_ in ((1, 0), (-1, .014)):
            P.append(np.stack([X * k + n_[:, 0] * (.006 * b - r_), Y * k + n_[:, 1] * (.006 * b - r_), np.full(len(t), z)], 1))
            N.append(np.stack([n_[:, 0] * s_, n_[:, 1] * s_, np.full(len(t), (2 * (row_ % 1) - 1) * .6)], 1))
            C.append(col[None] * (.45 + .55 * b)[:, None])
    q = [(np.vstack(P), np.vstack(N), np.vstack(C), 0.)]
    for a in (0, np.pi):
        c = spline([[.168, .125], [.182, .160], [.190, .185], [.192, .195]], False, 14)
        for y in (-.045, .045):
            T = tube(c, .0055, flat([85, 2, 9]))
            q.append((T[0] + [0, y, 0], T[1], T[2], a))
        T = tube([[-.045, 0], [0, .010], [.045, 0]], .0055, flat([85, 2, 9]))
        R = np.stack([T[0][:, 1] + .192, T[0][:, 0], T[0][:, 2] + .195], 1)
        q.append((R, np.stack([T[1][:, 1], T[1][:, 0], T[1][:, 2]], 1), T[2], a))
    for x in (-.075, .070):      # two rolled towels, not sold
        a, l_ = np.meshgrid(np.linspace(0, 2 * np.pi, 900), np.linspace(-.105, .105, 700))
        r = .058
        q.append((np.stack([x + r * np.cos(a), l_, .125 + r * np.sin(a)], -1).reshape(-1, 3), np.stack([np.cos(a), 0 * a, np.sin(a)], -1).reshape(-1, 3), np.repeat(lab2lin([88, 1, 6])[None], a.size, 0), 0.))
        a, r_ = np.meshgrid(np.linspace(0, 2 * np.pi, 900), np.linspace(0, r, 240))
        sp_ = .5 + .5 * np.cos(r_ * 6.283 / .012 + a)
        q.append((np.stack([x + r_ * np.cos(a), 0 * a - .105, .125 + r_ * np.sin(a)], -1).reshape(-1, 3), np.stack([0 * a, 0 * a - 1, 0 * a], -1).reshape(-1, 3), (lab2lin([86, 1, 6])[None] * (.55 + .45 * sp_.reshape(-1, 1))), 0.))
    return q


def plate_block(w, h, th, plate, side=1):
    """walnut book end: an upright block with one light stripe near its edge, a thin black steel foot under the books"""
    def f(i):
        g = wood([26, 9, 12], [40, 13, 20], 130, 5)

        def col(x, z):
            c = g(x, z)
            s = np.clip(1.5 - np.abs(x * side + w / 2 - .016) / .0045, 0, 1)[:, None]
            return c * (1 - s) + lab2lin([68, 9, 27]) * s
        b = relief([[-w / 2, 0], [w / 2, 0], [w / 2, h], [-w / 2, h]], [], flat_(th, .0015), col)
        p = box3(-w / 2 + .008, min(-plate, 0), 0, w / 2 - .008, max(-plate, 0), .0015, lambda a, c: np.repeat(lab2lin([12, 0, 0])[None], len(a), 0))
        return [(*b, 0.), (*p, 0.)]
    return f


def jutebox(i):
    w, d, h = .38, .27, .28
    P, N, C = [], [], []
    g = np.random.default_rng(2)
    T = cv2.GaussianBlur(g.normal(0, 1, (700, 700)).astype(np.float32), (0, 0), 1)
    T /= T.std()

    def face(p0, u, v, n, dim=1.):
        a, b = np.meshgrid(np.arange(0, 1, .0009), np.arange(0, 1, .0011))
        a, b = a.ravel(), b.ravel()
        k = .93 + .07 * b
        q = p0[None] + a[:, None] * u + b[:, None] * v
        q[:, :2] *= k[:, None]
        bulge = .010 * np.sin(np.pi * a) * np.sin(np.pi * b)
        q += np.float64(n) * bulge[:, None]
        wv = .5 + .25 * (np.sign(np.sin(a * np.linalg.norm(u) * 1500)) * np.sign(np.sin(b * .28 * 1500))) + .12 * T[(b * 699).astype(int), (a * 699).astype(int)]
        P.append(q)
        N.append(np.repeat(np.float64(n)[None], len(a), 0))
        C.append(lab2lin([62, 6, 21])[None] * (1 - wv[:, None]) + lab2lin([76, 4, 20])[None] * wv[:, None])
        C[-1] *= dim * (np.clip(.25 + b, 0, 1)[:, None] if dim < 1 else 1)
    up = np.array([0, 0, h])
    for p0, u, n in (((-w / 2, -d / 2, 0), (w, 0, 0), (0, -1, 0)), ((-w / 2, d / 2, 0), (w, 0, 0), (0, 1, 0)), ((-w / 2, -d / 2, 0), (0, d, 0), (-1, 0, 0)), ((w / 2, -d / 2, 0), (0, d, 0), (1, 0, 0))):
        face(np.float64(p0), np.float64(u), up, n)
        face(np.float64(p0) * [.975, .97, 1] + [0, 0, .01], np.float64(u) * .97, up * .96, -np.float64(n), .5)
    q = [(np.vstack(P), np.vstack(N), np.vstack(C), 0.)]
    for a in (0, np.pi):
        T_ = tube(spline([[-.055, -.055], [-.052, .010], [-.035, .040], [0, .048], [.035, .040], [.052, .010], [.055, -.055]], False, 14), .004, flat([24, 14, 16]), (.7, 3.4))
        R = np.stack([T_[0][:, 1] + w / 2 + .006, T_[0][:, 0], T_[0][:, 2] + h - .01], 1)
        q.append((R, np.stack([T_[1][:, 1], T_[1][:, 0], T_[1][:, 2]], 1), T_[2], a))
    return q


def facetcup(i):
    """8 x 10 cm: square top, the sides cut into tall triangles down to a square turned by 45 degrees"""
    r, h = .0525, .10
    top = [[r * np.cos(a), r * np.sin(a), h] for a in np.radians([45, 135, 225, 315])]
    bot = [[r * 1.12 * np.cos(a), r * 1.12 * np.sin(a), 0] for a in np.radians([0, 90, 180, 270])]
    g = wood([23, 10, 13], [36, 14, 20], 140, 7)
    P, N, C = [], [], []
    n = 420

    def tri(a, b, c, dim=1.):
        a, b, c = map(np.float64, (a, b, c))
        u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n))
        k = u + v <= 1
        u, v = u[k], v[k]
        q = a + u[:, None] * (b - a) + v[:, None] * (c - a)
        m = np.cross(b - a, c - a)
        m /= np.linalg.norm(m)
        if m @ ((a + b + c) / 3 * [1, 1, 0]) < 0:
            m = -m
        P.append(q)
        N.append(np.repeat(m[None], len(q), 0))
        C.append(g(q[:, 0] + q[:, 1], q[:, 2]) * dim)
    for k in range(4):
        tri(top[k], top[(k + 1) % 4], bot[(k + 1) % 4])
        tri(bot[k], bot[(k + 1) % 4], top[k])
    # the rim and the inside
    T, I = np.float64(top), np.float64(top) * [.84, .84, 1]
    for k in range(4):
        k2 = (k + 1) % 4
        tri(T[k], T[k2], I[k])
        tri(T[k2], I[k2], I[k])
        D = I * [.6, .6, .4]
        tri(I[k], I[k2], D[k], .4)
        tri(I[k2], D[k2], D[k], .4)
    return [(np.vstack(P), np.vstack(N), np.vstack(C), 0.)]


def canecrate(i):
    w, d, h = .30, .20, .14
    blk = lab2lin([13, 0, 0])

    def face(x, z, W_):
        """black frame 2.2 cm round a panel of woven cane"""
        ins = (np.abs(x) < W_ / 2 - .024) & (z > .026) & (z < h - .024)
        k = np.maximum(np.abs(np.sin(x * 3.1416 / .0075)), np.abs(np.sin(z * 3.1416 / .0075)))
        cane = lab2lin([70, 6, 26])[None] * np.where(k > .62, 1, .12)[:, None]
        return np.where(ins[:, None], cane, blk[None])
    o = []
    for y, W_, a in ((-d / 2, w, 0), (d / 2, w, 0)):
        p, n, c = relief([[-W_ / 2, 0], [W_ / 2, 0], [W_ / 2, h], [-W_ / 2, h]], [], flat_(.012, .001), lambda x, z: face(x, z, w))
        o.append((p + [0, y, 0], n, c, 0.))
    for x in (-w / 2 + .006, w / 2 - .006):
        p, n, c = relief([[-d / 2, 0], [d / 2, 0], [d / 2, h], [-d / 2, h]], [], flat_(.012, .001), lambda x_, z: face(x_, z, d))
        o.append((np.stack([p[:, 1] + x, p[:, 0], p[:, 2]], 1), n[:, [1, 0, 2]], c, 0.))
    o.append((*box3(-w / 2, -d / 2, 0, w / 2, d / 2, .01, lambda a, b: np.repeat(blk[None], len(a), 0)), 0.))
    return o


def wavy21(i):
    P = [[0, .004], [.030, .003], [.0325, 0], [.034, .001], [.0335, .012], [.0310, .034], [.0310, .040], [.0345, .050], [.0470, .061], [.0535, .0715], [.0500, .083], [.0370, .090], [.0305, .0965], [.0325, .104], [.0480, .112], [.0600, .121], [.0630, .1265], [.0590, .135], [.0420, .143], [.0300, .148], [.0290, .152], [.0330, .160], [.0405, .167], [.0420, .1725], [.0375, .181], [.0240, .186], [.0210, .191], [.0215, .204], [.0228, .209], [.0215, .210], [.0190, .208], [.018, .19], [0, .185]]
    return turn_(P, [84, 2, 7], var=.5, speck=.012)


def ringstick(i):
    P = [[0, .001], [.050, .0005], [.053, 0], [.055, .002], [.0545, .007], [.051, .0095], [.024, .011], [.020, .013], [.0195, .047], [.0185, .050], [.0145, .050], [.0130, .048], [.0125, .02], [0, .018]]
    t = np.linspace(0, 2 * np.pi, 40)
    c = [[.0475 + .0165 * np.cos(a), .0330 + .0165 * np.sin(a)] for a in t]
    C = [[0, .02], [.0118, .02], [.0116, .11], [.0098, .20], [.0085, .207], [0, .209]]
    return [(*revolve(P, glaze([88, 2, 7], None, var=.4, speck=.012)), 0.), (*tube(c, .0062, flat([88, 2, 7])), 0.), (*revolve(C, glaze([90, 1, 12], None, var=.2)), 0.), (*tube([[0, .206], [0, .214]], .0009, flat([25, 2, 4])), 0.)]


def bowlwood(d, h, a, b, th=.0065, foot=.045, k=1.):
    def f(i):
        r = d / 2
        P = [[0, .004], [foot - .004, .003], [foot - .002, 0], [foot + .002, .001], [foot + .012, h * .10], [r * .80, h * .34], [r * .955, h * .66], [r, h * .90], [r - .0005, h - .001], [r - th * .5, h], [r - th, h - .0015], [r * .955 - th, h * .68], [r * .78 - th * .6, h * .40], [foot, h * .20], [0, h * .16]]
        g = wood(a, b, 60 * k, 12, False)
        return [(*revolve(P, lambda R, Z, A, s, q: g((R * np.cos(A)).ravel(), (R * np.sin(A) + Z * .8).ravel()).reshape(*R.shape, 3)), 0.)]
    return f


def cone23(i):
    P = [[0, .004], [.037, .003], [.0395, 0], [.0415, .001], [.042, .006], [.060, .016], [.090, .038], [.1155, .0565], [.1165, .058], [.1150, .058], [.1130, .056], [.088, .040], [.055, .018], [.030, .011], [0, .010]]

    def g(R, Z, A, s, r):
        c = glaze([15, 1, 1], None, var=1.)(R, Z, A, s, r)
        k = np.clip(1.15 - R / .062, 0, 1) * np.clip(.5 + .5 * noise(r, R.shape, 220, 320, .9), 0, 1) * (s > .52)
        return c * (1 - k[..., None]) + lab2lin([38, 15, 24]) * k[..., None]
    return [(*revolve(P, g), 0.)]


def ikebana(i):
    P = [[0, .001], [.030, .0], [.040, .002], [.060, .012], [.073, .024], [.075, .032], [.071, .043], [.055, .054], [.036, .0585], [.029, .0595], [.0275, .0585], [.027, .05], [0, .045]]

    def ov(p, a):
        q = p.copy()
        q[:, 1] *= .867
        return q
    return [(*turned(revolve(P, glaze([15, 0, 0], None, var=1., speck=.0)), ov), 0.)]


def board(out, holes, th, a, b, seed=3, k=90, up=True, lean=.14, soft=.0035):
    def f(i):
        p, n, c = relief(out, holes, flat_(th, .003), wood(a, b, k, seed, up), soft=soft)
        cs, s_ = np.cos(lean), np.sin(lean)
        R = np.array([[1, 0, 0], [0, cs, s_], [0, -s_, cs]])
        q = p @ R.T
        q[:, 2] -= q[:, 2].min()
        return [(q, n @ R.T, c, 0.)]
    return f


def circ(cx, cz, r, n=60, rz=None):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return [[cx + r * np.cos(a), cz + (rz or r) * np.sin(a)] for a in t]


def smoothpoly(P, n=30):
    return spline(P, True, n)


def eggline(w=.257, h=.34, m=.44, p=1.6, n=90):
    """the outline of the SKU photo: widest at 44 % of the height, a round foot, a narrower top"""
    lo = [[w / 2 * np.sqrt(max(1 - ((m - z) / m) ** 2, 0)), z * h] for z in m * (1 - np.cos(np.linspace(0, np.pi / 2, n)))]
    hi = [[w / 2 * max(1 - ((z - m) / (1 - m)) ** p, 0) ** (1 / p), z * h] for z in m + (1 - m) * np.sin(np.linspace(0, np.pi / 2, n))[1:]]
    R = lo + hi
    return R + [[-x, z] for x, z in R[::-1]]


egg = eggline()


def scallopboard():
    """25 x 40: scalloped long sides and foot, a slim handle with a hole up"""
    L_, w, r = .285, .125, .0205
    side = []
    n = 6
    for k in range(n):
        z0 = L_ * k / n
        for a in np.radians(np.linspace(-90, 90, 12)):
            side.append([w - .016 + .016 * np.cos(a), z0 + L_ / n * (.5 + .5 * np.sin(a))])
    bot = []
    for k in range(5):
        x0 = -(w - .012) + (2 * w - .024) * k / 5
        for a in np.radians(np.linspace(180, 360, 12)):
            bot.append([x0 + (2 * w - .024) / 5 * (.5 + .5 * np.cos(a)), .013 + .013 * np.sin(a)])
    hd = [[.070, .291], [.034, .297], [.0215, .310], [.0195, .345], [.0215, .378], [.0165, .394], [0, .400]]
    out = bot + side + hd + [[-x, z] for x, z in hd[::-1]] + [[-x, z] for x, z in side[::-1]]
    return out, [circ(0, .379, .0065)]


walnut33 = [[-.1000, .010], [-.090, .0], [.090, .0], [.1000, .010], [.105, .120], [.105, .215], [.1000, .243], [.085, .256], [.068, .262], [.060, .275], [.0590, .300], [.050, .322], [.028, .335], [.004, .335], [-.018, .322], [-.029, .300], [-.030, .275], [-.040, .262], [-.085, .256], [-.1000, .243], [-.105, .215], [-.105, .120]]
serv32 = [[-.070, .008], [-.056, .0], [.056, .0], [.075, .008], [.084, .030], [.083, .070], [.072, .180], [.066, .262], [.056, .290], [.030, .300], [-.012, .302], [-.022, .314], [-.045, .3205], [-.066, .311], [-.075, .290], [-.070, .262], [-.071, .230], [-.076, .150], [-.083, .070], [-.082, .030]]


def lpeg(i):
    """seen from the front: a round-ended bar 3 x 6.5 cm that stands off the wall on its own foot"""
    c = plain([77, 6, 21])
    cap = lambda h0, h1, w: [[w * np.cos(a), h1 - w + w * np.sin(a)] for a in np.radians(np.linspace(0, 180, 24))] + [[w * np.cos(a), h0 + w + w * np.sin(a)] for a in np.radians(np.linspace(180, 360, 24))]  # noqa: E731
    p, n, k = relief(cap(0, .065, .015), [], flat_(.022, .009), c)
    q, m, k2 = relief(cap(0, .030, .015), [], lambda d: .0225 * np.ones_like(d), c)
    return [(p + [0, -.054, 0], n, k, 0.), (q + [0, -.0225, 0], m, k2, 0.)]


def ironhook(i):
    """one black iron hook: round-headed top, straight shank, deep J"""
    k = flat([13, 0, 0])
    c = spline([[-.002, .054], [-.012, .062], [-.026, .080], [-.036, .098], [-.041, .108]], False, 14)
    b = spline([[-.004, .056], [-.0045, .020], [-.010, .006], [-.024, .0], [-.040, .006], [-.049, .022], [-.050, .028]], False, 14)
    o = []
    for q, r in ((c, .0040), (b, .0042)):
        T = tube(q, r, k, (1, 1.2))
        o.append((np.stack([T[0][:, 1], T[0][:, 0], T[0][:, 2]], 1), np.stack([T[1][:, 1], T[1][:, 0], T[1][:, 2]], 1), T[2], 0.))
    o.append((*ball(.0075, (0, -.042, .109), [13, 0, 0]), 0.))
    o.append((*ball(.0055, (0, -.050, .029), [13, 0, 0]), 0.))
    p = relief([[-.009, .030], [.009, .030], [.009, .078], [-.009, .078]], [], flat_(.005, .001), plain([13, 0, 0]))
    o.append((*p, 0.))
    return o


def brassrail(i):
    """40 cm walnut rail, four double hooks of aged brass"""
    g = wood([26, 11, 14], [38, 15, 22], 110, 5, False)
    r = .0275
    out = [[.20 - r + r * np.cos(a), .050 + r * np.sin(a)] for a in np.radians(np.linspace(-90, 90, 20))] + [[-.20 + r + r * np.cos(a), .050 + r * np.sin(a)] for a in np.radians(np.linspace(90, 270, 20))]
    p, n, c = relief(out, [], flat_(.016, .004), lambda x, z: g(x, z))
    o = [(p + [0, -.008, 0], n, c, 0.)]
    k = flat([48, 6, 28])
    for x in (-.144, -.048, .048, .144):
        for C, ra in ((spline([[-.018, .050], [-.030, .056], [-.040, .072], [-.044, .088], [-.052, .096]], False, 14), .0036), (spline([[-.018, .046], [-.022, .026], [-.032, .012], [-.046, .010], [-.055, .020], [-.056, .030]], False, 14), .0036)):
            T = tube(C, ra, k)
            o.append((np.stack([T[0][:, 1] + x, T[0][:, 0], T[0][:, 2]], 1), np.stack([T[1][:, 1], T[1][:, 0], T[1][:, 2]], 1), T[2], 0.))
        o += [(*ball(.0062, (x, -.053, .0975), [48, 6, 28]), 0.), (*ball(.0062, (x, -.056, .032), [48, 6, 28]), 0.)]
        P = box3(x - .007, -.021, .032, x + .007, -.016, .068, lambda a, b: np.repeat(lab2lin([44, 6, 26])[None], len(a), 0))
        o.append((*P, 0.))
    return o


def chipbasket(i):
    """half-round wall basket of wide wood chips 19 x 12 x 15 cm, flat back, one bent handle"""
    P, N, C = [], [], []
    a = np.linspace(np.pi, 2 * np.pi, 1500)
    for z in np.arange(0, .147, .0004):
        k = .70 + .24 * np.sqrt(1 - (1 - min(z / .038, 1)) ** 2) + .06 * np.clip(z / .12, 0, 1)
        x, y = .095 * k * np.cos(a), .115 * k * np.sin(a) * 1.
        s = (a - np.pi) / np.pi * 9
        e = np.abs(s % 1 - .5)
        c = lab2lin([62, 11, 32])[None] * np.where(e > .47, .35, .82 + .25 * np.sin(np.floor(s) * 2.4))[:, None]
        if z > .118:
            c = np.repeat(lab2lin([66, 11, 34])[None], len(a), 0) * (.75 if z < .121 else 1)
        o_ = .004 if z > .118 else 0.
        P.append(np.stack([x * (1 + o_ * 10), y * (1 + o_ * 10), np.full(len(a), z)], 1))
        N.append(np.stack([np.cos(a), np.sin(a), 0 * a], 1))
        C.append(c)
        if z > .01:
            P.append(np.stack([x * .95, y * .95, np.full(len(a), z)], 1))
            N.append(-N[-1])
            C.append(c * .45)
    b = relief([[-.066, 0], [.066, 0], [.082, .010], [.0885, .030], [.095, .10], [.095, .147], [-.095, .147], [-.095, .10], [-.0885, .030], [-.082, .010]], [], flat_(.004, .001), plain([52, 14, 34]))
    o = [(np.vstack(P), np.vstack(N), np.vstack(C), 0.), (*b, 0.)]
    h = spline([[-.046, .135], [-.047, .165], [-.040, .205], [-.020, .230], [0, .235], [.020, .230], [.040, .205], [.047, .165], [.046, .135]], False, 14)
    o.append((*tube(h, .0024, flat([31, 13, 12]), (4.2, 1)), 0.))
    return o


KIND = dict(bookend_n=lambda i: plate_block(.10, .153, .009, .06, 1)(i)[:1], scallop23=scallop23, octagon=octagon, footed30=footed30, compote=compote, milkjug=milkjug, disc_black=spiraldisc([16, 0, -1]), disc_terra=spiraldisc([50, 17, 18]), claylow=claylow, ringvase=ringvase, beadjug=beadjug, soap_black=soapround([12, 0, 0]), soap_greige=soapround([66, 2, 13]),
            bamboopump=bamboopump, postroll=postroll, twoear=twoear, archbottle=archbottle, footdish=footdish, dish_brown=ovaldish(True), dish_black=ovaldish(False), pebbletray=pebbletray, drumcup=drumcup, toiletbrush=toiletbrush, ropebasket=ropebasket,
            bookend_l=plate_block(.10, .153, .009, .098, 1), bookend_r=plate_block(.10, .153, .009, -.098, 1), jutebox=jutebox, facetcup=facetcup, canecrate=canecrate, wavy21=wavy21, ringstick=ringstick, cone23=cone23, ikebana=ikebana, lpeg=lpeg, ironhook=ironhook, brassrail=brassrail, chipbasket=chipbasket,
            bowl_light=bowlwood(.20, .07, [60, 18, 44], [68, 15, 42]), bowl_acacia=bowlwood(.20, .075, [27, 12, 17], [47, 15, 28], .007, .04),
            ovoid=lambda i: turn_([[0, .004], [.030, .003], [.034, 0], [.036, .001], [.0365, .006], [.050, .030], [.0645, .065], [.070, .100], [.067, .135], [.053, .165], [.033, .181], [.0265, .187], [.0260, .191], [.0290, .197], [.0285, .200], [.0255, .2], [.022, .19], [0, .18]], [84, 1, 9], var=2.2, speck=.004),
            folded=lambda i: turn_([[0, .004], [.050, .003], [.053, 0], [.055, .002], [.0565, .05], [.0565, .12], [.057, .19], [.0575, .226], [.056, .229], [.053, .228], [.052, .2], [0, .19]], [87, .5, 5], var=.3, lobes=(6, .085, 11, .003)),
            ribbed24=lambda i: turn_([[0, .004], [.038, .003], [.041, 0], [.043, .001], [.0485, .040], [.0570, .095], [.0635, .145], [.0650, .172], [.0615, .200], [.0520, .220], [.0430, .2275], [.0410, .230], [.0405, .238], [.0390, .240], [.0365, .239], [.035, .22], [0, .21]], [15, 0, -1], var=.5, rib=150),
            tall30w=lambda i: turn_([[0, .004], [.036, .003], [.0395, 0], [.0415, .001], [.0470, .050], [.0570, .125], [.0680, .200], [.0735, .245], [.0720, .268], [.0620, .285], [.0520, .291], [.0500, .293], [.0495, .299], [.0480, .300], [.0455, .299], [.044, .28], [0, .27]], [86, 1, 6], var=.4, rib=230),
            tall30b=lambda i: turn_([[0, .004], [.036, .003], [.0395, 0], [.0415, .001], [.0470, .050], [.0570, .125], [.0680, .200], [.0735, .245], [.0720, .268], [.0620, .285], [.0520, .291], [.0500, .293], [.0495, .299], [.0480, .300], [.0455, .299], [.044, .28], [0, .27]], [15, 0, -1], var=.4, rib=230),
            aged29=lambda i: turn_([[0, .004], [.036, .003], [.040, 0], [.042, .002], [.0550, .055], [.0720, .120], [.0870, .180], [.0905, .207], [.0870, .233], [.0720, .254], [.0560, .265], [.0510, .271], [.0520, .280], [.0555, .287], [.0545, .290], [.0500, .289], [.046, .27], [0, .26]], [58, 3, 10], var=5., speck=.03),
            bottle22b=lambda i: turn_([[0, .003], [.036, .002], [.0385, 0], [.0405, .001], [.0425, .030], [.0425, .060], [.0390, .100], [.0300, .140], [.0215, .168], [.0190, .182], [.0205, .200], [.0275, .216], [.0290, .2195], [.0275, .220], [.0245, .218], [.017, .195], [0, .18]], [15, 0, -1], var=.6, speck=.0),
            bottle22w=lambda i: turn_([[0, .003], [.036, .002], [.0385, 0], [.0405, .001], [.0425, .030], [.0425, .060], [.0390, .100], [.0300, .140], [.0215, .168], [.0190, .182], [.0205, .200], [.0275, .216], [.0290, .2195], [.0275, .220], [.0245, .218], [.017, .195], [0, .18]], [90, .5, 4], var=.4),
            board_egg=board(egg, [circ(0, .297, .0145)], .015, [44, 13, 28], [62, 13, 34], 5, 60), board_scallop=board(*scallopboard(), .015, [38, 13, 24], [56, 14, 32], 7, 70, soft=.0015), board_walnut=board(walnut33, [circ(.0145, .294, .0215)], .020, [30, 9, 13], [42, 10, 19], 9, 80), board_serv=board(serv32, [circ(-.044, .288, .0155)], .020, [38, 18, 26], [48, 20, 32], 11, 90))
GLOSS = dict(compote=.10, milkjug=.05, beadjug=.10, cone23=.06, dish_brown=.2, dish_black=.12, toiletbrush=.06, wavy21=.0)


def stand(f, kind, at, light=(-.62, .6, -.5), amb=.48, key=.62, edge=None, castk=.42, footk=.7, sb=5, surf=None, clip=None, wall=None, back=None, hor=None, reach=.15):
    """at: [(x, y, px per m, turn), ..]: the middle of the foot. Returns layer (BGRA uint8), shadow (uint8). surf: y of the back line of the surface (no shadow over it); clip: a function of (xx, yy) -> 0..1 the piece is hidden by"""
    hz = hor or horizon(f)[0]
    L, S = np.zeros((H, WD, 4), np.float32), np.ones((H, WD), np.float32)
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    if edge is not None and back is None:
        back = .045
    for i, (px, py, ppm, *r) in enumerate(sorted(at, key=lambda q: q[1])):
        if back:          # the middle of the foot is that far behind the front edge of the shelf
            z = SO.F_ / ppm
            k = z / (z + back)
            px, py, ppm = 1360 + (px - 1360) * k, hz + (py - hz) * k, ppm * k
        sp = Spot(px, py, ppm, hz, edge)
        pc = [(P, N, C, sp.pos, a + (r[0] if r else 0)) for P, N, C, a in KIND[r[1] if len(r) > 1 else kind](i)]
        q = draw(pc, sp, gloss=GLOSS.get(kind, .03), light=light, amb=amb, key=key, fill=.9, floor_dark=.62)
        T = []
        for P, _, _, pos, an in pc:
            T.append(np.stack([P[:, 0] * np.cos(an) - P[:, 1] * np.sin(an), P[:, 2], P[:, 0] * np.sin(an) + P[:, 1] * np.cos(an)], 1) + pos)
        T = np.vstack(T)
        m = cast(T, sp, light)
        low = cast(T[T[:, 1] < sp.pos[1] + .006], sp, (0, 1, 0))
        # a soft room shadow: it dies out within reach metres of the foot, so it never crosses to the wall, the curtain or past the end of the counter as a loose band
        d = cv2.distanceTransform((low < .3).astype(np.uint8), cv2.DIST_L2, 5) / (reach * ppm)
        m = m * np.clip(1 - d, 0, 1) ** 1.3
        s = np.maximum(cv2.GaussianBlur(m, (0, 0), sb) * castk, np.clip(cv2.GaussianBlur(low, (0, 0), 1.6) * 1.2, 0, 1) * footk)
        if surf is not None:
            s *= cv2.GaussianBlur((yy > (surf(xx) if callable(surf) else surf)).astype(np.float32), (0, 0), .8)
        if wall:
            dx, dy, b, k = wall
            s = np.maximum(s, cv2.GaussianBlur(cv2.warpAffine(q[..., 3], np.float32([[1, 0, dx], [0, 1, dy]]), (WD, H)), (0, 0), b) * k * ((yy < py) if footk else 1))
        if edge is not None:          # nothing falls on the front of the board
            s = s * np.clip(sp.yedge(xx) - yy + .5, 0, 1)
        S *= 1 - s
        a = q[..., 3:]
        L[..., :3] = (q[..., :3] * a + L[..., :3] * L[..., 3:] * (1 - a)) / np.maximum(a + L[..., 3:] * (1 - a), 1e-3)
        L[..., 3:] = a + L[..., 3:] * (1 - a)
    if clip is not None:
        L[..., 3] *= clip(xx, yy)
    L[..., 3] = np.where(L[..., 3] < .02, 0, L[..., 3]).clip(0, 1) * 255
    L[L[..., 3] < 1] = 0
    S = np.clip(S * 255 + .5, 0, 255).astype(np.uint8)
    S[S > 252] = 255
    return np.clip(L + .5, 0, 255).astype(np.uint8), S
