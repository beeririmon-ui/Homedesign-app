"""recolour_layer.py: a colour of the same product in the room, in code (0 tokens; as the B1 Beige mat was made from the Khaki): the default
layer's pre-grade RGB x the ratio of the two colours in linear light, per channel (or, for a small lightening, in L*a*b*); alpha and shadow
the default's.

Two forms:
  recolour_layer.py <room> <slot> <out_name> <sku_from.jpg> <box_from> <sku_to.jpg> <box_to> [linear|lab [scale]]
      (round 1-2) the two colours are the main colours of two SKU photographs (scratch only), measured in code.
      Writes $WR/rooms/<room>/opt/<out_name>-layer.png and -shadow.png, and a record.
  recolour_layer.py --hex <room> <slot> <out_name> <from_hex> <to_hex> [linear|lab] [--product <row product>] [--out <dir>]
      (FB82, 2026-12-13) the two colours are the card's own option values (`options.axes[color].values[].hex` of the SKU in the room and
      of the SKU of the option): no photograph is read. <room> is any key of room.py (a warm-modern key, or `<config>.<style>`).
      --product picks the slot's row of that product (a split frame's runner; an existing option row); every row of it is recoloured.
      Writes <out>/<out_name>-layer[-<k>].png, -shadow[-<k>].png and <out_name>.json (default $WR/rooms/<room>/opt).

From code: `from recolour_layer import recolour_rgba, hex_lab` (the colour step alone: an RGBA layer, the mode, two Lab colours)."""
import sys, json, os, numpy as np, cv2
from PIL import Image
import os as _o; sys.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))  # this folder's tools
import sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import CODE as _CODE  # noqa: E402
sys.path.insert(0, _o.path.join(_CODE, 'assets/renders/wheel-studio/warm-modern/tools'))
from common import main_colour  # noqa: E402

lin = lambda x: np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
srgb = lambda x: np.where(x <= 0.0031308, x * 12.92, 1.055 * np.clip(x, 0, None) ** (1 / 2.4) - 0.055)
METHOD_LIN = "colour-only, in code (0 tokens): the default layer's pre-grade RGB x the two {src} main-colour ratio in linear light, per channel; alpha and shadow the default's"
METHOD_LAB = ("colour-only, in code (0 tokens): the default layer's pre-grade L* x the two {src} L* ratio (a soft shoulder above 88), a* and b* "
              "{ab}; alpha and shadow the default's")


def hex_lab(h):
    """a card's hex (#RRGGBB) as Lab (OpenCV float: L 0-100)"""
    h = h.lstrip('#')
    rgb = np.float32([[[int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]]])
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2Lab)[0, 0].astype(np.float64)


def lab_lin(c):
    return lin(cv2.cvtColor(np.float32(c)[None, None], cv2.COLOR_Lab2RGB)[0, 0].astype(np.float64))


def product_weight(L, under, band=10, sigma=6.0, floor_de=8.0):
    """FB82: how much of each layer pixel is the product (1) and how much the room's margin the cut kept round it (0). Inside the
    opaque core, more than `band` px from the alpha's edge: 1. In the edge band, the mixing of the two is unmixed: the pixel's dE76
    from the canvas under it (`under`: the stack below the row, its shadow applied), over the local product's dE76 from it (the
    product's colour carried out from the core, a normalised blur of sigma px; at least floor_de). A colour of the margin would tint
    the floor or the wall round the product (a halo); a hard switch would cut the product out (SHARP)."""
    a = L[..., 3]
    din = cv2.distanceTransform((a > 0).astype(np.uint8), cv2.DIST_L2, 5)
    la = cv2.cvtColor(L[..., :3].astype(np.float32) / 255, cv2.COLOR_RGB2Lab)
    lu = cv2.cvtColor(under.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)
    core = ((din > band) & (a == 255)).astype(np.float32)
    k = cv2.GaussianBlur(core, (0, 0), sigma)
    P = cv2.GaussianBlur(la * core[..., None], (0, 0), sigma) / np.maximum(k, 1e-4)[..., None]
    far = k < 1e-3
    if core.any():
        P[far] = np.median(la[core > 0], 0)
    D = np.maximum(np.linalg.norm(P - lu, axis=2), floor_de)
    d = np.linalg.norm(la - lu, axis=2)
    w = np.clip(cv2.GaussianBlur(d, (0, 0), 0.7) / D, 0, 1)   # beta of the mix: the pixel's step from the room over the product's
    w = np.where(core > 0, 1.0, w)
    return np.where(a > 0, w, 0.0)


def recolour_rgba(L, mode, cf, ct, scale=False, weight=None, keep_grain=0.0):
    """L: RGBA uint8; cf, ct: Lab of the colour from and to -> (new RGBA, factors, clipped px). The alpha is kept as it is.
    weight (FB82): a 0-1 map of the product (product_weight), the rest of the layer kept; keep_grain (FB82): the sigma (px) of the fine
    detail kept at its own amplitude (the canvas-position grain of the finish, which a darker colour would otherwise scale down)."""
    rgb0 = L[..., :3].astype(np.float64) / 255
    rgb = cv2.GaussianBlur(rgb0, (0, 0), keep_grain) if keep_grain else rgb0
    if mode == 'lab':      # L* scaled by the colours' ratio (a soft shoulder above 88, no clipped highlight), a* and b* shifted by their difference
        lab = cv2.cvtColor(rgb.astype(np.float32), cv2.COLOR_RGB2Lab).astype(np.float64)
        kL = float(ct[0]) / float(cf[0])
        Lx = lab[..., 0] * kL
        Lx = np.where(Lx > 88, 88 + 12 * (1 - np.exp(-(Lx - 88) / 12)), Lx)
        lab[..., 0] = Lx
        if scale:      # a*, b* scaled by the ratio (the room renders the chroma its own way)
            lab[..., 1] *= float(ct[1]) / float(cf[1]); lab[..., 2] *= float(ct[2]) / float(cf[2])
            factors = np.array([kL, float(ct[1]) / float(cf[1]), float(ct[2]) / float(cf[2])])
        else:
            lab[..., 1] += float(ct[1] - cf[1]); lab[..., 2] += float(ct[2] - cf[2])
            factors = np.array([kL, float(ct[1] - cf[1]), float(ct[2] - cf[2])])
        new = np.clip(cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_Lab2RGB).astype(np.float64), 0, 1)
        clipped = 0
    else:
        factors = lab_lin(ct) / np.maximum(lab_lin(cf), 1e-4)
        new = srgb(np.clip(lin(rgb) * factors, 0, 1))
        clipped = int(((lin(rgb) * factors > 1).any(2) & (L[..., 3] > 0)).sum())
    if keep_grain:      # the fine detail's L* amplitude kept (the grain ratio of the pasted test stays the default's)
        l0 = cv2.cvtColor(rgb0.astype(np.float32), cv2.COLOR_RGB2Lab)[..., 0] - cv2.cvtColor(rgb.astype(np.float32), cv2.COLOR_RGB2Lab)[..., 0]
        ln = cv2.cvtColor(np.clip(new, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab)
        ln[..., 0] = np.clip(ln[..., 0] + l0, 0, 100)
        new = np.clip(cv2.cvtColor(ln, cv2.COLOR_Lab2RGB).astype(np.float64), 0, 1)
    if weight is not None:
        new = new * weight[..., None] + rgb0 * (1 - weight[..., None])
    Ln = L.copy()
    Ln[..., :3] = np.where(L[..., 3:4] > 0, np.clip(np.rint(new * 255), 0, 255), 0).astype(np.uint8)
    return Ln, factors, clipped


def method_text(mode, src, scale=False):
    return METHOD_LAB.format(src=src, ab='scaled by their ratio' if scale else 'shifted by their difference') if mode == 'lab' else METHOD_LIN.format(src=src)


def _record(r, disp, d2, rows_L, rows_S, method, cf, ct, factors, clipped):
    a = np.zeros(disp.shape[:2], bool); reg = np.zeros(disp.shape[:2], bool)
    for L, S in zip(rows_L, rows_S):
        a |= cv2.erode((L[..., 3] == 255).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
        reg |= (L[..., 3] > 0) | (S < 255).any(2)
    labd = cv2.cvtColor(disp.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)[a]; labn = cv2.cvtColor(d2.astype(np.float32) / 255, cv2.COLOR_RGB2Lab)[a]
    dif = (d2 != disp).any(2)
    return dict(method=method, sku_from_lab=[round(float(v), 1) for v in cf], sku_to_lab=[round(float(v), 1) for v in ct],
                ratio_linear=[round(float(v), 4) for v in factors], clipped_px=clipped,
                display_lab_default=[round(float(v), 1) for v in np.median(labd, 0)] if a.any() else None,
                display_lab_new=[round(float(v), 1) for v in np.median(labn, 0)] if a.any() else None,
                rnd2=dict(disp_changed_px=int(dif.sum()), outside_region_px=int((dif & ~reg).sum())))


def main_photos(argv):
    import edit as ED
    room, slot, name, sf, bf, st, bt = argv[1], argv[2], argv[3], argv[4], json.loads(argv[5]), argv[6], json.loads(argv[7])

    def sku(p, b):
        s = np.asarray(Image.open(p).convert('RGB')).astype(np.float32) / 255
        h, w = s.shape[:2]; sb = s[int(b[1] * h):int(b[3] * h), int(b[0] * w):int(b[2] * w)]
        return main_colour(cv2.cvtColor(sb, cv2.COLOR_RGB2Lab))
    cf, ct = sku(sf, bf), sku(st, bt)
    mode = argv[8] if len(argv) > 8 else 'linear'
    scale = len(argv) > 9 and argv[9] == 'scale'
    r, pre, disp = ED.room_cache(room)
    i = r.idx(slot)[0]; L, S = r.layers[i]
    Ln, factors, clipped = recolour_rgba(L, mode, cf, ct, scale)
    od = f'{ED.WR}/rooms/{room}/opt'
    os.makedirs(od, exist_ok=True)
    Image.fromarray(Ln, 'RGBA').save(f'{od}/{name}-layer.png'); Image.fromarray(S).save(f'{od}/{name}-shadow.png')
    p2, d2 = r.compose(swap={i: (Ln, S)})
    rec = _record(r, disp, d2, [L], [S], method_text(mode, "SKU photographs'", scale), cf, ct, factors, clipped)
    json.dump(rec, open(f'{od}/{name}.json', 'w'), indent=1)
    os.makedirs(f'{ED.WR}/rooms/{room}/frames', exist_ok=True); np.savez_compressed(f'{ED.WR}/rooms/{room}/frames/{name}-canvas.npz', d=d2)
    print(json.dumps(rec))


def rows_of(r, slot, product=None):
    """the slot's rows to recolour: its default rows, or (product) the rows of that product among the frame's rows and other rows"""
    if not product:
        return [(i, r.rows[i], r.layers[i]) for i in r.idx(slot)], None
    own = [i for i in r.idx(slot) if r.rows[i].get('product') == product]
    if own:
        return [(i, r.rows[i], r.layers[i]) for i in own], None
    rd = lambda p, m: np.asarray(Image.open(r.path(p)).convert(m))
    ex = [x for x in r.extra_rows if x['slot'] == slot and x.get('product') == product]
    out = []
    for x in ex:
        L = rd(x['layer'], 'RGBA')
        S = rd(x['shadow'], 'RGB') if x.get('shadow') else np.full(L.shape[:2] + (3,), 255, np.uint8)
        out.append((None, x, (L, S)))
    return out, r.idx(slot)


def main_hex(argv):
    import edit as ED
    args = [a for a in argv[2:]]
    opt = {}
    for k in ('--product', '--out'):
        if k in args:
            j = args.index(k); opt[k] = args[j + 1]; del args[j:j + 2]
    room, slot, name, fh, th = args[:5]
    mode = args[5] if len(args) > 5 else 'linear'
    cf, ct = hex_lab(fh), hex_lab(th)
    r, pre, disp = ED.room_cache(room)
    rows, replace = rows_of(r, slot, opt.get('--product'))
    if not rows:
        raise SystemExit(f'no {slot} row' + (f' of {opt["--product"]}' if opt.get('--product') else '') + f' in {room}')
    od = opt.get('--out') or f'{ED.WR}/rooms/{room}/opt'
    os.makedirs(od, exist_ok=True)
    swap, drop, newL, oldL, Ss, files = {}, set(), [], [], [], []
    for k, (i, row, (L, S)) in enumerate(rows):
        Ln, factors, clipped = recolour_rgba(L, mode, cf, ct)
        sfx = '' if len(rows) == 1 else f'-{k + 1}'
        Image.fromarray(Ln, 'RGBA').save(f'{od}/{name}-layer{sfx}.png'); Image.fromarray(S).save(f'{od}/{name}-shadow{sfx}.png')
        files.append(dict(layer=f'{name}-layer{sfx}.png', shadow=f'{name}-shadow{sfx}.png', from_row=dict(layer=row['layer'], shadow=row.get('shadow'))))
        newL.append(Ln); oldL.append(L); Ss.append(S)
        if i is not None:
            swap[i] = (Ln, S)
    if replace is not None:       # an option row of another product: it takes the default rows' place (z of the first default row)
        i0 = replace[0]; swap[i0] = (newL[0], Ss[0]); drop = set(replace[1:])
        if len(newL) > 1:
            raise SystemExit('an option of several rows that is not the default: not supported')
    p2, d2 = r.compose(swap=swap, drop=drop)
    rec = _record(r, disp, d2, newL + [r.layers[i][0] for i in (replace or [])], Ss + [r.layers[i][1] for i in (replace or [])],
                  method_text(mode, "card option colours' (the SKU values' hex, no photograph)"), cf, ct, factors, clipped)
    rec.update(room=room, slot=slot, from_hex=fh, to_hex=th, mode=mode, product_row=opt.get('--product'), files=files)
    json.dump(rec, open(f'{od}/{name}.json', 'w'), indent=1)
    print(json.dumps({k: v for k, v in rec.items() if k != 'files'}))


if __name__ == '__main__':
    if sys.argv[1:2] in (['-h'], ['--help']):
        print(__doc__ or 'no usage text'); raise SystemExit(0)
    (main_hex if sys.argv[1:2] == ['--hex'] else main_photos)(sys.argv)
