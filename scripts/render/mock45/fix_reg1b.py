"""fix_reg1b.py (REG1FIX second tries, $0, code only): the four $0 next steps of status/qa/reg1fix-qa.json (binding) for
the items that FAILed there. Every fix starts from the PUBLISHED file (never from the failed reg1fix copy) and is written
as a NEW copy under $HD_SCRATCH/reg1fix2/<repo path>; the published files and the manifests are never written. Nothing is
published: the copies wait for QA. The log ($HD_SCRATCH/reg1fix2/fixes.json) states what was measured on the written files.

  bench-pad   MC kitchen D1 + D2 default and the D1 options 3-light-grey, 2-beige (QA item 1): only the pad's own pixels are
              recoloured (its silhouette: pixels >= 4 dE76 off the plate, opened, closed, holes filled); the plate-copy cover (the
              exact copies, dE76 < 1.5, and the dE76 < 4 pixels joined to them) is left as published;
              L* is lifted with a soft knee (linear up to the knee, then a tanh roll-off below L* 90: no pixel newly clipped), the lift faded on the half-transparent rim; the two options rebuilt from that default
              with the same FB82 factors, each keeping its own plate-copy pixels
  throw       M0-MC waffle throw (sofa-cover, QA item 3): the whole old-bowl footprint (the low-texture blob, its convex
              hull, both ends, down to the layer's lower edge) refilled from the throw's own waffle a whole number of periods
              to the left (a period up where the source leaves the layer), tone matched, feathered
  floor-lamp  M0-MC floor lamp (QA item 4): alpha cut tight to the shade, stem and base (dE76 against the frame without the
              lamp, cleaned, holes filled, 1 px grow, ~2.5 px feather, rim colour decontaminated); the box shows the plate's
              plain wall (the plate here is the empty room: no old lamp under it); the half-transparent stripe y 1345-1349
              is closed only on the lamp's own neck (mask and colour from rows 1344 and 1350), the floor round it is the plate
  armchair    M0-MC fixed-furniture (QA item 5): the boards model (fix_reg1.do_armchair) run again over the block at
              x 2205-2240 down through y 998, the straight top at y 998 removed (the layer's flat cover band above the
              armchair back cut to the armchair, the boards shown/rebuilt there), the sage hue matched to the boards beside
              it, and the dark notch at x ~2410 closed

usage: HD_SCRATCH=... python3 scripts/render/mock45/fix_reg1b.py [item ...]
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import edgefix as E  # noqa: E402
import fix_reg1 as F  # noqa: E402
import tourstack as T  # noqa: E402

REPO = T.REPO
SCR = os.environ.get('HD_SCRATCH') or sys.exit('HD_SCRATCH not set')
OUT = os.path.join(SCR, 'reg1fix2')
LOGP = os.path.join(OUT, 'fixes.json')
QA = 'status/qa/reg1fix-qa.json'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
log = json.load(open(LOGP)) if os.path.exists(LOGP) else dict(id='reg1fix2-code-fixes-2026-12-23', spend_usd=0, published=False, qa=QA, items={})
lab, bgr, rel, MC = F.lab, F.bgr, F.rel, F.MC


def write(p, im):
    dst = os.path.join(OUT, rel(p))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    cv2.imwrite(dst, im)
    return dst


def item(name, d):
    log['items'][name] = d
    print(name, json.dumps(d, ensure_ascii=False)[:700])


def clip_px(im, m):
    return int((im[..., :3][m] >= 254).any(1).sum())


# ------------------------------------------------------------------ 1 bench pad
def knee(Lin, k, knee_L, top):
    y = Lin * k
    hi = y > knee_L
    y[hi] = knee_L + (top - knee_L) * np.tanh((y[hi] - knee_L) / (top - knee_L))
    return y


def pad_recolour(L, plate, target, cast, mean_L, own_w, lift_w, top=90.0):
    """L*: soft-knee lift so the mean over the solid own pixels is mean_L; a*, b* to the target at that L under the cast"""
    x = lab(L[..., :3])
    solid = (L[..., 3] >= 250) & (own_w > 0.99)
    Ls = x[..., 0]
    knee_L = float(np.percentile(Ls[solid], 75))
    lo, hi = 0.5, 2.0
    for _ in range(40):
        k = (lo + hi) / 2
        kl = min(knee_L * k, top - 8)
        if knee(Ls[solid].copy(), k, kl, top).mean() < mean_L:
            lo = k
        else:
            hi = k
    kl = min(knee_L * k, top - 8)
    nL = knee(Ls.copy(), k, kl, top)
    nL = Ls + (nL - Ls) * lift_w                      # the lift faded on the rim
    kk = mean_L / target[0]
    ta, tb = cast[0] + target[1] * kk, cast[1] + target[2] * kk
    ma, mb = float(np.mean(x[solid][:, 1])), float(np.mean(x[solid][:, 2]))
    y = np.dstack([nL, x[..., 1] - ma + ta, x[..., 2] - mb + tb])
    was = (L[..., :3] >= 254).any(2)
    for _ in range(12):                                # no pixel newly clipped: step L* down where a channel would clip
        nb = bgr(y)
        hit = (nb >= 254).any(2) & ~was & (own_w > 0)
        if not hit.any():
            break
        y[..., 0] = np.where(hit, y[..., 0] - 1.0, y[..., 0])
    new = bgr(y).astype(np.float64)
    w = own_w[..., None]
    out = L.copy()
    out[..., :3] = np.clip(new * w + L[..., :3] * (1 - w) + .5, 0, 255).astype(np.uint8)
    return out, dict(L_gain=round(k, 3), knee_L=round(kl, 1), top_L=top, target_ab=[round(ta, 1), round(tb, 1)])


def own_weight(L, plate):
    """the pad's own pixels: everything in the layer but the plate-copy cover. The cover = the exact copies (dE76 < 1.5 to
    the plate) and every dE76 < 4 pixel joined to them (geodesic, 4 steps), closed 7 into whole regions (no speckle), parts < 40 px dropped, ~2 px soft seam; it is
    left as published. Pad pixels that only happen to match the pale cabinets (dE76 < 4 but not joined to a copy: the lit
    far end) are pad and are recoloured: leaving them made new grey boxes there (measured, x1)"""
    d = np.linalg.norm(lab(L[..., :3]) - lab(plate), axis=2)
    al = L[..., 3] > 0
    cover = ((d < 1.5) & al).astype(np.uint8)
    near = ((d < 4.0) & al).astype(np.uint8)
    for _ in range(4):
        cover = cv2.dilate(cover, np.ones((3, 3), np.uint8)) & near
    cover = cv2.morphologyEx(cover, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))   # one region, no speckle
    n, lb_, st, _ = cv2.connectedComponentsWithStats(cover)
    cover = np.isin(lb_, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 40]) & al
    own = al & ~cover
    w = cv2.GaussianBlur(own.astype(np.float32), (0, 0), 1.2)
    w = np.where(own, np.maximum(w, 0.5), 0.0)
    return w, d


def rim_weight(L):
    a = L[..., 3].astype(np.float32)
    din = cv2.distanceTransform((a >= 128).astype(np.uint8), cv2.DIST_L2, 5)
    return np.clip((din - 1.0) / 3.0, 0, 1) * np.clip((a - 128) / 122, 0, 1)


def do_bench_pad():
    s1 = T.Stack('dining.modern-country.json')
    da, db, wb = F.wb_cast(s1)
    off = F.hex_lab('#EEE9DF')
    res = dict(white_balance=dict(wb, cast_ab=[round(da, 2), round(db, 2)]))
    new_d1 = old_d1 = None
    for fr, cfg in (('D1', 'dining.modern-country.json'), ('D2', 'dining-d2.modern-country.json')):
        s = T.Stack(cfg)
        p = f'{F.DMC}/{fr}/layers/bench-pad/{F.BP}.png'
        L = F.rd(p)
        ow, d = own_weight(L, s.plate)
        lw = rim_weight(L)
        solid = (L[..., 3] >= 250) & (ow > 0.99)
        mean_L = wb['light_factor'] * off[0]              # the off-white at the frame's light (the curtains' factor), as REG1FIX
        out, m = pad_recolour(L, s.plate, off, (da, db), mean_L, ow, lw)
        dst = write(p, out)
        al = L[..., 3] > 0
        cover = al & (ow == 0) & (d < 4)
        res[fr] = dict(file=p, out=dst, sha256=sha(dst), **m, mean_L_target=round(mean_L, 1),
                       before_lab=[round(float(v), 1) for v in lab(L[..., :3])[solid].mean(0)],
                       after_lab=[round(float(v), 1) for v in lab(out[..., :3])[solid].mean(0)],
                       plate_copy_px_left=int(cover.sum()), plate_copy_px_changed=int((np.abs(out[..., :3].astype(int) - L[..., :3]).max(2)[cover] > 0).sum()),
                       dE_lt4_px=int((al & (d < 4)).sum()), dE_lt4_px_left=int((al & (d < 4) & (ow == 0)).sum()), exact_copy_px=int((al & (d < 1.5)).sum()),
                       clip_px_before=clip_px(L, al), clip_px_after=clip_px(out, al),
                       own_px=int((ow > 0).sum()), own_clip_px_before=clip_px(L, ow > 0), own_clip_px_after=clip_px(out, ow > 0),
                       own_new_clip_px=int(((out[..., :3] >= 254).any(2) & ~(L[..., :3] >= 254).any(2) & (ow > 0)).sum()),
                       p99_L_before=round(float(np.percentile(lab(L[..., :3])[solid][:, 0], 99)), 1),
                       p99_L_after=round(float(np.percentile(lab(out[..., :3])[solid][:, 0], 99)), 1))
        if fr == 'D1':
            new_d1, old_d1, ow1 = out, L, ow
    old = lab(old_d1[..., :3])
    for opt, hx in (('3-light-grey', '#BDBDBB'), ('2-beige', '#D9CBB3')):
        p = f'{F.DMC}/fb82/layers/D1/bench-pad/{F.BP}-{opt}.png'
        O = F.rd(p)
        owo, d = own_weight(O, s1.plate)
        so = (O[..., 3] >= 250) & (old_d1[..., 3] >= 250) & (owo > 0.99) & (ow1 > 0.99)
        fac = float(np.mean(lab(O[..., :3])[so][:, 0]) / np.mean(old[so][:, 0]))      # the FB82 factor, as REG1FIX
        base = new_d1.copy()
        base[..., 3] = O[..., 3]
        x = lab(base[..., :3])
        tgt = F.hex_lab(hx)
        solid = (O[..., 3] >= 250) & (owo > 0.99)
        mL = float(np.mean(x[solid][:, 0])) * fac
        kk = mL / tgt[0]
        ta, tb = da + tgt[1] * kk, db + tgt[2] * kk
        ma, mb = float(np.mean(x[solid][:, 1])), float(np.mean(x[solid][:, 2]))
        y = np.dstack([x[..., 0] * fac, x[..., 1] - ma + ta, x[..., 2] - mb + tb])
        w = owo[..., None]
        out = O.copy()
        out[..., :3] = np.clip(bgr(y).astype(np.float64) * w + O[..., :3] * (1 - w) + .5, 0, 255).astype(np.uint8)
        dst = write(p, out)
        al = O[..., 3] > 0
        cover = al & (d < 4)
        res[opt] = dict(file=p, out=dst, sha256=sha(dst), hex=hx, L_factor=round(fac, 3), target_ab=[round(ta, 1), round(tb, 1)],
                        how='the new D1 default x the FB82 L* factor (published option over published default, own pixels only); own pixels only',
                        after_lab=[round(float(v), 1) for v in lab(out[..., :3])[solid].mean(0)],
                        plate_copy_px_left=int(cover.sum()), clip_px_before=clip_px(O, al), clip_px_after=clip_px(out, al))
    item('bench-pad', res)


# ------------------------------------------------------------------ 2 waffle throw
def do_throw():
    s, sc = F.row_of(MC, 'sofa-cover')
    W = s.rd(sc['layer']).copy()
    al = W[..., 3]
    g = cv2.cvtColor(W[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32)
    std = np.sqrt(np.maximum(cv2.blur(g * g, (7, 7)) - cv2.blur(g, (7, 7)) ** 2, 0))
    roi = np.zeros(g.shape, bool)
    roi[1172:1232, 1205:1395] = True
    low = (std < 10.0) & roi & (al > 0)
    low = cv2.morphologyEx(low.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, lb_, st, _ = cv2.connectedComponentsWithStats(low)
    i = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    blob = (lb_ == i).astype(np.uint8)
    hull = cv2.convexHull(cv2.findNonZero(blob))
    fp = np.zeros_like(blob)
    cv2.fillConvexPoly(fp, hull, 1)
    fp = cv2.dilate(fp, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    # down to the layer's lower edge below the footprint (the ghost reaches the table line)
    ys, xs = np.nonzero(fp)
    for x in range(xs.min(), xs.max() + 1):
        col = np.nonzero(fp[:, x])[0]
        if len(col):
            y = col.max()
            while y + 1 < al.shape[0] and al[y + 1, x] > 0 and y + 1 < 1240:
                y += 1
                fp[y, x] = 1
    keep = fp.astype(bool) & (al > 0)
    band = g[1180:1225, 1000:1200]
    prof = band.mean(0) - band.mean()
    ac = np.correlate(prof, prof, 'full')[len(prof) - 1:]
    per = int(np.argmax(ac[6:40]) + 6)
    bandv = g[1100:1180, 1050:1200]
    pv = bandv.mean(1) - bandv.mean()
    acv = np.correlate(pv, pv, 'full')[len(pv) - 1:]
    perv = int(np.argmax(acv[6:40]) + 6)
    ys, xs = np.nonzero(keep)
    span = xs.max() - xs.min() + 1
    # the shift: the one (>= the footprint's width) whose waffle best matches the throw on a ring round the footprint
    rg = cv2.dilate(keep.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool) & ~keep & (al >= 250)
    best = None
    lowtex = (std < 10.0) | (al < 250)
    for c in list(range(span + 4, span + 60)) + list(range(-span - 60, -span - 4)):
        sg = np.roll(g, c, axis=1)
        ok_ = rg & (np.roll(al, c, axis=1) >= 250)
        if ok_.sum() < 200:
            continue
        bad = float(np.roll(lowtex, c, axis=1)[keep].mean())     # the source must be clean waffle (no other ghost, inside the throw)
        if bad > 0.02:
            continue
        e = float(np.mean((sg[ok_] - g[ok_]) ** 2))
        if best is None or e < best[0]:
            best = (e, c)
    dx = best[1]
    src = W[..., :3].copy()
    ok = np.zeros(keep.shape, bool)
    for k in range(0, 8):                               # left by dx, and up by k vertical periods where the source leaves the layer
        sh = np.roll(np.roll(W, dx, axis=1), k * perv, axis=0)
        good = keep & ~ok & (sh[..., 3] >= 250)
        if k == 0:
            good &= ~np.roll(np.roll(keep, dx, axis=1), 0, axis=0)
        src[good] = sh[..., :3][good]
        ok |= good
        if ok[keep].all():
            break
    miss = int((keep & ~ok).sum())
    keep &= ok
    # tone: the throw's own low-frequency Lab round the footprint carried in (normalised Gaussian, sigma 9, of the throw
    # outside it), plus the source's waffle detail (source minus its own low-frequency, sigma 9)
    wl = lab(W[..., :3])
    out_w = ((al >= 250) & ~cv2.dilate(keep.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)).astype(np.float64)
    low_w = cv2.GaussianBlur(wl * out_w[..., None], (0, 0), 9) / np.maximum(cv2.GaussianBlur(out_w, (0, 0), 9), 1e-6)[..., None]
    sl = lab(src)
    full = lab(np.roll(W[..., :3], dx, axis=1))             # the low-frequency of the source taken on the whole shifted throw
    full[keep] = sl[keep]
    low_s = cv2.GaussianBlur(full, (0, 0), 9)
    fl_ = low_w + (sl - low_s)
    dL = float((low_w - low_s)[keep][:, 0].mean())
    srcb = bgr(fl_)
    f = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 1.5)[..., None]
    f = np.where(keep[..., None], np.maximum(f, 0.5), f)
    f = np.where(cv2.erode(keep.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)[..., None], 1.0, f)
    W[..., :3] = np.clip(srcb * f + W[..., :3] * (1 - f), 0, 255).astype(np.uint8)
    dst = write(sc['layer'], W)
    ys, xs = np.nonzero(keep)
    item('throw', dict(file=rel(sc['layer']), out=dst, sha256=sha(dst), footprint_px=int(keep.sum()), footprint_box=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
                       unfilled_px=miss, waffle_period_px=[per, perv], source_dx=-dx, tone_dL=round(dL, 2),
                       how='low-texture blob (7x7 std < 10) of the old bowl, its convex hull + 5 px, down to the layer edge; refilled from the waffle beside it (the horizontal shift >= the footprint width, left or right, whose source is clean waffle inside the throw and best matches the throw on a ring round it) (and up by whole vertical periods where the source leaves the layer), the throw\'s own low-frequency Lab round the footprint carried in (normalised Gaussian sigma 9) + the source\'s waffle detail, 1.5 px feather; alpha unchanged'))


# ------------------------------------------------------------------ 3 floor lamp
def hull_of(m):
    out = np.zeros(m.shape, np.uint8)
    pts = cv2.findNonZero(m.astype(np.uint8))
    if pts is not None:
        cv2.fillConvexPoly(out, cv2.convexHull(pts), 1)
    return out.astype(bool)


def biggest(m, min_px=0):
    n, lb_, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    if n < 2:
        return np.zeros(m.shape, bool)
    if min_px:
        return np.isin(lb_, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= min_px])
    return lb_ == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))


def fit_shadow(S, a):
    """the published shadow as a soft offset drop of the layer's alpha: D = k * G_sigma(shift(alpha)), fitted outside the alpha"""
    D = 255.0 - S.astype(np.float64)
    out = a == 0
    ys, xs = np.nonzero(a > 0)
    box = (slice(max(0, ys.min() - 80), ys.max() + 80), slice(max(0, xs.min() - 80), xs.max() + 80))
    best = None
    A = a.astype(np.float64) / 255
    for sg in (4, 6, 8, 11, 14, 18, 24):
        for dx in (-8, -4, 0, 4, 8):
            for dy in (-4, 0, 4, 8, 12):
                g = cv2.GaussianBlur(np.roll(np.roll(A, dy, 0), dx, 1)[box], (0, 0), sg)
                m = out[box]
                k = float((g[m] * D[box][m]).sum() / max((g[m] ** 2).sum(), 1e-9))
                e = float(((D[box][m] - k * g[m]) ** 2).mean())
                if best is None or e < best[0]:
                    best = (e, sg, dx, dy, k)
    return best


def shade_mask(L):
    """the pleated shade: per row its extent where the layer is brighter than the midpoint of the wall round it and the
    shade (grey > wall + 0.3 (shade - wall), gaps <= 8 px closed, the longest run), the two sides fitted as lines (a straight-sided cone, robust refit),
    the top and bottom corners rounded (the elliptic rims)"""
    a = L[..., 3]
    g = cv2.GaussianBlur(cv2.cvtColor(L[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 0.7)
    rows = []
    for y in range(600, 772):
        seg = g[y, 300:520]
        ok = a[y, 300:520] >= 200
        if ok.sum() < 40:
            continue
        v = seg[ok]
        wall, shd = np.percentile(v, 10), np.percentile(v, 90)
        if shd - wall < 18:
            continue
        on = ok & (seg > wall + 0.3 * (shd - wall))
        on = cv2.morphologyEx(on.astype(np.uint8)[None, :], cv2.MORPH_CLOSE, np.ones((1, 9), np.uint8))[0].astype(bool) & ok
        best, cur = (0, 0, 0), None
        for i, f in enumerate(list(on) + [False]):
            if f and cur is None:
                cur = i
            if not f and cur is not None:
                if i - cur > best[0]:
                    best = (i - cur, cur, i - 1)
                cur = None
        if best[0] > 30:
            rows.append((y, 300 + best[1], 300 + best[2]))
    R = np.array(rows, float)
    body = R[(R[:, 0] >= R[0, 0] + 10) & (R[:, 0] <= R[-1, 0] - 8)]
    fl = np.polyfit(body[:, 0], body[:, 1], 1)
    fr = np.polyfit(body[:, 0], body[:, 2], 1)
    for _ in range(2):
        kl = np.abs(np.polyval(fl, body[:, 0]) - body[:, 1]) < 2.5
        kr = np.abs(np.polyval(fr, body[:, 0]) - body[:, 2]) < 2.5
        fl, fr = np.polyfit(body[kl, 0], body[kl, 1], 1), np.polyfit(body[kr, 0], body[kr, 2], 1)
    y0, y1 = int(R[0, 0]) - 1, int(R[-1, 0])          # the top binding is one row above the texture's first row
    meas = {int(r[0]): (r[1], r[2]) for r in R}
    ss = 4
    big = np.zeros((a.shape[0] * ss, a.shape[1] * ss), np.uint8)
    pl, pr = [], []
    for y in range(y0, y1 + 1):
        xl, xr = np.polyval(fl, y), np.polyval(fr, y)
        if y < y0 + 4:
            u = (y0 + 4 - y) / 4.0
            sh = 5.0 * (1 - np.sqrt(max(0.0, 1 - u * u)))
            xl, xr = xl + sh, xr - sh
        if y > y1 - 5:
            u = (y - (y1 - 5)) / 5.0
            sh = 7.0 * (1 - np.sqrt(max(0.0, 1 - u * u)))
            xl, xr = xl + sh, xr - sh
        pl.append(((xl + .5) * ss, (y + .5) * ss))
        pr.append(((xr + .5) * ss, (y + .5) * ss))
    cv2.fillPoly(big, [np.array(pl + pr[::-1], np.int32)], 255)
    m = cv2.resize(big.astype(np.float32) / 255, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_AREA)
    return m > 0.5, dict(top_y=y0, bottom_y=y1, left=[round(float(v), 3) for v in fl], right=[round(float(v), 3) for v in fr], rows=len(R))


def do_floor_lamp():
    s, r = F.row_of(MC, 'floor-lamp')
    L = s.rd(r['layer']).copy()
    a = L[..., 3].copy()
    U = s.compose(skip_slot='floor-lamp')
    d = np.linalg.norm(lab(L[..., :3]) - lab(U), axis=2)
    H, W = a.shape
    yy = np.arange(H)[:, None] + np.zeros((1, W), int)
    lamp = (d > 10) & (a >= 128)
    lamp = cv2.morphologyEx(lamp.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    # the shade: a trapezoid (convex): the hull of its biggest part above the socket
    shade, sfit = shade_mask(L)
    socket = biggest((d > 25) & (a >= 128) & (yy >= 755) & (yy < 800) & (np.arange(W)[None, :] >= 395) & (np.arange(W)[None, :] <= 445), 20)
    shade |= socket
    # the stem: dark turned wood, its own pixels
    st_ = (d > np.where(yy < 1100, 20, 8)) & (a >= 128) & (yy >= 770) & (yy < 1352)
    stem = biggest(cv2.morphologyEx(st_.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))), 200)
    # the base: a disc (convex)
    bb = lamp & (yy >= 1352)
    base = hull_of(biggest(cv2.morphologyEx(bb.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)), 0) & (d > 12))
    core = shade | stem | base
    core = cv2.morphologyEx(core.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    hole = core.copy()
    cv2.floodFill(hole, None, (0, 0), 1)
    core = (core.astype(bool) | ~hole.astype(bool)) & (a > 0)
    stripe = 0
    ya, yb = 1342, 1353
    for x in range(330, 515):                     # the neck through the half-transparent stripe y 1345-1349 (and the rows round it)
        if core[ya, x] and core[yb, x] and a[ya, x] >= 250 and a[yb, x] >= 250:
            for y in range(ya + 1, yb):
                if core[y, x] and a[y, x] >= 250:
                    continue
                t = (y - ya) / float(yb - ya)
                core[y, x] = True
                L[y, x, :3] = np.clip(L[ya, x, :3] * (1 - t) + L[yb, x, :3] * t + .5, 0, 255).astype(np.uint8)
                L[y, x, 3] = 255
                stripe += 1
    core = cv2.dilate(core.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & (a > 0)
    na = cv2.GaussianBlur(core.astype(np.float32), (0, 0), 1.0) * 255
    inner = cv2.erode(core.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    st_rows = (yy > 1342) & (yy < 1353)
    na = np.where(inner, np.where(st_rows, 255, a), np.minimum(na, np.where(st_rows & core, 255, a)))
    L[..., 3] = np.clip(na + .5, 0, 255).astype(np.uint8)
    L[L[..., 3] < 3, 3] = 0
    L = E.decontam(L, np.ones(a.shape, bool), width=2.0)
    dst = write(r['layer'], L)
    # the shadow: the published one is the soft drop of the OLD alpha (a box round the shade); refit it on the new alpha
    S0 = s.rd(r['shadow'], shadow=True) if False else cv2.imread(r['shadow'], -1)
    S0 = S0 if S0.ndim == 2 else S0[..., :3].min(2)
    e, sg, dx, dy, k = fit_shadow(S0, a)
    A1 = L[..., 3].astype(np.float64) / 255
    g = cv2.GaussianBlur(np.roll(np.roll(A1, dy, 0), dx, 1), (0, 0), sg)
    S1 = np.clip(255 - k * g + .5, 0, 255)
    far = cv2.dilate((a > 0).astype(np.uint8), np.ones((3 * sg + 41, 3 * sg + 41), np.uint8)) == 0
    S1 = np.where(far, S0, S1).astype(np.uint8)          # untouched away from the lamp
    sdst = write(r['shadow'], S1)
    item('floor-lamp', dict(file=rel(r['layer']), out=dst, sha256=sha(dst), shadow=rel(r['shadow']), shadow_out=sdst, shadow_sha256=sha(sdst),
                            alpha_px_before=int((a > 0).sum()), alpha_px_after=int((L[..., 3] > 0).sum()),
                            lamp_core_px=int(core.sum()), shade_fit=sfit, stripe_px_closed=stripe, plate_changed=False,
                            shadow_fit=dict(rmse=round(e ** .5, 2), sigma=sg, dx=dx, dy=dy, k=round(k, 1), shadow_min_before=int(S0.min()), shadow_min_after=int(S1.min())),
                            how='lamp = shade (its pleat texture per row, both sides fitted as straight lines, top kept as measured, + the bright rim) + socket (dE76 > 10 from the frame composed without the lamp, lights on) + stem (dE > 20 above y 1100, > 8 in the dark lower panelling, closed 5) + base '
                                '(hull, dE > 12); holes filled, grown 1 px, feather sigma 1 (~2.5 px), alpha only lowered (the neck through the stripe y 1345-1349 set to 255, '
                                'colour from rows 1342/1353); rim colour decontaminated (edgefix width 2). The plate under the old box is already the '
                                'empty room (plain wall, panelling, floor: plate-PMC-fix1-fb94c.png has no lamp there), so the plain wall in the box is the plate, '
                                'unchanged. The shadow file was the soft drop of the old box alpha (its unshadowed box showed once the alpha is tight): refitted '
                                '(least squares, same sigma/offset/strength model) on the new alpha, unchanged far from the lamp'))


# ------------------------------------------------------------------ 4 armchair
def board_period(P, ref, x0, x1):
    g = cv2.cvtColor(P, cv2.COLOR_BGR2GRAY).astype(np.float64)[ref[0]:ref[1], x0:x1].mean(0)
    g = g - g.mean()
    ac = np.correlate(g, g, 'full')[len(g) - 1:]
    return int(np.argmax(ac[25:70]) + 25)


def board_copy(P, mask, shift, ref):
    """fill = the plate whole board periods to the left (texture, grooves and the vertical light of the boards beside),
    times a per-column, per-channel ratio measured on a clean band above (the tone of these columns)"""
    Pf = P.astype(np.float64)
    src = np.roll(Pf, shift, axis=1)
    rat = (Pf[ref[0]:ref[1]].mean(0) + 1) / (src[ref[0]:ref[1]].mean(0) + 1)
    rat = cv2.GaussianBlur(rat[None, :, :], (0, 0), sigmaX=6, sigmaY=0.1)[0]
    return np.clip(src * rat[None, :, :], 0, 255)


def do_armchair():
    s, r = F.row_of(MC, 'fixed-furniture')
    L = s.rd(r['layer']).copy()
    a0 = L[..., 3].astype(np.float32) / 255
    P = s.plate
    S = cv2.imread(r['shadow'], -1)
    S = (S if S.ndim == 2 else S[..., :3].min(2)).astype(np.float64) / 255
    cur = s.rd([q for q in s.rows if q['slot'] == 'curtains'][0]['layer'])[..., 3]
    H, W = cur.shape
    yy, xx = np.mgrid[0:H, 0:W]
    pl, lb = lab(P), lab(L[..., :3])
    chair_p = (pl[..., 0] > 72) & (np.hypot(pl[..., 1], pl[..., 2]) < 9)      # pale, low-chroma: the old armchair in the plate
    chair_l = (lb[..., 0] > 72) & (np.hypot(lb[..., 1], lb[..., 2]) < 9)
    per = board_period(P, (900, 915), 2100, 2200)
    ref = (900, 915)
    # the tour's lights screen x (1 - every alpha): they do not reach under a layer, so the fill carries them baked in
    Sc = np.zeros(P.shape, np.float64)
    for f_ in s.lights:
        li = s.rd(f_)[..., :3].astype(np.float64) / 255.0
        Sc = 1 - (1 - Sc) * (1 - li)
    lit = lambda im: 255 - (255 - im) * (1 - Sc)
    fill = lit(board_copy(P, None, 2 * per, ref) * S[..., None])
    # (1) the block x 2195-2252 down to the armchair, (2) the pale strip of the old armchair back above the layer's straight top
    blk = (xx >= 2190) & (xx < 2257) & (yy >= 903) & (yy < 1068)
    strip = (xx >= 2225) & (xx < 2345) & (yy >= 975) & (yy < 1008) & chair_p
    m = (blk | strip) & (L[..., 3] < 250) & (cur < 8)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool) & (L[..., 3] < 250) & (cur < 8)
    # the fill's tone matched to the clean wall round the mask: a smooth offset (normalised Gaussian of the boundary
    # differences, sigma 10) so the seam goes (a membrane, not a hard rectangle)
    m_off = m.copy()
    ring = cv2.dilate(m.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool) & ~m & (cur < 8) & ~chair_p & (L[..., 3] < 128) & (pl[..., 1] < -1.0)   # sage wall only (a* < -1), not the old chair
    seen = s.compose().astype(np.float64)                 # what the tour shows round it now
    w = ring.astype(np.float64)
    D = (seen - fill) * w[..., None]
    num = cv2.GaussianBlur(D, (0, 0), 10)
    den = cv2.GaussianBlur(w, (0, 0), 10)[..., None]
    off = num / np.maximum(den, 1e-6)
    fill = np.where((den > 1e-3), np.clip(fill + off, 0, 255), fill)      # the offset where the ring reaches (the mask and the straight-top cover)
    # (3) the layer's own wall pixels at the straight top (its flat cover band, not chair)
    # (3) the layer's own flat pale cover at the straight top (the rectangle left of the throw's curve, x ~2232-2250, and the
    # 1-3 px pale line along y ~997 over the throw): flat (7x7 std < 4), beige, not the throw's texture
    gl = cv2.cvtColor(L[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32)
    sd = np.sqrt(np.maximum(cv2.blur(gl * gl, (7, 7)) - cv2.blur(gl, (7, 7)) ** 2, 0))
    zone = (xx >= 2226) & (xx < 2345) & (yy >= 988) & (yy < 1014) & (L[..., 3] > 0) & (cur < 8)
    flat = zone & (sd < 4.0) & (lb[..., 1] > 0) & (lb[..., 0] > 55)
    flat = cv2.morphologyEx(flat.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n_, lab_, st_, _ = cv2.connectedComponentsWithStats(flat)
    wall_l = np.isin(lab_, [i for i in range(1, n_) if st_[i, cv2.CC_STAT_AREA] >= 30]) & zone
    line = zone & (yy >= 995) & (yy <= 999) & (lb[..., 0] > 60) & (np.abs(lb[..., 0] - np.roll(lb[..., 0], -3, 0)) > 6)
    wall_l |= line
    # (4) the dark notch at x ~2410 between the back and the throw: wall from one board period to the right
    nb = (xx >= 2405) & (xx < 2432) & (yy >= 1105) & (yy < 1140)
    comp = s.compose()
    cl = lab(comp)
    med = np.median(cl[..., 0][nb & (L[..., 3] < 128) & (cur < 8)]) if (nb & (L[..., 3] < 128)).any() else 0
    notch = nb & (cl[..., 0] < med - 6) & (L[..., 3] < 250) & (cur < 8)
    notch = cv2.dilate(notch.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & nb & (L[..., 3] < 250) & (cur < 8)
    nfill = lit(board_copy(P, None, -per, (1060, 1075)) * S[..., None])
    fa = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)
    fa = np.where(m, np.maximum(fa, 0.6), fa) * ((cur < 8) & ~(chair_l & (L[..., 3] >= 128)))
    fn = cv2.GaussianBlur(notch.astype(np.float32), (0, 0), 1.0) * (cur < 8)
    F_ = np.where((fn > fa)[..., None], nfill, fill)
    fa = np.maximum(fa, fn)
    fa = np.where(wall_l, 1.0, fa)
    a1 = np.maximum(a0, fa)
    add = (a1 > a0 + 1e-3) | wall_l
    rgb = np.where(wall_l[..., None], F_, (F_ * fa[..., None] + L[..., :3] * a0[..., None] * (1 - fa[..., None])) / np.maximum(fa + a0 * (1 - fa), 1e-6)[..., None])
    L[..., :3] = np.where(add[..., None], np.clip(rgb + .5, 0, 255), L[..., :3]).astype(np.uint8)
    L[..., 3] = np.where(add, np.clip(np.maximum(a1, fa + a0 * (1 - fa)) * 255 + .5, 0, 255), L[..., 3]).astype(np.uint8)
    dst = write(r['layer'], L)
    # (5) the pale flat patch with the straight top at y ~997 left of the throw's curve lives in the cushions layer (set A,
    # z 55, over this one): those flat cover pixels (L* 55-76, 5x5 std < 6, joined to the patch, and the half-alpha top band
    # y 995-999 left of x 2250) cut out, so the boards rebuilt here show
    cr = [q for q in s.rows if q['slot'] == 'cushions'][0]
    C = s.rd(cr['layer']).copy()
    lc = lab(C[..., :3])
    gc = cv2.cvtColor(C[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32)
    sdc = np.sqrt(np.maximum(cv2.blur(gc * gc, (5, 5)) - cv2.blur(gc, (5, 5)) ** 2, 0))
    zc = (xx >= 2228) & (xx < 2262) & (yy >= 994) & (yy < 1012) & (C[..., 3] > 0)
    pf = zc & (lc[..., 0] > 55) & (lc[..., 0] < 76) & (sdc < 6)
    n_, lab_, st_, _ = cv2.connectedComponentsWithStats(pf.astype(np.uint8))
    seed = lab_[1001, 2236]
    patch = (lab_ == seed) if seed else np.zeros_like(pf)
    band = (xx >= 2228) & (xx < 2250) & (yy >= 995) & (yy <= 999) & (C[..., 3] <= 200) & (C[..., 3] > 0) & (lc[..., 0] < 80)
    rim = (xx >= 2228) & (xx < 2235) & (yy >= 995) & (yy < 1009) & (C[..., 3] > 0) & (lc[..., 0] < 60)   # the patch's dark left border
    cut = (patch | band | rim) & zc
    ca = C[..., 3].astype(np.float32)
    keep = 1 - cv2.GaussianBlur(cv2.dilate(cut.astype(np.uint8), np.ones((2, 2), np.uint8)).astype(np.float32), (0, 0), 0.6)
    keep = np.where(cut, 0, np.where(zc, np.clip(keep, 0, 1), 1))
    C[..., 3] = np.clip(ca * keep + .5, 0, 255).astype(np.uint8)
    cdst = write(cr['layer'], C)
    item('armchair', dict(file=rel(r['layer']), out=dst, sha256=sha(dst), cushions=rel(cr['layer']), cushions_out=cdst, cushions_sha256=sha(cdst),
                          cushions_cut_px=int(cut.sum()), board_period_px=per, block_px=int((m & blk).sum()), strip_px=int((m & strip).sum()),
                          layer_wall_px_at_top=int(wall_l.sum()), notch_px=int(notch.sum()), rebuilt_px=int(add.sum()),
                          how='the boards copied from the plate two board periods to the left (the sage boards beside: grooves, light down the wall, hue) '
                              'with a per-column tone ratio measured on the clean band y 900-915, then a smooth offset (normalised Gaussian sigma 10 of the differences on the clean ring round the mask) so it meets the wall round it, times the layer\'s own cast shadow, with the tour lights baked in (they do not reach under a layer); over (1) the block band '
                              'x 2190-2256 y 903-1067, (2) the plate\'s pale strip of the old armchair back above the layer\'s straight top (x 2225-2345, '
                              'y 975-1008), (3) the layer\'s own flat wall pixels at that top (y 985-1005), (4) the dark notch at x ~2410 (pixels > 6 L* '
                              'under the local wall, from one period to the right); never over the curtains or the armchair; alpha only raised; the '
                              'right-hand wall is left as published (the REG1FIX olive fill there is not carried over)'))


ITEMS = {'bench-pad': do_bench_pad, 'throw': do_throw, 'floor-lamp': do_floor_lamp, 'armchair': do_armchair}

if __name__ == '__main__':
    want = sys.argv[1:] or list(ITEMS)
    for k in want:
        ITEMS[k]()
    os.makedirs(OUT, exist_ok=True)
    json.dump(log, open(LOGP, 'w'), ensure_ascii=False, indent=1)
    print(LOGP)
