"""zones_m0mc.py: the paste zones of the M0-MC group edits (canvas-sized L masks, 255 = take the edit), 0 tokens.
  python3.12 -I -B zones_m0mc.py <hero.png> <out_dir>
E3 the wall: the crop minus the cushion tops and the curtain (a wide rect, feathered at paste).
E1 the table group: the chambersticks with candles and the tray with the bowl, as two padded rects.
E2 the textiles: the two floral covers (their silhouettes in the edit and in the hero, by colour inside their rects, closed and dilated)
   and the flax throw on the armchair (its silhouette in the edit by colour, dilated)."""
import os, sys
import numpy as np, cv2

SC = os.path.join(os.environ['HD_SCRATCH'], 'm0-mc', 'edits')
W, H = 2720, 1530


def rect(z, x0, y0, x1, y1): z[max(y0, 0):min(y1, H), max(x0, 0):min(x1, W)] = 255


def lab(im): return cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.int16)


def canvas_of(name):
    """the registered edit at canvas scale, placed on a canvas-sized black image, and its box"""
    import json
    J = json.load(open(f'{SC}/{name}.json')); x0, y0, x1, y1 = J['box']
    c = np.zeros((H, W, 3), np.uint8); c[y0:y1, x0:x1] = cv2.imread(f'{SC}/{name}-canvas.png'); return c, (x0, y0, x1, y1)


def floral_sil(im, r):
    """the floral cover's silhouette inside rect r: the light ivory ground and its motif, closed, the largest blob, holes filled"""
    x0, y0, x1, y1 = r; L = lab(im[y0:y1, x0:x1]); l, a, b = L[..., 0], L[..., 1] - 128, L[..., 2] - 128
    m = ((l > 165) & (b < 28)) | ((a > 6) & (l > 110))            # ivory ground or a rose motif (not the khaki waffle, not the sage)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m); k = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]); m = (lb == k).astype(np.uint8)
    ff = m.copy(); h, w = m.shape; cv2.floodFill(ff, np.zeros((h + 2, w + 2), np.uint8), (0, 0), 1); m = m | (1 - ff)
    out = np.zeros((H, W), np.uint8); out[y0:y1, x0:x1] = m * 255; return out


def throw_sil(im, r):
    """the flax throw on the cream armchair: darker and warmer than the chair's cream linen"""
    x0, y0, x1, y1 = r; L = lab(im[y0:y1, x0:x1]); l, b = L[..., 0], L[..., 2] - 128
    m = ((l < 200) & (b > 8)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((21, 21), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m); k = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA]); m = (lb == k).astype(np.uint8)
    out = np.zeros((H, W), np.uint8); out[y0:y1, x0:x1] = m * 255; return out


if __name__ == '__main__':
    hero, od = sys.argv[1], sys.argv[2]; os.makedirs(od, exist_ok=True); hm = cv2.imread(hero)
    z3 = np.zeros((H, W), np.uint8); rect(z3, 140, 0, 1690, 875); cv2.imwrite(f'{od}/zone-e3.png', z3)
    z1 = np.zeros((H, W), np.uint8); rect(z1, 900, 1066, 1122, 1280); rect(z1, 1150, 1172, 1462, 1300); cv2.imwrite(f'{od}/zone-e1.png', z1)
    e2, _ = canvas_of('e2')
    RL, RR, RT = (585, 885, 905, 1160), (1305, 880, 1665, 1160), (2140, 960, 2720, 1500)
    fz = floral_sil(e2, RL) | floral_sil(e2, RR) | floral_sil(hm, RL) | floral_sil(hm, RR)
    fz = cv2.dilate(fz, np.ones((9, 9), np.uint8))
    tz = cv2.dilate(throw_sil(e2, RT), np.ones((13, 13), np.uint8))
    cv2.imwrite(f'{od}/zone-e2.png', fz | tz)
    for n in ('e1', 'e2', 'e3'):
        z = cv2.imread(f'{od}/zone-{n}.png', 0); print(n, int((z > 127).sum()))
