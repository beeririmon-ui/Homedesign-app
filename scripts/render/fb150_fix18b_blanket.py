"""fb150_fix18b_blanket.py [frame ..] ($0, code only): the discontinued beige muslin blanket is replaced (rulings-2.json, blanket_replacement). The drawn cloth of our own layers takes the colour measured on the photo of the new SKU,
in the light of each room: khaki CJZW309263414NM #C9B59C in the Mediterranean and japandi rooms, 04-beige-khaki CJYD278625005EV #E6DACB on the matcha layer of the same product in the nordic boy's room and on the whole drape in the modern-country boy's room."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_fix18_lib import B, H, WD, bgr, clear_shadow, g, lab, near, poly, save as _save, xx, yy  # noqa: E402,F401
from fb150_fix18b_beds import now  # noqa: E402

hexlab = lambda h: lab(np.float32([[[int(h[5:7], 16), int(h[3:5], 16), int(h[1:3], 16)]]]))[0, 0]  # noqa: E731
KH, EV, MU, MA = hexlab('#C9B59C'), hexlab('#E6DACB'), hexlab('#E2D3BC'), np.float32([82.6, -2.1, 6.1])
# frame: (step the drawing comes from, slot, colour that layer stood for, new colour, polygon of what is not cloth)
JOB = {
 'mediterranean-boy-K-boy': ('d-bedspread', 'bedspread', MU, KH), 'mediterranean-hall-HDx': ('o2-bench-throw', 'bench-throw', MU, KH), 'mediterranean-hall-HT': ('o2-bench-throw', 'bench-throw', MU, KH), 'mediterranean-work-W0': ('d-chair-throw', 'chair-throw', MU, KH),
 'japandi-boy-K-boy': ('d-bedspread', 'bedspread', MA, KH), 'japandi-girl-K-girl': ('d-bedspread', 'bedspread', EV, KH), 'japandi-hall-HT': ('d-bench-throw', 'bench-throw', MU, KH), 'japandi-master-MB0': ('o3-throw', 'throw', MU, KH), 'japandi-master-MB1': ('o3-throw', 'throw', MU, KH),
 'nordic-boy-K-boy': ('o2-bedspread', 'bedspread', MA, EV), 'modern-country-boy-K-boy': ('o3-bedspread', 'bedspread', MU, EV),
}

ROOM = {'japandi-boy-K-boy': (60, 5, 16.5), 'japandi-girl-K-girl': (52, 5, 16), 'mediterranean-work-W0': (49, 5.8, 17.5), 'nordic-boy-K-boy': (77.5, 3, 11), 'modern-country-boy-K-boy': (81.5, 2.6, 10.6)}          # set by eye beside the other cloths of the room


def make(n):
    src, slot, was, to = JOB[n]
    c, a, S = now(n, src)
    if n == 'japandi-hall-HT':                       # bits of the slatted wall along the upper edge
        y = np.interp(xx[0], [1600, 1625, 1658, 1700, 1742, 1800, 1861, 1890], [1171.5, 1170, 1168.5, 1169.5, 1173, 1180, 1189, 1192])[None]
        on = np.clip((xx - 1610) / 15, 0, 1) * np.clip((1890 - xx) / 15, 0, 1)
        band = np.clip(y + 11 - yy, 0, 1) * np.clip(yy - y + .5, 0, 1) * (on > 0)
        up = np.clip(y - yy + .5, 0, 1) * (on > 0) * (yy > 1100)
        c = np.where((band > 0)[..., None], np.roll(near(c, a * (yy > y + 12)), -12, 0) * .97, c)                       # the cloth itself up to a clean edge
        a = np.maximum(a * (1 - up), band)
        S = clear_shadow(S, 1 - up)
    q = lab(c)
    sm = np.dstack([g(q[..., i], 1.6) for i in range(3)])
    core = cv2.erode((a > .97).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    m = np.median(q[core], 0)
    f = np.clip(m[0] / was[0], .6, 1.02)
    w = np.clip((m[1:] - was[1:]) * .7, -1.5, 3.2)
    t = np.float32([to[0] * f, to[1] * (.5 + .5 * f) + max(w[0], 0) * .8, to[2] * (.5 + .5 * f) + w[1] * .8])
    t, rest = np.float32(ROOM.get(n, t)), .12 if was is MA or n == 'japandi-girl-K-girl' else .4
    d = np.hypot((sm[..., 1] - m[1]) * 1.2, sm[..., 2] - m[2])
    lim = 8 if was is MA else 22 if n[:7] in ('modern-', 'japandi') and slot == 'bedspread' else 11
    k = np.clip((lim - d) / 3, 0, 1) * np.clip((sm[..., 0] - 14) / 8, 0, 1)
    if n == 'mediterranean-work-W0':
        k = np.ones_like(k)
    if n == 'japandi-girl-K-girl':
        k = np.ones_like(k)
    if n == 'mediterranean-boy-K-boy':                     # the old muslin had deep ribs, this gauze has a shallow crease
        lo = cv2.bilateralFilter(q[..., 0], 0, 14, 7)
        q[..., 0] = lo + .5 * (q[..., 0] - lo)
    # what lies in the cloth and only looks different (sun, deep folds) is cloth too: small islands are taken in
    b = cv2.morphologyEx((k > .5).astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    k = g(np.maximum(k, b), 1.2)[..., None]
    r = np.clip(q[..., 0] / m[0], 0, 1.35)
    ab = q[..., 1:] - m[1:]
    o = bgr(np.dstack([np.interp(q[..., 0], [0, m[0], 100], [0, t[0], min(98, 100 * (t[0] / m[0]) ** .5)]), t[1] * (.55 + .45 * r) + ab[..., 0] * rest, t[2] * (.55 + .45 * r) + ab[..., 1] * rest]))
    print(n, src, 'was', m.round(1), 'now', t.round(1), 'light', round(float(f), 2), 'cloth share', round(float((k[..., 0] > .5)[a > .5].mean()), 3))
    _save(n, f'f18b-{slot}~new', c * (1 - k) + o * k, a, S, f'the drawn cloth of {src} in the colour measured on the photo of the new SKU, L*a*b* {t.round(1).tolist()} in the light of this room; outline and shadow unchanged', 'fb150_fix18b_blanket.py')


if __name__ == '__main__':
    for n in sys.argv[1:] or JOB:
        make(n)
