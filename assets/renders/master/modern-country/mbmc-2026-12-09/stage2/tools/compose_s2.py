"""compose_s2.py: paste registered returns into the canvas through diff masks inside fixed zones (RND2: zero change outside the alphas).
  python3.12 -I -B compose_s2.py <stage>   stage A: def0, clean0, def1, clean1 | B: c2/c3 and the shelf fix (when their -reg exist)"""
import json, os, sys
import numpy as np, cv2
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import s2
SC = s2.SC; S2 = s2.S2; C = f'{S2}/comp'; os.makedirs(C, exist_ok=True)


def alpha(name, base, zone, lo=11, hi=25, feather=1.5, grow=3, close=7, keep=0):
    fr, (x0, y0, x1, y1) = s2.CROPS[name]; reg = cv2.imread(f'{S2}/{name}-reg.png').astype(np.float32)
    org = base[y0:y1, x0:x1].astype(np.float32); d = np.abs(cv2.GaussianBlur(reg, (0, 0), 1.5) - cv2.GaussianBlur(org, (0, 0), 1.5)).max(2)
    Z = np.zeros(d.shape, bool); zx0, zy0, zx1, zy1 = zone; Z[max(0, zy0 - y0):zy1 - y0, max(0, zx0 - x0):zx1 - x0] = True
    lab, n = ndi.label((d > lo) & Z); ks = np.unique(lab[(d > hi) & Z]); m = np.isin(lab, ks[ks > 0])
    m = ndi.binary_fill_holes(cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((close, close), np.uint8)) > 0)
    if keep:
        n2, lb2, st2, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8)); big = np.argsort(st2[1:, 4])[::-1][:keep] + 1; m = np.isin(lb2, big)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); m = cv2.dilate(m, np.ones((2 * grow + 1,) * 2, np.uint8)) & Z
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), feather) * Z; A = np.zeros(base.shape[:2], np.float32); A[y0:y1, x0:x1] = a
    R = base.astype(np.float32).copy(); R[y0:y1, x0:x1] = reg; return A, R


def paste(base, A, R): return np.rint(base * (1 - A[..., None]) + R * A[..., None]).astype(np.uint8)


def save(n, img, A=None):
    cv2.imwrite(f'{C}/{n}.png', img)
    if A is not None: cv2.imwrite(f'{C}/a-{n}.png', np.rint(A * 255).astype(np.uint8))


if __name__ == '__main__':
    st = sys.argv[1]; out = {}
    H0, H1 = cv2.imread(s2.HERO['MB0']), cv2.imread(s2.HERO['MB1'])
    if st == 'A':
        A1, R = alpha('e1-mb0-left', H0, (110, 560, 320, 925)); A2, _ = alpha('e1-mb0-left', H0, (600, 780, 800, 1010)); Ae1 = np.maximum(A1, A2)
        d0 = paste(H0.astype(np.float32), Ae1, R); save('def0', d0, Ae1)
        Ac, R = alpha('e2-mb0-bed', d0, (980, 740, 1720, 1030), close=41); c0 = paste(d0.astype(np.float32), Ac, R); save('clean0', c0, Ac)
        Ac1, R = alpha('e3-mb1-right', H1, (1740, 690, 1990, 930), lo=6, feather=4); As, _ = alpha('e3-mb1-right', H1, (2040, 0, 2470, 290)); Ae3 = np.maximum(Ac1, As)
        d1 = paste(H1.astype(np.float32), Ae3, R); save('def1', d1, Ae3)
        Ak, R = alpha('e3-mb1-right', d1, (1080, 680, 1580, 915), close=41); c1 = paste(d1.astype(np.float32), Ak, R); save('clean1', c1, Ak)
        for k, A in dict(e1_sill=A1, e1_nightstand=A2, e2_cushions=Ac, e3_candles=Ac1, e3_shelf=As, e3_cushions=Ak).items():
            ys, xs = np.nonzero(A > 0.5); out[k] = dict(px=int((A > 0.5).sum()), bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None)
        out['rnd2_def0_outside'] = int((np.abs(d0.astype(int) - H0).max(2)[Ae1 == 0] > 0).sum()); out['rnd2_def1_outside'] = int((np.abs(d1.astype(int) - H1).max(2)[Ae3 == 0] > 0).sum())
        for n, img in (('e4-mb1-shelf', d1), ('c-mb0-bed', c0), ('c-mb1-bed', c1)): out[n] = 'sent earlier, kept' if os.path.exists(f'{S2}/send/{n}.png') else s2.send(n, img)
    print(json.dumps(out))


def quad(m):
    cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=cv2.contourArea).reshape(-1, 2).astype(np.float32)
    s, d = c.sum(1), c[:, 0] - c[:, 1]; return np.float32([c[s.argmin()], c[d.argmax()], c[s.argmax()], c[d.argmin()]])   # tl, tr, br, bl


def halves(A, xm):
    m = A > 0.5; l, r = m.copy(), m.copy(); l[:, xm:] = False; r[:, :xm] = False; return l, r


def stage_B():
    out = {}; rd = lambda n: cv2.imread(f'{C}/{n}.png'); ra = lambda n: cv2.imread(f'{C}/a-{n}.png', 0).astype(np.float32) / 255
    d1, c1, c0 = rd('def1'), rd('clean1'), rd('clean0')
    if os.path.exists(f'{S2}/e4-mb1-shelf-reg.png'):
        A4, R = alpha('e4-mb1-shelf', d1, (2040, 0, 2470, 290)); d1 = paste(d1.astype(np.float32), np.maximum(A4, 0), R); c1 = paste(c1.astype(np.float32), A4, R)
        save('def1', d1, np.maximum(ra('def1'), A4)); save('clean1', c1); out['e4_shelf'] = int((A4 > 0.5).sum())
    for n, crop, base, zone, kp in (('c2_0', 'c-mb0-bed', c0, (960, 700, 1760, 1060), 1), ('c3_0', 'c-mb0-bed', c0, (960, 700, 1760, 1060), 2), ('c2_1', 'c-mb1-bed', c1, (1060, 640, 1620, 940), 1)):
        if not os.path.exists(f'{S2}/{n}-reg.png'): continue
        os.replace(f'{S2}/{n}-reg.png', f'{S2}/{crop}-reg.png'); A, R = alpha(crop, base, zone, close=31, keep=kp); save(n, paste(base.astype(np.float32), A, R), A); os.replace(f'{S2}/{crop}-reg.png', f'{S2}/{n}-reg.png')
        out[n] = int((A > 0.5).sum())
    # C-3 in MB1 by code (0 tokens): per-cushion homography MB0 floral -> MB1 floral, warp the MB0 C-3 cushions, shading transferred from the MB1 floral
    if os.environ.get('C3_WARP'):   # withheld: shading transfer left a grey patch (stage 2 review); MB1 C-3 is an open item
        H0, H1 = cv2.imread(s2.HERO['MB0']).astype(np.float32), cv2.imread(s2.HERO['MB1']).astype(np.float32); F0, F1, A3 = ra('clean0'), ra('clean1'), ra('c3_0'); I3 = rd('c3_0').astype(np.float32)
        x0m = int(np.median(np.nonzero(F0 > 0.5)[1])); x1m = int(np.median(np.nonzero(F1 > 0.5)[1])); W3 = np.zeros_like(I3); WA = np.zeros_like(F1); WF = np.zeros_like(I3)
        for (m0, m1) in zip(halves(F0, x0m), halves(F1, x1m)):
            Hm = cv2.getPerspectiveTransform(quad(m0), quad(m1)); sz = (F1.shape[1], F1.shape[0])
            a = cv2.warpPerspective(A3 * cv2.dilate(m0.astype(np.uint8), np.ones((25, 25), np.uint8)), Hm, sz, flags=cv2.INTER_LINEAR)
            W3 = np.where(a[..., None] > WA[..., None], cv2.warpPerspective(I3, Hm, sz, flags=cv2.INTER_LANCZOS4), W3)
            WF = np.where(a[..., None] > WA[..., None], cv2.warpPerspective(H0, Hm, sz, flags=cv2.INTER_LINEAR), WF); WA = np.maximum(WA, a)
        lum = lambda x: cv2.GaussianBlur(x.mean(2), (0, 0), 9) + 1
        sh = np.clip(lum(H1 * (F1 > 0.5)[..., None]) / lum(WF * (F1 > 0.5)[..., None]), 0.6, 1.5) * (F1 > 0.5) + (F1 <= 0.5)
        W3 = np.clip(W3 * sh[..., None], 0, 255); WA = cv2.GaussianBlur(np.clip(WA, 0, 1), (0, 0), 0.8)
        save('c3_1', paste(c1.astype(np.float32), WA, W3), WA); out['c3_1_code'] = int((WA > 0.5).sum())
    print(json.dumps(out))


if __name__ == '__main__' and sys.argv[1] == 'B': stage_B()
