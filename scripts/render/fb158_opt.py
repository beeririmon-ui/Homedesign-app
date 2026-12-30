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


def base(n, **k):
    f, sl = slot(n)
    q = ROWS[n]
    return picture(f, swap=near(f), skip=(sl, *q.get('skip', ())), light=False, **k)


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
    M = np.float32([[r * s, 0, (x0 - fx) * s + tx], [0, r * s, (y0 - fy) * s + ty]])
    lin = cv2.GaussianBlur(np.dstack([big.astype(np.float32) * m[..., None], m * 255.]), (0, 0), .35 / r)
    o = cv2.warpAffine(lin, M, (WD, H), flags=cv2.INTER_LINEAR)
    C = np.clip(o[..., :3] / np.maximum(o[..., 3:], 1) * 255, 0, 255)
    return C, o[..., 3] / 255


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
    a = L[..., 3].astype(np.float32) / 255
    # tone: what did not change round the piece is the measure
    B = over(base(n), on(L, bouquet(n)) if q.get('flowers') else on(books(n), L) if q.get('books') else L, S)
    m = ((cv2.dilate(a, np.ones((9, 9))) < .01) & (T.sum(2) > 0) & (np.abs(T - B).max(2) < 14)).astype(np.float32)
    near_ = cv2.dilate((a > .5).astype(np.uint8), np.ones((121, 121), np.uint8)) * m
    d = [(B - T)[..., c][near_ > 0].mean() if near_.sum() > 200 else 0 for c in range(3)]
    C = np.clip((C if q.get('trace') else T) + np.float32(d), 0, 255)
    # the last px of the outline takes the colour of the piece just inside it: no rim of the old background
    core = (a > .97).astype(np.float32)
    core = cv2.erode(core, np.ones((3, 3)))
    w = cv2.GaussianBlur(core, (0, 0), 1.3)[..., None]
    C = np.where((core > 0)[..., None] | (w < 1e-3), C, cv2.GaussianBlur(C * core[..., None], (0, 0), 1.3) / np.maximum(w, 1e-3))
    o = np.dstack([C, a * 255])
    o[o[..., 3] < 3] = 0
    o = np.clip(o + .5, 0, 255).astype(np.uint8)
    if q.get('flowers'):
        o = on(o, bouquet(n))
    if q.get('books'):
        o = on(books(n), o)
    if q.get('keep'):          # px of the default layer that stay with the option (books between book ends, bowls beside the jug)
        D = im(row(f, sl)['layer']).copy()
        m = np.zeros((H, WD), np.uint8)
        for p_ in q['keep']:
            cv2.fillPoly(m, [np.int32(p_)], 1)
        D[m == 0] = 0
        o = on(o, D) if q.get('keep_under') else on(D, o)
    if f in BACKDROP and (f, sl) in _w:          # the old plate has a ghost of the old piece here: the repaired surface goes with the option, its shadow in it
        w = _w[(f, sl)].copy()
        for r in frame(f)['rows']:
            if r['slot'] != sl and r['z'] < row(f, sl)['z']:
                w *= im(r['layer'])[..., 3] < 8
        P = over(base(n), o, S)
        o = on(o, np.dstack([P, w * 255]))
        S = np.clip(255 - (255 - S.astype(np.float32)) * (1 - np.clip(w * 1.5, 0, 1)) + .5, 0, 255).astype(np.uint8)
    if q.get('after'):
        o, S = q['after'](n, o, S)
    p = f'{SC}/opt/{n}'
    os.makedirs(p, exist_ok=True)
    cv2.imwrite(p + '/layer.png', o)
    cv2.imwrite(p + '/shadow.png', S)
    e = (np.abs(T - B).max(2) * (T.sum(2) > 0))
    ys, xs = np.nonzero(o[..., 3] > 127)
    c = dict(n=n, job=job, by='fb158_opt.py', tone=[round(float(v), 1) for v in d], bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1], at=q['at'], kind=q['kind'], horizon=round(horizon(f)[0], 1), changed_round_px=int(((e > 40) & (cv2.dilate(a, np.ones((25, 25))) < .01) & (cv2.dilate(a, np.ones((141, 141))) > 0)).sum()))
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
        P = [picture(f), picture(f, swap=dict(nb, **{sl: opt(n)}, **(more or {})))]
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
