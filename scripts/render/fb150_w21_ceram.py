"""fb150_w21_ceram.py ($0, FB157): the clay pitcher and jar on the left shelf of the four kitchen frames. One clean cut by hand (the published layers carry a patch of wall) from our boho D2 layer:
both mouths closed (the shelf is over the horizon), the feet on the top edge of the board, along its slope, a contact line and the shadow on the wall."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_w21_lib import H, WD  # noqa: E402
from fb150_w21_mat import spline  # noqa: E402
from fb150_w21_relayer import source  # noqa: E402
from fb150_w21_solids import save  # noqa: E402

M1, M2, B1, B2 = 'mediterranean-kitchen-D1', 'mediterranean-kitchen-D2', 'boho-kitchen-D1', 'boho-kitchen-D2'
ST = 'd-open-shelf-ceramics'
PIT = [[441.3, 365.6], [443.5, 363.2], [448, 362.8], [453, 364.1], [461, 364.7], [469.2, 364.3], [468.6, 366.2], [466.3, 369.8], [465, 374], [464.8, 379], [466, 384], [470, 389.5], [475, 394.5], [479.5, 399.5], [482.3, 405], [483.6, 413],
       [483.7, 421], [483.2, 430], [482.2, 438], [480.3, 446], [477.6, 454], [474.6, 462], [471.2, 469], [470, 473.5], [469.4, 476.4], [444.6, 476.4], [442.4, 472], [439.3, 465], [435.4, 455], [432.4, 446], [430, 437], [428.8, 427], [428.5, 417],
       [429.3, 409], [431, 402], [434.5, 396], [439.4, 391], [444.4, 387.4], [447, 383], [447.8, 377.5], [447.2, 372], [445, 368.9], [442.4, 367.2]]
GRIP = [[465.5, 374], [469, 370.8], [473, 370], [478, 369.7], [481.3, 371.5], [483.6, 376], [484.5, 382], [484.5, 392], [484, 400], [483.4, 405.5], [481.5, 401.5], [481.2, 396], [481.8, 391], [482, 385], [481.3, 379], [479.4, 374.6], [476, 372.7], [471, 372.8],
        [468, 375.8], [467, 380.5], [464.5, 380]]
JAR = [[503.6, 410.6], [510, 411.1], [522, 411.5], [535, 411], [542, 410.6], [542.6, 413], [542.4, 416], [544, 419], [545, 421.8], [548.7, 426], [551.7, 431], [553.6, 438], [554.1, 445], [553.1, 453], [549.6, 461], [545.6, 466.5], [540.8, 471], [539.8, 473.5],
       [539.4, 476.4], [506.4, 476.4], [505.4, 473.5], [500, 466.5], [495.5, 460], [492.6, 452.5], [491.3, 445], [491.6, 437], [493.1, 431], [496.5, 425.3], [501.4, 420.8], [501.8, 418], [503.4, 415]]
# frame -> scale, x of the pitcher foot, dL, db, light side of the wall shadow; the top edge of the board
PUT = {M1: (.93, 1508, 3, -2, 13), M2: (.95, 312, -5, 0, 10), B1: (.955, 1473, -3, 0, 13), B2: (1, 456, 0, 0, 11)}
EDGE = {M1: (1460, 504.6, 1620, 493.8), M2: (240, 547, 440, 547), B1: (1420, 496.3, 1590, 485.4), B2: (400, 475.3, 580, 475.3)}
FEET = ((444, 470), (506, 540))


def cut():
    Q, x0, y0 = 8, 420, 350
    m = np.zeros((135 * Q, 145 * Q), np.uint8)
    for P in (PIT, GRIP, JAR):
        cv2.fillPoly(m, [np.int32((np.float32(P) - (x0, y0) + .5) * Q)], 255)
    m = cv2.GaussianBlur(m, (0, 0), Q * .9)                 # corners of the outline go round
    m = cv2.GaussianBlur((m > 127).astype(np.float32), (0, 0), Q * .45)
    a = np.zeros((H, WD), np.float32)
    a[y0:y0 + 135, x0:x0 + 145] = cv2.resize(m, (145, 135), interpolation=cv2.INTER_AREA)
    L = source(B2, ST, 'layer').astype(np.float32)
    ok = ((cv2.erode((a > .9).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & (L[..., 3] > 240)).astype(np.uint8)
    r = (slice(y0 - 5, y0 + 140), slice(x0 - 5, x0 + 150))
    c = L[..., :3].astype(np.uint8)
    c[r] = cv2.inpaint(c[r], 1 - ok[r], 3, cv2.INPAINT_TELEA)         # the rim takes the colour from inside, not from the wall
    c = c.astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    mir = cv2.remap(c, 2 * 523 - xx, yy, cv2.INTER_LINEAR)             # the right half of the jar's foot was a black blob: the left half, a little darker
    w = cv2.GaussianBlur(((xx > 524) & (xx < 548) & (yy > 470.5) & (yy < 480)).astype(np.float32), (0, 0), 1.6)[..., None]
    c = c * (1 - w) + mir * .80 * w
    return c, a


if __name__ == '__main__':
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    C, A = cut()
    for n, (k, X1, dL, db, ox) in PUT.items():
        x0, y0, x1, y1 = EDGE[n]
        m = (y1 - y0) / (x1 - x0)
        ed = y0 + (xx - x0) * m
        X, Y = 457, 475.8
        M = np.float32([[k, 0, X1 - k * X], [m * k, k, y0 + (X1 - x0) * m + .4 - k * Y - m * k * X]])
        P = cv2.warpAffine(np.dstack([C * A[..., None], A]), M, (WD, H), flags=cv2.INTER_CUBIC if k != 1 else cv2.INTER_LINEAR)
        a = P[..., 3].clip(0, 1)
        c = np.clip(P[..., :3] / np.maximum(a, 1e-3)[..., None] / 255, 0, 1)
        lab = cv2.cvtColor(c.astype(np.float32), cv2.COLOR_BGR2LAB) + np.float32([dL, 0, db])
        c = np.clip(cv2.cvtColor(lab, cv2.COLOR_LAB2BGR) * 255, 0, 255)
        a = a * np.clip(ed - yy + .5, 0, 1)
        w = np.clip(ed - yy - .5, 0, 1)
        S = np.ones((H, WD), np.float32)
        for dx, dy, bl, kk in ((ox, 6, 7, .38), (ox * .4, 3, 3, .22)):
            S *= 1 - kk * cv2.GaussianBlur(cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (WD, H)), (0, 0), bl) * w
        for f0, f1 in FEET:
            a0, a1 = k * f0 + X1 - k * X, k * f1 + X1 - k * X
            e = ((xx > a0 - 1) & (xx < a1 + 1) & (yy > ed - 1.4) & (yy < ed + 1.4)).astype(np.float32)
            S *= 1 - .5 * cv2.GaussianBlur(e, (0, 0), 1.0)
            c *= (1 - .35 * np.clip(1 - (ed - yy) / 4, 0, 1) ** 2 * ((xx > a0 - 6) & (xx < a1 + 6)))[..., None]
        save(n, ST, np.dstack([c, a]), S, 'fb150_w21_ceram.py', dict(method='one clean cut of our own layer, mouths closed, feet on the edge of the board (FB157)', src=B2))
