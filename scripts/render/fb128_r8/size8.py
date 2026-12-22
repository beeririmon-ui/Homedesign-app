"""size8.py: per-pillow width at alpha > 128 (the widest row of each run in rows 860-905), against the card.
usage: HD_SCRATCH=... python3 size8.py <layer.png> [...]   (MB0 headboard 180 cm = 970 px render-agent / 978 px QA)"""
import sys
import cv2
import numpy as np

for p in sys.argv[1:]:
    a = cv2.imread(p, -1)[..., 3] > 128
    best = {}
    for y in range(860, 906):
        xs = np.nonzero(a[y, 900:1850])[0] + 900
        if not len(xs):
            continue
        runs = np.split(xs, np.nonzero(np.diff(xs) > 1)[0] + 1)
        for r in runs:
            if len(r) < 150:
                continue
            k = 'L' if r[0] < 1350 else 'R'
            if len(r) > best.get(k, (0,))[0]:
                best[k] = (len(r), int(r[0]), int(r[-1]), y)
    out = {k: dict(px=v[0], x=[v[1], v[2]], row=v[3], vs_card_970=round(v[0] / (74 * 970 / 180), 3),
                   vs_card_978=round(v[0] / (74 * 978 / 180), 3)) for k, v in sorted(best.items())}
    ys, xs = np.nonzero(a)
    print(p.split('/fb128/')[-1], out, 'height', int(ys.max() - ys.min() + 1), 'span', [int(xs.min()), int(xs.max())])
