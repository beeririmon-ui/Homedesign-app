"""studio_band_recolour.py <src_png> <out_png> <spec.json>: FB89 (render-agent 2026-12-14). A studio still of one colourway of a mug set
turned into the other colourway of the SAME model in code (0 tokens): ONLY the glaze is recoloured (the outer rim band and the glazed
interior), the sandy body, the handle, the foot ring, the iron line at the lip, the lip's own highlight, the backdrop and the contact
shadow untouched. No supplier pixel is read here: the target is a measured Lab value (spec `to_lab`).

The band is traced, not drawn: per mug (spec `mugs`: its x span and the rows where the front lip is searched), a dynamic-programming
path along the most orange row (the iron line at the lip, |dy| <= 1 per column), the run of orange below it (its end), then a second
path below it along the band's own lower edge (the row under which the glaze turns browner or darker: the cream band's end; |dy| <= 1,
or <= 3 for a mug whose glaze runs down in drips, so the drips are followed, not straightened). The band is the rows between the iron
line's end and that edge; the interior is the rows above the iron line's top (less the front lip's highlight, `front_lip`) up to the
back lip's highlight (the first `lip_L`-bright rows: the glossy lip edge stays light, as the SKU photograph shows it).
The contact shadow is separated first (studio_recolour_r2.product_without_shadow) and never changed; at the band's two ends against
the backdrop the pixel's backdrop share keeps the REBUILT backdrop colour (inpainted from the ring round the product), and only the
product's share takes the new colour (qa-fb82-r2 3: no halo).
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
        it = dp(orange[:, xs], [m['lo']] * n, [m['hi']] * n, 1, 3.0)
        ie = []
        for j, x in enumerate(xs):
            y = it[j]
            while y + 1 < Lc.shape[0] and orange[y + 1, x] > 6 and y - it[j] < 10:
                y += 1
            ie.append(y)
        ie = np.array([int(np.median(ie[max(0, j - 3):j + 4])) for j in range(n)])
        be = dp(edge[:, xs], ie + m['hmin'], ie + m['hmax'], m['dmax2'], 1.0 if m['dmax2'] > 1 else 2.0)
        out[m['name']] = dict(x=xs, iron_top=it, iron_end=ie, band_end=be)
    return out


def run(src, out, spec):
    im = np.asarray(Image.open(src).convert('RGB'))
    o = im.astype(np.float64) / 255
    lab = lab_of(o)
    m, shadow_px, shm = product_without_shadow(o.astype(np.float32))
    a = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8))
    B = cv2.inpaint(im, cv2.dilate(a, np.ones((9, 9), np.uint8)), 9, cv2.INPAINT_TELEA)       # the rebuilt backdrop under the product
    Bl = lin(B.astype(np.float64) / 255)
    bd = np.median(np.concatenate([lab[:24].reshape(-1, 3), lab[-24:].reshape(-1, 3)]), 0)       # the backdrop's own colour
    tr = trace(lab, spec['mugs'])
    H, W = im.shape[:2]
    wb = np.zeros((H, W)); wi = np.zeros((H, W))
    for mg in spec['mugs']:
        t = tr[mg['name']]
        for x, yt, ye, yb in zip(t['x'], t['iron_top'], t['iron_end'], t['band_end']):
            wb[ye, x] = max(wb[ye, x], spec.get('iron_end_w', 0.3))
            wb[ye + 1:yb + 1, x] = 1.0
            wb[yb + 1, x] = max(wb[yb + 1, x], spec.get('edge_w', 0.4))
            if mg.get('interior', True):
                y = yt - spec.get('front_lip', 3)
                while y > yt - mg.get('interior_max', 120):
                    if lab[y, x, 0] >= spec.get('lip_L', 87) and lab[y - 1, x, 0] >= spec.get('lip_L', 87):
                        break
                    wi[y, x] = 1.0
                    y -= 1
                if y < yt - spec.get('front_lip', 3):
                    wi[y + 1, x] = 0.5
    # the product's share of each pixel: 1 inside; on the product's outline (against the backdrop) by the projection between the rebuilt
    # backdrop and the product's colour two pixels inside (its silhouette from the shadow-free mask)
    w = np.clip(np.maximum(wb, wi), 0, 1)
    w *= (~shm).astype(np.float64)                                             # the contact shadow is never coloured
    ol = lin(o)
    dist = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 3)
    share = np.ones((H, W))
    ring = (dist < 2.5) & (w > 0)
    inner = cv2.GaussianBlur(ol * (dist >= 3)[..., None], (0, 0), 2) / np.maximum(cv2.GaussianBlur((dist >= 3).astype(np.float64), (0, 0), 2), 1e-4)[..., None]
    v = inner - Bl
    t = np.sum((ol - Bl) * v, 2) / np.maximum(np.sum(v * v, 2), 1e-9)
    share = np.where(ring, np.clip(t, 0, 1), share)
    share = np.where(m | ring, share, 0.0)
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
               ring_px=int(ring.sum()), de00_exposure_matched=RB.exp_matched(main_colour(bandL), np.array(spec['to_lab'], float)),
               trace={k2: dict(x0=int(v2['x'][0]), x1=int(v2['x'][-1]), band_h_median=float(np.median(v2['band_end'] - v2['iron_end'])))
                      for k2, v2 in tr.items()}, spec=spec)
    json.dump(rec, open(out.replace('.png', '.json'), 'w'), indent=1)
    print(json.dumps({k2: v2 for k2, v2 in rec.items() if k2 not in ('spec',)}))
    return rec


if __name__ == '__main__':
    if sys.argv[1:2] in (['-h'], ['--help'], []):
        print(__doc__); raise SystemExit(0)
    run(sys.argv[1], sys.argv[2], json.load(open(sys.argv[3])))
