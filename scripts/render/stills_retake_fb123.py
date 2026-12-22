"""stills_retake_fb123.py: the retakes after QA qa-fb123-stills-2026-12-19 (FB123, 2026-12-19). Text only (nano-banana-2,
1K, 1:1): no image in any call (studio-stills 2); one take each. The prompts are rebuilt from the card and the corrected
sidecar status/stills-shape.json (the shape, size and not lines rewritten from the in-room SKU photo, read by eye in
$HD_SCRATCH with python3 -I). It reuses stills_fb123.py (the same Ledger, run_one and prompt record), with its own plan,
round and scratch folder.

usage:
  python3 scripts/render/stills_retake_fb123.py plan                 writes status/stills-fb123-retake-jobs.json
  python3 scripts/render/stills_retake_fb123.py run [--live --cap-usd N]
  python3 scripts/render/stills_retake_fb123.py review <out dir> [--eye eye.json]

Not shot again (studio-stills 7, a third take of one method is not allowed): QA fails 8 (nordic-bath ceiling-light-1)
and 9 (boho-boy wall-sconce-1), second rejects, for the coordinator. Left out: boho-hall basket-3 (colour, colourfix2
in code later); the borderlines QA did not mark as fixable from the prompt (wall-decor-1 texture, curtains-1 tassels,
basket-4 weave).
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402
import stills_fb123 as M  # noqa: E402

JOBS = 'status/stills-fb123-retake-jobs.json'
ROUND = 'fb123-stills-retake-2026-12-19'
QA = 'qa/qa-fb123-stills-2026-12-19.json (branch claude/agent-system-brand-launch-ax87dv, commit ec60ea9e)'

# qa id -> (job id, cause, the line fixed)
TODO = [
    ('fail 1', 'R-nordic-hall-studio-still-console-vessel-1', 'shape line: "short narrow neck" vs the SKU high angular shoulder and wide 15 cm collar', 'shape + size + not'),
    ('fail 2', 'R-warm-modern-bath-studio-still-wall-sconce-1', 'shape line: a 20 x 16 x 8 horizontal block vs the in-room style-b upright 8 x 8 x 16 prism', 'shape + size + not'),
    ('fail 3', 'R-modern-country-dining-studio-still-kitchen-sconce-3', 'shape line: a tall cylinder with horizontal ribs vs the in-room ceramic squat drum with vertical ribs', 'shape + not'),
    ('fail 4', 'R-boho-hall-studio-still-wall-hooks-2', 'proportion: portrait frame with a low bar vs the landscape 40 x 29 frame, bar in the upper half', 'shape + size + not'),
    ('fail 5', 'R-modern-country-boy-studio-still-bedding-11', 'colour: ivory with a light edge vs powder pink with a dark grey-green shell edge', 'shape (edge colour) + colour'),
    ('fail 6', 'R-nordic-hall-studio-still-ceiling-lights-2', 'proportion: round lanterns (h/w 0.7) vs flat (h/w 0.45)', 'shape + size + not + staging'),
    ('fail 7', 'R-mediterranean-bath-studio-still-wall-sconce-2', 'proportion: near cube (the FB122 QA "12 x 12 cube" error) vs the in-room 16 cm option, 8 x 8 x 16', 'shape + size + not (the FB123 prompt_override dropped)'),
    ('fail 7 (same card, re-check)', 'R-nordic-boy-studio-still-wall-sconce-4', 'the FB101 take is a notched slab, not the 8 x 8 x 16 prism (re-check asked by QA)', 'shape + size + not'),
    ('borderline: handles', 'R-nordic-hall-studio-still-basket-1', 'small side loops vs tall upright rope loops above the rim', 'shape + not'),
    ('borderline: hand-hole slots', 'R-nordic-master-studio-still-bench-basket-1', 'the second take removed the two hand-hole slots in the white band', 'shape + not'),
    ('borderline: flat plate', 'R-japandi-dining-studio-still-tableware-set-2', 'a raised vertical rim (reads as a tray) vs a flat disc', 'shape + not'),
    ('borderline: two upright stems', 'R-modern-country-hall-studio-still-picture-lights-2', 'one diagonal arm vs two short parallel upright stems', 'shape + not'),
    ('borderline: two upright stems', 'R-modern-country-hall-studio-still-picture-lights-3', 'one diagonal arm vs two short parallel upright stems', 'shape + not'),
    ('borderline: mouth', 'R-nordic-hall-studio-still-console-vessel-2', 'mouth about half of the 9 cm (the line said 3 cm)', 'shape + not'),
    ('borderline: walnut wheels', 'R-mediterranean-boy-studio-still-toy-cars-3', 'light beech wheels vs dark walnut on the in-room nb290c3', 'shape + colour'),
    ('borderline: shade proportions', 'R-modern-country-hall-studio-still-ceiling-lights-1', 'shades h/w 0.55 vs 0.71 (26 x 18.5)', 'shape + size'),
]
SECOND_REJECTS = [
    dict(qa_id='fail 8', id='R-nordic-bath-studio-still-ceiling-light-1', card_id='ceiling-light-cj-opal-glass-drum-flush-32',
         cause='proportion: the SKU is a flat 32 x 13 drum (0.41); the still a tall puffy stack (0.6). Second reject'),
    dict(qa_id='fail 9', id='R-boho-boy-studio-still-wall-sconce-1', card_id='kitchen-sconce-aliexpress-bamboo-wall-lamp-plug-313733',
         cause='arm: the SKU is a thick carved natural-wood branch arm; the still a smooth painted dowel. Second reject'),
]


def _scr(*p):
    return os.path.join(C.scratch_root(), 'fb123-retake', *p)


def _patch():
    M.JOBS, M.ROUND, M.scr = JOBS, ROUND, _scr


def plan(a):
    old = C.load(C.rp(M.JOBS))
    rows = {r['id']: r for r in old['jobs'] + list(old.get('reject_retries') or [])}
    R = {j['id']: j for j in C.load(C.rp('status', 'render-jobs.json'))['jobs']}
    out = []
    for qa_id, jid, cause, fixed in TODO:
        r = dict(rows.get(jid) or {})
        if not r:
            j = R[jid]
            r = dict(id=jid, source='registry', style=j['style'], room=j['room'], slot=j['slot'], option=j['option'],
                     card_id=j['product']['card_id'], pick_option=j['product'].get('option'), sku=j['product'].get('sku'), take=1,
                     tour=False, default=j['option'] == 1, dims=j['product'].get('dimensions_cm'))
        r.pop('prompt_override', None)
        r.update(take=int(r.get('take') or 1) + 1, qa_id=qa_id, cause=cause, fixed_line=fixed, kind='QA retake (shape line fixed from the SKU)',
                 prev_qa=('fail' if qa_id.startswith('fail') else 'borderline'), why=f'FB123 QA {qa_id}: {cause}')
        out.append(r)
    for i, r in enumerate(out):
        r['order'] = i + 1
    doc = dict(id='stills-fb123-retake-jobs', date='2026-12-19', by='render-agent (FB123 retakes)', qa=QA, rules=__doc__.strip(),
               jobs=out, second_rejects_not_shot=SECOND_REJECTS,
               left_out=dict(**{'R-boho-hall-studio-still-basket-3': 'colour: colourfix2 toward #B5A68C in code later (the handle line is fixed in the sidecar for any later take)',
                                'R-modern-country-living-room-studio-still-wall-decor-1': 'texture borderline: not marked fixable from the prompt',
                                'R-modern-country-master-studio-still-curtains-1': 'tassel borderline: master-designer decides',
                                'R-boho-hall-studio-still-basket-4': 'weave borderline: not in the brief list'}))
    C.save_json(C.rp(JOBS), doc)
    print(len(out), 'retakes planned')


def review(a):
    _patch()
    M.review(a)
    out = a.out if os.path.isabs(a.out) else C.rp(a.out)
    p = os.path.join(out, 'index.json')
    idx = C.load(p)
    rows = {r['id']: r for r in C.load(C.rp(JOBS))['jobs']}
    for it in idx['items']:
        r = rows.get(it['id']) or {}
        it.update(qa_id=r.get('qa_id'), cause=r.get('cause'), fixed_line=r.get('fixed_line'), new_gates=it.get('auto_gates'))
        it['earlier_take'] = '$HD_SCRATCH/fb123-retake/take1/' + it['id'] + '.png'
    idx['note'] = ('FB123 retakes after QA qa-fb123-stills-2026-12-19 (nano-banana-2, 1K 1:1, text only: no image in any call; one take '
                   'each). The shape, size and not lines were rewritten in status/stills-shape.json from the in-room SKU photo. Review '
                   'only: nothing here is published; each still needs studio.py matte + check2.py and QA before the site.')
    idx['qa'] = QA
    idx['second_rejects_not_shot'] = SECOND_REJECTS
    C.save_json(p, idx)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('plan')
    p = sp.add_parser('run')
    p.add_argument('--ids', default='')
    p.add_argument('--next', type=int, default=0)
    p.add_argument('--live', action='store_true')
    p.add_argument('--cap-usd', type=float, default=0)
    p = sp.add_parser('review')
    p.add_argument('out')
    p.add_argument('--eye', default='')
    p.add_argument('--extra', default='')
    a = ap.parse_args(argv)
    if a.cmd == 'plan':
        return plan(a) or 0
    if a.cmd == 'run':
        _patch()
        return M.run(a) or 0
    return review(a) or 0


if __name__ == '__main__':
    sys.exit(main())
