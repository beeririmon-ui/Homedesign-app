"""measure_m0mc.py: registration and exposure measurement for M0-MC (0 tokens).
  reg <ref.png> <img.png> <out.png> [mask_exclude.png]   ECC affine of img onto ref on edge maps (half size), warp img to ref, print the motion
  expo <img.png> [ids.png]                               L* of the brief ch. 5 windows (and the black point), print JSON
The windows are fixed fractions of the 2720x1530 canvas from the clay (clay-m0mc.json): the milk wall between pools, the panelling,
the glass, a pool under each wall lamp, the beams."""
import json, sys
import numpy as np, cv2

W, H = 2720, 1530


def L_of(rgb):
    lab = cv2.cvtColor((rgb.astype(np.float32) / 255.0), cv2.COLOR_RGB2LAB)
    return lab


def edges(g):
    g = cv2.GaussianBlur(g, (0, 0), 1.2)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    e = cv2.magnitude(gx, gy); return e / (e.max() + 1e-6)


def reg(ref, img, out, excl=None):
    a = cv2.imread(ref, cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255; b = cv2.imread(img, cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
    if b.shape != a.shape: b = cv2.resize(b, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_AREA)
    s = 0.5; ea, eb = edges(cv2.resize(a, None, fx=s, fy=s)), edges(cv2.resize(b, None, fx=s, fy=s))
    m = None
    if excl:
        m = (cv2.resize(cv2.imread(excl, cv2.IMREAD_GRAYSCALE), (ea.shape[1], ea.shape[0])) < 128).astype(np.uint8)
    M = np.eye(2, 3, dtype=np.float32)
    cc, M = cv2.findTransformECC(ea, eb, M, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), m, 5)
    M[:, 2] /= s
    col = cv2.imread(img, cv2.IMREAD_UNCHANGED)
    if col.shape[:2] != a.shape: col = cv2.resize(col, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_AREA)
    w = cv2.warpAffine(col, M, (a.shape[1], a.shape[0]), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
    cv2.imwrite(out, w)
    cx, cy = a.shape[1] / 2, a.shape[0] / 2
    shift = (M[:, :2] @ np.array([cx, cy]) + M[:, 2]) - np.array([cx, cy])
    r = dict(ecc=round(float(cc), 4), M=M.round(5).tolist(), centre_shift_px=shift.round(2).tolist(),
             scale=round(float(np.sqrt(abs(np.linalg.det(M[:, :2])))), 5))
    print(json.dumps(r)); return r


WIN = {  # name: (x0, y0, x1, y1) as canvas fractions
    'wall_between_pools_upper': (0.62, 0.12, 0.64, 0.30), 'wall_left_of_frames': (0.215, 0.20, 0.26, 0.33),
    'wall_centre_high': (0.46, 0.15, 0.56, 0.25), 'wall_under_sconce_L': (0.235, 0.47, 0.262, 0.54),
    'wall_under_sconce_R': (0.572, 0.47, 0.598, 0.54), 'panelling_left': (0.03, 0.62, 0.09, 0.80),
    'panelling_under_window': (0.80, 0.62, 0.86, 0.74), 'glass': (0.67, 0.20, 0.83, 0.52), 'beams_top': (0.15, 0.0, 0.85, 0.05),
}


def expo(img, ids=None):
    rgb = cv2.imread(img)[:, :, ::-1]
    if rgb.shape[:2] != (H, W): rgb = cv2.resize(rgb, (W, H), interpolation=cv2.INTER_AREA)
    lab = L_of(rgb); Lc = lab[..., 0]
    out = {}
    for k, (x0, y0, x1, y1) in WIN.items():
        p = lab[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)].reshape(-1, 3)
        out[k] = dict(L_med=round(float(np.median(p[:, 0])), 1), a=round(float(np.median(p[:, 1])), 1), b=round(float(np.median(p[:, 2])), 1))
    out['frame'] = dict(L_mean=round(float(Lc.mean()), 1), p005=round(float(np.percentile(Lc, 0.5)), 1),
                        share_L_lt12=round(float((Lc < 12).mean()) * 100, 3), share_L_gt97=round(float((Lc > 97).mean()) * 100, 3),
                        clipped_255=round(float((rgb.max(2) >= 254).mean()) * 100, 3))
    print(json.dumps(out)); return out


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'reg': reg(*sys.argv[2:5], *(sys.argv[5:6] or [None]))
    elif c == 'expo': expo(*sys.argv[2:3])
    else: raise SystemExit(__doc__)
