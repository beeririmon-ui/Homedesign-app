"""sheet9.py: FB128 round 9 review sheets, before (the step's files = qa8/) and after (<step>/r9/), x1 and x2, light rows on,
for the round-9 B fixes only. usage: HD_SCRATCH=... python3.12 sheet9.py MB0|MB1 <out.jpg>"""
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import view9 as V  # noqa: E402

W = V.W
ROWS = {
    'MB0': [  # title, r9 steps, swap, box x1, box x2
        ('d-vase: hole + light strip, outline, foot (size h 0.93 unchanged)', {'d-vase'}, None, (530, 790, 740, 1000), (580, 860, 710, 990)),
        ('d-candles: fringe (clean symmetric cut)', {'d-candles'}, None, (1990, 820, 2190, 1020), (2040, 880, 2170, 1010)),
        ('d-right: shade step at the rail + ragged right edge', {'d-right'}, None, (2200, 400, 2620, 900), (2430, 520, 2550, 660)),
        ('d-right + d-magazine: grey strip, broken leg, shadow blocks, stray bits', {'d-right', 'd-magazine'}, None, (2300, 990, 2720, 1300), (2400, 1060, 2560, 1200)),
        ('d-magazine: notch (sun-patch rectangle) + smear on the basket', {'d-right', 'd-magazine'}, None, (2300, 1080, 2720, 1430), (2560, 1230, 2720, 1380)),
        ('R8-1 d-pillowcases-r gap, cushion OFF, d-bedding', {'d-pillowcases-r'}, {'cushions': '__none__'}, (1120, 700, 1620, 960), (1270, 740, 1470, 920)),
        ('R8-1 d-pillowcases-r gap, cushion OFF, v-bedding-4 (r8)', {'d-pillowcases-r'}, {'cushions': '__none__', 'bedding': 'v-bedding-4'}, (1120, 700, 1620, 960), (1270, 740, 1470, 920)),
        ('R8-1 d-pillowcases-r gap, cushion ON, d-bedding', {'d-pillowcases-r'}, None, (1120, 700, 1620, 960), (1270, 740, 1470, 920)),
    ],
    'MB1': [
        ('MB1 d-right: shade form (seam, hems, hot centre, fall-off)', {'d-right'}, None, (2080, 360, 2440, 1180), (2160, 380, 2360, 560)),
        ('MB1 d-right: shade middle and bottom hem', {'d-right'}, None, (2080, 360, 2440, 800), (2160, 600, 2360, 780)),
    ]}
lab = lambda im, t: cv2.putText(im, t, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
fr, outp = sys.argv[1], sys.argv[2]
c = W.load_cfg(os.path.join(W.SCR, 'fb128', fr, 'cfg.json'))
H = 300
rows = []
for title, r9, sw, b1, b2 in ROWS[fr]:
    ims = []
    for tag, use in (('before', set()), ('after', r9)):
        im = V.comp(c, use, sw)
        x0, y0, x1, y1 = b1
        a = im[y0:y1, x0:x1].copy()
        x0, y0, x1, y1 = b2
        z = cv2.resize(im[y0:y1, x0:x1], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        a = cv2.resize(a, (int(a.shape[1] * H / a.shape[0]), H), interpolation=cv2.INTER_AREA)
        z = cv2.resize(z, (int(z.shape[1] * H / z.shape[0]), H), interpolation=cv2.INTER_AREA)
        lab(a, f'{tag} x1  {title}')
        lab(z, f'{tag} x2')
        ims += [a, z]
    rows.append(np.hstack([np.pad(x, ((0, 0), (0, 6), (0, 0)), constant_values=255) for x in ims]))
Wd = max(r.shape[1] for r in rows)
sheet = np.vstack([np.pad(r, ((0, 6), (0, Wd - r.shape[1]), (0, 0)), constant_values=255) for r in rows])
cv2.imwrite(outp, sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
print(outp, sheet.shape)
