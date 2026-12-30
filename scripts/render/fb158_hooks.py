"""fb158_hooks.py: hook rail (122, 126, 127) and iron hooks (124, 125) again, with the shape of the SKU (QA round 22). The hook is a swept solid in cm, measured on the photo of the SKU, projected with the wall of the frame; one edit turns the model into the real metal.
No supplier picture is sent. fb158_hooks.py show <out.jpg> | edit <job> <n,..> [--live] | cut <job> <n,..>"""
from fb158_mend import polys
from fb158_near import softshadow
from fb158_text import BYN, HOOK, OPT
from fb158_lib import *  # noqa: F401,F403

Z = 4          # drawn at x4
B7 = OPT[126]['solid'], OPT[127]['solid']
# s: px per cm along the wall upright; W: px per cm out of the wall, U: along it (parts of s); P: foot of each hook on the face of the board / wall
ROW = {
    122: dict(box=(0, 150, 560), W=(.72, -.02), U=(.62, .1), board=[(104, 299), (106, 285), (113, 274), (124, 268.5), (136, 270), (250, 290.5), (352, 309), (362, 313), (369, 322), (371, 333), (369, 345), (363, 354), (354, 357), (340, 355), (128, 327), (114, 320), (107, 311)], side=9, hooks=[((150, 299), 9.6), ((224, 311.5), 8.9), ((286, 322), 8.3), ((341, 331.5), 7.8)]),
    126: dict(box=(40, 130, 500), W=(.68, -.14), U=(.6, .2), board=B7[0], side=8, hooks=[((169, 242.5), 8.6), ((228, 262), 7.9), ((281, 279.5), 7.3), ((328, 295), 6.9)]),
    127: dict(box=(1270, 270, 1706), W=(.55, -.1), U=(.9, 0), board=B7[1], side=5, hooks=[((1392, 417), 7.), ((1459, 417), 7.), ((1526, 416.5), 7.), ((1591, 416), 7.)]),
    124: dict(box=(0, 40, 320), W=(-.72, -.1), U=(.62, -.1), hooks=[((x + w - .47 * h / 11.4, y + h - 4.4 * h / 11.4), h / 11.4) for x, y, w, h in [(20, 103, 26, 64), (52, 98, 26, 66), (86, 93, 26, 68), (122, 86, 26, 72), (160, 81, 27, 74)]]),
    125: dict(box=(1386, 300, 1812), W=(.16, -.14), U=(1., 0), hooks=[((x + 6, 432), 7.7) for x in (1471, 1530, 1590, 1651, 1711)]),
}
TX_RAIL = ('On the wall is a computer model of a coat rail. Turn it into a photo of the real rail in exactly the same place, with exactly the same outline and the same shape of every part: one plain board of walnut wood with rounded ends, nothing screwed or engraved on its face; and four thick double hooks of aged antique brass, warm golden brown with a dark patina. '
           'Every hook is a thick round rod held in the middle by a plain short CYLINDER collar like a barrel, with a thin ring at each end of it; from the collar the rod goes up, swings out in an S and ends in a grooved acorn ball; below, the rod swings out in a round U and ends in a second grooved acorn ball. The hooks have no plate, no flange, no oval and no screws on the board. A soft shadow of the rail on the wall. Everything else stays.')
TX_IRON = ('On the wall are five computer models of a forged hook. Turn each into a photo of the real one in exactly the same place, with exactly the same outline and the same shape of every part: matte black hand-forged cast iron, heavy and square-edged. A flat thick shank lies on the wall with two small screws in it; above, it breaks with ONE SHARP ANGLE and a straight tapering neck goes out and up to a wide flat SQUARE HEAD like the head of a huge old nail, clearly wider than the neck; below, the shank bends into a round J with a blunt tip. '
           'No round balls, no S curve, no thin wire. A soft small shadow of each on the wall. Everything else stays.')


def hull(I, P, col):
    q = cv2.convexHull(np.float32(P) * Z * 16).astype(np.int32)
    cv2.fillPoly(I, [q], col, cv2.LINE_AA, 4)


def model(n, B):
    """picture with the model on it, and its mask"""
    q = ROW[n]
    x0, y0 = 0, 0
    I = np.zeros((H * Z // 2, WD * Z, 4), np.uint8)          # the hooks hang in the upper half of the frame

    def disc(c, r, col):
        cv2.circle(I, tuple(int(round(v * Z * 16)) for v in c), max(1, int(round(r * Z * 16))), (*col, 255), -1, cv2.LINE_AA, 4)

    def rod(P, r, cols=((34, 62, 88), (52, 98, 138), (96, 158, 205))):
        P = np.float32(P)
        t = np.linspace(0, 1, len(P))
        u = np.linspace(0, 1, 60 * (len(P) - 1))
        k = np.dstack([np.interp(u, t, P[:, i]) for i in (0, 1)])[0]
        k = np.dstack([cv2.GaussianBlur(np.pad(k[:, i:i + 1], ((40, 40), (0, 0)), 'reflect', reflect_type='odd').astype(np.float32), (1, 0) if 0 else (1, 41), 9)[40:-40] for i in (0, 1)])[:, 0]
        for col, f, o in zip(cols, (1., .72, .22), (0, .12, .34)):
            for c in k:
                disc((c[0] - o * r * .7, c[1] - o * r), r * f, col)
    if q.get('board'):
        b = np.float32(q['board'])
        d = np.float32([q['side'], 0])
        hull(I, b, (26, 36, 56, 255))
        c = b.mean(0)
        f = b.copy()
        f[:, 0] = np.where(b[:, 0] < b[:, 0].min() + 40, b[:, 0] + d[0], b[:, 0])
        f = c + (f - c) * [1, .93]
        hull(I, f - [0, .6], (52, 72, 106, 255))
        for i in range(-8, 9):
            a = [(b[:, 0].min() + 25, np.interp(b[:, 0].min() + 25, *[(100, 400), (0, 0)]))]          # noqa: F841
    for (px, py), s in q['hooks']:
        p = lambda w, v, u=0.: (px + s * (w * q['W'][0] + u * q['U'][0]), py + s * (w * q['W'][1] - v + u * q['U'][1]))  # noqa: E731
        if q.get('board'):
            rod([p(0, 0), p(1.5, 0)], .42 * s)
            rod([p(1.6, -1), p(1.6, -2.3), p(2.0, -3.1), p(2.9, -3.35), p(3.7, -2.8), p(4., -1.9)], .43 * s)
            rod([p(1.6, 1), p(1.65, 1.8), p(2.2, 2.7), p(3.3, 3.5), p(3.9, 4.4), p(4.05, 5.1)], .43 * s)
            for v in (-1.45, 5.35):
                rod([p(4.1, v - .3), p(4.12, v - .1)], .44 * s, ((24, 44, 62), (40, 76, 108), (70, 120, 160)))
                for r, col, o in ((.66, (34, 62, 88), 0), (.52, (52, 98, 138), .1), (.2, (120, 180, 222), .3)):
                    disc((p(4.15, v + .45)[0] - o * s * .6, p(4.15, v + .45)[1] - o * s), r * s, col)
            y = [p(1.6, 1.15), p(1.6, -1.15)]
            for r, col, o in ((.7, (30, 56, 80), 0), (.54, (50, 96, 136), .1), (.13, (120, 180, 222), .26)):
                a, b_ = [np.float32(v) - [o * s, 0] for v in y]
                hull(I, [a - [r * s, 0], a + [r * s, 0], b_ + [r * s, 0], b_ - [r * s, 0]], (*col, 255))
            for v in y:
                hull(I, [(v[0] - .8 * s, v[1] - .15 * s), (v[0] + .8 * s, v[1] - .15 * s), (v[0] + .8 * s, v[1] + .15 * s), (v[0] - .8 * s, v[1] + .15 * s)], (28, 52, 74, 255))
        else:
            def box(A, B_, wa, wb, ta, tb, front, sd):          # a square bar from A to B in (w, v): width along the wall, thickness
                A, B_ = np.float32(A), np.float32(B_)
                d = (B_ - A) / np.linalg.norm(B_ - A)
                nn = np.float32([d[1], -d[0]])
                nn = nn if nn[0] >= 0 else -nn
                bk = [p(*(A - nn * ta / 2), -wa / 2), p(*(A - nn * ta / 2), wa / 2), p(*(B_ - nn * tb / 2), wb / 2), p(*(B_ - nn * tb / 2), -wb / 2)]
                fr = [p(*(A + nn * ta / 2), -wa / 2), p(*(A + nn * ta / 2), wa / 2), p(*(B_ + nn * tb / 2), wb / 2), p(*(B_ + nn * tb / 2), -wb / 2)]
                hull(I, bk + fr, (sd, sd, sd + 1, 255))
                hull(I, fr, (front, front, front + 2, 255))
            box((.4, 2.2), (.4, -2.4), 1.5, 1.4, .8, .8, 52, 22)
            J = [(.4, -2.4), (.6, -3.3), (1.3, -4.05), (2.2, -4.2), (3.1, -3.8), (3.7, -3.), (3.85, -2.4)]
            for i in range(len(J) - 1):
                box(J[i], J[i + 1], 1.4 - .08 * i, 1.32 - .08 * i, .8, .8, 40 + 3 * i, 20)
            box((.4, 2.1), (3.6, 5.7), 1.5, 1.15, .8, .95, 44, 20)
            box((3.35, 5.45), (4.05, 6.2), 1.3, 2.3, .95, 2.2, 38, 24)
            box((4.05, 6.2), (4.3, 6.5), 2.4, 2.4, 2.3, 2.3, 66, 34)
            for v in (1.1, -1.3):
                disc(p(.85, v), .24 * s, (12, 12, 12))
    m = cv2.resize(np.float32(I), (WD, H // 2 if H % 2 == 0 else H // 2), interpolation=cv2.INTER_AREA)
    M = np.zeros((H, WD, 4), np.float32)
    M[:m.shape[0]] = m
    a = M[..., 3] / 255
    C = M[..., :3]          # drawn on black: already times alpha
    S = softshadow(a, ((0, 1, 2, .2), (-3, 4, 4, .3), (-6, 9, 8, .16)) if n != 124 else ((0, 1, 2, .2), (3, 4, 4, .28), (6, 8, 7, .14))).astype(np.float32)[..., None] / 255
    return B * S * (1 - a[..., None]) + C, a


def bare(n):
    return picture(BYN[n]['frame'], skip=('wall-hooks',))


def tile(n):
    x0, y0, x1 = ROW[n]['box']
    h = (x1 - x0) * 9 // 16
    return dict(id=str(n), img=model(n, bare(n))[0][y0:y0 + h, x0:x1], box=[x0, y0, x1, y0 + h], text=TX_RAIL if ROW[n].get('board') else TX_IRON)


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'show':
        R = [cv2.resize(tile(n)['img'], (960, 540), interpolation=cv2.INTER_CUBIC).clip(0, 255).astype(np.uint8) for n in ROW]
        R.append(R[0] * 0)
        cv2.imwrite(sys.argv[2], np.vstack([np.hstack(R[i:i + 2]) for i in (0, 2, 4)]), [1, 92])
    if c == 'edit':
        from fb158_edit import sheet
        sheet(sys.argv[2], [tile(int(v)) for v in sys.argv[3].split(',')], live='--live' in sys.argv)

    if c == 'cut':
        import shutil

        import fb158_text as TX
        # the edit put small mounting ears beside the collar, the SKU has none: wood in their place (px of the drawing, from the foot of the hook)
        EAR = {122: ((8, 8, 5.5, 5), (-19, 21), .165), 126: ((12, 10, 8, 5), (-25, 16), .28), 127: ((4, 4, 2, .5), (-28, 20), 0.)}
        RIGHT = {127: ((35, 48), (35, 47), (32, 44), (30, 41))}
        job = sys.argv[2]
        for n in [int(v) for v in sys.argv[3].split(',')]:
            src, d = f'{SC}/edit/{job}', f'{SC}/edit/{job}-{n}'
            os.makedirs(d, exist_ok=True)
            shutil.copy(src + '/tiles.json', d)
            a = cv2.imread(f'{src}/{n}-big.png').astype(np.float32)
            x0, y0, x1 = ROW[n]['box']
            r = a.shape[1] / (x1 - x0)
            yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(np.float32)
            for i, ((px, py), s) in enumerate(ROW[n]['hooks'] if n in EAR else []):
                X, Y, (y_0, y_1), sl = (px - x0) * r, (py - y0) * r, EAR[n][1], EAR[n][2]
                e = EAR[n][0][i]
                N = cv2.remap(a, xx - 30, yy - 30 * sl, cv2.INTER_CUBIC)
                u = np.clip((xx - (X - 22)) / (e + 22), 0, 1)
                N = N * (1 - .5 * u ** 2)[..., None]
                w = np.zeros(a.shape[:2], np.uint8)
                cv2.rectangle(w, (int(X - 23), int(Y + y_0)), (int(X + e), int(Y + y_1)), 255, -1)
                w = cv2.GaussianBlur(w.astype(np.float32) / 255, (0, 0), 1.6)
                w = np.where(xx > X + e, w * np.clip(1 - (xx - X - e) / 1.5, 0, 1), w)[..., None]
                a = a * (1 - w) + N * w
                if n in RIGHT:
                    m = np.zeros(a.shape[:2], np.uint8)
                    g = RIGHT[n][i]
                    P = [(X + g[0], Y - 28), (X + g[1] - 4, Y - 26), (X + g[1], Y - 10), (X + g[0] + 5, Y + 3), (X + g[0] + 2, Y + 17), (X + g[0], Y + 17)]
                    cv2.fillPoly(m, [np.int32(P)], 255)
                    a = cv2.inpaint(np.uint8(a.clip(0, 255)), m, 5, cv2.INPAINT_TELEA).astype(np.float32)
            cv2.imwrite(f'{d}/{n}-big.png', a.clip(0, 255))
            zone = dict(TX.OPT.get(n, {}))
            zone.update({122: dict(thr=40, no=[[(101, 292), (101.5, 302), (106, 315), (117, 326.5), (130, 330), (353, 357), (361, 358.8), (361, 374), (88, 374), (88, 292)]], zone=[(92, 262), (170, 205), (395, 250), (395, 368), (92, 336)]), 126: dict(zone=[(122, 210), (190, 160), (380, 235), (380, 332), (336, 334), (122, 270)]), 127: dict(zone=[(1335, 452), (1335, 385), (1385, 330), (1645, 330), (1650, 385), (1650, 452)]),
                         124: dict(thr=60, zone=[(8, 90), (165, 62), (212, 66), (212, 170), (20, 184), (8, 170)]), 125: dict(thr=34, zone=[(1445, 372), (1745, 372), (1745, 478), (1445, 478)])}[n])
            TX.OPT[n] = zone
            TX.cut(f'{job}-{n}', n)
            p = f'{SC}/opt/{n}/cut.json'
            q = json.load(open(p))
            q.update(job=job, by='fb158_hooks.py')
            json.dump(q, open(p, 'w'))
