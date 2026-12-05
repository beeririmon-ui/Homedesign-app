#!/usr/bin/env python3
"""vase_input_dj.py: the INPUT of a sample-slot variation edit (the central vase, brief ch. 8), the E1b way (render-agent, 2026-12-05).
0 tokens. On the D1-J hero state:
  1. the default meiping's body (its clay silhouette, which the drawn vase matches to the pixel, dilated 10 px, below y 660; the sprig
     above stays) is filled (cv2 inpaint, a rough fill the edit repaints);
  2. OUR passed studio still of the variation is pasted at its card height on the same base point (892, 891): 28 cm -> 188 px
     (tapered Black L), 30 cm -> 202 px (coarse-sand Tall), with the light of the room: the per-channel gain that maps our meiping
     still onto the hero's meiping (the same studio, the same lanterns) is applied to the variation's still;
  3. the sprig above the old mouth stays as it is (its stem will be drawn down into the new mouth by the edit; afterwards the pixels
     above Z 1.10 are restored from the default, so all three are identical there).
  python3.12 -I -B vase_input_dj.py <hero_state.png> <variation: tapered|egg> <out.png>"""
import json
import sys

import cv2
import numpy as np
from PIL import Image

R = "/home/user/homedesign-app/assets/renders/wheel-studio/warm-modern/"
STILLS = {"meiping": (R + "living-room/vase/vase-cj-white-plum-hand-thrown.png", 33.0),
          "tapered": (R + "dining/centerpiece-vase/centerpiece-vase-cj-matte-frosted-tapered-28.png", 28.0),
          "egg": (R + "work/shelf-vase/shelf-vase-cj-coarse-sand-white-tall.png", 30.0)}
BASE = (892.3, 891.4)
PX_PER_CM = (891.4 - 669.3) / 33.0            # the clay at the vase point: 33 cm = 222.1 px


def still_mask(s):
    """the vessel of a studio still: GrabCut from the bbox of what departs from the cream backdrop (the soft contact shadow is
    backdrop-like in texture and falls to the right: GrabCut leaves it out); the largest component, holes filled"""
    s8 = s.astype(np.uint8)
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


def main(state_p, var, out_p):
    S = np.asarray(Image.open(state_p).convert("RGB")).astype(np.float32)
    L = cv2.cvtColor(np.clip(S, 0, 255).astype(np.uint8), cv2.COLOR_RGB2Lab)[..., 0].astype(np.float32) * 100 / 255
    # the drawn meiping matches the clay's lathe to the pixel (222 x 153 px vs 222 x 151): its clay silhouette (id 56), dilated 10 px
    ids = np.asarray(Image.open("/home/user/homedesign-app/assets/renders/dining/japandi/dj-2026-12-05/clay/ids16-hero-d1j.png"))
    body = ids == 56
    body[:660] = False                                         # the sprig above the mouth stays
    hero_med = np.median(S[cv2.erode(body.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0], 0)
    rem = cv2.dilate(body.astype(np.uint8), np.ones((21, 21), np.uint8))
    rem[:660] = 0
    out = cv2.inpaint(np.clip(S, 0, 255).astype(np.uint8), rem, 9, cv2.INPAINT_TELEA).astype(np.float32)
    sm_p, _ = STILLS["meiping"]
    sm = np.asarray(Image.open(sm_p).convert("RGB")).astype(np.float32)
    gain = hero_med / np.maximum(np.median(sm[still_mask(sm)], 0), 1)
    sp, hcm = STILLS[var]
    s = np.asarray(Image.open(sp).convert("RGB")).astype(np.float32)
    m = still_mask(s)
    ys, xs = np.nonzero(m)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    obj = s[y0:y1, x0:x1] * gain
    a = cv2.GaussianBlur(m[y0:y1, x0:x1].astype(np.float32), (0, 0), 1.0)
    hpx = hcm * PX_PER_CM
    sc = hpx / (y1 - y0)
    w, h = int(round((x1 - x0) * sc)), int(round(hpx))
    obj = cv2.GaussianBlur(cv2.resize(obj, (w, h), interpolation=cv2.INTER_AREA), (0, 0), 0.45)
    a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)
    # the vessel's own centre column (its foot) on the base point
    cols = np.nonzero(a[-6:].max(0) > 0.5)[0]
    cx = (cols.min() + cols.max()) / 2 if len(cols) else w / 2
    X0, Y0 = int(round(BASE[0] - cx)), int(round(BASE[1] - h))
    reg = out[Y0:Y0 + h, X0:X0 + w]
    out[Y0:Y0 + h, X0:X0 + w] = reg * (1 - a[..., None]) + obj * a[..., None]
    Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8)).save(out_p)
    rec = dict(variation=var, still=sp, card_height_cm=hcm, height_px=round(hpx, 1), scale=round(sc, 4), placed=[X0, Y0, X0 + w, Y0 + h],
               width_px=w, light_gain_rgb=[round(float(v), 3) for v in gain], meiping_removed_px=int(rem.sum()))
    json.dump(rec, open(out_p[:-4] + ".json", "w"), indent=1)
    print(json.dumps(rec))


if __name__ == "__main__":
    main(*sys.argv[1:4])
