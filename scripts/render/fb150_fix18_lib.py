"""fb150_fix18_lib.py ($0, code only): shared helpers of the QA round 18 fix. Steps f18-* are written to $HD_SCRATCH/fb148/<n>/ and published by fb150_fix18_publish.py."""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb150_w21_lib as B  # noqa: E402
from fb150_w21_solids import save as _save  # noqa: E402

H, WD = B.H, B.WD
yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
g = lambda a, s: cv2.GaussianBlur(np.float32(a), (0, 0), s)  # noqa: E731
lab = lambda c: cv2.cvtColor(np.clip(np.float32(c), 0, 255) / 255, cv2.COLOR_BGR2LAB)  # noqa: E731
bgr = lambda l_: np.clip(cv2.cvtColor(np.float32(l_), cv2.COLOR_LAB2BGR) * 255, 0, 255)  # noqa: E731


def poly(P, soft=.6):
    """straight outline, 4x antialiased, 0..1"""
    m = np.zeros((H * 4, WD * 4), np.uint8)
    cv2.fillPoly(m, [np.int32(np.float32(P) * 4)], 255)
    m = cv2.resize(m, (WD, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    return g(m, soft) if soft else m


def smooth(P, k=40):
    """Catmull-Rom through the points"""
    P = np.float32(P)
    n = len(P)
    o = []
    for i in range(n):
        a, b, c, d = P[i - 1], P[i], P[(i + 1) % n], P[(i + 2) % n]
        for t in np.linspace(0, 1, k, endpoint=False):
            o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.float32(o)


def before(n, s, k):
    """the file of a step as it was before this fix, also after fb150_fix18_publish.py changed the manifest"""
    r = B.man(n)['steps'].get(s)
    f = (r or {}).get('fix') or {}
    if r is None or not str(f.get('round', '')).startswith('QA round 18'):
        return B.img(n, s, k)
    p = f['previous'].get(k)
    if p is None:
        return None
    m = f['previous'].get('manifest')
    i = cv2.imread(B.rfile(B.man(n), {k: p, **({'manifest': m} if m else {})}, k), -1)
    return i[..., 0] if k == 'shadow' and i.ndim == 3 else i


def old(n, s):
    """colour, alpha 0..1, light left 0..1"""
    L = before(n, s, 'layer').astype(np.float32)
    return L[..., :3].copy(), L[..., 3] / 255, before(n, s, 'shadow').astype(np.float32) / 255


def near(c, a, t=.95, s=3):
    """the colour of the sure pixels runs on over the edge"""
    w = (a > t).astype(np.float32)
    o = c.copy()
    done = w > 0
    for q in (s, s * 4, s * 14):
        d = g(w, q)
        f = g(c * w[..., None], q) / np.maximum(d, 1e-4)[..., None]
        z = ~done & (d > .01)
        o[z] = f[z]
        done |= z
    return o


def save(n, s, c, a, S, how, script='fb150_fix18_beds.py'):
    _save(n, s, np.dstack([c, np.clip(a, 0, 1)]), np.clip(S, 0, 1), script, dict(method=how))


def clear_shadow(S, keep):
    return 1 - (1 - S) * keep


def fill(c, a, dc, m, s=40):
    """hole m (0..1) of the cloth c closed with the weave and folds of the donor dc, its broad light and colour led by the cloth round the hole"""
    sure = ((a > .95) & ((m < .02) if m.min() < .5 else True)).astype(np.float32)
    lc, ld = lab(c), lab(dc)
    w = g(sure, s)[..., None]
    w2 = g(sure, s * 3)[..., None]
    f = lambda v: np.where(w > .02, g(v * sure[..., None], s) / np.maximum(w, 1e-4), g(v * sure[..., None], s * 3) / np.maximum(w2, 1e-4))  # noqa: E731
    o = bgr(np.dstack([ld - 0]) + f(lc) - f(ld))
    k = g(m, 2.5)[..., None]
    k = np.maximum(k, m[..., None])
    return c * (1 - k) + o * k, np.maximum(a, m)
