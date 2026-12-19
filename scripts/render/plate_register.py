"""plate_register.py: register a WIDE plate take onto its clay guide (zoom-in crop), then re-gate ($0).

usage: python3 scripts/render/plate_register.py <plate.png> <clay dir> <frame> <out.png>
Method: chamfer search of a similarity (uniform scale s >= 1, translation, small rotation) that maps the clay's shell
lines onto the plate's edges (clay edges -> distance transform of the plate edges, on a 680-wide pyramid level),
refined at full canvas by cv2.findTransformECC (MOTION_AFFINE) on blurred edge maps, then the plate is warped into the
clay frame. Reports camfit (shell, with ids) before and after, the scale (zoom), and the effective source width after
the crop (the plate's width / scale): it must stay >= 1920 or the plate is too soft to use.
"""
import json, sys, os
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import masks  # noqa: E402


def edges(im, lo, hi):
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    return cv2.Canny(g, lo, hi) > 0


def register(plate_png, clay_dir, frame):
    P = cv2.imread(plate_png)
    src_w = P.shape[1]
    Pc = masks.to_canvas(P)
    C = masks.to_canvas(masks.read(f'{clay_dir}/guide-plate.png'))
    ids = cv2.imread(f'{clay_dir}/ids-{frame}.png', cv2.IMREAD_UNCHANGED)
    ids = ids[..., 0] if ids.ndim == 3 else ids
    names = json.load(open(f'{clay_dir}/ids-{frame}.json'))
    ec = edges(C, 20, 60) & masks._shell_shell(ids, names)
    if ec.sum() < 2000:
        ec = edges(C, 20, 60)
    k = 4  # pyramid factor
    H, W = ec.shape
    ecs = cv2.resize(cv2.dilate(ec.astype(np.uint8), np.ones((k, k), np.uint8)), (W // k, H // k), interpolation=cv2.INTER_NEAREST) > 0
    ep = edges(Pc, 60, 160)
    eps = cv2.resize(cv2.dilate(ep.astype(np.uint8), np.ones((k, k), np.uint8)), (W // k, H // k), interpolation=cv2.INTER_NEAREST) > 0
    dp = cv2.distanceTransform((~eps).astype(np.uint8), cv2.DIST_L2, 3)
    ys, xs = np.nonzero(ecs)
    cx, cy = (W // k) / 2, (H // k) / 2
    best = (1e9, None)
    # a clay point q maps into the plate at p = c + (q - c) / s + t  (the plate is wider: the clay frame is a zoom-in)
    for s in np.arange(1.0, 1.81, 0.02):
        for rot in (-1.0, 0.0, 1.0):
            a = np.deg2rad(rot)
            ca, sa = np.cos(a) / s, np.sin(a) / s
            px0 = cx + ca * (xs - cx) - sa * (ys - cy)
            py0 = cy + sa * (xs - cx) + ca * (ys - cy)
            for tx in range(-60, 61, 3):
                for ty in range(-40, 41, 3):
                    px = (px0 + tx).astype(int); py = (py0 + ty).astype(int)
                    ok = (px >= 0) & (px < W // k) & (py >= 0) & (py < H // k)
                    if ok.mean() < 0.9:
                        continue
                    cost = float(np.median(dp[py[ok], px[ok]]))
                    if cost < best[0]:
                        best = (cost, (s, rot, tx * k, ty * k))
    s, rot, tx, ty = best[1]
    a = np.deg2rad(rot)
    # map from clay canvas (output) to plate canvas (input)
    M = np.array([[np.cos(a) / s, -np.sin(a) / s, 0], [np.sin(a) / s, np.cos(a) / s, 0]], np.float64)
    M[:, 2] = np.array([W / 2 + tx, H / 2 + ty]) - M[:, :2] @ np.array([W / 2, H / 2])
    # ECC refinement on blurred edge maps (affine), template = clay shell edges, input = plate edges
    try:
        tpl = cv2.GaussianBlur(ec.astype(np.float32), (0, 0), 6)
        inp = cv2.GaussianBlur(ep.astype(np.float32), (0, 0), 6)
        warp = M.astype(np.float32)
        _, warp = cv2.findTransformECC(tpl, inp, warp, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 60, 1e-5), None, 5)
        sx = float(np.hypot(warp[0, 0], warp[1, 0]))
        sy = float(np.hypot(warp[0, 1], warp[1, 1]))
        if 0.5 < sx < 1.05 and abs(sx - sy) / sx < 0.03:  # keep the refinement only if it stays a near-similarity
            M = warp.astype(np.float64)
    except cv2.error:
        pass
    out = cv2.warpAffine(Pc, M, (W, H), flags=cv2.INTER_LANCZOS4 + cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    zoom = 1.0 / float(np.hypot(M[0, 0], M[1, 0]))
    return out, dict(scale=round(zoom, 3), rot_deg=rot, chamfer_px=round(best[0] * k, 2), eff_src_width=int(src_w / zoom),
                     anisotropy=round(abs(np.hypot(M[0, 0], M[1, 0]) - np.hypot(M[0, 1], M[1, 1])) / np.hypot(M[0, 0], M[1, 0]), 4))


if __name__ == '__main__':
    plate, clay, frame, outp = sys.argv[1:5]
    before = masks.camfit(plate, f'{clay}/guide-plate.png', ids_png=f'{clay}/ids-{frame}.png', ids_json=f'{clay}/ids-{frame}.json')
    out, info = register(plate, clay, frame)
    cv2.imwrite(outp, out)
    after = masks.camfit(outp, f'{clay}/guide-plate.png', ids_png=f'{clay}/ids-{frame}.png', ids_json=f'{clay}/ids-{frame}.json')
    print(json.dumps(dict(before=before, after=after, **info)))
