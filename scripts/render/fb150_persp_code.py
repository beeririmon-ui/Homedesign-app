"""fb150_persp_code.py [item ...] [write] ($0, code only): the rows of docs/qa/perspective-audit-2026-12-29.json whose fix is code. New files under
assets/renders/fb148-2026-12-25/persp-2026-12-29/; no manifest is changed here (the wiring is in the status file). Nothing is written over."""
import json
import os
import sys

import fb150_persp_lib as P_
from fb150_persp_lib import AUD, H, HZ, REPO, ROOT, SC, WD, Xg, Yg, bgr, blur, cv2, edgefill, el, frame, lab, np, over, poly, rd, rgba, scene, warp

sys.path.insert(0, P_.HERE + '/wheel_color_2026_12_29')
OUT = {}
row = lambda fr, s, o=0: next(r for r in AUD['objects'] if (r['frame'], r['slot'], r['option']) == (fr, s, o))  # noqa: E731


def get(fr, s, o=0):
    r = row(fr, s, o)
    return np.float32(rd(r['layer'])), np.float32(rd(frame(fr)[2][r['layer']]))


def drop(a, dx, dy, s, k, sy=None):
    return 1 - k * np.clip(blur(cv2.warpAffine(np.float32(a), np.float32([[1, 0, dx], [0, 1, dy]]), (WD, H)), s, sy), 0, 1)


def pool(P, s, k, sy):
    return 1 - k * blur(poly(P, 0), s, sy)


def tight(L):
    """the outline as it is; only its rim px take the colour of the piece"""
    a = np.clip((L[..., 3] / 255 - .25) / .75, 0, 1)
    return edgefill(rgba(L[..., :3], a), 1, 1)


def put(fr, s, o, L, S, note):
    L = np.clip(L + .5, 0, 255).astype(np.uint8)
    L[L[..., 3] == 0] = 0
    OUT[(fr, s, o)] = L, np.clip(S * 255 + .5, 0, 255).astype(np.uint8), note


def candles():
    k = ('mediterranean-kitchen D1', 'candle-holders', 0)
    L, S0 = get(*k)
    S = np.ones((H, WD), np.float32)
    for x, y in ((552.5, 936.5), (604, 936.5), (710, 919), (759, 919)):
        S *= pool([[x - 6, y - 1.5], [x + 9, y - 1.5], [x + 11, y + 2.5], [x - 5, y + 2.5]], 1.6, .75, 1)
    for x, y in ((580, 934), (737, 916)):
        S *= pool([[x + 34 * np.cos(t), y + 7 * np.sin(t)] for t in np.linspace(0, 6.28, 25)], 5, .5, 2.4)
        S *= pool([[x + 12 + 36 * np.cos(t), y + 5 + 8 * np.sin(t)] for t in np.linspace(0, 6.28, 25)], 9, .28, 4)
    put(*k, tight(L), S, 'a contact shadow under every ball foot and a soft shade under both dishes (there was none); the dish itself is unchanged, a little too open')


def dispensers():
    for o in (0, 1):
        k = ('bath.boho', 'shower-dispensers', o)
        L = tight(get(*k)[0])
        a = (L[..., 3] > 127).astype(np.uint8)
        n, lb, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(a, cv2.MORPH_OPEN, el(6)))
        it = sorted((st[i, 0], i) for i in range(1, n) if st[i, 4] > 1200)
        assert len(it) == 3, len(it)
        cx = [st[i, 0] + st[i, 2] / 2 for _, i in it]
        cut = [0, (cx[0] + cx[1]) / 2, (cx[1] + cx[2]) / 2, WD]
        out, S = np.zeros((H, WD, 4), np.float32), np.ones((H, WD), np.float32)
        for j, (_, i) in enumerate(it):
            one = L.copy()
            c0, c1 = (cut[j] + 0, cut[j + 1])
            one[..., 3] *= (Xg >= c0) & (Xg < c1)
            foot = st[i, 1] + st[i, 3]
            x = (672, 737, 802)[j]
            y = (1091, 1078, 1065)[j]          # on the seat, on a line parallel to its front edge (y 1120 at x 600, 1064 at x 876)
            one = warp(one, [[1, 0, x - cx[j]], [0, 1, y - foot]])
            out = over(out, one)
            S *= pool([[x - 17, y - 5], [x + 19, y - 5], [x + 21, y + 1], [x - 15, y + 1]], 2.6, .62, 1.6)
            S *= pool([[x - 8, y - 8], [x + 44, y - 14], [x + 50, y - 6], [x + 6, y + 2]], 6, .3, 3)
        put(*k, out, S, 'the three bottles stand on the seat now, in a line parallel to its front edge, 12-27 px behind it; contact and cast shadow on the seat')


def boy_bookends():
    k = ('boy.mediterranean', 'bookends', 0)
    L, S = get(*k)
    M = np.float32([[1, .1, -.1 * 905], [0, 1, 0]])
    a = cv2.warpAffine(S, M, (WD, H), flags=cv2.INTER_LINEAR, borderValue=255)
    out = warp(L, M)
    b = out[..., 3] / 255
    S = np.where(Yg > 860, np.minimum(a / 255, 1), 1) * drop(b, 5, 1, 3, .22)
    put(*k, edgefill(out, 1, 1.2), S, 'the lean is out (6 degrees of shear): both arches stand upright')


def shelf_line(p0, p1):
    return p0[1] + (Xg - p0[0]) * (p1[1] - p0[1]) / (p1[0] - p0[0])


def pitcher():
    k = ('master-mb1.modern-country', 'shelf-vase-right', 0)
    L, _ = get(*k)
    y = shelf_line((2055, 277), (2609, 215))
    out = warp(tight(L), [[1, 0, 0], [0, 1, 8]])
    out[..., 3] *= np.clip(y - Yg + 1, 0, 1)            # above the horizon the front edge of the shelf covers the foot
    b = out[..., 3] / 255
    wall = np.clip(y - Yg, 0, 1)
    S = 1 - (1 - drop(b, 10, 4, 7, .26) * drop(b, 3, 2, 3, .14)) * wall
    S = S * (1 - .5 * blur(((np.abs(Yg - y) < 2) & (cv2.dilate((b > .5).astype(np.uint8), np.ones((9, 5), np.uint8)) > 0)).astype(np.float32), 2, 1.2))
    put(*k, out, S, 'both pots are down on the shelf: its sloping front edge covers the foot, as it must above the horizon; contact shadow and one soft shade on the wall')


def work_bookends():
    k = ('work.mediterranean', 'bookends', 1)
    L, _ = get(*k)
    out = warp(tight(L), [[1, 0, 0], [0, 1, -15]])
    y = 412.
    out[..., 3] *= np.clip(y - Yg + 1.5, 0, 1) * np.clip(blur((cv2.morphologyEx(((lab(out[..., :3])[..., 2] > 9) & (lab(out[..., :3])[..., 0] > 34)).astype(np.uint8), cv2.MORPH_CLOSE, el(5)) > 0).astype(np.float32), .8) * 1.6 - .3, 0, 1)        # wood only: the grey shade of the return was baked in right of it
    b = out[..., 3] / 255
    S = 1 - (1 - drop(b, 12, 4, 8, .26) * drop(b, 3, 2, 3, .14)) * np.clip(y - Yg, 0, 1)
    S = S * (1 - .45 * blur(((np.abs(Yg - y) < 2) & (cv2.dilate((b > .5).astype(np.uint8), np.ones((9, 5), np.uint8)) > 0)).astype(np.float32), 2, 1.2))
    put(*k, out, S, 'lifted 15 px: the base ends on the top edge of the shelf, not on its front face; contact shadow')


def boxes():
    k = ('work.modern-country', 'shelf-boxes', 1)
    B = np.float32(rd(f'{ROOT}/boho-work/layers/W0/shelf-boxes/shelf-boxes-aliexpress-seagrass-lidded-box-32x22-pair.png'))
    f = lambda p: [[940 + (x - 1000) / 1.95, 290 + (y - 858) / 1.95] for x, y in p]  # noqa: E731
    one = f([(1039, 922), (1044, 911), (1240, 911), (1252, 906), (1266, 906), (1275, 911), (1486, 911), (1494, 925), (1497, 960), (1496, 1040), (1488, 1076), (1470, 1088), (1050, 1088), (1041, 1080), (1038, 1000)])
    c = blur(B[..., :3], .3)
    q = lab(c)
    q[..., 0] = np.clip(q[..., 0] * 1.06 + 5, 0, 97)            # the brighter light of this room
    a = poly(one, .5)
    x0 = 940 + 39 / 1.95
    src = edgefill(rgba(bgr(q), a * (B[..., 3] / 255)), 1, 1.2)
    out = np.zeros((H, WD, 4), np.float32)
    k_ = 1.08
    for x in (1092, 1377):
        out = over(out, warp(src, [[k_, 0, x - k_ * x0], [0, k_, 418 - k_ * (290 + 230 / 1.95)]]))
    b = out[..., 3] / 255
    S = 1 - (1 - drop(b, 14, 5, 9, .28) * drop(b, 3, 2, 3, .16)) * np.clip(417 - Yg, 0, 1)
    S = S * (1 - .45 * blur(((np.abs(Yg - 417.5) < 2) & (cv2.dilate((b > .5).astype(np.uint8), np.ones((9, 5), np.uint8)) > 0)).astype(np.float32), 2, 1.2))
    put(*k, out, S, 'the boxes of boho-work W0 (the same SKU, level view, no lid top): cut clean, both 1.08 larger as here, base on the shelf edge, a step lighter')
    k = ('work.modern-country', 'shelf-boxes', 0)
    L, S = get(*k)
    q = lab(blur(L[..., :3], 1))
    brown = cv2.dilate(cv2.morphologyEx(((q[..., 1] > 9) & (L[..., 3] > 60)).astype(np.uint8), cv2.MORPH_OPEN, el(1)), el(1)).astype(np.float32)
    n, lb, st, _ = cv2.connectedComponentsWithStats(brown.astype(np.uint8))
    brown = np.isin(lb, [i for i in range(1, n) if st[i, 4] > 150]).astype(np.float32)
    yr = 287.
    keep = np.clip(Yg - yr + .5, 0, 1)
    out = L.copy()
    out[..., 3] *= np.maximum(keep, np.clip(blur(brown, .7) * 1.4, 0, 1))
    out = edgefill(out, 1, 1.1)
    S2 = np.where(Yg < yr + 1, np.maximum(S / 255, drop(out[..., 3] / 255, 9, 5, 7, .22)), S / 255)
    put(*k, out, S2, 'the far rim and the strip of the inside are out: both baskets end in the straight front rim, as they must above the horizon')


def left_vases():
    k = ('mediterranean-master MB0', 'shelf-vase-left', 0)
    L, S = get(*k)
    L = tight(L)
    y0, y1 = 511.2, 517.
    src = cv2.warpAffine(L, np.float32([[1, 0, 0], [0, 1, -5.5]]), (WD, H), flags=cv2.INTER_LINEAR)
    z = np.clip((y1 - Yg) / 2, 0, 1) * (Xg > 830) * (Xg < 912)
    C = L[..., :3] * (1 - z[..., None]) + src[..., :3] * 1.05 * z[..., None]
    arc = y0 + ((Xg - 870) / 32) ** 2 * .9                # the rim curves up a little toward the middle
    a = L[..., 3] / 255 * np.where((Xg > 825) & (Xg < 915) & (Yg < 530), np.clip(Yg - arc + .5, 0, 1), 1)
    V = edgefill(rgba(np.clip(C, 0, 255), a), 1, 1)
    put(*k, V, S / 255, 'the mouth is closed: the front lip is the upper line of the vase, slightly curved upward')
    k = ('mediterranean-master MB1', 'shelf-vase-left', 0)
    s = 136 / 166.
    out = warp(V, [[s, 0, 1008 - s * 869], [0, s, 612 - s * 677]])
    pl = frame('mediterranean-master MB1')[0]
    q, t = lab(out[..., :3]), 0
    ref, rf0 = lab(np.float32(pl[480:560, 1080:1150]).reshape(-1, 1, 3)), lab(np.float32(frame('mediterranean-master MB0')[0][540:620, 960:1030]).reshape(-1, 1, 3))
    t = np.clip(np.median(ref[..., 0]) - np.median(rf0[..., 0]), -14, 8)
    q[..., 0] = np.clip(q[..., 0] + t * .8, 0, 97)
    out = np.dstack([bgr(q), out[..., 3]])
    b = out[..., 3] / 255
    S = 1 - (1 - drop(b, 16, 4, 9, .26) * drop(b, 4, 2, 3, .14)) * np.clip(611 - Yg, 0, 1)
    S = S * pool([[986, 609], [1030, 609], [1038, 613], [986, 613]], 4, .4, 1.8)
    put(*k, out, S, 'the fixed vase of MB0 at the size of this frame: closed mouth, no pale halo, no patch of wall round it; the base stands on the shelf, with a contact shadow')


def nordic_vase():
    k = ('master-mb1.nordic', 'nightstand-vase', 0)
    f = f'{ROOT}/fixes/nordic-master-MB1/nightstand-vase/vase-cj-white-plum-hand-thrown-r3-fix2'
    L, S = np.float32(rd(f + '.png')), np.float32(rd(f + '-shadow.png'))
    put(*k, L, S / 255, 'the whole vase already cut in the fix round of 2026-12-25 (fixes/, waits on QA): its base stands on the nightstand, with a shadow. Use it with the new whole dish of round 13')


ITEMS = dict(candles=candles, dispensers=dispensers, boy=boy_bookends, pitcher=pitcher, work=work_bookends, boxes=boxes, vases=left_vases, nordic=nordic_vase)
PAID = {('mediterranean-kitchen D1', 'tableware-set', 0), ('mediterranean-kitchen D2', 'tableware-set', 0), ('boho-kitchen D1', 'tableware-set', 1), ('boho-kitchen D2', 'tableware-set', 1)}
if __name__ == '__main__':
    import fb148_edge as ED
    GO = 'write' in sys.argv
    for x in [a for a in sys.argv[1:] if a in ITEMS] or ITEMS:
        ITEMS[x]()
    T, res = [], []
    for (fr, s, o), (L, S, note) in OUT.items():
        r = row(fr, s, o)
        ys, xs = np.nonzero(L[..., 3] > 40)
        p = 45
        b = [max(xs.min() - p, 0), max(ys.min() - p, 0), min(xs.max() + p, WD), min(ys.max() + p, H)]
        c = scene(fr, s, (L, S))[b[1]:b[3], b[0]:b[2]]
        k = min(640 / c.shape[1], 460 / c.shape[0])
        c = cv2.resize(c, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA)
        t = np.zeros((480, 646, 3), np.uint8)
        t[16:16 + c.shape[0], :c.shape[1]] = c
        cv2.putText(t, f'{fr} {s} {o} k{k:.2f}', (3, 12), 0, .4, (255, 255, 255), 1)
        T.append(t)
        g = ED.gates(s, L, S)
        print(fr, s, o, 'gate', g['ok'], '' if g['ok'] else g, flush=True)
        d = f"{ROOT}/persp-2026-12-29/{fr.replace(' ', '-').replace('.', '-')}/{s}/{r['product']}"
        fs = dict(layer=d + '.png', shadow=d + '-shadow.png')
        if fr == 'master-mb1.nordic':
            fs = dict(layer=f'{ROOT}/fixes/nordic-master-MB1/nightstand-vase/{r["product"]}-r3-fix2.png', shadow=f'{ROOT}/fixes/nordic-master-MB1/nightstand-vase/{r["product"]}-r3-fix2-shadow.png')
        elif GO:
            for f, im in zip(fs.values(), (L, S)):
                f = f'{REPO}/{f}'
                if os.path.exists(f) and not np.array_equal(cv2.imread(f, -1), im):
                    raise SystemExit('exists ' + f)
                os.makedirs(os.path.dirname(f), exist_ok=True)
                cv2.imwrite(f, im, [cv2.IMWRITE_PNG_COMPRESSION, 9])
        res.append(dict(frame=fr, slot=s, option=o, default=r['default'], product=r['product'], replaces=r['layer'], **fs, was_fail=True, severity=r['severity'], what_was_wrong=r['what'], what_changed=note, horizon_y=round(HZ[fr], 1),
                        edge_gate_ok=g['ok'], waits_on='qa-agent', wiring='no manifest changed: after QA the site takes this file in place of "replaces"'))
    while len(T) % 4:
        T.append(np.zeros_like(T[0]))
    cv2.imwrite(f'{SC}/v/p3.jpg', np.vstack([np.hstack(T[i:i + 4]) for i in range(0, len(T), 4)]), [cv2.IMWRITE_JPEG_QUALITY, 92])
    if GO:
        no = [dict(frame=f, slot=s, option=o, product=row(f, s, o)['product'], layer=row(f, s, o)['layer'], needs_paid_edit='perspective',
                   why='the audit offers the warm-modern D1/D2 layer. Looked at x6: the D1 stack is about 130 px wide, blurred, with a ragged foot, and the plates cannot be counted; D2 is another arrangement (plates standing). Not good enough; a new still at eye level') for f, s, o in sorted(PAID)]
        json.dump({'FOR-QA-PERSP-CODE': dict(date='2026-12-29', by='render-agent', cost_usd=0, status='waits on QA; not wired', method='scripts/render/fb150_persp_code.py (with fb150_persp_lib.py)', rows=res, not_fixed=no)},
                  open(f'{REPO}/status/fb150-persp-code-2026-12-29.json', 'w'), indent=1, ensure_ascii=False)
