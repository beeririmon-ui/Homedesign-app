"""fb150_flat.py <file.json> ($0): our own flat still of a runner laid on a table by homography, at the card size (QA round 11: the edits drew 220 cm for a 140 cm runner).
file: [{frame, step, still, src: 4 corners in fractions of the still (far left, far right, near right, near left; fringe included), w_cm, l_cm (fringe included),
plane: 4 frame px of a known rectangle on the table (left far, right far, right near, left near), plane_cm: [length, width], at: [start cm, side cm], lab, shadow}]"""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_edge as ED  # noqa: E402
import fb148_run as F  # noqa: E402
import wheel_fb128 as W  # noqa: E402

for q in json.load(open(sys.argv[1])):
    c = W.load_cfg(os.path.join(F.scr(), 'fb148', q['frame'], 'cfg.json'))
    H, Wd = c['canvas'][1], c['canvas'][0]
    im = cv2.imread(os.path.join(F.scr(), 'fb148', 'stills', q['still'] + '.png'))
    h, w = im.shape[:2]
    lab = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    src = np.float32([[x * w, y * h] for x, y in q['src']])
    lc, wc = q['l_cm'], q['w_cm']
    k = 14                                             # px per cm of the flat picture
    flat = np.float32([[0, 0], [0, wc * k], [lc * k, wc * k], [lc * k, 0]]) if q.get('turn', True) else None
    # the still runs away from the camera: its far end goes to the right end of the table, its left side to the far side
    flat = np.float32([[lc * k, 0], [lc * k, wc * k], [0, wc * k], [0, 0]])
    A = cv2.getPerspectiveTransform(src, flat)
    pic = cv2.warpPerspective(im, A, (int(lc * k), int(wc * k)), flags=cv2.INTER_AREA)
    plab = cv2.cvtColor(pic.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    # what is still the cream backdrop at the edges and between the fringe threads: see through
    bg = np.median(lab[int(.02 * h):int(.08 * h), int(.1 * w):int(.5 * w)].reshape(-1, 3), 0)
    a = np.ones(pic.shape[:2], np.float32)
    fr = int(q.get('fringe_cm', 0) * k)
    if fr:
        d = np.linalg.norm(plab - bg, axis=2)
        t = np.clip((d - 5) / 7, 0, 1)
        n = np.arange(int(wc * k))
        thr = .5 + .5 * np.sin(n * 2 * np.pi / (k * .55))            # threads about half a cm: the gaps open towards the tips
        for x0, x1, s in ((0, fr, 1), (int(lc * k) - fr, int(lc * k), -1)):
            r = np.linspace(0, 1, x1 - x0)[::s]                         # 0 at the tip
            open_ = np.clip(1.25 * thr[:, None] + .35 + r[None], 0, 1)
            a[:, x0:x1] = np.minimum(1, np.maximum(open_, t[:, x0:x1] * .9))
        a[:, :2] = a[:, -2:] = 0
    L_ = q.get('lab', {})
    m = plab.reshape(-1, 3)
    if L_.get('to'):
        md = np.median(m, 0)
        g = L_['to'][0] / md[0]
        plab[..., 0] = np.clip(plab[..., 0] * g, 0, 97)
        rel = np.clip(plab[..., 0] / L_['to'][0], .6, 1.2)
        for ch in (1, 2):
            plab[..., ch] = L_['to'][ch] * rel + (plab[..., ch] - md[ch]) * .5
    plab[..., 0] = np.clip(plab[..., 0] + L_.get('dL', 0), 0, 97)
    plab[..., 1:] *= L_.get('kab', 1)
    pic = np.clip(cv2.cvtColor(plab, cv2.COLOR_LAB2BGR) * 255, 0, 255)
    PL, PW = q['plane_cm']
    B = cv2.getPerspectiveTransform(np.float32([[0, 0], [PL, 0], [PL, PW], [0, PW]]), np.float32(q['plane']))
    s0, s1 = q['at']
    T = B @ np.array([[1 / k, 0, s0], [0, 1 / k, s1], [0, 0, 1]], np.float64)
    ss = 3                                             # drawn at 3x, then averaged: no pixel stairs
    T3 = np.diag([ss, ss, 1.0]) @ T
    pad = 6
    pp = cv2.copyMakeBorder(np.dstack([pic * a[..., None], a * 255]).astype(np.float32), pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0)
    T3 = T3 @ np.array([[1, 0, -pad], [0, 1, -pad], [0, 0, 1.0]])
    big = cv2.warpPerspective(cv2.GaussianBlur(pp, (0, 0), 1.2), T3, (Wd * ss, H * ss), flags=cv2.INTER_LINEAR)
    o = cv2.resize(big, (Wd, H), interpolation=cv2.INTER_AREA)
    al = o[..., 3] / 255
    # the light of the table top under it, without the grain
    U = W.under_of(c, q['step']).astype(np.float32)
    Y = 0.299 * U[..., 2] + 0.587 * U[..., 1] + 0.114 * U[..., 0]
    tt = cv2.fillPoly(np.zeros((H, Wd), np.uint8), [np.int32(q.get('table') or q['plane'])], 1).astype(np.float32)
    sg = q.get('light_sigma', 22)
    Yb = cv2.GaussianBlur(Y * tt, (0, 0), sg) / np.maximum(cv2.GaussianBlur(tt, (0, 0), sg), 1e-3)
    lt = np.clip((Yb / np.median(Yb[al > .5])) ** q.get('light_k', .8), .55, 1.35) * q.get('gain', 1)
    rgb = np.clip(o[..., :3] / np.maximum(al, 1e-3)[..., None] * lt[..., None], 0, 255)
    L = np.dstack([rgb + .5, al * 255 + .5]).clip(0, 255).astype(np.uint8)
    L[L[..., 3] < 4] = 0
    sh = cv2.GaussianBlur(cv2.warpAffine(al.astype(np.float32), np.float32([[1, 0, 2], [0, 1, 3]]), (Wd, H)), (0, 0), 2) * q.get('shadow', .4) * (tt > 0)
    S = np.clip(255 * (1 - sh) + .5, 0, 255).astype(np.uint8)
    d = W.sdir(c, q['step'])
    os.makedirs(d, exist_ok=True)
    cv2.imwrite(d + '/layer.png', L)
    cv2.imwrite(d + '/shadow.png', S)
    ys, xs = np.nonzero(L[..., 3] > 127)
    json.dump(dict(step=q['step'], by='fb150_flat.py', place=q, bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], alpha_px=int((L[..., 3] > 0).sum()), shadow_px=int((S < 255).sum()),
                   edge_gates=ED.gates(c['steps'][q['step']]['slot'], L, S)), open(d + '/cut.json', 'w'), indent=1)
    print(q['step'], [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())])
