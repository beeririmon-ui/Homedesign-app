#!/usr/bin/env python3
"""fixE2_table.py (F2 after the one group edit, 0 tokens): the bowl, the tray and the plates (with the candles) cut from the edit,
refit to the cards' sizes in code. python3.12 -I -B fixE2_table.py <E.npy (the registered, tone-fitted edit in the canvas)> <out_dir> [rep]
The edit (on the code-fixed crop) gave walnut grain and a raised rim, iron plates on three ball feet without blue, the bowl's stepped
foot and burnt grain without bronze, but drew the tray back to ~223 px (card 25.5 cm = 179 px) and the plates at ~71 px (10.5 cm =
63.5 px); the bowl is in size. So:
 1. the objects in the table box: dE76 > 7 against the table continued along its grain across the box (the edit's own table);
    the candles by their cream (L* > 55 or b* > 20, above the tray's back edge band); the plates: dark (L* < 20) under the candles;
    the tray: the rest (with its contact shadow); the tray's top hidden under the plates continued along its length;
 2. the tray patch scaled to 179 px about its centre, each plate (with its shadow on the tray) to 63.5 px about its own centre;
    the candles not scaled (their size is right against the plates' SKU);
 3. the layers: each object OVER its old (original frame) footprint filled from the edit's table/sofa (alpha 1: the neighbours' fringes
    stay hidden); the holders' fill only where the new tray does not cover (the tray layer is under them)."""
import json
import sys

import cv2
import numpy as np

sys.path.insert(0, "/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/m0j/fix1/tools")
import fixlib as F  # noqa: E402

SP = F.SP
TRAY_PX, PLATE_PX = 179.0, 63.5
BOX = (1100, 1236, 1372, 1292)                 # the tray box on the table (x0, y0, x1, y1)
TRAY_EDIT = (1123.0, 1344.5, 1249.0, 1280.0)   # the edit's tray, measured on the registered edit (x4 view): x0, x1, y0, y1
PLATES_EDIT = [(1196.5, 1256.0), (1270.0, 1257.0)]
PLATE_EDIT_W = [71.0, 71.5]
PLATE_GAP_PX = 12.0                             # 2 cm at the plates' scale (63.5 px = 10.5 cm)


def comps(mask, min_area):
    n, lb, st, cen = cv2.connectedComponentsWithStats(mask.astype(np.uint8))
    return [(lb == i, st[i], cen[i]) for i in range(1, n) if st[i][4] >= min_area]


def main(E_p, out_dir, rep=None):
    E = np.load(E_p).astype(np.float32)
    m = np.load(F.MASKS)
    lab = F.lab(np.clip(E, 0, 255).astype(np.uint8))
    yy, xx = np.mgrid[0:F.H, 0:F.W]
    x0, y0, x1, y1 = BOX
    box = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    # 1. the table continued across the box (from 30 px beyond each end), then the objects by dE
    tref, _ = F.continue_along(E, box, (yy >= y0) & (yy < y1), (1, 0))
    tref = cv2.GaussianBlur(tref, (0, 0), 1.0)
    dE = np.linalg.norm(cv2.GaussianBlur(lab, (0, 0), 0.8) - F.lab(np.clip(tref, 0, 255).astype(np.uint8)), axis=-1)
    obj = box & (dE > 7)
    obj = cv2.morphologyEx(obj.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool)
    obj = max(comps(obj, 500), key=lambda c: c[1][4])[0]
    cs, _ = cv2.findContours(obj.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    objf = np.zeros((F.H, F.W), np.uint8)
    cv2.drawContours(objf, cs, -1, 1, -1)
    obj = objf.astype(bool)
    # candles (with their flames): the code version's candles (hero cut, moved with the plates' centres), dilated 3, where the edit
    # is cream (L* > 30 and b* > 8, or the flame L* > 80)
    LCcode = F.rgba(out_dir + "/candles-L.png")
    labc = F.lab(LCcode[..., :3])
    cand0 = (LCcode[..., 3] > 127) & ((labc[..., 0] > 42) | (labc[..., 2] > 14)) & (yy < 1258)
    cand = SP.dil(cand0, 6) & ((lab[..., 0] > 58) | ((lab[..., 0] > 30) & (lab[..., 2] > 16)))
    cand = cv2.morphologyEx(cand.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool)
    cand = np.any([c[0] for c in comps(cand, 300)], 0)
    cs, _ = cv2.findContours(cand.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cf = np.zeros((F.H, F.W), np.uint8)
    cv2.drawContours(cf, cs, -1, 1, -1)
    cand = cf.astype(bool)
    # each candle is a pillar: keep only its columns that are at least 60 % of its height (the plate rim's warm highlight beside the
    # candle's foot is not candle)
    keepc = np.zeros_like(cand)
    cand = cv2.morphologyEx(cand.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)   # 1-2 px stubs off
    for cm_, stc, _c in comps(cand, 300):
        hcol = cm_.sum(0)
        good = hcol >= 0.6 * hcol.max()
        c2 = cm_ & good[None, :]
        for y in np.nonzero(c2.any(1))[0]:          # row-wise closed (the shaded foot left notches open at the bottom)
            xs_ = np.nonzero(c2[y])[0]
            c2[y, xs_.min():xs_.max() + 1] = True
        keepc |= c2
    cand = keepc
    # plates: dark (L* < 22) in an ellipse round each plate centre of the code version (1193 and 1269 at y ~1252), not candle
    plates = []
    for (pcx, pcy), pw_ in zip(PLATES_EDIT, PLATE_EDIT_W):
        # the dish by its shape (measured on the x4 view): the rim's ellipse (widest at y ~ pcy - 10, ry 7) and the bowl of the dish
        # down to its foot line (pcy - 1), narrowing by 4 px a side; the three ball feet: dark (L* < 16) in the 8 px under it
        rx = pw_ / 2
        yr = pcy - 10.0
        dish = (((xx - pcx) / rx) ** 2 + ((yy - yr) / 7.0) ** 2 <= 1)
        t = np.clip((yy - yr) / 9.0, 0, 1)
        dish |= (yy >= yr) & (yy <= pcy - 1) & (np.abs(xx - pcx) <= rx - 4 * t)
        feet = (yy > pcy - 3) & (yy <= pcy + 6) & (np.abs(xx - pcx) <= rx - 2) & (lab[..., 0] < 16)
        pk = (dish | feet) & ~cand
        pk = cv2.morphologyEx(pk.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)
        plates.append((pk, None, (pcx, pcy)))
    info = dict(objects_px=int(obj.sum()), candles_px=int(cand.sum()), plates_found=len(plates))
    # the tray's extent: the objects' columns in the box rows below the plates' feet
    trayk = obj & (yy >= 1244) & (yy < 1280) & ~SP.dil(cand, 1) & ~np.any([SP.dil(p[0], 1) for p in plates], 0) & (lab[..., 0] < 47)
    trayk = cv2.morphologyEx(trayk.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 9), np.uint8)).astype(bool)
    trayk = max(comps(trayk, 500), key=lambda c: c[1][4])[0]
    obj = SP.dil(trayk, 3) | SP.dil(cand, 2) | SP.dil(np.any([p[0] for p in plates], 0), 3)   # what is removed from the edit (the big tray's rim highlight and the big plates' rims included)
    tray_w = TRAY_EDIT[1] - TRAY_EDIT[0]
    tcx, tcy = (TRAY_EDIT[0] + TRAY_EDIT[1]) / 2, (TRAY_EDIT[2] + TRAY_EDIT[3]) / 2
    st = TRAY_PX / tray_w
    info["tray"] = dict(drawn_w_px=tray_w, scale=round(st, 4), about=[round(tcx, 1), round(tcy, 1)], card_px=TRAY_PX)
    # the tray layer content: the edit's tray with its top continued under the plates and candles (along its length)
    tray_m = trayk | (np.any([SP.dil(p[0], 2) for p in plates], 0) & (yy >= 1246))
    under = obj & (np.any([SP.dil(p[0], 2) for p in plates], 0) | SP.dil(cand, 2)) & (yy >= y0)
    tray_band = obj & (yy >= y0)
    Et, miss = F.continue_along(E, under, tray_band & ~SP.dil(np.any([p[0] for p in plates], 0), 3) | under, (1, 0))
    tray_a = cv2.GaussianBlur(tray_m.astype(np.float32), (0, 0), 0.7)
    tray_a = np.where(SP.erode(tray_m, 1) if hasattr(SP, "erode") else cv2.erode(tray_m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool), 1.0, tray_a)
    tray_a = np.where(tray_m & (yy >= y0), np.maximum(tray_a, 1.0 * (under | tray_m)), tray_a)
    t_rgb, t_a, _ = F.scale_layer_part(np.clip(Et, 0, 255) / 255, tray_a, st, (tcx, tcy))
    # the plates, each scaled about its own centre (with its shadow on the tray: the dark pixels within 3 px under it)
    pm = np.zeros((F.H, F.W, 3), np.float32)
    pa = np.zeros((F.H, F.W), np.float32)
    sep = PLATES_EDIT[1][0] - PLATES_EDIT[0][0]
    push = (PLATE_PX + PLATE_GAP_PX - sep) / 2           # each plate moves this far outward for the 2 cm gap
    for i, (pmk, stt, cen) in enumerate(plates):
        w = PLATE_EDIT_W[i]
        sp = PLATE_PX / w
        cx_, cy_ = PLATES_EDIT[i]
        a = cv2.GaussianBlur(pmk.astype(np.float32), (0, 0), 0.7)
        a = np.where(pmk, 1.0, a)
        r, na, _ = F.scale_layer_part(np.clip(E, 0, 255) / 255, a, sp, (cx_, cy_))
        T = np.float32([[1, 0, push * (1 if i else -1)], [0, 1, 0]])
        r = cv2.warpAffine(r.astype(np.float32), T, (F.W, F.H), flags=cv2.INTER_LINEAR)
        na = cv2.warpAffine(na.astype(np.float32), T, (F.W, F.H), flags=cv2.INTER_LINEAR)
        cen = (cx_, cy_)
        pm = r * na[..., None] + pm * (1 - na[..., None])
        pa = na + pa * (1 - na)
        info[f"plate_{i}"] = dict(drawn_w_px=w, scale=round(sp, 4), about=[round(float(cen[0]), 1), round(float(cen[1]), 1)], card_px=PLATE_PX, moved_x=round(push * (1 if i else -1), 2))
    p_rgb = np.where(pa[..., None] > 1e-4, pm / np.maximum(pa[..., None], 1e-4), 0)
    # the candles with their feet: the edit's own pixels in the candle mask grown 3 px down into the plates' centres (scaled about
    # their centres, the plates barely move there), so no notch of background shows where a candle stands in its plate
    cfoot = SP.dil(cand, 5) & (yy <= max(p[2][1] for p in plates) - 4)
    cand_l = cand | (cfoot & np.any([p[0] for p in plates], 0))
    c_a = np.where(cand_l, 1.0, cv2.GaussianBlur(cand_l.astype(np.float32), (0, 0), 0.7))
    c_rgb = np.clip(E, 0, 255) / 255
    # the background where the objects were: the table continued (and the edit elsewhere)
    # continued from the objects' own edges (not from the box's ends: the table's light changes along it)
    rows = (yy >= y0 - 14) & (yy < y1)
    Ec = F.fill_runs(E, obj, np.ones_like(obj))            # every row: mirrored from beside the run (the sofa above, the table below)
    Ec = np.clip(Ec, 0, 255) / 255
    # the bowl: dark in its box
    LBcode = F.rgba(F.M0J + "/layers/bowl/bowl-cj-burnt-paulownia-footed-bowl-23-living.png")
    rb0, ab0 = F.hero_layer(m["bowl"])
    _, nb0, _ = F.scale_layer_part(rb0, ab0, 0.90, (877.0, 1259.0))
    bw = SP.dil(nb0 > 0.5, 4) & (lab[..., 0] < 30)
    bw = max(comps(cv2.morphologyEx(bw.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)), 1000), key=lambda c: c[1][4])[0]
    cs, _ = cv2.findContours(bw.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    bwf = np.zeros((F.H, F.W), np.uint8)
    cv2.drawContours(bwf, cs, -1, 1, -1)
    bowl = bwf.astype(bool)
    bys, bxs = np.nonzero(bowl)
    info["bowl"] = dict(drawn_w_px=int(bxs.max() + 1 - bxs.min()), drawn_h_px=int(bys.max() + 1 - bys.min()), card_px_w=139.0,
                        lit_side_p95_L=round(float(np.percentile(lab[..., 0][bowl & (xx < (bxs.min() + bxs.max()) / 2)], 95)), 1),
                        mean_L=round(float(lab[..., 0][bowl].mean()), 1))
    # layers
    oldB, oldT, oldC = SP.dil(m["bowl"], 4), SP.dil(m["tray"], 4), SP.dil(m["candle-holders"], 4)

    def lay(obj_rgb, obj_a, fill_rgb, fill_m):
        fa = fill_m.astype(np.float32)
        pm_ = obj_rgb * obj_a[..., None] + fill_rgb * (fa * (1 - obj_a))[..., None]
        al = obj_a + fa * (1 - obj_a)
        rgb_ = np.where(al[..., None] > 1e-4, pm_ / np.maximum(al[..., None], 1e-4), 0)
        o = np.dstack([np.rint(np.clip(rgb_, 0, 1) * 255).astype(np.uint8), np.rint(np.clip(al, 0, 1) * 255).astype(np.uint8)])
        o[o[..., 3] == 0] = 0
        return o
    b_a = np.where(bowl, 1.0, cv2.GaussianBlur(bowl.astype(np.float32), (0, 0), 0.7))
    LB = lay(np.clip(E, 0, 255) / 255, b_a, np.clip(E, 0, 255) / 255, oldB)
    LT = lay(t_rgb, t_a, Ec, (oldT | (obj & ~oldC)) & ~oldC | (oldT & oldC & (t_a < 0.5) & False))
    # the holders: plates over candles? candles stand IN the plates: candle over plate
    hc_pm = c_rgb * c_a[..., None] + p_rgb * (pa * (1 - c_a))[..., None]
    hc_a = c_a + pa * (1 - c_a)
    hc_rgb = np.where(hc_a[..., None] > 1e-4, hc_pm / np.maximum(hc_a[..., None], 1e-4), 0)
    # the iron: no blue (M0J-L5, brief: no blue in any product): in the holders' dark pixels (not the cream candles), a* and b* >= 0
    lh = F.lab(np.rint(np.clip(hc_rgb, 0, 1) * 255).astype(np.uint8))
    iron = (hc_a > 0) & (lh[..., 0] < 50) & ~((lh[..., 2] > 12) & (lh[..., 0] > 30))
    blue_before = int((iron & (lh[..., 2] < -1)).sum())
    lh[..., 1] = np.where(iron, np.maximum(lh[..., 1], 0.0), lh[..., 1])
    lh[..., 2] = np.where(iron, np.maximum(lh[..., 2], 0.0), lh[..., 2])
    hc_rgb = np.where(iron[..., None], np.clip(cv2.cvtColor(lh.astype(np.float32), cv2.COLOR_Lab2RGB), 0, 1), hc_rgb)
    info["iron_blue_px_neutralised"] = blue_before
    LC = lay(hc_rgb, hc_a, Ec, (oldC | (obj & ~SP.dil(t_a > 0.5, 0))) & (t_a < 0.5))
    F.save(LB, f"{out_dir}/bowl-L2.png")
    F.save(LT, f"{out_dir}/tray-L2.png")
    F.save(LC, f"{out_dir}/candles-L2.png")
    bb = lambda a_: (lambda ys_, xs_: [int(xs_.min()), int(ys_.min()), int(xs_.max()) + 1, int(ys_.max()) + 1])(*np.nonzero(a_ > 0.5))
    info["after"] = dict(tray=bb(t_a), plates=bb(pa), candles=bb(c_a), bowl=bb(b_a))
    info["tray_hidden_top_unfilled"] = miss
    np.save(f"{out_dir}/f2-masks.npy", np.stack([obj, cand, np.any([p[0] for p in plates], 0), bowl]))
    if rep:
        json.dump(info, open(rep, "w"), indent=1)
    print(json.dumps(info))


if __name__ == "__main__":
    main(*sys.argv[1:3], *(sys.argv[3:4]))
