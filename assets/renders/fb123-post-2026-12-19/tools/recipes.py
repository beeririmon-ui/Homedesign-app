"""MOCK40: the code-mask recipes for studio.from_raw (protect / clip), for the stills whose backdrop-model mask tore (a cream or
lit product on the cream backdrop: the product_mask weighs L* at 0.15, so a lit face of the backdrop's own colour reads as
backdrop and is rebuilt as backdrop; or it took a wall patch or a cast shadow in, which shows as a lighter block).
  lit      protect = the mask, plus the pixels lighter than the backdrop model by 2.5 L* and the weave's texture, within
           20 px of the mask, closed and hole-filled: a lit cream face stays product (MOCK40 item 2)
  texclip  the MOCK39 tassel-cushion recipe without its smooth-rim rule: protect = the texture body eroded 15 px, clip = the
           texture body + 9 px: a wall patch or a floor the code mask took in stays backdrop
  pad      texclip, and the border fade never touches the product body (the texture body, warped to the square, is added
           to the fade's product core): the pad's end at the raw border keeps its colour, only the cast shadow fades
  ring     clip = product_mask's own colour test without its hole fill (+1 px), and GrabCut without its hole fill: the
           backdrop inside a ring stays backdrop (no seam of the raw inside the towel ring)
Import from a from_raw subprocess:  import recipes; KW = recipes.kw(<name>)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../tools/stills'))
import numpy as np, cv2  # noqa: E402
import studio  # noqa: E402

K = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
T = lambda rgb: studio.texture_mask(rgb, 0.45, 4, 15)


def fillholes(m):
    m = m.astype(np.uint8); ff = np.pad(m.copy(), 1); cv2.floodFill(ff, None, (0, 0), 1)
    return (m | (1 - ff[1:-1, 1:-1])).astype(bool)


def lit(rgb, dl=2.5, near=41, tex=True):
    m, B = studio.product_mask(rgb)
    up = (studio.lab(rgb)[..., 0] - B[..., 0]) > dl
    zone = cv2.dilate(m.astype(np.uint8), K(near)).astype(bool)
    p = up & zone
    if tex:
        p |= T(rgb) & zone
    p = cv2.morphologyEx(p.astype(np.uint8), cv2.MORPH_CLOSE, K(15)).astype(bool)
    return fillholes(p | m)


def _texclip():
    return dict(protect=lambda rgb: cv2.erode(T(rgb).astype(np.uint8), K(31)).astype(bool),
                clip=lambda rgb: cv2.dilate(T(rgb).astype(np.uint8), K(19)).astype(bool))


def _pad():
    kw = _texclip(); body = {}
    p0 = kw['protect']

    def protect(rgb):
        p = p0(rgb); body['raw'] = p; return p
    kw['protect'] = protect
    bf0 = studio.border_fade

    def border_fade(o, frame, m, ramp=96, **k):
        N = o.shape[0]
        extra = cv2.warpAffine(body['raw'].astype(np.uint8), studio.LAST_M, (N, N), flags=cv2.INTER_NEAREST, borderValue=0).astype(bool)
        pc, _ = studio.product_core(o, m, frame=frame)
        return bf0(o, frame, m, ramp, core=(pc | extra) & m, **k)
    studio.border_fade = border_fade
    return kw


def colour_only(rgb, t_d=3.2, t_tex=2.0):
    """product_mask's own product test (colour off the backdrop model, texture, or dark), without its hole fill"""
    _, B = studio.product_mask(rgb); L = studio.lab(rgb)
    d = np.sqrt((0.15 * (L[..., 0] - B[..., 0])) ** 2 + (L[..., 1] - B[..., 1]) ** 2 + (L[..., 2] - B[..., 2]) ** 2)
    p = (d > t_d) | (studio.texture_of(L[..., 0]) > t_tex) | (L[..., 0] < B[..., 0] - 30)
    p = cv2.morphologyEx(p.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    return cv2.morphologyEx(p, cv2.MORPH_CLOSE, K(7)).astype(bool)


def _ring():
    r0 = studio.refine

    def refine(rgb, m):        # GrabCut's edge, without its hole fill: the ring's inside stays out of the mask
        return r0(rgb, m) & cv2.dilate(m.astype(np.uint8), K(7)).astype(bool)
    studio.refine = refine
    return dict(clip=lambda rgb: cv2.dilate(colour_only(rgb).astype(np.uint8), K(3)).astype(bool))


def kw(name):
    if name == 'lit': return dict(protect=lambda rgb: lit(rgb))
    if name == 'texclip': return _texclip()
    if name == 'pad': return _pad()
    if name == 'ring': return _ring()
    raise SystemExit(f'recipes: no recipe {name}')


def rim_clamp(o, m, band=6, field_lab=(92.0, 1.0, 7.0)):
    """MOCK40: the light rim a code mask leaves round a cream product (the raw's backdrop, lighter than the rebuilt field, kept
    in the mask's outer few px): in the mask's outer band, a pixel of the field's own colour (a*, b* within 4 / 6 of it) that is
    lighter than the field takes the field's L* (the backdrop only darkens, as studio.dehalo). Product pixels off the field's
    colour, and every darker pixel, are untouched. -> (out, rec)"""
    L = studio.lab(o)
    di = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5)
    fL, fa, fb = field_lab
    sel = m & (di <= band) & (L[..., 0] > fL + 0.3) & (np.abs(L[..., 1] - fa) < 4) & (np.abs(L[..., 2] - fb) < 6)
    w = cv2.GaussianBlur(sel.astype(np.float32), (0, 0), 1.0) * m
    L2 = L.copy(); L2[..., 0] = np.where(L[..., 0] > fL, L[..., 0] * (1 - w) + fL * w, L[..., 0])
    out = np.clip(cv2.cvtColor(L2.astype(np.float32), cv2.COLOR_Lab2RGB), 0, 1)
    return out, dict(band_px=band, px=int(sel.sum()))
