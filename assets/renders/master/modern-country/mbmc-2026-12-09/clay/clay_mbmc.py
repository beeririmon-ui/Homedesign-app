"""clay_mbmc.py: the clay of MB0-MC and MB1-MC (brief scene-modern-country-bedroom-2026-12-09 ch. 1, 4, 6.1, 7 step 0), 0 tokens.
Two centres of projection (brief line 11: no homography between the frames): MB0 (-0.70, 21.05, 1.05) yaw 0, v0 0.46;
MB1 (1.60, 21.20, 1.05) yaw 33.7, v0 0.418; 24 mm, 16:9, u0 0.50, tilt 0 (yaw_deg_left, 0 = facing -Y with +X on the right, as M0-MC).
Painter's order by layer, then by 3D distance; the window wall is drawn with a hole so the reveal and glass are occluded correctly.
Writes under ../clay/: guide-plate-F.png (room + fixed furniture, no product), guide-hero-F.png (+ every product box at card size),
ids-F.png/json, clay-mbmc.json (cameras, 3D boxes, bbox px/uv per frame, frame targets, step-0 margins).
usage: python3 -I clay_mbmc.py"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); OUT = os.path.join(ROOT, 'clay'); os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.join(ROOT, 'sheets'), exist_ok=True)
W, H = 2720, 1530
FX, FY, U0, NEAR = 24 / 36, 24 / 20.25, 0.50, 0.05
CAMS = dict(MB0=dict(pos=(-0.70, 21.05, 1.05), yaw=0.0, v0=0.46), MB1=dict(pos=(1.60, 21.20, 1.05), yaw=33.7, v0=0.418))
CAM = {}
SHELF = {'top': 1.78}


def setcam(fr):
    c = CAMS[fr]; th = math.radians(-90 - c['yaw'])
    CAM.update(C=np.array(c['pos']), V0=c['v0'], f=np.array([math.cos(th), math.sin(th)]), r=np.array([-math.sin(th), math.cos(th)]))


def depth(p): return (p[0] - CAM['C'][0]) * CAM['f'][0] + (p[1] - CAM['C'][1]) * CAM['f'][1]


def proj(p):
    d = depth(p); xr = (p[0] - CAM['C'][0]) * CAM['r'][0] + (p[1] - CAM['C'][1]) * CAM['r'][1]
    return (U0 + FX * xr / d) * W, (CAM['V0'] - FY * (p[2] - CAM['C'][2]) / d) * H


def clip(poly):
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]; da, db = depth(a) - NEAR, depth(b) - NEAR
        if da >= 0: out.append(a)
        if (da >= 0) != (db >= 0):
            t = da / (da - db); out.append(tuple(a[k] + t * (b[k] - a[k]) for k in range(3)))
    return out


LIGHT = np.array([-0.85, -0.20, 0.45]); LIGHT /= np.linalg.norm(LIGHT)   # soft sky from the window in the X -2.30 wall
F = []; ELEM = {}; CUR = {}


def hexc(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


MILK, SAGE, HONEY, CREAM, PAINT = hexc('#F3ECDF'), hexc('#B9BCA8'), hexc('#B8895A'), hexc('#EDE6D6'), hexc('#E9E1D2')
BRASS, GLASS, WALNUT, LINEN, WHITE, IVORY = hexc('#A68B57'), hexc('#AEB8BE'), hexc('#5C4330'), hexc('#CDBFA8'), hexc('#F4F1EA'), hexc('#F2EBDD')
RAIL = tuple(int(v * .86) for v in SAGE)


def face(poly, rgb, shade=True):
    p = clip([tuple(map(float, q)) for q in poly])
    if len(p) < 3: return
    a, b, c = (np.array(p[i]) for i in range(3)); n = np.cross(b - a, c - a); nn = np.linalg.norm(n); k = 1.0
    if shade and nn > 0:
        n = n / nn
        if np.dot(n, CAM['C'] - a) < 0: n = -n
        k = 0.74 + 0.26 * max(0.0, float(np.dot(n, LIGHT)))
    fd = float(np.linalg.norm(np.mean(p, axis=0) - CAM['C']))
    F.append((CUR['layer'], CUR['d'], fd, tuple(int(min(255, v * k)) for v in rgb), p, CUR['eid']))


def begin(eid, kind, b3, layer, product=False):
    ELEM.setdefault(eid, dict(kind=kind, box3d=[round(v, 3) for v in b3], product=product))
    CUR.update(eid=eid, layer=layer, d=float(np.linalg.norm(np.array([(b3[0] + b3[1]) / 2, (b3[2] + b3[3]) / 2, (b3[4] + b3[5]) / 2]) - CAM['C'])))


def box(x0, x1, y0, y1, z0, z1, rgb):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    for f in [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (3, 2, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)]: face([v[i] for i in f], rgb)


def cyl(cx, cy, r0, r1, z0, z1, rgb, n=24):
    a = [2 * math.pi * i / n for i in range(n)]
    lo = [(cx + r0 * math.cos(t), cy + r0 * math.sin(t), z0) for t in a]; hi = [(cx + r1 * math.cos(t), cy + r1 * math.sin(t), z1) for t in a]
    for i in range(n): j = (i + 1) % n; face([lo[i], lo[j], hi[j], hi[i]], rgb)
    face(hi, rgb); face(lo, rgb)


def E(eid, kind, b3, layer, rgb, product=False, shape='box', **kw):
    begin(eid, kind, b3, layer, product); x0, x1, y0, y1, z0, z1 = b3
    if shape == 'box': box(x0, x1, y0, y1, z0, z1, rgb)
    else: cyl((x0 + x1) / 2, (y0 + y1) / 2, kw.get('r0', (x1 - x0) / 2), kw.get('r1', (x1 - x0) / 2), z0, z1, rgb)


def C_(eid, kind, cx, cy, r, z0, z1, layer, rgb, product=False, r0=None, r1=None):
    E(eid, kind, (cx - r, cx + r, cy - r, cy + r, z0, z1), layer, rgb, product, shape='cyl', r0=r if r0 is None else r0, r1=r if r1 is None else r1)


def flat(eid, kind, poly, layer, rgb, product=False, shade=False):
    a = np.array(poly); begin(eid, kind, (a[:, 0].min(), a[:, 0].max(), a[:, 1].min(), a[:, 1].max(), a[:, 2].min(), a[:, 2].max()), layer, product)
    face(poly, rgb, shade=shade)


def wy(eid, kind, x0, x1, y, z0, z1, rgb, layer=0, product=False):   # a rectangle in a Y plane
    flat(eid, kind, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], layer, rgb, product)


def wx(eid, kind, x, y0, y1, z0, z1, rgb, layer=0, product=False):   # a rectangle in an X plane
    flat(eid, kind, [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], layer, rgb, product)


def build(products):
    F.clear(); S = SHELF['top']
    X0, X1, Y0, Y1 = -2.30, 3.10, 17.66, 21.66; WY0, WY1, WS, WH, WD = 18.10, 19.60, .75, 2.70, .35
    # L0 the shell: floor, rug, ceiling, the window behind its hole, the walls around it, panelling and rails
    flat('floor', 'shell', [(X0, Y0, 0), (X1, Y0, 0), (X1, Y1, 0), (X0, Y1, 0)], 0, HONEY)
    if products: flat('rug', 'placeholder', [(-2.20, 18.80, .004), (0.80, 18.80, .004), (0.80, 20.80, .004), (-2.20, 20.80, .004)], 0, hexc('#BAC2C5'), True)
    flat('ceiling', 'shell', [(X0, Y0, 3), (X1, Y0, 3), (X1, Y1, 3), (X0, Y1, 3)], 0, MILK)
    wx('window-glass', 'shell', X0 - WD, WY0, WY1, WS, WH, GLASS)
    for y0, y1 in ((WY0, WY0 + .05), (WY1 - .05, WY1), (18.825, 18.875), (18.4625, 18.4875), (19.2125, 19.2375)): wx('window-casement', 'shell', X0 - WD + .01, y0, y1, WS, WH, CREAM)
    for z0, z1 in ((WS, WS + .06), (WH - .05, WH), (1.3875, 1.4125), (2.0375, 2.0625)): wx('window-casement', 'shell', X0 - WD + .011, WY0, WY1, z0, z1, CREAM)
    wy('window-jamb', 'shell', X0 - WD, X0, WY0, WS, WH, MILK); wy('window-jamb', 'shell', X0 - WD, X0, WY1, WS, WH, MILK)
    flat('window-sill', 'shell', [(X0 + .03, WY0, WS), (X0 + .03, WY1, WS), (X0 - WD, WY1, WS), (X0 - WD, WY0, WS)], 0, HONEY, shade=True)
    flat('window-head', 'shell', [(X0, WY0, WH), (X0, WY1, WH), (X0 - WD, WY1, WH), (X0 - WD, WY0, WH)], 0, MILK)
    wx('wall-X0', 'shell', X0, Y0, WY0, 0, 3, MILK); wx('wall-X0', 'shell', X0, WY1, Y1, 0, 3, MILK)
    wx('wall-X0', 'shell', X0, WY0, WY1, 0, WS, MILK); wx('wall-X0', 'shell', X0, WY0, WY1, WH, 3, MILK)
    wy('wall-Y0', 'shell', X0, X1, Y0, 0, 3, MILK); wx('wall-X1', 'shell', X1, Y0, Y1, 0, 3, hexc('#EFE7DA')); wy('wall-Y1', 'shell', X0, X1, Y1, 0, 3, hexc('#EDE5D8'))
    e = .002
    wy('panelling', 'shell', X0, X1, Y0 + e, 0, 1.25, SAGE); wy('cap-rail', 'shell', X0, X1, Y0 + .004, 1.25, 1.29, RAIL)
    wx('panelling', 'shell', X0 + e, Y0, WY0, 0, 1.25, SAGE); wx('panelling', 'shell', X0 + e, WY1, Y1, 0, 1.25, SAGE); wx('panelling', 'shell', X0 + e, WY0, WY1, 0, WS, SAGE)
    wx('cap-rail', 'shell', X0 + .004, Y0, WY0, 1.25, 1.29, RAIL); wx('cap-rail', 'shell', X0 + .004, WY1, Y1, 1.25, 1.29, RAIL)
    wx('panelling', 'shell', X1 - e, Y0, Y1, 0, 1.25, SAGE); wy('panelling', 'shell', X0, X1, Y1 - e, 0, 1.25, SAGE)
    if products:   # wall-hung products right on the wall plane (frames, the leaning print is with the shelf)
        for k, (a0, a1) in (('framed-art-L', (-1.48, -0.75)), ('framed-art-R', (-0.65, 0.08))):
            wy(k, 'art', a0, a1, Y0 + .02, 1.45, 1.98, HONEY, 0, True); wy(k + '-mat', 'art', a0 + .015, a1 - .015, Y0 + .021, 1.465, 1.965, IVORY, 0, True)
            wy(k + '-print', 'art', a0 + .065, a1 - .065, Y0 + .022, 1.515, 1.915, hexc('#ECE4D4'), 0, True)
    # L1 the fixed furniture (painted bed, oak nightstands, Shaker bench, oak shelf), the rod and the beams, by distance
    E('rod', 'shell', (X0 + .0975, X0 + .1225, 17.90, 19.80, 2.8375, 2.8625), 1, BRASS)
    for y in (18.40, 19.90, 21.10): E('beams', 'shell', (X0, X1, y - .07, y + .07, 2.82, 3.0), 1, hexc('#B08251'))
    arch = [(-1.53 + 1.66 * i / 12, 17.70, 1.02 + .08 * math.sin(math.pi * i / 12)) for i in range(13)]
    flat('headboard', 'fixed', [(-1.53, 17.70, .30)] + arch + [(0.13, 17.70, .30)], 1, PAINT, shade=True)
    for x in (-1.565, 0.165):
        C_('bed-posts', 'fixed', x, 17.70, .035, 0, 1.15, 1, PAINT); C_('bed-posts', 'fixed', x, 17.70, .045, 1.15, 1.24, 1, PAINT)
    E('bed', 'fixed', (-1.60, 0.20, 17.72, 19.66, .15, .32), 1, PAINT)
    for x in (-1.56, 0.12):
        for y in (19.58,): E('bed', 'fixed', (x, x + .04, y, y + .04, 0, .15), 1, PAINT)
    E('mattress', 'fixed', (-1.58, 0.18, 17.74, 19.64, .32, .50), 1, WHITE)
    for k, (a0, a1) in (('nightstand-L', (-2.10, -1.65)), ('nightstand-R', (0.25, 0.70))):
        E(k, 'fixed', (a0, a1, 17.66, 18.06, .18, .55), 1, HONEY)
        for x in (a0 + .01, a1 - .045):
            for y in (17.67, 18.015): E(k, 'fixed', (x, x + .035, y, y + .035, 0, .18), 1, HONEY)
        wy(k + '-drawer', 'fixed', a0 + .03, a1 - .03, 18.0615, .30, .50, hexc('#AD7F52'), 1); C_(k + '-knob', 'fixed', (a0 + a1) / 2, 18.075, .0125, .39, .415, 1, BRASS)
    E('bench', 'fixed', (-1.35, -0.05, 19.76, 20.16, .41, .45), 1, HONEY)
    for x in (-1.31, -0.13):
        for y in (19.78, 20.10): E('bench', 'fixed', (x, x + .04, y, y + .04, 0, .41), 1, HONEY)
    E('shelf', 'fixed', (0.85, 1.65, 17.66, 17.84, S - .03, S), 1, HONEY)
    for x in (0.95, 1.53):
        E('shelf-brackets', 'fixed', (x, x + .02, 17.66, 17.675, S - .20, S - .03), 1, BRASS); E('shelf-brackets', 'fixed', (x, x + .02, 17.66, 17.82, S - .035, S - .03), 1, BRASS)
    if products:   # L2 every product at its card size (brief ch. 4)
        P = lambda *a, **k: E(*a, product=True, **k)
        PC = lambda *a, **k: C_(*a, product=True, **k)
        for k, x in (('sconce-L', -1.875), ('sconce-R', 0.475)):
            P(k, 'lamp', (x - .05, x + .05, 17.66, 17.675, 1.40, 1.50), 2, BRASS); P(k, 'lamp', (x - .006, x + .006, 17.675, 17.69, 1.45, 1.59), 2, BRASS)
            P(k, 'lamp', (x - .006, x + .006, 17.675, 17.815, 1.575, 1.59), 2, BRASS); P(k, 'lamp', (x - .006, x + .006, 17.80, 17.815, 1.45, 1.59), 2, BRASS)
            PC(k + '-shade', 'lamp', x, 17.81, .075, 1.30, 1.45, 2, hexc('#F2ECE0'), r0=.075, r1=.035)
        P('bedding', 'textile', (-1.63, 0.23, 18.30, 19.70, .31, .56), 2, LINEN)
        for k, (a0, a1) in (('pillowcases-1', (-1.47, -0.73)), ('pillowcases-2', (-0.67, 0.07))): P(k, 'textile', (a0, a1, 17.72, 17.90, .50, .94), 2, hexc('#D8CDB8'))
        for k, (a0, a1) in (('cushions-1', (-1.16, -0.71)), ('cushions-2', (-0.69, -0.24))): P(k, 'textile', (a0, a1, 17.92, 18.06, .58, 1.00), 2, hexc('#E6DFCC'))
        P('throw', 'textile', (-1.70, 0.30, 19.15, 19.65, .46, .585), 2, hexc('#B0A283'))
        for k, (y0, y1) in (('curtains-1', (17.90, 18.10)), ('curtains-2', (19.60, 19.80))): P(k, 'textile', (X0, X0 + .12, y0, y1, .10, 2.80), 2, hexc('#E2D6C2'))
        PC('sill-vase', 'vase', -2.45, 18.30, .0425, WS, WS + .247, 2, CREAM); P('sill-vase-fill', 'filler', (-2.454, -2.446, 18.296, 18.304, WS + .247, 1.15), 2, hexc('#F4F1E8'))
        PC('nightstand-tray', 'tray', -1.88, 17.86, .115, .55, .57, 2, hexc('#C4A272'))
        PC('nightstand-vase', 'vase', -1.95, 17.80, .06, .57, .83, 2, hexc('#ECE7DC'), r0=.045, r1=.05)
        PC('trinket-dish', 'dish', -1.80, 17.93, .045, .57, .59, 2, hexc('#EDE4D2'))
        for x, y in ((0.40, 17.88), (0.55, 17.80)):
            PC('candle-holders', 'holder', x, y, .05, .55, .565, 2, hexc('#CFC1A6')); PC('candle-holders', 'holder', x, y, .025, .565, .60, 2, hexc('#CFC1A6'))
            PC('candle-holders-fill', 'filler', x, y, .011, .60, .80, 2, hexc('#F3ECDC'))
        PC('floor-lamp', 'lamp', 0.95, 18.25, .125, 0, .02, 2, BRASS); PC('floor-lamp', 'lamp', 0.95, 18.25, .0125, .02, 1.33, 2, WALNUT)
        PC('floor-lamp', 'lamp', 0.95, 18.25, .02, 1.33, 1.36, 2, BRASS); PC('floor-lamp-shade', 'lamp', 0.95, 18.25, .185, 1.33, 1.58, 2, hexc('#F6F1E6'), r0=.185, r1=.07)
        PC('shelf-vase-left', 'vase', 0.97, 17.76, .10, S, S + .35, 2, hexc('#F0EBE2'), r0=.075, r1=.10)
        flat('framed-art-2', 'art', [(1.085, 17.72, S), (1.395, 17.72, S), (1.395, 17.672, S + .41), (1.085, 17.672, S + .41)], 2, HONEY, True)
        flat('framed-art-2-print', 'art', [(1.14, 17.7155, S + .055), (1.34, 17.7155, S + .055), (1.34, 17.6775, S + .355), (1.14, 17.6775, S + .355)], 2, hexc('#ECE4D4'), True)
        PC('shelf-vase-right', 'jug', 1.435, 17.77, .0775, S, S + .24, 2, hexc('#D8CDB8')); PC('shelf-vase-right-jar', 'jar', 1.575, 17.76, .0725, S, S + .15, 2, hexc('#D8CDB8'))
        P('bench-throw', 'textile', (-1.30, -0.75, 19.78, 20.14, .45, .50), 2, hexc('#CDBFA6')); P('bench-throw', 'textile', (-1.30, -0.75, 20.14, 20.165, .27, .50), 2, hexc('#CDBFA6'))
        PC('bench-basket', 'basket', 0.17, 19.96, .175, 0, .39, 2, hexc('#B89A6A'))
        PC('basket', 'basket', 0.95, 20.10, .12, .005, .175, 2, hexc('#B98A55')); PC('basket-fill', 'filler', 0.95, 20.10, .10, .175, .35, 2, hexc('#7C8B5C'), r0=.06, r1=.11)
    # L3 the shelf again, over the bases of what stands on it (seen from below)
    E('shelf', 'fixed', (0.85, 1.65, 17.66, 17.84, S - .03, S), 3, HONEY)


def render(products, path, idpath=None):
    build(products)
    im = Image.new('RGB', (W, H), (128, 128, 128)); dr = ImageDraw.Draw(im); idim = Image.new('L', (W, H), 0); di = ImageDraw.Draw(idim); ids = {}
    for lay, ed, fd, rgb, p, eid in sorted(F, key=lambda t: (t[0], -t[1], -t[2]) if t[0] else (0, 0, 0)):
        q = [proj(v) for v in p]; dr.polygon(q, fill=rgb)
        if eid not in ids: ids[eid] = len(ids) + 1
        di.polygon(q, fill=ids[eid])
    im.save(path)
    if idpath: idim.save(idpath); json.dump(ids, open(idpath.replace('.png', '.json'), 'w'))
    return idim, ids


SKIP = ('-fill', '-print', '-mat', '-shade', '-drawer', '-knob')


def bbox_px(eid, idim, ids):
    a = np.array(idim); m = np.zeros(a.shape, bool)
    for k, v in ids.items():
        if k == eid or k.startswith(eid + '-') and not k.endswith(('-fill', '-print', '-mat')): m |= a == v
    if not m.any(): return None, 0
    ys, xs = np.nonzero(m); return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1], int(m.sum())


def uvpt(p): x, y = proj(p); return round(x / W, 3), round(y / H, 3)


def top_margin(cx, cy, r, ztop):   # the highest image point of a rim (fraction of the frame from the top)
    return round(min(proj((cx + r * math.cos(t), cy + r * math.sin(t), ztop))[1] for t in np.linspace(0, 2 * math.pi, 48)) / H, 4)


if __name__ == '__main__':
    # step 0: the shelf margin (brief ch. 7): the top of the shelf vase >= 4% under the top edge in MB0 and MB1, else the shelf drops to 1.70
    marg = {}
    for S in (1.78, 1.70):
        for fr in CAMS: setcam(fr); marg[f'{fr} shelf {S}'] = dict(vase_top=top_margin(0.97, 17.76, .10, S + .35), print_top=round(min(proj((x, 17.672, S + .41))[1] for x in (1.085, 1.395)) / H, 4))
    SHELF['top'] = 1.78 if all(marg[f'{fr} shelf 1.78']['vase_top'] >= .04 for fr in CAMS) else 1.70
    res = dict(frame=['MB0-MC', 'MB1-MC'], brief='briefs/scene-modern-country-bedroom-2026-12-09.md ch. 1, 4, 6.1, 7', canvas=[W, H],
               camera=dict(cams=CAMS, lens_mm=24, sensor_mm=[36, 20.25], u0=U0, tilt=0, convention='yaw 0 faces -Y with +X on the right (as M0-MC); two centres, no homography'),
               shelf_top=SHELF['top'], shelf_margin=marg, elements={}, frames={})
    for fr in CAMS:
        setcam(fr)
        render(False, os.path.join(OUT, f'guide-plate-{fr}.png'))
        idim, ids = render(True, os.path.join(OUT, f'guide-hero-{fr}.png'), os.path.join(OUT, f'ids-{fr}.png'))
        fb = {}
        for eid in ELEM:
            b, n = bbox_px(eid, idim, ids)
            if b and n > 30: fb[eid] = dict(px=b, uv=[round(b[0] / W, 3), round(b[1] / H, 3), round(b[2] / W, 3), round(b[3] / H, 3)], w=b[2] - b[0], h=b[3] - b[1], area=n)
        if fr == 'MB0':
            tg = {'window far jamb u 0.138': uvpt((-2.30, 18.10, 1.5))[0], 'sconce plates u 0.269 / 0.731': [uvpt((-1.875, 17.66, 1.45))[0], uvpt((0.475, 17.66, 1.45))[0]],
                  'bench under the bottom edge (seat top front v > 1)': uvpt((-0.70, 20.16, .45))[1], 'bed foot (duvet edge) v': uvpt((-0.70, 19.70, .56))[1],
                  'bed wall centre u': uvpt((-0.70, 17.66, 1.5))[0]}
        else:
            tg = {'bench u (left third)': [fb.get('bench', {}).get('uv')], 'bed wall centre u (centre)': uvpt((-0.70, 17.66, 1.5))[0],
                  'right nightstand u': fb.get('nightstand-R', {}).get('uv'), 'floor lamp u': fb.get('floor-lamp', {}).get('uv'), 'shelf u (right third)': fb.get('shelf', {}).get('uv'),
                  'window u': fb.get('window-glass', {}).get('uv')}
        res['frames'][fr] = dict(targets=tg, bbox=fb); print(fr, json.dumps(tg))
    for eid, e in ELEM.items(): res['elements'][eid] = e
    json.dump(res, open(os.path.join(OUT, 'clay-mbmc.json'), 'w'), indent=1)
    sh = Image.new('RGB', (1600, 900))
    for i, n in enumerate(['guide-plate-MB0', 'guide-hero-MB0', 'guide-plate-MB1', 'guide-hero-MB1']):
        sh.paste(Image.open(os.path.join(OUT, n + '.png')).resize((800, 450)), ((i % 2) * 800, (i // 2) * 450))
    sh.save(os.path.join(ROOT, 'sheets', 'clay-sheet.jpg'), quality=85)
    print('shelf top', SHELF['top'], json.dumps(marg))
    for fr in CAMS: print(fr, 'products px (w x h):', {k: (v['w'], v['h']) for k, v in res['frames'][fr]['bbox'].items() if ELEM[k]['product'] and not k.endswith(SKIP)})
