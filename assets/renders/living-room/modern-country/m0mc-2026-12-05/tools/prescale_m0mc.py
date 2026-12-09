"""prescale_m0mc.py: scale the M0-MC lamps to their card size in code, as the input of the correction edit E4 (which re-renders them
photographically at that size), 0 tokens.  python3.12 -I -B prescale_m0mc.py <in.png> <out.png> <report.json>
Each lamp: its rect, the wall behind it inpainted from the rect's border (Telea), the lamp mask = clearly different from that wall
(dE > 7, closed, holes filled), then the patch and mask scaled about the anchor and laid back over the inpainted wall.
The scales come from the clay (clay-m0mc.json) against the hero as measured on 2026-12-09:
  pendant   shade 324 px wide vs 260 (41 cm at Y 1.725): x0.80 about the shade's top centre (its bottom then lands at the clay's 2.05)
  sconces   drum 86 px vs 64 (14 cm), plate-to-drum 106 px -> 78 (17 cm vs the card's 18): x0.74 about the plate centre
  floor     shade 210 px vs 190 (40 cm at Y 0.32), its height right: x0.90 in width only, about the shade's axis"""
import json, sys
import numpy as np, cv2

LAMPS = {  # name: (rect x0, y0, x1, y1), anchor (x, y), (sx, sy)
    'pendant': ((850, 128, 1204, 304), (1026, 136), (0.80, 0.80)),
    'sconce-L': ((622, 560, 738, 690), (686, 590), (0.74, 0.74)),
    'sconce-R': ((1515, 560, 1635, 690), (1575, 590), (0.74, 0.74)),
    'floor-shade': ((300, 616, 540, 772), (419, 694), (0.90, 1.0)),
}


def run(src, out, rep):
    im = cv2.imread(src); R = {}
    for k, ((x0, y0, x1, y1), (ax, ay), (sx, sy)) in LAMPS.items():
        p = im[y0:y1, x0:x1].copy(); h, w = p.shape[:2]
        hole = np.zeros((h, w), np.uint8); hole[3:-3, 3:-3] = 255
        bg = cv2.inpaint(p, hole, 7, cv2.INPAINT_TELEA)
        lp, lb = cv2.cvtColor(p, cv2.COLOR_BGR2LAB).astype(np.float32), cv2.cvtColor(bg, cv2.COLOR_BGR2LAB).astype(np.float32)
        m = (np.linalg.norm(lp - lb, axis=2) > 7).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        ff = m.copy(); cv2.floodFill(ff, np.zeros((h + 2, w + 2), np.uint8), (0, 0), 1); m = m | (1 - ff)
        if k == 'pendant':   # keep the cord: it is above the shade's top and is not scaled
            pass
        A = np.float32([[sx, 0, (ax - x0) * (1 - sx)], [0, sy, (ay - y0) * (1 - sy)]])
        ps = cv2.warpAffine(p, A, (w, h), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
        ms = cv2.warpAffine(m.astype(np.float32), A, (w, h), flags=cv2.INTER_LINEAR)
        ms = cv2.GaussianBlur(ms, (0, 0), 0.8)[..., None]
        im[y0:y1, x0:x1] = np.clip(ps * ms + bg * (1 - ms), 0, 255).astype(np.uint8)
        ys, xs = np.nonzero(m); R[k] = dict(rect=[x0, y0, x1, y1], anchor=[ax, ay], scale=[sx, sy],
                                             before_bbox=[int(xs.min() + x0), int(ys.min() + y0), int(xs.max() + x0), int(ys.max() + y0)])
    cv2.imwrite(out, im); json.dump(R, open(rep, 'w'), indent=1); print(json.dumps(R))


if __name__ == '__main__':
    run(*sys.argv[1:4])
