"""masks_m0mc.py: the product masks of M0-MC on the final hero, 0 tokens.
  python3.12 -I -B masks_m0mc.py <hero.png> <plate_reg.png> <out_dir>
For a product on the room (wall, floor, sill): GrabCut in its rect, seeded by the difference from the registered plate (the empty room)
after a local-light normalisation (sigma 31). For a product on another product (the cushions on the waffle, the items on the runner,
the bowl on the tray): a colour rule in its rect. Every mask: holes filled, specks under 2% of the largest part dropped.
Writes <out>/<name>.png (L 0/255) and <out>/review.jpg (outlines at half size)."""
import json, os, sys
import numpy as np, cv2

W, H = 2720, 1530
ROOM = {  # name: rect (canvas px), seeded by the plate difference
    'pendant': (870, 112, 1180, 276), 'floor-lamp': (286, 596, 548, 1405), 'sconce-L': (612, 552, 748, 700),
    'sconce-R': (1503, 552, 1645, 700), 'picture-light': (1022, 486, 1238, 572), 'frames': (796, 552, 1472, 820),
    'wall-decor': (362, 350, 572, 560), 'curtain-L': (1688, 112, 1892, 1372), 'curtain-R': (2218, 112, 2412, 1372),
    'vase': (1850, 628, 2072, 884), 'basket': (1988, 1172, 2208, 1404),
}


def lab(im): return cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32)


def clean(m, keep=0.02, close=5):
    m = m.astype(np.uint8)
    if close: m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((close, close), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m)
    if n <= 1: return m
    big = st[1:, cv2.CC_STAT_AREA].max(); m = np.isin(lb, [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= keep * big]).astype(np.uint8)
    h, w = m.shape; ff = np.pad(m, 1).copy(); cv2.floodFill(ff, None, (0, 0), 1); return m | (1 - ff[1:-1, 1:-1])


def diff(Hm, Pm):
    lh, lp = lab(Hm), lab(Pm)
    g = cv2.GaussianBlur(lh[..., 0], (0, 0), 31) / (cv2.GaussianBlur(lp[..., 0], (0, 0), 31) + 1e-3)
    lp2 = lp.copy(); lp2[..., 0] = np.clip(lp[..., 0] * g, 0, 255)
    d = np.linalg.norm(lh - lp2, axis=2)
    hp = np.abs((lh[..., 0] - cv2.GaussianBlur(lh[..., 0], (0, 0), 3)) - (lp2[..., 0] - cv2.GaussianBlur(lp2[..., 0], (0, 0), 3)))
    return d + 1.5 * hp


def grab(Hm, D, r, t1=12, t2=30):
    x0, y0, x1, y1 = r; sub = Hm[y0:y1, x0:x1].copy(); d = D[y0:y1, x0:x1]
    m = np.full(d.shape, cv2.GC_PR_BGD, np.uint8); m[d > t1] = cv2.GC_PR_FGD
    m[cv2.erode((d > t2).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0] = cv2.GC_FGD
    b = 5; m[:b], m[-b:], m[:, :b], m[:, -b:] = cv2.GC_BGD, cv2.GC_BGD, cv2.GC_BGD, cv2.GC_BGD
    bg, fg = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(sub, m, None, bg, fg, 6, cv2.GC_INIT_WITH_MASK)
    out = np.zeros((H, W), np.uint8); out[y0:y1, x0:x1] = np.isin(m, [cv2.GC_FGD, cv2.GC_PR_FGD]); return out


def rect_rule(Hm, r, rule):
    x0, y0, x1, y1 = r; L = lab(Hm[y0:y1, x0:x1]); l, a, b = L[..., 0] * 100 / 255, L[..., 1] - 128, L[..., 2] - 128
    out = np.zeros((H, W), np.uint8); out[y0:y1, x0:x1] = rule(l, a, b); return out


def main(hero, plate, od):
    os.makedirs(od, exist_ok=True); Hm, Pm = cv2.imread(hero), cv2.imread(plate); D = diff(Hm, Pm); M = {}
    for k, r in ROOM.items():
        M[k] = clean(grab(Hm, D, r), keep=0.02 if k not in ('frames',) else 0.1)
    # the pendant's cord: the column of strongest difference above the shade, 3 px wide, from the top edge to the shade
    ys = np.nonzero(M['pendant'].any(1))[0]; top = int(ys.min()) if len(ys) else 130
    col = 990 + int(np.argmax(D[5:top - 2, 990:1060].sum(0))); M['pendant'][0:top + 2, col - 1:col + 2] = 1
    # the cushions of set A: the two florals (ivory ground or rose motif), the sage chenille, the flax throw on the armchair
    fl = lambda l, a, b: ((l > 64) & (b < 24)) | ((a > 5) & (l > 42))
    M['floral-L'] = clean(rect_rule(Hm, (585, 885, 905, 1160), fl), close=15)
    M['floral-R'] = clean(rect_rule(Hm, (1305, 880, 1665, 1160), fl), close=15)
    M['chenille'] = clean(rect_rule(Hm, (820, 960, 1125, 1160), lambda l, a, b: (a < -1.5) & (l < 70)), close=9) & (1 - M['floral-L'])
    M['throw'] = clean(rect_rule(Hm, (2140, 960, 2720, 1500), lambda l, a, b: (l < 79) & (b > 8)), close=21)
    cush = M['floral-L'] | M['floral-R'] | M['chenille'] | M['throw']
    # the khaki waffle over the seat and the back (not the bare linen arms, not the cushions)
    M['waffle'] = clean(rect_rule(Hm, (560, 925, 1690, 1370), lambda l, a, b: (b > 9.5) & (l < 76) & (l > 25)), close=11) & (1 - cush)
    # the table group: the runner (sage), the chambersticks with candles (not sage), the tray (bamboo) and the bowl (cream glaze)
    M['runner'] = clean(rect_rule(Hm, (840, 1215, 1160, 1530), lambda l, a, b: (a < -2) & (b < 14)), close=9)
    M['candles'] = clean(grab(Hm, D, (900, 1062, 1126, 1282), 10, 24) & (1 - M['runner']) | rect_rule(Hm, (900, 1062, 1126, 1282), lambda l, a, b: (l > 80) & (b < 20)) & (1 - M['runner']), keep=0.05, close=7)
    tb = clean(grab(Hm, D, (1150, 1172, 1462, 1302), 10, 24), keep=0.1)
    M['bowl'] = clean(tb & rect_rule(Hm, (1150, 1172, 1462, 1302), lambda l, a, b: (b < 20)), keep=0.2, close=9)
    M['tray'] = clean(tb & (1 - M['bowl']), keep=0.2)
    # the rug placeholder: blue-grey low-chroma pile in the bottom strip, holes (legs, feet) filled
    M['rug'] = clean(rect_rule(Hm, (0, 1395, W, H), lambda l, a, b: (b < 11) & (a < 6) & (l > 30)), keep=0.05, close=25)
    for k, m in M.items(): cv2.imwrite(f'{od}/{k}.png', (m > 0).astype(np.uint8) * 255)
    rv = Hm.copy()
    for i, (k, m) in enumerate(M.items()):
        c = [(0, 0, 255), (0, 255, 0), (255, 0, 0), (0, 255, 255), (255, 0, 255), (255, 255, 0)][i % 6]
        cs, _ = cv2.findContours((m > 0).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); cv2.drawContours(rv, cs, -1, c, 2)
    cv2.imwrite(f'{od}/review.jpg', cv2.resize(rv, (1360, 765), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88])
    print(json.dumps({k: int((m > 0).sum()) for k, m in M.items()}))


if __name__ == '__main__':
    main(*sys.argv[1:4])
