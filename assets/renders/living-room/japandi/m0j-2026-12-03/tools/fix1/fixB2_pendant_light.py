#!/usr/bin/env python3
"""fixB2_pendant_light.py (F3, 0 tokens): the pendant's light layer on the wall above the window head, smoothed, and zero on the new glass.
  python3.12 -I -B fixB2_pendant_light.py <out_light>
The split took the light within 40 px of a product at sigma 3 and elsewhere at sigma 14, and zeroed it in the product's mask: round
the lantern's cord this drew a 40 px-wide lighter block on the plaster with a sharp vertical edge and a dark line where the cord is
(seen at x2.2). On the wall above the head reveal (above the measured wall/reveal edge y = 588 + 0.27 (x - 310), minus 2 px) and
within 90 px of the cord, the light is replaced by its normalised blur (sigma 14, the cord strip and the reveal excluded), feathered
over 12 px. On the glass the light is 0: the new courtyard is outside, the lantern's reflection is in the pendant layer."""
import sys

import cv2
import numpy as np

sys.path.insert(0, "/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/m0j/fix1/tools")
import fixlib as F  # noqa: E402

SP = F.SP


def main(out):
    G = F.rgb(F.M0J + "/light/ceiling-light-aliexpress-flat-oval-paper-lantern-shade-40.png").astype(np.float32)
    yy, xx = np.mgrid[0:F.H, 0:F.W].astype(np.float32)
    wall = yy < (588 + 0.27 * (xx - 310) - 2)
    cord = (np.abs(xx - 438) < 90) & (yy < 680)
    strip = (np.abs(xx - 438) <= 12) & (yy < 680)
    w = (wall & ~strip & (np.abs(xx - 438) < 160)).astype(np.float32)
    sm = SP.nblur(G / 255, w, 14.0) * 255
    zone = (wall & cord).astype(np.float32)
    f = cv2.GaussianBlur(zone, (0, 0), 6.0) * wall
    G2 = G * (1 - f[..., None]) + sm * f[..., None]
    # the same on the head reveal (between the wall line and the frame's top, 641 + 0.223 (x - 375)), within 60 px of the cord
    rev = (yy >= (588 + 0.27 * (xx - 310) + 2)) & (yy < 641 + 0.223 * (xx - 375))
    wr = (rev & ~strip & (np.abs(xx - 438) < 140)).astype(np.float32)
    smr = SP.nblur(G2 / 255, wr, 10.0) * 255
    zr = (rev & (np.abs(xx - 438) < 60)).astype(np.float32)
    fr = cv2.GaussianBlur(zr, (0, 0), 5.0) * rev
    G2 = G2 * (1 - fr[..., None]) + smr * fr[..., None]
    G2 = G2 * (1 - F.pane_mask_aa()[..., None])
    o = np.clip(np.rint(G2), 0, 255).astype(np.uint8)
    F.save(o, out)
    ch = np.abs(o.astype(int) - G.astype(int)).max(-1) > 0
    print(dict(changed_px=int(ch.sum()), wall_zone_px=int(zone.sum())))


if __name__ == "__main__":
    main(sys.argv[1])
