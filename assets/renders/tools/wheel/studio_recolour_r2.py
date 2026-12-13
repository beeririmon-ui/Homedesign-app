"""studio_recolour_r2.py <src_png> <out_png> <from_lab json> <to_lab json> <note> [--clusters 2 --cluster-src '<json list of Lab>']:
FB82 round 2 (render-agent 2026-12-13): a studio still of one colour of a product turned into another colour of the SAME product in code
(0 tokens), with the two fixes QA asked for (qa-fb82-recolour-2026-12-13):
  - the contact shadow is separated from the product BEFORE the colour: a pixel of the backdrop's own linear chromaticity that is darker
    than the backdrop and smooth (the key light's shadow on the cream sweep) is shadow, not product, and is never coloured;
  - no halo: the backdrop under the product is rebuilt (inpainted from the ring round it, its shadow included), and the edge band takes
    the colour change only in proportion to the product's share of the pixel (recolour_r2's unmixing), so cream at the edge never turns
    cyan; the hue is held to the target's.
The two colours are MEASURED SKU colours (measured-colours-2026-12-13.json); no supplier photograph is read here.
Writes <out>, <out>-mask.png (the product, its shadow excluded) and <out>.json."""
import json, os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recolour_r2 import recolour_r2, lab_f  # noqa: E402
from recolour import backdrop_mask  # noqa: E402
from recolour_layer import lin  # noqa: E402
import recolour_batch as RB  # noqa: E402
from common import de00, main_colour  # noqa: E402


def product_without_shadow(o, loose=False):
    m0 = backdrop_mask(o)
    l = lin(o.astype(np.float64))
    b = np.concatenate([l[:24].reshape(-1, 3), l[-24:].reshape(-1, 3), l[:, :24].reshape(-1, 3), l[:, -24:].reshape(-1, 3)])
    B = np.median(b, 0); cB = B / B.sum()
    s = np.maximum(l.sum(2), 1e-5); c = l / s[..., None]
    Y = l @ [0.2126, 0.7152, 0.0722]; YB = float(B @ [0.2126, 0.7152, 0.0722])
    Ls = cv2.cvtColor(o.astype(np.float32), cv2.COLOR_RGB2Lab)[..., 0]
    hp = Ls - cv2.GaussianBlur(Ls, (0, 0), 2.0)
    sd = np.sqrt(np.maximum(cv2.blur(hp * hp, (9, 9)), 0))
    shadow = (np.linalg.norm(c - cB, axis=2) < 0.025) & (Y < YB * 0.995) & (sd < 1.6)
    if loose:      # a warm bounce in the shadow of a textured product (waffle): any smooth region darker than the backdrop is shadow, whatever its tint
        shadow |= (Y < YB * 0.995) & (cv2.GaussianBlur(sd, (0, 0), 2) < 1.0)
    sh = cv2.morphologyEx(shadow.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)).astype(bool)
    m = m0 & ~sh
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros(m.shape, np.uint8)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] > 0.002 * m.size:
            keep[lb == i] = 1
    keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    ff = keep.copy(); h, w = ff.shape; fm = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(ff, fm, (0, 0), 1)
    return (keep | (1 - ff)).astype(bool), int((m0 & sh).sum()), (m0 & sh)


def run(src, out, cf, ct, note, clusters=0, csrc=None, loose=False):
    im = np.asarray(Image.open(src).convert('RGB'))
    o = im.astype(np.float32) / 255
    m, shadow_px, shm = product_without_shadow(o, loose)
    a = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8))
    under = cv2.inpaint(im, cv2.dilate(a, np.ones((9, 9), np.uint8)), 9, cv2.INPAINT_TELEA)
    L = np.dstack([im, a * 255]).astype(np.uint8)
    lab = lab_f(o.astype(np.float64))
    core = cv2.erode(m.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
    body = main_colour(lab, core)
    Ln, info, w, pred = recolour_r2(L, under, np.array(cf, float), np.array(ct, float), body, None, clusters,
                                    [np.array(v, float) for v in csrc] if csrc else None, use_cmask=False,
                                    w_floor=cv2.GaussianBlur(np.clip((cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) - 2.0) / 2.0, 0, 1), (0, 0), 0.7).astype(np.float64))
    res = np.where(a[..., None] > 0, Ln[..., :3], im)
    if loose:      # the shadow keeps its depth (L*) but loses the old colour's bounce: its tint set to the backdrop's
        sz = cv2.dilate(shm.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool) & ~cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
        bl = lab_f(o.astype(np.float64)); bd = np.median(np.concatenate([bl[:24].reshape(-1, 3), bl[-24:].reshape(-1, 3)]), 0)
        rl = lab_f(res.astype(np.float64) / 255)
        wz = cv2.GaussianBlur(sz.astype(np.float64), (0, 0), 1.5)
        rl[..., 1] = rl[..., 1] * (1 - wz) + bd[1] * wz; rl[..., 2] = rl[..., 2] * (1 - wz) + bd[2] * wz
        rl[..., 0] = np.where(sz, bl[..., 0], rl[..., 0]) * 1.0
        res2 = np.clip(np.rint(cv2.cvtColor(rl.astype(np.float32), cv2.COLOR_Lab2RGB) * 255), 0, 255).astype(np.uint8)
        res = np.where((wz > 0.01)[..., None], res2, res)
    Image.fromarray(res).save(out)
    Image.fromarray((m * 255).astype(np.uint8)).save(out.replace('.png', '-mask.png'))
    me = cv2.erode(m.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    c0, c1 = main_colour(lab, me), main_colour(lab_f(res.astype(np.float64) / 255), me)
    ring = cv2.dilate(a, np.ones((9, 9), np.uint8)).astype(bool) & ~a.astype(bool)
    rec = dict(method='colour-only, in code (0 tokens): our own still of the same model x the ratio of the two MEASURED SKU colours in linear light; '
                      'the contact shadow separated from the product first (backdrop chromaticity, darker, smooth: never coloured); the edge band by '
                      'unmixing against the rebuilt backdrop (no halo); the hue held to the target\'s',
               source_still=src, from_lab=list(cf), to_lab=list(ct),
               product_px=int(m.sum()), shadow_px_excluded=shadow_px, source_lab=[round(float(v), 1) for v in c0], new_lab=[round(float(v), 1) for v in c1],
               source_de00_exposure_matched=RB.exp_matched(c0, np.array(cf, float)), de00_exposure_matched=RB.exp_matched(c1, np.array(ct, float)),
               outside_changed_px=int(((res != im).any(2) & ~a.astype(bool)).sum()), ring_changed_px=int(((res != im).any(2) & ring).sum()),
               recolour=info, note=note)
    json.dump(rec, open(out.replace('.png', '.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in rec.items() if k not in ('recolour', 'method')}))
    return rec


if __name__ == '__main__':
    if sys.argv[1:2] in (['-h'], ['--help'], []):
        print(__doc__); raise SystemExit(0)
    a = sys.argv[1:]
    cl, cs = 0, None
    loose = '--shadow-loose' in a
    a = [x for x in a if x != '--shadow-loose']
    if '--clusters' in a:
        j = a.index('--clusters'); cl = int(a[j + 1]); del a[j:j + 2]
    if '--cluster-src' in a:
        j = a.index('--cluster-src'); cs = json.loads(a[j + 1]); del a[j:j + 2]
    run(a[0], a[1], json.loads(a[2]), json.loads(a[3]), a[4], cl, cs, loose)
