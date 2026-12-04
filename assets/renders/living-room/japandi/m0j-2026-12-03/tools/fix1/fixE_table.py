#!/usr/bin/env python3
"""fixE_table.py (F2 in code, 0 tokens): the bowl, the iron plates and the tray to their cards' sizes; the tray walnut.
  python3.12 -I -B fixE_table.py <base_in.png> <base_out.png> <out_dir> [report.json]
Sizes (QA F2, measured on the clay at each product's spot): the bowl 154 px against 139 for 23 cm (x0.90 about its foot's centre on
the table, 877,1259); the plates 82-86 px against 63.5 for 10.5 cm (x0.77 each about its centre on the tray, the two 2 px closer:
2 cm apart); the tray 217 px against 179 for 25.5 (x0.83 about its centre, 1232,1257). The candles (cream pillars, fillers) are
the right size against the plates' SKU and are NOT scaled: they move with their plate's centre.
 - the layers are rebuilt from the hero exactly as split_m0j.py cut them (fixlib.hero_layer), scaled premultiplied (0.45 px blur);
 - the tray: its hidden top under the plates is continued along its length from the visible tray, then it is scaled and coloured
   walnut: its L*a*b* moved to the walnut expected on this table (QA: #5E4130 next to the table at L* 45 -> about 17, 7, 10.5), the
   texture kept (L* offsets x1.0, chroma set);
 - the plates' blue glint (b* to -10; the brief allows no blue) is taken to neutral (a*, b* clipped to >= -0.5);
 - what the smaller objects no longer cover is the BASE, cleaned in their old footprints: the table top continued along its grain
   (horizontally), the sofa behind continued from above (vertically), solved through the stack (fixlib.base_for) so the composite
   equals the continuation."""
import json
import sys

import cv2
import numpy as np

sys.path.insert(0, "/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/m0j/fix1/tools")
import fixlib as F  # noqa: E402

SP = F.SP
BOWL = ("bowl", "bowl-cj-burnt-paulownia-footed-bowl-23-living", 0.90, (877.0, 1259.0))
TRAY = ("tray", "nightstand-tray-cj-black-walnut-rect-tray", 0.83, (1232.0, 1257.0))
CH = ("candle-holders", "candle-holders-aliexpress-matte-black-iron-pillar-set2")
PLATES = [((1191.0, 1248.0, 41, 12), +2), ((1271.0, 1249.0, 43, 11), -2)]   # masks.json: centre, radii; the x nudge (2 cm apart)
WALNUT_LAB = (17.0, 7.0, 10.5)


def edge_y(x, pts):
    (xa, ya), (xb, yb) = pts
    return ya + (yb - ya) * (x - xa) / (xb - xa)


def main(base_in, base_out, out_dir, rep=None):
    m = np.load(F.MASKS)
    man = F.manifest()
    base0, lay, li = F.load_stack(man)
    base = F.rgb(base_in)
    info = {}
    # --- the bowl
    rb, ab = F.hero_layer(m["bowl"])
    nb_rgb, nb_a, _ = F.scale_layer_part(rb, ab, BOWL[2], BOWL[3])
    # --- the plates and candles
    rc, ac = F.hero_layer(m["candle-holders"])
    labc = F.lab(np.rint(rc * 255).astype(np.uint8))
    cand = m["candle-holders"] & ((labc[..., 0] > 42) | (labc[..., 2] > 14))
    cand = cv2.morphologyEx(cand.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)
    yy, xx = np.mgrid[0:F.H, 0:F.W].astype(np.float32)
    acc_pm = np.zeros((F.H, F.W, 3), np.float32)
    acc_a = np.zeros((F.H, F.W), np.float32)
    plate_new = np.zeros((F.H, F.W), bool)
    for (cx, cy, rx, ry), nudge in PLATES:
        near = (np.abs(xx - cx) < rx + 8) & (yy > cy - 80) & (yy < cy + ry + 10)
        # plate part (not candle) of this holder, and its candle
        pa = ac * (near & ~SP.dil(cand, 1)).astype(np.float32)
        ca = ac * (near & SP.dil(cand, 1)).astype(np.float32)
        about = (cx, cy + 0.5 * ry)
        prgb, pna, M = F.scale_layer_part(rc, pa, 0.77, about)
        # the plate colour: no blue
        lp = F.lab(np.rint(np.clip(prgb, 0, 1) * 255).astype(np.uint8))
        lp[..., 1] = np.maximum(lp[..., 1], -0.5)
        lp[..., 2] = np.maximum(lp[..., 2], -0.5)
        prgb = np.clip(cv2.cvtColor(lp.astype(np.float32), cv2.COLOR_Lab2RGB), 0, 1)
        # the centre's displacement (the candle moves with it) and the nudge toward the middle
        dy = (0.77 - 1) * (cy - about[1])
        T = np.float32([[1, 0, nudge], [0, 1, dy]])
        prgb = cv2.warpAffine(prgb.astype(np.float32), T, (F.W, F.H), flags=cv2.INTER_LINEAR)
        pna = cv2.warpAffine(pna.astype(np.float32), T, (F.W, F.H), flags=cv2.INTER_LINEAR)
        crgb = cv2.warpAffine((rc * ca[..., None]).astype(np.float32), T, (F.W, F.H), flags=cv2.INTER_LINEAR)
        cna = cv2.warpAffine(ca.astype(np.float32), T, (F.W, F.H), flags=cv2.INTER_LINEAR)
        # candle OVER plate, then over what is accumulated
        pm = crgb + prgb * pna[..., None] * (1 - cna[..., None])
        a = cna + pna * (1 - cna)
        acc_pm = pm + acc_pm * (1 - a[..., None])
        acc_a = a + acc_a * (1 - a)
        plate_new |= pna > 0.5
        info[f"plate_{int(cx)}"] = dict(scale=0.77, about=[cx, round(about[1], 1)], moved=[nudge, round(float(dy), 2)])
    nc_rgb = np.where(acc_a[..., None] > 1e-4, acc_pm / np.maximum(acc_a[..., None], 1e-4), 0)
    nc_a = acc_a
    # --- the tray: complete its top under the plates, colour, scale
    rt, at = F.hero_layer(m["tray"])
    ys, xs = np.nonzero(m["tray"])
    tx0, tx1 = xs.min(), xs.max()
    # the tray region: its rows between its top's back edge (hidden, y 1246) and its front face's foot, over its length
    treg = np.zeros((F.H, F.W), bool)
    for x in range(tx0, tx1 + 1):
        col = np.nonzero(m["tray"][:, x])[0]
        if len(col):
            treg[1246:col.max() + 1, x] = True
    treg = cv2.morphologyEx(treg.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((1, 9), np.uint8)).astype(bool)
    hole_t = treg & (at < 0.99)
    rt_full, miss = F.continue_along(rt * 255, hole_t, treg, (1, 0))
    rt_full = rt_full / 255
    at_full = np.maximum(at, treg.astype(np.float32))
    lt = F.lab(np.rint(np.clip(rt_full, 0, 1) * 255).astype(np.uint8))
    med = np.median(lt[treg], 0)
    lt[..., 0] = lt[..., 0] - med[0] + WALNUT_LAB[0]
    lt[..., 1] = (lt[..., 1] - med[1]) * 1.0 + WALNUT_LAB[1]
    lt[..., 2] = (lt[..., 2] - med[2]) * 1.0 + WALNUT_LAB[2]
    rt_w = np.clip(cv2.cvtColor(lt.astype(np.float32), cv2.COLOR_Lab2RGB), 0, 1)
    rt_w = np.where(at_full[..., None] > 0, rt_w, 0)
    nt_rgb, nt_a, _ = F.scale_layer_part(rt_w, at_full, TRAY[2], TRAY[3])
    info["tray"] = dict(scale=TRAY[2], about=list(TRAY[3]), lab_median_before=[round(float(v), 1) for v in med], walnut_lab=list(WALNUT_LAB),
                        hidden_top_continued_px=int(hole_t.sum()), unfilled=miss)
    info["bowl"] = dict(scale=BOWL[2], about=list(BOWL[3]))
    _bb = lambda a_: (lambda ys_, xs_: [int(xs_.min()), int(ys_.min()), int(xs_.max()) + 1, int(ys_.max()) + 1])(*np.nonzero(a_ > 0.5))
    info["objects_after"] = dict(bowl=_bb(nb_a), tray=_bb(nt_a), plates=[_bb(plate_new[:, :1232]) if False else None], plates_and_candles=_bb(nc_a))
    # --- the fills: what the smaller objects no longer cover, IN their own layers (alpha 1 over the old footprint, as basket_m0j.py),
    # so the neighbours' 3 px fringes (cut from the hero round the old objects, so they carry the objects' edge colours) stay hidden.
    # The fill is the composite continued: the table top along its grain (horizontally), the sofa behind from above (vertically).
    grp = ("bowl", "tray", "candle-holders")
    back = lambda x: np.where(x < 1060, edge_y(x, ((790, 1239), (980, 1229))), edge_y(x, ((1100, 1234), (1370, 1243))))
    bk = back(xx)
    sofa = yy < bk - 1
    table = (yy >= bk - 1) & (yy < 1300)

    def cont(C, hole):
        T, m1 = F.continue_along(C.astype(np.float32), hole, table, (1, 0))
        T, m2 = F.continue_along(T, hole, sofa, (0, 1), sides=(-1,))
        return np.clip(T, 0, 255) / 255, [m1, m2]

    def over_fill(rgb_, a_, fill, fm):
        fa = fm.astype(np.float32)
        pm = rgb_ * a_[..., None] + fill * (fa * (1 - a_))[..., None]
        al = a_ + fa * (1 - a_)
        return np.where(al[..., None] > 1e-4, pm / np.maximum(al[..., None], 1e-4), 0), al

    C0 = SP.compose(base, lay, li, skip=grp + ("framed-art",))
    oldT, oldC, oldB = SP.dil(m["tray"], 4), SP.dil(m["candle-holders"], 4), SP.dil(m["bowl"], 4)
    # the bowl
    T1, mb = cont(C0, oldB)
    nb_rgb, nb_a = over_fill(nb_rgb, nb_a, T1, oldB)
    # the tray (its old footprint, not under the old plates: those are filled by the tray itself or by the holders' layer)
    T1, mt = cont(C0, oldT | oldC)
    nt_rgb, nt_a = over_fill(nt_rgb, nt_a, T1, oldT & ~oldC)
    # the holders: over their old footprint where the new tray does not cover
    lay_t = [(k, (np.dstack([np.rint(np.clip(nt_rgb, 0, 1) * 255).astype(np.uint8), np.rint(np.clip(nt_a, 0, 1) * 255).astype(np.uint8)]) if k == "tray" else L), S)
             for k, L, S in lay]
    C1 = SP.compose(base, lay_t, li, skip=("bowl", "candle-holders", "framed-art"))
    holes = oldC & (nt_a < 0.5)
    T2, mc = cont(C1, holes)
    nc_rgb, nc_a = over_fill(nc_rgb, nc_a, T2, holes)
    F.save(base, base_out)
    info["fills"] = dict(bowl_px=int(oldB.sum()), tray_px=int((oldT & ~oldC).sum()), holders_px=int(holes.sum()), unfilled=[mb, mt, mc])

    def w8(rgb_, a_):
        o = np.dstack([np.rint(np.clip(rgb_, 0, 1) * 255).astype(np.uint8), np.rint(np.clip(a_, 0, 1) * 255).astype(np.uint8)])
        o[o[..., 3] <= 0] = 0
        return o
    F.save(w8(nb_rgb, nb_a), f"{out_dir}/bowl-L.png")
    F.save(w8(nc_rgb, nc_a), f"{out_dir}/candles-L.png")
    F.save(w8(nt_rgb, nt_a), f"{out_dir}/tray-L.png")
    Sb = F.rgb(F.M0J + f"/shadows/bowl/{BOWL[1]}.png").astype(np.float32) / 255
    Mb = np.float32([[BOWL[2], 0, BOWL[3][0] * (1 - BOWL[2])], [0, BOWL[2], BOWL[3][1] * (1 - BOWL[2])]])
    Sbw = cv2.warpAffine(Sb, Mb, (F.W, F.H), flags=cv2.INTER_LINEAR, borderValue=(1, 1, 1))
    F.save(np.rint(np.clip(Sbw, 0, 1) * 255).astype(np.uint8), f"{out_dir}/bowl-S.png")
    # sizes after
    def bbox(a_):
        ys_, xs_ = np.nonzero(a_ > 0.5)
        return [int(xs_.min()), int(ys_.min()), int(xs_.max()) + 1, int(ys_.max()) + 1]
    info["after_with_fill"] = dict(bowl=bbox(nb_a), tray=bbox(nt_a), plates_and_candles=bbox(nc_a))
    if rep:
        json.dump(info, open(rep, "w"), indent=1)
    print(json.dumps(info))


if __name__ == "__main__":
    main(*sys.argv[1:4], *(sys.argv[4:5]))
