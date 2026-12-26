"""fb150_transplant.py <frame> <step> '<json>' ($0): our own layer of the same product in another room (passed by QA) set down here, when the edit drew
another shape twice. json: src (layer png), at [cx, base_y], h (px), gain [b, g, r], contact {tight, wide}."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_cut as FC  # noqa: E402
import fb148_edge as ED  # noqa: E402
import wheel_fb128 as W  # noqa: E402


def main(name, sid, o):
    c = FC.load(name, sid)
    d = W.sdir(c, sid)
    os.makedirs(d, exist_ok=True)
    A = cv2.imread(o['src'], cv2.IMREAD_UNCHANGED).astype(np.float32)
    ys, xs = np.nonzero(A[..., 3] > 20)
    A = A[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    k = o['h'] / A.shape[0]
    A[..., :3] *= A[..., 3:] / 255
    A = cv2.resize(A, (round(A.shape[1] * k), int(o['h'])), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    A[..., :3] = np.clip(A[..., :3] / np.maximum(A[..., 3:], 1) * 255 * np.array(o.get('gain', [1, 1, 1]), np.float32), 0, 255)
    Wd, H = c['canvas']
    L = np.zeros((H, Wd, 4), np.uint8)
    x, y = int(o['at'][0] - A.shape[1] / 2), int(o['at'][1] - A.shape[0])
    L[y:y + A.shape[0], x:x + A.shape[1]] = np.clip(A + .5, 0, 255).astype(np.uint8)
    L[L[..., 3] == 0] = 0
    S = ED.contact_shadow(L, np.full((H, Wd), 255, np.uint8), **o.get('contact', dict(tight=.45, wide=.3)))
    cv2.imwrite(os.path.join(d, 'layer.png'), L)
    cv2.imwrite(os.path.join(d, 'shadow.png'), S)
    lp = os.path.join(d, 'light.png')
    if os.path.exists(lp):
        os.remove(lp)
    ys, xs = np.nonzero(L[..., 3] > 127)
    json.dump(dict(alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int((S < 255).sum()), bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
                   transplant=o, by='fb150_transplant.py', edge_gates=ED.gates(c['steps'][sid]['slot'], L, S)), open(os.path.join(d, 'cut.json'), 'w'), indent=1)
    print(name, sid, 'transplant', o['at'], ED.gates(c['steps'][sid]['slot'], L, S)['ok'])


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], json.loads(sys.argv[3]))
