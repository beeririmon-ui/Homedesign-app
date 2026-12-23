"""move_leg.py (MOCK46, $0, no calls): nordic MB0, the floor lamp's lower middle leg moved out of the magazine-holder
layer (d-magazine r10) into the floor-lamp layer (d-right r10), with its shadow, so d-right reads as the whole tripod on
its own and d-magazine as the basket only (hiding the basket leaves a complete lamp).

Reads the published r10 files; writes new copies at $HD_SCRATCH/mock46/<repo path> (same names, so the MOCK45 override
tools read them in place of the published files). Nothing is published. Record: $HD_SCRATCH/mock46/move_leg.json.

What it does (straight alpha, z: lamp shadow 99, lamp 100, basket shadow 109, basket 110):
  1. island: the d-magazine alpha component that is not the basket body (the leg piece, x 2409-2427, y 1258-1336) is
     composited OVER the lamp layer (premultiplied 'over', as it sat above it) and cleared from d-magazine.
  2. shadow: the part of the d-magazine shadow that is not the basket's own (weight w = 1 farther than 14 px from the
     basket body and left of x ~2500, ramping to 0 at 4 px / x 2505; w = 1 on the leg piece) moves into the lamp shadow:
     S_lamp' = S_lamp * Sm^w, S_mag' = Sm^(1-w). The lamp pixels that sat under that shadow get the same factor baked into
     their RGB, so the default composite is unchanged up to uint8 rounding (the shadow used to multiply over them).
  3. seam: the two halves of the leg met in a semi-transparent band (rows 1257-1261, alpha down to ~190); the band's alpha
     is raised to the leg's own row profile (row 1256 / 1263 cover) so it reads as one piece. Shape unchanged.
  4. right leg: it stopped at y 1188 behind the basket (round 10 grew it to there); continued on its own fitted line to a
     foot on the floor at y FOOT_R, colour cloned along the leg, foot rounded and darkened, contact + occlusion shade in
     the lamp shadow. Every grown pixel and the shade lie under basket alpha 255, so the default composite is unchanged.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

import cv2
import numpy as np
from scipy import ndimage as ndi

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(REPO, 'scripts/render/fb128_r9'))
import post9 as P9  # noqa: E402

SCR = os.environ['HD_SCRATCH']
OUT = os.path.join(SCR, 'mock46')
D = 'assets/renders/master/nordic/fb128-2026-12-19'
F = dict(lamp_L=f'{D}/layers/MB0/floor-lamp/floor-lamp-aliexpress-wabi-sabi-japan-floor-217361-r10.png',
         lamp_S=f'{D}/shadows/MB0/floor-lamp/floor-lamp-aliexpress-wabi-sabi-japan-floor-217361-r10.png',
         mag_L=f'{D}/layers/MB0/magazine-holder/magazine-holder-cj-felt-log-basket-r10.png',
         mag_S=f'{D}/shadows/MB0/magazine-holder/magazine-holder-cj-felt-log-basket-r10.png')
FOOT_R = 1305
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ss = lambda x, a, b: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))


def main():
    rd = lambda k: cv2.imread(os.path.join(REPO, F[k]), -1)
    Lr0, Sr0, Lm0, Sm0 = rd('lamp_L'), rd('lamp_S'), rd('mag_L'), rd('mag_S')
    H, W_ = Sr0.shape
    ar = Lr0[..., 3].astype(np.float64) / 255
    am = Lm0[..., 3].astype(np.float64) / 255
    Cr = Lr0[..., :3].astype(np.float64)
    Cm = Lm0[..., :3].astype(np.float64)
    rec = dict(tool='scripts/render/mock46/move_leg.py', src={k: dict(path=v, sha256=sha(os.path.join(REPO, v))) for k, v in F.items()})

    # 1. the island
    n, lab, st, _ = cv2.connectedComponentsWithStats((Lm0[..., 3] > 0).astype(np.uint8), 8)
    body = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    isl = (lab > 0) & (lab != body)
    ai = np.where(isl, am, 0.0)
    ys, xs = np.nonzero(isl)
    rec['island'] = dict(components=int(n - 2), px=int(isl.sum()), bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())])
    bodym = lab == body

    # 2. the shadow weight
    dB = ndi.distance_transform_edt(~bodym)
    xx = np.arange(W_)[None, :].astype(np.float64) * np.ones((H, 1))
    w = ss(dB, 4, 14) * ss(2505 - xx, 0, 20)
    w = np.maximum(w, ndi.binary_dilation(isl, iterations=2).astype(np.float64))
    w[Sm0 == 255] = 0
    sm = Sm0.astype(np.float64) / 255
    smw = np.power(np.maximum(sm, 1e-6), w)                    # the moved factor
    sm_new = np.power(np.maximum(sm, 1e-6), 1 - w)
    Sm1 = np.clip(sm_new * 255 + .5, 0, 255).astype(np.uint8)
    Sr1f = Sr0.astype(np.float64) / 255 * smw
    rec['shadow'] = dict(moved_px=int(((w > 0) & (Sm0 < 255)).sum()), basket_shadow_px_before=int((Sm0 < 255).sum()),
                         basket_shadow_px_after=int((Sm1 < 255).sum()),
                         moved_D_max=round(float((1 - smw).max()), 3), rule='w = smoothstep(dist to basket body, 4, 14) x smoothstep(2505 - x, 0, 20); 1 on the leg piece')

    # lamp: bake the moved factor into the lamp pixels it used to multiply, then the island over it
    Cr_b = Cr * smw[..., None]
    a1 = ai + ar * (1 - ai)
    prem = Cm * ai[..., None] + Cr_b * (ar * (1 - ai))[..., None]
    C1 = np.where(a1[..., None] > 0, prem / np.maximum(a1, 1e-9)[..., None], Cr)

    # 3. the seam (rows 1255-1263, x 2408-2430): alpha up to the leg's cover profile from the rows either side
    X0, X1, Y0, Y1 = 2406, 2432, 1255, 1263
    prof = np.maximum(a1[Y0 - 1, X0:X1], a1[Y1 + 1, X0:X1])     # rows 1254 and 1264: the clean leg either side
    seam_px = 0
    for y in range(Y0, Y1 + 1):
        t = (y - (Y0 - 1)) / (Y1 + 1 - (Y0 - 1))
        tgt = (1 - t) * a1[Y0 - 1, X0:X1] + t * a1[Y1 + 1, X0:X1]
        tgt = np.maximum(tgt, 0) * (prof > 0)
        up = tgt > a1[y, X0:X1] + 1e-9
        if up.any():
            # colour of the raised part: the leg's own colour, blended between the clean rows either side, in the same column
            cfill = (1 - t) * C1[Y0 - 1, X0:X1] + t * C1[Y1 + 1, X0:X1]
            old = a1[y, X0:X1].copy()
            newa = np.where(up, tgt, old)
            # premultiplied: keep what was there, add the missing cover in the leg colour
            C1[y, X0:X1] = np.where(up[:, None], (C1[y, X0:X1] * old[:, None] + cfill * (newa - old)[:, None]) / np.maximum(newa, 1e-9)[:, None], C1[y, X0:X1])
            a1[y, X0:X1] = newa
            seam_px += int(up.sum())
    rec['seam'] = dict(rows=[Y0, Y1], px_raised=seam_px)

    # 4. the right leg, from y 1189 to the foot, on its own fitted line (rows 1070-1131 as round 10 fitted)
    rows_r = list(range(1070, 1132))
    lr, rr_ = [], []
    for y in rows_r:
        xs_ = np.nonzero(a1[y, 2460:2530] > 0.5)[0] + 2460
        runs = np.split(xs_, np.nonzero(np.diff(xs_) > 1)[0] + 1)
        r_ = runs[-1]
        lr.append(r_[0] - a1[y, r_[0] - 1])
        rr_.append(r_[-1] + a1[y, r_[-1] + 1])
    kl, kr = P9.robust_line(rows_r, lr), P9.robust_line(rows_r, rr_)
    labc = P9.to_lab(np.clip(C1 + .5, 0, 255).astype(np.uint8))
    grown = np.zeros((H, W_), bool)
    XA, XB = 2480, 2580
    for y in range(1189, FOOT_R + 1):
        xl, xr = kl[0] * y + kl[1], kr[0] * y + kr[1]
        if y >= FOOT_R - 1:
            inset = 0.6 if y == FOOT_R - 1 else 1.4
            xl, xr = xl + inset, xr - inset
        cov = P9.row_cov(xl, xr, XB - XA, XA)
        before = a1[y, XA:XB].copy()
        ys_ = 1080 + (y - 1080) % 50
        dx = (kl[0] * y + kl[1]) - (kl[0] * ys_ + kl[1])
        for x in range(XA, XB):
            if cov[x - XA] > before[x - XA]:
                xs2 = int(round(x - dx))
                src = labc[ys_, xs2] if Lr0[ys_, xs2, 3] > 200 else labc[ys_, int(round((kl[0] + kr[0]) / 2 * ys_ + (kl[1] + kr[1]) / 2))]
                labc[y, x] = src
                grown[y, x] = True
        a1[y, XA:XB] = np.maximum(before, cov)
    for y in range(FOOT_R - 6, FOOT_R + 1):
        m = grown[y]
        labc[y, m, 0] -= 6.0 * (y - (FOOT_R - 6)) / 6
    rgb_g = P9.from_lab(labc).astype(np.float64)
    C1[grown] = rgb_g[grown]
    xc = (kl[0] * FOOT_R + kl[1] + kr[0] * FOOT_R + kr[1]) / 2
    yy, xg = np.mgrid[0:H, 0:W_].astype(np.float64)
    Dc = 0.32 * np.exp(-(((xg - xc) / 8.0) ** 2 + ((yy - FOOT_R - 0.5) / 2.6) ** 2))
    Do = 0.12 * np.exp(-(((xg - xc - 3) / 14.0) ** 2 + ((yy - FOOT_R - 1.0) / 4.5) ** 2))
    Dadd = np.maximum(Dc, Do)
    Dadd[:FOOT_R - 2] = 0
    Dadd[Dadd < 0.01] = 0
    Sr1f = Sr1f * (1 - Dadd)
    hidden = grown | (Dadd > 0)
    rec['right_leg'] = dict(fit_rows=[1070, 1131], rows=[1189, FOOT_R], grown_px=int(grown.sum()),
                            line_x_at_foot=[round(float(kl[0] * FOOT_R + kl[1]), 1), round(float(kr[0] * FOOT_R + kr[1]), 1)],
                            contact=dict(centre=[round(float(xc), 1), FOOT_R], rx=8.0, ry=2.6, D=0.32), occlusion=dict(rx=14.0, ry=4.5, D=0.12),
                            under_basket_alpha255=bool((Lm0[..., 3][hidden] == 255).all()),
                            note='foot y chosen between the back leg foot (1276, at the wall) and the middle leg foot (1336); behind the basket, so only seen with the basket hidden')

    L1 = np.zeros_like(Lr0)
    L1[..., :3] = np.clip(C1 + .5, 0, 255).astype(np.uint8)
    L1[..., 3] = np.clip(a1 * 255 + .5, 0, 255).astype(np.uint8)
    L1[L1[..., 3] == 0, :3] = Lr0[L1[..., 3] == 0, :3]
    Sr1 = np.clip(Sr1f * 255 + .5, 0, 255).astype(np.uint8)
    Lm1 = Lm0.copy()
    Lm1[isl] = 0

    for k, im in (('lamp_L', L1), ('lamp_S', Sr1), ('mag_L', Lm1), ('mag_S', Sm1)):
        p = os.path.join(OUT, F[k])
        os.makedirs(os.path.dirname(p), exist_ok=True)
        cv2.imwrite(p, im)
        rec.setdefault('out', {})[k] = dict(path=p, sha256=sha(p))
    nm = cv2.connectedComponents((Lm1[..., 3] > 0).astype(np.uint8), connectivity=8)[0] - 1
    rec['checks'] = dict(mag_components_after=int(nm), mag_alpha_px=[int((Lm0[..., 3] > 0).sum()), int((Lm1[..., 3] > 0).sum())],
                         lamp_alpha_px=[int((Lr0[..., 3] > 0).sum()), int((L1[..., 3] > 0).sum())])
    json.dump(rec, open(os.path.join(OUT, 'move_leg.json'), 'w'), indent=1, default=float)
    print(json.dumps({k: rec[k] for k in ('island', 'shadow', 'seam', 'right_leg', 'checks')}, indent=1, default=float))


if __name__ == '__main__':
    main()
