"""fb150_w21_place.py <rows.json> ($0): our own studio still set into a room layer in code (the FB150 wheels of 2026-12-29).
rows: [{n, step, mat, mode: stand|wall|hang, w or h (px), at: [[x, y, scale], ..], ...}]. x, y = the foot (stand), the middle (wall), the top of the shade (hang).
kx, ky, flip, rot, dL, kL, da, db, kab, blur; cast: [sx, sy, blur, k] (the shadow laid on the surface, per px of height), wall: [dx, dy, blur, k];
foot: k of the contact; clip: [x0, y0, x1, y1] for the shadow; side: +-L from left to right; cord: y0 [, width]; halo: [[dx, dy, rx, ry, k], ..] from the middle of the piece; quad: 4 corners for a flat piece."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_w21_lib import ED, H, SC, WD  # noqa: E402
from fb150_w21_turn import TURN, turn  # noqa: E402


def mat(name, q=None):
    i = cv2.imread(f'{SC}/mat/{name}.png', -1)
    if q and name in TURN and q.get('turn', True) and not q.get('quad') and q['mode'] in ('stand', 'hang', 'wall'):
        hor = q.get('hor', 680 if 'K-' in q['n'] else 700)
        for _ in range(2 if q['mode'] == 'stand' else 1):
            ys, xs = np.nonzero(i[..., 3] > 127)
            r = q['w'] / np.ptp(xs) / q.get('kx', 1) if q.get('w') else q['h'] / np.ptp(ys) / q.get('ky', 1)
            y0 = q['at'][0][1]
            ref = ys.max() if q['mode'] == 'stand' else ys.min() if q['mode'] == 'hang' else (ys.min() + ys.max()) / 2
            j = turn(cv2.imread(f'{SC}/mat/{name}.png', -1), name, lambda v: y0 + (v - ref) * r, hor)
            i = j
    ys, xs = np.nonzero(i[..., 3] > 127)
    p = 6
    i = i[max(ys.min() - p, 0):ys.max() + p, max(xs.min() - p, 0):xs.max() + p]
    return cv2.copyMakeBorder(i, 8, 8, 8, 8, cv2.BORDER_REPLICATE) * np.array([1, 1, 1, 0], np.uint8) + cv2.copyMakeBorder(i * np.array([0, 0, 0, 1], np.uint8), 8, 8, 8, 8, cv2.BORDER_CONSTANT)


def tone(i, q):
    lab = cv2.cvtColor(i[..., :3].astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    if q.get('split'):       # px darker than this (a black pump, a print) keep their own colour
        w = np.clip((cv2.GaussianBlur(lab[..., 0], (0, 0), 1) - q['split']) / 12, 0, 1)[..., None]
        z = dict(q, split=0)
        md = i.copy()
        md[..., 3] = np.where(w[..., 0] > .9, i[..., 3], 0)
        return tone(md, z) * w + i[..., :3].astype(np.float32) * (1 - w)
    if q.get('L'):         # [middle of the product now -> wanted, contrast]
        a = i[..., 3] > 200
        md = np.median(lab[a], 0)
        want, k = q['L']
        lab[..., 0] = want + (lab[..., 0] - md[0]) * k
    if q.get('ab'):
        a = i[..., 3] > 200
        md = np.median(lab[a], 0)
        lab[..., 1] += q['ab'][0] - md[1]
        lab[..., 2] += q['ab'][1] - md[2]
    lab[..., 0] = lab[..., 0] * q.get('kL', 1) + q.get('dL', 0)
    lab[..., 1:] *= q.get('kab', 1)
    lab[..., 1] += q.get('da', 0)
    lab[..., 2] += q.get('db', 0)
    if q.get('side'):
        lab[..., 0] += np.linspace(-q['side'], q['side'], i.shape[1], dtype=np.float32)[None]
    if q.get('fall'):      # darker toward the foot
        lab[..., 0] += np.linspace(q['fall'], -q['fall'], i.shape[0], dtype=np.float32)[:, None]
    lab[..., 0] = np.clip(lab[..., 0], 1, 98.5)
    return np.clip(cv2.cvtColor(lab, cv2.COLOR_LAB2BGR) * 255, 0, 255)


def place(q):
    i = mat(q['mat'], q)
    if q.get('flip'):
        i = i[:, ::-1].copy()
    if q.get('rot'):
        h, w = i.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), q['rot'], 1)
        i = cv2.warpAffine(i, M, (w, h), flags=cv2.INTER_CUBIC)
    col, a0 = tone(i, q), i[..., 3].astype(np.float32) / 255
    a0 = np.where(a0 < .02, 0, a0)
    ys, xs = np.nonzero(a0 > .5)
    bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max(), ys.max()
    L, S = np.zeros((H, WD, 4), np.float32), np.ones((H, WD), np.float32)
    lit = np.zeros((H, WD, 3), np.float32)
    clip = np.zeros((H, WD), np.float32)
    c = q.get('clip', [0, 0, WD, H])
    clip[c[1]:c[3], c[0]:c[2]] = 1
    if q.get('clip_poly'):
        clip *= cv2.fillPoly(np.zeros((H, WD), np.float32), [np.int32(q['clip_poly'])], 1)
    clip = cv2.GaussianBlur(clip, (0, 0), 2)
    yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
    for at in q['at']:
        x, y = at[:2]
        k = at[2] if len(at) > 2 else 1
        if q.get('quad'):
            M = cv2.getPerspectiveTransform(np.float32(q['src']) if q.get('src') else np.float32([[bx0, by0], [bx1, by0], [bx1, by1], [bx0, by1]]), np.float32(q['quad']))
            sg, wp = q.get('soft', .8), lambda im: cv2.warpPerspective(im, M, (WD, H), flags=cv2.INTER_AREA)  # noqa: E731
        else:
            r = (q['w'] / (bx1 - bx0) / q.get('kx', 1) if q.get('w') else q['h'] / (by1 - by0) / q.get('ky', 1)) * k
            rx, ry = r * q.get('kx', 1), r * q.get('ky', 1)
            cx = (bx0 + bx1) / 2 if q.get('ax') is None else bx0 + q['ax'] * (bx1 - bx0)
            cy = dict(stand=by1, wall=(by0 + by1) / 2, hang=by0)[q['mode']]
            sh = q.get('shear', 0)         # y per x: a wall that runs away
            M = np.float32([[rx, 0, x - rx * cx], [sh * rx, ry, y - ry * cy - sh * rx * cx]])
            sg, wp = .40 / min(rx, ry), lambda im: cv2.warpAffine(im, M, (WD, H), flags=cv2.INTER_LINEAR)  # noqa: E731
        a = np.clip(wp(cv2.GaussianBlur(a0, (0, 0), sg)), 0, 1)
        pm = wp(cv2.GaussianBlur(col * a0[..., None], (0, 0), sg))
        p = np.clip(pm / np.maximum(a, 1e-3)[..., None], 0, 255)
        if q.get('edge'):      # the front top edge of a shelf over the horizon: the foot goes behind it
            ex0, ey0, ex1, ey1 = q['edge']
            a = a * np.clip(ey0 + (xx - ex0) * (ey1 - ey0) / (ex1 - ex0) - yy + .5, 0, 1)
        sd = np.zeros((H, WD), np.float32)
        if q.get('wall'):
            dx, dy, b, st = q['wall']
            sd = np.maximum(sd, cv2.GaussianBlur(cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (WD, H)), (0, 0), b) * st)
        if q.get('cast'):
            sx, sy, b, st = q['cast']
            fy = y - q.get('lift', 2)
            T = np.float32([[1, -sx, sx * fy], [0, -sy, fy + sy * fy]])       # a px t above the foot lies sx*t to the side and sy*t in front (sy < 0: behind)
            g = cv2.warpAffine(a, T, (WD, H), flags=cv2.INTER_LINEAR)
            g1 = cv2.GaussianBlur(g, (0, 0), b)
            g2 = cv2.GaussianBlur(g, (0, 0), b * 2.6)
            t = np.clip(np.hypot(xx - x, yy - fy) / max(20, (by1 - by0) * (r if not q.get('quad') else 1) * .9), 0, 1)
            sd = np.maximum(sd, (g1 * (1 - t) + g2 * t * .7) * st)
        if q.get('foot') and q['mode'] == 'stand':
            row = np.nonzero(a[max(int(y) - 4, 0):int(y) + 1].max(0) > .5)[0]
            if len(row):
                e = np.zeros((H, WD), np.float32)
                hw = (row.max() - row.min()) / 2
                cv2.ellipse(e, (int((row.max() + row.min()) / 2 + q.get('fdx', 1)), int(y)), (int(hw + 1), max(2, int(hw * q.get('flat', .16)))), 0, 0, 360, 1, -1)
                sd = np.maximum(sd, cv2.GaussianBlur(e, (0, 0), q.get('fb', 1.8)) * q['foot'])
        S *= 1 - np.clip(sd, 0, .9) * clip
        if q.get('cord'):
            cd = q['cord'] if isinstance(q['cord'], list) else [q['cord'], 3]
            e = np.clip(cd[1] / 2 + .5 - np.abs(xx - x - q.get('cdx', 0)), 0, 1) * ((yy >= cd[0]) & (yy <= y + 3))
            m = e > a
            p[m] = q.get('cord_bgr', [34, 36, 40])
            a = np.maximum(a, e)
        L[..., :3] = (p * a[..., None] + L[..., :3] * (L[..., 3] * (1 - a))[..., None]) / np.maximum(a + L[..., 3] * (1 - a), 1e-3)[..., None]
        L[..., 3] = a + L[..., 3] * (1 - a)
        q2 = np.nonzero(a > .5)
        mx, my = (q2[1].min() + q2[1].max()) / 2, (q2[0].min() + q2[0].max()) / 2
        for dx, dy, hx, hy, hk in q.get('halo', []):
            lit += np.exp(-(((xx - mx - dx) / hx) ** 2 + ((yy - my - dy) / hy) ** 2))[..., None] * np.array([.62, .88, 1.08], np.float32) * hk
    d = f"{SC}/fb148/{q['n']}/{q['step']}"
    os.makedirs(d, exist_ok=True)
    L[..., 3] *= 255
    L = np.clip(L + .5, 0, 255).astype(np.uint8)
    L[L[..., 3] < 4] = 0
    S = np.clip(S * 255 + .5, 0, 255).astype(np.uint8)
    S[S > 252] = 255
    cv2.imwrite(d + '/layer.png', L)
    cv2.imwrite(d + '/shadow.png', S)
    if os.path.exists(d + '/light.png'):
        os.remove(d + '/light.png')
    if q.get('halo'):
        g = lit * (1 - L[..., 3:].astype(np.float32) / 255)
        cv2.imwrite(d + '/light.png', (np.clip(np.where(g < .004, 0, g), 0, .6) * 255 + .5).astype(np.uint8))
    ys, xs = np.nonzero(L[..., 3] > 127)
    b = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    json.dump(dict(step=q['step'], by='fb150_w21_place.py', place=q, bbox_px=b), open(d + '/cut.json', 'w'), indent=1)
    print(q['n'], q['step'], b, ED.gates(q['step'].split('-', 1)[1], L, S).get('ok'))


if __name__ == '__main__':
    pick = sys.argv[2:]
    for q in json.load(open(sys.argv[1])):
        if not pick or q['step'] in pick or q['n'] in pick:
            place(q)
