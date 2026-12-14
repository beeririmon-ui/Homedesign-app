"""band_recolour.py <spec.json> <out_dir>: FB89 (render-agent 2026-12-14). A glaze band ONLY recoloured in code (0 tokens, no var2):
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
from common import de00, main_colour  # noqa: E402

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


def gates(spec, res, out_dir):
    """the gates on a run -> dict; writes <out_dir>/layer.png, the crops (x1, x2, x6) and run.json"""
    import colorsys
    r, Ln, L0 = res['r'], res['Ln'], res['L0']; disp0, disp1 = res['disp0'], res['disp1']; wv, cover = res['wv'], res['cover']
    g = {}
    a_new, a_old = Ln[..., 3] > 0, L0[..., 3] > 0
    chg = (disp1 != disp0).any(2); chgp = (res['pre1'] != res['pre0']).any(2)
    reg = a_new | a_old | (res['S0'] < 255).any(2)
    g['rnd2'] = dict(ok=bool(not (chg & ~reg).any() and not (chgp & ~reg).any()), display_outside_px=int((chg & ~reg).sum()),
                     pre_outside_px=int((chgp & ~reg).sum()), display_changed_px=int(chg.sum()))
    band = (wv > 0) & (cover > 0)
    g['spill'] = dict(ok=bool(not (chg & ~band).any()), changed_outside_band_px=int((chg & ~band).sum()), band_px=int(band.sum()),
                      band_full_px=int(((wv > .99) & (cover > .99)).sum()))
    l1 = lab_of(disp1.astype(np.float64) / 255); l0 = lab_of(disp0.astype(np.float64) / 255)
    edge = band & (cover < 0.99) & (cover > 0.01)
    bad, worst = [], 99.0
    for y, x in zip(*np.nonzero(edge)):
        rin = [xx for xx in range(x - 3, x + 4) if 0 <= xx < disp0.shape[1] and wv[y, xx] > 0 and cover[y, xx] > 0.99]
        rbg = [xx for xx in range(x - 3, x + 4) if 0 <= xx < disp0.shape[1] and cover[y, xx] == 0]
        if not rin or not rbg:
            continue
        lim = min(min(l1[y, xx, 0] for xx in rin), min(l0[y, xx, 0] for xx in rbg)) - 2
        worst = min(worst, float(l1[y, x, 0] - lim))
        if l1[y, x, 0] < lim:
            bad.append([int(x), int(y), round(float(l1[y, x, 0]), 1), round(float(lim), 1)])
    g['outline'] = dict(ok=not bad, rule='an edge pixel of the band (the mug\'s share 0.01-0.99) not darker than min(the band\'s interior beside it, '
                        'the background beside it) - 2 L* (qa-fb82-r2 1, for a band darker than its background)',
                        edge_px=int(edge.sum()), darker_px=len(bad), margin_min=round(worst, 2), examples=bad[:5])
    full = (wv > .99) & (cover > .99)
    bl, bl0 = main_colour(l1[full]), main_colour(l0[full])
    Ls = l1[full][:, 0]; C = np.hypot(l1[full][:, 1], l1[full][:, 2])
    pred = np.array([float(np.median(Ls)), *lab_of(srgb(res['chrom'] * L_to_Y(float(np.median(Ls))))[None, None])[0, 0][1:]])
    rgbm = np.median(disp1[full].astype(float), 0) / 255
    hh, ll, ss = colorsys.rgb_to_hls(*rgbm)
    col = dict(band_lab=[round(float(v), 1) for v in bl], band_C=round(float(np.hypot(bl[1], bl[2])), 2),
               L_p05_p50_p95=[round(float(v), 1) for v in np.percentile(Ls, [5, 50, 95])], L_min=round(float(Ls.min()), 1),
               C_p95=round(float(np.percentile(C, 95)), 2), hsl_median=[round(hh * 360), round(ss * 100, 1), round(ll * 100, 1)],
               default_band_lab=[round(float(v), 1) for v in bl0], predicted_room_lab=[round(float(v), 1) for v in pred],
               de00_room=round(float(de00(bl, pred)), 2),
               de00_exp_to_measured=RB.exp_matched(np.array(bl), np.array(spec['to_lab'])),
               default_de00_exp_to_its_measured=RB.exp_matched(np.array(bl0), np.array(spec['from_lab'])), per_mug={})
    for k, m in enumerate(spec['mugs']):
        sel = full & (res['lbl'] == k + 1)
        mm = main_colour(l1[sel])
        col['per_mug'][m['name']] = dict(lab=[round(float(v), 1) for v in mm], px=int(sel.sum()), de00_exp=RB.exp_matched(np.array(mm), np.array(spec['to_lab'])))
    col['rule'] = ('recolour_r2: dE00 to the target as the room renders it <= 5, and exposure-matched to the measured SKU colour no more than 5 '
                   'above the default\'s to its own; brief FB89: L* >= 12, HSL S <= 8')
    col['ok'] = bool(col['de00_room'] <= 5 and col['de00_exp_to_measured'] <= col['default_de00_exp_to_its_measured'] + 5
                     and col['L_min'] >= 12 and ss * 100 <= 8)
    g['colour'] = col
    g['shadow'] = dict(ok=True, note="the default's shadow, unchanged (D2N: no shadow row, the shadow is baked in the base)")
    g['alpha'] = dict(changed_px=int((Ln[..., 3] != L0[..., 3]).sum()), added_px=int(((Ln[..., 3] > 0) & (L0[..., 3] == 0)).sum()),
                      raised_px=int(((Ln[..., 3] > L0[..., 3]) & (L0[..., 3] > 0)).sum()),
                      note='only band pixels: 255 where the mug is baked in the base or the default alpha was partial; every other pixel the default\'s')
    os.makedirs(out_dir, exist_ok=True)
    Image.fromarray(Ln, 'RGBA').save(f'{out_dir}/layer.png')
    below = RB.below_of(r, res['i0'])
    p_def = RB.pasted(r, res['i0'], L0, res['S0'], below); p_opt = RB.pasted(r, res['i0'], Ln, res['S0'], below)
    g['pasted'] = dict(ok=bool((p_opt.get('score', 0) or 0) <= (p_def.get('score', 0) or 0) + 0.05), score=p_opt.get('score'),
                       default_score=p_def.get('score'), fails=p_opt.get('fails'), default_fails=p_def.get('fails'))
    ys, xs = np.nonzero(Ln[..., 3] > 0)
    x0, y0, x1, y1 = xs.min() - 8, ys.min() - 8, xs.max() + 9, ys.max() + 9
    Image.fromarray(cv2.resize(Ln[y0:y1, x0:x1], ((x1 - x0) * 3, (y1 - y0) * 3), interpolation=cv2.INTER_CUBIC), 'RGBA').save(f'{out_dir}/x3.png')
    p1, p3 = RB.pixcheck(f'{out_dir}/layer.png', spec['card']), RB.pixcheck(f'{out_dir}/x3.png', spec['card'])
    g['pix'] = dict(ok=RB.verdict_of(p1) == 'no copy' and RB.verdict_of(p3) == 'no copy', x1=RB.verdict_of(p1), x3=RB.verdict_of(p3),
                    photos=p1.get('photos'), x1_max_inliers=p1.get('max_inliers'), x3_max_inliers=p3.get('max_inliers'))
    os.remove(f'{out_dir}/x3.png')
    bx = spec['crop_box']
    for nm, im in (('default', disp0), ('option', disp1)):
        cr = im[bx[1]:bx[3], bx[0]:bx[2]]
        Image.fromarray(cr).save(f'{out_dir}/crop-{nm}-x1.png')
        Image.fromarray(cv2.resize(cr, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)).save(f'{out_dir}/crop-{nm}-x2.png')
        Image.fromarray(cv2.resize(cr, None, fx=6, fy=6, interpolation=cv2.INTER_NEAREST)).save(f'{out_dir}/crop-{nm}-x6.png')
    rec = dict(spec=spec, k=round(float(res['k']), 5), chroma=[round(float(v), 4) for v in res['chrom']], gates=g,
               bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
               alpha_px=int((Ln[..., 3] > 0).sum()), alpha_255_px=int((Ln[..., 3] == 255).sum()))
    json.dump(rec, open(f'{out_dir}/run.json', 'w'), indent=1, default=float)
    return rec


def prepare(spec):
    """fill the spec's measured room values: each mug's wall colour (the median of its `wall_boxes` on the display) and the default body"""
    r = room.Room(spec['cfg']).load()
    _, d0 = r.compose()
    for m in spec['mugs']:
        m['wall_rgb'] = [float(v) for v in np.mean([np.median(d0[b[1]:b[3], b[0]:b[2]].reshape(-1, 3), 0) for b in m['wall_boxes']], 0)]
    b = spec['body_box']
    spec['room_body_lab'] = [round(float(v), 2) for v in main_colour(lab_of(d0[b[1]:b[3], b[0]:b[2]].astype(np.float64) / 255).reshape(-1, 3))]
    return spec


if __name__ == '__main__':
    if sys.argv[1:2] in (['-h'], ['--help'], []):
        print(__doc__); raise SystemExit(0)
    sp = prepare(json.load(open(sys.argv[1])))
    rec = gates(sp, run(sp), sys.argv[2])
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk not in ('examples', 'fails', 'default_fails', 'rule')} for k, v in rec['gates'].items()}, default=float))
