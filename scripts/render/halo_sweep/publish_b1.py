"""publish_b1.py: FB-R1 final publish. Publish the 6 QA-passed part-B $0 fixes (status/qa/halo-sweep-2026-12-20-qa.json
round2: PASS for all 6 b1 files; records in status/halo-sweep-2026-12-20.json partB), HD_PUBLIC=0 only (rule 7), at NEW paths
(<old stem>-b1.png beside the published file; nothing is overwritten).

A. 5 replacements of published layers (and, where the fix changed it, the shadow):
   nordic MB0 d-throw / v-throw-5 (waffle r5 beige / light-grey: layer only; the b1 shadow is byte-identical to the published one),
   nordic K-boy d-toys (layer + shadow), nordic MB1 d-bedding / v-bedding-3 (layer + shadow).
   Every live reference (layers[i], wheels.<slot>.sets.<k>, <slot>.wheel.sets.<k>) is repointed in place in the current
   manifest of the frame; alpha_px / shadow_px / bbox_px / atlas are recomputed where the entry has them; an `fb_r1_b1` record
   per entry and per manifest. assets/manifest.json: the old rows are marked superseded, new -b1 rows are added, each wheel
   manifest's own row gets the new sha256 / bytes.
B. modern-country MB1 v-bedding-2 b1 as the bedding option: a NEW round manifest manifest-wheels-fb130-r4-MB1.json
   (= r3 + the bedding wheel d-bedding (the row, default) + v-bedding-2 b1), the round convention of publish_mc_r2/r3.py.

Scratch twins (so the repochecks' QA-seen comparison holds):
  fb128 (repocheck4 compares <step>/layer.png, shadow.png): <step>/pre-b1/ keeps the current step files, then the step files
        take the b1 files as new inodes;
  fb130 (repocheck132, repocheck_mc): the entry's `scratch` becomes 'b1' (<step>/b1/ holds layer.png + shadow.png).

usage: HD_SCRATCH=... python3 publish_b1.py [--dry]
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
DATE = '2026-12-20'
QA_P = 'status/qa/halo-sweep-2026-12-20-qa.json'
REC_P = 'status/halo-sweep-2026-12-20.json'
SUF = '-b1'
STATUS = f"QA-passed ({QA_P} round2, FB-R1 part-B $0 fix of the previous file); HD_PUBLIC=0 only (rule 7)"
SUP = f"superseded {DATE} by the -b1 file (FB-R1 part B, {QA_P} round2); kept for rollback, not in the manifests"
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
NO = 'assets/renders/master/nordic/fb128-2026-12-19'
KB = 'assets/renders/boy/nordic/fb130-2026-12-20'
MC = 'assets/renders/master/modern-country/fb130-2026-12-20'

# partB key, QA round2 item key, manifest, step, scratch step dir, kind
ITEMS = [
    ('nordic MB0 throw beige r5 (d-throw, DEFAULT)', '1 nordic MB0 waffle throw r5 beige (d-throw, DEFAULT)',
     f'{NO}/manifest-wheels-fb128-MB0.json', 'd-throw', 'fb128/MB0/d-throw', 'fb128'),
    ('nordic MB0 throw light-grey r5 (v-throw-5, option)', '1 nordic MB0 waffle throw r5 light-grey (v-throw-5, option)',
     f'{NO}/manifest-wheels-fb128-MB0.json', 'v-throw-5', 'fb128/MB0/v-throw-5', 'fb128'),
    ('K-boy toy-cars (d-toys, DEFAULT)', '2 K-boy toy-cars (d-toys, DEFAULT)',
     f'{KB}/manifest-wheels-fb130-K-boy.json', 'd-toys', 'fb130/boy/K-boy/d-toys', 'fb130'),
    ('nordic MB1 d-bedding (DEFAULT)', '3 nordic fb128 MB1 d-bedding (DEFAULT)',
     f'{NO}/manifest-wheels-fb128-MB1.json', 'd-bedding', 'fb128/MB1/d-bedding', 'fb128'),
    ('nordic MB1 v-bedding-3 gauze (option)', '3 nordic fb128 MB1 v-bedding-3 gauze (option)',
     f'{NO}/manifest-wheels-fb128-MB1.json', 'v-bedding-3', 'fb128/MB1/v-bedding-3', 'fb128'),
]
MC_KEY = 'modern-country MB1 v-bedding-2 (unpublished, r3 -> b1)'
MC_QA = '4 modern-country MB1 v-bedding-2 (unpublished, r3 -> b1)'


def live_entries(m):
    out = [(r, f'layers[{i}]') for i, r in enumerate(m['layers'])]
    for slot, w in m['wheels'].items():
        out += [(s, f'wheels.{slot}.sets.{k}') for k, s in w['sets'].items()]
        if isinstance(m.get(slot), dict) and isinstance(m[slot].get('wheel'), dict):
            out += [(s, f'{slot}.wheel.sets.{k}') for k, s in m[slot]['wheel']['sets'].items()]
    return out


def bbox(a):
    ys, xs = np.nonzero(a)
    return [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]


def main():
    dry = '--dry' in sys.argv
    q2 = json.load(open(os.path.join(REPO, QA_P)))['round2']
    pb = json.load(open(os.path.join(REPO, REC_P)))['partB']['fixes']
    copies, rows_new, sup, mans, twins, summary = [], [], [], {}, [], []
    AMp = os.path.join(REPO, 'assets/manifest.json')
    AM = json.load(open(AMp))
    byp = {}
    for a in AM['assets']:
        byp.setdefault(a.get('path'), []).append(a)
    ids = {a.get('id') for a in AM['assets']}

    def one_row(p):
        r = byp.get(p, [])
        if len(r) != 1:
            raise SystemExit(f'{p}: {len(r)} asset rows')
        return r[0]

    def new_row(old_rel, new_rel, model_note):
        r = one_row(old_rel)
        e = copy.deepcopy(r)
        e.update(id=r['id'] + SUF, path=new_rel, created=DATE, status=STATUS, tokens=0,
                 model=f'code ({model_note}) over: ' + str(r.get('model')),
                 previous=dict(id=r['id'], path=old_rel, sha256=r.get('sha256')))
        e.pop('updated', None)
        e.pop('superseded_by', None)
        if e['id'] in ids:
            raise SystemExit(f'asset id {e["id"]} exists')
        ids.add(e['id'])
        rows_new.append(e)
        sup.append((r, e['id']))

    # ---- A. the 5 replacements
    for pkey, qkey, mp, step, sd, kind in ITEMS:
        if q2['items'][qkey]['verdict'] != 'PASS':
            raise SystemExit(f'{qkey}: not PASS')
        rec = pb[pkey]['record']
        b1 = os.path.join(SCR, sd, 'b1')
        for fn, h in rec['sha256'].items():
            if sha(os.path.join(b1, fn)) != h:
                raise SystemExit(f'{sd}/b1/{fn}: sha256 differs from partB')
        qsha = q2['items'][qkey].get('sha256')
        if qsha and qsha != rec['sha256']['layer.png']:
            raise SystemExit(f'{qkey}: QA sha256 differs from partB')
        old_l = rec['before']
        snap = os.path.join(SCR, rec['snapshot'])
        if sha(os.path.join(REPO, old_l)) != sha(os.path.join(snap, 'layer.png')):
            raise SystemExit(f'{old_l}: published file is not the QA "before" snapshot')
        if mp not in mans:
            mans[mp] = dict(m=copy.deepcopy(json.load(open(os.path.join(REPO, mp)))), rep=[])
        M = mans[mp]
        O = os.path.dirname(os.path.join(REPO, mp))
        hits = [(e, w) for e, w in live_entries(M['m'])
                if os.path.relpath(os.path.normpath(os.path.join(O, e['layer'])), REPO) == old_l]
        if not hits:
            raise SystemExit(f'{old_l}: no live reference in {mp}')
        old_s = os.path.relpath(os.path.normpath(os.path.join(O, hits[0][0]['shadow'])), REPO)
        if any(os.path.relpath(os.path.normpath(os.path.join(O, e['shadow'])), REPO) != old_s for e, _ in hits):
            raise SystemExit(f'{old_l}: entries disagree on the shadow')
        if sha(os.path.join(REPO, old_s)) != sha(os.path.join(snap, 'shadow.png')):
            raise SystemExit(f'{old_s}: published shadow is not the QA "before" snapshot')
        new_l = old_l[:-4] + SUF + '.png'
        shadow_changed = sha(os.path.join(b1, 'shadow.png')) != sha(os.path.join(REPO, old_s))
        new_s = old_s[:-4] + SUF + '.png' if shadow_changed else old_s
        for p in {new_l, new_s} - {old_s}:
            if os.path.exists(os.path.join(REPO, p)):
                raise SystemExit(f'{p} exists: new files only')
        copies.append((os.path.join(b1, 'layer.png'), new_l))
        new_row(old_l, new_l, 'FB-R1 part B ' + rec['job'] + ', scripts/render/halo_sweep/fix_r1b.py')
        if shadow_changed:
            copies.append((os.path.join(b1, 'shadow.png'), new_s))
            new_row(old_s, new_s, 'FB-R1 part B ' + rec['job'] + ', scripts/render/halo_sweep/fix_r1b.py')
        L0 = cv2.imread(os.path.join(REPO, old_l), -1)
        S0 = cv2.imread(os.path.join(REPO, old_s), -1)
        L1 = cv2.imread(os.path.join(b1, 'layer.png'), -1)
        S1 = cv2.imread(os.path.join(b1, 'shadow.png'), -1)
        a0, a1 = L0[..., 3] > 0, L1[..., 3] > 0
        for e, where in hits:
            r = dict(previous_layer=e['layer'], qa=f'{QA_P} round2.items["{qkey}"]: PASS',
                     record=f'{REC_P} partB.fixes["{pkey}"]', job=rec['job'],
                     alpha_px_before=int(a0.sum()), alpha_px_after=int(a1.sum()), alpha_bbox_after=bbox(a1),
                     shadow='replaced (new -b1 file)' if shadow_changed else 'unchanged (b1 shadow byte-identical)')
            e['layer'] = os.path.relpath(os.path.join(REPO, new_l), O)
            if shadow_changed:
                r['previous_shadow'] = e['shadow']
                e['shadow'] = os.path.relpath(os.path.join(REPO, new_s), O)
            if 'alpha_px' in e:
                r['alpha_px_field_before'] = e['alpha_px']
                e['alpha_px'] = int(a1.sum())
            if 'shadow_px' in e:
                r['shadow_px_field_before'] = e['shadow_px']
                e['shadow_px'] = int((S1 < 255).sum())
            if 'bbox_px' in e:
                r['bbox_px_field_before'] = e['bbox_px']
                e['bbox_px'] = bbox(a1)
            if isinstance(e.get('atlas'), dict):
                na = P0.atlas_entry(L1, S1)
                if na['crop_px'] != e['atlas'].get('crop_px'):
                    r['atlas_crop_before'] = e['atlas'].get('crop_px')
                    e['atlas'] = na
            if kind == 'fb130':
                r['scratch_before'] = e.get('scratch')
                e['scratch'] = 'b1'
            e['fb_r1_b1'] = r
            M['rep'].append(dict(where=where, old=r['previous_layer'], new=e['layer'],
                                 shadow=e['shadow'] if shadow_changed else 'unchanged'))
        if kind == 'fb128':
            twins.append((os.path.join(SCR, sd), b1))
        summary.append((pkey, new_l, new_s if shadow_changed else None))

    # ---- B. modern-country MB1 r4 manifest with the bedding wheel
    if not q2['items'][MC_QA]['verdict'].startswith('PASS'):
        raise SystemExit('MC MB1 v-bedding-2: not PASS')
    rec = pb[MC_KEY]['record']
    b1 = os.path.join(SCR, 'fb130/master-mc/MB1/v-bedding-2/b1')
    for fn, h in rec['sha256'].items():
        if sha(os.path.join(b1, fn)) != h:
            raise SystemExit(f'MC v-bedding-2/b1/{fn}: sha256 differs from partB')
    base_p = os.path.join(REPO, MC, 'manifest-wheels-fb130-r3-MB1.json')
    man_p = os.path.join(REPO, MC, 'manifest-wheels-fb130-r4-MB1.json')
    if os.path.exists(man_p):
        raise SystemExit(f'{man_p} exists: new files only')
    man = copy.deepcopy(json.load(open(base_p)))
    if 'bedding' in man['wheels']:
        raise SystemExit('MC MB1 r3 has a bedding wheel already')
    O = os.path.join(REPO, MC)
    fw = json.load(open(os.path.join(REPO, 'status/fb130-wheels.json')))['modern_country_master']
    stp = fw['frames']['MB1']['steps']
    so = stp['v-bedding-2']
    op = so['product']
    olr = f'{MC}/layers/MB1/bedding/{op}{SUF}.png'
    osr = f'{MC}/shadows/MB1/bedding/{op}{SUF}.png'
    for p in (olr, osr):
        if os.path.exists(os.path.join(REPO, p)):
            raise SystemExit(f'{p} exists: new files only')
    copies += [(os.path.join(b1, 'layer.png'), olr), (os.path.join(b1, 'shadow.png'), osr)]
    row = next(r for r in man['layers'] if r['step'] == 'd-bedding')
    Ld = cv2.imread(os.path.join(O, row['layer']), -1)
    Sd = cv2.imread(os.path.join(O, row['shadow']), -1)
    Lo = cv2.imread(os.path.join(b1, 'layer.png'), -1)
    So = cv2.imread(os.path.join(b1, 'shadow.png'), -1)
    card = lambda pid: next((os.path.relpath(os.path.join(dp, f), REPO) for dp, _, fs in os.walk(os.path.join(REPO, 'data/products'))
                             for f in fs if f == pid + '.json'), None)
    qi = q2['items'][MC_QA]
    sets = {
        row['product']: dict(step='d-bedding', slot='bedding', product=row['product'], card=card(row['product']),
                             layer=row['layer'], shadow=row['shadow'], scratch=row.get('scratch'), default=True,
                             studio=(stp['d-bedding'].get('refs') or [None])[0], prompt_record=stp['d-bedding'].get('prompt_record'),
                             source="the frame's default row of this manifest (the -h1 file)",
                             alpha_px=int((Ld[..., 3] > 0).sum()), shadow_px=int((Sd < 255).sum()), bbox_px=bbox(Ld[..., 3] > 0),
                             rnd2=dict(changed_outside=0), atlas=row.get('atlas'), light=None),
        op: dict(step='v-bedding-2', slot='bedding', product=op, card=card(op), layer=os.path.relpath(os.path.join(REPO, olr), O),
                 shadow=os.path.relpath(os.path.join(REPO, osr), O), scratch='b1', default=False,
                 studio=(so.get('refs') or [None])[0], prompt_record=so.get('prompt_record'),
                 source='nano-banana-2 2K edit, registered, cut and finished in code; round-2/3 $0 code fixes (fix_mc2.py, fix_mc3.py) '
                        '+ FB-R1 part B mc_patch (scripts/render/halo_sweep/fix_r1b.py)',
                 alpha_px=int((Lo[..., 3] > 0).sum()), shadow_px=int((So < 255).sum()), bbox_px=bbox(Lo[..., 3] > 0),
                 rnd2=dict(changed_outside=0, note=f'{QA_P} round2.rnd2.mc_MB1_r3_with_vbed2: 15 combinations, 0'),
                 qa=dict(verdict='PASS', note=f'{QA_P} round2.items["{MC_QA}"]: ' + qi['ruling']),
                 atlas=P0.atlas_entry(Lo, So), light=None)}
    w = dict(slot='bedding', z=row['z'], shadow_z=row['shadow_z'], default=row['product'], order=list(sets), sets=sets,
             note='a half wheel (2 options, room-wheel 8), as MB0 r3: d-bedding + v-bedding-2. Under the pillowcases and throw rows '
                  '(bed group): combinations checked by repocheck_mc --r4')
    man['wheels']['bedding'] = w
    man['bedding'] = dict(wheel=w)
    man['id'] = man['id'].replace('-r3', '-r4') if man['id'].endswith('-r3') else man['id'] + '-r4'
    man['status'] = STATUS
    man['wheels_fb130_r4'] = dict(
        date=DATE, brief='manager FB-R1 final publish ($0): MC MB1 v-bedding-2 b1 as the bedding option', qa=f'{QA_P} round2',
        status=STATUS, previous=os.path.basename(base_p), tool='scripts/render/halo_sweep/publish_b1.py',
        repocheck='scripts/render/fb130_mc/repocheck_mc.py --r4', added=dict(wheels={'bedding': ['d-bedding (the -h1 row)', 'v-bedding-2 b1']}),
        kept_out=[k for k in man['wheels_fb130_r3'].get('kept_out', []) if k != 'v-bedding-2'],
        residues='faint soft patch residues at x3-x4 (backlog-low FB-R1-L3); a paid foot-corner retake (~$0.10) is master-designer\'s call')
    summary.append((MC_KEY, olr, osr))

    print(json.dumps(dict(copies=[r for _, r in copies], manifests={k: v['rep'] for k, v in mans.items()},
                          mc_r4=dict(path=os.path.relpath(man_p, REPO), wheels={k: v['order'] for k, v in man['wheels'].items()}),
                          twins=[t[0] for t in twins]), indent=1))
    if dry:
        return
    for src, rel in copies:
        dst = os.path.join(REPO, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        if sha(dst) != sha(src):
            raise SystemExit(f'{rel}: copy differs')
    for d, b1 in twins:
        pre = os.path.join(d, 'pre-b1')
        if not os.path.exists(pre):
            os.makedirs(pre)
            for fn in ('layer.png', 'shadow.png'):
                shutil.copy2(os.path.join(d, fn), os.path.join(pre, fn))
        for fn in ('layer.png', 'shadow.png'):
            tmp = os.path.join(d, fn + '.b1tmp')
            shutil.copyfile(os.path.join(b1, fn), tmp)
            os.replace(tmp, os.path.join(d, fn))
    for mp, M in mans.items():
        M['m']['fb_r1_b1'] = dict(
            date=DATE, brief='manager FB-R1 final publish: the QA-passed part-B $0 fixes (HD_PUBLIC=0)', qa=f'{QA_P} round2',
            status=STATUS, tool='scripts/render/halo_sweep/publish_b1.py', previous='git history of this file', record=f'{REC_P} partB',
            new_files_suffix=SUF, repointed=M['rep'])
        json.dump(M['m'], open(os.path.join(REPO, mp), 'w'), indent=1, ensure_ascii=False)
    json.dump(man, open(man_p, 'w'), indent=1, ensure_ascii=False)
    for e in rows_new:
        p = os.path.join(REPO, e['path'])
        e.update(sha256=sha(p), bytes=os.path.getsize(p))
    for r, by in sup:
        r['status'] = SUP + '; was: ' + str(r.get('status'))
        r['superseded_by'] = by
    AM['assets'] += rows_new
    pr = stp['v-bedding-2'].get('prompt_record')
    for rel, k, desc in ((olr, 'layers', 'layer RGBA (straight alpha)'), (osr, 'shadows', 'shadow (L, multiply)')):
        tag = '' if k == 'layers' else '-shadow'
        e = dict(id=f'fb130-modern-country-master-MB1-bedding-{op}{SUF}{tag}', path=rel,
                 kind=f'bedding wheel option {desc}, FB130 FB-R1 part B', room='master', style='modern-country', slot='bedding',
                 created=DATE, model='nano-banana-2 2K i2i + code cut + code fix (fix_r1b.py mc_patch)' if k == 'layers' else 'code',
                 tokens=0, status=STATUS, prompts=pr, sha256=sha(os.path.join(REPO, rel)), bytes=os.path.getsize(os.path.join(REPO, rel)))
        if e['id'] in ids:
            raise SystemExit(f'asset id {e["id"]} exists')
        AM['assets'].append(e)
    e = dict(id='fb130-modern-country-master-MB1-manifest-wheels-r4', path=os.path.relpath(man_p, REPO),
             kind='layers + wheels review manifest (FB130 round 4: the bedding wheel)', room='master', style='modern-country',
             created=DATE, model='code', tokens=0, status=STATUS, sha256=sha(man_p), bytes=os.path.getsize(man_p))
    if e['id'] in ids:
        raise SystemExit(f'asset id {e["id"]} exists')
    AM['assets'].append(e)
    for mp in mans:
        one_row(mp).update(updated=DATE, sha256=sha(os.path.join(REPO, mp)), bytes=os.path.getsize(os.path.join(REPO, mp)))
    json.dump(AM, open(AMp, 'w'), indent=1, ensure_ascii=False)
    for k, l, s in summary:
        print('published', k, '->', l, s or '(shadow unchanged)')


if __name__ == '__main__':
    main()
