"""band_recolour.py <spec.json> [--out <run.json>]: FB89 (render-agent 2026-12-14). A glaze band ONLY recoloured in code (0 tokens, no var2):
the cream rim band of the D2N mugs turned charcoal, the body, handle, foot ring, the iron line at the lip, every other product, the
shadow and the light untouched. Written to the scratch ($WR/band/); the repo is read only (publish copies what passed).

The band mask is the existing band's: per mug, the rows between the bottom of the iron line (the dark dip under the lip) and the band's
lower edge (the lip + 1.0-1.2 cm at the frame's px/cm, from the mug's height on the card), across the mug's silhouette at those rows.
The rows' fractional cover at both ends is kept (no widening, no straightening).
Colour: per pixel, its own luminance (linear) x k, with the TARGET'S chromaticity as the room renders it: the measured SKU band is a
near-neutral charcoal (C* about 2), so its chromaticity in the room is the room's own reading of a neutral dark, measured on a neutral
dark product of the same frame (spec `neutral_ref`: D2N, the black frame of the framed art, the dark the band is meant to echo). A von
Kries ratio from the sandy body (`sku_body_lab`) is kept as the fallback; on D2N it turns the band blue (the room renders the body
paler and less chromatic than its photograph), so it is not used there. The glaze's shading and its soft highlight stay, as luminance
only. k sets the band's median L* (spec `band_L`), within the range the two exposure references give; a soft toe keeps L* >= `L_floor`.

The mug's share of each pixel is read on the display, not from the layer's alpha (on D2N the default layer holds the wall between the
mugs at alpha 255, and part of the middle mug and the whole right mug are baked in the base, outside the layer). Every band pixel takes
the intended display value: the change added in proportion to the mug's share of the pixel, the rest the wall's own colour beside it
(no outline, no halo). The option layer holds those pixels at alpha 255 with that value (display = layer RGB there, the light x (1 -
alpha) is 0), so the display outside the band is unchanged pixel for pixel; every other pixel of the layer is the default's.

Gates: RND2 (the site's compose, 0 outside the option's region), spill (0 changed display pixels outside the band mask), no dark outline
(an edge pixel of the band not darker than min(the band's own interior beside it, the background beside it) - 2 L*), iron line and body
unchanged, dE00 of the band (exposure-matched) to the measured SKU colour, pix x1/x3."""
import json, os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import room  # noqa: E402
import recolour_batch as RB  # noqa: E402
from recolour_layer import lin, srgb, lab_lin  # noqa: E402
from hd_paths import WR  # noqa: E402
from common import de00  # noqa: E402

LUM = np.array([0.2126, 0.7152, 0.0722])
lab_of = lambda rgb01: cv2.cvtColor(np.clip(rgb01, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab).astype(np.float64)


def chroma_target(to_lab, room_body_lab, sku_body_lab):
    """the target's linear chromaticity in the room: the measured SKU colour x the room's light per channel (room body / SKU body)"""
    T = lab_lin(room_body_lab) / np.maximum(lab_lin(sku_body_lab), 1e-4)
    t = lab_lin(to_lab) * T
    return t / float(t @ LUM), T


def L_to_Y(L):
    return float(lab_lin(np.array([L, 0.0, 0.0])) @ LUM)


def band_weights(shape, mugs):
    """vertical cover per mug (rows ys..ye, fractional at both ends) inside its x span -> (H, W) weight, per-mug label"""
    H, W = shape
    wv = np.zeros((H, W)); lab = np.zeros((H, W), np.int8)
    for k, m in enumerate(mugs):
        ys, ye = m['ys'], m['ye']
        for y in range(int(np.floor(ys)), int(np.ceil(ye)) + 1):
            cov = max(0.0, min(y + 0.5, ye) - max(y - 0.5, ys))
            if cov <= 0:
                continue
            wv[y, m['x0']:m['x1'] + 1] = cov
            lab[y, m['x0']:m['x1'] + 1] = k + 1
    return wv, lab


def row_cover(d_lin, wall_lin, y, x0, x1, thr=6.0):
    """the mug's share of each pixel of row y between x0..x1 (a generous span), read on the DISPLAY (the layer's alpha is not the
    silhouette: on D2N it holds the wall between the mugs at 255): the mug's pixels are those further than `thr` dE76 from the wall
    beside; every pixel between the first and the last is the mug (1: a highlight near the wall's colour is still glaze); the one
    pixel on each side of that run gets its share by the projection on the line wall -> the mug's interior next to it (linear light)."""
    seg = d_lin[y, x0:x1 + 1]
    lab = lab_of(srgb(seg)[None])[0]
    lw = lab_of(srgb(np.asarray(wall_lin, float))[None, None])[0, 0]
    far = np.nonzero(np.linalg.norm(lab - lw, axis=1) > thr)[0]
    c = np.zeros(len(seg))
    if not len(far):
        return c
    i, j = far[0], far[-1]
    c[i:j + 1] = 1.0
    for e, inner in ((i, min(i + 2, j)), (j, max(j - 2, i))):
        v = seg[inner] - wall_lin
        t = float(np.clip(np.dot(seg[e] - wall_lin, v) / max(float(v @ v), 1e-9), 0, 1))
        c[e] = t
    for e, inner in ((i - 1, i + 1), (j + 1, j - 1)):
        if 0 <= e < len(seg):
            v = seg[inner] - wall_lin
            t = float(np.clip(np.dot(seg[e] - wall_lin, v) / max(float(v @ v), 1e-9), 0, 1))
            c[e] = t if t > 0.08 else 0.0
    return c


def run(spec):
    r = room.Room(spec['cfg']).load()
    pre0, disp0 = r.compose()
    idx = r.idx(spec['slot'])
    assert len(idx) == 1, idx
    i0 = idx[0]
    L0, S0 = r.layers[i0]
    _, disp_drop = r.compose(drop={i0})
    H, W = disp0.shape[:2]
    a0 = L0[..., 3].astype(np.float64) / 255
    d_lin = lin(disp0.astype(np.float64) / 255)
    dd_lin = lin(disp_drop.astype(np.float64) / 255)
    l_lin = lin(L0[..., :3].astype(np.float64) / 255)

    chrom, T = chroma_target(np.array(spec['to_lab']), np.array(spec['room_body_lab']), np.array(spec['sku_body_lab']))
    if spec.get('neutral_ref'):          # the room's own reading of a neutral dark (a layer of the frame, its opaque pixels under L* max_L)
        nr = spec['neutral_ref']
        Lr = np.asarray(Image.open(r.path(nr['layer'])).convert('RGBA'))
        sel = (Lr[..., 3] == 255) & (lab_of(disp0.astype(np.float64) / 255)[..., 0] < nr['max_L'])
        cc = d_lin[sel]; cc = cc / np.maximum(cc @ LUM, 1e-6)[:, None]
        chrom = np.median(cc, 0); chrom = chrom / float(chrom @ LUM)
    wv, lbl = band_weights((H, W), spec['mugs'])

    # the mug's cover per pixel at the band rows, on the display (the wall beside each mug as its reference)
    cover = np.zeros((H, W)); wall_of = np.zeros((H, W, 3))
    for k, m in enumerate(spec['mugs']):
        wl = lin(np.array(m['wall_rgb'], float) / 255)
        for y in np.unique(np.nonzero(lbl == k + 1)[0]):
            cover[y, m['x0']:m['x1'] + 1] = row_cover(d_lin, wl, y, m['x0'], m['x1'], spec.get('cover_thr', 6.0))
            wall_of[y, m['x0']:m['x1'] + 1] = wl

    # the per-pixel charcoal: own luminance x k with the target chromaticity; k from the band's median
    in_band = (wv > 0.99) & (cover > 0.99)
    Ymed = float(np.median((d_lin[in_band] @ LUM)))
    k = L_to_Y(spec['band_L']) / Ymed
    Yfloor = L_to_Y(spec.get('L_floor', 12.0))

    def f(rgb_lin):
        Y = rgb_lin @ LUM
        Yn = Y * k
        Yn = Yn + Yfloor * np.exp(-Yn / max(Yfloor, 1e-6))   # a soft toe: never under the floor (no pure black)
        return np.clip(Yn[..., None] * chrom, 0, 1)

    # the intended display: the change added in the mug's share of the pixel (the wall's share keeps the wall: no outline, no halo)
    c = np.clip(cover, 1e-3, 1)[..., None]
    mug_lin = np.clip((d_lin - (1 - c) * wall_of) / c, 0, 1)
    tgt = d_lin + (wv * cover)[..., None] * (f(mug_lin) - mug_lin)
    ch = (wv * cover) > 0.004
    # every changed pixel at alpha 255 with the intended display value (display = layer RGB there, exactly; the light x (1 - alpha) = 0)
    Ln = L0.copy()
    Ln[..., :3] = np.where(ch[..., None], np.clip(np.rint(srgb(tgt) * 255), 0, 255).astype(np.uint8), L0[..., :3])
    Ln[..., 3] = np.where(ch, 255, L0[..., 3]).astype(np.uint8)
    base_c = cover * (1 - a0)

    pre1, disp1 = r.compose(swap={i0: (Ln, S0)})
    return dict(r=r, L0=L0, S0=S0, Ln=Ln, disp0=disp0, disp1=disp1, pre0=pre0, pre1=pre1, wv=wv, lbl=lbl, cover=cover, base_c=base_c,
                k=k, chrom=chrom, T=T, Ymed=Ymed, i0=i0, f=f)
