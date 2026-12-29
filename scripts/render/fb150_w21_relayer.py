"""fb150_w21_relayer.py [n:step ..] ($0, FB157): a PUBLISHED layer turned to the height it has in the frame (fb150_w21_turn.turn_layer): its own pixels, new ellipses. Shadow and light stay,
the shadow gets a contact where asked. PIECES: (n, step, horizon, [{box, cx, prof, rs, lamp, shut, dy, edge ..}], options)."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_w21_lib import REPO, SC, H, WD, man, rfile  # noqa: E402
from fb150_w21_solids import save  # noqa: E402
from fb150_w21_turn import turn_layer  # noqa: E402

PIECES = [
    ('mediterranean-kitchen-D1', 'd-dining-pendant', 666, [dict(box=[690, 0, 1090, 560], cx=892, prof=[[339, 26], [373, 91], [465, 174], [490, 166]], rs=[.02, .085, .10, .14], lamp=1, inner=1)], {}),
    ('boho-kitchen-D1', 'o3-dining-pendant', 661, [dict(box=[710, 0, 1030, 450], cx=866, prof=[[184, 35], [210, 71], [245, 117], [304, 135], [361, 134]], rs=[.13, .118, .15, .17, .22], lamp=1, inner=1)], {}),
]


def source(n, s, k):
    r = man(n)['steps'][s]
    p = r.get('fix', {}).get('previous', {}).get(k) if r.get('fix', {}).get('round', '').startswith('FB157') else None
    q = os.path.join(man(n)['dir'], p) if p else rfile(man(n), r, k)
    return cv2.imread(q, -1)


if __name__ == '__main__':
    w = sys.argv[1:]
    for n, s, hor, P, x in PIECES:
        if w and f'{n}:{s}' not in w and s not in w and n not in w:
            continue
        L, S = source(n, s, 'layer'), source(n, s, 'shadow')
        S = S[..., 0] if S.ndim == 3 else S
        o = turn_layer(L, P, hor)
        S = S.astype(np.float32) / 255
        if x.get('dark') is not None:       # a new contact line instead of the old shadow
            S = 1 - (1 - S) * x['dark']
        yy, xx = np.mgrid[0:H, 0:WD].astype(np.float32)
        for cx, cy, rx, ry, b, k in x.get('contact', []):
            e = cv2.ellipse(np.zeros((H, WD), np.float32), (int(cx), int(cy)), (int(rx), max(1, int(ry))), 0, 0, 360, 1, -1)
            S *= 1 - cv2.GaussianBlur(e, (0, 0), b) * k
        if x.get('clip_shadow'):
            x0, y0, x1, y1 = x['clip_shadow']
            S = 1 - (1 - S) * np.clip(y0 + (xx - x0) * (y1 - y0) / (x1 - x0) - yy, 0, 1)
        o[..., 3] /= 255
        save(n, s, o, S, 'fb150_w21_relayer.py', dict(method='the pixels of the published layer turned to the height of the frame (FB157)', horizon=hor))
        print(n, s, json.load(open(f'{SC}/fb148/{n}/{s}/cut.json'))['bbox_px'], flush=True)
