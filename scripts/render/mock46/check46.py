"""check46.py (MOCK46 round 2, $0): the shadow-split test QA set (status/qa/mock45-qa.json mock46.fix). On the MB0 stack
(sheet46.comp), with the basket hidden and again with the lamp hidden, the sunlit floor at x 2430-2500, y 1300-1340 must
be within +-3 levels of the same view from the published files, apart from the leg's own strip (the moved leg piece and
the shadow weight w > 0 of move_leg.py, grown by 2 px). Also reports the whole crop x 2250-2720, y 1000-1420.

usage: HD_SCRATCH=... python3.12 check46.py [--out <json>]
"""
import json
import os
import sys

import cv2
import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet46 as S  # noqa: E402


def main():
    a = sys.argv[1:]
    out = a[a.index('--out') + 1] if '--out' in a else None
    r = {x['slot']: x for x in S.m['layers']}
    Ln, Lo = S.rd(r['floor-lamp']['layer'], True), S.rd(r['floor-lamp']['layer'], False)
    Sn, So = S.rd(r['floor-lamp']['shadow'], True), S.rd(r['floor-lamp']['shadow'], False)
    strip = (Ln[..., 3] != Lo[..., 3]) | (np.abs(Ln.astype(int) - Lo.astype(int)).max(2) > 0) | (Sn != So)
    strip = ndi.binary_dilation(strip, iterations=2)
    res = {}
    for name, skip in (('basket_hidden', ('magazine-holder',)), ('lamp_hidden', ('floor-lamp',))):
        d = np.abs(S.comp(True, skip=skip).astype(int) - S.comp(False, skip=skip).astype(int)).max(2)
        ex = strip if name == 'basket_hidden' else np.zeros_like(strip)
        win = np.zeros_like(strip)
        win[1300:1341, 2430:2501] = True
        crop = np.zeros_like(strip)
        crop[1000:1420, 2250:2720] = True
        res[name] = dict(window_max=int(d[win & ~ex].max()), window_px_over3=int(((d > 3) & win & ~ex).sum()),
                         window_excluded_px=int((win & ex).sum()),
                         crop_max_outside_strip=int(d[crop & ~ex].max()), crop_px_over3_outside_strip=int(((d > 3) & crop & ~ex).sum()))
    d = np.abs(S.comp(True).astype(int) - S.comp(False).astype(int)).max(2)
    res['default'] = dict(px_changed=int((d > 0).sum()), px_over3=int((d > 3).sum()), max=int(d.max()))
    res['pass'] = all(res[k]['window_max'] <= 3 for k in ('basket_hidden', 'lamp_hidden'))
    print(json.dumps(res, indent=1))
    if out:
        json.dump(res, open(out, 'w'), indent=1)


if __name__ == '__main__':
    main()
