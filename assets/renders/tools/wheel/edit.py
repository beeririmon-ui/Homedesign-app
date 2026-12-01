"""edit.py: the in-room wheel pipeline of round 1 (the M0-W cushion wheel's, generalised to any tour room).
  prep  <room> <name> <slot> x0 y0 x1 y1      crop of the room's display composite (FB16 rooms: graded, with glows) -> send/<name>.png (x2.0-2.7, 2560 wide)
  reg   <name>                                 the nano return registered on the crop (SIFT affine) and tone-fitted -> ret/<name>-reg.npz
  cut   <name> [json opts]                     the option's layer + shadow (canvas size), solved against the compose formula
  verify <name>                                RND2, fidelity, pasted test, frames and x1/x2 crops
Everything in the scratch; the repo is read only here."""
import json, os, sys, hashlib
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from room import Room, F, apply_grade, inv_grade, screen, WR, REPO  # noqa
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
rd = lambda p, m='RGB': np.asarray(Image.open(p).convert(m))
J = lambda p: json.load(open(p))
SEND_W = 2560


def meta_path(name):
    return f'{WR}/send/{name}.json'


def room_cache(key):
    p = f'{WR}/rooms/{key}/default.npz'
    r = Room(key).load()
    if not os.path.exists(p):
        pre, disp = r.compose()
        np.savez_compressed(p, pre=pre, disp=disp)
    z = np.load(p)
    return r, z['pre'], z['disp']


def prep(key, name, slot, x0, y0, x1, y1):
    r, pre, disp = room_cache(key)
    x0, y0, x1, y1 = map(int, (x0, y0, x1, y1))
    crop = disp[y0:y1, x0:x1]
    s = SEND_W / (x1 - x0)
    big = cv2.resize(crop, (SEND_W, int(round((y1 - y0) * s))), interpolation=cv2.INTER_LANCZOS4)
    os.makedirs(f'{WR}/send', exist_ok=True)
    Image.fromarray(crop).save(f'{WR}/send/{name}-crop.png')
    Image.fromarray(big).save(f'{WR}/send/{name}.png')
    m = dict(room=key, name=name, slot=slot, crop=[x0, y0, x1, y1], scale=round(s, 4), sent_px=[big.shape[1], big.shape[0]],
             sha256=hashlib.sha256(open(f'{WR}/send/{name}.png', 'rb').read()).hexdigest(), source='the room display composite (site compose' + (', FB16 grade and glows)' if r.fb16 else ')'))
    json.dump(m, open(meta_path(name), 'w'), indent=1)
    print(json.dumps(m))


def sift_affine(src, dst, nfeat=15000):
    g = lambda im: cv2.cvtColor((np.clip(im, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    sift = cv2.SIFT_create(nfeatures=nfeat, contrastThreshold=0.02)
    k1, d1 = sift.detectAndCompute(g(src), None)
    k2, d2 = sift.detectAndCompute(g(dst), None)
    m = cv2.BFMatcher(cv2.NORM_L2).knnMatch(d1, d2, k=2)
    good = [a for a, b in m if a.distance < 0.72 * b.distance]
    p1 = np.float32([k1[a.queryIdx].pt for a in good]); p2 = np.float32([k2[a.trainIdx].pt for a in good])
    A, inl = cv2.estimateAffine2D(p1, p2, method=cv2.RANSAC, ransacReprojThreshold=1.5, maxIters=8000, confidence=0.999)
    inl = inl.ravel().astype(bool)
    res = np.linalg.norm((p1[inl] @ A[:, :2].T + A[:, 2]) - p2[inl], axis=1)
    return A, dict(matches=len(good), inliers=int(inl.sum()), residual_px_median=round(float(np.median(res)), 3),
                   residual_px_p90=round(float(np.percentile(res, 90)), 3), A=[[round(float(v), 6) for v in r_] for r_ in A])


def ecc_affine(ret, big, sift_rec):
    """low-texture crops (a plaster wall): the prior of nano's 2K return (the sent frame scaled to the return's width), refined
    by ECC (affine) on the gray images at 1/2 size"""
    sx = big.shape[1] / ret.shape[1]
    A0 = np.float32([[sx, 0, 0], [0, sx, (big.shape[0] - ret.shape[0] * sx) / 2]])
    g = lambda im: cv2.GaussianBlur(cv2.cvtColor((np.clip(im, 0, 1) * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY), (0, 0), 1.5).astype(np.float32)
    q = 0.5
    src = cv2.resize(g(ret), None, fx=q, fy=q, interpolation=cv2.INTER_AREA)
    dst = cv2.resize(g(big), None, fx=q, fy=q, interpolation=cv2.INTER_AREA)
    # ECC wants the warp from dst to src (inverse map): start from the inverse of A0 at this scale
    Ai = cv2.invertAffineTransform(A0); Ai[:, 2] *= q
    warp = Ai.astype(np.float32)
    try:
        cc, warp = cv2.findTransformECC(dst, src, warp, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-6), None, 5)
    except cv2.error as e:
        cc = None
    warp[:, 2] /= q
    A = cv2.invertAffineTransform(warp)
    return A, dict(method='ecc (SIFT had %d inliers)' % sift_rec['inliers'], ecc_cc=None if cc is None else round(float(cc), 4),
                   A=[[round(float(v), 6) for v in r_] for r_ in A], prior=[[round(float(v), 6) for v in r_] for r_ in A0])


def tone_fit(src, ref, mask, iters=3):
    out = src.copy(); rec = []
    for c in range(3):
        mm = mask.copy(); a, b = 1.0, 0.0
        for _ in range(iters):
            x, y = src[..., c][mm], ref[..., c][mm]
            if len(x) < 1000:
                break
            lo, hi = np.percentile(x, [5, 95])
            if hi - lo > 0.15:
                a, b = np.polyfit(x, y, 1)
            if hi - lo <= 0.15 or not (0.85 < a < 1.15):
                a, b = 1.0, float(np.median(y - x))          # a narrow range: an offset only (no runaway gain)
            rr = np.abs(a * src[..., c] + b - ref[..., c])
            mm = mask & (rr < max(2.5 * float(np.median(rr[mm])), 0.01))
        out[..., c] = a * src[..., c] + b
        rec.append([round(float(a), 4), round(float(b), 4)])
    return np.clip(out, 0, 1), rec


def reg(name, ret_file=None):
    m = J(meta_path(name))
    crop = rd(f'{WR}/send/{name}-crop.png').astype(np.float32) / 255
    big = rd(f'{WR}/send/{name}.png').astype(np.float32) / 255
    ret = rd(ret_file or f'{WR}/ret/{name}.jpg').astype(np.float32) / 255
    A, rec = sift_affine(ret, big)
    if rec['inliers'] < 40:
        A, rec = ecc_affine(ret, big, rec)
    ch, cw = crop.shape[:2]
    w2 = cv2.warpAffine(ret, A, (big.shape[1], big.shape[0]), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    w1 = cv2.resize(w2, (cw, ch), interpolation=cv2.INTER_AREA)
    d = np.abs(cv2.GaussianBlur(w1, (0, 0), 2.0) - cv2.GaussianBlur(crop, (0, 0), 2.0)).max(2)
    w1, tone = tone_fit(w1, crop, d < 0.05)
    d = np.abs(cv2.GaussianBlur(w1, (0, 0), 2.0) - cv2.GaussianBlur(crop, (0, 0), 2.0)).max(2)
    rec.update(tone_gain_offset=tone, unchanged_share=round(float((d < 0.04).mean()), 3), returned_px=list(ret.shape[1::-1]),
               mean_abs_diff_unchanged=round(float(np.abs(w1 - crop)[d < 0.04].mean() * 255), 2))
    np.savez_compressed(f'{WR}/ret/{name}-reg.npz', w1=(w1 * 255).astype(np.float32), A=A)
    Image.fromarray(np.rint(w1 * 255).astype(np.uint8)).save(f'{WR}/ret/{name}-reg.png')
    m['registration'] = rec
    json.dump(m, open(meta_path(name), 'w'), indent=1)
    print(json.dumps(rec))


# ------------------------------------------------------------------------------------------------ cut
def unscreen(img, q):
    """img = screen(x, q) -> x (float, 0-255)"""
    return 255.0 - (255.0 - img) / np.maximum(1.0 - q, 1e-3)


def to_pre(r, disp_f, glow_imgs=None):
    """a display-space image (float 0-255, canvas-size or crop with the same offset handled by the caller) -> pre-grade"""
    if not r.fb16:
        return disp_f
    x = disp_f.astype(np.float64)
    gl = glow_imgs if glow_imgs is not None else r.glow_imgs
    for g, q in reversed(list(zip(r.glows, gl))):
        if q is None:
            continue
        q = q.astype(np.float64) / 255.0
        x = x / np.maximum(q, 1e-3) if g['blend'] == 'multiply' else unscreen(x, q)
    return inv_grade(np.clip(x, 0, 255), r.grade)


def stack_parts(r, i, newL=None):
    """for row i: below (composite of the rows under it, its own shadow not applied), G and K of the rows above (out = mix G + K),
    keep of the other rows' alphas (lights are x keep)"""
    H, W = r.base.shape[:2]
    below = F.compose(r.base, r.layers[:i], ()).astype(np.float64)
    above = r.layers[i + 1:]
    z0 = F.compose(np.zeros((H, W, 3), np.uint8), above, ()).astype(np.float64)
    z1 = F.compose(np.full((H, W, 3), 255, np.uint8), above, ()).astype(np.float64)
    G = (z1 - z0) / 255.0
    keep = np.ones((H, W))
    for j, (L, S) in enumerate(r.layers):
        if j != i:
            keep *= 1 - L[..., 3] / 255.0
    return below, G, z0, keep


def light_total(r, keep, light_swap=None):
    acc = np.zeros(r.base.shape, np.float64)
    for k, Lt in enumerate(r.lights):
        Lt = (light_swap or {}).get(k, Lt)
        if Lt is None:
            continue
        Lm = Lt.astype(np.float64) / 255.0 * keep[..., None]
        acc = 1 - (1 - acc) * (1 - Lm)
    return acc


def product_mask(E, B, zone, t_hi=0.10, t_lo=0.045, close=7, min_frac=0.02, keep_largest=0):
    """the new product in the registered edit E (crop, 0-1) against the crop of the room without the slot B, inside zone (bool)"""
    d = np.abs(cv2.GaussianBlur(E, (0, 0), 1.2) - cv2.GaussianBlur(B, (0, 0), 1.2)).max(2)
    hi = (d > t_hi) & zone
    lo = (d > t_lo) & zone
    # hysteresis: low pixels connected to high ones
    n, lb = cv2.connectedComponents(lo.astype(np.uint8), 8)
    keepl = np.unique(lb[hi]); keepl = keepl[keepl > 0]
    m = np.isin(lb, keepl)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close, close)))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m, 8)
    areas = st[1:, cv2.CC_STAT_AREA]
    if len(areas) == 0:
        return m.astype(bool), d
    order = np.argsort(-areas) + 1
    out = np.zeros_like(m)
    for j, k in enumerate(order):
        if (keep_largest and j >= keep_largest) or st[k, cv2.CC_STAT_AREA] < min_frac * areas.max():
            continue
        out[lb == k] = 1
    ff = out.copy(); cv2.floodFill(ff, None, (0, 0), 1); out = out | (1 - ff)
    return out.astype(bool), d


def cut(name, opts):
    m = J(meta_path(name))
    r, pre, disp = room_cache(m['room'])
    H, W = pre.shape[:2]
    x0, y0, x1, y1 = m['crop']
    rows = r.idx(m['slot'])
    i = rows[opts.get('row', 0)]
    La, Sa = r.layers[i]
    E = np.load(opts.get('reg_file') or f'{WR}/ret/{name}-reg.npz')['w1'].astype(np.float64)          # display space, crop
    # FB16: a lamp's glow goes with its default option only (the site): 'glow_off' drops those glows for this option
    goff = set(int(k) for k in opts.get('glow_off', []))
    gl_imgs = [None if k in goff else g for k, g in enumerate(getattr(r, 'glow_imgs', []))]
    # the room without the slot (display), for the mask and the shadow ratio
    pre_wo, disp_wo = r.compose(drop=(i,), glow_swap={k: None for k in goff} if goff else None)
    Bc = disp_wo[y0:y1, x0:x1].astype(np.float64)
    zone = np.zeros((y1 - y0, x1 - x0), bool)
    zl = opts['zone'] if isinstance(opts['zone'][0], list) else [opts['zone']]
    for zx0, zy0, zx1, zy1 in zl:
        zone[max(0, zy0 - y0):zy1 - y0, max(0, zx0 - x0):zx1 - x0] = True
    if opts.get('mask_file'):
        core = rd(opts['mask_file'], 'L')[y0:y1, x0:x1] > 127
        d = None
    else:
        core, d = product_mask(E / 255, Bc / 255, zone, opts.get('t_hi', 0.10), opts.get('t_lo', 0.045), opts.get('close', 7), keep_largest=opts.get('keep_largest', 0))
    refit_rec = []
    if opts.get('refit'):
        # the recorded refit BEFORE the solve: each piece (the core inside its box) scaled about its centre and moved to its target, over the
        # room without the slot; the edit's contact darkening (darker only, within the influence) moves with it
        Y_ = lambda x: x @ np.array([0.2126, 0.7152, 0.0722])
        R_inf0 = opts.get('influence', 60)
        dco = cv2.distanceTransform((~core).astype(np.uint8), cv2.DIST_L2, 5)
        ratio0 = np.clip((Y_(E) + 2) / (Y_(Bc) + 2), 0.3, 1.0)
        ratio0 = np.where((dco <= R_inf0) & ~core, ratio0, 1.0)
        En = Bc.copy(); coren = np.zeros_like(core); rat = np.ones(core.shape)
        for rf in opts['refit']:
            bx0, by0, bx1, by1 = [v - o for v, o in zip(rf['bbox'], (x0, y0, x0, y0))]
            pad = 30
            zb = np.zeros(core.shape, np.float32); zb[max(by0 - pad, 0):by1 + pad, max(bx0 - pad, 0):bx1 + pad] = 1
            s_ = rf['height'] / (by1 - by0 + 1); cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
            tx, ty = rf['center'][0] - x0, rf['center'][1] - y0
            M = np.float32([[s_, 0, tx - s_ * cx], [0, s_, ty - s_ * cy]])
            ca = cv2.GaussianBlur((core & (zb > 0)).astype(np.float32), (0, 0), 0.6)
            prem = np.concatenate([E * ca[..., None], ca[..., None]], 2).astype(np.float32)
            wp = cv2.warpAffine(prem, M, (core.shape[1], core.shape[0]), flags=cv2.INTER_AREA if s_ < 1 else cv2.INTER_CUBIC, borderValue=0)
            if s_ < 0.9:   # the downscale sharpens: give back the edge spread of the edit (and of the plate)
                wp = cv2.GaussianBlur(wp, (0, 0), 0.45)
            wa = np.clip(wp[..., 3], 0, 1)
            En = En * (1 - wa[..., None]) + wp[..., :3]
            coren |= wa > 0.5
            rw = cv2.warpAffine((1 - ratio0) * zb, M, (core.shape[1], core.shape[0]), flags=cv2.INTER_LINEAR, borderValue=0)
            rat = np.minimum(rat, 1 - rw)
            refit_rec.append(dict(piece_bbox=rf['bbox'], scale=round(float(s_), 4), from_centre=[round(float(cx + x0), 1), round(float(cy + y0), 1)],
                                  to_centre=rf['center'], matrix_canvas=[[round(float(M[0, 0]), 4), 0.0, round(float(M[0, 2] + x0 - s_ * x0), 2)], [0.0, round(float(M[1, 1]), 4), round(float(M[1, 2] + y0 - s_ * y0), 2)]]))
        E = np.where(coren[..., None], En, Bc * rat[..., None])
        core = coren
    fillR = None
    if opts.get('fill'):
        # a layer below has a hole under the old product (it was cut with the product standing on it): where the old product was and the new
        # one is not, below y_min, the room is copied from the same rows dx px aside (outside the old footprint), in the edit's place
        f = opts['fill']
        if f.get('layer_hole'):     # the hole in that layer: its alpha closed (a wide ellipse) minus its alpha
            ah = r.layers[r.idx(f['layer_hole'])[0]][0][..., 3] > 0
            k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, tuple(f.get('close', (61, 25))))
            hole = (cv2.morphologyEx(ah.astype(np.uint8), cv2.MORPH_CLOSE, k) > 0) & ~ah
            hole = hole[y0:y1, x0:x1]
        else:
            yy = (np.arange(y1 - y0)[:, None] + y0) * np.ones((1, x1 - x0))
            hole = cv2.dilate((La[y0:y1, x0:x1, 3] > 0).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & (yy >= f['y_min'])
        fillR = hole & ~cv2.dilate(core.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & zone
        src = np.roll(Bc, -int(f['dx']), axis=1)
        E = np.where(fillR[..., None], src, E)
    if opts.get('erode_core'):
        core = cv2.erode(core.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=opts['erode_core']).astype(bool)
    # alpha: the product opaque, a fringe of the edit's own room (fr0 px opaque, then a ramp to fr1), and the old product's area (revealed: from the edit)
    fr0, fr1 = opts.get('fringe', (2, 6))
    dout = cv2.distanceTransform((~core).astype(np.uint8), cv2.DIST_L2, 5)
    a_prod = np.clip((fr1 - dout) / max(fr1 - fr0, 1e-3), 0, 1)
    a_old = La[y0:y1, x0:x1, 3].astype(np.float64) / 255.0
    a_rev = np.where(opts.get('reveal', True), a_old, 0)
    a = np.maximum(a_prod, a_rev) * zone_soft(zone, 3)
    if opts.get('soften'):      # the silhouette's edge spread to the plate's (the pasted test's SHARP)
        a = np.clip(cv2.GaussianBlur(a, (0, 0), opts['soften']), 0, 1)
    if fillR is not None:
        a = np.maximum(a, np.clip(cv2.GaussianBlur(cv2.dilate(fillR.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 1.2), 0, 1))
    if opts.get('alpha_extra_file'):    # a light baked into the layer (a lamp's halo the site cannot swap as a light): its own alpha
        a = np.maximum(a, np.load(opts['alpha_extra_file'])['a'][y0:y1, x0:x1].astype(np.float64))
    # target in pre-grade space
    Ep = np.zeros((H, W, 3)); Ep[y0:y1, x0:x1] = E
    Tpre_c = to_pre(r, np.where(np.pad(np.ones((y1 - y0, x1 - x0), bool), ((y0, H - y1), (x0, W - x1)))[..., None], Ep, disp_wo.astype(np.float64) if goff else disp.astype(np.float64)),
                    glow_imgs=gl_imgs if goff else None)[y0:y1, x0:x1]
    below, G, K, keep_o = stack_parts(r, i)
    sl = (slice(y0, y1), slice(x0, x1))
    below, G, K, keep_o = below[sl], G[sl], K[sl], keep_o[sl]
    # the shadow: luma(edit) / luma(room without the slot), pre-grade, darker only, low-passed, within the zone of influence, neutral
    Bpre_c = pre_wo[sl].astype(np.float64)
    Y = lambda x: x @ np.array([0.2126, 0.7152, 0.0722])
    ratio = (Y(Tpre_c) + 2) / (Y(Bpre_c) + 2)
    R_inf = opts.get('influence', 60)
    zin = (dout <= R_inf) & ~core & zone
    ratio = np.where(zin, ratio, 1.0)
    ratio = cv2.GaussianBlur(ratio, (0, 0), opts.get('shadow_sigma', 2.5))
    ratio = np.clip(ratio, opts.get('shadow_min', 0.35), 1.0)
    ratio = np.where(ratio > opts.get('shadow_floor', 0.975), 1.0, ratio)
    fade = np.clip((R_inf - dout) / (0.35 * R_inf), 0, 1) * zone_soft(zone, 6)
    Sv = 1 - (1 - ratio) * fade
    if not opts.get('shadow', True):
        Sv = np.ones_like(Sv)
    S8 = np.clip(np.rint(Sv * 255), 0, 255)
    # light (x keep, with the new alpha) and the mix the target needs
    lights_sw = opts.get('light_swap_files') or {}
    lsw = {int(k): (rd(v) if v else None) for k, v in lights_sw.items()}
    keep = keep_o * (1 - a)
    rr = Room.__new__(Room); rr.lights = [x[sl] for x in r.lights]; rr.base = r.base[sl]
    Lt = light_total(rr, keep, {k: (v[sl] if v is not None else None) for k, v in lsw.items()})
    target = 255.0 - (255.0 - Tpre_c) / np.maximum(1 - Lt, 1e-3)
    mix = np.where(G > 0.05, (target - K) / np.maximum(G, 0.05), Tpre_c)
    if opts.get('solve_above', True) is False:      # a moved piece: the layers above (a leaf shadow) fall on it as they fall on the wall
        mix = target
    bS = F.rhu(below * S8[..., None] / 255.0)
    aa = a[..., None]
    rgb = np.where(aa > 0.08, (mix - bS * (1 - aa)) / np.maximum(aa, 0.08), Tpre_c)
    rgb = np.clip(rgb, 0, 255)
    # write the canvas-size files
    Lyr = np.zeros((H, W, 4), np.uint8)
    A8 = np.clip(np.rint(a * 255), 0, 255).astype(np.uint8)
    Lyr[y0:y1, x0:x1, :3] = np.where(A8[..., None] > 0, np.rint(rgb), 0).astype(np.uint8)
    Lyr[y0:y1, x0:x1, 3] = A8
    Sh = np.full((H, W, 3), 255, np.uint8)
    Sh[y0:y1, x0:x1] = np.repeat(S8[..., None], 3, 2).astype(np.uint8)
    od = f'{WR}/rooms/{m["room"]}/opt'
    os.makedirs(od, exist_ok=True)
    Image.fromarray(Lyr, 'RGBA').save(f'{od}/{name}-layer.png')
    Image.fromarray(Sh).save(f'{od}/{name}-shadow.png')
    Cfull = np.zeros((H, W), np.uint8); Cfull[y0:y1, x0:x1] = core.astype(np.uint8) * 255
    Image.fromarray(Cfull).save(f'{od}/{name}-core.png')
    ys, xs = np.nonzero(core)
    rec = dict(row=i, refit=refit_rec, core_px=int(core.sum()), core_bbox_canvas=[int(xs.min() + x0), int(ys.min() + y0), int(xs.max() + x0), int(ys.max() + y0)] if len(xs) else None,
               alpha_px=int((A8 > 0).sum()), alpha_255_px=int((A8 == 255).sum()), shadow_px=int((S8 < 255).sum()), opts=opts)
    m['cut'] = rec
    json.dump(m, open(meta_path(name), 'w'), indent=1)
    print(json.dumps(rec))


def zone_soft(zone, px):
    d = cv2.distanceTransform(zone.astype(np.uint8), cv2.DIST_L2, 5)
    return np.clip(d / px, 0, 1)


# ------------------------------------------------------------------------------------------------ verify
def verify(name, light_swap_files=None, glow_swap_files=None, extra=None):
    m = J(meta_path(name))
    r, pre, disp = room_cache(m['room'])
    i = m['cut']['row']
    od = f'{WR}/rooms/{m["room"]}/opt'
    L = rd(f'{od}/{name}-layer.png', 'RGBA'); S = rd(f'{od}/{name}-shadow.png')
    lsw = {int(k): (rd(v) if v else None) for k, v in (light_swap_files or {}).items()}
    gsw = {int(k): (rd(v) if v else None) for k, v in (glow_swap_files or {}).items()}
    pre2, disp2 = r.compose(swap={i: (L, S)}, light_swap=lsw, glow_swap=gsw)
    La, Sa = r.layers[i]
    reg_new = (L[..., 3] > 0) | (S < 255).any(2)
    reg_old = (La[..., 3] > 0) | (Sa < 255).any(2)
    for k, v in lsw.items():
        reg_new |= (v if v is not None else r.lights[k]).max(2) > 0
        reg_old |= r.lights[k].max(2) > 0
    for k, v in gsw.items():
        reg_new |= (v if v is not None else r.glow_imgs[k]).max(2) > 0
        reg_old |= r.glow_imgs[k].max(2) > 0
    dif = (pre2 != pre).any(2); difd = (disp2 != disp).any(2)
    _, disp_wo = r.compose(drop=(i,))
    x0, y0, x1, y1 = m['crop']
    E = np.load(f'{WR}/ret/{name}-reg.npz')['w1']
    core = rd(f'{od}/{name}-core.png', 'L')[y0:y1, x0:x1] > 127
    dd = np.abs(disp2[y0:y1, x0:x1].astype(np.float64) - E).max(2)
    corei = cv2.erode(core.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    hide = (disp_wo != disp2).any(2)
    rec = dict(rnd2=dict(pre_changed_px=int(dif.sum()), pre_changed_outside_regions_px=int((dif & ~(reg_new | reg_old)).sum()),
                         disp_changed_px=int(difd.sum()), disp_changed_outside_regions_px=int((difd & ~(reg_new | reg_old)).sum()),
                         hide_option_changed_outside_its_region_px=int((hide & ~reg_new & ~reg_old).sum())),
               fidelity_to_edit_core=dict(px=int(corei.sum()), mean=round(float(dd[corei].mean()), 2) if corei.any() else None,
                                          p99=round(float(np.percentile(dd[corei], 99)), 1) if corei.any() else None),
               fidelity_ring_0_8px=None)
    ring = cv2.dilate(core.astype(np.uint8), np.ones((17, 17), np.uint8)).astype(bool) & ~core
    rec['fidelity_ring_0_8px'] = dict(mean=round(float(dd[ring].mean()), 2), p99=round(float(np.percentile(dd[ring], 99)), 1))
    # the pasted test on the option's layer (pre-grade stack, the site's formula)
    import pasted_test as P
    lays = [(L, S) if j == i else l for j, l in enumerate(r.layers)]
    st = dict(key=r.key, frame_box=r.frame_box, entries=[dict(name=x['slot'], slot=x['slot'], product=x.get('product')) for x in r.rows])
    st0 = json.loads(json.dumps(st))
    st['entries'][i] = dict(name=m['slot'], slot=m['slot'], product=(extra or {}).get('product', m['slot']))
    opts_pt = extra or {}
    lights = [lsw.get(k, l) for k, l in enumerate(r.lights)]
    lights = [x for x in lights if x is not None]
    try:
        rows = P.run_test(st, r.base, [lays[i]] if False else lays, lights, label=name)
        row = [x for x in rows['rows'] if x.get('layer') == m['slot']]
        rec['pasted'] = {k: v for k, v in row[0].items() if k not in ('sigma',)} if row else None
        base_rows = [x for x in P.run_test(st0, r.base, r.layers, r.lights, label='default')['rows'] if x.get('layer') == m['slot']] if opts_pt.get('default_too') else []
        if base_rows:
            rec['pasted_default'] = {k: v for k, v in base_rows[0].items() if k not in ('sigma',)}
    except Exception as e:  # noqa
        rec['pasted'] = dict(error=str(e)[:200])
    od2 = f'{WR}/rooms/{m["room"]}/frames'
    os.makedirs(od2, exist_ok=True)
    Image.fromarray(r.frame(disp2)).save(f'{od2}/{name}-frame.png')
    np.savez_compressed(f'{od2}/{name}-canvas.npz', pre=pre2, disp=disp2)
    m['verify'] = rec
    json.dump(m, open(meta_path(name), 'w'), indent=1)
    print(json.dumps(rec, default=str)[:3000])


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'prep':
        prep(sys.argv[2], sys.argv[3], sys.argv[4], *sys.argv[5:9])
    elif cmd == 'reg':
        reg(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    elif cmd == 'cut':
        cut(sys.argv[2], json.loads(sys.argv[3]) if len(sys.argv) > 3 else {})
    elif cmd == 'verify':
        o = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
        verify(sys.argv[2], o.get('light_swap'), o.get('glow_swap'), o)
