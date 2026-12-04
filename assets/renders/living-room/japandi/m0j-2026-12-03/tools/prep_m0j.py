#!/usr/bin/env python3
"""prep_m0j.py: the bowl's colour, the plate's registration and ONE grade for the plate and the hero (render-agent, 2026-12-04). 0 tokens.
  python3.12 -I -B prep_m0j.py <hero_edited.png> <plate_raw.png> <masks.npz> <out_dir>
1. product colour fixes, chroma only: the bowl a*, b* x 0.3 (the E12b return gave its lit side a copper sheen), the jar body x 0.35
   (a navy cast from the window: S 22 %), the charcoal cushion x 0.4 (a blue cast); brief ch. 6: ink reads charcoal-black, S <= 10,
   not brown, not blue. L* untouched (ink is not lightened).
2. the plate P-J registered to the hero on the room (ECC affine, products dilated 60 px left out), as the M0-N split.py does; written
   as plate-reg.png, so the grade's window mask is the same for both.
3. the grade (pointwise in Lab, the same for both images, toward the gate ed6 and the brief ch. 6):
   L*: a monotone curve, black 0 -> 6.5 (the brief's black point L 6-9), mid-tones kept;
   a*, b*: + 1.5 and + 9 (the lamps' 2700 K under a 3800 K balance: warm inside; the hero came out cool, walls b* 2.5 against ed6's
   10.5), weighted by (1 - C*/30) clipped 0.3..1 (neutrals take it all), by smoothstep((L* - 6)/40) (ink blacks do not turn brown) and
   faded above L* 94 (the lit shades stay clean); NOT on the window (glass, courtyard and the reflection: masks 'glass', feathered):
   blue outside.
Writes hero-graded.png, plate-graded.png, prep.json."""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

SEG = os.environ.get("M0J_SEG", "")   # the placed grok segments (seg-full.npz), for the jar body and the charcoal cushion
XS = [0.0, 4.0, 12.0, 30.0, 50.0, 75.0, 92.0, 100.0]
YS = [6.5, 8.5, 14.0, 30.5, 50.0, 75.0, 92.0, 100.0]
A_SHIFT, B_SHIFT = 1.5, 9.0


def lab_of(rgb8):
    return cv2.cvtColor(rgb8.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)


def rgb_of(lab):
    return np.clip(np.rint(cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_Lab2RGB) * 255), 0, 255).astype(np.uint8)


def grade(rgb8, inside):
    lab = lab_of(rgb8)
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    C = np.sqrt(a * a + b * b)
    t = np.clip((L - 6) / 40, 0, 1)
    w = np.clip(1 - C / 30, 0.3, 1.0) * (t * t * (3 - 2 * t)) * np.clip((94 - L) / 6, 0, 1) * inside
    out = np.dstack([np.interp(L, XS, YS), a + A_SHIFT * w, b + B_SHIFT * w])
    return rgb_of(out)


def edges_reg(P, H, valid):
    s = 0.25
    g = lambda x: cv2.resize(cv2.cvtColor(x, cv2.COLOR_RGB2GRAY), None, fx=s, fy=s, interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    a, b = g(P), g(H)
    msk = cv2.resize(valid.astype(np.uint8), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_NEAREST)
    warp = np.eye(2, 3, dtype=np.float32)
    cc, warp = cv2.findTransformECC(b, a, warp, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-7), msk, 5)
    warp[:, 2] /= s
    Pw = cv2.warpAffine(P, warp, (P.shape[1], P.shape[0]), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    return Pw, warp, cc


def main(hero_p, plate_p, masks_p, out):
    os.makedirs(out, exist_ok=True)
    H = np.asarray(Image.open(hero_p).convert("RGB")).copy()
    P = np.asarray(Image.open(plate_p).convert("RGB"))
    M = dict(np.load(masks_p))
    # 1. product colour fixes, chroma only (L* untouched): the bowl's copper sheen, the jar's navy cast from the window (ink reads
    #    charcoal-black, S <= 10: brief ch. 6) and the charcoal cushion's blue cast (the card's dark grey #646462 is neutral)
    seg = dict(np.load(SEG)) if os.path.exists(SEG) else {}
    fixes = {"bowl": (M["bowl"], 0.3)}
    if seg:
        fixes["vase (jar body, segment 20)"] = (seg["20"] & M["vase"], 0.35)
        fixes["cushion charcoal (segment 12)"] = (seg["12"] & M["cushions"], 0.4)
    colour = {}
    for name, (bm, k) in fixes.items():
        lab = lab_of(H)
        before = [round(float(np.median(lab[..., i][bm])), 2) for i in range(3)]
        lab[..., 1] = np.where(bm, lab[..., 1] * k, lab[..., 1])
        lab[..., 2] = np.where(bm, lab[..., 2] * k, lab[..., 2])
        soft = cv2.GaussianBlur(bm.astype(np.float32), (0, 0), 0.8)[..., None]
        H = np.clip(np.rint(H * (1 - soft) + rgb_of(lab) * soft), 0, 255).astype(np.uint8)
        colour[name] = dict(lab_median_before=before, chroma_scale=k)
    # 2. the plate registered to the hero on the room
    anyp = np.zeros(H.shape[:2], bool)
    for k in M:
        if k not in ("glass", "ghost"):
            anyp |= M[k]
    valid = ~cv2.dilate(anyp.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (121, 121))).astype(bool)
    Pw, warp, cc = edges_reg(P, H, valid)
    # 3. one grade
    inside = 1 - cv2.GaussianBlur(cv2.dilate(M["glass"].astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32), (0, 0), 10)
    Hg, Pg = grade(H, inside), grade(Pw, inside)
    Image.fromarray(Hg).save(os.path.join(out, "hero-graded.png"))
    Image.fromarray(Pg).save(os.path.join(out, "plate-graded.png"))
    Image.fromarray(H).save(os.path.join(out, "hero-pregrade.png"))
    Image.fromarray(Pw).save(os.path.join(out, "plate-reg.png"))
    rec = dict(colour_fixes=colour,
               plate_registration=dict(ecc=round(float(cc), 4), matrix=[[round(float(x), 5) for x in r] for r in warp]),
               grade=dict(xs=XS, ys=YS, a_shift=A_SHIFT, b_shift=B_SHIFT, weights="(1 - C/30) in 0.3..1 x smoothstep((L-6)/40) x fade above L 94 x (1 - window)"))
    json.dump(rec, open(os.path.join(out, "prep.json"), "w"), indent=1)
    print(json.dumps(rec))


if __name__ == "__main__":
    main(*sys.argv[1:5])
