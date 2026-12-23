"""edge_scan.py (MOCK45, $0, code only): the layer-edge scan of every layer the tour shows.

For every distinct layer file of every frame the tour reads (tourstack.tour_configs(): site/tools/tour/*.json, read-only),
four measures:
  HALO     halo_scan.py's checks (ISLAND, FRINGE light/dark, RAMP) on the frame's own stack (scripts/render/halo_scan.py)
  JAG      a torn or jagged alpha edge: the 0.5 contour against itself smoothed (Gaussian sigma 1.2, re-thresholded); the
           pixels the smoothing flips are 1-3 px notches and spurs; clusters of >= 12 px (dilated 2 px) are reported
  STAIR    a stair-stepped edge: contour pixels on a diagonal run (the alpha gradient 20-70 deg off the axes) with no
           partial alpha (10 < a < 245) in their 3x3 neighbourhood, i.e. a hard binary step; runs of >= 25 px reported
  RING     a shadow all round the product (the halo look of a soft shadow): the shadow's deficit (255 - S) in a 3-25 px
           band outside the contour, per piece of the product (>= 300 px), by 8 sectors round the piece's centroid; a ring when 5 or more of the 8 sectors hold a mean
           deficit >= 25% of the strongest sector's, and the strongest's is >= 6 (of 255): shadow on the light side too
Lamp slots skip FRINGE and RAMP (their glow is in the layer by design, room-wheel 5) and keep JAG, STAIR and RING.

score (score()): ISLAND low-alpha px (not in a lamp slot: a lamp's soft pieces are its glow) + FRINGE px x mean dL* / 10 +
RAMP px / 4 (a sheer's soft alpha is legitimate; the ramp ranks low) + JAG px / 2 + STAIR px + RING (shadowed sectors x the
strongest sector's mean deficit x 10).
Ranked high to low. Visibility note: the site shows the canvas at most about x2.2 (EFF1.3), so a 1-px defect at the
canvas is at the edge of visibility at x2; the ranked list is for QA's eye, not a verdict.

usage: python3 edge_scan.py [--out status/mock45-edge-scan-2026-12-23.json] [--only <cfg,...>]
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys
import time

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import tourstack as T  # noqa: E402
import halo_scan as H  # noqa: E402

REPO = T.REPO
F = H.F
LAMP = H.LAMP
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def _clusters(mask, min_px, grow):
    if not mask.any():
        return []
    g = cv2.dilate(mask.astype(np.uint8), np.ones((2 * grow + 1,) * 2, np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(g, connectivity=8)
    out = []
    for i in range(1, n):
        m = (lb == i) & mask
        k = int(m.sum())
        if k >= min_px:
            ys, xs = np.nonzero(m)
            out.append(dict(px=k, bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]))
    return sorted(out, key=lambda c: -c['px'])


def edge_metrics(a8, S=None):
    """a8: the layer's alpha (uint8, full canvas); S: its shadow (uint8, full canvas) or None"""
    ys, xs = np.nonzero(a8 > 0)
    if not len(xs):
        return None
    H_, W_ = a8.shape
    P = 32
    x0, y0, x1, y1 = max(0, xs.min() - P), max(0, ys.min() - P), min(W_, xs.max() + P + 1), min(H_, ys.max() + P + 1)
    a = a8[y0:y1, x0:x1]
    off = np.array([x0, y0, x0, y0])
    inside = a >= 128
    k3 = np.ones((3, 3), np.uint8)
    edge = inside & (cv2.dilate((~inside).astype(np.uint8), k3) > 0)
    clen = int(edge.sum())
    part = (a > 10) & (a < 245)
    near_part = cv2.dilate(part.astype(np.uint8), k3) > 0
    res = dict(contour_px=clen, partial_ratio=round(float((edge & near_part).sum()) / max(clen, 1), 3))
    # JAG: what a light smoothing flips
    sm = cv2.GaussianBlur(inside.astype(np.float32), (0, 0), 1.2) > 0.5
    flip = sm ^ inside
    jc = _clusters(flip, 12, 2)
    res['jag_px'] = int(sum(c['px'] for c in jc))
    res['jag'] = [dict(px=c['px'], bbox=(np.array(c['bbox']) + off).tolist()) for c in jc[:8]]
    # STAIR: hard steps on diagonal runs
    af = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 1.5)
    gx, gy = cv2.Sobel(af, cv2.CV_32F, 1, 0), cv2.Sobel(af, cv2.CV_32F, 0, 1)
    ang = np.degrees(np.arctan2(np.abs(gy), np.abs(gx)))
    diag = (ang > 20) & (ang < 70) & (np.hypot(gx, gy) > 20)
    st = edge & diag & ~near_part
    sc = _clusters(st, 25, 2)
    res['stair_px'] = int(sum(c['px'] for c in sc))
    res['stair'] = [dict(px=c['px'], bbox=(np.array(c['bbox']) + off).tolist()) for c in sc[:8]]
    # RING: a shadow all round, per piece of the product (a pair of sconces is two pieces)
    res['ring'] = None
    if S is not None:
        s = S[y0:y1, x0:x1].astype(np.float32)
        dout = cv2.distanceTransform((~inside).astype(np.uint8), cv2.DIST_L2, 3)
        band = (dout >= 3) & (dout <= 25) & (a < 13)
        d = np.where(band, 255 - s, 0)
        names = ['E', 'SE', 'S', 'SW', 'W', 'NW', 'N', 'NE']
        n_, lb, st_, cen = cv2.connectedComponentsWithStats(inside.astype(np.uint8), connectivity=8)
        Y, X = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        if n_ > 1:
            _, near = cv2.distanceTransformWithLabels((lb == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
            ys_, xs_ = np.nonzero(lb > 0)
            tab = np.zeros(near.max() + 1, np.int32)
            tab[near[ys_, xs_]] = lb[ys_, xs_]
            owner = tab[near]
        best = None
        for i in range(1, n_):
            if st_[i, 4] < 300:
                continue
            cx, cy = cen[i]
            m0 = band & (owner == i)
            if not m0.any() or d[m0].sum() <= 0:
                continue
            sec = ((np.degrees(np.arctan2(Y - cy, X - cx)) + 360 + 22.5) // 45).astype(int) % 8
            sums, means, pxs = [], [], []
            for k in range(8):
                m = m0 & (sec == k)
                sums.append(float(d[m].sum()))
                pxs.append(int((m & (d > 2)).sum()))
                means.append(float(d[m].mean()) if m.any() else 0.0)
            mx = max(sums)
            j = int(np.argmax(sums))
            ratio = min(sums) / mx if mx else 0
            r = dict(piece_bbox=[int(st_[i, 0] + x0), int(st_[i, 1] + y0), int(st_[i, 0] + st_[i, 2] + x0), int(st_[i, 1] + st_[i, 3] + y0)],
                     weakest_over_strongest=round(ratio, 3), strongest=names[j], strongest_mean_deficit=round(means[j], 2),
                     sectors={names[k]: round(means[k], 2) for k in range(8)}, sectors_shadowed=int(sum(m_ >= 0.25 * means[j] for m_ in means)), is_ring=bool(means[j] >= 6.0 and sum(m_ >= 0.25 * means[j] for m_ in means) >= 5),
                     px=int(sum(pxs)))
            if best is None or (r['is_ring'], r['weakest_over_strongest'] * r['strongest_mean_deficit']) > \
                    (best['is_ring'], best['weakest_over_strongest'] * best['strongest_mean_deficit']):
                best = r
        res['ring'] = best
    return res


def score(v):
    h, e = v['halo'], v['edge']
    isl = 0 if v['lamp'] else h['island']['low_px'] + h['island']['frame_px']
    ring = e['ring'] if e['ring'] and e['ring']['is_ring'] else None
    return round(isl + sum(f['px'] * f['mean_dL'] / 10 for f in h['fringe']) + sum(r['px'] for r in h['ramp']) / 4 +
                 e['jag_px'] / 2 + e['stair_px'] + (ring['sectors_shadowed'] * ring['strongest_mean_deficit'] * 10 if ring else 0), 1)


def scan(cfgs=None, verbose=True):
    rep = dict(layers={}, frames={})
    seen = {}
    for n in cfgs or T.tour_configs():
        t0 = time.time()
        fr = T.Stack(n)
        U = np.zeros(fr.plate.shape[:2], np.float32)
        for r in fr.rows:
            U = np.maximum(U, fr.rd(r['layer'])[..., 3] / 255.)
        rng = np.random.default_rng(F.SEED)
        pref = F.plate_reference(cv2.cvtColor(fr.plate, cv2.COLOR_BGR2RGB), U, np.ones(U.shape, bool), rng)
        sp = pref.get('s_plate') or 0.6
        R = max(8.0, 6.0 * sp)
        rep['frames'][n] = dict(manifest=os.path.relpath(fr.mp, REPO), wheel_manifests=[os.path.relpath(f, REPO) for f in fr.wheel_files],
                                plate=os.path.relpath(fr.plate_path, REPO), R_px=round(R, 2), items=0)
        for L, S, slot, z, is_def, swap in fr.items():
            rep['frames'][n]['items'] += 1
            prel = os.path.relpath(L, REPO)
            if prel in seen:
                rep['layers'][prel]['also_in'].append(n)
                continue
            seen[prel] = n
            res, _ = H.scan_layer(fr, L, S or T.WHITE, slot, z, swap, R)
            if res.get('empty'):
                continue
            em = edge_metrics(fr.rd(L)[..., 3], fr.rd(S, True) if S else None)
            lamp = any(k in slot for k in LAMP)
            hsev = (res['island']['low_px'] + res['island']['frame_px']) + sum(f['px'] * f['mean_dL'] / 10 for f in res['fringe']) + \
                sum(r_['px'] for r_ in res['ramp'])
            ring = em['ring'] if em['ring'] and em['ring']['is_ring'] else None
            score = 0.0
            defects = []
            if res['island']['low_pieces'] or res['island']['frame_px']:
                defects.append('island')
            for k in sorted({f['kind'] for f in res['fringe']}):
                defects.append('fringe-' + k)
            if res['ramp']:
                defects.append('ramp')
            if em['jag_px'] >= 40:
                defects.append('jag')
            if em['stair_px'] >= 40:
                defects.append('stair')
            if ring:
                defects.append('shadow-ring')
            rep['layers'][prel] = dict(frame=n, also_in=[], slot=slot, default=is_def, lamp=lamp, z=z,
                                       shadow=os.path.relpath(S, REPO) if S else None, sha256=sha(L),
                                       score=round(score, 1), defects=defects,
                                       halo=dict(severity=round(hsev, 1), island=res['island'], fringe=res['fringe'], ramp=res['ramp'],
                                                 ramp_p95_px=res.get('ramp_p95_px')),
                                       edge=em)
            rep['layers'][prel]['score'] = score(rep['layers'][prel])
        if verbose:
            print(f'{n:42s} {rep["frames"][n]["items"]:3d} items {time.time() - t0:5.1f}s', flush=True)
    return rep


def main():
    a = sys.argv[1:]
    out = a[a.index('--out') + 1] if '--out' in a else None
    only = a[a.index('--only') + 1].split(',') if '--only' in a else None
    rep = scan(only)
    ranked = sorted(rep['layers'].items(), key=lambda kv: -kv[1]['score'])
    rep['ranked'] = [dict(rank=i + 1, layer=k, frame=v['frame'], slot=v['slot'], default=v['default'], score=v['score'], defects=v['defects'])
                     for i, (k, v) in enumerate(ranked)]
    if out:
        json.dump(rep, open(os.path.join(REPO, out) if not os.path.isabs(out) else out, 'w'), indent=1, ensure_ascii=False)
    for r in rep['ranked'][:40]:
        print(f"{r['rank']:3d} {r['score']:8.1f} {','.join(r['defects']):40s} {r['frame']:34s} {r['slot']:22s} {os.path.basename(r['layer'])}")


if __name__ == '__main__':
    main()
