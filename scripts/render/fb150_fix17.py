"""fb150_fix17.py [name ..] ($0): the curtain rows that failed QA round 17, and the neighbour layers that carried pieces of the old curtain.
Weave and folds come from the paid room edits and from the published cloth; nothing is shaded flat. Steps end in -r17 in $HD_SCRATCH/fb148/<n>/."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb150_w21_lib as B  # noqa: E402
import fb150_w21_refit as F  # noqa: E402
import wheel_fb128 as W  # noqa: E402
from fb150_w21_curt import edit, poly, shade  # noqa: E402
from fb150_w21_curtold import bgr, lab  # noqa: E402
from fb150_w21_solids import save  # noqa: E402

H, WD = B.H, B.WD
BY = 'fb150_fix17.py'
yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
K, W0, M0, M1, GI, BO = 'warm-modern-kitchen-D1', 'warm-modern-work-W0', 'warm-modern-master-MB0', 'warm-modern-master-MB1', 'warm-modern-girl-K-girl', 'warm-modern-boy-K-boy'
NO, JA, ME = 'nordic-living-M0-N', 'japandi-living-M0-J', 'mediterranean-living-M0-MED'
g = lambda a, sx, sy=None: cv2.GaussianBlur(np.float32(a), (0, 0), sigmaX=sx, sigmaY=sy or sx)  # noqa: E731
_go = {}


def finish(n, drop=()):
    """our composite -> the picture of the site: the frame's grade, then its glows; a glow tied to a slot goes only with the default of that slot"""
    k = (n, tuple(sorted(drop)))
    if k in _go:
        return _go[k]
    import json
    m = B.man(n)
    mp = os.path.join(m['root'], m['tour']['manifest'])
    M = json.load(open(mp, encoding='utf-8'))
    if 'fb16' not in M:
        _go[k] = lambda im: np.float32(im)
        return _go[k]
    sys.path[:0] = [f'{B.REPO}/assets/renders/tools/fb16']
    from fb16 import apply_grade
    fs = M['fb16']['frames']
    fr = fs.get(m['tour'].get('frame_id') or m['tour']['camera']) or next(iter(fs.values()))
    ok = lambda p: next(q for q in (os.path.join(os.path.dirname(mp), p), os.path.join(m['root'], p), os.path.join(m['root'], 'layers', p)) if os.path.exists(q))  # noqa: E731
    Q = [(cv2.imread(ok(a['file']))[..., ::-1].astype(np.float32) / 255, a['blend']) for a in fr['glows'] if a.get('slot') not in drop]

    def go(im):
        c = apply_grade(np.clip(np.rint(im), 0, 255).astype(np.uint8)[..., ::-1].copy(), fr['grade']).astype(np.float32)
        if c.shape[:2] == (H, WD):
            for q, b in Q:
                c = np.rint(c * q).clip(0, 255) if b == 'multiply' else np.rint(255 - (255 - c) * (1 - q)).clip(0, 255)
        return np.float32(c)[..., ::-1]
    _go[k] = go
    return go


def line(P, y):
    P = np.float32(P)
    return np.interp(y, P[:, 0], P[:, 1]).astype(np.float32)


def old(n, s):
    return B.img(n, s).astype(np.float32).copy(), B.img(n, s, 'shadow').astype(np.float32) / 255


def soft(c, a):
    """a cloth edge is about two pixels soft; the colour of the cloth goes on under it"""
    w = (a > .9).astype(np.float32)
    n_ = g(w, 1.5)[..., None]
    ext = g(c * w[..., None], 1.5) / np.maximum(n_, 1e-3)
    return np.dstack([np.where((a > .5)[..., None] | (n_ < 1e-3), c, ext), g(a, .7)])


# ---- kitchen: the cloth stops at the wood and the leather
def kitchen():
    q = dict(F.JOBS[(K, 'o4-curtains')])
    top = [[355, -5], [355, 861.5], [440, 860.5], [470, 861.5], [487, 863.5], [502, 863.5], [506, 866], [508.5, 871], [508.5, 899], [540, 895.7], [560, 893.3], [600, 888.5], [641, 882.5], [641.5, 842], [650, 838.5], [660, 835.5], [676, 832], [690, 829.5], [690, -5]]
    P = [top, [[355, 982], [380, 990.5], [394.5, 995], [394, 1033], [375, 1036], [355, 1040.5]], [[422.5, 999.5], [470, 1002.8], [520, 1005], [559, 1005.5], [558, 1063], [553, 1060], [540, 1055], [520, 1049.5], [500, 1044.5], [470, 1038], [440, 1031], [422.5, 1029.5]]]
    q.pop('clip')
    c, a, S = F.fit(K, 'o4-curtains', q, None, True)
    m = np.zeros((H * 4, WD * 4), np.uint8)
    for p in P:
        cv2.fillPoly(m, [np.int32(np.float32(p) * 4 * 16)], 255, cv2.LINE_AA, 4)
    z = g(cv2.resize(m, (WD, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, .45)
    a, S = a * z, 1 - (1 - S) * np.clip(z + (xx > 684) * (yy < 829), 0, 1)
    save(K, 'r17-curtains', np.dstack([c, a]), S, BY, dict(method='the passed cloth of the paid edit, cut again by hand along the chair back, the rim of the table, the pedestal and the leather seat'))


def work():
    L, S = old(W0, 'o4-curtains')
    m = np.clip(yy - 1318, 0, 1) * (xx > 467.5)
    L[..., 3] *= 1 - m
    S = 1 - (1 - S) * (1 - np.clip((yy - 1322) / 8, 0, 1) * (xx > 470))
    save(W0, 'r17-curtains', np.dstack([L[..., :3], L[..., 3] / 255]), S, BY, dict(method='the loose strip under the right fold taken out; the rest is the passed cloth'))


# ---- walnut in the master bedroom
def even(c, a, want, G, mid=.3, over=7, fold=1., tight=1.):
    """the folds and the weave of the cloth stay; patches of light that come through it (sky, sill) do not"""
    l = lab(c)
    w = np.maximum(a > .5, 1e-4).astype(np.float32)
    bl = lambda v, sx, sy: g(v * w, sx, sy) / np.maximum(g(w, sx, sy), 1e-4)  # noqa: E731
    lo, md = bl(l[..., 0], 2.2, 70), bl(l[..., 0], 2.2, 5)
    m0 = float(np.median(lo[a > .9]))
    d = (lo - m0) * fold
    d = np.where(d > over, over + (d - over) * .12, d)
    f = np.clip(l[..., 0] - md, -9, 9)
    l0 = d + np.clip((md - lo) * mid, -3, 3) + f * tight
    ab = np.stack([bl(l[..., i], 4, 40) for i in (1, 2)], -1)
    abm = np.median(ab[a > .9], 0)
    dab = np.clip((l[..., 1:] - abm) * .3, -2.5, 2.5)
    now = np.float32(want)
    for _ in range(9):                                     # the median of the finished picture goes to the SKU colour
        o = np.dstack([np.clip(l0 + now[0], 2, 97), dab + now[1:]])
        im = bgr(o.astype(np.float32))
        seen = np.median(lab(G(im))[a > .9], 0)
        now = now + .8 * (np.float32(want) - seen)
    print('   seen', seen.round(1), 'want', want, 'layer', now.round(1), flush=True)
    return im


def master0():
    q = dict(F.JOBS[(M0, 'o5-curtains')])
    q.update(lab=None, hd=[1247, 1171], hem=27)
    c, a, S = F.fit(M0, 'o5-curtains', q, None, True)
    c = even(c, a, (31.5, 8, 14), finish(M0, ('curtains',)), over=3.5, fold=1.25, tight=.85)
    y = 1247 + (1171 - 1247) * np.clip((xx - 369) / 146, -.05, 1.05)      # the hem band, 5 cm
    c = c * (1 - .13 * np.clip((yy - (y - 29)) / 2 + .5, 0, 1) - .13 * np.exp(-((yy - y + 29) / 1.3) ** 2))[..., None]
    save(M0, 'r17-curtains-walnut', soft(c, a), S, BY, dict(method='folds and weave of the paid edit, the light that came through the first fold taken down, hem at 0.22 m'))


def master1():
    """the walnut cloth of the paid kitchen edit (opaque, its folds side-lit by the window), turned round: here the window is on the right"""
    E = edit(K, 'o4-curtains').astype(np.float32)
    dl, dr = line([[0, 164], [1072, 159]], yy), line([[0, 280], [1072, 284]], yy)
    u = np.clip((xx - dl) / (dr - dl), -.05, 1.05)
    sy = np.where(yy < 815, yy, 815 - (200 - np.abs(200 - (yy - 815) % 400)))
    sl, sr = line([[0, 560], [400, 548], [820, 542]], sy), line([[0, 935], [400, 942], [820, 955]], sy)
    fold = cv2.remap(g(E, 1., .4), (sr - (sr - sl) * u).astype(np.float32), sy.astype(np.float32), cv2.INTER_CUBIC)
    fine = lab(E)[..., 0]                                                     # the weave at its own scale
    fine = fine - g(fine, 2.5, 5)
    fine = fine - g(fine, .6, 45)
    wv = cv2.remap(fine, (dr - xx + 468).astype(np.float32), sy.astype(np.float32), cv2.INTER_CUBIC)
    l = lab(fold)
    l[..., 0] = l[..., 0] * .999 + np.clip(wv, -8, 8) * .4
    c = bgr(l)
    y = 1071 - 21 * np.clip(u, 0, 1) + 1.6 * np.sin(u * 2 * np.pi * 5)
    a = np.clip(xx - dl + .5, 0, 1) * np.clip(dr - xx + .5, 0, 1) * np.clip(y - yy + .5, 0, 1)
    c = even(c, a, (32, 8, 14.5), finish(M1, ('curtains',)), over=9, fold=1.5)
    c = c * (1 - .13 * np.clip((yy - (y - 25)) / 2 + .5, 0, 1) - .13 * np.exp(-((yy - y + 25) / 1.3) ** 2))[..., None]
    save(M1, 'r17-curtains-walnut', soft(c, a), shade(a.astype(np.float32), [-12, 5, 10, .26]), BY, dict(method='walnut cloth of the paid kitchen edit turned round, no sill showing through, hem at 0.22 m (behind the bench)'))


def girl():
    """the right panel once more from the paid edit of the boy's room: folds and weave as there, the light on the first fold held down"""
    L, S = old(GI, 'o4-roman-blind')
    a, c = L[..., 3] / 255, L[..., :3]
    hy = lambda x: 865 - .056 * x  # noqa: E731
    q = dict(L=[[0, 803], [300, 795], [856, 791]], R=[[0, 948], [400, 959], [843, 965]], DL=[[0, 676], [830, 671]], DR=[[0, 826], [820, 834]], hs=[856, 844], hd=[hy(671), hy(834)], ys=[[0, 0], [hy(671) - 40, 816], [hy(671), 856]], lab=None, mask=1)
    n_, a_, _ = F.fit(GI, 'o4-roman-blind', q, edit(BO, 'o4-roman-blind'), True)
    n_ = even(n_, a_, (62, 4.8, 12.8), finish(GI, ('roman-blind',)), mid=.6, over=7, fold=1.35, tight=1.1)
    r = (a > .02) & (xx > 600)
    c = np.where(r[..., None], n_, c)
    save(GI, 'r17-roman-blind', soft(c, a), S, BY, dict(method="the right panel again from the paid edit of the boy's room, in milk tea; the light on its first fold held to the level of the other folds; the left panel as it passed"))


# ---- the living rooms: the default curtain whole behind plant and vase, the plant and the vase without pieces of it
def behind(n, slot):
    return B.room(n, skip=(slot,), light=False).astype(np.float32), B.room(n, light=False).astype(np.float32)


TW = [[[668.5, 831], [661, 842], [652, 855], [649, 862], [646.5, 872], [637, 898], [632, 912]], [[655, 861], [650, 866]], [[657, 866], [648, 877]], [[628, 914], [637, 911], [650, 909], [661, 906], [670, 902], [679, 896]], [[640, 910], [647, 916]], [[647, 916], [650, 913]], [[655, 914], [660, 909], [664, 911]],
      [[659, 912], [670, 918], [685, 927], [693, 933], [700, 939], [708, 945]], [[620, 946], [635, 937], [648, 932], [660, 928], [662, 922]], [[610, 970], [622, 965], [636, 960], [643, 955], [651, 950]]]


def specks(m, k, free):
    nn, cc, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
    return np.isin(cc, [i for i in range(1, nn) if st[i, 4] < k]) & ~free


def japandi():
    n = JA
    L, S = old(n, 'pub-curtains')
    D = B.room(n, light=False).astype(np.float32)
    band = np.zeros((H, WD), np.uint8)
    for p in TW:
        cv2.polylines(band, [np.int32(np.float32(p) * 8)], False, 255, 5, cv2.LINE_AA, 3)
    ld = lab(D)[..., 0]
    bh = cv2.morphologyEx(ld, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) - ld
    near = cv2.dilate(band, np.ones((3, 3), np.uint8)) > 0
    ys = np.arange(690, 1050)
    e0 = np.float32([646 - int(np.argmax(ld[y, 629:646][::-1] < 33)) for y in ys])       # where the cloth begins in the picture, not the strip of window frame that its layer carried
    w0 = np.ones(len(ys), bool)
    for _ in range(5):
        pf = np.polyfit(ys[w0], e0[w0], 2)
        w0 = np.abs(e0 - np.polyval(pf, ys)) < 2
    e = np.polyval(pf, np.arange(H))[:, None]
    cl = (xx > e + 2) & (xx < 725) & (yy > 815) & (yy < 975)
    tw = near & (bh > 4) & (xx > 600)
    hole = cv2.dilate((tw & cl).astype(np.uint8), np.ones((3, 3), np.uint8))
    P = D.copy()
    x0, y0, x1, y1 = 600, 800, 740, 990
    fill = cv2.inpaint(P[y0:y1, x0:x1].astype(np.uint8), hole[y0:y1, x0:x1], 4, cv2.INPAINT_TELEA).astype(np.float32)
    P[y0:y1, x0:x1] = fill
    gr = D - g(D, 1.2)                                                      # its own grain in the thin mended lines
    sh = np.roll(gr, (0, 14), (0, 1))
    P += np.clip(sh, -8, 8) * hole[..., None] * .8
    P[y0:y1, x0:x1] = np.where(((xx > e - 4) & (xx < e + 1))[y0:y1, x0:x1, None], cv2.remap(P, (2 * e + 2 - xx).astype(np.float32), yy, cv2.INTER_LINEAR)[y0:y1, x0:x1], P[y0:y1, x0:x1])      # no window blue in the first pixels
    k = g(cl.astype(np.float32), .7)
    a = np.where((yy > 815) & (yy < 975) & (xx < 725), np.where(xx < 700, np.clip(xx - e + .5, 0, 1), np.maximum(L[..., 3] / 255, k)), L[..., 3] / 255)
    a = np.where((yy >= 690) & (yy < 1050) & (xx < 660), np.minimum(a, np.clip(xx - e + .5, 0, 1)), a)
    c = np.where(((yy > 815) & (yy < 975) & (xx < 725))[..., None], P, L[..., :3])
    save(n, 'r17-curtains-whole', np.dstack([c, a]), S, BY, dict(method='the published curtain made whole from the pixels of the cloth that the vase layer carried; only the thin twigs are mended'))
    V, VS = old(n, 'pub-vase')
    A = np.dstack([c, np.uint8(a * 255)])
    bg = W.compose(np.uint8(np.clip(B.room(n, skip=('curtains', 'vase'), light=False), 0, 255)), [(np.uint8(np.clip(A, 0, 255)), np.uint8(S * 255))]).astype(np.float32)
    reg = (xx > e - .5) & (yy > 800) & (yy < 990) & (xx < 740)
    t = near & (xx > 600)
    al = np.clip((g(np.maximum(bh, 0), .35) - 4) / 9, 0, 1) * g(t.astype(np.float32), .6)
    al = np.where(al > .2, np.clip(al * 1.2, 0, 1), 0)
    al = np.where(specks(al > 0, 12, xx < e + 1), 0, al)
    # the colour of the twig itself, not of the cloth round it
    dark = np.where(al[..., None] > .7, D, 0)
    n_ = g((al > .7).astype(np.float32), 2.5)[..., None]
    col = np.where(n_ > .02, g(dark, 2.5) / np.maximum(n_, .02), np.float32([38, 48, 58]))
    v = V.copy()
    v[..., :3] = np.where(reg[..., None], np.where(al[..., None] > .7, D, col), V[..., :3])
    v[..., 3] = np.where(reg, al * 255, V[..., 3])
    save(n, 'r17-vase', np.dstack([v[..., :3], v[..., 3] / 255]), VS, BY, dict(method='the twigs alone, taken from the picture itself; the pieces of the old curtain between them are out'))
    gray(n, c, a, S)


def nordic():
    n = NO
    L, S = old(n, 'pub-curtains')
    D = B.room(n, light=False).astype(np.float32)
    ys = list(range(300, 470)) + list(range(790, 1000))
    r = np.polyval(np.polyfit(ys, [int(np.nonzero(L[y, :, 3] > 200)[0].max()) for y in ys], 1), np.arange(H))[:, None]
    y0, y1 = 484, 772
    f0 = 472.5                                                       # the fold before which no leaf lies
    # the folds of the rows above and below, carried on between them; the weave from higher up at its own scale
    q = (yy - y0) / (y1 - y0)
    w = (L[..., 3] > 200).astype(np.float32)
    def prof(a_, b_):
        t = slice(a_, b_)
        return (L[t, :, :3] * w[t, :, None]).sum(0) / np.maximum(w[t].sum(0), 1)[:, None], w[t].sum(0)
    pu, wu = prof(446, 482)
    pd, wd = prof(774, 812)
    for p, ww in ((pu, wu), (pd, wd)):
        i = np.nonzero(ww > 20)[0]
        p[i.max() + 1:] = p[i.max()]
    u = np.clip((xx - f0) / (r - f0), -.5, 1)
    ru, rd_ = float(r[464, 0]), float(r[793, 0])
    s = lambda p, R_: cv2.remap(np.float32(p)[None], (f0 + u * (R_ - f0)).astype(np.float32), np.zeros((H, WD), np.float32), cv2.INTER_LINEAR)  # noqa: E731
    t = np.clip(q, 0, 1)[..., None]
    base = s(pu, ru) * (1 - t) + s(pd, rd_) * t
    hi = L[..., :3] - g(L[..., :3], 2.5, 6)
    hi = hi - g(hi, .6, 40)
    my = yy - 290                       # rows 194..482
    hw = cv2.remap(hi, (f0 + u * (ru - f0 - 1.5)).astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR)
    P = base + np.clip(hw, -22, 22)
    m = np.clip((yy - y0) / 12, 0, 1) * np.clip((y1 - yy) / 12, 0, 1) * np.clip(xx - f0 - .5, 0, 1) * ((yy > y0) & (yy < y1))
    leaf = poly([[464, 598], [484, 598], [484, 618], [464, 618]]).astype(np.float32)            # one loose leaf on the light fold: cloth from 26 px higher
    lift = cv2.warpAffine(L[..., :3], np.float32([[1, 0, 0], [0, 1, 26]]), (WD, H))
    lw = (g(leaf, 1.5) * (xx <= f0 + 1))[..., None]
    c = L[..., :3] * (1 - lw) + lift * lw
    c = c * (1 - m[..., None]) + P * m[..., None]
    a0 = L[..., 3] / 255
    zone = (yy > 440) & (yy < 815)
    a = np.where(zone & (xx > f0 + 2), np.clip(r - xx + .8, 0, 1), a0)
    fix = zone & (xx > r - 4) & (xx < r + 3)                               # the outermost pixels: colour of the cloth just inside
    for y in range(441, 815):
        i = int(r[y, 0]) - 3
        c[y, i:i + 7] = c[y, i - 7:i][::-1] * .97
    c = np.clip(c, 0, 255)
    save(n, 'r17-curtains-whole', np.dstack([c, a]), S, BY, dict(method='the published curtain made whole behind the plant: its own folds from above and below, its own weave'))
    V, VS = old(n, 'pub-planter')
    A = np.uint8(np.clip(np.dstack([c, a * 255]), 0, 255))
    bg0 = W.compose(B.room(n, skip=('curtains', 'planter'), light=False), [(A, np.uint8(S * 255))])
    bg = bg0.astype(np.float32)
    old_ = W.compose(B.room(n, skip=('curtains', 'planter'), light=False), [(B.img(n, 'pub-curtains'), np.uint8(S * 255))])
    D = W.compose(old_, [(B.img(n, 'pub-planter'), np.full((H, WD), 255, np.uint8))]).astype(np.float32)      # without the torn shadow of the plant
    reg = (xx > 455) & (xx < r + 4) & (yy > 480) & (yy < 775)
    ld, lb = lab(g(D, .5)), lab(g(bg, 1.5))
    lbm = lb[..., 0]
    green = np.clip((3.4 - ld[..., 1]) / 2., 0, 1)                         # the cloth is red-brown (a 5-7), leaves are not
    dark = np.clip((np.minimum(lbm - 9, 30) - ld[..., 0]) / 4, 0, 1)
    wood = sum(poly(p).astype(np.float32) for p in ([[518, 519], [528, 519], [541, 537], [541, 552], [530, 541]], [[519, 608], [541, 606], [541, 624], [524, 626]], [[527, 634], [541, 634], [541, 668], [531, 650]], [[506, 678], [516, 676], [541, 696], [541, 718], [520, 703]]))
    dark = dark * np.clip(wood, 0, 1)
    light = np.clip((ld[..., 0] - lbm - 12) / 6, 0, 1) * (ld[..., 2] < 16)
    al = np.maximum(np.maximum(green, dark), light) * (np.abs(D - bg).max(2) > 5)
    b = (al > .35).astype(np.uint8)
    nn, cc, st, _ = cv2.connectedComponentsWithStats(b * reg.astype(np.uint8), connectivity=8)
    small = np.isin(cc, [i for i in range(1, nn) if st[i, 4] < 30])
    al = np.where(small | ((xx > 520) & (yy > 751)), 0, al)
    al = g(np.where(al > .35, np.clip(al * 1.3, 0, 1), 0), .5)
    out = V.copy()
    out[..., :3] = np.where(reg[..., None], np.clip((D - (1 - al[..., None]) * bg) / np.maximum(al[..., None], .35), 0, 255) * (al[..., None] > .3) + D * (al[..., None] <= .3), V[..., :3])
    f = np.clip((r + 4 - xx) / 4, 0, 1)
    out[..., 3] = np.where(reg, al * 255 * f + V[..., 3] * (1 - f), V[..., 3])
    out[..., 3] *= 1 - g(((xx > 520) & (xx < 552) & (yy > 751) & (yy < 795)).astype(np.float32), .7)
    VS = np.where((xx < r + 6) & (yy > 460) & (yy < 800), g(VS, 7), VS)
    save(n, 'r17-planter', np.dstack([out[..., :3], out[..., 3] / 255]), VS, BY, dict(method='leaves and branches alone where they lie over the curtain; the pieces of the old cloth are out'))
    gray(n, c, a, S)


def gray(n, c, a, S):
    """light gray 200x260: the light, folds and weave of the whole cloth as they are, the hue of the SKU"""
    l = lab(np.float32(c))
    core = a > .9
    md = np.median(l[core], 0)
    lo = np.dstack([g(l[..., i], 2) for i in range(3)])
    k = (np.clip(l[..., 0], 5, 100) / 81) ** (.25 if n == NO else .6)
    w = [.05, .05] if n == NO else [.35, .22]
    o = l.copy()
    o[..., 1] = 1.3 * k + (lo[..., 1] - md[1]) * w[0]
    o[..., 2] = 8.5 * k + (lo[..., 2] - md[2]) * w[1]
    o[..., 2] = np.maximum(o[..., 2], 2.5 if n == NO else -2)
    x = l[..., 0] * 1.03 + 1.5
    o[..., 0] = np.minimum(x, np.maximum(l[..., 0], 84))
    im = bgr(o)
    print(n, 'gray', md.round(1), '->', np.median(o[core], 0).round(1), flush=True)
    save(n, 'r17-curtains', np.dstack([im, a]), S, BY, dict(method='the whole cloth of the published curtain (its folds, weave and light) in the hue of the SKU'))


def braid():
    E = edit(ME, 'o4-curtains').astype(np.float32)
    sy = 62 + yy * (1452 - 62) / 1529.                  # under the gathers of the rod pocket (they hang above the frame) to over the braid of the hem: 300 cm reaches the floor, 2-3 cm under the lower margin
    R_ = line([[0, 341], [60, 342], [150, 344.5], [300, 346.5], [420, 347.5], [700, 349], [1000, 352], [1210, 356], [1300, 356.5], [1460, 358]], sy)
    LB = R_ - line([[0, 23], [420, 23], [1210, 19.5], [1460, 20]], sy)
    dr = line([[0, 126], [400, 129], [1000, 140], [1529, 151]], yy)
    mg, bw = 13., 16.                                    # 2 cm of plain cloth outside a braid of 2.6 cm (6.2 px to the cm)
    b1, b0 = dr - mg, dr - mg - bw
    sx = np.where(xx >= b1, LB - 4 - (b1 + mg - xx), np.where(xx >= b0, LB + (xx - b0) / bw * (R_ - LB), LB - 2.5 - (b0 - xx)))
    c = cv2.remap(E, sx.astype(np.float32), sy.astype(np.float32), cv2.INTER_CUBIC).astype(np.float32)
    sh = 1 - .16 * np.exp(-np.abs(xx - b1 - .5) / 1.6) * (xx >= b1) - .10 * np.exp(-np.abs(b0 - xx) / 1.6) * (xx < b0)      # the braid lies on the cloth
    sh = sh * (1 - .10 * np.clip((xx - (dr - 3.2)) / 1.5, 0, 1) * (xx > b1))                                              # the turned edge
    c = c * sh[..., None]
    a = np.clip(dr - xx + .5, 0, 1)
    S = shade(a.astype(np.float32), [12, 5, 10, .26])
    S = 1 - (1 - S) * (1 - np.clip((yy - 195) / 25, 0, 1) * np.clip((1092 - yy) / 10, 0, 1))          # no shadow on the window glass
    save(ME, 'r17-curtains', soft(c, a), S, BY, dict(method='cloth and braid of the paid edit; the braid 2 cm in from the edge as in the SKU; full length to the floor (the hem is just under the lower margin of the frame)'))


# ---- neighbours in the warm-modern rooms
def sconces():
    d = f'{B.REPO}/assets/renders/work/warm-modern/stage1-2026-11-20'
    for k, f in (('swan', 'wall-sconce-cj-black-swan-arm-pleated-linen-v2'), ('rubberwood', 'wall-sconce-cj-rubberwood-pleated')):
        L, S = cv2.imread(f'{d}/layers/wall-sconce/{f}.png', -1).astype(np.float32), cv2.imread(f'{d}/shadows/wall-sconce/{f}.png', -1).astype(np.float32) / 255
        S = S if S.ndim == 2 else S[..., 0]
        w = np.clip((xx - 512) / 90, 0, 1)
        w = w * w * (3 - 2 * w)
        L[..., 3] *= w
        S = 1 - (1 - S) * w
        save(W0, f'r17-wall-sconce-{k}', np.dstack([L[..., :3], L[..., 3] / 255]), S, BY, dict(method='the lamp and its light on the wall; the light fades out before the curtain, no cloth in the layer'))


def pillows():
    d = f'{B.REPO}/assets/renders/boy/warm-modern/stage1-2026-11-24'
    P = [[650, 690], [650, 729.5], [661, 728.5], [672, 726.8], [680, 725.6], [695, 724.4], [706, 723], [717, 721.8], [730, 720.2], [745, 718], [757, 715.4], [768, 712.6], [778, 709.3], [778, 690]]
    m = g(cv2.dilate(poly(P).astype(np.uint8), np.ones((1, 1), np.uint8)).astype(np.float32), .6)
    for k, f in (('hemp', 'pillowcases-cj-pure-linen-envelope-pair-48x74-rain-and-dew-hemp-fb94c'), ('khaki', 'pillowcases-cj-pure-linen-envelope-pair-48x74-light-khaki-fb94c')):
        L, S = cv2.imread(f'{d}/layers/pillowcase/{f}.png', -1).astype(np.float32), cv2.imread(f'{d}/shadows/pillowcase/{f}.png', -1).astype(np.float32) / 255
        S = S if S.ndim == 2 else S[..., 0]
        L[..., 3] *= 1 - m
        save(BO, f'r17-pillowcase-{k}', np.dstack([L[..., :3], L[..., 3] / 255]), S, BY, dict(method='cut along the top seam of the pillow; the two pieces of wall are out'))


ALL = dict(kitchen=kitchen, work=work, master0=master0, master1=master1, girl=girl, japandi=japandi, nordic=nordic, braid=braid, sconces=sconces, pillows=pillows)
if __name__ == '__main__':
    for k in sys.argv[1:] or ALL:
        print(k, flush=True)
        ALL[k]()
