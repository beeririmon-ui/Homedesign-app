"""split_m0mc.py: the layer stack of M0-MC from the final hero, 0 tokens.
  python3.12 -I -B split_m0mc.py <hero_pre_grade.png> <plate_reg.png> <masks_dir> <out_root> <scratch_out>
1. grade: one L* curve (brief ch. 5 targets, lesson 1) on the hero and the registered plate alike (a*, b* kept).
2. base (z 0) = the graded plate x G, G a darken-only smooth field (sigma 80) of the hero/plate luma on the room pixels: the empty room
   (exposure A) IS the base, the same file (lesson 2), and no light pool of the hero is in it.
3. light (z 90, screen) = 1-(1-hero)/(1-base) on the room pixels, smoothed (sigma 8, holes from sigma 40), split per lamp by
   distance weights; it lands only where no layer is (x (1 - every alpha)).
4. layers: the graded hero inside each product's silhouette + 2 px (lesson 3), straight alpha; where a higher layer covers a product,
   its pixels are rebuilt (Telea inpaint), and the fixed furniture under the cover, cushions and table group is the lit plate
   (no ghosts). The cover and cushions lose the table that stands in front of them.
5. shadows (multiply, z-1): the residual darkening of the base in a 50 px ring round each product, solved from the compose formula;
   none for the pendant and the rug.
6. the curtain stacks narrowed in code to the brief's rod ends (X 0.80-1.00 and 2.20-2.40) so the plate's window shows whole.
7. compose (the site's formula: shadow multiply, layer over, light screen x keep), the public and internal frames, the checks."""
import json, os, sys, hashlib
import numpy as np, cv2

W, H = 2720, 1530
CURVE = [(0, 9), (5, 13), (12, 18.5), (25, 30), (40, 45), (55, 59.5), (61, 65.5), (70, 76), (77, 82), (83, 87), (90, 92.5), (100, 100)]
LAYERS = [  # slot, product, z, parts, public
    ('curtains', 'curtains-aliexpress-linen-blend-s-fold-180502', 10, ['curtain-L', 'curtain-R'], True),
    ('framed-art', 'framed-art-aliexpress-misty-landscape-386242-work', 12, ['frames'], False),
    ('accent-sconces', 'bedside-sconces-aliexpress-ceramic-drum-brass-pair-543696', 12, ['sconce-L', 'sconce-R'], True),
    ('wall-decor', 'wall-decor-cj-braided-corn-husk-round-40', 12, ['wall-decor'], True),
    ('picture-lights', 'picture-lights-aliexpress-seediq-gold-rechargeable-40-701741', 13, ['picture-light'], False),
    ('vase', 'vase-cj-whitewashed-terracotta-amphora-28', 16, ['vase'], True),
    ('rug', 'rug-placeholder-m0mc-faded-oriental-blue-grey', 20, ['rug'], True),
    ('floor-lamp', 'floor-lamp-aliexpress-turned-solid-wood-floor-lamp-with-pleated', 30, ['floor-lamp'], True),
    ('fixed-furniture', 'fixed-furniture-m0mc-sofa-table-armchair', 40, ['sofa', 'table', 'armchair'], True),
    ('sofa-cover', 'throw-cj-cotton-waffle-ruffle-khaki-150x200', 50, ['waffle'], True),
    ('cushions', 'set-A', 55, ['floral-L', 'floral-R', 'chenille', 'throw'], True),
    ('basket', 'basket-zendrop-seagrass-belly-38x34', 60, ['basket'], True),
    ('table-runner', 'table-runner-aliexpress-french-linen-stonewash-40x140', 62, ['runner'], True),
    ('tray', 'desk-tray-aliexpress-bamboo-round-tray-with-scalloped-edge', 63, ['tray'], True),
    ('bowl', 'bowl-cj-speckled-ivory-wide-bowl-21', 65, ['bowl'], True),
    ('candle-holders', 'candle-holders-cj-ceramic-chamberstick-beige-pair', 65, ['candles'], True),
    ('pendant', 'pendant-aliexpress-pleated-cone-shade-41', 80, ['pendant'], True),
]
LAMPS = {  # light product: (centre x, y), radius px, strength, public
    'floor-lamp-aliexpress-turned-solid-wood-floor-lamp-with-pleated': ((413, 700), 430, 1.0, True),
    'pendant-aliexpress-pleated-cone-shade-41': ((1026, 270), 620, 0.8, True),
    'bedside-sconces-aliexpress-ceramic-drum-brass-pair-543696': ([(680, 660), (1570, 660)], 240, 1.0, True),
    'picture-lights-aliexpress-seediq-gold-rechargeable-40-701741': ((1130, 560), 150, 0.6, False),
    'candle-holders-cj-ceramic-chamberstick-beige-pair': ([(958, 1095), (1064, 1085)], 130, 0.3, True),
}
FIXEXTRA = [0]
BASEFIX = [0]
CURTAIN = {'curtain-L': ((1698, 1890), (1678, 1774), 'left'), 'curtain-R': ((2236, 2413), (2306, 2421), 'right')}


def grade(img):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB); x, y = zip(*CURVE)
    lut = np.clip(np.interp(np.arange(256) * 100 / 255, x, y) * 255 / 100, 0, 255).astype(np.uint8)
    lab[..., 0] = lut[lab[..., 0]]; return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


def nc(v, w, s):
    """normalised convolution: smooth v with weights w (fills where w = 0)"""
    if v.ndim == 3: return np.dstack([nc(v[..., i], w, s) for i in range(v.shape[2])])
    a = cv2.GaussianBlur(v * w, (0, 0), s); b = cv2.GaussianBlur(w, (0, 0), s); return a / np.maximum(b, 1e-6)


def luma(f): return f[..., 0] * 0.114 + f[..., 1] * 0.587 + f[..., 2] * 0.299


def lab(im): return cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32)


def refine(k, m, Hm):
    """tighten the masks that GrabCut left with background, by colour inside them"""
    L = lab(Hm); l, a, b = L[..., 0] * 100 / 255, L[..., 1] - 128, L[..., 2] - 128
    if k == 'floor-lamp':
        shade = np.zeros_like(m); cv2.fillPoly(shade, [np.int32([(345, 606), (482, 606), (526, 776), (300, 776)])], 1)
        m = (m & ((shade & (l > 62)) | ((1 - shade) & (l < 48))))
    elif k == 'vase':
        jar = np.zeros_like(m); cv2.fillPoly(jar, [np.int32([(1895, 755), (2015, 755), (2015, 880), (1895, 880)])], 1)
        m = m & (jar | (l > 80) | (a < -6))
    elif k == 'basket':
        m = m & (a > -1)
    elif k == 'picture-light':
        m = m & ((b > 16) | (l < 40) | (l > 88))
    elif k == 'candles':
        m = m & (a > -2) & ~((b > 9) & (l < 62))   # no sage (chenille, runner), no khaki waffle behind the tapers
        tp = np.zeros_like(m); tp[1060:1196, 935:985] = 1; tp[1060:1192, 1040:1092] = 1   # the two tapers and flames: only their
        m = (m & (1 - tp)) | (m & tp & (l > 74))                                         # bright wax and flame pixels
        wide = np.zeros_like(m); wide[1060:1196, 930:990] = 1; wide[1060:1192, 1035:1097] = 1
        narrow = np.zeros_like(m); narrow[1060:1196, 941:976] = 1; narrow[1060:1192, 1048:1082] = 1
        m = m & (1 - (wide & (1 - narrow)))                                              # only the wax columns above the cups
    elif k == 'throw':
        m = m & ((b > 7) & (l < 80) & (a > -1)); m[:1000, :2300] = 0
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m)
    if n > 2:
        big = st[1:, cv2.CC_STAT_AREA].max(); m = np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= 0.02 * big]).astype(np.uint8)
    return m


def compose(base, rows, lights):
    o = base.astype(np.float64); keep = np.ones((H, W))
    for rgba, sh in rows:
        a = rgba[..., 3:4].astype(np.float64) / 255
        if sh is not None: o = o * (sh.astype(np.float64)[..., None] / 255)
        o = rgba[..., :3] * a + o * (1 - a); keep *= 1 - a[..., 0]
    for Lt in lights:
        o = 255 - (255 - o) * (1 - Lt.astype(np.float64) / 255 * keep[..., None])
    return np.clip(np.round(o), 0, 255).astype(np.uint8)


def main(hero, plate, md, root, sc):
    os.makedirs(sc, exist_ok=True)
    Hg, Pg = grade(cv2.imread(hero)), grade(cv2.imread(plate))
    M = {}
    for _, _, _, parts, _ in LAYERS:
        for p in parts: M[p] = refine(p, (cv2.imread(f'{md}/{p}.png', 0) > 127).astype(np.uint8), Hg)
    M['armchair'][:1000, :2330] = 0
    lz = lab(Hg)[..., 0] * 100 / 255; cz = np.zeros((H, W), bool); cz[985:1135, 2395:2490] = True
    M['armchair'][cz & (lz < 72)] = 0   # beside the chair back only its cream linen, not the hero's dark far-side throw   # the armchair's back top: the hero's old curtain hem stood just above it
    M['waffle'] &= 1 - M['table']; M['waffle'] &= 1 - (M['floral-L'] | M['floral-R'] | M['chenille'])
    for p in ('floral-L', 'floral-R', 'chenille'): M[p] &= 1 - M['table']
    allm = np.zeros((H, W), np.uint8)
    for m in M.values(): allm |= m
    Hf, Pf = Hg.astype(np.float32) / 255, Pg.astype(np.float32) / 255
    # 2. the base
    excl = np.zeros((H, W), np.uint8)   # where the hero and the plate differ in structure, not in light: the window (both
    excl[280:900, 1690:2440] = 1        # drawings), the original curtain stacks and the code pre-scale rects of the lamps
    excl[100:1380, 1660:1900] = 1; excl[100:1150, 2220:2430] = 1; excl[990:1190, 2400:2530] = 1
    for x0, y0, x1, y1 in ((850, 100, 1204, 304), (610, 550, 750, 700), (1505, 550, 1645, 700), (290, 600, 550, 780)):
        excl[y0 - 20:y1 + 20, x0 - 20:x1 + 20] = 1
    exclw = np.zeros((H, W), np.uint8); exclw[280:900, 1690:2440] = 1; exclw[100:1380, 1660:1900] = 1; exclw[100:1150, 2220:2430] = 1; exclw[1030:1160, 2415:2510] = 1   # + the hero's stray fringe strand
    room = ((cv2.dilate(allm, np.ones((51, 51), np.uint8)) == 0) & (excl == 0)).astype(np.float32)
    ratio = np.clip(luma(Hf) / np.maximum(luma(Pf), 0.02), 0, 1.0)
    G = np.clip(nc(ratio, room, 80), 0.3, 1.0) * 0.985
    base = np.clip(Pf * G[..., None], 0, 1)
    b8 = (base * 255).astype(np.uint8); pl = lab(b8)[..., 0]; fixm = np.zeros((H, W), np.uint8)
    reg = pl[930:1015, 2195:2306]; pan = float(np.median(pl[1020:1100, 2150:2190]))
    fixm[930:1015, 2195:2306] = (reg > pan + 8).astype(np.uint8)
    fixm = cv2.dilate(fixm, np.ones((7, 7), np.uint8))
    if fixm.any(): base = cv2.inpaint(b8, fixm, 9, cv2.INPAINT_TELEA).astype(np.float32) / 255
    BASEFIX[0] = int(fixm.sum())
    # 3. the light
    room2 = ((cv2.dilate(allm, np.ones((81, 81), np.uint8)) == 0) & (excl == 0)).astype(np.float32)
    Lraw = np.clip(1 - (1 - Hf) / np.maximum(1 - base, 0.03), 0, 0.97)
    Lf, Lc = nc(Lraw, room2, 20), nc(Lraw, room2, 50)
    wf = cv2.GaussianBlur(room2, (0, 0), 20)[..., None]
    Lt = np.clip(Lf * np.clip(wf * 3, 0, 1) + Lc * (1 - np.clip(wf * 3, 0, 1)), 0, 0.97)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); Wt = {}
    for k, (c, r, s, _) in LAMPS.items():
        cs = c if isinstance(c, list) else [c]
        Wt[k] = s * np.max([np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)) for cx, cy in cs], 0)
    Wt['pendant-aliexpress-pleated-cone-shade-41'] += 0.02
    tot = sum(Wt.values())
    lights = {k: np.clip(Lt * (w / tot)[..., None] * 255, 0, 255).astype(np.uint8) for k, w in Wt.items()}
    # 4-5. layers and shadows, bottom up
    lit_plate = 1 - (1 - base) * (1 - Lt)
    keepL = np.ones((H, W), np.float32)
    rows, out = [], []
    zsorted = sorted(LAYERS, key=lambda t: t[2])
    higher = {}
    for i, (slot, prod, z, parts, pub) in enumerate(zsorted):
        hm = np.zeros((H, W), np.uint8)
        for s2, _, z2, p2, _ in zsorted[i + 1:]:
            if z2 > z:
                for p in p2: hm |= M[p]
        higher[slot] = hm
    ringall = np.zeros((H, W), np.float32)
    for slot, prod, z, parts, pub in zsorted:
        m = np.zeros((H, W), np.uint8)
        for p in parts: m |= M[p]
        if slot == 'fixed-furniture':   # the plate's own furniture peeks out where the hero's sits a little differently: take the
            others = allm & (1 - m)        # hero's pixels there into the fixed layer (the empty room keeps the plate's furniture)
            near = (cv2.dilate(m, np.ones((91, 91), np.uint8)) > 0) & (m == 0) & (others == 0)
            dif = np.abs(lit_plate - Hf).max(2) > 0.06
            dif[100:1380, 1660:1900] = False; dif[100:1150, 2220:2430] = False   # never the hero's old curtain stacks
            near[:1250] = False   # only under the seat line: the legs and feet
            extra = cv2.morphologyEx((near & dif).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
            extra = cv2.morphologyEx(extra, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)) & near.astype(np.uint8)
            m = m | extra; FIXEXTRA[0] = int(extra.sum())
        a = cv2.GaussianBlur(cv2.dilate(m, np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 0.8)
        a[m > 0] = 1.0
        rgb = Hg.copy(); hole = (higher[slot] & m)
        if slot == 'fixed-furniture':
            vis = (m & (1 - higher[slot])).astype(np.float32)
            gain = nc(Hf / np.maximum(lit_plate, 0.02), vis, 40)
            fill = np.clip(lit_plate * gain * 255, 0, 255).astype(np.uint8)
            rgb[hole > 0] = fill[hole > 0]
        elif hole.any():
            rgb = cv2.inpaint(rgb, cv2.dilate(hole, np.ones((5, 5), np.uint8)) & cv2.dilate(m, np.ones((5, 5), np.uint8)), 9, cv2.INPAINT_TELEA)
        rgba = np.dstack([rgb, np.clip(a * 255, 0, 255).astype(np.uint8)])
        sh = None
        if slot not in ('pendant', 'rug'):
            R = 50 if slot in ('fixed-furniture', 'basket', 'floor-lamp', 'sofa-cover', 'cushions') else 18
            dist = cv2.distanceTransform((1 - m).astype(np.uint8), cv2.DIST_L2, 5)
            ring = (dist <= R) & (m == 0) & (cv2.dilate(allm, np.ones((5, 5), np.uint8)) == 0) & (exclw == 0)
            if slot == 'vase': ring &= (yy < 862)
            num = 1 - (1 - Hf) / np.maximum(1 - Lt, 0.03)
            S = np.clip(luma(num) / np.maximum(luma(base), 0.02), 0.35, 1.2)
            far = ring & (dist > 0.7 * R)
            ref = float(np.median(S[far])) if far.sum() > 50 else 1.0
            Sr = np.clip(S / max(ref, 0.3), 0.35 if R == 50 else 0.6, 1.0)
            taper = np.clip(1 - dist / R, 0, 1)
            S = np.where(ring, 1 - (1 - Sr) * taper, 1.0).astype(np.float32)
            S = cv2.GaussianBlur(S, (0, 0), 2.0); S[S > 0.99] = 1.0
            S[ringall > 0] = 1.0   # a ring pixel belongs to the first (lowest) product that claims it
            ringall[S < 1.0] = 1
            sh = np.clip(S * 255, 0, 255).astype(np.uint8)
        if slot == 'curtains':
            rgba, sh = squeeze_curtains(rgba, sh, M)
        rows.append((slot, prod, z, pub, rgba, sh))
    return Hg, Pg, (base * 255).astype(np.uint8), lights, rows, M


def squeeze_curtains(rgba, sh, M):
    out = np.zeros_like(rgba); so = np.full((H, W), 255, np.uint8) if sh is not None else None
    for k, ((s0, s1), (t0, t1), side) in CURTAIN.items():
        m = M[k]; src = rgba.copy(); src[..., 3] = (src[..., 3].astype(np.float32) * cv2.dilate(m, np.ones((7, 7), np.uint8))).astype(np.uint8)
        if k == 'curtain-R':
            band = src[600:1140].copy(); src[600:1360] = cv2.resize(band, (W, 760), interpolation=cv2.INTER_LINEAR)
        sx = (t1 - t0) / (s1 - s0)
        A = np.float32([[sx, 0, t0 - s0 * sx], [0, 1, 0]]) if side == 'left' else np.float32([[sx, 0, t1 - s1 * sx], [0, 1, 0]])
        wpd = cv2.warpAffine(src, A, (W, H), flags=cv2.INTER_AREA, borderValue=(0, 0, 0, 0))
        aa = wpd[..., 3:4].astype(np.float32) / 255
        out[..., :3] = (wpd[..., :3] * aa + out[..., :3] * (1 - aa)).astype(np.uint8); out[..., 3] = np.maximum(out[..., 3], wpd[..., 3])
        if sh is not None:
            ws = cv2.warpAffine(sh, A, (W, H), flags=cv2.INTER_AREA, borderValue=255); so = np.minimum(so, ws)
    return out, so


def finish(Hg, Pg, base, lights, rows, M, root, sc):
    w = lambda p, im: (os.makedirs(os.path.dirname(p), exist_ok=True), cv2.imwrite(p, im))
    w(f'{root}/plate-PMC.png', base); w(f'{root}/hero-HMC.png', Hg)
    man = []
    for slot, prod, z, pub, rgba, sh in rows:
        rgba = rgba.copy(); rgba[rgba[..., 3] == 0] = 0   # straight alpha: no colour where nothing shows (file size)
        lp = f'layers/{slot}/{prod}.png'; w(f'{root}/{lp}', rgba)
        e = dict(slot=slot, product=prod, z=z, public=pub, layer=lp, alpha_px=int((rgba[..., 3] > 0).sum()), alpha_255_px=int((rgba[..., 3] == 255).sum()))
        if sh is not None:
            sp = f'shadows/{slot}/{prod}.png'; w(f'{root}/{sp}', sh); e.update(shadow=sp, shadow_z=z - 1, shadow_px=int((sh < 255).sum()))
        ys, xs = np.nonzero(rgba[..., 3] > 0); e['bbox_px'] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
        man.append(e)
    lt = []
    for k, L in lights.items():
        lp = f'light/{k}.png'; w(f'{root}/{lp}', L); lt.append(dict(product=k, light=lp, public=LAMPS[k][3], z=90, blend='screen x (1 - every alpha)'))
    def frame(public):
        r = [(rgba, sh) for slot, prod, z, pub, rgba, sh in rows if pub or not public]
        L = [lights[k] for k in lights if LAMPS[k][3] or not public]
        return compose(base, r, L)
    pubf, intf = frame(True), frame(False)
    cv2.imwrite(f'{sc}/composite-public.png', pubf); cv2.imwrite(f'{sc}/composite-internal.png', intf)
    w(f'{root}/default-frame-m0mc.png', cv2.resize(pubf, (1920, 1080), interpolation=cv2.INTER_AREA))
    w(f'{root}/default-frame-m0mc-internal.png', cv2.resize(intf, (1920, 1080), interpolation=cv2.INTER_AREA))
    # checks: the internal composite against the graded hero outside the code refits; the empty room = the base
    refit = np.zeros((H, W), np.uint8)
    for x0, x1 in ((1660, 1900), (2220, 2430)): refit[100:1380, x0:x1] = 1
    for r in ((850, 100, 1204, 304), (610, 550, 750, 700), (1505, 550, 1645, 700), (290, 600, 550, 780)): refit[r[1]:r[3], r[0]:r[2]] = 1
    d = np.abs(intf.astype(np.int16) - Hg.astype(np.int16)).mean(2)
    chk = dict(stack_vs_hero_mean=round(float(d[refit == 0].mean()), 2), stack_vs_hero_p99=round(float(np.percentile(d[refit == 0], 99)), 1),
               light_px_clip=int(sum((L >= 247).sum() for L in lights.values())), fixed_extra_px=FIXEXTRA[0], base_fix_px=BASEFIX[0])
    json.dump(dict(layers=man, lights=lt, checks=chk), open(f'{sc}/split-part.json', 'w'), indent=1)
    print(json.dumps(chk))


if __name__ == '__main__':
    hero, plate, md, root, sc = sys.argv[1:6]
    Hg, Pg, base, lights, rows, M = main(hero, plate, md, root, sc)
    finish(Hg, Pg, base, lights, rows, M, root, sc)
