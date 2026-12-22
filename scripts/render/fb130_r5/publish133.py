"""publish133.py: FB130 round 5, part A. Publish exactly status/qa/fb130-wheels-qa.json round4.publishable_now, HD_PUBLIC=0
only (rule 7), into the existing FB130 review manifests (assets/renders/<room>/nordic/fb130-2026-12-20/manifest-wheels-fb130-<frame>.json).

  K-girl: d-pillow and d-toy as new default rows (<product>-r4.png, the round-4 cut); d-bedding-r3 replaces the published
          d-bedding row and the bedding wheel's default set (<product>-r3.png, the name QA gave: round4 layers.d-bedding-r3.publish_as);
          the old row and set are kept in the manifest under `superseded` (not composited) and their asset rows are marked superseded.
          The bedding wheel keeps blocks_public: true (v-bedding-2-r3 failed, R4-K1).
  W0:     d-sconce as a new default row (<product>-r4.png) with its light row (light/W0/wall-sconce/<product>-r4.png).

New paths only (no existing file is overwritten). Every new file is copied from <step>/qa4/ (saved at the start of round 5:
the round-4 state QA passed; each qa4 copy older than the QA round-4 commit ddef80a1 and sha-identical to the current scratch);
each new row, set and light row carries scratch='qa4', so fb130_r4/repocheck132.py compares it with <step>/qa4/.

usage: HD_SCRATCH=... python3 publish133.py <K-girl|W0> [--dry]
"""
from __future__ import annotations

import json
import os
import shutil
import sys

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
for sub in ('fb130_r2', 'fb130_r3', 'fb130_r4'):
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), sub))
import wheel_fb128 as W  # noqa: E402
import wheel_fb128_publish as P1  # noqa: E402
import publish130 as P0  # noqa: E402
import publish131 as P3  # noqa: E402

REPO = W.REPO
DATE = '2026-12-20'
T_QA4 = 1797762793.0   # ddef80a1, the FB130 round-4 re-QA commit
STATUS = "QA-passed (status/qa/fb130-wheels-qa.json round4.publishable_now); HD_PUBLIC=0 only (rule 7)"
sha = P0.sha
# step -> (QA key in round4.layers, file suffix, replaces the published row of its slot)
PLAN = {'K-girl': {'d-pillow': ('d-pillow', 'r4', False), 'd-toy': ('d-toy', 'r4', False),
                   'd-bedding': ('d-bedding-r3', 'r3', True)},
        'W0': {'d-sconce': ('d-sconce', 'r4', False)}}


def check_plan(qa, fr):
    pn = qa['round4']['publishable_now']
    assert pn['HD_PUBLIC'] == 0
    listed = [s.split(' ')[0] for s in pn[fr]]
    want = [v[0] for v in PLAN[fr].values()]
    if sorted(listed) != sorted(want):
        raise SystemExit(f'{fr}: plan {want} != QA publishable_now {listed}')


def main():
    fr = sys.argv[1]
    dry = '--dry' in sys.argv
    scr = os.path.join(W.SCR, 'fb130', P0.ROOM_DIR[fr])
    c = W.load_cfg(os.path.join(scr, 'cfg.qa4.json'))
    qa = json.load(open(os.path.join(REPO, 'status/qa/fb130-wheels-qa.json')))
    check_plan(qa, fr)
    gates = json.load(open(os.path.join(scr, 'gates.qa4.json')))['steps']
    room = c['room']
    OUT = P0.OUT_OF(room)
    man_p = os.path.join(REPO, OUT, f'manifest-wheels-fb130-{fr}.json')
    man = json.load(open(man_p))
    have_rows = {r['slot']: r for r in man['layers']}
    z_of = {c['steps'][k]['slot']: 10 * (i + 1) for i, k in enumerate(W.order(c))}
    for r in man['layers']:
        if z_of[r['slot']] != r['z']:
            raise SystemExit(f'{fr} row {r["slot"]}: z {r["z"]} != cut order {z_of[r["slot"]]}')
    for s, (qk, suf, repl) in PLAN[fr].items():
        st = c['steps'][s]
        v = qa['round4']['layers'][fr][qk]['verdict']
        if v != 'PASS':
            raise SystemExit(f'{fr} {qk}: {v}, not a round-4 QA PASS')
        if gates[s].get('rnd2_changed_outside') != 0:
            raise SystemExit(f'{fr} {s}: RND2 not 0')
        if st['kind'] != 'default':
            raise SystemExit(f'{fr} {s}: not a default step')
        if (st['slot'] in have_rows) != repl:
            raise SystemExit(f'{fr} {s}: slot row present={st["slot"] in have_rows}, plan replace={repl}')
        if repl and have_rows[st['slot']]['step'] != s:
            raise SystemExit(f'{fr} {s}: the published row of {st["slot"]} is {have_rows[st["slot"]]["step"]}')
        d = W.sdir(c, s)
        for fn in ('layer.png', 'shadow.png', 'light.png'):
            p = os.path.join(d, 'qa4', fn)
            if not os.path.exists(p):
                if fn == 'light.png':
                    continue
                raise SystemExit(f'{p} missing')
            if os.path.getmtime(p) > T_QA4:
                raise SystemExit(f'{p}: qa4 copy newer than the QA round-4 commit')
            if sha(p) != sha(os.path.join(d, fn)):
                raise SystemExit(f'{p} differs from the current scratch file')
    entries, superseded_ids = [], []

    def put(sid, suf, qk):
        st = c['steps'][sid]
        slot, prod = st['slot'], st['product']
        src = W.sdir(c, sid)
        files = {'layers': 'layer.png', 'shadows': 'shadow.png'}
        if os.path.exists(os.path.join(src, 'qa4', 'light.png')):
            files['light'] = 'light.png'
        out = {}
        for kind, fn in files.items():
            rel = f'{OUT}/{kind}/{fr}/{slot}/{prod}-{suf}.png'
            dst = os.path.join(REPO, rel)
            if os.path.exists(dst):
                raise SystemExit(f'{rel} exists: new files only')
            if not dry:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(src, 'qa4', fn), dst)
            out[kind] = rel
        se = P3.step_rec(c, fr, sid)
        pr = se.get('prompt_record')
        if not dry:
            for kind, rel in out.items():
                p = os.path.join(REPO, rel)
                tag = {'layers': '', 'shadows': '-shadow', 'light': '-light'}[kind]
                desc = {'layers': 'layer RGBA (straight alpha)', 'shadows': 'shadow (L, multiply)',
                        'light': 'light row RGB (screen x (1 - every alpha))'}[kind]
                entries.append(dict(id=f'fb130-nordic-{room}-{fr}-{slot}-{prod}-{suf}{tag}', path=rel,
                                    kind=f'{slot} default {desc}, FB130 round-4 cut', room=room, style='nordic', slot=slot,
                                    created=DATE, model='code' if kind != 'layers' else 'nano-banana-2 2K i2i + code cut',
                                    tokens=0, status=STATUS, prompts=pr, sha256=sha(p), bytes=os.path.getsize(p)))
        L = cv2.imread(os.path.join(src, 'qa4', 'layer.png'), cv2.IMREAD_UNCHANGED)
        S = cv2.imread(os.path.join(src, 'qa4', 'shadow.png'), cv2.IMREAD_UNCHANGED)
        g = gates[sid]
        rel_in = lambda p: os.path.relpath(os.path.join(REPO, p), os.path.join(REPO, OUT))
        refs = se.get('refs') or []
        return dict(step=sid, slot=slot, product=prod, card=P1.card_file(prod), layer=rel_in(out['layers']),
                    shadow=rel_in(out['shadows']), light_file=rel_in(out['light']) if 'light' in out else None,
                    scratch='qa4', studio=refs[0] if refs else None, prompt_record=pr,
                    source='nano-banana-2 2K edit, registered, cut and finished in code; $0 fixes (fb130_r2/fix130.py, '
                           'fb130_r3/fix131.py, fb130_r4/fix132.py)',
                    alpha_px=g.get('alpha_px'), shadow_px=g.get('shadow_px'), bbox_px=g.get('bbox_px'),
                    rnd2=dict(changed_outside=g.get('rnd2_changed_outside')),
                    pasted={k: (g.get('pasted') or {}).get(k) for k in ('score', 'fails', 'edge_rows_x1', 'shadow_rows_x1', 'sharp_ratio', 'grain_ratio')},
                    qa=qa['round4']['layers'][fr][qk], atlas=P0.atlas_entry(L, S))

    added_rows, replaced, added_lights = [], [], []
    for sid, (qk, suf, repl) in PLAN[fr].items():
        st = c['steps'][sid]
        slot = st['slot']
        r = put(sid, suf, qk)
        row = dict(slot=slot, product=r['product'], step=sid, z=z_of[slot], shadow_z=z_of[slot] - 1, layer=r['layer'],
                   shadow=r['shadow'], scratch='qa4', atlas=r['atlas'], round='r5 (round-4 cut)',
                   blend='layer: straight alpha over; shadow: multiply, under the layer')
        lf = r.pop('light_file')
        if lf:
            Lp = cv2.imread(os.path.join(W.sdir(c, sid), 'qa4', 'light.png'))
            man.setdefault('light', []).append(dict(product=r['product'], slot=slot, step=sid, file=lf, z=900, blend='screen',
                                                    px=int((Lp.max(2) > 0).sum()), scratch='qa4', round='r5',
                                                    note='screen x (1 - every alpha of the stack); the lamp is lit in code'))
            added_lights.append(sid)
        if repl:
            old = have_rows[slot]
            sup = man.setdefault('superseded', [])
            sup.append(dict(old, superseded=dict(date=DATE, by=f'{sid} {r["layer"]}', round='r5',
                                                 why='R3-K1: the old layer shows pillow and bunny fragments without those rows; '
                                                     'replaced by the round-4 cut QA passed (round4 layers.d-bedding-r3)')))
            man['layers'] = [x for x in man['layers'] if x is not old]
            for kind, rel in (('layer', old['layer']), ('shadow', old['shadow'])):
                superseded_ids.append(os.path.join(OUT, rel))
            w = man['wheels'].get(slot)
            if w and w['default'] == r['product']:
                oset = w['sets'][r['product']]
                if oset['step'] != sid:
                    raise SystemExit(f'{fr} wheel {slot}: default set step {oset["step"]} != {sid}')
                w.setdefault('superseded', []).append(dict(oset, superseded=dict(date=DATE, by=r['layer'], round='r5')))
                nset = dict(r, default=True, source="the frame's default row of this manifest (round-4 cut)", light=None)
                w['sets'][r['product']] = nset
                w['note'] = dict(w.get('note') or {}, replaced=[f'{sid} -> {r["layer"]} (r5)'],
                                 replaced_by_pending=[p for p in (w.get('note') or {}).get('replaced_by_pending', []) if not p.startswith('d-bedding')],
                                 blocks_public_still='true: v-bedding-2-r3 failed round-4 re-QA (R4-K1); drop only when it passes '
                                                     'and its new file replaces the published v-bedding-2 set')
                if w.get('blocks_public') is not True:
                    raise SystemExit(f'{fr} wheel {slot}: blocks_public expected true')
                if slot in man and isinstance(man[slot], dict) and 'wheel' in man[slot]:
                    man[slot] = dict(wheel=w)
            replaced.append(sid)
        man['layers'].append(row)
        added_rows.append(sid)
    man['layers'] = sorted(man['layers'], key=lambda x: x['z'])
    wf = man['wheels_fb130']
    wf['round5'] = dict(date=DATE, qa='status/qa/fb130-wheels-qa.json round4.publishable_now', status=STATUS,
                        tool='scripts/render/fb130_r5/publish133.py', repocheck='scripts/render/fb130_r4/repocheck132.py',
                        added_rows=[s for s in added_rows if s not in replaced], replaced_rows=replaced, added_lights=added_lights,
                        files='new paths only: <kind>/<frame>/<slot>/<product>-r4.png (d-bedding: -r3, as QA named it); scratch twin <step>/qa4/')
    pubd = set(r['step'] for r in man['layers']) | {s['step'] for w in man['wheels'].values() for s in w['sets'].values()}
    wf['kept_out'] = sorted(k for k in c['steps'] if k not in pubd)
    if dry:
        print(json.dumps(dict(rows=added_rows, replaced=replaced, lights=added_lights,
                              z=[(x['slot'], x['step'], x['z'], x['layer']) for x in man['layers']], kept_out=wf['kept_out']), indent=1))
        return
    json.dump(man, open(man_p, 'w'), indent=1, ensure_ascii=False)
    AMp = os.path.join(REPO, 'assets/manifest.json')
    AM = json.load(open(AMp))
    ids = {a.get('id') for a in AM['assets']}
    for e in entries:
        if e['id'] in ids:
            raise SystemExit(f'asset id {e["id"]} exists')
        AM['assets'].append(e)
    n_sup = 0
    for a in AM['assets']:
        if a.get('path') in superseded_ids:
            a['superseded'] = dict(date=DATE, round='FB130 r5', by=[e['path'] for e in entries if e['path'].split('/')[-4:-1] == a['path'].split('/')[-4:-1]
                                                                  and e['path'].split('/')[-1].startswith(a['path'].split('/')[-1][:-4])],
                                   note='kept in the repo; no longer referenced by the review manifest rows (manifest superseded list)')
            a['status'] = 'superseded (FB130 round 5): ' + a.get('status', '')
            n_sup += 1
    if n_sup != len(superseded_ids):
        raise SystemExit(f'superseded asset rows {n_sup} != {len(superseded_ids)}')
    mid = f'fb130-nordic-{room}-{fr}-manifest-wheels'
    for a in AM['assets']:
        if a.get('id') == mid:
            a.update(sha256=sha(man_p), bytes=os.path.getsize(man_p), updated=DATE,
                     note='round 5: rows and light rows added, d-bedding row replaced (publish133.py)')
    json.dump(AM, open(AMp, 'w'), indent=1, ensure_ascii=False)
    print('updated', os.path.relpath(man_p, REPO), 'rows +', added_rows, 'replaced', replaced, 'lights +', added_lights,
          'asset entries', len(entries), 'superseded asset rows', n_sup)


if __name__ == '__main__':
    main()
