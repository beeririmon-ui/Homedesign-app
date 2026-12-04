#!/usr/bin/env python3
"""fixA_base.py (F3, 0 tokens): the base under the old lantern and under its old reflection, cleaned.
  python3.12 -I -B fixA_base.py <out.png>
The base (plate-PJ.png) kept the old, larger lantern's footprint: inside it the relit plate, round it the hero's window, so an
ellipse outline and a broken mullion show wherever the pendant layer does not cover them (the refit ring, an empty state, a future
wheel). Here, inside the old footprints (the pendant's shade mask and the reflection mask, dilated 9 px):
  - the frame bars (the mullion, the right pane's head) are CONTINUED along their own direction from the clean bar beyond the
    footprint (real pixels, so the grain is real), weighted by distance when both sides are clean;
  - the glass is filled from the glass round it (normalised blur at three scales; the base grain added back): a neutral sky for the
    courtyard edit, which replaces the whole glass afterwards;
everything else is the base, bit for bit."""
import sys

import cv2
import numpy as np

sys.path.insert(0, "/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/m0j/fix1/tools")
import fixlib as F  # noqa: E402

SP = F.SP


def continue_along(img, hole, band, d, max_t=260, sides=(1, -1)):
    """fill hole & band by sampling along +-d to the first clean pixel of the band; bilinear; distance-weighted."""
    out = img.astype(np.float32).copy()
    ys, xs = np.nonzero(hole & band)
    d = np.float32(d) / np.linalg.norm(d)
    acc = np.zeros((len(ys), 3), np.float32)
    wsum = np.zeros(len(ys), np.float32)
    ok = band & ~hole
    for s in sides:
        found = np.zeros(len(ys), bool)
        for t in range(1, max_t):
            px, py = xs + s * t * d[0], ys + s * t * d[1]
            xi, yi = np.clip(np.round(px).astype(int), 0, F.W - 1), np.clip(np.round(py).astype(int), 0, F.H - 1)
            hit = ~found & ok[yi, xi]
            if hit.any():
                v = cv2.remap(img.astype(np.float32), px[hit].reshape(-1, 1).astype(np.float32), py[hit].reshape(-1, 1).astype(np.float32),
                              cv2.INTER_LINEAR).reshape(-1, 3)
                wgt = 1.0 / t
                acc[hit] += v * wgt
                wsum[hit] += wgt
                found |= hit
            if found.all():
                break
    good = wsum > 0
    out[ys[good], xs[good]] = acc[good] / wsum[good, None]
    return out, int((~good).sum())


def main(outp):
    b8 = F.rgb(F.M0J + "/plate-PJ.png")
    m = np.load(F.MASKS)
    shade = m["pendant"].copy()
    shade[:640] = False                                    # the cord stays in the layer; only the shade's footprint
    O1 = SP.dil(shade, 9)
    O2 = SP.dil(m["ghost"], 9)
    hole = O1 | O2
    panes = F.pane_mask()
    # the bars: the mullion (x 324..371) and the right pane's head bar, between its inner edge and 16 px above it
    xx, yy = np.meshgrid(np.arange(F.W), np.arange(F.H))
    mull = (xx >= 323) & (xx <= 372) & (yy > 600) & (yy < 1190)
    headR = (xx >= 370) & (xx <= 640) & (yy <= 655 + 0.223 * (xx - 375) + 2) & (yy >= 655 + 0.223 * (xx - 375) - 18)
    out = b8.astype(np.float32)
    out, miss1 = continue_along(out, hole, mull & ~panes, (0, 1), sides=(1, -1))
    out, miss2 = continue_along(out, hole, headR & ~panes & ~mull, (1, 0.223))
    # the glass: the UNLIT plate's own glass there (the same courtyard, drawn without the lantern), moved onto the hero's window
    # (phase correlation in the glass: +4.15 px in x round the lantern, +2.63 px round the reflection) and toned to the lit base by
    # a per-channel ratio over the clean glass round the hole (normalised blur, sigma 18)
    g = hole & panes
    u8 = F.rgb(F.M0J + "/plate-PJ-unlit.png").astype(np.float32)
    xx_, yy_ = np.meshgrid(np.arange(F.W, dtype=np.float32), np.arange(F.H, dtype=np.float32))
    dx = np.where(O1, 4.15, 2.63).astype(np.float32)
    us = cv2.remap(u8, xx_ + dx, yy_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    # the tone ratio (lit base / moved unlit) measured on the clean glass right at the hole's edge and carried into the hole by a
    # Laplace (membrane) fill per channel: no step at the edge, smooth inside (it keeps the old bloom's soft gradient, as the glass round it)
    pin = cv2.erode(panes.astype(np.uint8), np.ones((13, 13), np.uint8)).astype(bool)    # 6 px off the bars: the moved unlit misses them there
    rim = pin & ~hole & SP.dil(hole, 6)
    r0 = SP.nblur(out / 255, rim.astype(np.float32), 3.0) / np.maximum(SP.nblur(us / 255, rim.astype(np.float32), 3.0), 1e-3)
    ys_, xs_ = np.nonzero(SP.dil(hole, 10))
    y0, y1, x0, x1 = ys_.min(), ys_.max() + 1, xs_.min(), xs_.max() + 1
    rr = r0[y0:y1, x0:x1].copy()
    fixed = rim[y0:y1, x0:x1]
    free = (hole & panes)[y0:y1, x0:x1]
    rr[free] = np.median(rr[fixed], 0)
    k = np.float32([[0, .25, 0], [.25, 0, .25], [0, .25, 0]])
    small = lambda a_: cv2.resize(a_, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    wv = (free | fixed).astype(np.float32)
    den = np.maximum(cv2.filter2D(wv, -1, k, borderType=cv2.BORDER_REPLICATE), 1e-6)[..., None]
    for it in range(1500):      # a membrane over the glass only (Neumann at the bars)
        nb = cv2.filter2D(rr * wv[..., None], -1, k, borderType=cv2.BORDER_REPLICATE) / den
        rr[free] = nb[free]
    r = np.ones_like(out)
    r[y0:y1, x0:x1] = rr
    fill = np.clip(us * r, 0, 255)
    done = g
    out[g] = fill[g]
    # a 3 px feather inside the glass at the hole's edge (the tone ratio is smooth, the content moved by sub-pixels)
    edge = cv2.GaussianBlur(g.astype(np.float32), (0, 0), 1.5)
    keep = panes & ~g & (edge > 0.01)
    out[keep] = (b8.astype(np.float32)[keep] * (1 - edge[keep, None]) + fill[keep] * edge[keep, None])
    hole = hole | keep
    # the glass within 3 px of a bar: the moved unlit brings its own bar edge there (a thin red line), so those pixels take the glass
    # 3.5 px further in (along the distance gradient)
    dpane = cv2.distanceTransform(panes.astype(np.uint8), cv2.DIST_L2, 5)
    thin = g & (dpane <= 3.0)
    gy_, gx_ = np.gradient(cv2.GaussianBlur(dpane, (0, 0), 1.0))
    n = np.hypot(gx_, gy_) + 1e-6
    ys_, xs_ = np.nonzero(thin)
    step = (4.0 - dpane[ys_, xs_])
    sx = (xs_ + gx_[ys_, xs_] / n[ys_, xs_] * step).astype(np.float32).reshape(-1, 1)
    sy = (ys_ + gy_[ys_, xs_] / n[ys_, xs_] * step).astype(np.float32).reshape(-1, 1)
    out[ys_, xs_] = cv2.remap(out.astype(np.float32), sx, sy, cv2.INTER_LINEAR).reshape(-1, 3)
    o8 = np.clip(np.rint(out), 0, 255).astype(np.uint8)
    F.save(o8, outp)
    ch = np.abs(o8.astype(int) - b8.astype(int)).max(-1) > 0
    print(dict(changed=int(ch.sum()), outside_hole=int((ch & ~hole).sum()), glass_px=int(g.sum()), unfilled_glass=int((g & ~done).sum()),
               bars_unfilled=[miss1, miss2]))


if __name__ == "__main__":
    main(sys.argv[1])
