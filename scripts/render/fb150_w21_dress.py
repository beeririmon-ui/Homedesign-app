"""fb150_w21_dress.py [n:step ..] ($0, FB157): round pieces as 3D bodies at card size (fb150_w21_solids KIND) dressed with the material of our own studio still or layer: the outside of the
body takes, column by column between lip and foot, the pixels of the same outside in the source; the opening keeps the drawn one, which is only as deep as the surface gives."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb150_w21_solids as Q  # noqa: E402
from fb150_w21_lib import H, REPO, WD  # noqa: E402
from fb150_w21_relayer import source  # noqa: E402
import fb150_w21_solid as SO  # noqa: E402
from fb150_w21_solid import draw  # noqa: E402

SO.DENS = 2.0

W, S_ = 'assets/renders/wheel-studio/warm-modern/', 'assets/renders/fb148-2026-12-25/stills/'
# material: picture, px of the picture per unit of the numbers, front lip as an ellipse [cx, cy, hw, hh], outline of the underside from left to right
MAT = {
 'paulownia': (W + 'work/shelf-object/shelf-object-cj-burnt-paulownia-footed-bowl-23.webp', 512 / 460, [230, 169, 164, 14], [[66, 172], [73, 187], [91, 207], [121, 232], [151, 251], [175, 261], [200, 265], [230, 267], [260, 265], [287, 261], [306, 254], [318, 249], [345, 231], [371, 209], [387, 190], [394, 172]]),
 'belly': (W + 'dining/bowl/bowl-cj-glutinous-white-belly-bowl-21.webp', 512 / 460, [230, 198, 164, 41], [[66, 201], [71, 215], [83, 231], [104, 242], [113, 250], [119, 265], [136, 282], [166, 295], [200, 301], [230, 303], [270, 301], [304, 294], [327, 282], [342, 265], [349, 250], [361, 242], [381, 227], [392, 208], [394, 199]]),
 'kiln23': (S_ + 'still-f150-satin-bowl.webp', 1024 / 460, [230, 198, 174, 50], [[57, 204], [63, 225], [86, 261], [121, 297], [151, 312], [175, 318], [200, 321], [230, 322], [260, 321], [290, 317], [317, 309], [349, 289], [379, 254], [398, 220], [403, 200]]),
 'handle19': (S_ + 'still-f150-vine-handle-bowl.webp', 1024 / 460, [232, 226, 146, 66], [[87, 230], [90, 246], [97, 275], [112, 304], [141, 322], [180, 333], [230, 337], [280, 334], [324, 324], [353, 306], [370, 280], [377, 250], [378, 230]]),
 'footcup-beige': (('mediterranean-bath-B1', 'o2-candle'), 1, [809.3, 758, 47, 12], [[762.6, 761], [763, 790], [767, 799], [778, 804.5], [786, 808], [797, 810.6], [809, 811.4], [821, 810.6], [833, 808], [844, 804], [852, 798], [856, 790], [856.6, 761]]),
 'ribcup-white': (W + 'bath/candle/candle-cj-ribbed-matte-ceramic-candle-cup-9.webp', 512 / 460, [231, 106, 127, 43], [[105, 110], [108, 200], [114, 300], [122, 334], [145, 346], [170, 356], [200, 362], [235, 364], [270, 362], [300, 355], [323, 344], [343, 329], [352, 300], [356, 200], [358, 110]]),
 'hiba': (W + 'work/desk-candle/nightstand-objects-foxhome-hiba-ceramic-candle-500g-cream.webp', 512 / 460, [233, 190, 166, 74], [[67, 222], [72, 250], [92, 284], [122, 313], [161, 335], [200, 343], [235, 345], [280, 340], [319, 323], [353, 296], [378, 265], [390, 236], [393, 222]]),
}
ZW = {'paulownia': .032, 'kiln23': .006, 'footcup-beige': .016, 'ribcup-white': .011}         # what is lower is the foot: shaded in code, in the colour of the body
ROOM = dict(light=(-.75, .55, -.55), amb=.46, key=.62, fill=.95, warm=(.86, .96, 1.06))
DARK = dict(light=(-.75, .55, -.55), amb=.34, key=.50, fill=.7, warm=(.8, .94, 1.08))
JW, MW, CW, BW, NW = [f'{s}-work-W0' for s in ('japandi', 'mediterranean', 'modern-country', 'boho', 'nordic')]
BM, BN, BC = 'mediterranean-bath-B1', 'nordic-bath-B1', 'modern-country-bath-B1'
# (frame, step, kind, x, y of the foot, px per m, horizon, Lab of the outside, contrast, options)
ROWS = [
 (JW, 'd-shelf-object', 'paulownia', 1716, 423.5, 745, 712, [19, 3, 6], .6, dict(edge=416, lt=dict(DARK, spec=(.3, .35, .4)), wall=[26, 10, 9, .5])),
 (JW, 'o2-shelf-object', 'belly', 1716, 423, 760, 712, [70, 2, 9], 1.1, dict(edge=416, lt=DARK, wall=[26, 10, 9, .5])),
 (CW, 'd-shelf-object', 'handle19', 1716, 429, 745, 700, [76, 1, 10], 1.1, dict(edge=417, wall=[24, 9, 8, .34])),
 (CW, 'o2-shelf-object', 'kiln23', 1720, 424.5, 760, 700, [74, 5, 21], 1.1, dict(edge=417, wall=[24, 9, 8, .34])),
 (BW, 'o2-shelf-object', 'kiln23', 1694, 417, 780, 712, [66, 5, 21], 1.1, dict(edge=409, lt=DARK, wall=[16, 8, 8, .4])),
 (BM, 'd-candle', 'ribcup-white', 808, 820.5, 644, 728, [85, 0, 2], .8, dict(cast=.4)),
 (BM, 'o2-candle', 'footcup-beige', 808, 820.5, 644, 728, [74, 5, 21], .8, dict(cast=.4)),
 (BN, 'd-candle', 'footcup-beige', 787, 826, 748, 717, [74, 5, 20], .75, dict(cast=.3)),
 (BN, 'o2-candle', 'ribcup-white', 787, 826, 748, 717, [87, 0, 2], .7, dict(cast=.3)),
 (BC, 'o2-candle', 'footcup-beige', 693, 830, 740, 697, [70, 5, 20], .8, dict(cast=.35)),
 (CW, 'o2-desk-candle', 'hiba', 1772, 921, 640, 700, [73, 5, 17], .9, dict(cast=.45)),
]


def outside(k):
    """picture, lip line and foot line by column (0..1 across the lip)"""
    f, z, (cx, cy, hw, hh), U = MAT[k]
    if isinstance(f, tuple):
        i, z = source(*f, 'layer')[..., :3], 1
    else:
        i = cv2.imread(os.path.join(REPO, f), 1)
        z = i.shape[1] / 460
    u = np.linspace(0, 1, 400)
    x = cx + (2 * u - 1) * hw
    U = np.float64(U)
    return i, x * z, (cy + hh * np.sqrt(np.clip(1 - (2 * u - 1) ** 2, 0, 1))) * z, np.interp(x, U[:, 0], U[:, 1]) * z


def dress(c, ax, k, lab, con, mirror):
    """ax: alpha of the outside only; c: the drawn picture"""
    i, sx, st, sb = outside(k)
    xs = np.nonzero((ax > .5).sum(0) > 0)[0]
    x0, x1 = xs.min() - .5, xs.max() + .5
    m = ax > .5
    top = np.where(m.any(0), m.argmax(0), 0).astype(np.float32)
    bot = np.where(m.any(0), H - m[::-1].argmax(0), 0).astype(np.float32)
    # lines of the body without the steps of whole px
    t, b = [cv2.GaussianBlur(np.float32(q[xs.min():xs.max() + 1])[None], (0, 0), 1.2)[0] for q in (top, bot)]
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    r = (slice(int(top[xs].min()) - 3, int(bot[xs].max()) + 3), slice(xs.min() - 3, xs.max() + 4))
    X, Y = xx[r], yy[r]
    u = np.clip((X - x0) / (x1 - x0), .008, .992)
    T, B_ = np.interp(X, xs[0] + np.arange(len(t)), t).astype(np.float32), np.interp(X, xs[0] + np.arange(len(b)), b).astype(np.float32)
    v = np.clip((Y + .5 - T) / np.maximum(B_ - T, 1), .015, .985)
    q = (1 - u if mirror else u) * 399
    mx, my0, my1 = [np.interp(q, np.arange(400), w).astype(np.float32) for w in (sx, st, sb)]
    k_ = max(1., (sx[-1] - sx[0]) / (x1 - x0))
    i = cv2.GaussianBlur(i, (0, 0), k_ * .42) if k_ > 1.2 else i
    o = cv2.remap(i, mx, my0 + v * (my1 - my0), cv2.INTER_CUBIC).astype(np.float32)
    L = cv2.cvtColor(o / 255, cv2.COLOR_BGR2LAB)
    md = np.median(L[m[r]], 0)
    L[..., 0] = np.clip(lab[0] + (L[..., 0] - md[0]) * con, 3, 97)
    L[..., 1] = lab[1] + (L[..., 1] - md[1]) * min(1, con)
    L[..., 2] = lab[2] + (L[..., 2] - md[2]) * min(1, con)
    if lab[0] < 30:
        L[..., 1:] = np.float32(lab[1:]) + (L[..., 1:] - np.float32(lab[1:])) * .35
    o = np.clip(cv2.cvtColor(L, cv2.COLOR_LAB2BGR) * 255, 0, 255)
    a = ax[r][..., None]
    c[r] = c[r] * (1 - a) + o * a
    return c


def make(n, step, kind, x, y, ppm, hor, lab, con, o):
    e = o.get('edge')
    sp = Q.Spot(x, y, ppm, hor, (0, e, WD, e) if e else None)
    lt = o.get('lt', ROOM)
    if o.get('mirror'):
        lt = dict(lt, light=(-lt['light'][0], *lt['light'][1:]))
    body = [(P, N, C, sp.pos, a) for P, N, C, a in Q.KIND[kind](0)]
    q = draw(body, sp, gloss=Q.GLOSS.get(kind, .03), floor_dark=.62, **lt)
    P0 = body[0][0]
    na = len(P0) // int(520 * SO.DENS)
    z = P0[:, 2].reshape(-1, na)[:, 0]
    r = int(np.argmax(z)) + 1                       # rows of the outside: from the foot up to the lip
    lo = int(np.argmax(z[:r] > ZW.get(kind, -1))) * na
    f = [(w[0][lo:r * na], w[1][lo:r * na], w[2][lo:r * na], w[3], w[4]) for w in body[:1]]
    ax = draw(f, sp, **lt)[..., 3]
    if hor > y - 1e6 and e is None:                 # under the horizon the inside of the far wall is seen over the lip: it is not the outside
        full = draw(body[:1], sp, **lt)
        cy = hor - (hor - y) * 1.0
        rl = np.abs(P0[:, 0]).max()
        zl = z.max()
        yl = hor - Q.F_ * (sp.pos[1] + zl) / sp.pos[2]
        hw = P0.reshape(-1, na, 3)[r - 1, :, 0].max() * ppm
        yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
        dx = np.clip(1 - ((xx - x) / hw) ** 2, 0, 1)
        lip = yl + hw * (yl - hor) / Q.F_ * np.sqrt(dx)
        ax = np.minimum(ax, full[..., 3]) * np.clip(yy - lip + .5, 0, 1)
    base = q[..., :3].copy()
    if lo:
        fa = (q[..., 3] > .5) & (np.mgrid[0:H, 0:WD][0] > hor - Q.F_ * (sp.pos[1] + ZW[kind]) / sp.pos[2])
        L = cv2.cvtColor(base / 255, cv2.COLOR_BGR2LAB)
        if fa.any():
            md = np.median(L[fa], 0)
            L[..., 0] = np.clip(lab[0] - (9 if lab[0] < 30 else 5) + (L[..., 0] - md[0]) * .8, 3, 97)
            L[..., 1:] += np.float32(lab[1:]) - md[1:]
            fo = np.clip(cv2.cvtColor(L, cv2.COLOR_LAB2BGR) * 255, 0, 255)
            w = cv2.GaussianBlur(fa.astype(np.float32), (0, 0), .6)[..., None]
            w[cv2.dilate(fa.astype(np.uint8), np.ones((1, 5), np.uint8)) > 0] = 1
            base = base * (1 - w) + fo * w
    c = dress(base, ax, kind, lab, con, o.get('mirror'))
    for w in body[1:]:                              # handles come over the body
        h = draw([w], sp, floor_dark=.62, **lt)
        front = (np.cos(0) > 0)
        a = h[..., 3:]
        c = c * (1 - a) + h[..., :3] * a if front else c
    al = q[..., 3]
    g = np.random.default_rng(3).normal(0, o.get('grain', 1.0), (H, WD, 1)).astype(np.float32)
    c = np.clip(c + g, 0, 255)
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    S = np.ones((H, WD), np.float32)
    if e:
        w = np.clip(e - yy - .5, 0, 1)
        dx, dy, bl, k = o['wall']
        dx = -dx if o.get('mirror') else dx
        for ox, oy, b, kk in ((dx, dy, bl, k), (dx * .3, dy * .5, 3, k * .5)):
            S *= 1 - kk * cv2.GaussianBlur(cv2.warpAffine(al, np.float32([[1, 0, ox], [0, 1, oy]]), (WD, H)), (0, 0), b) * w
        col = np.nonzero((al * (np.abs(yy - e + 1.5) < 1.5)).max(0) > .5)[0]
        if len(col):
            S *= 1 - .55 * cv2.GaussianBlur(((xx >= col.min()) & (xx <= col.max()) & (np.abs(yy - e) < 1.5)).astype(np.float32), (0, 0), 1.0)
        c *= (1 - .4 * np.clip(1 - (e - yy) / 5, 0, 1) ** 2)[..., None]
    else:
        V = np.vstack([w[0] for w in body])
        V = np.stack([V[:, 0], V[:, 2], V[:, 1]], 1) + sp.pos
        low = Q.cast(V[V[:, 1] < sp.pos[1] + .005], sp, (0, 1, 0))
        S *= 1 - np.maximum(cv2.GaussianBlur(Q.cast(V, sp, lt['light']), (0, 0), 4) * o.get('cast', .4), np.clip(cv2.GaussianBlur(low, (0, 0), 1.6) * 1.2, 0, 1) * .6)
    Q.save(n, step, np.dstack([c, al]), S, 'fb150_w21_dress.py', dict(kind=kind, at=[x, y, ppm], method='3D body at card size through the camera of the frame, material of our own still laid on it (FB157)', material=str(MAT[kind][0])))


if __name__ == '__main__':
    w = sys.argv[1:]
    for r in ROWS:
        if not w or f'{r[0]}:{r[1]}' in w or r[0] in w or r[2] in w:
            make(*r)
            print(r[0], r[1], r[2], flush=True)
