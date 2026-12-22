"""sheet7.py: FB128 round 7 review sheets: before (cfg.r6.json, d-cushions from <step>/qa6/) and after (cfg.json), x1 and x2,
for the round-7 changes only. usage: HD_SCRATCH=... python3 sheet7.py <frame> <out.jpg>"""
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

ROWS = {
    'MB0': [('pillowcases + cushions, d-bedding', {'bedding': 'd-bedding'}, (760, 680, 1960, 1010), (1250, 760, 1830, 960)),
            ('pillowcases + cushions, v-bedding-3', {'bedding': 'v-bedding-3'}, (760, 680, 1960, 1010), (1250, 760, 1830, 960)),
            ('pillowcases + cushions, v-bedding-4', {'bedding': 'v-bedding-4'}, (760, 680, 1960, 1010), (1250, 760, 1830, 960)),
            ('trinket-dish option (v-trinket-3 -> v-trinket-3r)', {'trinket-dish': ('v-trinket-3', 'v-trinket-3r')}, (470, 880, 830, 1080), (570, 940, 750, 1040))],
    'MB1': [('trinket-dish option (v-smalls -> v-smalls-r)', {'trinket-dish': ('v-smalls', 'v-smalls-r')}, (820, 740, 1100, 900), (880, 790, 1040, 880))],
}
fr, outp = sys.argv[1], sys.argv[2]
d = os.path.join(W.SCR, 'fb128', fr)
after = W.load_cfg(os.path.join(d, 'cfg.json'))
before = W.load_cfg(os.path.join(d, 'cfg.r6.json'))
_lay = W.lay


def lay_before(c, sid):
    q = os.path.join(W.sdir(c, sid), 'qa6')
    if c is before and os.path.isdir(q):
        return cv2.imread(os.path.join(q, 'layer.png'), -1), cv2.imread(os.path.join(q, 'shadow.png'), -1)
    return _lay(c, sid)


W.lay = lay_before
lab = lambda im, t: cv2.putText(im, t, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
rows = []
for title, sw, b1, b2 in ROWS[fr]:
    swb = {k: (v[0] if isinstance(v, tuple) else v) for k, v in sw.items()}
    swa = {k: (v[1] if isinstance(v, tuple) else v) for k, v in sw.items()}
    ims = []
    for tag, c, s in (('before', before, swb), ('after', after, swa)):
        im = W.all_defaults(c, swap=s)
        x0, y0, x1, y1 = b1
        a = im[y0:y1, x0:x1].copy()
        x0, y0, x1, y1 = b2
        z = cv2.resize(im[y0:y1, x0:x1], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        h = 380
        a = cv2.resize(a, (int(a.shape[1] * h / a.shape[0]), h), interpolation=cv2.INTER_AREA)
        z = cv2.resize(z, (int(z.shape[1] * h / z.shape[0]), h), interpolation=cv2.INTER_AREA)
        lab(a, f'{tag} x1  {title}')
        lab(z, f'{tag} x2')
        ims += [a, z]
    row = np.hstack([np.pad(x, ((0, 0), (0, 6), (0, 0)), constant_values=255) for x in ims])
    rows.append(row)
Wd = max(r.shape[1] for r in rows)
sheet = np.vstack([np.pad(r, ((0, 6), (0, Wd - r.shape[1]), (0, 0)), constant_values=255) for r in rows])
cv2.imwrite(outp, sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
print(outp, sheet.shape)
