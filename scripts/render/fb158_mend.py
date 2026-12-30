"""fb158_mend.py ($0): the room behind an option, repaired in code from the room itself (QA round 20a: no straight-edged patches, no double light).
FIX: row -> list of surfaces, each painted only inside its own area, from the px of the same surface round it, so it meets the room with no step:
  dict(area=[polygons], mode='smooth', grain=(dx, dy))     plain wall: a smooth field from round the area, with the grain of the wall dx, dy away
  dict(area=[..], mode='rows', slope=0, span=12)           shelf, counter, runner: every line goes on from left to right (slope: dy over dx of its lines), one-sided with side='l' | 'r'
  lim=[polygons]                                           the surface: px outside it are never read
The repaired px travel in the layer of the option (with the light of the lamps in them, a layer keeps that off), so plate and neighbours stay as they are.
bunch(n, B): flowers of the default picture, told from the repaired wall B, scaled and moved into the new mouth."""
from fb158_near import fill
from fb158_lib import *  # noqa: F401,F403

FIX, BUNCH, SHIFT, SCALE = {}, {}, {}, {}


def polys(ps, soft=0.):
    m = np.zeros((H * 2, WD * 2), np.uint8)
    for p in ps:
        cv2.fillPoly(m, [np.int32((np.float32(p) + .25) * 2)], 255)
    m = cv2.resize(m, (WD, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    return cv2.GaussianBlur(m, (0, 0), soft) if soft else m


def old(f, sl, g):
    """the place of the old layer, g px wider"""
    return cv2.dilate((im(row(f, sl)['layer'])[..., 3] > 0).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * g + 1,) * 2))


def smooth(B, m, kn, q):
    ys, xs = np.nonzero(cv2.dilate(m, np.ones((121, 121), np.uint8)))
    z = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    k = kn[z]
    num, den = cv2.GaussianBlur(B[z] * k[..., None], (0, 0), 3), cv2.GaussianBlur(k, (0, 0), 3)
    F = np.where(den[..., None] > .02, num / np.maximum(den, .02)[..., None], 0)
    F = cv2.GaussianBlur(fill(F.astype(np.float32), k), (0, 0), q.get('soft', 5))
    hp = (B - cv2.GaussianBlur(B, (0, 0), 2.5))[z][k > .99]          # the grain of the wall: as strong as it is round the area, never a copy of an edge
    sd = 1.48 * np.median(np.abs(hp - np.median(hp, 0)), 0)
    g = np.random.default_rng(7).normal(0, 1, F.shape).astype(np.float32)
    g = g.mean(2, keepdims=True) * 1.5 + g * .3
    g = cv2.GaussianBlur(g, (0, 0), .7)
    g /= g.std((0, 1))
    o = B.copy()
    o[z] = F + g * sd * q.get('gk', 1.)
    return o


def tiled(B, m, kn, q):
    """the same place without the piece from a paid tile (job, id), its tone carried in smoothly from everything round the area"""
    from fb158_near import tilepic
    T = tilepic(*q['tile'])[0]
    if q.get('dxy'):
        T = cv2.warpAffine(T, np.float32([[1, 0, q['dxy'][0]], [0, 1, q['dxy'][1]]]), (WD, H))
    v = cv2.erode((T.sum(2) > 0).astype(np.uint8), np.ones((9, 9), np.uint8))
    d = cv2.GaussianBlur(B, (0, 0), 1.5) - cv2.GaussianBlur(T, (0, 0), 1.5)
    k = (kn > 0) & (v > 0) & (np.abs(d).max(2) < q.get('thr', 30))
    ys, xs = np.nonzero(cv2.dilate(m, np.ones((161, 161), np.uint8)) & v)
    z = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    o = B.copy()
    o[z] = T[z] + cv2.GaussianBlur(fill(d[z].astype(np.float32), k[z].astype(np.float32)), (0, 0), q.get('soft', 8))
    return np.where(v[..., None] > 0, o, B)


def cols_(B, m, kn, q):
    t = lambda a: np.ascontiguousarray(a.transpose(1, 0, 2) if a.ndim == 3 else a.T)  # noqa: E731
    return t(rows_(t(B), t(m), t(kn), q))


def rows_(B, m, kn, q):
    """along the lines of the surface: the value on both sides of the area goes on, with the texture beside it"""
    s = q.get('slope', 0.)
    M = np.float32([[1, 0, 0], [-s, 1, 0]])
    b = cv2.warpAffine(B, M, (B.shape[1], B.shape[0]), flags=cv2.INTER_CUBIC)
    m_ = cv2.warpAffine(m.astype(np.float32), M, (B.shape[1], B.shape[0])) > .01
    k = cv2.warpAffine(kn, M, (B.shape[1], B.shape[0])) > .99
    o, sp, sd = b.copy(), q.get('span', 12), q.get('side')
    for y in np.nonzero(m_.any(1))[0]:
        u = np.nonzero(m_[y])[0]
        for g in np.split(u, np.nonzero(np.diff(u) > 1)[0] + 1):
            x0, x1 = g[0], g[-1] + 1
            L = [x for x in range(x0 - 1, max(x0 - 260, 0), -1) if k[y, x] and not m_[y, x]][:260]
            R = [x for x in range(x1, min(x1 + 260, B.shape[1])) if k[y, x] and not m_[y, x]][:260]
            if sd == 'l':
                R = []
            if sd == 'r':
                L = []
            t = ((np.arange(x0, x1) - x0 + .5) / (x1 - x0))[:, None]
            f = lambda I: b[y, I[:sp]].mean(0) if len(I) >= 3 else None  # noqa: E731
            a, c = f(L), f(R)
            if a is None and c is None:
                continue
            a, c = c if a is None else a, a if c is None else c
            v = a * (1 - t) + c * t
            I = L if len(L) >= len(R) else R
            j = np.arange(x1 - x0)
            p = len(I)
            j = np.abs((j % (2 * p - 2 or 1)) - (p - 1)) if p > 1 else j * 0
            I = np.array(I)
            tx = b[y, I[::-1][j]] - cv2.GaussianBlur(b[y:y + 1], (0, 0), 6)[0][I[::-1][j]]
            tx[np.abs(tx).max(1) > q.get('gmax', 25)] = 0
            o[y, x0:x1] = v + tx * q.get('gk', 1.)
    n = o.copy()
    v = cv2.GaussianBlur(o, (1, 0) if 0 else (0, 0), .6)
    n[m_] = v[m_]
    I = np.float32([[1, 0, 0], [s, 1, 0]])
    return cv2.warpAffine(n, I, (B.shape[1], B.shape[0]), flags=cv2.INTER_CUBIC)


_c = {}


def lone(f):
    """slots with no other option now or in this round: the repaired px may lie over them, nothing of theirs ever changes"""
    t = {q['slot'] for q in ORDER if q['frame'] == f} | set(frame(f)['wheels'])
    return [r['slot'] for r in frame(f)['rows'] if r['slot'] not in t]


def above(f, sl, hide=()):
    """the shadows that fall on this layer later, of the default pieces over it"""
    z = row(f, sl)['z']
    s = np.ones((H, WD, 3), np.float32)
    for r in frame(f)['rows']:
        if r['z'] > z and r['shadow'] and r['slot'] not in hide:
            S = im(r['shadow']).astype(np.float32) / 255
            s *= S[..., None] if S.ndim == 2 else S[..., :3]
    return s


def backdrop(n, f, sl, hide=()):
    """the room without the old piece, repaired, and the weight of the repaired px"""
    if n in _c:
        return _c[n]
    B = picture(f, skip=(sl, *hide))
    P, W = B.copy(), np.zeros((H, WD), np.float32)
    r_ = row(f, sl)
    z_ = im(r_['layer'])[..., 3] > 0
    if r_['shadow']:
        S_ = im(r_['shadow'])
        z_ = z_ | ((S_ if S_.ndim == 2 else S_[..., :3].min(2)) < 254)
    z_ = cv2.dilate(z_.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))).astype(np.float32)
    cov = [(z_ if q['mode'] == 'default' else polys(q['area'])) > .5 for q in FIX[n]]
    al = np.any([c for c, q in zip(cov, FIX[n]) if q['mode'] != 'default'] or [z_ * 0 > 1], 0)
    oth = np.zeros((H, WD), bool)          # pieces of the other slots: never read, never covered
    r0 = row(f, sl)
    ov_ = (*FIX[n][0].get('over', ()), *lone(f))
    for r in frame(f)['rows']:
        if r['slot'] in (sl, 'table-runner', *hide, *ov_):
            continue
        oth |= im(r['layer'])[..., 3] > 8
    oth_ = cv2.dilate(oth.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    for q, m in zip(FIX[n], cov):
        if q['mode'] == 'default':          # where the old piece itself does not show, the room looks as it does today
            w = cv2.GaussianBlur(z_, (0, 0), 1.5)
            P = P * (1 - w[..., None]) + picture(f) * w[..., None]
            W = np.maximum(W, w)
            continue
        kn = ~al & ~oth_
        if q.get('lim'):
            kn &= polys(q['lim']) > .5
        for p in q.get('no', []):
            kn &= polys([p]) < .5
        w = polys(q['area'], q.get('edge', 1.2))
        for k in q.get('inside', []):          # hard limit: the seam between two surfaces
            w = w * polys([k], .4)
        T = {'rows': rows_, 'cols': cols_, 'smooth': smooth, 'tile': tiled}[q['mode']](P, cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)), kn.astype(np.float32), q)
        P = P * (1 - w[..., None]) + T * w[..., None]
        W = np.maximum(W, w)
    low = np.zeros((H, WD), np.float32)
    for r in frame(f)['rows']:
        if r['slot'] in (sl, 'table-runner', *hide) or r['slot'] in ov_:
            continue
        low = np.maximum(low, cv2.GaussianBlur((im(r['layer'])[..., 3] > 8).astype(np.float32), (0, 0), .7))
    W = W * (1 - low)
    if FIX[n][0].get('clip'):          # never over the place of the piece beside it, which has its own options
        W = W * polys(FIX[n][0]['clip'], 1.)
    _c[n] = np.clip(P, 0, 255), W
    return _c[n]


def scaled(o, S, k):
    """the finished piece to the measures of the SKU: kx, ky about the middle of its foot; its shadow with it"""
    ys, xs = np.nonzero(o[..., 3] > 127)
    cx, cy = (xs.min() + xs.max() + 1) / 2, ys.max() + 1
    if len(k) > 2:
        cx, cy = k[2:]
    M = np.float32([[k[0], 0, cx * (1 - k[0])], [0, k[1], cy * (1 - k[1])]])
    q = o.astype(np.float32)
    q[..., :3] *= q[..., 3:] / 255
    s = (max(.01, .45 * (1 / k[0] - 1)), max(.01, .45 * (1 / k[1] - 1)))
    q = cv2.GaussianBlur(q, (0, 0), sigmaX=s[0], sigmaY=s[1]) if min(k[:2]) < .97 else q
    q = cv2.warpAffine(q, M, (WD, H), flags=cv2.INTER_CUBIC).clip(0, 255)
    q[..., :3] = np.clip(q[..., :3] / np.maximum(q[..., 3:], 1) * 255, 0, 255)
    q[q[..., 3] < 3] = 0
    return np.clip(q + .5, 0, 255).astype(np.uint8), cv2.warpAffine(S, M, (WD, H), flags=cv2.INTER_LINEAR, borderValue=(255,) * 4)


def bunch(n, f, P):
    q = BUNCH[n]
    A = picture(f)
    if q.get('blur', 0):
        A = cv2.GaussianBlur(A, (0, 0), q['blur'])
    z = polys(q['area'])
    d = np.abs(A - P).max(2) * z
    a = np.clip((d - q.get('t0', 14)) / (q.get('t1', 60) - q.get('t0', 14)), 0, 1)
    k_ = (a > .3).astype(np.uint8)
    c, cc, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(k_, np.ones((3, 3), np.uint8)))
    a *= np.isin(cc, [i for i in range(1, c) if st[i, 4] > q.get('min', 40)])
    C = np.clip(P + (A - P) / np.maximum(a, .35)[..., None], 0, 255)
    C = np.where(a[..., None] > .98, A, C)
    L = np.dstack([C * a[..., None], a * 255]).astype(np.float32)
    k = q.get('k', 1.)
    M = np.float32([[k, 0, q['to'][0] - k * q['at'][0]], [0, k, q['to'][1] - k * q['at'][1]]])
    L = cv2.warpAffine(L, M, (WD, H), flags=cv2.INTER_AREA if k < .7 else cv2.INTER_CUBIC).clip(0, 255)
    if q.get('longer'):          # the flowers stay where they are, only their stems go on down to the lower mouth: y0, y1 -> y2
        y0, y1, y2 = q['longer']
        yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
        L = cv2.remap(np.dstack([C * a[..., None], a * 255]).astype(np.float32), q['at'][0] + (xx - q['to'][0]) / (1 - (1 - q.get('nar', 1)) * np.clip((yy - y0) / (y2 - y0), 0, 1)), np.where((yy >= y0) & (yy < y2), y0 + (yy - y0) * (y1 - y0) / (y2 - y0), 0).astype(np.float32), cv2.INTER_LINEAR)
        L *= ((yy >= y0) & (yy < y2))[..., None]
    if q.get('ymax'):
        L *= np.clip(q['ymax'] - np.mgrid[0:H, 0:WD][0] + .5, 0, 1)[..., None]
    L[..., :3] = np.clip(L[..., :3] / np.maximum(L[..., 3:], 1) * 255, 0, 255)
    L[L[..., 3] < 6] = 0
    return L


def s2(S, w):
    w = w if S.ndim == 2 else w[..., None]
    q = 1 - (1 - S.astype(np.float32) / 255) * (1 - w)
    return q[..., None] if S.ndim == 2 else q[..., :3]


def apply(n, f, sl, o, S, hide=()):
    P, w = backdrop(n, f, sl, hide)
    w = np.where(o[..., 3] > 250, 1, w) if w.any() else w
    s = S.astype(np.float32)[..., None] / 255 if S.ndim == 2 else S[..., :3].astype(np.float32) / 255
    A = o[..., 3:].astype(np.float32) / 255
    X = P * s * (1 - A) + o[..., :3].astype(np.float32) * A
    a = np.maximum(A[..., 0], w)
    # px of the piece at its edge outside the repaired area keep their own colour and alpha
    C = np.where((w > A[..., 0])[..., None], X, o[..., :3].astype(np.float32))
    P = P / np.maximum(above(f, sl, hide), .3)
    both = (w > .01) & (A[..., 0] < 1)
    C[both] = ((o[..., :3] * A + P * s * ((1 - A) * w[..., None])) / np.maximum(A + (1 - A) * w[..., None], 1e-3))[both]
    a = A[..., 0] + (1 - A[..., 0]) * w
    # the soft rim of the area: a layer keeps the lamps off by its alpha, so the px are set to give the repaired picture exactly
    g = np.zeros((H, WD, 3), np.float32)
    al_ = np.max([im(r['layer'])[..., 3] for r in frame(f)['rows'] if r['slot'] not in (sl, *hide)], 0).astype(np.float32) / 255
    for p in frame(f)['lights'] + [r['light'] for r in frame(f)['rows'] if r.get('light') and r['slot'] not in (sl, *hide)]:
        q_ = im(p)
        q_ = (q_[..., :3] if q_.ndim == 3 else q_[..., None]).astype(np.float32) / 255
        g = 1 - (1 - g) * (1 - q_ * (1 - np.maximum(a, al_))[..., None])
    rim = (a > .01) & (a < .999) & (A[..., 0] < .01)
    if g.max() > 0 and rim.any():
        p0 = picture(f, skip=(sl, *hide), light=False) * s2(S, w) / np.maximum(above(f, sl, hide), .3)
        b_ = 255 - (255 - P * s) / np.maximum(1 - g, .05)
        # P holds s once: the wanted picture there is P * s
        C2 = (b_ - (1 - a[..., None]) * p0) / np.maximum(a, .01)[..., None]
        C[rim] = np.clip(C2, 0, 255)[rim]
    L = np.dstack([C, a * 255])
    L[L[..., 3] < 3] = 0
    S2 = 255 - (255 - S.astype(np.float32)) * (1 - (w if S.ndim == 2 else w[..., None]))
    return np.clip(L + .5, 0, 255).astype(np.uint8), np.clip(S2 + .5, 0, 255).astype(np.uint8)


def transfer(f, a, b, ps, what):
    """px of polygon ps go from the default layer of slot a into the default layer of slot b (new files, suffix --fix20): the default picture stays the same, and an option of either slot no longer drags a piece of the other"""
    ra, rb = row(f, a), row(f, b)
    A, B = im(ra['layer']).copy(), im(rb['layer']).copy()
    D0 = picture(f)
    m = polys(ps) > .5
    m &= A[..., 3] > 0
    A[m] = 0
    T = picture(f, swap={a: (A, im(ra['shadow']))}, light=False)
    # what b has to show there: the px of a over it, before the shadows above b
    s = np.ones((H, WD, 3), np.float32)
    for r in frame(f)['rows']:
        if r['z'] > rb['z'] and r['shadow']:
            S = im(r['shadow']).astype(np.float32) / 255
            if r['slot'] != a:
                s *= S[..., None] if S.ndim == 2 else S[..., :3]
    sa = im(ra['shadow'])
    sa = 1. if sa is None else (sa.astype(np.float32) / 255 if sa.ndim == 3 else (sa.astype(np.float32) / 255)[..., None])
    want = picture(f, light=False)
    B[..., :3][m] = np.clip(want / np.maximum(s * (sa[..., :3] if hasattr(sa, 'ndim') else sa), .3) + .5, 0, 255)[m]
    B[..., 3][m] = 255
    del T
    d = np.abs(picture(f, swap={a: (A, im(ra['shadow'])), b: (B, im(rb['shadow']))}) - D0).max(2)
    print('transfer', f, a, '->', b, int(m.sum()), 'px; default picture changes by at most', round(float(d.max()), 1), 'px over 3:', int((d > 3).sum()))
    return A, B
