"""fb158_opt.py: the options. ROWS: n (number in render-order.json) -> kind (fb158_solids), at = [(x, y of the middle of the foot, px per m, turn)], box = crop x0, y0, x1 of its tile, text = what the material is, skip = other slots off in the tile.
fb158_opt.py edit <job> <n,n,n,n> [--live]     one contact sheet: the bodies in the room -> the real material
fb158_opt.py cut <job> <n,..>                  layer + shadow into $W158/opt/<n>/ (outline of the body, px of the edit)
fb158_opt.py look <out.jpg> <n,..>             default picture | option, x2.2, with the clean neighbours"""
from fb158_edit import sheet
from fb158_near import BACKDROP, _w, near, tilepic
from fb158_solids import *  # noqa: F401,F403

BYN = {q['n']: q for q in ORDER}
BYN[201] = dict(n=201, run=1, frame='dining-d2.nordic', slot='paper-towel-holder', product='paper-towel-holder-cj-light-wood-post', sku='CJJT121302901AZ', option=2, method='3d+edit', added='stock audit 2026-12-30 (data/leads/cj-stock-audit-2026-12-30.md)')
MODEL = 'stands a plain computer model of {what}. Turn the model into the real product, in exactly the same place, with exactly the same outline, size, angle and proportions: {mat} The surface it stands on and everything round it stay as they are; keep its soft contact shadow.'
from fb158_rows import MAT, ROWS  # noqa: E402,F401
from fb158_trace import CAP, TR  # noqa: E402
import fb158_fix20 as F20  # noqa: E402

for _n, (_o, _h) in TR.items():
    ROWS[_n]['trace'] = dict(k=1.368, out=_o, holes=_h, band=4, auto=1)
F20.rows(ROWS)
F20.kinds(__import__('fb158_solids'))


def slot(n):
    return BYN[n]['frame'], BYN[n]['slot']


def body(n):
    q = ROWS[n]
    f, _ = slot(n)
    L, S = stand(f, q['kind'], q['at'], **q.get('opt', {}))
    return L, S


def bouquet(n):
    """the flowers of the default vase stay in the room (not sold): their own px, moved to the new mouth"""
    f, sl = slot(n)
    q = ROWS[n]['flowers']
    L = pair_of(f, sl, q.get('of') or row(f, sl)['product'])[0].astype(np.float32)
    if (f, sl) in LITS and os.path.exists(f'{SC}/edit/{LITS[f, sl][0]}/{LITS[f, sl][1]}.png'):          # only what differs from the room without them: no rim of the old wall
        from fb158_near import local_tone
        T, B = tilepic(*LITS[f, sl])[0], picture(f)
        T = local_tone(T, B, cv2.dilate((L[..., 3] > 0).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32), 40, 7)
        d = np.abs(cv2.GaussianBlur(B - T, (0, 0), .6)).max(2)
        L[..., 3] *= np.clip((d - 14) / 22, 0, 1)
    P = L.copy()
    P[..., :3] *= P[..., 3:] / 255
    yy = np.mgrid[0:H, 0:WD][0]
    P *= np.clip(q['ymax'] - yy + .5, 0, 1)[..., None]
    k = q.get('k', 1.)
    M = np.float32([[k, 0, q['to'][0] - k * q['at'][0]], [0, k, q['to'][1] - k * q['at'][1]]])
    P = cv2.warpAffine(P, M, (WD, H), flags=cv2.INTER_CUBIC if k != 1 else cv2.INTER_LINEAR).clip(0, 255)
    P[..., :3] = np.clip(P[..., :3] / np.maximum(P[..., 3:], 1) * 255, 0, 255)
    return P


def books(n):
    """what the default layer holds between its book ends (books, not sold): px as they are, in front of the left end and behind the right one"""
    f, sl = slot(n)
    q = ROWS[n]
    m = np.zeros((H * 2, WD * 2), np.uint8)
    cv2.fillPoly(m, [np.int32(np.float32(q['books']) * 2)], 255)
    m = cv2.resize(m, (WD, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    D = im(row(f, sl)['layer']).astype(np.float32).copy()
    A = stand(f, q['kind'], q['at'][-1:], **q.get('opt', {}))[0][..., 3].astype(np.float32) / 255
    D[..., 3] *= m * (1 - A)
    return D


def on(T, B):
    """layer T over layer B"""
    T, B = T.astype(np.float32), B.astype(np.float32)
    a, b = T[..., 3:] / 255, B[..., 3:] / 255
    n = a + b * (1 - a)
    o = np.dstack([(T[..., :3] * a + B[..., :3] * b * (1 - a)) / np.maximum(n, 1e-3), n * 255])
    o[o[..., 3] < 3] = 0
    return np.clip(o + .5, 0, 255).astype(np.uint8)


_b = {}


def base(n, **k):
    if k or n not in _b:
        q = _base(n, **k)
        if k:
            return q
        _b.clear()
        _b[n] = q
    return _b[n].copy()


def _base(n, **k):
    f, sl = slot(n)
    q = ROWS[n]
    if n in F20.LITBASE:
        return F20.backdrop(n, f, sl, q.get('hide', ()))[0]
    return picture(f, swap=near(f), skip=(sl, *q.get('skip', ()), *(q.get('hide', ()) if k.pop('hid', 0) else ())), light=False, **k)


def tile(n):
    q = ROWS[n]
    x0, y0, x1 = q['box']
    y1 = y0 + round((x1 - x0) * 9 / 16)
    L, S = body(n)
    if q.get('flowers'):
        L = on(L, bouquet(n))
    if q.get('books'):
        L = on(books(n), L)
    im_ = over(base(n), L, S)
    if q.get('extra'):
        im_ = q['extra'](im_)
    return dict(id=str(n), img=im_[y0:y1, x0:x1], box=[x0, y0, x1, y1], text=q.get('text') or f'{q["where"]} ' + MODEL.format(what=q['what'], mat=q['mat']))


def trace(job, n, q, T, box):
    """the edit drew its own outline (closer to the SKU than the body): points taken by eye on the big tile (k: their scale), settled in the picture by GrabCut within a few px, then to the size of the card.
    fit = (scale, foot x, foot y -> foot x, foot y)"""
    big = cv2.imread(f'{SC}/edit/{job}/{n}-big.png')
    k = q.get('k', 1.)
    m = np.zeros(big.shape[:2], np.uint8)
    for p in q['out']:
        cv2.fillPoly(m, [np.int32(np.float32(p) * k)], 1)
    for p in q.get('holes', []):
        cv2.fillPoly(m, [np.int32(np.float32(p) * k)], 0)
    if q.get('band', 5):
        e = np.ones((2 * q.get('band', 5) + 1,) * 2, np.uint8)
        g_ = np.where(cv2.erode(m, e) > 0, 1, np.where(cv2.dilate(m, e) > 0, np.where(m > 0, 3, 2), 0)).astype(np.uint8)
        ys, xs = np.nonzero(cv2.dilate(m, np.ones((61, 61), np.uint8)))
        r = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
        z = g_[r].copy()
        cv2.grabCut(big[r].copy(), z, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
        m2 = np.zeros_like(m)
        m2[r] = (z == 1) | (z == 3)
        m = (cv2.GaussianBlur(m2.astype(np.float32), (0, 0), 2.5) > .5).astype(np.uint8)
    x0, y0, x1, y1 = box
    r = (x1 - x0) / big.shape[1]
    s, fx, fy, tx, ty = q.get('fit') or (1, 0, 0, 0, 0)
    if q.get('auto'):          # to the width of the body, foot on foot, when the drawing is more than 3 % off
        A = body(n)[0][..., 3] > 127
        ys, xs = np.nonzero(A)
        v, u = np.nonzero(m)
        s = (np.ptp(xs) + 1) / ((np.ptp(u) + 1) * r)
        s = 1. if abs(s - 1) < .03 else s
        fx, fy, tx, ty = x0 + (u.min() + u.max()) / 2 * r, y0 + v.max() * r, (xs.min() + xs.max()) / 2, ys.max()
        if s == 1 and abs(fy - ty) < 3:
            tx, ty = fx, fy
    if q.get('foot'):          # scale to the size of the card about the middle of the foot, which goes to the place of the body
        u = (x1 - x0) / q['w']
        s, fx, fy = q['s'], x0 + q['foot'][0] * u, y0 + q['foot'][1] * u
        tx, ty = ROWS[n]['at'][0][:2]
    M = np.float32([[r * s, 0, (x0 - fx) * s + tx], [0, r * s, (y0 - fy) * s + ty]])
    lin = cv2.GaussianBlur(np.dstack([big.astype(np.float32) * m[..., None], m * 255.]), (0, 0), .35 / r)
    o = cv2.warpAffine(lin, M, (WD, H), flags=cv2.INTER_LINEAR)
    C = np.clip(o[..., :3] / np.maximum(o[..., 3:], 1) * 255, 0, 255)
    return C, o[..., 3] / 255


SOFT = (10, 57, 58, 130, 139, 140, 150, 151, 156, 157)
TINT = {**{n: (4, 1, -1, 6) for n in (81, 95, 134, 145)}, 57: (9, .6, 0, 0), 58: (8, .7, 0, 0), 133: (0, .35, 0, 0), 6: (0, .65, 0, 0), 28: (0, .65, 0, 0), 31: (-2, 1, .5, 3), 32: (-2, 1, .5, 3)}
MC2, MC1 = 'dining-d2.modern-country', 'dining.modern-country'
LITS = {(MC2, 'counter-vessel'): ('k2', 'lit-mcd2-counter'), (MC2, 'paper-towel-holder'): ('k2', 'lit-mcd2-counter'), (MC2, 'open-shelf-ceramics'): ('k2', 'lit-mcd2-shelf'), (MC1, 'centerpiece-vase'): ('k2', 'lit-mcd1-table'), (MC1, 'candle-holders'): ('k2', 'lit-mcd1-table'),
        ('dining-d2.nordic', 'open-shelf-ceramics'): ('k2', 'lit-nd2-shelf'), ('dining.nordic', 'centerpiece-vase'): ('k3', 'lit-nd1-table'), (MC2, 'cutting-boards'): ('k3', 'lit-mcd2-board'),
        ('dining-d2.nordic', 'sink-set'): ('k3', 'lit-nd2-sink'), ('dining-d2.nordic', 'paper-towel-holder'): ('k3', 'lit-nd2-towel')}

OFF = {'lit-mcd2-counter': ('counter-vessel', 'paper-towel-holder'), 'lit-mcd1-table': ('centerpiece-vase', 'candle-holders', 'bowl')}


def lit(n, o, S):
    """the room behind the old piece, whole and in the light of the lamps, goes with the option: it covers only the place of the old layer and its shadow, never the place of another piece"""
    from fb158_near import local_tone
    f, sl = slot(n)
    r, q_ = row(f, sl), ROWS[n]
    B, (T, bx) = picture(f, skip=(sl, *q_.get('hide', ()))), tilepic(*LITS[f, sl])
    m = im(r['layer'])[..., 3] > 0
    for p in q_.get('cover', []):          # pieces of the old one that only the plate holds
        m = m | (cv2.fillPoly(np.zeros((H, WD), np.uint8), [np.int32(p)], 1) > 0)
    w = cv2.GaussianBlur(cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (29, 29))).astype(np.float32), (0, 0), 4.)
    for p in q_.get('keep', []):
        w *= 1 - cv2.GaussianBlur(cv2.fillPoly(np.zeros((H, WD), np.uint8), [np.int32(p)], 1).astype(np.float32), (0, 0), 1)
    for q in frame(f)['rows']:
        if q['slot'] in (sl, 'table-runner'):
            continue
        c = (im(q['layer'])[..., 3] > 8).astype(np.uint8)
        if q['slot'] in OFF.get(LITS[f, sl][1], ()):          # taken off in the tile, still in the room
            c = cv2.dilate(cv2.morphologyEx(c, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)), np.ones((3, 3), np.uint8))
        elif q['z'] > r['z'] or not frame(f)['wheels'].get(q['slot']):          # over it, or a piece with no other option: the tile holds it whole
            continue
        w *= 1 - cv2.GaussianBlur(c.astype(np.float32), (0, 0), .7)
    w *= cv2.erode((T.sum(2) > 0).astype(np.uint8), np.ones((9, 9), np.uint8))
    T = local_tone(T, B, w, 40, 7)
    for k in q_.get('lift', ()):          # a layer over it that carries pieces of the old one: those px from the tile
        L = im(row(f, k)['layer']).copy()
        z = cv2.dilate(((np.abs(L[..., :3] - T).max(2) > 18) & (L[..., 3] > 8) & (w > .5)).astype(np.uint8), np.ones((5, 5), np.uint8)) & (L[..., 3] > 8)
        g = cv2.GaussianBlur(z.astype(np.float32), (0, 0), .8)[..., None]
        L[..., :3] = np.clip(L[..., :3] * (1 - g) + T * g + .5, 0, 255)
        os.makedirs(f'{SC}/opt/{n}', exist_ok=True)
        cv2.imwrite(f'{SC}/opt/{n}/nb-{k}.png', L)
    P = over(T, o, S)
    o = on(o, np.dstack([P, w * 255 * (o[..., 3] <= 250)]))
    return o, np.clip(255 - (255 - S.astype(np.float32)) * (1 - np.clip(w * 1.5, 0, 1)) + .5, 0, 255).astype(np.uint8)


def beside_opt(n):
    """neighbours that change with this option alone"""
    f = slot(n)[0]
    return {k: (cv2.imread(f'{SC}/opt/{n}/nb-{k}.png', -1), cv2.imread(f'{SC}/opt/{n}/nb-{k}-s.png', -1) if os.path.exists(f'{SC}/opt/{n}/nb-{k}-s.png') else im(row(f, k)['shadow'])) for k in (*ROWS[n].get('lift', ()), *ROWS[n].get('cutnb', {})) if os.path.exists(f'{SC}/opt/{n}/nb-{k}.png')}


def stretch(n, C, a):
    """the drawing gave the bottle a shorter neck and a wider body than the SKU: rows and width go to the measures of the body (shoulder line on shoulder line, width of the belly, foot on foot)"""
    A = body(n)[0][..., 3].astype(np.float32) / 255

    def meas(v):
        w = (v > .5).sum(1)
        ys = np.nonzero(w)[0]
        t, b = ys.min(), ys.max() + 1
        full = np.array([np.ptp(np.nonzero(v[y] > .5)[0]) + 1 if w[y] else 0 for y in range(t, b)])
        sh = t + int(np.argmax(full > .62 * full.max()))
        xs = np.nonzero((v > .5).any(0))[0]
        return t, sh, b, (xs.min() + xs.max() + 1) / 2, full.max()
    t0, s0, b0, x0, w0 = meas(a)
    t1, s1, b1, x1, w1 = meas(A)
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    my = np.where(yy < s1, t0 + (yy - t1) * (s0 - t0) / (s1 - t1), s0 + (yy - s1) * (b0 - s0) / (b1 - s1)).astype(np.float32)
    mx = (x0 + (xx - x1) * w0 / w1).astype(np.float32)
    lin = np.dstack([C * a[..., None], a]).astype(np.float32)
    o = cv2.remap(lin, mx, my, cv2.INTER_CUBIC, borderValue=0)
    al = o[..., 3].clip(0, 1)
    return np.clip(o[..., :3] / np.maximum(al, 1e-3)[..., None], 0, 255), al


def shade(n, a):
    """the shadow of the outline that is really there: a contact line at the foot, a soft one beside it that dies out near the piece, and on the wall behind it where one is close"""
    from fb158_near import softshadow
    o_ = ROWS[n].get('opt', {})
    if not o_.get('footk', 1):
        s = np.ones((H, WD), np.float32)
    else:
        s = softshadow(a, ((1, 2, 1.8, .55), (5, 3, 5, .0 if o_.get('edge') else .26))).astype(np.float32) / 255
    if o_.get('wall'):
        dx, dy, b, k = o_['wall']
        yy = np.mgrid[0:H, 0:WD][0]
        foot = np.nonzero((a > .5).any(1))[0].max()
        w = cv2.GaussianBlur(cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (WD, H)), (0, 0), b) * k * (np.clip((foot - yy) / 6., 0, 1) if o_.get('footk', 1) else 1)
        s = np.minimum(s, 1 - w)
    if o_.get('edge'):
        u = o_['edge']
        yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
        s = 1 - (1 - s) * np.clip(u[1] + (u[3] - u[1]) * (xx - u[0]) / (u[2] - u[0]) - yy + .5, 0, 1)
    s = np.clip(s * 255 + .5, 0, 255).astype(np.uint8)
    s[s > 252] = 255
    return s


def own(job, n, a, box):
    """the outline that the edit drew, settled in its own picture at full size (the body is only the start), then to the width of the body when it differs by more than 3 %.
    Returns colour, alpha (canvas), a note; None where the piece cannot be told from what is round it"""
    x0, y0, x1, y1 = box
    q = ROWS[n]
    big = cv2.imread(f'{SC}/edit/{job}/{n}-big.png')
    k = big.shape[1] / (x1 - x0)
    size = (big.shape[1], big.shape[0])
    up_ = lambda v: cv2.resize(np.float32(v[y0:y1, x0:x1]), size, interpolation=cv2.INTER_CUBIC)  # noqa: E731
    el = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(r) + 1,) * 2)  # noqa: E731
    m0 = cv2.morphologyEx((up_(a) > .5).astype(np.uint8), cv2.MORPH_CLOSE, el(3))
    ys, xs = np.nonzero(m0)
    sz = max(np.ptp(ys), np.ptp(xs))
    B, t = up_(base(n)), big.astype(np.float32)
    ring = (cv2.dilate(m0, el(sz * .12)) > 0) & (np.abs(t - B).max(2) < 16)
    if ring.sum() > 400:
        t = t + np.median((B - t)[ring], 0)
    d = np.abs(cv2.GaussianBlur(t, (0, 0), 1.5) - cv2.GaussianBlur(B, (0, 0), 1.5)).max(2)
    near_ = cv2.dilate(m0, el(sz * .10)) > 0
    iou = lambda u, v: ((u > 0) & (v > 0)).sum() / max(((u > 0) | (v > 0)).sum(), 1)  # noqa: E731
    c = [cv2.morphologyEx(cv2.morphologyEx(((d > th) & near_).astype(np.uint8), cv2.MORPH_CLOSE, el(5)), cv2.MORPH_OPEN, el(3)) for th in (12, 20, 30, 42)]
    md = max(c, key=lambda v: iou(v, m0))
    i0, m1, note = iou(md, m0), m0, ''
    if i0 > .72:
        g = lambda v: cv2.GaussianBlur(v.astype(np.float32), (0, 0), 4)  # noqa: E731
        try:
            _, M = cv2.findTransformECC(g(md), g(m0), np.eye(2, 3, dtype=np.float32), cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 120, 1e-5), None, 5)
            m2 = (cv2.warpAffine(m0.astype(np.float32), M, size, flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP) > .5).astype(np.uint8)
            if iou(m2, md) > i0 + .005 and .88 < np.sqrt(abs(np.linalg.det(M[:, :2]))) < 1.14:
                m1, note = m2, f'body moved to the drawing {i0:.2f} -> {iou(m2, md):.2f}'
        except cv2.error:
            pass
    b = q.get('band', max(7, sz * .035))
    z = np.where(cv2.erode(m1, el(b)) > 0, 1, np.where(cv2.dilate(m1, el(b * .8)) > 0, np.where(m1 > 0, 3, 2), 0)).astype(np.uint8)
    r = (slice(max(ys.min() - int(sz * .35), 0), ys.max() + int(sz * .35)), slice(max(xs.min() - int(sz * .35), 0), xs.max() + int(sz * .35)))
    if (z == 1).sum() < 200:
        return None
    v = z[r].copy()
    cv2.grabCut(big[r].copy(), v, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK)
    m = np.zeros_like(m0)
    m[r] = (v == 1) | (v == 3)
    m = (cv2.GaussianBlur(cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, el(2)), cv2.MORPH_CLOSE, el(3)).astype(np.float32), (0, 0), 2.2) > .5).astype(np.uint8)
    yb = np.nonzero(m1)[0]          # the foot: the contact shadow of the drawing is no part of the piece
    zone = np.zeros_like(m)
    zone[int(yb.max() - .16 * np.ptp(yb)):] = 1
    if n in CAP:
        P = np.float32(CAP[n]) * k * (x1 - x0) / 1000
        line = np.interp(np.arange(m.shape[1]), P[:, 0], P[:, 1], left=P[0, 1], right=P[-1, 1])
        below = np.arange(m.shape[0])[:, None] > line[None]
        m = np.where(below, 0, m).astype(np.uint8)
        m1 = np.where(below, 0, m1).astype(np.uint8)
        zone[:] = 0
    m = np.where(zone > 0, m & cv2.dilate(m1, el(2)), m)
    n_, cc, st, _ = cv2.connectedComponentsWithStats(m)
    m = np.isin(cc, [i for i in range(1, n_) if st[i, 4] > .04 * st[1:, 4].max()]).astype(np.uint8) if n_ > 2 else m
    i1 = iou(m, m1)
    if i1 < q.get('trust', .78):
        m, note = m1, note + f' | own outline not told apart ({i1:.2f}): outline of the body'
    else:
        note += f' | own outline {i1:.2f}'
    x, y = np.nonzero(m)[1], np.nonzero(m)[0]
    w0, w1 = np.ptp(xs) + 1, np.ptp(x) + 1
    s = w0 / w1 if abs(w0 / w1 - 1) > .03 else 1.
    fu = ((x.min() + x.max()) / 2, y.max())
    fv = ((xs.min() + xs.max()) / 2, ys.max()) if s != 1 or abs(ys.max() - y.max()) > 3 * k else fu
    M = np.float32([[s / k, 0, x0 + (fv[0] - s * fu[0]) / k], [0, s / k, y0 + (fv[1] - s * fu[1]) / k]])
    M[:, 2] += (1 / k - 1) / 2 * np.float32([1, 1]) * 0
    lin = cv2.GaussianBlur(np.dstack([big.astype(np.float32) * m[..., None], m * 255.]), (0, 0), .36 * k / s)
    o = cv2.warpAffine(lin, M, (WD, H), flags=cv2.INTER_LINEAR)
    C = np.clip(o[..., :3] / np.maximum(o[..., 3:], 1) * 255, 0, 255)
    return C, o[..., 3] / 255, note + (f' | scaled {s:.3f} to the size of the SKU' if s != 1 else '')


def cut(job, n):
    f, sl = slot(n)
    q = ROWS[n]
    T, (x0, y0, x1, y1) = tilepic(job, str(n))
    L, S = body(n)
    if q.get('move'):          # the px of the edit moved and scaled a little to the place the piece has now: k, from, to
        k, u, v = q['move']
        T = cv2.warpAffine(T, np.float32([[k, 0, v[0] - k * u[0]], [0, k, v[1] - k * u[1]]]), (WD, H), flags=cv2.INTER_CUBIC, borderValue=0).clip(0, 255)
    if q.get('trace'):
        C, a = trace(job, n, q['trace'], T, (x0, y0, x1, y1))
        L = np.dstack([C, a * 255]).astype(np.uint8)
        if q.get('stretch'):
            C, a = stretch(n, C, a)
            L = np.dstack([C, a * 255]).astype(np.uint8)
        S = shade(n, a)
    a = L[..., 3].astype(np.float32) / 255
    T0, fit_ = T, 'as drawn'
    if not q.get('trace') and not q.get('norefit') and not q.get('move'):
        r_ = own(job, n, a, (x0, y0, x1, y1))
        if r_:
            T, a, fit_ = r_[0], r_[1], r_[2]
            L = np.dstack([T, a * 255]).astype(np.uint8)
            if q.get('stretch'):
                T, a = stretch(n, T, a)
                L = np.dstack([T, a * 255]).astype(np.uint8)
            S = shade(n, a)
    if q.get('opt', {}).get('edge') and n not in (132, 141):          # it stands on the top of the shelf: nothing of its foot hangs over the front edge
        u = q['opt']['edge']
        yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
        a = a * np.clip(u[1] + (u[3] - u[1]) * (xx - u[0]) / (u[2] - u[0]) - q.get('sill', 1.) - yy + .5, 0, 1)
        if q.get('trace'):
            L = np.dstack([C, a * 255]).astype(np.uint8)
    # tone: what did not change round the piece is the measure
    B = over(base(n), on(L, bouquet(n)) if q.get('flowers') else on(books(n), L) if q.get('books') else L, S)
    m = ((cv2.dilate(a, np.ones((9, 9))) < .01) & (T0.sum(2) > 0) & (np.abs(T0 - B).max(2) < 14)).astype(np.float32)
    near_ = cv2.dilate((a > .5).astype(np.uint8), np.ones((121, 121), np.uint8)) * m
    d = [(B - T0)[..., c][near_ > 0].mean() if near_.sum() > 200 else 0 for c in range(3)]
    C = np.clip((C if q.get('trace') else T) + np.float32(d), 0, 255)
    # the last px of the outline takes the colour of the piece just inside it: no rim of the old background
    core = (a > .97).astype(np.float32)
    core = cv2.erode(core, np.ones((3, 3)))
    w = cv2.GaussianBlur(core, (0, 0), 1.3)[..., None]
    C = np.where((core > 0)[..., None] | (w < 1e-3), C, cv2.GaussianBlur(C * core[..., None], (0, 0), 1.3) / np.maximum(w, 1e-3))
    if n in TINT:          # the glaze or the wood as on the photo of the SKU: lightness, chroma, a, b
        dL, k_, da, db = TINT[n]
        l_ = cv2.cvtColor(np.float32(C) / 255, cv2.COLOR_BGR2LAB)
        l_ = np.dstack([np.clip(l_[..., 0] + dL * np.clip(l_[..., 0] / 60, .3, 1), 0, 97), l_[..., 1] * k_ + da, l_[..., 2] * k_ + db]).astype(np.float32)
        C = np.clip(cv2.cvtColor(l_, cv2.COLOR_LAB2BGR), 0, 1) * 255
    if n in F20.TONE:          # after the photo of the SKU: the middle and the reach of the lightness, then the hue
        l_ = cv2.cvtColor(np.float32(C) / 255, cv2.COLOR_BGR2LAB)
        t_ = F20.TONE[n]
        m0 = np.median(l_[a > .9], 0)
        L1 = t_['L'] + (l_[..., 0] - m0[0]) * np.where(l_[..., 0] < m0[0], t_.get('dark', 1), t_.get('light', 1))
        l_ = np.dstack([np.clip(L1, 0, 98), t_['a'] + (l_[..., 1] - m0[1]) * t_.get('c', 1), t_['b'] + (l_[..., 2] - m0[2]) * t_.get('c', 1)]).astype(np.float32)
        C = np.clip(cv2.cvtColor(l_, cv2.COLOR_LAB2BGR), 0, 1) * 255
    if n in SOFT:          # an outline with small teeth: rounded off within a px
        a = np.clip((cv2.GaussianBlur(a, (0, 0), 1.6) - .5) * 1.9 + .5, 0, 1)
    o = np.dstack([C, a * 255])
    o[o[..., 3] < 3] = 0
    o = np.clip(o + .5, 0, 255).astype(np.uint8)
    if q.get('flowers') and n not in F20.BUNCH:
        o = on(o, bouquet(n))
    if q.get('booksT'):          # the books as the edit closed them, cut by their outline; not sold
        m = np.zeros((H * 4, WD * 4), np.uint8)
        cv2.fillPoly(m, [np.int32((np.float32(q['books']) + .5) * 4)], 255)
        m = cv2.GaussianBlur(cv2.resize(m, (WD, H), interpolation=cv2.INTER_AREA), (0, 0), .5)
        o = on(o, np.dstack([np.clip(T0 + np.float32(d), 0, 255), m]))
    elif q.get('books'):
        o = on(books(n), o)
    if q.get('keep'):          # px of the default layer that stay with the option (books between book ends, bowls beside the jug)
        D = im(row(f, sl)['layer']).copy()
        m = np.zeros((H, WD), np.uint8)
        for p_ in q['keep']:
            cv2.fillPoly(m, [np.int32(p_)], 1)
        D[m == 0] = 0
        o = on(o, D) if q.get('keep_under') else on(D, o)
    if n in F20.SCALE:
        o, S = F20.scaled(o, S, F20.SCALE[n])
    if n in F20.SHIFT:          # the finished piece a few px along its shelf
        M_ = np.float32([[1, 0, F20.SHIFT[n][0]], [0, 1, F20.SHIFT[n][1]]])
        o, S = cv2.warpAffine(o, M_, (WD, H)), cv2.warpAffine(S, M_, (WD, H), borderValue=(255,) * 4)
    if n in F20.BUNCH:          # the whole bunch of the default picture, told from the repaired wall
        o = on(o, F20.bunch(n, f, F20.backdrop(n, f, sl, q.get('hide', ()))[0]))
    if n in F20.FIX:
        if q.get('after'):          # the tone of the piece alone, before the room behind it
            o, S = q['after'](n, o, S)
        o, S = F20.apply(n, f, sl, o, S, q.get('hide', ()))
    elif (f, sl) in LITS and os.path.exists(f'{SC}/edit/{LITS[f, sl][0]}/{LITS[f, sl][1]}.png'):
        o, S = lit(n, o, S)
    elif f in BACKDROP and (f, sl) in _w:          # the old plate has a ghost of the old piece here: the repaired surface goes with the option, its shadow in it
        w = _w[(f, sl)].copy()
        for p_ in q.get('cover', []):
            w = np.maximum(w, cv2.GaussianBlur(cv2.fillPoly(np.zeros((H, WD), np.uint8), [np.int32(p_)], 1).astype(np.float32), (0, 0), 2))
        for r in frame(f)['rows']:          # the places of the other pieces stay theirs: under their layers the plate holds their own picture (the runner of these rooms has no other option)
            if r['slot'] in (sl, 'table-runner', *q.get('skip', ()), *q.get('hide', ())):
                continue
            m_ = cv2.morphologyEx((im(r['layer'])[..., 3] > 8).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((41, 41), np.uint8))
            w *= 1 - cv2.GaussianBlur(cv2.dilate(m_, np.ones((7, 7), np.uint8)).astype(np.float32), (0, 0), 1)
        w = np.where(o[..., 3] > 250, 1, w) if w.any() else w
        P = over(base(n, hid=1), o, S)
        for p_ in frame(f)['lights']:          # a layer keeps the light of the lamps off its px: the wall and the counter in it carry that light themselves
            g_ = im(p_)[..., :3].astype(np.float32)
            k_ = 1 - cv2.dilate(np.uint8(np.any([im(r['layer'])[..., 3] > 0 for r in frame(f)['rows'] if r['slot'] != 'table-runner'], 0)), np.ones((13, 13), np.uint8)).astype(np.float32)          # the light file has the outlines of the pieces in it
            from fb158_near import fill
            ys, xs = np.nonzero(w > 0)
            z = (slice(max(ys.min() - 60, 0), ys.max() + 60), slice(max(xs.min() - 60, 0), xs.max() + 60))
            g_ = g_.copy()
            g_[z] = np.where(k_[z][..., None] > 0, g_[z], cv2.GaussianBlur(fill(g_[z], k_[z]), (0, 0), 2))
            P = 255 - (255 - P) * (1 - g_ / 255)
        o = on(o, np.dstack([P, w * 255 * (o[..., 3] <= 250)]))
        S = np.clip(255 - (255 - S.astype(np.float32)) * (1 - np.clip(w * 1.5, 0, 1)) + .5, 0, 255).astype(np.uint8)
    if q.get('mend'):          # small marks of the old piece on a plain wall: filled from round them, with the grain of the wall
        from fb158_near import fill
        B_ = picture(f, swap={} if f in BACKDROP else near(f), skip=(sl,))
        w = np.zeros((H, WD), np.uint8)
        for p_ in q['mend']:
            if isinstance(p_, str):          # the whole place of the old piece
                w |= cv2.dilate(im(row(f, sl)['layer'])[..., 3], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))).clip(0, 1)
                continue
            cv2.fillPoly(w, [np.int32(p_)], 1)
        ys, xs = np.nonzero(cv2.dilate(w, np.ones((81, 81), np.uint8)))
        z = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
        kn = (cv2.dilate(w, np.ones((3, 3), np.uint8)) == 0).astype(np.float32)
        kn *= np.all([im(r_['layer'])[..., 3] < 8 for r_ in frame(f)['rows'] if r_['slot'] != sl and r_['z'] > row(f, sl)['z']] or [np.ones((H, WD), bool)], 0)
        for p_ in q.get('mend_not', []):
            cv2.fillPoly(kn, [np.int32(p_)], 0)
        F_ = cv2.GaussianBlur(fill(cv2.GaussianBlur(B_[z], (0, 0), 2), kn[z]), (0, 0), 3)
        dx, dy = q.get('grain', (0, -45))
        hp = B_ - cv2.GaussianBlur(B_, (0, 0), 2.5)
        hp = cv2.warpAffine(hp, np.float32([[1, 0, -dx], [0, 1, -dy]]), (WD, H))
        P_ = B_.copy()
        P_[z] = F_ + hp[z]
        o = on(o, np.dstack([P_.clip(0, 255), cv2.GaussianBlur(w.astype(np.float32), (0, 0), 1.5) * 255]))
    for k_, ps in q.get('cutnb', {}).items():          # a neighbour whose layer carries a piece of the old one: cut off, with this option only
        L_ = im(row(f, k_)['layer']).copy()
        w = cv2.GaussianBlur(cv2.fillPoly(np.zeros((H, WD), np.uint8), [np.int32(p_) for p_ in ps], 1).astype(np.float32), (0, 0), .7)
        L_[..., 3] = np.uint8(L_[..., 3] * (1 - w))
        L_[L_[..., 3] < 3] = 0
        os.makedirs(f'{SC}/opt/{n}', exist_ok=True)
        cv2.imwrite(f'{SC}/opt/{n}/nb-{k_}.png', L_)
        S_ = im(row(f, k_)['shadow'])
        if S_ is not None:
            w3 = w if S_.ndim == 2 else w[..., None]
            cv2.imwrite(f'{SC}/opt/{n}/nb-{k_}-s.png', np.uint8(S_ * (1 - w3) + 255 * w3 + .5))
    if q.get('after') and n not in F20.FIX:
        o, S = q['after'](n, o, S)
    p = f'{SC}/opt/{n}'
    os.makedirs(p, exist_ok=True)
    cv2.imwrite(p + '/layer.png', o)
    cv2.imwrite(p + '/shadow.png', S)
    e = (np.abs(T0 - B).max(2) * (T0.sum(2) > 0))
    ys, xs = np.nonzero(o[..., 3] > 127)
    c = dict(n=n, job=job, by='fb158_opt.py', fit=fit_, tone=[round(float(v), 1) for v in d], bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1], at=q['at'], kind=q['kind'], horizon=round(horizon(f)[0], 1), changed_round_px=int(((e > 40) & (cv2.dilate(a, np.ones((25, 25))) < .01) & (cv2.dilate(a, np.ones((141, 141))) > 0)).sum()))
    json.dump(c, open(p + '/cut.json', 'w'))
    print(c)


def opt(n):
    return cv2.imread(f'{SC}/opt/{n}/layer.png', -1), cv2.imread(f'{SC}/opt/{n}/shadow.png', -1)


def look(out, ns, w=None, more=None):
    R = []
    for n in ns:
        f, sl = slot(n)
        x0, y0, x1 = ROWS[n]['box']
        h = (x1 - x0) * 9 // 16
        nb = {} if f in BACKDROP else near(f)
        P = [picture(f), picture(f, swap=dict(nb, **{sl: opt(n)}, **beside_opt(n), **(more or {})), skip=ROWS[n].get('hide', ()))]
        q = np.hstack([cv2.resize(p[y0:y0 + h, x0:x1], (640, 360), interpolation=cv2.INTER_CUBIC) for p in P]).clip(0, 255).astype(np.uint8)
        cv2.putText(q, f'{n} {f} {sl}', (644, 14), 0, .45, (0, 0, 255), 1)
        R.append(q)
    if len(R) % 2:
        R.append(R[-1] * 0 + 255)
    cv2.imwrite(out, np.vstack([np.hstack(R[i:i + 2]) for i in range(0, len(R), 2)]), [1, 90])


if __name__ == '__main__':
    c, a = sys.argv[1:3]
    N = [int(v) for v in sys.argv[3].split(',') if v.isdigit()]
    import fb158_clean as CL
    extra = [CL.tile(v) for v in sys.argv[3].split(',') if not v.isdigit()] if c == 'edit' else []
    if c == 'edit':
        sheet(a, [tile(n) for n in N] + extra, live='--live' in sys.argv)
    if c == 'cut' or (c == 'edit' and '--live' in sys.argv):
        for n in N:
            cut(a, n)
    if c == 'look':
        look(a, N)
