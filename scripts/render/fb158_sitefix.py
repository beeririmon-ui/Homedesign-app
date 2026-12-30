"""fb158_sitefix.py ($0): options that are on the site or in its next release and carried a piece of an old product (QA round 20b, "site layers to clean"). New files beside the old ones, suffix --fix20.
fb158_sitefix.py show <out.jpg> | write"""
from fb158_mend import polys
from fb158_lib import *  # noqa: F401,F403


def cut(L, ps, inside=False):
    m = polys(ps, .5)
    L = L.copy()
    L[..., 3] = np.uint8(L[..., 3] * (m if inside else 1 - m) + .5)
    L[L[..., 3] < 3] = 0
    return L


def white(S, ps):
    m = polys(ps, 1.5)
    m = m if S.ndim == 2 else m[..., None]
    return np.uint8(S * (1 - m) + 255 * m + .5)


def mat_b1(L, S):          # the handle of the old brush, and its shade on the wall
    P = [[(1235, 1140), (1292, 1140), (1300, 1170), (1310, 1200), (1310, 1338), (1235, 1338)]]
    return cut(L, P), white(S, P)


def cup(L, S):          # the cup alone: the tray and the wall behind it are whole
    return cut(L, [[(1057.5, 818), (1059, 814.5), (1064, 812.5), (1074, 811.5), (1090, 811.5), (1101, 813), (1107, 816), (1109.5, 820), (1109.5, 887), (1107, 890.5), (1100, 893.5), (1083, 895), (1067, 893.5), (1060, 890.5), (1057.5, 887)]], True), white(S, [[(1040, 800), (1180, 800), (1180, 883), (1040, 883)], [(1118, 870), (1240, 870), (1240, 920), (1118, 920)], [(1000, 870), (1050, 870), (1050, 920), (1000, 920)]])


def flax(L, S):          # the strip of the old mat beside the hem, the floor under it
    return cut(L, [[(690, 1300), (729.5, 1300), (727.5, 1345), (725.5, 1400), (723.5, 1471.5), (748, 1471), (742, 1529), (690, 1529)]]), S


def mat_b2(L, S):          # on under the edge of the other curtain; no shade of a curtain in it
    k, dy = 15, 5
    o = L.copy()
    x0 = 717
    yy, xx = np.mgrid[0:H, 0:WD]
    for x in range(x0, x0 + k):
        c = L[:, x - k].copy()
        o[:-dy, x] = c[dy:]
        o[yy[:, 0] < 1326 + .26 * (x - 719), x] = 0
        o[yy[:, 0] < 1300, x] = L[yy[:, 0] < 1300, x]
    o = cut(o, [[(738, 1420), (830, 1420), (830, 1500), (738, 1500)]])
    return o, white(S, [[(716, 1325), (1000, 1325), (1000, 1529), (735, 1529), (716, 1476)]])


JOBS = [('bath-b1.mediterranean', 'bath-mat', 'bath-mat-cj-solid-wood-slatted-61x45', mat_b1, (900, 1050, 1700)), ('work.japandi', 'desk-organizer', 'desk-organizer-cj-cave-stone-pen-cup-8x11', cup, (980, 790, 1200)),
        ('bath.mediterranean', 'shower-curtain', 'shower-curtain-aliexpress-beige-flax-sheer-panel-200x270', flax, (560, 1300, 960)), ('bath.mediterranean', 'bath-mat', 'bath-mat-cj-solid-wood-slatted-61x45', mat_b2, (560, 1300, 960))]

if __name__ == '__main__':
    R, N = [], {}
    for f, sl, k, fn, b in JOBS:
        p = frame(f)['wheels'][sl][k]
        L, S = fn(im(p[0]), im(p[1]))
        N[f, sl] = (L, S)
        if sys.argv[1] == 'write':
            for q, v in zip(p, (L, S)):
                if not np.array_equal(v, im(q)):
                    o = q[:-4] + '--fix20.png'
                    assert not os.path.exists(o), o
                    cv2.imwrite(o, v, [cv2.IMWRITE_PNG_COMPRESSION, 9])
                    print(f, sl, os.path.relpath(o, REPO))
            continue
        import fb158_opt as O
        ex = {'bath-b1.mediterranean': {'toilet-brush': O.opt(120)}, 'work.japandi': {'desk-tray': O.opt(145)}}.get(f, {})
        if sl == 'bath-mat' and f == 'bath.mediterranean':
            ex = {'shower-curtain': N[f, 'shower-curtain']}
        h = min((b[2] - b[0]) * 9 // 16, H - b[1])
        c = lambda sw: cv2.resize(picture(f, swap=sw)[b[1]:b[1] + h, b[0]:b[2]], (640, 640 * h // (b[2] - b[0])), interpolation=cv2.INTER_CUBIC).clip(0, 255).astype(np.uint8)  # noqa: E731
        R.append(np.hstack([c({sl: (L, S)}), c({sl: (L, S), **ex}), c({sl: k, **ex})]))
    if R:
        cv2.imwrite(sys.argv[2], np.vstack(R), [1, 92])
