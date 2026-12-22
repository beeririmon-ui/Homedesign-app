"""ceil_slot_fb125.py: 0-token code step (FB125 ruling 5.1, nordic H0 on hall-gemini r2 + e1): remove the thin linear
ceiling slot at the top edge (u 0.52-0.80). usage: python3 scripts/render/ceil_slot_fb125.py <in png> <out png> <mask png>"""
import sys, cv2, numpy as np
src, out, mp = sys.argv[1:4]
im = cv2.imread(src); h, w = im.shape[:2]
g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
bg = cv2.medianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), 41).astype(np.float32)
band = np.zeros((h, w), np.uint8)
p0, p1 = (int(0.512 * w), int(0.044 * h)), (int(0.812 * w), int(-0.002 * h))
cv2.line(band, p0, p1, 1, int(0.022 * h))          # a strip along the slot, above the cornice
m = ((bg - g) > 10) & (band > 0)
m = cv2.dilate(m.astype(np.uint8), np.ones((9, 9), np.uint8))
m = m & band
r = cv2.inpaint(im, m * 255, 9, cv2.INPAINT_TELEA)
# a soft blend and the plaster grain back (noise matched to the ceiling round it)
a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 2)[..., None]
ring = (cv2.dilate(m, np.ones((31, 31), np.uint8)) > 0) & (m == 0) & (band > 0)
sd = float(np.std((g - cv2.GaussianBlur(g, (0, 0), 3))[ring]))
rng = np.random.default_rng(125)
n = cv2.GaussianBlur(rng.normal(0, sd, (h, w)).astype(np.float32), (0, 0), 0.8)[..., None]
o = im.astype(np.float32) * (1 - a) + (r.astype(np.float32) + n) * a
cv2.imwrite(out, np.clip(o + 0.5, 0, 255).astype(np.uint8))
cv2.imwrite(mp, m * 255)
print('slot px', int(m.sum()), 'share', round(float(m.mean()), 5), 'grain sd', round(sd, 2))
