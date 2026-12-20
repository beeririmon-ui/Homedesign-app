"""fix_mc3.py: FB130 modern-country master, round 3 part A2: the QA round-2 fix list ($0, code only), replayable.
Each listed step starts from <step>/r2/ (the files QA re-checked in round 2), the scripts/render/fb130_mc/post_r3.json list is
applied in order, and the result is written to the top-level <step>/ files and snapshotted to <step>/r3/. Records go to
<step>/post130.json (appended). Nothing is published: the r3 files wait for re-QA.

  drop_islands  every alpha component (8-connected, alpha > 0) not connected to the main body is dropped (alpha 0); with
                json.frame_lines, also the 1-px lines on the layer's bbox edges (the cut box frame) where the pixel one step
                inward has alpha 0 or alpha <= json.frame_alpha_max and the line pixel itself is <= json.frame_alpha_max, i.e.
                a frame line that touches the body only at a corner. Colour and shadow untouched (straight alpha).
  gauze_refill  the strip a bedding option was filled from the default (fix_mc2 fill_default: json.region = the throw's
                opened support, as fill_default rebuilt it) refilled from the option's OWN pixels: texture = the option's
                opaque pixels json.offsets px away (first offset whose source is opaque and outside the region), high-passed
                at json.sigma; tone = the local low-pass of the option's opaque pixels outside the region (normalised
                convolution, json.sigma), capped at the ring's own tone (json.cap_dl L* above the ring's p50 is never
                exceeded); blended over json.feather px at the region edge. Alpha unchanged.
  gauze_texture inside json.polys the high-pass of the layer is replaced by the high-pass of the option's own pixels at
                json.dx, json.dy (the gauze drape beside the corner), at json.amp x its amplitude; the low-pass (the corner's
                shading) is kept; feathered json.feather px. Alpha unchanged.
  drop_carried  inside json.box, the alpha of a default layer goes to 0 where its colour is the layer under it (json.under,
                dE76 < json.de): pieces of the lower textile the cut carried (the MB1 throw's far-left tip wedge and the 1-px
                vertical seam, which show as default linen over the gauze option). Colour and shadow untouched.
  wedge_clean   inside json.box, pixels whose L* differs from the local median of the option (json.k px) by more than
                json.dl take that median, blended 1 px (a grey wedge / seam at a fill tip). Alpha unchanged.
usage: HD_SCRATCH=... python3 fix_mc3.py r3 <MB0|MB1> <step,...>
"""
from __future__ import annotations

import json
import os
import shutil
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
for sub in ('fb130', 'fb130_r2'):
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), sub))
import wheel_fb128 as W  # noqa: E402
import post130 as P  # noqa: E402
import fix130 as F0  # noqa: E402

LIST = os.path.join(HERE, 'post_r3.json')


def _done(d, L, S, name, J, **info):
    F0._save(d, L, S, True)
    F0._upd_cut(d, L, S)
    P.record(d, dict(fix=name, round='r3', opts=J, **info))
    print(os.path.basename(d), name, info)


def _Lstar(bgr):
    return cv2.cvtColor(np.ascontiguousarray(bgr[..., :3]), cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32) * (100.0 / 255.0)


def main_component(a):
    n, lb, st, _ = cv2.connectedComponentsWithStats((a > 0).astype(np.uint8), connectivity=8)
    if n <= 1:
        return np.zeros(a.shape, bool), lb, st
    return lb == (1 + int(np.argmax(st[1:, 4]))), lb, st


def drop_islands_arr(a, frame_lines=False, frame_alpha_max=70):
    """returns the new alpha and the number of dropped px (shared with scripts/render/halo_scan.py)"""
    a = a.copy()
    n0 = int((a > 0).sum())
    if frame_lines:
        ys, xs = np.nonzero(a)
        if len(xs):
            x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
            for (line, inward) in (((slice(None), x0), (slice(None), x0 + 1)), ((slice(None), x1), (slice(None), x1 - 1)),
                                   ((y0, slice(None)), (y0 + 1, slice(None))), ((y1, slice(None)), (y1 - 1, slice(None)))):
                ln, iw = a[line], a[inward]
                sel = (ln > 0) & (ln <= frame_alpha_max) & ((iw == 0) | (iw <= frame_alpha_max))
                if sel.sum() >= 8:                    # a straight run, not a single antialias pixel
                    v = ln.copy()
                    v[sel] = 0
                    a[line] = v
    m, _, _ = main_component(a)
    a[~m] = 0
    return a, n0 - int((a > 0).sum())


def drop_islands(c, sid, J):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    a, n = drop_islands_arr(L[..., 3], J.get('frame_lines', False), J.get('frame_alpha_max', 70))
    L[..., 3] = a
    _done(d, L, S, 'drop_islands', J, dropped_px=n)


def _region(c, J, shape):
    """fix_mc2 fill_default's region for json.region = {default, upper, grow, box}: the upper step's qa1 support where its
    round-2 alpha fell by more than 8 (what the trim opened), grown, where the option's qa1 alpha < 250, inside the default"""
    R = J['region']
    rd = lambda s, sub, fn='layer.png': cv2.imread(os.path.join(W.sdir(c, s), sub, fn), cv2.IMREAD_UNCHANGED)
    H = np.zeros(shape, bool)
    for k in R['upper']:
        q = rd(k, 'qa1')[..., 3].astype(int)
        op = (q > 0) & (rd(k, 'r2')[..., 3].astype(int) < q - 8)
        g = int(R.get('grow', 3))
        H |= cv2.dilate(op.astype(np.uint8), np.ones((2 * g + 1,) * 2, np.uint8)) > 0
    H &= rd(R['option'], 'qa1')[..., 3] < 250
    H &= rd(R['default'], '')[..., 3] > 0
    x0, y0, x1, y1 = R['box']
    bm = np.zeros(shape, bool)
    bm[y0:y1, x0:x1] = True
    H &= bm
    for pg in R.get('exclude_polys', []):
        m = np.zeros(shape, np.uint8)
        cv2.fillPoly(m, [np.int32(pg)], 1)
        H &= ~(cv2.dilate(m, np.ones((2 * R.get('exclude_grow', 8) + 1,) * 2, np.uint8)) > 0)
    return H


def _ncblur(img, w, sig):
    num = cv2.GaussianBlur(img * w[..., None], (0, 0), sig)
    den = cv2.GaussianBlur(w, (0, 0), sig)
    return num / np.maximum(den, 1e-4)[..., None], den


def gauze_refill(c, sid, J):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    H = _region(c, J, L.shape[:2])
    rgb = L[..., :3].astype(np.float32)
    good = ((L[..., 3] == 255) & ~(cv2.dilate(H.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)).astype(np.float32)
    sig = J.get('sigma', 18)
    lp_good, den = _ncblur(rgb, good, sig)
    lp_wide, _ = _ncblur(rgb, good, 3 * sig)
    t = np.clip(den / 0.25, 0, 1)[..., None]
    tone = lp_good * t + lp_wide * (1 - t)
    hp = rgb - cv2.GaussianBlur(rgb, (0, 0), sig)          # the gauze's own crinkle and grain
    hp_ok = good * (cv2.erode(good, np.ones((2 * int(sig) + 1,) * 2, np.uint8)) > 0)  # high-pass not polluted by the hole
    tex = np.zeros_like(rgb)
    have = np.zeros(H.shape, bool)
    ys, xs = np.nonzero(H)
    for dy, dx in J['offsets']:
        sy, sx = np.clip(ys + dy, 0, H.shape[0] - 1), np.clip(xs + dx, 0, H.shape[1] - 1)
        ok = (~have[ys, xs]) & (hp_ok[sy, sx] > 0)
        tex[ys[ok], xs[ok]] = hp[sy[ok], sx[ok]]
        have[ys[ok], xs[ok]] = True
    new = tone + tex * J.get('amp', 1.0)
    # no lift: the refilled strip's local tone never above the ring of real gauze around it (+ cap_dl L*)
    ring = (cv2.dilate(H.astype(np.uint8), np.ones((41, 41), np.uint8)) > 0) & ~H & (good > 0)
    Lring = float(np.percentile(_Lstar(L)[ring], 50))
    Lnew = _Lstar(np.clip(new + 0.5, 0, 255).astype(np.uint8))
    Ltone = _Lstar(np.clip(tone + 0.5, 0, 255).astype(np.uint8))
    over = np.clip(Ltone - (Lring + J.get('cap_dl', 2.0)), 0, None)
    scale = np.where(over > 0, (Ltone - over) / np.maximum(Ltone, 1), 1.0)[..., None]
    new = new * scale
    w = cv2.GaussianBlur(H.astype(np.float32), (0, 0), J.get('feather', 2.0))
    w = np.where(H, np.maximum(w, 0.5), w)
    w = np.where(H, np.clip(0.5 + cv2.distanceTransform(H.astype(np.uint8), cv2.DIST_L2, 5) / (2 * J.get('feather', 2.0)), 0, 1), w)
    w = (w * (L[..., 3] > 0))[..., None]
    out = rgb * (1 - w) + new * w
    L[..., :3] = np.clip(out + 0.5, 0, 255).astype(np.uint8)
    Lfin = _Lstar(L)
    _done(d, L, S, 'gauze_refill', J, px=int(H.sum()), no_tex_px=int((H & ~have).sum()), ring_L50=round(Lring, 2),
          strip_L50_before=None, strip_L50_after=round(float(np.percentile(Lfin[H], 50)), 2))


def gauze_texture(c, sid, J):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    m = np.zeros(L.shape[:2], np.uint8)
    for pg in J['polys']:
        cv2.fillPoly(m, [np.int32(pg)], 1)
    rgb = L[..., :3].astype(np.float32)
    sig = J.get('sigma', 6)
    lp = cv2.GaussianBlur(rgb, (0, 0), sig)
    hp = rgb - lp
    dx, dy = J['dx'], J['dy']
    M = np.float32([[1, 0, dx], [0, 1, dy]])   # out(x, y) = hp(x + dx, y + dy)
    src = cv2.warpAffine(hp, M, (L.shape[1], L.shape[0]), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
    srca = cv2.warpAffine(L[..., 3], M, (L.shape[1], L.shape[0]), flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP)
    srcm = cv2.warpAffine(m, M, (L.shape[1], L.shape[0]), flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP)
    ok = (srca == 255) & (srcm == 0)
    new = lp + src * J.get('amp', 1.0)
    w = cv2.GaussianBlur(m.astype(np.float32), (0, 0), J.get('feather', 4))
    w = np.where(m > 0, np.clip(0.5 + cv2.distanceTransform(m, cv2.DIST_L2, 5) / (2 * J.get('feather', 4)), 0, 1), w)
    w = (w * ok * (L[..., 3] > 0))[..., None]
    L[..., :3] = np.clip(rgb * (1 - w) + new * w + 0.5, 0, 255).astype(np.uint8)
    _done(d, L, S, 'gauze_texture', J, px=int(m.sum()), src_ok=round(float(ok[m > 0].mean()), 3))


def wedge_clean(c, sid, J):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    x0, y0, x1, y1 = J['box']
    k = J.get('k', 9) | 1
    sub = L[y0:y1, x0:x1, :3].copy()
    med = cv2.medianBlur(sub, k)
    dl = np.abs(_Lstar(sub) - _Lstar(med))
    sel = (dl > J.get('dl', 6)) & (L[y0:y1, x0:x1, 3] > 0)
    w = cv2.GaussianBlur(sel.astype(np.float32), (0, 0), 1.0)
    w = np.maximum(w, sel)[..., None]
    L[y0:y1, x0:x1, :3] = np.clip(sub * (1 - w) + med * w + 0.5, 0, 255).astype(np.uint8)
    _done(d, L, S, 'wedge_clean', J, px=int(sel.sum()))


def drop_carried(c, sid, J):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    U = cv2.imread(os.path.join(W.sdir(c, J['under']), 'layer.png'), cv2.IMREAD_UNCHANGED)
    lab = lambda X: cv2.cvtColor(np.ascontiguousarray(X[..., :3]), cv2.COLOR_BGR2LAB).astype(np.float32) * (100.0 / 255.0)
    de = np.sqrt(((lab(L) - lab(U)) ** 2).sum(2))
    x0, y0, x1, y1 = J['box']
    m = np.zeros(de.shape, bool)
    m[y0:y1, x0:x1] = True
    sel = m & (L[..., 3] > 0) & (U[..., 3] == 255) & (de < J.get('de', 6))
    L[..., 3][sel] = 0
    a, n = drop_islands_arr(L[..., 3])
    L[..., 3] = a
    _done(d, L, S, 'drop_carried', J, px=int(sel.sum()), islands_px=n)


REG = {'drop_carried': drop_carried, 'drop_islands': drop_islands, 'gauze_refill': gauze_refill, 'gauze_texture': gauze_texture, 'wedge_clean': wedge_clean}


def replay_r3(c, fr, sid):
    d = W.sdir(c, sid)
    src = os.path.join(d, 'r2')
    for fn in os.listdir(src):
        if os.path.isfile(os.path.join(src, fn)):
            shutil.copy2(os.path.join(src, fn), os.path.join(d, fn))
    for name, J in json.load(open(LIST))[fr][sid]:
        REG[name](c, sid, J)
    out = os.path.join(d, 'r3')
    os.makedirs(out, exist_ok=True)
    for fn in ('layer.png', 'shadow.png', 'layer.cut.png', 'shadow.cut.png', 'cut.json', 'post130.json'):
        if os.path.exists(os.path.join(d, fn)):
            shutil.copy2(os.path.join(d, fn), os.path.join(out, fn))


def main():
    cmd, fr = sys.argv[1], sys.argv[2]
    c = W.load_cfg(os.path.join(W.SCR, 'fb130/master-mc', fr, 'cfg.json'))
    if cmd == 'r3':
        for sid in sys.argv[3].split(','):
            replay_r3(c, fr, sid)


if __name__ == '__main__':
    main()
