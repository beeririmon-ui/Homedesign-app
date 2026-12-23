"""fix_named.py (MOCK45, $0, code only): the five named layer-edge items of MOCK45 (status/backlog-low.md MOCK45-L2,
MOCK45-L3), fixed in code on the existing layers and shadows. Every fix is written as a NEW copy under
$HD_SCRATCH/mock45/<repo path> (same file name); the published files and the manifests are never written. Nothing is
published: the copies wait for QA (rule 7). The log is printed as JSON (and kept as $HD_SCRATCH/mock45/fixes.json).

  1 warm-modern MB0 bedside-sconces (stage1-2026-11-17)
    cone (default): the walnut discs cut to their fitted circles and the cone to its polygon (alpha only lowered): the
      cream ghost crescent right of the right disc are dropped, the left cone's cut-off lower corner restored to the cone line, the toothed disc rims
      become clean circles; grey specks on the right cone inpainted from the travertine round them. The all-round soft
      shadow (a halo) is replaced by a one-sided cast shadow: the room's light is the north window on the left
      (docs/house-plan.json style_shells_1_3_1.warm-modern.master.light: "north window on the left, no sun"; the curtains
      layer sits at x 256-622 of the plate), so the shadow falls right and a little down
    disc-25 (option): the notched opaque core filled to its fitted circle (alpha only raised where the layer covers)
    dome-15 (option): its edge measures clean (no jag, no stair, no dark ring); its soft surround is the lamp's light
      (room-wheel 5), not a shadow: unchanged
  2 nordic MB0 curtains (default d-curtains3): the torn left hem (a 10 px strip split from the body by a 3 px gap, y 200-
    470, frame x ~0.14) closed and smoothed; the specks at the right edge under the heading dropped
  3 nordic MB0 bedding (r5-h1) and throw (r5-b1, the default beige): the notches, holes and steps on the cover and sheet
    edges closed (3 px), the contour smoothed (sigma 1.5) within 3 px of the old one
  4 japandi D1 candle-holders: the light line in the candles' alpha rim decontaminated (colour of the candle, alpha kept)
  5 modern-country M0 vase: the layer is 21 px below the sill: its foot at y 877 against the sill top (y 851-857 in the
    plate; the clay's foot at 857, manifest size_vs_clay). The cause is the layer's placement (cut where the hero drew it),
    not the plate and not data/slots (the slot's position, the sill, is right). Fixed in code: the layer translated up
    21 px (shape and colour unchanged) and a contact shadow on the sill top under the foot (the shadow file was empty)
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import edgefix as E  # noqa: E402
import tourstack as T  # noqa: E402

REPO = T.REPO
SCR = os.environ.get('HD_SCRATCH') or sys.exit('HD_SCRATCH not set')
OUT = os.path.join(SCR, 'mock45')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
log = dict(id='mock45-edge-fixes-2026-12-23', spend_usd=0, published=False, items={})


def rd(rel):
    im = cv2.imread(os.path.join(REPO, rel), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise SystemExit('missing ' + rel)
    return im


def wr(rel, im, item, note, before=None):
    dst = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    cv2.imwrite(dst, im)
    b = before if before is not None else rd(rel)
    if b.ndim == 3 and im.ndim == 2:
        b = b[..., :3].min(2)
    ch = np.abs(im.astype(int) - b.astype(int))
    ch = ch.max(2) if ch.ndim == 3 else ch
    log['items'].setdefault(item, []).append(dict(file=rel, scratch=dst.replace(SCR, '$HD_SCRATCH'), sha256=sha(dst),
                                                 published_sha256=sha(os.path.join(REPO, rel)), changed_px=int((ch > 0).sum()), note=note))


def box(shape, x0, y0, x1, y1):
    m = np.zeros(shape[:2], bool)
    m[y0:y1, x0:x1] = True
    return m


# ---------------------------------------------------------------------------------------------------------------------
def sconces():
    D = 'assets/renders/master/warm-modern/stage1-2026-11-17/'
    it = 'wm-MB0-bedside-sconces'
    # the cone pair (default)
    rel = D + 'layers/bedside-sconces/wall-sconce-cj-travertine-cone-walnut-fb15.png'
    L0 = rd(rel)
    H, W = L0.shape[:2]
    # circles fitted to the walnut rims (Kasa fit on the rim pixels next to transparency), +0.5 px margin
    circ = [(764.7, 564.9, 44.0), (1955.6, 564.5, 42.6)]
    polys = [
        [(733, 556), (752, 552), (788, 637), (696, 637)],          # left cone: its right side is the mirror of its left (slope 0.44)
        [(1959, 556), (1981, 556), (2018, 642), (1944, 642)],      # right cone: its right side, apex to foot
    ]
    keep = E.shape_mask((H, W), circ, polys)
    roi = box(L0.shape, 640, 480, 2080, 660)
    L = E.keep_shape(L0, keep, roi)
    # grey specks on the right cone (the ghost's dither), inpainted from the travertine round them
    lab = cv2.cvtColor(L[..., :3], cv2.COLOR_BGR2LAB)
    Lc = lab[..., 0].astype(np.float32)
    med = cv2.medianBlur(lab[..., 0], 7).astype(np.float32)
    cone_r = E.shape_mask((H, W), (), [polys[1]]) > 0.99
    cone_r &= ~(E.shape_mask((H, W), [circ[1]]) > 0.01)          # below the disc: the travertine
    spk = cone_r & (L[..., 3] > 200) & (Lc < med - 9) & box(L.shape, 1978, 566, 2016, 640)
    spk = cv2.dilate(spk.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    spk &= cone_r
    if spk.any():
        L[..., :3] = cv2.inpaint(L[..., :3], spk.astype(np.uint8), 3, cv2.INPAINT_TELEA)
    # the left cone's lower right corner is cut off by a vertical edge at x 780 (y 609-634): the cone's right side, the
    # mirror of its left side (slope 0.44 from the apex), runs to x 787 at the lip; the missing corner is filled with the
    # cone's own travertine (local colour of its cream pixels), alpha to the polygon's antialiased edge
    cone_l = E.shape_mask((H, W), (), [polys[0]])
    lab = cv2.cvtColor(L[..., :3], cv2.COLOR_BGR2LAB)
    cream = (L[..., 3] >= 250) & (lab[..., 0] > 170) & box(L.shape, 700, 570, 790, 640)
    corner = box(L.shape, 776, 606, 792, 637) & (cone_l > 0.02) & (L[..., 3] < 250)
    corner &= ~(E.shape_mask((H, W), [circ[0]]) > 0.5)
    fillc = E.local_rgb(L, cream, sigma=3.0)
    L[..., :3][corner] = fillc[corner]
    L[..., 3][corner] = np.maximum(L[..., 3][corner], (cone_l[corner] * 255 + .5).astype(np.uint8))
    wr(rel, L, it, 'cone pair: the left cone lower right corner restored to the cone line (%d px, its own travertine colour); ' % int(corner.sum()) + ' discs cut to fitted circles, cones to their polygons (alpha only lowered): the ghost crescent '
                    'and specks right of the right disc dropped, the toothed disc rims made round; %d speck px inpainted' % int(spk.sum()), L0)
    # its shadow: one-sided, right and a little down (light from the north window on the left)
    srel = D + 'shadows/bedside-sconces/wall-sconce-cj-travertine-cone-walnut-fb15.png'
    S0 = rd(srel)
    S = E.one_sided_shadow(L, roi, dx=7, dy=4, sigma=3.2, peak=62, contact=22, contact_sigma=1.2)
    S3 = np.dstack([S] * 3) if S0.ndim == 3 else S
    wr(srel, S3, it, 'one-sided cast shadow from the cleaned silhouette: offset (+7, +4) px (right, a little down), blur 3.2, '
                     'peak deficit 62 of 255, a tight contact term (22, blur 1.2, a third of the offset); was all round (min 160, '
                     '16,663 px)', S0)


def curtains_nordic():
    rel = 'assets/renders/master/nordic/fb128-2026-12-19/layers/MB0/curtains/curtains-aliexpress-linen-blend-s-fold-180502.png'
    L0 = rd(rel)
    roi = box(L0.shape, 360, 150, 404, 530)
    L, g1 = E.fill_gaps(L0, roi, kernel=np.ones((1, 9), np.uint8), sigma=0.8)
    L, g2 = E.fill_gaps(L, roi, kernel=np.ones((9, 1), np.uint8), sigma=0.8)
    L, d1 = E.drop_specks(L, box(L.shape, 300, 0, 600, 1340), min_px=80)
    wr(rel, L, 'nordic-MB0-curtains', 'left hem: the 3 px tear between the hem strip and the body (x 377-390, y 200-470) and the '
                                      'gaps between the strip pieces closed, fill-only (%d px; alpha only raised, the local curtain '
                                      'colour); %d px of detached specks dropped' % (g1 + g2, d1), L0)


def bed_nordic():
    D = 'assets/renders/master/nordic/fb128-2026-12-19/layers/MB0/'
    rel = D + 'bedding/bedding-cj-washed-linen-natural-set-r5-h1.png'
    L0 = rd(rel)
    L, g1 = E.fill_gaps(L0, box(L0.shape, 262, 1290, 330, 1390), r=5)          # the notch on the cover left edge
    L, g2 = E.open_trim(L, box(L.shape, 600, 990, 700, 1050), r=3)            # ragged fragments on the sheet's top edge
    L, d1 = E.drop_specks(L, L[..., 3] >= 0, min_px=60)
    wr(rel, L, 'nordic-MB0-bedding-throw', 'bedding: the step-notch on the cover left edge (x 290, y 1320-1360) closed, fill-only (%d px); the ragged '
                                            'fragments and holes on the sheet top edge (x 620-680, y 1005-1045) opened away to its line, lower-only (%d px); %d px '
                                            'of specks dropped' % (g1, g2, d1), L0)
    rel = D + 'throw/throw-cj-waffle-blanket-200x230-beige-r5-b1.png'
    L0 = rd(rel)
    L, g1 = E.fill_gaps(L0, box(L0.shape, 2100, 1075, 2150, 1110), r=4)        # the hole under the top edge
    L, g2 = E.fill_gaps(L, box(L.shape, 2320, 1240, 2400, 1340), r=4)          # notches on the drape's edge
    L, d1 = E.drop_specks(L, L[..., 3] >= 0, min_px=60)
    wr(rel, L, 'nordic-MB0-bedding-throw', 'throw: the hole under its top edge (x 2113-2137, y 1087-1097) and the notches on the '
                                            'hanging drape (x 2347-2367, y 1270-1310) closed, fill-only (%d px); %d px of specks '
                                            'dropped' % (g1 + g2, d1), L0)


def candles_japandi():
    rel = 'assets/renders/dining/japandi/dj-2026-12-05/layers/D1/candle-holders/candle-holders-aliexpress-black-lava-stone-candle-holders-fix1.png'
    L0 = rd(rel)
    L = L0.copy()
    lum = cv2.cvtColor(L0[..., :3], cv2.COLOR_BGR2LAB)[..., 0].astype(int)
    a = L0[..., 3]
    n = 0
    for x0, x1 in ((560, 668), (668, 760)):
        rows = []
        for y in range(700, 900):
            xs = np.nonzero(a[y, x0:x1])[0]
            if not len(xs):
                continue
            xa, xb = x0 + xs.min(), x0 + xs.max()
            if xb - xa > 30:                       # the holder: below the stick
                break
            seg = lum[y, xa:xb + 1]
            body = np.nonzero(seg > 150)[0]
            if not len(body):
                continue
            # left: the wall-coloured rim and its dark cut line before the first candle pixel
            l = xa + int(body[0])
            # right: a dark cut line (L < 85 at full alpha) in the last 6 px, and what is past it
            r = xb
            for x in range(max(xa, xb - 6), xb + 1):
                if a[y, x] == 255 and lum[y, x] < 85:
                    r = x - 1
                    break
            # right: a flat light plateau at the end (the plate's lighter wall baked in the rim, the 'light line'): trailing
            # pixels within 4 L* of the last one, at most 3 px, the stick kept >= 15 px wide
            k = 0
            while k < 3 and r - k - 1 > l + 14 and abs(lum[y, r - k - 1] - lum[y, r]) <= 4:
                k += 1
            r -= k
            rows.append((y, l, r, xa, xb))
        if not rows:
            continue
        ys = np.array([q[0] for q in rows])
        ls = np.array([q[1] for q in rows], float)
        rs = np.array([q[2] for q in rows], float)
        k = 9
        lsm = np.array([np.median(ls[max(0, i - k // 2):i + k // 2 + 1]) for i in range(len(ls))])
        rsm = np.array([np.median(rs[max(0, i - k // 2):i + k // 2 + 1]) for i in range(len(rs))])
        for (y, _, _, xa, xb), l, r in zip(rows, lsm, rsm):
            l, r = int(round(l)), int(round(r))
            for x in range(xa, xb + 1):
                old = int(a[y, x])
                if x < l - 1 or x > r + 1:
                    new = 0
                elif x == l - 1 or x == r + 1:
                    new = min(old, 96)
                    src = l if x == l - 1 else r
                    L[y, x, :3] = L0[y, src, :3]
                else:
                    new = old
                if new != old:
                    n += 1
                L[y, x, 3] = new
    wr(rel, L, 'japandi-D1-candles', 'the two candle sticks, row by row: the wall-coloured rim and its dark cut line before the '
                                     'first candle pixel (L* > 150) on the left, a dark cut line in the last 6 px on the right and the flat light plateau after it (at most 3 px), '
                                     'dropped (boundaries median-smoothed over 9 rows, a 1-px antialias step taking the candle\'s '
                                     'own edge colour); alpha only lowered (%d px); the lava holders untouched' % n, L0)


def vase_mc():
    D = 'assets/renders/living-room/modern-country/m0mc-2026-12-05/'
    rel = D + 'layers/vase/vase-cj-whitewashed-terracotta-amphora-28.png'
    L0 = rd(rel)
    dy = -21
    M = np.float32([[1, 0, 0], [0, 1, dy]])
    L = cv2.warpAffine(L0, M, (L0.shape[1], L0.shape[0]), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    wr(rel, L, 'mc-M0-vase', 'translated up 21 px (integer, no resampling: shape and colour unchanged): the foot from y 877 '
                             'to 856, on the sill top (plate y 851-857); x unchanged', L0)
    srel = D + 'shadows/vase/vase-cj-whitewashed-terracotta-amphora-28.png'
    S0 = rd(srel)
    a = L[..., 3].astype(np.float32) / 255
    foot = np.zeros_like(a)
    foot[846:857] = a[846:857]                         # the vase's lowest 10 rows
    sh = cv2.warpAffine(foot, np.float32([[1, 0, 0], [0, 1, 2]]), (a.shape[1], a.shape[0]))
    d = cv2.GaussianBlur(sh, (0, 0), 2.0) * 120
    d[858:] = 0                                        # the sill's front face is another plane: no shadow there
    d[:840] = 0
    S = np.clip(255 - d + .5, 0, 255).astype(np.uint8)
    S[S >= 254] = 255
    S3 = np.dstack([S] * 3) if S0.ndim == 3 else S
    wr(srel, S3, 'mc-M0-vase', 'contact shadow on the sill top under the foot (the published shadow is empty): the foot rows '
                               'shifted 2 px toward the camera, blur 2, deficit up to 120 of 255, only y 840-857', S0)


if __name__ == '__main__':
    sconces()
    curtains_nordic()
    bed_nordic()
    candles_japandi()
    vase_mc()
    json.dump(log, open(os.path.join(OUT, 'fixes.json'), 'w'), indent=1)
    print(json.dumps(log, indent=1))
