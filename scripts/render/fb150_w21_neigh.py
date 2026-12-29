"""fb150_w21_neigh.py ($0): neighbour layers that carried pieces of the old curtain or window (QA round 16): boho bath B2 floor-planter, nordic girl pillowcases (default and option 2)"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_w21_curt import poly  # noqa: E402
from fb150_w21_lib import H, WD  # noqa: E402
from fb150_w21_solids import save  # noqa: E402


def img(n, s, k='layer'):
    import json
    from fb150_w21_lib import REPO, man, mpath, rfile
    m = json.load(open(mpath(n), encoding='utf-8'))
    m['dir'] = os.path.dirname(mpath(n))
    r = next(q for q in [*m['layers'], *(x for w in m['wheels'].values() for x in w)] if (q.get('step') or 'pub-' + q['slot']) == s)
    p = r['fix']['previous'][k] if (r.get('fix') or {}).get('by', '').endswith('fb150_w21_neigh.py') else r[k]
    f = rfile(man(n), dict(r, **{k: p}, manifest=r.get('manifest') or SRC.get((n, s))), k)
    I = cv2.imread(f, -1)
    return I if k == 'layer' or I.ndim == 2 else I[..., 0]


SRC = {('nordic-girl-K-girl', 'pub-pillowcase'): 'assets/renders/girl/nordic/fb130-2026-12-20/manifest-wheels-fb130-K-girl.json'}


def plant():
    n, s = 'boho-bath-B2', 'p-floor-planter'
    L, S = img(n, s).astype(np.float32).copy(), img(n, s, 'shadow').astype(np.float32) / 255
    lb = cv2.cvtColor(L[..., :3] / 255, cv2.COLOR_BGR2LAB)
    leaf = np.clip((1.5 - lb[..., 1]) / 5, 0, 1)
    pot = cv2.GaussianBlur(poly([[162, 1303], [180, 1300], [330, 1300], [337, 1310], [352, 1370], [358, 1420], [352, 1470], [340, 1498], [322, 1509], [185, 1509], [168, 1492], [155, 1450], [152, 1400], [156, 1345]]).astype(np.float32), (0, 0), .8)
    low = lb[..., 0] < 24                                             # the dark soil and the gaps between the stems over the rim
    soil = poly([[180, 1260], [330, 1255], [338, 1308], [175, 1310]]) & low
    a = np.maximum.reduce([leaf, pot, cv2.GaussianBlur(soil.astype(np.float32), (0, 0), .8)])
    c = L[..., :3]
    f = (leaf > .9).astype(np.float32)                                # an edge pixel takes the colour of the leaf beside it, not of the old cloth
    w = cv2.GaussianBlur(f, (0, 0), 2)[..., None]
    fill = cv2.GaussianBlur(c * f[..., None], (0, 0), 2) / np.maximum(w, 1e-3)
    e = ((leaf < .9) & (pot < .5) & ~soil & (w[..., 0] > .02))[..., None]
    c = np.where(e, fill, c)
    from fb150_w21_lib import plate
    A0 = L[..., 3] / 255
    P = plate(n).astype(np.float32).mean(2) + 1
    yy = np.mgrid[0:H, 0:WD][0]
    was = cv2.GaussianBlur((A0 > .6).astype(np.float32) * np.clip(1 - a, 0, 1) * (yy > 1440), (0, 0), 1.5)      # the floor shadow that lay in the layer goes where it belongs
    r = cv2.GaussianBlur(np.clip(img(n, s)[..., :3].astype(np.float32).mean(2) / P, .25, 1), (0, 0), 3)
    S = cv2.GaussianBlur(np.where(was > .02, np.minimum(S, 1 - was + was * r), S), (0, 0), 1.2)
    save(n, s, np.dstack([c, np.minimum(a, L[..., 3] / 255)]), S, 'fb150_w21_neigh.py', dict(method='the old curtain between the leaves taken out'))


def pillows():
    n = 'nordic-girl-K-girl'
    for s, P in (('pub-pillowcase', [[440, 775], [447, 752], [470, 739], [505, 737], [530, 748], [560, 757], [585, 757], [625, 760], [655, 755], [675, 744], [700, 747], [740, 743], [770, 730], [800, 728], [822, 745], [835, 775], [960, 780], [960, 1010], [500, 1010], [505, 885], [489, 868], [470, 830], [452, 795]]),
                 ('o2-pillowcase', [[452, 752], [460, 749], [560, 757], [640, 757], [700, 750], [755, 738], [765, 741], [780, 775], [848, 768], [853, 780], [845, 830], [960, 900], [960, 1010], [440, 1010], [440, 976], [485, 970], [485, 880], [492, 870]])):
        L, S = img(n, s).astype(np.float32).copy(), img(n, s, 'shadow').astype(np.float32) / 255
        m = cv2.GaussianBlur(poly(P).astype(np.float32), (0, 0), .9)
        gone = cv2.dilate(((L[..., 3] > 8) & (m < .5)).astype(np.uint8), np.ones((9, 9), np.uint8))          # where a scrap lay the shadow had a hole: closed from round it
        S = np.where(gone > 0, cv2.GaussianBlur(cv2.inpaint((S * 255).astype(np.uint8), gone, 7, cv2.INPAINT_TELEA).astype(np.float32) / 255, (0, 0), 2), S)
        save(n, s, np.dstack([L[..., :3], L[..., 3] / 255 * m]), S, 'fb150_w21_neigh.py', dict(method='scraps of the old window round the pillows taken out'))


if __name__ == '__main__':
    for k in sys.argv[1:] or ('plant', 'pillows'):
        globals()[k]()
