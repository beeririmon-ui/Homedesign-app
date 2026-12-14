"""studio_band_recolour.py <src_png> <out_png> <spec.json>: FB89 (render-agent 2026-12-14). A studio still of one colourway of a mug set
turned into the other colourway of the SAME model in code (0 tokens): ONLY the glaze is recoloured (the outer rim band and the glazed
interior), the sandy body, the handle, the foot ring, the iron line at the lip, the lip's own highlight, the backdrop and the contact
shadow untouched. No supplier pixel is read here: the target is a measured Lab value (spec `to_lab`).

The band is traced, not drawn: per mug (spec `mugs`: its x span and the rows where the front lip is searched), a dynamic-programming
path along the most orange row (the iron line at the lip, |dy| <= 1 per column), the run of orange below it (its end), then a second
path below it along the band's own lower edge (the row under which the glaze turns browner or darker: the cream band's end; |dy| <= 1,
or <= 3 for a mug whose glaze runs down in drips, so the drips are followed, not straightened). The band is the rows between the iron
line's end and that edge; the interior is the rows above the iron line's top (less the front lip's highlight, `front_lip`) up to the
inner edge of the back lip's highlight (an ellipse through the iron line's top gives the rim opening; near its upper arc a
dynamic-programming path along the strongest fall of L* from the lip's highlight into the interior, |dy| <= 1): the glossy lip edge stays light, as the SKU photograph shows it.
Each band pixel is weighted by its glaze-likeness (its b* between its own column's cream and iron), so the edge to the iron line and
to an orange drip follows the pixels, not a stair of rows; iron flecks inside the glaze stay as they are.
The contact shadow is separated first (studio_recolour_r2.product_without_shadow) and never changed; at the band's two ends against
the backdrop (spec `backdrop_edges`: the mug's outline fitted on the rows below as a straight line) the pixel's backdrop share keeps the
REBUILT backdrop colour (inpainted from the ring round the product), and only the product's share takes the new colour (qa-fb82-r2 3:
no halo).
Colour: per pixel, its own luminance (linear) x k with the target's chromaticity (`chroma`: the measured SKU colour's, pulled
`warm` of the way to the backdrop's: the band is a gloss that mirrors the warm sweep); k sets the band's median L* (`band_L`); a soft
toe keeps L* >= `L_floor`. Writes <out>, <out>-mask.png (the recoloured weight) and <out>.json."""
import json, os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from studio_recolour_r2 import product_without_shadow  # noqa: E402
from recolour_layer import lin, srgb, lab_lin  # noqa: E402
import recolour_batch as RB  # noqa: E402
from common import main_colour  # noqa: E402

LUM = np.array([0.2126, 0.7152, 0.0722])
lab_of = lambda rgb01: cv2.cvtColor(np.clip(rgb01, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab).astype(np.float64)


def L_to_Y(L):
    return float(lab_lin(np.array([L, 0.0, 0.0])) @ LUM)


def dp(score, lo, hi, dmax, lam):
    """the path y(j) over the columns of `score` (rows lo[j]..hi[j]) with the highest sum of score - lam*|dy|, |dy| <= dmax"""
    Hh, n = score.shape
    NEG = -1e9
    rows = np.arange(Hh)
    acc = np.full((Hh, n), NEG); bp = np.zeros((Hh, n), int)
    acc[:, 0] = np.where((rows >= lo[0]) & (rows <= hi[0]), score[:, 0], NEG)
    for j in range(1, n):
        best = np.full(Hh, NEG); arg = np.zeros(Hh, int)
        for d in range(-dmax, dmax + 1):
            prev = np.roll(acc[:, j - 1], d) - lam * abs(d)
            if d > 0:
                prev[:d] = NEG
            if d < 0:
                prev[d:] = NEG
            m = prev > best; best[m] = prev[m]; arg[m] = (rows - d)[m]
        acc[:, j] = np.where((rows >= lo[j]) & (rows <= hi[j]), best + score[:, j], NEG); bp[:, j] = arg
    y = np.zeros(n, int); y[-1] = int(np.argmax(acc[:, -1]))
    for j in range(n - 1, 0, -1):
        y[j - 1] = bp[y[j], j]
    return y


def trace(lab, mugs):
    Lc, ac, bc = lab[..., 0], lab[..., 1], lab[..., 2]
    Lb, bb = cv2.GaussianBlur(Lc, (0, 0), 0.8), cv2.GaussianBlur(bc, (0, 0), 0.8)
    orange = np.clip(bb - 14, 0, 25) + 0.6 * np.clip(ac, 0, 10)
    edge = np.zeros_like(Lc)
    edge[2:-2] = (bb[3:-1] - bb[1:-3]) + 0.7 * (Lb[1:-3] - Lb[3:-1])
    out = {}
    for m in mugs:
        xs = np.arange(m['x0'], m['x1'] + 1); n = len(xs)
        im_ = dp(orange[:, xs], [m['lo']] * n, [m['hi']] * n, m.get('dmax1', 1), 3.0)      # the iron line's most orange row
        ie, it = [], []
        for j, x in enumerate(xs):
            y = im_[j]
            while y + 1 < Lc.shape[0] and orange[y + 1, x] > 6 and y - im_[j] < 10:
                y += 1
            ie.append(y)
            y = im_[j]
            while y - 1 > 0 and orange[y - 1, x] > 6 and im_[j] - y < 10:
                y -= 1
            it.append(y)
        med = lambda v: np.array([int(np.median(v[max(0, j - 3):j + 4])) for j in range(n)])
        ie, it = med(ie), med(it)
        be = dp(edge[:, xs], ie + m['hmin'], ie + m['hmax'], m['dmax2'], 1.0 if m['dmax2'] > 1 else 2.0)
        out[m['name']] = dict(x=xs, iron_mid=im_, iron_top=it, iron_end=ie, band_end=be)
    return out


def run(src, out, spec):
    im = np.asarray(Image.open(src).convert('RGB'))
    o = im.astype(np.float64) / 255
    lab = lab_of(o)
    m, shadow_px, shm = product_without_shadow(o.astype(np.float32))
    # the contact shadow: the shadow-like regions of some size (a few smooth glaze pixels of the backdrop's tint are not a shadow)
    n_, lb_, st_, _ = cv2.connectedComponentsWithStats(shm.astype(np.uint8), 8)
    shm = np.isin(lb_, [i for i in range(1, n_) if st_[i, cv2.CC_STAT_AREA] >= spec.get('shadow_min_px', 300)])
    shadow_px = int(shm.sum())
    a = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8))
    B = cv2.inpaint(im, cv2.dilate(a, np.ones((9, 9), np.uint8)), 9, cv2.INPAINT_TELEA)       # the rebuilt backdrop under the product
    Bl = lin(B.astype(np.float64) / 255)
    bd = np.median(np.concatenate([lab[:24].reshape(-1, 3), lab[-24:].reshape(-1, 3)]), 0)       # the backdrop's own colour
    tr = trace(lab, spec['mugs'])
    H, W = im.shape[:2]
    bc = cv2.GaussianBlur(lab[..., 2], (0, 0), 0.6)
    wb = np.zeros((H, W)); wi = np.zeros((H, W))
    for mg in spec['mugs']:
        t = tr[mg['name']]
        # the band: the rows from the iron line's middle to the band's edge (+1), each pixel by its glaze-likeness against the iron in
        # its own column (b* between the column's cream and its iron: a soft, true-to-pixel edge to the iron line and to an orange drip)
        bcre = np.array([np.median(bc[ye + 1:yb + 1, x]) for x, ye, yb in zip(t['x'], t['iron_end'], t['band_end'])])
        biro = np.array([np.median(bc[yt:ye + 1, x]) for x, yt, ye in zip(t['x'], t['iron_top'], t['iron_end'])])
        sm = lambda v: np.array([np.median(v[max(0, j - 6):j + 7]) for j in range(len(v))])
        bcre, biro = sm(bcre), sm(biro)
        for j, (x, ym, yb) in enumerate(zip(t['x'], t['iron_mid'], t['band_end'])):
            span = max(biro[j] - bcre[j], 6.0)
            for y in range(ym, yb + 2):
                g = 1 - np.clip((bc[y, x] - bcre[j] - 2) / span, 0, 1)
                wb[y, x] = max(wb[y, x], g * (spec.get('edge_w', 0.4) if y == yb + 1 else 1.0))
        if mg.get('interior', True):
            # the rim opening: an ellipse through the iron line's top (its lower arc); its upper arc moved down by the back lip's own
            # thickness (the median offset of a DP path along the fall of L* from the lip's highlight into the interior): the
            # interior's top. Its bottom: the iron line's top less the front lip's highlight (`front_lip` rows)
            x = t['x'].astype(float); yt = t['iron_top'].astype(float)
            cx = (x[0] + x[-1]) / 2; A = (x[-1] - x[0]) / 2 + 2
            sv = np.sqrt(np.clip(1 - ((x - cx) / A) ** 2, 0, 1))
            (cy, Bv), *_ = np.linalg.lstsq(np.stack([np.ones_like(sv), sv], 1), yt, rcond=None)
            up = cy - Bv * sv
            Lb = cv2.GaussianBlur(lab[..., 0], (0, 0), 0.8)
            drop = np.zeros_like(Lb); drop[1:-1] = Lb[:-2] - Lb[2:]
            ua = np.round(up).astype(int)
            tops = dp(drop[:, t['x']], ua - spec.get('lip_search_up', 8), ua + spec.get('lip_search_down', 14), 1, 2.0) + 1
            off = float(np.median((tops - up)[(sv > 0.3)])) + mg.get('lip_extra', 0.0)
            itop = up + off
            for xx, ytop, yt_ in zip(t['x'], itop, t['iron_top']):
                ybot = yt_ - spec.get('front_lip', 2) - 0.5
                for y in range(int(np.floor(ytop)), int(np.ceil(ybot)) + 1):
                    cov = max(0.0, min(y + 0.5, ybot) - max(y - 0.5, ytop))
                    if cov > 0:
                        wi[y, xx] = max(wi[y, xx], cov)
            t['interior_offset'] = off
    w = np.clip(np.maximum(wb, wi), 0, 1)
    w *= (~shm).astype(np.float64)                                             # the contact shadow is never coloured
    # the product's share of each pixel: 1, except at a band end that meets the backdrop (spec `backdrop_edges`: the mug's outline there,
    # a straight line fitted to the first pixel further than 6 dE76 from the backdrop on the rows given): by the pixel's distance to that
    # line (its backdrop share keeps the REBUILT backdrop colour, qa-fb82-r2 3)
    ol = lin(o)
    far = np.linalg.norm(lab - bd, axis=2) > 6
    share = np.ones((H, W)); ring = np.zeros((H, W), bool); edges_fit = []
    for mg in spec['mugs']:
        for e in mg.get('backdrop_edges', []):
            ys_ = np.arange(e['rows'][0], e['rows'][1] + 1); xs_ = []
            for y in ys_:
                r = np.nonzero(far[y, e['win'][0]:e['win'][1]])[0]
                xs_.append(e['win'][0] + (r[0] if e['side'] == 'left' else r[-1]) if len(r) else np.nan)
            xs_ = np.array(xs_, float); ok = ~np.isnan(xs_)
            ka, kb = np.polyfit(ys_[ok], xs_[ok], 1)
            edges_fit.append(dict(mug=mg['name'], side=e['side'], x_of_y=[round(float(ka), 4), round(float(kb), 2)]))
            yy, xx = np.mgrid[0:H, 0:W]
            xe = ka * yy + kb - 0.5                    # the outline: the first product pixel's left edge
            dd = (xx - xe) if e['side'] == 'left' else (xe + 1 - xx)
            zone = (np.abs(xx - xe) < 12) & (yy >= e['zone_rows'][0]) & (yy <= e['zone_rows'][1])
            sh = np.clip(dd, 0, 1)
            share = np.where(zone, np.minimum(share, sh), share)
            ring |= zone & (sh > 0) & (sh < 1)
    Bl = lin(B.astype(np.float64) / 255)
    # the colour
    bd_lin = lab_lin(bd); bd_ch = bd_lin / float(bd_lin @ LUM)
    to_lin = lab_lin(np.array(spec['to_lab'], float)); to_ch = to_lin / float(to_lin @ LUM)
    neu = np.ones(3)
    base_ch = to_ch if spec.get('chroma', 'neutral') == 'measured' else neu
    chrom = base_ch * (1 - spec.get('warm', 0.25)) + bd_ch * spec.get('warm', 0.25); chrom = chrom / float(chrom @ LUM)
    P = np.clip((ol - (1 - share)[..., None] * Bl) / np.maximum(share, 1e-3)[..., None], 0, 1)      # the product's own colour in the pixel
    band_full = (wb > 0.99) & (share > 0.99)
    k = L_to_Y(spec['band_L']) / float(np.median(P[band_full] @ LUM))
    Yf = L_to_Y(spec.get('L_floor', 12.0))
    Yn = (P @ LUM) * k
    Yn = Yn + Yf * np.exp(-Yn / Yf)
    newP = np.clip(Yn[..., None] * chrom, 0, 1)
    ww = (w * share)[..., None]
    res_l = ol + ww * (newP - P)                       # = backdrop share (rebuilt backdrop) + product share x the new colour, mixed by w
    res = np.where(ww > 0.004, np.clip(np.rint(srgb(np.clip(res_l, 0, 1)) * 255), 0, 255), im).astype(np.uint8)
    Image.fromarray(res).save(out)
    Image.fromarray(np.clip(w * share * 255, 0, 255).astype(np.uint8)).save(out.replace('.png', '-mask.png'))
    rl = lab_of(res.astype(np.float64) / 255)
    bandL = rl[band_full]; intL = rl[(wi > 0.99) & (share > 0.99)]
    chg = (res != im).any(2)
    rec = dict(source_still=src, to_lab=spec['to_lab'], k=round(k, 5), chroma=[round(float(x), 4) for x in chrom],
               band_lab=[round(float(x), 1) for x in main_colour(bandL)], band_L_p05_p50_p95=[round(float(x), 1) for x in np.percentile(bandL[:, 0], [5, 50, 95])],
               interior_lab=[round(float(x), 1) for x in main_colour(intL)] if len(intL) > 50 else None,
               band_px=int(band_full.sum()), interior_px=int(((wi > 0.99) & (share > 0.99)).sum()), changed_px=int(chg.sum()),
               shadow_px_excluded=shadow_px, changed_in_shadow_px=int((chg & shm).sum()),
               changed_outside_weight_px=int((chg & (w * share <= 0.004)).sum()),
               ring_px=int((ring & (w > 0)).sum()), backdrop_edges=edges_fit, de00_exposure_matched=RB.exp_matched(main_colour(bandL), np.array(spec['to_lab'], float)),
               trace={k2: dict(x0=int(v2['x'][0]), x1=int(v2['x'][-1]), band_h_median=float(np.median(v2['band_end'] - v2['iron_end'])))
                      for k2, v2 in tr.items()}, spec=spec)
    json.dump(rec, open(out.replace('.png', '.json'), 'w'), indent=1)
    print(json.dumps({k2: v2 for k2, v2 in rec.items() if k2 not in ('spec',)}))
    return rec


if __name__ == '__main__':
    if sys.argv[1:2] in (['-h'], ['--help'], []):
        print(__doc__); raise SystemExit(0)
    run(sys.argv[1], sys.argv[2], json.load(open(sys.argv[3])))
