"""grade_s2.py: the code grade of stage 2 (0 tokens), one function per frame for every composite and plate.
# rug recolour withheld in stage 2 (the colour key left blotches); open item in handoff-2
global L* curve (black lift to 13, <= +0.2 stop mids) -> panelling to 62-70 (sage key) -> lit shades to 92-96 -> textiles (bedding+pillowcases, throw)
to common LCh targets in both frames (masks from the clean composite) -> MB1 rug placeholder to the brief (grey-blue L 77, C 5, h 205). Prints JSON."""
import json, os, sys, subprocess
import numpy as np, cv2
from scipy.interpolate import PchipInterpolator
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import s2
C = f'{s2.S2}/comp'; G = f'{s2.S2}/graded'; os.makedirs(G, exist_ok=True)
CURVE = {'MB0': ([0, 6.7, 49.2, 66.6, 83.3, 95, 100], [11, 13, 59, 72.5, 87.5, 96.5, 100]), 'MB1': ([0, 2.1, 53.9, 67.5, 86.7, 95, 100], [11, 13, 60, 73, 90, 96.5, 100])}
T = {'bed': (81.0, 10.5, 76.0), 'throw': (75.0, 15.5, 76.0)}
HARD = ['headboard', 'bed-posts', 'bed', 'nightstand-L', 'nightstand-R', 'bench', 'bench-throw', 'curtains', 'sconce', 'floor-lamp', 'candle-holders', 'nightstand-tray', 'nightstand-vase', 'trinket-dish', 'bench-basket']
ss = lambda e0, e1, x: np.clip((x - e0) / (e1 - e0), 0, 1)
d = lambda m, k: cv2.dilate(m, np.ones((2 * k + 1,) * 2, np.uint8)) > 0
def lab(i): return cv2.cvtColor(i.astype(np.float32) / 255, cv2.COLOR_BGR2Lab)
def bgr(x): return np.clip(np.rint(cv2.cvtColor(x.astype(np.float32), cv2.COLOR_Lab2BGR) * 255), 0, 255).astype(np.uint8)
def Ch(x): return np.hypot(x[..., 1], x[..., 2]), np.degrees(np.arctan2(x[..., 2], x[..., 1])) % 360
def lit_med(x, m):
    v = x[m]; L = v[:, 0]; lo, hi = np.percentile(L, [40, 90]); v = v[(L >= lo) & (L <= hi)]; return np.median(v, 0)


def base(fr, img):
    x = lab(img); x[..., 0] = PchipInterpolator(*CURVE[fr])(np.clip(x[..., 0], 0, 100)); c, h = Ch(x)
    P = s2.cmask(fr, ['panelling', 'cap-rail']); key = ss(92, 102, h) * (1 - ss(135, 150, h)) * ss(2, 4, c)
    w = cv2.GaussianBlur((d(P, 8) * key).astype(np.float32), (0, 0), 3); core = (cv2.erode(P, np.ones((15, 15), np.uint8)) > 0) & (key > .5)
    dP = float(np.clip(65.5 - np.median(x[..., 0][core]), 0, 8)); x[..., 0] += dP * w; return x, dP


def masks(fr, xc):
    c, h = Ch(xc); L = xc[..., 0]; R = cv2.GaussianBlur(d(s2.cmask(fr, ['bedding', 'throw', 'pillowcases']), 45).astype(np.float32), (0, 0), 20)
    hw = np.where(c < 4, 1.0, ss(25, 40, h) * (1 - ss(100, 115, h))); key = (1 - ss(16, 24, c)) * hw * ss(25, 35, L)
    hard = cv2.GaussianBlur(d(s2.cmask(fr, HARD), 6).astype(np.float32), (0, 0), 4); TX = R * key * (1 - hard)
    hp = L - cv2.GaussianBlur(L, (0, 0), 2.5); e = cv2.GaussianBlur(hp * hp, (0, 0), 5); TZ = d(s2.cmask(fr, ['throw']), 60) & (TX > .5)
    thr = np.percentile(e[TX > .5], 70); th = (TZ & (e > thr)).astype(np.uint8)
    th = cv2.morphologyEx(cv2.morphologyEx(th, cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8)), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(th); th = np.isin(lb, [i for i in range(1, n) if st[i, 4] > 4000])
    wth = cv2.GaussianBlur(th.astype(np.float32), (0, 0), 10) * TX; out = dict(bed=TX * (1 - wth), throw=wth)
    if fr == 'MB1':
        xb = cv2.GaussianBlur(xc, (0, 0), 2.5); cb, hb = Ch(xb); rk = d(s2.cmask(fr, ['rug']), 25) & ((cb < 9) | ((hb > 95) & (hb < 280))) & (xb[..., 0] < 58)
        rk = cv2.morphologyEx(cv2.morphologyEx(rk.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); n, lb, st, _ = cv2.connectedComponentsWithStats(rk)
        out['rug'] = cv2.GaussianBlur(np.isin(lb, [i for i in range(1, n) if st[i, 4] > 5000]).astype(np.float32), (0, 0), 1.5)
    return out


def textile(x, W, stats, excl):
    for k, (Lt, Ct, ht) in T.items():
        w = W[k] * (1 - excl); Lm, am, bm = stats[k]; dL = float(np.clip(Lt - Lm, -4, 4))
        x[..., 0] += dL * w; x[..., 1] += (Ct * np.cos(np.radians(ht)) - am) * w; x[..., 2] += (Ct * np.sin(np.radians(ht)) - bm) * w
    return x


def rug(x, w, st):
    Lm, am, bm = st; x[..., 0] += (77.0 + .5 * (x[..., 0] - Lm) - x[..., 0]) * w
    x[..., 1] += (-4.5 + .25 * (x[..., 1] - am) - x[..., 1]) * w; x[..., 2] += (-2.1 + .25 * (x[..., 2] - bm) - x[..., 2]) * w; return x


def shades(fr, x):
    S = s2.cmask(fr, ['sconce-L-shade', 'sconce-R-shade', 'floor-lamp-shade']); key = ss(65, 75, x[..., 0]); w = cv2.GaussianBlur((d(S, 10) * key).astype(np.float32), (0, 0), 2)
    core = (cv2.erode(S, np.ones((5, 5), np.uint8)) > 0) & (key > .5); dS = float(np.clip(93.5 - np.median(x[..., 0][core]), 0, 8))
    x[..., 0] += dS * w * (1 - ss(92, 98, x[..., 0])); return x, dS


if __name__ == '__main__':
    rep = {}
    for fr, sfx, plate in (('MB0', '0', s2.PLATE['MB0']), ('MB1', '1', s2.PLATE['MB1'])):
        xc, _ = base(fr, cv2.imread(f'{C}/clean{sfx}.png')); W = masks(fr, xc); stats = {k: lit_med(xc, W[k] > .8) for k in T}
        rst = None; r = dict(stats_before={k: [round(float(v), 1) for v in s] for k, s in stats.items()})
        for n, ex in (('def', 'clean'), ('clean', None), ('c2_', 'c2_'), ('c3_', 'c3_')):
            p = f'{C}/{n}{sfx}.png' if n.endswith('_') else f'{C}/{n}{sfx}.png'
            if not os.path.exists(p): continue
            x, dP = base(fr, cv2.imread(p)); x, dS = shades(fr, x)
            ea = cv2.imread(f'{C}/a-{ex}{sfx}.png', 0).astype(np.float32) / 255 if ex else 0
            x = textile(x, W, stats, ea)
            if rst is not None: x = rug(x, W['rug'], rst)
            cv2.imwrite(f'{G}/{n}{sfx}.png'.replace('_' + sfx, sfx), bgr(x)); r[f'{n}{sfx}'] = dict(panel_dL=round(dP, 1), shade_dL=round(dS, 1))
        xp, dP = base(fr, cv2.imread(plate)); cv2.imwrite(f'{G}/plate{sfx}.png', bgr(xp)); r['plate_panel_dL'] = round(dP, 1)
        for k in W: cv2.imwrite(f'{G}/w-{k}{sfx}.png', np.rint(W[k] * 255).astype(np.uint8))
        xg = lab(cv2.imread(f'{G}/clean{sfx}.png')); r['after_mask_med'] = {k: [round(float(v), 1) for v in lit_med(xg, W[k] > .8)] for k in W}
        rep[fr] = r
    print(json.dumps(rep))
