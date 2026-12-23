"""publish_m45b.py (MOCK45 round 2 + MOCK46 r2, $0): publish the QA-passed files at HD_PUBLIC=0 only (rule 7), at NEW paths
(<old stem><suffix>.png beside the published file; nothing is overwritten). The pattern of publish_m45.py, for two batches:

- m45b: status/qa/mock45-r2-qa.json publish_list (10 files; the wm D1 curtains FAIL and stay), copies in $HD_SCRATCH/mock45b,
  byte-identical to $HD_SCRATCH/mock45b/fixes.json sha256, suffix -m45b.
- m46:  status/qa/mock45-qa.json mock46_r2.publish_list (the nordic MB0 floor-lamp + magazine-holder, layer + shadow, one unit),
  copies in $HD_SCRATCH/mock46, sha256 prefixes as QA recorded them, suffix -m46.

Every live reference (`layer` / `shadow` of a row, a wheel set or an option) in the manifests the frame's tour config reads
(site/tools/tour/<cfg>.json, read-only: manifest + wheel_manifest + wheel_manifests) is repointed in place; alpha_px /
shadow_px / bbox_px / atlas are recomputed where the entry has them; a record per entry and per manifest.
assets/manifest.json: old rows marked superseded, one new row per file, each edited manifest's own row gets the new sha256.
fb128 scratch twins (repocheck4 compares <step>/layer.png and shadow.png): <step>/pre-<suffix>/ keeps the current files.

usage: HD_SCRATCH=... python3 publish_m45b.py [--dry]
"""
from __future__ import annotations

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
TOUR = os.path.join(REPO, 'site/tools/tour')
SCR = os.environ['HD_SCRATCH']
DATE = '2026-12-23'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
HIST = ('mock45_m45', 'mock45_m45b', 'mock46_m46')

NB = 'assets/renders/master/nordic/fb128-2026-12-19/'
BATCHES = [
    dict(name='m45b', suf='-m45b', key='mock45_m45b', root=os.path.join(SCR, 'mock45b'), qa='status/qa/mock45-r2-qa.json', qa_sec=None, n=10,
         record='$HD_SCRATCH/mock45b/fixes.json', brief='MOCK45 round 2: publish the QA-passed $0 edge fixes (HD_PUBLIC=0)',
         tool='code (MOCK45 round 2 $0 edge fix, scripts/render/mock45/fix_r2.py) over: '),
    dict(name='m46', suf='-m46', key='mock46_m46', root=os.path.join(SCR, 'mock46'), qa='status/qa/mock45-qa.json', qa_sec='mock46_r2', n=4,
         record='$HD_SCRATCH/mock46 (scripts/render/mock46/move_leg.py r2)',
         brief='MOCK46 r2: the nordic MB0 floor-lamp leg moved out of the basket layer, with its own shadow (published together, HD_PUBLIC=0)',
         tool='code (MOCK46 r2 $0 leg move, scripts/render/mock46/move_leg.py) over: ',
         prefixes={NB + 'layers/MB0/floor-lamp/floor-lamp-aliexpress-wabi-sabi-japan-floor-217361-r10.png': '55c04d62',
                   NB + 'shadows/MB0/floor-lamp/floor-lamp-aliexpress-wabi-sabi-japan-floor-217361-r10.png': '82fce74d',
                   NB + 'layers/MB0/magazine-holder/magazine-holder-cj-felt-log-basket-r10.png': '1ae8be1b',
                   NB + 'shadows/MB0/magazine-holder/magazine-holder-cj-felt-log-basket-r10.png': '32dbdf92'}),
]
# the frame (tour config) of every file, by its folder
CFG_OF = [('assets/renders/master/nordic/fb128-2026-12-19/', 'master.nordic.json'),
          ('assets/renders/work/warm-modern/stage1-2026-11-20/', 'work.warm-modern.json'),
          ('assets/renders/living-room/mediterranean/m0med-2026-12-05/', 'living-room.mediterranean.json'),
          ('assets/renders/dining/warm-modern/stage1-2026-11-20/', 'dining.warm-modern.json')]
TWINS = {  # fb128 scratch twin step dirs (repocheck4): old rel -> (step dir, file)
    NB + 'layers/MB0/curtains/curtains-aliexpress-linen-blend-s-fold-180502.png': ('fb128/MB0/d-curtains3', 'layer.png'),
    NB + 'layers/MB0/floor-lamp/floor-lamp-aliexpress-wabi-sabi-japan-floor-217361-r10.png': ('fb128/MB0/d-right', 'layer.png'),
    NB + 'shadows/MB0/floor-lamp/floor-lamp-aliexpress-wabi-sabi-japan-floor-217361-r10.png': ('fb128/MB0/d-right', 'shadow.png'),
    NB + 'layers/MB0/magazine-holder/magazine-holder-cj-felt-log-basket-r10.png': ('fb128/MB0/d-magazine', 'layer.png'),
    NB + 'shadows/MB0/magazine-holder/magazine-holder-cj-felt-log-basket-r10.png': ('fb128/MB0/d-magazine', 'shadow.png'),
}
GOES_WITH = ("d-right (floor-lamp): since MOCK46 (2026-12-23, -m46) the lamp's lower middle leg lives in the floor-lamp layer, with its own "
             "shadow; this basket layer holds the basket only (one component) and keeps its cast shadow. The two rows were published together")


def bbox(a):
    ys, xs = np.nonzero(a)
    return [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]


def entries(o, path=''):
    """every dict with a `layer` or `shadow` png (rows, wheel sets, set rows, options), not history records"""
    if isinstance(o, dict):
        if any(isinstance(o.get(k), str) and o[k].endswith('.png') for k in ('layer', 'shadow')):
            yield path, o
        for k, v in o.items():
            if k in HIST or k.startswith('halo_') or k.startswith('fb_r1') or k.startswith('previous') or k.startswith('pre_'):
                continue
            yield from entries(v, f'{path}/{k}')
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from entries(v, f'{path}[{i}]')


def cfg_manifests(cfg):
    c = json.load(open(os.path.join(TOUR, cfg)))
    base = c['layers']
    ml = [c['manifest']] + ([c['wheel_manifest']] if c.get('wheel_manifest') else []) + list(c.get('wheel_manifests') or [])
    return base, list(dict.fromkeys(ml))


def batch_files(B):
    qa = json.load(open(os.path.join(REPO, B['qa'])))
    if B['qa_sec']:
        qa = qa[B['qa_sec']]
        plist = set(qa['publish_list'])
        passed = {f['file'] for f in qa['files'] if f['result'] == 'PASS'}
    else:
        plist = set(qa['publish_list'])
        passed = {f for it in qa['fixes'] if it['result'] == 'PASS' and it['publish'] for f in it['files']}
        if set(qa['keep_original']) & plist:
            raise SystemExit('a keep_original file is in the publish_list')
    if plist != passed or len(plist) != B['n']:
        raise SystemExit(f'{B["name"]}: publish_list != the PASS files')
    files = {}  # old rel -> (scratch, qa sha, published sha before)
    if B['name'] == 'm45b':
        fx = json.load(open(os.path.join(B['root'], 'fixes.json')))['items']
        for item, recs in fx.items():
            for r in recs:
                if r['file'] in plist:
                    files[r['file']] = (item, os.path.join(B['root'], r['file']), r['sha256'], r['published_sha256'])
    else:
        for f in plist:
            src = os.path.join(B['root'], f)
            h = sha(src)
            if not h.startswith(B['prefixes'][f]):
                raise SystemExit(f'{src}: sha {h[:8]} != QA {B["prefixes"][f]}')
            files[f] = ('mock46-MB0-lamp-leg', src, h, sha(os.path.join(REPO, f)))
    if set(files) != plist:
        raise SystemExit(f'{B["name"]}: no record for {plist - set(files)}')
    for old, (item, src, h, ph) in files.items():
        if sha(src) != h:
            raise SystemExit(f'{src}: not the QA copy')
        if sha(os.path.join(REPO, old)) != ph:
            raise SystemExit(f'{old}: published file is not the QA "before"')
        if os.path.exists(os.path.join(REPO, old[:-4] + B['suf'] + '.png')):
            raise SystemExit(f'{old}{B["suf"]}: exists, new files only')
    return files


def main():
    dry = '--dry' in sys.argv
    AMp = os.path.join(REPO, 'assets/manifest.json')
    AM = json.load(open(AMp))
    byp = {}
    for a in AM['assets']:
        byp.setdefault(a.get('path'), []).append(a)
    ids = {a.get('id') for a in AM['assets']}
    copies, rows_new, sup, mans, report = [], [], [], {}, []
    allfiles = {}
    for B in BATCHES:
        files = batch_files(B)
        for old, (item, src, h, ph) in sorted(files.items()):
            allfiles[old] = (B, src)
            cfg = next(c for pre, c in CFG_OF if old.startswith(pre))
            base, mlist = cfg_manifests(cfg)
            new = old[:-4] + B['suf'] + '.png'
            is_shadow = '/shadows/' in old
            copies.append((src, new))
            nrefs = 0
            for mrel in mlist:
                mp = os.path.join(REPO, base, mrel)
                if mp not in mans:
                    mans[mp] = dict(m=json.load(open(mp)), rep=[], keys=set())
                M = mans[mp]
                md = os.path.dirname(mp)
                for jp, e in entries(M['m']):
                    for key in ('layer', 'shadow'):
                        v = e.get(key)
                        if not isinstance(v, str):
                            continue
                        hit = next((b for b in (md, os.path.join(REPO, base), REPO)
                                    if os.path.relpath(os.path.normpath(os.path.join(b, v)), REPO) == old), None)
                        if hit is None:
                            continue
                        nv = os.path.relpath(os.path.join(REPO, new), hit)
                        rec = e.setdefault(B['key'], dict(qa=f'{B["qa"]}{" " + B["qa_sec"] if B["qa_sec"] else ""} ({item}): PASS',
                                                          record=B['record'], date=DATE))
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
                        if B['name'] == 'm46' and e.get('step') == 'd-magazine' and 'goes_with' in e and key == 'layer':
                            rec['goes_with_before'] = e['goes_with']
                            e['goes_with'] = GOES_WITH
                        M['rep'].append(dict(old=v, new=nv, key=key, at=jp, batch=B['name']))
                        M['keys'].add(B['name'])
                        nrefs += 1
            if not nrefs:
                raise SystemExit(f'{old}: no live reference')
            r0 = byp.get(old, [])
            if len(r0) > 1:
                raise SystemExit(f'{old}: {len(r0)} asset rows')
            qa_ref = B['qa'] + (' ' + B['qa_sec'] if B['qa_sec'] else '')
            e = dict(id=(r0[0]['id'] if r0 else 'mock45-' + old.replace('assets/renders/', '').replace('/', '-')[:-4]) + B['suf'],
                     path=new, kind=(r0[0].get('kind') if r0 else ('shadow (L, multiply)' if is_shadow else 'layer RGBA (straight alpha)')),
                     room=r0[0].get('room') if r0 else None, style=r0[0].get('style') if r0 else None,
                     created=DATE, tokens=0,
                     status=f'QA-passed ({qa_ref}, $0 code fix of the previous file); HD_PUBLIC=0 only (rule 7)',
                     model=B['tool'] + (str(r0[0].get('model')) if r0 else old),
                     previous=dict(id=r0[0]['id'] if r0 else None, path=old, sha256=ph,
                                   note=None if r0 else 'the previous file had no row in assets/manifest.json'))
            if e['id'] in ids:
                raise SystemExit(f'asset id {e["id"]} exists')
            ids.add(e['id'])
            rows_new.append(e)
            if r0:
                sup.append((r0[0], e['id'], f'superseded {DATE} by the {B["suf"]} file ({qa_ref}); kept for rollback, not in the live manifests'))
            report.append(dict(batch=B['name'], cfg=cfg, old=old, new=new, refs=nrefs, old_row=r0[0]['id'] if r0 else None))

    # atlas recompute for every repointed entry that has one
    for mp, M in mans.items():
        md = os.path.dirname(mp)
        for _, e in entries(M['m']):
            k = next((x for x in HIST[1:] if x in e), None)
            if k and isinstance(e.get('atlas'), dict) and e.get('layer') and e.get('shadow'):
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
                    e[k]['atlas_crop_before'] = e['atlas'].get('crop_px')
                    e['atlas'] = na

    print(json.dumps(dict(report=report, manifests={os.path.relpath(k, REPO): [(r['key'], r['at'], r['batch']) for r in v['rep']] for k, v in mans.items()}), indent=1))
    if dry:
        return
    for src, rel in copies:
        dst = os.path.join(REPO, rel)
        shutil.copyfile(src, dst)
        if sha(dst) != sha(src):
            raise SystemExit(f'{rel}: copy differs')
    for old, (sd, fn) in TWINS.items():
        B, src = allfiles[old]
        d = os.path.join(SCR, sd)
        pre = os.path.join(d, 'pre' + B['suf'])
        os.makedirs(pre, exist_ok=True)
        if not os.path.exists(os.path.join(pre, fn)):
            shutil.copy2(os.path.join(d, fn), os.path.join(pre, fn))
        tmp = os.path.join(d, fn + '.tmp')
        shutil.copyfile(src, tmp)
        os.replace(tmp, os.path.join(d, fn))
    for mp, M in mans.items():
        if not M['rep']:
            continue
        for B in BATCHES:
            if B['name'] in M['keys']:
                M['m'][B['key']] = dict(date=DATE, brief=B['brief'], qa=B['qa'] + (' ' + B['qa_sec'] if B['qa_sec'] else ''),
                                        tool='scripts/render/mock45/publish_m45b.py', previous='git history of this file',
                                        new_files_suffix=B['suf'], repointed=[{k: v for k, v in r.items() if k != 'batch'} for r in M['rep'] if r['batch'] == B['name']])
        nl = open(mp).read().endswith('\n')
        with open(mp, 'w') as f:
            f.write(json.dumps(M['m'], indent=1, ensure_ascii=False) + ('\n' if nl else ''))
    for e in rows_new:
        p = os.path.join(REPO, e['path'])
        e.update(sha256=sha(p), bytes=os.path.getsize(p))
    for r, by, note in sup:
        r['status'] = note + '; was: ' + str(r.get('status'))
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
