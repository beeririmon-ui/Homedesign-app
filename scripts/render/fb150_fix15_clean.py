"""fb150_fix15_clean.py [name ..] ($0): published layers that carry a piece of the wall, of the bed or of a neighbour. The piece leaves the layer; the shadow on it goes to the shadow layer as one
soft shadow (the layer over what is under it), so the options beside it show no ghost. Writes $HD_SCRATCH/fb148/<n>/<step>/."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb150_w21_lib as Q  # noqa: E402
from fb150_fix15_lib import H, WD, save  # noqa: E402


def poly(P, s=1.):
    m = cv2.fillPoly(np.zeros((H, WD), np.uint8), [np.int32(np.float32(P))], 255)
    return cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), s)


def right_of(line, x1, s=.7):
    return poly(line + [[x1, line[-1][1]], [x1, line[0][1]]], s)


def under(n, step):
    im = Q.room(n, upto=Q.slot_of(n, step), light=False).astype(np.float32)
    return im


def load(n, s):
    L, S = Q.img(n, s).astype(np.float32), Q.img(n, s, 'shadow').astype(np.float32) / 255
    return L, S


def join(L, S, U, m, smooth, sig=4):
    """m: scrap (1 = out of the layer); smooth: where the joined shadow is made soft"""
    a = L[..., 3] / 255
    lum = lambda i: i @ np.float32([.11, .59, .30])
    r = np.clip(lum(cv2.GaussianBlur(L[..., :3], (0, 0), 1.2)) / np.maximum(lum(cv2.GaussianBlur(U, (0, 0), 1.2)), 4), 0, 1)
    sc = m * a
    T = np.where((sc > .5), r, S)
    # px that belong to the piece itself do not count in the smoothing
    ok = ((a * (1 - m) < .05) & ((sc > .9) | (sc < .02))).astype(np.float32)
    b = cv2.GaussianBlur(T * ok, (0, 0), sig) / np.maximum(cv2.GaussianBlur(ok, (0, 0), sig), 1e-3)
    b = np.where(cv2.GaussianBlur(ok, (0, 0), sig) > .01, b, T)
    T = T * (1 - smooth) + b * smooth
    L = L.copy()
    L[..., 3] = a * (1 - m)
    return L, np.clip(T, 0, 1)


def pillow():
    n, s = 'nordic-girl-K-girl', 'o2-pillowcase'
    L, S = load(n, s)
    line = [[491, 850], [494, 856], [498.5, 866], [499.5, 880], [503, 892], [508, 902], [514, 911], [517, 925], [519, 936], [522, 948], [526, 957], [529.5, 967], [531, 975], [532, 984], [534, 992], [534, 1006]]
    m = poly(line + [[425, 1006], [425, 850]], .7)
    U = under(n, s)
    sm = poly([[405, 835], [540, 835], [540, 1000], [405, 1000]], 5)
    L, S = join(L, S, U, m, sm, 5)
    save(n, s, L, S, dict(method='the piece of headboard and sheet out of the cloth layer, one shadow in the shadow layer'))


def doll():
    n, s = 'mediterranean-girl-K-girl', 'o2-doll'
    L, S = load(n, s)
    line = [[1990, 712], [1993.5, 720], [1997, 733], [2000, 744], [2005, 754], [2010, 765], [2014, 776], [2017.5, 786], [2019.5, 793], [2023.5, 801], [2021.5, 807], [2016, 811], [2012, 813], [2012.5, 822], [2010.5, 829], [2004, 830.5], [1998, 830.5], [2000, 840], [2003, 852], [2005, 861], [1996, 866], [1986, 870], [1984, 882]]
    m = right_of(line, 2095)
    U = under(n, s)
    S = S.copy()
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    L, S = join(L, S, U, m, 0 * S, 5)
    # the default bookend begins at x 2066: what the old edit left there goes, the shadow of the doll fades out by itself
    f = np.clip((2070 - xx) / 14, 0, 1) * 1.
    far = (yy > 770) & (xx > 2030)
    S = np.where(far, 1 - (1 - S) * cv2.GaussianBlur(f, (0, 0), 2), S)
    S = np.where((xx > 2076) & (yy > 760) & (xx < 2330), 1, S)
    sm = poly([[2018, 700], [2100, 700], [2100, 880], [2018, 880]], 4)
    b = cv2.GaussianBlur(S.astype(np.float32), (0, 0), 3.5)
    S = S * (1 - sm) + b * sm
    save(n, s, L, S, dict(method='wall and the outline of the default bookend out of the layer; the shadow of the doll in the shadow layer'))


def bedding():
    n, s = 'boho-girl-K-girl', 'd-bedding'
    L, S = load(n, s)
    k, l_, t, _ = cv2.connectedComponentsWithStats((L[..., 3] > 3).astype(np.uint8))
    big = 1 + t[1:, 4].argmax()
    for i in range(1, k):
        if i != big and t[i, 1] < 860:
            print('out', t[i])
            L[..., 3][l_ == i] = 0
            x, y, w, h = t[i, :4]
            S[max(y - 3, 0):y + h + 3, max(x - 3, 0):x + w + 3] = np.maximum(S[max(y - 3, 0):y + h + 3, max(x - 3, 0):x + w + 3], .97)
    save(n, s, np.dstack([L[..., :3], L[..., 3] / 255]), S, dict(method='loose pieces of wall out of the layer'))


def boxes():
    """the two lidded boxes carried the wall, the old bookends, the foot of the vase and the rim of the old bowl"""
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    for n, line, sh, k, bl, y1 in (('japandi-work-W0', [[1255.5, 282], [1256.8, 290], [1257, 414], [1257, 430]], [[1250, 303], [1290, 312], [1330, 335], [1352, 368], [1362, 417], [1250, 417]], .30, 9, 416.5),
                                   ('modern-country-work-W0', [[1603, 240], [1608, 283], [1615, 291], [1621, 304], [1624, 318], [1623.6, 360], [1622, 400], [1619, 411], [1616, 416], [1614, 440]], [[1606, 290], [1640, 305], [1680, 332], [1700, 360], [1706, 418], [1606, 418]], .20, 9, 417.5)):
        s = 'o2-shelf-boxes'
        L, S = load(n, s)
        m = right_of(line, 1900, .7)
        L[..., 3] = L[..., 3] / 255 * (1 - m)
        w = poly(sh, bl) * k * np.clip(y1 - yy, 0, 1)
        x0 = line[1][0]
        w = np.maximum(w, .45 * cv2.GaussianBlur(((xx > x0 - 30) & (xx < x0 + 18) & (np.abs(yy - y1 + 1) < 1.5)).astype(np.float32), (0, 0), 1.2))
        S = np.where(xx > x0 - 2, 1 - w, S)
        save(n, s, L, S, dict(method='wall, old bookends, vase foot and bowl rim out of the layer; one soft shadow on the wall'))


if __name__ == '__main__':
    for a in sys.argv[1:] or ['pillow', 'doll', 'bedding', 'boxes']:
        globals()[a]()
