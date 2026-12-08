#!/usr/bin/env python3
"""slot_m0med_fix1.py: the cushion wheel's sets B and C in fix1 (render-agent, 2026-12-08). 0 tokens. The originals are not touched.
  HD_M0MED_SCRATCH=<scratch m0-med> python3.12 -I -B slot_m0med_fix1.py <m0med_dir> <stage> <work>
From the r1 option layers (set-B.png / set-C.png, cut by slot_m0med.py from the in-context edits) and the fix1 split's fields:
 F6   set B's muslin throw (bedspread-cj-muslin-blanket-beige-150x200, "soft hemmed edge", no fringe): the fringe the edit kept from set
      A is cut at the hem line (found per 8 px column group where the throw's coverage stops being solid), a 1.5 px soft edge, the
      fringe's shadow on the bench front taken out and a soft hem shadow (6 px) left;
 B3   the step at the slot zone's lower edge (y 1350, under the throws on the bench front): the option's own shading fades out over the
      last 48 px of the zone, so nothing steps when the wheel turns;
 F1   the grade (grade_m0med_fix1.py, the product curve and the same exposure field as the frame), the shadows re-solved over the
      fix1 split's pre-grade composite under the cushions (below-cushions-pre.npy);
 F5   set B's florals: the rose motif toned to a* 10-14 inside the pair (the drawn colourway 2 at a* about 23); the SKU line for the
      coordinator (…795, colourway 2, same price) is in the hand-off, data/selections untouched;
 F7/B2 set C's Blue (L and hue / chroma toward the photo with the room's offset), Moss and Earthy Orange; set B's 911182 measured;
 RND2: each option against the fix1 default (set A) changes nothing outside the union of their regions.
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import split_m0med as SP  # noqa: E402
import grade_m0med_fix1 as G  # noqa: E402
import cushcol_m0med_fix1 as CC  # noqa: E402
from split_m0med_fix1 import fringe_clean, smooth_fill  # noqa: E402

ZONE = (1290, 900, 2245, 1350)
lab = SP.lab
dil = SP.dil


def hem_cut(rgba, x_min=1960):
    """the throw's fringe below its hem. The r1 cut made the fringe opaque (the bench front between the strands is in the layer), so
    the hem is found by texture: per 25 px column group, the first row where the horizontal high-pass std of L* (5-row mean) jumps
    over 1.5x the body's (and over 9); a robust line through them; everything below it (+1.5 px soft) leaves the layer"""
    a = rgba[..., 3]
    h, w = a.shape
    Lx = cv2.cvtColor(np.clip(rgba[..., :3], 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab)[..., 0]
    hp = Lx - cv2.GaussianBlur(Lx, (0, 0), 3)
    thr = (a > 0.5) & (np.arange(w)[None, :] > x_min)
    ys, xs = np.nonzero(thr)
    x0, x1, ytop = xs.min(), xs.max() + 1, ys.min()
    pts = []
    for gx in range(x0 + 3, x1 - 25, 25):
        col = thr[:, gx:gx + 25]
        rows = np.nonzero(col.any(1))[0]
        if len(rows) < 80:
            continue
        sd = np.array([np.std(hp[y, gx:gx + 25][col[y]]) if col[y].sum() > 10 else 0.0 for y in range(h)])
        sd = np.convolve(sd, np.ones(5) / 5, "same")
        body = sd[rows.min() + 60:rows.min() + 100]
        lim = max(1.5 * float(np.median(body)), 9.0)
        for y in range(rows.min() + 90, rows.max()):
            if sd[y] > lim:
                pts.append((gx + 12.5, y - 2.0))
                break
    if len(pts) < 3:
        return a, None, np.zeros_like(thr)
    P = np.array(pts)
    k, c = np.polyfit(P[:, 0], P[:, 1], 1)
    res = np.abs(P[:, 1] - (k * P[:, 0] + c))
    keep_ = res <= max(np.median(res) * 2.5, 3.0)
    k, c = np.polyfit(P[keep_, 0], P[keep_, 1], 1)
    hem = k * np.arange(w) + c
    yy = np.arange(h)[:, None].astype(float)
    keep = np.clip((hem[None, :] + 1.5 - yy) / 1.5, 0, 1)
    colr = (np.arange(w) > x_min)[None, :]
    newa = np.where(colr, a * keep, a)
    cut = (a > 0) & (newa < a - 1e-3)
    return newa, dict(points=[[round(float(x), 1), round(float(y), 1)] for x, y in pts], line=[round(float(k), 4), round(float(c), 1)],
                      x_range=[int(x0), int(x1)]), cut


def main(mdir, stage, work):
    scr = os.environ.get("HD_M0MED_SCRATCH", "")
    Fz = np.load(os.path.join(work, "grade-fields.npz"))
    F = dict(c=Fz["c"], outside=Fz["outside"], beam_w=None, beam_lut=None)
    below = np.load(os.path.join(work, "below-cushions-pre.npy")).astype(np.float32)
    wr = np.load(os.path.join(work, "below-cushions-wr.npy")).astype(np.float32)
    warm = Fz["warm"]
    off = json.load(open(os.path.join(work, "cush-offset.json")))
    man = json.load(open(os.path.join(work, "split-manifest-part-fix1.json")))
    rgb8 = lambda p: np.asarray(Image.open(p).convert("RGB"))
    rgba8 = lambda p: np.asarray(Image.open(p).convert("RGBA"))
    base = rgb8(os.path.join(stage, "plate-PMED-fix1.png"))
    h, w = base.shape[:2]
    layers = [(e["slot"], rgba8(os.path.join(stage, e["layer"])), rgb8(os.path.join(stage, e["shadow"]))) for e in man["layers"]]
    lights = [(l["lamps"][0], rgb8(os.path.join(stage, l["file"]))) for l in man["light"]]
    pub = SP.compose(base, layers, lights, skip=("framed-art",))
    defL = [L for k, L, S in layers if k == "cushions"][0]
    defS = [S for k, L, S in layers if k == "cushions"][0]
    def_region = dil((defL[..., 3] > 0) | (defS < 255).any(-1), 1)
    zone = np.zeros((h, w), bool)
    zone[ZONE[1]:ZONE[3], ZONE[0]:ZONE[2]] = True
    yy = np.arange(h)[:, None].astype(np.float32)
    rec = dict(offset=off)
    for name in ("B", "C"):
        L0 = rgba8(os.path.join(mdir, "layers", "cushions", f"set-{name}.png")).astype(np.float32) / 255
        S0 = rgb8(os.path.join(mdir, "shadows", "cushions", f"set-{name}.png")).astype(np.float32) / 255
        r = dict()
        a = L0[..., 3].copy()
        rgb = L0[..., :3].copy()
        S = S0.copy()
        if name == "B":
            a2, hinfo, cut = hem_cut(np.dstack([rgb, a]))
            if hinfo is not None:
                k_, c_ = hinfo["line"]
                hem = k_ * np.arange(w) + c_
                d = yy - hem[None, :]
                cols = np.zeros(w, bool)
                cols[hinfo["x_range"][0]:hinfo["x_range"][1]] = True
                # a folded hem reads a touch darker in its last 3 px; a soft 10 % shadow under it on the bench front (4 px)
                fold = cols[None, :] & (d > -4) & (d <= 0) & (a2 > 0)
                rgb = np.where(fold[..., None], rgb * 0.92, rgb)
                # the old fringe's footprint had no shadow (it was product): its shadow field is filled from around it first
                S = smooth_fill(S, dil(cut, 2) & (d > 0), 6.0)
                hemsh = (1.0 - 0.10 * np.exp(-np.clip(d, 0, None) / 4.0)).astype(np.float32)
                band = cols[None, :] & (d > 0) & (d < 30) & zone
                S = np.where(band[..., None], np.minimum(S, hemsh[..., None]), S)
            r["F6_fringe_cut"] = dict(px=int(cut.sum()), hem=hinfo,
                                      how="the r1 layer had the fringe opaque; the hem found by texture (the strands' horizontal std), a line "
                                          "through 7 column groups; below it the bench front from the stack, the hem's last 3 px 8 % darker "
                                          "(the fold), a 10 % shadow over 4 px under it")
            a = a2
        # B3: the option's own shading fades out over the zone's last 48 px (the step at y 1350 under the throws)
        ramp = np.clip((ZONE[3] - yy) / 48.0, 0, 1)
        inband = zone & (yy >= ZONE[3] - 48)
        step_before = float(np.median(1.0 - S[ZONE[3] - 1, ZONE[0]:ZONE[2]].mean(-1)))
        S = np.where(inband[..., None], 1.0 - (1.0 - S) * ramp[..., None], S)
        r["B3_zone_edge"] = dict(rows=48, median_darkening_at_edge_before=round(step_before, 4))
        rgb = fringe_clean(rgb, a)
        # F1: the grade (the product curve; the layer was cut from the baked r1 stack, which is the pre-grade value here)
        g = G.apply(rgb, F, "prod")
        m = (S < 0.999).any(-1)
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        Fs = {k: (v[y0:y1, x0:x1] if isinstance(v, np.ndarray) else v) for k, v in F.items()}
        Fs["extra"] = None
        ws, wsub, sub = warm[y0:y1, x0:x1], wr[y0:y1, x0:x1], below[y0:y1, x0:x1]
        gm_ = lambda X: G.apply(X, Fs, "room", warm_w=ws) * wsub[..., None] + G.apply(X, Fs, "prod") * (1 - wsub[..., None])
        Sg = np.ones_like(S)
        Sg[y0:y1, x0:x1] = np.clip(gm_(np.clip(sub * S[y0:y1, x0:x1], 0, 1)) / np.maximum(gm_(sub), 1e-4), 0, 1)
        Sg = np.where(m[..., None], Sg, 1.0).astype(np.float32)
        # colours (after the grade): the cushions against their SKU photos with the room's offset (set A's white)
        La = lab(g)
        am = a > 0.5
        xs_ = np.arange(w)[None, :]
        left = am & (xs_ < 1960)
        soft = lambda mk: cv2.GaussianBlur(mk.astype(np.float32), (0, 0), 1.0) * (a > 0)
        cols = {}
        if name == "B":
            lum = CC.clean(left & (La[..., 1] > 12) & (La[..., 2] > 18), am)
            flor = left & ~dil(lum, 2)
            La, cols["911182"] = CC.correct(La, lum, "911182", off, soft(lum))
            ground = np.median(La[flor], 0)
            motif = flor & (La[..., 1] > ground[1] + 6)
            ma = float(np.median(La[..., 1][motif])) if motif.any() else 0.0
            k = np.clip((12.0 - ground[1]) / max(ma - ground[1], 1e-3), 0.2, 1.0)
            wmot = soft(flor)
            La[..., 1] = np.where(flor | (wmot > 0), La[..., 1] * (1 - wmot) + (ground[1] + (La[..., 1] - ground[1]) * k) * wmot, La[..., 1])
            after = float(np.median(La[..., 1][motif])) if motif.any() else 0.0
            cols["florals_motif"] = dict(px=int(motif.sum()), a_before=round(ma, 1), a_after=round(after, 1), ground_a=round(float(ground[1]), 1),
                                         scale=round(float(k), 3), note="F5: toned toward colourway 2's photo (a* 10-14); the SKU swap to "
                                         "...795 is the coordinator's (hand-off)")
        else:
            blue = CC.clean(left & (La[..., 2] < -3), am)
            orange = CC.clean(left & ~blue & (La[..., 1] > 12), am)
            moss = CC.clean(left & ~blue & ~orange & (La[..., 2] > 6) & (La[..., 1] < 9), am)
            for nm, mk in (("blue", blue), ("orange", orange), ("moss", moss)):
                La, cols[nm] = CC.correct(La, mk, nm, off, soft(mk))
        g = np.where((a > 0)[..., None], G.rgb(La), g)
        r["colours"] = cols
        # write
        L8 = np.dstack([np.clip(np.rint(g * 255), 0, 255).astype(np.uint8), np.rint(np.clip(a, 0, 1) * 255).astype(np.uint8)])
        L8[L8[..., 3] == 0] = 0
        S8 = np.rint(np.clip(Sg, 0, 1) * 255).astype(np.uint8)
        out_l = os.path.join(stage, "layers", "cushions", f"set-{name}-fix1.png")
        out_s = os.path.join(stage, "shadows", "cushions", f"set-{name}-fix1.png")
        Image.fromarray(L8).save(out_l, optimize=True)
        Image.fromarray(S8).save(out_s, optimize=True)
        swap = [(k, (L8 if k == "cushions" else L), (S8 if k == "cushions" else S_)) for k, L, S_ in layers]
        comp = SP.compose(base, swap, lights, skip=("framed-art",))
        ch_ = np.abs(comp.astype(int) - pub.astype(int)).max(-1) > 0
        reg_ = def_region | dil((L8[..., 3] > 0) | (S8 < 255).any(-1), 1)
        r["rnd2"] = dict(changed_px=int(ch_.sum()), changed_outside_px=int((ch_ & ~reg_).sum()))
        # the step at the zone edge, after: the composite's L just inside against just outside, under the throw's columns
        Lc = lab(comp.astype(np.float32) / 255)[..., 0]
        r["B3_zone_edge"]["step_L_after"] = round(float(np.median(np.abs(Lc[ZONE[3] - 1, 1960:2240] - Lc[ZONE[3], 1960:2240]))), 2)
        Image.fromarray(comp).save(os.path.join(work, f"stack-set-{name}.png"))
        ys, xs = np.nonzero(L8[..., 3] > 0)
        r["bbox_px"] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        r["alpha_px"] = int((L8[..., 3] > 127).sum())
        r["layer"], r["shadow"] = f"layers/cushions/set-{name}-fix1.png", f"shadows/cushions/set-{name}-fix1.png"
        rec[name] = r
    json.dump(rec, open(os.path.join(stage, "slot-m0med-fix1.json"), "w"), indent=1)
    print(json.dumps({k: (v.get("rnd2"), v.get("B3_zone_edge"), {c: (x.get("dE00_before"), x.get("dE00_after")) for c, x in v.get("colours", {}).items() if isinstance(x, dict) and "dE00_after" in x}) for k, v in rec.items() if k in ("B", "C")}))


if __name__ == "__main__":
    main(*sys.argv[1:4])
