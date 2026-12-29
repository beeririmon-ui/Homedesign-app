"""fb150_w21_solid.py ($0, FB157): plain round ceramics as real 3D bodies through the camera of the frame, for surfaces over the horizon where no studio still has the right view.
Camera: level, f 1813 px at 2720, principal point (1360, horizon). The shelf comes from its front top edge line in the frame; its direction from the vanishing point on the horizon.
A piece = profile [[r, z], ..] in metres turned round its axis (outside up, over the lip, inside down), plus tubes (handles). Dense points, z-buffer at 5x, simple light, then blur to the frame's own sharpness."""
import cv2
import numpy as np

F_ = 1813.0
SS = 5
DENS = 1.0        # more points for pieces larger than about 100 px


class Shelf:
    def __init__(s, x0, y0, x1, y1, hor, h):
        """front top edge (x0, y0)-(x1, y1) in frame px, h = height of the shelf over the camera, metres"""
        s.e, s.hor, s.h = (x0, y0, x1, y1), hor, h
        k = (y1 - y0) / (x1 - x0)
        vx = x0 + (hor - y0) / k if abs(k) > 1e-4 else 1e9
        d = np.array([(vx - 1360) / F_, 0, 1.0])
        s.along = d / np.linalg.norm(d)
        if s.along[0] < 0:
            s.along = -s.along             # to the right in the frame
        s.inward = np.array([-s.along[2], 0, s.along[0]])
        if s.inward[2] < 0:
            s.inward = -s.inward

    def yedge(s, x):
        x0, y0, x1, y1 = s.e
        return y0 + (x - x0) * (y1 - y0) / (x1 - x0)

    def at(s, x, back):
        y = s.yedge(x)
        z = s.h * F_ / (s.hor - y)
        return np.array([(x - 1360) / F_ * z, s.h, z]) + s.inward * back


def lab2lin(L):
    c = cv2.cvtColor(np.float32([[L]]), cv2.COLOR_LAB2BGR)[0, 0]
    return np.clip(c, 0, 1) ** 2.2


def smooth(P, n=60):
    """a rounded line through the profile points: centripetal Catmull-Rom, sharp only where points are close together"""
    P = np.float64(P)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    o = []
    for i in range(1, len(P) - 2):
        p = P[i - 1:i + 3]
        t = np.r_[0, np.cumsum(np.maximum(np.hypot(*np.diff(p, axis=0).T), 1e-6) ** .5)]
        q = np.linspace(t[1], t[2], max(4, n * 4 // (len(P) - 3)), endpoint=False)[:, None]
        L = lambda a_, b_, ta, tb: (tb - q) / (tb - ta) * a_ + (q - ta) / (tb - ta) * b_  # noqa: E731
        A1, A2, A3 = L(p[0], p[1], t[0], t[1]), L(p[1], p[2], t[1], t[2]), L(p[2], p[3], t[2], t[3])
        o.append(L(L(A1, A2, t[0], t[2]), L(A2, A3, t[1], t[3]), t[1], t[2]))
    o = np.vstack(o + [P[-2:-1]])
    o[:, 0] = np.maximum(o[:, 0], 0)
    return o


def revolve(P, paint, wave=0, phase=0, seed=0, na=2600, nt=520):
    """points, normals, colours. paint(r, z, a, s, rng) -> linear BGR"""
    na, nt = int(na * DENS), int(nt * DENS)
    Q = smooth(P)
    k = np.arange(len(Q), dtype=float)
    ds = np.r_[0, np.cumsum(np.hypot(*np.diff(Q, axis=0).T) + 1e-7)]
    t = np.interp(np.linspace(0, ds[-1], nt), ds, k)            # even steps along the wall, else long walls get holes
    C = np.stack([np.interp(t, k, Q[:, 0]), np.interp(t, k, Q[:, 1])], 1)
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    a = np.linspace(0, 2 * np.pi, na, endpoint=False)
    A, R = np.meshgrid(a, C[:, 0])
    Z = np.repeat(C[:, 1:2], na, 1)
    rm = C[:, 0].max()
    w = wave * (np.sin(5 * A + phase) + .6 * np.sin(8 * A + 2 * phase + 1)) * (R / rm) ** 4
    X, Y = (R + w * .5) * np.cos(A), (R + w * .5) * np.sin(A)
    Z = Z + w
    nr, nz = np.repeat(T[:, 1:2], na, 1), np.repeat(-T[:, 0:1], na, 1)
    N = np.stack([nr * np.cos(A), nr * np.sin(A), nz], -1).reshape(-1, 3)
    s = np.repeat((t / t[-1])[:, None], na, 1)
    return np.stack([X, Y, Z], -1).reshape(-1, 3), N, paint(R, Z, A, s, np.random.default_rng(seed)).reshape(-1, 3)


def tube(C, rad, paint, nb=(1.0, 1.0)):
    """a handle: centre line C [[x, z], ..] in the plane of the axis and the direction +x, radii rad * nb (in the plane, across)"""
    Q = smooth(C, int(50 * DENS ** 2))
    T = np.gradient(Q, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    b = np.linspace(0, 2 * np.pi, int(160 * DENS), endpoint=False)
    B, I = np.meshgrid(b, np.arange(len(Q)))
    n = np.stack([T[:, 1], -T[:, 0]], 1)
    q = Q[I]
    off = np.cos(B)[..., None] * n[I] * rad * nb[0]
    P = np.stack([q[..., 0] + off[..., 0], np.sin(B) * rad * nb[1], q[..., 1] + off[..., 1]], -1).reshape(-1, 3)
    N = np.stack([np.cos(B) * n[I][..., 0], np.sin(B), np.cos(B) * n[I][..., 1]], -1).reshape(-1, 3)
    return P, N, paint(P)


def draw(pieces, shelf, W=2720, H=1530, light=(-.62, .5, -.6), amb=.42, key=.62, gloss=.22, gain=1.0, soft=1.0, floor_dark=.45, shade=.5, fill=.30, warm=(1, 1, 1), spec=(1, 1, 1)):
    """pieces: [(points, normals, colours, position in 3D (foot), turn angle)] -> BGRA of the frame, without the part the shelf hides"""
    lt = np.array(light) / np.linalg.norm(light)
    ax, inn, up = shelf.along, shelf.inward, np.array([0, 1.0, 0])
    A = []
    for P, N, C, pos, ang in pieces:
        ca, sa = np.cos(ang), np.sin(ang)
        x, y = P[:, 0] * ca - P[:, 1] * sa, P[:, 0] * sa + P[:, 1] * ca
        nx, ny = N[:, 0] * ca - N[:, 1] * sa, N[:, 0] * sa + N[:, 1] * ca
        A.append((pos + x[:, None] * ax + y[:, None] * inn + P[:, 2:] * up, nx[:, None] * ax + ny[:, None] * inn + N[:, 2:] * up, C, P[:, 2]))
    G, N, C, hz = [np.concatenate(v) for v in zip(*A)]
    u, v = 1360 + F_ * G[:, 0] / G[:, 2], shelf.hor - F_ * G[:, 1] / G[:, 2]
    x0, y0, x1, y1 = int(u.min()) - 6, int(v.min()) - 6, int(u.max()) + 7, int(v.max()) + 7
    iu, iv = ((u - x0) * SS).astype(int), ((v - y0) * SS).astype(int)
    w, h = (x1 - x0) * SS, (y1 - y0) * SS
    view = -G / np.linalg.norm(G, axis=1, keepdims=True)
    N = N * np.where((N * view).sum(1, keepdims=True) < 0, -1, 1)
    d = np.clip((N @ lt + .25) / 1.25, 0, 1)
    sky = .5 + .5 * N[:, 1]
    hv = view + lt
    hv /= np.linalg.norm(hv, axis=1, keepdims=True)
    sp = np.clip((N * hv).sum(1), 0, 1) ** 38 * gloss
    # darker close to the board and under a rim that looks down
    ao = np.clip(floor_dark + hz / .035, floor_dark, 1)
    fr = np.clip(1 - (N * view).sum(1), 0, 1) ** 3                       # the room mirrored in the glaze: a wide soft window on the left, a thin sheen at the rim of the body
    win = np.exp(-((N @ np.cross(up, lt) - .10) / .13) ** 2) * np.clip(N[:, 1] + .75, 0, 1) * gloss * .9
    E = (amb * ((fill * np.clip(1.35 - sky, 0, 1))[:, None] * np.float64(warm) + (.85 * sky + fill * (1 - np.clip(1.35 - sky, 0, 1)))[:, None]) + (key * d)[:, None]) * ao[:, None] * C + (sp + win + fr * gloss * .25)[:, None] * np.float64(spec) * ao[:, None]
    o = np.argsort(-G[:, 2])
    idx = iv[o] * w + iu[o]
    img, al = np.zeros((h * w, 3), np.float32), np.zeros(h * w, np.float32)
    dep = np.full(h * w, 1e9, np.float32)
    img[idx], al[idx], dep[idx] = E[o], 1, G[o, 2]
    img, al, dep = img.reshape(h, w, 3), al.reshape(h, w), dep.reshape(h, w)
    # contact shade between stacked pieces: where a much nearer rim lies right above in the picture
    k = np.ones((SS * 3 + 1, 1), np.uint8)
    near = cv2.erode(dep, k, anchor=(0, SS * 3))      # the px above
    img *= (1 - shade * cv2.GaussianBlur(((dep - near) > .012).astype(np.float32) * (near < 1e8) * al, (0, 0), SS * .7))[..., None]
    img = cv2.GaussianBlur(img, (0, 0), SS * .42 * soft)
    a2 = cv2.GaussianBlur(al, (0, 0), SS * .42 * soft)
    img = cv2.resize(img, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    a2 = cv2.resize(a2, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    col = np.clip(img / np.maximum(a2, 1e-3)[..., None] * gain, 0, 1) ** (1 / 2.2) * 255
    L = np.zeros((H, W, 4), np.float32)
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    L[Y0:Y1, X0:X1, :3] = col[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    L[Y0:Y1, X0:X1, 3] = a2[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    L[..., 3] *= np.clip(shelf.yedge(xx) - yy + .5, 0, 1)
    return L


def glaze(lab, lip=None, lipw=.0016, zl=None, var=1.2, speck=0, bands=()):
    base = lab2lin(lab)
    lp = lab2lin(lip) if lip else None
    sp = lab2lin([30, 6, 12])

    def f(R, Z, A, s, g):
        n = cv2.GaussianBlur(g.normal(0, 1, (R.shape[0] // 4 + 1, R.shape[1] // 8 + 1)).astype(np.float32), (0, 0), 3)
        n = cv2.resize(n, (R.shape[1], R.shape[0]), interpolation=cv2.INTER_CUBIC) * var * .11
        C = base * (1 + n)[..., None]
        for z0, z1, l_ in bands:
            w = np.clip((Z - z0) / .0012 + .5, 0, 1) * np.clip((z1 - Z) / .0012 + .5, 0, 1)
            C = C * (1 - w[..., None]) + lab2lin(l_) * w[..., None]
        if speck:
            q = cv2.resize((g.random((R.shape[0] // 3 + 1, R.shape[1] // 7 + 1)) > 1 - speck).astype(np.float32), (R.shape[1], R.shape[0]), interpolation=cv2.INTER_LINEAR)
            C = C * (1 - .55 * q[..., None]) + sp * .55 * q[..., None]
        if lp is not None:
            z = Z.max() if zl is None else zl
            w = np.clip(1.5 - np.abs(Z - z) / lipw, 0, 1)[..., None]
            C = C * (1 - w) + lp * w
        return C
    return f


def plate(d, h, base, lip=.004):
    r, b = d / 2, base / 2
    return [[0, .004], [b - .006, .004], [b - .003, 0], [b, 0], [b + .002, .005], [b + (r - b) * .55, h * .5], [r - .004, h - lip], [r, h - .0015], [r - .001, h], [r - .005, h - .001], [b + (r - b) * .4, h * .42], [b * .8, .008], [0, .008]]


def bowl(d, h, base):
    r, b = d / 2, base / 2
    return [[0, .005], [b - .003, .003], [b - .002, 0], [b, 0], [b + .001, .006], [b + (r - b) * .62, h * .3], [r * .955, h * .66], [r, h - .001], [r - .001, h], [r - .004, h - .002], [r * .9, h * .62], [b * .9, h * .2], [0, .012]]
