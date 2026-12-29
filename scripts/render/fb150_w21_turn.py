"""fb150_w21_turn.py: the coordinator's rule of 2026-12-29 (FB157) in code: a round piece is seen at the height it has in the frame.
All plates have a level camera, horizon y = 700 (kids' rooms 680), 24 mm lens (1813 px at 2720): a level ring at frame y looks like an ellipse of ratio (y - horizon) / 1813;
under the horizon the opening is seen, over it no opening and no upper face, and the front of every ring curves UP.
TURN: name -> cx, prof [[y of the ring, half width], ..] from the mouth to the foot, rs [ratio of the mouth, ratio of the foot] as they are in the still (fractions of the still)."""
import cv2
import numpy as np

F_PX = 1813.0
TURN = {
 'rattan-cup': dict(cx=.49, prof=[[.225, .262], [.80, .247]], rs=[.30, .30]),
 'belly-basket': dict(cx=.505, prof=[[.36, .21], [.56, .272], [.775, .195]], rs=[.20, .18]),
 'jute-basket': dict(cx=.46, prof=[[.30, .242], [.785, .228]], rs=[.23, .22]),
 'rope-white': dict(cx=.50, prof=[[.295, .236], [.77, .20]], rs=[.38, .36]),
 'fern-pots': dict(cx=.703, prof=[[.353, .171], [.56, .16], [.665, .105]], rs=[.24, .22], **{'from': -.3}),
 'shell-cup': dict(cx=.50, prof=[[.273, .195], [.60, .18], [.69, .11], [.75, .165]], rs=[.20, .35]),
 'sand-pump': dict(cx=.482, prof=[[.445, .125], [.775, .125]], rs=[.13, .30], shut=1),
 'travertine-pump': dict(cx=.387, prof=[[.355, .13], [.82, .125]], rs=[.20, .30], shut=1),
 'hyacinth-taper': dict(cx=.50, prof=[[.235, .286], [.83, .185]], rs=[.28, .25]),
 'cone-vase': dict(cx=.50, prof=[[.268, .069], [.52, .075], [.65, .175], [.775, .193]], rs=[.20, .31]),
 'clay-tall': dict(cx=.50, prof=[[.152, .09], [.25, .167], [.55, .165], [.845, .125]], rs=[.15, .15]),
 'footed-ewer': dict(cx=.495, prof=[[.29, .14], [.42, .073], [.50, .095], [.63, .184], [.76, .08], [.852, .135]], rs=[.20, .33],
                     mouth=[[.286, .257], [.30, .266], [.33, .272], [.365, .291], [.395, .296], [.42, .284], [.45, .285], [.48, .30], [.505, .319], [.54, .33], [.575, .318], [.595, .302], [.612, .285], [.612, .235], [.56, .24], [.50, .24], [.44, .20], [.36, .19], [.28, .235]]),
 'wabi-jar': dict(cx=.50, prof=[[.195, .127], [.40, .226], [.815, .13]], rs=[.17, .26]),
 'french-vase': dict(cx=.50, prof=[[.18, .144], [.28, .10], [.45, .181], [.86, .11]], rs=[.24, .25]),
 'mini-amphora': dict(cx=.50, prof=[[.228, .075], [.29, .045], [.43, .148], [.75, .08], [.808, .10]], rs=[.25, .39]),
 'rope-lantern': dict(cx=.497, prof=[[.363, .07], [.65, .197], [.725, .12]], rs=[.08, .14], lamp=1),
 'rope-diamond': dict(cx=.495, prof=[[.297, .115], [.565, .30], [.80, .12]], rs=[.06, .17], lamp=1),
}


def turn(im, name, yf, hor):
    """im: BGRA of the whole still, 1024 px wide; yf(y px in the still) -> y in the frame"""
    t = TURN[name] if isinstance(name, str) else name
    im = im.astype(np.float32)
    h, w = im.shape[:2]
    P = np.float32(t['prof']) * 1024
    cx = t['cx'] * 1024
    hs = np.linspace(P[0, 0], P[-1, 0], 160).astype(np.float32)
    ws = np.interp(hs, P[:, 0], P[:, 1])
    k = (hs - hs[0]) / (hs[-1] - hs[0])
    rs = t['rs'][0] * (1 - k) + t['rs'][1] * k if len(t['rs']) == 2 else np.interp(hs, P[:, 0], t['rs'])
    if not t.get('lamp'):      # what sticks out of the turned body low down is the backdrop, not the product
        yy_ = np.arange(h, dtype=np.float32)
        lim = np.interp(yy_, hs, ws) * .985
        low = (yy_ > hs[0] + t.get('from', .25) * (hs[-1] - hs[0]))[:, None]
        el = yy_[:, None] > hs[-1] + ws[-1] * rs[-1] * np.sqrt(np.clip(1 - ((np.arange(w)[None] - cx) / ws[-1]) ** 2, 0, 1)) - 1
        out = low & ((np.abs(np.arange(w)[None] - cx) > lim[:, None]) | el)
        if not t.get('mouth'):
            im[..., 3] = np.where(out, 0, im[..., 3])
    rd = np.array([(yf(v) - hor) / F_PX for v in hs])
    if t.get('mouth') and rd[0] < .02:
        m = cv2.fillPoly(np.zeros((h, w), np.uint8), [np.int32(np.float32(t['mouth']) * 1024)], 255)
        im[..., 3] *= 1 - cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), .8)
    pm = im.copy()
    pm[..., :3] *= pm[..., 3:] / 255
    my = np.repeat(np.arange(h, dtype=np.float32)[:, None], w, 1)
    yy = np.arange(h, dtype=np.float32)
    kill = np.zeros((h, w), np.float32)
    for x in range(w):
        c = np.sqrt(np.clip(1 - ((x - cx) / ws) ** 2, 0, 1))
        s, d = hs + ws * rs * c, hs + ws * rd * c
        d = np.maximum.accumulate(d + np.arange(len(d)) * 1e-4)
        q = np.interp(yy, d, s)
        up, dn = yy < d[0], yy > d[-1]
        q[dn] = yy[dn] - d[-1] + s[-1]
        c0 = c[0]
        if rd[0] > 0 or t.get('shut') or t.get('mouth') or t.get('lamp'):
            bs, bd = hs[0] - ws[0] * rs[0] * c0, hs[0] - ws[0] * max(rd[0], 0) * c0
            if d[0] - bd > .5 and not t.get('mouth'):
                ins = up & (yy > bd)
                q[ins] = bs + (yy[ins] - bd) * (s[0] - bs) / (d[0] - bd)
                q[yy <= bd] = yy[yy <= bd] - bd + bs
            else:
                q[up] = yy[up] - d[0] + s[0]
        else:
            q[up] = yy[up] - d[0] + s[0]
            if c0 > .02:
                kill[:, x] = np.clip(d[0] - 1 - yy, 0, 1)      # seen from below: nothing over the front rim
        my[:, x] = q
    mx = np.repeat(np.arange(w, dtype=np.float32)[None], h, 0)
    o = cv2.remap(pm, mx, cv2.GaussianBlur(my, (0, 0), sigmaX=1.2, sigmaY=.1), cv2.INTER_CUBIC, borderValue=0)
    o[..., 3] = np.clip(o[..., 3], 0, 255) * (1 - kill)
    o[..., :3] *= (1 - kill)[..., None]
    if t.get('lamp') and rd[-1] < 0:          # the open bottom of a lit shade, seen from below
        e = np.zeros((h * 2, w * 2), np.uint8)
        b = -rd[-1] * ws[-1]
        cv2.ellipse(e, (int(cx * 2), int(hs[-1] * 2)), (int(ws[-1] * 2 * .97), max(1, int(b * 2))), 0, 0, 360, 255, -1)
        e = cv2.GaussianBlur(cv2.resize(e, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32), (0, 0), 1)[..., None] / 255
        gx = np.exp(-((np.arange(w) - cx) / (ws[-1] * .6)) ** 2)[None, :, None]
        glow = np.array([120, 175, 214], np.float32) * (1 - gx) + np.array([196, 232, 250], np.float32) * gx
        if t.get('inner'):       # the far wall of the shade: the weave again, mirrored at the rim, a little darker, with the rim line
            yi = np.repeat(yy[:, None], w, 1)
            c = np.sqrt(np.clip(1 - ((np.arange(w) - cx) / ws[-1]) ** 2, 0, 1))
            f, g = hs[-1] - b * c, hs[-1] + b * c
            u = np.clip((yi - f) / np.maximum(g - f, 1), 0, 1)
            m2 = (hs[-1] + ws[-1] * rs[-1] * c) - 6 - (1 - u) * ws[-1] * .42
            glow = cv2.remap(pm, mx, m2.astype(np.float32), cv2.INTER_CUBIC)
            low_, md = glow[..., 3:] < 200, np.median(pm[pm[..., 3] > 250][:, :3], 0)
            glow = np.where(low_, np.append(md, 255), glow)
            glow = cv2.GaussianBlur(np.clip(glow[..., :3] / np.maximum(glow[..., 3:], 1) * 255, 0, 255), (0, 0), 1.2) * (.80 + .16 * gx) * np.where(u > .90, .72, 1)[..., None]
            e = np.clip(np.minimum(yi - f + 30, g - yi), 0, 1)[..., None] * (c > .02)[None, :, None]
        a = o[..., 3:].clip(0, 255) / 255
        e = e * (1 - a)
        o = np.dstack([o[..., :3] + glow * e, (a + e)[..., 0] * 255])
    a = np.clip(o[..., 3:], 0, 255)
    return np.dstack([np.clip(o[..., :3] / np.maximum(a, 1) * 255, 0, 255), a]).astype(np.uint8)


def turn_layer(L, pieces, hor, Z=4):
    """the same for a finished layer of the frame (BGRA). pieces: [{box: [x0, y0, x1, y1], prof: [[y of the ends of the ring, half width], ..] in px of the frame, cx, rs, ..options}, ..]"""
    o = np.zeros(L.shape, np.float32)
    for q in pieces:
        x0, y0, x1, y1 = q['box']
        p = L[y0:y1, x0:x1].astype(np.float32)
        p[..., :3] *= p[..., 3:] / 255
        b = cv2.resize(p, None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC).clip(0, 255)
        b[..., :3] = np.clip(b[..., :3] / np.maximum(b[..., 3:], 1) * 255, 0, 255)
        f = Z / 1024
        t = dict(q, cx=(q['cx'] - x0) * f, prof=[[(y - y0) * f, w * f] for y, w in q['prof']], **{'from': q.get('from', 9)})
        if q.get('mouth'):
            t['mouth'] = [[(x - x0) * f, (y - y0) * f] for x, y in q['mouth']]
        global F_PX
        k, F_PX = F_PX, F_PX * Z          # px of the big picture per unit of slope
        r = turn(b, t, lambda v: (v / Z + y0) * Z, hor * Z).astype(np.float32)
        F_PX = k
        if q.get('trim'):          # only the body itself: every ring of it as it is seen now
            m = np.zeros(r.shape[:2], np.uint8)
            P = np.float64(t['prof']) * 1024
            for y in np.linspace(P[0, 0], P[-1, 0], 240):
                w = np.interp(y, P[:, 0], P[:, 1])
                e = (y / Z + y0 - hor) / 1813.0
                cv2.ellipse(m, (int(t['cx'] * 1024 * 8), int(y * 8)), (int(w * 8), max(8, int(abs(w * e) * 8))), 0, 0, 360, 255, -1, cv2.LINE_8, 3)
            r[..., 3] *= cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 1.4)
        r[..., :3] *= r[..., 3:] / 255
        r = cv2.resize(r, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
        if q.get('dy'):
            r = cv2.warpAffine(r, np.float32([[1, 0, 0], [0, 1, q['dy']]]), (x1 - x0, y1 - y0))
        if q.get('edge'):
            ex0, ey0, ex1, ey1 = q['edge']
            yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
            r *= np.clip(ey0 + (xx - ex0) * (ey1 - ey0) / (ex1 - ex0) - yy + .5, 0, 1)[..., None]
        s = o[y0:y1, x0:x1]
        o[y0:y1, x0:x1] = r + s * (1 - r[..., 3:] / 255)
    a = o[..., 3:].clip(0, 255)
    return np.dstack([np.clip(o[..., :3] / np.maximum(a, 1) * 255, 0, 255), a])
