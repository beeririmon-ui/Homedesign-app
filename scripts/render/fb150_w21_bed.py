"""fb150_w21_bed.py [n ..] ($0): the bought bedding edits of the children's rooms as clean layers. The outline is drawn by hand; where a neighbour (pillow, cushion, toy, bedspread, basket)
lay on the cloth in the edit, the cloth goes on: the light and folds of a plain bedding layer of the same room (M), in the colour of the new cloth beside it, with its own weave (T)."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_w21_lib import ED, H, SC, W, WD, img, man, room  # noqa: E402

BED = {
 'boho-girl-K-girl': dict(M='d-bedding', T=[640, 1090, 760, 1200], nb=['pillowcase', 'cushions', 'bedspread'], P=[[455, 1000], [448, 1040], [449, 1095], [500, 1107], [566, 1118], [545, 1165], [528, 1204], [575, 1212], [627, 1240], [640, 1227], [700, 1237], [800, 1262], [860, 1277], [940, 1292], [1040, 1336], [1065, 1328], [1085, 1355], [1150, 1390], [1205, 1426], [1222, 1415], [1225, 1350], [1230, 1270], [1223, 1200], [1225, 1012], [1240, 1002], [1270, 1003], [1288, 1013], [1330, 995], [1400, 975], [1400, 955], [1300, 947], [1180, 930], [1080, 912], [1000, 903], [850, 908], [700, 930], [560, 955], [480, 985]]),
 'boho-boy-K-boy': dict(M='d-bedding', bl=16, T=[560, 1060, 660, 1140], nb=['pillowcase', 'cushions', 'bedspread'], P=[[455, 990], [449, 1010], [449, 1085], [500, 1098], [540, 1110], [525, 1150], [545, 1166], [590, 1161], [640, 1176], [662, 1165], [690, 1190], [735, 1202], [850, 1234], [1000, 1277], [1150, 1324], [1215, 1341], [1229, 1290], [1231, 1150], [1231, 1060], [1232, 994], [1262, 990], [1330, 975], [1380, 950], [1330, 938], [1250, 925], [1180, 915], [1040, 905], [900, 905], [800, 925], [700, 950], [600, 950], [500, 965]]),
 'mediterranean-boy-K-boy': dict(M='d-bedding', bl=16, T=[600, 1060, 690, 1150], nb=['pillowcase', 'cushions', 'bedspread', 'soft-toy', 'toy-basket'], P=[[462, 985], [457, 1005], [457, 1060], [461, 1100], [520, 1108], [572, 1118], [558, 1190], [600, 1206], [650, 1223], [665, 1192], [690, 1192], [740, 1207], [900, 1237], [1100, 1272], [1225, 1292], [1232, 1200], [1235, 1060], [1245, 1030], [1270, 1010], [1330, 1000], [1395, 994], [1395, 925], [1300, 915], [1150, 905], [1000, 900], [850, 905], [700, 940], [600, 960], [500, 970]]),
 'mediterranean-girl-K-girl': dict(M='d-bedding', T=[1090, 1100, 1220, 1230], nb=['pillowcase', 'cushions', 'soft-toy', 'toy-basket'], P=[[460, 997], [451, 1035], [455, 1080], [510, 1092], [582, 1108], [553, 1190], [600, 1201], [675, 1215], [700, 1185], [745, 1197], [850, 1232], [950, 1270], [1030, 1306], [1060, 1326], [1090, 1322], [1130, 1351], [1180, 1377], [1232, 1398], [1236, 1300], [1235, 1200], [1232, 1100], [1235, 1040], [1245, 1025], [1290, 1015], [1400, 1000], [1400, 985], [1300, 975], [1150, 965], [950, 945], [800, 955], [650, 985], [520, 985]]),
 'nordic-boy-K-boy': dict(M='pub-bedding', bl=16, T=[660, 1080, 760, 1180], nb=['pillowcase', 'cushions', 'bedspread'], P=[[455, 985], [447, 1010], [447, 1085], [540, 1106], [636, 1128], [603, 1235], [640, 1241], [690, 1265], [742, 1285], [755, 1267], [800, 1264], [900, 1287], [1000, 1327], [1100, 1347], [1180, 1372], [1200, 1400], [1255, 1418], [1258, 1360], [1252, 1200], [1243, 1120], [1243, 1000], [1290, 990], [1400, 965], [1400, 930], [1300, 920], [1200, 913], [1100, 903], [1000, 905], [900, 915], [800, 940], [700, 965], [600, 970], [500, 975]]),
 'nordic-girl-K-girl': dict(M='pub-bedding', T=[900, 1080, 1030, 1200], nb=['pillowcase', 'cushions', 'soft-toy'], P=[[455, 985], [448, 1005], [447, 1090], [550, 1112], [655, 1138], [627, 1220], [680, 1226], [720, 1239], [765, 1243], [780, 1227], [850, 1264], [950, 1292], [1060, 1322], [1110, 1361], [1130, 1376], [1180, 1387], [1232, 1428], [1238, 1400], [1236, 1200], [1234, 1000], [1260, 985], [1400, 980], [1400, 950], [1300, 935], [1205, 930], [1100, 912], [1000, 908], [900, 915], [800, 945], [700, 960], [560, 970]]),
 'japandi-boy-K-boy': dict(M='d-bedding', T=[1080, 1080, 1220, 1220], nb=['pillowcase', 'cushions', 'toy-basket'], P=[[450, 995], [441, 1020], [441, 1088], [560, 1115], [668, 1142], [645, 1170], [655, 1195], [700, 1202], [770, 1232], [900, 1257], [1050, 1287], [1150, 1297], [1165, 1327], [1210, 1372], [1250, 1415], [1285, 1436], [1310, 1400], [1365, 1325], [1350, 1283], [1400, 1271], [1500, 1231], [1600, 1181], [1661, 1191], [1655, 1140], [1620, 1070], [1570, 1020], [1500, 1000], [1400, 980], [1300, 975], [1250, 940], [1170, 924], [1100, 922], [950, 935], [800, 960], [650, 975], [500, 985]]),
 'japandi-girl-K-girl': dict(M='d-bedding', T=[1080, 1060, 1220, 1200], nb=['pillowcase', 'cushions', 'toy-basket'], P=[[460, 990], [452, 1010], [454, 1085], [520, 1100], [592, 1115], [567, 1165], [575, 1186], [640, 1193], [680, 1202], [695, 1187], [770, 1227], [900, 1272], [1050, 1312], [1105, 1311], [1115, 1331], [1160, 1356], [1200, 1391], [1235, 1426], [1255, 1391], [1310, 1300], [1335, 1266], [1400, 1241], [1480, 1211], [1570, 1161], [1610, 1166], [1645, 1206], [1650, 1145], [1610, 1080], [1570, 1030], [1500, 995], [1380, 975], [1250, 960], [1150, 945], [1050, 930], [800, 950], [650, 965], [540, 975]]),
 'modern-country-boy-K-boy': dict(M='d-bedding', bl=16, rest=1238, T=[590, 1090, 690, 1180], nb=['pillowcase', 'soft-toy', 'bedspread', 'toy-basket'], P=[[465, 1000], [457, 1015], [456, 1093], [520, 1108], [590, 1122], [553, 1190], [600, 1191], [655, 1213], [680, 1197], [740, 1241], [780, 1258], [950, 1290], [1100, 1330], [1200, 1362], [1225, 1376], [1236, 1330], [1238, 1040], [1238, 965], [1150, 935], [1050, 925], [900, 930], [800, 945], [700, 960], [600, 970], [500, 985]]),
 'modern-country-girl-K-girl': dict(M='d-bedding', rest=1238, T=[1090, 1100, 1220, 1230], nb=['pillowcase', 'soft-toy', 'cushions', 'toy-basket'], P=[[460, 995], [453, 1015], [451, 1080], [510, 1096], [574, 1112], [528, 1205], [560, 1211], [610, 1231], [655, 1259], [680, 1223], [760, 1243], [900, 1270], [1030, 1292], [1060, 1322], [1070, 1350], [1110, 1371], [1150, 1401], [1180, 1430], [1225, 1462], [1234, 1400], [1238, 1300], [1238, 1030], [1238, 935], [1150, 912], [1050, 890], [950, 890], [850, 905], [750, 935], [600, 970], [500, 985]]),
}


def bed(n, s='o3-bedding'):
    import fb148_cut as FC
    q = BED[n]
    E = FC.edit_full(W.load_cfg(f'{SC}/fb148/{n}/cfg.json'), s)[0].astype(np.float32)
    P = np.float32(q['P'])
    m = cv2.resize(cv2.fillPoly(np.zeros((H * 2, WD * 2), np.uint8), [np.int32(P * 2)], 255), (WD, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    a = np.clip((cv2.GaussianBlur(m, (0, 0), 3) - .5) * 3 + .5, 0, 1)
    N = np.zeros((H, WD), np.float32)
    for r in man(n)['layers']:
        if r['slot'] in q['nb']:
            N = np.maximum(N, img(n, r['_k'])[..., 3].astype(np.float32) / 255)
    N = cv2.dilate((N > .05).astype(np.uint8), np.ones((25, 25), np.uint8)).astype(np.float32)
    Nw = cv2.GaussianBlur(N, (0, 0), 5)[..., None]
    M = img(n, q['M']).astype(np.float32)
    ma = cv2.erode((M[..., 3] > 200).astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32)[..., None]
    g = lambda i, k: cv2.GaussianBlur(i, (0, 0), k)  # noqa: E731
    bl = q.get('bl', 9)
    # M's light and folds; where M has no cloth, far smoothing of it
    lf = g(M[..., :3] * ma, bl) / np.maximum(g(ma[..., 0], bl), 1e-3)[..., None]
    sm = lambda i, k: cv2.resize(g(cv2.resize(i, None, fx=.125, fy=.125, interpolation=cv2.INTER_AREA), k / 8), (WD, H), interpolation=cv2.INTER_LINEAR)  # noqa: E731
    far = sm(M[..., :3] * ma, 60) / np.maximum(sm(ma[..., 0], 60), 1e-4)[..., None]
    w = np.clip(g(ma[..., 0], bl) * 2 - .3, 0, 1)[..., None]
    lf = lf * w + far * (1 - w)
    vis = (cv2.erode((m > .9).astype(np.uint8), np.ones((25, 25), np.uint8)) > 0) & (cv2.dilate(N, np.ones((15, 15), np.uint8)) < .5) & (w[..., 0] > .8)
    # one colour step for the whole cloth (the two lights of the edit and of M differ, a local fit runs away), the depth of the folds of M a little softer
    c0, c1 = np.median(lf[vis], 0), np.median(g(E, bl)[vis], 0)
    lf = np.clip(c1 + (lf - c0) * (c1 / c0) * .75, 6, 246)
    # and the light of the edit close to the seam
    v = vis.astype(np.float32)
    near = sm((g(E, bl) - lf) * v[..., None], 40) / np.maximum(sm(v, 40), 1e-3)[..., None]
    k = np.clip(sm(v, 40) * 4, 0, 1)[..., None]
    lf = lf + np.clip(near, -28, 28) * k
    lf = np.clip(lf, c1 * .52, c1 * 1.1)
    x0, y0, x1, y1 = q['T']
    t = E[y0:y1, x0:x1]
    t = np.clip(t - g(t, 1.8), -9, 9)          # the weave only, no folds: a tile of folds makes a pattern
    t = np.vstack([np.hstack([t, t[:, ::-1]]), np.hstack([t[::-1], t[::-1, ::-1]])])
    ty = np.tile(t, (H // t.shape[0] + 1, WD // t.shape[1] + 1, 1))[:H, :WD]
    cloth = np.clip(lf + ty, 0, 250)
    E = E * (1 - Nw) + cloth * Nw
    b = room(n, skip=['bedding'] + q['nb'], light=False).astype(np.float32)
    if q.get('rest'):        # the cloth seen between the spindles of the footboard: M's own cut, in the new colour
        z = (np.arange(WD) >= q['rest'])[None]
        a = np.where(z, M[..., 3] / 255, a)
        Mt = np.clip(M[..., :3] * (c1 / c0) * .97, 0, 250)
        E = np.where(z[..., None], Mt, E)
    y = lambda i: g(i @ np.float32([.114, .587, .299]), 1.5) + 2  # noqa: E731
    hard = (a > .5).astype(np.uint8)
    d = cv2.distanceTransform(1 - hard, cv2.DIST_L2, 5)
    E0 = FC.edit_full(W.load_cfg(f'{SC}/fb148/{n}/cfg.json'), s)[0].astype(np.float32)
    r = np.clip(y(E0) / y(b), .35, 1)
    z = np.zeros((H, WD), np.float32)
    z[1085:1480, 500:1235 if q.get('rest') else 1700] = 1
    z *= 1 - np.clip(N, 0, 1)
    S = 1 - g((1 - r) * np.clip(1.25 - d / 24, 0, 1) * z, 2)
    S[hard > 0] = 1
    L = np.dstack([np.clip(E + .5, 0, 255), a * 255 + .5]).astype(np.uint8)
    L[L[..., 3] < 3] = 0
    S = np.clip(S * 255 + .5, 0, 255).astype(np.uint8)
    S[S > 252] = 255
    dd = f'{SC}/fb148/{n}/{s}'
    cv2.imwrite(dd + '/layer.png', L)
    cv2.imwrite(dd + '/shadow.png', S)
    ys, xs = np.nonzero(L[..., 3] > 127)
    bb = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    json.dump(dict(step=s, by='fb150_w21_hand.py', cut_by='fb150_w21_bed.py', bbox_px=bb), open(dd + '/cut.json', 'w'), indent=1)
    print(n, s, bb, ED.gates('bedding', L, S).get('ok'))


if __name__ == '__main__':
    for n in sys.argv[1:] or BED:
        bed(n)
