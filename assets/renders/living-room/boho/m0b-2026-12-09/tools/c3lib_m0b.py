"""c3lib_m0b.py: stage-3 shared code of M0-B (0 tokens): paths, grade with product protection, gain G, masks."""
import os, sys, json
import numpy as np, cv2
SP = '/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/m0-b'
S2, S3 = f'{SP}/s2', f'{SP}/s3'
sys.path.insert(0, f'{SP}/tools')
W, H = 2720, 1530
def lab(im): return cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32)
def luma(f): return f[..., 0] * 0.114 + f[..., 1] * 0.587 + f[..., 2] * 0.299
def nc(v, w, s):
    if v.ndim == 3: return np.dstack([nc(v[..., i], w, s) for i in range(v.shape[2])])
    a = cv2.GaussianBlur(v * w, (0, 0), s); b = cv2.GaussianBlur(w, (0, 0), s); return a / np.maximum(b, 1e-6)
def rd(p): return cv2.imread(p)
def mk(a): return (a > 0).astype(np.uint8)
def dil(m, k): return cv2.dilate(m, np.ones((2 * k + 1,) * 2, np.uint8))
def ero(m, k): return cv2.erode(m, np.ones((2 * k + 1,) * 2, np.uint8))
def clos(m, k): return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((2 * k + 1,) * 2, np.uint8))
def bb(m):
    ys, xs = np.nonzero(m); return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())
def grade_pp(img, prot):
    """grade_m0b.grade on the whole frame, then the product pixels keep their own tone (soft protection mask)"""
    from grade_m0b import grade
    rgb = img[..., ::-1]; g = grade(np.ascontiguousarray(rgb))[..., ::-1]
    a = cv2.GaussianBlur(prot.astype(np.float32), (0, 0), 2.0)[..., None]
    return np.clip(g * (1 - a) + img * a + 0.5, 0, 255).astype(np.uint8)
def gc_band(img, m, e=4, d=10):
    if m.sum() == 0: return m
    gm = np.full(m.shape, cv2.GC_BGD, np.uint8)
    gm[dil(m, d) > 0] = cv2.GC_PR_BGD; gm[m > 0] = cv2.GC_PR_FGD; gm[ero(m, e) > 0] = cv2.GC_FGD
    ys, xs = np.nonzero(gm != cv2.GC_BGD); x0, x1, y0, y1 = max(xs.min() - 20, 0), min(xs.max() + 21, W), max(ys.min() - 20, 0), min(ys.max() + 21, H)
    sub = gm[y0:y1, x0:x1].copy(); bg, fg = np.zeros((1, 65)), np.zeros((1, 65))
    cv2.grabCut(np.ascontiguousarray(img[y0:y1, x0:x1]), sub, None, bg, fg, 5, cv2.GC_INIT_WITH_MASK)
    out = np.zeros_like(m); out[y0:y1, x0:x1] = ((sub == 1) | (sub == 3)).astype(np.uint8); return out
def biggest(m, frac=0.03):
    n, lb, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    if n <= 2: return m
    big = st[1:, 4].max(); return np.isin(lb, [i for i in range(1, n) if st[i, 4] >= frac * big]).astype(np.uint8)
