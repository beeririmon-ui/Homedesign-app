"""Room geometry for two views of one room (FB170, geometry prep 2026-12-31). $0, no model calls.

One camera per frame, read from site/tools/tour/<frame>.<style>.json `camera_def` (never from the plan's camera list: D2 is
drawn at yaw -86 in some styles and -91 in others). Axes as docs/house-plan.json: metres, X right, Y west, Z up; yaw positive = left.
Shift lens, tilt 0: verticals stay vertical, one focal length on both axes.

  c = Cam.load('master', 'mediterranean')      c.px([x,y,z]) -> (u,v)      c.depth(p)      c.ppm(p) px per metre facing the camera
  c.on('z', 0, (u,v)) -> the floor point under a pixel; c.on('y', 17.66, (u,v)) -> the wall point
  plane_H(c1, c2, 'y', 17.66) -> 3x3, pixels of c1 to pixels of c2 for everything ON that plane
  pan_H(c1, c2)               -> 3x3 for EVERYTHING, products included; only for two frames that share the camera point (baths, kitchens)
  warp(img, H, plane=..., cam=...) -> (picture, mask): the mask leaves out what is behind the camera or outside the picture
  quad(c, centre, w, h, axis) -> the four pixels of a flat w x h metre object on a wall ('x','y') or lying ('z')
  box(c, base, w, d, h)       -> the pixel box of an upright object standing on `base`

python3.12 geo2.py -> the unit checks. Runs in plain numpy; cv2 only inside warp."""
import json, math, os
import numpy as np
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')) + '/'
AX = {'x': 0, 'y': 1, 'z': 2}
FR = {'MB0': 'master', 'MB1': 'master-mb1', 'B1': 'bath-b1', 'B2': 'bath', 'D1': 'dining', 'D2': 'dining-d2', 'M0-B': 'living-room'}


class Cam:
    def __init__(s, loc, yaw, lens=24, u0=.5, v0=.5, size=(2720, 1530), name=''):
        s.C = np.array(loc, float); s.yaw = yaw; s.W, s.H = size; s.F = lens / 36 * s.W; s.name = name
        s.c = np.array([u0 * s.W, v0 * s.H]); t = math.radians(yaw)
        # rows: right, down, forward
        s.R = np.array([[math.cos(t), -math.sin(t), 0], [0, 0, -1], [-math.sin(t), -math.cos(t), 0]])
        s.K = np.array([[s.F, 0, s.c[0]], [0, s.F, s.c[1]], [0, 0, 1]])

    @classmethod
    def load(cls, frame, style):
        frame = FR.get(frame, frame); j = json.load(open(R + f'site/tools/tour/{frame}.{style}.json')); d = j['camera_def']
        return cls(d['loc'], d['yaw'], d['lens'], d['u0'], d['v0'], j['canvas'], f'{frame}.{style}')

    def px(s, p):
        """pixel(s) of world point(s); NaN when behind the camera"""
        q = (np.atleast_2d(np.asarray(p, float)) - s.C) @ s.R.T; z = np.where(q[:, 2] > .02, q[:, 2], np.nan)
        o = q[:, :2] / z[:, None] * s.F + s.c
        return o if np.ndim(p) == 2 else tuple(o[0])

    def depth(s, p): return float((np.asarray(p, float) - s.C) @ s.R[2])
    def ppm(s, p): return s.F / s.depth(p)

    def on(s, axis, value, uv):
        """world point where the ray of pixel uv meets the plane axis=value; None when the ray never meets it"""
        r = s.R.T @ np.linalg.inv(s.K) @ [uv[0], uv[1], 1.]; i = AX[axis]
        if abs(r[i]) < 1e-9: return None
        k = (value - s.C[i]) / r[i]
        return s.C + k * r if k > 0 else None

    def plane(s, axis, value):
        """3x3: (a, b, 1) metres on the plane -> homogeneous pixel; a, b = the two other axes in the order x, y, z"""
        i = AX[axis]; o = [k for k in range(3) if k != i]; e = np.zeros((3, 3)); e[o[0], 0] = 1; e[o[1], 1] = 1; e[i, 2] = value
        e[:, 2] -= s.C
        return s.K @ s.R @ e

    def inside(s, uv, m=0): return -m <= uv[0] <= s.W + m and -m <= uv[1] <= s.H + m


def plane_H(a, b, axis, value): return b.plane(axis, value) @ np.linalg.inv(a.plane(axis, value))


def pan_H(a, b):
    if np.abs(a.C - b.C).max() > 1e-6: raise ValueError(f'{a.name} and {b.name} do not share the camera point: only planes can be mapped')
    return b.K @ b.R @ a.R.T @ np.linalg.inv(a.K)


def apply(H, p):
    q = np.c_[np.atleast_2d(p), np.ones(len(np.atleast_2d(p)))] @ H.T
    return q[:, :2] / q[:, 2:]


def warp(img, H, size=(2720, 1530), src_mask=None):
    """picture and mask in the target view. H maps source to target, up to a positive scale"""
    import cv2
    h, w = img.shape[:2]; m = np.full((h, w), 255, np.uint8) if src_mask is None else src_mask
    o = cv2.warpPerspective(img, H, size, flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    a = cv2.warpPerspective(m, H, size, flags=cv2.INTER_LINEAR)
    # the source ray must be in front: sign of the third coordinate of H^-1 on the target grid equals the sign at a true inner point
    G = np.linalg.inv(H); xs, ys = np.meshgrid(np.arange(size[0]), np.arange(size[1])); z = G[2, 0] * xs + G[2, 1] * ys + G[2, 2]
    g = G @ (H @ [w / 2, h / 2, 1.]); 
    return o, np.where(np.sign(z) == np.sign(g[2]), a, 0).astype(np.uint8)


def quad(c, centre, w, h, axis):
    """top-left, top-right, bottom-right, bottom-left pixels. axis 'y': on a wall that faces +Y; 'x': on a wall that faces -X
    or +X; 'z': lying flat, w along X, h along Y (the far edge first)"""
    p = np.array(centre, float); a = {'y': [1, 0, 0], 'z': [1, 0, 0], 'x': [0, 1, 0]}[axis]; b = [0, 1, 0] if axis == 'z' else [0, 0, -1]
    a = np.array(a, float); b = np.array(b, float)
    if (c.R[0] @ a) < 0: a = -a
    if axis == 'z' and c.R[2] @ b > 0: b = -b
    return c.px(np.array([p - a * w / 2 - b * h / 2, p + a * w / 2 - b * h / 2, p + a * w / 2 + b * h / 2, p - a * w / 2 + b * h / 2]))


def box(c, base, w, d, h):
    """pixel box of a block w (along X) x d (along Y) x h standing on base; d=None: round, diameter w"""
    x, y, z = base
    if d is None:
        t = np.linspace(0, 2 * math.pi, 24, endpoint=False); pts = [[x + w / 2 * math.cos(k), y + w / 2 * math.sin(k), zz] for k in t for zz in (z, z + h)]
    else: pts = [[x + i * w / 2, y + j * d / 2, zz] for i in (-1, 1) for j in (-1, 1) for zz in (z, z + h)]
    q = c.px(np.array(pts, float))
    return [float(np.nanmin(q[:, 0])), float(np.nanmin(q[:, 1])), float(np.nanmax(q[:, 0])), float(np.nanmax(q[:, 1]))]


def checks():
    a, b = Cam.load('MB0', 'boho'), Cam.load('MB1', 'boho'); r = []
    def ok(n, e, lim=.01): r.append(e <= lim); print(('ok  ' if e <= lim else 'FAIL'), n, f'{e:.4f} px')
    # 1 the formula that painted the approved boho master (geo.py)
    W, H = 2720, 1530; F = 24 / 36 * W; C = {'mb0': ((-.7, 21.05, 1.05), 0, .5, .46), 'mb1': ((1.6, 21.2, 1.05), 33.7, .5, .418)}
    def P(c, p):
        (x, y, z), t, u0, v0 = C[c]; t = math.radians(t); d = np.array(p, float) - [x, y, z]; f = d @ [-math.sin(t), -math.cos(t), 0]; q = d @ [math.cos(t), -math.sin(t), 0]
        return np.array([u0 * W + F * q / f, v0 * H - F * d[2] / f])
    g = np.random.default_rng(0); pts = np.c_[g.uniform(-2, 1, 60), g.uniform(17.66, 19.4, 60), g.uniform(0, 2.3, 60)]
    ok('geo.py = geo2.py, both boho master views', max(np.abs(c.px(p) - P(k, p)).max() for p in pts for k, c in (('mb0', a), ('mb1', b))))
    # 2 pixel -> world -> pixel on every kind of plane
    for ax in 'xyz':
        i = AX[ax]; ok(f'pixel -> plane {ax} -> pixel', max(np.abs(np.array(c.px(c.on(ax, p[i], c.px(p)))) - c.px(p)).max() for p in pts for c in (a, b)))
    # 3 homographies
    w = pts.copy(); w[:, 1] = 17.66; ok('bed wall MB1 -> MB0', np.abs(apply(plane_H(b, a, 'y', 17.66), b.px(w)) - a.px(w)).max())
    w = pts.copy(); w[:, 2] = 0; ok('floor MB0 -> MB1', np.abs(apply(plane_H(a, b, 'z', 0), a.px(w)) - b.px(w)).max())
    for s in ('boho', 'mediterranean', 'modern-country'):
        for p, q, box_ in (('B2', 'B1', (4.8, 6.2, 10, 11.5)), ('D1', 'D2', (4.5, 7.2, 1.8, 4.1))):
            c, d = Cam.load(p, s), Cam.load(q, s); w = np.c_[g.uniform(*box_[:2], 60), g.uniform(*box_[2:], 60), g.uniform(0, 2, 60)]
            ok(f'pan {p} -> {q} {s}, points at any depth', np.abs(apply(pan_H(c, d), c.px(w)) - d.px(w)).max())
    # 4 the approved boho master pictures themselves: SIFT on the bed wall, MB1 seen through the wall homography
    import cv2
    D = R + 'assets/renders/room-real-boho-master-2026-12-31/'; A, B = cv2.imread(D + 'mb0--v3.png'), cv2.imread(D + 'mb1--v3.png')
    w, m = warp(B, plane_H(b, a, 'y', 17.66)); x0, x1, y0, y1 = 850, 1900, 130, 780; s = cv2.SIFT_create(6000)
    k1, d1 = s.detectAndCompute(cv2.cvtColor(A[y0:y1, x0:x1], 6), None); k2, d2 = s.detectAndCompute(cv2.cvtColor(w[y0:y1, x0:x1], 6), m[y0:y1, x0:x1])
    v = np.array([np.subtract(k2[p.trainIdx].pt, k1[p.queryIdx].pt) for p, q in cv2.BFMatcher().knnMatch(d1, d2, k=2) if p.distance < .75 * q.distance])
    n = np.hypot(*v.T); n = n[n < 60]; print(f'     boho master pictures, bed wall MB1 on MB0: {len(n)} matches, median {np.median(n):.1f} px')
    print('all ok' if all(r) else 'FAILED'); return all(r)


if __name__ == '__main__': checks()
