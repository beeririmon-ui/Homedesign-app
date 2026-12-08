"""holder_mask_m0med_fix1.py: the magazine rack re-cut to the product only (QA F3; render-agent fix1, 2026-12-08, 0 tokens).
The hero (hero-c) against the plate relit locally around the rack (a 25 px ratio from a ring 8-30 px outside the old mask), inside the
old mask grown 14 px: iron = dark and neutral (L < 13, C < 7, 4+ L darker than the relit plate) or 9+ L darker with dC < 9; cane and
papers = dE 13+ or chroma (dC > 8, b* > 12); the cane sling filled to its outline; the paper sheet a polygon read off the hero at x2;
the iron on the dark floor by GrabCut on a lifted crop (L^0.5) seeded with the above; the two base rails as the near-black pixels
within 4 px of lines fitted to the row profiles. The wall through the arch and the floor between the legs are left to the base."""
import os, sys, numpy as np, cv2
from PIL import Image
S = os.environ.get("HD_M0MED_SCRATCH", "")
def build(H, P, old):
    lab = lambda a: cv2.cvtColor(np.clip(a, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab)
    d = lambda m, r: cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))).astype(bool)
    ring = d(old, 30) & ~d(old, 8)
    wt = ring.astype(np.float32)
    den = cv2.GaussianBlur(wt, (0, 0), 25)[..., None]
    R = (cv2.GaussianBlur(H * wt[..., None], (0, 0), 25) / np.maximum(den, 1e-4)) / np.maximum(cv2.GaussianBlur(P * wt[..., None], (0, 0), 25) / np.maximum(den, 1e-4), 1e-3)
    B = np.clip(P * R, 0, 1)
    lH, lB = lab(H), lab(B)
    L, C = lH[..., 0], np.hypot(lH[..., 1], lH[..., 2])
    dL = L - lB[..., 0]
    dC = np.hypot(lH[..., 1] - lB[..., 1], lH[..., 2] - lB[..., 2])
    dE = np.sqrt(dL ** 2 + dC ** 2)
    zone = d(old, 14)
    iron = ((L < 13) & (C < 7) & (dL < -4)) | ((dL < -9) & (dC < 9))
    other = (dE > 13) | ((dC > 8) & (lH[..., 2] > 12))
    m = (iron | other) & zone
    # the papers: light and neutral, lighter than the wall behind them; each sheet filled to its own outline
    pap = (L > 40) & (C < 14) & (dL > 5) & zone
    pap = cv2.morphologyEx(pap.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(pap)
    for k in range(1, n):
        if st[k, 4] >= 400:
            hull = cv2.convexHull(np.column_stack(np.nonzero(lb == k)[::-1]).astype(np.int32))
            cv2.fillConvexPoly(pap, hull, 1)
    m |= pap.astype(bool) & zone
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros_like(m)
    for k in range(1, n):
        if st[k, 4] >= 60:
            keep[lb == k] = 1
    # the cane sling: fill holes in its own outline (the weave's gaps are the cane's shadowed back, not the wall)
    cane = (dC > 8) & (lH[..., 2] > 12) & zone
    cane = cv2.morphologyEx(cane.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(cane)
    if n > 1:
        big = lb == 1 + int(np.argmax(st[1:, 4]))
        cs = cv2.findContours(big.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
        fill = np.zeros_like(keep)
        cv2.drawContours(fill, cs, -1, 1, -1)
        keep |= fill
    # the papers: one sheet behind the top rail, its outline read off the hero at x2 (canvas px)
    paper = np.zeros_like(keep)
    cv2.fillPoly(paper, [np.int32([(2338, 1262), (2461, 1272), (2457, 1318), (2341, 1316)])], 1)
    keep |= paper
    # the iron on the dark floor: GrabCut on a lifted copy (L^0.5), seeded: sure product = the cut above, probable product = dark
    # neutral pixels darker than the relit floor, probable floor = the rest of the zone, sure floor = outside the zone
    x0, y0, x1, y1 = 2280, 1170, 2520, 1470
    lift = np.clip(np.sqrt(np.clip(H, 0, 1)) * 255, 0, 255).astype(np.uint8)[y0:y1, x0:x1]
    gm = np.full(lift.shape[:2], cv2.GC_PR_BGD, np.uint8)
    gm[~zone[y0:y1, x0:x1]] = cv2.GC_BGD
    cand = ((L < 16) & (C < 9) & (dL < -2))[y0:y1, x0:x1]
    gm[cand & zone[y0:y1, x0:x1]] = cv2.GC_PR_FGD
    kk = cv2.erode(keep, np.ones((3, 3), np.uint8)).astype(bool)[y0:y1, x0:x1]
    gm[kk] = cv2.GC_FGD
    gm[((dL > -2) & (dC < 5) & zone & ~keep.astype(bool))[y0:y1, x0:x1] & (gm != cv2.GC_FGD)] = cv2.GC_BGD
    bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(np.ascontiguousarray(lift), gm, None, bg, fg, 6, cv2.GC_INIT_WITH_MASK)
    gc = np.zeros_like(keep)
    gc[y0:y1, x0:x1] = ((gm == cv2.GC_FGD) | (gm == cv2.GC_PR_FGD)).astype(np.uint8)
    keep = (keep | gc) & zone.astype(np.uint8)
    # the two base rails on the floor (front and back), near-black on the dark cotto: within 4 px of the lines fitted to the row
    # profiles at x 2320 / 2370 / 2420, the pixels darker than L 2.4 (the floor there is L 3-5 before the grade)
    yy, xx = np.mgrid[0:keep.shape[0], 0:keep.shape[1]]
    for ya, sl in ((1403.0, 0.08), (1414.5, 0.06)):
        band = (np.abs(yy - (ya + (xx - 2320) * sl)) <= 4) & (xx >= 2304) & (xx <= 2488)
        keep |= (band & (L < 2.4)).astype(np.uint8)
    keep = cv2.morphologyEx(keep, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(keep)
    big = np.zeros_like(keep)
    for k in range(1, n):
        if st[k, 4] >= 60:
            big[lb == k] = 1
    keep = big
    return keep.astype(bool), B, dict(iron_px=int((iron & zone).sum()), px=int(keep.sum()))
if __name__ == "__main__":
    H = np.asarray(Image.open(f"{S}/edits/hero-c.png").convert("RGB")).astype(np.float32) / 255
    P = np.asarray(Image.open(f"{S}/split/plate-reg.png").convert("RGB")).astype(np.float32) / 255
    old = np.load(f"{S}/split/masks.npz")["magazine-holder"]
    m, B, info = build(H, P, old)
    np.save(f"{S}/fix1/work/holder-mask.npy", m)
    print(info, "old px", int(old.sum()))
    x0, y0, x1, y1 = 2280, 1170, 2520, 1460
    sub = lambda a: a[y0:y1, x0:x1]
    over = np.where(sub(m)[..., None], sub(H), sub(B) * 0.5 + np.array([0.0, 0.25, 0.0]))
    vis = np.concatenate([np.clip(sub(H) * 1.8, 0, 1), np.clip(over * 1.8, 0, 1)], 1)
    Image.fromarray((vis * 255).astype(np.uint8)).resize((vis.shape[1] * 2, vis.shape[0] * 2), Image.NEAREST).save(f"{S}/fix1/view/holder-mask.png")
