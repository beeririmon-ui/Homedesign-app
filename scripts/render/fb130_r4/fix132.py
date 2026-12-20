"""fix132.py: FB130 round 4, part B: the QA round-3 fix list in code ($0), replayable from the cfg. Extends
scripts/render/fb130_r3/fix131.py (same 'run' and 'one' commands, same cfg 'post130' / 'post_finish' lists) with:

  edge_rebuild a textile's top outline rebuilt across json.x0..json.x1: the outline y(x) is the straight line between the
               layer's own top edge at the two anchor columns (json.x0, json.x1; first alpha > 127 from json.y_top), bowed up
               by json.arc px (a pillow top is convex); inside json.y_top..json.y_bot the alpha is the 1-px anti-aliased coverage
               below y(x) (json.soft px ramp; above it 0: the clip notch, the orphan stub and the wall bits go; below it 255: the notch is filled).
               Newly opaque pixels take the colour of the same column below the fill (mirrored, so the weave carries), or with
               json.inpaint (px) a Telea inpaint from the pillow round them plus the weave of the rows json.grain_dy below;
               0.6 px blur on them; the shadow under newly transparent pixels goes (255)
  cable_line   a thin hanging cable kept as its line only: inside json.box the centre c(y) is a least-squares line through
               the per-row centroid of the dark pixels (L* < json.dark_L) within json.win px of json.x_guess; the alpha is kept
               only where |x - c(y)| <= json.half (+0.8 px feather), everything else in the box (flecks, rail boxes, light strip,
               foot fragment) goes, and so does the shadow beyond json.shadow_r px of the line
  head_clean   the head of a bed read whole without the pillow and toy rows: inside json.poly (canvas px), above the bed's back
               edge y_e(x) (json.edge: a polyline, the plate's mattress/duvet back edge) the alpha goes (the plate headboard and
               wall show) and the shadow goes; below it the alpha is 255 and the colour is copied along the textile's stripe
               direction (json.dir [dx, dy], or [[x, dx, dy], ...] interpolated in x; measured by a structure tensor on the clean sheet
               below, pointing down the stripes) from
               the first pixel outside the poly that is opaque and below the edge, so the stripes and the weave continue; a
               json.feather px blend at the poly boundary; json.soft px: the back edge's alpha ramp; json.blur px on the fill (the layer's own defocus there); json.shade_x1:
               left of it the copy takes the plate's shading (plate luma at the pixel / at its source, clamped 0.8-1.2);
               json.lowpass (sigma px): seamless mode, the fill's low-pass colour is inpainted (Telea, json.inpaint_r) from the
               good pixels round it and only the high-pass (stripes, weave) is copied along the stripe direction; with
               json.plate_base (a box) the low-pass is instead the plate's own mattress (blurred json.plate_sigma) x the
               per-channel gain of the layer's sheet over the plate in that box; with json.low_dir the low-pass is the
               inverse-square-distance mix of the two sources, down the stripes and along json.low_dir (the back edge);
               json.lip [[t, f], ...]: the fill x f(t), t px below the edge (the sheet's darker lip at the headboard);
               json.feather 0: no blend with the old pixels (the fragments' dark rims would show); json.clean_polys: there
               the old pixels are clean textile and blend into the fill over json.feather_clean px from the poly boundary
  relight      the light row (light.png) re-made from the current layer: wheel_fb128_lamp.light's light-row half only (the
               shade mask of the layer, the sconce wash / floor glow per shade piece, the cfg 'lamp' strength and colour); the
               layer is not lit again (its shade is already lit); json may override the cfg 'lamp' keys
usage: HD_SCRATCH=... python3 fix132.py r4 <cfg> <step,...> (qa3 + cfg post_r4)  |  run <cfg> <step,...>  |  one <cfg> <step> <fix> '<json>'
"""
from __future__ import annotations

import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'fb130'))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'fb130_r2'))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'fb130_r3'))
import wheel_fb128 as W  # noqa: E402
import post130 as P  # noqa: E402
import fix130 as F0  # noqa: E402
import fix131 as F1  # noqa: E402


def _top(a, x, y0, y1):
    col = np.nonzero(a[y0:y1, x] > 127)[0]
    return y0 + int(col[0]) if len(col) else y1


def edge_rebuild(c, sid, J, cut=True):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    a = L[..., 3]
    x0, x1, yt, yb = J['x0'], J['x1'], J['y_top'], J['y_bot']
    ya, yz = _top(a, x0, yt, yb), _top(a, x1, yt, yb)
    out = L[..., :3].copy()
    na = a.astype(np.float32).copy()
    newly = np.zeros(a.shape, bool)
    gone = 0
    for x in range(x0 + 1, x1):
        t = (x - x0) / (x1 - x0)
        ye = ya + (yz - ya) * t - J.get('arc', 0) * np.sin(np.pi * t)
        ys = np.arange(yt, yb, dtype=np.float32)
        sw = float(J.get('soft', 1.0))      # the edge ramp width in px (the pillow's own edge is soft, not a 1-px cut)
        cov = np.clip((ys - ye) / sw + 0.5, 0, 1) * 255
        old = na[yt:yb, x].copy()
        nw = (cov > 127) & (old <= 127)
        newly[yt:yb, x] = nw
        gone += int(((cov < 128) & (old > 127)).sum())
        na[yt:yb, x] = cov
        src = np.nonzero(a[int(ye) + 1:yb + 40, x] == 255)[0]
        if len(src) and nw.any():
            s0 = int(ye) + 1 + int(src[0])          # the first fully opaque pixel below the fill
            span = max(min(int(src[-1]) - int(src[0]) + 1, 12), 1)
            for yy in np.nonzero(nw)[0] + yt:
                k = (s0 - yy) % span
                out[yy, x] = L[s0 + k, x, :3]
    if J.get('inpaint'):         # the fill from the pillow round it (left, right, below), so no flat block shows
        bx0, by0, bx1, by1 = x0 - 12, yt, x1 + 12, yb + 12
        sub = np.ascontiguousarray(out[by0:by1, bx0:bx1])
        unk = (newly[by0:by1, bx0:bx1] | (a[by0:by1, bx0:bx1] < 128)).astype(np.uint8)
        ip = cv2.inpaint(sub, unk, J['inpaint'], cv2.INPAINT_TELEA)
        nm = newly[by0:by1, bx0:bx1]
        sub[nm] = ip[nm]
        if J.get('grain_dy'):    # the weave carried from the rows below
            src = out[by0 + J['grain_dy']:by1 + J['grain_dy'], bx0:bx1].astype(np.float32)
            hp = src - cv2.GaussianBlur(src, (0, 0), 1.5)
            sub[nm] = np.clip(sub[nm].astype(np.float32) + hp[nm], 0, 255).astype(np.uint8)
        out[by0:by1, bx0:bx1] = sub
    bl = cv2.GaussianBlur(out, (0, 0), 0.6)
    out[newly] = bl[newly]
    L[..., :3] = out
    L[..., 3] = np.clip(na + 0.5, 0, 255).astype(np.uint8)
    S[(L[..., 3] == 0) & (a > 0)] = 255
    F0._save(d, L, S, cut)
    F0._upd_cut(d, L, S)
    P.record(d, dict(fix='edge_rebuild', opts=J, anchors=[[x0, ya], [x1, yz]], newly_px=int(newly.sum()), gone_px=gone))
    print(sid, 'edge_rebuild anchors', (x0, ya), (x1, yz), 'filled', int(newly.sum()), 'dropped', gone)


def cable_line(c, sid, J, cut=True):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    x0, y0, x1, y1 = J['box']
    lab = W.lab(np.ascontiguousarray(L[..., :3]))[..., 0]
    a = L[..., 3]
    g, w = J['x_guess'], J.get('win', 6)
    ys, cs = [], []
    for y in range(y0, y1):
        xs = np.arange(g - w, g + w + 1)
        m = (a[y, xs] > 127) & (lab[y, xs] < J.get('dark_L', 50))
        if m.sum() >= 2:
            ys.append(y)
            cs.append(float(xs[m].mean()))
    k, b = np.polyfit(np.array(ys, np.float64), np.array(cs, np.float64), 1)
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    dist = np.abs(xx - (k * yy + b))
    half = J.get('half', 2.5)
    keep = np.clip(half + 0.8 - dist, 0, 1) if J.get('feather', True) else (dist <= half).astype(np.float64)
    box = np.zeros(a.shape, bool)
    box[y0:y1, x0:x1] = True
    A = a.astype(np.float32)
    dropped = int(((A > 0) & (keep == 0) & box).sum())
    A = np.where(box, A * keep, A)
    L[..., 3] = np.clip(A + 0.5, 0, 255).astype(np.uint8)
    S[box & (dist > J.get('shadow_r', 4))] = 255
    F0._save(d, L, S, cut)
    F0._upd_cut(d, L, S)
    P.record(d, dict(fix='cable_line', opts=J, line=[round(float(k), 5), round(float(b), 2)], rows=len(ys), dropped_px=dropped))
    print(sid, 'cable_line x = %.4f y + %.1f' % (k, b), 'rows', len(ys), 'dropped', dropped)


def head_clean(c, sid, J, cut=True):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    H, Wd = L.shape[:2]
    m = np.zeros((H, Wd), np.uint8)
    cv2.fillPoly(m, [np.int32(J['poly'])], 1)
    ex = np.array([p[0] for p in J['edge']], np.float64)
    ey = np.array([p[1] for p in J['edge']], np.float64)
    ye = np.interp(np.arange(Wd), ex, ey)
    yy, xx = np.mgrid[0:H, 0:Wd]
    below = yy >= ye[None, :]
    a = L[..., 3]
    good = (m == 0) & (a == 255) & below
    dj = J['dir']
    if isinstance(dj[0], (int, float)):
        dj = [[0, dj[0], dj[1]], [Wd, dj[0], dj[1]]]
    dxs = np.interp(np.arange(Wd), [q[0] for q in dj], [q[1] for q in dj])
    dys = np.interp(np.arange(Wd), [q[0] for q in dj], [q[2] for q in dj])
    nn = np.hypot(dxs, dys)
    dxs, dys = dxs / nn, dys / nn
    out = L[..., :3].copy()
    SRC = {}
    below_c = yy >= ye[None, :] - 1.0         # the colour also on the anti-aliased row just above the edge
    ys, xs = np.nonzero((m > 0) & below_c)
    miss = 0
    for y, x in zip(ys, xs):
        dx, dy = dxs[x], dys[x]
        for t in range(1, J.get('reach', 160)):
            sx, sy = int(round(x + dx * t)), int(round(y + dy * t))
            if not (0 <= sx < Wd and 0 <= sy < H):
                break
            if good[sy, sx]:
                out[y, x] = L[sy, sx, :3]
                SRC[(y, x)] = (sy, sx)
                break
        else:
            miss += 1
    fillm = (m > 0) & below_c
    if J.get('lowpass'):         # seamless: the low-pass colour inpainted from the good pixels round the fill (sheet left,
        # sheet below, duvet right), the copy along the stripes only gives the high-pass (stripes and weave)
        sg = float(J['lowpass'])
        gf = good.astype(np.float32)
        rgb = L[..., :3].astype(np.float32)
        lp = cv2.GaussianBlur(rgb * gf[..., None], (0, 0), sg) / np.maximum(cv2.GaussianBlur(gf, (0, 0), sg), 1e-3)[..., None]
        hp_src = rgb - lp
        hp = np.zeros_like(rgb)
        for (y, x), (sy, sx) in SRC.items():
            hp[y, x] = hp_src[sy, sx]
        ys_, xs_ = np.nonzero(fillm)
        bx0, by0 = max(int(xs_.min()) - 30, 0), max(int(ys_.min()) - 30, 0)
        bx1, by1 = min(int(xs_.max()) + 31, Wd), min(int(ys_.max()) + 31, H)
        full = np.zeros_like(rgb)
        if J.get('low_dir'):     # the low-pass by inverse-square distance from two sources: down the stripes (json.dir) and
            # along the bed's back edge (json.low_dir, e.g. leftwards to the clean sheet by the headboard)
            ldx, ldy = J['low_dir']
            ln = np.hypot(ldx, ldy)
            ldx, ldy = ldx / ln, ldy / ln
            for (y, x), (sy, sx) in SRC.items():
                t1 = np.hypot(sx - x, sy - y)
                w1 = 1.0 / max(t1, 1) ** 2
                acc = lp[sy, sx] * w1
                ws = w1
                for t in range(1, J.get('reach', 160) * 3):
                    qx, qy = int(round(x + ldx * t)), int(round(y + ldy * t))
                    if not (0 <= qx < Wd and 0 <= qy < H):
                        break
                    if good[qy, qx]:
                        w2 = 1.0 / t ** 2
                        acc = acc + lp[qy, qx] * w2
                        ws += w2
                        break
                full[y, x] = acc / ws
            fm = fillm.astype(np.float32)            # a normalised blur (inside the fill only: no dark rim from outside)
            sg2 = J.get('low_smooth', 3)
            full = cv2.GaussianBlur(full * fm[..., None], (0, 0), sg2) / np.maximum(cv2.GaussianBlur(fm, (0, 0), sg2), 1e-3)[..., None]
        elif J.get('plate_base'):  # the low-pass from the plate's own mattress (its back edge, corner and light), x the gain of
            # the layer's sheet over the plate in json.plate_base (a box of good sheet pixels), per channel, medians
            pl = cv2.resize(cv2.imread(W.X(c['plate'])), (Wd, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
            pl = cv2.GaussianBlur(pl, (0, 0), J.get('plate_sigma', 2.5))
            gx0, gy0, gx1, gy1 = J['plate_base']
            gm = good[gy0:gy1, gx0:gx1]
            gain = np.median(lp[gy0:gy1, gx0:gx1][gm], 0) / np.maximum(np.median(pl[gy0:gy1, gx0:gx1][gm], 0), 1)
            full = pl * gain[None, None, :]
            P.record(d, dict(fix='head_clean.plate_gain', gain=[round(float(v), 4) for v in gain]))
        else:
            unk = (~good[by0:by1, bx0:bx1]).astype(np.uint8)
            low = cv2.inpaint(np.clip(lp[by0:by1, bx0:bx1] + 0.5, 0, 255).astype(np.uint8), unk, J.get('inpaint_r', 9), cv2.INPAINT_TELEA)
            low = cv2.GaussianBlur(low.astype(np.float32), (0, 0), J.get('low_smooth', 3))
            full[by0:by1, bx0:bx1] = low
        newc = np.clip(full + hp * J.get('hp_gain', 1.0) + 0.5, 0, 255).astype(np.uint8)
        out[fillm] = newc[fillm]
    if J.get('lip'):             # the sheet's darker lip at the back edge (measured on the clean sheet by the headboard):
        # x lip(t), t = px below the edge, interpolated from json.lip [[t, factor], ...]
        tt = (yy - ye[None, :]).astype(np.float32)
        f_ = np.interp(tt, [q[0] for q in J['lip']], [q[1] for q in J['lip']]).astype(np.float32)
        o2 = out.astype(np.float32) * f_[..., None]
        out[fillm] = np.clip(o2[fillm] + 0.5, 0, 255).astype(np.uint8)
    if J.get('shade_x1'):        # the plate's own shading (the headboard's shade near the back edge) moved onto the copy:
        # x the ratio of the plate luma at the pixel to the plate luma at its source, on the mattress top left of json.shade_x1
        pl = cv2.resize(cv2.imread(W.X(c['plate'])), (Wd, H), interpolation=cv2.INTER_LANCZOS4)
        pg = cv2.GaussianBlur(cv2.cvtColor(pl, cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 3)
        for (y, x), (sy, sx) in SRC.items():
            if x < J['shade_x1']:
                r = float(np.clip(pg[y, x] / max(pg[sy, sx], 1), J.get('shade_min', 0.8), J.get('shade_max', 1.2)))
                out[y, x] = np.clip(out[y, x].astype(np.float32) * r, 0, 255).astype(np.uint8)
    if J.get('blur'):
        bl = cv2.GaussianBlur(out, (0, 0), J['blur'])
        out[fillm] = bl[fillm]
    sw = float(J.get('soft', 1.0))          # the back edge's ramp width in px
    na = np.where(m > 0, np.clip((yy - ye[None, :]) / sw + 0.5, 0, 1) * 255, a.astype(np.float32))
    # feather: blend the new layer into the old over json.feather px inside the poly boundary (not along the bed edge)
    f = J.get('feather', 3)
    dist = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    wgt = np.clip(dist / max(f, 1), 0, 1) if f > 0 else (m > 0).astype(np.float32)
    if J.get('clean_polys'):     # where the old pixels are clean sheet/duvet (no fragment), a wide blend from the old into
        # the fill (json.feather_clean px from the poly boundary), so no seam shows where the fill meets the clean textile
        cm = np.zeros((H, Wd), np.uint8)
        for pg in J['clean_polys']:
            cv2.fillPoly(cm, [np.int32(pg)], 1)
        wc = np.clip(dist / max(J.get('feather_clean', 20), 1), 0, 1)
        wgt = np.where((cm > 0) & (m > 0), wc, wgt)
    old = np.dstack([L[..., :3].astype(np.float32), a.astype(np.float32)])
    new = np.dstack([out.astype(np.float32), na.astype(np.float32)])
    mix = old + (new - old) * wgt[..., None]
    # the bed edge itself stays crisp: where the new alpha is 0 the old alpha is not blended back in beyond the feather band
    L2 = np.clip(mix + 0.5, 0, 255).astype(np.uint8)
    Sn = S.copy()
    Sn[(m > 0) & ~below] = 255
    Sn = np.clip(S.astype(np.float32) + (Sn.astype(np.float32) - S) * wgt + 0.5, 0, 255).astype(np.uint8)
    F0._save(d, L2, Sn, cut)
    F0._upd_cut(d, L2, Sn)
    P.record(d, dict(fix='head_clean', opts=J, filled_px=int(fillm.sum()), cleared_px=int(((m > 0) & ~below & (a > 0)).sum()), miss=miss))
    print(sid, 'head_clean filled', int(fillm.sum()), 'cleared', int(((m > 0) & ~below & (a > 0)).sum()), 'miss', miss)


def relight(c, sid, J, cut=False):
    import wheel_fb128_lamp as LAMP
    d = W.sdir(c, sid)
    Jl = dict(c['steps'][sid].get('lamp') or {}, **J)
    kind = Jl.get('kind', 'sconce')
    L = cv2.cvtColor(cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA)
    sm = LAMP.shade_mask(L, kind)
    col = np.array(Jl.get('colour', LAMP.WARM.tolist()))
    H, Wd = L.shape[:2]
    n, lbl, st, cen = cv2.connectedComponentsWithStats(sm.astype(np.uint8))
    yy, xx = np.mgrid[0:H, 0:Wd].astype(np.float32)
    s = np.zeros((H, Wd), np.float32)
    pieces = []
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < 300:
            continue
        x, y, w_, h_ = [int(v) for v in st[i, :4]]
        cx, cy = x + w_ / 2, y + h_ / 2
        r = max(w_, h_) / 2
        if kind == 'floor':
            d2 = ((xx - cx) / (1.6 * w_)) ** 2 + ((yy - cy) / (1.1 * h_)) ** 2
        else:
            d2 = ((xx - cx) ** 2 + ((yy - cy) / 1.25) ** 2) / (3.2 * r) ** 2
        s = np.maximum(s, np.exp(-d2).astype(np.float32) * Jl.get('strength', 0.22))
        pieces.append(dict(centre=[round(cx, 1), round(cy, 1)], radius_px=round(r, 1)))
    s[s < 0.004] = 0
    lightimg = np.clip(s[..., None] * col[None, None, :] * 255 + 0.5, 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(d, 'light.png'), cv2.cvtColor(lightimg, cv2.COLOR_RGB2BGR))
    P.record(d, dict(fix='relight', opts=J, shade_px=int(sm.sum()), pieces=pieces))
    print(sid, 'relight shade px', int(sm.sum()), 'pieces', pieces)


def replay_r4(c, sid):
    """round 4: start from <step>/qa3/ (the round-3 files QA saw) and apply the cfg 'post_r4' list in order (a full
    re-cut from the raw edit does not reproduce the round-3 files byte for byte, so round 4 builds on them)"""
    import shutil
    d = W.sdir(c, sid)
    for fn in os.listdir(os.path.join(d, 'qa3')):
        shutil.copy2(os.path.join(d, 'qa3', fn), os.path.join(d, fn))
    for name, J in c['steps'][sid].get('post_r4', []):
        F0.REG[name](c, sid, J)


NEW = {'edge_rebuild': edge_rebuild, 'cable_line': cable_line, 'head_clean': head_clean, 'relight': relight}


def main():
    F0.registry()
    F0.REG.update(F1.NEW)
    F0.REG.update(NEW)
    P.FIX.update(F1.NEW)
    P.FIX.update(NEW)
    cmd, cfgp = sys.argv[1], sys.argv[2]
    c = W.load_cfg(cfgp)
    if cmd == 'run':
        for sid in sys.argv[3].split(','):
            F0.run(c, sid)
    elif cmd == 'r4':          # replay round 4 on the qa3 files: r4 <cfg> <step,...>
        for sid in sys.argv[3].split(','):
            replay_r4(c, sid)
    elif cmd == 'one':
        F0.REG[sys.argv[4]](c, sys.argv[3], json.loads(sys.argv[5]))


if __name__ == '__main__':
    main()
