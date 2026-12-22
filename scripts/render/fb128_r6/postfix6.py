"""postfix6.py <frame> <spec.json> [step,...]: FB128 round-6 code fix ($0, R5-1), from the round-4 files QA saw (<step>/qa4/).

Round 6 = postfix5.py plus one op, `blotch_fill` (R5-1: it replaces the round-5 `smooth` of the R4-3 blotch box on
v-bedding-3/4, which left a grainless blur). Everything else is postfix5.py unchanged; the record is postfix6.json.

  blotch_fill {box, area, T, pre, close, open, edge_sigma, mottle_dL, mottle_pre, mottle_close, mottle_min, grow, clear,
               hp, tone_sigma, aa, radii, feather, grain}
        two classes in `box` (+ pad): the sun patch (L* > T after a `pre` blur) and the fold. The sun patch is closed
        (`close`: the dark holes) and opened (`open`: ragged bright bits), its outline smoothed sub-pixel (`edge_sigma`);
        light mottle inside the fold (L* > the fold's own local tone + mottle_dL; the ragged tongue) joins the fold.
        Only the pixels whose class changed (inside `area`, grown `grow`) are rebuilt: the class's own low-frequency
        colour (normalised blur, `tone_sigma`, of the clean pixels of that class, `clear` px away from the rebuilt ones)
        mixed across the rebuilt outline by an anti-aliased mask (`aa`, the penumbra of the patch's own clean edge), plus
        this layer's own grain (high-pass sigma `hp`) cloned piecewise from the nearest clean pixel of the same class
        (offsets on `radii`); grain 'match' scales the cloned grain per class so the rebuilt pixels' high-pass std is at
        least that of the clean pixels around them (gain 1.0-1.3). Every other pixel, the sun-patch edges outside
        the rebuilt pixels and the fold edge right of `area`, is the layer's own.

From here on, postfix5.py's own description (round 5):

postfix5.py <frame> <spec.json> [step,...]: FB128 round-5 code fixes ($0), from the round-4 files QA saw (<step>/qa4/).

Every fix starts from <step>/qa4/ (the round-4 layer and shadow, saved before any round-5 change), so it re-runs.
The alpha never grows beyond the qa4 support (RND2); only RGB and alpha inside it change. Writes layer.png, shadow.png and
postfix5.json in the step folder.

ops, applied in order (the spec is the record):
  plate_line_cover {outside, box, vp, D, ring, tone_sigma}   (R4-1) inside the `outside` polygons (left of the drape edge)
        and the box, where the layer is opaque: the plate's own wall, skirting and floor, sampled along the lines through
        the wall's vanishing point `vp` from D px further from the bed (no mattress there), tone-matched to the plate
        just outside the layer (a normalised blur of plate - sample over a `ring` px band), alpha 1 there
  hem {x0, x1, search, L_thr, med, sigma, up, clone_dy, band_L, shade, speck}   (R4-2) the duvet's foot hem: the hem line
        found per column (first L* < L_thr inside `search`), median `med` and Gaussian `sigma` along x; above it the duvet
        cloned from clone_dy px higher over `up` px; below it the bed rail (each ragged cream pixel replaced by the first
        rail pixel under it, L* < band_L); a 3 px soft hem edge and a soft shade under it; `speck` {up, k, dL} inpaints dark
        and light specks in the duvet above the hem
  band_from {src_step, src, box, ref, sigma, feather}   (R4-4) the band under the pillows rebuilt from another step's layer
        (d-bedding, clean there) times the per-column colour ratio measured on the `ref` rows just below (horizontal blur
        `sigma`): the band takes this bedding's colour and d-bedding's structure, no hard line, no dashes
  smooth {box, k, sigma, feather, grain}   as fb128_r3/postfix.py (round 4; R4-3 carries d-bedding's to v-bedding-3/4)
  inpaint_dark {box, dL, k, grow, max_blob, sign}   as fb128_r3/postfix.py
  clone {box, from, feather, match, tone_sigma, match_k}   as fb128_r3/postfix.py (RGB only)
  drop_small {min_area}   (R4-5) alpha pieces smaller than min_area px dropped (the detached specks)
  minus [[x0,y0,x1,y1], ...]   alpha 0 in the boxes (hard, no feather: a 3x2 speck)
  smooth_outline {sigma, ss, inset, box}   (R4-5) the largest piece's outline smoothed along its arc (Gaussian sigma px),
        drawn anti-aliased at ss x, pulled in `inset` px; alpha = min(old, new) inside `box` (no growth)
  face_rebuild {box, ref, gain, grain_dy, grain_x_max, feather}   (R4-6) a flat face rebuilt per column from the mean of its clean `ref`
        rows, times a vertical gain ramp (gain[0] at the top row, gain[1] at the bottom), the grain of the rows grain_dy
        above: one continuous face, no seam
  defringe n   as fb128_r3/postfix.py (the edge's RGB from the nearest core pixel)
  shadow_ring r   as fb128_r3/postfix.py
"""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCR = os.environ['HD_SCRATCH']  # the FB128 scratch (images stay out of the repo)
import wheel_fb128 as W  # noqa: E402

k3 = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1, 2 * n + 1))


def soft(m, f=0.8):
    return np.clip(cv2.GaussianBlur(cv2.dilate(m.astype(np.uint8), k3(1)).astype(np.float32), (0, 0), f), 0, 1)


def nconv(val, w, sg):
    """normalised convolution: val spread from where w > 0"""
    num = cv2.GaussianBlur(val * w[..., None], (0, 0), sg)
    den = cv2.GaussianBlur(w, (0, 0), sg)
    return num / np.maximum(den, 1e-4)[..., None], den


def run(c, sid, ops, src='qa4'):
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, src, 'layer.png'), -1).astype(np.float32)
    S = cv2.imread(os.path.join(d, src, 'shadow.png'), -1).astype(np.float32)
    rec = dict(step=sid, src=src, tool='scripts/render/fb128_r6/postfix6.py', ops=[])
    a0 = L[..., 3].copy()
    Hh, Ww = a0.shape
    for name, J in ops:
        a = L[..., 3] / 255.0
        A = a > 0.5
        lab = W.lab(np.clip(L[..., :3], 0, 255).astype(np.uint8))
        r = dict(op=name, args=J)
        if name == 'plate_line_cover':
            P = W.canvas_of(c, c['plate']).astype(np.float32)
            out_ = np.zeros(A.shape, np.uint8)
            for pp in J['outside']:
                cv2.fillPoly(out_, [np.array(pp, np.int32)], 1)
            x0, y0, x1, y1 = J['box']
            B = np.zeros(A.shape, np.uint8)
            B[y0:y1, x0:x1] = 1
            M = (out_ > 0) & (B > 0) & (a0 > 0)
            vx, vy = J['vp']
            # the plate's mattress slab (as keep_bed_support), grown: the sample must come from beyond it
            labP = W.lab(cv2.GaussianBlur(P.astype(np.uint8), (0, 0), 1.5))
            mm = ((labP[..., 0] > 55) & (np.hypot(labP[..., 1], labP[..., 2]) < 6)).astype(np.uint8)
            mm = cv2.morphologyEx(mm, cv2.MORPH_OPEN, k3(2))
            nb_, lb_, _, _ = cv2.connectedComponentsWithStats(mm)
            sx_, sy_ = J.get('seed', [1300, 1450])
            mm_raw = (lb_ == lb_[sy_, sx_]).astype(np.uint8)
            mm = cv2.dilate(mm_raw, k3(J.get('matt_grow', 4))) > 0
            mx = np.zeros(A.shape, np.float32)
            my = np.zeros(A.shape, np.float32)
            ys_, xs_ = np.nonzero(M)
            nfb = 0
            for y in range(y0, y1):
                row = np.nonzero(M[y])[0]
                if not len(row):
                    continue
                me = np.nonzero(mm[y, x0:x1])[0]
                xm = x0 + me.min() if len(me) else row.min()
                Dy = max(float(row.max() - xm + J.get('margin', 10)), float(J.get('D_min', 12)))
                for x in row:
                    t = (x - Dy - vx) / min(x - vx, -1.0)
                    sxp, syp = vx + (x - vx) * t, vy + (y - vy) * t
                    if syp > Hh - 1.5:   # off the frame: the floor mirrored about the last row (the x stays clear of the bed)
                        syp = 2 * (Hh - 1.5) - syp
                    if mm[int(round(syp)), int(round(sxp))]:   # still on the mattress: the same row, clear of it
                        sxp, syp = float(xm - J.get('margin', 10) - (row.max() - x)), float(y)
                        nfb += 1
                    mx[y, x], my[y, x] = sxp, syp
            samp = cv2.remap(P, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            # tone: plate - sample on a narrow ring of plate pixels just outside the layer, spread in (clamped)
            # (not the plate's dark rim round the mattress: ring_clear px clear of it)
            ring = ((cv2.dilate(M.astype(np.uint8), k3(J.get('ring', 6))) > 0) & (a0 == 0) & (out_ > 0)
                    & ~(cv2.dilate(mm.astype(np.uint8), k3(J.get('ring_clear', 6))) > 0))
            rs = np.zeros(A.shape, np.float32)
            # the ring's own sample (the same rule, one pixel row at a time is not needed: its D is the row's)
            ryx = np.nonzero(ring)
            corr_pts = []
            for y, x in zip(*ryx):
                row = np.nonzero(M[y])[0]
                if not len(row):
                    continue
                me = np.nonzero(mm[y, x0:x1])[0]
                xm = x0 + me.min() if len(me) else row.min()
                Dy = max(float(row.max() - xm + J.get('margin', 10)), float(J.get('D_min', 12)))
                t = (x - Dy - vx) / min(x - vx, -1.0)
                sxp, syp = vx + (x - vx) * t, vy + (y - vy) * t
                if syp > Hh - 1.5:
                    syp = 2 * (Hh - 1.5) - syp
                v = P[y, x] - P[int(round(syp)), int(round(sxp))]
                rs[y, x] = 1
                corr_pts.append((y, x, v))
            cf = np.zeros(P.shape, np.float32)
            for y, x, v in corr_pts:
                cf[y, x] = v
            corr, den = nconv(cf, rs, J.get('tone_sigma', 6))
            corr_w, den_w = nconv(cf, rs, J.get('tone_sigma_far', 30))   # reaches across the whole region
            w1 = np.clip(den / 0.05, 0, 1)[..., None]
            corr = np.where(den[..., None] > 1e-6, corr, 0) * w1 + np.where(den_w[..., None] > 1e-6, corr_w, 0) * (1 - w1)
            lim = J.get('corr_max', 10)
            corr = np.clip(corr, -lim, lim)
            samp = samp + corr
            r['fallback_px'] = nfb
            r['ring_px'] = int(rs.sum())
            if os.environ.get('DBG5'):
                np.save(os.environ['DBG5'], np.dstack([corr.mean(2), den, rs, M.astype(np.float32)]))
            # where the plate under the region is already wall (the outline's outer band), the plate itself; the sample only
            # over the mattress and its dark rim (rim px), blended over ~2 sigma: the composite runs on from the plate
            ws = cv2.GaussianBlur(cv2.dilate(mm_raw, k3(J.get('rim', 4))).astype(np.float32), (0, 0), J.get('rim_sigma', 2.0))
            ws = np.clip(ws * 1.5, 0, 1)
            if J.get('band_ramp'):   # the sample's edge parallel to the drape (not the mattress outline): per row the
                # mattress width from the drape edge, max-filtered and smoothed over the rows, then a soft ramp
                wm = np.zeros(Hh, np.float32)
                edge = np.zeros(Hh, np.float32)
                mr = cv2.dilate(mm_raw, k3(J.get('rim', 4))) > 0
                for y in range(y0, y1):
                    row = np.nonzero(out_[y, x0:x1])[0]
                    if not len(row):
                        continue
                    edge[y] = x0 + row.max()
                    me = np.nonzero(mr[y, x0:int(edge[y]) + 1])[0]
                    wm[y] = (edge[y] - (x0 + me.min())) if len(me) else 0
                k_ = J.get('band_rows', 41)
                wm = np.array([wm[max(i - k_ // 2, 0): i + k_ // 2 + 1].max() for i in range(Hh)], np.float32)
                wm = cv2.GaussianBlur(wm.reshape(-1, 1), (0, 0), J.get('band_sigma', 10))[:, 0]
                xx_ = np.arange(Ww, dtype=np.float32)[None, :]
                wb = np.clip(1 - (edge[:, None] - xx_ - wm[:, None]) / float(J['band_ramp']), 0, 1) * (wm[:, None] > 0.5)
                ws = np.maximum(ws, wb)
            samp = P * (1 - ws[..., None]) + samp * ws[..., None]
            w = M.astype(np.float32)   # the whole region, partial alpha included: the composite is then the sample over the wall
            L[..., :3] = L[..., :3] * (1 - w[..., None]) + samp * w[..., None]
            L[..., 3] = np.where(M & mm, 255, L[..., 3])   # opaque wherever the plate under it is the mattress
            S = np.where(M, 255 - (255 - S) * (1 - w), S)   # no bedding shadow on the wall it now shows
            r['px'] = int(M.sum())
            r['tone_corr_mean'] = [round(float(v), 1) for v in corr[M].mean(0)] if M.any() else None
        elif name == 'hem':
            x0, x1 = J['x0'], J['x1']
            yb = J['rail_bottom']          # the slat band under the rail starts here (kept)
            T = J.get('L_mid', 60)
            Lb = cv2.GaussianBlur(lab[..., 0], (0, 0), 1.0)
            # the hem: scanning up from the rail, the first row lighter than L_mid; median and Gaussian along x
            nx = x1 - x0
            yh = np.zeros(nx, np.float32)
            for i, x in enumerate(range(x0, x1)):
                y = yb - 1
                while y > yb - J.get('max_up', 60) and Lb[y, x] < T:
                    y -= 1
                yh[i] = y + 1
            yh = median1d(yh, J.get('med', 31))
            yh = cv2.GaussianBlur(yh.reshape(1, -1), (0, 0), J.get('sigma', 8))[0]
            rgb = L[..., :3].copy()
            Lfull = lab[..., 0]
            sp = J.get('speck')
            if sp:   # dark and light specks / stains in the duvet above the hem, against a median, inpainted
                ys0 = int(np.floor(yh.min())) - sp.get('up', 40)
                ys1 = int(np.ceil(yh.max()))
                sub = np.ascontiguousarray(np.clip(rgb[ys0:ys1, x0:x1], 0, 255).astype(np.uint8))
                Ls = W.lab(sub)[..., 0]
                med = cv2.medianBlur(np.clip(Ls * 2.55, 0, 255).astype(np.uint8), sp.get('k', 31)).astype(np.float32) / 2.55
                above = np.zeros(Ls.shape, bool)
                for i in range(nx):
                    above[max(int(yh[i]) - sp.get('up', 40) - ys0, 0): max(int(yh[i]) - sp.get('gap', 10) - ys0, 0), i] = True
                bad = (np.abs(med - Ls) > sp.get('dL', 6)) & above
                bad = cv2.dilate(bad.astype(np.uint8), k3(1))
                rgb[ys0:ys1, x0:x1] = np.where(bad[..., None] > 0, cv2.inpaint(sub, bad, 7, cv2.INPAINT_TELEA), sub)
                r['speck_px'] = int(bad.sum())
            hp = rgb - cv2.GaussianBlur(rgb, (0, 0), 1.5)
            # per column: the duvet tone above the hem and the rail tone under it (medians of the clean pixels), smoothed along x
            duv = np.zeros((nx, 3), np.float32)
            rail = np.zeros((nx, 3), np.float32)
            Lc = W.lab(np.clip(rgb, 0, 255).astype(np.uint8))[..., 0]
            for i, x in enumerate(range(x0, x1)):
                h = int(yh[i])
                cu = rgb[h - 22:h - 8, x]
                lu = Lc[h - 22:h - 8, x]
                duv[i] = np.median(cu[lu >= T], 0) if (lu >= T).sum() >= 3 else np.median(cu, 0)
                cd = rgb[h + 3:yb, x]
                ld = Lc[h + 3:yb, x]
                rail[i] = np.median(cd[ld < T - 10], 0) if (ld < T - 10).sum() >= 2 else (np.median(cd, 0) if len(cd) else rgb[yb, x])
            duv = cv2.GaussianBlur(duv.reshape(1, nx, 3), (0, 0), 6)[0]
            rail = cv2.GaussianBlur(rail.reshape(1, nx, 3), (0, 0), 4)[0]
            ramp = J.get('ramp', 5.0)
            top_w = J.get('blend_up', [12, 6])
            fe = J.get('feather_x', 15)
            new = rgb.copy()
            for i, x in enumerate(range(x0, x1)):
                h = float(yh[i])
                wx = float(np.clip(min(i, nx - 1 - i) / float(fe), 0, 1))
                for y in range(int(h) - top_w[0], yb + 2):
                    if a0[y, x] == 0:
                        continue
                    t = float(np.clip((y - (h - 2.0)) / ramp, 0, 1))
                    t = t * t * (3 - 2 * t)
                    shade = 1 - J.get('shade', 0.12) * float(np.clip(1 - (y - h) / 6.0, 0, 1)) * (y >= h)
                    tgt = (duv[i] + hp[y, x] * 0.6) * (1 - t) + (rail[i] * shade + hp[y, x] * 0.4) * t
                    wy = float(np.clip((y - (h - top_w[0])) / float(top_w[0] - top_w[1]), 0, 1))
                    if y >= yb:
                        wy *= float(np.clip((yb + 2 - y) / 2.0, 0, 1))
                    w = wy * wx
                    new[y, x] = rgb[y, x] * (1 - w) + tgt * w
            r['px'] = int((np.abs(new - L[..., :3]).max(2) > 0.5).sum())
            L[..., :3] = new
            r['hem_y'] = [round(float(yh.min()), 1), round(float(yh.max()), 1)]
        elif name == 'band_from':
            Ls_ = cv2.imread(os.path.join(W.sdir(c, J['src_step']), J.get('src', 'qa4'), 'layer.png'), -1).astype(np.float32)
            x0, y0, x1, y1 = J['box']
            r0, r1 = J['ref']
            both = ((a0 > 250) & (Ls_[..., 3] > 250)).astype(np.float32)
            ratio = np.ones((Ww, 3), np.float32)
            wref = both[r0:r1].sum(0)
            sg = J.get('sigma', 20)
            for ch in range(3):
                num = (L[r0:r1, :, ch] * both[r0:r1]).sum(0)
                den = (Ls_[r0:r1, :, ch] * both[r0:r1]).sum(0)
                num = cv2.GaussianBlur(num.reshape(1, -1), (0, 0), sg)[0]
                den = cv2.GaussianBlur(den.reshape(1, -1), (0, 0), sg)[0]
                ratio[:, ch] = np.where(den > 1e-3, num / np.maximum(den, 1e-3), 1)
            new = Ls_[..., :3] * ratio[None, :, :]
            fe = J.get('feather', 6)
            Bx = np.zeros(A.shape, np.float32)
            Bx[y0 + fe // 2:y1 - fe // 2, x0 + fe:x1 - fe] = 1
            Bx = cv2.GaussianBlur(Bx, (0, 0), fe / 2.0)
            Bx = Bx * (Ls_[..., 3] > 127) * (a0 > 0)
            L[..., :3] = L[..., :3] * (1 - Bx[..., None]) + new * Bx[..., None]
            r['px'] = int((Bx > 0.5).sum())
            r['ratio_mean'] = [round(float(v), 3) for v in ratio[x0:x1].mean(0)]
            r['ref_cols'] = int((wref[x0:x1] > 0).sum())
        elif name == 'blotch_fill':
            L, rr = blotch(L, J)
            r.update(rr)
        elif name == 'smooth':
            x0, y0, x1, y1 = J['box']
            fe = J.get('feather', 8)
            B = np.zeros(A.shape, np.float32)
            B[y0 + fe:y1 - fe, x0 + fe:x1 - fe] = 1
            B = cv2.GaussianBlur(B, (0, 0), fe / 2.0)
            rgb = np.clip(L[..., :3], 0, 255).astype(np.uint8)
            med = cv2.medianBlur(rgb, J.get('k', 15)).astype(np.float32)
            med = cv2.GaussianBlur(med, (0, 0), J.get('sigma', 3))
            fine = L[..., :3] - cv2.GaussianBlur(L[..., :3], (0, 0), 1.5)
            L[..., :3] = L[..., :3] * (1 - B[..., None]) + (med + fine * J.get('grain', 1.0)) * B[..., None]
            r['px'] = int((B > 0.5).sum())
        elif name == 'inpaint_dark':
            x0, y0, x1, y1 = J['box']
            rgb = np.clip(L[..., :3], 0, 255).astype(np.uint8)
            Ls = W.lab(rgb[y0:y1, x0:x1])[..., 0]
            med = cv2.medianBlur(np.clip(Ls * 2.55, 0, 255).astype(np.uint8), J.get('k', 41)).astype(np.float32) / 2.55
            dlt = J.get('dL', 10)
            bad = ((med - Ls) > dlt) if J.get('sign', 'dark') == 'dark' else ((Ls - med) > dlt)
            if J.get('max_blob'):
                nb, lbb, stb, _ = cv2.connectedComponentsWithStats(bad.astype(np.uint8))
                bad = np.isin(lbb, [i for i in range(1, nb) if stb[i, cv2.CC_STAT_AREA] <= J['max_blob']])
            bad = cv2.dilate((bad & A[y0:y1, x0:x1]).astype(np.uint8), k3(J.get('grow', 2)))
            sub = np.ascontiguousarray(rgb[y0:y1, x0:x1])
            L[y0:y1, x0:x1, :3] = np.where(bad[..., None] > 0, cv2.inpaint(sub, bad, 9, cv2.INPAINT_TELEA), sub).astype(np.float32)
            r['px'] = int(bad.sum())
        elif name == 'clone':
            x0, y0, x1, y1 = J['box']
            dx, dy = J['from']
            fe = J.get('feather', 6)
            B = np.zeros(A.shape, np.float32)
            B[y0:y1, x0:x1] = 1
            B = cv2.GaussianBlur(B, (0, 0), fe / 2.0) if fe else B
            src_ = np.roll(np.roll(L, -dy, 0), -dx, 1)
            if J.get('match', True):
                sg = J.get('tone_sigma', 12)
                src_[..., :3] = src_[..., :3] + (cv2.GaussianBlur(L[..., :3], (0, 0), sg) - cv2.GaussianBlur(src_[..., :3], (0, 0), sg)) * J.get('match_k', 0.6)
            L[..., :3] = L[..., :3] * (1 - B[..., None]) + src_[..., :3] * B[..., None]
            r['px'] = int((B > 0.5).sum())
        elif name == 'drop_small':
            nb, lbb, stb, _ = cv2.connectedComponentsWithStats((a > 0).astype(np.uint8), connectivity=8)
            small = [i for i in range(1, nb) if stb[i, cv2.CC_STAT_AREA] < J['min_area']]
            m = np.isin(lbb, small)
            L[..., 3] = np.where(m, 0, L[..., 3])
            # their hole in the shadow (a contact shadow is drawn x (1 - alpha)): the shadow inpainted there
            hm = cv2.dilate(m.astype(np.uint8), k3(1))
            if hm.any():
                Su = np.clip(S + 0.5, 0, 255).astype(np.uint8)
                S = np.where(hm > 0, cv2.inpaint(Su, hm, 5, cv2.INPAINT_TELEA).astype(np.float32), S)
            r['pieces'] = [dict(area=int(stb[i, cv2.CC_STAT_AREA]), x=int(stb[i, 0]), y=int(stb[i, 1])) for i in small]
            r['px'] = int(m.sum())
        elif name == 'minus':
            n = 0
            for x0, y0, x1, y1 in J:
                n += int((L[y0:y1, x0:x1, 3] > 0).sum())
                L[y0:y1, x0:x1, 3] = 0
            r['px'] = n
        elif name == 'smooth_outline':
            nb, lbb, stb, _ = cv2.connectedComponentsWithStats((a > 0.5).astype(np.uint8))
            big = 1 + int(np.argmax(stb[1:, cv2.CC_STAT_AREA]))
            cs, _ = cv2.findContours((lbb == big).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            cnt = max(cs, key=cv2.contourArea)[:, 0, :].astype(np.float32)
            sg = J.get('sigma', 3.0)
            n = len(cnt)
            kk = int(3 * sg)
            pad = np.concatenate([cnt[-kk:], cnt, cnt[:kk]])
            g = cv2.getGaussianKernel(2 * kk + 1, sg)[:, 0]
            sm = np.stack([np.convolve(pad[:, j], g, mode='valid') for j in range(2)], 1)
            ss = J.get('ss', 4)
            big_m = np.zeros((Hh * ss, Ww * ss), np.uint8)
            cv2.fillPoly(big_m, [np.round((sm + 0.5) * ss - 0.5).astype(np.int32)], 255, lineType=cv2.LINE_AA)
            m = cv2.resize(big_m, (Ww, Hh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
            if J.get('steep'):   # a crisper edge on the smooth contour: the AA ramp steepened round 0.5
                m = np.clip((m - 0.5) * J['steep'] + 0.5, 0, 1)
            if J.get('inset'):
                m = np.clip(m - J['inset'] * 0.5, 0, 1) / max(1 - J['inset'] * 0.5, 1e-3)
                m = np.minimum(m, cv2.erode(m, k3(int(J['inset']))) + 0.0) if J['inset'] >= 1 else m
            x0, y0, x1, y1 = J.get('box', [0, 0, Ww, Hh])
            Bx = np.zeros(A.shape, bool)
            Bx[y0:y1, x0:x1] = True
            newa = np.minimum(L[..., 3], m * 255)
            L[..., 3] = np.where(Bx, newa, L[..., 3])
            r['contour_pts'] = n
            r['px'] = int((np.abs(L[..., 3] - a * 255) > 1).sum())
        elif name == 'face_rebuild':
            x0, y0, x1, y1 = J['box']
            r0, r1 = J['ref']
            ref = L[r0:r1, x0:x1, :3].mean(0)
            ref = cv2.GaussianBlur(ref.reshape(1, -1, 3), (0, 0), J.get('ref_sigma', 1.5))[0]
            g0, g1 = J['gain']
            gdy = J.get('grain_dy', 12)
            new = L[..., :3].copy()
            for y in range(y0, y1):
                f = g0 + (g1 - g0) * (y - y0) / max(y1 - 1 - y0, 1)
                gr = L[y - gdy, x0:x1, :3] - cv2.GaussianBlur(L[y - gdy - 1:y - gdy + 2, x0:x1, :3], (0, 0), 1.5)[1]
                if J.get('grain_x_max'):   # no grain from the chamfer edge (its highlight would be copied)
                    gr[max(J['grain_x_max'] - x0, 0):] = 0
                new[y, x0:x1] = ref * f + gr * J.get('grain', 0.8)
            fe = J.get('feather', 2)
            B = np.zeros(A.shape, np.float32)
            B[y0:y1, x0 + fe:x1 - fe] = 1
            if fe:
                Bh = cv2.GaussianBlur(B, (0, 0), fe / 2.0)
                B = np.where(np.arange(Hh)[:, None] >= y0, Bh, B)   # horizontal feather only; the rows start hard at the face edge
                B[:y0] = 0
            L[..., :3] = L[..., :3] * (1 - B[..., None]) + new * B[..., None]
            r['px'] = int((B > 0.5).sum())
        elif name == 'defringe':
            # as fb128_r3/postfix.py: the RGB of the outer n px of the edge from the nearest core pixel
            n = int(J)
            core = cv2.erode((a > 0.98).astype(np.uint8), k3(n))
            _, li = cv2.distanceTransformWithLabels(1 - core, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
            ys, xs = np.nonzero(core)
            tab = np.zeros((li.max() + 1, 3), np.float32)
            tab[li[ys, xs]] = L[ys, xs, :3]
            band = (a > 0) & (core == 0)
            L[band, :3] = tab[li[band]]
            r['px'] = int(band.sum())
        elif name == 'shadow_ring':
            dist = cv2.distanceTransform(1 - (a > 0.05).astype(np.uint8), cv2.DIST_L2, 5)
            R = float(J)
            fade = np.clip(1 - (dist - 0.5 * R) / (0.5 * R), 0, 1)
            S = 255 - (255 - S) * fade
        else:
            raise SystemExit('unknown op ' + name)
        rec['ops'].append(r)
    # the alpha never grows beyond the QA'd support (RND2)
    L[..., 3] = np.where(a0 > 0, np.clip(L[..., 3], 0, 255), 0)
    S = np.where(S > 251.5, 255, S)
    Lo = np.clip(L + 0.5, 0, 255).astype(np.uint8)
    So = np.clip(S + 0.5, 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(d, 'layer.png'), Lo)
    cv2.imwrite(os.path.join(d, 'shadow.png'), So)
    rec['alpha_px_before'] = int((a0 > 0).sum())
    rec['alpha_px_after'] = int((Lo[..., 3] > 0).sum())
    json.dump(rec, open(os.path.join(d, 'postfix6.json'), 'w'), indent=1, default=float)
    print(sid, 'alpha', rec['alpha_px_before'], '->', rec['alpha_px_after'], [(o['op'], o.get('px')) for o in rec['ops']])
    return rec


def blotch(L, J, _gain=None):
    """class fill: the sun patch (L* > T) is closed (holes) and opened (ragged bits); only the pixels whose class
    changed (grown `grow`) are rebuilt: low = this class's own low-frequency colour (normalised blur of the clean
    class pixels), plus this layer's own grain cloned from the nearest clean pixel of the same class; the edge is the
    rebuilt class boundary, anti-aliased"""
    x0,y0,x1,y1 = J['box']; pad = J.get('pad', 40)
    X0,Y0,X1,Y1 = max(x0-pad,0),max(y0-pad,0),x1+pad,y1+pad
    sub = L[Y0:Y1, X0:X1, :3].astype(np.float32)
    Ls = W.lab(np.clip(sub,0,255).astype(np.uint8))[...,0]
    Lb = cv2.GaussianBlur(Ls,(0,0),J.get('pre',1.0))
    B = (Lb > J['T']).astype(np.uint8)
    H = cv2.morphologyEx(B, cv2.MORPH_CLOSE, k3(J['close']))
    H = cv2.morphologyEx(H, cv2.MORPH_OPEN, k3(J['open']))
    # smooth the rebuilt boundary a little (sub-pixel), keep it crisp
    Hs = cv2.GaussianBlur(H.astype(np.float32),(0,0),J.get('edge_sigma',1.5))
    H = (Hs > 0.5).astype(np.uint8)
    box = np.zeros(B.shape,np.uint8); ax0,ay0,ax1,ay1 = J.get('area', J['box']); box[ay0-Y0:ay1-Y0, ax0-X0:ax1-X0] = 1
    R = ((H != B) & (box > 0)).astype(np.uint8)
    nb, lb, st, _ = cv2.connectedComponentsWithStats(R)
    keep = np.isin(lb, [i for i in range(1,nb) if st[i,cv2.CC_STAT_AREA] >= J.get('min_area',1)])
    R = keep.astype(np.uint8)
    # light mottle inside the dark fold (the ragged tongue): dark-class pixels lighter than the fold's own local tone
    wd0 = ((H==0) & (B==0) & (R==0)).astype(np.float32)
    dL,_ = nconv(np.repeat(Ls[...,None],3,2), wd0, J.get('tone_sigma',6))
    Lm = cv2.GaussianBlur(Ls,(0,0),J.get('mottle_pre',1.5))
    M = ((H==0) & (Lm > dL[...,0] + J.get('mottle_dL',8)) & (box>0)).astype(np.uint8)
    M = cv2.morphologyEx(M, cv2.MORPH_CLOSE, k3(J.get('mottle_close',4)))
    nb, lb, st, _ = cv2.connectedComponentsWithStats(M)
    M = np.isin(lb, [i for i in range(1,nb) if st[i,cv2.CC_STAT_AREA] >= J.get('mottle_min',30)]).astype(np.uint8) & (H==0)
    R = cv2.dilate(R | M, k3(J.get('grow',2))) & box
    clean = cv2.erode((R == 0).astype(np.uint8), k3(J.get('clear',3))) > 0
    lo = cv2.GaussianBlur(sub,(0,0),J.get('hp',2.0)); hp = sub - lo
    wb = (clean & (H>0) & (B>0)).astype(np.float32); wd = (clean & (H==0) & (B==0)).astype(np.float32)
    bl,_ = nconv(sub, wb, J.get('tone_sigma',6)); dl,_ = nconv(sub, wd, J.get('tone_sigma',6))
    a = np.clip(cv2.GaussianBlur(H.astype(np.float32),(0,0),J.get('aa',0.7)),0,1)[...,None]
    low = dl*(1-a) + bl*a
    # grain: from the nearest clean pixel of the same class (piecewise one offset: the grain keeps its texture)
    offs = [(int(round(r*np.cos(t))), int(round(r*np.sin(t)))) for r in J.get('radii',[14,20,28,36]) for t in np.linspace(0,2*np.pi,16,endpoint=False)]
    g = np.zeros_like(sub); done = np.zeros(B.shape,bool)
    ys,xs = np.nonzero(R)
    h,w = B.shape
    for dx,dy in offs:
        yy, xx = ys+dy, xs+dx
        ok = (~done[ys,xs]) & (yy>=0)&(yy<h)&(xx>=0)&(xx<w)
        yyc, xxc = np.clip(yy,0,h-1), np.clip(xx,0,w-1)
        same = np.where(H[ys,xs]>0, wb[yyc,xxc]>0, wd[yyc,xxc]>0)
        ok &= same
        g[ys[ok],xs[ok]] = hp[yyc[ok],xxc[ok]]; done[ys[ok],xs[ok]] = True
    gs = 1.0 if (_gain is not None or J.get('grain') == 'match') else float(J.get('grain',1.0))
    gm = np.where(H>0, (_gain or {}).get('sun',1.0), (_gain or {}).get('fold',1.0))[...,None] if _gain else 1.0
    new = low + g*gs*gm
    f = cv2.GaussianBlur(R.astype(np.float32),(0,0),J.get('feather',1.0))[...,None]
    f = np.where(R[...,None]>0, np.maximum(f, 0.0), f)
    out = sub*(1-f) + new*f
    L2 = L.astype(np.float32).copy(); L2[Y0:Y1, X0:X1, :3] = out
    # grain check: high-pass (sigma 2) std of the rebuilt pixels against the clean pixels of the same class nearby
    o = out.mean(2); hpo = o - cv2.GaussianBlur(o,(0,0),2)
    near = cv2.dilate(R, k3(20)) > 0
    inner = cv2.erode(R, k3(2)) > 0
    gr = {}
    for nm, cls in (('sun', H>0), ('fold', H==0)):
        rin = inner & cls & (cv2.erode(cls.astype(np.uint8),k3(3))>0); ref = near & clean & cls & (cv2.erode(cls.astype(np.uint8),k3(3))>0)
        if rin.sum() > 30 and ref.sum() > 30:
            gr[nm] = dict(rebuilt=round(float(hpo[rin].std()),2), around=round(float(hpo[ref].std()),2),
                          ratio=round(float(hpo[rin].std()/hpo[ref].std()),3), n=int(rin.sum()))
    res = dict(grain=gr, px=int(R.sum()), mottle_px=int(M.sum()), unfilled=int((R>0).sum()-done[R>0].sum()))
    if J.get('grain') == 'match' and _gain is None:
        # up to 3 passes: the cloned grain scaled per class until the rebuilt pixels' high-pass std is >= the clean
        # pixels' around them (gain 1.0-1.3)
        gain = {k: 1.0 for k in gr}
        hist = [gr]
        L3, r3 = L2, res
        for _ in range(3):
            if all(v['ratio'] >= 1.0 for v in r3['grain'].values()):
                break
            gain = {k: float(np.clip(gain[k] * 1.01 / max(r3['grain'][k]['ratio'], 1e-3), 1.0, 1.3))
                    if r3['grain'][k]['ratio'] < 1.0 else gain[k] for k in gain}
            L3, r3 = blotch(L, J, _gain=gain)
            hist.append(r3['grain'])
        r3['grain_gain'] = {k: round(v, 3) for k, v in gain.items()}
        r3['grain_passes'] = hist
        return L3, r3
    return L2, res


def median1d(v, k):
    h = k // 2
    p = np.pad(v, h, mode='edge')
    return np.array([np.median(p[i:i + k]) for i in range(len(v))], np.float32)


if __name__ == '__main__':
    fr, spec = sys.argv[1], sys.argv[2]
    c = W.load_cfg(f'{SCR}/fb128/{fr}/cfg.json')
    Sp = json.load(open(spec))
    only = sys.argv[3].split(',') if len(sys.argv) > 3 else None
    for sid, ops in Sp.items():
        if sid.startswith('_') or (only and sid not in only):
            continue
        run(c, sid, ops, src=os.environ.get('SRC', 'qa4'))
