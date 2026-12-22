"""publish11.py: FB128 round 11, part A. Publish the round-10 re-QA publishable list (status/qa/fb128-nordic-wheels-qa.json
round10.publishable_now), HD_PUBLIC=0 only (rule 7), at new -r10 paths (no file is overwritten):

MB0 floor-lamp + magazine-holder: d-right r10 (z 100, + its light row, light.png = qa9 = qa8) and d-magazine r10 (z 110) as
                     default rows, together (the lamp's lower middle leg lives in d-magazine). No -r9 rows of these slots exist,
                     so nothing is superseded (checked).
MB0 trinket-dish:    the whole wheel: d-trinket-r r10 (default row, z 80; Sand SKU per ruling 6) + v-trinket-3r (round-7 PASS).
MB1 trinket-dish:    the whole wheel: d-trinket-r r10 (default row, z 90; Sand) + v-smalls-r (round-7 PASS).
z = 10 x the index of the slot in the FB128 cut order (the rule the existing rows follow).

Checks before anything is written: round10 verdicts start with PASS (round7 for the options); every r10 scratch file is
sha256-identical to status/fb128-nordic-wheels.json round10.code_fixes_B and older than the round-10 QA commit cfe3a7ec; the
step files are the qa8 (d-right, d-magazine) or qa9 (trinkets) files, so the twin swap only moves r10 in; the MB0 d-right
light is unchanged (r10 = qa9 = step); option files older than the round-7 QA commit 2260628d; target paths and asset ids
do not exist; the slots have no row and no wheel yet. Scratch twin (repocheck4 compares with <step>/layer.png): the step dir
takes the r10 files as new inodes (the earlier files stay in <step>/qa8/ and <step>/qa9/).
The wheel thumbnail of d-trinket-r stays on the current still (R-nordic-master-studio-still-trinket-dish-2.webp): -v2 failed
(R10-1) and -v3 waits for re-QA.

usage: HD_SCRATCH=... python3 publish11.py [--dry]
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
SUF = '-r10'
T_QA10 = 1797760603.0  # cfe3a7ec, the round-10 QA commit (2026-12-20 09:56:43 UTC)
T_QA7 = 1797740585.0   # 2260628d, the round-7 QA commit (2026-12-20 04:23:05 UTC)
STATUS = "QA-passed (status/qa/fb128-nordic-wheels-qa.json round10); HD_PUBLIC=0 only (rule 7)"
STATUS7 = "QA-passed (status/qa/fb128-nordic-wheels-qa.json round7); HD_PUBLIC=0 only (rule 7)"
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
BLEND = 'layer: straight alpha over; shadow: multiply, under the layer'
STILL2 = 'assets/renders/fb122-post-fade-2026-12-19/R-nordic-master-studio-still-trinket-dish-2.webp'
STILL3 = 'assets/renders/fb122-post-fade-2026-12-19/R-nordic-master-studio-still-trinket-dish-3.webp'
SAND = ("colour: the Sand SKU CJYD314160101AZ (#D6C3A3), recoloured in code per ruling 6 (status/fb128-nordic-wheels.json "
        "round10.code_fixes_B trinket_dE); the card's in_room flag still names the black SKU (data/ is not edited by the "
        "render agent: the manager / sourcing-agent updates the card)")
THUMB = ("thumbnail: the current still (trinket-dish-2) until a fixed still passes QA (R10-1; -v3 awaits re-QA). The current "
         "still is warmer than the sold Sand SKU, so the switch must be done before HD_PUBLIC=1")
# frame, slot, step, QA key, handoff key, z, prompt record, before-dir of the step files
JOBS = [
    ('MB0', 'trinket-dish', 'd-trinket-r', 'd-trinket-r/r10', 'MB0 d-trinket-r (ruling 6)', 80, 'MB0-d-trinket-r.json', 'qa9'),
    ('MB0', 'floor-lamp', 'd-right', 'd-right/r10', 'MB0 d-right (R9-1 + R9-3)', 100, 'MB0-d-right.json', 'qa8'),
    ('MB0', 'magazine-holder', 'd-magazine', 'd-magazine/r10', 'MB0 d-magazine (R9-2)', 110, 'MB0-d-right.json', 'qa8'),
    ('MB1', 'trinket-dish', 'd-trinket-r', 'd-trinket-r/r10', 'MB1 d-trinket-r (ruling 6)', 90, 'MB1-d-trinket-r.json', 'qa9'),
]
OPTS = {'MB0': ('v-trinket-3r', 'B3 MB0 v-trinket-3r'), 'MB1': ('v-smalls-r', 'B3 MB1 v-smalls-r')}


def z_rule(c, slot):
    slots = []
    for k in W.order(c):
        s = c['steps'][k]['slot']
        if s not in slots:
            slots.append(s)
    return 10 * (slots.index(slot) + 1)


def main():
    dry = '--dry' in sys.argv
    QA = json.load(open(os.path.join(REPO, 'status/qa/fb128-nordic-wheels-qa.json')))
    qa = QA['round10']
    HS = json.load(open(os.path.join(REPO, 'status/fb128-nordic-wheels.json')))
    hb = HS['round10']['code_fixes_B']['layers']
    r7 = HS['round7']['retakes']
    cfg = {fr: W.load_cfg(os.path.join(W.SCR, 'fb128', fr, 'cfg.json')) for fr in ('MB0', 'MB1')}
    mans = {fr: json.load(open(os.path.join(REPO, OUT, f'manifest-wheels-fb128-{fr}.json'))) for fr in ('MB0', 'MB1')}
    new_man = {fr: copy.deepcopy(m) for fr, m in mans.items()}
    O = os.path.join(REPO, OUT)
    plan = []
    for fr, slot, s, qk, hk, z, pr, bdir in JOBS:
        c = cfg[fr]
        v = qa['layers'][fr].get(qk) or {}
        if not str(v.get('verdict', '')).startswith('PASS'):
            raise SystemExit(f'{fr} {qk}: round10 verdict is not PASS')
        if c['steps'][s]['slot'] != slot or c['steps'][s]['kind'] != 'default':
            raise SystemExit(f'{fr} {s}: slot / kind mismatch')
        if z_rule(c, slot) != z:
            raise SystemExit(f'{fr} {slot}: z {z} != the cut-order rule {z_rule(c, slot)}')
        d = W.sdir(c, s)
        for fn in ('layer.png', 'shadow.png'):
            p = os.path.join(d, 'r10', fn)
            if sha(p) != hb[hk]['sha256'][fn]:
                raise SystemExit(f'{fr} {s}/r10/{fn}: sha256 is not the round-10 handoff value')
            if os.path.getmtime(p) > T_QA10:
                raise SystemExit(f'{fr} {s}/r10/{fn}: changed after the round-10 QA commit')
            if sha(os.path.join(d, fn)) != sha(os.path.join(d, bdir, fn)):
                raise SystemExit(f'{fr} {s}/{fn}: the step file is not the {bdir} file')
        if s == 'd-right':
            ls = {sha(os.path.join(d, x, 'light.png')) for x in ('r10', 'qa9', 'qa8', '.')}
            if len(ls) != 1:
                raise SystemExit('MB0 d-right light.png: r10 / qa9 / qa8 / step are not identical')
        elif os.path.exists(os.path.join(d, 'r10', 'light.png')):
            raise SystemExit(f'{fr} {s}: unexpected light')
        rows = {r['slot'] for r in new_man[fr]['layers']}
        if slot in rows or slot in new_man[fr]['wheels']:
            raise SystemExit(f'{fr} {slot}: already has a row or wheel (no -r9 row to supersede is expected)')
        plan.append((fr, slot, s, qk, hk, z, pr, c['steps'][s]['product'], d))
    for fr, (o, rk) in OPTS.items():
        if QA['round7']['layers'][fr][o]['verdict'] != 'PASS':
            raise SystemExit(f'{fr} {o}: round7 verdict is not PASS')
        c = cfg[fr]
        if c['steps'][o]['kind'] != 'option' or c['steps'][o]['slot'] != 'trinket-dish':
            raise SystemExit(f'{fr} {o}: kind / slot mismatch')
        for fn in ('layer.png', 'shadow.png'):
            if os.path.getmtime(os.path.join(W.sdir(c, o), fn)) > T_QA7:
                raise SystemExit(f'{fr} {o}/{fn}: changed after the round-7 QA commit')

    new_files = {}

    def put(fr, slot, prod, src_dir, key, light):
        out = {}
        for kind, fn in (('layers', 'layer.png'), ('shadows', 'shadow.png'), ('light', 'light.png')):
            if kind == 'light' and not light:
                continue
            sp = os.path.join(src_dir, fn)
            rel = f'{OUT}/{kind}/{fr}/{slot}/{prod}{SUF}.png'
            if os.path.exists(os.path.join(REPO, rel)):
                raise SystemExit(f'{rel} exists: new files only')
            out[kind] = (rel, sp)
        new_files[key] = out
    for fr, slot, s, qk, hk, z, pr, prod, d in plan:
        put(fr, slot, prod, os.path.join(d, 'r10'), (fr, s), s == 'd-right')
    for fr, (o, rk) in OPTS.items():
        c = cfg[fr]
        put(fr, 'trinket-dish', c['steps'][o]['product'], W.sdir(c, o), (fr, o), False)
    if dry:
        print(json.dumps({f'{k[0]} {k[1]}': {a: b[0] for a, b in v.items()} for k, v in new_files.items()}, indent=1))
        return
    for out in new_files.values():
        for rel, sp in out.values():
            os.makedirs(os.path.dirname(os.path.join(REPO, rel)), exist_ok=True)
            shutil.copyfile(sp, os.path.join(REPO, rel))
    new_files = {k: {a: b[0] for a, b in v.items()} for k, v in new_files.items()}
    # scratch twin: r10 files become the step files (new inodes; qa8 / qa9 keep the earlier ones)
    for fr, slot, s, qk, hk, z, pr, prod, d in plan:
        for fn in ('layer.png', 'shadow.png'):
            tmp = os.path.join(d, fn + '.r11tmp')
            shutil.copy2(os.path.join(d, 'r10', fn), tmp)
            os.replace(tmp, os.path.join(d, fn))
    rel_in = lambda p: os.path.relpath(os.path.join(REPO, p), O)
    added = {'MB0': {}, 'MB1': {}}
    rows_by = {}
    for fr, slot, s, qk, hk, z, pr, prod, d in plan:
        m = new_man[fr]
        nf = new_files[(fr, s)]
        v = qa['layers'][fr][qk]
        g = hb[hk]
        pasted = dict(note=g.get('pasted'), pixcheck=g.get('pixcheck'),
                      source='status/fb128-nordic-wheels.json round10.code_fixes_B (pt10.py, pix10.py)')
        row = dict(slot=slot, product=prod, step=s, z=z, shadow_z=z - 1, layer=rel_in(nf['layers']),
                   shadow=rel_in(nf['shadows']), blend=BLEND, card=P1.card_file(prod), rnd2=dict(changed_outside=0),
                   pasted=pasted, qa=f'status/qa/fb128-nordic-wheels-qa.json round10.layers.{fr}.{qk}: {v["verdict"]}',
                   source=f'scratch {s}/r10 (scripts/render/fb128_r10/post10.py), sha256 = round10.code_fixes_B',
                   prompt_record=f'{PDIR}/{pr}')
        if slot == 'trinket-dish':
            row['sku'] = 'CJYD314160101AZ'
            row['colour_note'] = SAND
        if s == 'd-magazine':
            row['goes_with'] = 'd-right (floor-lamp): the lamp\'s lower middle leg lives in this layer; published together'
        m['layers'].append(row)
        m['layers'].sort(key=lambda r: r['z'])
        rows_by[(fr, slot)] = row
        added[fr][slot] = s
        if 'light' in nf:
            m.setdefault('light', []).append(dict(
                product=prod, slot=slot, step=s, file=rel_in(nf['light']), z=910, blend='screen',
                px=int((W.imread(os.path.join(REPO, nf['light'])).max(2) > 0).sum()),
                note='screen x (1 - every alpha of the stack), over the whole composite; the shade glow is in the layer. '
                     'Kept only with its default (no other floor-lamp option is published); light.png unchanged since qa8'))
    # trinket-dish wheels
    for fr, (o, rk) in OPTS.items():
        m, c = new_man[fr], cfg[fr]
        drow = rows_by[(fr, 'trinket-dish')]
        op = c['steps'][o]['product']
        of = new_files[(fr, o)]
        q7 = QA['round7']['layers'][fr][o]
        wheel = dict(slot='trinket-dish', z=drow['z'], shadow_z=drow['shadow_z'], default=drow['product'],
                     order=[drow['product'], op], sets={
            drow['product']: dict(step='d-trinket-r', slot='trinket-dish', product=drow['product'], sku=drow['sku'],
                                  card=drow['card'], layer=drow['layer'], shadow=drow['shadow'], studio=STILL2,
                                  studio_note=THUMB, prompt_record=drow['prompt_record'],
                                  source="the frame's default row of this manifest (d-trinket-r r10, ruling 6 recolour)",
                                  rnd2=dict(changed_outside=0), pasted=drow['pasted'], colour_note=SAND,
                                  qa=dict(verdict=qa['layers'][fr]['d-trinket-r/r10']['verdict'], note=drow['qa']),
                                  light=None, default=True),
            op: dict(step=o, slot='trinket-dish', product=op, card=P1.card_file(op), layer=rel_in(of['layers']),
                     shadow=rel_in(of['shadows']), studio=STILL3, prompt_record=f'{PDIR}/{fr}-{o}.json',
                     source='nano-banana-2 2K crop edit (retake, ref: our still trinket-dish-3), registered, cut and finished '
                            'in code (status/fb128-nordic-wheels.json round7.retakes)',
                     rnd2=dict(changed_outside=0, note='round7 gates; with d-trinket-r r10: QA round10 and repocheck4 here'),
                     pasted=r7[rk]['gates'], qa=dict(verdict='PASS', note=f'status/qa/fb128-nordic-wheels-qa.json '
                                                     f'round7.layers.{fr}.{o}: {q7["note"][:160]}'),
                     scratch_check=f'{o}: layer.png and shadow.png older than the round-7 QA commit 2260628d (04:23:05 UTC), '
                                   'unchanged since', light=None, default=False)})
        m['wheels']['trinket-dish'] = wheel
        m['trinket-dish'] = dict(wheel=wheel)
        added[fr]['trinket-dish'] = f'd-trinket-r (default row) + {o} (wheel, whole)'
    blk = lambda fr, notes: dict(
        date=DATE, brief='status/fb128-nordic-wheels.json round11', qa='status/qa/fb128-nordic-wheels-qa.json round10.publishable_now',
        status=STATUS, previous='git history of this file', tool='scripts/render/fb128_r11/publish11.py',
        repocheck='scripts/render/fb128_r4/repocheck4.py', new_files_suffix=SUF, added=added[fr], replaced={},
        superseded='none: no -r9 row of these slots was ever published (checked in this manifest and in assets/manifest.json)',
        kept_out=['the still trinket-dish-2-v2 (R10-1 FAIL) and -v3 (awaits re-QA): ' + THUMB], notes=notes)
    new_man['MB0']['wheels_fb128_r11'] = blk('MB0', [
        'floor-lamp and magazine-holder: d-right r10 and d-magazine r10 published together as default rows (no wheel); '
        'the floor-lamp light row (light.png = qa9 = qa8)', 'trinket-dish: the whole wheel (d-trinket-r r10 + v-trinket-3r)', SAND])
    new_man['MB1']['wheels_fb128_r11'] = blk('MB1', ['trinket-dish: the whole wheel (d-trinket-r r10 + v-smalls-r)', SAND])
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
                     status=STATUS7 if s.startswith('v-') else STATUS,
                     prompts=f'{PDIR}/' + {'d-magazine': 'MB0-d-right.json'}.get(s, f'{fr}-{s}.json'),
                     sha256=sha(p), bytes=os.path.getsize(p))
            if slot == 'trinket-dish' and s == 'd-trinket-r':
                e['note'] = SAND
            if e['id'] in have:
                raise SystemExit(f'asset id {e["id"]} exists')
            AM['assets'].append(e)
    for fr in ('MB0', 'MB1'):
        mp = os.path.join(O, f'manifest-wheels-fb128-{fr}.json')
        AM['assets'][have[f'fb128-nordic-master-{fr}-manifest-wheels']].update(
            updated=DATE, status=STATUS, sha256=sha(mp), bytes=os.path.getsize(mp))
    json.dump(AM, open(AMp, 'w'), indent=1, ensure_ascii=False)
    print(json.dumps({f'{k[0]} {k[1]}': v for k, v in new_files.items()}, indent=1))
    print('wheels', {fr: {k: v['order'] for k, v in m['wheels'].items()} for fr, m in new_man.items()})


if __name__ == '__main__':
    main()
