"""fb150_stillpoly.py <still id> <#hex> <L gain> '<polygon, 0..1 of the still>' [L top] ($0): as fb148_stillhex.py, but the mask is a hand polygon only.
For a piece GrabCut splits (a light mat on the cream backdrop, a curtain with a dark header). L top (97): px lighter than it keep their own colour (white lines, tassels, the backdrop round a dark piece, so the polygon may be loose)."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_run as F  # noqa: E402
import gemini_run as g  # noqa: E402

jid, hx, gain, P = sys.argv[1], sys.argv[2], float(sys.argv[3]), json.loads(sys.argv[4])
p = F.still_png(jid)
raw = p.replace('.png', '-raw.png')
if not os.path.exists(raw):
    os.replace(p, raw)
im = cv2.imread(raw)
H, W = im.shape[:2]
m = np.zeros((H, W), np.uint8)
for q in P if isinstance(P[0][0], list) else [P]:
    cv2.fillPoly(m, [(np.array(q) * [W, H]).round().astype(np.int32)], 1)
lab = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)
top_ = float(sys.argv[5]) if len(sys.argv) > 5 else 97.0
med = np.median(lab[(m > 0) & (lab[..., 0] < top_)], axis=0)
d = (np.array(g.hex_lab(hx)) - med) * np.array([gain, 1, 1])
w = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.0)
rl = np.clip((top_ - lab[..., 0]) / 12, 0, 1) if d[0] > 0 else 1.0
lab += d.astype(np.float32) * (w * rl)[..., None]
cv2.imwrite(p, np.clip(cv2.cvtColor(lab, cv2.COLOR_LAB2BGR) * 255 + .5, 0, 255).astype(np.uint8))
rp = os.path.join(F.PROMPTS, [f for f in sorted(os.listdir(F.PROMPTS)) if f.startswith('FB148-' + jid[3:])][-1])
r = json.load(open(rp))
r['code_colour'] = dict(tool='fb150_stillpoly.py', hex=hx, L_gain=gain, poly=P, median_before=[round(float(v), 1) for v in med], offset=[round(float(v), 1) for v in d], usd=0)
json.dump(r, open(rp, 'w'), indent=1, ensure_ascii=False)
print(jid, med.round(1), d.round(1))
