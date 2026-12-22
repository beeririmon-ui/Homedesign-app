"""compose_plate_fb119.py: the code post step of an FB119 plate (compose_b1_plate.py generalised). Code only, 0 calls.

On the model's raw plate (made from prep_plate_fb119.py's prepared plate):
  1. clay-relative relight, L* only: a gain field in linear light, K x blur(clay Y) / blur(raw Y), sigma 120 px, normalised
     convolution off the window glass (which keeps the model's pixels, feathered 6 px), clamped 1.0-1.6. K is the raw/clay
     ratio's median on the plaster, so the median plaster is unchanged and only patches the model left darker than the clay's
     own light distribution are lifted (B1: K 1.04 from B2's own ratio, clamp 1.0-2.4; FB119 has no lit clay, so the clamp is
     lower). Detail below 120 px (texture, joints, soft fall-off, shadows) stays; a*/b* stay the model's.
  2. plaster a*/b* (60 % of the way, at most 6 per channel; the rest is the frame's light colour): on the plaster labels (walls, reveals, plaster built-ins: prep.json materials with tex 'plaster' and the
     wall hex), the smooth a*/b* field (sigma 40, normalised over that mask) is moved to the spec hex's a*/b*; the
     plaster's own variation round it stays.
  3. the house grade: an L* curve fitted to the accepted same-style plate. The L* quantiles (0.5, 2, 10, 25, 50, 75, 90, 98,
     99.5 %) of this plate are moved half-way to the reference's (the rooms differ, so a full histogram match would
     copy the other room's content), then made monotone; pointwise piecewise-linear on L*, chroma scaled with L* in the toe
     only (as grade_plate.py: a lifted black takes a little of its colour back). Written to the record, so every asset of
     this plate can be graded with the same curve.

usage: python3 scripts/render/compose_plate_fb119.py <raw.png> <clay dir> <frame> <ref plate> <out.png> [--json out.json]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import prep_plate_fb119 as P  # noqa: E402

SIG, GMIN, GMAX, SIG_AB, AB_MIX, AB_CAP = 120, 1.0, 1.6, 40, 0.6, 6.0
Q = [0.5, 2, 10, 25, 50, 75, 90, 98, 99.5]
W3 = np.array([0.2126, 0.7152, 0.0722])


def lin(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def srgb(l):
    l = np.clip(l, 0, 1)
    return np.where(l <= 0.0031308, 12.92 * l, 1.055 * l ** (1 / 2.4) - 0.055)


def nblur(v, w, s):
    return P.gblur(v * w, s) / (P.gblur(w.astype(np.float32), s) + 1e-6)


def rd(p, size=None):
    im = cv2.imread(p, cv2.IMREAD_COLOR)
    if im is None:
        raise SystemExit(f'cannot read {p}')
    if size and (im.shape[1], im.shape[0]) != size:
        im = cv2.resize(im, size, interpolation=cv2.INTER_AREA if im.shape[1] > size[0] else cv2.INTER_CUBIC)
    return cv2.cvtColor(im, cv2.COLOR_BGR2RGB).astype(np.float64) / 255


def fit_curve(L, Lref, mix=0.5):
    a = np.percentile(L, Q)
    b = np.percentile(Lref, Q)
    t = a + mix * (b - a)
    xs = np.r_[0.0, a, 100.0]
    ys = np.r_[max(0.0, t[0] - a[0]) if t[0] > a[0] else 0.0, t, 100.0]
    ys = np.maximum.accumulate(ys)                   # monotone
    keep = np.r_[True, np.diff(xs) > 0.05]
    return dict(x=[round(float(v), 3) for v in xs[keep]], y=[round(float(v), 3) for v in ys[keep]], quantiles=Q, mix=mix,
                plate_q=[round(float(v), 2) for v in a], ref_q=[round(float(v), 2) for v in b])


def curve_apply(lab, c):
    L = lab[..., 0]
    Ln = np.interp(L, c['x'], c['y'])
    out = lab.copy()
    out[..., 0] = Ln
    toe = L < 30                                      # a lifted black takes a little chroma with it; nothing else moves
    k = np.where(toe, np.clip(Ln / np.maximum(L, 1.0), 1.0, 1.6), 1.0)
    out[..., 1] *= k
    out[..., 2] *= k
    return out


def compose(raw, cd, frame, ref, out, rec_path=None):
    size = (2720, 1530)
    r = rd(raw, size)
    c = rd(f'{cd}/guide-plate.png', size)
    ids = cv2.imread(f'{cd}/ids-plate-{frame}.png', cv2.IMREAD_UNCHANGED)
    names = json.load(open(f'{cd}/ids-plate-{frame}.json'))
    prep = json.load(open(f'{cd}/prep.json'))
    glass = cv2.dilate((ids == names.get('shell-window-glass', -1)).astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
    w = (~glass).astype(np.float32)
    wall_hex = (prep['materials'].get('shell-wall') or {}).get('hex')
    plaster = [v for k, v in names.items() if (prep['materials'].get(k) or {}).get('tex') == 'plaster'
               and (prep['materials'].get(k) or {}).get('hex') == wall_hex]
    pm = np.isin(ids, plaster) & ~glass
    # 1. relight, L* only
    rY, cY = lin(r) @ W3, lin(c) @ W3
    br, bc = nblur(rY, w, SIG), nblur(cY, w, SIG)
    K = float(np.median((br / np.maximum(bc, 1e-4))[pm])) if pm.any() else 1.0
    g = np.clip(K * bc / np.maximum(br, 1e-4), GMIN, GMAX)
    fe = P.gblur(glass.astype(np.float32), 6)
    g = g * (1 - fe) + fe
    L = P.to_lab(srgb(lin(r) * g[..., None]))
    L[..., 1:] = P.to_lab(r)[..., 1:]
    # 2. plaster a*/b* to the spec hex
    ab = None
    if wall_hex and pm.any():
        t = P.hex_lab(wall_hex)
        before = [round(float(np.median(L[pm][:, k])), 2) for k in (1, 2)]
        # only where the model drew plaster too: the clay label AND the raw colour near the raw plaster's median
        # (L* > 35, chroma within 7 of it), so a beam, a stone edge or a line that sits a few px off the clay is not recoloured
        med = np.array(before)
        near = (L[..., 0] > 35) & (np.hypot(L[..., 1] - med[0], L[..., 2] - med[1]) < 7)
        pm2 = pm & near
        # a smooth weight (no per-pixel cut-outs), faded off in the dark; the shift capped at AB_CAP per channel
        wgt = np.clip(P.gblur(pm2.astype(np.float32), 12) * 1.5, 0, 1) * pm * np.clip((L[..., 0] - 35) / 15, 0, 1)
        for k in (1, 2):
            f = nblur(L[..., k], pm2, SIG_AB)
            L[..., k] = L[..., k] + wgt * np.clip(AB_MIX * (t[k] - f), -AB_CAP, AB_CAP)
        after = [round(float(np.median(L[pm2][:, k])), 2) for k in (1, 2)]
        ab = dict(hex=wall_hex, target_ab=[round(float(t[1]), 2), round(float(t[2]), 2)], before_median_ab=before, after_median_ab=after,
                  mix=AB_MIX, cap=AB_CAP, labels=[k for k, v in names.items() if v in plaster], px=int(pm2.sum()), sigma=SIG_AB,
                  note='moved AB_MIX of the way: the spec hex is the albedo; the rest is the light colour of the frame (sun, 2700 K)')
    # 3. the house grade fitted to the accepted same-style plate
    Lref = P.to_lab(rd(ref, (1360, 765)))[..., 0].ravel()
    curve = fit_curve(L[..., 0][::2, ::2].ravel(), Lref)
    G = curve_apply(L, curve)
    o8 = np.clip(np.rint(P.from_lab(G) * 255), 0, 255).astype(np.uint8)
    cv2.imwrite(out, cv2.cvtColor(o8, cv2.COLOR_RGB2BGR))
    rec = dict(tool='scripts/render/compose_plate_fb119.py', raw=raw, clay=f'{cd}/guide-plate.png', ref=ref, out=out,
               step1_relight=dict(K=round(K, 4), sigma=SIG, clamp=[GMIN, GMAX], off='window glass (25 px dilate, 6 px feather)',
                                  gain_p5_p50_p95=[round(float(v), 3) for v in np.percentile(g, [5, 50, 95])]),
               step2_plaster_ab=ab, step3_grade=curve)
    if rec_path:
        json.dump(rec, open(rec_path, 'w'), indent=1, ensure_ascii=False)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('raw'); ap.add_argument('clay_dir'); ap.add_argument('frame'); ap.add_argument('ref'); ap.add_argument('out')
    ap.add_argument('--json')
    a = ap.parse_args()
    rec = compose(a.raw, a.clay_dir, a.frame, a.ref, a.out, a.json)
    print(json.dumps(dict(relight=rec['step1_relight'], plaster=rec['step2_plaster_ab'] and rec['step2_plaster_ab']['before_median_ab'],
                          grade_x=rec['step3_grade']['x'], grade_y=rec['step3_grade']['y'])))


if __name__ == '__main__':
    main()
