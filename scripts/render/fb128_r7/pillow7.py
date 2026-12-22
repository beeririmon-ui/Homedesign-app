"""pillow7.py: FB128 round 7 B1, the MB0 d-pillowcases-r cut ($0, after the one nano-banana-2 edit).

The edit redrew the folded-back sheet band under the pillows. That band belongs to the bedding wheel (published), so the
pillowcases layer may carry only the pillows: alpha is kept above a per-column bottom line (R5-3: the old layer's bottom
margin carried d-bedding sheet pixels, which read as dashes over v-bedding-4).
  pillow columns (the edit differs from the stack below just above the bolster top): bottom = the darkest row of the
    contact crease in [y_lo, y_hi], median-filtered along x, minus `lift` px;
  other columns (the gap between the pillows, the ends): bottom = the plate bolster top (`bolster_top`), so the stack below is untouched.
The shadow keeps only the darkening within `shadow_px` below the line (multiply: bedding-agnostic), plus what the cut gave above it.
Then `refit` (per_component false: the pair scaled together about its bottom centre) runs in wheel_fb128_finish.py.

usage: HD_SCRATCH=... python3 pillow7.py <cfg.json> <step> measure|trim|grab

`grab` (used): the layer is rebuilt from the edit with only the pillows: a polygon per pillow set by eye on the
full-resolution edit, snapped by GrabCut (sure fg = polygon eroded 9 px, probable = polygon, probable bg = 14 px ring),
then cut at the bottom line; edge pixels take the RGB of the nearest pillow core pixel (as wheel_fb128.cut). The headboard
around the pillows stays the stack's own: the pillows' shade on it goes to the shadow (luma ratio, darkening only, inside
`influence` px and inside the cut's support), so the refit scales no headboard grain.
"""
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

P = dict(bolster_top=884, probe=(860, 884), y_lo=899, y_hi=922, lift=1, shadow_px=14, x_range=(860, 1860), dE_col=0.5, med=31, pillow_cols=[[905, 1345], [1368, 1806]],
         polys=[[[967, 757], [1100, 748], [1280, 748], [1345, 760], [1332, 820], [1340, 905], [1200, 907], [1000, 907], [908, 912], [930, 870], [955, 820], [960, 770]],
                [[1370, 759], [1500, 750], [1640, 750], [1760, 758], [1768, 770], [1776, 845], [1807, 907], [1600, 908], [1450, 907], [1365, 905], [1385, 845], [1372, 790]]],
         influence=40, feather=1.0, line_fade=16, fade_from=0.35,
         dot_boxes=[[1682, 896, 1702, 910, 14]])


def edit_canvas(c, sid):
    st = c['steps'][sid]
    d = W.sdir(c, sid)
    x0, y0, x1, y1 = json.load(open(os.path.join(d, 'rec.json')))['crop_px']
    E = W.base_of(c, sid).copy()
    E[y0:y1, x0:x1] = cv2.imread(os.path.join(d, 'reg.png'))
    return E, W.under_of(c, sid)


def bottom_line(E, U, A):
    lE = W.lab(E)
    # pillow columns: set by eye from the full-resolution edit (the sun stripes and the pillows' own shade defeat a dE test);
    # the gap between the pillows and the ends keep the plate bolster top
    m = np.zeros(E.shape[1], bool)
    for xa, xb in P['pillow_cols']:
        m[xa:xb + 1] = True
    L = lE[..., 0]
    crease = P['y_lo'] + np.argmin(cv2.GaussianBlur(L, (0, 0), 1.2)[P['y_lo']:P['y_hi']], axis=0)
    k = P['med'] // 2
    pad = np.pad(crease.astype(float), k, mode='edge')
    crease = np.median(np.lib.stride_tricks.sliding_window_view(pad, P['med']), axis=1)
    bot = np.full(E.shape[1], float(P['bolster_top']))
    bot[m] = crease[m] - P['lift']
    return bot, m


def main():
    cfgp, sid, cmd = sys.argv[1], sys.argv[2], sys.argv[3]
    c = W.load_cfg(cfgp)
    d = W.sdir(c, sid)
    E, U = edit_canvas(c, sid)
    A = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)[..., 3]
    bot, m = bottom_line(E, U, A)
    xs = np.nonzero(m)[0]
    runs = []
    if len(xs):
        br = np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1)
        runs = [[int(r[0]), int(r[-1]), int(r[-1] - r[0] + 1)] for r in br]
    span = [int(xs.min()), int(xs.max()), int(xs.max() - xs.min() + 1)] if len(xs) else None
    if cmd == 'grab':
        return grab(c, sid)
    if cmd == 'measure':
        print(json.dumps(dict(pillow_runs=runs, span=span, bottom_px=[round(float(bot[r[0]:r[1]].mean()), 1) for r in runs])))
        return
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    S = cv2.imread(os.path.join(d, 'shadow.png'), cv2.IMREAD_UNCHANGED).astype(np.float32)
    H, Wd = L.shape[:2]
    yy = np.arange(H)[:, None].astype(float)
    keep = np.clip(bot[None, :] + 0.5 - yy, 0, 1)        # 1 above the line, 0.5 on it, 0 below: a 1 px anti-aliased edge
    a0 = L[..., 3].astype(np.float32)
    a1 = a0 * keep
    removed = int(((a0 > 0) & (a1 <= 0)).sum())
    L[..., 3] = np.clip(a1 + 0.5, 0, 255).astype(np.uint8)
    # shadow: below the line only within shadow_px under a pillow column; elsewhere below the line nothing
    Y = lambda im: (0.299 * im[..., 2] + 0.587 * im[..., 1] + 0.114 * im[..., 0]).astype(np.float32) + 1.0
    ratio = np.clip(Y(E) / Y(U), 0.35, 1.0)
    below = yy > bot[None, :]
    near = below & (yy <= bot[None, :] + P['shadow_px']) & m[None, :]
    s = np.where(near, np.minimum(S / 255.0, ratio), S / 255.0)
    s = np.where(below & ~near, 1.0, s)
    fade = np.clip(1 - (yy - bot[None, :]) / P['shadow_px'], 0, 1)
    s = np.where(near, 1 - (1 - s) * fade, s)
    s = cv2.GaussianBlur(s.astype(np.float32), (0, 0), 1.0)
    s = np.where(s > 0.985, 1.0, s)
    S2 = np.clip(s * 255 + 0.5, 0, 255).astype(np.uint8)
    # RND2: never darken outside the cut's own shadow/alpha support grown by the near band
    sup = (S < 255) | (a0 > 0) | near
    S2[~sup] = 255
    cv2.imwrite(os.path.join(d, 'layer.png'), L)
    cv2.imwrite(os.path.join(d, 'shadow.png'), S2)
    for stale in ('layer.cut.png', 'shadow.cut.png', 'finish.json'):
        if os.path.exists(os.path.join(d, stale)):
            os.remove(os.path.join(d, stale))
    ys, xs2 = np.nonzero(L[..., 3] > 127)
    rec = dict(step=sid, tool='scripts/render/fb128_r7/pillow7.py', params=P, pillow_runs=runs, span=span,
               alpha_removed_below_line_px=removed, alpha_px=int((L[..., 3] > 0).sum()), shadow_px=int((S2 < 255).sum()),
               bbox_px=[int(xs2.min()), int(ys.min()), int(xs2.max()), int(ys.max())])
    json.dump(rec, open(os.path.join(d, 'pillow7.json'), 'w'), indent=1)
    print(json.dumps(rec))


def grab(c, sid):
    d = W.sdir(c, sid)
    E, U = edit_canvas(c, sid)
    H, Wd = E.shape[:2]
    poly = np.zeros((H, Wd), np.uint8)
    for p in P['polys']:
        cv2.fillPoly(poly, [np.array(p, np.int32)], 1)
    k = lambda r: np.ones((r, r), np.uint8)
    gc = np.full((H, Wd), cv2.GC_BGD, np.uint8)
    gc[cv2.dilate(poly, k(29)) > 0] = cv2.GC_PR_BGD
    gc[poly > 0] = cv2.GC_PR_FGD
    gc[cv2.erode(poly, k(19)) > 0] = cv2.GC_FGD
    x0, y0, x1, y1 = 860, 700, 1860, 960
    sub = gc[y0:y1, x0:x1].copy()
    bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(np.ascontiguousarray(E[y0:y1, x0:x1]), sub, None, bg, fg, 6, cv2.GC_INIT_WITH_MASK)
    m = np.zeros((H, Wd), np.uint8)
    m[y0:y1, x0:x1] = ((sub == cv2.GC_FGD) | (sub == cv2.GC_PR_FGD)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, k(3))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k(7))
    m = W.fill_holes(m)
    m &= cv2.dilate(poly, k(9))                  # never more than 4 px past the polygon
    n, lbl, st, _ = cv2.connectedComponentsWithStats(m)
    m = np.isin(lbl, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 5000]).astype(np.uint8)
    A0 = (m * 255).astype(np.uint8)
    bot, cols = bottom_line(E, U, np.maximum(A0, 0))
    yy = np.arange(H)[:, None].astype(float)
    m &= (yy <= bot[None, :]).astype(np.uint8)
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), P['feather'])
    a = np.where(m > 0, np.maximum(a, 0.5), a)
    a[~cv2.dilate(m, k(3)).astype(bool)] = 0
    a = np.minimum(a, np.clip(bot[None, :] + 0.5 - yy, 0, 1))
    rgb = E.copy()
    core = (a > 0.98).astype(np.uint8)
    _, li = cv2.distanceTransformWithLabels(1 - core, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(core)
    tab = np.zeros((li.max() + 1, 3), np.uint8)
    tab[li[ys, xs]] = E[ys, xs]
    edge = (a > 0) & (a <= 0.98)
    rgb[edge] = tab[li[edge]]
    Y = lambda im: (0.299 * im[..., 2] + 0.587 * im[..., 1] + 0.114 * im[..., 0]).astype(np.float32) + 1.0
    ratio = np.clip(Y(E) / Y(U), 0.35, 1.0)
    old_S = cv2.imread(os.path.join(d, 'shadow.png'), cv2.IMREAD_UNCHANGED)
    old_A = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)[..., 3]
    support = (old_S < 255) | (old_A > 0)        # the cut's own support (inside the zone): RND2 unchanged
    ring = (cv2.dilate(m, k(2 * P['influence'] + 1)) > 0) & (a < 0.5) & support
    near = (yy > bot[None, :]) & (yy <= bot[None, :] + P['shadow_px']) & cols[None, :]
    w_line = np.where(near, 1.0, np.clip(1 - (yy - bot[None, :]) / P['line_fade'], 0, 1))   # no hard stop at the line
    ring &= w_line > 0
    # below the line (non-pillow columns) the edit shows its own sheet: carry the shade of the line row down instead
    bi = np.clip(np.round(bot).astype(int), 0, H - 1)
    line_val = ratio[bi, np.arange(Wd)]
    r2 = np.where((yy > bot[None, :]) & ~near, np.broadcast_to(line_val[None, :], (H, Wd)), ratio)
    s = np.ones((H, Wd), np.float32)
    s[ring] = r2[ring]
    # under the pillows the shade continues from around them (Telea fill, 8-bit): the layer hides it, and after the refit
    # the uncovered rim keeps the shade of the gap instead of a light outline left by the blur
    under = (m > 0) & support
    s8 = np.clip(s * 255 + 0.5, 0, 255).astype(np.uint8)
    s8 = cv2.inpaint(s8, under.astype(np.uint8), 7, cv2.INPAINT_TELEA)
    s = np.where(under, s8.astype(np.float32) / 255.0, s)
    ring = ring | under
    s = cv2.GaussianBlur(s, (0, 0), 2.0)
    s[~ring] = 1.0
    s = 1 - (1 - s) * w_line
    dist = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)
    s = 1 - (1 - s) * np.clip(1 - (dist - P['fade_from'] * P['influence']) / ((1 - P['fade_from']) * P['influence']), 0, 1)
    s = np.where(s > 0.985, 1.0, s)
    dots = 0
    for bx0, by0, bx1, by1, lmax in P['dot_boxes']:   # a black dot the edit drew in the hem crease (x2)
        sub = np.ascontiguousarray(rgb[by0:by1, bx0:bx1])
        bad = (W.lab(sub)[..., 0] < lmax).astype(np.uint8)
        bad = cv2.dilate(bad, np.ones((3, 3), np.uint8))
        dots += int(bad.sum())
        rgb[by0:by1, bx0:bx1] = cv2.inpaint(sub, bad, 3, cv2.INPAINT_TELEA)
    Lr = np.dstack([rgb, (a * 255 + 0.5).astype(np.uint8)])
    Sh = (s * 255 + 0.5).astype(np.uint8)
    Sh[~support] = 255
    cv2.imwrite(os.path.join(d, 'layer.png'), Lr)
    cv2.imwrite(os.path.join(d, 'shadow.png'), Sh)
    for stale in ('layer.cut.png', 'shadow.cut.png', 'finish.json'):
        if os.path.exists(os.path.join(d, stale)):
            os.remove(os.path.join(d, stale))
    ys, xs = np.nonzero(a > 0.5)
    runs = np.nonzero((a[840:880] > 0.5).mean(0) > 0.5)[0]
    br = np.split(runs, np.nonzero(np.diff(runs) > 1)[0] + 1)
    rec = dict(step=sid, tool='scripts/render/fb128_r7/pillow7.py grab', params=P, alpha_px=int((a > 0).sum()),
               shadow_px=int((Sh < 255).sum()), bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
               pillows_840_880=[[int(r[0]), int(r[-1]), int(len(r))] for r in br],
               bottom_px=[round(float(bot[a0:b0].mean()), 1) for a0, b0 in P['pillow_cols']], dot_px=dots)
    json.dump(rec, open(os.path.join(d, 'pillow7.json'), 'w'), indent=1)
    print(json.dumps({k2: rec[k2] for k2 in ('alpha_px', 'shadow_px', 'bbox_px', 'pillows_840_880', 'bottom_px')}))


if __name__ == '__main__':
    main()
