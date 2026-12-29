"""fb150_w21_tint.py <tints.json> [step..] ($0): a plain cloth in another colour from a clean layer of the same kind of cloth in the same place.
rows: [{n, step, src (step of the frame), lab: [L, a, b] of the wanted middle, k (contrast of L), kc (contrast of a, b), dots: [[x, y, r], ..] things to take off (buttons), slub: strength, cut: [polys] cleared, src_n}]"""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_w21_lib import H, SC, WD, img, room  # noqa: E402


def slub(st, seed=3):
    r = np.random.default_rng(seed)
    t = np.zeros((H, WD), np.float32)
    for _ in range(9000):
        x, y, ln = r.integers(0, WD), r.integers(0, H), r.integers(12, 60)
        cv2.line(t, (int(x), int(y)), (int(x + ln), int(y + r.integers(-1, 2))), float(r.normal(0, 1)), 1, cv2.LINE_AA)
    for _ in range(3000):
        x, y, ln = r.integers(0, WD), r.integers(0, H), r.integers(15, 70)
        cv2.line(t, (int(x), int(y)), (int(x + r.integers(-1, 2)), int(y + ln)), float(r.normal(0, .8)), 1, cv2.LINE_AA)
    return cv2.GaussianBlur(t, (0, 0), .7) * st


def tint(q):
    n = q.get('src_n', q['n'])
    L = img(n, q['src']).copy()
    S = img(n, q['src'], 'shadow').copy()
    w0 = None
    if q.get('poly'):       # the cloth by hand: colour from the room picture with the source option (the source layer has holes and pieces of wall), nothing else goes along
        w0 = cv2.fillPoly(np.zeros((H, WD), np.float32), [np.int32(p) for p in q['poly']], 1)
        w0 = cv2.GaussianBlur(w0, (0, 0), q.get('soft', .9))
        if q.get('src_below'):
            w0[q['src_below']:] *= L[q['src_below']:, :, 3].astype(np.float32) / 255
        rm = room(n, [q['src']] if q.get('opt', True) else [], skip=q.get('skip', []), light=False)
        if q.get('heal'):      # a hole of the layer below that has no weave: the weave from beside it
            for pl, dx, dy in q['heal']:
                e = cv2.GaussianBlur(cv2.fillPoly(np.zeros((H, WD), np.float32), [np.int32(pl)], 1), (0, 0), 6)[..., None]
                src = np.roll(rm, (-dy, -dx), (0, 1)).astype(np.float32)
                rm = np.clip(rm * (1 - e) + src * e, 0, 255).astype(np.uint8)
        L = np.dstack([rm, (w0 * 255 + .5).astype(np.uint8)])
        S = np.where(cv2.dilate((w0 > .5).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0, 255, S).astype(np.uint8)
        if not q.get('keepsh'):
            S[:] = 255
        for dx, dy, bl, st, *cl in q.get('wall', []):      # a soft shadow of its own, clipped to a box
            e = cv2.GaussianBlur(cv2.warpAffine(w0, np.float32([[1, 0, dx], [0, 1, dy]]), (WD, H)), (0, 0), bl) * st
            if cl:
                z = np.zeros((H, WD), np.float32)
                z[cl[0][1]:cl[0][3], cl[0][0]:cl[0][2]] = 1
                e *= cv2.GaussianBlur(z, (0, 0), 2)
            S = (S * (1 - e) + .5).astype(np.uint8)
    b = L[..., :3].copy()
    if q.get('dots'):
        m = np.zeros((H, WD), np.uint8)
        for x, y, r in q['dots']:
            cv2.circle(m, (x, y), r, 255, -1)
        f = cv2.inpaint(b, m, 5, cv2.INPAINT_TELEA).astype(np.float32)
        # the weave of the cloth beside it over the filled spot
        dx = q.get('dots_dx', 40)
        s = np.roll(b, -dx, 1).astype(np.float32)
        f = f + (s - cv2.GaussianBlur(s, (0, 0), 5)) * .9
        w = cv2.GaussianBlur((m > 0).astype(np.float32), (0, 0), 1.2)[..., None]
        b = np.clip(b * (1 - w) + f * w, 0, 255).astype(np.uint8)
    lab = cv2.cvtColor(b.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
    a = L[..., 3] > 200
    lab0 = lab.copy()
    if q.get('key'):        # only the px of the cloth's hue: [channel 1|2, from, to]
        c, lo, hi_ = q['key']
        w = np.clip((cv2.GaussianBlur(lab[..., c], (0, 0), 1.2) - lo) / (hi_ - lo), 0, 1)
        a &= w > .8
    elif q.get('mask'):
        w = cv2.GaussianBlur(cv2.dilate(cv2.fillPoly(np.zeros((H, WD), np.uint8), [np.int32(p) for p in q['mask']], 1), np.ones((q.get('grow', 5),) * 2, np.uint8)).astype(np.float32), (0, 0), 1.2)
        if q.get('hue'):       # near the outline only px of the old cloth's hue: [channel, from, to]
            c, lo, hi_ = q['hue']
            w = w * np.clip((cv2.GaussianBlur(lab[..., c], (0, 0), 1) - lo) / (hi_ - lo), 0, 1)
        a &= w > .8
    else:
        w = None
    md = np.median(lab[a], 0)
    k, kc = q.get('k', 1), q.get('kc', .6)
    lab[..., 0] = q['lab'][0] + (lab[..., 0] - md[0]) * k
    hi = lab[..., 0] > 90
    lab[..., 0][hi] = 90 + (lab[..., 0][hi] - 90) * .5
    for i in (1, 2):
        lab[..., i] = (q['lab'][i] + (lab[..., i] - md[i]) * kc) * np.clip(lab[..., 0] / max(q['lab'][0], 1), *q.get('cl', [.6, 1.15]))
    if w is not None:
        lab = lab * w[..., None] + lab0 * (1 - w[..., None])
    if q.get('slub'):
        lab[..., 0] += slub(q['slub'])
    lab[..., 0] = np.clip(lab[..., 0], 2, 98)
    L[..., :3] = np.clip(cv2.cvtColor(lab, cv2.COLOR_LAB2BGR) * 255 + .5, 0, 255).astype(np.uint8)
    if q.get('drop') and w is not None:        # what is not the cloth leaves the layer
        L[..., 3] = (L[..., 3] * cv2.GaussianBlur((cv2.morphologyEx((w > .4).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))).astype(np.float32), (0, 0), .8)).astype(np.uint8)
    if q.get('alpha'):
        L[..., 3] = (L[..., 3].astype(np.float32) * q['alpha'] + .5).astype(np.uint8)
    for p in q.get('cut', []):
        c = cv2.GaussianBlur(cv2.fillPoly(np.zeros((H, WD), np.float32), [np.int32(p)], 1), (0, 0), 1)
        L[..., 3] = (L[..., 3] * (1 - c)).astype(np.uint8)
        S = np.clip(S + (255 - S.astype(np.float32)) * c + .5, 0, 255).astype(np.uint8)
    L[L[..., 3] == 0] = 0
    d = f"{SC}/fb148/{q['n']}/{q['step']}"
    os.makedirs(d, exist_ok=True)
    cv2.imwrite(d + '/layer.png', L)
    cv2.imwrite(d + '/shadow.png', S)
    ys, xs = np.nonzero(L[..., 3] > 127)
    json.dump(dict(step=q['step'], by='fb150_w21_tint.py', recolour=dict(q, from_lab=[round(float(v), 1) for v in md]), bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]), open(d + '/cut.json', 'w'), indent=1)
    print(q['n'], q['step'], 'from', [round(float(v), 1) for v in md], 'to', q['lab'])


if __name__ == '__main__':
    for q in json.load(open(sys.argv[1])):
        if len(sys.argv) < 3 or q['step'] in sys.argv[2:] or q['n'] in sys.argv[2:]:
            tint(q)
