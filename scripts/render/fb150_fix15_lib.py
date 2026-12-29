"""fb150_fix15_lib.py ($0, code only, FB157): the fix of QA round 15. A piece = a 3D body at card size seen by the camera of the frame; its COLOUR is not shaded in code but baked from a
picture we own (a paid edit or our own studio still): every ring of the body is laid on the same ring in the picture, every flat face on the same face, a handle on the strip of a handle.
rings(): bodies of revolution. strip(): handles. face(): flat faces. rend(): z-buffer at 5x. tone(): the colour of the room or of the SKU (LAB)."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_w21_lib import H, REPO, SC, WD, man  # noqa: E402
from fb150_w21_solid import F_, smooth  # noqa: E402

SS = 5
ST = os.path.join(REPO, 'assets/renders/fb148-2026-12-25/stills/still-')


class Spot:
    """level surface: the foot stands at frame (x, y); ppm px per metre there; hor = y of the horizon; edge = front top edge of a shelf over the horizon (hides what is under it)"""
    def __init__(s, x, y, ppm, hor, edge=None):
        z = F_ / ppm
        s.hor, s.edge, s.ppm = hor, edge, ppm
        s.pos = np.array([(x - 1360) / F_ * z, (hor - y) / F_ * z, z])
        s.phi = np.arctan2(s.pos[0], s.pos[2])          # the body is turned to the camera, so the light baked in the picture stays in place

    def yedge(s, x):
        if s.edge is None:
            return np.zeros_like(x) + 1e5
        x0, y0, x1, y1 = s.edge
        return y0 + (x - x0) * (y1 - y0) / (x1 - x0)


def still(n):
    i = cv2.imread(n if n.startswith('/') else ST + n + '.webp', -1)
    return i


def samp(im, x, y):
    n = len(x)
    w = 30000
    k = -(-n // w)
    X, Y = np.zeros(k * w, np.float32), np.zeros(k * w, np.float32)
    X[:n], Y[:n] = x, y
    return cv2.remap(im.astype(np.float32), X.reshape(k, w), Y.reshape(k, w), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(k * w, -1)[:n]


def rings(R, im, cx, ppm, front=False, fmax=84, over=1., wave=0, inn=None, mirror=False, dy=0):
    """R: [[r, h (metres), y of the ring, half width, ratio of its ellipse (picture px)], ..] in the order of the wall. front: a wall that shows only its front half: angles are kept inside fmax degrees"""
    R = np.float64(R)
    ds = np.r_[0, np.cumsum(np.hypot(R[1:, 0] - R[:-1, 0], R[1:, 1] - R[:-1, 1]) + 1e-6)]
    nt = int(ds[-1] * ppm * SS * 2.2) + 8
    na = int(R[:, 0].max() * 6.283 * ppm * SS * 1.7) + 60
    t = np.linspace(0, ds[-1], nt)
    r, h, y, w, q = [np.interp(t, ds, R[:, i]) for i in range(5)]
    ox, om = [np.interp(t, ds, R[:, i]) if R.shape[1] > 5 else np.zeros(nt) for i in (5 % R.shape[1], 6 % R.shape[1])]      # an axis that is not straight: px in the picture, metres
    A, r_ = np.meshgrid(np.linspace(0, 2 * np.pi, na, endpoint=False), r)
    h_, y_, w_, q_ = [np.repeat(v[:, None], na, 1) for v in (h, y, w, q)]
    if wave:
        h_ = h_ + wave * (np.sin(5 * A + 1) + .6 * np.sin(8 * A + 2)) * (r_ / r.max()) ** 6
    P = np.stack([r_ * np.cos(A) + om[:, None], r_ * np.sin(A), h_], -1).reshape(-1, 3)
    B = A
    if front:           # th = 0 straight to the camera
        th = np.arctan2(np.cos(A), -np.sin(A)) * min(1, fmax / 100 * over)
        B = np.arctan2(-np.cos(th), np.sin(th))
    c = np.cos(B) * (-1 if mirror else 1)
    C = samp(im, (cx + ox[:, None] + w_ * .985 * c).ravel(), (y_ - w_ * q_ * np.sin(B) + dy).ravel())
    return P, C


def strip(im, line, hw, path, rad, ppm, wid=1.0):
    """a handle: path [[x, h], ..] metres in the plane of the axis, rad = radius (one number or one per path point); colour = the strip of a handle in the picture round line [[x, y], ..], half width hw"""
    Q, L = smooth(path, 60), smooth(line, 60)

    def arc(q):
        return np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    a = arc(Q)
    n = int(a[-1] * ppm * SS * 2.2) + 10
    s = np.linspace(0, 1, n)
    C = np.stack([np.interp(s * a[-1], a, Q[:, i]) for i in (0, 1)], 1)
    b = arc(L)
    D = np.stack([np.interp(s * b[-1], b, L[:, i]) for i in (0, 1)], 1)
    k = np.linspace(0, len(np.atleast_1d(rad)) - 1, n) if np.ndim(rad) else None
    rr = np.interp(k, np.arange(len(rad)), rad) if np.ndim(rad) else np.full(n, rad)

    def nrm(q):
        T = np.gradient(q, axis=0)
        T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
        return np.stack([-T[:, 1], T[:, 0]], 1)
    Nc, Nd = nrm(C), nrm(D)                          # metres go up, picture px go down: the same side of the handle = the opposite sign
    m = int(max(rr) * 6.3 * ppm * SS * 2) + 24
    be, I = np.meshgrid(np.linspace(0, 2 * np.pi, m, endpoint=False), np.arange(n))
    co = np.cos(be)
    P = np.stack([C[I][..., 0] + co * rr[I] * Nc[I][..., 0], np.sin(be) * rr[I] * wid, C[I][..., 1] + co * rr[I] * Nc[I][..., 1]], -1).reshape(-1, 3)
    X = D[I][..., 0] - co * hw * .86 * Nd[I][..., 0]
    Y = D[I][..., 1] - co * hw * .86 * Nd[I][..., 1]
    return P, samp(im, X.ravel(), Y.ravel())


def ball(at, r, c):
    a, b = np.meshgrid(np.linspace(0, 2 * np.pi, 160), np.linspace(0, np.pi, 80))
    N = np.stack([np.cos(a) * np.sin(b), np.sin(a) * np.sin(b), np.cos(b)], -1).reshape(-1, 3)
    return N * r + np.float64(at), np.repeat(np.float32([c]), len(N), 0) * (.75 + .25 * N[:, 2:])


def face(Q, im, q, ppm, gain=1., hole=None):
    """a flat face: corners Q (metres, x right, y inward, z up) TL TR BR BL <- the same corners q in the picture. hole: [u0, v0, u1, v1] of a rounded opening"""
    Q = np.float64(Q)
    a = max(np.linalg.norm(Q[1] - Q[0]), np.linalg.norm(Q[2] - Q[3])) * ppm * SS * 1.6
    b = max(np.linalg.norm(Q[3] - Q[0]), np.linalg.norm(Q[2] - Q[1])) * ppm * SS * 1.6
    u, v = np.meshgrid(np.linspace(0, 1, int(a) + 3), np.linspace(0, 1, int(b) + 3))
    u, v = u.ravel(), v.ravel()
    if hole:
        u0, v0, u1, v1, asp = hole               # asp = width / height of the face
        ry = (v1 - v0) / 2
        dx = np.maximum(np.maximum(u0 + ry / asp - u, u - u1 + ry / asp), 0) * asp
        k = np.hypot(dx, v - (v0 + v1) / 2) > ry
        u, v = u[k], v[k]
    P = ((1 - u) * (1 - v))[:, None] * Q[0] + (u * (1 - v))[:, None] * Q[1] + (u * v)[:, None] * Q[2] + ((1 - u) * v)[:, None] * Q[3]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]), np.float32(q))
    z = M @ np.stack([u, v, np.ones_like(u)])
    return P, samp(im, z[0] / z[2], z[1] / z[2]) * gain


def turned(P, a):
    c, s = np.cos(a), np.sin(a)
    return np.stack([P[:, 0] * c - P[:, 1] * s, P[:, 0] * s + P[:, 1] * c, P[:, 2]], 1)


def world(P, sp, ang=None):
    """local (x right, y inward, z up) -> camera space; ang None = facing the camera"""
    Q = turned(P, -sp.phi if ang is None else ang)
    return np.stack([Q[:, 0], Q[:, 2], Q[:, 1]], 1) + sp.pos


def rend(pieces, sp, soft=.42, shade=0.):
    """pieces: [(points, colours, angle)] -> float BGRA of the frame, and the points in camera space. shade: dark under a near edge"""
    G = np.concatenate([world(p, sp, a) for p, c, a in pieces])
    C = np.concatenate([c for p, c, a in pieces]).astype(np.float32)
    u, v = 1360 + F_ * G[:, 0] / G[:, 2], sp.hor - F_ * G[:, 1] / G[:, 2]
    x0, y0, x1, y1 = int(u.min()) - 6, int(v.min()) - 6, int(u.max()) + 7, int(v.max()) + 7
    w, h = (x1 - x0) * SS, (y1 - y0) * SS
    i = ((v - y0) * SS).astype(int) * w + ((u - x0) * SS).astype(int)
    o = np.argsort(-G[:, 2])
    img, al, dep = np.zeros((h * w, 3), np.float32), np.zeros(h * w, np.float32), np.full(h * w, 1e9, np.float32)
    img[i[o]], al[i[o]], dep[i[o]] = C[o], 1, G[o, 2]
    img, al, dep = img.reshape(h, w, 3), al.reshape(h, w), dep.reshape(h, w)
    k = np.ones((3, 3), np.uint8)                       # pin holes between the points
    a2 = cv2.morphologyEx(al, cv2.MORPH_CLOSE, k)
    ho = (a2 > al)
    if ho.any():
        n = cv2.blur(img, (3, 3)) / np.maximum(cv2.blur(al, (3, 3)), 1e-3)[..., None]
        img[ho] = n[ho]
        al = a2
    if shade:
        near = cv2.erode(dep, np.ones((SS * 3 + 1, 1), np.uint8), anchor=(0, SS * 3))
        img = img * (1 - shade * cv2.GaussianBlur(((dep - near) > .006).astype(np.float32) * (near < 1e8) * (dep < 1e8), (0, 0), SS * .8))[..., None]
    img = cv2.GaussianBlur(img, (0, 0), SS * soft)
    al = cv2.GaussianBlur(al, (0, 0), SS * soft)
    img, al = [cv2.resize(q, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA) for q in (img, al)]
    L = np.zeros((H, WD, 4), np.float32)
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x1, WD), min(y1, H)
    s = (slice(Y0 - y0, Y1 - y0), slice(X0 - x0, X1 - x0))
    L[Y0:Y1, X0:X1, :3] = (img / np.maximum(al, 1e-3)[..., None])[s]
    L[Y0:Y1, X0:X1, 3] = al[s]
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    L[..., 3] *= np.clip(sp.yedge(xx) - yy + .5, 0, 1)
    return L, G


def lab(c):
    return cv2.cvtColor(np.clip(np.float32(c), 0, 255) / 255, cv2.COLOR_BGR2LAB)


def bgr(l_):
    return np.clip(cv2.cvtColor(np.float32(l_), cv2.COLOR_LAB2BGR) * 255, 0, 255)


def tone(L, mid, k=1., hi=None, kc=1.):
    """middle L, a, b of the piece to mid; k = contrast of the shade; hi: contrast over the middle"""
    a = L[..., 3] > .6
    q = lab(L[..., :3])
    m = np.median(q[a], 0)
    d = q[..., 0] - m[0]
    q[..., 0] = np.clip(mid[0] + np.where(d > 0, d * (hi or k), d * k), 2, 98)
    q[..., 1:] = np.float32(mid[1:]) + (q[..., 1:] - m[1:]) * kc
    L[..., :3] = bgr(q)
    return L


def refmid(n, s, prev=True):
    """middle colour of a published layer"""
    from fb150_w21_relayer import source
    L = source(n, s, 'layer').astype(np.float32) if prev else None
    q = lab(L[..., :3])
    a = L[..., 3] > 230
    return np.median(q[a], 0), q[a][:, 0].std()


def grain(L, s=1.0, seed=3):
    L[..., :3] = np.clip(L[..., :3] + np.random.default_rng(seed).normal(0, s, (H, WD, 1)).astype(np.float32), 0, 255)
    return L


def over(A, B):
    """B over A"""
    a = B[..., 3:]
    n = a + A[..., 3:] * (1 - a)
    return np.dstack([(B[..., :3] * a + A[..., :3] * A[..., 3:] * (1 - a)) / np.maximum(n, 1e-3), n])


def cast(G, sp, light):
    lt = np.array(light) / np.linalg.norm(light)
    g = G - lt * (G[:, 1:2] - sp.pos[1]) / max(lt[1], .2)
    u, v = 1360 + F_ * g[:, 0] / g[:, 2], sp.hor - F_ * g[:, 1] / g[:, 2]
    m = np.zeros((H, WD), np.uint8)
    ok = (u > 0) & (u < WD - 1) & (v > 0) & (v < H - 1) & (g[:, 2] > .1)
    m[v[ok].astype(int), u[ok].astype(int)] = 1
    return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(np.float32)


def ground(G, sp, light=(-.7, .6, -.5), k=.4, sb=4, foot=.7, fb=1.8, top=.006, surf=None, front=None):
    """shadow of a body on its own surface: cast + contact -> the part of the light that is left. surf: back line of the surface; front: [x0, y0, x1, y1] its front edge"""
    c = cv2.GaussianBlur(cast(G, sp, light), (0, 0), sb) * k
    low = cast(G[G[:, 1] < sp.pos[1] + top], sp, (0, 1, 0))
    s = np.maximum(c, np.clip(cv2.GaussianBlur(low, (0, 0), fb) * 1.25, 0, 1) * foot)
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    if surf is not None:
        s *= cv2.GaussianBlur((yy > (surf if np.isscalar(surf) else np.interp(xx[0], *np.float32(surf).T)[None])).astype(np.float32), (0, 0), 1)
    if front:
        x0, y0, x1, y1 = front
        s *= cv2.GaussianBlur((yy < y0 + (xx - x0) * (y1 - y0) / (x1 - x0)).astype(np.float32), (0, 0), .8)
    return 1 - s


def onwall(a, P, edge=None):
    """shadow on the wall behind: P = [(dx, dy, blur, strength), ..]; edge(x) -> only over the board"""
    S = np.ones((H, WD), np.float32)
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    w = 1 if edge is None else np.clip(edge(xx) - yy - .5, 0, 1)
    for dx, dy, b, k in P:
        S *= 1 - k * cv2.GaussianBlur(cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (WD, H)), (0, 0), b) * w
    return S


def save(n, step, L, S, how):
    d = f'{SC}/fb148/{n}/{step}'
    os.makedirs(d, exist_ok=True)
    q = np.dstack([np.clip(L[..., :3], 0, 255), np.where(L[..., 3] < .02, 0, L[..., 3]).clip(0, 1) * 254.99]) + .5
    q[q[..., 3] < 1] = 0
    cv2.imwrite(f'{d}/layer.png', q.astype(np.uint8))
    s = np.clip(S * 255 + .5, 0, 255).astype(np.uint8)
    s[s > 252] = 255
    cv2.imwrite(f'{d}/shadow.png', s)
    ys, xs = np.nonzero(q[..., 3] > 127)
    json.dump(dict(by='fb150_w21', script='fb150_fix15.py', solid=how, bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]), open(f'{d}/cut.json', 'w'))
    print(n, step, [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1], flush=True)
