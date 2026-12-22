"""sheet8.py: FB128 round 8 review sheet (MB0): before and after, x1 and x2, for the round-8 changes only:
R7-2 v-bedding-4 (published -r6 -> <step>/r8/), R7-1 d-pillowcases-r (published -r7 -> <step>/r8/; cushion off and on), and
the pillowcases option v-pillowcases-2 -> v-pillowcases-2r over the 3 beddings (cushion on) and over v-bedding-4 (cushion off).
Every image goes through lit() (the light rows). usage: HD_SCRATCH=... python3 sheet8.py <out.jpg>"""
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

c = W.load_cfg(os.path.join(W.SCR, 'fb128', 'MB0', 'cfg.json'))
_lay = W.lay
USE_R8 = set()


def lay(c_, sid):
    if sid in USE_R8:
        d = os.path.join(W.sdir(c_, sid), 'r8')
        return cv2.imread(os.path.join(d, 'layer.png'), -1), cv2.imread(os.path.join(d, 'shadow.png'), -1)
    return _lay(c_, sid)


W.lay = lay
HB, HB2 = (1560, 760, 1960, 1000), (1700, 830, 1920, 950)
GAP, GAP2 = (1120, 700, 1620, 960), (1270, 740, 1470, 920)
PIL, PIL2 = (760, 680, 1960, 1010), (1250, 760, 1830, 960)
ROWS = [  # title, swap before, r8 before, swap after, r8 after, box x1, box x2
    ('R7-2 v-bedding-4 headboard post (pillows + cushion, d-throw)', {'bedding': 'v-bedding-4'}, set(), {'bedding': 'v-bedding-4'}, {'v-bedding-4'}, HB, HB2),
    ('R7-1 d-pillowcases-r gap, cushion OFF, d-bedding', {'cushions': 'none'}, set(), {'cushions': 'none'}, {'d-pillowcases-r'}, GAP, GAP2),
    ('R7-1 d-pillowcases-r gap, cushion OFF, v-bedding-4', {'cushions': 'none', 'bedding': 'v-bedding-4'}, set(), {'cushions': 'none', 'bedding': 'v-bedding-4'}, {'d-pillowcases-r', 'v-bedding-4'}, GAP, GAP2),
    ('R7-1 d-pillowcases-r gap, cushion ON, d-bedding', {}, set(), {}, {'d-pillowcases-r'}, GAP, GAP2),
    ('v-pillowcases-2 -> 2r, d-bedding, cushion on', {'pillowcases': 'v-pillowcases-2'}, set(), {'pillowcases': 'v-pillowcases-2r'}, set(), PIL, PIL2),
    ('v-pillowcases-2 -> 2r, v-bedding-3, cushion on', {'pillowcases': 'v-pillowcases-2', 'bedding': 'v-bedding-3'}, set(), {'pillowcases': 'v-pillowcases-2r', 'bedding': 'v-bedding-3'}, set(), PIL, PIL2),
    ('v-pillowcases-2 -> 2r, v-bedding-4, cushion on', {'pillowcases': 'v-pillowcases-2', 'bedding': 'v-bedding-4'}, set(), {'pillowcases': 'v-pillowcases-2r', 'bedding': 'v-bedding-4'}, set(), PIL, PIL2),
    ('v-pillowcases-2 -> 2r, v-bedding-4, cushion OFF', {'pillowcases': 'v-pillowcases-2', 'bedding': 'v-bedding-4', 'cushions': 'none'}, set(), {'pillowcases': 'v-pillowcases-2r', 'bedding': 'v-bedding-4', 'cushions': 'none'}, set(), PIL, PIL2),
]
lab = lambda im, t: cv2.putText(im, t, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
rows = []
H = 300
for title, sb, rb, sa, ra, b1, b2 in ROWS:
    ims = []
    for tag, sw, r8 in (('before', sb, rb), ('after', sa, ra)):
        USE_R8.clear()
        USE_R8.update(r8)
        im = W.lit(c, W.all_defaults(c, swap=sw), swap=sw)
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
cv2.imwrite(sys.argv[1], sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
print(sys.argv[1], sheet.shape)
