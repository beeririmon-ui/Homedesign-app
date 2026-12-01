#!/usr/bin/env python3
"""plate_v2.py: the v2 changes carried into the plate (render-agent, 2026-12-01). 0 tokens.
  python3 plate_v2.py <scratch>     (reads P0.png, h-sun.png, h-door-mask.png/-region.npy, h-sun-gainzone.npy, masks.npz, ids.npy)
P0 = the v1 plate before the finish, recovered from plate-PN.png (the grain field and the 0.15-stop vignette are known functions of
position; re-baking P0 gives plate-PN.png back within 1 level).
1. The door (D-N1, new architecture): the hero's pixels in the door's paste region and the sun patch carried onto its casing, away
   from every product (+2 px), tone-matched to the plate by a 30 px low-pass ratio.
2. The floor sun: the hero's own gain (S1 over v1, 2 px low-pass) on the bare floor the frame shows; under and beside the products
   (61 px around them), where the hero's streaks carry the products' shadows, the gain is a smooth fill (normalised blur, 9 px) from the
   bare floor, so the empty room shows soft, continuous streaks and no imprint of a missing table."""
import os
import sys

import cv2
import numpy as np
from PIL import Image

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(scr):
    j = lambda f: os.path.join(scr, f)
    H0 = np.asarray(Image.open(os.path.join(OUT, "hero-HN.png")).convert("RGB")).astype(np.float32)
    H1 = np.asarray(Image.open(j("h-sun.png")).convert("RGB")).astype(np.float32)
    P0 = np.asarray(Image.open(j("P0.png")).convert("RGB")).astype(np.float32)
    h, w = H0.shape[:2]
    M = dict(np.load(j("masks.npz")))
    ids = np.load(j("ids.npy")).astype(int)
    anyp = np.zeros((h, w), bool)
    for m in M.values():
        anyp |= m
    dm = np.zeros((h, w), np.float32)
    r = np.load(j("h-door-region.npy"))
    dm[r[1]:r[3], r[0]:r[2]] = np.asarray(Image.open(j("h-door-mask.png"))).astype(np.float32) / 255
    dm = np.maximum(dm, (np.abs(H1 - H0).max(-1) > 3) * (np.arange(w)[None, :] >= 2440))
    dm = cv2.GaussianBlur(dm, (0, 0), 1.0) * (~cv2.dilate(anyp.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool))
    ratio = cv2.GaussianBlur(P0, (0, 0), 30) / np.maximum(cv2.GaussianBlur(H0, (0, 0), 30), 1)
    P1 = P0 * (1 - dm[..., None]) + np.clip(H1 * ratio, 0, 255) * dm[..., None]
    gz = np.load(j("h-sun-gainzone.npy"))
    gain = np.clip(cv2.GaussianBlur(H1, (0, 0), 2.0) / np.maximum(cv2.GaussianBlur(H0, (0, 0), 2.0), 1), 0.85, 2.2)
    others = np.zeros((h, w), bool)
    for k, m in M.items():
        if k != "rug":
            others |= m
    fixed = np.isin(ids, [9, 11, 13])
    near = cv2.dilate(others.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61))).astype(bool)
    area = np.zeros((h, w), bool)
    area[1100:, 560:2260] = True
    known = (gz & ~near).astype(np.float32)
    num = cv2.GaussianBlur((gain - 1) * known[..., None], (0, 0), 9)
    den = cv2.GaussianBlur(known, (0, 0), 9)
    soft = 1 + num / np.maximum(den[..., None], 1e-3) * np.clip(den / 0.15, 0, 1)[..., None]
    g = np.where((gz & ~M["rug"] & ~near)[..., None], gain, soft)
    a = cv2.GaussianBlur(((gz | near) & area & ~fixed & (ids != 2) & (ids != 9)).astype(np.float32), (0, 0), 2.0)[..., None]
    P1 = P1 * (1 - a) + np.clip(P1 * g, 0, 255) * a
    Image.fromarray(np.clip(np.rint(P1), 0, 255).astype(np.uint8)).save(j("P1.png"))


if __name__ == "__main__":
    main(sys.argv[1])
