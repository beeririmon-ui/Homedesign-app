"""fb150_w21_relayer.py [n:step ..] ($0, FB157): a PUBLISHED layer turned to the height it has in the frame (fb150_w21_turn.turn_layer): its own pixels, new ellipses. Shadow and light stay,
the shadow gets a contact where asked. PIECES: (n, step, horizon, [{box, cx, prof, rs, lamp, shut, dy, edge ..}], options)."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_w21_lib import REPO, SC, H, WD, man, rfile  # noqa: E402
from fb150_w21_solids import save  # noqa: E402
from fb150_w21_turn import turn_layer  # noqa: E402

PIECES = [
    ('mediterranean-kitchen-D1', 'd-dining-pendant', 666, [dict(box=[690, 0, 1090, 560], cx=892, prof=[[339, 26], [373, 91], [465, 174], [490, 166]], rs=[.02, .085, .10, .14], lamp=1, inner=1)], {}),
    ('boho-kitchen-D1', 'o3-dining-pendant', 661, [dict(box=[710, 0, 1030, 450], cx=866, prof=[[184, 35], [210, 71], [245, 117], [304, 135], [361, 134]], rs=[.13, .118, .15, .17, .22], lamp=1, inner=1)], {}),
    ('japandi-bath-B1', 'o2-ledge-planter', 707, [dict(box=[945, 735, 1055, 840], cx=999, prof=[[759, 41.5], [775, 36], [800, 32], [812, 28], [820, 21]], rs=[.17, .15, .15, .18, .28], trim=1)], {}),
    ('nordic-boy-K-boy', 'o2-desk-organizer', 666, [dict(box=[2305, 780, 2470, 960], cx=2363, prof=[[808, 46.5], [928, 45.5]], rs=[.24, .28], trim=1)], {}),
    ('modern-country-bath-B1', 'o2-ledge-planter', 697, [dict(box=[748, 722, 853, 845], cx=803.5, prof=[[741, 46], [792, 44], [822, 30]], rs=[.2, .18, .27], trim=1), dict(box=[853, 722, 962, 845], cx=902.5, prof=[[740, 46], [791, 44], [820, 30]], rs=[.2, .18, .27], trim=1)], {}),
    ('modern-country-work-W0', 'd-desk-tray', 700, [dict(box=[985, 865, 1175, 945], cx=1074, prof=[[902, 78], [913, 78]], rs=[.235, .235], trim=1)], {}),
    ('nordic-work-W0', 'd-desk-tray', 712, dict(back=[[1064, 900], [1067, 898], [1072, 893], [1085, 886], [1100, 883], [1120, 881], [1135, 880.4], [1150, 882], [1160, 886], [1168, 891], [1171, 893]], front=[[1064, 901], [1067, 902], [1072, 906], [1080, 909], [1095, 911], [1115, 910.5], [1135, 909], [1150, 905], [1160, 900], [1168, 895], [1171, 894]],
     bottom=[[1064, 902], [1067, 904.6], [1075, 909.4], [1085, 912.4], [1100, 913.6], [1125, 913], [1145, 910], [1160, 904], [1168, 896.6], [1171, 894.6]], mid=[900.5, 893.5], y=901, f=.46, t=1.5), {}),
    ('japandi-master-MB1', 'o2-trinket-dish', 646, dict(back=[[971, 829], [975, 827], [1011, 817.6], [1049, 827], [1053, 829]], front=[[971, 830], [975, 831], [1013, 841], [1049, 831], [1053, 830]], bottom=[[971, 834], [975, 837], [1013, 849], [1049, 836], [1053, 833]], mid=[829.5, 829.5], y=833.5, f=.38, t=1.), {}),
    ('nordic-work-W0', 'o2-desk-organizer', 712, dict(cube=1), {}),
    ('japandi-master-MB1', 'd-trinket-dish', 646, dict(M=[.76, .13, 1008, 844]), {}),
]


def source(n, s, k):
    r = man(n)['steps'][s]
    p = r.get('fix', {}).get('previous', {}).get(k) if r.get('fix', {}).get('round', '').startswith('FB157') else None
    q = os.path.join(man(n)['dir'], p) if p else rfile(man(n), r, k)
    return cv2.imread(q, -1)


def premul(L, mx, my):
    P = L.astype(np.float32)
    P[..., :3] *= P[..., 3:] / 255
    o = cv2.remap(P, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_CUBIC, borderValue=0)
    a = o[..., 3:].clip(0, 255)
    return np.dstack([np.clip(o[..., :3] / np.maximum(a, 1) * 255, 0, 255), a])


def tilt(L, M):
    """height times f from the foot up, and the lean taken out: [f, y per x, middle x, y of the foot]"""
    f, k, cx, yb = M
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    return premul(L, xx, yb - (yb - (yy - k * (xx - cx))) / f)


def flatten(L, q):
    """a flat piece: back edge, front edge of its upper face and lower edge as lines; the face gets f of its depth round the line mid (made level at y), the side t of its thickness"""
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    x = np.arange(WD, dtype=np.float64)
    b, f, o = [np.interp(x, *np.float64(q[k]).T) for k in ('back', 'front', 'bottom')]
    x0, x1 = q['back'][0][0], q['back'][-1][0]
    m = np.interp(x, [x0, x1], q['mid'])
    B, F = q['y'] + (b - m) * q['f'], q['y'] + (f - m) * q['f']
    O = F + (o - f) * q['t']
    my = yy.copy()
    for c in range(int(x0) - 3, int(x1) + 4):
        y = np.arange(H, dtype=np.float64)
        my[:, c] = np.interp(y, [B[c] - 40, B[c], F[c] + .01, O[c] + .02, O[c] + 40], [b[c] - 40, b[c], f[c] + .01, o[c] + .02, o[c] + 40])
    o_ = premul(L, xx, my)
    o_[..., 3] *= np.clip(yy - B[None] + .8, 0, 1) * np.clip(O[None] - yy + .3, 0, 1) * ((xx >= x0) & (xx <= x1))
    return o_


def cube(L):
    """walnut pen cup 8 x 8 x 11 cm of the nordic desk, on its corner: the two faces laid on the edges the desk gives, a dark slit for the opening"""
    A, B = [[1696.5, 832], [1716.5, 843], [1716.5, 895], [1696.5, 881]], [[1719.5, 843], [1751.5, 836], [1751.5, 886], [1719.5, 895.5]]
    x0, xm, x1, t, b = 1694.5, 1718, 1753.5, 833, 893
    A2, B2 = [[x0, t - 1.6], [xm, t], [xm, b], [x0, b - 2.8]], [[xm, t], [x1, t - 2.6], [x1, b - 4.2], [xm, b]]
    top = [[x0, t - 1.6], [x0 + x1 - xm, t - 4.2], [x1, t - 2.6], [xm, t]]
    inn = [[x0 + 4, t - 1.8], [x0 + x1 - xm + .4, t - 3.4], [x1 - 4, t - 2.5], [xm - .2, t - 1.1]]
    o = np.zeros((H, WD, 4), np.float32)

    def put(c, P):
        m = cv2.fillPoly(np.zeros((160 * 8, 160 * 8), np.uint8), [np.int32((np.float32(P) - (1650, 780) + .5) * 8)], 255)
        m = cv2.resize(cv2.GaussianBlur(m, (0, 0), 3), (160, 160), interpolation=cv2.INTER_AREA).astype(np.float32)[..., None] / 255
        r = (slice(780, 940), slice(1650, 1810))
        n = m + o[r][..., 3:] / 255 * (1 - m)
        o[r][..., :3] = (c[r] * m + o[r][..., :3] * (o[r][..., 3:] / 255) * (1 - m)) / np.maximum(n, 1e-3)
        o[r][..., 3:] = n * 255
    im = L[..., :3].astype(np.float32)
    put(np.full((H, WD, 3), (52, 66, 98), np.float32), top)
    put(np.full((H, WD, 3), (14, 17, 26), np.float32), inn)
    for s, d in ((A, A2), (B, B2)):
        put(np.clip(cv2.warpPerspective(im, cv2.getPerspectiveTransform(np.float32(s), np.float32(d)), (WD, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0, 255), d)
    return o


if __name__ == '__main__':
    w = sys.argv[1:]
    for n, s, hor, P, x in PIECES:
        if w and f'{n}:{s}' not in w and s not in w and n not in w:
            continue
        L, S = source(n, s, 'layer'), source(n, s, 'shadow')
        S = S[..., 0] if S.ndim == 3 else S
        o = turn_layer(L, P, hor) if isinstance(P, list) else cube(L) if 'cube' in P else tilt(L, P['M']) if 'M' in P else flatten(L, P)
        S = S.astype(np.float32) / 255
        if x.get('dark') is not None:       # a new contact line instead of the old shadow
            S = 1 - (1 - S) * x['dark']
        yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
        if 'pendant' not in s:              # the old shadow has the outline of the old view: a new one from the new outline
            a = o[..., 3] / 255
            ys = np.nonzero((a > .5).any(1))[0]
            low = np.clip((yy - (ys.max() - .55 * np.ptp(ys))) / 6, 0, 1) if np.ptp(ys) > 45 else 1
            S = np.ones((H, WD), np.float32)
            for dx, dy, bl, k in ((2, 2, 1.8, .5), (9, 3, 5, .34)):
                S *= 1 - k * cv2.GaussianBlur(cv2.warpAffine(a * low, np.float32([[1, 0, dx], [0, 1, dy]]), (WD, H)), (0, 0), bl)
        for cx, cy, rx, ry, b, k in x.get('contact', []):
            e = cv2.ellipse(np.zeros((H, WD), np.float32), (int(cx), int(cy)), (int(rx), max(1, int(ry))), 0, 0, 360, 1, -1)
            S *= 1 - cv2.GaussianBlur(e, (0, 0), b) * k
        if x.get('clip_shadow'):
            x0, y0, x1, y1 = x['clip_shadow']
            S = 1 - (1 - S) * np.clip(y0 + (xx - x0) * (y1 - y0) / (x1 - x0) - yy, 0, 1)
        o[..., 3] /= 255
        save(n, s, o, S, 'fb150_w21_relayer.py', dict(method='the pixels of the published layer turned to the height of the frame (FB157)', horizon=hor))
        print(n, s, json.load(open(f'{SC}/fb148/{n}/{s}/cut.json'))['bbox_px'], flush=True)
