"""fb158_fix20.py: what QA round 20 asked for, row by row: FIX (repaired surfaces), BUNCH (flowers), TONE (colour after the photo of the SKU), all in code. The method is in fb158_mend.py."""
from fb158_mend import BUNCH, FIX, SCALE, SHIFT, apply, backdrop, bunch, scaled  # noqa: F401



def kinds(so):
    """bodies measured again on the photo of the SKU (round 20: bowl without a foot, flat disc, hammered body, three discs, uneven thin lines, cup that is wider below)"""
    import numpy as np
    K = so.KIND

    def bowl_round(i):
        P = [[0, .003], [.030, .001], [.036, .0005], [.046, .004], [.060, .012], [.074, .024], [.086, .038], [.094, .053], [.0985, .066], [.100, .073], [.0985, .075], [.0945, .075], [.093, .072], [.088, .054], [.078, .036], [.060, .019], [.036, .011], [0, .010]]
        g = so.wood([27, 12, 17], [44, 17, 28], 60, 12, False)
        return [(*so.revolve(P, lambda R, Z, A, s, q: g((R * np.cos(A)).ravel(), (R * np.sin(A) + Z * .8).ravel()).reshape(*R.shape, 3)), 0.)]

    def ringdisc(i):
        P = [[0, .001], [.052, .0005], [.0545, .002], [.0555, .005], [.0545, .0085], [.050, .0105], [.035, .0125], [.022, .0155], [.018, .019], [.0175, .048], [.0165, .050], [.014, .050], [.0125, .048], [.012, .02], [0, .018]]
        t = np.linspace(0, 2 * np.pi, 48)
        c = [[.0400 + .0205 * np.cos(a), .0335 + .0205 * np.sin(a)] for a in t]
        C = [[0, .02], [.0118, .02], [.0116, .11], [.0098, .20], [.0085, .207], [0, .209]]
        return [(*so.revolve(P, so.glaze([88, 2, 7], None, var=.4, speck=.012)), 0.), (*so.tube(c, .0046, so.flat([88, 2, 7])), 0.), (*so.revolve(C, so.glaze([90, 1, 12], None, var=.2)), 0.), (*so.tube([[0, .206], [0, .214]], .0009, so.flat([25, 2, 4])), 0.)]

    def hammered(i):
        P = [[0, .004], [.034, .003], [.0385, 0], [.041, .001], [.0445, .012], [.052, .035], [.0565, .060], [.0555, .085], [.048, .107], [.037, .125], [.0300, .137], [.0285, .147], [.029, .162], [.031, .177], [.0335, .187], [.0330, .190], [.0305, .189], [.026, .165], [.024, .15], [0, .14]]
        r = np.random.default_rng(5)
        D = [(a, z) for k, z in enumerate(np.arange(.014, .128, .0125)) for a in (np.arange(0, 2 * np.pi, .0145 / np.interp(z, [.0, .06, .13], [.042, .056, .036])) + (k % 2) * .13)]
        D = [(a + r.normal(0, .03), z + r.normal(0, .0012)) for a, z in D]

        def paint(R, Z, A, s_, g):
            c = so.glaze([87, 1, 9], None, var=.3)(R, Z, A, s_, g)
            f = np.zeros(R.shape, np.float32)
            for a, z in D:
                da = (A - a + np.pi) % (2 * np.pi) - np.pi
                q = ((da * R) / .0062) ** 2 + ((Z - z) / .0054) ** 2
                f += np.exp(-q) * (((Z - z) / .0054) * -.55 + (da * R / .0062) * .35 - .10)
            return c * np.clip(1 + .42 * f, .5, 1.25)[..., None]
        o = [(*so.revolve(P, paint, 0, 0, 0, 1400, 900), 0.)]
        for a in (0, np.pi):
            o.append((*so.tube(so.spline([[.0285, .160], [.037, .1655], [.0445, .160], [.0455, .150], [.040, .142], [.031, .1405]], False, 14), .0034, so.flat([86, 1, 10]), (1, 1.2)), a))
        return o

    def discs3(i):
        P = [[0, .004], [.035, .002], [.037, 0], [.0372, .002], [.0350, .015], [.0342, .028], [.0348, .042], [.0385, .054], [.0450, .0615], [.0490, .069], [.0498, .0735], [.0480, .081], [.0420, .088], [.0345, .0945], [.0335, .098], [.036, .1025], [.046, .108], [.0575, .116], [.0625, .1235], [.0625, .1275],
             [.0580, .136], [.0470, .1435], [.0350, .150], [.0318, .154], [.033, .1605], [.0375, .167], [.0385, .1715], [.036, .179], [.028, .1845], [.0225, .1875], [.0212, .193], [.0214, .2085], [.0205, .210], [.019, .209], [.018, .19], [0, .185]]
        return so.turn_(P, [83, 3, 7], var=.4, speck=.012)

    def scratched24(i):
        P = [[0, .004], [.040, .002], [.043, 0], [.0445, .002], [.0475, .020], [.0525, .050], [.0580, .085], [.0610, .120], [.0622, .155], [.0620, .180], [.0595, .200], [.0540, .215], [.0450, .2245], [.0375, .2285], [.0345, .231], [.0340, .238], [.033, .240], [.030, .239], [.030, .22], [0, .21]]
        r = np.random.default_rng(8)
        T = r.normal(0, 1, (700, 40)).astype(np.float32)
        import cv2
        T = cv2.GaussianBlur(cv2.resize(T, (1200, 700), interpolation=cv2.INTER_CUBIC), (0, 0), sigmaX=8, sigmaY=.8)
        T /= T.std()

        def paint(R, Z, A, s_, g):
            c = so.glaze([19, 0, -1], None, var=.4)(R, Z, A, s_, g)
            u = ((A % (2 * np.pi)) / (2 * np.pi) * 1199).astype(int)
            v = np.clip(Z / .24 * 699 + 3 * np.sin(A * 2 + Z * 40), 0, 699).astype(int)
            return c * np.clip(1 + .55 * T[v, u], .25, 2.2)[..., None]
        return [(*so.revolve(P, paint), 0.)]

    def facet2(i):
        h, a, b = .0945, .0338, .0412
        top = [[x * a, y * a, h] for x, y in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        bot = [[b * np.cos(t), b * np.sin(t), 0] for t in np.radians([90, 180, 270, 0])]
        g = so.wood([23, 10, 13], [36, 14, 20], 140, 7)
        P, N, C = [], [], []
        n = 640

        def tri(p, q, r_, dim=1.):
            p, q, r_ = map(np.float64, (p, q, r_))
            u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n))
            k = u + v <= 1
            u, v = u[k], v[k]
            x = p + u[:, None] * (q - p) + v[:, None] * (r_ - p)
            m = np.cross(q - p, r_ - p)
            m /= np.linalg.norm(m)
            if m @ ((p + q + r_) / 3 * [1, 1, 0]) < 0:
                m = -m
            P.append(x), N.append(np.repeat(m[None], len(x), 0)), C.append(g(x[:, 0] + x[:, 1], x[:, 2]) * dim)
        for k in range(4):
            tri(top[k], top[(k + 1) % 4], bot[k])          # a triangle that points down from each top edge to the corner of the foot under it
            tri(bot[k], bot[(k + 1) % 4], top[(k + 1) % 4])
        T, I = np.float64(top), np.float64(top) * [.84, .84, 1]
        D = I * [.9, .9, .3]
        for k in range(4):
            j = (k + 1) % 4
            tri(T[k], T[j], I[k]), tri(T[j], I[j], I[k]), tri(I[k], I[j], D[k], .35), tri(I[j], D[j], D[k], .35)
        return [(np.vstack(P), np.vstack(N), np.vstack(C), 0.)]
    K.update(bowl_round=bowl_round, ringdisc=ringdisc, hammered=hammered, discs3=discs3, scratched24=scratched24, facet2=facet2)
    so.GLOSS.update(ringdisc=.10, bowl_round=.03)


def flat_disc(sc):
    """row 41: the drawing gave the disc of the SKU a raised rim again; its upper face becomes one even, slightly domed face in code (its own colour round it, its own speckles), job f1 -> f1b"""
    import json
    import os
    import shutil
    import cv2
    import numpy as np
    a, b = f'{sc}/edit/f1', f'{sc}/edit/f1b'
    os.makedirs(b, exist_ok=True)
    t = [q for q in json.load(open(a + '/tiles.json')) if q['id'] == '41']
    json.dump(t, open(b + '/tiles.json', 'w'))
    shutil.copy(a + '/41.png', b + '/41.png')
    T = cv2.imread(a + '/41-big.png').astype(np.float32)
    u = T.shape[1] / 1000
    pol = lambda P: cv2.fillPoly(np.zeros(T.shape[:2], np.uint8), [np.int32(np.float32(p) * u) for p in P], 1)  # noqa: E731
    face = pol([[(389, 417), (400, 407.5), (420, 400), (440, 395), (460, 392), (552, 393), (575, 397), (592, 402), (602, 408), (607, 414), (604, 424), (590, 433), (570, 439.5), (540, 444), (500, 445), (460, 443), (430, 438), (405, 430), (391, 421)]])
    keep = pol([[(456, 330), (541, 330), (541, 418), (532, 424), (500, 428), (468, 424), (456, 418)], [(538, 340), (615, 340), (615, 404), (597, 415), (580, 421), (562, 421), (548, 414), (538, 404)]])
    m = (face * (1 - keep)).astype(np.float32)
    g = lambda v, s: cv2.GaussianBlur(v, (0, 0), s)  # noqa: E731
    F = g(T * m[..., None], 13 * u) / np.maximum(g(m, 13 * u), 1e-3)[..., None]
    hp = T - g(T, 2.2 * u)
    sp = np.minimum(hp + 5, 0) * (hp.mean(2, keepdims=True) < -6)          # the speckles alone
    yy, xx = np.mgrid[0:T.shape[0], 0:T.shape[1]].astype(np.float32) / u
    r = np.hypot((xx - 498) / 111, (yy - 419) / 27)
    F = F * (1.015 - .05 * np.clip((r - .75) / .25, 0, 1) ** 2)[..., None]
    w = g(cv2.erode(m, np.ones((3, 3))), 1.6 * u)[..., None] * (m[..., None] > 0)
    cv2.imwrite(b + '/41-big.png', np.clip(T * (1 - w) + (F + sp) * w, 0, 255).astype(np.uint8))


def lift_foot(n, o, S):
    """a line of the desk had stayed under the foot: 3 px off the lower edge, the shadow goes up with it"""
    import numpy as np
    o = o.copy()
    a = o[..., 3].copy()
    o[..., 3] = np.minimum(a, np.vstack([a[3:], a[:3] * 0]))
    o[o[..., 3] == 0] = 0
    return o, np.vstack([S[3:], S[:3]])


def level(n, o, S):
    """turned on a wheel: the shade in the waists leaned a little; the mean of the piece and its mirror image, with the light from the left kept"""
    import cv2
    import numpy as np
    ys, xs = np.nonzero(o[..., 3] > 127)
    y0, y1, x0, x1 = ys.min() - 4, ys.max() + 5, xs.min() - 4, xs.max() + 5
    q = o[y0:y1, x0:x1].astype(np.float32)
    P = np.dstack([q[..., :3] * q[..., 3:] / 255, q[..., 3]])
    M = (P + P[:, ::-1]) / 2
    c = M[..., :3] / np.maximum(M[..., 3:], 1) * 255
    w = (q[..., 3:] > 200).astype(np.float32)
    col = lambda v: (v * w).sum(0) / np.maximum(w.sum(0), 1)  # noqa: E731          the light across the piece, one value for each column
    ok = w[..., 0].sum(0) > .35 * w[..., 0].sum(0).max()
    k = np.nonzero(ok)[0]
    r = (col(q[..., :3]) / np.maximum(col(c), 1)).mean(1)
    r = np.interp(np.arange(len(r)), k, r[k])          # the thin rims take the light of the column beside them
    g = np.clip(cv2.GaussianBlur(np.float32(r)[None], (0, 0), 5), .85, 1.12)[..., None]
    out = np.dstack([np.clip(c * g, 0, 255), M[..., 3]])
    o = o.copy()
    o[y0:y1, x0:x1] = np.clip(out + .5, 0, 255).astype(np.uint8)
    o[o[..., 3] < 3] = 0
    return o, S


def warm_sap(n, o, S):
    """the pale stripe of sapwood came out lime; on the photo it is honey"""
    import cv2
    import numpy as np
    l_ = cv2.cvtColor(o[..., :3].astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    w = cv2.GaussianBlur(np.float32((l_[..., 2] > 24) & (l_[..., 1] < 9) & (o[..., 3] > 0)), (0, 0), 1.5)
    l_ = np.dstack([l_[..., 0] - 6 * w, l_[..., 1] + 9 * w, l_[..., 2] - 9 * w]).astype(np.float32)
    o = o.copy()
    o[..., :3] = np.clip(cv2.cvtColor(l_, cv2.COLOR_LAB2BGR) * 255 + .5, 0, 255) * (o[..., 3:] > 0)
    return o, S


def softer(n, o, S):
    """the dents came out like a golf ball: shallower and uneven, as on the photo of the SKU"""
    import cv2
    import numpy as np
    q = o[..., :3].astype(np.float32)
    a = (o[..., 3] > 0).astype(np.float32)
    g = lambda v, s: cv2.GaussianBlur(v, (0, 0), s)  # noqa: E731
    lo = g(q * a[..., None], 4) / np.maximum(g(a, 4), 1e-3)[..., None]
    r = g(np.random.default_rng(n).normal(0, 1, a.shape).astype(np.float32), 5)
    k = np.clip(.62 + .25 * r / r.std(), .25, 1.)[..., None]
    o = o.copy()
    o[..., :3] = np.clip(lo + (q - lo) * k + .5, 0, 255) * (a[..., None] > 0)
    return o, S


NEWMAT = {
    8: ('bowl_round', 'a round wooden bowl', 'thick solid acacia wood, dark reddish brown with lively darker streaks, a smooth rounded rim, matte oil finish, empty. Its bottom is ROUNDED like a ball that is a little flat underneath: NO foot, NO base ring, no stem; the side curves straight down to the tray.'),
    41: ('ringdisc', 'a low candle holder with a ring handle and one candle', 'cream ceramic with fine tan speckles and a soft glaze: a FLAT round disc with a soft rounded edge that rises gently towards the middle, with NO raised rim and no saucer shape; a short plain cylinder cup in its middle; one round ring handle on the right that leans on the cup and on the disc; one plain cream taper candle in the cup, not lit.'),
    49: ('hammered', 'a small vase with two ears', 'cream white matte ceramic. The WHOLE belly is covered with many small round shallow dents, side by side, like hammered metal, each about as wide as a fingertip: the light and shade of every dent is clearly seen. A narrow neck with a slightly flared rim and two small thin round loop ears at the neck.'),
    156: ('discs3', 'a vase of three discs', 'matte cream-beige ceramic with a very fine speckle, turned on a wheel: THREE smooth round horizontal discs one above the other with deep waists between them, the MIDDLE disc clearly the widest and the top one the smallest, on a plain straight cylinder foot, with a plain straight short cylinder neck on top. Everything is exactly level and symmetric: no twist, no spiral, no folds.'),
    65: ('scratched24', 'a barrel-shaped vase', 'matte black ceramic. Its whole body is covered with very FINE, uneven, hand-scratched horizontal lines, thin as pencil strokes, slightly wavy, broken and at irregular distances: NOT regular rings and NOT thick ribs. A full barrel shape, a round shoulder, a broad foot, a very short narrow neck.'),
    139: ('facet2', 'a faceted pen cup', 'solid walnut wood, matte, upright grain. It is a little WIDER at the foot than at the top. A square opening at the top; from every top edge one flat triangle points DOWN to a corner of the foot, and between them flat triangles point up to the corners of the opening; crisp edges, empty.'),
}
SAME = {50: 49, 157: 156, 67: 65, 140: 139, 150: 139, 151: 139}


def on_tile(P, q, box):
    """points read on a crop (x0, y0, px of the canvas per px) -> 0-1000 over the width of the tile"""
    return [((q[0] + x * q[2] - box[0]) / (box[2] - box[0]) * 1000, (q[1] + y * q[2] - box[1]) / (box[2] - box[0]) * 1000) for x, y in P]


def no_glare(n, o, S):
    """the reflection of a window on the glaze reads as a chip in the rim: the glaze round it closes over it"""
    import cv2
    import numpy as np
    x0, y0, x1, y1 = 755, 955, 785, 985
    q = o[y0:y1, x0:x1].copy()
    l_ = cv2.cvtColor(q[..., :3].astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    m = ((l_[..., 0] > 58) & (np.hypot(l_[..., 1], l_[..., 2]) < 14) & (q[..., 3] > 0)).astype(np.uint8)
    q[..., :3] = cv2.inpaint(q[..., :3].copy(), cv2.dilate(m, np.ones((3, 3), np.uint8)), 3, cv2.INPAINT_TELEA)
    o = o.copy()
    o[y0:y1, x0:x1] = q
    return o, S


def whole_foot(n, o, S):
    """the tray of the drawing hid the front corner of the block: its grain goes on down to the edge"""
    import cv2
    import numpy as np
    o = o.copy()
    ys, xs = np.nonzero(o[..., 3] > 127)
    dx, dy = int(xs.max()) - 2008, int(ys.max()) - 918          # where the drawing had it -> where it stands
    for x in range(1950, 2012):
        y = int(np.interp(x, [1950, 1962, 1999, 2012], [912, 909, 902, 900])) + dy
        for j in range(y, 926 + dy):
            if o[j, x + dx, 3]:
                o[j, x + dx, :3] = np.clip(o[y - 1 - (j - y), x + dx, :3] * .97, 0, 255)
    a = o[..., 3].astype(np.float32) / 255          # it stands: a contact shadow under both lower edges
    w = cv2.GaussianBlur(cv2.warpAffine(a, np.float32([[1, 0, 2], [0, 1, 5]]), (a.shape[1], a.shape[0])), (0, 0), 3) * (np.mgrid[0:a.shape[0], 0:a.shape[1]][0] > ys.max() - 30)
    return o, np.uint8(S * (1 - .45 * w) + .5)


def rows(R):
    """what changes in the recipe of a row"""
    for n in (*NEWMAT, *SAME):
        k, w, m = NEWMAT[SAME.get(n, n)]
        tail = R[n]['mat'].split('Seen from below')
        for q in ('trace', 'stretch', 'trust'):
            R[n].pop(q, None)
        if k == 'facet2':
            R[n]['at'] = [(*R[n]['at'][0][:3], .9)]
        R[n].update(kind=k, what=w, mat=m + (' Seen from below' + tail[1] if len(tail) > 1 else ''))
    R[13]['after'] = warm_sap
    R[156]['after'] = R[157]['after'] = level
    R[49]['after'] = R[50]['after'] = softer
    R[50]['trace'] = dict(k=1.368, band=3, auto=1, out=[[(444, 181), (538, 181), (529, 206), (541, 209), (553, 219), (557, 232), (550, 246), (535, 251), (556, 273), (569, 310), (570, 346), (561, 390), (550, 418), (443, 419.6), (427, 390), (418, 346), (420, 310), (433, 273), (450, 251), (437, 246), (430, 232), (433, 219), (444, 209), (454, 206)]], holes=[[(x + 5 * a, 231 + 7 * b) for a, b in ((1, 0), (.7, .7), (0, 1), (-.7, .7), (-1, 0), (-.7, -.7), (0, -1), (.7, -.7))] for x in (442, 545)])
    R[140]['after'] = lift_foot
    R[41]['trace'] = dict(k=1.368, band=2, auto=1, out=[[(497, 84), (501, 88), (503, 100), (506, 110), (512, 117), (513, 122), (515, 240), (518, 335), (530, 337), (536, 343), (537, 352), (538, 360), (543, 357), (549, 350), (558, 345), (570, 342), (582, 343), (595, 350), (604, 361), (610, 375), (611, 385), (608, 396), (602, 408),
                                                         (608, 413), (609, 422), (602, 432), (585, 444), (560, 452), (530, 458), (500, 460), (470, 458), (440, 453), (420, 447), (400, 436), (387, 425), (386, 417), (392, 410), (410, 401), (435, 394), (459, 391), (459.5, 345), (464, 339), (476, 335.5), (477, 240), (478, 121),
                                                         (484, 115), (489, 107), (492, 92)]], holes=[[(572, 356.5), (585, 359.5), (594, 367), (597.5, 378), (597, 389), (591, 400.5), (575, 397), (560, 394), (549, 392.5), (546.5, 381), (549, 370), (558, 361)]])
    R[73]['after'], R[98]['after'] = no_glare, whole_foot
    R[98]['trace'] = dict(k=1.368, band=0, auto=1, out=[[(388, 46), (395, 38), (415, 28), (440, 20), (473, 19), (474, 10), (480, 6), (500, 5), (520, 7), (526, 12), (526, 76), (518, 80), (518, 103), (535, 106), (542, 112), (542, 148), (570, 148.5), (607, 153), (606, 404), (538, 445), (392, 419), (389, 167),
                                                         (395, 160), (455, 149), (455, 112), (462, 106), (479, 102), (479, 79), (474, 74), (474, 37), (440, 36), (415, 42), (402, 52), (396, 58), (389, 54)]])
    R[83]['trace'] = dict(k=1.368, band=3, auto=1, out=[[(445, 92), (447, 83), (466, 80), (497, 79), (559, 81.5), (577, 88), (578, 99), (598, 112), (609, 132), (612, 151), (609, 186), (598, 248), (585, 342), (574.5, 435), (571.5, 478), (452.6, 478), (449.5, 442), (438.7, 349), (425.5, 256), (414.6, 182), (412, 147.5), (417, 124), (428.6, 107), (444, 99)]])
    R[84]['trace'] = dict(k=1.368, band=3, auto=1, out=[[(442.5, 70), (450, 64.4), (504.7, 61), (555, 65), (568, 71.4), (570, 84), (588.5, 97), (599, 115), (602, 140), (596, 186), (582, 264), (570.6, 341.6), (564.4, 403.7), (562, 442.5), (543.5, 445.6), (458, 449), (451, 438.7), (448, 396), (440, 341.6), (425.5, 248), (413.8, 167), (410.7, 128), (417.7, 105), (429, 91), (441, 83)]])
    R[10].pop('flowers')          # the twigs are not sold and did not come out of the opening
    R[39]['trace'] = dict(k=1.368, band=3, auto=1, out=[on_tile([(1034, 34), (1045, 29), (1130, 29), (1141, 35), (1139, 46), (1131, 54), (1133, 66), (1160, 84), (1182, 108), (1196, 140), (1201, 172), (1197, 210), (1188, 250), (1178, 290), (1172, 318), (1166, 332), (1140, 337),
                                                                (1085, 339), (1035, 337), (1012, 331), (1005, 312), (998, 280), (985, 240), (975, 200), (972, 165), (978, 130), (992, 104), (1015, 84), (1042, 68), (1046, 54), (1036, 45)], (210, 380, .25), R[39]['box'])])
    R[39].pop('keep', None)
    for n in (38, 39, 40, 42, 117, 133):          # the pieces in other layers went to the default of the slot itself (--fix20)
        for k in ('lift', 'cutnb', 'cover'):
            R[n].pop(k, None)


CT, SH_, TB = ('k2', 'lit-mcd2-counter'), ('k2', 'lit-mcd2-shelf'), ('k2', 'lit-mcd1-table')
TONE = {
    49: dict(L=80, a=.5, b=10, dark=1, light=1, c=.6),
    50: dict(L=81, a=.5, b=10, dark=1, light=1, c=.6),
    156: dict(L=83, a=2.5, b=9, dark=1, light=1, c=.6),
    157: dict(L=83, a=2.5, b=9, dark=1, light=1, c=.6),
    17: dict(L=82, a=1, b=7, dark=1.25, light=1.1, c=.5),
    38: dict(L=87, a=1.5, b=8, dark=.9, light=.9, c=.5),
    39: dict(L=80, a=1.5, b=11, dark=.8, light=1, c=1.),
    40: dict(L=80, a=1.5, b=11, dark=.8, light=1, c=1.),
    51: dict(L=80, a=1.5, b=11, dark=.8, light=1, c=.7),
    52: dict(L=76, a=1.5, b=11, dark=.8, light=1, c=.7),
    57: dict(L=90, a=.5, b=7, dark=.55, light=.8, c=.5),
    58: dict(L=88, a=.5, b=7, dark=.5, light=.8, c=.5),
}
FIX.update({
    57: [dict(mode='cols', area=[[(358, 338), (404, 338), (404, 443), (358, 443)]], lim=[[(355, 300), (404, 300), (404, 338), (355, 338)]], slope=-.07, over=('framed-art',)),
         dict(mode='smooth', area=[[(400, 330), (480, 335), (520, 350), (600, 400), (600, 447), (400, 447)]], lim=[[(395, 296), (520, 296), (520, 332), (700, 400), (700, 447), (395, 447)]], inside=[[(300, 200), (700, 200), (700, 447), (300, 447)]], grain=(140, -60), edge=3)],
    58: [dict(mode='smooth', area=[[(790, 480), (880, 455), (960, 470), (1060, 560), (1050, 640), (985, 700), (960, 740), (960, 845), (770, 858), (820, 700), (795, 600)]], lim=[[(600, 420), (1200, 420), (1200, 830), (600, 850)]], grain=(200, -40), edge=3),
         dict(mode='rows', area=[[(900, 838), (946, 830), (946, 899), (900, 901)]], slope=-.09, side='r', inside=[[(700, 860), (1100, 823), (1100, 1000), (700, 1000)]])],
    59: [dict(mode='smooth', area=[[(470, 640), (585, 640), (640, 690), (640, 701), (470, 701)]], inside=[[(300, 500), (900, 500), (900, 701), (300, 701)]], lim=[[(400, 560), (800, 560), (800, 699), (400, 699)]], grain=(0, -60)),
         dict(mode='rows', area=[[(470, 701), (612, 701), (612, 760), (470, 760)]], inside=[[(300, 701), (900, 701), (900, 900), (300, 900)]])],
    201: [dict(mode='smooth', area=[[(1452, 588), (1520, 588), (1520, 702), (1452, 702)]], inside=[[(1300, 500), (1541, 500), (1541, 702), (1300, 702)]], lim=[[(1340, 520), (1530, 520), (1530, 700), (1340, 700)]], grain=(-60, -20)),
          dict(mode='rows', area=[[(1442, 702), (1525, 702), (1525, 751), (1442, 751)]], inside=[[(1300, 702), (1541, 702), (1541, 900), (1300, 900)]], side='l')],
})
BUNCH.update({58: dict(area=[[(780, 440), (1070, 440), (1070, 726), (780, 726)]], at=(898, 728), to=(888, 747), k=.85)})

SHIFT.update({57: (-29, 0)})
DF = dict(mode='default')
FIX.update({
    38: [DF, dict(mode='tile', tile=CT, area=[[(1366, 604), (1446, 604), (1452, 664), (1464, 700), (1464, 770), (1360, 770)]], edge=2)],
    42: [DF, dict(mode='tile', tile=CT, area=[[(1466, 592), (1550, 592), (1550, 772), (1466, 772)]], edge=2)],
    39: [DF, dict(mode='smooth', area=[[(420, 356), (590, 356), (596, 410), (545, 412), (522, 418), (515, 430), (517, 462), (420, 462)]], lim=[[(380, 330), (500, 330), (520, 348), (640, 348), (640, 372), (500, 366), (414, 420), (414, 455), (420, 462), (406, 462), (408, 420), (380, 415)]], inside=[[(300, 200), (700, 200), (700, 461), (300, 461)]], edge=3)],
    40: [DF, dict(mode='tile', tile=TB, area=[[(842, 708), (922, 708), (918, 860), (925, 912), (828, 914), (842, 865)]], edge=2)],
})
BUNCH.update({40: dict(area=[[(838, 700), (926, 700), (926, 742), (838, 742)]], at=(878, 745), to=(880, 779), longer=(708, 741, 786), nar=.8)})
SCALE.update({51: (.87, 1), 52: (.88, 1)})
FIX.update({11: [DF, dict(mode='tile', tile=('c2', 'ja-bowl'), area=[[(792, 1182), (962, 1182), (1080, 1222), (1080, 1272), (800, 1272)]], edge=2)]})
SCALE.update({17: (.88, .88)})
SHIFT.update({13: (44, 8)})
SCALE.update({86: (.87, 1.045), 117: (.86, 1.17), 97: (.85, 1)})
FIX.update({41: [dict(DF, clip=[[(540, 600), (823, 600), (825, 942), (1100, 942), (1100, 1200), (540, 1200)]]), dict(mode='tile', tile=TB, area=[[(616, 684), (818, 684), (822, 938), (612, 952)]], edge=2)]})
LITBASE = (41,)

SHIFT.update({150: (0, 9), 151: (0, 9)})
