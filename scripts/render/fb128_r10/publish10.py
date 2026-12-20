"""publish10.py: FB128 round 10, part A. Publish the round-9 re-QA publishable list (status/qa/fb128-nordic-wheels-qa.json
round9.publishable_now), HD_PUBLIC=0 only (rule 7), at new -r9 paths (no file is overwritten):

MB0 pillowcases:     d-pillowcases-r r9 becomes the default row and the wheel's default set (replaces the -r7 files;
                     v-pillowcases-2r -r8 unchanged). The round-9 condition (R8-1) is lifted from QA's side; d-cushions stays
                     a default row with no wheel and no 'none' option (the manager's / the frontend's decision).
MB0 nightstand-vase: d-vase r9 as a new default row (z 70; QA size exception h 0.93) + v-jar-r as its wheel option (round-4
                     PASS; the scratch file confirmed as the one QA saw, see V_JAR_CHECK).
MB0 candle-holders:  d-candles r9 as a new default row (z 90; QA SHARP exception 0.60); no wheel (v-candles-2 FAIL).
MB1 floor-lamp:      d-right r9 as a new default row (z 110) + its light row (light.png, unchanged since round 3/qa8).
z = 10 x the index of the slot in the FB128 cut order (the same rule the existing rows follow).

Checks before anything is written: round9 verdicts start with PASS; every r9 scratch file is sha256-identical to
status/fb128-nordic-wheels.json round9.code_fixes_B and older than the round-9 QA commit aca37a27; the step-level files are
the qa8 files (so the twin swap only moves r9 in); target paths and asset ids do not exist; the slots have no row yet
(except pillowcases, whose row must be the -r7 one). Scratch twin (repocheck4 compares with <step>/layer.png): the step dir
takes the r9 files as new inodes (the qa8 copies stay in <step>/qa8/; gate copies keep their hard links).

usage: HD_SCRATCH=... python3.12 publish10.py [--dry]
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
PDIR = P1.PDIR
SUF = '-r9'
T_QA9 = 1797754812.0   # aca37a27, the round-9 QA commit (2026-12-20 08:20:12 UTC)
T_QA4 = 1797730372.0   # 82e22568, the round-4 QA commit (2026-12-20 01:32:52 UTC)
STATUS = "QA-passed (status/qa/fb128-nordic-wheels-qa.json round9); HD_PUBLIC=0 only (rule 7)"
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
BLEND = 'layer: straight alpha over; shadow: multiply, under the layer'
EXC = {
    'd-vase': ("QA exception (round9.layers.MB0.d-vase/r9): size h 0.93 of the 33 cm card (174 px against 187.3 expected; "
               "w 0.98, H/W -4.5%). Granted for this layer only; not a general licence"),
    'd-candles': ("QA exception (round9.layers.MB0.d-candles/r9): pasted SHARP 0.60 against the 0.85-1.15 band, ruled by eye "
                  "(the clean 1-px edge against a wall of nearly the same tone). Granted for this layer only"),
}
V_JAR_CHECK = ("v-jar-r: the scratch layer.png (mtime 00:59:56 UTC) and shadow.png (00:35:33) predate the round-4 B commit "
               "7b94ac2a (01:18:48) and the round-4 QA commit 82e22568 (01:32:52), and are unchanged since (hard-linked into "
               "the fb128r8/A, fb128r8/B and fb128r9 gate copies); every opaque pixel of the layer equals QA's round-4 composite "
               "scratchpad/qa4/mb0_jar.png except 285 px, all under layers above it (trinket, candles, lamp, basket)")
JOBS = [  # frame, slot, step, QA key, handoff key, z, prompt record
    ('MB0', 'pillowcases', 'd-pillowcases-r', 'd-pillowcases-r/r9', 'MB0 d-pillowcases-r (R8-1)', 30, 'MB0-d-pillowcases-r.json'),
    ('MB0', 'nightstand-vase', 'd-vase', 'd-vase/r9', 'MB0 d-vase', 70, 'MB0-d-bedwall.json'),
    ('MB0', 'candle-holders', 'd-candles', 'd-candles/r9', 'MB0 d-candles', 90, 'MB0-d-bedwall.json'),
    ('MB1', 'floor-lamp', 'd-right', 'd-right/r9', 'MB1 d-right', 110, 'MB1-d-right.json'),
]


def z_rule(c, slot):
    slots = []
    for k in W.order(c):
        s = c['steps'][k]['slot']
        if s not in slots:
            slots.append(s)
    return 10 * (slots.index(slot) + 1)


def main():
    dry = '--dry' in sys.argv
    qa = json.load(open(os.path.join(REPO, 'status/qa/fb128-nordic-wheels-qa.json')))['round9']
    hb = json.load(open(os.path.join(REPO, 'status/fb128-nordic-wheels.json')))['round9']['code_fixes_B']['layers']
    cfg = {fr: W.load_cfg(os.path.join(W.SCR, 'fb128', fr, 'cfg.json')) for fr in ('MB0', 'MB1')}
    mans = {fr: json.load(open(os.path.join(REPO, OUT, f'manifest-wheels-fb128-{fr}.json'))) for fr in ('MB0', 'MB1')}
    new_man = {fr: copy.deepcopy(m) for fr, m in mans.items()}
    O = os.path.join(REPO, OUT)
    plan = []
    for fr, slot, s, qk, hk, z, pr in JOBS:
        c = cfg[fr]
        v = qa['layers'][fr].get(qk) or {}
        if not str(v.get('verdict', '')).startswith('PASS'):
            raise SystemExit(f'{fr} {qk}: round9 verdict is not PASS')
        if c['steps'][s]['slot'] != slot or c['steps'][s]['kind'] != 'default':
            raise SystemExit(f'{fr} {s}: slot / kind mismatch')
        if z_rule(c, slot) != z:
            raise SystemExit(f'{fr} {slot}: z {z} != the cut-order rule {z_rule(c, slot)}')
        d = W.sdir(c, s)
        for fn in ('layer.png', 'shadow.png'):
            p = os.path.join(d, 'r9', fn)
            if sha(p) != hb[hk]['sha256'][fn]:
                raise SystemExit(f'{fr} {s}/r9/{fn}: sha256 is not the round-9 handoff value')
            if os.path.getmtime(p) > T_QA9:
                raise SystemExit(f'{fr} {s}/r9/{fn}: changed after the round-9 QA commit')
            if sha(os.path.join(d, fn)) != sha(os.path.join(d, 'qa8', fn)):
                raise SystemExit(f'{fr} {s}/{fn}: the step file is not the qa8 file')
        rows = {r['slot']: r for r in new_man[fr]['layers']}
        if slot == 'pillowcases':
            if not rows[slot]['layer'].endswith('-r7.png'):
                raise SystemExit('MB0 pillowcases row is not the -r7 row')
        elif slot in rows:
            raise SystemExit(f'{fr} {slot}: already has a row')
        plan.append((fr, slot, s, qk, z, pr, c['steps'][s]['product'], d))
    # v-jar-r (round 4 PASS)
    c0 = cfg['MB0']
    vj = W.sdir(c0, 'v-jar-r')
    q4 = json.load(open(os.path.join(REPO, 'status/qa/fb128-nordic-wheels-qa.json')))['round4']['layers']['MB0']['v-jar-r']
    if q4['verdict'] != 'PASS':
        raise SystemExit('v-jar-r: round4 verdict is not PASS')
    for fn in ('layer.png', 'shadow.png'):
        if os.path.getmtime(os.path.join(vj, fn)) > T_QA4:
            raise SystemExit(f'v-jar-r/{fn}: changed after the round-4 QA commit')
    if 'nightstand-vase' in new_man['MB0']['wheels']:
        raise SystemExit('MB0 nightstand-vase wheel exists')

    new_files = {}
    def put(fr, slot, prod, src_dir, key):
        out = {}
        for kind, fn in (('layers', 'layer.png'), ('shadows', 'shadow.png'), ('light', 'light.png')):
            sp = os.path.join(src_dir, fn)
            if kind == 'light' and not os.path.exists(sp):
                continue
            rel = f'{OUT}/{kind}/{fr}/{slot}/{prod}{SUF}.png'
            if os.path.exists(os.path.join(REPO, rel)):
                raise SystemExit(f'{rel} exists: new files only')
            out[kind] = rel
            if not dry:
                os.makedirs(os.path.dirname(os.path.join(REPO, rel)), exist_ok=True)
                shutil.copyfile(sp, os.path.join(REPO, rel))
        new_files[key] = out
        return out
    for fr, slot, s, qk, z, pr, prod, d in plan:
        out = put(fr, slot, prod, os.path.join(d, 'r9'), (fr, s))
        if slot != 'floor-lamp' and 'light' in out:
            raise SystemExit(f'{fr} {s}: unexpected light row')
    put('MB0', 'nightstand-vase', c0['steps']['v-jar-r']['product'], vj, ('MB0', 'v-jar-r'))
    if ('MB1', 'd-right') in new_files and sha(os.path.join(W.sdir(cfg['MB1'], 'd-right'), 'r9', 'light.png')) != \
            sha(os.path.join(W.sdir(cfg['MB1'], 'd-right'), 'qa8', 'light.png')):
        raise SystemExit('MB1 d-right light.png is not the unchanged qa8 light')
    if dry:
        print(json.dumps({f'{k[0]} {k[1]}': v for k, v in new_files.items()}, indent=1))
        return
    # scratch twin: r9 files become the step files (new inodes)
    for fr, slot, s, qk, z, pr, prod, d in plan:
        for fn in ('layer.png', 'shadow.png'):
            tmp = os.path.join(d, fn + '.r10tmp')
            shutil.copy2(os.path.join(d, 'r9', fn), tmp)
            os.replace(tmp, os.path.join(d, fn))
    rel_in = lambda p: os.path.relpath(os.path.join(REPO, p), O)
    replaced, added = {}, {'MB0': {}, 'MB1': {}}
    for fr, slot, s, qk, z, pr, prod, d in plan:
        m = new_man[fr]
        nf = new_files[(fr, s)]
        v = qa['layers'][fr][qk]
        g = hb[{'d-pillowcases-r': 'MB0 d-pillowcases-r (R8-1)'}.get(s, f'{fr} {s}')]
        pasted = dict(note=g.get('gates'), source='status/fb128-nordic-wheels.json round9.code_fixes_B (pt9.py)')
        row = dict(slot=slot, product=prod, step=s, z=z, shadow_z=z - 1, layer=rel_in(nf['layers']),
                   shadow=rel_in(nf['shadows']), blend=BLEND, card=P1.card_file(prod), rnd2=dict(changed_outside=0),
                   pasted=pasted, qa=f'status/qa/fb128-nordic-wheels-qa.json round9.layers.{fr}.{qk}: {v["verdict"]}',
                   source=f'scratch {s}/r9 (scripts/render/fb128_r9/post9.py + settle9.py), sha256 = round9.code_fixes_B',
                   prompt_record=f'{PDIR}/{pr}')
        if s in EXC:
            row['qa_exception'] = EXC[s]
        if slot == 'pillowcases':
            old = next(r for r in m['layers'] if r['slot'] == slot)
            replaced[f'{fr} {slot}'] = dict(old=dict(layer=old['layer'], shadow=old['shadow']),
                                           new=dict(layer=row['layer'], shadow=row['shadow']))
            m['layers'] = [row if r['slot'] == slot else r for r in m['layers']]
            dset = m['wheels']['pillowcases']['sets'][prod]
            dset.update(layer=row['layer'], shadow=row['shadow'], pasted=pasted, source="the frame's default row of this manifest "
                        "(d-pillowcases-r r9, R8-1 fix)", qa=dict(verdict=v['verdict'], note=row['qa']),
                        replaces=dict(old=replaced[f'{fr} {slot}']['old']))
            m['pillowcases']['wheel'] = m['wheels']['pillowcases']
        else:
            m['layers'].append(row)
            m['layers'].sort(key=lambda r: r['z'])
        added[fr][slot] = s
        if 'light' in nf:
            m.setdefault('light', []).append(dict(
                product=prod, slot=slot, step=s, file=rel_in(nf['light']), z=910, blend='screen',
                px=int((W.imread(os.path.join(REPO, nf['light'])).max(2) > 0).sum()),
                note='screen x (1 - every alpha of the stack), over the whole composite; the shade glow is in the layer. '
                     'Kept only with its default (no other floor-lamp option is published); light.png unchanged since qa8'))
    # MB0 nightstand-vase wheel: d-vase (the row) + v-jar-r
    m0 = new_man['MB0']
    vrow = next(r for r in m0['layers'] if r['slot'] == 'nightstand-vase')
    jp = c0['steps']['v-jar-r']['product']
    jf = new_files[('MB0', 'v-jar-r')]
    g4 = json.load(open(os.path.join(REPO, 'status/fb128-nordic-wheels.json')))['round4']['fixes']['gates']['MB0']['v-jar-r']
    wheel = dict(slot='nightstand-vase', z=vrow['z'], shadow_z=vrow['shadow_z'], default=vrow['product'],
                 order=[vrow['product'], jp], sets={
        vrow['product']: dict(step='d-vase', slot='nightstand-vase', product=vrow['product'], card=vrow['card'],
                              layer=vrow['layer'], shadow=vrow['shadow'], studio=None, prompt_record=vrow['prompt_record'],
                              source="the frame's default row of this manifest (unchanged)", rnd2=dict(changed_outside=0),
                              pasted=vrow['pasted'], qa=dict(verdict=qa['layers']['MB0']['d-vase/r9']['verdict'], note=vrow['qa']),
                              qa_exception=EXC['d-vase'], light=None, default=True),
        jp: dict(step='v-jar-r', slot='nightstand-vase', product=jp, card=P1.card_file(jp), layer=rel_in(jf['layers']),
                 shadow=rel_in(jf['shadows']), studio=(c0['steps']['v-jar-r'].get('refs') or [None])[0],
                 prompt_record=f'{PDIR}/MB0-v-jar-r.json',
                 source='nano-banana-2 2K crop edit (retake, ref: our style-4 still), registered, cut and finished in code; '
                        'outline re-cut to our still (status/fb128-nordic-wheels.json round4.fixes)',
                 rnd2=dict(changed_outside=0, note='round4 gates; with the r9 vase: QA round9 publishable_now and repocheck4 here'),
                 pasted=g4, qa=dict(verdict='PASS', note='status/qa/fb128-nordic-wheels-qa.json round4.layers.MB0.v-jar-r '
                                    '(true black = the G3 exception, BLACK -15.0)'),
                 scratch_check=V_JAR_CHECK, light=None, default=False)})
    m0['wheels']['nightstand-vase'] = wheel
    m0['nightstand-vase'] = dict(wheel=wheel)
    added['MB0']['nightstand-vase'] = 'd-vase (default row) + v-jar-r (wheel)'
    blk = lambda fr, notes: dict(
        date=DATE, brief='status/fb128-nordic-wheels.json round10', qa='status/qa/fb128-nordic-wheels-qa.json round9.publishable_now',
        status=STATUS, previous='git history of this file', tool='scripts/render/fb128_r10/publish10.py',
        repocheck='scripts/render/fb128_r4/repocheck4.py', new_files_suffix=SUF, added=added[fr],
        replaced={k: v for k, v in replaced.items() if k.startswith(fr)}, qa_exceptions=[EXC[s] for f, _, s, *_ in JOBS
                                                                                          if f == fr and s in EXC],
        kept_out=['MB0 d-right (R9-1) and d-magazine (R9-2): round 10 B code fixes await re-QA; they go together (the lamp\'s '
                  'lower middle leg lives in d-magazine)', 'trinket-dish (ruling 6 recolour awaits re-QA)'] if fr == 'MB0'
        else ['trinket-dish (ruling 6 recolour awaits re-QA)'], notes=notes)
    m0['wheels_fb128_r10'] = blk('MB0', [
        'pillowcases: the default is d-pillowcases-r r9 (R8-1 closed); the round-9 condition (no cushions none while R8-1 is '
        'open) is lifted from QA\'s side (round9.cushions_none). d-cushions stays a default row: a none option is the '
        'manager\'s and the frontend\'s decision', 'pillowcases: still a half wheel (2 options); the third waits for rule g.3',
        'nightstand-vase: a half wheel (2 options: d-vase, v-jar-r); ' + V_JAR_CHECK, EXC['d-vase'], EXC['d-candles']])
    new_man['MB1']['wheels_fb128_r10'] = blk('MB1', ['floor-lamp: a default row with its light row (no wheel)'])
    for fr, m in new_man.items():
        json.dump(m, open(os.path.join(O, f'manifest-wheels-fb128-{fr}.json'), 'w'), indent=1, ensure_ascii=False)
    # assets/manifest.json
    AMp = os.path.join(REPO, 'assets/manifest.json')
    AM = json.load(open(AMp))
    have = {a.get('id'): n for n, a in enumerate(AM['assets'])}
    for (fr, s), out in new_files.items():
        c = cfg[fr]
        slot, prod = c['steps'][s]['slot'], c['steps'][s]['product']
        for kind, rel in out.items():
            p = os.path.join(REPO, rel)
            tag = {'layers': '', 'shadows': '-shadow', 'light': '-light'}[kind]
            desc = {'layers': 'layer RGBA (straight alpha)', 'shadows': 'shadow (L, multiply)', 'light': 'light (RGB, screen)'}[kind]
            role = 'wheel option' if c['steps'][s]['kind'] == 'option' else 'default'
            e = dict(id=f'fb128-nordic-master-{fr}-{slot}-{prod}{tag}{SUF}', path=rel, kind=f'{slot} {role} {desc}, FB128',
                     room='master', style='nordic', slot=slot, created=DATE,
                     model='nano-banana-2 2K i2i + code cut' if kind == 'layers' else 'code', tokens=0,
                     status=STATUS if s != 'v-jar-r' else "QA-passed (status/qa/fb128-nordic-wheels-qa.json round4); "
                                                          "HD_PUBLIC=0 only (rule 7)",
                     prompts=f'{PDIR}/' + {'d-vase': 'MB0-d-bedwall.json', 'd-candles': 'MB0-d-bedwall.json'}.get(s, f'{fr}-{s}.json'),
                     sha256=sha(p), bytes=os.path.getsize(p))
            if s in EXC:
                e['note'] = EXC[s]
            if e['id'] in have:
                raise SystemExit(f'asset id {e["id"]} exists')
            AM['assets'].append(e)
    for k, r in replaced.items():
        fr = k.split()[0]
        for kind in ('layer', 'shadow'):
            path = f'{OUT}/{r["old"][kind]}'
            hit = [a for a in AM['assets'] if a.get('path') == path]
            if len(hit) != 1:
                raise SystemExit(f'{path}: {len(hit)} asset rows')
            hit[0]['status'] = (f'superseded by the -r9 file (round 10, {DATE}); kept for rollback; HD_PUBLIC=0 only (rule 7)')
            hit[0]['superseded_by'] = f'{OUT}/{r["new"][kind]}'
    for fr in ('MB0', 'MB1'):
        mp = os.path.join(O, f'manifest-wheels-fb128-{fr}.json')
        AM['assets'][have[f'fb128-nordic-master-{fr}-manifest-wheels']].update(
            updated=DATE, status=STATUS, sha256=sha(mp), bytes=os.path.getsize(mp))
    json.dump(AM, open(AMp, 'w'), indent=1, ensure_ascii=False)
    print(json.dumps({f'{k[0]} {k[1]}': v for k, v in new_files.items()}, indent=1))
    print('wheels', {fr: {k: v['order'] for k, v in m['wheels'].items()} for fr, m in new_man.items()})


if __name__ == '__main__':
    main()
