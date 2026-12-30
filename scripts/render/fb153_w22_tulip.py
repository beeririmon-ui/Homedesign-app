"""fb153_w22_tulip.py ($0): our own still of the fluted tulip wall lamp (still-f150-tulip-swan, take 2) with the outline of the SKU's bell: almost straight pleats that open only near the rim.
The width of the shade is changed line by line; no supplier pixel. usage: fb153_w22_tulip.py (HD_SCRATCH set)"""
import os

import cv2
import numpy as np

d = os.environ['HD_SCRATCH'] + '/fb148/stills/'
src = d + 'still-f150-tulip-swan-straight.png'
if not os.path.exists(src):
    os.replace(d + 'still-f150-tulip-swan.png', src)
I = cv2.imread(src).astype(np.float32)
H, W = I.shape[:2]
y0, y1, cx = 466, 866, 585.
half = lambda y: np.interp(y, [y0, y1], [58, 126])  # noqa: E731    half width in the still
want = lambda y: 128 * np.interp((y - y0) / (y1 - y0), [0, .25, .5, .7, .85, .94, 1], [.455, .50, .585, .70, .83, .93, 1])  # noqa: E731
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
k = np.clip(half(yy) / want(yy), .5, 2.2)
u = xx - cx
h, w = half(yy), want(yy)
reach = 95.
m = np.where(np.abs(u) <= w, u * k, np.sign(u) * (h + (np.abs(u) - w) * np.clip((reach + w - h) / reach, .2, 3)))      # inside: the pleats; outside: the wall, back to itself after 95 px
m = np.where(np.abs(u) > w + reach, u, m)
b = np.clip((yy - y0) / 6, 0, 1) * np.clip((y1 + 24 - yy) / 20, 0, 1)
sx = cx + u * (1 - b) + m * b
cv2.imwrite(d + 'still-f150-tulip-swan.png', cv2.remap(I, sx.astype(np.float32), yy, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).clip(0, 255).astype(np.uint8))
