"""fb150_panel.py <frame> <step> '<json>' ($0): a curtain the model drew too wide (over the lamp and the shelf) comes back to its slot: one part of the panel, a little gathered.
json: src [x0, x1] and dst [x0, x1] frame px; rep [y, period]: from row y on the straight folds go on (a plant stands in front in the edit); c148 for the cut."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_cut as FC  # noqa: E402
import wheel_fb128 as W  # noqa: E402


def main(name, sid, o):
    c = FC.load(name, sid)
    d = W.sdir(c, sid)
    keep = os.path.join(d, 'reg-wide.png')
    if not os.path.exists(keep):
        os.replace(os.path.join(d, 'reg.png'), keep)
    R = cv2.imread(keep)
    x0, y0, x1, y1 = W.crop_box(c, c['steps'][sid])
    E = cv2.imread(os.path.join(d, 'crop.png'))
    a, b = [v - x0 for v in o['src']]
    p, q = [v - x0 for v in o['dst']]
    P = cv2.resize(R[:, a:b], (q - p, R.shape[0]), interpolation=cv2.INTER_AREA)
    if o.get('rep'):
        y, n = o['rep'][0] - y0, o['rep'][1]
        for yy in range(y, P.shape[0]):
            k = (yy - y) % (2 * n)
            P[yy] = P[y - 1 - (k if k < n else 2 * n - 1 - k)]
    E[:, p:q] = P
    cv2.imwrite(os.path.join(d, 'reg.png'), E)
    r = json.load(open(os.path.join(d, 'rec.json')))
    r['panel'] = {k: v for k, v in o.items() if k != 'c148'}
    json.dump(r, open(os.path.join(d, 'rec.json'), 'w'), indent=1, ensure_ascii=False)
    return FC.cut(FC.load(name, sid, dict(tone_back=False, **o.get('c148', {}))), sid)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], json.loads(sys.argv[3]))
