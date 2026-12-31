"""Shared tools of the collage step ($0, no model calls): cut products from the seller photo of the exact SKU, put them where geo2 computes, wipe with the empty plate.
Scratch folder $HD_C71 holds everything with seller pixels. Import only; see med.py, living.py, run.py."""
import json, os, sys, cv2, numpy as np
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(D))
from geo2 import Cam, R, plane_H, warp, quad, apply
S = os.environ.get('HD_C71', '/tmp/claude-0/s/413234451779/scratchpad/collage71') + '/'; RF = S + 'ref/'
W, H = 2720, 1530
LAMP = 'wall-sconce-aliexpress-handwoven-rattan-wall-lamp-915640'; FLAX = 'cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master'; CLAY = 'open-shelf-ceramics-cj-patina-clay-pitcher-and-jar'; LIN = 'table-runner-aliexpress-french-linen-stonewash-40x140'
def _c(x, y, r, ry=None): return [(x + r * np.cos(t), y + (ry or r) * np.sin(t)) for t in np.linspace(0, 6.2832, 40)]
# key: (card, photo, mode, area). mode w = white ground, g = any ground (area = shares x0 y0 x1 y1), p = drawn by hand (area = polygons in shares)
CUT = {
 'lamp': (LAMP, 'p4', 'w', (.18, .11, .765, .85)), 'block': ('accent-sconces-cj-travertine-block-updown-8x16', 'sku-CJYD254545505EV', 'p', [[(.408, .285), (.622, .285), (.622, .742), (.408, .742)]]),
 'dome': ('wall-sconce-cj-travertine-dome-15-alt', 'p4', 'w', (.3, .1, .75, .6)),
 'sill1': ('vase-cj-whitewashed-terracotta-amphora-28', 'sku-CJYL296485811KP', 'g', (.2, .23, .8, .96)), 'clay': ('vase-aliexpress-vintage-distressed-clay-vase-589009', 'sku-12000058464365845', 'g', (.32, .24, .67, .945)),
 'sand': ('vase-cj-coarse-sand-white-tall', 'sku-CJJT280712502BY', 'p', [[(0.418, 0.17), (0.476, 0.163), (0.683, 0.166), (0.701, 0.234), (0.752, 0.332), (0.781, 0.452), (0.767, 0.62), (0.723, 0.733), (0.697, 0.888), (0.549, 0.909), (0.382, 0.888), (0.36, 0.775), (0.309, 0.564), (0.305, 0.438), (0.353, 0.332), (0.403, 0.255)]]), 'shelfL': ('shelf-vase-left-cj-rustic-pottery-20x31', 'sku-CJJT239698502BY', 'p', [[(0.381, 0.287), (0.631, 0.281), (0.637, 0.31), (0.681, 0.344), (0.709, 0.406), (0.706, 0.538), (0.681, 0.75), (0.65, 0.906), (0.575, 0.931), (0.45, 0.931), (0.4, 0.903), (0.338, 0.7), (0.304, 0.512), (0.306, 0.406), (0.344, 0.344), (0.381, 0.315)]]),
 'amph': ('nightstand-vase-cj-unglazed-white-amphora-26', 'sku-CJYD234431803CX', 'g', (.34, .12, .82, .96)), 'bud': ('vanity-vase-cj-wood-fired-stoneware-bud-vase-12', 'sku-CJJJJTJT42385-C', 'g', (.18, .11, .82, .92)),
 'plum': ('vase-cj-white-plum-hand-thrown', 'sku-CJJT281811802BY', 'g', (.15, .41, .565, .962)), 'jug': (CLAY, 'sku-CJJT316296205EV', 'w', (.27, .325, .70, .95)), 'jar': (CLAY, 'm1', 'w', (.2, .29, .8, .75)),
 'tray1': ('desk-tray-cj-acacia-organic-tray-30x20', 'sku-CJJT106208301AZ', 'w', (.075, .17, 1, .98)), 'tray2': ('nightstand-tray-aliexpress-acacia-rounded-rect-tray-30x20-454644', 'sku-12000044904454644', 'w', (.17, .305, .78, .72)),
 'tray3': ('pool-cj-travertine-organic-tray-24', 'sku-CJYD238979001AZ', 'p', [[(0.259, 0.313), (0.366, 0.282), (0.472, 0.286), (0.658, 0.326), (0.737, 0.379), (0.83, 0.492), (0.864, 0.572), (0.844, 0.658), (0.777, 0.725), (0.658, 0.751), (0.512, 0.767), (0.432, 0.738), (0.392, 0.705), (0.299, 0.678), (0.246, 0.598), (0.186, 0.492), (0.18, 0.412), (0.213, 0.353)]]), 'tile': ('trinket-dish-cj-travertine-rough-edge-10x10', 'sku-CJYD227511501AZ', 'p', [[(0.416, 0.61), (0.566, 0.637), (0.552, 0.7), (0.542, 0.808), (0.533, 0.82), (0.388, 0.785), (0.399, 0.719), (0.406, 0.653)]]),
 'dish2': ('trinket-dish-aliexpress-retro-raw-rim-dish-8-5', 'sku-12000043383204410', 'g', (.06, .07, .93, .86)), 'dish3': ('trinket-dish-aliexpress-speckled-clay-rim-dish-9', 'sku-12000041568292076', 'w', (.29, .585, .73, .78)),
 'plate': ('candle-holders-cj-black-iron-ball-foot-plate-11', 'p3', 'w', (.13, .04, .82, .225)), 'iron': ('candle-holders-aliexpress-matte-black-iron-pillar-set2', 'sku-12000057351444960', 'w', (.03, 0, .97, .49)),
 'chamber': ('candle-holders-cj-ceramic-chamberstick-beige-pair', 'sku-CJJT141541304DW', 'g', (.29, .43, .755, .73)), 'mag': ('magazine-holder-cj-arch-iron-cane', 'p2', 'p', [[(0.401, 0.34), (0.736, 0.372), (0.721, 0.634), (0.684, 0.681), (0.406, 0.645), (0.353, 0.597), (0.353, 0.534), (0.406, 0.534)]]),
 'green': (FLAX, 'sku-12000048653852253', 'g', (.09, .25, .92, .76)),
 'pend1': ('pendant-aliexpress-dense-woven-rattan-dome-pendant', 'm2', 'w', (.1, .42, .9, .96)), 'pend2': ('pendant-aliexpress-handwoven-bamboo-wave-pendant', 'sku-12000056633317791', 'w', (.1, .515, .93, .84)),
 'pend3': ('pendant-aliexpress-rustic-woven-pendant-light-200914', 'sku-12000048965034927', 'w', (.04, .66, .33, .97)),
 'cane': ('kitchen-sconce-aliexpress-natural-woven-bohemian-rattan-778712', 'sku-12000057899204447', 'p', [[(0.394, 0.246), (0.457, 0.239), (0.575, 0.239), (0.631, 0.248), (0.634, 0.513), (0.394, 0.513)], [(0.504, 0.513), (0.521, 0.526), (0.521, 0.572), (0.495, 0.608), (0.39, 0.608), (0.39, 0.592), (0.487, 0.592), (0.502, 0.568)], [(0.36, 0.532), (0.407, 0.532), (0.44, 0.56), (0.45, 0.602), (0.432, 0.648), (0.398, 0.665), (0.356, 0.664), (0.331, 0.627), (0.325, 0.594), (0.335, 0.547)]]),
 'wd1': ('wall-decor-cj-water-hyacinth-round-38', 'm1', 'w', (0, 0, 1, 1)), 'wd2': ('wall-decor-cj-corn-husk-round-38', 'sku-CJJT159324005EV', 'w', (.1, .1, .9, .9)), 'wd3': ('wall-decor-aliexpress-natural-raffia-woven-bohemian-763597', 'sku-12000036069133824', 'g', (.1, .105, .9, .89)),
 'pl1': ('planter-cj-seagrass-belly', 'sku-CJJT102597944RI', 'w', (0, 0, 1, 1)), 'pl2': ('planter-aliexpress-tall-natural-seagrass-planter-basket-with-rope', 'p1', 'p', [[(0.237, 0.227), (0.255, 0.17), (0.291, 0.163), (0.322, 0.213), (0.322, 0.286), (0.544, 0.294), (0.741, 0.283), (0.825, 0.269), (0.867, 0.304), (0.839, 0.325), (0.769, 0.304), (0.734, 0.325), (0.72, 0.466), (0.649, 0.874), (0.628, 0.923), (0.516, 0.944), (0.417, 0.93), (0.382, 0.874), (0.316, 0.508), (0.298, 0.311), (0.246, 0.269)]]),
 'bk1': ('basket-cj-seagrass-belly-xl', 'sku-CJJJJTJT19628-Wood', 'w', (.205, .2, .805, .865)), 'bk2': ('basket-cj-jute-rope-cylinder', 'sku-CJYD186026903CX', 'w', (.28, .05, .79, .73)), 'bk3': ('basket-cj-seagrass-linen-band-basket-large-32', 'p4', 'p', [[(0.32, 0.476), (0.367, 0.459), (0.554, 0.449), (0.789, 0.449), (0.888, 0.47), (0.894, 0.541), (0.865, 0.646), (0.841, 0.81), (0.812, 0.898), (0.707, 0.918), (0.519, 0.918), (0.402, 0.904), (0.367, 0.88), (0.35, 0.775), (0.32, 0.587), (0.314, 0.529)], [(0.256, 0.406), (0.279, 0.412), (0.326, 0.541), (0.332, 0.599), (0.314, 0.587), (0.309, 0.541), (0.273, 0.47)], [(0.958, 0.412), (0.982, 0.412), (0.947, 0.482), (0.882, 0.587), (0.859, 0.593), (0.859, 0.552), (0.894, 0.523), (0.923, 0.47)]]),
 'bowl1': ('bowl-aliexpress-carved-paulownia-dough-bowl-25-223208', 'p5', 'w', (.15, .14, .80, .45)), 'bowl2': ('bowl-cj-speckled-stoneware-rattan-handle-bowl-19', 'sku-CJCJ112665701AZ', 'g', (.005, .42, .5, .77)), 'bowl3': ('bowl-cj-vietnam-rattan-fruit-plate-23-living', 'sku-CJCF111583102BY', 'g', (.06, .27, .94, .82)),
 'rust': ('cushions-cj-washed-cotton-frayed', 'sku-CJZT218451524XC', 'g', (.18, .33, .83, .74)), 'cream': ('cushions-cj-cream-cotton-tassel-45', 'sku-CJJT171577002BY', 'p', [[(0.681, 0.248), (0.834, 0.22), (0.986, 0.187), (0.961, 0.311), (0.94, 0.466), (0.961, 0.649), (0.985, 0.775), (0.849, 0.786), (0.681, 0.757)]]),
}


def photo(card, name): return cv2.imread(f'{RF}{card}/{name}.jpg')


def cut(key):
    k = f'{S}cut/{key}.png'
    if os.path.exists(k): q = cv2.imread(k, -1); return q[..., :3], q[..., 3] / 255.
    card, name, mode, ar = CUT[key]; im = photo(card, name); h, w = im.shape[:2]; a = np.zeros((h, w), np.uint8)
    if mode == 'p':
        for p in ar: cv2.fillPoly(a, [np.int32(np.float32(p) * [w, h])], 1)
        if key == 'mag':  # thin black tubes by colour, the magazines blurred: no readable text
            q = np.zeros_like(a); cv2.rectangle(q, (int(.31 * w), int(.15 * h)), (int(.76 * w), int(.75 * h)), 1, -1); a |= ((im.max(2) < 95) & (q > 0)).astype(np.uint8); n, l, s, _ = cv2.connectedComponentsWithStats(a); a = (l == 1 + s[1:, 4].argmax()).astype(np.uint8)
            im = im.copy(); f = lambda p: np.int32(np.float32(p) * [w, h]); cv2.fillPoly(im, [f([(.455, .34), (.672, .358), (.665, .56), (.44, .53)])], (214, 224, 228)); cv2.polylines(im, [f([(.44, .47), (.672, .5)])], False, (170, 180, 185), 5)
            x = np.linspace(.40, .688, 40); y = np.polyval(np.polyfit([.40, .43, .485, .52, .555, .625, .665, .688], [.412, .385, .37, .3695, .378, .422, .49, .56], 5), x); cv2.polylines(im, [f(np.c_[x, y])], False, (28, 26, 26), int(.012 * w), cv2.LINE_AA)
    else:
        x0, y0, x1, y1 = [int(p * q) for p, q in zip(ar, (w, h, w, h))]
        if mode == 'w':
            b = (np.ptp(im, 2) > 30 if key in ('bowl1', 'bk1', 'pl1', 'bk2') else (im.min(2) < 236) | (np.ptp(im, 2) > 24)).astype(np.uint8); a[y0:y1, x0:x1] = b[y0:y1, x0:x1]; a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((7, 7)))
        else:
            x1, y1 = min(x1, w - 2), min(y1, h - 2); cv2.grabCut(im, a, (max(1, x0), max(1, y0), x1 - x0, y1 - y0), np.zeros((1, 65)), np.zeros((1, 65)), 8, cv2.GC_INIT_WITH_RECT); a = ((a == 1) | (a == 3)).astype(np.uint8); a = cv2.morphologyEx(a, cv2.MORPH_OPEN, np.ones((3, 3)))
        n, l, s, _ = cv2.connectedComponentsWithStats(a); a = (l == 1 + s[1:, 4].argmax()).astype(np.uint8)
        if key == 'chamber': a[(np.ptp(im, 2) < 38) & (im.max(2) > 110)] = 0  # paper seen through the handle
        if key not in ('lamp', 'pl1', 'pl2', 'bk1', 'bk2', 'mag', 'bowl2', 'jug', 'amph', 'sill1', 'chamber'):  # no see-through parts: fill the holes
            c, _ = cv2.findContours(a, 0, 2); a = cv2.drawContours(np.zeros_like(a), c, -1, 1, -1)
    ys, xs = np.where(a); a = cv2.erode(a, np.ones((3, 3))) if mode != 'p' and w > 400 else a; a = cv2.GaussianBlur(a.astype(np.float32), (0, 0), .8); r = np.s_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    o = np.dstack([im[r], (a[r] * 255).astype(np.uint8)])
    if key == 'cream': q = o[int(.42 * len(o)):int(.6 * len(o)), :45]; q[:] = np.pad(np.median(o[int(.42 * len(o)):int(.6 * len(o)), 50:110], (0, 1))[None, None], ((0, len(q) - 1), (0, 44), (0, 0)), 'edge').astype(np.uint8)
    if key == 'cream': o = np.hstack([o[:, ::-1], o])  # the left half stands behind another cushion in the photo; the cover is symmetrical
    os.makedirs(S + 'cut', exist_ok=True); cv2.imwrite(k, o); return cut(key)


def paste(img, c, a, M, tone=(1, 1, 1), log=None):
    """warp a cut by a 3x3 matrix, filtered for the size it lands in; returns the picture. log collects the alpha"""
    M = np.float32(M); z = max(1e-3, np.sqrt(abs(np.linalg.det(M[:2, :2] - np.outer(M[:2, 2], M[2, :2]))))); f = 1.
    if z < .5: f = min(1., z * 2); c = cv2.resize(c, None, fx=f, fy=f, interpolation=cv2.INTER_AREA); a = cv2.resize(a, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_AREA); M = M @ np.diag([1 / f, 1 / f, 1]).astype(np.float32)
    g = cv2.warpPerspective(c, M, (W, H), flags=cv2.INTER_AREA, borderMode=1).astype(np.float32); m = cv2.warpPerspective(a.astype(np.float32), M, (W, H), flags=cv2.INTER_LINEAR)
    if log is not None: log.append(m)
    m = m[..., None]; return (img * (1 - m) + np.clip(g * np.float32(tone), 0, 255) * m).astype(np.uint8)


def stand(img, cam, key, pos, w=None, h=None, tone=(1, 1, 1), flip=False, foot=.5, hang=False, sq=1., log=None, turn=0):
    """an upright product, foot on pos at true width or height (metres). foot = share of the cut's width above pos; hang: pos is the middle of the cut; sq squashes the height (a photo taken from higher up)"""
    c, a = cut(key) if isinstance(key, str) else key
    if flip: c, a = c[:, ::-1], a[:, ::-1]
    hh, ww = a.shape; k = cam.ppm(pos); s = k * w / ww if w else k * h / hh / sq; u, v = cam.px(pos); sy = s * sq; bot = v + sy * hh / 2 if hang else v
    M = np.float32([[s, 0, u - s * ww * foot], [0, sy, bot - sy * hh], [0, 0, 1]])
    if turn: t = np.radians(turn); T = np.float32([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1]]); C = np.float32([[1, 0, u], [0, 1, v], [0, 0, 1]]); M = C @ T @ np.linalg.inv(C) @ M
    return paste(img, c, a, M, tone, log)


def lay(img, key, q, tone=(1, 1, 1), log=None):
    """a flat thing on four pixels: far left, far right, near right, near left"""
    c, a = cut(key) if isinstance(key, str) else key; h, w = a.shape; return paste(img, c, a, cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32(q)), tone, log)


def poly(ps, f=0, e=0):
    m = np.zeros((H, W), np.uint8)
    for p in ps if isinstance(ps[0][0], (tuple, list)) else [ps]: cv2.fillPoly(m, [np.int32(p)], 255)
    if e: m = cv2.dilate(m, np.ones((e, e)))
    m = m.astype(np.float32) / 255; return cv2.GaussianBlur(m, (0, 0), f) if f else m


def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def mix(a, b, m): m = m[..., None]; return (a * (1 - m) + b * m).astype(np.uint8)


def toned(F, P, hole, s=45):
    """plate P in the light of the furnished picture F: ratio of the soft pictures, measured outside the hole"""
    k = .25; z = lambda i: cv2.resize(i.astype(np.float32), None, fx=k, fy=k, interpolation=cv2.INTER_AREA); m = 1 - np.minimum(1, z(hole) * 4); b = lambda i: cv2.GaussianBlur(i * (m[..., None] if i.ndim == 3 else 1), (0, 0), s * k)
    n = b(z(F)) + b(np.dstack([z(P)] * 1)) * 0; d = b(z(P)); wide = lambda i: cv2.GaussianBlur(i, (0, 0), 4 * s * k); w = cv2.GaussianBlur(m, (0, 0), s * k)[..., None]
    r = np.where(w > .05, n / np.maximum(d, 1e-3), wide(n) / np.maximum(wide(d), 1e-3)); r = cv2.resize(cv2.GaussianBlur(np.clip(r, .4, 2.5), (0, 0), 6), (W, H), interpolation=2); return np.clip(P * r, 0, 255).astype(np.uint8)


def wipe(F, P, areas, f=5, s=45):
    """old products out: the empty plate, toned, inside the areas"""
    m = poly(areas); return mix(F, toned(F, P, cv2.dilate(m, np.ones((9, 9))), s), cv2.GaussianBlur(cv2.dilate(m, np.ones((f, f))), (0, 0), f))


def heal(img, area, patch):
    """a hole in one material: the patch, its colour bent to the edge of the hole"""
    m = ((area > .3) * 255).astype(np.uint8) if isinstance(area, np.ndarray) else (poly(area) * 255).astype(np.uint8); p = 60; I = cv2.copyMakeBorder(img, p, p, p, p, cv2.BORDER_REFLECT); Mk = cv2.copyMakeBorder(m, p, p, p, p, cv2.BORDER_CONSTANT); ys, xs = np.where(Mk); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; t = patch
    while t.shape[0] < y1 - y0: t = np.vstack([t, t[::-1]])
    while t.shape[1] < x1 - x0: t = np.hstack([t, t[:, ::-1]])
    return cv2.seamlessClone(t[:y1 - y0, :x1 - x0].copy(), I, Mk[y0:y1, x0:x1], (int((x0 + x1) // 2), int((y0 + y1) // 2)), cv2.NORMAL_CLONE)[p:-p, p:-p]


def flat(patch, s=25):
    """a patch without its own light: only the weave"""
    p = patch.astype(np.float32); return np.clip(p / np.maximum(cv2.GaussianBlur(p, (0, 0), s), 1) * p.reshape(-1, 3).mean(0), 0, 255).astype(np.uint8)


def cloth(card, name, area):
    """a clean piece of the seller's cloth and its mean colour"""
    im = photo(card, name); h, w = im.shape[:2]; x0, y0, x1, y1 = [int(p * q) for p, q in zip(area, (w, h, w, h))]; return im[y0:y1, x0:x1]


def dye(img, m, ref, keep=.75, gain=1.):
    """cloth that keeps its pose: the seller's colour, the folds and light of the picture. ref = cloth piece; keep = how much of the room's lightness stays"""
    L = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32); t = cv2.cvtColor(ref, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32); t = np.median(t, 0); o = m > .5; l0 = np.median(L[..., 0][o]); g = (t[0] / l0) ** (1 - keep) * gain; L2 = L.copy(); L2[..., 0] = np.clip(L[..., 0] * g, 0, 255)
    k = np.clip(L2[..., 0] / max(1, t[0]), .45, 1.25)
    for i in (1, 2): L2[..., i] = 128 + (t[i] - 128) * k + .25 * (L[..., i] - np.median(L[..., i][o]))
    return mix(img, cv2.cvtColor(np.clip(L2, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR), m)


def shaded(img, cl, a, M, light, m0, log=None, tone=1.):
    """seller's cloth warped onto a drawn pose, times the soft light of that pose. light = picture with the pose, m0 = its mask"""
    g = cv2.cvtColor(light, 6).astype(np.float32); d = cv2.GaussianBlur(m0, (0, 0), 7); s = cv2.GaussianBlur(g * m0, (0, 0), 7) / np.maximum(d, .05); s = np.where(d > .05, s, np.median(g[m0 > .5])); s = np.clip(s / np.median(g[m0 > .5]), .45, 1.7); L = []
    o = paste(np.zeros_like(img), cl, a, M, (tone,) * 3, L); o = np.clip(o * s[..., None], 0, 255) / np.maximum(L[0][..., None], .02) * 1.; o = np.clip(o, 0, 255)
    if log is not None: log.append(L[0])
    return mix(img, o, L[0])


def light(img, q, gain=(1.22, 1.3, 1.36), f=9): return np.clip(img * (1 + (np.float32(gain) - 1) * poly(q, f)[..., None]), 0, 255).astype(np.uint8)


def contact(img, log, k=.35, r=9, dx=6, dy=5):
    """a soft hint of contact under what was just pasted, so the painter knows it stands: pixels under the lower edge only"""
    a = np.max(log, 0); b = cv2.GaussianBlur(cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (W, H)), (0, 0), r) * (1 - a); return (img * (1 - k * b[..., None])).astype(np.uint8)
