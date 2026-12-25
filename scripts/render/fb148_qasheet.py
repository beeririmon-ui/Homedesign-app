"""fb148_qasheet.py <changed.json> <out prefix>: for every changed layer: the raw edit | the composite | our studio still, x2 where it fits ($0)."""
import json
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_cut as FC  # noqa: E402
import fb148_run as F  # noqa: E402
import wheel_fb128 as W  # noqa: E402

rows = json.load(open(sys.argv[1]))
T, w, h = [], 560, 370
cfg = {}
for r in rows:
    n = f"{r['room']}-{r['frame']}"
    c = cfg.setdefault(n, W.load_cfg(os.path.join(F.scr(), 'fb148', n, 'cfg.json')))
    k, s = r['step'], c['steps'][r['step']]
    L, _ = W.lay(c, k)
    ys, xs = np.nonzero(L[..., 3] > 127)
    q = max(w / 2, (xs.max() - xs.min()) * 1.12, (ys.max() - ys.min()) * 1.12 * w / h)        # x2, or as large as the piece allows
    g = q * h / w
    x, y = int(np.clip((xs.min() + xs.max()) / 2 - q / 2, 0, 2720 - q)), int(np.clip((ys.min() + ys.max()) / 2 - g / 2, 0, max(1530 - g, 0)))
    im = W.lit(c, W.all_defaults(c, {s['slot']: k}), {s['slot']: k})
    E = FC.edit_full(c, k)[0] if os.path.exists(os.path.join(W.sdir(c, k), 'reg.png')) else np.full_like(im, 235)
    cells = [cv2.resize(i[y:y + int(g), x:x + int(q)], (w, h), interpolation=cv2.INTER_AREA if q > w else cv2.INTER_CUBIC) for i in (E, im)]
    st = np.full((h, h, 3), 255, np.uint8)
    J, _ = F.runlist() if 'J' not in cfg else (cfg['J'], None)
    cfg['J'] = J
    ref = [p for p in F.refs_of(J[s['run_list_id']]) if os.path.exists(W.X(p))] if s.get('run_list_id') in J else []
    if ref:
        i = cv2.imread(W.X(ref[0]), -1)
        if i.shape[2] == 4:
            a = i[..., 3:] / 255.
            i = (i[..., :3] * a + 255 * (1 - a)).astype(np.uint8)
        st = cv2.resize(i, (h, h), interpolation=cv2.INTER_AREA)
    t = np.hstack(cells + [st])
    cv2.putText(t, f"{len(T) + 1} {n} {k}", (6, 18), 0, .55, (0, 0, 255), 1, cv2.LINE_AA)
    T.append(cv2.copyMakeBorder(t, 0, 6, 0, 8, 0, value=(255, 255, 255)))
P = 28
for a in range(0, len(T), P):
    t = T[a:a + P]
    if len(t) % 2:
        t.append(np.full_like(t[0], 255))
    f = f'{sys.argv[2]}-{a // P + 1}.jpg'
    cv2.imwrite(f, np.vstack([np.hstack(t[i:i + 2]) for i in range(0, len(t), 2)]), [1, 80])
    print(f, len(t))
