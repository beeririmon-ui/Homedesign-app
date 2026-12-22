"""wheel_fb128_finish.py: the code pass (FB128, $0) that brings each FB128 layer into the room-wheel "pasted" bounds.

For one step (a default or an option) the layer is measured in ITS stack (the frame's defaults with the option in its slot,
over the stack below it and its own shadow), exactly as pasted_test.run_test measures it, and three recorded fixes are applied:
  BLACK  the finish/fixes.py toe: L* below t mapped to b + L*/t x (t - b), b = the plate's p0.5 - 0.8 (inside the 1.5 bound)
  SHARP  softer than the plate: the alpha ramp steepened round 0.5 and a small unsharp mask in the 0-5 px band inside the edge;
         sharper than the plate: a premultiplied blur of sigma sqrt(s_plate^2 - s_layer^2)
  GRAIN  noisier than the plate: a gaussian on the flat interior only (the texture kept), then a mild non-local-means if needed,
         mixed back to land in the band; smoother: a positional grain
         field (finish.grain_field, seed 1541) inside the alpha, amount searched to the band
The alpha never grows beyond the cut's own support dilated by 2 px (4 px for the blur of a too-sharp edge), inside the step's zone (RND2 stays 0 outside the zone).
The cut is kept as layer.cut.png and every pass starts from it (idempotent); the record goes to finish.json.

usage: HD_SCRATCH=... python3 wheel_fb128_finish.py <cfg.json> [step,step,...]
"""
from __future__ import annotations

import json
import math
import os
import shutil
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wheel_fb128 as W  # noqa: E402

sys.path.insert(0, os.path.join(W.REPO, 'assets/renders/tools/finish'))
import finish as F  # noqa: E402
import pasted_test as PT  # noqa: E402

BAND_SHARP = [0.90, 1.10]   # per step (cfg 'band_sharp'): the full-stack test samples its own points; a narrower band leaves margin
BAND_GRAIN = (0.88, 1.15)
NO_TOE = [False]   # per step (cfg 'true_black'): G3 (FB128 round 3) a black product or trim keeps a true black; the toe goes to its shadow only
NO_EDGE = [False]   # per step (cfg 'no_edge_fix'): the product's own light inner rim reads as carried background (FB128 round 3, the sand tray)
MAX_BLUR = [3.0]   # per step (cfg 'max_blur'): a softer cap where the eye prefers a crisp product to the SHARP bound


def seq_of(c, sid):
    slot = c['steps'][sid]['slot']
    out = []
    for k in W.order(c):
        kk = sid if c['steps'][k]['slot'] == slot else k
        if os.path.exists(os.path.join(W.sdir(c, kk), 'layer.png')):
            out.append(kk)
    return out


def context(c, sid):
    seq = seq_of(c, sid)
    plate = cv2.cvtColor(W.canvas_of(c, c['plate']), cv2.COLOR_BGR2RGB)
    H, Wd = plate.shape[:2]
    fmask = F.frame_mask((H, Wd), c['frame_box'])
    union = np.zeros((H, Wd), np.float32)
    o = plate.astype(np.float64)
    i = seq.index(sid)
    for j, k in enumerate(seq):
        L, S = W.lay(c, k)
        a = L[..., 3].astype(np.float32) / 255
        union = np.maximum(union, a)
        if j < i:
            Lr = cv2.cvtColor(L, cv2.COLOR_BGRA2RGBA)
            if S is not None:
                o = F.rhu(o * S.astype(np.float64)[..., None] / 255.0)
            o = F.rhu(F.rhu(Lr[..., :3].astype(np.float64) * a[..., None]) + o * (1 - a[..., None]))
    free = fmask & (union < 0.02)
    Lp = F.Lstar(plate)
    bp = float(np.percentile(Lp[free], 0.5))
    pref = F.plate_reference(plate, union, fmask, np.random.default_rng(F.SEED))
    return dict(below=o, union=union, fmask=fmask, bp=bp, pref=pref, shape=(H, Wd))


def measure(ctx, L, S):
    """L: RGBA (RGB order) float or uint8; S: L-mode shadow uint8"""
    a = L[..., 3].astype(np.float32) / 255.0
    below = ctx['below'] if S is None else F.rhu(ctx['below'] * S.astype(np.float64)[..., None] / 255.0)
    rgb = np.clip(F.rhu(L[..., :3].astype(np.float64)), 0, 255)
    comp = F.rhu(F.rhu(rgb * a[..., None]) + below * (1 - a[..., None]))
    crop = F.bbox_of(a > 0.02, 24, ctx['shape'])
    m = F.layer_edge_and_plate_sigma(comp.astype(np.uint8), below.astype(np.uint8), a, ctx['union'], ctx['fmask'],
                                     np.random.default_rng(F.SEED), crop, ctx['pref'])
    r = dict(crop=crop)
    if m:
        if m['s_layer'] and m['s_plate']:
            r['sharp'] = m['s_plate'] / m['s_layer']
            r['s_layer'], r['s_plate'] = m['s_layer'], m['s_plate']
        if m['noise_layer'] and m['noise_plate']:
            r['grain'] = m['noise_layer'] / m['noise_plate']
            r['n_layer'], r['n_plate'] = m['noise_layer'], m['noise_plate']
    din = cv2.distanceTransform((a >= 0.9).astype(np.uint8), cv2.DIST_L2, 5)
    core = (din > 2) & ctx['fmask']
    if core.sum() > 50:
        r['p05'] = float(np.percentile(F.Lstar(rgb.astype(np.uint8))[core], 0.5))
    return r


def allowed_alpha(c, sid, a0, grow=2):
    """where the alpha may be > 0: the cut's support dilated `grow` px, inside the step's zone"""
    sup = cv2.dilate((a0 > 0).astype(np.uint8), np.ones((2 * grow + 1,) * 2, np.uint8)) > 0
    st = c['steps'][sid]
    if 'zone' not in st:
        return a0 > 0
    H, Wd = a0.shape
    Z = W.zone(c, st, (H, Wd)) > 0
    src = st.get('edit_of', sid)
    rp = os.path.join(W.sdir(c, src), 'rec.json')
    if os.path.exists(rp):
        x0, y0, x1, y1 = json.load(open(rp))['crop_px']
        inside = np.zeros((H, Wd), bool)
        inside[y0 + 4:y1 - 4, x0 + 4:x1 - 4] = True
        Z &= inside
    if st['kind'] != 'default':
        up = W.upper_alpha(c, sid)
        Z &= ~(cv2.dilate((up > 0.02).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)
    return sup & (Z | (a0 > 0))


def toe(L, b, t):
    a = L[..., 3] > 0
    lab = cv2.cvtColor(np.clip(L[..., :3], 0, 255).astype(np.float32) / 255, cv2.COLOR_RGB2LAB)
    Lc = lab[..., 0]
    sel = a & (Lc < t)
    lab[..., 0] = np.where(sel, b + (Lc / t) * (t - b), Lc)
    out = L.copy()
    out[..., :3] = np.where(a[..., None], cv2.cvtColor(lab, cv2.COLOR_LAB2RGB) * 255, L[..., :3])
    return out, int(sel.sum())


def steepen(L, k, crop, allow):
    out = F.steepen_alpha(L, k, crop)
    out[..., 3] = np.where(allow, out[..., 3], 0)
    return out


def edge_unsharp(L, amt, crop, band=5, radius=1.4):
    out = L.copy()
    c = out[crop]
    a = c[..., 3] / 255.0
    din = cv2.distanceTransform((a >= 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    w = np.clip(1 - (din - 1) / band, 0, 1) * (a >= 0.5)
    for i in range(3):
        b = cv2.GaussianBlur(c[..., i], (0, 0), radius)
        c[..., i] = np.clip(c[..., i] + amt * w * (c[..., i] - b), 0, 255)
    out[crop] = c
    return out


def blur(L, sg, crop, allow):
    out = F.blur_premult(L, sg, crop)
    out[..., 3] = np.where(allow, out[..., 3], 0)
    return out


def denoise(L, h, crop):
    out = L.copy()
    c = out[crop]
    rgb = np.clip(c[..., :3] + 0.5, 0, 255).astype(np.uint8)
    dn = cv2.fastNlMeansDenoisingColored(np.ascontiguousarray(rgb), None, h, h, 5, 15).astype(np.float32)
    a = c[..., 3] / 255.0
    din = cv2.distanceTransform((a >= 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    w = np.clip((din - 1) / 2, 0, 1)[..., None]
    c[..., :3] = c[..., :3] * (1 - w) + dn * w
    out[crop] = c
    return out


def flat_blur(L, sg, crop):
    """a gaussian on the flat interior only (low local gradient), for a plate much smoother than the edit"""
    out = L.copy()
    c = out[crop]
    a = c[..., 3] / 255.0
    din = cv2.distanceTransform((a >= 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    Lc = F.Lstar(np.clip(c[..., :3], 0, 255).astype(np.uint8))
    gb = cv2.GaussianBlur(Lc, (0, 0), 2.0)
    gm = np.hypot(cv2.Sobel(gb, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(gb, cv2.CV_32F, 0, 1, ksize=3)) / 8.0
    w = (np.clip((din - 1) / 2, 0, 1) * np.clip((2.4 - gm) / 1.2, 0, 1))[..., None]
    bl = np.stack([cv2.GaussianBlur(c[..., i], (0, 0), sg) for i in range(3)], -1)
    c[..., :3] = c[..., :3] * (1 - w) + bl * w
    out[crop] = c
    return out


def add_grain(L, amt, crop):
    out = L.copy()
    G = F.grain_field(L.shape[:2], seed=F.SEED + 1)
    Lb = F.Lstar(np.clip(L[..., :3], 0, 255).astype(np.uint8)) / 100.0
    wmid = np.clip(4 * Lb * (1 - Lb), 0.25, 1.0)
    g = (G * amt * wmid)[..., None] * (L[..., 3:4] > 0)
    out[..., :3] = np.clip(out[..., :3] + g, 0, 255)
    return out


def inband(v, band):
    return v is None or band[0] <= v <= band[1]


def fix_sharp(ctx, L, S, allow, rec, allow_blur=None):
    m = measure(ctx, L, S)
    sr = m.get('sharp')
    if sr is None or inband(sr, BAND_SHARP):
        return L, m
    crop = m['crop']
    best = (abs(math.log(sr)), L, m, 'none')
    if sr < 1:      # the layer is softer than the plate
        for k in (1.4, 2.0, 3.0, 4.5, 6.5):
            for amt, rad in ((0.0, 1.4), (0.5, 1.4), (1.0, 1.4), (1.6, 1.4), (2.4, 1.4), (1.6, 0.8), (2.4, 0.8)):   # no more: crunch
                Lt = steepen(L, k, crop, allow)
                if amt:
                    Lt = edge_unsharp(Lt, amt, crop, radius=rad)
                mt = measure(ctx, Lt, S)
                v = mt.get('sharp')
                if v is None:
                    continue
                if abs(math.log(v)) < best[0]:
                    best = (abs(math.log(v)), Lt, mt, f'alpha ramp x{k}, edge unsharp {amt} (r {rad}, 0-5 px band)')
                if inband(v, BAND_SHARP):
                    break
            if inband(best[2].get('sharp'), BAND_SHARP):
                break
    else:           # the layer is sharper than the plate
        base = math.sqrt(max(m['s_plate'] ** 2 - m['s_layer'] ** 2, 0.04))
        for f in (0.8, 1.0, 1.3, 1.7, 2.2, 3.0):
            sg = min(MAX_BLUR[0], base * f)
            Lt = blur(L, sg, crop, allow if allow_blur is None else allow_blur)
            mt = measure(ctx, Lt, S)
            v = mt.get('sharp')
            if v is None:
                continue
            if abs(math.log(v)) < best[0]:
                best = (abs(math.log(v)), Lt, mt, f'premultiplied blur sigma {sg:.2f}')
            if inband(v, BAND_SHARP):
                break
    rec.setdefault('sharp', []).append(dict(before=round(sr, 3), after=round(best[2].get('sharp') or 0, 3), how=best[3]))
    return best[1], best[2]


def _bisect(ctx, S, La, Lb, va, key, band, rec_how):
    """La (value va, outside the band on one side) and Lb (outside on the other side): mix t in (0, 1) to land in the band"""
    lo, hi, best = 0.0, 1.0, None
    for _ in range(7):
        t = (lo + hi) / 2
        Lt = La * (1 - t) + Lb * t
        mt = measure(ctx, Lt, S)
        v = mt.get(key)
        if v is None:
            break
        best = (Lt, mt, t)
        if band[0] <= v <= band[1]:
            break
        if (v > band[1]) == (va > band[1]):
            lo = t
        else:
            hi = t
    return best


def fix_grain(ctx, L, S, rec):
    m = measure(ctx, L, S)
    gr = m.get('grain')
    if gr is None or inband(gr, BAND_GRAIN):
        return L, m
    crop = m['crop']
    best = (abs(math.log(gr)), L, m, 'none')
    prev, pv, phow = L, gr, 'the layer'
    if gr > 1:
        # texture first: the flat-interior gaussian leaves the weave, the waffle and the folds (their gradient is above the
        # noise measure's flat threshold); a mild non-local-means on top of it only when the flat pass is not enough
        cands = [('flat', s) for s in (0.7, 1.0, 1.4, 2.0, 2.8, 4.0)] + [('nl', h) for h in (3, 5, 8, 12)]
        Lf4 = None
        for kind, h in cands:
            if kind == 'flat':
                Lt = flat_blur(L, h, crop)
                if h == 4.0:
                    Lf4 = Lt
            else:
                Lt = denoise(Lf4, h, crop)
            how = f'a flat-interior gaussian sigma {h}' if kind == 'flat' else f'a flat-interior gaussian sigma 4 + nl-means h {h}'
            mt = measure(ctx, Lt, S)
            v = mt.get('grain')
            if v is None:
                continue
            if v < BAND_GRAIN[0]:          # overshoot: mix with the previous step
                bb = _bisect(ctx, S, prev, Lt, pv, 'grain', BAND_GRAIN, how)
                if bb:
                    Lt, mt, t = bb
                    v = mt['grain']
                    how = f'{round(1 - t, 3)} x ({phow}) + {round(t, 3)} x ({how})'
            if abs(math.log(v)) < best[0]:
                best = (abs(math.log(v)), Lt, mt, how)
            if v <= BAND_GRAIN[1]:
                break
            prev, pv, phow = Lt, v, how
    else:
        need = math.sqrt(max(m['n_plate'] ** 2 - m['n_layer'] ** 2, 0.01)) / 0.4   # L* -> 8-bit units (about 0.4 L* per unit)
        for f in (0.6, 0.8, 1.0, 1.3, 1.7, 2.2, 3.0, 4.0, 5.5):
            Lt = add_grain(L, need * f, crop)
            how = f'grain field seed {F.SEED + 1}, {need * f:.2f} (8-bit) x midtone weight'
            mt = measure(ctx, Lt, S)
            v = mt.get('grain')
            if v is None:
                continue
            if v > BAND_GRAIN[1]:
                bb = _bisect(ctx, S, prev, Lt, pv, 'grain', BAND_GRAIN, how)
                if bb:
                    Lt, mt, t = bb
                    v = mt['grain']
                    how = f'{round(t, 3)} x ({how})'
            if abs(math.log(v)) < best[0]:
                best = (abs(math.log(v)), Lt, mt, how)
            if v >= BAND_GRAIN[0]:
                break
            prev, pv = Lt, v
    rec.setdefault('grain', []).append(dict(before=round(gr, 3), after=round(best[2].get('grain') or 0, 3), how=best[3]))
    return best[1], best[2]


def refit(L, S, J):
    """room-wheel 4: the edit drew the product too big; each piece (opaque component with its shadow) scaled by J['scale'] about
    its anchor (bottom centre for a standing object, the left/wall end for a peg); no 0.45 blur (J['blur'] to add one): the FB128
    cuts are softer than their plates already.
    Only shrinks: the result stays inside the cut's support."""
    s = float(J['scale'])
    H, Wd = L.shape[:2]
    a = L[..., 3] / 255.0
    dark = 1 - S.astype(np.float32) / 255.0
    grp = cv2.dilate(((a > 0) | (dark > 0.004)).astype(np.uint8), np.ones((J.get('join', 9),) * 2, np.uint8))
    if not J.get('per_component', True):
        grp = (grp > 0).astype(np.uint8)
    n, lbl = cv2.connectedComponents(grp)
    outL = np.zeros_like(L)
    outD = np.zeros_like(dark)
    pieces = []
    for i in range(1, n):
        m = lbl == i
        core = m & (a > 0.9)
        if core.sum() < 30:
            continue
        ys, xs = np.nonzero(core)
        if J.get('anchor', 'bottom') == 'bottom':
            yb = ys.max(); ax, ay = float(xs[ys >= yb - 2].mean()), float(yb)
        elif J['anchor'] == 'left':
            ax, ay = float(xs.min()), float(ys.mean())
        else:
            ax, ay = float(xs.mean()), float(ys.mean())
        M = np.float32([[s, 0, ax - s * ax], [0, s, ay - s * ay]])
        pm = np.dstack([L[..., :3] * a[..., None], a]) * m[..., None]
        wp = cv2.warpAffine(pm.astype(np.float32), M, (Wd, H), flags=cv2.INTER_AREA, borderValue=0)
        if J.get('blur', 0):        # room-wheel 4 adds 0.45 on a downscale; these cuts are already softer than the plates (SHARP < 1)
            wp = cv2.GaussianBlur(wp, (0, 0), J['blur'])
        wd = cv2.warpAffine((dark * m).astype(np.float32), M, (Wd, H), flags=cv2.INTER_AREA, borderValue=0)
        wa = np.clip(wp[..., 3], 0, 1)
        rgb = wp[..., :3] / np.maximum(wa, 1e-4)[..., None]
        oa = outL[..., 3] / 255.0
        na = wa + oa * (1 - wa)
        outL[..., :3] = np.where(na[..., None] > 1e-4, (rgb * wa[..., None] + outL[..., :3] * (oa * (1 - wa))[..., None]) / np.maximum(na, 1e-4)[..., None], 0)
        outL[..., 3] = na * 255.0
        outD = 1 - (1 - outD) * (1 - wd)
        pieces.append(dict(anchor_px=[round(ax, 1), round(ay, 1)], px=int(core.sum())))
    S2 = np.clip((1 - outD) * 255 + 0.5, 0, 255).astype(np.uint8)
    S2[S2 > 251] = 255
    return outL, S2, dict(scale=s, anchor=J.get('anchor', 'bottom'), pieces=pieces, why=J.get('why'))


def edge_shadow_fix(ctx, out, S, rec):
    """EDGE: the edit's own background carried inside the alpha edge (scan_edge_bleed.edge_check, the rows visible at x1-x2):
    those pixels made transparent (the real stack below shows), 0.8 px feather. SHADOW: darkening far from the product capped
    as finish/fixes.py shadow_cap (0.14 beyond the test's distance, 0.44 outside the product), only where a row is visible."""
    seb = PT.seb
    below = np.clip(ctx['below'] + 0.5, 0, 255).astype(np.uint8)
    L = out.copy()
    er = [] if NO_EDGE[0] else [r for r in seb.edge_check(L, below) if seb.visible('EDGE', r) == 'x1-x2']
    if er:
        a = L[..., 3].astype(np.float32) / 255.0
        inside = a >= 0.5
        din = cv2.distanceTransform(inside.astype(np.uint8), cv2.DIST_L2, 5)
        dout = cv2.distanceTransform((~inside).astype(np.uint8), cv2.DIST_L2, 5)
        band = inside & (din <= 8)
        core = inside & (din >= 10) & (din <= 20)
        if not core.any():
            core = inside & (din >= 3)
        ring = (~inside) & (dout >= 3) & (dout <= 10)
        Ll, Lb = seb.lab(L[..., :3]), seb.lab(below)
        Fm, wF = seb.nblur(Ll, core.astype(np.float32), 6.0)
        B, wB = seb.nblur(Lb, ring.astype(np.float32), 6.0)
        dF = np.linalg.norm(Ll - Fm, axis=2)
        dB = np.linalg.norm(Ll - B, axis=2)
        step = np.linalg.norm(Ll - Lb, axis=2)
        carried = band & (a >= 0.9) & (wF > 1e-3) & (wB > 1e-3) & (dB < 0.5 * dF) & (step >= 6.0)
        sel = np.zeros(carried.shape, bool)
        for r in er:
            x0, y0, x1, y1 = r['bbox']
            sel[y0:y1 + 1, x0:x1 + 1] = True
        kill = (carried & sel).astype(np.float32)
        kill = np.maximum(kill, cv2.GaussianBlur(kill, (0, 0), 0.8))
        L[..., 3] = np.clip(L[..., 3] * (1 - kill) + 0.5, 0, 255).astype(np.uint8)
        rec['edge_fix'] = dict(rows=len(er), px=int((kill > 0.5).sum()), how='carried background inside the edge made transparent')
    S3 = np.dstack([S] * 3)
    sr = [r for r in seb.shadow_check(L, S3) if seb.visible('SHADOW', r) == 'x1-x2']
    if sr:
        a = L[..., 3].astype(np.float32) / 255.0
        prod = a > 0.02
        dist = cv2.distanceTransform((~prod).astype(np.uint8), cv2.DIST_L2, 5)
        far = max(12.0, 0.06 * float(np.sqrt(prod.sum())))
        d = 1.0 - S.astype(np.float32) / 255.0
        sel = np.zeros(d.shape, bool)
        for r in sr:
            x0, y0, x1, y1 = r['bbox']
            sel[max(0, y0 - 20):y1 + 21, max(0, x0 - 20):x1 + 21] = True
        ramp = np.clip((dist - (far - 6)) / 6, 0, 1)
        capped = np.where(dist > far - 6, d * (1 - ramp) + np.minimum(d, 0.14) * ramp, d)
        capped = np.where(~prod, np.minimum(capped, 0.44), capped)
        d2 = np.where(sel, capped, d)
        S = np.clip((1 - d2) * 255 + 0.5, 0, 255).astype(np.uint8)
        rec['shadow_fix'] = dict(rows=len(sr), far_px=round(far, 1), how='darkening capped at 0.14 beyond the far distance, 0.44 outside the product (fixes.py shadow_cap)')
    return L, S


def finish_step(c, sid):
    d = W.sdir(c, sid)
    st = c['steps'][sid]
    if st.get('recolour'):
        W.recolour(c, sid)              # from the (finished) source layer
        shutil.copy(os.path.join(d, 'layer.png'), os.path.join(d, 'layer.cut.png'))
        shutil.copy(os.path.join(d, 'shadow.png'), os.path.join(d, 'shadow.cut.png'))
    MAX_BLUR[0] = float(st.get('max_blur', 3.0))
    NO_EDGE[0] = bool(st.get('no_edge_fix'))
    NO_TOE[0] = bool(st.get('true_black'))
    BAND_SHARP[:] = st.get('band_sharp', [0.90, 1.10])
    lp, cp = os.path.join(d, 'layer.png'), os.path.join(d, 'layer.cut.png')
    if not os.path.exists(cp):
        shutil.copy(lp, cp)
    sp, scp = os.path.join(d, 'shadow.png'), os.path.join(d, 'shadow.cut.png')
    if not os.path.exists(scp):
        shutil.copy(sp, scp)
    shutil.copy(cp, lp)                 # measure the context with the cut, not an earlier pass
    shutil.copy(scp, sp)
    L0 = cv2.cvtColor(cv2.imread(cp, cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA).astype(np.float32)
    S = cv2.imread(scp, cv2.IMREAD_UNCHANGED)
    refit_rec = None
    if st.get('refit'):
        L0, S, refit_rec = refit(L0, S, st['refit'])
        cv2.imwrite(sp, S)
    if st.get('drop_dark'):            # a documented fix: a shared edit left part of the old dark tray inside this layer
        J = st['drop_dark']
        x0, y0, x1, y1 = J['box']
        Ls = F.Lstar(np.clip(L0[..., :3], 0, 255).astype(np.uint8))
        bad = np.zeros(Ls.shape, np.uint8)
        bad[y0:y1, x0:x1] = ((Ls[y0:y1, x0:x1] < J['L_max']) & (L0[y0:y1, x0:x1, 3] > 0)).astype(np.uint8)
        bad = cv2.morphologyEx(bad, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        bad = cv2.dilate(bad, np.ones((3, 3), np.uint8)) > 0
        L0 = L0.copy()
        if J.get('mode') == 'inpaint':  # the strip filled from round it (the product above, the surface below): no torn edge
            ctx0 = context(c, sid)
            a_ = L0[..., 3:4] / 255.0
            comp = np.clip(L0[..., :3] * a_ + ctx0['below'] * (1 - a_) + 0.5, 0, 255).astype(np.uint8)
            fill = cv2.inpaint(np.ascontiguousarray(comp), bad.astype(np.uint8), 7, cv2.INPAINT_TELEA).astype(np.float32)
            L0[..., :3] = np.where(bad[..., None], fill, L0[..., :3])
            L0[..., 3] = np.where(bad, np.maximum(L0[..., 3], 0), L0[..., 3])
        else:
            L0[..., 3] = np.where(bad, 0, L0[..., 3])
        J = dict(J, px=int(bad.sum()))
        st = dict(st, _drop_dark=J)
    if st.get('keep_hue'):             # the product's own silhouette by its hue: drops the old neighbours a retake below it replaced
        J = st['keep_hue']
        lab_ = cv2.cvtColor(np.clip(L0[..., :3], 0, 255).astype(np.float32) / 255, cv2.COLOR_RGB2LAB)
        hue = np.degrees(np.arctan2(lab_[..., 2], lab_[..., 1])) % 360
        chroma = np.hypot(lab_[..., 1], lab_[..., 2])
        g = ((hue > J['hue_from']) & (hue < J['hue_to']) & (chroma > J.get('chroma_min', 2.5)) & (L0[..., 3] > 127)).astype(np.uint8)
        g = cv2.morphologyEx(g, cv2.MORPH_OPEN, np.ones((J.get('open', 3),) * 2, np.uint8))
        g = cv2.morphologyEx(g, cv2.MORPH_CLOSE, np.ones((J.get('close', 15),) * 2, np.uint8))
        n_, lb_, st_, _ = cv2.connectedComponentsWithStats(g)
        if n_ > 1:
            g = (lb_ == 1 + int(np.argmax(st_[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
        g = W.fill_holes(g)
        soft = cv2.GaussianBlur(cv2.dilate(g, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 0.8)
        L0 = L0.copy()
        L0[..., 3] = L0[..., 3] * np.clip(soft, 0, 1)
        if J.get('shadow_px'):        # its shadow kept to a contact band round the kept silhouette
            dist = cv2.distanceTransform((1 - g).astype(np.uint8), cv2.DIST_L2, 5)
            S = np.where(dist > J['shadow_px'], 255, S).astype(np.uint8)
            cv2.imwrite(sp, S)
        st = dict(st, _keep_hue=dict(J, px=int(g.sum())))
    recol_rec = None
    if st.get('recolour_ab'):          # a colour fix in code ($0): a*/b* offset measured against the SKU photo (scratch, python3 -I)
        J = st['recolour_ab']
        lab_ = cv2.cvtColor(np.clip(L0[..., :3], 0, 255).astype(np.float32) / 255, cv2.COLOR_RGB2LAB)
        # only the product's own hue: the layer's alpha also holds a little of the textiles round it (the reveal)
        hue = np.degrees(np.arctan2(lab_[..., 2], lab_[..., 1])) % 360
        chroma = np.hypot(lab_[..., 1], lab_[..., 2])
        lo, hi = J.get('hue_from', 92.0), J.get('hue_to', 200.0)
        wgt = np.clip((hue - lo) / 8, 0, 1) * np.clip((hi - hue) / 8, 0, 1) * np.clip((chroma - 2.5) / 2, 0, 1)
        wgt = cv2.GaussianBlur(wgt.astype(np.float32), (0, 0), 1.5)
        lab_[..., 1] += J['da'] * wgt
        lab_[..., 2] += J['db'] * wgt
        L0 = L0.copy()
        L0[..., :3] = np.where(L0[..., 3:4] > 0, cv2.cvtColor(lab_, cv2.COLOR_LAB2RGB) * 255, L0[..., :3])
        recol_rec = dict(J)
    ctx = context(c, sid)
    allow = allowed_alpha(c, sid, L0[..., 3])
    allow_blur = allowed_alpha(c, sid, L0[..., 3], grow=4)
    m0 = measure(ctx, L0, S)
    rec = dict(step=sid, refit=refit_rec, recolour_ab=recol_rec, drop_dark=st.get('_drop_dark'), keep_hue=st.get('_keep_hue'), before=dict(sharp=m0.get('sharp'), grain=m0.get('grain'), p05=m0.get('p05'), plate_p05=ctx['bp']))
    L = L0
    if not NO_TOE[0] and m0.get('p05') is not None and m0['p05'] < ctx['bp'] - 1.5:
        b = ctx['bp'] - 0.8
        t = b + 20.0
        L, n = toe(L, b, t)
        rec['black_toe'] = dict(rule=f'L* < {t:.1f} mapped to {b:.1f} + L*/{t:.1f} x {t - b:.1f} (the plate p0.5 - 0.8)', px=n)
    L, _ = fix_sharp(ctx, L, S, allow, rec, allow_blur)
    L, _ = fix_grain(ctx, L, S, rec)
    m = measure(ctx, L, S)
    if not inband(m.get('sharp'), BAND_SHARP):
        L, _ = fix_sharp(ctx, L, S, allow, rec, allow_blur)
        L, _ = fix_grain(ctx, L, S, rec)
        m = measure(ctx, L, S)
    if not NO_TOE[0] and m.get('p05') is not None and m['p05'] < ctx['bp'] - 1.5:     # the sharpen can dip the black again
        b = ctx['bp'] - 0.8
        L, n = toe(L, b, b + 20.0)
        m = measure(ctx, L, S)
    a8 = np.clip(L[..., 3] + 0.5, 0, 255).astype(np.uint8)
    a8[~allow_blur] = 0
    out = np.dstack([np.clip(L[..., :3] + 0.5, 0, 255).astype(np.uint8), a8])
    out, S = edge_shadow_fix(ctx, out, S, rec)
    if rec.get('edge_fix'):            # the choke can soften the edge: one more sharp pass, then the edge test again
        Lr, _ = fix_sharp(ctx, out.astype(np.float32), S, allow, rec, allow_blur)
        Lr, _ = fix_grain(ctx, Lr, S, rec)
        out = np.dstack([np.clip(Lr[..., :3] + 0.5, 0, 255), np.clip(Lr[..., 3] + 0.5, 0, 255)]).astype(np.uint8)
        e1 = rec.pop('edge_fix')
        out, S = edge_shadow_fix(ctx, out, S, rec)
        rec['edge_fix'] = [e1] + ([rec.pop('edge_fix')] if rec.get('edge_fix') else [])
        m = measure(ctx, out.astype(np.float32), S)
    cv2.imwrite(sp, S)
    cv2.imwrite(lp, cv2.cvtColor(out, cv2.COLOR_RGBA2BGRA))
    if st.get('lamp'):
        import wheel_fb128_lamp as LAMP  # noqa: E402
        rec['lamp'] = LAMP.light(c, sid, out, S, st['lamp'])
        # the lit shade is flatter: its grain and edge measured again and brought back into the bands
        Ll = cv2.cvtColor(cv2.imread(lp, cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA).astype(np.float32)
        Ll, _ = fix_grain(ctx, Ll, S, rec)
        Ll, m = fix_sharp(ctx, Ll, S, allow, rec, allow_blur)
        out = np.dstack([np.clip(Ll[..., :3] + 0.5, 0, 255), np.clip(Ll[..., 3] + 0.5, 0, 255)]).astype(np.uint8)
        e0 = rec.pop('edge_fix', None)
        out, S = edge_shadow_fix(ctx, out, S, rec)       # the lit shade against the wall: the carried edge once more
        if rec.get('edge_fix'):
            rec['edge_fix_after_lamp'] = rec.pop('edge_fix')
        if e0:
            rec['edge_fix'] = e0
        cv2.imwrite(sp, S)
        cv2.imwrite(lp, cv2.cvtColor(out, cv2.COLOR_RGBA2BGRA))
    # the last settle: the edge choke and the lamp can move BLACK and GRAIN again
    m = measure(ctx, out.astype(np.float32), S)
    if (not NO_TOE[0] and m.get('p05') is not None and m['p05'] < ctx['bp'] - 1.5) or not inband(m.get('grain'), BAND_GRAIN):
        Lr = out.astype(np.float32)
        if not NO_TOE[0] and m.get('p05') is not None and m['p05'] < ctx['bp'] - 1.5:
            b = ctx['bp'] - 0.8
            Lr, n = toe(Lr, b, b + 20.0)
            rec['black_toe_final'] = n
        Lr, m = fix_grain(ctx, Lr, S, rec)
        out = np.dstack([np.clip(Lr[..., :3] + 0.5, 0, 255), np.clip(Lr[..., 3] + 0.5, 0, 255)]).astype(np.uint8)
        cv2.imwrite(lp, cv2.cvtColor(out, cv2.COLOR_RGBA2BGRA))
        m = measure(ctx, out.astype(np.float32), S)
    # colour drift of the product core (the fix is a finish, not a recolour)
    core = (cv2.distanceTransform((L0[..., 3] >= 250).astype(np.uint8), cv2.DIST_L2, 5) > 3)
    if core.any():
        l0 = cv2.cvtColor(np.clip(L0[..., :3], 0, 255).astype(np.uint8), cv2.COLOR_RGB2LAB).astype(np.float32)[core].mean(0)
        l1 = cv2.cvtColor(out[..., :3], cv2.COLOR_RGB2LAB).astype(np.float32)[core].mean(0)
        sc = np.array([100 / 255, 1, 1])
        rec['core_mean_dE76'] = round(float(np.linalg.norm((l1 - l0) * sc)), 2)
    rec['alpha_px_before'] = int((L0[..., 3] > 0).sum())
    rec['alpha_px_after'] = int((a8 > 0).sum())
    rec['after'] = dict(sharp=m.get('sharp'), grain=m.get('grain'), p05=m.get('p05'))
    for k in ('before', 'after'):
        rec[k] = {kk: (round(v, 3) if isinstance(v, float) else v) for kk, v in rec[k].items()}
    json.dump(rec, open(os.path.join(d, 'finish.json'), 'w'), indent=1)
    print(f"{sid:20s} sharp {rec['before'].get('sharp')} -> {rec['after'].get('sharp')}  grain {rec['before'].get('grain')} -> "
          f"{rec['after'].get('grain')}  p05 {rec['before'].get('p05')} -> {rec['after'].get('p05')} (plate {round(ctx['bp'], 2)})  "
          f"dE {rec.get('core_mean_dE76')}", flush=True)
    return rec


def main():
    c = W.load_cfg(sys.argv[1])
    steps = sys.argv[2].split(',') if len(sys.argv) > 2 else None
    defaults = [k for k in W.order(c) if os.path.exists(os.path.join(W.sdir(c, k), 'layer.png'))]
    options = [k for k, v in c['steps'].items() if v['kind'] != 'default' and not v.get('recolour')
               and os.path.exists(os.path.join(W.sdir(c, k), 'layer.png'))]
    recol = [k for k, v in c['steps'].items() if v.get('recolour') and os.path.exists(os.path.join(W.sdir(c, k), 'layer.png'))]
    todo = defaults + options + recol      # defaults bottom-up first: the options are measured over the finished stack
    for k in todo:
        if steps and k not in steps:
            continue
        finish_step(c, k)


if __name__ == '__main__':
    main()
