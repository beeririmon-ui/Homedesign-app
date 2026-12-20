"""publish132.py: FB130 round 4, part A. Publish exactly status/qa/fb130-wheels-qa.json round3.publishable_now, HD_PUBLIC=0
only (rule 7), by ADDING rows, wheels, sets and light rows to the existing FB130 review manifests
(assets/renders/<room>/nordic/fb130-2026-12-20/manifest-wheels-fb130-<frame>.json).

New paths only: every new file is <kind>/<frame>/<slot>/<product>-r3.png (the round-3 state QA passed in its round-3 re-QA);
no existing file is overwritten and no existing row or set is changed. Each new row, set and light row carries
scratch='qa3', so fb130_r4/repocheck132.py compares it with <step>/qa3/ (copied at the start of round 4, before any fix).

Differences from fb130_r3/publish131.py: the round-3 verdicts; the qa3 twin and the QA round-3 commit e60c5294; a default
row may carry a light row (W0 d-lamp: the light file is published beside it, a `light` entry is appended); a whole wheel
may be built on a default row already in the manifest (B1 d-curtain, W0 d-curtains): the default set references that row's
strings exactly and its own scratch twin; the options are added.

usage: HD_SCRATCH=... python3 publish132.py <B1|K-girl|W0> [--dry]
"""
from __future__ import annotations

import json
import os
import shutil
import sys

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'fb130_r2'))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'fb130_r3'))
import wheel_fb128 as W  # noqa: E402
import wheel_fb128_publish as P1  # noqa: E402
import publish130 as P0  # noqa: E402
import publish131 as P3  # noqa: E402

REPO = W.REPO
DATE = '2026-12-20'
T_QA3 = 1797759833.0   # e60c5294, the FB130 round-3 re-QA commit
STATUS = "QA-passed (status/qa/fb130-wheels-qa.json round3.publishable_now); HD_PUBLIC=0 only (rule 7)"
sha = P0.sha


def plan(qa, fr):
    pn = qa['round3']['publishable_now']
    wheels = {w['slot']: [s.split(' ')[0] for s in w['sets']] for w in pn['whole_wheels'] if w['frame'] == fr}
    rows = [s.split(' ')[0] for r in pn['default_rows'] if r['frame'] == fr for s in r['steps']]
    return wheels, rows


def verdict(qa, fr, sid):
    for rnd in ('round3', 'round2'):
        v = qa[rnd]['layers'].get(fr, {}).get(sid)
        if v:
            return v
    return qa['layers'][fr][sid]


def main():
    fr = sys.argv[1]
    dry = '--dry' in sys.argv
    scr = os.path.join(W.SCR, 'fb130', P0.ROOM_DIR[fr])
    c = W.load_cfg(os.path.join(scr, 'cfg.qa3.json'))
    qa = json.load(open(os.path.join(REPO, 'status/qa/fb130-wheels-qa.json')))
    gates = json.load(open(os.path.join(scr, 'gates.qa3.json')))['steps']
    wheels, rows = plan(qa, fr)
    room = c['room']
    OUT = P0.OUT_OF(room)
    man_p = os.path.join(REPO, OUT, f'manifest-wheels-fb130-{fr}.json')
    man = json.load(open(man_p))
    have_rows = {r['slot']: r for r in man['layers']}
    z_of = {c['steps'][k]['slot']: 10 * (i + 1) for i, k in enumerate(W.order(c))}
    for r in man['layers']:
        if z_of[r['slot']] != r['z']:
            raise SystemExit(f'{fr} row {r["slot"]}: z {r["z"]} != cut order {z_of[r["slot"]]}')
    new = list(rows) + [s for v in wheels.values() for s in v if s not in rows and not (
        c['steps'][s]['kind'] == 'default' and c['steps'][s]['slot'] in have_rows and have_rows[c['steps'][s]['slot']]['step'] == s)]
    for s in new:
        v = qa['round3']['layers'][fr][s]['verdict']
        if v != 'PASS':
            raise SystemExit(f'{fr} {s}: {v}, not a round-3 QA PASS')
        if gates[s].get('rnd2_changed_outside') != 0:
            raise SystemExit(f'{fr} {s}: RND2 not 0')
        d = W.sdir(c, s)
        for fn in ('layer.png', 'shadow.png', 'light.png'):
            p = os.path.join(d, 'qa3', fn)
            if not os.path.exists(p):
                if fn == 'light.png':
                    continue
                raise SystemExit(f'{p} missing')
            if os.path.getmtime(p) > T_QA3:
                raise SystemExit(f'{p}: qa3 copy newer than the QA round-3 commit')
            if sha(p) != sha(os.path.join(d, fn)):
                raise SystemExit(f'{p} differs from the current scratch file')
        if c['steps'][s]['kind'] == 'default' and c['steps'][s]['slot'] in have_rows:
            raise SystemExit(f'{fr} {s}: slot already has a row ({have_rows[c["steps"][s]["slot"]]["step"]})')
    entries = []

    def put(sid):
        st = c['steps'][sid]
        slot, prod = st['slot'], st['product']
        src = W.sdir(c, sid)
        files = {'layers': 'layer.png', 'shadows': 'shadow.png'}
        if os.path.exists(os.path.join(src, 'qa3', 'light.png')):
            if st['kind'] != 'default':
                raise SystemExit(f'{fr} {sid}: an option with a light row (not handled here)')
            files['light'] = 'light.png'
        out = {}
        for kind, fn in files.items():
            rel = f'{OUT}/{kind}/{fr}/{slot}/{prod}-r3.png'
            dst = os.path.join(REPO, rel)
            if os.path.exists(dst):
                raise SystemExit(f'{rel} exists: new files only')
            if not dry:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(src, 'qa3', fn), dst)
            out[kind] = rel
        se = P3.step_rec(c, fr, sid)
        pr = se.get('prompt_record')
        if not dry:
            for kind, rel in out.items():
                p = os.path.join(REPO, rel)
                tag = {'layers': '', 'shadows': '-shadow', 'light': '-light'}[kind]
                desc = {'layers': 'layer RGBA (straight alpha)', 'shadows': 'shadow (L, multiply)',
                        'light': 'light row RGB (screen x (1 - every alpha))'}[kind]
                entries.append(dict(id=f'fb130-nordic-{room}-{fr}-{slot}-{prod}-r3{tag}', path=rel,
                                    kind=f'{slot} {"default" if st["kind"] == "default" else "wheel option"} {desc}, FB130 round-3 cut',
                                    room=room, style='nordic', slot=slot, created=DATE,
                                    model='code' if kind != 'layers' else ('code (recolour)' if st.get('recolour') else 'nano-banana-2 2K i2i + code cut'),
                                    tokens=0, status=STATUS, prompts=pr, sha256=sha(p), bytes=os.path.getsize(p)))
        L = cv2.imread(os.path.join(src, 'qa3', 'layer.png'), cv2.IMREAD_UNCHANGED)
        S = cv2.imread(os.path.join(src, 'qa3', 'shadow.png'), cv2.IMREAD_UNCHANGED)
        g = gates[sid]
        rel_in = lambda p: os.path.relpath(os.path.join(REPO, p), os.path.join(REPO, OUT))
        refs = se.get('refs') or []
        src_txt = ('code recolour of ' + st['recolour']['from_step'] + ', finished in code (fb130_r2/fix130.py, fb130_r3/fix131.py)'
                   if st.get('recolour') else
                   'nano-banana-2 2K edit, registered, cut and finished in code; $0 fixes (fb130_r2/fix130.py, fb130_r3/fix131.py)')
        return dict(step=sid, slot=slot, product=prod, card=P1.card_file(prod), layer=rel_in(out['layers']),
                    shadow=rel_in(out['shadows']), light_file=rel_in(out['light']) if 'light' in out else None,
                    scratch='qa3', studio=refs[0] if refs else None, prompt_record=pr,
                    source=src_txt, alpha_px=g.get('alpha_px'), shadow_px=g.get('shadow_px'), bbox_px=g.get('bbox_px'),
                    rnd2=dict(changed_outside=g.get('rnd2_changed_outside')),
                    pasted={k: (g.get('pasted') or {}).get(k) for k in ('score', 'fails', 'edge_rows_x1', 'shadow_rows_x1', 'sharp_ratio', 'grain_ratio')},
                    qa=qa['round3']['layers'][fr][sid], atlas=P0.atlas_entry(L, S))

    added_rows, added_sets, added_lights = [], [], []
    for sid in [s for s in new if c['steps'][s]['kind'] == 'default']:
        st = c['steps'][sid]
        r = put(sid)
        row = dict(slot=st['slot'], product=r['product'], step=sid, z=z_of[st['slot']], shadow_z=z_of[st['slot']] - 1,
                   layer=r['layer'], shadow=r['shadow'], scratch='qa3', atlas=r['atlas'], round='r4 (round-3 cut)',
                   blend='layer: straight alpha over; shadow: multiply, under the layer')
        lf = r.pop('light_file')
        if lf:
            Lp = cv2.imread(os.path.join(W.sdir(c, sid), 'qa3', 'light.png'))
            man.setdefault('light', []).append(dict(product=r['product'], slot=st['slot'], step=sid, file=lf, z=900, blend='screen',
                                                    px=int((Lp.max(2) > 0).sum()), scratch='qa3', round='r4',
                                                    note='screen x (1 - every alpha of the stack); the lamp is lit in code'))
            added_lights.append(sid)
        row['_r'] = r
        have_rows[st['slot']] = row
        man['layers'].append(row)
        added_rows.append(sid)
    for slot, sets_ in wheels.items():
        if slot in man['wheels']:
            raise SystemExit(f'{fr} wheel {slot} exists')
        row = have_rows[slot]
        if row['step'] != sets_[0]:
            raise SystemExit(f'{fr} wheel {slot}: default {sets_[0]} != row {row["step"]}')
        if '_r' in row:
            dset = dict(row['_r'], default=True, source="the frame's default row of this manifest", light=None)
        else:   # a default row published earlier: reference its strings and its scratch twin exactly
            dstep = c['steps'][row['step']]
            assert dstep['product'] == row['product']
            dset = dict(step=row['step'], slot=slot, product=row['product'], card=P1.card_file(row['product']), layer=row['layer'],
                        shadow=row['shadow'], default=True, source="the frame's default row of this manifest (published earlier)",
                        light=None, atlas=row['atlas'], qa=verdict(qa, fr, row['step']))
            if row.get('scratch'):
                dset['scratch'] = row['scratch']
        sets = {row['product']: dset}
        for o in sets_[1:]:
            ro = put(o)
            ro.pop('light_file')
            sets[c['steps'][o]['product']] = dict(ro, default=False)
            added_sets.append(o)
        w = dict(slot=slot, z=row['z'], shadow_z=row['z'] - 1, default=row['product'], order=list(sets), sets=sets, round='r4')
        man['wheels'][slot] = w
        man[slot] = dict(wheel=w)
    for r in man['layers']:
        r.pop('_r', None)
    man['layers'] = sorted(man['layers'], key=lambda x: x['z'])
    wf = man['wheels_fb130']
    wf['round4'] = dict(date=DATE, qa='status/qa/fb130-wheels-qa.json round3.publishable_now', status=STATUS,
                        tool='scripts/render/fb130_r4/publish132.py', repocheck='scripts/render/fb130_r4/repocheck132.py',
                        published=dict(default_rows=rows, whole_wheels=wheels), added_rows=added_rows, added_sets=added_sets,
                        added_lights=added_lights,
                        files='new paths only: <kind>/<frame>/<slot>/<product>-r3.png; scratch twin <step>/qa3/')
    pubd = set(r['step'] for r in man['layers']) | {s['step'] for w in man['wheels'].values() for s in w['sets'].values()}
    wf['kept_out'] = sorted(k for k in c['steps'] if k not in pubd)
    if dry:
        print(json.dumps(dict(rows=added_rows, sets=added_sets, lights=added_lights,
                              wheels={k: v['order'] for k, v in man['wheels'].items()},
                              z=[(x['slot'], x['step'], x['z']) for x in man['layers']], kept_out=wf['kept_out']), indent=1))
        return
    json.dump(man, open(man_p, 'w'), indent=1, ensure_ascii=False)
    AMp = os.path.join(REPO, 'assets/manifest.json')
    AM = json.load(open(AMp))
    ids = {a.get('id') for a in AM['assets']}
    for e in entries:
        if e['id'] in ids:
            raise SystemExit(f'asset id {e["id"]} exists')
        AM['assets'].append(e)
    mid = f'fb130-nordic-{room}-{fr}-manifest-wheels'
    for a in AM['assets']:
        if a.get('id') == mid:
            a.update(sha256=sha(man_p), bytes=os.path.getsize(man_p), updated=DATE,
                     note='round 4: rows, wheels and light rows added (publish132.py), existing rows unchanged')
    json.dump(AM, open(AMp, 'w'), indent=1, ensure_ascii=False)
    print('updated', os.path.relpath(man_p, REPO), 'rows +', added_rows, 'sets +', added_sets, 'lights +', added_lights,
          'asset entries', len(entries))


if __name__ == '__main__':
    main()
