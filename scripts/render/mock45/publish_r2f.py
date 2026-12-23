"""publish_r2f.py (REG1FIX round 2, $0): publish the one QA-passed second $0 try (status/qa/reg1fix-qa.json `round2`,
B2 'PASS (publish)': the M0-MC waffle throw) at HD_PUBLIC=0 only (rule 7), at a NEW path (<old stem>-r2f.png beside the
published file; nothing is overwritten). Same pattern as publish_r1f.py:

- the copy is $HD_SCRATCH/reg1fix2/<repo path>, byte-identical to $HD_SCRATCH/reg1fix2/fixes.json sha256;
- the published file must still be the one QA judged (unchanged in git since round2.branch_head_judged);
- every live `layer` / `shadow` reference is repointed in place (record `reg1fix_r2f` per entry and per manifest);
- assets/manifest.json: the old row marked superseded, one new row, each edited manifest's own row gets the new sha256.
The B4 set-A copy is NOT published (QA round2: keep the published set-A-r1f).

usage: HD_SCRATCH=... python3 publish_r2f.py [--dry]
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'fb130_r2'))
import publish130 as P0  # noqa: E402
import publish_m45b as PB  # noqa: E402  (entries, bbox, cfg_manifests)
import tourstack as T  # noqa: E402

REPO = T.REPO
SCR = os.environ['HD_SCRATCH']
ROOT = os.path.join(SCR, 'reg1fix2')
QA = 'status/qa/reg1fix-qa.json'
SUF, KEY, DATE = '-r2f', 'reg1fix_r2f', '2026-12-23'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
FIXKEY = {'throw-cj-cotton-waffle-ruffle-khaki-150x200.png': 'throw'}


def files_to_publish():
    qa = json.load(open(os.path.join(REPO, QA)))['round2']
    fx = json.load(open(os.path.join(ROOT, 'fixes.json')))['items']
    pub = [p.split(' ')[0] for p in qa['publish']]
    out = {}
    for it in qa['items']:
        if not it['verdict'].startswith('PASS'):
            continue
        for f in pub:
            k = FIXKEY[os.path.basename(f)]
            rec = fx[k]
            if rec['file'] != f:
                raise SystemExit(f'{f}: fixes.json names {rec["file"]}')
            src = os.path.join(ROOT, f)
            if sha(src) != rec['sha256'] or not rec['sha256'].startswith('682d7eb7'):
                raise SystemExit(f'{src}: not the QA copy')
            ch = subprocess.run(['git', 'diff', '--quiet', qa['branch_head_judged'], 'HEAD', '--', f], cwd=REPO)
            if ch.returncode != 0 or subprocess.run(['git', 'diff', '--quiet', '--', f], cwd=REPO).returncode != 0:
                raise SystemExit(f'{f}: changed since the QA judged it')
            if os.path.exists(os.path.join(REPO, f[:-4] + SUF + '.png')):
                raise SystemExit(f'{f[:-4]}{SUF}.png exists: new files only')
            out[f] = (f'round2 item {it["item"]} {it["name"]}', src, rec['sha256'], sha(os.path.join(REPO, f)))
    if len(out) != 1:
        raise SystemExit(f'expected 1 PASS file, got {len(out)}')
    return out


def main():
    dry = '--dry' in sys.argv
    AMp = os.path.join(REPO, 'assets/manifest.json')
    AM = json.load(open(AMp))
    byp = {}
    for a in AM['assets']:
        byp.setdefault(a.get('path'), []).append(a)
    ids = {a.get('id') for a in AM['assets']}
    files = files_to_publish()
    live = T.tour_configs()
    copies, rows_new, sup, mans, report = [], [], [], {}, []
    for old, (item, src, h, ph) in sorted(files.items()):
        cfgs = []
        for n in live:
            s = T.Stack(n)
            fs = {r['layer'] for r in s.rows} | {r['shadow'] for r in s.rows if r['shadow']}
            for w in s.wheels.values():
                for rows in w['sets'].values():
                    fs |= {r['layer'] for r in rows} | {r['shadow'] for r in rows if r['shadow']}
            if os.path.join(REPO, old) in fs:
                cfgs.append(n)
        new = old[:-4] + SUF + '.png'
        copies.append((src, new))
        nrefs = 0
        for cfg in cfgs:
            base, mlist = PB.cfg_manifests(cfg)
            for mrel in mlist:
                mp = os.path.join(REPO, base, mrel)
                if not os.path.exists(mp):
                    continue
                if mp not in mans:
                    mans[mp] = dict(m=json.load(open(mp)), rep=[])
                M = mans[mp]
                md = os.path.dirname(mp)
                for jp, e in PB.entries(M['m']):
                    for key in ('layer', 'shadow'):
                        v = e.get(key)
                        if not isinstance(v, str):
                            continue
                        hit = next((b for b in (md, os.path.join(REPO, base), REPO)
                                    if os.path.relpath(os.path.normpath(os.path.join(b, v)), REPO) == old), None)
                        if hit is None:
                            continue
                        nv = os.path.relpath(os.path.join(REPO, new), hit)
                        rec = e.setdefault(KEY, dict(qa=f'{QA} ({item}): PASS', record='$HD_SCRATCH/reg1fix2/fixes.json', date=DATE))
                        rec['previous_' + key] = v
                        e[key] = nv
                        if key == 'layer':
                            a1 = cv2.imread(src, -1)[..., 3] > 0
                            if 'alpha_px' in e:
                                rec['alpha_px_field_before'] = e['alpha_px']
                                e['alpha_px'] = int(a1.sum())
                            if 'bbox_px' in e:
                                rec['bbox_px_field_before'] = e['bbox_px']
                                e['bbox_px'] = PB.bbox(a1)
                        M['rep'].append(dict(old=v, new=nv, key=key, at=jp))
                        nrefs += 1
        if not nrefs:
            raise SystemExit(f'{old}: no live reference')
        r0 = byp.get(old, [])
        if len(r0) > 1:
            raise SystemExit(f'{old}: {len(r0)} asset rows')
        e = dict(id=(r0[0]['id'] if r0 else 'reg1fix2-' + old.replace('assets/renders/', '').replace('/', '-')[:-4]) + SUF,
                 path=new, kind=(r0[0].get('kind') if r0 else 'layer RGBA (straight alpha)'),
                 room=r0[0].get('room') if r0 else None, style=r0[0].get('style') if r0 else None,
                 created=DATE, tokens=0,
                 status=f'QA-passed ({QA}, $0 code fix of the previous file); HD_PUBLIC=0 only (rule 7)',
                 model='code (REG1FIX $0 fix, scripts/render/mock45/fix_reg1b.py) over: ' + (str(r0[0].get('model')) if r0 else old),
                 previous=dict(id=r0[0]['id'] if r0 else None, path=old, sha256=ph,
                               note=None if r0 else 'the previous file had no row in assets/manifest.json'))
        if e['id'] in ids:
            raise SystemExit(f'asset id {e["id"]} exists')
        ids.add(e['id'])
        rows_new.append(e)
        if r0:
            sup.append((r0[0], e['id'], f'superseded {DATE} by the {SUF} file ({QA}); kept for rollback, not in the live manifests'))
        report.append(dict(cfgs=cfgs, old=old, new=new, refs=nrefs, old_row=r0[0]['id'] if r0 else None))

    for mp, M in mans.items():
        md = os.path.dirname(mp)
        for _, e in PB.entries(M['m']):
            if KEY in e and isinstance(e.get('atlas'), dict) and e.get('layer') and e.get('shadow'):
                Lp = next((s for s, n in copies if os.path.normpath(os.path.join(md, e['layer'])) == os.path.join(REPO, n)), None)
                L = cv2.imread(Lp or os.path.normpath(os.path.join(md, e['layer'])), -1)
                S = cv2.imread(os.path.normpath(os.path.join(md, e['shadow'])), -1)
                if S is not None and S.ndim == 3:
                    S = S[..., :3].min(2)
                if L is None or S is None:
                    continue
                na = P0.atlas_entry(L, S)
                if na.get('crop_px') != e['atlas'].get('crop_px'):
                    e[KEY]['atlas_crop_before'] = e['atlas'].get('crop_px')
                    e['atlas'] = na

    print(json.dumps(dict(report=report, manifests={os.path.relpath(k, REPO): [(r['key'], r['at']) for r in v['rep']] for k, v in mans.items()}), indent=1))
    if dry:
        return
    for src, rel in copies:
        dst = os.path.join(REPO, rel)
        with open(src, 'rb') as a, open(dst, 'xb') as b:
            b.write(a.read())
        if sha(dst) != sha(src):
            raise SystemExit(f'{rel}: copy differs')
    for mp, M in mans.items():
        if not M['rep']:
            continue
        M['m'][KEY] = dict(date=DATE, brief='REG1FIX round 2: publish the QA-passed $0 second try, the waffle throw (HD_PUBLIC=0)', qa=QA,
                           tool='scripts/render/mock45/publish_r2f.py', previous='git history of this file',
                           new_files_suffix=SUF, repointed=M['rep'])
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
        print('published', r['old'], '->', r['new'], r['cfgs'])


if __name__ == '__main__':
    main()
