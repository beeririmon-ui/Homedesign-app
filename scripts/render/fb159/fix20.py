"""fix20.py ($0): the three light cushions of FB159 that failed QA, on the outline of the source: the alpha of the layer, the seam and every px that the approved recolour left alone stay as they are; only the cloth takes the tone of the --fb159 file.
python3.12 fb159/fix20.py  -> --fb159b.png beside them"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from fb158_lib import *  # noqa: E402,F401,F403

CU = 'cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master'
JOBS = [('girl.modern-country', 'modern-country-girl', 'K-girl', 'linen'), ('girl.modern-country', 'modern-country-girl', 'K-girl', 'ivory'), ('master.modern-country', 'modern-country-master', 'MB0', 'ivory')]
blur = lambda a, s: cv2.GaussianBlur(np.float32(a), (0, 0), s)  # noqa: E731
lab = lambda q: cv2.cvtColor(np.float32(q[..., :3]) / 255, cv2.COLOR_BGR2LAB)  # noqa: E731


def curve(x, y):
    o = np.full(100, np.nan)
    i = np.clip(x, 0, 99).astype(int)
    for v in range(100):
        if (i == v).sum() > 30:
            o[v] = np.median(y[i == v])
    k = np.nonzero(~np.isnan(o))[0]
    return blur(np.interp(np.arange(100), k, o[k])[None], 2)[0]


for f, fo, fr, co in JOBS:
    k = next(k for k in frame(f)['wheels']['cushions'] if k.startswith(CU))
    src = cv2.imread(frame(f)['wheels']['cushions'][k][0], -1)
    d = f'{REPO}/assets/renders/wheel-color-2026-12-29/{fo}/layers/{fr}/cushions/{CU}--wc-{co}'
    old, new = cv2.imread(d + '.png', -1), cv2.imread(d + '--fb159.png', -1)
    df = np.abs(src[..., :3].astype(int) - old[..., :3]).max(2) * (src[..., 3] > 0)
    m = (df > 4).astype(np.uint8)
    el = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, el)
    n, cc, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)))
    m = (cc == 1 + st[1:, 4].argmax()).astype(np.uint8)
    e2 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))          # threads of blanket and wall at the rim are no cloth of the cushion
    m = (cv2.GaussianBlur(cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, e2), cv2.MORPH_OPEN, e2).astype(np.float32), (0, 0), 1.5) > .5).astype(np.uint8)
    core = cv2.erode(m, np.ones((25, 25), np.uint8)) > 0
    qo, qn = lab(old), lab(new)
    cL = curve(qo[..., 0][core], qn[..., 0][core])
    cL = np.maximum.accumulate(cL)
    lo = np.arange(100) < np.percentile(qo[..., 0][core], 1)          # the shade under the seam: darker than the middle ever is; it keeps its ratio
    b0 = int(np.percentile(qo[..., 0][core], 1))
    cL = np.where(lo, cL[b0] * (np.arange(100) / max(b0, 1)) ** .8, cL)
    f_ = lambda c: np.interp(np.clip(qo[..., 0], 0, 99), np.arange(100), c)  # noqa: E731
    L = f_(cL)
    ls = lab(src)[..., 0]
    L = np.clip(L + .3 * (ls - blur(ls, 2)) * blur(cv2.erode(m, np.ones((9, 9), np.uint8)), 1), 0, 98)          # the weave of the source
    A, B = np.median(qn[core], 0)[1:]
    s = np.clip(L / np.median(qn[core][:, 0]), .4, 1.1)
    C = np.clip(cv2.cvtColor(np.dstack([L, A * s, B * s]).astype(np.float32), cv2.COLOR_LAB2BGR) * 255, 0, 255)
    w = np.minimum(blur(m, .8), np.clip(df / 8., 0, 1) + (cv2.erode(m, np.ones((7, 7), np.uint8)) > 0))[..., None]
    o = src.astype(np.float32)
    o[..., :3] = o[..., :3] * (1 - w) + C * w
    o = np.clip(o + .5, 0, 255).astype(np.uint8)
    o[src[..., 3] == 0] = 0
    assert np.array_equal(o[..., 3], src[..., 3])
    p = d + '--fb159b.png'
    if '--out' in sys.argv or not os.path.exists(p):
        cv2.imwrite(p if '--out' not in sys.argv else sys.argv[-1] + f'/{f}-{co}.png', o, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    print(f, co, 'lab', np.median(lab(o)[core], 0).round(1), 'was', np.median(qn[core], 0).round(1), 'alpha as the source')
