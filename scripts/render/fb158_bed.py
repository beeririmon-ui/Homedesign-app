"""fb158_bed.py: the plain cotton duvet cover (CJ 2609090848021621000) on the beds of the rooms (rows C01-C34). One paid edit per room: the drape of the room's own bedding stays, the cloth becomes smooth plain cotton;
the other colours are the same drawing recoloured in code to the colour measured on the photo of the SKU. Only the cover is sold: the sheet and any pillow under it are plain white fillers, no matching pillowcase.
fb158_bed.py edit <row> .. [--live] | cut <row> .. | look <out.jpg> <row> .."""
from fb158_edit import sheet
from fb158_near import local_tone, near, tilepic
from fb158_lib import *  # noqa: F401,F403

BYN = {q['n']: q for q in ORDER}
# measured on the lit cloth of the photo of every SKU (whole photo at 300 px, 2026-12-30): L, a, b (median of the 50th-90th percentile of lightness), then the cast of the white wall in the same photo taken out; words
COL = {'Milk Tea': ((76., 2.8, 17.5), 'warm sandy milk-tea beige'), 'Khaki': ((69., 2.8, 7.5), 'warm mushroom taupe-beige'), 'Bean Green': ((73.5, -7.5, 15.), 'soft pale sage green'), 'Light Gray': ((70.2, 1.2, 3.4), 'warm medium stone grey'),
       'Silver Gray': ((76.4, .6, .2), 'neutral light silver grey'), 'Dark Gray': ((41., 1., 2.2), 'warm dark charcoal grey'), 'Kumquat': ((60., 20., 28.), 'burnt orange terracotta'), 'Yellow': ((75., 3.5, 37.5), 'muted ochre yellow'),
       'Dark Green': ((55., -5.5, 6.5), 'muted grey moss green'), 'Light Pink': ((83., 4.2, 5.), 'very pale dusty pink')}
UP = ('pillowcase', 'pillowcases', 'bedspread', 'throw', 'cushions', 'soft-toy', 'toys', 'toy-basket', 'pendant', 'bench-throw', 'foot-throw')
TXT = ('Change ONLY the cloth on the bed. The duvet cover becomes one plain smooth cotton duvet cover in {w} (about {hx} where the light falls on it), one even colour on both sides, matte washed cotton percale with a fine flat weave and soft natural creases: '
       'no stripes, no print, no crinkle gauze, no ribs, no ruffle, no quilting, no buttons. It keeps the same place, the same outline, the same turned-back fold at the head side and the same overhang over the side of the bed as now{x}. '
       'The mattress sheet, and any pillow that lies on it, become plain smooth white cotton. The bed frame, the walls, the floor and the light stay exactly as they are.')
HOLE = ', and it is whole: every hole, torn piece and hard cut edge in it is closed with the same cloth, the cover runs in one piece from the fold to the foot board and hangs down the long side with one even hem'
BED = {      # outlines by eye on the return at 1000 px wide: all = sheet, pillow and cover; cover; fold = a turned-back part that came out white
    'C01': dict(all=[(143, 157), (146, 143), (163, 132), (172, 121), (215, 93), (300, 83), (370, 82), (420, 90), (441, 99), (480, 95), (540, 96), (590, 103), (606, 113), (608, 120), (700, 128), (824, 139), (770, 159), (748, 180), (738, 210), (737, 260), (736, 300), (729, 400), (726, 470), (722, 486), (700, 481), (600, 452), (500, 427), (420, 402), (340, 383), (290, 362), (260, 353), (218, 341), (214, 330), (222, 290), (232, 228), (150, 207), (145, 190)],
                cover=[(480, 94), (540, 96), (590, 103), (606, 113), (608, 120), (700, 128), (824, 139), (770, 159), (748, 180), (738, 210), (737, 300), (729, 400), (722, 486), (700, 481), (600, 452), (500, 427), (420, 402), (340, 383), (290, 362), (260, 353), (218, 341), (214, 330), (222, 290), (232, 228), (237, 190), (245, 165), (262, 147), (300, 128), (360, 112), (430, 98)]),
    'C03': dict(hide1000=[[(262, 340), (672, 400), (720, 392), (720, 560), (240, 560), (240, 384)]], all=[(60, 235), (65, 225), (95, 212), (115, 210), (100, 190), (150, 160), (215, 147), (290, 146), (345, 158), (370, 171), (400, 168), (440, 170), (480, 178), (498, 187), (560, 195), (700, 207), (830, 222), (860, 232), (882, 245), (895, 270), (897, 310), (850, 335), (760, 370), (690, 397), (682, 420), (680, 460), (672, 535), (655, 532), (630, 520), (600, 500), (560, 480), (500, 462), (400, 430), (320, 405), (260, 385), (205, 365), (195, 372), (185, 374), (115, 358), (113, 350), (125, 320), (134, 300), (65, 285), (60, 270)],
                cover=[(430, 169), (480, 178), (498, 187), (560, 195), (700, 207), (830, 222), (860, 232), (882, 245), (895, 270), (897, 310), (850, 335), (760, 370), (690, 397), (682, 420), (680, 460), (672, 535), (655, 532), (630, 520), (600, 500), (560, 480), (500, 462), (400, 430), (320, 405), (260, 385), (205, 365), (185, 374), (115, 358), (113, 350), (125, 320), (140, 280), (153, 245), (172, 222), (215, 205), (300, 187), (370, 172)]),
    'C05': dict(all=[(0, 160), (10, 152), (100, 143), (180, 133), (230, 128), (290, 118), (340, 112), (400, 112), (460, 120), (485, 128), (490, 135), (560, 139), (680, 149), (760, 162), (810, 180), (840, 205), (860, 235), (875, 255), (885, 270), (890, 285), (892, 296), (880, 294), (845, 270), (800, 285), (720, 310), (655, 345), (650, 370), (645, 400), (620, 430), (603, 460), (595, 468), (580, 462), (550, 450), (520, 420), (495, 395), (440, 375), (350, 352), (270, 325), (200, 300), (175, 285), (160, 283), (145, 288), (70, 272), (65, 265), (75, 248), (0, 237)],
                cover=[(340, 112), (400, 112), (460, 120), (485, 128), (490, 135), (560, 139), (680, 149), (760, 162), (810, 180), (840, 205), (860, 235), (885, 270), (892, 296), (880, 294), (845, 270), (800, 285), (720, 310), (655, 345), (650, 370), (645, 400), (620, 430), (603, 460), (595, 468), (580, 462), (550, 450), (520, 420), (495, 395), (440, 375), (350, 352), (270, 325), (200, 300), (175, 285), (160, 283), (145, 288), (70, 272), (65, 265), (95, 230), (110, 200), (125, 180), (145, 165), (200, 145), (290, 122)]),
    'C07': dict(all=[(157, 155), (160, 145), (185, 135), (200, 133), (180, 108), (240, 75), (310, 55), (380, 50), (450, 60), (495, 75), (507, 82), (560, 83), (600, 91), (610, 100), (700, 108), (800, 120), (885, 131), (840, 145), (822, 152), (810, 165), (808, 230), (806, 290), (806, 340), (814, 360), (814, 455), (800, 450), (760, 435), (720, 415), (690, 400), (600, 370), (500, 338), (400, 312), (310, 283), (290, 292), (275, 293), (222, 277), (221, 268), (228, 240), (238, 220), (165, 204), (157, 195)],
                cover=[(507, 84), (560, 83), (600, 91), (610, 100), (700, 108), (800, 120), (885, 131), (840, 145), (822, 152), (810, 165), (808, 230), (806, 340), (814, 360), (814, 455), (800, 450), (720, 415), (690, 400), (600, 370), (500, 338), (400, 312), (310, 283), (275, 293), (222, 277), (221, 268), (228, 240), (245, 200), (262, 165), (285, 142), (330, 128), (400, 113), (460, 97)],
                fold=[(507, 84), (560, 83), (600, 91), (610, 100), (540, 104), (440, 125), (370, 145), (335, 170), (322, 200), (318, 240), (305, 275), (290, 293), (275, 293), (222, 277), (221, 268), (228, 240), (245, 200), (262, 165), (285, 142), (330, 128), (400, 113), (460, 97)]),
    'C09': dict(all=[(74, 185), (80, 172), (110, 163), (140, 158), (122, 132), (170, 105), (240, 87), (300, 85), (360, 92), (400, 107), (412, 115), (440, 111), (500, 112), (560, 118), (585, 130), (640, 137), (700, 143), (765, 148), (700, 165), (660, 172), (643, 185), (641, 260), (640, 320), (648, 345), (652, 400), (650, 438), (635, 435), (600, 415), (565, 395), (500, 370), (420, 345), (320, 312), (270, 295), (245, 285), (235, 306), (145, 297), (138, 290), (148, 270), (155, 258), (90, 240), (76, 225)],
                cover=[(440, 111), (500, 112), (560, 118), (585, 130), (640, 137), (765, 148), (700, 165), (660, 172), (643, 185), (640, 320), (648, 345), (652, 400), (650, 438), (635, 435), (565, 395), (500, 370), (420, 345), (320, 312), (245, 285), (235, 306), (145, 297), (138, 290), (155, 258), (172, 215), (185, 185), (205, 165), (250, 150), (330, 133), (412, 115)]),
    'C11': dict(all=[(128, 130), (135, 112), (180, 100), (300, 75), (400, 63), (500, 61), (520, 62), (580, 47), (650, 41), (720, 42), (780, 47), (815, 60), (826, 72), (900, 77), (965, 85), (915, 97), (885, 110), (865, 135), (862, 200), (863, 280), (870, 340), (878, 400), (877, 495), (862, 492), (840, 475), (825, 455), (818, 430), (740, 405), (690, 385), (650, 368), (600, 350), (550, 330), (500, 320), (440, 310), (430, 313), (420, 313), (308, 298), (306, 290), (312, 270), (320, 255), (250, 240), (130, 205)],
                cover=[(520, 62), (580, 47), (650, 41), (720, 42), (780, 47), (815, 60), (826, 72), (900, 77), (965, 85), (915, 97), (885, 110), (865, 135), (862, 200), (870, 340), (878, 400), (877, 495), (862, 492), (840, 475), (818, 430), (740, 405), (650, 368), (550, 330), (440, 310), (430, 313), (308, 298), (306, 290), (320, 255), (338, 200), (350, 165), (370, 135), (410, 110), (470, 80)]),
}
# on the canvas: off = what stands in front of the cloth (posts, boards) or lies outside every bedspread of the room; grow = cloth that goes on behind them up to their edge
MED = [(1235.5, 1040), (1237, 1032), (1243, 1024), (1255, 1021), (1270, 1019.5), (1280, 1024), (1284, 1026.5), (1300, 1009), (1316, 996.5), (1330, 990.5), (1360, 981), (1500, 930), (1500, 1500), (1234.5, 1500), (1234.5, 1200)]
BOHO = [(1226.5, 1020), (1228, 1012), (1236, 1004), (1250, 999), (1262, 999), (1276, 1003), (1282, 1010), (1284, 1015), (1288, 1012.5), (1320, 998), (1350, 985.5), (1400, 967.5), (1440, 955), (1500, 930), (1500, 1500), (1229, 1500), (1227, 1200)]
BED['C07'].update(off=[MED], grow=[[(1240, 1015), (1290, 1000), (1318, 994), (1320, 997), (1300, 1011), (1284, 1028), (1272, 1020), (1243, 1025)]])
BED['C09'].update(off=[BOHO], grow=[[(1270, 999), (1395, 968), (1400, 970), (1330, 1001), (1288, 1017), (1283, 1012)]])
BED['C05'].update(off=[[(1400, 900), (1400, 983), (1470, 1002), (1515, 1015), (1548, 1036), (1570, 1062), (1582, 1100), (1590, 1200), (1700, 1200), (1700, 900)]])
NORD = [(308 + 1.076 * x, 868 + 1.076 * y) for x, y in [(861, 520), (861, 150), (863, 136), (868, 121), (878, 109), (892, 102), (908, 97.5), (1000, 84), (1000, 520)]]
BED['C11'].update(off=[NORD])
CAST = {'warm-modern': (.4, 2.), 'boho': (.8, 2.5), 'mediterranean': (.5, 2.), 'modern-country': (.3, 1.5), 'nordic': (.1, .8), 'japandi': (.2, 1.5)}      # the colour of the light on white cloth in the room against the photo of the SKU


def settle(big, P, band, k):
    """an outline by eye settled in the picture within a few px"""
    m = np.zeros(big.shape[:2], np.uint8)
    cv2.fillPoly(m, [np.int32(np.float32(P) * k)], 1)
    e = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * band + 1,) * 2)
    z = np.where(cv2.erode(m, e, borderValue=1) > 0, 1, np.where(cv2.dilate(m, e) > 0, np.where(m > 0, 3, 2), 0)).astype(np.uint8)
    # colours near the edge only: a ring of 60 px on both sides
    ring = cv2.dilate(m, np.ones((121, 121), np.uint8))
    ys, xs = np.nonzero(ring)
    r = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
    q = z[r].copy()
    cv2.grabCut(big[r].copy(), q, None, np.zeros((1, 65)), np.zeros((1, 65)), 3, cv2.GC_INIT_WITH_MASK)
    o = np.zeros_like(m)
    o[r] = (q == 1) | (q == 3)
    return (cv2.GaussianBlur(o.astype(np.float32), (0, 0), 3) > .5).astype(np.uint8)


def src(n):
    """the row whose drawing this one uses"""
    q = BYN[n]
    return next(r['n'] for r in ORDER if r.get('group') == 'cotton-cover' and r['frame'] == q['frame'] and r['method'] == 'room-edit')


def cut(n):
    q, e = BYN[n], src(n)
    f, b = q['frame'], BED[e]
    job = 'bed-' + e
    T, (x0, y0, x1, y1) = tilepic(job, e)
    big = cv2.imread(f'{SC}/edit/{job}/{e}-big.png')
    k = big.shape[1] / 1000
    pc = f'{SC}/edit/{job}/masks.npz'
    if os.path.exists(pc) and json.loads(str(np.load(pc)['key'])) == json.loads(json.dumps({k: v for k, v in b.items() if k not in ('off', 'grow', 'hide1000')})):
        A, C = np.load(pc)['A'], np.load(pc)['C']
    else:
        A = settle(big, b['all'], b.get('band', 14), k)
        C = settle(big, b['cover'], b.get('cband', 24), k) & A
        np.savez_compressed(pc, A=A, C=C, key=json.dumps({k: v for k, v in b.items() if k not in ('off', 'grow', 'hide1000')}))
    lab = cv2.cvtColor(big.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    c = C > 0
    if 'fold' in b:      # the reverse came out white: the same cloth on both sides
        m = np.zeros(big.shape[:2], np.uint8)
        cv2.fillPoly(m, [np.int32(np.float32(b['fold']) * k)], 1)
        w = settle(big, b['fold'], 9, k) & C
        rest = c & (w == 0)
        a0, a1 = [np.array([np.median(lab[z][:, j][lab[z][:, 0] > np.percentile(lab[z][:, 0], 50)]) for j in range(3)]) for z in (w > 0, rest)]
        g = cv2.GaussianBlur(w.astype(np.float32), (0, 0), 1.2)[..., None]
        lab = lab * (1 - g) + g * np.dstack([lab[..., 0] * (a1[0] + 3) / a0[0], (lab[..., 1] - a0[1]) * .5 + a1[1], (lab[..., 2] - a0[2]) * .5 + a1[2]])
    L = lab[..., 0]
    p = np.percentile(L[c], [50, 90])
    lit = c & (L > p[0]) & (L < p[1])
    now = np.array([np.median(lab[..., j][lit]) for j in range(3)])
    tg = np.float32(COL[q['colour']][0]) + [q.get('dL', 0) + b.get('dL', 0), *CAST[f.split('.')[1]]]
    r = tg[0] / now[0]
    ct = min(1.15, r ** -.25) if r < 1 else max(.8, r ** -.6)          # folds keep their depth to the eye: a little more on dark cloth, less on light
    nl = tg[0] + (L - now[0]) * r * ct
    nl = np.where(nl > 88, 88 + (nl - 88) * .45, nl)
    sh = np.clip(L / now[0], .2, 1.3)
    na, nb = [tg[j] * (.55 + .45 * sh) + (lab[..., j] - now[j]) * .45 for j in (1, 2)]
    rec = np.dstack([np.clip(nl, 2, 98), na, nb]).astype(np.float32)
    # sheet and pillow: white filler, no cast of another colour
    g = cv2.GaussianBlur(C.astype(np.float32), (0, 0), 1.)[..., None]
    out = cv2.cvtColor((lab * (1 - g) + rec * g).astype(np.float32), cv2.COLOR_LAB2BGR).clip(0, 1) * 255
    rr = (x1 - x0) / big.shape[1]
    # colour of the cloth goes on under its soft edge
    core = cv2.erode(A, np.ones((5, 5), np.uint8), borderValue=1).astype(np.float32)
    wn = cv2.GaussianBlur(core, (0, 0), 3)[..., None]
    out = np.where((core > 0)[..., None] | (wn < 1e-3), out, cv2.GaussianBlur(out * core[..., None], (0, 0), 3) / np.maximum(wn, 1e-3))
    M = np.float32([[rr, 0, x0], [0, rr, y0]])
    blur = lambda v: cv2.GaussianBlur(v, (0, 0), max(.4, .35 / rr))  # noqa: E731
    o = cv2.warpAffine(blur(np.float32(out)), M, (WD, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    a = cv2.warpAffine(blur(A.astype(np.float32)), M, (WD, H), flags=cv2.INTER_LINEAR)
    if b.get('hide1000'):          # the overhang that no bedspread of the room covers is tucked in behind the rail
        r_ = (x1 - x0) / 1000
        a *= 1 - cv2.GaussianBlur(np.float32(cv2.fillPoly(np.zeros((H, WD), np.uint8), [np.int32([(x0 + x * r_, y0 + y * r_) for x, y in p_]) for p_ in b['hide1000']], 1)), (0, 0), .7)
    pol = lambda P_, z=0.: cv2.GaussianBlur(cv2.resize(cv2.fillPoly(np.zeros((H * 4, WD * 4), np.uint8), [np.int32((np.float32(p) + .5) * 4) for p in P_], 255), (WD, H), interpolation=cv2.INTER_AREA), (0, 0), .5).astype(np.float32) / 255  # noqa: E731
    if b.get('grow'):
        from fb158_near import fill
        g = pol(b['grow'])
        ys, xs = np.nonzero(cv2.dilate((g > 0).astype(np.uint8), np.ones((61, 61), np.uint8)))
        z = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
        kn = (cv2.erode((a > .98).astype(np.uint8), np.ones((5, 5), np.uint8))[z] > 0).astype(np.float32)
        f_ = fill(o[z], kn)
        o[z] = np.where((a[z] < .98)[..., None] & (g[z] > 0)[..., None], f_, o[z])
        a = np.maximum(a, g)
    if b.get('off'):
        a = a * (1 - pol(b['off']))
    layer = np.dstack([o, a * 255])
    layer[layer[..., 3] < 3] = 0
    from fb158_near import softshadow
    S = softshadow(a, ((1, 3, 2.2, .45), (7, 7, 9, .30)))
    p_ = f'{SC}/opt/{n}'
    os.makedirs(p_, exist_ok=True)
    cv2.imwrite(p_ + '/layer.png', np.clip(layer + .5, 0, 255).astype(np.uint8))
    cv2.imwrite(p_ + '/shadow.png', S)
    cl = cv2.warpAffine(C.astype(np.float32), M, (WD, H))
    cv2.imwrite(p_ + '/cover.png', np.uint8(cl * 255))
    ys, xs = np.nonzero(layer[..., 3] > 127)
    fin = cv2.cvtColor(np.uint8(np.clip(out, 0, 255)), cv2.COLOR_BGR2LAB).astype(np.float32) * [100 / 255, 1, 1] - [0, 128, 128]
    d = dict(n=n, by='fb158_bed.py', job=job, drawing_of=e, colour=q['colour'], sku_lab=list(COL[q['colour']][0]), edit_lab=[round(float(v), 1) for v in now], layer_lab=[round(float(np.median(fin[..., j][lit])), 1) for j in range(3)], recoloured=n != e, bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1])
    json.dump(d, open(p_ + '/cut.json', 'w'))
    print(d)


def opt(n):
    return cv2.imread(f'{SC}/opt/{n}/layer.png', -1), cv2.imread(f'{SC}/opt/{n}/shadow.png', -1)


def look(out, N, swaps=({},)):
    R = []
    for n in N:
        f = BYN[n]['frame']
        x0, y0, x1, y1 = crop(f)
        for sw in swaps:
            sw = {k: v for k, v in sw.items() if row(f, k)}
            q = cv2.resize(picture(f, swap=dict(near(f), bedding=opt(n), **sw))[max(y0 - 60, 0):y1, x0:x1], (900, int(900 * (y1 - max(y0 - 60, 0)) / (x1 - x0))), interpolation=cv2.INTER_AREA).clip(0, 255).astype(np.uint8)
            q = cv2.resize(q, (900, 560))
            cv2.putText(q, f"{n} {f} {BYN[n]['colour']} {list(sw.values()) or ''}"[:110], (4, 14), 0, .42, (0, 0, 255), 1)
            R.append(q)
    if len(R) % 2:
        R.append(R[-1] * 0)
    cv2.imwrite(out, np.vstack([np.hstack(R[i:i + 2]) for i in range(0, len(R), 2)]), [1, 90])


def hexof(l_):
    b = cv2.cvtColor(np.float32([[l_]]), cv2.COLOR_LAB2BGR)[0, 0] * 255
    return '#%02X%02X%02X' % tuple(int(round(float(v))) for v in b[::-1])


def crop(f, sl='bedding'):
    L = im(row(f, sl)['layer'])
    ys, xs = np.nonzero(L[..., 3] > 127)
    b = xs.min(), ys.min(), xs.max(), ys.max()
    w = min(max(b[2] - b[0] + 160, (b[3] - b[1] + 90) * 16 / 9), WD)
    h = w * 9 / 16
    x0, y0 = min(max((b[0] + b[2] - w) / 2, 0), WD - w), min(max((b[1] + b[3] - h) / 2, 0), H - h)
    return [int(x0), int(y0), int(x0 + w), int(y0 + h)]


def up(f):
    z = row(f, 'bedding')['z']
    return [r['slot'] for r in frame(f)['rows'] if r['z'] > z]


def tile(n):
    q = BYN[n]
    f = q['frame']
    x0, y0, x1, y1 = crop(f)
    lab, w = COL[q['colour']]
    return dict(id=n, img=picture(f, swap=near(f), skip=up(f), light=False)[y0:y1, x0:x1], box=[x0, y0, x1, y1], text=TXT.format(w=w, hx=hexof(lab), x=HOLE if f in ('girl.warm-modern', 'boy.warm-modern') else ''))


if __name__ == '__main__':
    c, N = sys.argv[1], [a for a in sys.argv[2:] if a[0] == 'C']
    if c == 'edit':
        for n in N:
            sheet('bed-' + n, [tile(n)], live='--live' in sys.argv)
    if c == 'cut':
        for n in N:
            cut(n)
    if c == 'look':
        look(sys.argv[2], N)
