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


def reframe(rgb, m, fill=0.72, kind='flat', size=1024, field=None, offset=(0.0, 0.0)):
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
        M = np.float32([[s, 0, size / 2 - s * cx + offset[0] * size], [0, s, size / 2 - s * cy + offset[1] * size]])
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


def texture_mask(rgb, t=0.45, sig=4, close=15):
    """MOCK39: a product of the backdrop's own colour (a cream cushion on the cream) by its weave: the high-pass L* energy
    against the generated backdrop's smooth field, closed, holes filled, the largest part. For product_mask(protect=...)"""
    L = lab(rgb)[..., 0]
    hp = L - cv2.GaussianBlur(L, (0, 0), 1.5)
    tex = np.sqrt(cv2.GaussianBlur(hp ** 2, (0, 0), sig))
    m = cv2.morphologyEx((tex > t).astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close, close)))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m, 8)
    if n < 2:
        return np.zeros(L.shape, bool)
    m = (lb == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
    ff = np.pad(m.copy(), 1); cv2.floodFill(ff, None, (0, 0), 1); m = m | (1 - ff[1:-1, 1:-1])
    return cv2.erode(m, np.ones((5, 5), np.uint8)).astype(bool)


def frame_of(src_hw, size=1024):
    """the raw frame's footprint in the reframed square (1 inside the raw, 0 where reframe filled the border), from LAST_M"""
    return cv2.warpAffine(np.ones(src_hw, np.float32), LAST_M, (size, size), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def shadow_like(o, field_lin=TARGET_LIN, texture=True, within=None):
    """0-1: how much a pixel reads as the backdrop or its cast shadow, not as the product: the field's own hue (a shadow on the
    cream is darker and a little warmer, never lighter), smooth (no texture). What the border fade may soften inside a code
    mask that took the cast shadow in with the product. within: the texture is measured over these pixels only (the mask,
    inside the raw frame), so a cut edge (the mask's own step, the raw border) adds no texture"""
    Lab = lab(o); L, a, b = Lab[..., 0], Lab[..., 1], Lab[..., 2]
    fL, fa, fb = [float(v) for v in lab(to_srgb(field_lin)[None, None])[0, 0]]
    hue = np.degrees(np.arctan2(b, a)); fh = float(np.degrees(np.arctan2(fb, fa)))
    C = np.hypot(a, b)
    dh = np.abs((hue - fh + 180) % 360 - 180)
    s = (np.clip((20 - dh) / 6, 0, 1) * np.clip((9 + 0.7 * np.clip(fL - L, 0, None) - C) / 3, 0, 1)
         * np.clip((L - 40) / 8, 0, 1) * np.clip((fL + 1.5 - L) / 1.0, 0, 1))
    if texture:
        s = s * np.clip((2.5 - texture_of(L, within)) / 1.0, 0, 1)
    return cv2.GaussianBlur(s.astype(np.float32), (0, 0), 1.5)


def texture_of(L, within=None, sig=2):
    """the local std of L* (sigma 2 px); with `within`, over those pixels only (normalised convolution)"""
    if within is None:
        return np.sqrt(np.clip(cv2.GaussianBlur(L ** 2, (0, 0), sig) - cv2.GaussianBlur(L, (0, 0), sig) ** 2, 0, None))
    w = within.astype(np.float32)
    m1 = nconv(L, w, sig); m2 = nconv(L ** 2, w, sig)
    return np.where(within, np.sqrt(np.clip(m2 - m1 ** 2, 0, None)), 0)


def product_core(o, m, field_lin=TARGET_LIN, frame=None):
    """the product proper inside a code mask: off the field's hue, or textured (the texture measured inside the mask and the
    raw frame only: a cut edge is no texture, a thin speckled handle is). Small smooth fragments of the shadow's colour, off
    the product's main part, are shadow. -> (core, s_colour)"""
    within = m & cv2.erode((frame > 0.99).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) if frame is not None else m
    s = shadow_like(o, field_lin, within=within); sc = shadow_like(o, field_lin, texture=False)
    core = cv2.morphologyEx((m & (s < 0.5)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8)).astype(bool)
    n, lb, st, _ = cv2.connectedComponentsWithStats(core.astype(np.uint8), 8)
    if n > 2:
        big = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
        near = cv2.dilate((lb == big).astype(np.uint8), np.ones((13, 13), np.uint8)).astype(bool)
        tex = texture_of(lab(o)[..., 0], within)
        for i in range(1, n):
            if i == big or st[i, cv2.CC_STAT_AREA] > 0.004 * core.size: continue
            sel = lb == i
            if (sel & near).any(): continue
            if float(sc[sel].mean()) > 0.35 and float(tex[sel].mean()) < 2.0:
                core[sel] = False
    return cv2.dilate(core.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & m, sc


def border_fade(o, frame, m, ramp=96, field_lin=TARGET_LIN, grain_seed=11, seam_px=8, soft_sig=4.0, core=None):
    """MOCK39: the cast shadow and the backdrop fade softly to the even field toward the raw frame's border, so no edge shows
    where the raw ends inside the square; and where the code mask took the cast shadow in with the product, the mask's cut
    through that shadow is softened (no jagged block edge). o: sRGB 0-1 square; frame: frame_of(); m: the product mask.
    The product (the mask's pixels that are not shadow-like) is never touched. Returns (out, rec)"""
    inside = frame > 0.5
    k = o.shape[0] / 1024
    pc, s = product_core(o, m, field_lin, frame)
    core = pc if core is None else (core & m)        # core: the product as found before a colour fix tinted the shadow
    # the seam: the mask's own edge where it runs through the shadow, not round the product
    me = m & ~cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    seam = me & (s > 0.5) & ~cv2.dilate(core.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    b_seam = np.clip(cv2.GaussianBlur(cv2.dilate(seam.astype(np.uint8), np.ones((2 * seam_px + 1,) * 2, np.uint8)).astype(np.float32), (0, 0), seam_px / 2) * 1.5, 0, 1)
    if inside.all():
        w = np.ones(inside.shape, np.float32)
    else:
        d = cv2.distanceTransform(inside.astype(np.uint8), cv2.DIST_L2, 5) / k
        t = np.clip(d / ramp, 0, 1); w = (t * t * (3 - 2 * t)).astype(np.float32)
        w[~inside] = 0
    if not seam.any() and inside.all():
        return o, dict(present=False, seam_px=0)
    lin = to_lin(o)
    soft = nconv(lin, (~core).astype(np.float32), soft_sig * k)
    bl = np.maximum(b_seam, 1 - w)[..., None]
    lin2 = lin * (1 - bl) + soft * bl
    lin2 = field_lin[None, None] + (lin2 - field_lin[None, None]) * w[..., None]
    out_lin = np.where(core[..., None], lin, lin2)
    out = np.clip(to_srgb(out_lin), 0, 1)
    g = np.random.default_rng(grain_seed).normal(0, 0.9 / 255, out.shape[:2] + (1,)).astype(np.float32)
    out = np.where(core[..., None], out, np.clip(out + g * bl, 0, 1))
    changed = np.abs(lab(out)[..., 0] - lab(o)[..., 0])
    return out, dict(present=True, ramp_px=ramp, raw_border=bool(not inside.all()), seam_px=int(seam.sum()),
                     px_changed_over_1L=int((changed > 1).sum()), max_dL=round(float(changed.max()), 2))


def backdrop_edge(o, m):
    """the cheap generic check (no footprint needed): the steepest L* step on the backdrop and its shadow, off the product
    (4 px clear), over 2 px after a 1 px blur. A soft shadow is < ~1 L*/px; a cut edge is several"""
    L = cv2.GaussianBlur(lab(o)[..., 0], (0, 0), 1.0)
    gx = np.abs(L[:, 2:] - L[:, :-2])[1:-1] / 2; gy = np.abs(L[2:] - L[:-2])[:, 1:-1] / 2
    g = np.maximum(gx, gy)
    core = product_core(o, m)[0] if m is not None else np.zeros(L.shape, bool)
    off = ~cv2.dilate(core.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    off[:8], off[-8:], off[:, :8], off[:, -8:] = False, False, False, False
    v = g[off[1:-1, 1:-1]]
    return dict(grad_max=round(float(v.max()), 2), grad_p9999=round(float(np.percentile(v, 99.99)), 2), px_over_1=int((v > 1.0).sum()))


def raw_edge(o, frame, m=None, band=3):
    """the cheap check for a hard edge at the raw frame's border: L* just inside the footprint minus L* just outside,
    blurred along the border, sampled on the border; rec: dL_max / dL_p99 (0 when the raw fills the square). A pixel the
    product covers (not shadow-like, from the mask) is left out: a product cut by the raw frame is the fill check's"""
    inside = frame > 0.5
    if inside.all() or not inside.any():
        return dict(present=False, dL_max=0.0, dL_p99=0.0, n=0)
    L = cv2.GaussianBlur(lab(o)[..., 0], (0, 0), 1.2)
    di = cv2.distanceTransform(inside.astype(np.uint8), cv2.DIST_L2, 5)
    do = cv2.distanceTransform((~inside).astype(np.uint8), cv2.DIST_L2, 5)
    ring_in = (di > 1) & (di <= 1 + band); ring_out = (do > 1) & (do <= 1 + band)
    def nmean(r):
        num = cv2.GaussianBlur(np.where(r, L, 0).astype(np.float32), (0, 0), 3); den = cv2.GaussianBlur(r.astype(np.float32), (0, 0), 3)
        return num / np.maximum(den, 1e-4), den
    Li, wi = nmean(ring_in); Lo, wo = nmean(ring_out)
    edge = (di >= 1) & (di <= 1.5) & (wi > 0.02) & (wo > 0.02)
    # the border inside the square only (not its own outer edge), off the product
    h = o.shape[0]; e = 6
    edge[:e], edge[-e:], edge[:, :e], edge[:, -e:] = False, False, False, False
    if m is not None:
        edge &= ~cv2.dilate(product_core(o, m, frame=frame)[0].astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    if not edge.any():
        return dict(present=True, dL_max=0.0, dL_p99=0.0, n=0)
    dl = np.abs(Li - Lo)[edge]
    return dict(present=True, dL_max=round(float(dl.max()), 2), dL_p99=round(float(np.percentile(dl, 99)), 2), n=int(edge.sum()))


RAW_EDGE_MAX = 1.0      # dL* across the raw border, like the halo ring's limit: no edge at x1-x2


def from_raw(raw, out, kind='flat', fill=0.72, box=None, fade=96, protect=None, clip=None, offset=(0.0, 0.0)):
    rgb = load(raw)
    if rgb.shape[0] > 1100:
        k = 1024 / max(rgb.shape[:2]) * 1.5
        rgb = cv2.resize(rgb, (int(rgb.shape[1] * k), int(rgb.shape[0] * k)), interpolation=cv2.INTER_AREA)
    m, _ = product_mask(rgb, protect=protect(rgb) if callable(protect) else protect)
    if box is not None:
        h, w = m.shape; bx = np.zeros_like(m)
        bx[int(box[1] * h):int(box[3] * h), int(box[0] * w):int(box[2] * w)] = True
        m &= bx
    if clip is not None:            # MOCK39: keep the mask near the product proper (a floor the code mask took in stays backdrop)
        m &= clip(rgb) if callable(clip) else clip
    m = refine(rgb, m)
    bal, gain = balance(rgb, m, 'lamp' if kind == 'pendant' else 'flat')
    o, rec = dehalo(bal, m, field_lin=TARGET_LIN)
    o2, mo, frec = reframe(o, m, fill, kind, offset=offset)
    # the reframe's new margins and the resample keep the field; re-run the de-halo on the 1024 square (no light rim from the resample)
    o3, rec2 = dehalo(o2, refine(o2, mo), field_lin=TARGET_LIN)
    frame = frame_of(rgb.shape[:2], o3.shape[0])
    if fade:
        rec['border_before'] = dict(raw_edge(o3, frame, mo), **backdrop_edge(o3, mo))
        o3, rec['border_fade'] = border_fade(o3, frame, mo, fade)
    rec['raw_edge'] = dict(raw_edge(o3, frame, mo), **backdrop_edge(o3, mo))
    Image.fromarray(np.clip(np.rint(frame * 255), 0, 255).astype(np.uint8)).save(out.replace('.png', '-frame.png'))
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
