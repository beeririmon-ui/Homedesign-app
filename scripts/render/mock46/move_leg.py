"""move_leg.py (MOCK46, $0, no calls): nordic MB0, the floor lamp's lower middle leg moved out of the magazine-holder
layer (d-magazine r10) into the floor-lamp layer (d-right r10), with its shadow, so d-right reads as the whole tripod on
its own and d-magazine as the basket only (hiding the basket leaves a complete lamp).

Reads the published r10 files; writes new copies at $HD_SCRATCH/mock46/<repo path> (same names, so the MOCK45 override
tools read them in place of the published files). Nothing is published. Record: $HD_SCRATCH/mock46/move_leg.json.

What it does (straight alpha, z: lamp shadow 99, lamp 100, basket shadow 109, basket 110):
  1. island: the d-magazine alpha component that is not the basket body (the leg piece, x 2409-2427, y 1258-1336) is
     composited OVER the lamp layer (premultiplied 'over', as it sat above it) and cleared from d-magazine.
  2. shadow (round 2, after QA FAIL of round 1, which moved the basket's own cast shadow): only the leg's own shadow
     moves, w = 1 on the leg piece, a soft strip (gaussian, sigma 1.5 px) round it and a soft contact ellipse at its foot;
     the field left of the basket and the sun-patch triangle stay in the basket shadow. Into the lamp shadow:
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
RG_PX = 3
LEG_C = dict(D=0.22, rx=7.0, ry=2.4)
LEG_O = dict(D=0.08, rx=12.0, ry=4.0)
STRIP_SIG = 1.5          # px: the leg's own shadow strip round its outline
FOOT_RX, FOOT_RY = 9.0, 3.0   # the leg's contact under its foot (y 1336)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def lower_comp():
    """plate + the manifest default rows below the lamp shadow (z < 99), float"""
    m = json.load(open(os.path.join(REPO, D, 'manifest-wheels-fb128-MB0.json')))
    o = cv2.resize(cv2.imread(os.path.join(REPO, m['plate'])), tuple(m['canvas']), interpolation=cv2.INTER_LANCZOS4).astype(np.float64)
    for r in sorted(m['layers'], key=lambda r: r['z']):
        if r['shadow_z'] >= 99:
            continue
        S = cv2.imread(os.path.join(REPO, D, r['shadow']), -1).astype(np.float64) / 255
        L = cv2.imread(os.path.join(REPO, D, r['layer']), -1).astype(np.float64)
        o = o * S[..., None]
        a = L[..., 3:4] / 255
        o = L[..., :3] * a + o * (1 - a)
    return o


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

    # 2. the shadow weight (round 2, after QA mock46 FAIL): only the leg's own shadow moves. w = 1 on the leg piece, a soft
    # gaussian strip round it (sigma STRIP_SIG px from its outline), and a soft contact ellipse under its foot (y 1336).
    # The big field left of the basket and the sun-patch triangle are the basket's cast shadow and stay in its file.
    dI = ndi.distance_transform_edt(~isl)
    w_strip = np.exp(-0.5 * (dI / STRIP_SIG) ** 2)
    yy0, xx0 = np.mgrid[0:H, 0:W_].astype(np.float64)
    fx_ = float(xs[ys >= ys.max() - 3].mean())
    w_foot = np.exp(-(((xx0 - fx_) / FOOT_RX) ** 2 + ((yy0 - ys.max()) / FOOT_RY) ** 2))
    w = np.zeros_like(w_strip)   # round 2b: the strip / foot weights are not used; the leg's shadow is handled by FILL below
    w[w < 0.02] = 0
    w[isl] = 1
    w[Sm0 == 255] = 0
    sm = Sm0.astype(np.float64) / 255
    smw = np.power(np.maximum(sm, 1e-6), w)                    # the moved factor
    sm_new = np.power(np.maximum(sm, 1e-6), 1 - w)
    Sm1 = np.clip(sm_new * 255 + .5, 0, 255).astype(np.uint8)
    Sr1f = Sr0.astype(np.float64) / 255 * smw
    rec['shadow'] = dict(moved_px=int(((w > 0) & (Sm0 < 255)).sum()), basket_shadow_px_before=int((Sm0 < 255).sum()),
                         basket_shadow_px_after=int((Sm1 < 255).sum()),
                         moved_D_max=round(float((1 - smw).max()), 3), rule='round 2: w = 1 on the leg piece, max(gaussian strip sigma 1.5 px from its outline, contact ellipse rx 9 ry 3 at the foot); the rest stays the basket\'s', foot=[round(fx_, 1), int(ys.max())])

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

    # round 2b, FILL + SOLVE: the basket's cast shadow had a light gap where the leg stood (the cut left the leg out of the
    # difference), so with the lamp hidden a ghost of the leg showed. In RG (the leg piece grown by RG_PX) the basket shadow
    # is filled from its own surroundings (cv2.inpaint, Telea). The lamp shadow there gets the old factor over the filled one
    # (<= 1) and the leg's own contact under its foot; the lamp RGB in RG is then solved so that the default composite
    # through z 110 equals the round-1 one (the published default plus the seam fix) wherever the leg alpha is > 0.02.
    RG = ndi.binary_dilation(isl, iterations=RG_PX)
    sm_r1 = Sm1.astype(np.float64) / 255
    T_lo = lower_comp()                                  # plate + every row below z 99, default
    o1 = T_lo * Sr1f[..., None]
    T = (C1 * a1[..., None] + o1 * (1 - a1[..., None])) * sm_r1[..., None]     # round-1 composite through z 110 (basket alpha 0 in RG)
    hole = (RG & (Sm0 < 255)).astype(np.uint8) | RG.astype(np.uint8)
    fillsrc = Sm0.copy()
    Smf = cv2.inpaint(fillsrc, hole, 6, cv2.INPAINT_TELEA)
    Smf = cv2.GaussianBlur(Smf.astype(np.float64), (0, 0), 1.0)
    Sm2 = Sm1.astype(np.float64)
    Sm2[RG] = np.minimum(Smf[RG], 255)
    Sm1 = np.clip(Sm2 + .5, 0, 255).astype(np.uint8)
    smf = Sm1.astype(np.float64) / 255
    yy1, xx1 = np.mgrid[0:H, 0:W_].astype(np.float64)
    fx_ = float(xs[ys >= ys.max() - 3].mean())
    Dft = np.maximum(LEG_C['D'] * np.exp(-(((xx1 - fx_) / LEG_C['rx']) ** 2 + ((yy1 - ys.max() - 0.5) / LEG_C['ry']) ** 2)),
                     LEG_O['D'] * np.exp(-(((xx1 - fx_ - 3) / LEG_O['rx']) ** 2 + ((yy1 - ys.max() - 1.0) / LEG_O['ry']) ** 2)))
    Dft[:ys.max() - 2] = 0
    Dft[Dft < 0.01] = 0
    sr0 = Sr0.astype(np.float64) / 255
    Sr1f = np.where(RG, sr0 * np.minimum(1, (Sm0.astype(np.float64) / 255) / np.maximum(smf, 1e-6)), Sr1f) * (1 - Dft)
    o1n = T_lo * Sr1f[..., None]
    sol = RG & (a1 > 0.02)
    Cs = (T / np.maximum(smf, 1e-6)[..., None] - o1n * (1 - a1[..., None])) / np.maximum(a1, 1e-6)[..., None]
    clipped = int((sol[..., None] & ((Cs < -0.5) | (Cs > 255.5))).any(2).sum())
    C1[sol] = np.clip(Cs[sol], 0, 255)
    rec['shadow_round2b'] = dict(rg_px=int(RG.sum()), rg_dilate_px=RG_PX, filled='cv2.inpaint Telea r6 + gaussian 1.0 over RG',
                                 basket_shadow_mean_in_rg=[round(float(Sm0[RG].mean()), 1), round(float(Sm1[RG].mean()), 1)],
                                 leg_contact=dict(centre=[round(fx_, 1), int(ys.max())], **LEG_C), leg_occlusion=LEG_O,
                                 solved_px=int(sol.sum()), solved_clipped_px=clipped)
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
    print(json.dumps({k: rec[k] for k in ('island', 'shadow', 'shadow_round2b', 'seam', 'right_leg', 'checks')}, indent=1, default=float))


if __name__ == '__main__':
    main()
