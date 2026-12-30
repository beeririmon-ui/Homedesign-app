"""fb150_fix18b_beds.py [name ..] ($0, code only): the children's beds left over by the second pass of QA round 18. Pictures come only from our own layers; supplier photos are measured, never pasted."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_fix18_lib import B, H, WD, bgr, clear_shadow, g, lab, near, poly, smooth, xx, yy  # noqa: E402,F401
from fb150_fix18_lib import save as _save  # noqa: E402

JB, JG, NB, NG, CB, CG = 'japandi-boy-K-boy', 'japandi-girl-K-girl', 'nordic-boy-K-boy', 'nordic-girl-K-girl', 'modern-country-boy-K-boy', 'modern-country-girl-K-girl'
JGY = 0
el = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))  # noqa: E731
med = lambda c, m: np.median(lab(c)[m], 0)  # noqa: E731


def save(n, s, c, a, S, how):
    _save(n, s, c, a, S, how, 'fb150_fix18b_beds.py')


def now(n, s):
    """a published step as it stands, also after fb150_fix18b_publish.py moved the row"""
    r = B.man(n)['steps'][s]
    f = r.get('fix') or {}
    if '--fix18b' in r['layer']:
        r = {**f['previous']}
    L = cv2.imread(B.rfile(B.man(n), r, 'layer'), -1).astype(np.float32)
    S = cv2.imread(B.rfile(B.man(n), r, 'shadow'), -1)
    S = S[..., 0] if S.ndim == 3 else S
    return L[..., :3].copy(), L[..., 3] / 255, S.astype(np.float32) / 255


def warp(c, a, M):
    p = cv2.warpAffine(np.dstack([near(c, a, .97) * a[..., None], a]).astype(np.float32), np.float32(M), (WD, H), flags=cv2.INTER_CUBIC)
    A = np.clip(p[..., 3], 0, 1)
    return np.clip(p[..., :3] / np.maximum(p[..., 3:], 1e-3), 0, 255), A


# the turned-down striped duvet as it was drawn, whole, in the modern-country boy's room (same product, same camera)
FOLD = [[547, 1172], [561, 1127], [588, 1065], [604, 1035], [618, 1013], [634, 999], [655, 987], [695, 972], [738, 958], [830, 936], [893, 925], [960, 925], [1040, 932], [1090, 945], [1200, 985], [1210, 1200], [1200, 1340], [900, 1290], [680, 1205], [655, 1188], [600, 1182]]


def stripe_bed(n, sx, sy, at, sheet_line, ref, how, shape='o3-bedding', slope=.24, warm=(0, 0, 0), trim=None, lip=None):
    bc, ba, bS = now(n, shape)                      # the outline and the mattress: the clean linen of the same room
    c, a, _ = now(CB, 'd-bedding')
    M = [[sx, 0, at[0] - sx * 547], [0, sy, at[1] - sy * 1172]]
    k = poly(FOLD, .5)
    w, wa = warp(c, np.minimum(a, k), M)
    oc, oa, _ = now(n, 'o2-bedding')
    z = (oa > .95) & (ref[0] < xx) & (xx < ref[2]) & (ref[1] < yy) & (yy < ref[3])
    t, m = med(oc, z), med(w, (wa > .95) & (ref[0] < xx) & (xx < ref[2]) & (ref[1] < yy) & (yy < ref[3]))
    print(n, 'o2 now', t, 'duvet', m)
    f = near(w, wa)
    f = np.where((f.max(2) < 8)[..., None], np.median(w[wa > .95], 0), f)          # far from the drawn cloth: its plain colour
    q = lab(f)
    t = np.float32(t) + np.float32(warm)
    q += t - m
    w = bgr(q)
    # the mattress: plain sheet in the same two tones
    s = lab(bc)
    ms = np.median(s[(ba > .95) & sheet_line], 0)
    u = yy - slope * xx
    st = np.clip(np.sin(u * 2 * np.pi / 13.5) * 3, -1, 1)
    s = np.dstack([s[..., 0] - 1.6 * st * 1.1, s[..., 1] * .4 + (t[1] - ms[1] * .4) - .3 * st, s[..., 2] * .4 + (t[2] - ms[2] * .4) + .6 * st])
    s = bgr(s)
    body = np.maximum(wa, 0)
    right = np.clip((xx - (at[0] + sx * 420)) / 60, 0, 1)                 # far part: the duvet runs on over the whole back of the bed
    body = np.maximum(body, right)
    al = np.maximum(ba, wa * (xx < at[0] + sx * 200))
    al = al * np.where(xx > at[0] + sx * 130, np.maximum(ba, 0), 1)
    if lip is not None:                          # the turned edge of the linen that hung lower
        al = np.where(poly(lip, 0) > .5, wa, al)
    if trim is not None:
        al = al * (1 - poly(trim, .6))
    al = al * (1 - np.clip((34 - g(lab(bc)[..., 0], 1.2)) / 8, 0, 1) * (xx > 1200) * (yy > 1100))            # the dark gap under the hem at the foot stays open
    # soft contact under the turned edge on the sheet
    sh = 1 - .30 * g(np.clip(wa, 0, 1), 7) * (1 - wa) * (xx < at[0] + sx * 300)
    o = s * sh[..., None] * (1 - body[..., None]) + w * body[..., None]
    if n == JG:                                  # in the shade under the hem of the covers at the foot
        o = o * (1 - .72 * poly([[1318, 1256], [1415, 1224], [1600, 1156], [1640, 1190], [1420, 1290], [1310, 1330]], 1.5))[..., None]
    fold_only = wa * (1 - ba) * (xx < at[0] + sx * 160)
    S = np.minimum(bS, 1 - .35 * cv2.warpAffine(g(np.clip(fold_only, 0, 1), 6), np.float32([[1, 0, 5], [0, 1, 9]]), (WD, H)))
    S = np.where(al > .5, 1, S)
    save(n, 'f18b-bedding~2', o, al, S, how)


def jb_bedding2():
    stripe_bed(JB, .91, .81, (598, 1162), (xx > 450) & (xx < 600) & (yy > 1020) & (yy < 1090), (640, 980, 760, 1150), 'the striped set drawn whole: the turned duvet of the same product from our modern-country room at this bed, on the sheet of this bed; no torn grey, no blue, nothing under the hem',
               warm=(0, .4, 3.2), trim=[[1040, 900], [1180, 900], [1180, 962], [1087, 963], [1040, 955]])


def jg_bedding2():
    stripe_bed(JG, .97, .93, (561, 1172), (xx > 450) & (xx < 570) & (yy > 1000) & (yy < 1070), (600, 980, 720, 1150), 'the striped set drawn whole under every cover: no blue strip beside the cover, no holes',
               trim=[[440, 960], [505, 960], [505, 984], [478, 994], [462, 999], [452, 1008], [440, 1010]], lip=[[540, 1113], [582, 1123], [600, 1100], [860, 1100], [860, 1330], [540, 1230]])


def jg_spread3():
    c, a, S = now(JG, 'o3-bedspread')
    q = lab(c)
    sure = (a > .97) & (q[..., 2] > 8)
    n_ = lab(near(c, sure.astype(np.float32), .5, 6))
    k = np.clip((8 - g(q[..., 2], 1)) / 4, 0, 1) * (a > 0)
    q[..., 1:] = q[..., 1:] * (1 - k[..., None]) + n_[..., 1:] * k[..., None]
    q[..., 0] = np.where(q[..., 0] > n_[..., 0], q[..., 0] - .75 * k * (q[..., 0] - n_[..., 0]), q[..., 0])
    save(JG, 'f18b-bedspread~3', bgr(q), a, S, 'the blue-grey rim of the old bed along the edge of the cover in the colour of the cloth')


def jg_cushion2():
    """the ivory cushion: the default one of the same shape, whole, in the ivory of this product"""
    c, a, S = now(JG, 'd-cushions')
    oc, oa, _ = now(JG, 'o2-cushions')
    q = lab(c)
    pink = np.clip((g(q[..., 1], .8) - 6) / 4, 0, 1)
    m = cv2.morphologyEx(((pink * a) > .5).astype(np.uint8), cv2.MORPH_CLOSE, el(15))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, el(3))
    n_, l_, st, _ = cv2.connectedComponentsWithStats(m)
    m = (l_ == 1 + np.argmax(st[1:, 4])).astype(np.float32)
    low = np.interp(xx[0], [761, 784, 809, 836, 865, 894, 923, 973, 1032, 1102, 1128, 1165], [939, 950, 969, 983, 995.5, 1000.5, 999.5, 992.5, 986, 976, 968, 947])[None]
    m = g(m * np.clip(low - yy + .5, 0, 1), .8)
    o = lab(oc)
    z = (oa > .97) & (o[..., 0] > 70) & (m > .9)
    s0, t = np.percentile(q[..., 0][m > .95], [8, 50, 92]), np.percentile(o[..., 0][z], [8, 50, 92])
    ab = np.median(o[z], 0)
    print('pink L', s0, 'ivory L', t, ab)
    L = np.interp(q[..., 0], [0, *s0, 100], [0, t[0] - 5, t[1] - 3, t[2] - 1, 97])
    f = bgr(np.dstack([L, ab[1] + 0 * L, ab[2] + 2.4 + (t[1] - L) * .08]))
    f = near(f, np.minimum(m, a), .97)
    ground = 1 - .42 * g(cv2.warpAffine(m, np.float32([[1, 0, 4], [0, 1, 7]]), (WD, H)), 6) * (yy > 960) * np.clip((yy - 950) / 60, 0, 1)
    save(JG, 'f18b-cushions~2', f, m, np.where(m > .5, 1, ground), 'the ivory cushion whole: the tear closed, no scraps of old cloth under it')


def jg_cushion():
    """the default cushion without the scraps of the default cover that hung on it"""
    c, a, S = now(JG, 'd-cushions')
    m = cv2.imread(f"{os.environ['HD_SCRATCH']}/fb148/{JG}/f18b-cushions~2/layer.png", -1)[..., 3].astype(np.float32) / 255
    low = 1 - .42 * g(cv2.warpAffine(m, np.float32([[1, 0, 4], [0, 1, 7]]), (WD, H)), 6) * np.clip((yy - 950) / 60, 0, 1)
    save(JG, 'f18b-cushions', near(c, np.minimum(m, a), .97), m, np.where(m > .5, 1, low), 'the same cushion; the scraps of the default cover under it taken out, so covers 2 and 3 lie clean beside it')


def jg_basket():
    """the default basket: the outline of the clean one of the boy's room (same product)"""
    c, a, S = now(JG, 'd-toy-basket')
    jc, ja, jS = now(JB, 'd-toy-basket')
    bottom = np.where(yy > 1424, np.clip((1 - np.hypot((xx - 913) / 140.5, (yy - 1424) / 67)) * 40 + .5, 0, 1), 1)
    ja = ja * bottom * np.where(yy > 1235, np.clip(138 - np.abs(xx - 913) + .5, 0, 1), 1)
    M = np.float32([[.982, 0, 1043 - .982 * 1053.5], [0, .985, 1130 - .985 * 1130 + JGY]])
    w, k = warp(jc, ja, M)
    q, o = lab(w), lab(c)
    z = (yy > 1260) & (yy < 1400) & (xx > 820) & (xx < 1000)
    w = bgr(q + np.median(o[z & (a > .95)], 0) - np.median(q[z & (k > .95)], 0))
    S = cv2.warpAffine(jS, M, (WD, H), borderValue=1)
    save(JG, 'f18b-toy-basket', w, k, np.where(k > .5, 1, S), 'the same basket without old cloth in the handles and beside it')


def nb_pillow2():
    c, a, S = now(NB, 'o2-pillowcase')
    edge = [[800, 700], [1100, 700], [1100, 960], [938, 960], [938, 924], [929, 917], [920, 902], [907, 882], [896, 856], [888, 844], [877, 818], [866, 797], [856, 782]]
    w = poly(edge, .6)
    a2 = a * (1 - w)
    keep = 1 - g(poly([[770, 690], [1330, 690], [1330, 1000], [1000, 1000], [930, 960], [850, 780], [770, 772]], 0), 3)
    pm = g((a2 > .5).astype(np.float32), 1)
    soft = 1 - .34 * g(cv2.warpAffine(pm, np.float32([[1, 0, 26], [0, 1, 4]]), (WD, H)), 14)
    S = clear_shadow(S, keep) * (keep + (1 - keep) * soft)
    save(NB, 'f18b-pillowcase~2', c, a2, np.where(a2 > .5, 1, S), 'the strip of the brown cushion and the scribbles on the wall taken out; a soft shadow of the pillow instead')


def ng_pillow2():
    c, a, S = now(NG, 'o2-pillowcase')
    keep = 1 - g(poly([[845, 690], [1330, 690], [1330, 935], [800, 990], [800, 800]], 0), 3)
    a2 = a * (1 - poly([[930, 700], [1100, 700], [1100, 960], [930, 960]], 0))
    pm = g((a2 > .5).astype(np.float32), 1)
    soft = 1 - .26 * g(cv2.warpAffine(pm, np.float32([[1, 0, 22], [0, 1, 5]]), (WD, H)), 13)
    S = clear_shadow(S, keep) * (keep + (1 - keep) * soft)
    save(NG, 'f18b-pillowcase~2', c, a2, np.where(a2 > .5, 1, S), 'the grey patch on the wall where the ruffled pillow lay taken out')


def ng_cushion2():
    c, a, S = now(NG, 'o2-cushions')
    body = poly([[1022, 600], [1270, 600], [1261, 690], [1254, 730], [1247, 780], [1240, 830], [1234, 860], [1233, 880], [1236, 893], [1240, 912], [1236, 926], [1215, 936], [1160, 926], [1098, 918], [1000, 908], [1000, 880]], .8)
    k = np.maximum(body, 1 - np.clip((yy - 700) / .01, 0, 1)) * (xx > 985)
    k = k * np.where((xx > 1215) & (yy > 690), np.clip((5 - g(lab(c)[..., 1], .9)) / 1.5, 0, 1), 1)            # the terry is neutral, the wall beside it is pink
    k = g(cv2.morphologyEx((k > .5).astype(np.uint8), cv2.MORPH_OPEN, el(9)).astype(np.float32), .7)
    m2 = a * k
    pm = g((m2 > .5).astype(np.float32), 1)
    w = 1 - .30 * g(poly([[1225, 690], [1262, 640], [1282, 690], [1300, 760], [1318, 850], [1334, 940], [1225, 940]], 0) * np.clip((yy - 600) / 200, 0, 1), 7) * np.clip((940 - yy) / 14, 0, 1)
    fl = 1 - .38 * g(cv2.warpAffine(pm, np.float32([[1, 0, 8], [0, 1, 9]]), (WD, H)), 6) * np.clip((yy - 880) / 30, 0, 1)
    z = g(poly([[900, 560], [1500, 560], [1500, 1060], [900, 1060]], 0), 3)
    S2 = np.minimum(clear_shadow(S, 1 - z), 1)
    S2 = np.minimum(S2, w) * fl
    save(NG, 'f18b-cushions~2', c, m2, np.where(m2 > .5, 1, S2), 'the piece of beige bedding under the cushion taken out; it stands on the cover of the bed')


def ng_spread():
    c, a, S = now(NG, 'd-bedspread')
    save(NG, 'f18b-bedspread', c, a * (1 - poly([[925, 860], [1000, 860], [1000, 903], [965, 906.5], [925, 914]], .5)), S, 'a scrap of the old pillow behind the doll taken out of the default cover')


RAIL = [[555, 1178], [640, 1207], [720, 1230], [853, 1263], [987, 1294], [1120, 1332], [1200, 1354], [1262, 1371], [1262, 1420], [555, 1300]]


def rail_of_default():
    """the side rail and the lower post as they stand under the default bedding: the plate below shows scraps of its own old bedding there"""
    c, a, _ = now(CB, 'd-bedding')
    return c, a * poly(RAIL, .8) * (xx > 1000)


def strip_by_post(c, a, ref, dark, noise):
    """the duvet between the cover and the foot post: folds and light of the default duvet (its stripes blurred out along the strip), colour and weave of this one"""
    dc, da, _ = now(CB, 'd-bedding')
    q, z = lab(near(dc, da)), poly([[1150, 1040], [1241, 1040], [1240, 1125], [1247, 1136], [1246, 1160], [1254, 1195], [1251, 1215], [1262, 1246], [1262, 1371], [1200, 1354], [1150, 1341]], .5)
    w = np.float32((z > .5) & (da > .97))
    v = lambda x: cv2.sepFilter2D(np.float32(x), -1, np.float32([.25, .5, .25]), np.float32(cv2.getGaussianKernel(61, 11)))  # noqa: E731
    t = med(c, ref)
    vw = v(w)
    L = v(q[..., 0] * w) / np.maximum(vw, 1e-3)
    L = near(np.dstack([L] * 3), (vw > .15).astype(np.float32))[..., 0]
    print('cloth', t)
    L = np.clip((L - np.median(L[z > .9])) * .6, -11, 7)
    L = cv2.GaussianBlur(L, (0, 0), 1.5) + t[0] - dark - 7 * np.clip((yy - 1200) / 160, 0, 1)
    t[2] += 2
    r = np.random.default_rng(3).normal(0, 1, (H, WD))
    hp = cv2.GaussianBlur(r, (0, 0), sigmaX=2.6, sigmaY=.7) * 2.7 + cv2.GaussianBlur(r[::-1], (0, 0), sigmaX=.7, sigmaY=2.6) * 2.7
    return bgr(np.dstack([L + noise * hp, np.full_like(L, t[1]), np.full_like(L, t[2])])), z


def under(c, a, S):
    rc, ra = rail_of_default()
    m = np.clip(ra - a, 0, 1)
    o = np.where((ra > a)[..., None], rc, c)
    al = np.maximum(a, ra)
    return o, al, np.where(al > .5, 1, clear_shadow(S, 1 - g(m, 3)))


def cb_bedding():
    c, a, S = now(CB, 'o3-bedding')
    f, z = strip_by_post(c, a, (a > .95) & (xx > 640) & (xx < 760) & (yy > 1040) & (yy < 1130), 0, .8)
    k = z[..., None] * np.clip((xx - 1165) / 25, 0, 1)[..., None]
    al = np.where((xx > 1165) & (xx < 1262), z, a)
    save(CB, 'f18b-bedding', *under(c * (1 - k) + f * k, al, S), 'the grey patch beside the post is linen with folds and a weave down to its hem; the rail under it is the clean one of the default bed')


def cb_bedding2():
    c, a, S = now(CB, 'o2-bedding')
    a = a * (1 - poly([[1160, 880], [1440, 880], [1440, 985], [1415, 985], [1285, 1062], [1248, 1062], [1248, 1000], [1160, 975]], .7))
    a = a * (1 - poly([[765, 1262], [800, 1262], [800, 1300], [765, 1300]], .3))
    f, z = strip_by_post(c, a, (a > .95) & (xx > 640) & (xx < 760) & (yy > 1040) & (yy < 1130), 5, .6)
    z = z * (xx > 1160)
    # under the covers the duvet runs on, so a cover of another outline shows no hole
    m = poly([[690, 960], [1000, 935], [1160, 945], [1238, 1000], [1238, 1330], [1000, 1290], [790, 1235], [740, 1205]], 1)
    a0 = cv2.erode((a > .97).astype(np.uint8), el(9)).astype(np.float32)
    sure = a0 * (xx < 1150)
    lq = lab(near(c, sure, .5, 8))
    r = np.random.default_rng(4).normal(0, 1, (H, WD))
    u = bgr(np.dstack([np.minimum(g(lq[..., 0], 6), 88) + cv2.GaussianBlur(r, (0, 0), sigmaX=2.2, sigmaY=.7) * 2.2, g(lq[..., 1], 6), g(lq[..., 2], 6)]))
    h = g(m * (1 - sure), 1.5)[..., None]
    c, a = c * (1 - h) + u * h, np.maximum(a, m)
    k = (z * np.clip((xx - 1165) / 25, 0, 1))[..., None]
    save(CB, 'f18b-bedding~2', *under(c * (1 - k) + f * k, np.maximum(a, z), S), 'the white line on the wall behind the cover taken out; the duvet beside the post closed; the clean rail under the hem')


def cb_pillow2():
    c, a, S = now(CB, 'o2-pillowcase')
    P = lambda q: [(420 + x / 1.59, 740 + (y - 1006) / 1.59) for x, y in q]  # noqa: E731
    right = poly(P([[374, 1108], [640, 1098], [780, 1050], [800, 1070], [890, 1300], [640, 1330], [462, 1372], [452, 1368], [436, 1300], [420, 1210], [398, 1150]]), .6) * a
    d = np.float32([[1, 0, -188.5], [0, 1, 0]])
    w, k = warp(c, right, d)
    top = np.maximum(right, a * poly(P([[372, 1000], [640, 1000], [640, 1108], [372, 1110]]), .3))
    left = a * poly(P([[30, 1070], [205, 1070], [214, 1130], [150, 1230], [150, 1262], [205, 1300], [205, 1360], [178, 1390], [170, 1450], [30, 1450]]), 1.5)
    k = k * (1 - top)
    keep = np.clip(g(left, 2.5) * 1.0, 0, 1) * (cv2.erode((a > .97).astype(np.uint8), el(7)) > 0)
    keep = np.maximum(g(np.float32(keep), 1.2), top) * (a > 0)
    m = (k * (1 - keep))[..., None]
    sh = 1 - .45 * g(cv2.warpAffine(right, np.float32([[1, 0, -8], [0, 1, 3]]), (WD, H)), 6)                 # the right pillow leans on it
    o = c * (1 - m) + w * sh[..., None] * m
    al = np.maximum(a, k)
    al = al * (1 - poly([[400, 700], [700, 700], [640, 752], [400, 752]], .3) * (1 - k))
    al = al * (1 - poly(P([[130, 1040], [372, 1040], [372, 1096], [330, 1100], [216, 1104], [170, 1090], [130, 1083]]), .5))
    S = clear_shadow(S, 1 - g(poly(P([[200, 990], [385, 990], [385, 1110], [200, 1110]]), 0), 4))
    save(CB, 'f18b-pillowcase~2', o, al, np.where((al > .5) & (a < .5), 1, S), 'the left pillow whole behind the toy, from the right one of the same pair')


def cg_bedding2():
    c, a, S = now(CG, 'o2-bedding')
    bc, ba, _ = now(CG, 'o3-bedding')
    o2 = lab(c)
    ref = (a > .97) & (xx > 590) & (xx < 720) & (yy > 960) & (yy < 1130)
    t = np.percentile(o2[ref], 60, 0)
    lo = g(lab(near(bc, ba))[..., 0], 9)
    z = (ba > .9) & (xx > 800) & (xx < 1150) & (yy > 900) & (yy < 1050)
    L = t[0] + (lo - np.median(lo[z])) * .7
    rng = np.random.default_rng(7)
    weave = g(rng.normal(0, 1, (H, WD)), .8) * 1.2
    f = np.dstack([np.clip(L, t[0] - 9, 91) + weave, np.full_like(L, t[1]), np.full_like(L, t[2])])
    # the sprigs: what differs from the plain cream in the turned part, laid out on the bed, flatter with the view
    base = np.dstack([cv2.medianBlur(np.uint8(np.clip(o2[..., i] + 100, 0, 255)), 61).astype(np.float32) - 100 for i in range(3)])
    d = o2 - base
    spr = np.clip((-d[..., 2] - 3) / 4, 0, 1)
    sm = cv2.dilate(spr, el(3))
    n_, l_, st, ce = cv2.connectedComponentsWithStats((cv2.dilate((spr > .3).astype(np.uint8), el(15)) * (cv2.erode((a > .97).astype(np.uint8), el(9)) > 0) * ((yy > 930) & (yy < 1150))).astype(np.uint8))
    S_ = [i for i in range(1, n_) if 900 < st[i, 4] < 6000 and st[i, 1] > 1000 and st[i, 2] < 90 and st[i, 3] < 90]
    print('sprigs', [st[i].tolist() for i in S_])
    k = 0
    for r, y0 in enumerate((886, 918, 952, 988, 1026)):
        for x0 in np.arange(780 + 37 * (r % 2), 1300, 74):
            i = S_[k % len(S_)]
            k += 1
            cx, cy = ce[i]
            sx, sy = .72, .46
            tx, ty = x0 + rng.uniform(-9, 9), y0 + rng.uniform(-5, 5)
            M = np.float32([[sx, 0, tx - sx * cx], [0, sy, ty - sy * cy]])
            blob = ((l_ == i) * sm).astype(np.float32)
            f += cv2.warpAffine(d * blob[..., None], M, (WD, H), flags=cv2.INTER_AREA) * .95
    f = bgr(f)
    # the turned part stays as it was drawn, without its burnt rim
    keep = poly([[400, 800], [640, 800], [690, 930], [745, 925], [800, 912], [812, 935], [782, 975], [775, 1040], [790, 1110], [770, 1180], [765, 1330], [400, 1330]], 0)
    burn = np.clip((g(o2[..., 0], 2) - 92.5) / 2, 0, 1)
    k = g(np.float32(keep > .5), 7) * (1 - g(burn, 3) * (xx > 760)) * (cv2.erode((a > .97).astype(np.uint8), el(5)) > 0)
    k = np.where((xx < 640) | (yy > 1130), (a > 0).astype(np.float32), g(k, 1.5))[..., None]
    body = ba * poly([[640, 860], [1300, 860], [1300, 1330], [1000, 1300], [800, 1236], [745, 1200], [740, 1000], [640, 1000]], .8)
    left = a * poly([[400, 800], [838, 800], [812, 1000], [800, 1110], [775, 1190], [772, 1330], [400, 1330]], .8)
    o = f * (1 - k) + c * k
    al = np.maximum(left, body)
    save(CG, 'f18b-bedding~2', o, al, np.where(al > .5, 1, clear_shadow(S, (yy > 1150).astype(np.float32))), 'the flowered bedding runs on whole under the cushion and to the wall; the loose piece and the burnt rim gone')


def cg_cushion2():
    c, a, S = now(CG, 'o2-cushions')
    n_, l_, st, _ = cv2.connectedComponentsWithStats((a > .3).astype(np.uint8))
    i = 1 + np.argmax(st[1:, 4])
    k = g(cv2.dilate((l_ == i).astype(np.uint8), el(5)).astype(np.float32), .5)
    print('pieces', st[1:].tolist())
    save(CG, 'f18b-cushions~2', c, a * k, clear_shadow(S, 1 - g(cv2.dilate(((l_ > 0) & (l_ != i)).astype(np.uint8), el(13)).astype(np.float32), 2)), 'loose scraps on the pillow taken out')


def cg_pillow2():
    c, a, S = now(CG, 'o2-pillowcase')
    a2 = a * (1 - poly([[700, 1000], [800, 1000], [800, 1100], [700, 1100]], 0))
    a2 = a2 * (1 - np.clip((lab(c)[..., 0] - 84) / 3, 0, 1) * (yy > 960) * (xx > 520)) * (1 - poly([[935, 877], [1100, 877], [1100, 1000], [935, 1000]], 1))
    m = poly([[552, 779], [600, 774], [660, 766], [668, 860], [656, 966], [610, 976], [556, 984], [545, 900]], 0)
    h = np.clip(m * (1 - (a2 > .97)), 0, 1)
    a0 = cv2.erode((a2 > .97).astype(np.uint8), el(5)).astype(np.float32)
    h = np.maximum(h, m * (1 - a0))
    donor = cv2.warpAffine(near(c, a0), np.float32([[1, 0, -200], [0, 1, 32]]), (WD, H))
    sure = a0 * (1 - m * (1 - a0))
    lc, ld = lab(near(c, sure, .5, 6)), lab(donor)
    f = bgr(g(lc, 9) + (ld - g(ld, 9)))
    k = g(h, 1.2)[..., None]
    save(CG, 'f18b-pillowcase~2', c * (1 - k) + f * k, np.maximum(a2, h), np.where(h > .5, 1, S), 'the left pillow whole behind the toy')


def cw_cup():
    """the cup of the boho study (same SKU, eye level of a desk) on the tray of this desk, 8 x 10 cm by the size of the cup that stands there"""
    n = 'modern-country-work-W0'
    c, a, _ = now('boho-work-W0', 'd-desk-organizer')
    body = np.zeros((H * 8, 400), np.uint8)               # the whole cup: the layer of the boho study stops 2 px short on the right
    e = lambda y, rx, ry: cv2.ellipse(body, (int((1141.6 - 1120) * 8), int(y * 8)), (int(rx * 8), int(ry * 8)), 0, 0, 360, 255, -1)  # noqa: E731
    e(854.3, 19.6, 4.9), e(904.2, 19, 4.2)
    cv2.fillPoly(body, [np.int32(np.float32([[1122, 854.3], [1161.2, 854.3], [1160.6, 904.2], [1122.6, 904.2]]) * 8 - [1120 * 8, 0])], 255)
    K = np.zeros((H, WD), np.float32)
    K[:, 1120:1170] = cv2.resize(body, (50, H), interpolation=cv2.INTER_AREA) / 255
    inner = a * (xx > 1123) * (xx < 1158) * (yy < 906) * (yy > 851)
    c = cv2.remap(near(c, inner, .97, 1), np.float32(1140.6 + (xx - 1141.6) * 17.3 / 19.6), yy, cv2.INTER_CUBIC)
    a = K
    sx, sy = 54 / 39, 69 / 61
    M = np.float32([[sx, 0, 1070.5 - sx * 1141], [0, sy, 910.5 - sy * 909.5]])
    w, k = warp(c, a, M)
    q = lab(w)
    q = np.dstack([q[..., 0] * .88 + 15 - 5 * np.clip((xx - 1076) / 22, 0, 1), q[..., 1] * .6, q[..., 2] * .72])
    blur = lambda v, s_: g(v, s_)  # noqa: E731
    q[..., 0] += .35 * (q[..., 0] - blur(q[..., 0], 1.4))
    foot = poly(smooth([[1044, 903], [1052, 909], [1071, 912.5], [1090, 909], [1097, 903], [1086, 899], [1056, 899]], 8), 0)
    S = (1 - .5 * g(cv2.warpAffine(foot, np.float32([[1, 0, 2], [0, 1, 1]]), (WD, H)), 2.2)) * (1 - .28 * g(cv2.warpAffine(foot, np.float32([[1, 0, 11], [0, 1, 0]]), (WD, H)), 6))
    save(n, 'f18b-desk-organizer~3', bgr(q), k, np.where(k > .5, 1, S), 'the cup of the boho study, same SKU, open rim and stepped weave, on this tray at 8 x 10 cm')


if __name__ == '__main__':
    for k in sys.argv[1:] or [k for k, v in list(globals().items()) if callable(v) and k[:3] in ('jb_', 'jg_', 'nb_', 'ng_', 'cb_', 'cg_', 'cw_')]:
        globals()[k]()
        print(k, flush=True)
