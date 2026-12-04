#!/usr/bin/env python3
"""fixW_window.py (design review finding 2, after one nano edit): the opened courtyard into the glass of the lit base, then into the
unlit plate. python3.12 -I -B fixW_window.py <Ew.npy (the edit registered to the crop)> <base_in> <base_out> <unlit_out> [rep]
 - only the glass panes (fixlib.pane_polys: the inner frame edges measured on the base, inset 2 px, then 1 px more) are taken from
   the edit; a 1 px feather inside them; RND2: 0 pixels change outside the panes;
 - the edit's sky came out brighter and bluer than the base's dusk (glass median L* 39 against 27, b* -26 against -17): it is
   brought to the dusk by a uniform L* x k (median 32, inside the brief's 28-45) and b* x 0.8, the contrast kept;
 - the UNLIT plate (the tour's empty-room state) gets the same glass, moved into its own window (its frame sits up to 4 px off the
   lit base's, measured by SIFT on the window region): the courtyard no longer changes between the two states."""
import json
import sys

import cv2
import numpy as np

sys.path.insert(0, "/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/m0j/fix1/tools")
import fixlib as F  # noqa: E402

SP = F.SP
CROP = (0, 504, 1296, 1233)
L_MED = 32.0


def main(ew_p, base_in, base_out, unlit_out, rep=None):
    x0, y0, x1, y1 = CROP
    Ew = np.load(ew_p)
    b = F.rgb(base_in)
    E = b.astype(np.float32).copy()
    E[y0:y1, x0:x1] = Ew
    pan = cv2.erode(F.pane_mask().astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    lab = F.lab(np.clip(E, 0, 255).astype(np.uint8))
    med0 = float(np.median(lab[..., 0][pan]))
    k = L_MED / med0
    lab2 = lab.copy()
    lab2[..., 0] = lab[..., 0] * k
    lab2[..., 2] = lab[..., 2] * 0.8
    G = np.clip(cv2.cvtColor(lab2.astype(np.float32), cv2.COLOR_Lab2RGB), 0, 1) * 255
    # the panes up to the frame's inner edges (measured, anti-aliased): the new glass replaces the old right up to the bars
    w = F.pane_mask_aa()
    pan_s = w > 0
    info_strip = int(((w > 0) & ~pan).sum())
    out = b.astype(np.float32) * (1 - w[..., None]) + G * w[..., None]
    o8 = np.clip(np.rint(out), 0, 255).astype(np.uint8)
    F.save(o8, base_out)
    ch = np.abs(o8.astype(int) - b.astype(int)).max(-1) > 0
    labn = F.lab(o8)
    info = dict(glass_px=int(pan.sum()), old_glass_strip_px=info_strip, changed_px=int(ch.sum()), changed_outside_panes_px=int((ch & ~pan_s).sum()), L_gain=round(k, 3),
                glass_L_p5_50_95=[round(float(v), 1) for v in np.percentile(labn[..., 0][pan], [5, 50, 95])],
                glass_b_median=round(float(np.median(labn[..., 2][pan])), 1))
    # the unlit plate: its window frame sits a little off the lit base's (the lit base's window is the hero's, the unlit plate's is
    # the plate's): measured on the frame edges (the mullion's right edge at 8 rows, the head and sill edges at 6 columns, sub-pixel),
    # fitted as unlit = lit + (dx, dy): dx = -4.4186 + 0.007879 y (the mullion tilts: +1.1 px at y 700, +4.4 at 1120; residual 0.24),
    # dy = 3.3937 - 0.00213 x - 0.0024 y (+2.2 at the head's left end, 0 at the sill; residual 0.25). The glass is pasted through it.
    u = F.rgb(F.M0J + "/plate-PJ-unlit.png")
    yy, xx = np.mgrid[0:F.H, 0:F.W].astype(np.float32)
    dx = -4.4186 + 0.007879 * yy
    dy = 3.3937 - 0.00213 * xx - 0.0024 * yy
    mx, my = (xx - dx).astype(np.float32), (yy - dy).astype(np.float32)
    Gu = cv2.remap(out.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    wu = cv2.remap(w.astype(np.float32), mx, my, cv2.INTER_LINEAR)
    uo = u.astype(np.float32) * (1 - wu[..., None]) + Gu * wu[..., None]
    u8 = np.clip(np.rint(uo), 0, 255).astype(np.uint8)
    F.save(u8, unlit_out)
    chu = np.abs(u8.astype(int) - u.astype(int)).max(-1) > 0
    info["unlit"] = dict(offset_fit=dict(dx="-4.4186 + 0.007879 y", dy="3.3937 - 0.00213 x - 0.0024 y", residual_px=0.25),
                         changed_px=int(chu.sum()), changed_outside_moved_panes_px=int((chu & ~(wu > 0)).sum()))
    if rep:
        json.dump(info, open(rep, "w"), indent=1)
    print(json.dumps(info))


if __name__ == "__main__":
    main(*sys.argv[1:5], *(sys.argv[5:6]))
