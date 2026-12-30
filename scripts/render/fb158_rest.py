"""fb158_rest.py ($0): what lies on the bed carries pieces of the old bedding in its own layer (they do not show on the default, but every new cover shows them).
rest(f, slot, product) -> the layer without them: px at its outline that are the same as the old bedding under them, plus the pieces named by eye (HAND).
fb158_rest.py <out.jpg> <row> ..   what is taken off, in green"""
from fb158_bed import *  # noqa: F401,F403

G = 'girl.warm-modern'
HAND = {('girl.japandi', 'bedspread', 'bedspread-cj-six-layer-gauze-quilt'): dict(off=[[(690, 1100), (720, 1100), (722.5, 1088), (729, 1072), (738, 1055), (752, 1038), (766, 1025), (783, 1015), (800, 1010), (820, 1006), (850, 1001.5), (850, 985), (690, 985)]]),
        ('girl.japandi', 'pillowcase', 'pillowcase-cj-washed-linen-envelope-pair-48x74-light-khaki'): dict(off=[[(560, 1060), (560, 1016), (610, 1003), (660, 994), (720, 978), (790, 963), (900, 962), (900, 1060)]]),
        ('boy.japandi', 'pillowcase', '*'): dict(off=[[(519, 1009), (535, 998), (548, 992), (562, 986.5), (600, 978.5), (640, 971.5), (652, 969.5), (656, 990), (600, 1000), (519, 1030)]]),
        ('girl.nordic', 'cushions', 'cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master'): dict(move=(-34, 27)), ('girl.nordic', 'cushions', '*'): dict(move=(0, 40)),
        (G, 'pillowcase', '*'): dict(off=[[(645, 975), (652, 954), (665, 951), (700, 941), (740, 929), (780, 917), (815, 907), (838, 902.5), (880, 900), (920, 898), (938, 893), (1000, 884), (1030, 884), (1030, 975)]]),
        (G, 'bedspread', '*'): dict(off=[[(1080, 950), (1080, 973), (1095, 970.5), (1130, 965), (1130, 950)], [(1285, 930), (1285, 947.5), (1300, 949.5), (1322, 956), (1348, 956), (1348, 930)],
                                         [(1166, 1135), (1172, 1108), (1180, 1080), (1194, 1055), (1213, 1036), (1236, 1024), (1247, 1024), (1238, 1060), (1235, 1140), (1190, 1180), (1180, 1216), (1152, 1216), (1161, 1165)],
                                         [(1030, 1208), (1050, 1203), (1070, 1200), (1088, 1206), (1106, 1211), (1106, 1218), (1030, 1218)],
                                         [(940, 1183), (957, 1181), (957, 1200), (965, 1204), (975, 1199), (1000, 1207), (1040, 1212), (1070, 1212), (1100, 1211), (1130, 1213), (1156, 1212), (1165, 1212), (1165, 1262), (930, 1262), (930, 1183)], [(955, 1066), (960, 1040), (984, 1012), (986, 1016), (977, 1036), (965, 1062)], [(1190, 1130), (1230, 1130), (1230, 1190), (1190, 1190)]]),
        (G, 'soft-toy', '*'): dict(off=[[(719, 933), (727, 930), (733, 937), (741, 943.5), (750, 945.5), (756, 942.5), (759, 935), (760, 927), (767, 935), (775, 938), (781, 936), (784, 928), (787, 918), (792, 918), (806, 922), (806, 936), (775, 950), (735, 950), (719, 938)]]),
        (G, 'cushions', '*'): dict(move=(0, 15)),
        (G, 'toy-basket', 'basket-cj-cotton-rope-white-l'): dict(off=[[(735, 1030), (768, 1030), (768, 1090), (752, 1092), (735, 1080)], [(685, 1055), (705, 1055), (702, 1096), (690, 1100)]]),
        (G, 'toy-basket', 'toy-basket-cj-jute-rope-cylinder'): dict(off=[[(660, 1020), (980, 1020), (972, 1120), (966, 1143), (950, 1141), (938, 1137), (925, 1136), (912, 1139), (905, 1125), (895, 1111), (884, 1104), (868, 1101), (850, 1104), (836, 1113), (829, 1127), (827, 1136), (812, 1134), (797, 1137), (784, 1142), (777, 1118), (768, 1096), (757, 1083), (742, 1079), (727, 1083), (717, 1094), (714, 1112), (716, 1150), (712, 1170), (717, 1190), (717, 1262), (660, 1262)], [(730, 1144), (728, 1115), (733, 1096), (744, 1089), (755, 1092), (763, 1110), (770, 1138), (750, 1141)], [(1021, 1240), (1090, 1240), (1090, 1362), (1021, 1335)]])}      # (frame, slot, product or '*') -> dict(off=[polygons, taken off], keep=[polygons, never taken off])


def rest(f, sl, pr=None):
    pr = pr or row(f, sl)['product']
    nb = near(f)
    L, S = nb[sl] if sl in nb and pr == row(f, sl)['product'] else pair_of(f, sl, pr)
    h = next((HAND[k] for k in ((f, sl, pr), (f, sl, '*')) if k in HAND), {})
    B = picture(f, swap=nb, upto=sl, light=False)
    bed = im(row(f, 'bedding')['layer'])[..., 3] > 127
    if S is not None:
        B = B * (S.astype(np.float32) / 255 if S.ndim == 3 else (S.astype(np.float32) / 255)[..., None])
    A = L[..., 3] > 0
    d = np.abs(cv2.GaussianBlur(L[..., :3].astype(np.float32), (0, 0), 1) - cv2.GaussianBlur(B, (0, 0), 1)).max(2)
    same = (d < h.get('t', 16)) & A & bed
    same = cv2.morphologyEx(same.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    out = (~A).astype(np.uint8)
    n, c = cv2.connectedComponents((same | out).astype(np.uint8), connectivity=4)
    t = np.zeros(n, bool)
    t[np.unique(c[(out > 0)])] = True
    t[0] = False
    off = (t[c] & (same > 0)).astype(np.uint8)
    off = cv2.morphologyEx(off, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) if h.get('auto', 0) else off * 0
    for p in h.get('keep', []):
        cv2.fillPoly(off, [np.int32(p)], 0)
    for p in h.get('off', []):
        cv2.fillPoly(off, [np.int32(p)], 1)
    if h.get('move'):
        M = np.float32([[1, 0, h['move'][0]], [0, 1, h['move'][1]]])
        return cv2.warpAffine(L, M, (WD, H)), None if S is None else cv2.warpAffine(S, M, (WD, H), borderValue=(255,) * 4), off
    # crumbs that stay without the piece
    k = (A & (off == 0) & (L[..., 3] > 127)).astype(np.uint8)
    n, c, st, _ = cv2.connectedComponentsWithStats(k)
    if n > 1:
        small = np.isin(c, [i for i in range(1, n) if st[i, 4] < .02 * st[1:, 4].max()])
        off |= (small & bed).astype(np.uint8)
    off &= A.astype(np.uint8)
    if off.sum() < 40:
        return L, S, off
    a = L[..., 3].astype(np.float32) / 255
    a = np.minimum(a, 1 - cv2.GaussianBlur(cv2.dilate(off, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), .7))
    L = L.copy()
    L[..., 3] = np.uint8(a * 255 + .5)
    L[L[..., 3] < 3] = 0
    return L, S, off


def beside(f):
    """the default layers above the bedding, without pieces of the old one: swap for picture()"""
    s = near(f)
    for (f_, sl, pr) in HAND:
        if f_ == f and pr in ('*', row(f, sl)['product']):
            s[sl] = rest(f, sl)[:2]
    return s


if __name__ == '__main__':
    R = []
    for n in sys.argv[2:]:
        f = BYN[n]['frame']
        x0, y0, x1, y1 = crop(f)
        for sl in up(f):
            if sl not in UP:
                continue
            for pr in [row(f, sl)['product'], *frame(f)['wheels'].get(sl, {})]:
                L, S, off = rest(f, sl, pr)
                q = over(np.full((H, WD, 3), (200., 60, 0)), pair_of(f, sl, pr)[0], None)
                q[off > 0] = (0, 255, 0)
                q = cv2.resize(q[y0:y1, x0:x1], (900, 506), interpolation=cv2.INTER_AREA).astype(np.uint8)
                for g in range(x0 // 100 * 100 + 100, x1, 100):
                    cv2.putText(q, str(g), (int((g - x0) * 900 / (x1 - x0)), 505), 0, .3, (255, 255, 255), 1)
                for g in range(y0 // 50 * 50 + 50, y1, 50):
                    cv2.putText(q, str(g), (0, int((g - y0) * 900 / (x1 - x0))), 0, .3, (255, 255, 255), 1)
                cv2.putText(q, f'{n} {f} {sl} {pr[:50]} {int(off.sum())}', (4, 14), 0, .42, (255, 255, 255), 1)
                R.append(q)
    if len(R) % 2:
        R.append(R[-1] * 0)
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(R[i:i + 2]) for i in range(0, len(R), 2)]), [1, 90])
