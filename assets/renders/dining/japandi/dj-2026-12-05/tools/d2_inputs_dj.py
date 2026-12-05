#!/usr/bin/env python3
"""d2_inputs_dj.py: the INPUTS of the D2-J group edits E3 and E5 (render-agent, 2026-12-05). 0 tokens. As E1b: code puts the right
shape and size in the input, the edit re-photographs it (brief ch. 11, F3).
  e3: H-D2J drew the front board round (the card: a rounded rectangle 34 x 19.5 with a hanging hole) and the stone lamp as a cylinder
      (the card: a block 8 x 8 x 16). The drawn pair is filled and OUR passed walnut-boards still is pasted with the paddle at its card
      height (39 cm leaning 10 deg = 152 px) on the counter; the lamp becomes a block 32 x 64 px (8 x 16 cm) made of the drawn
      cylinder's own stone (its middle columns, flat), a 3 px shaded side and the lit opening as a bright bottom line.
  e5: H-D2J built a second oven under the niche with a towel bar (the plan has the ink panel there and the oven to the right) and hung
      the towels there. The panel under the niche (x 1770-2240, y 752-1080) is restored from the fixed plate, tone-matched to the ink
      round it; the hero's own two towels are cut, scaled to the card (hanging 27 cm = 133 px) and hung on the real oven handle (y 528),
      0.14 m left of the brief's Y 5.48-5.72, because there the west units hide 59 % of them (the clay: 41 % visible, not counted):
      the natural one x 2296-2374, the warm grey one (darkened) x 2353-2417, overlapping a third.
  python3.12 -I -B d2_inputs_dj.py e3 <hero.png> <out.png>
  python3.12 -I -B d2_inputs_dj.py e5 <hero.png> <plate_fixed.png> <out.png>"""
import json
import sys

import cv2
import numpy as np
from PIL import Image

BOARDS = "/home/user/homedesign-app/assets/renders/wheel-studio/warm-modern/dining/serving-boards/serving-boards-cj-black-walnut-paddle-pair-39-34.png"


def grabcut_mask(s8):
    lab = cv2.cvtColor(s8, cv2.COLOR_RGB2Lab).astype(np.float32)
    bg = np.median(lab[:30, :30].reshape(-1, 3), 0)
    d = np.linalg.norm(lab - bg, axis=2)
    m0 = (d > 12).astype(np.uint8)
    n, l, st, c = cv2.connectedComponentsWithStats(m0)
    k = 1 + int(np.argmax(st[1:, 4]))
    x, y, w, h = st[k, :4]
    gm = np.zeros(s8.shape[:2], np.uint8)
    bgd, fgd = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(cv2.cvtColor(s8, cv2.COLOR_RGB2BGR), gm, (int(x), int(y), int(w), int(h)), bgd, fgd, 6, cv2.GC_INIT_WITH_RECT)
    m = ((gm == cv2.GC_FGD) | (gm == cv2.GC_PR_FGD)).astype(np.uint8)
    n, l, st, c = cv2.connectedComponentsWithStats(m)
    k = 1 + int(np.argmax(st[1:, 4]))
    m = (l == k).astype(np.uint8)
    cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    m = np.zeros_like(m)
    cv2.drawContours(m, cnts, -1, 1, -1)
    return m.astype(bool)


def paste(dst, obj, a, X0, Y0):
    h, w = a.shape
    reg = dst[Y0:Y0 + h, X0:X0 + w]
    dst[Y0:Y0 + h, X0:X0 + w] = reg * (1 - a[..., None]) + obj * a[..., None]


def e3(hero_p, out_p):
    S = np.asarray(Image.open(hero_p).convert("RGB")).astype(np.float32)
    rem = np.zeros(S.shape[:2], np.uint8)
    rem[560:728, 782:902] = 1
    cyl = S[226:304, 588:644].copy()                      # the drawn stone cylinder (before the fill)
    rem[222:308, 584:648] = 1
    out = cv2.inpaint(np.clip(S, 0, 255).astype(np.uint8), rem, 9, cv2.INPAINT_TELEA).astype(np.float32)
    rec = {}
    # the boards: our still, the paddle at 152 px, the pair's foot on the counter at y 722, the paddle's centre at x 840
    s = np.asarray(Image.open(BOARDS).convert("RGB"))
    m = grabcut_mask(s)
    ys, xs = np.nonzero(m)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    sc = 152.0 / (y1 - y0)
    pb = S[575:715, 795:885]
    Lp = cv2.cvtColor(np.clip(pb, 0, 255).astype(np.uint8), cv2.COLOR_RGB2Lab)[..., 0].astype(np.float32) * 100 / 255
    hero_wood = np.median(pb[Lp < 50], 0)                # the drawn walnut's lit colour (darker than the limestone behind)
    obj = s[y0:y1, x0:x1].astype(np.float32)
    med = np.median(obj[m[y0:y1, x0:x1]], 0)
    obj = obj * (hero_wood / np.maximum(med, 1))
    w, h = int(round((x1 - x0) * sc)), int(round((y1 - y0) * sc))
    obj = cv2.GaussianBlur(cv2.resize(obj, (w, h), interpolation=cv2.INTER_AREA), (0, 0), 0.45)
    a = cv2.resize(cv2.GaussianBlur(m[y0:y1, x0:x1].astype(np.float32), (0, 0), 1.0), (w, h), interpolation=cv2.INTER_AREA)
    X0, Y0 = int(round(840 - 0.36 * w)), 722 - h
    paste(out, obj, a, X0, Y0)
    rec["boards"] = dict(still=BOARDS, scale=round(sc, 4), placed=[X0, Y0, X0 + w, Y0 + h], tone_rgb=hero_wood.tolist())
    # the stone block: 32 x 64 px, the cylinder's middle columns (flat stone), a 3 px side in shade, the lit opening at the bottom
    mid = cyl[:, cyl.shape[1] // 2 - 12:cyl.shape[1] // 2 + 12]
    blk = cv2.resize(mid, (32, 64), interpolation=cv2.INTER_AREA)
    blk[:, :] = blk.mean((0, 1)) * 0.25 + blk * 0.75          # a flat front face (the cylinder's roll-off taken out)
    blk[:, -3:] *= 0.62
    blk[-3:, :] = np.clip(blk[-3:, :] * 1.6, 0, 255)
    bx0, by0 = 615 - 16, 237
    out[by0:by0 + 64, bx0:bx0 + 32] = blk
    rec["block"] = dict(box=[bx0, by0, bx0 + 32, by0 + 64], from_cylinder=[588, 226, 644, 304])
    Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).save(out_p)
    print(json.dumps(rec))


def e5(hero_p, plate_p, out_p):
    S = np.asarray(Image.open(hero_p).convert("RGB")).astype(np.float32)
    P = np.asarray(Image.open(plate_p).convert("RGB")).astype(np.float32)
    out = S.copy()
    ring = np.zeros(S.shape[:2], bool)
    ring[760:1080, 1700:1765] = True
    ring[760:1080, 2245:2290] = True
    gain = np.median(S[ring], 0) / np.maximum(np.median(P[ring], 0), 1)
    x0, y0, x1, y1 = 1768, 752, 2242, 1082
    region = P[y0:y1, x0:x1] * gain
    a = np.ones((y1 - y0, x1 - x0), np.float32)
    for k in range(10):
        t = (k + 1) / 11
        a[:, k] *= t
        a[:, -1 - k] *= t
        a[-1 - k, :] *= t
    out[y0:y1, x0:x1] = S[y0:y1, x0:x1] * (1 - a[..., None]) + region * a[..., None]
    rec = dict(restored=[x0, y0, x1, y1], gain_rgb=[round(float(v), 3) for v in gain])
    # the towels: cut from the hero (their own boxes), scaled to hang 133 px, on the oven handle (y 528)
    for name, box, cx, dark in (("natural", (1872, 784, 2012, 1022), 2335, 1.0), ("warm grey", (2022, 784, 2134, 1004), 2385, 0.72)):
        bx0, by0, bx1, by1 = box
        obj = S[by0:by1, bx0:bx1].copy()
        L = cv2.cvtColor(np.clip(obj, 0, 255).astype(np.uint8), cv2.COLOR_RGB2Lab)[..., 0].astype(np.float32) * 100 / 255
        m = (L > 30).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
        n, l, st, c = cv2.connectedComponentsWithStats(m)
        k = 1 + int(np.argmax(st[1:, 4]))
        m = (l == k).astype(np.float32)
        ys, xs = np.nonzero(m > 0)
        obj, m = obj[ys.min():ys.max() + 1, xs.min():xs.max() + 1], m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        if dark != 1.0:
            g = obj.mean(-1, keepdims=True)
            obj = (g * 0.85 + obj * 0.15) * dark * np.array([1.03, 1.0, 0.96])
        sc = 133.0 / obj.shape[0]
        w, h = int(round(obj.shape[1] * sc)), 133
        o2 = cv2.GaussianBlur(cv2.resize(obj, (w, h), interpolation=cv2.INTER_AREA), (0, 0), 0.45)
        a2 = cv2.resize(cv2.GaussianBlur(m, (0, 0), 1.0), (w, h), interpolation=cv2.INTER_AREA)
        X0 = int(round(cx - w / 2))
        X1 = min(X0 + w, 2417)                               # the west units' corner hides what lies beyond
        paste(out, o2[:, :X1 - X0], a2[:, :X1 - X0], X0, 526)
        rec[name] = dict(from_box=list(box), scale=round(sc, 4), placed=[X0, 526, X1, 526 + h])
    Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).save(out_p)
    print(json.dumps(rec))


if __name__ == "__main__":
    if sys.argv[1] == "e3":
        e3(sys.argv[2], sys.argv[3])
    else:
        e5(sys.argv[2], sys.argv[3], sys.argv[4])
