"""rnd2_published.py (MOCK45 round 2 + MOCK46, $0): checks on the PUBLISHED state after publish_m45b.py.

  --sha            every -m45b / -m46 file (assets/manifest.json rows) is byte-identical to its QA copy (fixes.json sha256 /
                   the MOCK46 QA prefixes) and to its row's sha256
  --who            which tour configs read a -m45b / -m46 file
  <cfg>            one frame (one process per frame): RND2 of the published stack (tourstack.Stack.rnd2, every combination),
                   and the default composite against the pre-publish state (the new files overridden by the previous ones):
                   0 px may change outside the old and new regions of the replaced files

usage: HD_SCRATCH=... python3 rnd2_published.py --sha | --who | master.nordic.json [--out <json>] [--suffix -r2f]
       (--suffix: the new files are the rows whose path ends <suffix>.png instead of -m45b / -m46; not with --sha)
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tourstack as T  # noqa: E402
import publish_m45b as PB  # noqa: E402

REPO = T.REPO
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def new_rows():
    AM = json.load(open(os.path.join(REPO, 'assets/manifest.json')))
    a = sys.argv[1:]
    suf = (a[a.index('--suffix') + 1] + '.png',) if '--suffix' in a else ('-m45b.png', '-m46.png')
    return [r for r in AM['assets'] if r.get('path', '').endswith(suf)]


def files_of(s):
    f = {r['layer'] for r in s.rows} | {r['shadow'] for r in s.rows if r['shadow']}
    for w in s.wheels.values():
        for rows in w['sets'].values():
            f |= {r['layer'] for r in rows} | {r['shadow'] for r in rows if r['shadow']}
    return f


def main():
    a = sys.argv[1:]
    rows = new_rows()
    if '--sha' in a:
        fx = {r['file']: r['sha256'] for recs in json.load(open(os.path.join(PB.SCR, 'mock45b/fixes.json')))['items'].values() for r in recs}
        pre = PB.BATCHES[1]['prefixes']
        out = []
        for r in rows:
            p = os.path.join(REPO, r['path'])
            h = sha(p)
            old = r['previous']['path']
            qa = fx.get(old) if r['path'].endswith('-m45b.png') else pre.get(old)
            ok = h == r['sha256'] and (h == qa if r['path'].endswith('-m45b.png') else h.startswith(qa))
            out.append(dict(path=r['path'], sha256=h[:8], qa=(qa or '')[:8], ok=ok))
            print('OK ' if ok else 'BAD', h[:8], r['path'])
        print('all identical to the QA copies:', all(o['ok'] for o in out), len(out), 'files')
        return
    news = {os.path.join(REPO, r['path']): os.path.join(REPO, r['previous']['path']) for r in rows}
    if '--who' in a:
        for n in T.tour_configs():
            s = T.Stack(n)
            hit = sorted(os.path.relpath(f, REPO) for f in files_of(s) if f in news)
            if hit:
                print(n, len(hit), json.dumps(hit))
        return
    n = a[0]
    out = a[a.index('--out') + 1] if '--out' in a else None
    s = T.Stack(n)
    hit = sorted(f for f in files_of(s) if f in news)
    r2 = s.rnd2()
    after = s.compose()
    reg = np.zeros(s.plate.shape[:2], bool)
    for f in hit:
        im = s.rd(f)
        reg |= (im[..., 3] > 0) if im.ndim == 3 else (im < 255)
    s.override = {f: news[f] for f in hit}
    s.cache = {}
    before = s.compose()
    for f in hit:
        im = s.rd(f)
        reg |= (im[..., 3] > 0) if im.ndim == 3 else (im < 255)
    ch = np.abs(after.astype(int) - before.astype(int)).max(2) > 0
    res = dict(frame=n, published=[os.path.relpath(f, REPO) for f in hit], rnd2=r2, default_changed_px=int(ch.sum()),
               default_changed_outside_old_new_regions=int((ch & ~reg).sum()))
    res['all_zero'] = r2['changed_outside_union'] == 0 and res['default_changed_outside_old_new_regions'] == 0
    print(json.dumps(res))
    if out:
        json.dump(res, open(out, 'w'), indent=1)


if __name__ == '__main__':
    main()
