"""clay_m0mc.py: the clay of M0-MC (the modern-country living-room hero), brief ch. 2-4, 0 tokens.
A small polygon rasteriser (painter's order, Lambert shading) of the room of the plan with the DIR2 changes of ch. 3, the three
fixed pieces and a box for every product. Writes, under ../clay/:
  clay-m0mc.json   the camera, every element's 3D box and its projected bbox on the 2720x1530 canvas, the ch. 2 target check
  guide-plate.png  the room and the fixed pieces only (the plate's camera guide)
  guide-hero.png   the same with every product box in its colour (the hero's layout guide)
  ids.png          one grey level per element id (masks for the split), and ids.json
usage: python3.12 -I clay_m0mc.py [Y] [v0]   (defaults: the solved camera, Y 5.90, v0 0.56)"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(os.path.dirname(HERE), 'clay'); os.makedirs(OUT, exist_ok=True)
W, H = 2720, 1530
CX, CY, CZ = 0.10, float(sys.argv[1]) if len(sys.argv) > 1 else 5.90, 1.10
V0 = float(sys.argv[2]) if len(sys.argv) > 2 else 0.56
FX, FY = 35 / 36, 35 / 20.25          # 35 mm on a 36 x 20.25 (16:9) sensor
NEAR = 0.05


def proj(p):
    x, y, z = p; d = CY - y
    return (0.5 + FX * (x - CX) / d) * W, (V0 - FY * (z - CZ) / d) * H


def clip(poly):
    """clip a 3D polygon to the near plane (y <= CY - NEAR)."""
    lim = CY - NEAR; out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        ia, ib = a[1] <= lim, b[1] <= lim
        if ia: out.append(a)
        if ia != ib:
            t = (lim - a[1]) / (b[1] - a[1]); out.append(tuple(a[k] + t * (b[k] - a[k]) for k in range(3)))
    return out


LIGHT = np.array([0.55, 0.75, 0.35]); LIGHT /= np.linalg.norm(LIGHT)   # soft fill from the back-right window, toward the camera
FACES = []   # (depth, rgb, poly3d, id)


def face(poly, rgb, eid, shade=True):
    p = clip([tuple(map(float, q)) for q in poly])
    if len(p) < 3: return
    a, b, c = (np.array(p[i]) for i in range(3)); n = np.cross(b - a, c - a); nn = np.linalg.norm(n)
    k = 1.0
    if shade and nn > 0:
        n = n / nn; cam = np.array([CX, CY, CZ]) - a
        if np.dot(n, cam) < 0: n = -n
        k = 0.72 + 0.28 * max(0.0, float(np.dot(n, LIGHT)))
    d = float(np.mean([CY - q[1] for q in p])) + 0.0 * float(np.mean([abs(q[0] - CX) for q in p]))
    FACES.append((d, tuple(int(min(255, v * k)) for v in rgb), p, eid))


def box(x0, x1, y0, y1, z0, z1, rgb, eid):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    for f in [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (3, 2, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)]:
        face([v[i] for i in f], rgb, eid)


def cyl(cx, cy, r0, r1, z0, z1, rgb, eid, n=16):
    """a frustum standing on the floor axis (z), radius r0 at z0 and r1 at z1."""
    a = [2 * math.pi * i / n for i in range(n)]
    lo = [(cx + r0 * math.cos(t), cy + r0 * math.sin(t), z0) for t in a]; hi = [(cx + r1 * math.cos(t), cy + r1 * math.sin(t), z1) for t in a]
    for i in range(n):
        j = (i + 1) % n; face([lo[i], lo[j], hi[j], hi[i]], rgb, eid)
    face(hi, rgb, eid); face(lo, rgb, eid)


def rbox(cx, cy, w, d, z0, z1, ang, rgb, eid, ox=0.0, oy=0.0):
    """a box in a rotated frame: width w along local x, depth d along local y, offset (ox, oy) in the local frame."""
    c, s = math.cos(ang), math.sin(ang)
    loc = [(ox - w / 2, oy - d / 2), (ox + w / 2, oy - d / 2), (ox + w / 2, oy + d / 2), (ox - w / 2, oy + d / 2)]
    g = [(cx + x * c - y * s, cy + x * s + y * c) for x, y in loc]
    lo = [(x, y, z0) for x, y in g]; hi = [(x, y, z1) for x, y in g]
    for i in range(4):
        j = (i + 1) % 4; face([lo[i], lo[j], hi[j], hi[i]], rgb, eid)
    face(hi, rgb, eid); face(lo, rgb, eid)


def wall_rect(x0, x1, z0, z1, rgb, eid, y=0.0):
    face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], rgb, eid)


def hexc(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


MILK, SAGE, HONEY, CREAM, LINEN = hexc('#F3ECDF'), hexc('#B9BCA8'), hexc('#B8895A'), hexc('#EDE6D6'), hexc('#E3D7C3')
X0, X1, Y1, ZC = -2.30, 2.50, 6.20, 3.00
ELEM = {}   # id -> dict(kind, box)


def reg(eid, kind, b): ELEM[eid] = dict(kind=kind, box3d=[round(v, 3) for v in b])


# ---- the room (z 0) ----------------------------------------------------------------------------------------------------------
def room():
    face([(X0, 0, 0), (X1, 0, 0), (X1, Y1, 0), (X0, Y1, 0)], HONEY, 'floor')
    face([(X0, 0, ZC), (X1, 0, ZC), (X1, Y1, ZC), (X0, Y1, ZC)], MILK, 'ceiling')
    # back wall: milk above the panelling, with the window opening cut out
    for (a, b, c, d) in [(X0, 1.00, 1.10, ZC), (2.20, X1, 1.10, ZC), (1.00, 2.20, 2.40, ZC)]:
        wall_rect(a, b, c, d, MILK, 'wall-back')
    wall_rect(X0, X1, 0, 1.06, SAGE, 'panel-back', y=0.0)
    wall_rect(X0, X1, 1.06, 1.10, tuple(int(v * .93) for v in SAGE), 'cap-back', y=0.012)
    for x in (X0, X1):
        face([(x, 0, 1.10), (x, Y1, 1.10), (x, Y1, ZC), (x, 0, ZC)], MILK, 'wall-side')
        face([(x, 0, 0), (x, Y1, 0), (x, Y1, 1.06), (x, 0, 1.06)], SAGE, 'panel-side')
        face([(x, 0, 1.06), (x, Y1, 1.06), (x, Y1, 1.10), (x, 0, 1.10)], tuple(int(v * .93) for v in SAGE), 'cap-side')
    # the window: reveal 0.12 deep, glass plane with a grey-green garden and a grey-blue sky, cream sashes
    face([(1.00, 0, 1.10), (1.00, -0.12, 1.10), (1.00, -0.12, 2.40), (1.00, 0, 2.40)], MILK, 'reveal')
    face([(2.20, 0, 1.10), (2.20, -0.12, 1.10), (2.20, -0.12, 2.40), (2.20, 0, 2.40)], MILK, 'reveal')
    face([(1.00, 0, 2.40), (2.20, 0, 2.40), (2.20, -0.12, 2.40), (1.00, -0.12, 2.40)], MILK, 'reveal')
    face([(1.00, -0.121, 1.10), (2.20, -0.121, 1.10), (2.20, -0.121, 1.62), (1.00, -0.121, 1.62)], hexc('#9AA78E'), 'glass', shade=False)
    face([(1.00, -0.121, 1.62), (2.20, -0.121, 1.62), (2.20, -0.121, 2.40), (1.00, -0.121, 2.40)], hexc('#BCC6CB'), 'glass', shade=False)
    reg('window', 'window', [1.00, 2.20, -0.12, 0.0, 1.10, 2.40])
    # sashes: outer frame 5 cm, meeting stiles, two across and three high glazing bars of 2.5 cm in each casement
    y = -0.115; bar = 0.025; f = 0.05
    def sb(a, b, c, d): face([(a, y, c), (b, y, c), (b, y, d), (a, y, d)], CREAM, 'sash')
    sb(1.00, 2.20, 1.10, 1.10 + f); sb(1.00, 2.20, 2.40 - f, 2.40); sb(1.00, 1.00 + f, 1.10, 2.40); sb(2.20 - f, 2.20, 1.10, 2.40)
    sb(1.60 - f, 1.60 + f, 1.10, 2.40)
    for c0, c1 in ((1.00 + f, 1.60 - f), (1.60 + f, 2.20 - f)):
        m = (c0 + c1) / 2; sb(m - bar / 2, m + bar / 2, 1.10 + f, 2.40 - f)
        for k in (1, 2):
            z = 1.10 + f + k * (1.30 - 2 * f) / 3; sb(c0, c1, z - bar / 2, z + bar / 2)
    # the flat 7 cm architrave on the wall face
    for a, b, c, d in [(0.93, 1.00, 1.10, 2.47), (2.20, 2.27, 1.10, 2.47), (0.93, 2.27, 2.40, 2.47)]:
        face([(a, 0.006, c), (b, 0.006, c), (b, 0.006, d), (a, 0.006, d)], CREAM, 'architrave')
    box(0.96, 2.24, -0.12, 0.06, 1.06, 1.10, HONEY, 'sill'); reg('sill', 'sill', [0.96, 2.24, -0.12, 0.06, 1.06, 1.10])
    for xc in (-1.90, -0.90, 0.10, 1.10, 2.10):
        box(xc - 0.07, xc + 0.07, 0, Y1, 2.82, ZC, HONEY, 'beam')
    reg('beams', 'beams', [-1.97, 2.17, 0, Y1, 2.82, 3.0])
    box(0.80, 2.40, 0.075, 0.10, 2.7275, 2.7525, hexc('#A68B57'), 'rod'); reg('rod', 'rod', [0.80, 2.40, 0.075, 0.10, 2.7275, 2.7525])


# ---- the fixed pieces (z 34-40) ----------------------------------------------------------------------------------------------
def fixed():
    # the sofa: X -1.50..0.70, Y 0.05-0.97, 220x92x78, seat 44, 14 cm track arms, short turned honey legs (12)
    L = LINEN
    for x in (-1.46, 0.66):
        for y in (0.09, 0.93):
            cyl(x, y, 0.025, 0.02, 0, 0.12, HONEY, 'sofa')
    box(-1.50, 0.70, 0.05, 0.97, 0.12, 0.30, L, 'sofa')                 # the base
    box(-1.36, 0.56, 0.25, 0.97, 0.30, 0.44, L, 'sofa')                 # the seat cushions
    box(-1.36, 0.56, 0.05, 0.25, 0.30, 0.78, L, 'sofa')                 # the back
    box(-1.50, -1.36, 0.05, 0.97, 0.30, 0.62, L, 'sofa'); box(0.56, 0.70, 0.05, 0.97, 0.30, 0.62, L, 'sofa')
    reg('sofa', 'fixed', [-1.50, 0.70, 0.05, 0.97, 0, 0.78])
    # the coffee table: centre (-0.40, 1.725), 120x65x45, top 4, apron 10, four thick turned legs
    T = HONEY
    for x in (-0.96, 0.16):
        for y in (1.44, 2.01):
            cyl(x, y, 0.035, 0.03, 0, 0.41, T, 'table')
    box(-0.97, 0.17, 1.43, 2.02, 0.31, 0.41, tuple(int(v * .95) for v in T), 'table')
    box(-1.00, 0.20, 1.40, 2.05, 0.41, 0.45, T, 'table')
    reg('table', 'fixed', [-1.00, 0.20, 1.40, 2.05, 0, 0.45])
    # the armchair: centre (1.75, 2.40), 80x85x88, seat 45; faces the table and sofa, turned 25 deg toward the camera
    ang = math.radians(90 + 25 + 180)     # local +y (the front) points at -X rotated 25 deg toward +Y (the camera)
    a = ang; C = CREAM
    for ox in (-0.34, 0.34):
        for oy in (-0.36, 0.36):
            rbox(1.75, 2.40, 0.05, 0.05, 0, 0.12, a, HONEY, 'armchair', ox, oy)
    rbox(1.75, 2.40, 0.80, 0.85, 0.12, 0.45, a, C, 'armchair')
    rbox(1.75, 2.40, 0.80, 0.18, 0.45, 0.88, a, C, 'armchair', 0, -0.335)
    for ox in (-0.33, 0.33):
        rbox(1.75, 2.40, 0.14, 0.85, 0.45, 0.66, a, C, 'armchair', ox, 0)
    reg('armchair', 'fixed', [1.35, 2.15, 1.98, 2.82, 0, 0.88])


# ---- the products (one box each; brief ch. 4) --------------------------------------------------------------------------------
def products():
    P = {}
    def put(eid, slot, b, rgb, shape='box'):
        x0, x1, y0, y1, z0, z1 = b
        if shape == 'box': box(*b, rgb, eid)
        elif shape == 'cyl': cyl((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (x1 - x0) / 2, z0, z1, rgb, eid)
        elif shape == 'cone': cyl((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, 0.04, z0, z1, rgb, eid)
        elif shape == 'shade': cyl((x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (x1 - x0) / 3.1, z0, z1, rgb, eid)
        elif shape == 'disc': face([(x0 + (x1 - x0) / 2 * (1 + math.cos(t)), y1, z0 + (z1 - z0) / 2 * (1 + math.sin(t))) for t in np.linspace(0, 2 * math.pi, 40)], rgb, eid)
        reg(eid, slot, b)
    put('rug', 'rug', (-2.10, 1.30, 0.70, 3.10, 0.0, 0.008), hexc('#B9C2C6'))
    put('curtain-L', 'curtains', (0.80, 1.00, 0.03, 0.16, 0.0, 2.69), hexc('#EDE7DB'))
    put('curtain-R', 'curtains', (2.20, 2.40, 0.03, 0.16, 0.0, 2.69), hexc('#EDE7DB'))
    for i, x in enumerate((-1.14, -0.62, -0.10)):
        put(f'frame-{i + 1}', 'framed-art', (x, x + 0.44, 0.0, 0.025, 1.20, 1.74), hexc('#4A3C30'))
        face([(x + 0.07, 0.026, 1.27), (x + 0.37, 0.026, 1.27), (x + 0.37, 0.026, 1.67), (x + 0.07, 0.026, 1.67)], hexc('#EFE8D8'), f'frame-{i + 1}')
    for i, x in enumerate((-1.40, 0.60)):
        put(f'sconce-{i + 1}', 'accent-sconces', (x - 0.05, x + 0.05, 0.0, 0.012, 1.61, 1.71), hexc('#B8955A'), 'disc')
        put(f'sconce-drum-{i + 1}', 'accent-sconces', (x - 0.07, x + 0.07, 0.04, 0.18, 1.495, 1.58), hexc('#F0EBE3'), 'cyl')
    put('picture-light', 'picture-lights', (-0.60, -0.20, 0.08, 0.12, 1.79, 1.82), hexc('#C9A04A'))
    put('picture-light-plate', 'picture-lights', (-0.44, -0.36, 0.0, 0.02, 1.80, 1.86), hexc('#C9A04A'))
    put('wall-decor', 'wall-decor', (-2.12, -1.72, 0.0, 0.02, 1.80, 2.20), hexc('#E8DCC4'), 'disc')
    put('vase', 'vase', (1.215, 1.425, -0.135, 0.075, 1.10, 1.38), hexc('#E8E2D6'), 'cyl')
    put('vase-bouquet', 'vase', (1.12, 1.52, -0.11, 0.05, 1.38, 1.75), hexc('#DDE3D0'))
    put('floor-lamp-shade', 'floor-lamp', (-2.12, -1.72, 0.12, 0.52, 1.28, 1.58), hexc('#EFE3C4'), 'shade')
    put('floor-lamp-pole', 'floor-lamp', (-1.95, -1.89, 0.29, 0.35, 0.03, 1.28), hexc('#7A4326'), 'cyl')
    put('floor-lamp-base', 'floor-lamp', (-2.07, -1.77, 0.17, 0.47, 0.0, 0.03), hexc('#7A4326'), 'cyl')
    K = hexc('#C9BAA3')   # the khaki waffle: thin slabs on the seat, the seat front, the back cushions and over the back
    for b in ((-1.36, 0.56, 0.25, 0.97, 0.44, 0.455), (-1.36, 0.56, 0.97, 0.985, 0.25, 0.455), (-1.36, 0.56, 0.25, 0.265, 0.455, 0.78),
              (-1.36, 0.56, 0.05, 0.265, 0.78, 0.795)):
        box(*b, K, 'sofa-cover')
    reg('sofa-cover', 'sofa-cover', [-1.36, 0.56, 0.05, 0.985, 0.25, 0.795])
    put('cushion-floral-L', 'cushions', (-1.33, -0.88, 0.22, 0.34, 0.445, 0.895), hexc('#E9E1CF'))
    put('cushion-floral-R', 'cushions', (0.08, 0.53, 0.22, 0.34, 0.445, 0.895), hexc('#E9E1CF'))
    put('cushion-centre', 'cushions', (-0.625, -0.175, 0.30, 0.42, 0.445, 0.895), hexc('#A2AE97'))
    put('throw-armchair', 'cushions', (1.45, 2.05, 2.05, 2.75, 0.45, 0.92), hexc('#D9CDB9'))
    put('basket', 'basket', (1.36, 1.74, 0.11, 0.49, 0.0, 0.34), hexc('#CDB07A'), 'cyl')
    put('runner', 'table-runner', (-0.60, -0.20, 1.40, 2.05, 0.45, 0.452), hexc('#A9AE93'))
    put('runner-drop-F', 'table-runner', (-0.60, -0.20, 2.050, 2.054, 0.075, 0.452), hexc('#A9AE93'))
    put('tray', 'tray', (-0.095, 0.135, 1.605, 1.835, 0.45, 0.47), hexc('#D9B57E'), 'cyl')
    put('bowl', 'bowl', (-0.0865, 0.1265, 1.6135, 1.8265, 0.47, 0.522), hexc('#E8DDCB'), 'shade')
    for i, (x, y) in enumerate(((-0.49, 1.70), (-0.31, 1.75))):
        put(f'chamberstick-{i + 1}', 'candle-holders', (x - 0.05, x + 0.05, y - 0.05, y + 0.05, 0.452, 0.48), hexc('#D8C6A6'), 'cyl')
        put(f'taper-{i + 1}', 'candle-holders', (x - 0.011, x + 0.011, y - 0.011, y + 0.011, 0.48, 0.73), hexc('#F3EEE2'), 'cyl')
    put('pendant', 'pendant', (-0.605, -0.195, 1.52, 1.93, 2.05, 2.24), hexc('#F4F2EE'), 'shade')
    put('pendant-cord', 'pendant', (-0.402, -0.398, 1.723, 1.727, 2.24, 3.0), hexc('#F4F2EE'))
    return P


def _draw(dr, di, ids, faces):
    for d, rgb, p, eid in sorted(faces, key=lambda t: -t[0]):
        q = [proj(v) for v in p]; dr.polygon(q, fill=rgb)
        if di is not None:
            if eid not in ids: ids[eid] = len(ids) + 1
            di.polygon(q, fill=ids[eid])


ALL = []


def render(with_products, path, idpath=None):
    """the shell first (painter's order), then its grooves and board joints, then the rug, then furniture and products."""
    im = Image.new('RGB', (W, H), (128, 128, 128)); dr = ImageDraw.Draw(im)
    ids = {}; idim = Image.new('L', (W, H), 0); di = ImageDraw.Draw(idim) if idpath else None
    FACES.clear(); room(); shell = list(FACES); _draw(dr, di, ids, shell)
    g = tuple(int(v * .80) for v in SAGE)
    for x in np.arange(X0 + 0.10, X1 - 0.01, 0.10):
        dr.line([proj((x, 0.0, 0.0)), proj((x, 0.0, 1.06))], fill=g, width=2)
    for x in (X0, X1):
        for y in np.arange(0.10, CY - 0.3, 0.10):
            dr.line([proj((x, y, 0.0)), proj((x, y, 1.06))], fill=g, width=2)
    for x in np.arange(X0 + 0.22, X1, 0.22):
        dr.line([proj((x, 0.0, 0.0)), proj((x, CY - 0.5, 0.0))], fill=tuple(int(v * .85) for v in HONEY), width=2)
    FACES.clear(); fixed()
    if with_products: products()
    rest = list(FACES); flat = [f for f in rest if f[3] == 'rug']; _draw(dr, di, ids, flat)
    _draw(dr, di, ids, [f for f in rest if f[3] != 'rug'])
    ALL[:] = shell + rest
    im.save(path)
    if idpath:
        idim.save(idpath); json.dump(ids, open(idpath.replace('.png', '.json'), 'w'), indent=0)
    return im


def bbox_of(eid_prefix):
    pts = []
    for d, rgb, p, eid in ALL:
        if eid == eid_prefix or eid.startswith(eid_prefix + '-'):
            pts += [proj(v) for v in p]
    if not pts: return None
    a = np.array(pts); return [round(float(a[:, 0].min()), 1), round(float(a[:, 1].min()), 1), round(float(a[:, 0].max()), 1), round(float(a[:, 1].max()), 1)]


if __name__ == '__main__':
    render(False, os.path.join(OUT, 'guide-plate.png'))
    render(True, os.path.join(OUT, 'guide-hero.png'), os.path.join(OUT, 'ids.png'))
    for eid in ELEM:
        ELEM[eid]['bbox_px'] = bbox_of(eid); b = ELEM[eid]['bbox_px']
        if b: ELEM[eid]['uv'] = [round(b[0] / W, 3), round(b[1] / H, 3), round(b[2] / W, 3), round(b[3] / H, 3)]
    u = lambda x, y: 0.5 + FX * (x - CX) / (CY - y); v = lambda y, z: V0 - FY * (z - CZ) / (CY - y)
    tgt = {
        '1 back corners u ~0.09 / ~0.91': [round(u(X0, 0), 3), round(u(X1, 0), 3)],
        '2 table front edge v 0.82-0.86': round(v(2.05, 0.45), 3),
        '3 beam band at the back wall >= 4% (ceiling v .. beam underside v)': [round(v(0, 3.0), 3), round(v(0, 2.82), 3)],
        '3b rod at 2.74 v': round(v(0.09, 2.74), 3),
        '4 pendant u 0.33-0.43, v 0.07-0.15 (top, bottom)': [round(u(-0.40, 1.725), 3), round(v(1.725, 2.24), 3), round(v(1.725, 2.05), 3)],
        '5 sofa u 0.175-0.62 (width >= 0.43)': [round(u(-1.50, 0.97), 3), round(u(0.70, 0.97), 3)],
        '7 armchair from u ~0.84': ELEM['armchair']['uv'][0],
        '8 window u 0.65-0.86, v 0.17-0.56': [round(u(1.00, 0), 3), round(u(2.20, 0), 3), round(v(0, 2.40), 3), round(v(0, 1.10), 3)],
    }
    cam = dict(position=[CX, CY, CZ], lens_mm=35, sensor_mm=[36, 20.25], aspect='16:9', tilt=0, yaw=0, u0=0.5, v0=V0,
               canvas=[W, H], moved_from_start=dict(start=[0.10, 5.75], dy=round(CY - 5.75, 2),
               why='from Y 5.75 the full table (v 0.874 at v0 0.57) and the 4% beam band cannot both hold; at Y 5.90 / v0 0.56 all eight targets hold. Inside the brief box (Y 5.45-5.90), under 0.30'))
    json.dump(dict(frame='M0-MC', brief='briefs/scene-modern-country-living-room-2026-12-05.md ch. 2-4, 13', camera=cam, targets=tgt, elements=ELEM),
              open(os.path.join(OUT, 'clay-m0mc.json'), 'w'), indent=1)
    print(json.dumps(tgt, indent=0))
