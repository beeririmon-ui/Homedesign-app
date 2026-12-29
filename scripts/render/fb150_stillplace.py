"""fb150_stillplace.py <file.json> ($0): our own accepted studio still set into a room layer in code, for a small product whose two edits kept the wrong shape.
file: [{frame, step, still, w (px), x (middle), y (foot), dL, kab, blur, shadow: [dx, dy, blur, strength]}]. Writes layer.png, shadow.png and cut.json of the step in scratch."""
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
    im = cv2.imread(q['still'] if '/' in q['still'] else os.path.join(F.scr(), 'fb148', 'stills', q['still'] + '.png'))
    h, w = im.shape[:2]
    k = 1024 / w
    s = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    g = np.zeros(s.shape[:2], np.uint8)
    x0, y0, x1, y1 = [int(v * 1024) for v in q['box']]
    cv2.grabCut(s, g, (x0, y0, x1 - x0, y1 - y0), np.zeros((1, 65)), np.zeros((1, 65)), 8, cv2.GC_INIT_WITH_RECT)
    m = ((g == 1) | (g == 3)).astype(np.uint8)
    lab = cv2.cvtColor(s.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    if q.get('max_L'):
        m &= (lab[..., 0] < q['max_L']).astype(np.uint8)
    for bx0, by0, bx1, by1 in q.get('off', []):       # the still's own shadow
        m[int(by0 * 1024):int(by1 * 1024), int(bx0 * 1024):int(bx1 * 1024)] = 0
    if q.get('poly'):         # the outline drawn by hand, in fractions of the still
        m = cv2.fillPoly(np.zeros_like(m), [np.round(np.array(q['poly'], np.float32) * 1024).astype(np.int32)], 1)
    n, l_, t, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)))
    m = (l_ == 1 + int(np.argmax(t[1:, 4]))).astype(np.uint8)
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    m = cv2.drawContours(np.zeros_like(m), cs, -1, 1, -1)
    m = (cv2.GaussianBlur(m.astype(np.float32), (0, 0), 3) > .55).astype(np.float32)
    lab[..., 0] = np.clip(lab[..., 0] * q.get('kL', 1) + q.get('dL', 0), 0, 99)
    lab[..., 1:] *= q.get('kab', 1)
    lab[..., 2] += q.get('db', 0)
    p = np.clip(cv2.cvtColor(lab, cv2.COLOR_LAB2BGR) * 255, 0, 255)
    for h_ in q.get('cut', []):          # the inside of a handle
        e = cv2.fillPoly(np.zeros(s.shape[:2], np.float32), [np.int32(np.array(h_) * 1024)], 1, cv2.LINE_AA)
        m = m * (1 - cv2.GaussianBlur(e, (0, 0), 1))
    if q.get('less'):          # [poly, dy]: the still drew one plate too many: what stands above it comes down by one rim
        e = cv2.fillPoly(np.zeros(s.shape[:2], np.float32), [np.int32(np.array(q['less'][0]) * 1024)], 1, cv2.LINE_AA)
        e = cv2.GaussianBlur(e, (0, 0), 1) * m
        T_ = np.float32([[1, 0, 0], [0, 1, q['less'][1] * 1024]])
        e2, l2 = cv2.warpAffine(e, T_, (1024, s.shape[0])), cv2.warpAffine(lab, T_, (1024, s.shape[0]))
        m = np.maximum(np.where(e > .5, 0, m), e2)
        lab = lab * (1 - e2[..., None]) + l2 * e2[..., None]
    for h_ in q.get('holes', []):        # a slot or a finger hole that shows the wall: a stroke in fractions of the still
        e = np.zeros(s.shape[:2], np.float32)
        cv2.polylines(e, [np.int32(np.array(h_['s']) * 1024)], False, 1, max(1, int(h_['w'] * 1024)), cv2.LINE_AA)
        m = m * (1 - e)
    lab[..., 1] += q.get('da', 0)
    p = np.clip(cv2.cvtColor(lab, cv2.COLOR_LAB2BGR) * 255, 0, 255)
    ys, xs = np.nonzero(m > .5)
    r = q['w'] / (xs.max() - xs.min() + 1) if q.get('w') else q['h'] / (ys.max() - ys.min() + 1)
    H, Wd = c['canvas'][1], c['canvas'][0]
    L, S = np.zeros((H, Wd, 4), np.float32), np.ones((H, Wd), np.float32)
    zy = np.zeros((H, Wd), np.float32)
    bx = q.get('shadow_box', [0, 0, Wd, H])
    zy[bx[1]:bx[3], bx[0]:bx[2]] = 1
    zy = cv2.GaussianBlur(zy, (0, 0), 3)
    dx, dy, bl, st = q['shadow']
    P_ = []
    r0_ = r
    for at_ in q.get('at') or [[q['x'], q['y']]]:          # one still piece stands for every piece of the set; a third value: its size against the first
        x_, y_ = at_[:2]
        r = r0_ * (at_[2] if len(at_) > 2 else 1)
        M = np.float32([[r, 0, x_ - r * (xs.min() + xs.max()) / 2], [0, r * q.get('ky', 1), y_ - r * q.get('ky', 1) * ys.max()]])
        sg = .42 / r
        a = np.clip(cv2.warpAffine(cv2.GaussianBlur(m, (0, 0), sg), M, (Wd, H), flags=cv2.INTER_LINEAR), 0, 1)
        pm = cv2.warpAffine(cv2.GaussianBlur(p * m[..., None], (0, 0), sg), M, (Wd, H), flags=cv2.INTER_LINEAR)
        S *= 1 - cv2.GaussianBlur(cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (Wd, H)), (0, 0), bl) * st * zy
        P_.append((x_, y_, a, np.clip(pm / np.maximum(a, 1e-3)[..., None], 0, 255)))
    for x_, y_, a, col in P_:
        L[..., :3] = np.where((a + L[..., 3])[..., None] > 0, (col * a[..., None] + L[..., :3] * (L[..., 3] * (1 - a))[..., None]) / np.maximum(a + L[..., 3] * (1 - a), 1e-3)[..., None], 0)
        L[..., 3] = a + L[..., 3] * (1 - a)
        if q.get('foot'):
            e = np.zeros((H, Wd), np.float32)
            cv2.ellipse(e, (int(x_ + q['foot'].get('dx', 0)), int(y_ - 1)), (int(q['foot']['rx']), max(2, int(q['foot']['rx'] * .14))), 0, 0, 360, 1, -1)
            S *= 1 - q['foot'].get('k', .5) * cv2.GaussianBlur(e, (0, 0), 2)
    if q.get('cord'):          # [x, y0, y1, width]: the cord goes on up, out of the picture
        x_, y0_, y1_, w_ = q['cord']
        e = cv2.resize(cv2.line(np.zeros((H, 160), np.float32), (80, y0_ * 1), (80, y1_), 1, 1), (160, H))
        e = np.zeros((H, Wd), np.float32); e[y0_:y1_, int(x_ - w_):int(x_ + w_) + 1] = 1
        yy = np.abs(np.arange(Wd) - x_)
        e *= np.clip(w_ / 2 + .5 - yy, 0, 1)[None]
        L[..., :3] = np.where(e[..., None] > L[..., 3:], np.array([34, 36, 40], np.float32), L[..., :3])
        L[..., 3] = np.maximum(L[..., 3], e)
    L[..., 3] *= 255
    L = np.clip(L + .5, 0, 255).astype(np.uint8)
    L[L[..., 3] < 4] = 0
    S = np.clip(S * 255 + .5, 0, 255).astype(np.uint8)
    for fx, fy, rx, kk in q.get('feet', []):
        e = np.zeros((H, Wd), np.float32)
        cv2.ellipse(e, (fx, fy), (rx, max(2, int(rx * .16))), 0, 0, 360, 1, -1)
        S = np.clip(S * (1 - kk * cv2.GaussianBlur(e, (0, 0), 2)) + .5, 0, 255).astype(np.uint8)
    d = W.sdir(c, q['step'])
    os.makedirs(d, exist_ok=True)
    if os.path.exists(d + '/light.png'):
        os.remove(d + '/light.png')
    cv2.imwrite(d + '/layer.png', L)
    cv2.imwrite(d + '/shadow.png', S)
    if q.get('halo'):          # a lit lamp: [[x, y, rx, ry, k], ...], the same soft warm glow as fb148_cut's halo
        yy_, xx_ = np.mgrid[0:H, 0:Wd].astype(np.float32)
        g_ = sum(np.exp(-(((xx_ - x_) / rx_) ** 2 + ((yy_ - y_) / ry_) ** 2))[..., None] * np.array([.62, .88, 1.08], np.float32) * k_ for x_, y_, rx_, ry_, k_ in q['halo'])
        g_ = g_ * (1 - L[..., 3:].astype(np.float32) / 255)
        cv2.imwrite(d + '/light.png', (np.clip(np.where(g_ < .004, 0, g_), 0, .6) * 255 + .5).astype(np.uint8))
    ys, xs = np.nonzero(L[..., 3] > 127)
    json.dump(dict(step=q['step'], by='fb150_stillplace.py', place=q, bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], alpha_px=int((L[..., 3] > 0).sum()), shadow_px=int((S < 255).sum()),
                   edge_gates=ED.gates(c['steps'][q['step']]['slot'], L, S)), open(d + '/cut.json', 'w'), indent=1)
    print(q['step'], [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())])
