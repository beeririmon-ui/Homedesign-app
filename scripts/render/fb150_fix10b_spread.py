"""fb150_fix10b_spread.py ($0): modern-country boy: the light yellow bedspread was dyed from the first khaki cut, with its basket-shaped holes. The khaki -v2
closed them; here the same closed part takes the yellow: the change of tone khaki -> yellow is measured on the px round it. A new file."""
import os

import cv2
import numpy as np

from fb150_fix10_basket import BS, ED, K1, K2, R, SCR, WCF, clean, g1, its, lab, rd, room, W, base  # noqa: F401

NAME = 'bedspread/bedspread-cj-six-layer-gauze-quilt--wc-light-yellow'
Y, YS = rd(WCF + NAME + '.png'), g1(rd(WCF.replace('layers', 'shadows') + NAME + '.png'))
k1, k2 = K1[0], K2[0]
ch = cv2.dilate(((np.abs(k1.astype(int) - k2).max(2) > 0) & (k2[..., 3] > 0)).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
ch[:, :700] = ch[:, 1160:] = ch[:960] = ch[1420:] = False
ok = ((k1[..., 3] > 250) & (Y[..., 3] > 250) & ~ch).astype(np.float32)
a, b, c = lab(k1[..., :3]), lab(Y[..., :3]), lab(k2[..., :3])
near = (cv2.dilate(ch.astype(np.uint8), np.ones((121, 121), np.uint8)) > 0) & (ok > 0)
fit = [np.polyfit(a[near][:, 0], b[near][:, i], 2) for i in range(3)]          # the dye is one curve of the cloth's own light
o = np.dstack([np.polyval(f, c[..., 0]) for f in fit]).astype(np.float32)
px = np.clip(cv2.cvtColor(o, cv2.COLOR_LAB2BGR) * 255 + .5, 0, 255)
w = cv2.GaussianBlur(ch.astype(np.float32), (0, 0), 1.4)[..., None]
w = np.where(ch[..., None] & (Y[..., 3:] < 250) & (k2[..., 3:] > 0), 1, np.where(Y[..., 3:] > 0, w, 0))
N = Y.copy()
N[..., :3] = np.where(k2[..., 3:] > 0, np.rint(Y[..., :3] * (1 - w) + px * w), Y[..., :3])
N[..., 3] = np.where(ch, np.maximum(Y[..., 3], k2[..., 3]), Y[..., 3])
N[N[..., 3] == 0] = 0
if __name__ == '__main__':
    res = [float(np.abs(np.polyval(f, a[near][:, 0]) - b[near][:, i]).mean()) for i, f in enumerate(fit)]
    print('fit error Lab', np.round(res, 2), 'changed px', int((N != Y).any(2).sum()), 'gates', ED.gates('bedspread', N, YS)['ok'])
    for d, i in (('layers', N), ('shadows', YS)):
        p = os.path.join(R, WCF.replace('layers', d) + NAME + '--v2.png')
        if os.path.exists(p) and not np.array_equal(cv2.imread(p, -1), i):
            raise SystemExit('exists and differs: ' + p)
        cv2.imwrite(p, i, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    rat, _ = clean(), None
    jute = (rd(WCF + 'toy-basket/toy-basket-cj-jute-rope-cylinder-v2.png'), its['toy-basket'][1])
    s = (slice(900, 1530), slice(640, 1300))
    T = [cv2.resize(i[s], None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC) for i in (room(rat, (Y, YS)), room(rat, (N, YS)), room(jute, (Y, YS)), room(jute, (N, YS)))]
    A, B_ = room(rat, (Y, YS)), room(rat, (N, YS))
    reg = (Y[..., 3] > 0) | (N[..., 3] > 0) | (YS < 255)
    print('rnd2 outside', int(((np.abs(A.astype(int) - B_).max(2) > 0) & ~reg).sum()))
    cv2.imwrite(SCR + '/ly.jpg', np.vstack([np.hstack(T[:2]), np.hstack(T[2:])]), [1, 90])
