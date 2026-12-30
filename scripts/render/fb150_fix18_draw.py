"""fb150_fix18_draw.py draw|pay <name> ..: four products of QA round 18 first drawn in code from the measurements of the card and the SKU photo, laid on our own plate; then ONE paid edit
(FB153, about $0.10) turns the drawing into the real material. No supplier pixel is used or sent. Drawings and returns stay in $HD_SCRATCH/draw; the return goes to the raw folder of the repo."""
import hashlib
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb150_w21_lib as B  # noqa: E402
from fb150_fix18_lib import H, WD, smooth  # noqa: E402,F401

SC = B.SC + '/draw'
os.makedirs(SC, exist_ok=True)
K = 4            # the crop is drawn at 4 px for one px of the frame


def arc(P, k=10):
    """an open curve through the points"""
    P = np.float32(P)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    return np.float32([.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(P, P[1:], P[2:], P[3:]) for t in np.linspace(0, 1, k)])


class Pic:
    def __init__(s, n, skip, box, origin, scale):
        """origin: frame px of the zero point; scale: frame px for one unit"""
        s.n, s.box, s.o, s.u = n, box, origin, scale
        x0, y0, x1, y1 = box
        im = B.room(n, skip=skip)[y0:y1, x0:x1]
        s.im = cv2.resize(im, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC).astype(np.float32)
        s.base, s.m, s.clip = s.im.copy(), np.zeros(s.im.shape[:2], np.float32), None

    def p(s, P):
        return ((np.float32(P) * s.u + np.float32(s.o) - np.float32(s.box[:2])) * K)

    def lay(s, m, c):
        m = cv2.GaussianBlur(np.float32(m) / 255, (0, 0), .8)
        m = m if s.clip is None else m * s.clip
        s.im = s.im * (1 - m[..., None]) + np.float32(c) * m[..., None]
        s.m = np.maximum(s.m, m)

    def poly(s, P, c):
        z = np.zeros(s.im.shape[:2], np.uint8)
        cv2.fillPoly(z, [np.int32(s.p(P) * 16)], 255, cv2.LINE_AA, 4)
        s.lay(z, c)
        return z

    def line(s, P, w, c, close=False):
        z = np.zeros(s.im.shape[:2], np.uint8)
        cv2.polylines(z, [np.int32(s.p(P) * 16)], close, 255, max(1, int(round(w * s.u * K))), cv2.LINE_AA, 4)
        s.lay(z, c)

    def cane(s, P, w, c, close=False):
        """a round rod: dark sides, light toward the upper left"""
        c = np.float32(c)
        for k, f, d in ((1, .55, 0), (.8, .8, -.04), (.55, 1.0, -.09), (.25, 1.18, -.14)):
            s.line(np.float32(P) + np.float32([d * w, d * w]), w * k, np.clip(c * f, 0, 255), close)

    def shadow(s, dx, dy, b, k):
        m = cv2.GaussianBlur(cv2.warpAffine(s.m, np.float32([[1, 0, dx * K], [0, 1, dy * K]]), s.m.shape[::-1]), (0, 0), b * K)
        d = s.base * (1 - k * m[..., None])
        s.im = np.where(s.m[..., None] > .5, s.im, d * (1 - s.m[..., None]) + s.im * s.m[..., None])

    def out(s, name):
        cv2.imwrite(f'{SC}/{name}.png', np.clip(s.im, 0, 255).astype(np.uint8))
        cv2.imwrite(f'{SC}/{name}-mask.png', (np.clip(s.m, 0, 1) * 255).astype(np.uint8))
        print(name, s.im.shape, flush=True)


RACK = [[985, 788], [940, 792], [910, 806], [895, 832], [890, 862], [890, 895], [897, 925], [912, 950], [935, 963], [960, 968], [1030, 966], [1095, 968], [1125, 963], [1147, 948], [1160, 925], [1165, 895], [1165, 862], [1160, 830], [1145, 806], [1115, 792], [1070, 788]]


def rack():
    n = 'boho-hall-HT'
    f = lambda P: (np.float32(P) - (1027.5, 862)) / 7.07  # noqa: E731    cm round the middle of the bar
    d = Pic(n, ['wall-hooks'], [1168, 220, 1808, 580], (1488, 404), 6.35)
    c = (96, 148, 186)
    d.cane(arc(f([[1008, 786], [1007, 768], [1012, 755], [1021, 750], [1030, 755], [1036, 768], [1035, 786]])), .75, c)
    d.cane(smooth(f(RACK), 12), 1.75, c, True)
    for x in (957, 1027, 1097):
        d.cane(f([[x, 866], [x, 908]]), 1.0, c)
        d.cane(arc(f([[x, 900], [x + 1, 914], [x + 6, 924], [x + 13, 922], [x + 17, 910], [x + 17, 903]])), 1.05, c)
    d.cane(f([[892, 862], [1163, 862]]), 1.75, c)
    w = (120, 172, 205)
    for i in range(22):
        x = 986 + i * 3.4
        d.cane(f([[x, 780.5], [x + 1.2, 797.5]]), .42, w)
    for s, x0 in ((1, 884), (-1, 1171)):
        for i in range(9):
            d.cane(f([[x0 + s * i * 2.8, 852 + i * .6], [x0 + s * (i * 2.8 + 9), 874 - i * .2]]), .42, w)
            d.cane(f([[x0 + s * i * 2.8, 873 - i * .6], [x0 + s * (i * 2.8 + 9), 851 + i * .2]]), .42, w)
    d.shadow(5, 7, 5, .45)
    d.out('rack')


def lamp():
    n = 'modern-country-work-W0'
    f = lambda P: (np.float32(P) - (662, 1074)) / 8.8  # noqa: E731    cm round the middle of the wall plate
    d = Pic(n, ['wall-sconce'], [1780, 190, 2260, 460], (1968, 285), 5.9)
    b = np.float32((70, 128, 172))
    e = lambda cx, cy, rx, ry: [[cx + rx * np.cos(t), cy + ry * np.sin(t)] for t in np.linspace(0, 6.283, 60)]  # noqa: E731
    d.poly(f(e(652, 1074, 34, 44)), b * .55)
    d.poly(f(e(662, 1074, 34, 44)), b)
    d.poly(f(e(660, 1072, 26, 36)), b * 1.12)
    d.cane(f([[660, 1075], [764, 1067]]), .95, b)
    d.cane(f([[763, 1066], [763, 1086]]), 1.5, b)
    d.poly(f([[752, 1080], [774, 1080], [777, 1092], [779, 1118], [782, 1126], [744, 1126], [747, 1118], [749, 1092]]), b * .85)
    d.line(f([[749, 1096], [777, 1096]]), .35, b * 1.25)
    d.line(f([[748, 1112], [778, 1112]]), .35, b * 1.25)
    d.cane(f([[778, 1106], [792, 1106]]), .4, b)
    d.poly(f(e(796, 1106, 4.5, 7)), b * 1.05)
    # shade: almost a drum, 17 cm at the rim, big long lozenges of raised ribs
    top, bot, yt, yb, cx = 64., 82., 1126., 1254., 764.
    hw = lambda y: np.interp(y, [yt, yb], [top, bot])  # noqa: E731
    q = lambda t: 5 * np.sqrt(np.clip(1 - t * t, 0, 1))  # noqa: E731
    d.clip = d.poly(f([[cx + top * t, yt - q(t)] for t in np.linspace(-1, 1, 40)] + [[cx + bot * t, yb + q(t)] for t in np.linspace(1, -1, 40)]), (178, 214, 236)).astype(np.float32) / 255
    Y = np.linspace(yt, yb, 30)
    for i, (w_, c, o) in enumerate(((1.0, (140, 184, 212), .5), (.55, (214, 238, 250), 0))):
        for k in range(-4, 5):
            for s in (1, -1):
                a0, a1 = (k * 36 - s * 18) * np.pi / 180, (k * 36 + s * 18) * np.pi / 180
                a = np.linspace(a0, a1, 30)
                v = np.abs(a) < 1.45
                if v.sum() > 3:
                    P = np.stack([cx + hw(Y) * np.sin(a) + o * 2, Y + 5 * np.cos(a) * np.linspace(-1, 1, 30)], 1)[v]
                    d.line(f(P), w_ * .6, c)
    for s in (0, 1):
        z = [[cx + bot * t, yb + q(t)] for t in np.linspace(-1, 1, 40)] if s else [[cx + top * t, yt - q(t) + 2] for t in np.linspace(-1, 1, 40)]
        d.line(f(z), .5, (222, 240, 250))
    for a in (-72, -36, 0, 36, 72):              # a small ribbon bow painted where two lozenges meet
        a = np.radians(a)
        x, y, r = cx + hw(1190) * np.sin(a), 1190 + 1.5 * np.cos(a), max(np.cos(a), .25)
        for s in (-1, 1):
            d.poly(f(smooth([[x, y], [x + s * 6 * r, y - 5], [x + s * 14 * r, y - 5], [x + s * 15.5 * r, y + 1], [x + s * 10 * r, y + 5], [x + s * 4 * r, y + 3]], 8)), (52, 74, 78))
            d.poly(f(smooth([[x + s * 5 * r, y], [x + s * 9 * r, y - 2.6], [x + s * 12.5 * r, y - 1.5], [x + s * 11 * r, y + 1.8], [x + s * 7 * r, y + 2]], 8)), (120, 146, 150))
        d.poly(f(e(x, y, 2.4 * r, 3)), (40, 58, 62))
    d.clip = None
    d.shadow(8, 6, 7, .28)
    d.out('lamp')


def pumpkin():
    n = 'japandi-boy-K-boy'
    d = Pic(n, ['pendant'], [668, 226, 1132, 487], (900, 372), 215 / 208)
    d.line([[0, -400], [0, -40]], 2.0, (26, 27, 29))
    t = np.linspace(0, 2 * np.pi, 240)
    pw = lambda v, e: np.sign(v) * np.abs(v) ** e  # noqa: E731
    prof = lambda a, k=1.: np.stack([104 * k * pw(np.cos(a), .78), 42 * pw(np.sin(a), .80)], 1)  # noqa: E731
    P = prof(t)
    m = d.poly(P, (170, 214, 240)).astype(np.float32) / 255
    yy, xx = np.mgrid[0:d.im.shape[0], 0:d.im.shape[1]].astype(np.float32)
    c = d.p([[0, 6]])[0]
    r = np.hypot((xx - c[0]) / (104 * d.u * K), (yy - c[1]) / (46 * d.u * K))
    v = np.interp(r, [0, .5, .9, 1.1], [1.10, 1.03, .88, .74])[..., None]
    d.im = d.im * (1 - m[..., None]) + np.clip(np.float32([186, 224, 246]) * v, 0, 255) * m[..., None]
    a = np.linspace(-np.pi / 2, np.pi / 2, 60)
    for i in range(-5, 6):                                   # 22 ribs round the lantern, 11 in front
        k = np.sin(np.radians(i * 16.4 + 4))
        P = np.stack([(32 + 72 * pw(np.cos(a), .78)) * k, 41.4 * pw(np.sin(a), .80)], 1)
        d.line(P, 1.0, (84, 104, 118))
        d.line(P + np.float32([1.3, 0]), .8, (206, 236, 250))
    e = lambda cx, cy, rx, ry: [[cx + rx * np.cos(q), cy + ry * np.sin(q)] for q in np.linspace(0, 6.283, 60)]  # noqa: E731
    d.poly(e(0, 41, 26, 4.2), (24, 25, 27))
    d.poly(e(0, 41.4, 22, 2.6), (150, 200, 232))
    d.poly([[-7, -47], [7, -47], [9, -41], [-9, -41]], (26, 27, 29))
    d.out('pumpkin')


JUG = [[1283, 132], [1298, 117], [1318, 111], [1332, 117], [1346, 134], [1364, 149], [1384, 156], [1404, 150], [1418, 138], [1425, 124], [1421, 148], [1424, 172], [1433, 193], [1444, 213], [1448, 238], [1441, 264], [1422, 289], [1400, 305], [1391, 317], [1398, 331], [1415, 345], [1427, 359], [1426, 372], [1408, 380], [1364, 384],
       [1320, 381], [1302, 372], [1301, 359], [1313, 345], [1330, 331], [1337, 317], [1326, 301], [1303, 283], [1291, 263], [1288, 240], [1293, 220], [1305, 203], [1319, 187], [1325, 172], [1318, 158], [1300, 146], [1285, 138]]


def jug():
    n = 'modern-country-work-W0'
    f = lambda P: np.float32(P) - (1364, 384)  # noqa: E731
    d = Pic(n, ['desk-vase'], [748, 678, 1228, 948], (976, 934), .765)
    c = np.float32((196, 214, 222))
    for P, w in (([[1424, 128], [1430, 108], [1446, 96], [1468, 89], [1494, 90], [1511, 99], [1514, 120], [1504, 148], [1488, 170], [1476, 181]], 11), ([[1488, 178], [1474, 182], [1458, 180], [1447, 176], [1436, 178]], 8), ([[1478, 182], [1466, 198], [1457, 214], [1456, 228], [1450, 238], [1442, 236]], 9),
                 ([[1426, 122], [1424, 108], [1434, 96], [1446, 98], [1450, 110], [1442, 120]], 8)):
        Q = arc(f(P))
        d.cane(Q, w, c)
    m = d.poly(smooth(f(JUG), 8), c).astype(np.float32) / 255
    d.clip = m
    yy, xx = np.mgrid[0:d.im.shape[0], 0:d.im.shape[1]].astype(np.float32)
    q = cv2.GaussianBlur(m, (0, 0), 26)
    gx, gy = cv2.Sobel(q, cv2.CV_32F, 1, 0, ksize=5), cv2.Sobel(q, cv2.CV_32F, 0, 1, ksize=5)
    v = np.clip(1 + (gx * .75 + gy * .55) * 1.6, .62, 1.12)[..., None]
    d.im = d.im * (1 - m[..., None]) + np.clip(c * v * 1.04, 0, 255) * m[..., None]
    for P, w in (([[1286, 134], [1312, 122], [1332, 128], [1348, 144], [1366, 158], [1386, 164], [1408, 157], [1421, 144]], 3), ([[1300, 300], [1330, 312], [1398, 312], [1424, 296]], 2.2), ([[1310, 358], [1340, 366], [1390, 366], [1420, 357]], 2.2),
                 ([[1318, 186], [1350, 196], [1390, 194], [1424, 184]], 2.4), ([[1306, 215], [1318, 206], [1334, 212], [1334, 226], [1322, 230]], 3), ([[1330, 226], [1345, 246], [1370, 252], [1392, 240], [1396, 222], [1384, 214], [1374, 224], [1382, 232]], 3),
                 ([[1404, 214], [1420, 208], [1434, 220], [1430, 236], [1418, 236]], 3), ([[1320, 262], [1345, 276], [1380, 278], [1412, 266], [1426, 250]], 3)):
        Q = arc(f(P))
        d.line(Q + np.float32([1.4, 1.8]), w, c * .72)
        d.line(Q, w * .8, np.clip(c * 1.13, 0, 255))
    d.clip = None
    d.shadow(9, 1, 6, .25)
    d.out('jug')


HEAD = ('Image 1 is a photograph of a real room in which one product was only sketched as a flat computer drawing. Keep the exact framing, camera, position, size, outline and proportions. '
        'Repaint ONLY the sketched product so that it looks like a real photographed object made of real material, lit by the light of the room, with a natural soft shadow. ')
TAIL = ' Do not move, enlarge, shrink, add or remove any part of it. The wall, the furniture and everything else in the picture stay exactly the same. No text, no logo, no border.'
PAY = {
    'rack': ('boho-hall-HT', 'wall-hooks', 'wall-hooks-cj-rattan-oval-frame-3-hooks-40', 'The product is a wall rack of natural rattan: ONE single thick bent cane (about 2 cm) forms the rounded frame, not a double ring; one thick straight cane bar across the middle; a small hanging loop of thin cane on top; three short '
             'cane hooks under the bar with rounded tips; the joints left and right of the bar and the top of the frame are bound with thin split cane wound tightly. Pale honey-brown rattan with fine lengthwise fibres, darker nodes and small brown flecks, matte.'),
    'lamp': ('modern-country-work-W0', 'wall-sconce', 'wall-sconce-aliexpress-cream-glazed-ceramic-wall-lamp-on-brass', 'The product is a wall lamp: a round brushed-brass wall plate, a thin straight brass arm, a small brass lamp holder with a little turning key on its right side, and an almost straight drum shade of cream glazed '
             'ceramic with big long lozenges formed by thin raised ribs, and small grey-green ribbon bows painted where the lozenges meet, exactly as sketched (few and large lozenges, not a fine grid). The lamp is lit: the glossy ceramic glows warm from inside.'),
    'pumpkin': ('japandi-boy-K-boy', 'pendant', 'pendant-cj-silk-pumpkin-lantern-30', 'The product is a pumpkin-shaped pendant lantern of cream silk stretched over many thin dark metal ribs: a flattened round body with full, rounded sides (never pointed, not a lens), the silk bulging a little between the ribs, '
                'a thin black metal ring at the bottom opening, a small black cap and a thin black cord on top. The lantern is lit from inside, a soft even warm cream glow.'),
    'jug': ('modern-country-work-W0', 'desk-vase', 'desk-vase-cj-relief-milk-jug-large', 'The product is an antique-style milk jug of cream white glazed ceramic: a wide wavy spout to the left, a short neck, a full round belly, a narrow waist and a high flared round foot, an ornate scrolled leaf handle on the right, '
            'and soft raised rococo scrolls on the belly and the neck. Glossy cream glaze with soft highlights, pale cream (not pink). It stands on the desk.'),
}


def pay(name):
    import fb148_run as R
    n, slot, card, what = PAY[name]
    st, rm, fr = B.split(n)
    j = dict(id=f'RL-f18-{name}', style=st, room=rm, frame=fr, kind='option', slot=slot, card_id=card, option=None)
    led = __import__('json').load(open(R.MAIN))['jobs']
    if R.takes(j['id'], led):
        raise SystemExit(f'{name}: sent already, one try each')
    R.APPROVAL[0] = 'FB153'
    src = f'{SC}/{name}.png'
    im = cv2.imread(src)
    rc, img, rec = R.send(j, HEAD + what + TAIL, [src], 1, '16:9', '2K', dict(step='f18-' + slot, crop_px=BOX[name], drawing='scripts/render/fb150_fix18_draw.py', drawing_sha256=hashlib.sha256(open(src, 'rb').read()).hexdigest(), drawing_px=[im.shape[1], im.shape[0]]))
    if rc:
        raise SystemExit(rc)
    out = f'{SC}/{name}-raw.png'
    open(out, 'wb').write(img)
    d = f'{B.REPO}/assets/renders/fb148-2026-12-25/raw/{n}'
    os.makedirs(d, exist_ok=True)
    cv2.imwrite(f'{d}/f18-{name}-t1.webp', cv2.imread(out), [cv2.IMWRITE_WEBP_QUALITY, 90])
    rec['output'] = f'assets/renders/fb148-2026-12-25/raw/{n}/f18-{name}-t1.webp'
    R.save_rec(rec)
    R.lset(rec['id'], state='generated', output=rec['output'], finished=R.g.now())
    print(name, 'ok', cv2.imread(out).shape, 'usd', rec['usd'], flush=True)


BOX = dict(rack=[1168, 220, 1808, 580], lamp=[1780, 190, 2260, 460], pumpkin=[668, 226, 1132, 487], jug=[748, 678, 1228, 948])

if __name__ == '__main__':
    for k in sys.argv[2:]:
        globals()[k]() if sys.argv[1] == 'draw' else pay(k)
