"""post8.py: FB128 round 8, step B ($0 code fixes). The files QA saw are copied to <step>/qa7/ first; the fixed files go to
<step>/r8/ (a new path). The published files and their scratch twins (<step>/layer.png, shadow.png) are not touched, so
repocheck4 stays valid for what is published.

r72  MB0 v-bedding-4 (R7-2): in the headboard-post box (x 1725-1895, from y 860 down to the folded-sheet top), the layer's
     RGB becomes the stack-below pixels (the plate's headboard post, continuous with the plate above y 868), alpha unchanged. The
     sheet top = d-bedding's (first row >= 880 with L* >= 57 for 3 rows), smoothed (median 21, quadratic fit), minus 1 px,
     anti-aliased (RGB only); a 4-px ramp at the left edge (under the pillow).
r71  MB0 d-pillowcases-r (R7-1): the gap shadow between the pillows (x 1300-1420, y 740-915) is rebuilt as a soft graded
     shade (an occlusion falloff from both pillow edges, deeper toward the crease, fading out above the pillow tops), blurred
     sigma 4; no cap plateau, no inner lozenge. Outside the gap box the shadow is unchanged (a 12 px cosine blend at the box
     edges). The notch at about (1384, 830), an alpha bite into the right pillow's left edge, is filled from the clean edge
     profile of the rows above and below, with the pillow's own edge colour.

usage: HD_SCRATCH=... python3 post8.py r72|r71
"""
import json
import os
import shutil
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

c = W.load_cfg(os.path.join(W.SCR, 'fb128', 'MB0', 'cfg.json'))
Lstar = lambda bgr: cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)[..., 0].astype(np.float64) * 100 / 255


def snap(sid):
    d = W.sdir(c, sid)
    q = os.path.join(d, 'qa7')
    os.makedirs(q, exist_ok=True)
    for fn in ('layer.png', 'shadow.png'):
        if not os.path.exists(os.path.join(q, fn)):
            shutil.copyfile(os.path.join(d, fn), os.path.join(q, fn))
    r = os.path.join(d, 'r8')
    os.makedirs(r, exist_ok=True)
    return d, r


def r72():
    d, r = snap('v-bedding-4')
    L4 = cv2.imread(os.path.join(d, 'layer.png'), -1)
    S4 = cv2.imread(os.path.join(d, 'shadow.png'), -1)
    Ld = cv2.imread(os.path.join(W.sdir(c, 'd-bedding'), 'layer.png'), -1)
    x0, x1, y0 = 1725, 1896, 860
    Ldl = Lstar(Ld[..., :3])
    raw = []
    for x in range(x0, x1):
        top = next((y for y in range(880, 960) if (Ldl[y:y + 3, x] >= 57).all()), 930)
        raw.append(top)
    raw = np.array(raw, np.float64)
    xs = np.arange(x0, x1, dtype=np.float64)
    med = np.array([np.median(raw[max(0, i - 10):i + 11]) for i in range(len(raw))])
    fit = np.polyval(np.polyfit(xs, med, 2), xs)       # the sheet's top edge is a smooth curve: no per-column comb
    w = np.zeros(L4.shape[:2])
    yy = np.arange(L4.shape[0], dtype=np.float64)[:, None]
    line = fit[None, :] - 1.0
    w[:, x0:x1] = np.clip(line - yy + 0.5, 0, 1) * (yy >= y0)      # 1 above the line, 0 below, 1-px anti-aliased (RGB only)
    ramp = np.clip((xs - x0 + 1) / 4.0, 0, 1)
    w[:, x0:x1] *= ramp[None, :]
    U = W.under_of(c, 'v-bedding-4')       # the stack below the bedding slot: the plate (+ the curtains row, not here)
    out = L4.copy()
    out[..., :3] = np.clip(L4[..., :3].astype(np.float64) * (1 - w[..., None]) + U.astype(np.float64) * w[..., None] + .5,
                           0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(r, 'layer.png'), out)
    cv2.imwrite(os.path.join(r, 'shadow.png'), S4)
    ch = (out != L4).any(2)
    rec = dict(step='v-bedding-4', fix='R7-2', box=[x0, y0, x1 - 1, 'sheet top'], rgb_px_changed=int(ch.sum()),
               alpha_changed=0, alpha_px=int((out[..., 3] > 0).sum()),
               sheet_top={str(int(x)): round(float(v), 1) for x, v in list(zip(xs, fit))[::15]},
               how="RGB -> the stack-below pixels (the plate) above the folded-sheet top, alpha unchanged (255 as d-bedding and "
                   "v-bedding-3 there): it reads as QA's 'alpha 0' option (the headboard post continuous with the plate above y 868) "
                   "but keeps the union alpha, so the pasted plate reference and the light rows stay as for the default (alpha 0 "
                   "itself moved the pasted SHARP to 0.848); the line = d-bedding's sheet top (first row >= 880 with L* >= 57 for 3 rows), median 21 "
                   "and a quadratic fit along x, minus 1 px, 1-px anti-aliased (RGB only); 4-px ramp at the left edge (under the pillow). "
                   "The d-bedding-pixels variant was tried and dropped: it carries d-bedding's own seam at y 868",
               qa7='v-bedding-4/qa7/ (the published -r6 file)', out='v-bedding-4/r8/')
    json.dump(rec, open(os.path.join(r, 'post8.json'), 'w'), indent=1)
    print(json.dumps(rec))


def r71():
    d, r = snap('d-pillowcases-r')
    L = cv2.imread(os.path.join(d, 'layer.png'), -1)
    S = cv2.imread(os.path.join(d, 'shadow.png'), -1).astype(np.float64)
    a = L[..., 3].astype(np.float64)
    bx0, bx1, by0, by1 = 1300, 1421, 740, 916
    # the notch: an alpha bite into the right pillow's left edge (rows 822-866, x 1372-1396). The clean edge profile of
    # rows 820 and 868 is interpolated over the rows between; alpha only grows; the colour of a grown pixel is the row's
    # first opaque pillow pixel to its right (the pillow's own edge colour)
    L2 = L.copy()
    ya, yb, xa, xb = 820, 868, 1372, 1397
    grow = 0
    for y in range(ya + 1, yb):
        t = (y - ya) / (yb - ya)
        prof = a[ya, xa:xb] * (1 - t) + a[yb, xa:xb] * t
        row = a[y, xa:xb]
        op = np.where(a[y, xa:xa + 40] >= 250)[0]
        if not len(op):
            continue
        src = L[y, xa + op[0], :3]
        for i in range(xb - xa):
            if prof[i] > row[i] + 8:
                x = xa + i
                w0 = row[i] / max(prof[i], 1)
                L2[y, x, :3] = np.clip(L[y, x, :3] * w0 + src * (1 - w0) + .5, 0, 255).astype(np.uint8)
                L2[y, x, 3] = int(prof[i] + .5)
                grow += 1
    a2 = L2[..., 3]
    core = (a2 > 128).astype(np.uint8)
    dist = cv2.distanceTransform(1 - core, cv2.DIST_L2, 5)
    yy = np.arange(S.shape[0])[:, None].astype(np.float64)
    top = np.clip((yy - 764) / 36.0, 0, 1)
    top = top * top * (3 - 2 * top)
    k = (0.44 + 0.08 * np.clip((yy - 800) / (905 - 800), 0, 1)) * top
    new = 1 - k * (0.78 + 0.22 * np.exp(-dist / 10.0))
    new = np.maximum(cv2.GaussianBlur(new, (0, 0), 4), 0.57)   # darkening <= 0.43: the pasted SHADOW rule flags >= 0.45 outside the product
    wy = np.zeros(S.shape)
    e = 12
    t = 0.5 - 0.5 * np.cos(np.linspace(0, np.pi, e))
    ramp_x = np.ones(bx1 - bx0)
    ramp_y = np.ones(by1 - by0)
    ramp_x[:e], ramp_x[-e:] = t, t[::-1]
    ramp_y[-e:] = t[::-1]
    wy[by0:by1, bx0:bx1] = ramp_y[:, None] * ramp_x[None, :]
    old = S / 255.0
    wy[a2 >= 250] = 0               # under the opaque pillows the old shadow stays (it is not drawn)
    mix = old * (1 - wy) + new * wy
    # the pasted SHADOW rule (scan_edge_bleed.shadow_check): darkening >= 0.15 further than `far` from the alpha (> 0.02), outside
    # each pillow's own hull, reads as a floating shadow; the gap centre is ~1-2 px past `far`. So the darkening eases (smoothstep)
    # from its value at far - 14 px to <= 0.13 at far - 1 px: the gap is darkest at the pillow edges and lighter in its middle,
    # graded, no plateau (the old file did this with a flat 0.86 lozenge)
    prod = (a2 > 5).astype(np.uint8)
    dprod = cv2.distanceTransform(1 - prod, cv2.DIST_L2, 5)
    far = max(12.0, 0.06 * float(np.sqrt(prod.sum())))
    t2 = np.clip((dprod - (far - 14)) / 13.0, 0, 1)
    t2 = t2 * t2 * (3 - 2 * t2)
    cap = 0.43 * (1 - t2) + 0.13 * t2
    mix = np.where(wy > 0, np.maximum(mix, 1 - cap), mix)
    S2 = np.where(wy > 0, np.clip(mix * 255 + .5, 0, 255), S).astype(np.uint8)
    cv2.imwrite(os.path.join(r, 'layer.png'), L2)
    cv2.imwrite(os.path.join(r, 'shadow.png'), S2)
    g = S2[by0:by1, bx0:bx1]
    rec = dict(step='d-pillowcases-r', fix='R7-1', gap_box=[bx0, by0, bx1 - 1, by1 - 1], notch_box=[xa, ya, xb - 1, yb],
               notch_px_grown=grow, shadow_px_changed=int((S2 != S.astype(np.uint8)).sum()),
               layer_px_changed=int((L2 != L).any(2).sum()), gap_shadow_min=round(float(g.min()) / 255, 3),
               plateau_143_px_before=int((S[by0:by1, bx0:bx1] == 143).sum()), plateau_143_px_after=int((g == 143).sum()),
               far_px=round(far, 1),
               how='graded gap shade 1 - k (0.78 + 0.22 exp(-d/10)), d = distance to the pillow alpha > 128, k smoothstep 0 at '
                   'y 764 -> 0.44 at y 800 -> 0.52 at the crease, sigma 4, floor 0.57 (darkening below the pasted SHADOW 0.45 bound), '
                   'cosine-blended (12 px) into the old shadow at the gap-box edges; the darkening eased (smoothstep) to <= 0.13 '
                   'between far - 14 and far - 1 px from the alpha (far = the SHADOW rule distance), so the gap middle is lighter, '
                   'graded; notch: the right pillow edge alpha interpolated between rows 820 and 868 (grows only), '
                   'colour from the row\'s first opaque pillow pixel',
               qa7='d-pillowcases-r/qa7/ (the published -r7 file)', out='d-pillowcases-r/r8/')
    json.dump(rec, open(os.path.join(r, 'post8.json'), 'w'), indent=1)
    print(json.dumps(rec))


if __name__ == '__main__':
    {'r72': r72, 'r71': r71}[sys.argv[1]]()
