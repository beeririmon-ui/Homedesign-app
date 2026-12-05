#!/usr/bin/env python3
"""masks_m0med.py: the product masks of H-MED (render-agent, 2026-12-05). 0 tokens.
  python3.12 -I -B masks_m0med.py <hero.png> <plate.png> <seg_dir> <hero-input-ids16.png> <out.npz>
seg_dir: the free grok segment map of the edited hero (segment_map_id 46977336-921c-4ff2-a079-123152d34ec3, 64 segments); each segment
is a bbox crop that carries the hero's own pixels, placed on the canvas by template matching (NCC 1.0). Grouped into slots.
What grok did not split is cut here, by GrabCut seeded with the hero-over-plate difference (the plate is the empty room in the same
camera, registered by ECC) inside a box read off the hero at x2: the travertine pair, the niche vessels, the planter with its olive, the
magazine rack and the iron plates (the dark ellipses under the candles). The mattress is the clay's mattress id (warped like the hero
input) inside the daybed segment. Exclusive in z order (a higher layer wins its pixels). Writes <out>.npz, <out>.json, <out>-vis.jpg."""
import json
import sys

import cv2
import numpy as np
from PIL import Image

Z = [("curtains", 10), ("framed-art", 12), ("accent-sconces", 12), ("wall-decor", 12), ("vase", 16), ("rug", 20), ("planter", 32),
     ("fixed-furniture", 40), ("sofa-cover", 50), ("cushions", 55), ("magazine-holder", 60), ("table-runner", 62), ("tray", 63),
     ("candle-holders", 65), ("bowl", 65), ("pendant", 80)]
BOX = {  # canvas boxes (x0, y0, x1, y1) read off the hero at x2
    "sconce-L": (1318, 640, 1380, 740), "sconce-R": (2085, 585, 2180, 715),
    "niche": (2312, 820, 2560, 962), "crown": (880, 690, 1190, 1140), "pot": (890, 1120, 1160, 1352), "rack": (2372, 1060, 2625, 1430),
    "branch": (560, 790, 700, 940), "tray": (1585, 1290, 1800, 1372)}


def local_fg(H, box, thr=9.0, sigma=18, dark_only=False, hue_b=None):
    """pixels that stand out from the smooth wall behind them: |H - a large median/blur of H| in Lab, inside the box"""
    x0, y0, x1, y1 = box
    sub = H[max(y0 - 60, 0):y1 + 60, max(x0 - 60, 0):x1 + 60]
    L = lab(sub)
    bg = cv2.medianBlur(np.ascontiguousarray(sub), 61)
    Lb = lab(bg)
    d = np.linalg.norm(L - Lb, axis=-1)
    m = d > thr
    if dark_only:
        m &= L[..., 0] < Lb[..., 0] - 4
    if hue_b is not None:
        m |= (L[..., 2] - Lb[..., 2]) > hue_b
    oy, ox = max(y0 - 60, 0), max(x0 - 60, 0)
    out = np.zeros(H.shape[:2], bool)
    out[oy:oy + m.shape[0], ox:ox + m.shape[1]] = m
    box_m = np.zeros(H.shape[:2], bool)
    box_m[y0:y1, x0:x1] = True
    return out & box_m


def lab(a):
    return cv2.cvtColor(a.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)


def place(H, seg_dir, i):
    m = np.asarray(Image.open(f"{seg_dir}/{i}.png").convert("RGBA"))
    if m[..., 3].max() == 0:
        return None, None
    r = cv2.matchTemplate(H, np.ascontiguousarray(m[..., :3]), cv2.TM_CCOEFF_NORMED)
    _, mx, _, (x, y) = cv2.minMaxLoc(r)
    full = np.zeros(H.shape[:2], bool)
    full[y:y + m.shape[0], x:x + m.shape[1]] = m[..., 3] > 127
    return full, dict(at=[int(x), int(y)], ncc=round(float(mx), 4))


def grab(H, D, box, fg_thr=14.0, bg_thr=5.0, extra_fg=None, iters=6):
    x0, y0, x1, y1 = box
    sub = np.ascontiguousarray(H[y0:y1, x0:x1])
    d = D[y0:y1, x0:x1]
    mask = np.full(d.shape, cv2.GC_PR_BGD, np.uint8)
    mask[d > fg_thr * 0.6] = cv2.GC_PR_FGD
    mask[d > fg_thr] = cv2.GC_FGD
    mask[d < bg_thr] = cv2.GC_BGD
    mask[:2, :] = mask[-2:, :] = cv2.GC_BGD
    mask[:, :2] = mask[:, -2:] = cv2.GC_BGD
    if extra_fg is not None:
        mask[extra_fg[y0:y1, x0:x1]] = cv2.GC_FGD
    bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(sub, mask, None, bg, fg, iters, cv2.GC_INIT_WITH_MASK)
    out = np.zeros(H.shape[:2], bool)
    out[y0:y1, x0:x1] = (mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)
    out = cv2.morphologyEx(out.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    n, lb, st, _ = cv2.connectedComponentsWithStats(out.astype(np.uint8))
    keep = np.zeros_like(out)
    for k in range(1, n):
        if st[k, 4] >= 60:
            keep |= lb == k
    return keep


POT = [(915, 1150), (925, 1137), (1022, 1131), (1120, 1137), (1130, 1150), (1128, 1172), (1112, 1200), (1082, 1332), (1026, 1339),
       (970, 1332), (930, 1200), (917, 1172)]                       # the Mashtela pot's outline, read off the hero at x2
VESSELS = [(2322, 838, 2414, 940), (2423, 856, 2460, 940), (2465, 868, 2542, 940)]   # GrabCut rectangles, one per niche vessel
RACK_ARCH = dict(cx=2396, top=1203, r=90, x0=2304, x1=2488, y1=1440)                  # the rack's outer arch and its feet


def rect_grab(H, r, iters=6):
    x0, y0, x1, y1 = r
    pad = 8
    X0, Y0, X1, Y1 = x0 - pad, y0 - pad, x1 + pad, y1 + 2
    sub = np.ascontiguousarray(H[Y0:Y1, X0:X1])
    mask = np.zeros(sub.shape[:2], np.uint8)
    bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(sub, mask, (pad, pad, x1 - x0, y1 - y0 - 2), bg, fg, iters, cv2.GC_INIT_WITH_RECT)
    out = np.zeros(H.shape[:2], bool)
    out[Y0:Y1, X0:X1] = (mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)
    n, lb, st, _ = cv2.connectedComponentsWithStats(out.astype(np.uint8))
    if n > 1:
        out = lb == (1 + int(np.argmax(st[1:, 4])))
    cs = cv2.findContours(out.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
    filled = np.zeros(H.shape[:2], np.uint8)
    cv2.drawContours(filled, cs, -1, 1, -1)
    return filled.astype(bool)


def bgdiff(H, region, thr, pad=40):
    """pixels of `region` that differ from the wall behind them: the wall estimated by inpainting the region from its surroundings"""
    ys, xs = np.nonzero(region)
    x0, y0, x1, y1 = max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, H.shape[1]), min(ys.max() + pad, H.shape[0])
    sub = np.ascontiguousarray(H[y0:y1, x0:x1])
    rm = cv2.dilate(region[y0:y1, x0:x1].astype(np.uint8), np.ones((7, 7), np.uint8))
    bg = cv2.inpaint(sub, rm * 255, 12, cv2.INPAINT_TELEA)
    bg = cv2.GaussianBlur(bg, (0, 0), 3)
    d = np.linalg.norm(lab(sub) - lab(bg), axis=-1)
    out = np.zeros(H.shape[:2], bool)
    out[y0:y1, x0:x1] = d > thr
    return out & region


def main(hero_p, plate_p, seg_dir, ids_p, out_p):
    H = np.asarray(Image.open(hero_p).convert("RGB"))
    P = np.asarray(Image.open(plate_p).convert("RGB"))
    h, w = H.shape[:2]
    ids = np.asarray(Image.open(ids_p)).astype(np.int32)
    if ids.shape != (h, w):
        ids = cv2.resize(ids.astype(np.float32), (w, h), interpolation=cv2.INTER_NEAREST).astype(np.int32)
    D = np.linalg.norm(lab(H) - lab(P), axis=-1)
    S, at = {}, {}
    for i in range(64):
        m, info = place(H, seg_dir, i)
        if m is not None:
            S[i], at[i] = m, info
    U = lambda *ks: np.any([S[k] for k in ks if k in S], 0)
    M = {}
    M["curtains"] = S[7]
    M["framed-art"] = U(55, 56, 57, 58)
    M["accent-sconces"] = grab(H, D, BOX["sconce-L"], 12, 4) | grab(H, D, BOX["sconce-R"], 12, 4)
    nv = np.zeros((h, w), bool)
    for r in VESSELS:
        rm = np.zeros((h, w), bool)
        rm[r[1]:r[3], r[0]:r[2]] = True
        v = rect_grab(H, r) | bgdiff(H, rm, 6.0)
        v = cv2.morphologyEx(v.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        n_, lb_, st_, _ = cv2.connectedComponentsWithStats(v)
        if n_ > 1:
            v = (lb_ == 1 + int(np.argmax(st_[1:, 4]))).astype(np.uint8)
        cs = cv2.findContours(v, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
        f = np.zeros((h, w), np.uint8)
        cv2.drawContours(f, cs, -1, 1, -1)
        nv |= cv2.medianBlur(f * 255, 7) > 127
    M["wall-decor"] = nv
    br = local_fg(H, BOX["branch"], 10.0, dark_only=True)
    br = cv2.morphologyEx(br.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(bool)
    n_, lb_, st_, _ = cv2.connectedComponentsWithStats(br.astype(np.uint8))
    vb = cv2.dilate(S[62].astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    keep = [k for k in range(1, n_) if (vb & (lb_ == k)).any()]
    M["vase"] = S[62] | np.isin(lb_, keep)
    M["rug"] = S[35]
    cr = local_fg(H, BOX["crown"], 10.0)
    cr = cv2.morphologyEx(cr.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(bool)
    n_, lb_, st_, _ = cv2.connectedComponentsWithStats(cv2.dilate(cr.astype(np.uint8), np.ones((5, 5), np.uint8)))
    big = max(range(1, n_), key=lambda k: st_[k, 4]) if n_ > 1 else 0
    cr = cr & (lb_ == big)
    potm = np.zeros((h, w), np.uint8)
    cv2.fillPoly(potm, [np.int32(POT)], 1)
    M["planter"] = cr | potm.astype(bool)
    daybed = S[44]
    matt = (ids == 20) & daybed
    matt = cv2.morphologyEx(matt.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)).astype(bool)
    M["fixed-furniture"] = S[36] | matt
    M["sofa-cover"] = U(54, 39)
    M["cushions"] = U(45, 46, 47, 48, 49, 50, 51, 52, 38)        # 38 is the flax throw (grok named it "linen table runner")
    ra = RACK_ARCH
    arch = np.zeros((h, w), np.uint8)
    cv2.ellipse(arch, (ra["cx"], ra["top"] + ra["r"]), (ra["r"], ra["r"]), 0, 180, 360, 1, -1)
    arch[ra["top"] + ra["r"]:ra["y1"], ra["x0"]:ra["x1"]] = 1
    arch = cv2.dilate(arch, np.ones((5, 5), np.uint8)).astype(bool)
    M["magazine-holder"] = arch          # the whole arch outline, the wall inside it included: one clean edge along the tube
    M["table-runner"] = U(37, 53)
    candles = U(41, 42)
    L = lab(H)[..., 0]
    near_c = cv2.dilate(candles.astype(np.uint8), np.ones((1, 1), np.uint8)).astype(bool)
    ys, xs = np.nonzero(candles)
    plates = np.zeros((h, w), bool)
    n, lb, st, cen = cv2.connectedComponentsWithStats(candles.astype(np.uint8))
    for k in range(1, n):
        if st[k, 4] < 200:
            continue
        x, y, bw, bh = st[k, :4]
        bx0, bx1, by0, by1 = x - int(0.35 * bw), x + bw + int(0.35 * bw), y + bh - 10, y + bh + 22
        sub = np.zeros((h, w), bool)
        sub[by0:by1, bx0:bx1] = True
        plates |= sub & (L < 32) & ~candles
    plates = cv2.morphologyEx(plates.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool)
    M["candle-holders"] = plates | candles
    M["bowl"] = S[43] if 43 in S else np.zeros((h, w), bool)
    # the tray: GrabCut seeded with its outline read off the hero (a pebble, about an ellipse 240 x 46 px at (1647, 1306))
    el = np.zeros((h, w), np.uint8)
    cv2.ellipse(el, ((1647, 1306), (250, 52), 0), 1, -1)
    core = np.zeros((h, w), np.uint8)
    cv2.ellipse(core, ((1647, 1306), (200, 34), 0), 1, -1)
    X0, Y0, X1, Y1 = 1500, 1260, 1800, 1360
    sub = np.ascontiguousarray(H[Y0:Y1, X0:X1])
    gm = np.full(sub.shape[:2], cv2.GC_BGD, np.uint8)
    gm[el[Y0:Y1, X0:X1] > 0] = cv2.GC_PR_FGD
    gm[core[Y0:Y1, X0:X1] > 0] = cv2.GC_FGD
    others = (M["candle-holders"] | M["bowl"])[Y0:Y1, X0:X1]
    bgm, fgm = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(sub, gm, None, bgm, fgm, 6, cv2.GC_INIT_WITH_MASK)
    el = np.zeros((h, w), np.uint8)
    el[Y0:Y1, X0:X1] = ((gm == cv2.GC_FGD) | (gm == cv2.GC_PR_FGD)) | others
    el = cv2.morphologyEx(el, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    M["tray"] = el.astype(bool) & ~M["candle-holders"] & ~M["bowl"]
    M["pendant"] = U(4, 5)
    taken = np.zeros((h, w), bool)
    for k, _ in reversed(Z):
        M[k] = M[k] & ~taken
        taken |= M[k]
    np.savez_compressed(out_p, **{k: M[k] for k, _ in Z}, glass=np.zeros((h, w), bool), daybed=daybed, shutters=S[6],
                        clay_table=ids == 21, clay_mattress=ids == 20)
    rec = dict(segments="46977336-921c-4ff2-a079-123152d34ec3", placed=at, boxes=BOX, px={k: int(M[k].sum()) for k, _ in Z},
               bbox={k: ([int(v) for v in (np.nonzero(M[k])[1].min(), np.nonzero(M[k])[0].min(), np.nonzero(M[k])[1].max() + 1,
                                           np.nonzero(M[k])[0].max() + 1)] if M[k].any() else None) for k, _ in Z})
    json.dump(rec, open(out_p[:-4] + ".json", "w"), indent=1)
    vis = H.astype(np.float32) * 0.35
    rng = np.random.default_rng(7)
    for k, _ in Z:
        vis[M[k]] = vis[M[k]] * 0.3 + rng.uniform(70, 255, 3) * 0.7
    Image.fromarray(vis.astype(np.uint8)).resize((1360, 765)).save(out_p[:-4] + "-vis.jpg", quality=86)
    print(json.dumps(rec["px"]), json.dumps(rec["bbox"]))


if __name__ == "__main__":
    main(*sys.argv[1:6])
