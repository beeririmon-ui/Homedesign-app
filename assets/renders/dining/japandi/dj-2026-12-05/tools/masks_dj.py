#!/usr/bin/env python3
"""masks_dj.py: the slot masks of D1-J and D2-J from the free grok segment maps of the final heroes plus the clay (render-agent,
2026-12-05). 0 tokens. The M0-J way (masks_m0j.py): a segment where grok found the object; where it did not (the mills, the tray in D1,
the bench pad, the rugs in D2, the table runner's end in D2, the pears in D1, the cords), the clay silhouette refined by GrabCut on the
hero (sure foreground = the clay eroded, probable = the clay, probable background = a ring round it). Overlaps go to the higher z.
  python3.12 -I -B masks_dj.py d1 <hd1j-s7.png> <seg_d1.npz> <out.npz>
  python3.12 -I -B masks_dj.py d2 <hd2j-s4.png> <seg_d2.npz> <out.npz>
  python3.12 -I -B masks_dj.py vase <hd1j-vX.png> <tapered|egg> <out.npy>      the option's vessel (our still as placed, GrabCut-refined)
Writes <out.npz> (one bool mask per slot key) and <out>.json (px, bbox, source per slot)."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CLAY = os.path.join(os.path.dirname(HERE), "clay")
sys.path.insert(0, HERE)

# key -> z (the brief's table, ch. 5); the key is the layer folder
Z = {"dining-rug": 6, "kitchen-runner": 6, "curtains": 10, "open-shelf-ceramics": 14, "tableware-set": 14, "mug-set": 14,
     "kitchen-sconce": 16, "cutting-boards": 16, "sink-tray": 18, "sink-dispenser": 19, "condiment-cruet": 18, "condiment-mills": 18,
     "bowl": 20, "bowl-pears": 21, "tea-towel": 22, "fixed-furniture": 40, "table-runner": 52, "centerpiece-vase": 56,
     "vase-sprig": 57, "candle-holders": 56, "bench-pad": 70, "dining-pendant": 80}
dil = lambda m, r: cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))) > 0
ero = lambda m, r: cv2.erode(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))) > 0


def refine(H8, prior, r_in=3, r_out=10, iters=5):
    """GrabCut from a prior silhouette, run on its padded bbox"""
    ys, xs = np.nonzero(dil(prior, r_out + 4))
    if not len(ys):
        return prior
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    sub = prior[y0:y1, x0:x1]
    gm = np.full(sub.shape, cv2.GC_BGD, np.uint8)
    gm[dil(sub, r_out)] = cv2.GC_PR_BGD
    gm[sub] = cv2.GC_PR_FGD
    gm[ero(sub, r_in)] = cv2.GC_FGD
    if (gm == cv2.GC_FGD).sum() < 20:
        gm[sub] = cv2.GC_FGD
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    try:
        cv2.grabCut(cv2.cvtColor(H8[y0:y1, x0:x1], cv2.COLOR_RGB2BGR), gm, None, bgd, fgd, iters, cv2.GC_INIT_WITH_MASK)
    except cv2.error:
        return prior
    out = np.zeros(prior.shape, bool)
    out[y0:y1, x0:x1] = (gm == cv2.GC_FGD) | (gm == cv2.GC_PR_FGD)
    return out


def clay_ids(frame):
    return np.asarray(Image.open(os.path.join(CLAY, f"ids16-hero-{frame}.png")))


def resolve(M):
    """each pixel to the highest z that claims it"""
    keys = sorted(M, key=lambda k: Z[k])
    taken = np.zeros(next(iter(M.values())).shape, bool)
    for k in reversed(keys):
        M[k] = M[k] & ~taken
        taken |= M[k]
    return M


def save(M, src, out):
    np.savez_compressed(out, **M)
    rec = {}
    for k, m in M.items():
        ys, xs = np.nonzero(m)
        rec[k] = dict(z=Z[k], px=int(m.sum()), bbox=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else None,
                      source=src.get(k, ""))
    json.dump(rec, open(out[:-4] + ".json", "w"), indent=1)
    print(json.dumps({k: v["px"] for k, v in rec.items()}))


def d1(hero_p, seg_p, out):
    H8 = np.asarray(Image.open(hero_p).convert("RGB"))
    S = dict(np.load(seg_p))
    s = lambda *ii: np.any([S[f"i{i:02d}"] for i in ii], 0)
    ids = clay_ids("d1j")
    lab = cv2.cvtColor(H8, cv2.COLOR_RGB2Lab).astype(np.float32)
    L = lab[..., 0] * 100 / 255
    M, src = {}, {}
    M["dining-pendant"] = s(0, 1) | dil(ids == 63, 1) & (L < 40)
    src["dining-pendant"] = "seg 0, 1 (the two shades) + the clay cords (63) where dark"
    M["curtains"] = s(27)
    src["curtains"] = "seg 27"
    vase_plant = s(31)
    C = np.hypot(lab[..., 1] - 128, lab[..., 2] - 128)
    neck = np.zeros(L.shape, bool)
    neck[630:672, 860:925] = True
    neck &= (L > 50) & (C < 16)                               # the meiping's white neck and lip: the vase's, not the sprig's
    band = np.zeros(L.shape, bool)
    band[648:672, 860:925] = True
    neck |= band & (L >= 42) & (C <= 18)                      # just above the lip only the dark stem is the sprig's
    neck |= band & (L > 62) & (C <= 25)                       # the lip's lit cream top
    neck[667:672, 860:925] = True                             # the lip's top row (y 667) and below: the vase's
    neck = dil(neck, 1) & ~(band & (L < 36))
    M["vase-sprig"] = ((vase_plant & (np.arange(H8.shape[0])[:, None] < 668)) | (refine(H8, ids == 60, 1, 6) & (np.arange(H8.shape[0])[:, None] < 668))) & ~neck
    src["vase-sprig"] = "seg 31 above y 668 (the meiping mouth is at 669) + the clay sprig (60) refined, less the meiping's white neck (L > 50, C < 16): a filler, not sold, identical in every vase option above Z 1.10"
    M["centerpiece-vase"] = vase_plant & ~M["vase-sprig"]
    src["centerpiece-vase"] = "seg 31 below the sprig"
    M["candle-holders"] = s(32, 33, 34, 35)
    src["candle-holders"] = "seg 32-35 (the two lava holders and their tapers: the tapers are the holders' filler, cut with them)"
    M["table-runner"] = s(36)
    src["table-runner"] = "seg 36"
    bench = s(5)
    pad = refine(H8, ids == 58, 4, 12) & dil(bench, 2)
    M["bench-pad"] = pad
    src["bench-pad"] = "seg 5 (bench with cushion) split by the clay pad (58) refined by GrabCut"
    M["fixed-furniture"] = s(2, 3, 4) | (bench & ~pad)
    src["fixed-furniture"] = "seg 2 (table), 3, 4 (chairs), 5 less the pad (the bench)"
    M["dining-rug"] = s(6)
    src["dining-rug"] = "seg 6 (stand-in)"
    M["kitchen-runner"] = s(7)
    src["kitchen-runner"] = "seg 7 (stand-in)"
    M["open-shelf-ceramics"] = s(40)
    src["open-shelf-ceramics"] = "seg 40 (black jar)"
    M["kitchen-sconce"] = refine(H8, s(24) & dil(ids == 46, 3), 2, 6)
    src["kitchen-sconce"] = "seg 24 within the clay block (46) + 3 px, refined (the glow round it stays light)"
    M["cutting-boards"] = s(37)
    src["cutting-boards"] = "seg 37 (H-D1J drew the front board round: this frame's boards are replaced by the D2-J boards projected, split_dj.py)"
    M["sink-dispenser"] = s(38)
    src["sink-dispenser"] = "seg 38"
    M["sink-tray"] = refine(H8, dil(ids == 48, 2), 1, 5) & ~s(38)
    src["sink-tray"] = "the clay tray (48) + 2 px, refined"
    M["condiment-cruet"] = s(39)
    src["condiment-cruet"] = "seg 39 (named soap dispenser: the cruet)"
    M["condiment-mills"] = refine(H8, dil(ids == 51, 1), 2, 6)
    src["condiment-mills"] = "the clay mills (51) + 1 px, refined (E4b kept them at the card size on the clay place)"
    bowl = s(41)
    pears = (refine(H8, dil(ids == 62, 2), 1, 5) | bowl) & (lab[..., 1] - 128 < 2) & (lab[..., 2] - 128 > 14) & (np.arange(H8.shape[0])[:, None] < 712)
    pears = cv2.morphologyEx(pears.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    M["bowl-pears"] = pears
    src["bowl-pears"] = "green-yellow pixels (a* < 2, b* > 14) of seg 41 and the clay pears (62): a filler, not sold"
    M["bowl"] = bowl & ~pears
    src["bowl"] = "seg 41 less the pears"
    save(resolve(M), src, out)


def d2(hero_p, seg_p, out):
    H8 = np.asarray(Image.open(hero_p).convert("RGB"))
    S = dict(np.load(seg_p))
    s = lambda *ii: np.any([S[f"i{i:02d}"] for i in ii], 0)
    ids = clay_ids("d2j")
    lab = cv2.cvtColor(H8, cv2.COLOR_RGB2Lab).astype(np.float32)
    M, src = {}, {}
    M["kitchen-sconce"] = s(7)
    src["kitchen-sconce"] = "seg 7 (the block; seg 8 is the block with its halo)"
    M["open-shelf-ceramics"] = s(9)
    src["open-shelf-ceramics"] = "seg 9"
    M["sink-dispenser"] = s(17)
    src["sink-dispenser"] = "seg 17"
    M["sink-tray"] = s(19) & ~s(17)
    src["sink-tray"] = "seg 19"
    M["cutting-boards"] = s(22)
    src["cutting-boards"] = "seg 22 (E3c)"
    M["condiment-cruet"] = s(18)
    src["condiment-cruet"] = "seg 18 (named soap dispenser: the cruet)"
    M["condiment-mills"] = refine(H8, dil(ids == 51, 1), 2, 6) & ~s(18)
    src["condiment-mills"] = "the clay mills (51) + 1 px, refined"
    M["bowl-pears"] = s(25, 26)
    src["bowl-pears"] = "seg 25, 26: a filler, not sold"
    M["bowl"] = s(24) & ~s(25, 26)
    src["bowl"] = "seg 24"
    M["tableware-set"] = s(41, 42)
    src["tableware-set"] = "seg 41, 42 (the two rice bowls)"
    M["mug-set"] = s(44, 45, 46)
    src["mug-set"] = "seg 44-46 (E5)"
    M["tea-towel"] = s(49, 50)
    src["tea-towel"] = "seg 49, 50 (E5c)"
    table = s(51)
    bench = refine(H8, ids == 32, 4, 12)
    pad = refine(H8, ids == 58, 4, 12)
    M["bench-pad"] = pad
    src["bench-pad"] = "the clay pad (58) refined"
    M["fixed-furniture"] = table | (bench & ~pad)
    src["fixed-furniture"] = "seg 51 (table) + the clay bench (32) refined, less the pad"
    M["table-runner"] = refine(H8, ids == 55, 2, 8) & dil(table, 6)
    src["table-runner"] = "the clay runner end (55) refined, on the table"
    M["dining-rug"] = refine(H8, ids == 40, 5, 14)
    src["dining-rug"] = "the clay rug (40) refined (stand-in)"
    M["kitchen-runner"] = refine(H8, ids == 41, 4, 12)
    src["kitchen-runner"] = "the clay runner (41) refined (stand-in)"
    save(resolve(M), src, out)


def vase(var_p, var, out):
    """the option's vessel: our still's silhouette exactly as placed in its input (the edits kept the outline, ECC 0.996/0.81), refined"""
    import vase_input_dj as V
    H8 = np.asarray(Image.open(var_p).convert("RGB"))
    sp, hcm = V.STILLS[var]
    s = np.asarray(Image.open(sp).convert("RGB")).astype(np.float32)
    if var == "tapered":
        Ls = cv2.cvtColor(s.astype(np.uint8), cv2.COLOR_RGB2Lab)[..., 0].astype(np.float32) * 100 / 255
        m = (Ls < np.median(Ls[:30, :30]) - 30).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        n, l, st, _ = cv2.connectedComponentsWithStats(m)
        m = l == 1 + int(np.argmax(st[1:, 4]))
    else:
        m = V.still_mask(s)
    ys, xs = np.nonzero(m)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    hpx = hcm * V.PX_PER_CM
    sc = hpx / (y1 - y0)
    w, h = int(round((x1 - x0) * sc)), int(round(hpx))
    a = cv2.resize(m[y0:y1, x0:x1].astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)
    cols = np.nonzero(a[-6:].max(0) > 0.5)[0]
    cx = (cols.min() + cols.max()) / 2
    X0, Y0 = int(round(V.BASE[0] - cx)), int(round(V.BASE[1] - h))
    prior = np.zeros(H8.shape[:2], bool)
    prior[Y0:Y0 + h, X0:X0 + w] = a > 0.5
    v = refine(H8, prior, 3, 8)
    v &= dil(prior, 6)
    np.save(out, v)
    ys, xs = np.nonzero(v)
    print(json.dumps(dict(variation=var, px=int(v.sum()), prior_px=int(prior.sum()), bbox=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1])))


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "d1":
        d1(*sys.argv[2:5])
    elif c == "d2":
        d2(*sys.argv[2:5])
    elif c == "vase":
        vase(*sys.argv[2:5])
