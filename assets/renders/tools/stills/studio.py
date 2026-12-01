"""studio.py: the FB20 studio post, FB29 version (0 tokens): no halo, no feathered rim, the product whole.
The FB20 post kept the raw backdrop for 12-40 px round the product and laid a flat field beyond: where the raw backdrop near the
product was lighter than the field (a bloom round a lit lamp, the model's rim light round a textile) that band read as a light halo.
Here the backdrop is rebuilt everywhere from its own low-pass, DARKER ONLY against the field (the contact shadow stays, no light is
added), the grain is one synthetic field, and the product's anti-aliased edge is un-mixed from the old backdrop and re-mixed over the
new one (no light line, no feather: the edge keeps its own sharpness).
  python3.12 -I studio.py recut <in.png> <out.png>            an FB20 still (already balanced and framed): de-halo only
  python3.12 -I studio.py raw <raw> <out.png> [kind] [fill]    a new return: balance, de-halo, reframe to the FB20 square"""
import json, os, sys
import numpy as np, cv2
from PIL import Image
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
TARGET_LAB = np.array([92.0, 1.0, 7.0], np.float32)
lab = lambda rgb: cv2.cvtColor(np.clip(rgb, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab)
lab2rgb = lambda L: cv2.cvtColor(L.astype(np.float32), cv2.COLOR_Lab2RGB)
to_lin = lambda s: np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4)
to_srgb = lambda l: np.where(np.clip(l, 0, None) <= 0.0031308, l * 12.92, 1.055 * np.clip(l, 0, None) ** (1 / 2.4) - 0.055)
TARGET_RGB = lab2rgb(TARGET_LAB[None, None])[0, 0]
TARGET_LIN = to_lin(TARGET_RGB)
YW = np.array([0.2126, 0.7152, 0.0722], np.float32)


def load(p):
    return np.asarray(Image.open(p).convert('RGB')).astype(np.float32) / 255


def save(p, rgb):
    Image.fromarray(np.clip(np.rint(rgb * 255), 0, 255).astype(np.uint8)).save(p, optimize=True)


def nconv(x, w, s):
    num = cv2.GaussianBlur(x * w[..., None] if x.ndim == 3 else x * w, (0, 0), s)
    den = cv2.GaussianBlur(w, (0, 0), s)
    return num / np.maximum(den[..., None] if x.ndim == 3 else den, 1e-5)


def product_mask(rgb, t_d=3.2, t_tex=2.0, sig=40, protect=None):
    """the product against a smooth backdrop model (normalised convolution of the backdrop, 4 passes), at full resolution"""
    h, w = rgb.shape[:2]
    L = lab(rgb)
    wgt = np.zeros((h, w), np.float32); b = max(8, w // 28)
    wgt[:b], wgt[-b:], wgt[:, :b], wgt[:, -b:] = 1, 1, 1, 1
    tex = np.sqrt(np.clip(cv2.GaussianBlur(L[..., 0] ** 2, (0, 0), 2) - cv2.GaussianBlur(L[..., 0], (0, 0), 2) ** 2, 0, None))
    for _ in range(5):
        B = nconv(L, wgt, sig)
        d = np.sqrt((0.15 * (L[..., 0] - B[..., 0])) ** 2 + (L[..., 1] - B[..., 1]) ** 2 + (L[..., 2] - B[..., 2]) ** 2)
        prod = (d > t_d) | (tex > t_tex) | (L[..., 0] < B[..., 0] - 30)
        wgt = (~cv2.dilate(prod.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)).astype(np.float32)
    m = cv2.morphologyEx(prod.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] > 0.004 * m.size:
            keep[lb == i] = 1
    if protect is not None:
        keep |= protect.astype(np.uint8)
    ff = keep.copy(); ff = np.pad(ff, 1); cv2.floodFill(ff, None, (0, 0), 1); keep = keep | (1 - ff[1:-1, 1:-1])
    return keep.astype(bool), B


def refine(rgb, m):
    """GrabCut on a band of +-6 px round the coarse mask: the product's true edge"""
    img = np.clip(rgb * 255, 0, 255).astype(np.uint8)
    gc = np.full(m.shape, cv2.GC_BGD, np.uint8)
    inner = cv2.erode(m.astype(np.uint8), np.ones((13, 13), np.uint8)).astype(bool)
    outer = cv2.dilate(m.astype(np.uint8), np.ones((13, 13), np.uint8)).astype(bool)
    gc[outer] = cv2.GC_PR_BGD; gc[m] = cv2.GC_PR_FGD; gc[inner] = cv2.GC_FGD
    bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    try:
        cv2.grabCut(img, gc, None, bg, fg, 4, cv2.GC_INIT_WITH_MASK)
        r = (gc == cv2.GC_FGD) | (gc == cv2.GC_PR_FGD)
    except cv2.error:
        r = m
    r = cv2.morphologyEx(r.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(r, 8)
    keep = np.zeros_like(r)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] > 0.004 * r.size:
            keep[lb == i] = 1
    ff = np.pad(keep.copy(), 1); cv2.floodFill(ff, None, (0, 0), 1); keep = keep | (1 - ff[1:-1, 1:-1])
    return keep.astype(bool)


def dehalo(rgb, m, field_lin=None, grain_seed=7, t_px=(10, 70), sig=3.0, edge_band=2.5, alpha=None):
    """rgb: sRGB 0-1 (balanced); m: product mask. -> new image: backdrop rebuilt darker-only, edge re-mixed. Returns (out, rec)"""
    h, w = rgb.shape[:2]
    lin = to_lin(rgb)
    k = max(h, w) / 1024
    bgw = (~cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)).astype(np.float32)
    if field_lin is None:
        dist0 = cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5)
        far = (dist0 > 120 * k) & (bgw > 0)
        field_lin = np.median(lin[far], 0) if far.sum() > 1000 else TARGET_LIN
    field_lin = np.asarray(field_lin, np.float32)
    Yf = float(field_lin @ YW)
    # the backdrop's low-pass (product pixels filled from around), as a luminance ratio to the field: darker only
    LP = nconv(lin, bgw, sig * k)
    for _ in range(4):
        LP2 = cv2.GaussianBlur(LP, (0, 0), 6 * sig * k)
        LP = np.where(bgw[..., None] > 0, LP, LP2)
    R = np.clip((LP @ YW) / Yf, 0.15, 1.0)                                 # never lighter than the field: no halo
    dist = cv2.distanceTransform((~m).astype(np.uint8), cv2.DIST_L2, 5) / k
    t = np.clip((dist - t_px[0]) / t_px[1], 0, 1); t = t * t * (3 - 2 * t)
    shade = R ** (1 - t)                                                    # the contact shadow near, the even field far
    bg_new = field_lin[None, None] * shade[..., None]
    # the edge: un-mix the old backdrop (its low-pass, unclamped) and re-mix over the new one
    din = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5)
    band = m & (din <= edge_band * k + 0.5)
    inner = m & (din > edge_band * k + 0.5)
    Fg = nconv(lin, inner.astype(np.float32), 2.5 * k)
    Bo = LP
    num = ((lin - Bo) * (Fg - Bo)).sum(-1); den = ((Fg - Bo) ** 2).sum(-1)
    a = np.where(den > 4e-4, np.clip(num / np.maximum(den, 1e-6), 0, 1), np.clip(din / (edge_band * k + 0.5), 0, 1))
    a = np.where(band, a, m.astype(np.float32))
    if alpha is not None:          # a matte from the background removal: the product's own soft edge, nothing estimated
        a = alpha.astype(np.float32)
        m = a > 0.02
    fg_part = lin - (1 - a)[..., None] * Bo                                 # = a Fg (the product's share of the pixel)
    out_lin = np.where(m[..., None], fg_part + (1 - a)[..., None] * bg_new, bg_new)
    # one grain field over the backdrop (the product keeps its own)
    rng = np.random.default_rng(grain_seed)
    g = rng.normal(0, 0.9 / 255, (h, w, 1)).astype(np.float32)
    out = np.clip(to_srgb(out_lin), 0, 1)
    out = np.where(m[..., None], out, np.clip(out + g, 0, 1))
    # measures: the ring 3-40 px out, lighter than the field?
    ring = (dist > 3) & (dist < 40)
    Lo, Lf = lab(out)[..., 0], float(lab(to_srgb(field_lin)[None, None])[0, 0, 0])
    Lr = lab(rgb)[..., 0]
    rec = dict(field_lab=[round(float(v), 2) for v in lab(to_srgb(field_lin)[None, None])[0, 0]],
               ring_L_p99_before=round(float(np.percentile(Lr[ring], 99)), 2), ring_L_p99_after=round(float(np.percentile(Lo[ring], 99)), 2),
               ring_px_lighter_than_field_by_1L_before=int((Lr[ring] > Lf + 1).sum()), ring_px_lighter_than_field_by_1L_after=int((Lo[ring] > Lf + 1).sum()),
               edge_band_px=int(band.sum()))
    return out, rec


def balance(rgb, m, kind='flat'):
    lin = to_lin(rgb)
    bg = ~cv2.dilate(m.astype(np.uint8), np.ones((31, 31), np.uint8)).astype(bool)
    Lb = lab(rgb)[..., 0]
    sel = bg & (Lb >= np.percentile(Lb[bg], 40))
    c_ref = np.median(lin[sel], 0)
    g = TARGET_LIN / c_ref
    if kind == 'lamp':
        g = np.full(3, float(TARGET_LIN @ YW) / float(c_ref @ YW), np.float32)
    lin_g = lin * g
    Y = np.maximum(lin_g @ YW, 1e-6)
    Ys = np.where(Y > 0.82, 0.82 + 0.18 * (1 - np.exp(-(Y - 0.82) / 0.18)), Y)
    lin_g = lin_g * (Ys / Y)[..., None]
    lin_g = lin_g / np.maximum(1.0, lin_g.max(-1, keepdims=True))
    return to_srgb(lin_g), [round(float(v), 4) for v in g]


def reframe(rgb, m, fill=0.72, kind='flat', size=1024, field=None):
    h, w = rgb.shape[:2]
    ys, xs = np.nonzero(m)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    if kind == 'pendant':
        rw = m.sum(1); rows = np.nonzero(rw > 0.3 * rw.max())[0]          # the shade's rows (not the cord)
        cols = np.nonzero(m[rows].any(0))[0]
        x0, x1, y0, y1 = cols.min(), cols.max(), rows.min(), rows.max()
        s = fill * size / (x1 - x0); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        M = np.float32([[s, 0, size / 2 - s * cx], [0, s, min(0.0, size / 2 - s * cy)]])
    else:
        s = fill * size / max(x1 - x0, y1 - y0); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        M = np.float32([[s, 0, size / 2 - s * cx], [0, s, size / 2 - s * cy]])
    bv = [float(v) for v in (field if field is not None else TARGET_RGB)]
    o = cv2.warpAffine(rgb.astype(np.float32), M, (size, size), flags=cv2.INTER_AREA if s < 1 else cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_CONSTANT, borderValue=bv)
    mo = cv2.warpAffine(m.astype(np.uint8), M, (size, size), flags=cv2.INTER_NEAREST, borderValue=0).astype(bool)
    global LAST_M, LAST_FLAGS
    LAST_M, LAST_FLAGS = M, (cv2.INTER_AREA if s < 1 else cv2.INTER_LANCZOS4)
    return np.clip(o, 0, 1), mo, dict(scale=round(float(s), 4), bbox_raw=[int(x0), int(y0), int(x1), int(y1)])


def stats(o, mo):
    L = lab(o)
    bgm = ~cv2.dilate(mo.astype(np.uint8), np.ones((61, 61), np.uint8)).astype(bool)
    ys, xs = np.nonzero(mo)
    edge = (xs.min() <= 2) or (ys.min() <= 2) or (xs.max() >= o.shape[1] - 3) or (ys.max() >= o.shape[0] - 3)
    return dict(backdrop_lab=[round(float(v), 2) for v in np.median(L[bgm], 0)], fill=round(float(max(xs.max() - xs.min(), ys.max() - ys.min()) / o.shape[0]), 3),
                centre_px=[int((xs.max() + xs.min()) / 2), int((ys.max() + ys.min()) / 2)], touches_border=bool(edge))


def recut(inp, out, protect=None):
    rgb = load(inp)
    m, _ = product_mask(rgb)
    m = refine(rgb, m)
    o, rec = dehalo(rgb, m)
    save(out, o)
    rec.update(stats(o, m))
    return rec, m


def from_matte(raw, matte, out, kind='flat', fill=0.72, t_px=(15, 150)):
    """a new return and its background-removal matte: balance on the backdrop, the backdrop rebuilt darker-only (contact shadow
    near, even field far), the edge un-mixed with the matte's alpha, reframed to the FB20 square"""
    rgb = load(raw)
    A = np.asarray(Image.open(matte).convert('RGBA')).astype(np.float32)[..., 3] / 255
    if A.shape != rgb.shape[:2]:
        A = cv2.resize(A, (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_LINEAR)
    m = A > 0.5
    n, lb, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
    keep = np.zeros_like(m)
    big = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])) if n > 1 else 0
    for i in range(1, n):
        if (kind == 'pendant' and i == big) or (kind != 'pendant' and st[i, cv2.CC_STAT_AREA] > 0.002 * m.size):
            keep |= lb == i
    A = np.where(cv2.dilate(keep.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0, A, 0)
    m = A > 0.5
    bal, gain = balance(rgb, m, 'lamp' if kind == 'pendant' else 'flat')
    o, rec = dehalo(bal, m, field_lin=TARGET_LIN, t_px=t_px, alpha=A)
    o2, mo, frec = reframe(o, m, fill, kind)
    save(out, o2)
    rec.update(frec, gain=gain)
    rec.update(stats(o2, mo))
    # the ring 3-40 px out of the product in the final square: lighter than the field?
    Lo = lab(o2)[..., 0]; d = cv2.distanceTransform((~mo).astype(np.uint8), cv2.DIST_L2, 5)
    ring = (d > 3) & (d < 40)
    rec['final_ring_px_lighter_than_field_by_1L'] = int((Lo[ring] > float(lab(TARGET_RGB[None, None])[0, 0, 0]) + 1).sum())
    Image.fromarray((mo * 255).astype(np.uint8)).save(out.replace('.png', '-mask.png'))
    Aw = cv2.warpAffine(A.astype(np.float32), LAST_M, (o2.shape[1], o2.shape[0]), flags=LAST_FLAGS, borderValue=0)
    Image.fromarray(np.clip(np.rint(Aw * 255), 0, 255).astype(np.uint8)).save(out.replace('.png', '-alpha.png'))
    return rec, mo


def from_raw(raw, out, kind='flat', fill=0.72, box=None):
    rgb = load(raw)
    if rgb.shape[0] > 1100:
        k = 1024 / max(rgb.shape[:2]) * 1.5
        rgb = cv2.resize(rgb, (int(rgb.shape[1] * k), int(rgb.shape[0] * k)), interpolation=cv2.INTER_AREA)
    m, _ = product_mask(rgb)
    if box is not None:
        h, w = m.shape; bx = np.zeros_like(m)
        bx[int(box[1] * h):int(box[3] * h), int(box[0] * w):int(box[2] * w)] = True
        m &= bx
    m = refine(rgb, m)
    bal, gain = balance(rgb, m, 'lamp' if kind == 'pendant' else 'flat')
    o, rec = dehalo(bal, m, field_lin=TARGET_LIN)
    o2, mo, frec = reframe(o, m, fill, kind)
    # the reframe's new margins and the resample keep the field; re-run the de-halo on the 1024 square (no light rim from the resample)
    o3, rec2 = dehalo(o2, refine(o2, mo), field_lin=TARGET_LIN)
    save(out, o3)
    rec.update(frec, gain=gain, post_square=rec2)
    rec.update(stats(o3, mo))
    return rec, mo


if __name__ == '__main__':
    if sys.argv[1] == 'recut':
        r, m = recut(sys.argv[2], sys.argv[3])
        print(json.dumps(r))
    elif sys.argv[1] == 'matte':
        kind = sys.argv[5] if len(sys.argv) > 5 else 'flat'
        tp = (4, 28) if kind == 'pendant' else (10, 70)
        r, m = from_matte(sys.argv[2], sys.argv[3], sys.argv[4], kind, float(sys.argv[6]) if len(sys.argv) > 6 else 0.72, tp)
        r.update(raw=os.path.basename(sys.argv[2]), matte=os.path.basename(sys.argv[3]), kind=kind, t_px=list(tp))
        json.dump(r, open(sys.argv[4].replace('.png', '.json'), 'w'), indent=1)
        print(json.dumps(r))
    elif sys.argv[1] == 'raw':
        r, m = from_raw(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else 'flat', float(sys.argv[5]) if len(sys.argv) > 5 else 0.72)
        print(json.dumps(r))
