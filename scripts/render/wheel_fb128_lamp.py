"""wheel_fb128_lamp.py: the lamp light of an FB128 lamp layer in code (room-wheel 5; the edits drew every lamp switched off).

Called by wheel_fb128_finish.py at the end of a lamp step's finish (cfg step key "lamp"):
  the shade  lit inside the layer: a warm screen (colour 1, .80, .55 x A) on the shade's pixels (the wide rows of the layer's
             opaque part, the dark trim and the legs excluded), A searched so the brightest quarter of the shade reaches L* 93
             (G1.10: L* 93-97, H 35-45, S 25-45 per pasted_test.lamp_check); its a*/b* blended (0.55 x the shade weight, the linen texture kept) to
             a* 4, b* 27.5 (a 2,700 K cream), L* texture kept
  the light  light.png beside the layer, RGB screen strength x 255 (the site's light row: screen x (1 - every alpha)):
             a sconce washes the wall up and down from its drum (an ellipse 1.25 taller than wide, 3.2 radii, as fb16 sconce_glow);
             a floor lamp glows round its shade on the wall behind (an ellipse 1.6 shade widths by 1.1 shade heights); strength from cfg (default 0.22), colour 1, .80, .55.
The plate and the room's light are not changed; the lit shade stays inside the layer's own alpha (RND2).
"""
from __future__ import annotations

import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wheel_fb128 as W  # noqa: E402

sys.path.insert(0, os.path.join(W.REPO, 'assets/renders/tools/finish'))
import finish as F  # noqa: E402
import pasted_test as PT  # noqa: E402

WARM = np.array([1.0, 0.80, 0.55])
TARGET_AB = (4.0, 27.5)   # Lab a*/b* of HSV 38 deg, S 0.32 at L* 92-95 (a 2,700 K shade)


def shade_mask(L, kind):
    a = L[..., 3] / 255.0
    core = a > 0.9
    Ls = F.Lstar(L[..., :3])
    n, lbl, st, _ = cv2.connectedComponentsWithStats(core.astype(np.uint8))
    m = np.zeros(core.shape, bool)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < 500:
            continue
        ci = lbl == i
        if kind == 'floor':          # the shade: the longest run of rows at least 0.6 x the 80th-percentile row width
            rw = ci.sum(1)
            ok = rw >= 0.6 * np.percentile(rw[rw > 0], 80)
            best, cur, start = (0, 0, 0), 0, 0
            for y, v in enumerate(ok):
                cur = cur + 1 if v else 0
                if cur == 1:
                    start = y
                if cur > best[0]:
                    best = (cur, start, y)
            rows = np.zeros_like(ok)
            rows[best[1]:best[2] + 1] = True
            m |= ci & rows[:, None]
        else:
            m |= ci
    m &= Ls > 45
    # the drum or the shade itself: an opening of 41 px drops thin cut-out bits beside it (they would light up flat)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((41, 41), np.uint8)) > 0
    return m


def light(c, sid, L, S, J):
    d = W.sdir(c, sid)
    kind = J.get('kind', 'sconce')
    Lf = L.astype(np.float64)
    sm = shade_mask(L, kind)
    w = cv2.GaussianBlur(sm.astype(np.float32), (0, 0), 1.0)[..., None] * (L[..., 3:4] / 255.0)
    col = np.array(J.get('colour', WARM.tolist()))
    best = None
    for A in np.linspace(0.05, 0.95, 37):
        lit = 255 - (255 - Lf[..., :3]) * (1 - A * col * w)
        lab = cv2.cvtColor((np.clip(lit, 0, 255) / 255).astype(np.float32), cv2.COLOR_RGB2LAB)
        ww = (w[..., 0] * J.get('tint', 0.55)).astype(np.float32)
        lab[..., 1] = lab[..., 1] * (1 - ww) + TARGET_AB[0] * ww     # the lit shade's warm cream (G1.10: H 35-45, S 25-45)
        lab[..., 2] = lab[..., 2] * (1 - ww) + TARGET_AB[1] * ww
        lit = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB).astype(np.float64) * 255
        Lt = L.copy()
        Lt[..., :3] = np.clip(lit + 0.5, 0, 255).astype(np.uint8)
        q = Lt[sm]
        Lq = F.Lstar(q[None])[0]
        top = Lq >= np.percentile(Lq, 75)
        sL = float(np.median(Lq[top]))
        best = (A, Lt, sL)
        if sL >= J.get('target_L', 93.0):
            break
    A, Lt, sL = best
    # the light row: pool (sconce) or glow (floor lamp) per shade piece
    H, Wd = L.shape[:2]
    n, lbl, st, cen = cv2.connectedComponentsWithStats(sm.astype(np.uint8))
    yy, xx = np.mgrid[0:H, 0:Wd].astype(np.float32)
    s = np.zeros((H, Wd), np.float32)
    pieces = []
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < 300:
            continue
        x, y, w_, h_ = [int(v) for v in st[i, :4]]
        cx, cy = x + w_ / 2, y + h_ / 2
        r = max(w_, h_) / 2
        if kind == 'floor':
            d2 = ((xx - cx) / (1.6 * w_)) ** 2 + ((yy - cy) / (1.1 * h_)) ** 2
        else:
            d2 = ((xx - cx) ** 2 + ((yy - cy) / 1.25) ** 2) / (3.2 * r) ** 2
        s = np.maximum(s, np.exp(-d2).astype(np.float32) * J.get('strength', 0.22))
        pieces.append(dict(centre=[round(cx, 1), round(cy, 1)], radius_px=round(r, 1)))
    s[s < 0.004] = 0
    lightimg = np.clip(s[..., None] * col[None, None, :] * 255 + 0.5, 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(d, 'light.png'), cv2.cvtColor(lightimg, cv2.COLOR_RGB2BGR))
    cv2.imwrite(os.path.join(d, 'layer.png'), cv2.cvtColor(Lt, cv2.COLOR_RGBA2BGRA))
    chk = PT.lamp_check(Lt, [lightimg], Lt[..., 3] / 255.0)
    rec = dict(kind=kind, shade_px=int(sm.sum()), screen_A=round(float(A), 3), colour=col.tolist(), shade_top_quarter_L=round(sL, 1),
               light='light.png (RGB screen x 255; publish as light/<product>.png)', strength=J.get('strength', 0.22),
               pieces=pieces, lamp_check=chk)
    print(f'  lamp {sid}: A {A:.2f}, shade L {sL:.1f}, check {chk}', flush=True)
    return rec
