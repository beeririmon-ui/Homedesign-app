"""publish9.py: FB128 round 9, part A. Publish the round-8 re-QA publishable list (status/qa/fb128-nordic-wheels-qa.json
round8.publishable_now.MB0), HD_PUBLIC=0 only (rule 7), exactly:

MB0 bedding:     v-bedding-4 r8 ($HD_SCRATCH/fb128/MB0/v-bedding-4/r8/) at a new -r8 path; it replaces the -r6 files in
                 the bedding wheel's v-bedding-4 set (the -r6 files stay in the repo, their asset rows marked superseded).
MB0 pillowcases: a half wheel (room-wheel 8): d-pillowcases-r (the default: exactly the frame's -r7 row, as published) +
                 v-pillowcases-2r at a new -r8 path. Published only while d-cushions stays a default row with no 'none'
                 option (R8-1); d-cushions stays a default row, no wheel.

Checks before anything is written: the round8 verdicts (v-bedding-4/r8 and v-pillowcases-2r PASS); both named in
round8.publishable_now.MB0; RND2 0 in the round-8 gate copies (fb128r8/A for v-pillowcases-2r, fb128r8/B for v-bedding-4);
every scratch file is older than the round-8 QA commit a8070353 (the files QA saw); the default row of the pillowcases slot
is the -r7 d-pillowcases-r and its files are sha256-identical to scratch; there is no pillowcases wheel and no cushions wheel
yet; target paths do not exist. Files are copied byte for byte; no existing file is overwritten. The manifest is extended in
place (earlier versions in git).

Scratch twin (for repocheck4, which compares each published file with <step>/layer.png): the step dir of v-bedding-4 takes
the r8 files as new inodes (os.replace of a fresh copy, so the round-8 gate copies' hard links keep the old file; the old
file stays in v-bedding-4/qa7/).

usage: HD_SCRATCH=... python3.12 publish9.py [--dry]
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402
import wheel_fb128_publish as P1  # noqa: E402

REPO = W.REPO
DATE = '2026-12-20'
OUT = P1.OUT
SUF = '-r8'
FR = 'MB0'
STATUS = "QA-passed (status/qa/fb128-nordic-wheels-qa.json round8); HD_PUBLIC=0 only (rule 7)"
T_QA8 = 1797745739.0   # a8070353, the round-8 QA commit (2026-12-20 05:48:59 UTC)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CONDITION = ("the pillowcases wheel is published only while d-cushions stays a default row with no 'none' option: "
             "R8-1 (status/qa/fb128-nordic-wheels-qa.json round8) is about d-pillowcases-r with the cushion off; the R8-1 "
             "fix of d-pillowcases-r awaits re-QA (round 9 B) and is not in this manifest")


def main():
    dry = '--dry' in sys.argv
    scr = os.path.join(W.SCR, 'fb128', FR)
    c = W.load_cfg(os.path.join(scr, 'cfg.json'))
    qa = json.load(open(os.path.join(REPO, 'status/qa/fb128-nordic-wheels-qa.json')))['round8']
    allowed = ' '.join(qa['publishable_now'][FR])
    ga = json.load(open(os.path.join(W.SCR, 'fb128r8', 'A', FR, 'gates.json')))['steps']
    gb = json.load(open(os.path.join(W.SCR, 'fb128r8', 'B', FR, 'gates.json')))['steps']
    jobs = [  # (slot, step, QA key, scratch dir of the files QA passed, gates row)
        ('bedding', 'v-bedding-4', 'v-bedding-4/r8', os.path.join(W.sdir(c, 'v-bedding-4'), 'r8'), gb['v-bedding-4']),
        ('pillowcases', 'v-pillowcases-2r', 'v-pillowcases-2r', W.sdir(c, 'v-pillowcases-2r'), ga['v-pillowcases-2r'])]
    for slot, s, key, src, g in jobs:
        v = qa['layers'][FR].get(key) or {}
        if not str(v.get('verdict', '')).startswith('PASS'):
            raise SystemExit(f'{key}: round8 verdict is not PASS')
        if s not in allowed:
            raise SystemExit(f'{s}: not in round8.publishable_now')
        if g.get('rnd2_changed_outside') != 0:
            raise SystemExit(f'{s}: RND2 not 0 in the round-8 gates')
        st = c['steps'][s]
        if st['slot'] != slot or st['kind'] != 'option':
            raise SystemExit(f'{s}: slot / kind mismatch')
        for fn in ('layer.png', 'shadow.png'):
            if os.path.getmtime(os.path.join(src, fn)) > T_QA8:
                raise SystemExit(f'{s}/{fn}: changed after the file QA saw')
        if os.path.exists(os.path.join(src, 'light.png')):
            raise SystemExit(f'{s}: has a light row (not expected)')
    man_p = os.path.join(REPO, OUT, f'manifest-wheels-fb128-{FR}.json')
    man = copy.deepcopy(json.load(open(man_p)))
    rows = {r['slot']: r for r in man['layers']}
    if 'pillowcases' in man['wheels'] or 'cushions' in man['wheels']:
        raise SystemExit('pillowcases / cushions wheel already in the manifest')
    prow = rows['pillowcases']
    if prow['step'] != 'd-pillowcases-r' or not prow['layer'].endswith('-r7.png'):
        raise SystemExit('pillowcases default row is not the -r7 d-pillowcases-r')
    O = os.path.join(REPO, OUT)
    for rel, fn in ((prow['layer'], 'layer.png'), (prow['shadow'], 'shadow.png')):
        if sha(os.path.join(O, rel)) != sha(os.path.join(W.sdir(c, 'd-pillowcases-r'), fn)):
            raise SystemExit(f'{rel}: not identical to the scratch default')
    rel_in = lambda p: os.path.relpath(os.path.join(REPO, p), O)
    new_files, entries = {}, []
    for slot, s, key, src, g in jobs:
        prod = c['steps'][s]['product']
        out = {}
        for kind, fn in (('layers', 'layer.png'), ('shadows', 'shadow.png')):
            rel = f'{OUT}/{kind}/{FR}/{slot}/{prod}{SUF}.png'
            dst = os.path.join(REPO, rel)
            if os.path.exists(dst):
                raise SystemExit(f'{rel} exists: new files only')
            out[kind] = rel
            if not dry:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(src, fn), dst)
        new_files[s] = out
    if dry:
        print(json.dumps(new_files, indent=1))
        return
    # the v-bedding-4 scratch twin: the r8 files become the step's files (new inodes)
    vb = W.sdir(c, 'v-bedding-4')
    for fn in ('layer.png', 'shadow.png'):
        if sha(os.path.join(vb, fn)) != sha(os.path.join(vb, 'qa7', fn)):
            raise SystemExit(f'v-bedding-4/{fn}: the step file is not the -r6 file kept in qa7/')
        tmp = os.path.join(vb, fn + '.r8tmp')
        shutil.copy2(os.path.join(vb, 'r8', fn), tmp)
        os.replace(tmp, os.path.join(vb, fn))
    # bedding: the v-bedding-4 set points at the -r8 files
    bset = man['wheels']['bedding']['sets'][c['steps']['v-bedding-4']['product']]
    old_b = dict(layer=bset['layer'], shadow=bset['shadow'])
    bset.update(layer=rel_in(new_files['v-bedding-4']['layers']), shadow=rel_in(new_files['v-bedding-4']['shadows']),
                source=bset['source'].rstrip(')') + ', fb128_r8/post8.py r72)',
                pasted={k: (gb['v-bedding-4'].get('pasted') or {}).get(k) for k in
                        ('score', 'fails', 'edge_rows_x1', 'shadow_rows_x1', 'sharp_ratio', 'grain_ratio')},
                qa=dict(verdict=qa['layers'][FR]['v-bedding-4/r8']['verdict'],
                        note='status/qa/fb128-nordic-wheels-qa.json round8.layers.MB0.v-bedding-4/r8'),
                replaces=old_b)
    man['bedding']['wheel'] = man['wheels']['bedding']
    # pillowcases: the half wheel
    pd = c['steps']['d-pillowcases-r']['product']
    po = c['steps']['v-pillowcases-2r']['product']
    g2 = ga['v-pillowcases-2r']
    rec2 = json.load(open(os.path.join(W.sdir(c, 'v-pillowcases-2r'), 'rec.json')))
    reg = rec2.get('register') or rec2.get('registration') or {}
    q2 = qa['layers'][FR]['v-pillowcases-2r']
    wheel = dict(slot='pillowcases', z=prow['z'], shadow_z=prow['shadow_z'], default=pd, order=[pd, po], sets={
        pd: dict(step='d-pillowcases-r', slot='pillowcases', product=pd, card=prow['card'], layer=prow['layer'],
                 shadow=prow['shadow'], studio='assets/renders/wheel-studio/warm-modern/master/pillowcases/'
                 'pillowcases-cj-pure-linen-envelope-pair-48x74.png', prompt_record=prow.get('prompts') or
                 'assets/prompts/fb128-nordic-wheels-2026-12-19/MB0-d-pillowcases-r.json',
                 source="the frame's default row of this manifest (unchanged)", alpha_px=None, rnd2=dict(changed_outside=0),
                 pasted=prow.get('pasted'), qa=dict(verdict='PASS', note=prow.get('qa')), light=None, default=True),
        po: dict(step='v-pillowcases-2r', slot='pillowcases', product=po, card=P1.card_file(po),
                 layer=rel_in(new_files['v-pillowcases-2r']['layers']), shadow=rel_in(new_files['v-pillowcases-2r']['shadows']),
                 studio='assets/renders/fb122-post-fade-2026-12-19/R-nordic-master-studio-still-pillowcases-2.webp',
                 prompt_record='assets/prompts/fb128-nordic-wheels-2026-12-19/MB0-v-pillowcases-2r.json',
                 source='nano-banana-2 2K crop edit (ref: our still pillowcases-2), registered, cut (fb128_r7/pillow7.py) and '
                        'finished in code, x-only stretch to the card (fb128_r8/edit8.py stretch; QA round8: accepted for '
                        'this layer only)',
                 alpha_px=g2.get('alpha_px'), shadow_px=g2.get('shadow_px'), bbox_px=g2.get('bbox_px'),
                 rnd2=dict(changed_outside=0, combos_54='status/fb128-nordic-wheels.json round8 retake_C gates rnd2_54'),
                 registration={k: reg.get(k) for k in ('method', 'inliers', 'median_residual_px', 'unchanged_share') if k in reg},
                 pasted={k: (g2.get('pasted') or {}).get(k) for k in
                         ('score', 'fails', 'edge_rows_x1', 'shadow_rows_x1', 'sharp_ratio', 'grain_ratio')},
                 pixcheck={k: (g2.get('pixcheck') or {}).get(k) for k in ('x1', 'x3')},
                 qa=dict(verdict=q2['verdict'], note='status/qa/fb128-nordic-wheels-qa.json round8.layers.MB0.v-pillowcases-2r'),
                 light=None, default=False)})
    man['wheels']['pillowcases'] = wheel
    man['pillowcases'] = dict(wheel=wheel)
    man['wheels_fb128_r9'] = dict(
        date=DATE, brief='status/fb128-nordic-wheels.json round9', qa='status/qa/fb128-nordic-wheels-qa.json round8.publishable_now',
        status=STATUS, previous='git history of this file', tool='scripts/render/fb128_r9/publish9.py',
        repocheck='scripts/render/fb128_r4/repocheck4.py', new_files_suffix=SUF,
        added={'pillowcases': ['d-pillowcases-r (default, the -r7 row)', 'v-pillowcases-2r']},
        replaced={'bedding': {'v-bedding-4': dict(old=old_b, new=dict(layer=bset['layer'], shadow=bset['shadow']))}},
        kept_out=['d-pillowcases-r r8 / r9 (R8-1 fix, awaits re-QA)', 'a cushions wheel or a cushions none option (R8-1)',
                  'round 9 B code fixes (MB0 d-vase, d-right, d-magazine, d-candles; MB1 d-right): await re-QA'],
        condition=CONDITION,
        notes=['pillowcases: a half wheel (2 options); the third waits for the manager\'s decision on rule g.3 (QA round8 '
               'fix_list: "decide whether the 2-option pillowcases wheel is enough")',
               'cushions stays a default row only (no wheel, no none option)', CONDITION])
    json.dump(man, open(man_p, 'w'), indent=1, ensure_ascii=False)
    AMp = os.path.join(REPO, 'assets/manifest.json')
    AM = json.load(open(AMp))
    have = {a.get('id'): n for n, a in enumerate(AM['assets'])}
    for s, out in new_files.items():
        slot = c['steps'][s]['slot']
        prod = c['steps'][s]['product']
        for kind, rel in out.items():
            p = os.path.join(REPO, rel)
            tag = '' if kind == 'layers' else '-shadow'
            desc = 'layer RGBA (straight alpha)' if kind == 'layers' else 'shadow (L, multiply)'
            e = dict(id=f'fb128-nordic-{c["room"]}-{FR}-{slot}-{prod}{tag}{SUF}', path=rel,
                     kind=f'{slot} wheel option {desc}, FB128', room=c['room'], style='nordic', slot=slot, created=DATE,
                     model='code' if kind != 'layers' else 'nano-banana-2 2K i2i + code cut', tokens=0, status=STATUS,
                     prompts=f'assets/prompts/fb128-nordic-wheels-2026-12-19/MB0-{s}.json', sha256=sha(p), bytes=os.path.getsize(p))
            if e['id'] in have:
                raise SystemExit(f'asset id {e["id"]} exists')
            AM['assets'].append(e)
    for kind, rel in old_b.items():                                     # the -r6 v-bedding-4 rows: superseded, kept
        path = f'{OUT}/{rel}'
        for a in AM['assets']:
            if a.get('path') == path:
                a['status'] = f'superseded by the -r8 file (round 9, {DATE}); kept for rollback; HD_PUBLIC=0 only (rule 7)'
                a['superseded_by'] = new_files['v-bedding-4']['layers' if kind == 'layer' else 'shadows']
    mid = f'fb128-nordic-{c["room"]}-{FR}-manifest-wheels'
    mrow = AM['assets'][have[mid]]
    mrow.update(updated=DATE, status=STATUS, sha256=sha(man_p), bytes=os.path.getsize(man_p))
    json.dump(AM, open(AMp, 'w'), indent=1, ensure_ascii=False)
    print('published', os.path.relpath(man_p, REPO), 'wheels', {k: v['order'] for k, v in man['wheels'].items()})


if __name__ == '__main__':
    main()
