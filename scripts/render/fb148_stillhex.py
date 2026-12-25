"""fb148_stillhex.py <still id> <#hex> [Lgain 0..1]: an FB148 studio still brought to its SKU colour in code ($0).
The product (GrabCut) gets a Lab offset: a*/b* median -> the hex, L* moved by Lgain of the gap; the texture and the backdrop stay.
The first file is kept as <still>-raw.png; run again = from the raw."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_run as F  # noqa: E402
import gemini_run as g  # noqa: E402

jid, hx = sys.argv[1], sys.argv[2]
gain = float(sys.argv[3]) if len(sys.argv) > 3 else 0.8
p = F.still_png(jid)
raw = p.replace('.png', '-raw.png')
if not os.path.exists(raw):
    os.replace(p, raw)
im = cv2.imread(raw)
H, W = im.shape[:2]
gm = np.zeros((H, W), np.uint8)
m = int(.05 * W)
cv2.grabCut(im, gm, (m, m, W - 2 * m, H - 2 * m), np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_RECT)
a = ((gm == 1) | (gm == 3)).astype(np.uint8)
n, l, st, _ = cv2.connectedComponentsWithStats(a)
a = (l == 1 + int(np.argmax(st[1:, 4]))).astype(np.uint8)
if len(sys.argv) > 4:      # a hand polygon (still px) that keeps the cast shadow out
    b = np.zeros((H, W), np.uint8)
    cv2.fillPoly(b, [np.array(json.loads(sys.argv[4]), np.int32)], 1)
    b |= np.roll(b, (-12, -16), (0, 1)) | np.roll(b, (-14, 8), (0, 1))     # wider up and to the sides, not into the shadow
    a &= b
lab = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
med = np.median(lab[a > 0], axis=0)
t = np.array(g.hex_lab(hx))
d = (t - med) * np.array([gain, 1, 1])
w = cv2.GaussianBlur(a.astype(np.float32), (0, 0), 1.2)[..., None]
lab = lab + d.astype(np.float32) * w
lab[..., 0] = np.where(lab[..., 0] > 97, 97 + (lab[..., 0] - 97) * .3, lab[..., 0])
out = np.clip(cv2.cvtColor(lab, cv2.COLOR_LAB2BGR) * 255 + .5, 0, 255).astype(np.uint8)
cv2.imwrite(p, out)
rp = os.path.join(F.PROMPTS, [f for f in sorted(os.listdir(F.PROMPTS)) if f.startswith('FB148-' + jid[3:])][-1])
r = json.load(open(rp))
r['code_colour'] = dict(tool='fb148_stillhex.py', hex=hx, L_gain=gain, median_before=[round(float(v), 1) for v in med], offset=[round(float(v), 1) for v in d], usd=0)
json.dump(r, open(rp, 'w'), indent=1, ensure_ascii=False)
print(jid, 'median', med.round(1), '->', t.round(1), 'offset', d.round(1))
