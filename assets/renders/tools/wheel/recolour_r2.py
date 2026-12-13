"""recolour_r2.py <spec_r2.json> [--only <cfg>,<cfg>] [--out <run.json>]: FB82 round 2 (render-agent 2026-12-13), the code recolours again
with three fixes from qa-fb82-recolour-2026-12-13 (0 tokens, no var2). Everything is written to the scratch ($WR/rooms/<cfg>/opt/); the
repo is read only (publish copies what passed into a new folder fb82-r2/).

1. The colours are MEASURED, not the card's hex: from_lab / to_lab are the Lab of the SKU photographs' product area
   (measure_colours.py -> assets/renders/tools/wheel/measured-colours-2026-12-13.json). The photograph itself is never an input:
   only its measured Lab value is.
2. A tight mask: product_weight (the room margin of the cut's edge band) x a colour mask (linear chromaticity near the product's own,
   thresholds from the product's core; components kept only where they touch the core; a pot: only below the trunk's narrowing) -> no
   colour on a bench, a rug, a trunk, soil or a shadow. In the edge band the colour change is ADDED in proportion to the product's
   share of the pixel (unmixing), so the old colour leaves no outline and the room's share is not recoloured.
3. Hue kept: after the linear-light ratio, the hue is held to the target's hue as the room renders it (predicted: the default's own
   measured colour x to / from); in highlights above the body's L* + 8 only the chroma is set (no L* change, chroma capped at the
   target's), so a sunlit dapple stays a lighter tone of the same colour and never turns teal.
   `clusters: 2` (a set of two items rendered in two colours, D2-J towels): each pixel's own cluster colour is its source.

Gates as recolour_batch.py (RND2, shadow, pasted, pix x1/x3) and dE: the option's body colour against the target as the room renders it
(<= 5), and exposure-matched against the measured SKU colour no more than 5 above the default's against its measured source."""
import json, os, sys, time
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edit as ED  # noqa: E402
from recolour_layer import recolour_rgba, product_weight, lab_lin, lin, srgb  # noqa: E402
import recolour_batch as RB  # noqa: E402
from hd_paths import WR  # noqa: E402
from common import de00  # noqa: E402

GRAIN_SIGMA = 0.8
lab_f = lambda rgb01: cv2.cvtColor(np.clip(rgb01, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab).astype(np.float64)
rgb_f = lambda lab: np.clip(cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_Lab2RGB).astype(np.float64), 0, 1)



def room_target(room_body, cf, ct):
    """the target as the room renders it: L* from the luminance ratio (room body / measured source) applied to the measured target; the
    chroma scaled by the room's own chroma ratio of the source (0.5-1.5, when the source is chromatic), the hue the target's plus the
    room's hue shift of the source (at most 15 deg, when the source is chromatic). A per-channel light ratio would turn a neutral target
    blue where the render desaturates a warm source (round 2: the dark-grey runner read navy)."""
    Y = lambda c: float(lab_lin(c) @ [0.2126, 0.7152, 0.0722])
    k = Y(room_body) / max(Y(cf), 1e-6)
    Lt = float(lab_f(srgb(np.clip(lab_lin(np.array([ct[0], 0, 0])) * k, 0, 1))[None, None])[0, 0][0])
    Cs, Cr, Ct = np.hypot(cf[1], cf[2]), np.hypot(room_body[1], room_body[2]), np.hypot(ct[1], ct[2])
    hs, hr, ht = np.arctan2(cf[2], cf[1]), np.arctan2(room_body[2], room_body[1]), np.arctan2(ct[2], ct[1])
    kc = float(np.clip(Cr / Cs, 0.5, 1.5)) if Cs > 8 else 1.0
    dh = float(np.clip(np.angle(np.exp(1j * (hr - hs))), -np.radians(15), np.radians(15))) if Cs > 8 and Cr > 6 else 0.0
    C = Ct * kc; h = ht + dh
    return np.array([Lt, C * np.cos(h), C * np.sin(h)])

def colour_mask(L, pw, extra=None):
    """the product's own colour: linear chromaticity distance to the core's, soft thresholds from the core; components touching the core"""
    a = L[..., 3]
    l0 = lin(cv2.GaussianBlur(L[..., :3].astype(np.float64) / 255, (0, 0), 1.2))
    s = np.maximum(l0.sum(2, keepdims=True), 1e-4); ch = l0 / s
    din = cv2.distanceTransform((a > 0).astype(np.uint8), cv2.DIST_L2, 5)
    core = (din > 10) & (a == 255) & (pw > 0.99) & (s[..., 0] > 0.02)
    if extra is not None:
        core &= extra > 0.5
    if core.sum() < 200:
        return np.ones(a.shape), dict(note='core too small: no colour mask')
    cP = np.median(ch[core], 0)
    d = np.linalg.norm(ch - cP, axis=2)
    dark = s[..., 0] < 0.02          # very dark: chromaticity is noise; judged by the neighbourhood
    d = np.where(dark, cv2.GaussianBlur(np.where(dark, 0, d), (0, 0), 4) / np.maximum(cv2.GaussianBlur((~dark).astype(np.float64), (0, 0), 4), 1e-3), d)
    t1 = float(np.percentile(d[core], 95)); t2 = max(t1 * 2.0, t1 + 0.015)
    cw = np.clip((t2 - d) / (t2 - t1), 0, 1) * (a > 0)
    # a highlight of the product (a sunlit dapple, a lit fold) is whiter than its body: lighter than the core's median and no more
    # chromatic than it, inside the product's own region (product_weight), is the product too
    lab = cv2.cvtColor(L[..., :3].astype(np.float32) / 255, cv2.COLOR_RGB2Lab)
    Lc = float(np.median(lab[..., 0][core])); Cc = float(np.median(np.hypot(lab[..., 1], lab[..., 2])[core]))
    bright = np.clip((lab[..., 0] - Lc) / 6, 0, 1) * (np.hypot(lab[..., 1], lab[..., 2]) < Cc + 6) * (pw > 0.5)
    cw = np.maximum(cw, bright * (a > 0))
    m = cv2.morphologyEx((cw > 0.5).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))   # thin bridges to a rug / a bench cut
    n, lb, st, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros(a.shape, np.uint8)
    for i in range(1, n):
        comp = lb == i
        if (core & comp).sum() > 0.05 * min(comp.sum(), core.sum()) or (core & comp).sum() > 400:
            keep[comp] = 1
    keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))     # the weave's own dark pits back in
    keep = cv2.GaussianBlur(cv2.dilate(keep, np.ones((5, 5), np.uint8)).astype(np.float64), (0, 0), 1.0)
    return np.clip(cw * keep, 0, 1), dict(t1=round(t1, 4), t2=round(t2, 4), chroma_core=[round(float(v), 4) for v in cP], core_px=int(core.sum()))


def recolour_r2(L, under, cf, ct, room_body, extra=None, clusters=0, src_labs=None, use_cmask=True, w_floor=None):
    """-> (new RGBA, info). cf, ct: measured Lab (from, to); room_body: the layer's own measured body colour (pre-grade)"""
    pw = product_weight(L, under)
    if clusters or not use_cmask:   # two colours by design (the chromaticity mask would cut one), or a studio matte that is the product already
        cw, cinfo = np.ones(pw.shape), dict(note='clusters: product_weight only')
    else:
        cw, cinfo = colour_mask(L, pw, extra)
    w = pw * cw * (extra if extra is not None else 1)
    if w_floor is not None:            # a studio matte: the product's own pixels fully coloured even where it is the backdrop's colour
        w = np.maximum(w, w_floor)
    w = np.where(w < 0.02, 0.0, w)       # below 2 % the pixel is the room's: kept exactly
    rgb0 = L[..., :3].astype(np.float64) / 255; l0 = lin(rgb0)
    T = lab_lin(room_body) / np.maximum(lab_lin(cf), 1e-4)       # the room's light on this product
    pred_lin = np.clip(T * lab_lin(ct), 0, 1)
    chromatic_src = float(np.hypot(cf[1], cf[2])) >= 15      # a near-neutral source: the room's light per channel (von Kries); a chromatic one: Lab
    if chromatic_src:
        pred = room_target(room_body, cf, ct)
    else:                  # von Kries for L* and chroma; the hue no further than 15 deg from the measured target's (the warm room's own shift of the default is ~10 deg)
        pv = lab_f(srgb(pred_lin)[None, None])[0, 0]; Cv = float(np.hypot(pv[1], pv[2]))
        ht = float(np.arctan2(ct[2], ct[1])); hv = float(np.arctan2(pv[2], pv[1]))
        h = ht + float(np.clip(np.angle(np.exp(1j * (hv - ht))), -np.radians(15), np.radians(15))) if np.hypot(ct[1], ct[2]) > 6 else hv
        pred = np.array([pv[0], Cv * np.cos(h), Cv * np.sin(h)])
    if clusters:          # each pixel's own cluster (in the room) is its source; the room's light T from the sources' SKU colours
        px = lab_f(rgb0)[(w > 0.95)].astype(np.float32)[::5]
        _, lb, cen = cv2.kmeans(px, clusters, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.3), 4, cv2.KMEANS_PP_CENTERS)
        cen = cen.astype(np.float64)
        if src_labs:
            frac = np.bincount(lb.ravel(), minlength=len(cen)).astype(np.float64); frac /= frac.sum()
            order = np.argsort(cen[:, 0]); srcs = sorted(src_labs, key=lambda c: c[0])
            Ts = [lab_lin(cen[k]) / np.maximum(lab_lin(sv), 1e-4) for k, sv in zip(order, srcs)]
            T = sum(frac[k] * t for k, t in zip(order, Ts));       # the room's light, weighted by each item's share of the set
            cinfo['cluster_share'] = [round(float(frac[k]), 2) for k in range(len(cen))]; pred_lin = np.clip(T * lab_lin(ct), 0, 1); pred = lab_f(srgb(pred_lin)[None, None])[0, 0]
        lab0 = lab_f(cv2.GaussianBlur(rgb0, (0, 0), 3))
        dd = np.stack([np.linalg.norm(lab0 - c, axis=2) for c in cen], -1)
        lbl = np.argmin(dd, -1).astype(np.uint8)          # each item whole: the label smoothed over 31 px (a crease is not the other item)
        for _ in range(2):
            lbl = cv2.medianBlur(lbl, 31)
        sm = np.stack([(lbl == k).astype(np.float32) for k in range(len(cen))], -1)
        sm = np.dstack([cv2.GaussianBlur(sm[..., k], (0, 0), 3) for k in range(len(cen))]).astype(np.float64)
        sm /= np.maximum(sm.sum(-1, keepdims=True), 1e-6)
        src_lin = sum(sm[..., k:k + 1] * lab_lin(cen[k]) for k in range(len(cen)))
        ratio_px = pred_lin / np.maximum(src_lin, 1e-4)
        A = srgb(np.clip(l0 * ratio_px, 0, 1))
        cinfo['clusters'] = [[round(float(v), 1) for v in c] for c in cen]
        ratio = None
    else:
        An, ratio, _ = recolour_rgba(L, 'linear', cf, ct, keep_grain=GRAIN_SIGMA)
        A = An[..., :3].astype(np.float64) / 255
        ratio_px = ratio
    # the edge band: the colour change added in proportion to the product's share (unmixing), no outline of the old colour
    hw = (w > 0.9).astype(np.float64)
    Pl = cv2.GaussianBlur(l0 * hw[..., None], (0, 0), 6) / np.maximum(cv2.GaussianBlur(hw, (0, 0), 6), 1e-4)[..., None]
    B = srgb(np.clip(l0 + w[..., None] * Pl * (np.asarray(ratio_px) - 1), 0, 1))
    s = np.clip((w - 0.85) / 0.15, 0, 1)[..., None]
    out = A * s + B * (1 - s)
    # hue held to the target's as the room renders it; highlights: chroma only
    lo, l0b = lab_f(out), lab_f(rgb0)
    Co, ho = np.hypot(lo[..., 1], lo[..., 2]), np.arctan2(lo[..., 2], lo[..., 1])
    Cp, hp = float(np.hypot(pred[1], pred[2])), float(np.arctan2(pred[2], pred[1]))
    hl = np.clip((l0b[..., 0] - (room_body[0] + 8)) / 10, 0, 1)
    if Cp > 6:
        dh = np.angle(np.exp(1j * (ho - hp)))
        g = np.maximum(np.clip((np.abs(dh) - np.radians(4)) / np.radians(12), 0, 1), hl)
        h2 = ho - dh * g
    else:
        h2 = ho
    if chromatic_src and not clusters and Cp > 6:     # the body's chroma brought to the target's as the room renders it
        cm = (w > 0.95) & (hl < 0.1)
        if cm.sum() > 200:
            Co = Co * float(np.clip(Cp / max(np.median(Co[cm]), 1e-3), 0.5, 2.0))
    Ccap = np.where(hl > 0, np.minimum(Co, Cp + 2), Co) if Cp > 6 else np.minimum(Co, Cp + 2)
    C2 = Co * (1 - hl) + Ccap * hl if Cp > 6 else Ccap
    # the edge band (s < 1): its chroma no more than the mix of the old pixel's and the target's in the product's share (no cyan or blue
    # line where a dark shadow pixel took the colour change), its hue pulled to the target's in that share
    C0 = np.hypot(l0b[..., 1], l0b[..., 2])
    Cedge = (1 - w) * C0 + w * Cp * np.clip(lo[..., 0] / max(float(pred[0]), 1.0), 0.2, 1.3) + 2
    se = s[..., 0]
    C2 = np.where(se < 1, np.minimum(C2, Cedge), C2)
    if Cp > 6:
        h2 = ho - np.angle(np.exp(1j * (ho - hp))) * np.maximum(g, (1 - se) * np.clip(w * 2, 0, 1))
    Lx = lo[..., 0]
    new = rgb_f(np.dstack([Lx, C2 * np.cos(h2), C2 * np.sin(h2)]))
    new = np.where(w[..., None] > 0, new, rgb0)
    # pixels with w == 0 keep the default exactly; w > 0 carry the change already weighted (B) or full (A)
    Ln = L.copy()
    Ln[..., :3] = np.where(L[..., 3:4] > 0, np.clip(np.rint(new * 255), 0, 255), 0).astype(np.uint8)
    info = dict(cmask=cinfo, predicted_room_lab=[round(float(v), 1) for v in pred], room_light_T=[round(float(v), 4) for v in T],
                ratio_linear=[round(float(v), 4) for v in ratio] if ratio is not None else 'per cluster',
                weight_px=int((w > 0.5).sum()), alpha_px=int((L[..., 3] > 0).sum()), highlight_px=int(((hl > 0.5) & (w > 0.5)).sum()))
    return Ln, info, w, pred


def run_frame(cfg, items, log):
    os.makedirs(f'{WR}/rooms/{cfg}/opt', exist_ok=True); os.makedirs(f'{WR}/rooms/{cfg}/crops', exist_ok=True)
    r, pre0, disp0 = ED.room_cache(cfg)
    cache_bd, res = {}, []
    for it in items:
        t0 = time.time()
        rec = dict(key=it['key'], cfg=cfg, slot=it['mslot'], card=it['card'], colorway=it['colorway'], sku=it.get('sku'),
                   source_colour=it.get('source_colour'), from_lab=it.get('from_lab'), to_lab=it.get('to_lab'), gates={}, fails=list(it.get('fails') or []))
        if rec['fails']:
            res.append(rec); continue
        idx = r.idx(it['mslot'])
        if it['source'] == 'default':
            src = [r.layers[i] for i in idx]; swap_at = idx; drop = set(); src_rows = [r.rows[i] for i in idx]
        else:
            ex = [x for x in r.extra_rows if x['slot'] == it['mslot'] and str(x.get('product', '')).startswith(it['card'])]
            x = ex[0]
            Lx = ED.rd(r.path(x['layer']), 'RGBA'); Sx = ED.rd(r.path(x['shadow']), 'RGB') if x.get('shadow') else np.full(Lx.shape[:2] + (3,), 255, np.uint8)
            src = [(Lx, Sx)]; swap_at = [idx[0]]; drop = set(idx[1:]); src_rows = [x]
        rec['source'] = it['source']; rec['source_layers'] = [x['layer'] for x in src_rows]; rec['source_shadows'] = [x.get('shadow') for x in src_rows]
        cf, ct = np.array(it['from_lab'], float), np.array(it['to_lab'], float)
        bk = idx[0]
        if bk not in cache_bd:
            below = RB.below_of(r, bk); cache_bd[bk] = (below, RB.pasted(r, bk, *r.layers[bk], below))
        below, p_def = cache_bd[bk]
        rows_new, infos, wts = [], [], []
        for L, S in src:
            under = np.clip(np.rint(below.astype(np.float64) * S / 255), 0, 255).astype(np.uint8)
            extra = None
            if it.get('block'):         # regions outside the product's boundary, by hand (canvas polygons): never coloured
                bm = np.zeros(L.shape[:2], np.uint8)
                for poly in it['block']:
                    cv2.fillPoly(bm, [np.int32(poly)], 1)
                extra = 1 - cv2.GaussianBlur(bm.astype(np.float64), (0, 0), 0.8)
                rec['block'] = it['block']
            if it['mslot'] in RB.POT_SLOTS:
                top, note = RB.pot_top(L)
                if top is None:
                    rec['fails'].append('pot: ' + note); break
                yy = np.arange(L.shape[0])[:, None].astype(np.float64)
                extra = np.broadcast_to(np.clip((yy - top - 4) / 3.0, 0, 1), L.shape[:2]) * (extra if extra is not None else 1)
                rec['pot'] = note
            pw0 = product_weight(L, under)
            body = RB.body_colour([L], [pw0 * (extra if extra is not None else 1)])
            Ln, info, w, pred = recolour_r2(L, under, cf, ct, body, extra, it.get('clusters', 0),
                                            [np.array(v, float) for v in it.get('cluster_src_labs', [])] or None)
            info['room_body_lab'] = [round(float(v), 1) for v in body]
            rows_new.append((Ln, S)); infos.append(info); wts.append(w)
        if rec['fails']:
            res.append(rec); continue
        rec['recolour'] = infos
        p_opt = RB.pasted(r, bk, *rows_new[0], below)
        toe_note = None
        if (p_opt.get('black') or {}).get('below_by', 0) > 1.5 and (p_def.get('black') or {}).get('below_by', 0) <= 1.5:
            bl = p_opt['black']['plate_p05_L']
            rows_new = [(RB.toe(L, bl), S) for L, S in rows_new]
            toe_note = f"toe: the black lifted to the plate's p0.5 L* {bl} (it was {p_opt['black']['p05_L']})"
            p_opt = RB.pasted(r, bk, *rows_new[0], below)
        sc_d, sc_o = p_def.get('score', 0) or 0, p_opt.get('score', 0) or 0
        own_black = any(f.startswith('BLACK') for f in p_opt.get('fails', [])) and not any(f.startswith('BLACK') for f in p_def.get('fails', []))
        rec['gates']['pasted'] = dict(ok=bool(sc_o <= sc_d + 0.05 and not own_black), score=sc_o, default_score=sc_d, fails=p_opt.get('fails'),
                                      default_fails=p_def.get('fails'), toe=toe_note)
        # dE: option body vs the target as the room renders it; exposure-matched vs the measured SKU colour
        wm = [w * 1.0 for w in wts]
        d_c = RB.body_colour([L for L, _ in src], wm); o_c = RB.body_colour([L for L, _ in rows_new], wm)
        pred = np.array(infos[0]['predicted_room_lab'])
        dr = round(float(de00(o_c, pred)), 2)
        dd, do = RB.exp_matched(d_c, cf), RB.exp_matched(o_c, ct)
        rec['gates']['dE'] = dict(ok=bool(dr <= 5 and do <= dd + 5), de00_room=dr, option_lab=[round(float(v), 1) for v in o_c],
                                  predicted_lab=[round(float(v), 1) for v in pred], default_lab=[round(float(v), 1) for v in d_c],
                                  default_vs_measured_exp=dd, option_vs_measured_exp=do)
        swap = {i: rn for i, rn in zip(swap_at, rows_new)}
        p2, d2 = r.compose(swap=swap, drop=drop)
        reg = np.zeros(pre0.shape[:2], bool)
        for L, S in rows_new + [r.layers[i] for i in idx]:
            reg |= (L[..., 3] > 0) | (S < 255).any(2)
        chg_p, chg_d = (p2 != pre0).any(2), (d2 != disp0).any(2)
        rec['gates']['rnd2'] = dict(ok=bool(not (chg_p & ~reg).any() and not (chg_d & ~reg).any()), pre_outside_px=int((chg_p & ~reg).sum()),
                                    display_outside_px=int((chg_d & ~reg).sum()), display_changed_px=int(chg_d.sum()))
        rec['gates']['shadow'] = dict(ok=all(np.array_equal(S, S0) for (_, S), (_, S0) in zip(rows_new, src)), note="the default's shadow, unchanged")
        # spill: changed alpha pixels the mask calls not-product (w < 0.05) must be untouched
        rec['gates']['spill'] = dict(ok=all(int(((Ln[..., :3] != L0[..., :3]).any(2) & (w < 0.02) & (L0[..., 3] > 0)).sum()) == 0
                                             for (Ln, _), (L0, _), w in zip(rows_new, src, wts)),
                                     masked_out_px=[int(((w < 0.05) & (L0[..., 3] > 0)).sum()) for (L0, _), w in zip(src, wts)])
        od = f'{WR}/rooms/{cfg}/opt'
        files = []
        for k, (L, S) in enumerate(rows_new):
            sfx = '' if len(rows_new) == 1 else f'-{k + 1}'
            Image.fromarray(L, 'RGBA').save(f'{od}/{it["key"]}-layer{sfx}.png'); Image.fromarray(S).save(f'{od}/{it["key"]}-shadow{sfx}.png')
            Image.fromarray(np.clip(wts[k] * 255, 0, 255).astype(np.uint8)).save(f'{od}/{it["key"]}-weight{sfx}.png')
            files.append(dict(layer=f'{od}/{it["key"]}-layer{sfx}.png', shadow=f'{od}/{it["key"]}-shadow{sfx}.png'))
        rec['files'] = files
        L0 = rows_new[0][0]
        ys, xs = np.nonzero(L0[..., 3] > 0)
        x0, y0, x1, y1 = int(max(0, xs.min() - 8)), int(max(0, ys.min() - 8)), int(min(L0.shape[1], xs.max() + 9)), int(min(L0.shape[0], ys.max() + 9))
        rec['bbox_px'] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
        c3 = cv2.resize(L0[y0:y1, x0:x1], ((x1 - x0) * 3, (y1 - y0) * 3), interpolation=cv2.INTER_CUBIC)
        Image.fromarray(c3, 'RGBA').save(f'{od}/{it["key"]}-x3.png')
        p1, p3 = RB.pixcheck(files[0]['layer'], it['card']), RB.pixcheck(f'{od}/{it["key"]}-x3.png', it['card'])
        rec['gates']['pix'] = dict(ok=RB.verdict_of(p1) == 'no copy' and RB.verdict_of(p3) == 'no copy', x1=RB.verdict_of(p1), x3=RB.verdict_of(p3),
                                   x1_worst=p1.get('worst'), x3_worst=p3.get('worst'))
        os.remove(f'{od}/{it["key"]}-x3.png')
        pad = 60; H, W = d2.shape[:2]
        bx = [max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)]
        rec['crop_box'] = bx
        Image.fromarray(d2[bx[1]:bx[3], bx[0]:bx[2]]).save(f'{WR}/rooms/{cfg}/crops/{it["key"]}.png')
        Image.fromarray(disp0[bx[1]:bx[3], bx[0]:bx[2]]).save(f'{WR}/rooms/{cfg}/crops/default-{it["key"]}.png')
        rec['method'] = ('colour-only, in code (0 tokens): the default layer x the ratio of the two MEASURED SKU colours (Lab of the SKU photographs\' '
                         'product area, measured-colours-2026-12-13.json; no photograph is an input) in linear light; a tight mask (product_weight x '
                         'the product\'s own chromaticity, components touching the core' + (', the pot below the trunk' if it['mslot'] in RB.POT_SLOTS else '') +
                         '); the edge band by unmixing; the hue held to the target as the room renders it, highlights chroma only'
                         + ('; two clusters, each its own source' if it.get('clusters') else '') + (f'; {toe_note}' if toe_note else ''))
        rec['fails'] += [f'{g}: ' + json.dumps({k: v for k, v in d.items() if k != 'ok'}, ensure_ascii=False)[:220] for g, d in rec['gates'].items() if not d.get('ok')]
        rec['secs'] = round(time.time() - t0, 1)
        json.dump(rec, open(f'{od}/{it["key"]}.json', 'w'), indent=1, ensure_ascii=False)
        log(f"{cfg} {it['key']} {it['colorway']} {'PASS' if not rec['fails'] else 'FAIL ' + rec['fails'][0][:150]} ({rec['secs']}s)")
        res.append(rec)
    return res


def main():
    spec = json.load(open(sys.argv[1]))
    opt = dict(zip(sys.argv[2::2], sys.argv[3::2]))
    only = set(opt['--only'].split(',')) if opt.get('--only') else None
    out = opt.get('--out') or f'{WR}/run-r2.json'
    done = json.load(open(out)) if os.path.exists(out) else {}
    order = []
    for x in spec:
        if x['cfg'] not in order:
            order.append(x['cfg'])
    for cfg in order:
        if only and cfg not in only:
            continue
        done[cfg] = run_frame(cfg, [x for x in spec if x['cfg'] == cfg], lambda s: print(s, flush=True))
        json.dump(done, open(out, 'w'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    if sys.argv[1:2] in (['-h'], ['--help'], []):
        print(__doc__); raise SystemExit(0)
    main()
