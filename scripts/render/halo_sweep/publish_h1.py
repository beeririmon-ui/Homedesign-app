"""publish_h1.py: FB-R1 part A1. Publish the 36 QA-passed halo-sweep fixed copies (status/qa/halo-sweep-2026-12-20-qa.json,
verdict PASS for every layer), HD_PUBLIC=0 only (rule 7), at NEW paths (<file>-h1.png beside the published file; no file is
overwritten), and repoint every live reference in the 13 wheel manifests to it:
  layers[i].layer, wheels.<slot>.sets.<k>.layer and its copy <slot>.wheel.sets.<k>.layer.
History fields (superseded.by, replaced.*.new, round*.replaced_sets) are records, not live, and are left as they are.
The shadow files are not part of the fix (the halo fixes only lower alpha / decontaminate RGB of the layer) and are unchanged.

Checks before anything is written: every QA verdict is PASS; sha256(fixed copy) = QA sha256_fixed; sha256(published) = QA
sha256_published; the new alpha is a subset of the old alpha (no alpha raised; the atlas crops stay valid); the -h1 path and
the -h1 asset id do not exist.

Per repointed entry: layer -> the -h1 path, alpha_px (when the entry has it) = the new file's alpha > 0 count, and a
`halo_h1` record {previous_layer, qa, alpha_px_before/after, alpha_bbox_after}. Per manifest: a `halo_h1` block.
assets/manifest.json: the old layer row is marked superseded (kept for rollback); a new row per -h1 file (sha256, bytes);
each wheel manifest's own row gets the new sha256 / bytes.

Scratch twins (so the repochecks' QA-seen comparison holds):
  fb130 (repocheck130/132, repocheck_mc): <step>/h1/{layer.png = the fixed copy, shadow.png = the current twin's shadow};
        the entry's `scratch` becomes 'h1' (the earlier twin dir is untouched)
  fb128 (repocheck4 compares <step>/layer.png): <step>/pre-h1/ keeps the current step files, then <step>/layer.png takes the
        fixed copy as a new inode

usage: HD_SCRATCH=... python3 publish_h1.py [--dry]
"""
from __future__ import annotations

import copy
import glob
import hashlib
import json
import os
import re
import shutil
import sys

import cv2
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCR = os.environ['HD_SCRATCH']
DATE = '2026-12-20'
QA_P = 'status/qa/halo-sweep-2026-12-20-qa.json'
SUF = '-h1'
STATUS = f"QA-passed ({QA_P}, halo-sweep fix of the previous file); HD_PUBLIC=0 only (rule 7)"
SUP = "superseded 2026-12-20 by the -h1 file (FB-R1 halo sweep, " + QA_P + "); kept for rollback, not in the manifests"
RD = {'B2': 'bath/B2', 'B1': 'bath/B1', 'K-boy': 'boy/K-boy', 'K-girl': 'girl/K-girl', 'W0': 'work/W0', 'C0': 'corridor/C0'}
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def frame_of(mp):
    return re.sub(r'^manifest-wheels-fb1\d\d-(r\d+-)?', '', os.path.basename(mp))[:-5]


def twin_dir(mp, entry):
    """the scratch dir the repocheck compares this entry with; returns (dir, kind)"""
    fr = frame_of(mp)
    if '/fb128-' in mp:
        return os.path.join(SCR, 'fb128', fr, entry['step']), 'fb128'
    room = 'master-mc/' + fr if '/modern-country/' in mp else RD[fr]
    return os.path.join(SCR, 'fb130', room, entry['step']), 'fb130'


def live_entries(m):
    """(entry dict, where) for every live layer reference"""
    out = [(r, f'layers[{i}]') for i, r in enumerate(m['layers'])]
    for slot, w in m['wheels'].items():
        out += [(s, f'wheels.{slot}.sets.{k}') for k, s in w['sets'].items()]
        if isinstance(m.get(slot), dict) and isinstance(m[slot].get('wheel'), dict):
            out += [(s, f'{slot}.wheel.sets.{k}') for k, s in m[slot]['wheel']['sets'].items()]
    return out


def main():
    dry = '--dry' in sys.argv
    qa = json.load(open(os.path.join(REPO, QA_P)))
    L = qa['layers']
    if qa['counts']['pass'] != 36 or len(L) != 36:
        raise SystemExit('expected 36 QA-passed layers')
    plan = {}
    for old, v in L.items():
        if v['verdict'] != 'PASS':
            raise SystemExit(f'{old}: {v["verdict"]}')
        fx = v['fixed_copy'].replace('$HD_SCRATCH', SCR)
        if sha(fx) != v['sha256_fixed']:
            raise SystemExit(f'{old}: fixed copy sha256 differs from QA')
        if sha(os.path.join(REPO, old)) != v['sha256_published']:
            raise SystemExit(f'{old}: published sha256 differs from QA')
        a0 = cv2.imread(os.path.join(REPO, old), -1)[..., 3]
        a1 = cv2.imread(fx, -1)[..., 3]
        if (a1 > a0).any():
            raise SystemExit(f'{old}: alpha raised')
        new = old[:-4] + SUF + '.png'
        if os.path.exists(os.path.join(REPO, new)):
            raise SystemExit(f'{new} exists: new files only')
        ys, xs = np.nonzero(a1)
        plan[old] = dict(new=new, fixed=fx, alpha_before=int((a0 > 0).sum()), alpha_after=int((a1 > 0).sum()),
                         bbox_after=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())])
    mans = sorted(glob.glob(os.path.join(REPO, 'assets/renders/**/fb128-*/manifest-wheels-*.json'), recursive=True)
                  + glob.glob(os.path.join(REPO, 'assets/renders/**/fb130-*/manifest-wheels-*.json'), recursive=True))
    edits, twins, used = {}, {}, {k: [] for k in plan}
    for mp in mans:
        O = os.path.dirname(mp)
        m = json.load(open(mp))
        nm = copy.deepcopy(m)
        rep = []
        for e, where in live_entries(nm):
            old = os.path.relpath(os.path.normpath(os.path.join(O, e['layer'])), REPO)
            if old not in plan:
                continue
            p = plan[old]
            d, kind = twin_dir(mp, e)
            shp = os.path.join(O, e['shadow'])
            if kind == 'fb128':
                if sha(os.path.join(d, 'layer.png')) not in (L[old]['sha256_published'], L[old]['sha256_fixed']):
                    raise SystemExit(f'{mp} {where}: scratch step layer is not the published file')
                if sha(os.path.join(d, 'shadow.png')) != sha(shp):
                    raise SystemExit(f'{mp} {where}: scratch step shadow is not the published shadow')
            else:
                tw = os.path.join(d, e.get('scratch') or 'qa1')
                if e.get('scratch') != 'h1':
                    if sha(os.path.join(tw, 'layer.png')) != L[old]['sha256_published']:
                        raise SystemExit(f'{mp} {where}: scratch twin {tw} layer is not the published file')
                    if sha(os.path.join(tw, 'shadow.png')) != sha(shp):
                        raise SystemExit(f'{mp} {where}: scratch twin shadow is not the published shadow')
            twins[(d, kind)] = (p['fixed'], shp, old)
            prev = e['layer']
            e['layer'] = os.path.relpath(os.path.join(REPO, p['new']), O)
            if kind == 'fb130':
                e['scratch'] = 'h1'
            rec = dict(previous_layer=prev, qa=f'{QA_P} layers["{old}"]: PASS', alpha_px_before=p['alpha_before'],
                       alpha_px_after=p['alpha_after'], alpha_bbox_after=p['bbox_after'],
                       note='halo-sweep fix (scripts/render/halo_scan.py): alpha only lowered (islands / bbox frame lines / ramp) '
                            'or RGB decontaminated; shadow unchanged')
            if 'alpha_px' in e:
                rec['alpha_px_field_before'] = e['alpha_px']
                e['alpha_px'] = p['alpha_after']
            e['halo_h1'] = rec
            rep.append(dict(where=where, old=prev, new=e['layer']))
            used[old].append(os.path.relpath(mp, REPO))
        if rep:
            nm['halo_h1'] = dict(
                date=DATE, brief='manager FB-R1 part A1: publish the 36 QA-passed halo-sweep fixes (HD_PUBLIC=0)',
                qa=QA_P, status=STATUS, tool='scripts/render/halo_sweep/publish_h1.py', previous='git history of this file',
                sweep='status/halo-sweep-2026-12-20.json', new_files_suffix=SUF, repointed=rep,
                note='only the layer path changes (new -h1 file); shadows, z, atlas crops unchanged (the fix only removes alpha, '
                     'so every atlas crop still holds the layer)')
            edits[mp] = nm
    missing = [k for k, v in used.items() if not v]
    if missing:
        raise SystemExit(f'not referenced by any manifest: {missing}')
    print(f'{len(plan)} files, {len(edits)} manifests, {sum(len(v["halo_h1"]["repointed"]) for v in edits.values())} references')
    if dry:
        for k, v in used.items():
            print(' ', plan[k]['new'], '<-', sorted(set(os.path.basename(x) for x in v)))
        return
    for old, p in plan.items():
        dst = os.path.join(REPO, p['new'])
        shutil.copyfile(p['fixed'], dst)
        if sha(dst) != L[old]['sha256_fixed']:
            raise SystemExit(f'{dst}: copy sha256 differs')
    for (d, kind), (fx, shp, old) in twins.items():
        if kind == 'fb128':
            pre = os.path.join(d, 'pre-h1')
            if not os.path.exists(pre):
                os.makedirs(pre)
                for fn in ('layer.png', 'shadow.png'):
                    shutil.copy2(os.path.join(d, fn), os.path.join(pre, fn))
            tmp = os.path.join(d, 'layer.png.h1tmp')
            shutil.copyfile(fx, tmp)
            os.replace(tmp, os.path.join(d, 'layer.png'))
        else:
            h = os.path.join(d, 'h1')
            os.makedirs(h, exist_ok=True)
            shutil.copyfile(fx, os.path.join(h, 'layer.png'))
            shutil.copyfile(shp, os.path.join(h, 'shadow.png'))
    for mp, nm in edits.items():
        json.dump(nm, open(mp, 'w'), indent=1, ensure_ascii=False)
    AMp = os.path.join(REPO, 'assets/manifest.json')
    AM = json.load(open(AMp))
    ids = {a.get('id') for a in AM['assets']}
    byp = {}
    for a in AM['assets']:
        byp.setdefault(a.get('path'), []).append(a)
    for old, p in plan.items():
        rows = byp.get(old, [])
        if len(rows) != 1:
            raise SystemExit(f'{old}: {len(rows)} asset rows')
        r = rows[0]
        e = copy.deepcopy(r)
        e.update(id=r['id'] + SUF, path=p['new'], created=DATE, status=STATUS, tokens=0,
                 model='code (halo_scan.py fix) over: ' + str(r.get('model')),
                 previous=dict(id=r['id'], path=old, sha256=r.get('sha256')),
                 sha256=sha(os.path.join(REPO, p['new'])), bytes=os.path.getsize(os.path.join(REPO, p['new'])))
        e.pop('updated', None)
        if e['id'] in ids:
            raise SystemExit(f'asset id {e["id"]} exists')
        r['status'] = SUP + '; was: ' + str(r.get('status'))
        r['superseded_by'] = e['id']
        AM['assets'].append(e)
    for mp in edits:
        rel = os.path.relpath(mp, REPO)
        rows = byp.get(rel, [])
        if len(rows) != 1:
            raise SystemExit(f'{rel}: {len(rows)} asset rows')
        rows[0].update(updated=DATE, sha256=sha(mp), bytes=os.path.getsize(mp))
    json.dump(AM, open(AMp, 'w'), indent=1, ensure_ascii=False)
    print('published', len(plan), 'files; manifests', [os.path.relpath(x, REPO) for x in edits])


if __name__ == '__main__':
    main()
