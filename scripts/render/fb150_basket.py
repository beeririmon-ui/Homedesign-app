"""fb150_basket.py ($0): the inside of the nordic girl's white rope basket in shade (QA: it looked see-through), a new file beside fix1."""
import json
import os

import cv2
import numpy as np

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(R, 'assets/renders/fb148-2026-12-25/fixes')
P = 'nordic-girl-K-girl/toy-basket/toy-basket-cj-cotton-rope-white-fix1.png'
RIM = [(1428, 1168), (1440, 1155), (1465, 1142), (1498, 1133), (1548, 1129), (1598, 1131), (1630, 1138), (1657, 1149), (1674, 1167), (1652, 1184), (1620, 1194), (1585, 1200), (1548, 1202), (1510, 1199), (1478, 1192), (1448, 1182)]


def main():
    L = cv2.imread(os.path.join(D, P), cv2.IMREAD_UNCHANGED)
    m = np.zeros(L.shape[:2], np.uint8)
    cv2.fillPoly(m, [np.array(RIM, np.int32)], 1)
    w = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.6)
    d = np.clip(cv2.distanceTransform(m, cv2.DIST_L2, 5) / 26, 0, 1) ** .7
    y = np.clip((np.arange(L.shape[0]) - 1129) / 73, 0, 1)[:, None]
    k = 1 - w * (.20 + .42 * d * (.55 + .45 * y))
    L[..., :3] = np.clip(L[..., :3] * k[..., None] + .5, 0, 255).astype(np.uint8)
    q = P.replace('-fix1', '-fix2')
    cv2.imwrite(os.path.join(D, q), L, [cv2.IMWRITE_PNG_COMPRESSION, 9])
    ip = os.path.join(D, 'index.json')
    J = json.load(open(ip))
    for r in J['rows']:
        if r['key'] == 'nordic-K-girl-toy-basket':
            r['layer'] = 'assets/renders/fb148-2026-12-25/fixes/' + q
            r['note'] = 'FB150: the inside in shade'
    json.dump(J, open(ip, 'w'), indent=1, ensure_ascii=False)
    return L


if __name__ == '__main__':
    main()
