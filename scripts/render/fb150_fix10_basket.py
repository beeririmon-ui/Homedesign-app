"""fb150_fix10_basket.py ($0): modern-country boy: the rattan basket without the sage blanket baked round it and seen through its handles.
The way of wheel-color-2026-12-29/fixes-2/basket.py: the basket is warm (a > 0), the old blanket green (a < 0). Writes the --v2 layer beside the first one."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_edge as ED  # noqa: E402
import wheel_fb128 as W  # noqa: E402

R = W.REPO
SCR = os.environ['HD_SCRATCH']
WCF = 'assets/renders/wheel-color-2026-12-29/modern-country-boy/layers/K-boy/'
m = json.load(open(os.path.join(R, 'site/tools/tour/fb148/boy.modern-country.manifest.json')))
rd = lambda p: cv2.imread(os.path.join(R, p), -1)  # noqa: E731
g1 = lambda s: s if s is None or s.ndim == 2 else s[..., 0]  # noqa: E731
base = cv2.resize(rd(m['plate']), (2720, 1530), interpolation=cv2.INTER_LANCZOS4)
rows = sorted(m['layers'], key=lambda r: r['z'])
its = {r['slot']: (rd(r['layer']), g1(rd(r['shadow']))) for r in rows}
lights = [rd(r['light']) for r in rows if r.get('light')]
rt = next(v for k, v in m['wheels']['toy-basket']['sets'].items() if 'rattan' in k)
kh = next(v for k, v in m['wheels']['bedspread']['sets'].items() if 'khaki' in k)
B, BS = rd(rt['layer']), g1(rd(rt['shadow']))
K1 = (rd(kh['layer']), g1(rd(kh['shadow'])))
K2 = (rd(WCF + 'bedspread/bedspread-cj-six-layer-gauze-quilt-v2.png'), K1[1])
WH = (rd(WCF + 'bedspread/bedspread-cj-muslin-grid-gauze-sage-160x220--wc-white.png'), its['bedspread'][1])


def room(b, sp):
    d = dict(its)
    d['toy-basket'] = b
    d['bedspread'] = sp
    return W.compose(base, [d[r['slot']] for r in rows])


lab = lambda i: cv2.cvtColor(i.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)  # noqa: E731
el = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * k + 1, 2 * k + 1))  # noqa: E731
OUT = 'assets/renders/fb148-2026-12-25/modern-country-boy/{}/K-boy/toy-basket/toy-basket-cj-rattan-lined-34x34x35--v2.png'


def clean():
    x0, y0, x1, y1 = 740, 1050, 1140, 1530
    c = B[y0:y1, x0:x1]
    al = c[..., 3]
    q = lab(cv2.GaussianBlur(c[..., :3], (0, 0), .6))
    warm = (q[..., 1] > 1.5) & (q[..., 2] > 14) & (al > 100)
    g = np.where(al > 100, cv2.GC_PR_BGD, cv2.GC_BGD).astype(np.uint8)
    g[warm] = cv2.GC_PR_FGD
    g[cv2.erode(warm.astype(np.uint8), el(2)) > 0] = cv2.GC_FGD
    g[(q[..., 1] < -1.0) & (al > 100)] = cv2.GC_BGD
    cv2.grabCut(np.ascontiguousarray(c[..., :3]), g, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    k = ((g == 1) | (g == 3)).astype(np.uint8)
    k = cv2.morphologyEx(k, cv2.MORPH_OPEN, el(1))
    n, lb, st, _ = cv2.connectedComponentsWithStats(k)
    k = (lb == 1 + st[1:, 4].argmax()).astype(np.uint8)
    n, lb, st, _ = cv2.connectedComponentsWithStats(1 - k, connectivity=4)
    for i in range(1, n):                       # dark gaps of the weave are the basket's; a gap with the green in it is a hole
        h = lb == i
        if st[i, 0] > 0 and st[i, 1] > 0 and np.median(q[..., 1][h]) > -.8 and np.median(al[h]) > 200:
            k[h] = 1
    big = cv2.GaussianBlur(cv2.resize(k.astype(np.float32), None, fx=4, fy=4, interpolation=cv2.INTER_LINEAR), (0, 0), 4)
    a = cv2.resize(np.clip((big - .5) * 2 + .4, 0, 1), (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    inn = cv2.erode(k, el(1))
    _, ix = cv2.distanceTransformWithLabels(1 - inn, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(inn)
    t = np.zeros((ix.max() + 1, 3), np.uint8)
    t[ix[ys, xs]] = c[ys, xs, :3]
    rgb = np.where(((q[..., 1] > 2.5) & (k > 0) | (inn > 0))[..., None], c[..., :3], t[ix])
    na = np.minimum(np.rint(a * 255), al)
    f = np.clip((np.arange(y0, y1) - 1392) / 16, 0, 1)[:, None]          # the foot with its contact shade on the floor stays as approved
    N = B.copy()
    N[..., 3] = 0
    N[y0:y1, x0:x1, :3] = np.rint(rgb * (1 - f[..., None]) + c[..., :3] * f[..., None])
    N[y0:y1, x0:x1, 3] = np.rint(na * (1 - f) + al * f)
    far = np.zeros(N.shape[:2], bool)
    far[1408:, x1:] = True
    N[far] = B[far]
    N[N[..., 3] == 0] = 0
    S = BS.copy()
    S[:1290] = 255
    r = np.clip((np.arange(S.shape[0]) - 1290) / 30, 0, 1)[:, None]
    S = np.rint(255 - (255. - S) * r).astype(np.uint8)
    return N, S


if __name__ == '__main__':
    N, S = clean()
    for p, i in ((OUT.format('layers'), N), (OUT.format('shadows'), S)):
        p = os.path.join(R, p)
        if os.path.exists(p) and not np.array_equal(cv2.imread(p, -1), i) and '--force' not in sys.argv:
            raise SystemExit('exists and differs: ' + p)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        cv2.imwrite(p, i, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    reg = (B[..., 3] > 0) | (BS < 255) | (N[..., 3] > 0) | (S < 255)
    T, res = [], {}
    b = (slice(1000, 1530), slice(700, 1160))
    for nme, sp in (('sage', its['bedspread']), ('khaki-v2', K2), ('khaki-first', K1), ('white', WH)):
        o, w = room((B, BS), sp), room((N, S), sp)
        z = cv2.dilate((B[..., 3] > 0).astype(np.uint8), el(3)) > 0
        gr = lambda i: int(((lab(cv2.GaussianBlur(i, (0, 0), 1))[..., 1] < -4) & z).sum())  # noqa: E731
        res[nme] = dict(rnd2_outside=int(((np.abs(o.astype(int) - w).max(2) > 0) & ~reg).sum()), green_before=gr(o), green_after=gr(w))
        T.append(cv2.resize(w[b], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC))
    d0 = its['toy-basket']
    e, w = room(d0, K2), room((N, S), K2)
    rg = reg | (d0[0][..., 3] > 0) | (d0[1] < 255)
    res['against_default'] = int(((np.abs(e.astype(int) - w).max(2) > 0) & ~rg).sum())
    res['gates'] = ED.gates('toy-basket', N, S)
    print(json.dumps(res))
    cv2.imwrite(SCR + '/bk.jpg', np.vstack([np.hstack(T[i:i + 2]) for i in (0, 2)]), [1, 90])
