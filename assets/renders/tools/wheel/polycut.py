"""polycut.py <name> '<json>': an object's mask from a hand polygon (canvas px) snapped by GrabCut in a +-3 px band, the cut of edit.py
with that mask, then (optional) a recorded refit of each piece: scale s about the piece's centre and move it to a target centre
(the card's size; the default's mounting point). json: {"polys": [[[x,y],...],...], "refit": [{"center": [x,y], "height": h} | null, ...],
"cut": {edit.cut opts}}"""
import json, sys, os
import numpy as np, cv2
from PIL import Image
import os as _o; sys.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))  # this folder's tools
import edit as ED
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
WR = ED.WR


def snap(E, poly, band=3):
    h, w = E.shape[:2]
    pm = np.zeros((h, w), np.uint8); cv2.fillPoly(pm, [np.int32(poly)], 1)
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    bx0, by0, bx1, by1 = max(min(xs) - 20, 0), max(min(ys) - 20, 0), min(max(xs) + 20, w), min(max(ys) + 20, h)
    sub = np.ascontiguousarray(E[by0:by1, bx0:bx1]); p = pm[by0:by1, bx0:bx1]
    k = 3
    big = cv2.resize(sub, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    pb = cv2.resize(p, None, fx=k, fy=k, interpolation=cv2.INTER_NEAREST)
    gc = np.full(pb.shape, cv2.GC_BGD, np.uint8)
    out_b = cv2.dilate(pb, np.ones((2 * band * k + 1,) * 2, np.uint8)); in_b = cv2.erode(pb, np.ones((2 * band * k + 1,) * 2, np.uint8))
    gc[out_b > 0] = cv2.GC_PR_BGD; gc[pb > 0] = cv2.GC_PR_FGD; gc[in_b > 0] = cv2.GC_FGD
    bg, fg = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(cv2.cvtColor(big, cv2.COLOR_RGB2BGR), gc, None, bg, fg, 5, cv2.GC_INIT_WITH_MASK)
    r = ((gc == 1) | (gc == 3)).astype(np.float32)
    r = cv2.resize(r, (bx1 - bx0, by1 - by0), interpolation=cv2.INTER_AREA) > 0.5
    r = cv2.morphologyEx(r.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(r, 8)
    if n > 1:
        r = (lb == 1 + int(np.argmax(st[1:, 4]))).astype(np.uint8)
    ff = np.pad(r.copy(), 1); cv2.floodFill(ff, None, (0, 0), 1); r = r | (1 - ff[1:-1, 1:-1])
    out = np.zeros((h, w), bool); out[by0:by1, bx0:bx1] = r > 0
    return out


def run(name, J):
    m = ED.J(ED.meta_path(name)); x0, y0, x1, y1 = m['crop']
    E = np.clip(np.load(f'{WR}/ret/{name}-reg.npz')['w1'], 0, 255).astype(np.uint8)
    full = np.zeros((1530, 2720), np.uint8)
    pieces = []
    for poly in J['polys']:
        pc = [[p[0] - x0, p[1] - y0] for p in poly]
        mk = snap(E, pc)
        full[y0:y1, x0:x1] |= mk.astype(np.uint8)
        ys, xs = np.nonzero(mk)
        pieces.append(dict(bbox=[int(xs.min() + x0), int(ys.min() + y0), int(xs.max() + x0), int(ys.max() + y0)], px=int(mk.sum())))
    mf = f'{WR}/rooms/{m["room"]}/opt/{name}-pmask.png'
    Image.fromarray(full * 255).save(mf)
    opts = dict(J.get('cut', {}), mask_file=mf)
    if J.get('refit'):
        opts['refit'] = [dict(bbox=pc_['bbox'], center=rf['center'], height=rf['height']) for pc_, rf in zip(pieces, J['refit']) if rf]
        opts.setdefault('solve_above', False)
    ED.cut(name, opts)
    m = ED.J(ED.meta_path(name)); m['polycut'] = dict(polys=J['polys'], pieces=pieces)
    json.dump(m, open(ED.meta_path(name), 'w'), indent=1)
    print(json.dumps(dict(pieces=pieces, refit=m['cut'].get('refit'))))
    return
    od = f'{WR}/rooms/{m["room"]}/opt'
    L = np.asarray(Image.open(f'{od}/{name}-layer.png').convert('RGBA')).astype(np.float32)
    S = np.asarray(Image.open(f'{od}/{name}-shadow.png').convert('RGB')).astype(np.float32)
    core = np.asarray(Image.open(f'{od}/{name}-core.png').convert('L')) > 127
    refits = []
    if J.get('refit'):
        Lo = np.zeros_like(L); So = np.full_like(S, 255); Co = np.zeros((1530, 2720), np.uint8)
        for pc_, rf in zip(pieces, J['refit']):
            bx0, by0, bx1, by1 = pc_['bbox']; pad = 40
            zone = np.zeros((1530, 2720), np.float32); zone[max(by0 - pad, 0):by1 + pad, max(bx0 - pad, 0):bx1 + pad] = 1
            if rf is None:
                M = np.float32([[1, 0, 0], [0, 1, 0]]); s = 1.0
                cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2; tx, ty = cx, cy
            else:
                s = rf['height'] / (by1 - by0 + 1)
                cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
                tx, ty = rf['center']
                M = np.float32([[s, 0, tx - s * cx], [0, s, ty - s * cy]])
            a = L[..., 3:4] / 255 * zone[..., None]
            prem = np.concatenate([L[..., :3] * a, a * 255], 2)
            wp = cv2.warpAffine(prem, M, (2720, 1530), flags=cv2.INTER_CUBIC, borderValue=0)
            wa = np.clip(wp[..., 3:4] / 255, 0, 1)
            rgb = np.where(wa > 1e-3, wp[..., :3] / np.maximum(wa, 1e-3), 0)
            # over what is already placed (pieces do not overlap)
            Lo[..., :3] = Lo[..., :3] * (1 - wa) + rgb * wa
            Lo[..., 3:4] = np.maximum(Lo[..., 3:4], wa * 255)
            dS = (255 - S) * zone[..., None]
            wS = cv2.warpAffine(dS, M, (2720, 1530), flags=cv2.INTER_LINEAR, borderValue=0)
            So = np.minimum(So, 255 - wS)
            Co |= (cv2.warpAffine((core & (zone > 0)).astype(np.uint8), M, (2720, 1530), flags=cv2.INTER_NEAREST) > 0).astype(np.uint8)
            refits.append(dict(piece_bbox=pc_['bbox'], scale=round(float(s), 4), from_centre=[round(cx, 1), round(cy, 1)], to_centre=[round(float(tx), 1), round(float(ty), 1)],
                               matrix=[[round(float(v), 4) for v in r_] for r_ in M]))
        L, S = Lo, So
        Image.fromarray(np.clip(np.rint(L), 0, 255).astype(np.uint8), 'RGBA').save(f'{od}/{name}-layer.png')
        Image.fromarray(np.clip(np.rint(S), 0, 255).astype(np.uint8)).save(f'{od}/{name}-shadow.png')
        Image.fromarray(Co * 255).save(f'{od}/{name}-core.png')
    m = ED.J(ED.meta_path(name)); m['polycut'] = dict(polys=J['polys'], pieces=pieces, refit=refits)
    json.dump(m, open(ED.meta_path(name), 'w'), indent=1)
    print(json.dumps(dict(pieces=pieces, refit=refits)))


if __name__ == '__main__':
    run(sys.argv[1], json.loads(sys.argv[2]))
