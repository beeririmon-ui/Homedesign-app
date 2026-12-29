"""fb150_w21_curtold.py [n:step ..] [--sheet out.jpg] ($0): the curtains of FB154 in the rooms of the first houses (warm-modern, and the living rooms). The cloth that hangs there now gives the
folds and the light; the colour goes to the SKU photo as the picture shows it (the warm-modern grade counted in), the weave is drawn, and the hem stands at the sold length."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb150_w21_lib as B  # noqa: E402
from fb150_w21_curt import calm, poly, settle  # noqa: E402
from fb150_w21_solids import save  # noqa: E402

H, WD = B.H, B.WD
lab = lambda c: cv2.cvtColor(np.float32(c) / 255, cv2.COLOR_BGR2LAB)  # noqa: E731
bgr = lambda c: np.clip(cv2.cvtColor(np.float32(c), cv2.COLOR_LAB2BGR) * 255, 0, 255)  # noqa: E731
WALNUT, GRAY, AMBER, LINEN = (42, 14.5, 17), (81, 1.2, 10), (62, 13, 26), (79, 4.6, 15)
# target Lab as seen in the finished picture, weave, contrast of the folds, hem: (x0, y0, slope) or None = as the cloth that hangs there now
JOBS = {
 ('warm-modern-work-W0', 'o4-curtains'): dict(lab=AMBER, weave='hopsack', g=1.25, y=(0, 1330)),
 ('warm-modern-master-MB0', 'o4-curtains'): dict(lab=LINEN, weave='hopsack', g=1.2),
 ('warm-modern-master-MB1', 'o4-curtains'): dict(lab=LINEN, weave='hopsack', g=1.2, y=(0, 1012), xr=(120, 264)),
 ('nordic-living-M0-N', 'o4-curtains'): dict(lab=GRAY, weave='slub', g=1., fill=1),
 ('japandi-living-M0-J', 'o4-curtains'): dict(lab=GRAY, weave='slub', g=1., fill=1),
}
_g = {}


def grade(n):
    """our composite -> the finished picture: the frame's own house light (fb16: its Lab grade, then its glows over the whole picture); the other living rooms have none"""
    if n in _g:
        return _g[n]
    m = B.man(n)
    man = os.path.join(m['root'], m['tour']['manifest'])
    M = json.load(open(man))
    if 'fb16' not in M:
        _g[n] = lambda im: np.float32(im)
        return _g[n]
    sys.path[:0] = [f'{B.REPO}/assets/renders/tools/fb16']
    from fb16 import apply_grade
    fs = M['fb16']['frames']
    fr = fs[n.split('-')[-1]] if n.split('-')[-1] in fs else next(iter(fs.values()))
    ok = lambda p: next(q for q in (os.path.join(os.path.dirname(man), p), os.path.join(m['root'], p), os.path.join(m['root'], 'layers', p)) if os.path.exists(q))  # noqa: E731

    def go(im):
        rgb = np.clip(np.rint(im), 0, 255).astype(np.uint8)[..., ::-1].copy()
        c = apply_grade(rgb, fr['grade'])
        if c.shape[:2] == (H, WD):
            for g in fr['glows']:
                q = cv2.imread(ok(g['file']))[..., ::-1].astype(np.float32) / 255
                c = np.rint(c * q).clip(0, 255) if g['blend'] == 'multiply' else np.rint(255 - (255 - c.astype(np.float32)) * (1 - q)).clip(0, 255)
        return np.float32(c)[..., ::-1]
    _g[n] = go
    return go


def weave(kind, sc=1.):
    r = np.random.default_rng(7)
    if kind == 'waffle':
        yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
        p = 6.4
        d = np.cos(2 * np.pi * yy / p) * np.cos(2 * np.pi * (xx + (np.floor(yy / p) % 2) * p / 2) / p)
        return cv2.GaussianBlur(d.astype(np.float32), (0, 0), .8) * .17
    h, v = r.normal(size=(H, WD)).astype(np.float32), r.normal(size=(H, WD)).astype(np.float32)
    a, b = (16, 11) if kind == 'slub' else (6, 6)
    h, v = cv2.GaussianBlur(h, (0, 0), sigmaX=a, sigmaY=.7), cv2.GaussianBlur(v, (0, 0), sigmaX=.6, sigmaY=b)
    f = cv2.GaussianBlur(r.normal(size=(H, WD)).astype(np.float32), (0, 0), .75)
    k = (.017, .015, .008) if kind == 'slub' else (.017, .017, .016)
    return h / h.std() * k[0] + v / v.std() * k[1] + f / f.std() * k[2]


# the neighbours that stand before the curtain carry pieces of it: the cloth is made whole and the pieces go (QA round 16)
FILL = {'nordic-living-M0-N': dict(slot='planter', cloth=[[484, 480], [545, 480], [545, 725], [484, 725]], frm=-315, keep=lambda l: (l[..., 0] < 27) | (l[..., 1] < 1.5), box=(470, 480, 548, 760), spots=[[448, 575, 470, 600]]),
        'japandi-living-M0-J': dict(slot='vase', cloth=[[628, 838], [700, 838], [700, 935], [628, 935]], frm=-105, keep=lambda l: l[..., 0] < 24, box=(612, 825, 700, 970), spots=[])}


def whole(n):
    q = FILL[n]
    L = B.img(n, 'pub-curtains').astype(np.float32).copy()
    x0, y0, x1, y1 = q['box']
    core = L[..., 3] > 200
    up = np.roll(L, -q['frm'], 0) if False else cv2.warpAffine(L, np.float32([[1, 0, 0], [0, 1, -q['frm']]]), (WD, H))      # the same folds from higher up
    if n.startswith('nordic'):
        r0 = [int(np.nonzero(core[y])[0].max()) for y in range(300, 470)] + [int(np.nonzero(core[y])[0].max()) for y in range(800, 980)]
        e = np.polyval(np.polyfit(list(range(300, 470)) + list(range(800, 980)), r0, 1), np.arange(H))
        m = np.zeros((H, WD), bool)
        for y in range(470, 795):
            m[y, 474:int(e[y])] = True
        m &= (~core) | (lab(L[..., :3])[..., 1] < 1.5)
        for a, b, c, d in q['spots']:
            m[b:d, a:c] = True
    else:
        r0 = [int(np.nonzero(core[y])[0].min()) for y in range(700, 820)] + [int(np.nonzero(core[y])[0].min()) for y in range(950, 1040)]
        e = np.polyval(np.polyfit(list(range(700, 820)) + list(range(950, 1040)), r0, 2), np.arange(H))
        m = np.zeros((H, WD), bool)
        l = lab(L[..., :3])[..., 0]
        lo = cv2.GaussianBlur(l, (0, 0), 6)
        for y in range(820, 960):
            m[y, int(e[y]):705] = True
        m &= (~core) | (cv2.dilate((l < lo - 7).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
    w = cv2.GaussianBlur(cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 1.5)[..., None]
    k = cv2.GaussianBlur(L[..., :3] * core[..., None], (0, 0), 25) / np.maximum(cv2.GaussianBlur(core.astype(np.float32), (0, 0), 25), 1e-3)[..., None]
    u = cv2.GaussianBlur(up[..., :3] * (up[..., 3:] > 200), (0, 0), 25) / np.maximum(cv2.GaussianBlur((up[..., 3] > 200).astype(np.float32), (0, 0), 25), 1e-3)[..., None]
    c = L[..., :3] * (1 - w) + np.clip(up[..., :3] * k / np.maximum(u, 1), 0, 255) * w
    a = np.maximum(L[..., 3], cv2.GaussianBlur(m.astype(np.float32), (0, 0), .7) * 255)
    return np.dstack([c, a])


def neighbours(n):
    q = FILL[n]
    S = B.img(n, 'pub-curtains', 'shadow').astype(np.float32) / 255
    save(n, 'fix-curtains', whole(n), S, 'fb150_w21_curtold.py', dict(method='the published curtain made whole behind the ' + q['slot']))
    k = 'pub-' + q['slot']
    L = B.img(n, k).astype(np.float32).copy()
    x0, y0, x1, y1 = q['box']
    l = lab(L[y0:y1, x0:x1, :3])
    a = cv2.GaussianBlur(q['keep'](l).astype(np.float32), (0, 0), .6)
    L[y0:y1, x0:x1, 3] *= np.clip(a * 1.15, 0, 1)
    save(n, 'fix-' + q['slot'], np.dstack([L[..., :3], L[..., 3] / 255]), B.img(n, k, 'shadow').astype(np.float32) / 255, 'fb150_w21_curtold.py', dict(method='pieces of the old curtain taken out from between the twigs'))


def cloth(n, s):
    q = JOBS[(n, s)]
    d = 'pub-shower-curtain' if 'shower' in s else 'pub-curtains'
    L, S = B.img(n, d).astype(np.float32), B.img(n, d, 'shadow').astype(np.float32) / 255
    if q.get('fill'):
        L = whole(n)
    a, c = L[..., 3] / 255, L[..., :3].copy()
    if q.get('xr'):
        a = a * ((xx_ := np.arange(WD)[None]) >= q['xr'][0]) * (xx_ <= q['xr'][1])
    if q.get('y'):                         # calm side edges: a straight line through the ragged ones, the cloth carried out to it
        y0, y1 = q['y']
        t = np.arange(y0, y1)
        ed = []
        for sd in (0, -1):
            e = np.float32([np.nonzero(a[y] > .6)[0][sd] if (a[y] > .6).any() else np.nan for y in t])
            ok = ~np.isnan(e)
            for _ in range(6):
                p = np.polyfit(t[ok], e[ok], 1)
                r_ = (e - np.polyval(p, t)) * (1 if sd == 0 else -1)      # the outer line of the cloth, bites left out
                ok = ~np.isnan(e) & (r_ < 2.5) & (r_ > -4)
                if ok.sum() < 80:
                    ok = ~np.isnan(e)
                    break
            ed.append(np.polyval(p, np.arange(H)))
        for y in t:
            l_, r_ = int(round(ed[0][y])) + 1, int(round(ed[1][y])) - 1
            on = np.nonzero(a[y] > .95)[0]
            on = on[(on >= l_) & (on <= r_)]
            if len(on) < 5:
                continue
            ix = on[np.clip(np.searchsorted(on, np.arange(l_, r_ + 1)), 0, len(on) - 1)]
            c[y, l_:r_ + 1] = c[y, ix]
            a[y] = 0
            a[y, l_:r_ + 1] = 1
            a[y, l_ - 1] = a[y, r_ + 1] = .5
            c[y, l_ - 1], c[y, r_ + 1] = c[y, l_], c[y, r_]
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    if q.get('xr'):
        from fb150_w21_curt import shade
        S = shade(a.astype(np.float32), [12, 5, 10, .24])
    if q.get('comp'):                                # a half-clear layer over the window: the cloth as the picture shows it
        skip = ('dining-pendant', 'candle-holders', 'centerpiece-vase', 'table-runner')
        E = B.room(n, skip=skip)
        m = settle(E, poly(q['comp']), 4)
        c = E.astype(np.float32)
        for k in ('under', 'under2'):                 # the part seen under the table: the same folds go on down
            u = poly(q[k])
            c[u] = cv2.warpAffine(c, np.float32([[1, 0, 0], [0, 1, 180]]), (WD, H))[u] * .72
            m = m | u
        a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), .8) * .95
        S = np.ones((H, WD), np.float32)
    G = grade(n)
    x = np.nonzero((a > .9).any(0))[0]
    core = a > .9
    med = np.median(c[core], 0)
    # the layer colour whose graded value is the target
    k = float(np.clip(lab(G(med[None, None]))[0, 0, 0] / 82, .3, 1.02))     # how much light this place gets: the cloth that hangs there is a light linen (L about 82 in full light)
    tgt = np.float32(q['lab']) * (k, k ** .6, k ** .6)
    now = tgt.copy()
    for _ in range(40):
        g = lab(G(bgr(now[None, None]).astype(np.float32)))[0, 0]
        now = np.float32([np.clip(now[0] + .6 * (tgt[0] - g[0]), 3, 97), now[1] + .6 * (tgt[1] - g[1]), now[2] + .6 * (tgt[2] - g[2])])
    base = bgr(now[None, None])[0, 0]
    lum = c @ np.float32([.114, .587, .299]) / float(med @ np.float32([.114, .587, .299]))
    lum = np.clip(lum, .05, 1.9)
    hue = (c / np.maximum(c.mean(2, keepdims=True), 1)) / (med / med.mean())      # the colour of the light stays, softly
    w = 1 + weave(q['weave'])
    out = base[None, None] * (lum ** q['g'] * w)[..., None] * hue ** .3
    tp = max(float(np.percentile(out[core], 60)) * 1.4, 70)
    out = np.where(out > tp, tp + 60 * (1 - np.exp(-(out - tp) / 60)), out)     # soft shoulder: a light cloth does not burn
    if q.get('hem'):
        x0, y0, k = q['hem']
        y = y0 + k * (xx - x0) + 2 * np.sin(xx / 6.)
        a = a * np.clip(y - yy + .5, 0, 1)
        t = 27 if 'MB0' in n else 17
        band = np.clip((yy - (y - t)) / 2 + .5, 0, 1)
        out = out * (1 - .10 * band - .12 * np.exp(-((yy - y + t) / 1.3) ** 2))[..., None]
        S = 1 - (1 - S) * np.clip((y + 30 - yy) / 60, 0, 1)
    if q.get('braid'):                               # the jute braid, 2.5 cm wide, 3 cm in from the free edge, and along the hem
        r = [np.nonzero(z)[0].max() if z.any() else 0 for z in core]
        e = np.polyval(np.polyfit(np.arange(60, 1460), r[60:1460], 3), np.arange(H))[:, None]
        u = (e - 26 - xx) / 7.                        # -1..1 across the braid
        inb = np.clip((1 - np.abs(u)) * 5, 0, 1)
        ch = .5 + .5 * np.cos((yy + 9 * np.abs(u)) / 11. * 2 * np.pi)
        col = np.float32(bgr(np.float32([[[43, 9, 27]]]))[0, 0])
        bl = col[None, None] * ((.72 + .5 * ch) * lum * 1.08)[..., None]
        out = out * (1 - inb[..., None]) + bl * inb[..., None]
        ed = np.exp(-((np.abs(u) - 1.15) / .2) ** 2) * .16
        out *= (1 - ed)[..., None]
    out = np.clip(out, 0, 255)
    got = np.median(lab(G(out[core & (a > .9)][None]))[0], 0)
    print(n, s, 'default', lab(med[None, None].astype(np.float32))[0, 0].round(1), 'seen', got.round(1), 'target', tgt.round(1), 'k', round(k, 2), flush=True)
    save(n, s, np.dstack([out, a]), S, 'fb150_w21_curtold.py', dict(method='the folds of the published curtain, colour and weave of this SKU in code, hem at the sold length', recolour_of=d))


if __name__ == '__main__':
    w = [x for x in sys.argv[1:] if ':' in x]
    for n, s in JOBS:
        if not w or f'{n}:{s}' in w:
            cloth(n, s)
            if n in FILL:
                neighbours(n)
