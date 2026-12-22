"""sheet10.py: FB128 round 10 review sheets, before (<step>/qa9/, what QA saw in round 9) and after (<step>/r10/), x1 and
x2, light rows on, for the round-10 B fixes only; the MB0 sheet ends with the trinket still and its -v2 recolour.
usage: HD_SCRATCH=... python3.12 sheet10.py MB0|MB1 <out.jpg>"""
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

FIX = {'MB0': ('d-right', 'd-magazine', 'd-trinket-r'), 'MB1': ('d-trinket-r',)}
ROWS = {
    'MB0': [  # title, box x1, box x2 (x0, y0, x1, y1)
        ('R9-1 d-right: back leg to the floor + contact', (2240, 1000, 2600, 1330), (2340, 1150, 2460, 1300)),
        ('R9-3 d-right: shade form (MB1 model, MB0 exposure)', (2200, 400, 2600, 900), (2280, 420, 2520, 620)),
        ('R9-2 d-magazine: oval basket, rim arc, left end', (2300, 1050, 2720, 1430), (2440, 1080, 2720, 1240)),
        ('R9-2 d-magazine: base arc, bite filled, contact on the sun patch', (2300, 1050, 2720, 1430), (2470, 1250, 2720, 1400)),
        ('ruling 6 d-trinket-r: Sand #D6C3A3 (L* 52)', (480, 880, 860, 1060), (560, 950, 740, 1030)),
    ],
    'MB1': [
        ('ruling 6 d-trinket-r: Sand #D6C3A3 (L* 62)', (780, 700, 1120, 920), (880, 795, 1010, 870)),
    ]}
STILL = 'assets/renders/fb122-post-fade-2026-12-19/R-nordic-master-studio-still-trinket-dish-2'


def comp(c, fr, sub):
    o = W.canvas_of(c, c['plate']).astype(np.float64)
    A = np.zeros(o.shape[:2])
    Sc = np.zeros(o.shape)
    for k in W.order(c):
        d = W.sdir(c, k)
        if k in FIX[fr]:
            d = os.path.join(d, sub)
        if not os.path.exists(os.path.join(d, 'layer.png')):
            continue
        L = cv2.imread(os.path.join(d, 'layer.png'), -1)
        S = cv2.imread(os.path.join(d, 'shadow.png'), -1)
        o = o * (S[..., None] / 255.0)
        a = L[..., 3:4] / 255.0
        o = L[..., :3] * a + o * (1 - a)
        A = np.maximum(A, a[..., 0])
        lp = os.path.join(d, 'light.png')
        if os.path.exists(lp):
            Sc = 1 - (1 - Sc) * (1 - cv2.imread(lp) / 255.0)
    o = 255 - (255 - o) * (1 - Sc * (1 - A)[..., None])
    return np.clip(o + 0.5, 0, 255).astype(np.uint8)


lab = lambda im, t: cv2.putText(im, t, (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
fr, outp = sys.argv[1], sys.argv[2]
c = W.load_cfg(os.path.join(W.SCR, 'fb128', fr, 'cfg.json'))
H = 300
ims_by = {sub: comp(c, fr, sub) for sub in ('qa9', 'r10')}
rows = []
for title, b1, b2 in ROWS[fr]:
    ims = []
    for tag, sub in (('before', 'qa9'), ('after', 'r10')):
        im = ims_by[sub]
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
if fr == 'MB0':
    from PIL import Image
    st = []
    for tag, suf in (('still before', ''), ('still -v2 (Sand #D6C3A3)', '-v2')):
        im = cv2.cvtColor(np.asarray(Image.open(os.path.join(W.REPO, STILL + suf + '.webp')).convert('RGB')), cv2.COLOR_RGB2BGR)
        im = cv2.resize(im, (H, H), interpolation=cv2.INTER_AREA).copy()
        lab(im, tag)
        st.append(np.pad(im, ((0, 0), (0, 6), (0, 0)), constant_values=255))
    rows.append(np.hstack(st))
Wd = max(r.shape[1] for r in rows)
sheet = np.vstack([np.pad(r, ((0, 6), (0, Wd - r.shape[1]), (0, 0)), constant_values=255) for r in rows])
cv2.imwrite(outp, sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
print(outp, sheet.shape)
