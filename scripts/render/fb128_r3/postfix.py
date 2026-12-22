"""postfix.py <frame> <spec.json> [step,...]: FB128 round-3 code fixes ($0) on a finished layer, from its QA'd files (qa1/).

ops, applied in order (the spec is the record; postfix.json per step):
  keep_hue   {hue_from, hue_to, chroma_min, L_min, L_max, close, open}  the product's own colour, largest piece, holes filled
  keep_dark  {L_max, close, open}                                        the product by darkness (a black / dark item)
  keep_light {L_min, close, open}                                        the product by lightness (a white / cream item)
  keep_largest {n}                                                       the n largest alpha pieces
  minus      [[x0,y0,x1,y1], ...]                                        alpha 0 in the boxes (a documented hand box)
  keep_box   [[x0,y0,x1,y1], ...]                                        alpha 0 outside the boxes
  poly_minus [[[x,y],...], ...]                                          alpha 0 inside the polygons
  choke      n                                                           the alpha edge pulled in n px (fringe, halo), 0.8 px feather
  defringe   n                                                           RGB of the outer n px of the edge from the nearest core pixel
  fill_from_below {box, mode}                                            pixels of the box made transparent where the layer equals
                                                                         the stack below (the edit's untouched background)
  shadow_ring r                                                          the shadow kept to r px round the alpha (soft fade)
  shadow_soften s                                                        the shadow's darkening blurred (sigma s) and faded at the zone
                                                                         box edge: no hard box edge
  shadow_minus [[x0,y0,x1,y1], ...]                                      no shadow in the boxes
  shadow_cap v                                                           darkening capped at v outside the product
  core_contrast {gain, toward_L, neutral_ab}                             (G3) a black product: L* spread restored inside the core
round 4 (SRC=qa3: start from the round-3 QA'd files): keep_bed_support {outside, seed, L_min, chroma_max, grow, mattress_polys, hull, feather, cover}, fill_alpha_holes {box, close, max_area, grow_rgb, radius, clone, tone_sigma, ellipse, grain_from}, smooth {box, k, sigma,
  feather, grain}, mirror_piece {src_box, to, scale, clear_boxes}, bleed {n, sigma, erode}, restore_from {src, box, L_min, close}, restore_shaded {src, box, L_max, sigma, gain, min}, contact_shadow {ellipse, sigma, strength}, clone {box, from, feather, match, tone_sigma, match_k, keep_alpha}
"""
import sys, os, json, cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCR = os.environ['HD_SCRATCH']  # the FB128 scratch (images stay out of the repo)
import wheel_fb128 as W

k3 = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1, 2 * n + 1))


def largest(m, n=1):
    nn, lb, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    if nn <= 1:
        return m.astype(np.uint8)
    idx = 1 + np.argsort(-st[1:, cv2.CC_STAT_AREA])[:n]
    return np.isin(lb, idx).astype(np.uint8)


def soft(m, f=0.8):
    return np.clip(cv2.GaussianBlur(cv2.dilate(m.astype(np.uint8), k3(1)).astype(np.float32), (0, 0), f) * 1.0, 0, 1)


def run(c, sid, ops, src='qa1'):
    d = W.sdir(c, sid)
    L = cv2.imread(os.path.join(d, src, 'layer.png'), -1).astype(np.float32)
    S = cv2.imread(os.path.join(d, src, 'shadow.png'), -1).astype(np.float32)
    rec = dict(step=sid, src=src, ops=[])
    a0 = L[..., 3].copy()
    for op in ops:
        name, J = op[0], op[1]
        a = L[..., 3] / 255.0
        A = a > 0.5
        lab = W.lab(np.clip(L[..., :3], 0, 255).astype(np.uint8))
        r = dict(op=name, args=J)
        if name in ('keep_hue', 'keep_dark', 'keep_light'):
            if name == 'keep_hue':
                hue = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])) % 360
                ch = np.hypot(lab[..., 1], lab[..., 2])
                g = (hue > J['hue_from']) & (hue < J['hue_to']) & (ch > J.get('chroma_min', 3))
                if 'L_min' in J:
                    g &= lab[..., 0] > J['L_min']
            elif name == 'keep_dark':
                g = lab[..., 0] < J['L_max']
            else:
                g = lab[..., 0] > J['L_min']
            g = (g & A).astype(np.uint8)
            g = cv2.morphologyEx(g, cv2.MORPH_OPEN, k3(J.get('open', 1)))
            g = cv2.morphologyEx(g, cv2.MORPH_CLOSE, k3(J.get('close', 7)))
            g = largest(g, J.get('n', 1))
            g = W.fill_holes(g)
            if J.get('hull'):   # a convex product (a tray, a dish): its convex outline, so its shaded inside is not a window
                cs, _ = cv2.findContours(g, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                if cs:
                    hh = np.zeros_like(g)
                    cv2.fillPoly(hh, [cv2.convexHull(np.vstack(cs))], 1)
                    g = hh
            if J.get('grow'):
                g = cv2.dilate(g, k3(J['grow'])) & (a > 0).astype(np.uint8)
            if J.get('hull'):   # the edit's own pixels inside the outline (the cut's RGB is the edit's everywhere)
                L[..., 3] = np.maximum(L[..., 3] * soft(g), (g > 0) * 255.0)
                L[..., 3] = np.minimum(L[..., 3], soft(g) * 255)
                a0 = np.maximum(a0, L[..., 3])
            else:
                L[..., 3] = L[..., 3] * soft(g)
            r['px'] = int(g.sum())
        elif name == 'keep_largest':
            g = largest(A, J.get('n', 1) if isinstance(J, dict) else int(J))
            g = cv2.dilate(g, k3(2)) & (a > 0).astype(np.uint8)
            L[..., 3] = np.where(g > 0, L[..., 3], 0)
        elif name in ('minus', 'keep_box'):
            B = np.zeros(A.shape, np.float32)
            for x0, y0, x1, y1 in J:
                B[y0:y1, x0:x1] = 1
            B = cv2.GaussianBlur(B, (0, 0), 0.8)
            L[..., 3] = L[..., 3] * ((1 - B) if name == 'minus' else B)
        elif name == 'poly_minus':
            B = np.zeros(A.shape, np.uint8)
            for p in J:
                cv2.fillPoly(B, [np.array(p, np.int32)], 1)
            B = cv2.GaussianBlur(B.astype(np.float32), (0, 0), 0.8)
            L[..., 3] = L[..., 3] * (1 - B)
        elif name == 'keep_poly':
            # a documented hand outline of the product (the cut carried the wall shadow slab / an old neighbour's foot)
            B = np.zeros(A.shape, np.uint8)
            for p in J:
                cv2.fillPoly(B, [np.array(p, np.int32)], 1)
            L[..., 3] = L[..., 3] * soft(B, 0.9)
            r['px'] = int(B.sum())
        elif name == 'poly_fill':
            # the product's outline filled (bites at its edge): alpha 1 inside, the RGB of the new pixels inpainted from the product
            B = np.zeros(A.shape, np.uint8)
            for p in J:
                cv2.fillPoly(B, [np.array(p, np.int32)], 1)
            hole = ((B > 0) & ~A).astype(np.uint8)
            rgb = np.clip(L[..., :3], 0, 255).astype(np.uint8)
            inp = cv2.inpaint(rgb, cv2.dilate(hole, k3(1)), 7, cv2.INPAINT_TELEA).astype(np.float32)
            L[..., :3] = np.where(cv2.dilate(hole, k3(1))[..., None] > 0, inp, L[..., :3])
            L[..., 3] = np.maximum(L[..., 3] * soft(B, 0.9), soft(B, 0.9) * 255 * (B > 0))
            a0 = np.maximum(a0, L[..., 3])
            r['px'] = int(hole.sum())
        elif name == 'drop_dark':
            # the old black tray's edge left in this layer (hidden while the black tray stood there): made transparent
            x0, y0, x1, y1 = J['box']
            m = np.zeros(A.shape, np.uint8)
            m[y0:y1, x0:x1] = ((lab[y0:y1, x0:x1, 0] < J['L_max']) & (a[y0:y1, x0:x1] > 0)).astype(np.uint8)
            m = cv2.dilate(m, k3(J.get('grow', 1)))
            L[..., 3] = L[..., 3] * (1 - soft(m, 0.7))
            r['px'] = int(m.sum())
        elif name == 'alpha_to_shadow':
            # the product's own cast shadow on the wall drawn inside the alpha (grey, the wall's chroma, darker than the wall):
            # moved to the shadow layer as a multiply of its luma ratio, so its soft edge leaves no light halo
            U = W.under_of(c, sid).astype(np.float32)
            Y = lambda im: 0.299 * im[..., 2] + 0.587 * im[..., 1] + 0.114 * im[..., 0] + 1.0
            ch = np.hypot(lab[..., 1], lab[..., 2])
            labU = W.lab(np.clip(U, 0, 255).astype(np.uint8))
            g = (a > 0) & (ch < J.get('chroma_max', 6)) & (np.abs(lab[..., 2] - labU[..., 2]) < J.get('db', 4)) & (lab[..., 0] < labU[..., 0] - 1)
            g = cv2.morphologyEx(g.astype(np.uint8), cv2.MORPH_OPEN, k3(1))
            if 'box' in J:
                x0, y0, x1, y1 = J['box']; bm = np.zeros_like(g); bm[y0:y1, x0:x1] = 1; g &= bm
            ratio = np.clip(Y(L[..., :3]) / Y(U), 0.3, 1.0)
            gs = cv2.GaussianBlur(g.astype(np.float32), (0, 0), 0.8)
            dark = (1 - ratio) * a * gs
            dark = cv2.GaussianBlur(dark, (0, 0), 1.2)
            S = 255 - (255 - S) - 0  # keep
            S = np.minimum(S, 255 * (1 - dark))
            L[..., 3] = L[..., 3] * (1 - gs)
            if J.get('drop_lighter'):   # the wall-coloured rim lighter than the wall (the halo): transparent
                gl = (a > 0) & (ch < J.get('chroma_max', 6)) & (lab[..., 0] > labU[..., 0] + J.get('drop_lighter', 1.5))
                L[..., 3] = L[..., 3] * (1 - soft(gl.astype(np.uint8), 0.6))
                r['lighter_px'] = int(gl.sum())
            r['px'] = int(g.sum())
        elif name == 'kill_white':
            # a sharpening overshoot: pure-white pixels in the outer band of the alpha (the halo round a refit peg)
            din = cv2.distanceTransform((a > 0).astype(np.uint8), cv2.DIST_L2, 5)
            g = (L[..., :3].min(2) >= J.get('min', 245)) & (din <= J.get('band', 4)) & (a > 0)
            if J.get('lighter_than_below'):   # or lighter than the wall behind by this many L*
                labU = W.lab(np.clip(W.under_of(c, sid), 0, 255).astype(np.uint8))
                g |= (lab[..., 0] > labU[..., 0] + J['lighter_than_below']) & (din <= J.get('band', 4)) & (a > 0)
            g = cv2.dilate(g.astype(np.uint8), k3(1)) & (a > 0).astype(np.uint8)
            L[..., 3] = L[..., 3] * (1 - soft(g, 0.6))
            r['px'] = int(g.sum())
        elif name == 'choke':
            n = int(J)
            core = cv2.erode(A.astype(np.uint8), k3(n))
            L[..., 3] = np.minimum(L[..., 3], soft(core) * 255)
        elif name == 'defringe':
            n = int(J)
            core = cv2.erode((a > 0.98).astype(np.uint8), k3(n))
            if core.any():
                _, li = cv2.distanceTransformWithLabels(1 - core, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
                ys, xs = np.nonzero(core)
                tab = np.zeros((li.max() + 1, 3), np.float32)
                tab[li[ys, xs]] = L[ys, xs, :3]
                band = (a > 0) & (core == 0)
                L[band, :3] = tab[li[band]]
        elif name == 'fill_from_below':
            U = W.under_of(c, sid).astype(np.float32)
            x0, y0, x1, y1 = J['box']
            dE = np.linalg.norm(W.lab(cv2.GaussianBlur(np.clip(L[..., :3], 0, 255).astype(np.uint8), (0, 0), 1.2)) -
                                W.lab(cv2.GaussianBlur(U.astype(np.uint8), (0, 0), 1.2)), axis=2)
            m = np.zeros(A.shape, np.uint8)
            m[y0:y1, x0:x1] = (dE[y0:y1, x0:x1] < J.get('dE', 6)).astype(np.uint8)
            m = cv2.morphologyEx(m, cv2.MORPH_OPEN, k3(2))
            L[..., 3] = L[..., 3] * (1 - soft(m))
            r['px'] = int(m.sum())
        elif name == 'span_fill':
            # a hole the old neighbour left in this layer: each row of the box filled between its leftmost and rightmost
            # opaque pixels (cols mode: each column between its top and bottom), the RGB inpainted from the layer itself
            x0, y0, x1, y1 = J['box']
            sub = A[y0:y1, x0:x1]
            f = sub.copy()
            if J.get('mode', 'rows') == 'rows':
                for i in range(sub.shape[0]):
                    xs = np.nonzero(sub[i])[0]
                    if len(xs) >= 2:
                        f[i, xs.min():xs.max() + 1] = True
            else:
                for j in range(sub.shape[1]):
                    ys = np.nonzero(sub[:, j])[0]
                    if len(ys) >= 2:
                        f[ys.min():ys.max() + 1, j] = True
            hole = np.zeros(A.shape, np.uint8)
            hole[y0:y1, x0:x1] = (f & ~sub).astype(np.uint8)
            hole = cv2.dilate(hole, k3(1))
            rgb = np.clip(L[..., :3], 0, 255).astype(np.uint8)
            L[..., :3] = np.where(hole[..., None] > 0, cv2.inpaint(rgb, hole, 9, cv2.INPAINT_TELEA).astype(np.float32), L[..., :3])
            L[..., 3] = np.maximum(L[..., 3], hole * 255.0)
            a0 = np.maximum(a0, hole * 255.0)
            r['px'] = int(hole.sum())
        elif name == 'inpaint_dark':
            # a dark or light residue the edit drew inside this layer (the old neighbour's edge): inpainted from round it
            x0, y0, x1, y1 = J['box']
            rgb = np.clip(L[..., :3], 0, 255).astype(np.uint8)
            Ls = W.lab(rgb[y0:y1, x0:x1])[..., 0]
            med = cv2.medianBlur(np.clip(Ls * 2.55, 0, 255).astype(np.uint8), J.get('k', 41)).astype(np.float32) / 2.55
            dlt = J.get('dL', 10)
            bad = ((med - Ls) > dlt) if J.get('sign', 'dark') == 'dark' else ((Ls - med) > dlt)
            if 'med_min' in J:
                bad &= med > J['med_min']
            if J.get('max_blob'):
                nb, lbb, stb, _ = cv2.connectedComponentsWithStats(bad.astype(np.uint8))
                bad = np.isin(lbb, [i for i in range(1, nb) if stb[i, cv2.CC_STAT_AREA] <= J['max_blob']])
            bad = cv2.dilate((bad & A[y0:y1, x0:x1]).astype(np.uint8), k3(J.get('grow', 2)))
            sub = np.ascontiguousarray(rgb[y0:y1, x0:x1])
            L[y0:y1, x0:x1, :3] = np.where(bad[..., None] > 0, cv2.inpaint(sub, bad, 9, cv2.INPAINT_TELEA), sub).astype(np.float32)
            r['px'] = int(bad.sum())
        elif name == 'take_from':
            # pixels of this product that a shared edit's cut put in another step's layer (the basket rim in the lamp's),
            # moved here: that layer's QA'd pixels in the box go under this layer's (this slot is above it)
            Lo_ = cv2.imread(os.path.join(W.sdir(c, J['step']), 'qa1', 'layer.png'), -1).astype(np.float32)
            B = np.zeros(A.shape, np.float32)
            x0, y0, x1, y1 = J['box']
            B[y0:y1, x0:x1] = 1
            ab = Lo_[..., 3] / 255.0 * B
            na = a + ab * (1 - a)
            L[..., :3] = np.where(na[..., None] > 1e-4, (L[..., :3] * a[..., None] + Lo_[..., :3] * (ab * (1 - a))[..., None]) / np.maximum(na, 1e-4)[..., None], L[..., :3])
            L[..., 3] = na * 255
            a0 = np.maximum(a0, L[..., 3])
            r['px'] = int((ab > 0).sum())
        elif name == 'zone_fade':
            # the shadow faded to nothing over J px inside the step's zone edge (no box edge where the zone cut it)
            Z = W.zone(c, c['steps'][sid], A.shape).astype(np.uint8)
            dz = cv2.distanceTransform(Z, cv2.DIST_L2, 5)
            f = np.clip(dz / float(J), 0, 1)
            S = 255 - (255 - S) * f
        elif name == 'shadow_ring':
            dist = cv2.distanceTransform(1 - (a > 0.05).astype(np.uint8), cv2.DIST_L2, 5)
            R = float(J)
            fade = np.clip(1 - (dist - 0.5 * R) / (0.5 * R), 0, 1)
            S = 255 - (255 - S) * fade
        elif name == 'shadow_soften':
            D = 255 - S
            D = cv2.GaussianBlur(D, (0, 0), float(J))
            S = 255 - D
        elif name == 'shadow_close':
            # a crescent shadow with an unshadowed ring inside (it reads as a light halo): its darkening closed and smoothed
            Dk = (255 - S) / 255.0
            Dk = cv2.morphologyEx(Dk.astype(np.float32), cv2.MORPH_CLOSE, k3(int(J)))
            S = 255 * (1 - cv2.GaussianBlur(Dk, (0, 0), 1.2))
        elif name == 'set_lab':
            # a colour fix in code: the product's core moved to the colour of our QA'd studio still in this frame's light
            # (mean shift to the target, the texture kept at k x its spread)
            core = a > 0.5
            if 'box' in J:
                x0, y0, x1, y1 = J['box']; bm = np.zeros_like(core); bm[y0:y1, x0:x1] = True; core &= bm
            mu = lab[core].mean(0)
            tgt = np.array(J['lab'], np.float32)
            new_ = tgt + (lab - mu) * J.get('k', 0.7)
            w = core.astype(np.float32)[..., None]
            mix = lab * (1 - w) + new_ * w
            u8 = np.dstack([mix[..., 0] * 255 / 100, mix[..., 1] + 128, mix[..., 2] + 128])
            L[..., :3] = cv2.cvtColor(np.clip(u8 + 0.5, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)
            r['mean_before'] = [round(float(v), 1) for v in mu]
        elif name == 'minus_label':
            # alpha 0 on a clay label (the rug drawn over the bed frame that stands on it)
            ids = cv2.imread(W.X(c['ids'] + '.png'), cv2.IMREAD_UNCHANGED); ids = ids[..., 0] if ids.ndim == 3 else ids
            nm = json.load(open(W.X(c['ids'] + '.json')))
            m = np.isin(ids, [nm[x] for x in J['labels']]).astype(np.uint8)
            if J.get('erode'):
                m = cv2.erode(m, k3(J['erode']))
            if 'box' in J:
                x0, y0, x1, y1 = J['box']; bm = np.zeros_like(m); bm[y0:y1, x0:x1] = 1; m &= bm
            L[..., 3] = L[..., 3] * (1 - soft(m, 0.8))
            r['px'] = int(m.sum())
        elif name == 'shadow_minus':
            B = np.zeros(A.shape, np.float32)
            for x0, y0, x1, y1 in J:
                B[y0:y1, x0:x1] = 1
            B = cv2.GaussianBlur(B, (0, 0), 6)
            S = 255 - (255 - S) * (1 - B)
        elif name == 'shadow_cap':
            out = a < 0.05
            S = np.where(out, np.maximum(S, 255 * (1 - float(J))), S)
        elif name == 'core_contrast':
            # G3: a black product keeps a true black: the core's L* spread restored round a darker mean, a*/b* toward neutral
            core = cv2.erode((a > 0.98).astype(np.uint8), k3(3)) > 0
            lab2 = lab.copy()
            mL = float(np.median(lab[core, 0]))
            tL = J.get('toward_L', 16.0)
            lab2[..., 0] = np.where(a > 0, np.clip(tL + (lab[..., 0] - mL) * J.get('gain', 1.6), 2, 100), lab[..., 0])
            # only the dark body (not the reveal round it), weighted by darkness
            w = np.clip((J.get('L_body', 45) - lab[..., 0]) / 10, 0, 1) * (a > 0)
            w = cv2.GaussianBlur(w.astype(np.float32), (0, 0), 1.0)
            for ch in (1, 2):
                lab2[..., ch] = lab[..., ch] * (1 - J.get('neutral_ab', 0.7))
            mix = lab * (1 - w[..., None]) + lab2 * w[..., None]
            u8 = np.dstack([mix[..., 0] * 255 / 100, mix[..., 1] + 128, mix[..., 2] + 128])
            L[..., :3] = cv2.cvtColor(np.clip(u8 + 0.5, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)
            r['median_L_before'] = round(mL, 1)
            core2 = core & (w > 0.5)
            r['median_L_after'] = round(float(np.median(W.lab(np.clip(L[..., :3], 0, 255).astype(np.uint8))[core2, 0])), 1) if core2.any() else None
        elif name == 'keep_bed_support':
            # (round 4) the bedding alpha cut to the bed and duvet support: the duvet (outside the `outside` polygons, drawn
            # along the drape edge) plus the plate's mattress footprint (its bright low-chroma slab grown from `seed`,
            # convex hull, grown `grow` px), so the mattress never shows beside the drape; wainscot, plinth and floor go
            P_ = W.canvas_of(c, c['plate'])
            labP = W.lab(cv2.GaussianBlur(P_, (0, 0), 1.5))
            m = ((labP[..., 0] > J.get('L_min', 55)) & (np.hypot(labP[..., 1], labP[..., 2]) < J.get('chroma_max', 6))).astype(np.uint8)
            m = cv2.morphologyEx(m, cv2.MORPH_OPEN, k3(2))
            nb, lbb, _, _ = cv2.connectedComponentsWithStats(m)
            sx, sy = J['seed']
            m = (lbb == lbb[sy, sx]).astype(np.uint8)
            cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            hh = np.zeros_like(m)
            if J.get('hull', True):
                cv2.fillPoly(hh, [cv2.convexHull(np.vstack(cs))], 1)
            else:   # the slab itself (holes filled): a hull bridges the concave corners onto the wainscot
                hh = W.fill_holes(np.pad(m, 1))[1:-1, 1:-1].astype(np.uint8)
            for pp in J.get('mattress_polys', []):   # the mattress side the threshold misses (in shade), drawn from the plate
                cv2.fillPoly(hh, [np.array(pp, np.int32)], 1)
            matt = cv2.dilate(hh, k3(J.get('grow', 4)))
            if J.get('feather'):   # a wider blend where the edit's floor / wainscot meets the plate's (no seam)
                matt = np.clip(cv2.GaussianBlur(matt.astype(np.float32), (0, 0), J['feather']) * 2.0, 0, 1)
            out_ = np.zeros(A.shape, np.uint8)
            for pp in J['outside']:
                cv2.fillPoly(out_, [np.array(pp, np.int32)], 1)
            for cv in J.get('cover', []):   # the mattress beside the drape covered with the plate's own wall / floor, taken
                # `from` = [dx, dy] away along the plinth line, so the wainscot runs on to the drape (no ghost of the edit's)
                x0_, y0_, x1_, y1_ = cv['box']
                dx_, dy_ = cv['from']
                reg = np.zeros(A.shape, np.float32)
                reg[y0_:y1_, x0_:x1_] = ((matt[y0_:y1_, x0_:x1_] > 0) & (out_[y0_:y1_, x0_:x1_] > 0)).astype(np.float32)
                reg = np.clip(cv2.GaussianBlur(reg, (0, 0), 1.0) * 1.5, 0, 1) * (out_ > 0)
                srcP = np.roll(np.roll(P_.astype(np.float32), -dy_, 0), -dx_, 1)
                L[..., :3] = L[..., :3] * (1 - reg[..., None]) + srcP * reg[..., None]
                L[..., 3] = np.maximum(L[..., 3], reg * 255)
                r.setdefault('cover_px', []).append(int((reg > 0.5).sum()))
            keep = np.maximum(soft((out_ == 0).astype(np.uint8), 0.8), matt.astype(np.float32))
            L[..., 3] = L[..., 3] * keep
            r['mattress_px'] = int(hh.sum())
            r['px'] = int(((a > 0) & (keep < 0.01)).sum())
        elif name == 'clone':
            # (round 4) a damaged patch of the product rebuilt from its own texture `from` = [dx, dy] away (RGB and alpha of
            # the source), its low frequencies matched to the patch's surroundings, feathered (no box edge)
            x0, y0, x1, y1 = J['box']
            dx, dy = J['from']
            fe = J.get('feather', 6)
            B = np.zeros(A.shape, np.float32)
            B[y0:y1, x0:x1] = 1
            B = cv2.GaussianBlur(B, (0, 0), fe / 2.0)
            src_ = np.roll(np.roll(L, -dy, 0), -dx, 1)
            if J.get('match', True):
                sg = J.get('tone_sigma', 12)
                lp_dst = cv2.GaussianBlur(L[..., :3], (0, 0), sg)
                lp_src = cv2.GaussianBlur(src_[..., :3], (0, 0), sg)
                src_[..., :3] = src_[..., :3] + (lp_dst - lp_src) * J.get('match_k', 0.6)
            keep_a = J.get('keep_alpha', True)
            L[..., :3] = L[..., :3] * (1 - B[..., None]) + src_[..., :3] * B[..., None]
            if not keep_a:
                L[..., 3] = L[..., 3] * (1 - B) + src_[..., 3] * B
            r['px'] = int((B > 0.5).sum())
        elif name == 'bleed':
            # (round 4) the RGB round the product's core (the edge band and the transparent pixels within n px) set to a
            # normalised blur of the core's own RGB: a new outline then never pulls in the wall's colour (no light rim)
            n_ = int(J.get('n', 8))
            core = cv2.erode((a > 0.98).astype(np.uint8), k3(J.get('erode', 2)))
            dist = cv2.distanceTransform(1 - core, cv2.DIST_L2, 5)
            band = (core == 0) & (dist <= n_)
            sg = J.get('sigma', 3)
            cf = core.astype(np.float32)
            nb_ = cv2.GaussianBlur(L[..., :3] * cf[..., None], (0, 0), sg) / np.maximum(cv2.GaussianBlur(cf, (0, 0), sg), 1e-3)[..., None]
            for _ in range(3):   # reach further than one sigma
                cf2 = np.maximum(cf, (cv2.GaussianBlur(cf, (0, 0), sg) > 0.05).astype(np.float32))
                nb2 = cv2.GaussianBlur(nb_ * cf2[..., None], (0, 0), sg) / np.maximum(cv2.GaussianBlur(cf2, (0, 0), sg), 1e-3)[..., None]
                nb_ = np.where(cf[..., None] > 0, nb_, nb2); cf = cf2
            L[..., :3] = np.where(band[..., None], nb_, L[..., :3])
            r['px'] = int(band.sum())
        elif name == 'restore_from':
            # (round 4) product pixels an earlier fix cut away, restored from an earlier version of this layer (`src`, e.g.
            # qa1): inside the box, where that version is opaque and has the product's lightness (L* >= L_min), so a
            # neighbour's grey bar or shadow is not brought back
            Lq = cv2.imread(os.path.join(W.sdir(c, sid), J.get('src', 'qa1'), 'layer.png'), -1).astype(np.float32)
            labq = W.lab(np.clip(Lq[..., :3], 0, 255).astype(np.uint8))
            x0, y0, x1, y1 = J['box']
            g = np.zeros(A.shape, np.uint8)
            g[y0:y1, x0:x1] = ((Lq[y0:y1, x0:x1, 3] > 127) & (labq[y0:y1, x0:x1, 0] >= J.get('L_min', 70))).astype(np.uint8)
            g = cv2.morphologyEx(g, cv2.MORPH_CLOSE, k3(J.get('close', 2)))
            g = W.fill_holes(np.pad(g, 1))[1:-1, 1:-1] & (Lq[..., 3] > 0).astype(np.uint8)
            new = (g > 0) & (L[..., 3] < 250)
            L[..., :3] = np.where(new[..., None], Lq[..., :3], L[..., :3])
            L[..., 3] = np.where(new, np.maximum(L[..., 3], Lq[..., 3]), L[..., 3])
            a0 = np.maximum(a0, L[..., 3])
            r['px'] = int(new.sum())
        elif name == 'restore_shaded':
            # (round 4) the rug under the bed: where an earlier version (`src`) had the rug and the plate is in the deep
            # shadow under the bed frame (plate L* < L_max), the rug comes back with the plate's shading (its luma scaled
            # to the plate's, smoothed), so the rug runs on under the bed in shadow instead of a black wedge
            Lq = cv2.imread(os.path.join(W.sdir(c, sid), J.get('src', 'qa1'), 'layer.png'), -1).astype(np.float32)
            P_ = W.canvas_of(c, c['plate']).astype(np.float32)
            labP = W.lab(P_.astype(np.uint8))
            x0, y0, x1, y1 = J['box']
            g = np.zeros(A.shape, np.uint8)
            g[y0:y1, x0:x1] = ((Lq[y0:y1, x0:x1, 3] > 0) & (labP[y0:y1, x0:x1, 0] < J.get('L_max', 30))).astype(np.uint8)
            g = cv2.morphologyEx(g, cv2.MORPH_OPEN, k3(1))
            Y = lambda im: 0.299 * im[..., 2] + 0.587 * im[..., 1] + 0.114 * im[..., 0] + 1.0
            sg = J.get('sigma', 6)
            ratio = cv2.GaussianBlur(Y(P_), (0, 0), sg) / cv2.GaussianBlur(Y(Lq[..., :3]), (0, 0), sg)
            ratio = np.clip(ratio * J.get('gain', 1.0), J.get('min', 0.1), 1.0)
            w = cv2.GaussianBlur(g.astype(np.float32), (0, 0), 1.2)
            new_rgb = Lq[..., :3] * ratio[..., None]
            cur = L[..., 3] / 255.0
            na = np.maximum(cur, w * Lq[..., 3] / 255.0)
            L[..., :3] = np.where((w > 0)[..., None] & (cur < 0.99)[..., None],
                                  (L[..., :3] * cur[..., None] + new_rgb * (na - cur)[..., None]) / np.maximum(na, 1e-4)[..., None], L[..., :3])
            L[..., 3] = na * 255
            a0 = np.maximum(a0, L[..., 3])
            r['px'] = int(g.sum())
        elif name == 'contact_shadow':
            # (round 4) a soft contact shadow under a standing product's base, in code: a filled ellipse (the footprint,
            # shifted away from the window light), blurred, its darkening `strength`, outside the product only
            cx_, cy_, rx_, ry_ = J['ellipse']
            E = np.zeros(A.shape, np.float32)
            cv2.ellipse(E, (int(cx_), int(cy_)), (int(rx_), int(ry_)), 0, 0, 360, 1.0, -1)
            E = cv2.GaussianBlur(E, (0, 0), J.get('sigma', 6))
            Dk = E * J.get('strength', 0.35) * (1 - a)
            S = np.minimum(S, 255 * (1 - Dk))
            r['peak'] = round(float(Dk.max()), 3)
        elif name == 'fill_alpha_holes':
            # (round 4) holes inside the product: enclosed holes and narrow slits (a morphological close of n px) inside the
            # box made opaque, the RGB inpainted from the layer round them (grow_rgb px wider, so a dark outline goes too)
            x0, y0, x1, y1 = J['box']
            sub = A[y0:y1, x0:x1].astype(np.uint8)
            f = W.fill_holes(np.pad(sub, 1))[1:-1, 1:-1] | cv2.morphologyEx(sub, cv2.MORPH_CLOSE, k3(J.get('close', 3)))
            hole = np.zeros(A.shape, np.uint8)
            hole[y0:y1, x0:x1] = ((f > 0) & (sub == 0)).astype(np.uint8)
            if J.get('max_area'):
                nb, lbb, stb, _ = cv2.connectedComponentsWithStats(hole)
                hole = np.isin(lbb, [i for i in range(1, nb) if stb[i, cv2.CC_STAT_AREA] <= J['max_area']]).astype(np.uint8)
            rgbm = cv2.dilate(hole, k3(J.get('grow_rgb', 1)))
            if J.get('ellipse'):   # the whole blotch round the hole (its light rim and dark outline are opaque layer pixels)
                cx_, cy_, rx_, ry_ = J['ellipse']
                cv2.ellipse(rgbm, (cx_, cy_), (rx_, ry_), 0, 0, 360, 1, -1)
            rgb = np.clip(L[..., :3], 0, 255).astype(np.uint8)
            if J.get('clone'):   # tone from the drape round the hole (normalised blur), grain from the drape `clone` = [dx, dy] away
                dx, dy = J['clone']
                src_ = np.roll(np.roll(L[..., :3], dy, 0), dx, 1)
                valid = ((rgbm == 0) & A).astype(np.float32)
                sg = J.get('tone_sigma', 8)
                lp = cv2.GaussianBlur(L[..., :3] * valid[..., None], (0, 0), sg) / np.maximum(cv2.GaussianBlur(valid, (0, 0), sg), 1e-3)[..., None]
                hp = src_ - cv2.GaussianBlur(src_, (0, 0), 3)
                fw = np.clip(cv2.GaussianBlur(cv2.dilate(rgbm, k3(2)).astype(np.float32), (0, 0), 2.0), 0, 1)[..., None]
                L[..., :3] = L[..., :3] * (1 - fw) + (lp + hp) * fw
            else:
                inp_ = cv2.inpaint(rgb, rgbm, J.get('radius', 9), cv2.INPAINT_TELEA).astype(np.float32)
                if J.get('grain_from'):   # the inpaint's flat patch given the grain of the drape at (x - dx, y - dy): `grain_from` = [dx, dy]
                    gx, gy = J['grain_from']
                    src_ = np.roll(np.roll(L[..., :3], gy, 0), gx, 1)
                    inp_ = inp_ + (src_ - cv2.GaussianBlur(src_, (0, 0), 2.0))
                L[..., :3] = np.where(rgbm[..., None] > 0, inp_, L[..., :3])
            L[..., 3] = np.maximum(L[..., 3], hole * 255.0)
            a0 = np.maximum(a0, L[..., 3])
            r['px'] = int(hole.sum())
        elif name == 'smooth':
            # (round 4) a ragged blotch inside the product (a cream lobe, a speck): the box's RGB replaced by a median and
            # Gaussian of itself, the fine grain (sigma 1.5 high-pass) kept, with a feathered edge (no box edge)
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
        elif name == 'mirror_piece':
            # (round 4) one piece of the layer (an alpha component inside src_box) mirrored left-right and placed with its
            # bbox centre at `to`, scaled by `scale`; the old pieces in clear_boxes are removed first (alpha and shadow)
            for bx0, by0, bx1, by1 in J.get('clear_boxes', []):
                L[by0:by1, bx0:bx1, 3] = 0
                S[by0:by1, bx0:bx1] = 255
            x0, y0, x1, y1 = J['src_box']
            P = np.zeros_like(L)
            P[y0:y1, x0:x1] = L[y0:y1, x0:x1]
            Ps = np.full(S.shape, 255.0, np.float32)
            Ps[y0:y1, x0:x1] = S[y0:y1, x0:x1]
            ys, xs = np.nonzero(P[..., 3] > 0)
            cx, cy = (xs.min() + xs.max()) / 2.0, (ys.min() + ys.max()) / 2.0
            s_ = J.get('scale', 1.0)
            tx, ty = J['to']
            M = np.float32([[-s_, 0, tx + s_ * cx], [0, s_, ty - s_ * cy]])
            Hh, Ww = A.shape
            pa = P[..., 3:4] / 255.0
            pm = np.dstack([P[..., :3] * pa, pa])
            wp = cv2.warpAffine(pm, M, (Ww, Hh), flags=cv2.INTER_AREA if s_ < 1 else cv2.INTER_LINEAR, borderValue=0)
            wa = np.clip(wp[..., 3], 0, 1)
            rgbw = wp[..., :3] / np.maximum(wa, 1e-4)[..., None]
            na = wa + (L[..., 3] / 255.0) * (1 - wa)
            L[..., :3] = np.where(na[..., None] > 1e-4, (rgbw * wa[..., None] + L[..., :3] * ((L[..., 3] / 255.0) * (1 - wa))[..., None]) / np.maximum(na, 1e-4)[..., None], L[..., :3])
            L[..., 3] = na * 255
            # the shadow mirrored too would fall toward the window: keep the source piece's shadow offset (not mirrored)
            Dk = (255 - Ps) / 255.0
            Ms = np.float32([[s_, 0, tx - s_ * cx], [0, s_, ty - s_ * cy]])
            Dw = cv2.warpAffine(Dk.astype(np.float32), Ms, (Ww, Hh), borderValue=0)
            S = np.minimum(S, 255 * (1 - Dw))
            a0 = np.maximum(a0, L[..., 3])
            r['from_centre'] = [round(float(cx), 1), round(float(cy), 1)]
            r['px'] = int((wa > 0).sum())
        else:
            raise SystemExit('unknown op ' + name)
        rec['ops'].append(r)
    # the alpha never grows beyond the QA'd support (RND2)
    L[..., 3] = np.where(a0 > 0, np.minimum(L[..., 3], 255), 0)
    S = np.where(S > 251.5, 255, S)
    Lo = np.clip(L + 0.5, 0, 255).astype(np.uint8)
    So = np.clip(S + 0.5, 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(d, 'layer.png'), Lo)
    cv2.imwrite(os.path.join(d, 'shadow.png'), So)
    rec['alpha_px_before'] = int((a0 > 0).sum())
    rec['alpha_px_after'] = int((Lo[..., 3] > 0).sum())
    json.dump(rec, open(os.path.join(d, 'postfix.json'), 'w'), indent=1)
    print(sid, 'alpha', rec['alpha_px_before'], '->', rec['alpha_px_after'])
    return rec


if __name__ == '__main__':
    fr, spec = sys.argv[1], sys.argv[2]
    c = W.load_cfg(f'{SCR}/fb128/{fr}/cfg.json')
    S = json.load(open(spec))
    only = sys.argv[3].split(',') if len(sys.argv) > 3 else None
    for sid, ops in S.items():
        if only and sid not in only:
            continue
        run(c, sid, ops, src=os.environ.get('SRC', 'qa1'))
