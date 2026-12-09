"""prescale2_m0mc.py: the table group of M0-MC to its card size in code (0 tokens), after the size gate against the table's own scale
(the fixed table, 120 cm = 903 px in the hero): the tray 279 px = 37 cm vs 23 (x0.62), the bowl 194 px = 25.8 cm vs 21.3 (x0.82), the
chamberstick saucers about +15% (x0.87). Nano missed the lamp sizes twice (E3, E4), so the method is code (the designer's waiver asked).
  python3.12 -I -B prescale2_m0mc.py <in.png> <masks_dir> <out.png>
The tray and bowl area is refilled from the table top along its grain (each row from the nearest table pixels left and right of the
group in the same row), the holders' from a small Telea inpaint on the runner; the masks tray/bowl/candles are rewritten scaled."""
import json, sys
import numpy as np, cv2


def scale(img, m, cx, cy, s):
    A = np.float32([[s, 0, cx * (1 - s)], [0, s, cy * (1 - s)]]); H, W = m.shape
    return (cv2.warpAffine(img, A, (W, H), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE),
            cv2.warpAffine(m.astype(np.float32), A, (W, H), flags=cv2.INTER_LINEAR))


def main(src, md, out):
    im = cv2.imread(src); H, W = im.shape[:2]; rd = lambda n: (cv2.imread(f'{md}/{n}.png', 0) > 127).astype(np.uint8)
    tr, bw, cd = rd('tray'), rd('bowl'), rd('candles'); grp = cv2.dilate(tr | bw, np.ones((9, 9), np.uint8))
    fill = im.copy(); ys, xs = np.nonzero(grp); x0, x1 = xs.min() - 4, xs.max() + 4
    for y in range(ys.min(), ys.max() + 1):   # the table top along its grain: blend the row's left and right table pixels
        row = grp[y]; xx = np.nonzero(row)[0]
        if not len(xx): continue
        a, b = xx.min(), xx.max(); L = im[y, max(a - 40, 0):a - 2].astype(np.float32); R = im[y, b + 3:min(b + 43, W)].astype(np.float32)
        for x in xx:
            t = (x - a) / max(b - a, 1); sl = L[(x - a) % max(len(L), 1)] if len(L) else R[0]; sr = R[(x - a) % max(len(R), 1)] if len(R) else sl
            fill[y, x] = np.clip(sl * (1 - t) + sr * t, 0, 255)
    fill = cv2.GaussianBlur(fill, (0, 0), 0.6) * grp[..., None] + fill * (1 - grp[..., None])
    ys, xs = np.nonzero(tr); tcx, tcy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    ti, tm = scale(im, tr, tcx, tcy, 0.62)
    ys, xs = np.nonzero(bw); bcx, bby = (xs.min() + xs.max()) / 2, float(ys.max())
    bi, bm = scale(im, bw, bcx, bby, 0.82)
    dy = (tcy + 4) - (bby - (bby - tcy) * 0) ; bm2 = np.roll(bm, int(round(tcy + 6 - bby)), 0); bi2 = np.roll(bi, int(round(tcy + 6 - bby)), 0)
    o = fill.astype(np.float32); tm = cv2.GaussianBlur(tm, (0, 0), 0.6)[..., None]; o = ti * tm + o * (1 - tm)
    bm2 = cv2.GaussianBlur(bm2, (0, 0), 0.6)[..., None]; o = bi2 * bm2 + o * (1 - bm2)
    o = o.astype(np.uint8); cm_new = np.zeros((H, W), np.float32)
    n, lb, st, _ = cv2.connectedComponentsWithStats(cd)
    holders = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] > 500]
    inp = cv2.inpaint(o, cv2.dilate(cd, np.ones((7, 7), np.uint8)), 7, cv2.INPAINT_TELEA)
    o2 = inp.astype(np.float32)
    for i in holders:   # each holder with its candle, about its base centre
        mi = (lb == i).astype(np.uint8); ys, xs = np.nonzero(mi); cx, by = (xs.min() + xs.max()) / 2, float(ys.max())
        hi, hm = scale(im, mi, cx, by, 0.87); hm = cv2.GaussianBlur(hm, (0, 0), 0.6); o2 = hi * hm[..., None] + o2 * (1 - hm[..., None]); cm_new = np.maximum(cm_new, hm)
    if not holders: o2 = o.astype(np.float32)
    cv2.imwrite(out, np.clip(o2, 0, 255).astype(np.uint8))
    cv2.imwrite(f'{md}/tray.png', (tm[..., 0] > 0.5).astype(np.uint8) * 255); cv2.imwrite(f'{md}/bowl.png', (bm2[..., 0] > 0.5).astype(np.uint8) * 255)
    if holders: cv2.imwrite(f'{md}/candles.png', (cm_new > 0.5).astype(np.uint8) * 255)
    print(json.dumps(dict(tray=[float(tcx), float(tcy), 0.62], bowl=[float(bcx), float(bby), 0.82, 'seated on the tray centre'], holders=len(holders))))


if __name__ == '__main__':
    main(*sys.argv[1:4])
