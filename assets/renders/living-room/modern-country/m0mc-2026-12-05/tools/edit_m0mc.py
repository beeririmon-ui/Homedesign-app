"""edit_m0mc.py: the in-room group edits of M0-MC (E1-E3, the cushion sets), 0 tokens around the paid nano-banana-2 call.
  prep <src.png> <name> x0 y0 x1 y1        cut a 16:9 crop (canvas px) and upscale it to 2752 wide -> edits/<name>-in.png + <name>.json
  reg  <name> <return.png>                 register the return onto the upscaled crop (SIFT affine, ECC fallback), tone-match it per channel
                                           on the unchanged pixels, bring it back to canvas scale -> edits/<name>-canvas.png (RGB, the
                                           crop box only) and the stats
  paste <src.png> <name> <zone.png> <out.png> [feather]   paste the registered return into src inside zone (L, 255 = take the edit)
The scratch root is $HD_SCRATCH/m0-mc (never the repo)."""
import json, os, sys
import numpy as np, cv2

SC = os.path.join(os.environ.get('HD_SCRATCH', '/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad'), 'm0-mc', 'edits')
os.makedirs(SC, exist_ok=True)
OW = 2752


def prep(src, name, x0, y0, x1, y1):
    im = cv2.imread(src); x0, y0, x1, y1 = map(int, (x0, y0, x1, y1))
    c = im[y0:y1, x0:x1]; h = int(round(OW * c.shape[0] / c.shape[1]))
    up = cv2.resize(c, (OW, h), interpolation=cv2.INTER_LANCZOS4)
    cv2.imwrite(f'{SC}/{name}-in.png', up); cv2.imwrite(f'{SC}/{name}-in.jpg', up, [cv2.IMWRITE_JPEG_QUALITY, 93])
    json.dump(dict(src=src, box=[x0, y0, x1, y1], up=[OW, h]), open(f'{SC}/{name}.json', 'w'))
    print(json.dumps(dict(box=[x0, y0, x1, y1], aspect=round((x1 - x0) / (y1 - y0), 4), up=[OW, h])))


def reg(name, ret):
    J = json.load(open(f'{SC}/{name}.json')); a = cv2.imread(f'{SC}/{name}-in.png'); b = cv2.imread(ret)
    b = cv2.resize(b, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_AREA) if abs(b.shape[1] / b.shape[0] - a.shape[1] / a.shape[0]) < 0.01 else b
    ga, gb = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
    sift = cv2.SIFT_create(6000); ka, da = sift.detectAndCompute(ga, None); kb, db = sift.detectAndCompute(gb, None)
    mt = cv2.BFMatcher().knnMatch(db, da, k=2); good = [m for m, n in mt if m.distance < 0.75 * n.distance]
    M, inl, method = None, 0, 'sift'
    if len(good) >= 40:
        src = np.float32([kb[m.queryIdx].pt for m in good]); dst = np.float32([ka[m.trainIdx].pt for m in good])
        M, mask = cv2.estimateAffine2D(src, dst, ransacReprojThreshold=2.0, maxIters=5000); inl = int(mask.sum()) if mask is not None else 0
    if M is None or inl < 40:
        method = 'ecc'; M = np.eye(2, 3, dtype=np.float32)
        _, M = cv2.findTransformECC(ga.astype(np.float32) / 255, gb.astype(np.float32) / 255, M, cv2.MOTION_AFFINE,
                                    (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), None, 5)
        M = cv2.invertAffineTransform(M)
    w = cv2.warpAffine(b, M, (a.shape[1], a.shape[0]), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
    res = []
    if method == 'sift':
        pts = np.float32([kb[m.queryIdx].pt for m in good]); dst = np.float32([ka[m.trainIdx].pt for m in good])
        pr = (M[:, :2] @ pts.T).T + M[:, 2]; res = np.linalg.norm(pr - dst, axis=1)
    d = np.abs(w.astype(np.float32) - a.astype(np.float32)).mean(2)
    unch = d < 10
    for ch in range(3):   # tone-match per channel on the unchanged pixels (gain + offset, robust)
        x = w[..., ch][unch].astype(np.float32); y = a[..., ch][unch].astype(np.float32)
        A = np.vstack([x, np.ones_like(x)]).T; g, o = np.linalg.lstsq(A, y, rcond=None)[0]
        w[..., ch] = np.clip(w[..., ch].astype(np.float32) * g + o, 0, 255).astype(np.uint8)
    x0, y0, x1, y1 = J['box']
    back = cv2.resize(w, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    cv2.imwrite(f'{SC}/{name}-reg.png', w); cv2.imwrite(f'{SC}/{name}-canvas.png', back)
    st = dict(method=method, matches=len(good), inliers=inl, median_residual_px=round(float(np.median(res)), 3) if len(res) else None,
              unchanged_share=round(float(unch.mean()), 3), M=np.asarray(M).round(5).tolist())
    J['reg'] = st; json.dump(J, open(f'{SC}/{name}.json', 'w')); print(json.dumps(st))


def paste(src, name, zone, out, feather=3):
    J = json.load(open(f'{SC}/{name}.json')); x0, y0, x1, y1 = J['box']
    im = cv2.imread(src); e = cv2.imread(f'{SC}/{name}-canvas.png')
    z = cv2.imread(zone, cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255
    if z.shape != im.shape[:2]: raise SystemExit('zone must be canvas-sized')
    f = float(feather)
    if f > 0: z = cv2.GaussianBlur(z, (0, 0), f)
    zc = z[y0:y1, x0:x1, None]
    reg_ = im[y0:y1, x0:x1].astype(np.float32)
    im[y0:y1, x0:x1] = np.clip(e.astype(np.float32) * zc + reg_ * (1 - zc), 0, 255).astype(np.uint8)
    cv2.imwrite(out, im); print(json.dumps(dict(out=out, zone_px=int((z > 0.5).sum()))))


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'prep': prep(sys.argv[2], sys.argv[3], *map(float, sys.argv[4:8]))
    elif c == 'reg': reg(sys.argv[2], sys.argv[3])
    elif c == 'paste': paste(*sys.argv[2:6], *(sys.argv[6:7] or [3]))
    else: raise SystemExit(__doc__)
