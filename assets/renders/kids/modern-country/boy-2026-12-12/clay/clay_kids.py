"""clay_kids.py: the clay (guide plate, guide hero, ids, 16-bit depth m5000) of the 4 kids rooms: nordic/modern-country x boy/girl.
Geometry from briefs/scene-{nordic,modern-country}-{boy,girl}-2026-12-09.md ch.1+4 (card sizes), method of clay_mbmc.py (imported). 0 tokens.
usage: python3 -I clay_kids.py <outdir>"""
import sys, os, json, math
sys.path.insert(0, '/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/mb-mc/tools')
import numpy as np
from PIL import Image, ImageDraw
import clay_mbmc as M
hexc = M.hexc
M.U0 = 0.52
W, H, FX, FY = M.W, M.H, M.FX, M.FY
X0, X1 = -2.30, 1.55

def setcam(yoff):
    M.CAMS['K'] = dict(pos=(1.10, 13.00 + yoff, 1.00), yaw=33.0, v0=0.44); M.setcam('K')

def build(style, kid, products):
    M.F.clear(); M.ELEM.clear()
    yo = 0.0 if kid == 'boy' else 3.63; Y0 = 10.25 + yo; Y1 = 13.73 + yo
    nord = style == 'nordic'
    WALL = hexc('#F4F1EC') if nord else hexc('#F3ECDF'); FLOOR = hexc('#D6BF9E') if nord else hexc('#B8895A')
    BAND = (hexc('#A7B09A') if kid == 'boy' else hexc('#E8D5CC')) if nord else hexc('#B9BCA8')
    BH = 1.25 if nord else 1.10
    OAK = hexc('#D9C3A0'); MILK = hexc('#F3ECDF'); FR = OAK if nord else MILK; HON = hexc('#B8895A')
    WY0, WY1 = (10.75 + yo, 12.15 + yo) if kid == 'boy' else (10.75 + yo, 12.15 + yo)
    # girl window in the brief is Y 14.38-15.78 = boy + 3.63
    WS, WH, WD = 0.75, 2.70, 0.35
    e = .002
    M.flat('floor', 'shell', [(X0, Y0, 0), (X1, Y0, 0), (X1, Y1, 0), (X0, Y1, 0)], 0, FLOOR)
    M.flat('ceiling', 'shell', [(X0, Y0, 3), (X1, Y0, 3), (X1, Y1, 3), (X0, Y1, 3)], 0, WALL)
    M.wx('window-glass', 'shell', X0 - WD, WY0, WY1, WS, WH, hexc('#AEB8BE'))
    for a, b in ((WY0, WY0 + .05), (WY1 - .05, WY1), ((WY0 + WY1) / 2 - .02, (WY0 + WY1) / 2 + .02)): M.wx('window-frame', 'shell', X0 - WD + .01, a, b, WS, WH, hexc('#F4F1EA') if nord else hexc('#EDE6D6'))
    M.wy('window-jamb', 'shell', X0 - WD, X0, WY0, WS, WH, WALL); M.wy('window-jamb', 'shell', X0 - WD, X0, WY1, WS, WH, WALL)
    M.flat('window-sill', 'shell', [(X0 + .03, WY0, WS), (X0 + .03, WY1, WS), (X0 - WD, WY1, WS), (X0 - WD, WY0, WS)], 0, HON, shade=True)
    M.flat('window-head', 'shell', [(X0, WY0, WH), (X0, WY1, WH), (X0 - WD, WY1, WH), (X0 - WD, WY0, WH)], 0, WALL)
    M.wx('wall-X0', 'shell', X0, Y0, WY0, 0, 3, WALL); M.wx('wall-X0', 'shell', X0, WY1, Y1, 0, 3, WALL)
    M.wx('wall-X0', 'shell', X0, WY0, WY1, 0, WS, WALL); M.wx('wall-X0', 'shell', X0, WY0, WY1, WH, 3, WALL)
    M.wy('wall-Y0', 'shell', X0, X1, Y0, 0, 3, WALL)
    # the colour band (nordic: Z 0-1.25 + skirting in the band colour; mc: sage V-panelling to 1.10, cap 1.14)
    M.wy('band', 'band', X0, X1, Y0 + e, 0, BH, BAND); M.wx('band', 'band', X0 + e, Y0, WY0, 0, BH, BAND); M.wx('band', 'band', X0 + e, WY1, Y1, 0, BH, BAND)
    M.wx('band', 'band', X0 + e, WY0, WY1, 0, WS, BAND)
    if not nord:
        M.wy('band-cap', 'band', X0, X1, Y0 + .004, BH, 1.14, BAND); M.wx('band-cap', 'band', X0 + .004, Y0, WY0, BH, 1.14, BAND); M.wx('band-cap', 'band', X0 + .004, WY1, Y1, BH, 1.14, BAND)
    # fixed furniture (plan B)
    BHb = .60 if nord else .58
    M.E('bed', 'fixed', (-2.26, -0.30, Y0, Y0 + .96, .12, .40), 1, FR); M.E('mattress', 'fixed', (-2.24, -0.32, Y0 + .02, Y0 + .94, .40, .42), 1, hexc('#F4F1EA'))
    M.E('bed-head', 'fixed', (-2.26, -2.22, Y0, Y0 + .96, .12, BHb), 1, FR); M.E('bed-foot', 'fixed', (-0.34, -0.30, Y0, Y0 + .96, .12, BHb), 1, FR)
    if not nord:
        for x in (-2.24, -0.32):
            for y in (Y0 + .03, Y0 + .93): M.C_('bed-post', 'fixed', x, y, .03, 0, .62, 1, FR)
    M.E('desk-top', 'fixed', (0.10, 1.00, Y0, Y0 + .50, .67, .70), 1, FR if nord else MILK)
    for x, y in ((0.12, Y0 + .02), (0.98 - .045, Y0 + .02), (0.12, Y0 + .45), (0.98 - .045, Y0 + .45)): M.E('desk-leg', 'fixed', (x, x + .045, y, y + .045, 0, .67), 1, FR if nord else MILK)
    M.E('chair-seat', 'fixed', (0.66 - .21, 0.66 + .21, Y0 + .53, Y0 + .95, .41, .43), 1, OAK if nord else HON)
    M.E('chair-back', 'fixed', (0.66 - .21, 0.66 + .21, Y0 + .93, Y0 + .96, .43, .72), 1, OAK if nord else HON)
    M.E('chair-legs', 'fixed', (0.66 - .19, 0.66 + .19, Y0 + .55, Y0 + .93, 0, .41), 1, OAK if nord else HON)
    if not products: return
    P = lambda *a, **k: M.E(*a, product=True, **k); PC = lambda *a, **k: M.C_(*a, product=True, **k)
    LIN = hexc('#E0D6C2'); STR = hexc('#B8A07C'); SAGE = hexc('#B9BCA8')
    P('bedding', 'textile', (-2.19, -0.355, Y0 + .02, Y0 + .96 + (0 if nord else .0), .42, .50), 2, hexc('#E7DFCF') if (nord and kid == 'boy') else (hexc('#EDE4D2') if not (nord and kid=='boy') else LIN))
    P('pillowcase', 'textile', (-2.22, -1.74, Y0 + .05, Y0 + .79, .50, .60), 2, LIN)
    if nord: P('pillowcase-standing', 'textile', (-2.22, -2.10, Y0 + .08, Y0 + .80, .50, .90), 2, LIN)
    P('cushions-1', 'textile', (-2.17, -1.78, Y0 + .02, Y0 + .12, .50, .87), 2, hexc('#C9A497') if kid == 'girl' else (STR if nord else hexc('#C9CBB7')))
    P('cushions-2', 'textile', (-1.80, -1.42, Y0 + .02, Y0 + .12, .50, .87), 2, hexc('#C9A497') if kid == 'girl' else (STR if nord else hexc('#C9CBB7')))
    P('bedspread', 'textile', (-0.93, -0.36, Y0 + .10, Y0 + .86, .50, .57), 2, hexc('#D8CDB8') if kid == 'girl' or nord else SAGE)
    bx0, bx1 = (-1.25, -0.45) if nord else (-1.27, -0.43)
    for z in (1.25, 1.58): P('bookshelf', 'shelf', (bx0, bx1, Y0, Y0 + .10, z, z + .09), 2, hexc('#C8A57C'))
    if nord: px = ((0.38, 0.68), (0.72, 1.02)); pz = (1.37, 1.77)
    else: px = ((0.40, 0.81), (0.85, 1.26)); pz = (1.37, 1.88)
    for i, (a, b) in enumerate(px):
        M.wy(f'framed-prints-{i}', 'art', a, b, Y0 + .02, pz[0], pz[1], hexc('#C8A57C') if nord else HON, 2, True)
        M.wy(f'framed-prints-{i}-print', 'art', a + .03, b - .03, Y0 + .021, pz[0] + .03, pz[1] - .03, hexc('#ECE4D4'), 2, True)
    if nord: PC('pendant', 'lamp', -1.94, Y0 + .29, .15, 1.45, 1.70, 2, hexc('#F6F1E6'))
    else: PC('pendant', 'lamp', -1.94, Y0 + .29, .13, 1.45, 1.635, 2, hexc('#F2EBDD'), r0=.13, r1=.09)
    if nord:
        P('wall-sconce-arm', 'lamp', (0.20, 0.55, Y0 + .02, Y0 + .06, 1.25, 1.29), 2, OAK); PC('wall-sconce-shade', 'lamp', 0.50, Y0 + .30, .09, 1.25, 1.50, 2, hexc('#F6F1E6'))
    else:
        P('wall-sconce', 'lamp', (0.185, 0.215, Y0, Y0 + .20, 1.25, 1.55), 2, hexc('#A68B57')); PC('wall-sconce-shade', 'lamp', 0.20, Y0 + .20, .075, 1.55, 1.85, 2, hexc('#F2EBDD'), r0=.075, r1=.05)
    r = .175 if not (nord and kid == 'girl') else .20; hh = .39 if not (nord and kid == 'girl') else .45
    PC('toy-basket', 'basket', -0.62, 11.58 + yo, r, 0, hh, 2, hexc('#B89A6A') if not (nord and kid == 'girl') else hexc('#F2ECE0'))
    PC('desk-organizer', 'cup', 0.89, Y0 + .11, .0475, .70, .80, 2, hexc('#C8A57C'))
    P('toy-cars' if kid == 'boy' else 'doll', 'toy', (0.18, 0.46, Y0 + .09, Y0 + .26, .70, .76) if kid == 'boy' else (0.23, 0.37, Y0 + .08, Y0 + .16, .70, 1.05), 2, hexc('#C8A57C'))
    PC('soft-toy', 'toy', -1.90 if not nord else -2.02, Y0 + (.40 if not nord else .39), .09, .50, .80, 2, hexc('#C9A47C') if kid == 'boy' else hexc('#F2ECE0'))
    P('roman-blind', 'textile', (X0 - .075, X0 - .01, WY0 + .02, WY1 - .02, 1.85, 2.69), 2, LIN)
    P('rug', 'rug', (-1.50 if nord else -1.50, 0.50, Y0 + .70, Y0 + 2.10, .0, .01), 0, hexc('#E7DFCF'))
    if not nord:
        P('peg-rail', 'rail', (-0.36, 0.0, Y0, Y0 + .03, 1.59, 1.67), 2, hexc('#C8A57C')); PC('under-desk-bin', 'basket', 0.82, Y0 + .20, .095, 0, .28, 2, hexc('#B8A07C'))
        P('bookends', 'books', (0.56, 0.80, Y0 + .03, Y0 + .15, .70, .83), 2, hexc('#C8A57C'))

def render(path_png, path_ids, path_depth):
    im = Image.new('RGB', (W, H), (128, 128, 128)); dr = ImageDraw.Draw(im); idim = Image.new('L', (W, H), 0); di = ImageDraw.Draw(idim)
    dep = np.full((H, W), 65535, np.uint16); ids = {}
    C, f, r, V0 = M.CAM['C'], M.CAM['f'], M.CAM['r'], M.CAM['V0']
    for lay, ed, fd, rgb, p, eid in sorted(M.F, key=lambda t: (t[0], -t[1], -t[2]) if t[0] else (0, 0, 0)):
        q = [M.proj(v) for v in p]; dr.polygon(q, fill=rgb)
        if eid not in ids: ids[eid] = len(ids) + 1
        di.polygon(q, fill=ids[eid])
        xs = [a for a, b in q]; ys = [b for a, b in q]
        xa, xb, ya, yb = max(0, int(min(xs)) - 1), min(W, int(max(xs)) + 2), max(0, int(min(ys)) - 1), min(H, int(max(ys)) + 2)
        if xb <= xa or yb <= ya: continue
        mk = Image.new('L', (xb - xa, yb - ya), 0); ImageDraw.Draw(mk).polygon([(a - xa, b - ya) for a, b in q], fill=1); m = np.array(mk, bool)
        P0, P1, P2 = (np.array(v, float) for v in p[:3]); n = np.cross(P1 - P0, P2 - P0)
        if np.linalg.norm(n) < 1e-12: continue
        gx, gy = np.meshgrid(np.arange(xa, xb) + .5, np.arange(ya, yb) + .5)
        a_ = (gx / W - M.U0) / FX; b_ = -(gy / H - V0) / FY
        dx = f[0] + a_ * r[0]; dy = f[1] + a_ * r[1]; dz = b_
        den = n[0] * dx + n[1] * dy + n[2] * dz; num = float(n @ (P0 - C))
        with np.errstate(divide='ignore', invalid='ignore'): t = np.where(np.abs(den) > 1e-9, num / den, np.nan)
        ok = m & np.isfinite(t) & (t > 0.05) & (t < 13.0)
        sub = dep[ya:yb, xa:xb]; sub[ok] = np.clip(t[ok] * 5000, 0, 65534).astype(np.uint16)
    im.save(path_png); idim.save(path_ids); Image.fromarray(dep).save(path_depth)
    return np.array(idim), ids, dep

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); rep = {}
    for style in ('nordic', 'modern-country'):
        for kid in ('boy', 'girl'):
            setcam(0.0 if kid == 'boy' else 3.63); tag = f'{style}-{kid}'
            for prod, nm in ((False, 'plate'), (True, 'hero')):
                build(style, kid, prod)
                idim, ids, dep = render(f'{out}/guide-{nm}-{tag}.png', f'{out}/ids-{nm}-{tag}.png', f'{out}/depth-{nm}-{tag}.png')
                if nm == 'hero': json.dump(ids, open(f'{out}/ids-hero-{tag}.json', 'w'))
                if nm == 'plate':
                    json.dump(ids, open(f'{out}/ids-plate-{tag}.json', 'w'))
                    Image.fromarray(((idim == ids['band']) * 255).astype(np.uint8)).save(f'{out}/mask-band-{tag}.png')
                    rep[tag] = dict(band_px=int((idim == ids['band']).sum()), depth_valid=float((dep < 65535).mean()))
                else:
                    bb = {}
                    for k, v in ids.items():
                        ys, xs = np.nonzero(idim == v)
                        if len(xs) > 30 and M.ELEM[k]['product']: bb[k] = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1, int(len(xs))]
                    rep[tag]['product_bbox_px_x_y_x_y_area'] = bb
    json.dump(rep, open(f'{out}/clay-kids.json', 'w'), indent=1)
    print(json.dumps({k: (v['band_px'], round(v['depth_valid'], 3), len(v['product_bbox_px_x_y_x_y_area'])) for k, v in rep.items()}))
