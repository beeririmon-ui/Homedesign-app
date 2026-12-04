#!/usr/bin/env python3
"""fixG_cushion.py (design review finding 4, 0 tokens): the dark-grey cushion of set A lifted to the brief's product rule.
  python3.12 -I -B fixG_cushion.py <out_layer> [rep]
The cushion (grok 12 in the cushions layer) read black at x1 (mean L* 19); its SKU is a dark grey (#646462), not ink. A linear-light
gain over the cushion only, rising toward the floor lamp (right): g = g0 + (g1 - g0) t, t = 0 at its left edge, 1 at its right; g1 is
raised until the lamp side's p95 is 42, then both until the mean is 30 (the review's targets). The texture keeps its ratios (a gain,
not a curve); a*, b* stay within 2 of the SKU's (#646462: a* 0, b* ~1); it stays the darkest textile (the ink carrier)."""
import json
import sys

import cv2
import numpy as np

sys.path.insert(0, "/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/m0j/fix1/tools")
import fixlib as F  # noqa: E402

SP = F.SP


def main(out_l, rep=None):
    L = F.rgba(F.M0J + "/layers/cushions/set-A.png")
    seg = np.load(F.SEG)
    ck = seg["12"] & (L[..., 3] > 0)
    ys, xs = np.nonzero(ck)
    x0, x1 = xs.min(), xs.max()
    xx = np.arange(F.W)[None, :].astype(np.float32)
    t = np.clip((xx - x0) / (x1 - x0), 0, 1) * np.ones((F.H, 1), np.float32)
    right = ck & (xx >= (x0 + x1) / 2)
    lin = SP.lin(L[..., :3].astype(np.float32) / 255)
    feather = cv2.GaussianBlur(ck.astype(np.float32), (0, 0), 1.0)
    feather = np.where(ck, 1.0, feather)

    def apply(g0, g1):
        g = (g0 + (g1 - g0) * t) * feather + (1 - feather)
        out = SP.srgb(np.clip(lin * g[..., None], 0, 1))
        return out, F.lab(np.rint(out * 255).astype(np.uint8))
    lab0 = F.lab(L[..., :3])
    g0, g1 = 1.0, 1.0
    for _ in range(80):
        out, lab = apply(g0, g1)
        if np.percentile(lab[..., 0][right], 95) >= 42:
            break
        g1 *= 1.03
    for _ in range(80):
        out, lab = apply(g0, g1)
        if lab[..., 0][ck].mean() >= 30:
            break
        g0 *= 1.03
        g1 *= 1.03
    o8 = L.copy()
    o8[..., :3] = np.where(feather[..., None] > 0, np.rint(out * 255), L[..., :3]).astype(np.uint8)
    F.save(o8, out_l)
    others = {k: round(float(lab[..., 0][seg[k] & (L[..., 3] > 127)].mean()), 1) for k in ("11", "13", "14")}
    info = dict(before=dict(mean=round(float(lab0[..., 0][ck].mean()), 1), lamp_side_p95=round(float(np.percentile(lab0[..., 0][right], 95)), 1),
                            a=round(float(lab0[..., 1][ck].mean()), 2), b=round(float(lab0[..., 2][ck].mean()), 2)),
                after=dict(mean=round(float(lab[..., 0][ck].mean()), 1), lamp_side_p95=round(float(np.percentile(lab[..., 0][right], 95)), 1),
                           a=round(float(lab[..., 1][ck].mean()), 2), b=round(float(lab[..., 2][ck].mean()), 2)),
                gain=[round(g0, 3), round(g1, 3)], other_set_A_parts_mean_L=others, px=int(ck.sum()))
    if rep:
        json.dump(info, open(rep, "w"), indent=1)
    print(json.dumps(info))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
