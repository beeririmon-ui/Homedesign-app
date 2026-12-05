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
    "sconce-L": (1318, 640, 1380, 740), "sconce-R": (2330, 590, 2412, 710),
    "niche": (2312, 820, 2560, 962), "planter": (880, 690, 1190, 1352), "rack": (2372, 1060, 2625, 1430),
    "vase-branch": (520, 790, 720, 1080)}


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
    M["wall-decor"] = grab(H, D, BOX["niche"], 10, 3.5, extra_fg=S.get(63))
    M["vase"] = S[62] | grab(H, D, BOX["vase-branch"], 12, 4, extra_fg=S[62])
    M["rug"] = S[35]
    M["planter"] = grab(H, D, BOX["planter"], 12, 4)
    daybed = S[44]
    matt = (ids == 20) & daybed
    matt = cv2.morphologyEx(matt.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)).astype(bool)
    M["fixed-furniture"] = S[36] | matt
    M["sofa-cover"] = U(54, 39)
    M["cushions"] = U(45, 46, 47, 48, 49, 50, 51, 52)
    M["magazine-holder"] = grab(H, D, BOX["rack"], 12, 4)
    M["table-runner"] = U(37, 53, 38)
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
    M["tray"] = S[40] & ~M["candle-holders"] & ~M["bowl"]
    M["pendant"] = U(4, 5)
    taken = np.zeros((h, w), bool)
    for k, _ in reversed(Z):
        M[k] = M[k] & ~taken
        taken |= M[k]
    np.savez_compressed(out_p, **{k: M[k] for k, _ in Z}, glass=np.zeros((h, w), bool), daybed=daybed, shutters=S[6])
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
