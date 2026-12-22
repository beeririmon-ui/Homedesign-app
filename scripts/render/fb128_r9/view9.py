"""view9.py: before (qa8 / the step's files) and after (<step>/r9/) crops of one frame, light rows on.
usage: HD_SCRATCH=... python3 view9.py <frame> <out.jpg> x0 y0 x1 y1 zoom step[,step...] [swap=slot:step,...]"""
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

USE = set()
_lay = W.lay


def lay(c_, sid):
    if sid in USE:
        d = os.path.join(W.sdir(c_, sid), 'r9')
        return cv2.imread(os.path.join(d, 'layer.png'), -1), cv2.imread(os.path.join(d, 'shadow.png'), -1)
    return _lay(c_, sid)


W.lay = lay


def comp(c, r9, swap=None):
    USE.clear()
    USE.update(r9)
    return W.lit(c, W.all_defaults(c, swap=swap), swap=swap)


if __name__ == '__main__':
    fr, out = sys.argv[1], sys.argv[2]
    x0, y0, x1, y1 = map(int, sys.argv[3:7])
    z = float(sys.argv[7])
    steps = set(sys.argv[8].split(','))
    sw = None
    if len(sys.argv) > 9:
        sw = dict(kv.split(':') for kv in sys.argv[9].split('=', 1)[1].split(','))
    c = W.load_cfg(os.path.join(W.SCR, 'fb128', fr, 'cfg.json'))
    b = comp(c, set(), sw)[y0:y1, x0:x1]
    a = comp(c, steps, sw)[y0:y1, x0:x1]
    im = np.hstack([b, np.full((b.shape[0], 4, 3), 255, np.uint8), a])
    cv2.imwrite(out, cv2.resize(im, None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC), [cv2.IMWRITE_JPEG_QUALITY, 92])
