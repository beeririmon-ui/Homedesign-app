#!/usr/bin/env python3
"""fixC_sconces.py (F3 + the design review's wall light, 0 tokens): the travertine pair rebuilt from its own pixels.
  python3.12 -I -B fixC_sconces.py <out_layer> <out_shadow> <out_light> <gain> [report.json]
 - LAYER: the refit bodies (refit-m0j.json: x0.84 about 1098,681 and x0.866 about 1695,653) with the alpha cut back to the scaled
   body segments (grok 24, 25) plus a 1 px anti-aliased edge (its colour from the body's own edge): the bright ring of fill round
   each body is gone, the wall under it is the base's.
 - SHADOW: the strips the split took beside the OLD bodies, scaled with each body about the same point, so they hug the new body.
 - LIGHT: (1) the cone is carried up to the new body's foot (the split had zeroed the light under the old, larger body: a hard notch);
   (2) the pool's edge softened: a blur that grows from 0 at the cone's core to sigma 9 px at its rim (the right pool ended in a hard
   ellipse, 38-53 levels in one pixel; the left in a straight cut), the core kept; (3) no light above the foot (down-light only,
   brief ch. 5); (4) the design review's gain in the cone: screen strength x <gain>, so the plaster in the cone reads as lit."""
import json
import sys

import cv2
import numpy as np

sys.path.insert(0, "/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/m0j/fix1/tools")
import fixlib as F  # noqa: E402

SP = F.SP
PID = "accent-sconces-aliexpress-travertine-cylinder-walnut-choice"
BODIES = [("24", 0.84, (1098.0, 681.0), (900, 1400)), ("25", 0.866, (1695.0, 653.0), (1400, 1950))]


def main(out_l, out_s, out_g, gain, rep=None):
    L = F.rgba(F.M0J + f"/layers/accent-sconces/{PID}.png").astype(np.float32) / 255
    S = F.rgb(F.M0J + f"/shadows/accent-sconces/{PID}.png").astype(np.float32) / 255
    G = F.rgb(F.M0J + f"/light/{PID}.png").astype(np.float32) / 255
    seg = np.load(F.SEG)
    m = np.load(F.MASKS)
    oldm = SP.dil(m["accent-sconces"], 2)                   # where the split zeroed the light
    Lh = F.lab(F.rgb(F.M0J + "/hero-HJ.png"))[..., 0]
    body = np.zeros((F.H, F.W), bool)
    Snew = np.ones_like(S)
    Gnew = G.copy()
    info = {}
    for sid, s, (ax, ay), (xa, xb) in BODIES:
        M = np.float32([[s, 0, ax - s * ax], [0, s, ay - s * ay]])
        # the travertine cylinder (grok segment) AND its walnut block: the dark run (hero L* < 11.5, at most 10 px) right of the
        # cylinder on each row (the segment stopped at the stone; the block is part of the product, 'walnut choice')
        b0 = seg[sid].copy()
        ys0 = np.nonzero(b0.any(1))[0]
        for y in ys0[3:-3]:
            xr = int(np.nonzero(b0[y])[0].max())
            for x in range(xr + 1, xr + 11):
                if Lh[y, x] < 11.5:
                    b0[y, x] = True
                else:
                    break
        b0 = cv2.morphologyEx(b0.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)).astype(bool)
        b = cv2.warpAffine(b0.astype(np.float32), M, (F.W, F.H), flags=cv2.INTER_LINEAR) > 0.5
        body |= b
        ys, xs = np.nonzero(b)
        foot = int(ys.max())
        bx0, bx1 = int(xs.min()), int(xs.max())
        # shadow: scaled about the same point, within this sconce's half
        half = np.zeros((F.H, F.W), bool)
        half[:, xa:xb] = True
        Sw = cv2.warpAffine(S, M, (F.W, F.H), flags=cv2.INTER_LINEAR, borderValue=(1, 1, 1))
        Snew[half] = Sw[half]
        # light (1): carry the cone up to the new foot: in the old footprint below the foot, each column takes its first lit value below
        zone = half & oldm
        hole = zone & (np.arange(F.H)[:, None] > foot)
        ys_h, xs_h = np.nonzero(hole)
        for x in np.unique(xs_h):
            col = ys_h[xs_h == x]
            yb = col.max() + 1
            Gnew[col, x] = G[min(yb + 1, F.H - 1), x]
        # (2) soften the rim: per sconce, blend toward heavier blurs where the pool is weak relative to its core
        Yp = Gnew[..., :].mean(-1) * half
        core = float(np.percentile(Yp[Yp > 0.02], 97)) if (Yp > 0.02).any() else 1.0
        rel = np.clip(Yp / core, 0, 1)
        b3, b6, b9 = (cv2.GaussianBlur(Gnew, (0, 0), sg) for sg in (3.0, 6.0, 9.0))
        b14 = cv2.GaussianBlur(Gnew, (0, 0), 14.0)
        t = np.clip(1 - rel / 0.75, 0, 1)[..., None]          # 0 in the core (>= 75 % of the core), 1 at the rim
        soft = Gnew * (1 - t) + (b3 * 0.1 + b6 * 0.2 + b9 * 0.3 + b14 * 0.4) * t
        ramp = np.clip((np.arange(F.H)[:, None] - (foot - 3)) / 6.0, 0, 1)   # (3) nothing above the foot
        soft = soft * ramp[..., None]
        Gnew[half] = soft[half]
        info[sid] = dict(scale=s, anchor=[ax, ay], body_bbox=[bx0, int(ys.min()), bx1 + 1, foot + 1], foot_y=foot, filled_px=int(hole.sum()))
    # (4) the gain: screen strength x gain (1 - (1 - g)^gain keeps it below white)
    Gnew = 1 - (1 - np.clip(Gnew, 0, 1)) ** gain
    # the layer
    a = np.clip(cv2.GaussianBlur(body.astype(np.float32), (0, 0), 0.6) * 1.15, 0, 1)
    a = np.where(body, 1.0, np.where(SP.dil(body, 1), a, 0.0))
    inner = cv2.erode(body.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    edge = SP.dil(body, 1) & ~inner
    src = np.rint(L[..., :3] * 255).astype(np.uint8)
    fill = cv2.inpaint(src, edge.astype(np.uint8), 2, cv2.INPAINT_TELEA).astype(np.float32) / 255
    rgb = np.where(edge[..., None], 0.5 * L[..., :3] + 0.5 * fill, L[..., :3])
    o8 = np.dstack([np.rint(np.clip(rgb, 0, 1) * 255).astype(np.uint8), np.rint(a * 255).astype(np.uint8)])
    o8[o8[..., 3] == 0] = 0
    F.save(o8, out_l)
    F.save(np.rint(np.clip(Snew, 0, 1) * 255).astype(np.uint8), out_s)
    F.save(np.rint(np.clip(Gnew, 0, 1) * 255).astype(np.uint8), out_g)
    info["gain"] = gain
    if rep:
        json.dump(info, open(rep, "w"), indent=1)
    print(json.dumps(info))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), sys.argv[5] if len(sys.argv) > 5 else None)
