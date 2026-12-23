"""rnd2_check.py (MOCK45, $0): RND2 with the MOCK45 scratch copies in place of the published files, for every tour frame
that reads one of them (tourstack.tour_configs()), in the repocheck method (tourstack.Stack.rnd2: every combination of the
frame's wheels against the all-defaults composite of the same file set; 0 px may change outside the union of the swapped
regions). Also, per frame: the default composite before vs after changes only inside the old and new regions of the
replaced files (a fix touches nothing else).

usage: HD_SCRATCH=... python3 rnd2_check.py [--out <json>]
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sheet as SH  # noqa: E402
import tourstack as T  # noqa: E402


def main():
    a = sys.argv[1:]
    out = a[a.index('--out') + 1] if '--out' in a else None
    ov = SH.overrides()
    res = {}
    for n in T.tour_configs():
        s = T.Stack(n)
        files = {r['layer'] for r in s.rows} | {r['shadow'] for r in s.rows if r['shadow']}
        for w in s.wheels.values():
            for rows in w['sets'].values():
                files |= {r['layer'] for r in rows} | {r['shadow'] for r in rows if r['shadow']}
        hit = sorted(f for f in files if f in ov)
        if not hit:
            continue
        before = s.compose()
        reg_old = np.zeros(s.plate.shape[:2], bool)
        for f in hit:
            im = s.rd(f)
            reg_old |= (im[..., 3] > 0) if im.ndim == 3 else (im < 255)
        s.override = ov
        s.cache = {}
        after = s.compose()
        reg_new = np.zeros(s.plate.shape[:2], bool)
        for f in hit:
            im = s.rd(f)
            reg_new |= (im[..., 3] > 0) if im.ndim == 3 else (im < 255)
        ch = np.abs(after.astype(int) - before.astype(int)).max(2) > 0
        r2 = s.rnd2()
        res[n] = dict(replaced=[os.path.relpath(f, T.REPO) for f in hit], rnd2_with_fixes=r2,
                      default_changed_px=int(ch.sum()), default_changed_outside_old_new_regions=int((ch & ~(reg_old | reg_new)).sum()))
        print(n, json.dumps(res[n]), flush=True)
    ok = all(v['rnd2_with_fixes']['changed_outside_union'] == 0 and v['default_changed_outside_old_new_regions'] == 0 for v in res.values())
    rep = dict(frames=res, all_zero=ok)
    if out:
        json.dump(rep, open(out, 'w'), indent=1)
    print('RND2 all zero:', ok)


if __name__ == '__main__':
    main()
