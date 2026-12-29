"""fb150_w21_hand.py [step|n ..] ($0): a bought room edit cut with an outline drawn by hand on the grid view.
HAND: {n, step, p: [smooth outlines], s: [sharp outlines], minus: [..], fill: [[poly, dx, dy], ..] (a neighbour that stood on the cloth in the edit: clean cloth from dx, dy away),
sh: [inf, clip box | None, k] the edit's own darkening round the piece, cast: [[dx, dy, blur, k, box], ..] instead, lab: {dL, da, db, kab}}"""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_w21_lib import ED, H, SC, W, WD, room, slot_of  # noqa: E402
from fb150_w21_mat import spline  # noqa: E402

G, B = 'boho-girl-K-girl', 'boho-boy-K-boy'
HAND = [
 dict(n='modern-country-master-MB0', step='o3-throw', p=[[[626, 1240], [640, 1195], [672, 1140], [700, 1098], [745, 1062], [800, 1032], [860, 1012], [930, 1006], [1050, 1010], [1150, 1014], [1300, 1010], [1500, 1006], [1700, 1012], [1840, 1022], [1920, 1040], [1970, 1062], [1998, 1088], [1950, 1073], [1900, 1075], [1860, 1088], [1833, 1096], [1822, 1130], [1812, 1180], [1808, 1240], [1800, 1300], [1790, 1350], [1778, 1400], [1772, 1428], [1700, 1433], [1625, 1428], [1580, 1405], [1540, 1380], [1490, 1360], [1430, 1345], [1380, 1330], [1330, 1306], [1280, 1280], [1246, 1255], [1200, 1230], [1150, 1200], [1110, 1160], [1075, 1132], [1058, 1123], [1035, 1128], [1005, 1128], [975, 1108], [950, 1094], [920, 1100], [890, 1112], [830, 1112], [770, 1112], [735, 1125], [700, 1155], [668, 1200], [650, 1245]]], sh=[26, None, 1]),
 dict(n='modern-country-master-MB1', step='o3-throw', p=[[[350, 968], [420, 948], [485, 930], [530, 910], [600, 900], [625, 896], [670, 900], [730, 893], [780, 890], [860, 898], [950, 902], [1060, 898], [1130, 900], [1200, 910], [1300, 922], [1400, 938], [1470, 958], [1510, 990], [1530, 1040], [1542, 1100], [1555, 1150], [1564, 1200], [1567, 1218], [1530, 1236], [1470, 1258], [1467, 1280], [1440, 1287], [1380, 1294], [1358, 1312], [1355, 1340], [1310, 1355], [1250, 1382], [1200, 1420], [1178, 1440], [1174, 1380], [1170, 1280], [1165, 1230], [1158, 1190], [1140, 1150], [1115, 1110], [1085, 1080], [1040, 1062], [960, 1048], [860, 1036], [740, 1018], [620, 1000], [500, 984], [420, 973]]], sh=[34, [1100, 1150, 1800, 1500], 1]),
 dict(n='nordic-master-MB1', step='o3-bench-throw', p=[[[112, 1135], [125, 1120], [180, 1102], [260, 1082], [340, 1062], [410, 1056], [470, 1066], [520, 1072], [570, 1078], [610, 1096], [660, 1093], [700, 1102], [725, 1120], [790, 1130], [860, 1150], [890, 1175], [906, 1195], [900, 1230], [886, 1286], [850, 1280], [800, 1262], [750, 1238], [712, 1210], [660, 1212], [600, 1215], [585, 1222], [540, 1227], [505, 1230], [480, 1250], [450, 1300], [420, 1350], [395, 1390], [360, 1430], [354, 1455], [340, 1495], [316, 1494], [308, 1460], [305, 1430], [275, 1420], [250, 1400], [246, 1360], [215, 1350], [180, 1360], [145, 1345], [126, 1335], [124, 1270], [116, 1190]]], sh=[40, [40, 1040, 960, 1530], .9]),
 dict(n=G, step='o3-bedspread', p=[[[632, 1240], [634, 1170], [645, 1110], [665, 1055], [692, 1010], [735, 985], [790, 966], [830, 958], [880, 940], [960, 915], [1080, 912], [1120, 918], [1180, 928], [1260, 940], [1330, 950], [1400, 956]], ], s=[], raw_poly=[[632, 1243], [633, 1170], [645, 1110], [665, 1055], [692, 1010], [735, 985], [790, 966], [830, 955], [880, 930], [960, 912], [1080, 916], [1120, 920], [1190, 931], [1260, 941], [1330, 949], [1400, 956], [1400, 975], [1330, 995], [1288, 1013], [1270, 1003], [1240, 1002], [1225, 1012], [1224, 1100], [1223, 1200], [1230, 1260], [1222, 1346], [1180, 1346], [1140, 1336], [1100, 1318], [1070, 1308], [1010, 1300], [960, 1280], [900, 1272], [850, 1267], [800, 1256], [755, 1250], [748, 1266], [700, 1256]],
      fill=[[[[812, 962], [830, 925], [940, 900], [1050, 905], [1180, 978], [1100, 985], [1000, 1012], [960, 1020]], 60, 95]], sh=[16, [600, 1180, 1300, 1345], 1], lab=dict(da=-2.5, db=2.5)),
 dict(n=B, step='o3-bedspread', raw_poly=[[690, 1264], [689, 1190], [698, 1110], [720, 1050], [750, 1005], [790, 980], [860, 960], [930, 935], [1040, 915], [1160, 923], [1200, 928], [1250, 937], [1330, 940], [1380, 950], [1330, 975], [1262, 990], [1232, 994], [1231, 1060], [1230, 1150], [1233, 1200], [1228, 1290], [1217, 1374], [1160, 1360], [1110, 1345], [1070, 1322], [1030, 1308], [940, 1310], [860, 1297], [830, 1286], [815, 1282], [810, 1294], [770, 1286], [740, 1272]],
      fill=[[[[800, 940], [830, 905], [960, 890], [1100, 900], [1195, 960], [1080, 970], [1000, 975], [935, 995]], 40, 95]], sh=[16, [650, 1180, 1300, 1420], 1], lab=dict(da=-2, db=2)),
]


def hand(q):
    import fb148_cut as FC
    n, s = q['n'], q['step']
    E = FC.edit_full(W.load_cfg(f'{SC}/fb148/{n}/cfg.json'), s)[0].astype(np.float32)
    P = [spline(p) for p in q.get('p', [])] if not q.get('raw_poly') else []
    P += [np.float32(p) for p in q.get('s', [])]
    if q.get('raw_poly'):
        P.append(np.float32(q['raw_poly']))
    m = np.zeros((H * 2, WD * 2), np.uint8)
    for p in P:
        cv2.fillPoly(m, [np.int32(p * 2)], 255)
    for p in q.get('minus', []):
        cv2.fillPoly(m, [np.int32(np.float32(p) * 2)], 0)
    a = cv2.GaussianBlur(cv2.resize(m, (WD, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, (0, 0), q.get('soft', 1.0))
    if q.get('raw_poly'):         # straight pieces between the points: rounded a little
        a = np.clip((cv2.GaussianBlur(a, (0, 0), 3) - .5) * 3.2 + .5, 0, 1)
    b = room(n, skip=[slot_of(n, s)], light=False).astype(np.float32)
    for pl, dx, dy in q.get('fill', []):
        w = cv2.GaussianBlur(cv2.fillPoly(np.zeros((H, WD), np.float32), [np.int32(pl)], 1), (0, 0), 5)[..., None]
        E = E * (1 - w) + np.roll(E, (-dy, -dx), (0, 1)) * w
    S = np.ones((H, WD), np.float32)
    hard = (a > .5).astype(np.uint8)
    if q.get('sh'):
        inf, box, k = q['sh']
        y = lambda i: cv2.GaussianBlur(i @ np.float32([.114, .587, .299]), (0, 0), 1.5) + 2  # noqa: E731
        r = y(E) / y(b)
        d = cv2.distanceTransform(1 - hard, cv2.DIST_L2, 5)
        far = (d > inf) & (d < 2 * inf)
        r = np.clip(r / np.clip(np.median(r[far]), .92, 1.08), .3, 1)
        z = np.ones((H, WD), np.float32)
        if box:
            z[:] = 0
            z[box[1]:box[3], box[0]:box[2]] = 1
            z = cv2.GaussianBlur(z, (0, 0), 6)
        S = 1 - cv2.GaussianBlur((1 - r) * np.clip(1.3 - d / inf, 0, 1), (0, 0), 1.5) * z * k
    for dx, dy, bl, k, *bx in q.get('cast', []):
        e = cv2.GaussianBlur(cv2.warpAffine(a, np.float32([[1, 0, dx], [0, 1, dy]]), (WD, H)), (0, 0), bl) * k
        if bx:
            z = np.zeros((H, WD), np.float32)
            z[bx[0][1]:bx[0][3], bx[0][0]:bx[0][2]] = 1
            e *= cv2.GaussianBlur(z, (0, 0), 3)
        S *= 1 - e
    S[cv2.erode(hard, np.ones((5, 5), np.uint8)) > 0] = 1
    if q.get('lab'):
        o = q['lab']
        l_ = cv2.cvtColor(np.clip(E, 0, 255) / 255, cv2.COLOR_BGR2LAB)
        l_[..., 0] = np.clip(l_[..., 0] * o.get('kL', 1) + o.get('dL', 0), 0, 99)
        l_[..., 1:] *= o.get('kab', 1)
        l_[..., 1] += o.get('da', 0)
        l_[..., 2] += o.get('db', 0)
        E = cv2.cvtColor(l_, cv2.COLOR_LAB2BGR) * 255
    L = np.dstack([np.clip(E + .5, 0, 255), a * 255 + .5]).astype(np.uint8)
    L[L[..., 3] < 3] = 0
    S = np.clip(S * 255 + .5, 0, 255).astype(np.uint8)
    S[S > 252] = 255
    d = f'{SC}/fb148/{n}/{s}'
    cv2.imwrite(d + '/layer.png', L)
    cv2.imwrite(d + '/shadow.png', S)
    ys, xs = np.nonzero(L[..., 3] > 127)
    bb = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    json.dump(dict(step=s, by='fb150_w21_hand.py', bbox_px=bb, hand={k: v for k, v in q.items() if k not in ('p', 's', 'raw_poly')}), open(d + '/cut.json', 'w'), indent=1)
    print(n, s, bb, ED.gates(s.split('-', 1)[1], L, S).get('ok'))


if __name__ == '__main__':
    for q in HAND:
        if len(sys.argv) < 2 or q['step'] in sys.argv[1:] or q['n'] in sys.argv[1:]:
            hand(q)
