"""fb148_lift.py <style-room-frame> <step> '<json>' ($0): a crop of a bare wall gives the model nothing to hold on to, and the return shows the right
product in another framing. The product is lifted from the raw and laid at its place: what the raw changes against ITS OWN wall (its shadow, its
colour) is multiplied onto the room's wall, so the light and the tone are the room's. Writes reg.png and rec.json (lift=...), then fb148_cut runs.
json: src [x0, y0, x1, y1] in the raw, as fractions of its width and height; at [cx, cy] frame px of the middle; h: height in frame px of src"""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_cut as FC  # noqa: E402
import wheel_fb128 as W  # noqa: E402


def lift(name, sid, o):
    c = FC.load(name, sid)
    d = W.sdir(c, sid)
    raw = cv2.imread(os.path.join(d, 'raw.jpg')).astype(np.float32)
    rh, rw = raw.shape[:2]
    if not o.get('src'):          # the framing was kept, only the matcher found nothing on a bare wall: no warp at all
        x0, y0, x1, y1 = json.load(open(os.path.join(d, 'rec.json')))['crop_px']
        cv2.imwrite(os.path.join(d, 'reg.png'), np.clip(cv2.resize(raw, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA) + .5, 0, 255).astype(np.uint8))
        rec = dict(json.load(open(os.path.join(d, 'rec.json'))), lift='identity')
        json.dump(rec, open(os.path.join(d, 'rec.json'), 'w'), indent=1, ensure_ascii=False)
        return FC.cut(FC.load(name, sid, o.get('c148', {})), sid)
    x0, y0, x1, y1 = [int(round(v * s)) for v, s in zip(o['src'], (rw, rh, rw, rh))]
    P = raw[y0:y1, x0:x1]
    k = o['h'] / (y1 - y0)
    P = cv2.resize(P, (max(1, round((x1 - x0) * k)), int(o['h'])), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    h, w = P.shape[:2]
    m = max(3, int(.05 * min(h, w)))
    # the raw's own wall: a plane through the rim of the patch
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rim = np.ones((h, w), bool)
    rim[m:-m, m:-m] = False
    A = np.stack([xx / w, yy / h, np.ones_like(xx)], 2)
    bg = np.zeros_like(P)
    for q in range(3):
        v = P[..., q]
        ok = rim & (np.abs(v - np.median(v[rim])) < 25)
        cf = np.linalg.lstsq(A[ok], v[ok], rcond=None)[0]
        bg[..., q] = A @ cf
    R = np.clip(P / np.maximum(bg, 4), 0, 3.5)
    cp = os.path.join(d, 'crop.png')
    rec = json.load(open(os.path.join(d, 'rec.json')))
    cx0, cy0, cx1, cy1 = rec['crop_px']
    C = cv2.imread(cp).astype(np.float32)
    tx, ty = int(o['at'][0] - w / 2 - cx0), int(o['at'][1] - h / 2 - cy0)
    if min(tx, ty) < 0 or tx + w > C.shape[1] or ty + h > C.shape[0]:
        raise SystemExit(f'{sid}: the place is out of the crop {rec["crop_px"]}')
    U = C[ty:ty + h, tx:tx + w]
    lo = cv2.GaussianBlur(U, (0, 0), 9)
    dev = np.abs(cv2.GaussianBlur(R, (0, 0), 1.0) - 1).max(2)
    a = np.clip((dev - .10) / .10, 0, 1)[..., None]                 # the product and the deep shadow: on the wall's low tone, not on its grain
    ed = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    f = np.clip(ed / m, 0, 1)[..., None]
    Rw = 1 + (cv2.GaussianBlur(R, (0, 0), 1.2) - 1) * np.clip((dev - .025) / .03, 0, 1)[..., None]
    out = (U * Rw) * (1 - a) + (lo * R * o.get('gain', 1)) * a
    C[ty:ty + h, tx:tx + w] = U * (1 - f) + out * f
    cv2.imwrite(os.path.join(d, 'reg.png'), np.clip(C + .5, 0, 255).astype(np.uint8))
    rec['lift'] = o
    json.dump(rec, open(os.path.join(d, 'rec.json'), 'w'), indent=1, ensure_ascii=False)
    b = [int(cx0 + tx), int(cy0 + ty), int(cx0 + tx + w), int(cy0 + ty + h)]
    c = FC.load(name, sid, dict(box=b, keep=[b], tone_back=False, scale=1.0, **o.get('c148', {})))
    return FC.cut(c, sid)


if __name__ == '__main__':
    lift(sys.argv[1], sys.argv[2], json.loads(sys.argv[3]))
