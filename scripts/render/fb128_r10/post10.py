"""post10.py: FB128 round 10, part B. Code-only fixes ($0, no calls), each waiting for re-QA, none published.

Every fix starts from <frame>/<step>/qa9/ (the files QA reviewed in round 9: for MB0 d-right and d-magazine = their r9/
files; for d-trinket-r = the step files), copied there before any change. The result goes to <frame>/<step>/r10/ (a new
scratch path); the step files, the published manifests and the qa9 copies stay untouched. Record: r10/post10.json.

ops (usage: HD_SCRATCH=... python3.12 post10.py <op> [...]):
  right   MB0 d-right: R9-1, the tripod's back leg (x 2389-2400, ending at y 1211 in the air) continued along its own
          fitted line down to the floor (y 1276; the skirting meets the floor at about 1272 there), colour cloned along the leg, with a small contact shade under the foot;
          R9-3, the shade given the MB1 form model (fb128_r9/post9.py SHADE1: hot centre, cylinder fall-off, seam, hems),
          offset in L* so its mean stays at MB0's exposure; outline on the r9 fitted edges, corners rounded, shrink only.
  mag     MB0 d-magazine: R9-2, the felt basket re-cut as the oval basket of our still: the back rim an elliptical arc
          (no square corners) with a thin felt-edge highlight, the left end a smooth line with rounded corners, the base
          the front arc of an ellipse (the bottom-left bite filled, no square bottom corner), the basket carried to the
          frame edge on the right (the 45 cm card is about 284 px wide at 6.3 px/cm, so it runs out of frame), the
          pinholes in the alpha closed; a contact shade under the base on the sunlit floor.
  trinket MB0 and MB1 d-trinket-r: ruling 6 (status/design-rulings-fb130.json): the tray recoloured toward the Sand SKU's
          option hex #D6C3A3 (Lab 79.5 / 1.7 / 18.5): a*/b* of the lit core to a* 2.0 / b* 17.5 (chroma ratio kept on
          the speckles, so the texture stays), L* to MB0 52 / MB1 62 (the frame's exposure), every alpha > 0 pixel,
          alpha and shadow unchanged.
  still   our studio still R-nordic-master-studio-still-trinket-dish-2 recoloured to the same card a*/b* (+8 L* with a
          soft shoulder, lab mode), written as a NEW file ...-v2.webp next to the original (never overwritten).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys

import cv2
import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'fb128_r9'))
import wheel_fb128 as W  # noqa: E402
import post9 as P9  # noqa: E402

import importlib.util as _ilu  # noqa: E402
_sp = _ilu.spec_from_file_location('ws_common', os.path.join(W.REPO, 'assets/renders/wheel-studio/warm-modern/tools/common.py'))
_wc = _ilu.module_from_spec(_sp)
_sp.loader.exec_module(_wc)
de00, main_colour = _wc.de00, _wc.main_colour   # the studio stills' check2 measures (by path: scripts/render/common.py shadows the name)

sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
to_lab, from_lab, row_cov, robust_line = P9.to_lab, P9.from_lab, P9.row_cov, P9.robust_line
CARD_HEX = '#D6C3A3'
CARD = cv2.cvtColor(np.float32([[[int(CARD_HEX[i:i + 2], 16) / 255 for i in (1, 3, 5)]]]), cv2.COLOR_RGB2Lab)[0, 0]


def d_of(fr, st):
    return os.path.join(W.SCR, 'fb128', fr, st)


def load(fr, st):
    q = os.path.join(d_of(fr, st), 'qa9')
    if not os.path.exists(os.path.join(q, 'layer.png')):
        raise SystemExit(f'{fr} {st}: no qa9/ copy (save it first)')
    return cv2.imread(os.path.join(q, 'layer.png'), -1), cv2.imread(os.path.join(q, 'shadow.png'), -1)


def write(fr, st, L, S, rec):
    d = d_of(fr, st)
    r = os.path.join(d, 'r10')
    os.makedirs(r, exist_ok=True)
    L0, S0 = load(fr, st)
    old = (L0[..., 3] > 0) | (S0 < 255)
    new = (L[..., 3] > 0) | (S < 255)
    rec = dict(step=st, frame=fr, src='qa9', tool='scripts/render/fb128_r10/post10.py', **rec)
    rec['region'] = dict(old_px=int(old.sum()), new_px=int(new.sum()), grown_outside_old_px=int((new & ~old).sum()),
                         alpha_px_before=int((L0[..., 3] > 0).sum()), alpha_px_after=int((L[..., 3] > 0).sum()),
                         rgb_or_alpha_px_changed=int((np.abs(L.astype(int) - L0.astype(int)).max(2) > 0).sum()),
                         shadow_px_changed=int((S != S0).sum()))
    cv2.imwrite(os.path.join(r, 'layer.png'), L)
    cv2.imwrite(os.path.join(r, 'shadow.png'), S)
    lp = os.path.join(d, 'qa9', 'light.png')
    if os.path.exists(lp):
        shutil.copy2(lp, os.path.join(r, 'light.png'))
        rec['light'] = 'unchanged (copied from qa9)'
    rec['sha256'] = {fn: sha(os.path.join(r, fn)) for fn in ('layer.png', 'shadow.png')}
    json.dump(rec, open(os.path.join(r, 'post10.json'), 'w'), indent=1, default=float)
    print(fr, st, json.dumps(rec['region']))


def add_shade(S, D_add, cap=0.43):
    """multiply shade: combine an extra darkening D_add (0-1) into the L shadow layer, capped"""
    D = 1 - S.astype(np.float32) / 255
    Dn = np.minimum(1 - (1 - D) * (1 - D_add), np.maximum(D, cap))
    return np.clip(255 * (1 - Dn) + 0.5, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ MB0 d-right
LEG = dict(fit_rows=(1100, 1196), x_win=(2380, 2404), end_from=1197, foot=1276, src_rows=(1120, 1196),
           contact=dict(rx=8.0, ry=2.6, D=0.32, sigma=1.4), occl=dict(rx=14.0, ry=4.5, D=0.12))


def op_right():
    fr, st = 'MB0', 'd-right'
    L0, S0 = load(fr, st)
    L, S = L0.copy(), S0.copy()
    a = L[..., 3].astype(np.float32) / 255
    lab = to_lab(L[..., :3])
    work = np.zeros(a.shape, bool)
    P = LEG
    X0, X1 = P['x_win']
    # R9-1: the back leg's edges, fitted on its clean rows
    rows = list(range(*P['fit_rows']))
    le, re_ = [], []
    for y in rows:
        xs = np.nonzero(a[y, X0:X1] > 0.5)[0] + X0
        le.append(xs.min() - a[y, xs.min() - 1])
        re_.append(xs.max() + a[y, xs.max() + 1])
    kl, kr = robust_line(rows, le), robust_line(rows, re_)
    hp = lab[..., 0] - cv2.GaussianBlur(lab[..., 0], (0, 0), 1.2)
    s0, s1 = P['src_rows']
    ext = 0
    for y in range(P['end_from'], P['foot'] + 1):
        xl, xr = kl[0] * y + kl[1], kr[0] * y + kr[1]
        if y >= P['foot'] - 1:                               # a slightly rounded foot (1-px inset on the last 2 rows)
            inset = 0.6 if y == P['foot'] - 1 else 1.4
            xl, xr = xl + inset, xr - inset
        cov = row_cov(xl, xr, X1 - X0, X0)
        before = a[y, X0:X1].copy()
        a[y, X0:X1] = np.maximum(a[y, X0:X1], cov)
        ys_ = s0 + (y - s0) % (s1 - s0)                      # colour from the leg's own rows, along its line
        dx = (kl[0] * y + kl[1]) - (kl[0] * ys_ + kl[1])
        for x in range(X0, X1):
            if cov[x - X0] > 0 and (y > 1203 or before[x - X0] < 0.99):
                xs_ = int(round(x - dx))
                lab[y, x] = lab[ys_, xs_] if L0[ys_, xs_, 3] > 200 else lab[ys_, int(round((kl[0] * ys_ + kl[1] + kr[0] * ys_ + kr[1]) / 2))]
                work[y, x] = True
        ext += int((a[y, X0:X1] > before).sum())
    # the foot darkens a little toward the floor (ambient occlusion on the leg, last 6 rows, up to -6 L*)
    for y in range(P['foot'] - 6, P['foot'] + 1):
        t = (y - (P['foot'] - 6)) / 6
        m = work[y] & (a[y] > 0)
        lab[y, m, 0] -= 6.0 * t
    xc = (kl[0] * P['foot'] + kl[1] + kr[0] * P['foot'] + kr[1]) / 2
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32)
    c, o = P['contact'], P['occl']
    Dc = c['D'] * np.exp(-(((xx - xc) / c['rx']) ** 2 + ((yy - P['foot'] - 0.5) / c['ry']) ** 2))
    Do = o['D'] * np.exp(-(((xx - xc - 3) / o['rx']) ** 2 + ((yy - P['foot'] - 1.0) / o['ry']) ** 2))
    Dadd = np.maximum(Dc, Do)
    Dadd[:P['foot'] - 2] = 0
    Dadd[Dadd < 0.01] = 0
    S = add_shade(S, Dadd)
    leg = dict(fit_rows=list(P['fit_rows']), left=[round(float(kl[0] * 1100 + kl[1]), 2), round(float(kl[0] * P['foot'] + kl[1]), 2)],
               right=[round(float(kr[0] * 1100 + kr[1]), 2), round(float(kr[0] * P['foot'] + kr[1]), 2)],
               rows=[P['end_from'], P['foot']], grown_px=ext, contact=dict(centre=[round(float(xc), 1), P['foot']], **c), occlusion=o,
               shade_px=int((Dadd > 0).sum()))
    # the right leg (it ended flat at y 1138 against the old square top-left corner of the basket; d-magazine r10 rounds
    # that corner): continued along its own line behind the basket's rounded corner, to y 1188 (the basket, z above,
    # covers it from x 2500), colour cloned along the leg
    rows_r = list(range(1070, 1132))
    lr, rr_ = [], []
    for y in rows_r:
        xs = np.nonzero(a[y, 2460:2530] > 0.5)[0] + 2460
        runs = np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1)
        r_ = runs[-1]
        lr.append(r_[0] - a[y, r_[0] - 1])
        rr_.append(r_[-1] + a[y, r_[-1] + 1])
    kl2, kr2 = robust_line(rows_r, lr), robust_line(rows_r, rr_)
    ylast = max(y for y in range(1100, 1160) if (a[y, 2470:2530] > 0.5).sum() >= 6)
    ext2 = 0
    for y in range(ylast - 2, 1189):
        xl, xr = kl2[0] * y + kl2[1], kr2[0] * y + kr2[1]
        cov = row_cov(xl, xr, 70, 2460)
        before = a[y, 2460:2530].copy()
        a[y, 2460:2530] = np.maximum(a[y, 2460:2530], cov)
        ys_ = 1080 + (y - 1080) % 50
        dx = (kl2[0] * y + kl2[1]) - (kl2[0] * ys_ + kl2[1])
        for x in range(2460, 2530):
            if cov[x - 2460] > before[x - 2460]:
                xs_ = int(round(x - dx))
                lab[y, x] = lab[ys_, xs_] if L0[ys_, xs_, 3] > 200 else lab[ys_, int(round((kl2[0] + kr2[0]) / 2 * ys_ + (kl2[1] + kr2[1]) / 2))]
                work[y, x] = True
        ext2 += int((a[y, 2460:2530] > before).sum())
    leg['right_leg'] = dict(fit_rows=[1070, 1131], from_row=int(ylast - 2), to_row=1188, grown_px=ext2,
                            why='d-magazine r10 rounds the basket corner the leg used to end against')
    # R9-3: the shade, MB1's form model at MB0's exposure
    SH = dict(P9.SHADE1)
    SX0, SX1 = 2270, 2530
    yt, yb = P9.shade_rows(a, SX0, SX1, 150)
    sle = {y: P9.sub_edges(a, y, SX0, SX1) for y in range(yt, yb + 1)}
    core = list(range(yt + 3, yb - 2))
    cl = robust_line(core, [sle[y][0] for y in core])
    cr = robust_line(core, [sle[y][1] for y in core])
    inner = np.zeros(a.shape, bool)
    for y in core[6:-6]:
        inner[y, int(cl[0] * y + cl[1]) + 6:int(cr[0] * y + cr[1]) - 6] = True
    cur = lab[inner].mean(0)
    hp = lab[..., 0] - cv2.GaussianBlur(lab[..., 0], (0, 0), 1.2)
    Xc = np.arange(SX0, SX1) + 0.5
    model = np.zeros(a.shape + (3,), np.float32)
    an = a.copy()
    r = SH['corner_r']
    for y in range(yt, yb + 1):
        xl, xr = cl[0] * y + cl[1], cr[0] * y + cr[1]
        dy = min(y - yt, yb - y) + 0.5
        inset = r - np.sqrt(max(r * r - (r - dy) ** 2, 0)) if dy < r else 0.0
        an[y, SX0:SX1] = np.minimum(a[y, SX0:SX1], row_cov(xl + inset, xr - inset, SX1 - SX0, SX0))
        t = (y + 0.5 - yt) / (yb + 1 - yt)
        u = (Xc - xl) / (xr - xl)
        hot = np.exp(-((t - SH['t_hot']) / SH['t_sig']) ** 2) * np.exp(-((u - 0.5) / SH['u_sig']) ** 2)
        Lv = SH['L_end'] + (SH['L_hot'] - SH['L_end']) * hot - SH['limb_L'] * (2 * u - 1) ** 2
        Lv -= SH['seam_L'] * np.exp(-(((u - SH['seam_u']) * (xr - xl)) / SH['seam_px']) ** 2)
        hem = np.clip((SH['hem_px'] - min(y - yt, yb - y)) / 2.0, 0, 1)
        model[y, SX0:SX1, 0] = Lv - SH['hem_L'] * hem
        model[y, SX0:SX1, 1] = SH['a_end'] + (SH['a_hot'] - SH['a_end']) * hot
        model[y, SX0:SX1, 2] = SH['b_end'] + (SH['b_hot'] - SH['b_end']) * hot + SH['hem_b'] * hem
    dL = float(cur[0] - model[inner][:, 0].mean())
    shade_m = np.zeros(a.shape, bool)
    shade_m[yt:yb + 1, SX0:SX1] = an[yt:yb + 1, SX0:SX1] > 0
    lab[shade_m, 0] = model[shade_m, 0] + dL + hp[shade_m]
    lab[shade_m, 1] = model[shade_m, 1]
    lab[shade_m, 2] = model[shade_m, 2]
    work |= shade_m
    a = an
    new_inner = lab[inner].mean(0)
    shade = dict(rows=[int(yt), int(yb)], left=[round(float(cl[0] * yt + cl[1]), 2), round(float(cl[0] * yb + cl[1]), 2)],
                 right=[round(float(cr[0] * yt + cr[1]), 2), round(float(cr[0] * yb + cr[1]), 2)],
                 params=SH, L_offset=round(dL, 2), mean_lab_before=[round(float(v), 2) for v in cur],
                 mean_lab_after=[round(float(v), 2) for v in new_inner], px=int(shade_m.sum()),
                 how='post9 SHADE1 (the MB1 model QA passed in round 9) on MB0, L* offset so the shade mean stays at '
                     "MB0's exposure; own grain (sigma-1.2 high-pass) kept; edges on the fitted lines, 4-px rounded corners, shrink only")
    out = L.copy()
    newc = from_lab(lab)
    out[..., :3][work] = newc[work]
    out[..., 3] = np.clip(a * 255 + 0.5, 0, 255).astype(np.uint8)
    write(fr, st, out, S, dict(op='right', leg=leg, shade=shade))


# ------------------------------------------------------------------ MB0 d-magazine
MAG = dict(xl=2500.0, xr_frame=2720, rim=dict(cx=2640.0, ax=146.0, top=1112.0, by=40.0),
           base=dict(cx=2642.0, ax=150.0, bottom=1365.5, by=30.0), corner_r=7.0, rim_hi=dict(L=7.0, px=2.2),
           contact=dict(D=0.42, px=3.0, occl_D=0.20, occl_px=9.0), left_fit_rows=(1196, 1318))


def op_mag():
    fr, st = 'MB0', 'd-magazine'
    L0, S0 = load(fr, st)
    L, S = L0.copy(), S0.copy()
    a0 = L0[..., 3].astype(np.float32) / 255
    lab = to_lab(L[..., :3])
    P = MAG
    H, Wd = a0.shape
    # the basket's own pixels (not the lamp-leg piece left of it, x < 2440)
    keep_other = np.zeros(a0.shape, bool)
    keep_other[:, :2440] = True
    # the new silhouette (signed coverage per row): left end x = xl (rounded corners), right = the frame edge,
    # top = the back rim arc, bottom = the base arc
    rim, base = P['rim'], P['base']
    xs = np.arange(Wd) + 0.5
    def rim_y(x):
        u = np.clip((x - rim['cx']) / rim['ax'], -1, 1)
        return rim['top'] + rim['by'] * (1 - np.sqrt(1 - u ** 2))
    def base_y(x):
        u = np.clip((x - base['cx']) / base['ax'], -1, 1)
        return base['bottom'] - base['by'] * (1 - np.sqrt(1 - u ** 2))
    # the left edge: a straight line fitted on the clean middle rows of the old left edge (sub-pixel)
    rows = list(range(*P['left_fit_rows']))
    le = []
    for y in rows:
        x_ = np.nonzero(a0[y, 2440:2620] > 0.5)[0] + 2440
        le.append(x_.min() - a0[y, x_.min() - 1])
    kl = robust_line(rows, le)
    xl_of = lambda y: max(kl[0] * y + kl[1], P['xl'])           # never left of 2500 (the ragged bulges go)
    # the outline at 4x supersampling (left line, back rim arc, frame edge, base arc), its convex corners rounded by
    # a morphological opening (disk, radius corner_r), area-averaged back to 1x: antialiased coverage
    SS, BX0, BX1, BY0, BY1 = 4, 2440, Wd, 1090, 1390
    hx = BX0 + (np.arange((BX1 - BX0) * SS) + 0.5) / SS
    hy = BY0 + (np.arange((BY1 - BY0) * SS) + 0.5) / SS
    HX, HY = np.meshgrid(hx, hy)
    xl_h = np.maximum(kl[0] * HY + kl[1], P['xl'])
    m_hi = (HX >= xl_h) & (HY >= rim_y(HX)) & (HY <= base_y(HX))
    rr = int(round(P['corner_r'] * SS))
    disk = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * rr + 1, 2 * rr + 1))
    pad = rr + 2
    m_p = np.pad(m_hi.astype(np.uint8), pad, mode='constant')
    m_p[:, -pad:] = m_p[:, -pad - 1:-pad]                          # the frame edge is not a corner: extend it outward
    m_hi = cv2.morphologyEx(m_p, cv2.MORPH_OPEN, disk)[pad:-pad, pad:-pad].astype(np.float32)
    cov = np.zeros(a0.shape, np.float32)
    cov[BY0:BY1, BX0:BX1] = m_hi.reshape(BY1 - BY0, SS, BX1 - BX0, SS).mean((1, 3))
    # the handle's left end sticks out of the basket wall (rows 1140-1182, x 2466-2500): kept from the old alpha
    handle = np.zeros(a0.shape, bool)
    handle[1136:1186, 2462:2512] = True
    hsel = handle & (a0 > 0.5) & (np.hypot(lab[..., 1], lab[..., 2]) > 6) & (lab[..., 0] > 45)   # wood / leather, not felt
    hsel = ndi.binary_dilation(hsel, iterations=1) & (a0 > 0) & handle & ((lab[..., 0] > 38) | (a0 > 0.9))
    an = np.where(keep_other, a0, cov)
    an = np.where(hsel, np.maximum(an, a0), an)
    # the handle tip's dark fringe (old cut residue: dark felt / wall pixels on the wood's edge): recoloured from the
    # handle's own wood next to it
    wood = handle & (a0 > 0.9) & (np.hypot(lab[..., 1], lab[..., 2]) > 6) & (lab[..., 0] > 55)
    fr_ = hsel & ~wood & (lab[..., 0] < 55)
    t_wood = P9.nblur(lab, wood, 2.0)
    lab[fr_] = t_wood[fr_]
    handle_fringe_px = int(fr_.sum())
    # stray bits: components of the basket's alpha (x >= 2440) that are not the main body, smaller than 60 px
    lb_, nl = ndi.label(an[:, 2440:] > 0)
    if nl > 1:
        szs = ndi.sum(np.ones(lb_.shape), lb_, range(1, nl + 1))
        small = np.isin(lb_, np.nonzero(szs < 60)[0] + 1)
        an[:, 2440:][small] = 0
    # felt where the alpha grows (the bite, the right strip, the pinholes, the old soft edges inside the new outline):
    # a smooth local tone (normalised blur over the clean felt; sigma 1.5 next to it, 6 further away) plus seeded felt
    # grain at the clean felt's own level (no cloned streaks)
    body_old = (a0 > 0.98) & ~keep_other
    clean = ndi.binary_erosion(body_old, iterations=2)
    tab = np.zeros(a0.shape, bool)
    tab[1170:1225, 2560:2630] = True                                # the leather tab and the handle: not a felt source
    clean &= ~tab & ~handle & ~(np.hypot(lab[..., 1], lab[..., 2]) > 14)    # not the wood / leather (the sunlit felt is warm)
    grow = (an > 0.02) & ~keep_other & ~(a0 > 0.98) & ~hsel
    t_s = P9.nblur(lab, clean, 1.5)
    t_l = P9.nblur(lab, clean, 6.0)
    w_l = cv2.GaussianBlur(clean.astype(np.float32), (0, 0), 6.0)
    t_w = P9.nblur(lab, clean, 20.0)
    t_l = np.where((w_l < 0.05)[..., None], t_w, t_l)               # no clean felt within reach: a wider tone
    dcl = ndi.distance_transform_edt(~clean)
    hpL = lab[..., 0] - cv2.GaussianBlur(lab[..., 0], (0, 0), 1.5)
    rel = (hpL / np.maximum(cv2.GaussianBlur(lab[..., 0], (0, 0), 1.5), 1))[clean]
    rel_std = float(1.4826 * np.median(np.abs(rel - np.median(rel))))
    rng = np.random.default_rng(1010)
    nz = cv2.GaussianBlur(rng.standard_normal(a0.shape).astype(np.float32), (0, 0), 0.6)
    nz *= rel_std / float(nz.std())
    wl = np.clip((dcl - 2) / 4.0, 0, 1)[..., None]
    tone = t_s * (1 - wl) + t_l * wl
    lab[grow] = tone[grow]
    lab[grow, 0] *= 1 + nz[grow]
    fill_rec = dict(grow_px=int(grow.sum()), grain_rel_std=round(rel_std, 4), seed=1010)
    # specks: felt pixels that differ from their 5x5 median by more than 9 L* (old light / dark cut residue near the old
    # bottom edge), replaced by the smooth tone plus grain; not the handle, the tab or the rim
    Lmed = ndi.median_filter(lab[..., 0], size=5)
    felt = (an > 0.5) & ~keep_other & ~hsel & ~tab & ~handle
    felt[:1150] = False
    speck = felt & (np.abs(lab[..., 0] - Lmed) > 9)
    speck = ndi.binary_dilation(speck, iterations=1) & felt
    lab[speck] = tone[speck]
    lab[speck, 0] *= 1 + nz[speck]
    fill_rec['specks_px'] = int(speck.sum())
    grow |= speck
    # the right strip to the frame edge: the same row's felt from 2702-2712, mirrored outward (keeps the shading trend)
    for x in range(2713, Wd):
        xs_ = 2712 - (x - 2712) - 2
        m = an[:, x] > 0
        lab[m, x] = lab[m, xs_]
    # the back rim: a thin felt-edge highlight along the arc (the rim's thickness catching the light), fading at the ends
    hi = np.zeros(a0.shape, np.float32)
    for x in range(int(P['xl']) + 6, Wd):
        y0 = float(rim_y(x + 0.5))
        fade = np.clip((x - P['xl'] - 6) / 30.0, 0, 1)
        for y in range(int(y0), int(y0 + P['rim_hi']['px'] + 2)):
            d = (y + 0.5) - y0
            hi[y, x] = fade * np.clip(1 - abs(d - 1.2) / P['rim_hi']['px'], 0, 1)
    lab[..., 0] += P['rim_hi']['L'] * hi * (an > 0.5)
    grain = lab[..., 0] - cv2.GaussianBlur(lab[..., 0], (0, 0), 1.2)
    # the interior just under the back rim reads a touch darker (the inner wall in shade), 10 px band, -4 L*
    inner = np.zeros(a0.shape, np.float32)
    for x in range(int(P['xl']) + 10, Wd):
        y0 = float(rim_y(x + 0.5))
        for y in range(int(y0) + 3, int(y0) + 16):
            inner[y, x] = np.clip(1 - ((y + 0.5) - (y0 + 3)) / 13.0, 0, 1) * np.clip((x - P['xl'] - 10) / 30.0, 0, 1)
    inner *= ~hsel
    lab[..., 0] -= 4.0 * inner * (an > 0.5)
    work = (np.abs(an - a0) > 0) | (hi > 0) | (inner > 0) | grow | fr_
    work[:, :2440] = False
    # contact shade under the base: a dark thin band hugging the actual bottom edge of the new outline + a soft
    # occlusion below it, fading in at the rounded left corner (capped 0.43)
    D_add = np.zeros(a0.shape, np.float32)
    c = P['contact']
    for x in range(int(P['xl']), Wd):
        col = cov[1250:1390, x]
        if col.max() < 0.5:
            continue
        last = int(np.nonzero(col > 0)[0].max())
        y0 = 1250 + last + float(col[last])                     # the sub-pixel bottom edge of this column
        fade = np.clip((x - P['xl']) / 14.0, 0, 1)
        for y in range(int(y0) - 1, min(int(y0 + c['occl_px'] * 2.5), H)):
            d = (y + 0.5) - y0
            v = c['D'] * np.exp(-max(d, 0) / c['px']) + c['occl_D'] * np.exp(-max(d, 0) / c['occl_px'])
            D_add[y, x] = max(D_add[y, x], fade * min(v, 0.43))
    D_add = cv2.GaussianBlur(D_add, (0, 0), 0.8)
    S = add_shade(S, D_add)
    out = L.copy()
    newc = from_lab(lab)
    out[..., :3][work] = newc[work]
    out[..., 3] = np.clip(an * 255 + 0.5, 0, 255).astype(np.uint8)
    pin = int(((a0 > 0) & (a0 < 0.98) & (cov > 0.999) & ~keep_other & (ndi.binary_erosion(a0 > 0, iterations=3))).sum())
    write(fr, st, out, S, dict(op='mag', params={k: v for k, v in P.items()}, fill=fill_rec,
                               left_line=[round(float(xl_of(1150)), 2), round(float(xl_of(1340)), 2)],
                               grown_px=int(((an > 0) & ~(a0 > 0)).sum()), removed_px=int(((a0 > 0) & ~(an > 0)).sum()),
                               pinholes_closed_px=pin, handle_end_kept_px=int(hsel.sum()), handle_fringe_recoloured_px=handle_fringe_px, contact_px=int((D_add > 0.01).sum()),
                               how='new silhouette: back rim = upper arc of an ellipse (cx 2640, half-width 146, top 1112, '
                                   'depth 40); base = lower arc (cx 2642, half-width 150, bottom 1365.5, depth 30); left end a '
                                   'straight fitted line, never left of x 2500, with 7-px rounded corners; right to the frame edge '
                                   '(the basket is wider than the frame by the card: 45 cm = about 284 px); the handle end kept; '
                                   'grown felt = smooth local tone (normalised blur over the clean felt) + seeded felt grain at its own level; stray components < 60 px removed; rim highlight +7 L* over about 2 px; '
                                   'inner wall under the rim -4 L*; contact band D 0.42 (3 px) + occlusion D 0.20 (9 px) under '
                                   'the base, capped 0.43'))


# ------------------------------------------------------------------ trinket recolour (ruling 6)
TRAY = dict(target_ab=(2.0, 17.5), L={'MB0': 52.0, 'MB1': 62.0})


def lit_core(lab, a):
    core = cv2.erode((a == 255).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    return core, main_colour(lab, core)


def recolour_lab(lab, sel, mc, tL, tab, shoulder=None):
    ta, tb = tab
    k = np.hypot(ta, tb) / max(np.hypot(mc[1], mc[2]), 1e-6)
    out = lab.copy()
    v = lab[sel]
    Ln = v[:, 0] + (tL - mc[0])
    if shoulder is not None:                                  # soft shoulder above `shoulder` (no burnt highlights)
        hi = Ln > shoulder
        Ln[hi] = shoulder + (100 - shoulder) * np.tanh((Ln[hi] - shoulder) / (100 - shoulder))
    out[sel, 0] = Ln
    out[sel, 1] = (v[:, 1] - mc[1]) * k + ta
    out[sel, 2] = (v[:, 2] - mc[2]) * k + tb
    return out, k


def de_report(mc, tL):
    shifted = np.array([mc[0] + (CARD[0] - tL), mc[1], mc[2]])
    ab_only = np.array([CARD[0], mc[1], mc[2]])
    lin = lambda c: np.clip(cv2.cvtColor(np.float32(c)[None, None], cv2.COLOR_Lab2RGB)[0, 0], 0, 1) ** 2.2
    k = float(lin(mc) @ [0.2126, 0.7152, 0.0722]) / float(lin(CARD) @ [0.2126, 0.7152, 0.0722])
    em = cv2.cvtColor(np.float32(np.clip((lin(CARD) * k) ** (1 / 2.2), 0, 1))[None, None], cv2.COLOR_RGB2Lab)[0, 0]
    return dict(main_lab=[round(float(v), 2) for v in mc], card_lab=[round(float(v), 2) for v in CARD],
                de00_with_frame_L_shift=round(float(de00(shifted, CARD)), 2), de00_ab_only=round(float(de00(ab_only, CARD)), 2),
                de00_raw=round(float(de00(mc, CARD)), 2), de00_exposure_matched=round(float(de00(mc, em)), 2),
                C=round(float(np.hypot(mc[1], mc[2])), 2), h=round(float(np.degrees(np.arctan2(mc[2], mc[1])) % 360), 1))


def op_trinket():
    for fr in ('MB0', 'MB1'):
        st = 'd-trinket-r'
        L0, S0 = load(fr, st)
        a = L0[..., 3]
        lab = to_lab(L0[..., :3])
        core, mc0 = lit_core(lab, a)
        sel = a > 0
        tL = TRAY['L'][fr]
        new, k = recolour_lab(lab, sel, mc0, tL, TRAY['target_ab'])
        _, mc1 = lit_core(new, a)                             # one correction step (the gamut clip moves the median a little)
        new, k2 = recolour_lab(new, sel, mc1, tL, TRAY['target_ab'])
        out = L0.copy()
        bgr = from_lab(new)
        out[..., :3][sel] = bgr[sel]
        _, mc = lit_core(to_lab(out[..., :3]), a)
        write(fr, st, out, S0, dict(op='trinket', ruling='status/design-rulings-fb130.json rulings.6_MB0_MB1_trinket_tray',
                                    target=dict(hex=CARD_HEX, a=TRAY['target_ab'][0], b=TRAY['target_ab'][1], L=tL),
                                    before=de_report(mc0, tL), after=de_report(mc, tL), chroma_ratio=round(float(k * k2), 4),
                                    px=int(sel.sum()), how='Lab: L* + (target - lit-core L*), a*/b* = (v - core) x chroma ratio '
                                    '+ target (the speckle contrast scales with the chroma), on every alpha > 0 pixel; alpha and '
                                    'shadow unchanged; lit core = check2 main_colour (30-80 L* percentile median of the 5-px '
                                    'eroded opaque core)'))


def op_still():
    from PIL import Image
    src = W.still('R-nordic-master-studio-still-trinket-dish-2')['path']
    dst = src.replace('trinket-dish-2.webp', 'trinket-dish-2-v2.webp')
    if os.path.exists(dst):
        raise SystemExit(f'{dst} exists: never overwrite')
    rgb = np.asarray(Image.open(src).convert('RGB'))
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    lab = to_lab(bgr)
    # the dish = chroma or speckle texture (the stoneware is speckled; the warm cast and contact shadows are smooth,
    # local sd about 0.3 against 3-5 on the dish), largest component, closed, holes filled
    C = np.hypot(lab[..., 1], lab[..., 2])
    hpL = lab[..., 0] - cv2.GaussianBlur(lab[..., 0], (0, 0), 1.5)
    sd = np.sqrt(cv2.GaussianBlur(hpL ** 2, (0, 0), 1.5))
    m = (((C > 20) & (sd > 0.8)) | ((sd > 1.2) & (C > 10) & (lab[..., 0] < 78))) & (lab[..., 0] < 89)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lb, stt, _ = cv2.connectedComponentsWithStats(m)
    m = lb == (1 + np.argmax(stt[1:, 4]))
    m = ndi.binary_fill_holes(cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)).astype(bool))
    me = cv2.erode(m.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    mc0 = main_colour(lab, me)
    # a soft weight: 1 inside the dish, fading to 0 over 1.5 px outside it (no hard seam on the backdrop / shadow)
    dist = ndi.distance_transform_edt(~m)
    w = np.clip(1 - dist / 1.5, 0, 1).astype(np.float32)
    sel = w > 0
    tL = float(mc0[0] + 8.0)
    new, k = recolour_lab(lab, sel, mc0, tL, TRAY['target_ab'], shoulder=88.0)
    new = lab * (1 - w[..., None]) + new * w[..., None]
    out = from_lab(new)
    mc = main_colour(to_lab(out), me)
    Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB)).save(dst, 'WEBP', lossless=True, quality=100, method=6)
    back = to_lab(cv2.cvtColor(np.asarray(Image.open(dst).convert('RGB')), cv2.COLOR_RGB2BGR))
    mcw = main_colour(back, me)
    far = dist > 120
    rec = dict(op='still', src=os.path.relpath(src, W.REPO), out=os.path.relpath(dst, W.REPO), src_sha256=sha(src),
               out_sha256=sha(dst), ruling='status/design-rulings-fb130.json rulings.6_MB0_MB1_trinket_tray',
               target=dict(hex=CARD_HEX, a=TRAY['target_ab'][0], b=TRAY['target_ab'][1], L_lift=8.0, shoulder=88.0),
               before=de_report(mc0, mc0[0]), after_webp=de_report(mcw, mcw[0]), mask_px=int(m.sum()),
               backdrop_lab_before=[round(float(v), 2) for v in np.median(lab[far], 0)],
               backdrop_lab_after=[round(float(v), 2) for v in np.median(back[far], 0)],
               backdrop_max_change=round(float(np.abs(back[far] - lab[far]).max()), 2),
               how='dish mask (see mask), weight fading over 1.5 px outside; '
                   'Lab: L* + 8 with a soft shoulder above 88, a*/b* = (v - core) x chroma ratio + target; backdrop and cast '
                   'shadow outside the 1.5-px fade unchanged (pixel-exact: lossless webp); mask = chroma or speckle texture (C* > 20 with local sd > 0.8, or sd > 1.2 with C* > 10 and L* < 78), so the smooth warm cast / contact shadows stay out; the original is not touched')
    d = os.path.join(W.SCR, 'fb128', 'r10-still')
    os.makedirs(d, exist_ok=True)
    json.dump(rec, open(os.path.join(d, 'post10-still.json'), 'w'), indent=1, default=float)
    print(json.dumps(rec, default=float)[:900])


OPS = dict(right=op_right, mag=op_mag, trinket=op_trinket, still=op_still)

if __name__ == '__main__':
    for o in sys.argv[1:]:
        OPS[o]()
