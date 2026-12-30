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


def toys():
    n, z = 'modern-country-boy-K-boy', 2.1375
    R = [(352,64),(335,90),(337,130),(355,190),(375,235),(383,262),(350,275),(332,310),(328,350),(332,385),(345,405),(335,420),(330,445),(336,470),(318,500),(290,550),(265,600),(240,630),(240,655),(265,665),(275,690),(255,700),(170,740),(145,745),(135,710),(110,680),(75,685),(58,715),(62,760),(90,810),(120,812),(185,785),(185,810),(205,845),(240,853),(262,830),(262,790),(330,765),(400,745),(440,755),(470,752),(490,720),(500,725),(520,738),(533,732),(532,690),(525,600),(508,530),(495,480),(490,445),(470,425),(462,410),(480,370),(484,330),(470,290),(450,272),(455,260),(490,215),(520,150),(527,95),(515,75),(480,85),(450,125),(430,190),(428,245),(412,250),(408,180),(395,115),(375,75)]
    T = [(1102,215),(1130,193),(1165,200),(1230,192),(1290,198),(1330,193),(1365,215),(1375,250),(1350,290),(1345,340),(1325,385),(1350,405),(1390,455),(1407,520),(1400,580),(1370,605),(1348,600),(1352,660),(1348,728),(1255,790),(1225,770),(1222,730),(1222,640),(1215,700),(1215,740),(1195,765),(1140,775),(1095,755),(1080,715),(1100,680),(1118,660),(1128,610),(1135,560),(1080,570),(1045,560),(1038,520),(1060,470),(1110,425),(1150,400),(1145,380),(1125,340),(1120,290),(1102,255)]
    for s, P, o in (('o2-soft-toy', R, 0), ('d-soft-toy', T, 859)):
        L, S = img(n, s).astype(np.float32).copy(), img(n, s, 'shadow').astype(np.float32) / 255
        P = [((x - o) / z + 430, y / z + 650) for x, y in P]
        m = cv2.GaussianBlur(cv2.GaussianBlur(poly(P).astype(np.float32), (0, 0), 1.2), (0, 0), .8)
        m = np.clip((m - .5) * 2 + .5, 0, 1)
        was = (L[..., 3] > 100) & (m < .3)
        yy = np.mgrid[0:H, 0:WD][0]
        S = np.where(was & (yy > 960), np.minimum(S, .72), S)            # what lay under the legs was their shadow on the sheet
        gone = cv2.dilate((was & (yy <= 960)).astype(np.uint8), np.ones((7, 7), np.uint8))
        S = np.where(gone > 0, cv2.inpaint((S * 255).astype(np.uint8), gone, 5, cv2.INPAINT_TELEA) / 255., S)
        S = np.where(cv2.dilate(was.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0, cv2.GaussianBlur(S.astype(np.float32), (0, 0), 4), S)
        save(n, s, np.dstack([L[..., :3], L[..., 3] / 255 * m]), S, 'fb150_w21_neigh.py', dict(method='scraps of the old pillows round the toy taken out'))


def basket():
    n, s, z = 'boho-work-W0', 'd-planter', 2.1375
    f = lambda P: [((x - 1717) / z + 400, y / z + 1150) for x, y in P]  # noqa: E731
    L, S = img(n, s).astype(np.float32).copy(), img(n, s, 'shadow').astype(np.float32) / 255
    out = poly(f([(1770, 90), (2035, 90), (2035, 186), (1990, 197), (1960, 202), (1900, 225), (1872, 243), (1864, 290), (1846, 380), (1832, 440), (1794, 480), (1782, 525), (1770, 525)])).astype(np.uint8)
    rope = np.zeros((H * 4, WD * 4), np.uint8)
    cv2.polylines(rope, [np.int32(np.float32(f([(1868, 236), (1845, 195), (1815, 150), (1812, 135), (1830, 126), (1868, 134), (1905, 158), (1945, 196), (1975, 235), (1992, 280)])) * 4)], False, 255, 34)
    rope = cv2.resize(rope, (WD, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    k = np.maximum(1 - cv2.GaussianBlur(out.astype(np.float32), (0, 0), .8), rope)
    save(n, s, np.dstack([L[..., :3], L[..., 3] / 255 * k]), S, 'fb150_w21_neigh.py', dict(method='the old bamboo blind in and beside the handle taken out'))


if __name__ == '__main__':
    for k in sys.argv[1:] or ('plant', 'pillows', 'toys', 'basket'):
        globals()[k]()
