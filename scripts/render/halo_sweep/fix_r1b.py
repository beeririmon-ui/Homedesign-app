"""fix_r1b.py: FB-R1 part B, the last $0 fixes of status/qa/halo-sweep-2026-12-20-qa.json (unfixed_flags) and of
status/qa/fb130-mc-master-qa.json round3 (MB1 v-bedding-2). Code only, nothing published: every result waits for re-QA.

Each job reads the file QA saw (the published repo file, or for the unpublished MC MB1 v-bedding-2 its <step>/r3/ files),
first snapshots it to <step>/qaN/ (N = next free), then writes the fixed copy to <step>/b1/{layer,shadow}.png
(the step's top-level files and the repo are not touched). A record per job goes to <step>/b1/fix.json.

  throw_rim   nordic fb128 MB0 throw r5 waffle (d-throw beige = DEFAULT, v-throw-5 light-grey): the white duvet rim that shows
              1-6 px past the throw's top diagonal edge (x 2040-2140, y 1044-1094). Per column, from the throw body
              (alpha >= 250) upward: the run of composite pixels brighter than L* 66 (the rim; max 7 px) is covered by the
              throw: alpha 255 over the run, then a 2-px ramp (150, 60); tapered in x 2030-2072 (none -> all of the run),
              where the duvet's top legitimately widens behind the throw; colour mirrored from the throw's own pixels below the
              edge (the local edge tone and waffle). Only the throw file changes (alpha only raised over the rim).
  toys_contact K-boy d-toys (toy-cars, DEFAULT): the comb of dark dashes under the play-mat board's front edge
              (x 1996-2212, y 915-942). The stair-stepped bottom edge is refitted as one smooth line (robust linear fit of
              the per-column bottom), alpha = sub-pixel coverage of that line, the bottom 4 px of the board take its side
              colour 6-9 px above with a smooth darkening toward the edge (to x 0.80, continuous in the distance to the
              line, so no row steps), and a continuous soft contact shadow (multiply, min 0.55, 1.8-px Gaussian across,
              along the fitted line, ends feathered 12 px) in the shadow.
  bed_foot    nordic fb128 MB1 bedding (d-bedding default and v-bedding-3 gauze option): the straight cut at y 1392
              (x 878-1440). Duvet part (between its side edges, fitted from the per-row edge gradient): the flat cut becomes a
              rounded hem (corners lowest, the middle about 4 px higher with a slight wave, 1-px anti-aliased) with a soft cast shadow (x 0.84, 6 px)
              onto the plate below; carried rail / leg / rug part: vertical alpha feather over the 32 px above the cut, so the
              plate's leg and rug take over with no line.
  mc_patch    modern-country MB1 v-bedding-2 r3 (unpublished): the foot-corner texture patch (about x 957-1160,
              y 1050-1280). Inside the patch the high-pass is blended with its own copy smeared along the streak direction
              (31 px; 0.5 own + 0.5 x 1.15 smeared), which melts the horizontal block steps and the offset streak ends while
              the streaks are kept; gain 0.9, 0.7 within 18 px of the drape edge; crossfaded into the r3 file over 25 px at
              the region border (region: the poly + box x 925-1160, y 1025-1280). Alpha unchanged.

usage: HD_SCRATCH=... python3 fix_r1b.py <job> [...]   (jobs: throw_rim toys_contact bed_foot mc_patch; 'all')
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import re
import shutil
import sys

import cv2
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCR = os.environ['HD_SCRATCH']
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
N128 = 'assets/renders/master/nordic/fb128-2026-12-19'
KBOY = 'assets/renders/boy/nordic/fb130-2026-12-20'
MC = 'assets/renders/master/modern-country/fb130-2026-12-20'


def Lstar(bgr):
    return cv2.cvtColor(np.ascontiguousarray(bgr[..., :3]), cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32) * (100.0 / 255.0)


class Stack:
    """the repocheck composite of one wheel manifest"""

    def __init__(s, man):
        s.mp = os.path.join(REPO, man)
        s.O = os.path.dirname(s.mp)
        s.m = json.load(open(s.mp))
        pl = cv2.imread(os.path.join(REPO, s.m['plate']))
        s.plate = cv2.resize(pl, tuple(s.m['canvas']), interpolation=cv2.INTER_LANCZOS4)
        s.c = {}

    def rd(s, p):
        if os.path.isabs(p):
            return cv2.imread(p, -1)
        if p not in s.c:
            s.c[p] = cv2.imread(os.path.join(s.O, p), -1)
        return s.c[p]

    def row(s, slot):
        return next(r for r in s.m['layers'] if r['slot'] == slot)

    def comp(s, sw=None, upto=None):
        sw = sw or {}
        o = s.plate.astype(np.float64)
        for r in sorted(s.m['layers'], key=lambda r: r['z']):
            if upto is not None and r['z'] >= upto:
                break
            L, S = sw.get(r['slot'], (r['layer'], r['shadow']))
            L, S = s.rd(L), s.rd(S)
            o = o * (S[..., None] / 255.0)
            a = L[..., 3:4] / 255.0
            o = L[..., :3] * a + o * (1 - a)
        return np.clip(o + 0.5, 0, 255).astype(np.uint8)


def snapshot(step_dir, layer, shadow):
    ns = [int(m.group(1)) for d in glob.glob(os.path.join(step_dir, 'qa*')) if (m := re.fullmatch(r'qa(\d+)', os.path.basename(d)))]
    # one snapshot per file pair: reuse an existing qaN that already holds exactly these files
    for n in sorted(ns):
        d = os.path.join(step_dir, f'qa{n}')
        if all(os.path.exists(os.path.join(d, f)) for f in ('layer.png', 'shadow.png')) and \
                sha(os.path.join(d, 'layer.png')) == sha(layer) and sha(os.path.join(d, 'shadow.png')) == sha(shadow):
            if os.path.exists(os.path.join(d, 'SNAPSHOT_FB-R1-B')):
                return d
    d = os.path.join(step_dir, f'qa{max(ns, default=0) + 1}')
    os.makedirs(d)
    shutil.copyfile(layer, os.path.join(d, 'layer.png'))
    shutil.copyfile(shadow, os.path.join(d, 'shadow.png'))
    open(os.path.join(d, 'SNAPSHOT_FB-R1-B'), 'w').write(f'the files QA saw before FB-R1 part B:\n{layer}\n{shadow}\n')
    return d


def save(step_dir, L, S, rec):
    d = os.path.join(step_dir, 'b1')
    os.makedirs(d, exist_ok=True)
    cv2.imwrite(os.path.join(d, 'layer.png'), L)
    cv2.imwrite(os.path.join(d, 'shadow.png'), S)
    rec['sha256'] = {f: sha(os.path.join(d, f)) for f in ('layer.png', 'shadow.png')}
    json.dump(rec, open(os.path.join(d, 'fix.json'), 'w'), indent=1)
    print(os.path.relpath(d, SCR), json.dumps({k: v for k, v in rec.items() if k not in ('sha256',)})[:400])
    return rec


# ---------------------------------------------------------------- throw_rim
def throw_rim():
    st = Stack(f'{N128}/manifest-wheels-fb128-MB0.json')
    sets = st.m['wheels']['throw']['sets']
    out = {}
    for key in ('throw-cj-waffle-blanket-200x230-beige', 'throw-cj-waffle-blanket-200x230-light-grey'):
        e = sets[key]
        sd = os.path.join(SCR, 'fb128/MB0', e['step'])
        lp, sp = os.path.join(st.O, e['layer']), os.path.join(st.O, e['shadow'])
        q = snapshot(sd, lp, sp)
        L = cv2.imread(lp, -1)
        S = cv2.imread(sp, -1)
        comp = st.comp({'throw': (e['layer'], e['shadow'])})
        lum = Lstar(comp)
        a = L[..., 3].astype(np.int32)
        L2 = L.copy()
        X0, X1, Y0, Y1 = 2028, 2140, 1036, 1094
        TA, TB = 2030, 2072      # taper: at the upper-left the duvet top legitimately shows (wider); cover none -> all
        cols = 0
        raised = 0
        for x in range(X0, X1):
            body = np.nonzero(a[Y0:Y1 + 12, x] >= 250)[0]
            if not len(body):
                continue
            yb = Y0 + int(body.min())          # top body pixel of the throw in this column
            if yb <= Y0 or yb >= Y1:
                continue
            run = 0
            for k in range(1, 8):
                y = yb - k
                if lum[y, x] >= 66.0:
                    run = k
                elif run:
                    break
                elif k > 4:                    # no rim within the edge ramp
                    break
            run = int(round(run * float(np.clip((x - TA) / (TB - TA), 0, 1))))
            if not run:
                continue
            cols += 1
            for k in range(1, run + 3):
                y = yb - k
                tgt = 255 if k <= run else (150 if k == run + 1 else 60)
                if tgt > a[y, x]:
                    src = min(yb + k + 1, yb + 10)  # mirror below the edge: the throw's own edge tone / waffle
                    L2[y, x, :3] = L[src, x, :3]
                    L2[y, x, 3] = tgt
                    raised += 1
        rec = dict(job='throw_rim', step=e['step'], key=key, default=bool(e.get('default')),
                   before=os.path.relpath(lp, REPO), snapshot=os.path.relpath(q, SCR), box=[X0, Y0, X1, Y1],
                   columns_fixed=cols, px_alpha_raised=raised, shadow='unchanged',
                   why='QA halo-sweep unfixed_flags.light_rings: the duvet rim 1-6 px past the throw edge (light line)')
        out[key] = save(sd, L2, S, rec)
    return out


# ---------------------------------------------------------------- toys_contact
def toys_contact():
    st = Stack(f'{KBOY}/manifest-wheels-fb130-K-boy.json')
    r = st.row('toys')
    sd = os.path.join(SCR, 'fb130/boy/K-boy', r['step'])
    lp, sp = os.path.join(st.O, r['layer']), os.path.join(st.O, r['shadow'])
    q = snapshot(sd, lp, sp)
    L = cv2.imread(lp, -1)
    S = cv2.imread(sp, -1)
    a = L[..., 3]
    XA, XB = 1998, 2212
    xs, ys = [], []
    for x in range(XA, XB + 1):
        b = np.nonzero(a[900:950, x] >= 200)[0]
        xs.append(x)
        ys.append(900 + int(b.max()) + (a[900 + int(b.max()) + 1, x] / 255.0) if len(b) else np.nan)
    xs, ys = np.array(xs, float), np.array(ys, float)
    ok = ~np.isnan(ys)
    p = np.polyfit(xs[ok], ys[ok], 1)
    for _ in range(3):   # robust refit
        res = np.abs(np.polyval(p, xs) - ys)
        ok = ok & (res < 1.5)
        p = np.polyfit(xs[ok], ys[ok], 1)
    L2 = L.copy().astype(np.float32)
    S2 = S.copy().astype(np.float32)
    lum = Lstar(L)
    n_dark = 0
    for x in range(XA - 12, XB + 13):
        # end weight: full inside [XA, XB], feathered 12 px outside
        w = 1.0 if XA <= x <= XB else max(0.0, 1 - (XA - x if x < XA else x - XB) / 12.0)
        if w <= 0:
            continue
        e = float(np.polyval(p, x)) + 1.0        # the bottom edge (pixel rows < e are inside the board)
        ye = int(np.floor(e))
        if XA <= x <= XB:
            side = L[ye - 9:ye - 5, x, :3].astype(np.float32).mean(0)   # the board's side colour above the dashes
            for y in range(ye - 5, ye + 3):
                d = e - (y + 0.5)                   # distance inside the edge (continuous: no row steps)
                if d >= 4.0:
                    continue
                if lum[y, x] < lum[ye - 7, x] - 8 and L[y, x, 3] > 0:
                    n_dark += 1
                f = 1 - 0.20 * float(np.clip(1 - (d - 0.5) / 3.0, 0, 1))   # smooth darkening toward the edge
                bw = float(np.clip(4.0 - d, 0, 1))                          # blend in over the top row
                L2[y, x, :3] = L2[y, x, :3] * (1 - bw) + side * f * bw
                L2[y, x, 3] = 255.0 * float(np.clip(e - y, 0, 1)) if d < 1.5 else 255.0
        for y in range(ye - 1, ye + 6):
            d = y + 0.5 - e
            m = 1 - 0.45 * w * np.exp(-0.5 * (max(d, 0.0) / 1.8) ** 2) if d > -1 else 1.0
            S2[y, x] = min(S2[y, x], 255.0 * m)
    L2 = np.clip(L2 + 0.5, 0, 255).astype(np.uint8)
    S2 = np.clip(S2 + 0.5, 0, 255).astype(np.uint8)
    rec = dict(job='toys_contact', step=r['step'], before=os.path.relpath(lp, REPO), snapshot=os.path.relpath(q, SCR),
               fit=dict(slope=round(p[0], 5), intercept=round(p[1], 2)), x=[XA, XB], dark_px_replaced=n_dark,
               shadow='a continuous soft contact line along the fitted edge (multiply min 0.55, sigma 1.8 px, ends feathered 12 px)',
               why='QA halo-sweep unfixed_flags.dark_rings: the dashed dark contact line under the play-mat board (cut defect)')
    return save(sd, L2, S2, rec)


# ---------------------------------------------------------------- bed_foot
def bed_foot():
    st = Stack(f'{N128}/manifest-wheels-fb128-MB1.json')
    sets = st.m['wheels']['bedding']['sets']
    out = {}
    YC = 1393   # the cut: the last alpha row is YC - 1 = 1392
    for key, e in sets.items():
        sd = os.path.join(SCR, 'fb128/MB1', e['step'])
        lp, sp = os.path.join(st.O, e['layer']), os.path.join(st.O, e['shadow'])
        q = snapshot(sd, lp, sp)
        L = cv2.imread(lp, -1)
        S = cv2.imread(sp, -1)
        a = L[..., 3]
        if a[YC:, :].any() or not a[YC - 1, 900:1400].any():
            raise SystemExit(f'{key}: the cut is not at y {YC}')
        l = cv2.GaussianBlur(Lstar(L), (0, 0), 1.5)
        g = np.diff(l, axis=1)
        pl, pr = [], []
        for y in range(1370, YC):
            lw, rw = g[y, 970:1060], g[y, 1160:1250]
            if lw.max() > 2.4:
                pl.append((y, 970 + int(np.argmax(lw)) + 1))
            if rw.min() < -2.4:
                pr.append((y, 1160 + int(np.argmin(rw))))
        fl = np.polyfit([v[0] for v in pl], [v[1] for v in pl], 1)
        fr = np.polyfit([v[0] for v in pr], [v[1] for v in pr], 1)
        xl = lambda y: float(np.polyval(fl, y))
        xr = lambda y: float(np.polyval(fr, y))
        XL, XR = xl(YC - 1), xr(YC - 1)
        L2 = L.copy()
        A = a.astype(np.float32)
        S2 = S.astype(np.float32)
        H = 32
        ys = np.arange(YC - H, YC)
        wv = np.clip((YC - 0.5 - ys) / H, 0, 1)
        wv = wv * wv * (3 - 2 * wv)            # smoothstep: 0 at the cut, 1 at H px above
        xs = np.arange(L.shape[1])
        for i, y in enumerate(ys):
            # duvet membership with a 2-px soft side edge
            din = np.clip(np.minimum(xs - (xl(y) - 1.5), (xr(y) + 1.5) - xs) / 2.0, 0, 1)
            A[y] = A[y] * (din + (1 - din) * wv[i])
        # the duvet hem: rounded, corners lowest, the middle 5 px higher
        span = XR - XL
        for x in range(int(np.floor(XL)) - 2, int(np.ceil(XR)) + 3):
            t = np.clip((x - XL) / span, 0, 1)
            yh = (YC - 0.6) - 4.0 * np.sin(np.pi * t) ** 0.8 - 1.3 * np.sin(3 * np.pi * t + 0.7) * np.sin(np.pi * t)   # a soft, uneven hem
            for y in range(int(yh) - 2, YC):
                cov = float(np.clip(yh - y + 0.5, 0, 1))
                A[y, x] = min(A[y, x], 255.0 * cov) if XL - 1 <= x <= XR + 1 else A[y, x]
            for y in range(int(yh), min(int(yh) + 9, S.shape[0])):
                d = max(0.0, y + 0.5 - yh)
                wx = float(np.clip(min(x - XL + 8, XR + 8 - x) / 8.0, 0, 1))
                m = 1 - 0.16 * wx * np.exp(-d / 3.0)
                S2[y, x] = min(S2[y, x], 255.0 * m)
        L2[..., 3] = np.clip(A + 0.5, 0, 255).astype(np.uint8)
        S2 = np.clip(S2 + 0.5, 0, 255).astype(np.uint8)
        rec = dict(job='bed_foot', step=e['step'], key=key, default=bool(e.get('default')), before=os.path.relpath(lp, REPO),
                   snapshot=os.path.relpath(q, SCR), cut_y=YC, duvet_sides_at_cut=[round(XL, 1), round(XR, 1)],
                   carried_feather_px=H, hem_lift_px="4 + a 1.3-px wave", hem_shadow='x 0.84 at the hem, e-folding 3 px, 9 px',
                   why='QA halo-sweep unfixed_flags.straight_cut_at_foot: the straight seam at y 1392 through the leg and the rug')
        out[key] = save(sd, L2, S2, rec)
    return out


# ---------------------------------------------------------------- mc_patch
def mc_patch():
    sd = os.path.join(SCR, 'fb130/master-mc/MB1/v-bedding-2')
    lp, sp = os.path.join(sd, 'r3', 'layer.png'), os.path.join(sd, 'r3', 'shadow.png')
    q = snapshot(sd, lp, sp)
    L = cv2.imread(lp, -1)
    S = cv2.imread(sp, -1)
    J = json.load(open(os.path.join(REPO, 'scripts/render/fb130_mc/post_r3.json')))['MB1']['v-bedding-2']
    poly = np.array(dict(J)['gauze_texture']['polys'][0], np.int32) if isinstance(J, dict) else \
        np.array(next(o for n, o in J if n == 'gauze_texture')['polys'][0], np.int32)
    H, Wd = L.shape[:2]
    pm = np.zeros((H, Wd), np.uint8)
    cv2.fillPoly(pm, [poly], 1)
    box = np.zeros_like(pm)
    box[1025:1281, 925:1161] = 1          # the QA area: the patch and the block step at its top (y ~1060), + the crossfade
    reg = ((pm | box) > 0) & (L[..., 3] == 255)
    di = cv2.distanceTransform(reg.astype(np.uint8), cv2.DIST_L2, 5)
    w = np.clip(di / 25.0, 0, 1)
    w = cv2.GaussianBlur(w.astype(np.float32), (0, 0), 4) * reg
    f = L[..., :3].astype(np.float32)
    lo = cv2.GaussianBlur(f, (0, 0), 6)
    hp = f - lo
    # streak direction from the structure tensor of the patch
    gl = cv2.cvtColor(L[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32)
    gx, gy = cv2.Sobel(gl, cv2.CV_32F, 1, 0), cv2.Sobel(gl, cv2.CV_32F, 0, 1)
    jxx, jyy, jxy = (gx * gx)[reg].sum(), (gy * gy)[reg].sum(), (gx * gy)[reg].sum()
    th = 0.5 * np.arctan2(2 * jxy, jxx - jyy)       # gradient direction; streaks run perpendicular
    ang = th + np.pi / 2
    k = 31
    ker = np.zeros((k, k), np.float32)
    c = k // 2
    for t in np.linspace(-c, c, 4 * k):
        ker[int(round(c + t * np.sin(ang))), int(round(c + t * np.cos(ang)))] += 1
    ker /= ker.sum()
    hps = cv2.filter2D(hp, -1, ker)
    edge = cv2.distanceTransform((L[..., 3] == 255).astype(np.uint8), cv2.DIST_L2, 5)
    gain = np.where(edge < 18, 0.7, 0.9).astype(np.float32)
    gain = cv2.GaussianBlur(gain, (0, 0), 4)
    hpn = gain[..., None] * (0.5 * hp + 0.5 * hps * 1.15)
    new = lo + hpn
    out = f * (1 - w[..., None]) + new * w[..., None]
    L2 = L.copy()
    L2[..., :3] = np.clip(out + 0.5, 0, 255).astype(np.uint8)
    rec = dict(job='mc_patch', step='v-bedding-2', before=os.path.relpath(lp, SCR), snapshot=os.path.relpath(q, SCR),
               region='post_r3 gauze_texture poly + box x 925-1160, y 1025-1280, alpha 255 only', crossfade_px=25,
               streak_angle_deg=round(float(np.degrees(ang)), 1), smear_px=k, gain='0.9; 0.7 within 18 px of the drape edge', mix='0.5 own high-pass + 0.5 x 1.15 smeared',
               px_changed=int((np.abs(L2.astype(int) - L.astype(int)).max(2) > 0).sum()), shadow='unchanged',
               why='QA fb130-mc round3 MB1 v-bedding-2 FAIL (3): rectangular block seams of the foot-corner patch at x2')
    return save(sd, L2, S, rec)


JOBS = dict(throw_rim=throw_rim, toys_contact=toys_contact, bed_foot=bed_foot, mc_patch=mc_patch)
if __name__ == '__main__':
    todo = list(JOBS) if sys.argv[1:] == ['all'] else sys.argv[1:]
    for j in todo:
        JOBS[j]()
