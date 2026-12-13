"""recolour.py <src_png> <out_png> <sku_from.jpg> <box_from> <sku_to.jpg> <box_to> <note>: a studio still of one colour of a product
turned into another colour of the SAME product in code (0 tokens), as the B1 room's Beige layer was made from its Khaki one: the
product's pixels x the two SKU photographs' main-colour ratio in linear light, per channel (a dye change under the same light: the
shading, the weave and the edge kept); the backdrop and the contact shadow untouched; the matte's soft edge blends it.
FB82 (2026-12-13): `recolour.py --hex <src_png> <out_png> <from_hex> <to_hex> <note> [--mask <png>]`: the card's own option colours, no
photograph read; without a kept matte, the product is found from the cream backdrop (backdrop_mask)"""
import sys, json, shutil, numpy as np, cv2
from PIL import Image
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import CODE as _CODE  # noqa: E402
sys.path.insert(0, _o.path.join(_CODE, 'assets/renders/wheel-studio/warm-modern/tools'))
from common import main_colour
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)


def backdrop_mask(o):
    """FB82: the product of an FB20/FB29 still (cream backdrop, a darker-only contact shadow of the same light), when no matte is kept:
    a smooth pixel (the high-pass L* under 0.8: the backdrop is rebuilt low-pass) near the backdrop's linear chromaticity and not lighter
    than it is backdrop or shadow; the rest, cleaned
    (open 3, components over 0.2 %, close 9, holes filled), is the product. o: RGB float 0-1 -> bool mask"""
    l = np.where(o <= 0.04045, o / 12.92, ((o + 0.055) / 1.055) ** 2.4)
    b = np.concatenate([l[:24].reshape(-1, 3), l[-24:].reshape(-1, 3), l[:, :24].reshape(-1, 3), l[:, -24:].reshape(-1, 3)])
    B = np.median(b, 0)
    c = l / np.maximum(l.sum(2, keepdims=True), 1e-5); cB = B / B.sum()
    Y = l @ [0.2126, 0.7152, 0.0722]; YB = float(B @ [0.2126, 0.7152, 0.0722])
    Ls = cv2.cvtColor(o.astype(np.float32), cv2.COLOR_RGB2Lab)[..., 0]
    hp = Ls - cv2.GaussianBlur(Ls, (0, 0), 2.0)
    sd = np.sqrt(np.maximum(cv2.blur(hp * hp, (7, 7)), 0))       # the backdrop and its shadow are rebuilt low-pass: only the grain is left
    bg = (sd < 0.8) & (np.linalg.norm(c - cB, axis=2) < 0.02) & (Y <= YB * 1.02)
    m = (~bg).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lb, st_, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros(m.shape, np.uint8)
    for i in range(1, n):
        if st_[i, cv2.CC_STAT_AREA] > 0.002 * m.size:
            keep[lb == i] = 1
    keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    ff = keep.copy(); h, w = ff.shape; fm = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(ff, fm, (0, 0), 1)
    return (keep | (1 - ff)).astype(bool)


def main_hex(argv):
    """recolour.py --hex <src_png> <out_png> <from_hex> <to_hex> <note> [--mask <png>]: the same, the two colours the card's own option values
    (no photograph read); the product's matte from --mask, else <src>-mask.png beside it, else backdrop_mask. Writes <out>, <out>-mask.png
    and <out>.json (the recolour record; with the measured colour of the product before and after)"""
    sys.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
    from recolour_layer import hex_lab, lab_lin, srgb as srgb_, recolour_rgba
    from common import de00
    a = argv[2:]; mk = None
    if '--mask' in a:
        j = a.index('--mask'); mk = a[j + 1]; del a[j:j + 2]
    src, out, fh, th, note = a[:5]
    im = np.asarray(Image.open(src).convert('RGB'))
    o = im.astype(np.float32) / 255
    mk = mk or (src.replace('.png', '-mask.png') if _o.path.exists(src.replace('.png', '-mask.png')) else None)
    m = (np.asarray(Image.open(mk).convert('L')) > 127) if mk else backdrop_mask(o)
    w = cv2.GaussianBlur(cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.0)
    cf, ct = hex_lab(fh), hex_lab(th)
    L = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
    Ln, factors, clipped = recolour_rgba(L, 'linear', cf, ct, weight=w.astype(np.float64), keep_grain=0.8)
    mode = 'linear'
    if clipped > 0.005 * m.sum():
        Ln, factors, clipped = recolour_rgba(L, 'lab', cf, ct, weight=w.astype(np.float64), keep_grain=0.8); mode = 'lab'
    Image.fromarray(Ln[..., :3]).save(out)
    Image.fromarray((m * 255).astype(np.uint8)).save(out.replace('.png', '-mask.png'))
    me = cv2.erode(m.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    lab = lambda x: cv2.cvtColor(x.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)
    c0, c1 = main_colour(lab(im), me), main_colour(lab(Ln[..., :3]), me)
    def expm(c_o, c_s):
        lo, ls = lab_lin(c_o), lab_lin(c_s); Yf = lambda v: float(v @ [0.2126, 0.7152, 0.0722]); k = Yf(lo) / max(Yf(ls), 1e-6)
        return round(float(de00(c_o, cv2.cvtColor(np.float32(np.clip(srgb_(ls * k), 0, 1))[None, None], cv2.COLOR_RGB2Lab)[0, 0])), 2)
    rec = dict(method=f'colour-only, in code (0 tokens): our own still of the same model x the ratio of the card\'s two option colours (hex, no photograph) in {mode} light, '
                      'on the product only (its matte; the backdrop and the contact shadow untouched), the fine grain kept',
               source_still=src, from_hex=fh, to_hex=th, mode=mode, ratio_linear=[round(float(v), 4) for v in factors], clipped_px=clipped,
               matte='given' if mk else 'backdrop_mask (chromaticity of the cream backdrop, darker-only)', product_px=int(m.sum()),
               source_lab=[round(float(v), 1) for v in c0], new_lab=[round(float(v), 1) for v in c1],
               source_de00_exposure_matched=expm(c0, cf), de00_exposure_matched=expm(c1, ct), note=note)
    json.dump(rec, open(out.replace('.png', '.json'), 'w'), indent=1)
    print(json.dumps(rec))
    return rec


if __name__ == '__main__' and sys.argv[1:2] == ['--hex']:
    main_hex(sys.argv); raise SystemExit(0)
def main_photos():
    """the round 1-2 form: the two colours from two SKU photographs (scratch only)"""
    src, out, sf, bf, st, bt, note = sys.argv[1], sys.argv[2], sys.argv[3], json.loads(sys.argv[4]), sys.argv[5], json.loads(sys.argv[6]), sys.argv[7]
    lin = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
    srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - 0.055)
    def sku_lin(p, b):
        s = np.asarray(Image.open(p).convert('RGB')).astype(np.float32) / 255
        h, w = s.shape[:2]; sb = s[int(b[1] * h):int(b[3] * h), int(b[0] * w):int(b[2] * w)]
        c = main_colour(cv2.cvtColor(sb, cv2.COLOR_RGB2Lab))
        return lin(cv2.cvtColor(c[None, None].astype(np.float32), cv2.COLOR_Lab2RGB)[0, 0]), c
    lf, cf = sku_lin(sf, bf); lt, ct = sku_lin(st, bt)
    ratio = lt / np.maximum(lf, 1e-4)
    o = np.asarray(Image.open(src).convert('RGB')).astype(np.float32) / 255
    m = np.asarray(Image.open(src.replace('.png', '-mask.png')).convert('L')) > 127
    w = cv2.GaussianBlur(cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.0)[..., None]
    new = srgb(np.clip(lin(o) * ratio[None, None], 0, 1))
    res = new * w + o * (1 - w)
    Image.fromarray(np.clip(np.rint(res * 255), 0, 255).astype(np.uint8)).save(out)
    shutil.copy(src.replace('.png', '-mask.png'), out.replace('.png', '-mask.png'))
    d = json.load(open(src.replace('.png', '.json')))
    d['recolour'] = dict(method='colour-only, in code (0 tokens): the source still x the two SKU photographs\' main-colour ratio in linear light, per channel, on the product only',
                         source_still=src.split('/')[-1], sku_from_lab=[round(float(v), 1) for v in cf], sku_to_lab=[round(float(v), 1) for v in ct],
                         ratio_linear=[round(float(v), 4) for v in ratio], note=note)
    json.dump(d, open(out.replace('.png', '.json'), 'w'), indent=1)
    print(json.dumps(d['recolour']))


if __name__ == '__main__':
    main_photos()
