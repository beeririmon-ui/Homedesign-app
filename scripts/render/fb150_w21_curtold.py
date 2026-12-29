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
WALNUT, GRAY, AMBER, LINEN = (39, 14.5, 17), (74, -.6, 6.5), (57, 8.5, 25), (71, 2.6, 14)
# target Lab as seen in the finished picture, weave, contrast of the folds, hem: (x0, y0, slope) or None = as the cloth that hangs there now
JOBS = {
 ('warm-modern-kitchen-D1', 'o4-curtains'): dict(lab=WALNUT, weave='slub', g=1.15, comp=[[367, -5], [366, 400], [366, 858], [440, 861], [505, 866], [509, 922], [560, 910], [620, 899], [681, 890], [679, 400], [676, -5]],
                                                 under=[[367, 986], [387, 988], [387, 1040], [367, 1043]], under2=[[415, 992], [470, 998], [556, 1002], [556, 1061], [500, 1048], [440, 1038], [415, 1038]]),
 ('warm-modern-work-W0', 'o4-curtains'): dict(lab=AMBER, weave='hopsack', g=1.05),
 ('warm-modern-master-MB0', 'o4-curtains'): dict(lab=LINEN, weave='hopsack', g=1.05),
 ('warm-modern-master-MB1', 'o4-curtains'): dict(lab=LINEN, weave='hopsack', g=1.05),
 ('warm-modern-master-MB0', 'o5-curtains'): dict(lab=WALNUT, weave='slub', g=1.15, hem=(369, 1197, -.6)),
 ('warm-modern-master-MB1', 'o5-curtains'): dict(lab=WALNUT, weave='slub', g=1.15, hem=(200, 979, -.17)),
 ('nordic-living-M0-N', 'o4-curtains'): dict(lab=GRAY, weave='slub', g=.95),
 ('japandi-living-M0-J', 'o4-curtains'): dict(lab=(48, -.4, 5.5), weave='slub', g=.95),
 ('mediterranean-living-M0-MED', 'o4-curtains'): dict(lab=(70, 1.6, 9), weave='slub', g=.8, braid=1),
 ('warm-modern-bath-B1', 'o4-shower-curtain'): dict(lab=(36, 1.5, 6), weave='slub', g=1.05),
 ('warm-modern-bath-B2', 'o4-shower-curtain'): dict(lab=(36, 1.5, 6), weave='slub', g=1.05),
 ('warm-modern-bath-B1', 'o5-shower-curtain'): dict(lab=(24, 10, 9.5), weave='waffle', g=1.05),
 ('warm-modern-bath-B2', 'o5-shower-curtain'): dict(lab=(24, 10, 9.5), weave='waffle', g=1.05),
}
_g = {}


def grade(n):
    """our composite -> the finished picture: a smooth colour map fitted on the whole frame"""
    if n not in _g:
        a = cv2.resize(B.room(n)[43:1487, 77:2643], (640, 360), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        t = cv2.resize(cv2.imread(B.man(n)['truth']), (640, 360), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
        f = lambda c: np.stack([np.ones_like(c[..., 0]), c[..., 0], c[..., 1], c[..., 2], c[..., 0] ** 2, c[..., 1] ** 2, c[..., 2] ** 2, c[..., 0] * c[..., 1], c[..., 1] * c[..., 2]], -1)  # noqa: E731
        X, Y = f(a).reshape(-1, 9), t.reshape(-1, 3)
        w = np.ones(len(X), bool)
        for _ in range(4):
            M = np.linalg.lstsq(X[w], Y[w], rcond=None)[0]
            e = np.abs(X @ M - Y).max(1)
            w = e < max(np.percentile(e, 70), .02)
        _g[n] = lambda im: np.clip(f(np.float32(im) / 255) @ M, 0, 1) * 255
    return _g[n]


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
    k = (.032, .028, .012) if kind == 'slub' else (.032, .032, .028)
    return h / h.std() * k[0] + v / v.std() * k[1] + f / f.std() * k[2]


def cloth(n, s):
    q = JOBS[(n, s)]
    d = 'pub-shower-curtain' if 'shower' in s else 'pub-curtains'
    L, S = B.img(n, d).astype(np.float32), B.img(n, d, 'shadow').astype(np.float32) / 255
    a, c = L[..., 3] / 255, L[..., :3].copy()
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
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
    tgt = np.float32(q['lab'])
    now = tgt.copy()
    for _ in range(40):
        g = lab(G(bgr(now[None, None]).astype(np.float32)))[0, 0]
        now = np.float32([np.clip(now[0] + .6 * (tgt[0] - g[0]), 3, 97), now[1] + .6 * (tgt[1] - g[1]), now[2] + .6 * (tgt[2] - g[2])])
    base = bgr(now[None, None])[0, 0]
    lum = c @ np.float32([.114, .587, .299]) / float(med @ np.float32([.114, .587, .299]))
    lum = np.clip(lum, .05, 1.9)
    hue = (c / np.maximum(c.mean(2, keepdims=True), 1)) / (med / med.mean())      # the colour of the light stays, softly
    w = 1 + weave(q['weave'])
    out = base[None, None] * (lum ** q['g'] * w)[..., None] * hue ** .4
    out = 255 * (1 - np.exp(-out / 255 * 1.0)) / (1 - np.exp(-1.0)) if base.max() > 150 else out     # soft shoulder: a light cloth does not burn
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
    got = np.median(lab(G(out))[core & (a > .9)], 0)
    print(n, s, 'default', lab(med[None, None].astype(np.float32))[0, 0].round(1), 'seen', got.round(1), 'target', q['lab'], flush=True)
    save(n, s, np.dstack([out, a]), S, 'fb150_w21_curtold.py', dict(method='the folds of the published curtain, colour and weave of this SKU in code, hem at the sold length', recolour_of=d))


if __name__ == '__main__':
    w = [x for x in sys.argv[1:] if ':' in x]
    for n, s in JOBS:
        if not w or f'{n}:{s}' in w:
            cloth(n, s)
