"""publish_m45.py (MOCK45 round 2, $0): publish the 4 QA-passed MOCK45 edge fixes (7 files; status/qa/mock45-qa.json
publish_list, every fix PASS), HD_PUBLIC=0 only (rule 7), at NEW paths (<old stem>-m45.png beside the published file;
nothing is overwritten). The pattern of scripts/render/halo_sweep/publish_b1.py.

- Every live reference (the `layer` / `shadow` of a row or a wheel set) in the manifests the tour reads for the frame
  (site/tools/tour/<cfg>.json, read-only: manifest + wheel_manifests) is repointed in place; alpha_px / shadow_px /
  bbox_px / atlas are recomputed where the entry has them; an `mock45_m45` record per entry and per manifest.
- assets/manifest.json: old rows (where one exists) are marked superseded; one new -m45 row per file; each edited
  manifest's own row (where one exists) gets the new sha256 / bytes.
- fb128 scratch twins (repocheck4 compares <step>/layer.png): <step>/pre-m45/ keeps the current files, then the step
  files take the m45 files.

usage: HD_SCRATCH=... python3 publish_m45.py [--dry]
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'fb130_r2'))
import publish130 as P0  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SCR = os.environ['HD_SCRATCH']
FIX = os.path.join(SCR, 'mock45')
DATE = '2026-12-23'
QA_P = 'status/qa/mock45-qa.json'
REC_P = '$HD_SCRATCH/mock45/fixes.json'
SUF = '-m45'
STATUS = f"QA-passed ({QA_P}, MOCK45 $0 edge fix of the previous file); HD_PUBLIC=0 only (rule 7)"
SUP = f"superseded {DATE} by the -m45 file (MOCK45, {QA_P}); kept for rollback, not in the live manifests"
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()

# fixes.json item -> the tour config and its manifests (base folder, manifest files the tour reads)
FRAMES = {
    'wm-MB0-bedside-sconces': ('master.warm-modern', 'assets/renders/master/warm-modern/stage1-2026-11-17',
                               ['layers/manifest-fb16-fb94c.json', 'layers/manifest-wheels-r1-fb94c.json',
                                'layers/manifest-wheels-r2-fb94c.json', 'layers/manifest-wheels-fb82-qa-MB0.json']),
    'nordic-MB0-bedding-throw': ('master.nordic', 'assets/renders/master/nordic/fb128-2026-12-19',
                                 ['manifest-wheels-fb128-MB0.json']),
    'japandi-D1-candles': ('dining.japandi', 'assets/renders/dining/japandi/dj-2026-12-05',
                                  ['layers/manifest-fix3-fb94c-D1J.json', 'layers/manifest-wheels-fix3-fb94c-D1J.json']),
    'mc-M0-vase': ('living-room.modern-country', 'assets/renders/living-room/modern-country/m0mc-2026-12-05',
                   ['layers/manifest-fb94c.json']),
}
TWINS = {  # fb128 scratch twin step dirs (repocheck4)
    'assets/renders/master/nordic/fb128-2026-12-19/layers/MB0/bedding/bedding-cj-washed-linen-natural-set-r5-h1.png': 'fb128/MB0/d-bedding',
    'assets/renders/master/nordic/fb128-2026-12-19/layers/MB0/throw/throw-cj-waffle-blanket-200x230-beige-r5-b1.png': 'fb128/MB0/d-throw',
}


def bbox(a):
    ys, xs = np.nonzero(a)
    return [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]


def entries(o):
    """every dict with a `layer` or `shadow` png (rows, wheel sets, set rows), not history records"""
    if isinstance(o, dict):
        if any(isinstance(o.get(k), str) and o[k].endswith('.png') for k in ('layer', 'shadow')):
            yield o
        for k, v in o.items():
            if k in ('mock45_m45',) or k.startswith('halo_') or k.startswith('fb_r1'):
                continue
            yield from entries(v)
    elif isinstance(o, list):
        for v in o:
            yield from entries(v)


def main():
    dry = '--dry' in sys.argv
    qa = json.load(open(os.path.join(REPO, QA_P)))
    plist = set(qa['publish_list'])
    passed = {f for it in qa['fixes'] if it['result'] == 'PASS' and it['publish'] for f in it['files']}
    if plist != passed or len(plist) != 7:
        raise SystemExit('publish_list != the PASS files')
    fx = json.load(open(os.path.join(FIX, 'fixes.json')))['items']
    files = {}   # old rel -> (item, scratch, qa sha)
    for item, recs in fx.items():
        for r in recs:
            if r['file'] in plist:
                files[r['file']] = (item, os.path.join(FIX, r['file']), r['sha256'], r['published_sha256'])
    if set(files) != plist:
        raise SystemExit(f'fixes.json misses {plist - set(files)}')
    for old, (item, src, h, ph) in files.items():
        if sha(src) != h:
            raise SystemExit(f'{src}: not the QA copy')
        if sha(os.path.join(REPO, old)) != ph:
            raise SystemExit(f'{old}: published file is not the QA "before"')
        if os.path.exists(os.path.join(REPO, old[:-4] + SUF + '.png')):
            raise SystemExit(f'{old}{SUF}: exists, new files only')

    AMp = os.path.join(REPO, 'assets/manifest.json')
    AM = json.load(open(AMp))
    byp = {}
    for a in AM['assets']:
        byp.setdefault(a.get('path'), []).append(a)
    ids = {a.get('id') for a in AM['assets']}
    copies, rows_new, sup, mans, report = [], [], [], {}, []

    for old, (item, src, h, ph) in sorted(files.items()):
        cfg, base, mlist = FRAMES[item]
        new = old[:-4] + SUF + '.png'
        is_shadow = '/shadows/' in old
        copies.append((src, new))
        nrefs = 0
        for mrel in mlist:
            mp = os.path.join(REPO, base, mrel)
            if mp not in mans:
                mans[mp] = dict(m=json.load(open(mp)), rep=[])
            M = mans[mp]
            md = os.path.dirname(mp)
            for e in entries(M['m']):
                for key in ('layer', 'shadow'):
                    v = e.get(key)
                    if not isinstance(v, str):
                        continue
                    hit = next((b for b in (md, os.path.join(REPO, base), REPO)
                                if os.path.relpath(os.path.normpath(os.path.join(b, v)), REPO) == old), None)
                    if hit is None:
                        continue
                    nv = os.path.relpath(os.path.join(REPO, new), hit)
                    rec = e.setdefault('mock45_m45', dict(qa=f'{QA_P} fixes["{item}"]: PASS', record=REC_P, date=DATE))
                    rec['previous_' + key] = v
                    e[key] = nv
                    A1 = cv2.imread(src, -1)
                    if key == 'layer':
                        a1 = A1[..., 3] > 0
                        if 'alpha_px' in e:
                            rec['alpha_px_field_before'] = e['alpha_px']
                            e['alpha_px'] = int(a1.sum())
                        if 'bbox_px' in e:
                            rec['bbox_px_field_before'] = e['bbox_px']
                            e['bbox_px'] = bbox(a1)
                    else:
                        S1 = A1 if A1.ndim == 2 else A1[..., :3].min(2)
                        if 'shadow_px' in e:
                            rec['shadow_px_field_before'] = e['shadow_px']
                            e['shadow_px'] = int((S1 < 255).sum())
                    M['rep'].append(dict(old=v, new=nv, key=key))
                    nrefs += 1
        if not nrefs:
            raise SystemExit(f'{old}: no live reference')
        # atlas: recompute from the entry's final layer + shadow (after both repoints, below)
        r0 = byp.get(old, [])
        if len(r0) > 1:
            raise SystemExit(f'{old}: {len(r0)} asset rows')
        e = dict(id=(r0[0]['id'] if r0 else 'mock45-' + old.replace('assets/renders/', '').replace('/', '-')[:-4]) + SUF,
                 path=new, kind=(r0[0].get('kind') if r0 else ('shadow (L, multiply)' if is_shadow else 'layer RGBA (straight alpha)')),
                 room=r0[0].get('room') if r0 else None, style=r0[0].get('style') if r0 else None,
                 created=DATE, tokens=0, status=STATUS,
                 model='code (MOCK45 $0 edge fix, scripts/render/mock45/fix_named.py) over: ' + (str(r0[0].get('model')) if r0 else old),
                 previous=dict(id=r0[0]['id'] if r0 else None, path=old, sha256=ph,
                               note=None if r0 else 'the previous file had no row in assets/manifest.json'))
        if e['id'] in ids:
            raise SystemExit(f'asset id {e["id"]} exists')
        ids.add(e['id'])
        rows_new.append(e)
        if r0:
            sup.append((r0[0], e['id']))
        report.append(dict(item=item, old=old, new=new, refs=nrefs, old_row=r0[0]['id'] if r0 else None))

    # atlas recompute for every repointed entry that has one
    for mp, M in mans.items():
        md = os.path.dirname(mp)
        for e in entries(M['m']):
            if 'mock45_m45' in e and isinstance(e.get('atlas'), dict) and e.get('layer') and e.get('shadow'):
                Lp = next((s for s, n in copies if os.path.normpath(os.path.join(md, e['layer'])) == os.path.join(REPO, n)), None)
                Sp = next((s for s, n in copies if os.path.normpath(os.path.join(md, e['shadow'])) == os.path.join(REPO, n)), None)
                L = cv2.imread(Lp or os.path.normpath(os.path.join(md, e['layer'])), -1)
                S = cv2.imread(Sp or os.path.normpath(os.path.join(md, e['shadow'])), -1)
                if S is not None and S.ndim == 3:
                    S = S[..., :3].min(2)
                if L is None or S is None:
                    continue
                na = P0.atlas_entry(L, S)
                if na.get('crop_px') != e['atlas'].get('crop_px'):
                    e['mock45_m45']['atlas_crop_before'] = e['atlas'].get('crop_px')
                    e['atlas'] = na

    print(json.dumps(dict(report=report, manifests={os.path.relpath(k, REPO): len(v['rep']) for k, v in mans.items()}), indent=1))
    if dry:
        return
    for src, rel in copies:
        dst = os.path.join(REPO, rel)
        shutil.copyfile(src, dst)
        if sha(dst) != sha(src):
            raise SystemExit(f'{rel}: copy differs')
    for old, sd in TWINS.items():
        d = os.path.join(SCR, sd)
        pre = os.path.join(d, 'pre-m45')
        if not os.path.exists(pre):
            os.makedirs(pre)
            shutil.copy2(os.path.join(d, 'layer.png'), os.path.join(pre, 'layer.png'))
        tmp = os.path.join(d, 'layer.png.m45tmp')
        shutil.copyfile(files[old][1], tmp)
        os.replace(tmp, os.path.join(d, 'layer.png'))
    for mp, M in mans.items():
        if not M['rep']:
            continue
        M['m']['mock45_m45'] = dict(date=DATE, brief='MOCK45 round 2: publish the QA-passed $0 edge fixes (HD_PUBLIC=0)', qa=QA_P,
                                    status=STATUS, tool='scripts/render/mock45/publish_m45.py', previous='git history of this file',
                                    new_files_suffix=SUF, repointed=M['rep'])
        nl = open(mp).read().endswith('\n')
        with open(mp, 'w') as f:
            f.write(json.dumps(M['m'], indent=1, ensure_ascii=False) + ('\n' if nl else ''))
    for e in rows_new:
        p = os.path.join(REPO, e['path'])
        e.update(sha256=sha(p), bytes=os.path.getsize(p))
    for r, by in sup:
        r['status'] = SUP + '; was: ' + str(r.get('status'))
        r['superseded_by'] = by
    AM['assets'] += rows_new
    for mp, M in mans.items():
        rel = os.path.relpath(mp, REPO)
        for r in byp.get(rel, []):
            if M['rep']:
                r.update(updated=DATE, sha256=sha(mp), bytes=os.path.getsize(mp))
    nl = open(AMp).read().endswith('\n')
    with open(AMp, 'w') as f:
        f.write(json.dumps(AM, indent=1, ensure_ascii=False) + ('\n' if nl else ''))
    for r in report:
        print('published', r['old'], '->', r['new'])


if __name__ == '__main__':
    main()
