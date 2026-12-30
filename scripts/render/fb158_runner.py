"""fb158_runner.py ($0): row 103, the runner of the round table cut whole from its drawing (job t2): with its hanging end and fringe, and on under the vase and the candle holders, so any option may stand on it.
fb158_runner.py -> $W158/opt/103"""
from fb158_mend import polys
from fb158_near import softshadow
from fb158_text import slot  # noqa: F401
from fb158_lib import *  # noqa: F401,F403

TOP = [(1335, 873), (1291, 867.5), (1230, 863), (1185, 859), (1150.6, 856.5), (1116, 851.5), (1094, 851), (1020, 860), (955, 869), (860, 880.5), (745, 896), (600, 914.5), (520, 925), (461, 932.7), (369, 945.4), (326.5, 952), (305, 955.8), (294, 961.5), (288, 971), (285, 988), (283.5, 1015), (282, 1042), (281, 1064.6)]
BOT = [(549, 1140), (551.5, 1115), (553.5, 1084.6), (556.5, 1054), (563, 1031), (572.7, 1009.6), (584, 1000.8), (599.6, 999), (640, 991.5), (755, 971.7), (930, 942.6), (1130, 911), (1230, 895.2), (1340, 876)]
FRINGE = [(300, 1040), (281, 1060), (276, 1075), (275, 1100), (269, 1117.5), (277.5, 1125.5), (297.5, 1126), (319, 1133), (329, 1136), (347.5, 1138), (362.5, 1144), (381, 1147.5), (387.5, 1154), (414, 1155), (416, 1162.5), (437.5, 1167.5), (455, 1172.5), (476, 1181), (497.5, 1190), (516, 1196), (521, 1201), (540, 1206), (553.5, 1203.5), (550.5, 1180), (547, 1155), (549, 1137.5), (540, 1080)]
HIDE = [[(842, 850), (946, 850), (944, 900), (934, 916), (900, 921), (858, 917)], [(500, 895), (618, 895), (618, 925), (596, 937), (560, 941), (520, 937)], [(650, 875), (762, 875), (762, 905), (740, 919), (700, 923), (668, 917)]]
LOOPS = [440, 540, 620, 705, 790, 865, 945, 1020]


def main():
    p = next(q for q in __import__('glob').glob(f'{SC}/edit/t*/103-big.png'))
    big = cv2.imread(p)
    x0, y0, x1, y1 = next(t for t in json.load(open(os.path.dirname(p) + '/tiles.json')) if t['id'] == '103')['box']
    r = (x1 - x0) / big.shape[1]
    T = cv2.warpAffine(big, np.float32([[r, 0, x0], [0, r, y0]]), (WD, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    a = polys([TOP + [(281, 1066), (548, 1146)] + BOT], .5)
    a = np.maximum(a, polys([FRINGE], .5))
    k = (a > .4).astype(np.uint8)
    n, cc, st, _ = cv2.connectedComponentsWithStats(k)
    a = a * np.isin(cc, [i for i in range(1, n) if st[i, 4] == st[1:, 4].max()] + [0]) * (cv2.dilate(k, np.ones((3, 3), np.uint8)) > 0)
    # the pattern repeats along the runner: what is hidden is read three loops further
    Q = cv2.getPerspectiveTransform(np.float32([(300, 958), (590, 1000), (1341, 877), (1094, 851)]), np.float32([(0, 0), (0, 1), (10, 1), (10, 0)]))
    w_ = lambda P, M: cv2.perspectiveTransform(np.float32(P).reshape(-1, 1, 2), M).reshape(-1, 2)  # noqa: E731
    mid = [(330 + v / 2, 0) for v in LOOPS]
    cy = np.interp([m[0] for m in mid], [330, 600, 850, 1100], [978, 938, 906, 875])
    u = w_([(m[0], y) for m, y in zip(mid, cy)], Q)
    per = np.polyfit(range(len(u)), u[:, 0], 1)[0]
    print('loops at u', u.round(2).tolist(), 'period', per)
    yy, xx = np.mgrid[840:950, 480:960].astype(np.float32)
    uv = w_(np.dstack([xx, yy]).reshape(-1, 2), Q)
    m = np.zeros((H, WD), np.float32)
    for i, h in enumerate(HIDE):
        s = [-3, -3, 3][i] * per
        q = uv + np.float32([s, 0])
        g = w_(q, np.linalg.inv(Q)).reshape(*xx.shape, 2).astype(np.float32)
        N = cv2.remap(T, g[..., 0], g[..., 1], cv2.INTER_CUBIC)
        w = polys([h], 2.)[840:950, 480:960]
        lo = lambda v: cv2.GaussianBlur(v, (0, 0), 14)  # noqa: E731
        ring = (cv2.dilate((w > .02).astype(np.uint8), np.ones((25, 25), np.uint8)) * (w < .02) * (a[840:950, 480:960] > .95)).astype(np.float32)
        t = T[840:950, 480:960]
        dl = ((t - N) * ring[..., None]).sum((0, 1)) / max(ring.sum(), 1)
        T[840:950, 480:960] = t * (1 - w[..., None]) + np.clip(N + dl, 0, 255) * w[..., None]
        m[840:950, 480:960] = np.maximum(m[840:950, 480:960], w)
        print(i, dl.round(1))
    # the fringe of the SKU is cream all along: the sand threads under the bands too
    z = polys([[(296, 1067), (331, 1074), (383, 1090), (418, 1093), (474, 1113), (520, 1129), (520, 1205), (474, 1190), (418, 1165), (383, 1156), (331, 1140), (296, 1130)]], 1.2)
    l_ = cv2.cvtColor(np.float32(np.clip(T, 0, 255) / 255), cv2.COLOR_BGR2LAB)
    q = z * np.clip((np.hypot(l_[..., 1], l_[..., 2]) - 14) / 5, 0, 1) * np.clip((l_[..., 0] - 25) / 12, 0, 1)
    q = cv2.GaussianBlur(q, (0, 0), .8)[..., None]
    n_ = np.dstack([np.clip(l_[..., 0] * 1.27, 0, 90), l_[..., 1] * .3, l_[..., 2] * .5])
    T = cv2.cvtColor(np.float32(l_ * (1 - q) + n_ * q), cv2.COLOR_LAB2BGR).clip(0, 1) * 255
    # px at the rim take the colour of the cloth inside, not of the table
    c = (cv2.erode((a > .97).astype(np.uint8), np.ones((3, 3), np.uint8))).astype(np.float32)
    w = cv2.GaussianBlur(c, (0, 0), 1.6)[..., None]
    C = np.where((c > 0)[..., None] | (w < 1e-3), T, cv2.GaussianBlur(T * c[..., None], (0, 0), 1.6) / np.maximum(w, 1e-3))
    L = np.dstack([C, a * 255])
    L[L[..., 3] < 3] = 0
    S = softshadow(a, ((1, 2, 2, .3), (2, 3, 2.5, .34), (5, 6, 7, .2)))
    from fb158_fix21 import white
    S = white(S, [[(600, 700), (1500, 700), (1500, 868), (1100, 848), (850, 876), (300, 950), (200, 950), (200, 700)]])
    o = f'{SC}/opt/103'
    cv2.imwrite(o + '/layer.png', np.clip(L + .5, 0, 255).astype(np.uint8))
    cv2.imwrite(o + '/shadow.png', S)
    d = json.load(open(o + '/cut.json'))
    ys, xs = np.nonzero(a > .5)
    d.update(by='fb158_runner.py', fit='outline traced on the drawing, fringe and all', bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1])
    json.dump(d, open(o + '/cut.json', 'w'))


if __name__ == '__main__':
    main()
