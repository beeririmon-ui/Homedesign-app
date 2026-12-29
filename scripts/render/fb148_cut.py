"""fb148_cut.py: the FB148 layer cut ($0, code only), on the frame cfg of fb148_run.py.

Differences from wheel_fb128.cut, both because the edit is registered to the very plate it is laid on:
  edge   the soft edge keeps the edit's own pixels (the wall behind is the same wall), so no smeared or ragged rim;
  lamp   a lit lamp gives three parts: the lamp itself (silhouette by GrabCut from a hand box or polygon), the contact shadow,
         and the glow the edit drew as light.png (RGB screen x 255 of the edit over the stack below, blurred, faded to 0).
cfg step key "c148" (all optional): box / poly (frame px, the product silhouette area), lamp (true), t (diff threshold),
  minus (boxes cleared), keep (boxes: only components touching one stay), grab (true: refine with GrabCut), influence, noshadow.

usage: fb148_cut.py <style-room-frame> <step> ['<json to merge into c148>']
"""
from __future__ import annotations

import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fb148_edge as ED  # noqa: E402
import wheel_fb128 as W  # noqa: E402

SMALL = {'bookends', 'desk-organizer', 'pen-cup', 'toy-cars', 'candle', 'soap-dispenser', 'toothbrush-cup', 'vanity-vase'}
HULL = {'desk-organizer', 'pen-cup', 'bench-cushion', 'soap-dispenser', 'toothbrush-cup', 'roman-blind', 'key-tray'}
K = lambda r: np.ones((r, r), np.uint8)  # noqa: E731


def load(name, sid, J=None):
    cp = os.path.join(W.SCR, 'fb148', name, 'cfg.json')
    raw = json.load(open(cp))
    if J is not None:
        raw['steps'][sid].setdefault('c148', {}).update(J)
        for k in [k for k, v in raw['steps'][sid]['c148'].items() if v is None]:
            raw['steps'][sid]['c148'].pop(k)
        json.dump(raw, open(cp, 'w'), indent=1, ensure_ascii=False)
    return W.load_cfg(cp)


def edit_full(c, sid):
    d = W.sdir(c, c['steps'][sid].get('edit_of', sid))
    x0, y0, x1, y1 = json.load(open(os.path.join(d, 'rec.json')))['crop_px']
    E = W.base_of(c, sid).copy()
    E[y0:y1, x0:x1] = cv2.imread(os.path.join(d, 'reg.png'))
    return E, (x0, y0, x1, y1)


def tone_back(E, U, cr, gain=None):
    """some returns come back hazy or shifted as a whole: a per channel gain and offset fitted on the px the edit did not touch"""
    x0, y0, x1, y1 = cr
    e = cv2.GaussianBlur(E[y0:y1, x0:x1].astype(np.float32), (0, 0), 3)[::4, ::4].reshape(-1, 3)
    u = cv2.GaussianBlur(U[y0:y1, x0:x1].astype(np.float32), (0, 0), 3)[::4, ::4].reshape(-1, 3)
    ok = np.ones(len(e), bool)
    fit = []
    for _ in range(8):
        fit = [np.polyfit(e[ok, k], u[ok, k], 1) for k in range(3)]
        r = np.abs(np.stack([e[:, k] * fit[k][0] + fit[k][1] - u[:, k] for k in range(3)], 1)).max(1)
        ok = r < max(4.0, np.percentile(r[ok], 85))
    if gain or ok.mean() < .12 or max(abs(f[0] - 1) for f in fit) < .03 and max(abs(np.polyval(f, 128) - 128) for f in fit) < 2 or not all(.7 < f[0] < 3.2 for f in fit):
        if not gain and np.abs(np.median(e, 0) - np.median(u, 0)).max() < 8:
            return E, None
        fit = []                                   # the whole return drifted: match the spread and the middle of the crop
        for k in range(3):
            a, b = np.percentile(e[:, k], [10, 90]), np.percentile(u[:, k], [10, 90])
            g_ = gain or float(np.clip((b[1] - b[0]) / max(a[1] - a[0], 1), .8, 1.8))
            fit.append(np.array([g_, float(np.median(u[:, k]) - g_ * np.median(e[:, k]))]))
    out = E.copy()
    q = E[y0:y1, x0:x1].astype(np.float32)
    out[y0:y1, x0:x1] = np.clip(np.stack([q[..., k] * fit[k][0] + fit[k][1] for k in range(3)], 2) + .5, 0, 255).astype(np.uint8)
    return out, [[round(float(v), 3) for v in f] for f in fit]


def flatten(E, M0, cr, Zp, T=6.0):
    """FB150: the return drifts in light by place, not only as a whole (a dark plaster wall, a new lamp): the slow difference to the picture that was sent,
    measured outside the product (Zp = where it may stand; inside it only px that agree), is taken off the return. The mask then sees the product, not the wall."""
    x0, y0, x1, y1 = cr
    k = 4
    q = lambda i: cv2.resize(cv2.GaussianBlur(i[y0:y1, x0:x1].astype(np.float32), (0, 0), 2), None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA)  # noqa: E731
    e, u = q(E), q(M0)
    z = cv2.resize(Zp[y0:y1, x0:x1].astype(np.uint8), (e.shape[1], e.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
    d = u - e
    big = np.abs(d - np.median(d[~z] if (~z).sum() > 200 else d.reshape(-1, 3), 0)).max(2)
    w = (~z & (big < 60)).astype(np.float32)
    f = np.zeros_like(d)
    for it in range(4):
        num, den = np.zeros_like(d), np.zeros(d.shape[:2], np.float32)
        for sg, g_ in ((9, 1.0), (28, .06), (90, .003), (260, .0002)):     # near px first, far ones only where nothing is near
            num += g_ * cv2.GaussianBlur(d * w[..., None], (0, 0), sg, borderType=cv2.BORDER_REPLICATE)
            den += g_ * cv2.GaussianBlur(w, (0, 0), sg, borderType=cv2.BORDER_REPLICATE)
        f = num / np.maximum(den, 1e-7)[..., None]
        r = np.abs(d - f).max(2)
        bad = cv2.dilate((r > T).astype(np.uint8), K(5)) > 0
        w = np.where(z, ~bad, r < 25).astype(np.float32)
    f = cv2.resize(f, (x1 - x0, y1 - y0), interpolation=cv2.INTER_CUBIC)
    out = E.copy()
    out[y0:y1, x0:x1] = np.clip(E[y0:y1, x0:x1] + f + .5, 0, 255).astype(np.uint8)
    return out, [round(float(np.percentile(np.abs(f), v)), 1) for v in (50, 95)]


def fill_holes(m):
    """wheel_fb128.fill_holes with a clear border: a mask that touches the frame corner no longer fills the whole frame"""
    f = np.pad((m > 0).astype(np.uint8), 1)
    inv = f.copy()
    cv2.floodFill(inv, np.zeros((f.shape[0] + 2, f.shape[1] + 2), np.uint8), (0, 0), 1)
    return (f | (1 - inv))[1:-1, 1:-1]


def boxmask(shape, boxes):
    m = np.zeros(shape, bool)
    for x0, y0, x1, y1 in boxes:
        m[max(int(y0), 0):int(y1), max(int(x0), 0):int(x1)] = True
    return m


def grab(E, seed, area):
    """GrabCut inside area: seed = surely the product, outside area = surely not"""
    ys, xs = np.nonzero(area)
    p = 40
    y0, y1, x0, x1 = max(ys.min() - p, 0), ys.max() + p, max(xs.min() - p, 0), xs.max() + p
    a, s = area[y0:y1, x0:x1], seed[y0:y1, x0:x1]
    gm = np.full(a.shape, cv2.GC_BGD, np.uint8)
    gm[a] = cv2.GC_PR_FGD
    gm[s] = cv2.GC_FGD
    cv2.grabCut(np.ascontiguousarray(E[y0:y1, x0:x1]), gm, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK)
    out = np.zeros(area.shape, bool)
    out[y0:y1, x0:x1] = (gm == cv2.GC_FGD) | (gm == cv2.GC_PR_FGD)
    return out


def cut(c, sid):
    st = c['steps'][sid]
    o = dict(t=6.0, t_hi=10.0, shade_ab=3.2, floor=0.30, influence=70, min_area=300, close=7)
    o.update(st.get('c148', {}))
    d = W.sdir(c, sid)
    H, Wd = c['canvas'][1], c['canvas'][0]
    E, cr = edit_full(c, sid)
    U = W.under_of(c, sid)
    tone_fit = None
    if o.get('tone_back', True):
        E, tone_fit = tone_back(E, W.base_of(c, sid), cr, o.get('gain'))
    e4 = o.get('margin', 4)
    inside = boxmask((H, Wd), [(cr[0] + e4 * (cr[0] > 0), cr[1] + e4 * (cr[1] > 0), cr[2] - e4 * (cr[2] < Wd), cr[3] - e4 * (cr[3] < H))])
    if o.get('box'):
        Z = boxmask((H, Wd), [o['box']])
    else:
        import fb148_run as F
        Z = boxmask((H, Wd), [F.auto_zone(W, c, sid)])
    Z &= inside
    up = W.upper_alpha(c, sid)
    if st['kind'] != 'default' and o.get('under_up', True):
        Z &= ~(cv2.erode((up > 0.98).astype(np.uint8), K(9)) > 0)
    MN = boxmask((H, Wd), o.get('minus', []))       # hand areas that stay the stack below (a bed rail, a footboard, a desk in front)
    for q in o.get('minus_poly', []):
        t_ = np.zeros((H, Wd), np.uint8)
        cv2.fillPoly(t_, [np.array(q, np.int32)], 1)
        MN |= t_ > 0
    Z &= ~MN
    M0 = U                     # what the product is told apart from: for a default, the very picture that was sent (the stack may have been re-cut since)
    cp_ = os.path.join(W.sdir(c, st.get('edit_of', sid)), 'crop.png')
    if st['kind'] == 'default' and os.path.exists(cp_):
        M0 = U.copy()
        M0[cr[1]:cr[3], cr[0]:cr[2]] = cv2.imread(cp_)
        if o.get('tone_back', True) and tone_fit:
            E = tone_back(edit_full(c, sid)[0], M0, cr, o.get('gain'))[0]
    if st['kind'] != 'default' and o.get('rest', True):      # QA 2026-12-25: an option is told apart from the whole room without its slot, else the
        M0 = W.all_defaults(c, {st['slot']: '__none__'})     # shadows and the edges of the neighbour layers in the edit are cut as if they were the product
        cp_ = os.path.join(W.sdir(c, st.get('edit_of', sid)), 'crop.png')
        d0_ = next((k for k in W.order(c) if c['steps'][k]['slot'] == st['slot'] and os.path.exists(os.path.join(W.sdir(c, k), 'layer.png'))), None)
        if os.path.exists(cp_) and d0_ and o.get('sent', True):     # away from the old product: the very picture that was sent (the neighbours may have been re-cut since)
            q_, qs_ = W.lay(c, d0_)
            old_ = cv2.dilate(((q_[..., 3] > 0) | (qs_ < 250)).astype(np.uint8), K(9)) > 0
            z_ = cv2.imread(cp_)
            r_ = M0[cr[1]:cr[3], cr[0]:cr[2]]
            if z_.shape == r_.shape:
                M0[cr[1]:cr[3], cr[0]:cr[2]] = np.where(old_[cr[1]:cr[3], cr[0]:cr[2], None], r_, z_)
    flat_, Ec_ = None, E
    rec_ = json.load(open(os.path.join(W.sdir(c, st.get('edit_of', sid)), 'rec.json')))
    if o.get('flat', bool(rec_.get('flat'))) and not o.get('lamp') and not o.get('glow'):
        E, flat_ = flatten(E, M0, cr, Z | (~inside), o.get('flat_t', 6.0))
        k_ = o.get('raw_mix', .75)      # an offset measured on a dark wall is too much for a light cloth: mostly the return's own colour
        Ec_ = np.clip(edit_full(c, sid)[0] * k_ + Ec_ * (1 - k_) + .5, 0, 255).astype(np.uint8)
    lE, lU = W.lab(cv2.GaussianBlur(E, (0, 0), 0.8)), W.lab(cv2.GaussianBlur(M0, (0, 0), 0.8))
    dE = np.linalg.norm(lE - lU, axis=2)
    dab = np.linalg.norm(lE[..., 1:] - lU[..., 1:], axis=2)
    dL = lE[..., 0] - lU[..., 0]
    if o.get('poly') and not o.get('grab'):
        m = np.zeros((H, Wd), np.uint8)
        for p in (o['poly'] if isinstance(o['poly'][0][0], list) else [o['poly']]):
            cv2.fillPoly(m, [np.array(p, np.int32)], 1)
        for ex, ey, rx, ry in o.get('ell', []):
            cv2.ellipse(m, (int(ex), int(ey)), (int(rx), int(ry)), 0, 0, 360, 1, -1)
        m &= (inside & ~MN).astype(np.uint8)
    else:
        shade = (dab < o['shade_ab']) & (dL < 0) & (lE[..., 0] > lU[..., 0] * o['floor'])
        hi, lo = (dE > o['t_hi']) & Z & ~shade, (dE > o['t']) & Z & ~shade
        n, lbl = cv2.connectedComponents(lo.astype(np.uint8), connectivity=8)
        keep = np.unique(lbl[hi])
        m = np.isin(lbl, keep[keep > 0]).astype(np.uint8)
        if o.get('grab') or o.get('lamp'):
            if o.get('poly'):
                a = np.zeros((H, Wd), np.uint8)
                cv2.fillPoly(a, [np.array(o['poly'], np.int32)], 1)
                area = cv2.dilate(a, K(25)) > 0
                seed = cv2.erode(a, K(25)) > 0
            else:
                area = Z
                seed = cv2.erode((m & Z).astype(np.uint8), K(int(o.get('seed', 21)))) > 0
                if o.get('seedbox'):
                    seed = boxmask((H, Wd), o['seedbox'])
            m = grab(E, seed, area).astype(np.uint8)
        elif o.get('object', st['slot'] in ED.STANDING) and m.any():
            # GrabCut may only take away px that are darker than the stack below with nearly its hue: the cast shadow
            m = fill_holes(cv2.morphologyEx(m, cv2.MORPH_CLOSE, K(o['close'])))
            n_, l_, t_, _ = cv2.connectedComponentsWithStats(m)
            r_ = max(3, int(0.10 * min(t_[1:, 2].max(), t_[1:, 3].max()))) | 1
            gc = grab(E, cv2.erode(m, K(r_)) > 0, (cv2.dilate(m, K(5)) > 0) & Z)
            m = (((m > 0) & ~(~gc & (dL < -1) & (dab < 9))) | (gc & (cv2.dilate(m, K(5)) > 0) & (dL > 0))).astype(np.uint8)
        if o.get('hull', st['slot'] in HULL) and m.any():      # one convex body: the parts whose colour is that of the surface behind come back
            m = cv2.morphologyEx(m, cv2.MORPH_OPEN, K(5))
            n_, l_, t_, _ = cv2.connectedComponentsWithStats(m)
            pts = np.argwhere(np.isin(l_, [q for q in range(1, n_) if t_[q, 4] >= max(o['min_area'], 0.05 * t_[1:, 4].max())]))[:, ::-1]
            m = np.zeros_like(m)
            cv2.fillPoly(m, [cv2.convexHull(pts.astype(np.int32))], 1)
            m &= Z.astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, K(o['close']))
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, K(o.get('open', 3)))
        m = fill_holes(m) if not o.get('holes') else m
    if o.get('add'):           # parts of the product whose colour is that of the layer below (a cream spread on a cream duvet): added by hand
        q_ = np.zeros((H, Wd), np.uint8)
        for p in o['add']:
            cv2.fillPoly(q_, [np.array(p, np.int32)], 1)
        m = (m | (q_ & (inside & ~MN).astype(np.uint8))).astype(np.uint8)
    n, lbl, stt, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    good = [i for i in range(1, n) if stt[i, cv2.CC_STAT_AREA] >= o['min_area']]
    if good and o.get('largest'):
        good = sorted(good, key=lambda i: -stt[i, cv2.CC_STAT_AREA])[:int(o['largest'])]
    kb_ = o.get('keep')
    if not kb_ and not o.get('poly') and not o.get('lamp'):     # only pieces that touch the product's own place: the card box, or the old product
        import fb148_run as F
        ab = F.auto_zone(W, c, sid, pad=False)
        g_ = 0.08 * max(ab[2] - ab[0], ab[3] - ab[1])
        kb_ = [[ab[0] - g_, ab[1] - g_, ab[2] + g_, ab[3] + g_]]
    if kb_:
        kb = boxmask((H, Wd), kb_)
        good = [i for i in good if (kb & (lbl == i)).any()]
    m = np.isin(lbl, good).astype(np.uint8)
    if o.get('unbake'):        # [ab, dL]: px that still are the neighbour of the sent picture, only shaded: never the product (a cream cushion on a brown spread)
        ab_, dl_ = o['unbake']
        sl_ = lambda im: W.lab(cv2.GaussianBlur(im, (0, 0), 2.0))  # noqa: E731
        q0, q1 = sl_(E), sl_(M0)
        nb = ((np.linalg.norm(q0[..., 1:] - q1[..., 1:], axis=2) < ab_) & (q0[..., 0] - q1[..., 0] < 4) & (q0[..., 0] - q1[..., 0] > -dl_) & (m > 0)).astype(np.uint8)
        nb = cv2.morphologyEx(cv2.morphologyEx(nb, cv2.MORPH_CLOSE, K(5)), cv2.MORPH_OPEN, K(5))
        n_, l_, t_, _ = cv2.connectedComponentsWithStats(nb)
        nb = np.isin(l_, [q for q in range(1, n_) if t_[q, 4] >= 120])
        m[cv2.dilate(nb.astype(np.uint8), K(5)) > 0] = 0
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, K(3))
    if o.get('no_green') is not None:      # a green neighbour under a warm cloth: its px at the rim are not the product
        gn_ = cv2.morphologyEx((W.lab(cv2.GaussianBlur(E, (0, 0), 1.0))[..., 1] < o['no_green']).astype(np.uint8), cv2.MORPH_OPEN, K(3))
        m[cv2.dilate(gn_, K(3)) > 0] = 0
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, K(5))
    if o.get('as_default') and st['kind'] != 'default':      # a cover or a pillow in the same place: the silhouette of the default (a hand-checked one) holds, where the edit has the piece too
        d0_ = next(k for k in W.order(c) if c['steps'][k]['slot'] == st['slot'])
        q_ = (W.lay(c, d0_)[0][..., 3] > 127).astype(np.uint8)
        g_ = int(o['as_default'])
        m = (q_ | (m & cv2.dilate(q_, K(2 * g_ + 1)))).astype(np.uint8) if g_ > 1 else q_
    if o.get('no_wall'):       # [b, x0, y0, x1, y1]: the cool wall that the shared silhouette takes in where this cloth lies a little lower: b under this in the box
        bv_, x0_, y0_, x1_, y1_ = o['no_wall']
        wl_ = (cv2.cvtColor(cv2.GaussianBlur(E, (0, 0), 1.0).astype(np.float32) / 255, cv2.COLOR_BGR2LAB)[..., 2] < bv_) & boxmask((H, Wd), [[x0_, y0_, x1_, y1_]])
        m[cv2.dilate(cv2.morphologyEx(wl_.astype(np.uint8), cv2.MORPH_OPEN, K(3)), K(3)) > 0] = 0
    if o.get('no_red') is not None:        # what is still the red neighbour of the edit at the rim
        rd_ = (W.lab(cv2.GaussianBlur(E, (0, 0), 1.0))[..., 1] > o['no_red']).astype(np.uint8)
        rd_[int(o.get('no_red_y', H)):] = 0
        m[cv2.dilate(cv2.morphologyEx(rd_, cv2.MORPH_OPEN, K(2)), K(3)) > 0] = 0
    # a silhouette without pixel stairs, one px wider than the diff, then a soft edge with the edit's own pixels
    sm = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), o.get('smooth', 2.0)) > 0.5).astype(np.uint8)
    if o.get('erode'):         # a piece that moves must not carry a rim of its old wall
        sm = cv2.erode(sm, K(2 * int(o['erode']) + 1))
    a = cv2.GaussianBlur((sm if o.get('erode') else cv2.dilate(sm, K(3))).astype(np.float32), (0, 0), 1.0)
    a[~inside] = 0
    if st['kind'] != 'default' and o.get('under_up', True):
        a = a * (1 - cv2.GaussianBlur(cv2.erode((up > 0.98).astype(np.uint8), K(7)).astype(np.float32), (0, 0), 1.2))     # under a layer above: a soft end inside it
    for sl_ in o.get('yield', []):       # a layer that lies on this one in the room but below it in the stack (pillows on a spread)
        for k in W.order(c):
            if c['steps'][k]['slot'] == sl_ and os.path.exists(os.path.join(W.sdir(c, k), 'layer.png')):
                y_ = W.lay(c, k)[0][..., 3]
                if o.get('yield_in'):        # it goes a little way under that layer, so no gap opens when another option lies there
                    y_ = cv2.erode(y_, K(2 * int(o['yield_in']) + 1))
                a = a * (1 - y_.astype(np.float32) / 255)
    a[a < 0.02] = 0
    # the shadow: darkening only, near the product
    Y = lambda im: cv2.GaussianBlur((0.299 * im[..., 2] + 0.587 * im[..., 1] + 0.114 * im[..., 0]).astype(np.float32), (0, 0), 1.2) + 1  # noqa: E731
    inf = o['influence']
    dist = cv2.distanceTransform(1 - sm, cv2.DIST_L2, 5)
    ratio = Y(E) / Y(M0)
    E = Ec_                    # the product keeps the colour of the return; the flattened picture was for the mask and the shadow
    far = (dist > inf) & (dist < 2 * inf) & inside       # the edit's own small exposure drift is not a shadow
    tone = float(np.clip(np.median(ratio[far]), 0.94, 1.06)) if far.sum() > 500 else 1.0
    ratio = np.clip(ratio / tone, 0.25, 1)
    s = 1 - (1 - ratio) * np.clip(1 - (dist - 0.5 * inf) / (0.5 * inf), 0, 1)
    s[~inside | (dist > inf)] = 1
    if MN.any():
        s[MN] = 1
        a = np.where(MN, 0, a)
    if o.get('shadow_box'):
        s[~boxmask((H, Wd), o['shadow_box'])] = 1
    if o.get('noshadow'):
        s[:] = 1
    if o.get('shadow_box'):
        s = np.where(a > 0.5, s, cv2.GaussianBlur(s.astype(np.float32), (0, 0), 3))
    s = 1 - np.maximum(0, (1 - s) - 0.012)
    s[sm > 0] = np.minimum(1, s[sm > 0])
    s[cv2.erode(sm, K(5)) > 0] = 1
    if st['kind'] != 'default' and o.get('rest', True) and o.get('unshade', True):      # the layers above lay their shadow on it again in the stack: taken out of the edit's px
        q, seen_ = np.ones((H, Wd), np.float32), False
        for k in W.order(c):
            if c['steps'][k]['slot'] == st['slot']:
                seen_ = True
            elif seen_ and os.path.exists(os.path.join(W.sdir(c, k), 'layer.png')):
                q *= W.lay(c, k)[1].astype(np.float32) / 255
        E = np.clip(E / np.clip(q, .45, 1)[..., None] + .5, 0, 255).astype(np.uint8)
    for t_ in o.get('paint', []):        # [poly, sample box]: a plain part hidden behind a neighbour in the edit, in the product's own colour
        q = np.zeros((H, Wd), np.uint8)
        cv2.fillPoly(q, [np.array(t_[0], np.int32)], 1)
        w_ = cv2.GaussianBlur(q.astype(np.float32), (0, 0), o.get('paint_blur', 1.2))[..., None]
        x0_, y0_, x1_, y1_ = t_[1]
        q = E[y0_:y1_, x0_:x1_]
        n_ = np.pad(np.zeros((1, 1, 3), np.float32), ((0, H - 1), (0, Wd - 1), (0, 0)))
        n_[:] = np.median(q.reshape(-1, 3), 0)
        n_ += np.random.default_rng(1).normal(0, 1.2, (H, Wd, 1))
        E = np.clip(E * (1 - w_) + n_ * w_ + .5, 0, 255).astype(np.uint8)
    if o.get('solid'):         # [poly, b_min]: the see-through gaps of a piece that is solid in the product: shaded wood, not the room behind
        q = np.zeros((H, Wd), np.uint8)
        cv2.fillPoly(q, [np.array(o['solid'][0], np.int32)], 1)
        b_ = cv2.cvtColor(cv2.GaussianBlur(E, (0, 0), .8).astype(np.float32) / 255, cv2.COLOR_BGR2LAB)[..., 2]
        gap = cv2.dilate(((b_ < o['solid'][1]) & (q > 0)).astype(np.uint8), K(3)) & q
        wd_ = ((q > 0) & (gap == 0)).astype(np.float32)
        fl = cv2.GaussianBlur(E.astype(np.float32) * wd_[..., None], (0, 0), 6) / np.maximum(cv2.GaussianBlur(wd_, (0, 0), 6), 1e-3)[..., None]
        w_ = cv2.GaussianBlur(gap.astype(np.float32), (0, 0), .7)[..., None]
        E = np.clip(E * (1 - w_) + fl * o['solid'][2] * w_ + .5, 0, 255).astype(np.uint8)
    for t_ in o.get('texture', []):      # [poly, dx, dy]: a smeared part takes the weave of a clean part of the same product, its own tone kept
        q = np.zeros((H, Wd), np.uint8)
        cv2.fillPoly(q, [np.array(t_[0], np.int32)], 1)
        w_ = cv2.GaussianBlur(q.astype(np.float32), (0, 0), 3)[..., None]
        src = np.roll(E, (-t_[2], -t_[1]), (0, 1)).astype(np.float32)
        lo_ = lambda i: cv2.GaussianBlur(i, (0, 0), 7)  # noqa: E731
        e_ = E.astype(np.float32)
        E = np.clip(e_ * (1 - w_) + (lo_(e_) + src - lo_(src)) * w_ + .5, 0, 255).astype(np.uint8)
    for t_ in o.get('from_default', []):     # [poly, ...]: where a neighbour stood before the product in the edit: the default's own clean px, in this option's colour
        d0_ = next(k for k in W.order(c) if c['steps'][k]['slot'] == st['slot'])
        q = np.zeros((H, Wd), np.uint8)
        cv2.fillPoly(q, [np.array(t_, np.int32)], 1)
        DL = W.lay(c, d0_)[0]
        ok_ = (DL[..., 3] > 240) & (q == 0) & (a > .9)
        r_ = np.median(E[ok_], 0) / np.maximum(np.median(DL[ok_][:, :3], 0), 1)
        w_ = (cv2.GaussianBlur(q.astype(np.float32), (0, 0), 2) * (DL[..., 3] > 200))[..., None]
        E = np.clip(E * (1 - w_) + DL[..., :3].astype(np.float32) * r_ * w_ + .5, 0, 255).astype(np.uint8)
    for t_ in o.get('drape', []):            # [poly, dx, dy]: cloth hidden by a neighbour in the edit: the light and folds of the default layer (low tone), this cloth's own weave (from dx, dy) and its own colour
        d0_ = next(k for k in W.order(c) if c['steps'][k]['slot'] == st['slot'])
        q = np.zeros((H, Wd), np.uint8)
        cv2.fillPoly(q, [np.array(t_[0], np.int32)], 1)
        DL = W.lay(c, d0_)[0].astype(np.float32)
        da_ = cv2.erode((DL[..., 3] > 200).astype(np.uint8), K(15)).astype(np.float32)[..., None]        # without the dark rim px of the default's edge
        lf_ = cv2.GaussianBlur(DL[..., :3] * da_, (0, 0), 9) / np.maximum(cv2.GaussianBlur(da_, (0, 0), 9), 1e-3)[..., None]
        near = (cv2.dilate(q, K(121)) > 0) & (cv2.dilate(q, K(25)) == 0) & (da_[..., 0] > 0) & (a > .95)
        r_ = np.median(E[near], 0) / np.maximum(np.median(lf_[near], 0), 1)
        src = np.roll(E, (-t_[2], -t_[1]), (0, 1)).astype(np.float32)
        hf_ = np.clip(src - cv2.GaussianBlur(src, (0, 0), 7), -14, 14) * (cv2.GaussianBlur(np.roll(a, (-t_[2], -t_[1]), (0, 1)).astype(np.float32), (0, 0), 9) > .9)[..., None]
        w_ = cv2.GaussianBlur(q.astype(np.float32), (0, 0), 5)[..., None]
        E = np.clip(E * (1 - w_) + (lf_ * r_ + hf_) * w_ + .5, 0, 255).astype(np.uint8)
    for t_ in o.get('relabel', []):        # [poly, dx, dy]: a label the still carried: the clean weave beside it, light matched
        q = np.zeros((H, Wd), np.uint8)
        cv2.fillPoly(q, [np.array(t_[0], np.int32)], 1)
        ring = (cv2.dilate(q, K(13)) > 0) & (q == 0)
        src = np.roll(E, (-t_[2], -t_[1]), (0, 1)).astype(np.float32)
        if len(t_) < 4:            # a 4th value: the source is the very same cloth in the same light, no matching to a rim that is another product
            src = src * (np.median(E[ring], 0) / np.maximum(np.median(src[ring], 0), 1))
        w_ = cv2.GaussianBlur(q.astype(np.float32), (0, 0), 1.5)[..., None]
        E = np.clip(E * (1 - w_) + src * w_ + .5, 0, 255).astype(np.uint8)
    if o.get('heal'):          # a piece of the room in front of the product (a chair knob) that a move would carry along: filled from the product
        hm = np.zeros((H, Wd), np.uint8)
        for q in o['heal']:
            cv2.fillPoly(hm, [np.array(q, np.int32)], 1)
        E = cv2.inpaint(E, hm, 5, cv2.INPAINT_TELEA)
    for lx0, ly0, lx1, ly1 in o.get('level', []):    # a tone box the edit carried from an older layer behind a sheer textile: its low tone follows the bands round it
        q = E[ly0 - 30:ly1 + 30, lx0 - 30:lx1 + 30].astype(np.float32)
        h_, w2 = q.shape[:2]
        lo = cv2.GaussianBlur(q, (0, 0), sigmaX=1.0, sigmaY=9)
        ty = np.linspace(0, 1, h_, dtype=np.float32)[:, None, None]
        want = q[4:22].mean(0, keepdims=True) * (1 - ty) + q[-22:-4].mean(0, keepdims=True) * ty
        wm = np.zeros((h_, w2), np.float32)
        wm[24:-24, 24:-24] = 1
        wm = cv2.GaussianBlur(wm, (0, 0), 5)[..., None]
        E = E.copy()
        E[ly0 - 30:ly1 + 30, lx0 - 30:lx1 + 30] = np.clip(q + (want - lo) * wm + .5, 0, 255).astype(np.uint8)
    if o.get('tint'):          # [da, db, y0, y1]: a part of the product the edit left grey takes the product's hue back, ramped from y0 to y1
        da_, db_, ya, yb_ = o['tint']
        q = cv2.cvtColor(E.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
        w_ = np.clip((np.arange(H, dtype=np.float32) - ya) / max(yb_ - ya, 1), 0, 1)[:, None] * (a > 0.3)
        w_ *= np.clip((14 - np.hypot(q[..., 1], q[..., 2]) + 8) / 8, 0, 1)          # only where the hue is missing
        q[..., 1] += da_ * w_
        q[..., 2] += db_ * w_
        E = np.clip(cv2.cvtColor(q, cv2.COLOR_LAB2BGR) * 255 + 0.5, 0, 255).astype(np.uint8)
    if o.get('lab'):           # {'dL':, 'kab':}: the layer's own colour nearer to the SKU; the folds and the light stay
        q = cv2.cvtColor(E.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
        q[..., 0] = np.clip(q[..., 0] + o['lab'].get('dL', 0), 0, 99)
        q[..., 1] = q[..., 1] * o['lab'].get('kab', 1) + o['lab'].get('da', 0)
        q[..., 2] = q[..., 2] * o['lab'].get('kab', 1) + o['lab'].get('db', 0)
        E = np.clip(cv2.cvtColor(q, cv2.COLOR_LAB2BGR) * 255 + 0.5, 0, 255).astype(np.uint8)
    for t_ in o.get('dark', []):         # [poly, L0, k, skip L]: a matt black metal the model drew as chrome: its L goes to L0 + k * (L - 50), no hue; px lighter than skip with no metal round them stay
        q_ = np.zeros((H, Wd), np.uint8)
        cv2.fillPoly(q_, [np.array(t_[0], np.int32)], 1)
        w_ = cv2.GaussianBlur(q_.astype(np.float32), (0, 0), .8)
        q = cv2.cvtColor(E.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
        q[..., 0] = q[..., 0] * (1 - w_) + np.clip(t_[1] + t_[2] * (q[..., 0] - 50), 4, 60) * w_
        q[..., 1:] *= (1 - .85 * w_)[..., None]
        E = np.clip(cv2.cvtColor(q, cv2.COLOR_LAB2BGR) * 255 + 0.5, 0, 255).astype(np.uint8)
    for t_ in o.get('lab_poly', []):     # [poly, dL, k_chroma, da, db]: a part (a metal arm, a foot) nearer to the SKU colour
        q_ = np.zeros((H, Wd), np.uint8)
        cv2.fillPoly(q_, [np.array(t_[0], np.int32)], 1)
        w_ = cv2.GaussianBlur(q_.astype(np.float32), (0, 0), 1.0)
        q = cv2.cvtColor(E.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
        q[..., 0] = np.clip(q[..., 0] + t_[1] * w_, 0, 99)
        for k, d_ in ((1, t_[3]), (2, t_[4])):
            q[..., k] += (q[..., k] * (t_[2] - 1) + d_) * w_
        E = np.clip(cv2.cvtColor(q, cv2.COLOR_LAB2BGR) * 255 + 0.5, 0, 255).astype(np.uint8)
    if o.get('cord'):          # [x, y_bottom, y_top, sample_y]: the cord goes on up to the ceiling line or the frame edge, above the crop
        cx, yb, yt, ys_ = [int(v) for v in o['cord']]
        rw = np.nonzero(a[ys_, cx - 14:cx + 15] > 0.05)[0] + cx - 14
        E = E.copy()
        for yy in range(yt, yb):
            E[yy, rw] = E[ys_, rw]
            a[yy, rw] = a[ys_, rw]
    L = np.dstack([E, (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)])
    L[L[..., 3] == 0] = 0
    S = (s * 255 + 0.5).astype(np.uint8)
    for x0_, x1_, y0_, y1_ in o.get('rod', []):      # a straight leg where something was taken off it: the profile above runs into the profile below, colour and rim
        pm_ = L[:, x0_:x1_].astype(np.float32)
        pm_[..., :3] *= pm_[..., 3:] / 255
        up_, dn_ = pm_[y0_ - 8:y0_].mean(0), pm_[y1_:y1_ + 8].mean(0)
        k_ = min(24, y1_ - y0_ + 8)
        gr_ = pm_[y0_ - k_:y0_, :, :3] - cv2.GaussianBlur(pm_[y0_ - k_:y0_, :, :3], (1, 19), 0, sigmaY=3)      # the wood grain only
        for yy in range(y0_, y1_):
            t_ = (yy - y0_ + 1) / (y1_ - y0_ + 1)
            r_ = up_ * (1 - t_) + dn_ * t_
            q = (yy - y0_) % (2 * k_)
            rgb_ = r_[:, :3] / np.maximum(r_[:, 3:], 1) * 255 + gr_[k_ - 1 - q if q < k_ else q - k_] * (r_[:, 3:] > 250)
            L[yy, x0_:x1_, :3] = np.clip(rgb_ + .5, 0, 255)
            L[yy, x0_:x1_, 3] = np.clip(r_[:, 3] + .5, 0, 255)
        L[L[..., 3] == 0] = 0
    if o.get('clone'):         # [x0, y0, x1, y1, dx, dy, x_max]: the part the crop edge cut off, from the twin piece beside it, below what is there
        bx0, by0, bx1, by1, dx_, dy_, xm = o['clone']
        q = np.where(boxmask((H, Wd), [[bx0, by0, bx1, by1]])[..., None], L, 0)
        q = np.roll(q, (dy_, dx_), (0, 1))
        q[:, xm:] = 0
        q[:, xm - 1:] = 0
        put = q[..., 3] > L[..., 3]
        L = np.where(put[..., None], q, L)
        S = np.where(cv2.dilate(put.astype(np.uint8), K(5)) > 0, np.maximum(S, 235), S).astype(np.uint8)
    if o.get('squash'):        # {top, bot: [[x, y], ..], k}: a cushion drawn thicker than its card: the front face loses height, the top comes down with it
        q = o['squash']
        xs_ = np.arange(Wd, dtype=np.float32)
        yt_, yb_ = [np.interp(xs_, *np.float32(q[k]).T).astype(np.float32)[None] for k in ('top', 'bot')]
        yy = np.repeat(np.arange(H, dtype=np.float32)[:, None], Wd, 1)
        k_ = q['k']
        nt = yb_ - (yb_ - yt_) * k_
        my_ = np.where(yy >= yb_, yy, np.where(yy >= nt, yb_ - (yb_ - yy) / k_, yy - (nt - yt_)))
        f = L.astype(np.float32)
        f[..., :3] *= f[..., 3:] / 255
        f = cv2.remap(f, np.repeat(xs_[None], H, 0), my_.astype(np.float32), cv2.INTER_LINEAR)
        L = np.dstack([np.clip(f[..., :3] / np.maximum(f[..., 3:], 1) * 255 + .5, 0, 255), f[..., 3:] + .5]).astype(np.uint8)
        L[L[..., 3] == 0] = 0
    if o.get('scale_each'):     # a set of small pieces drawn too large: every piece shrinks about its own middle, its shadow with it
        n3, l3 = cv2.connectedComponents((L[..., 3] > 60).astype(np.uint8))
        Ln, Sn = np.zeros_like(L), np.full_like(S, 255)
        parts_ = []
        ks_ = o['scale_each'] if isinstance(o['scale_each'], list) else None        # one factor, or one per piece from left to right
        order_ = sorted([q for q in range(1, n3) if (l3 == q).sum() >= o['min_area']], key=lambda q: np.nonzero(l3 == q)[1].min())
        dd_ = np.stack([cv2.distanceTransform((l3 != q).astype(np.uint8), cv2.DIST_L2, 5) for q in order_])       # every shadow px belongs to its nearest piece only
        own_ = np.array(order_)[dd_.argmin(0)]
        for q3 in range(1, n3):
            pc = (cv2.dilate((l3 == q3).astype(np.uint8), K(5)) > 0)
            if (l3 == q3).sum() < o['min_area']:
                continue
            ys, xs = np.nonzero(l3 == q3)
            near = boxmask((H, Wd), [[xs.min() - 34, ys.min() - 12, xs.max() + 34, ys.max() + 40]]) & (own_ == q3)
            kk = float(ks_[order_.index(q3)] if ks_ else o['scale_each'])
            cx_, cy_ = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
            Mq = np.float32([[kk, 0, cx_ * (1 - kk)], [0, kk, cy_ * (1 - kk)]])
            parts_.append((cx_, Mq))
            pm = np.where(pc[..., None], L, 0).astype(np.float32)
            pm[..., :3] *= pm[..., 3:] / 255
            pm = cv2.warpAffine(cv2.GaussianBlur(pm, (0, 0), .4 / kk), Mq, (Wd, H), flags=cv2.INTER_AREA)
            al = np.clip(pm[..., 3:], 0, 255)
            pl = np.dstack([np.clip(pm[..., :3] / np.maximum(al, 1) * 255 + .5, 0, 255), al + .5]).astype(np.uint8)
            Ln = np.where((al > 0.5), pl, Ln)
            Sn = np.minimum(Sn, cv2.warpAffine(np.where(near, S, 255).astype(np.uint8), Mq, (Wd, H), flags=cv2.INTER_AREA, borderValue=255))
        L, S = Ln, Sn
        L[L[..., 3] == 0] = 0
        sm = (L[..., 3] > 127).astype(np.uint8)
        a = L[..., 3].astype(np.float32) / 255
        dist = cv2.distanceTransform(1 - sm, cv2.DIST_L2, 5)
    if st['kind'] == 'default' and st['slot'] in SMALL and st.get('box') and 'scale' not in o and (L[..., 3] > 127).any():
        ys = np.nonzero(L[..., 3] > 127)[0]            # a small thing on a desk drawn larger than its card: brought to the card height
        r_ = (ys.max() - ys.min()) / (st['box'][3] - st['box'][1])
        if r_ > 1.15:
            o['scale'] = round(1.05 / r_, 3)
    if o.get('scale') or o.get('move'):      # the card size (room-wheel 4: only to shrink), about the middle of the base; the shadow with it
        k_ = float(o.get('scale', 1))
        ys, xs = np.nonzero(L[..., 3] > 127)
        px, py = o.get('anchor', [(xs.min() + xs.max()) / 2, ys.max()])
        mx, my = o.get('move', [0, 0])
        M_ = np.float32([[k_, 0, px * (1 - k_) + mx], [0, k_, py * (1 - k_) + my]])
        pm = L.astype(np.float32)
        pm[..., :3] *= pm[..., 3:] / 255
        pm = cv2.warpAffine(pm, M_, (Wd, H), flags=cv2.INTER_AREA if k_ < 1 else cv2.INTER_CUBIC)
        al = np.clip(pm[..., 3:], 0, 255)
        L = np.dstack([np.clip(pm[..., :3] / np.maximum(al, 1) * 255 + .5, 0, 255), al + .5]).astype(np.uint8)
        L[L[..., 3] == 0] = 0
        S = np.clip(cv2.warpAffine(S, M_, (Wd, H), flags=cv2.INTER_LINEAR, borderValue=255), 0, 255).astype(np.uint8)
        sm = (L[..., 3] > 127).astype(np.uint8)
        a = L[..., 3].astype(np.float32) / 255
        dist = cv2.distanceTransform(1 - sm, cv2.DIST_L2, 5)
    warp_ = M_ if o.get('scale') or o.get('move') else None
    if o.get('pieces'):        # dict(k, polys, shadow=[dx, dy, blur, strength]): a set of small pieces, each shrunk about its own middle; its drop shadow in code
        P_, N_, sh_ = o['pieces'], np.zeros_like(L, np.float32), np.zeros((H, Wd), np.float32)
        big = E.astype(np.float32)
        for pl in P_['polys']:
            q_ = np.zeros((H, Wd), np.float32)
            cv2.fillPoly(q_, [np.array(pl, np.int32)], 1)
            if P_.get('round'):
                q_ = (cv2.GaussianBlur(q_, (0, 0), P_['round']) > .45).astype(np.float32)
            ax, ay = (np.array(pl, np.float32).min(0) + np.array(pl, np.float32).max(0)) / 2
            sx_, sy_ = ax, ay
            if P_.get('same'):     # one piece hides part of the next in the edit: the first, whole one stands for all
                q_ = q0_ = q_ if pl is P_['polys'][0] else q0_
                sx_, sy_ = (np.array(P_['polys'][0], np.float32).min(0) + np.array(P_['polys'][0], np.float32).max(0)) / 2
            A_ = np.float32([[P_['k'], 0, ax - P_['k'] * sx_], [0, P_['k'], ay - P_['k'] * sy_]])
            a_ = cv2.warpAffine(cv2.GaussianBlur(cv2.erode(q_, K(3)), (0, 0), .8), A_, (Wd, H), flags=cv2.INTER_AREA)
            c_ = cv2.warpAffine(cv2.GaussianBlur(big, (0, 0), .5), A_, (Wd, H), flags=cv2.INTER_LINEAR)
            N_ = np.where(a_[..., None] > 0, np.dstack([c_, a_ * 255]), N_)
            sh_ = np.maximum(sh_, a_)
        L = np.clip(N_ + .5, 0, 255).astype(np.uint8)
        L[L[..., 3] == 0] = 0
        dx_, dy_, bl_, st_ = P_['shadow']
        sh_ = cv2.GaussianBlur(cv2.warpAffine(sh_, np.float32([[1, 0, dx_], [0, 1, dy_]]), (Wd, H)), (0, 0), bl_)
        S = np.clip(255 * (1 - st_ * sh_) + .5, 0, 255).astype(np.uint8)
    if o.get('shadow_fade'):   # [y0, y1]: the edit's shadow runs out softly before the crop edge
        ya_, yb_ = o['shadow_fade']
        S = (255 - (255.0 - S) * np.clip((yb_ - np.arange(H)) / (yb_ - ya_), 0, 1)[:, None] + .5).astype(np.uint8)
    if o.get('feet'):          # [[x, y, rx, k], ...]: a piece on legs: a soft contact under each foot, none between them
        for fx, fy, rx_, k_ in o['feet']:
            q_ = np.zeros((H, Wd), np.float32)
            cv2.ellipse(q_, (int(fx), int(fy)), (int(rx_), max(2, int(rx_ * .35))), 0, 0, 360, 1, -1)
            S = np.clip(S * (1 - k_ * cv2.GaussianBlur(q_, (0, 0), max(1.2, rx_ * .22))) + .5, 0, 255).astype(np.uint8)
    elif o.get('contact'):       # the edit's own contact shadow is too faint: one that follows the base, in code
        S = ED.contact_shadow(L, S, **(o['contact'] if isinstance(o['contact'], dict) else {}))
    elif st['slot'] in ED.STANDING and (L[..., 3] > 127).any() and not ED.contact(L, S)['ok']:     # too faint in the edit: a mild one
        S = ED.contact_shadow(L, S, .32, .14)
    lp = os.path.join(d, 'light.png')
    if os.path.exists(lp):
        os.remove(lp)
    if o.get('lamp') or o.get('glow'):
        out = 1 - (255.0 - E.astype(np.float32)) / np.maximum(255.0 - M0.astype(np.float32), 6)
        if o.get('scale_each'):
            parts_.sort(key=lambda t: t[0])
            cut_ = [0] + [int((parts_[q][0] + parts_[q + 1][0]) / 2) for q in range(len(parts_) - 1)] + [Wd]
            out = np.max([cv2.warpAffine(np.where((np.arange(Wd) >= cut_[q]) & (np.arange(Wd) < cut_[q + 1]), out.transpose(2, 0, 1), 0).transpose(1, 2, 0).astype(np.float32), parts_[q][1], (Wd, H)) for q in range(len(parts_))], 0)
        if warp_ is not None:
            out = cv2.warpAffine(out, warp_, (Wd, H), flags=cv2.INTER_LINEAR)
        free = (cv2.dilate(sm, K(7)) == 0) & inside
        w = free.astype(np.float32)
        sg = o.get('light_blur', 10)
        g = cv2.GaussianBlur(np.clip(out, 0, .9) * w[..., None], (0, 0), sg) / np.maximum(cv2.GaussianBlur(w, (0, 0), sg), 1e-3)[..., None]
        ys, xs = np.nonzero(sm)
        R = o.get('light_r', 2.2) * max(xs.max() - xs.min(), ys.max() - ys.min())
        ram = np.clip(1 - dist / R, 0, 1) ** 1.2
        ed = cv2.distanceTransform(np.pad(inside.astype(np.uint8), 1)[1:-1, 1:-1], cv2.DIST_L2, 5) if not inside.all() else np.full((H, Wd), 1e3, np.float32)
        g = np.clip(g - 0.012, 0, 0.6) * (ram * np.clip(ed / 80, 0, 1))[..., None]
        # one warm light, no colour noise: the luma of the glow in the lamp colour
        lum = g @ np.array([0.114, 0.587, 0.299], np.float32)
        col = np.array(o.get('light_bgr', [0.62, 0.88, 1.08]), np.float32)
        g = np.clip(lum[..., None] * col * o.get('light_gain', 1.0), 0, 0.6)
        cv2.imwrite(lp, (g * 255 + 0.5).astype(np.uint8))
        if o.get('halo'):      # [[x, y, rx, ry, k], ...]: the glow of the edit came with a border; a soft one in code, in the same warm colour
            yy_, xx_ = np.mgrid[0:H, 0:Wd].astype(np.float32)
            g = sum(np.exp(-(((xx_ - x_) / rx_) ** 2 + ((yy_ - y_) / ry_) ** 2))[..., None] * col * k_ for x_, y_, rx_, ry_, k_ in o['halo'])
            cv2.imwrite(lp, (np.clip(np.where(g < .004, 0, g), 0, .6) * 255 + 0.5).astype(np.uint8))
        S = np.where(boxmask((H, Wd), [o['shadow_box']]) if o.get('shadow_box') and not isinstance(o['shadow_box'][0], list) else True, S, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(d, 'layer.png'), L)
    cv2.imwrite(os.path.join(d, 'shadow.png'), S)
    for stale in ('layer.cut.png', 'shadow.cut.png', 'finish.json'):
        if os.path.exists(os.path.join(d, stale)):
            os.remove(os.path.join(d, stale))
    C = W.compose(U, [(L, S)])
    zz = (dist < inf) & Z
    ys, xs = np.nonzero(a > 0.5)
    bb = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None
    diff = np.abs(C.astype(int) - E.astype(int)).max(2)
    zb = [int(v) for v in (np.nonzero(Z)[1].min(), np.nonzero(Z)[0].min(), np.nonzero(Z)[1].max(), np.nonzero(Z)[0].max())]
    clip = [n for n, v in zip('ltrb', (bb[0] - zb[0] < 3 and bb[0] > 4, bb[1] - zb[1] < 3 and bb[1] > 4, zb[2] - bb[2] < 3 and bb[2] < Wd - 5, zb[3] - bb[3] < 3 and bb[3] < H - 5)) if v] if bb else ['empty']
    r = dict(alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int((S < 255).sum()), bbox_px=bb, shadow_min=round(float(s.min()), 3),
             opts=st.get('c148', {}), scale=o.get('scale'), recon_vs_edit_pct_gt8_in_zone=round(float((diff[zz] > 8).mean() * 100), 2) if zz.any() else None, clipped=clip, by='fb148_cut.py', tone_back=tone_fit, flat=flat_, edge_gates=ED.gates(st['slot'], L, S))
    json.dump(r, open(os.path.join(d, 'cut.json'), 'w'), indent=1)
    print(sid, 'cut', bb, 'recon', r['recon_vs_edit_pct_gt8_in_zone'], 'CLIPPED ' + ''.join(clip) if clip else '', 'EDGE', r['edge_gates'], flush=True)
    return r


if __name__ == '__main__':
    J_ = json.loads(sys.argv[3]) if len(sys.argv) > 3 else None
    cut(load(sys.argv[1], sys.argv[2], J_), sys.argv[2])
