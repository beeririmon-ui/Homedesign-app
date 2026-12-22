"""publish131.py: FB130 round 3, part A. Publish exactly status/qa/fb130-wheels-qa.json round2.publishable_now, HD_PUBLIC=0
only (rule 7), by ADDING rows and wheels to the existing FB130 review manifests
(assets/renders/<room>/nordic/fb130-2026-12-20/manifest-wheels-fb130-<frame>.json, written by fb130_r2/publish130.py).

New paths only: every new file is <kind>/<frame>/<slot>/<product>-r2.png (round-2 cut); no existing file is overwritten and
no existing row or set is changed. Each new row and set carries scratch='qa2', so fb130_r2/repocheck130.py compares it with
<step>/qa2/ (the round-2 files QA saw in its round-2 re-QA, copied before any round-3 fix).

Checks before anything is written: each step is a round-2 QA PASS and named in round2.publishable_now; RND2 0 in gates.qa2;
every scratch file is older than the QA round-2 commit 0a80dd79 and byte-identical to its qa2 copy; no target path exists;
the z of every existing row equals the z the cut order gives now (so the new rows' z is consistent).

usage: HD_SCRATCH=... python3 publish131.py <B2|B1|K-boy|K-girl> [--dry]
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'fb130_r2'))
import wheel_fb128 as W  # noqa: E402
import wheel_fb128_publish as P1  # noqa: E402
import publish130 as P0  # noqa: E402

REPO = W.REPO
DATE = '2026-12-20'
T_QA2 = 1797757260.0   # 0a80dd79, the FB130 round-2 re-QA commit
STATUS = "QA-passed (status/qa/fb130-wheels-qa.json round2.publishable_now); HD_PUBLIC=0 only (rule 7)"
sha = P0.sha


def plan(qa, fr):
    pn = qa['round2']['publishable_now']
    wheels = {w['slot']: [s.split(' ')[0] for s in w['sets']] for w in pn['whole_wheels'] if w['frame'] == fr}
    rows = [s for r in pn['default_rows'] if r['frame'] == fr for s in r['steps']]
    return wheels, rows


def step_rec(c, fr, sid):
    try:
        return P0.status_step(fr, sid)
    except SystemExit:
        pass
    st = c['steps'][sid]
    room = {'K-boy': 'Kboy', 'K-girl': 'Kgirl'}.get(fr, fr)
    pr = f'assets/prompts/fb130-wheels-2026-12-20/FB130-{room}-{sid}.json'
    rec = P0.status_step(fr, st['retake_of']) if st.get('retake_of') else {}
    return dict(prompt_record=pr if os.path.exists(os.path.join(REPO, pr)) else rec.get('prompt_record'), refs=rec.get('refs'))


def main():
    fr = sys.argv[1]
    dry = '--dry' in sys.argv
    scr = os.path.join(W.SCR, 'fb130', P0.ROOM_DIR[fr])
    c = W.load_cfg(os.path.join(scr, 'cfg.json'))
    qa = json.load(open(os.path.join(REPO, 'status/qa/fb130-wheels-qa.json')))
    gates = json.load(open(os.path.join(scr, 'gates.qa2.json')))['steps']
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
        v = qa['round2']['layers'][fr][s]['verdict']
        if v != 'PASS':
            raise SystemExit(f'{fr} {s}: {v}, not a round-2 QA PASS')
        if gates[s].get('rnd2_changed_outside') != 0:
            raise SystemExit(f'{fr} {s}: RND2 not 0')
        d = W.sdir(c, s)
        if os.path.exists(os.path.join(d, 'light.png')):
            raise SystemExit(f'{fr} {s}: has a light row (not handled here)')
        for fn in ('layer.png', 'shadow.png'):
            p = os.path.join(d, fn)
            if os.path.getmtime(os.path.join(d, 'qa2', fn)) > T_QA2:
                raise SystemExit(f'{p}: qa2 copy newer than the QA round-2 commit')
            if sha(p) != sha(os.path.join(d, 'qa2', fn)):
                raise SystemExit(f'{p} differs from its qa2 copy')
        if c['steps'][s]['kind'] == 'default' and c['steps'][s]['slot'] in have_rows:
            raise SystemExit(f'{fr} {s}: slot already has a row ({have_rows[c["steps"][s]["slot"]]["step"]})')
    entries = []

    def put(sid):
        st = c['steps'][sid]
        slot, prod = st['slot'], st['product']
        src = W.sdir(c, sid)
        out = {}
        for kind, fn in (('layers', 'layer.png'), ('shadows', 'shadow.png')):
            rel = f'{OUT}/{kind}/{fr}/{slot}/{prod}-r2.png'
            dst = os.path.join(REPO, rel)
            if os.path.exists(dst):
                raise SystemExit(f'{rel} exists: new files only')
            if not dry:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(src, 'qa2', fn), dst)
            out[kind] = rel
        se = step_rec(c, fr, sid)
        pr = se.get('prompt_record')
        if not dry:
            for kind, rel in out.items():
                p = os.path.join(REPO, rel)
                tag = '' if kind == 'layers' else '-shadow'
                desc = 'layer RGBA (straight alpha)' if kind == 'layers' else 'shadow (L, multiply)'
                entries.append(dict(id=f'fb130-nordic-{room}-{fr}-{slot}-{prod}-r2{tag}', path=rel,
                                    kind=f'{slot} {"default" if st["kind"] == "default" else "wheel option"} {desc}, FB130 round-2 cut',
                                    room=room, style='nordic', slot=slot, created=DATE,
                                    model='code' if kind != 'layers' else ('code (recolour)' if st.get('recolour') else 'nano-banana-2 2K i2i + code cut'),
                                    tokens=0, status=STATUS, prompts=pr, sha256=sha(p), bytes=os.path.getsize(p)))
        L = cv2.imread(os.path.join(src, 'layer.png'), cv2.IMREAD_UNCHANGED)
        S = cv2.imread(os.path.join(src, 'shadow.png'), cv2.IMREAD_UNCHANGED)
        g = gates[sid]
        rel_in = lambda p: os.path.relpath(os.path.join(REPO, p), os.path.join(REPO, OUT))
        refs = se.get('refs') or []
        src_txt = ('code recolour of ' + st['recolour']['from_step'] + ', finished in code (scripts/render/fb130_r2/fix130.py)'
                   if st.get('recolour') else
                   'nano-banana-2 2K edit, registered, cut and finished in code; round-2 $0 fixes (scripts/render/fb130_r2/fix130.py)')
        return dict(step=sid, slot=slot, product=prod, card=P1.card_file(prod), layer=rel_in(out['layers']),
                    shadow=rel_in(out['shadows']), scratch='qa2', studio=refs[0] if refs else None, prompt_record=pr,
                    source=src_txt, alpha_px=g.get('alpha_px'), shadow_px=g.get('shadow_px'), bbox_px=g.get('bbox_px'),
                    rnd2=dict(changed_outside=g.get('rnd2_changed_outside')),
                    pasted={k: (g.get('pasted') or {}).get(k) for k in ('score', 'fails', 'edge_rows_x1', 'shadow_rows_x1', 'sharp_ratio', 'grain_ratio')},
                    qa=qa['round2']['layers'][fr][sid], atlas=P0.atlas_entry(L, S))

    added_rows, added_sets = [], []
    for sid in [s for s in new if c['steps'][s]['kind'] == 'default']:
        st = c['steps'][sid]
        r = put(sid)
        row = dict(slot=st['slot'], product=r['product'], step=sid, z=z_of[st['slot']], shadow_z=z_of[st['slot']] - 1,
                   layer=r['layer'], shadow=r['shadow'], scratch='qa2', atlas=r['atlas'], round='r3 (round-2 cut)',
                   blend='layer: straight alpha over; shadow: multiply, under the layer')
        if st.get('retake_of'):
            row['replaces'] = f"{st['retake_of']} (dropped, never published)"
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
        else:   # the default row published in round 2 (qa1 files): reference its strings exactly
            dstep = c['steps'][row['step']]
            dset = dict(step=row['step'], slot=slot, product=row['product'], card=P1.card_file(row['product']), layer=row['layer'],
                        shadow=row['shadow'], default=True, source="the frame's default row of this manifest (published in round 2)",
                        light=None, atlas=row['atlas'], qa=qa['layers'][fr][row['step']])
            assert dstep['product'] == row['product']
        sets = {row['product']: dset}
        for o in sets_[1:]:
            sets[c['steps'][o]['product']] = dict(put(o), default=False)
            added_sets.append(o)
        w = dict(slot=slot, z=row['z'], shadow_z=row['z'] - 1, default=row['product'], order=list(sets), sets=sets, round='r3')
        man['wheels'][slot] = w
        man[slot] = dict(wheel=w)
    for r in man['layers']:
        r.pop('_r', None)
    man['layers'] = sorted(man['layers'], key=lambda x: x['z'])
    wf = man['wheels_fb130']
    pub3 = dict(default_rows=rows, whole_wheels=wheels)
    wf['round3'] = dict(date=DATE, qa='status/qa/fb130-wheels-qa.json round2.publishable_now', status=STATUS,
                        tool='scripts/render/fb130_r3/publish131.py', published=pub3, added_rows=added_rows, added_sets=added_sets,
                        files='new paths only: <kind>/<frame>/<slot>/<product>-r2.png; scratch twin <step>/qa2/')
    pubd = set(r['step'] for r in man['layers']) | {s['step'] for w in man['wheels'].values() for s in w['sets'].values()}
    wf['kept_out'] = sorted(k for k in c['steps'] if k not in pubd)
    if dry:
        print(json.dumps(dict(rows=added_rows, sets=added_sets, wheels={k: v['order'] for k, v in man['wheels'].items()},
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
                     note='round 3: rows and wheels added (publish131.py), existing rows unchanged')
    json.dump(AM, open(AMp, 'w'), indent=1, ensure_ascii=False)
    print('updated', os.path.relpath(man_p, REPO), 'rows +', added_rows, 'sets +', added_sets, 'asset entries', len(entries))


if __name__ == '__main__':
    main()
