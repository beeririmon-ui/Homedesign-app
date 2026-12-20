"""publish_mc_r2.py: FB130 modern-country master, round 3 part A. Publish exactly the QA round-2 additions
(status/qa/fb130-mc-master-qa.json round2.publishable_now), HD_PUBLIC=0 only (rule 7), as NEW review manifests beside the
round-1 ones: assets/renders/master/modern-country/fb130-2026-12-20/manifest-wheels-fb130-r2-<frame>.json.

The new manifest = the published round-1 manifest of the frame (its rows and wheels, same files, unchanged) + the round-2
default rows + the round-2 whole half wheels. Only new files are written (a target path that exists is refused, except a
default row that the round-1 manifest already carries, which is reused as it is). The round-1 manifests are not touched.

Sources (round2.publishable_now.files): the steps QA re-checked in round 2 come from <step>/r2/ (sha256 = the hashes in
status/fb130-wheels.json modern_country_master.round2.partB.steps); the unchanged steps from <step>/qa1/. Every step must be a
PASS in round2.layers (else in the round-1 layers when round 2 did not re-check it), RND2 0 in gates.r2.json.
Each row and set carries scratch='r2' or 'qa1', so repocheck_mc.py --r2 compares it with the files QA saw.

usage: HD_SCRATCH=... python3 publish_mc_r2.py <MB0|MB1> [--dry]
"""
from __future__ import annotations

import copy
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
QA_P = 'status/qa/fb130-mc-master-qa.json'
STATUS = f"QA-passed ({QA_P} round2.publishable_now + round-1 publishable_now); HD_PUBLIC=0 only (rule 7)"
OUT = 'assets/renders/master/modern-country/fb130-2026-12-20'
R2_FROM = {'MB0': {'d-bedding', 'v-smalls'}, 'MB1': {'d-throw', 'd-benchthrow'}}   # round2.publishable_now.files
sha = P0.sha


def main():
    fr = sys.argv[1]
    dry = '--dry' in sys.argv
    scr = os.path.join(W.SCR, 'fb130/master-mc', fr)
    c = W.load_cfg(os.path.join(scr, 'cfg.json'))
    c1 = W.load_cfg(os.path.join(scr, 'cfg.qa1.json'))
    assert W.order(c) == W.order(c1), 'the cut order changed since qa1'
    assert 'd-throw-r' not in c['steps']
    qa = json.load(open(os.path.join(REPO, QA_P)))
    q2 = qa['round2']
    pn = q2['publishable_now']
    gates = json.load(open(os.path.join(scr, 'gates.r2.json')))['steps']
    fw = json.load(open(os.path.join(REPO, 'status/fb130-wheels.json')))['modern_country_master']
    status = fw['frames'][fr]['steps']
    r2sha = fw['round2']['partB']['steps']
    base_p = os.path.join(REPO, OUT, f'manifest-wheels-fb130-{fr}.json')
    man_p = os.path.join(REPO, OUT, f'manifest-wheels-fb130-r2-{fr}.json')
    if os.path.exists(man_p):
        raise SystemExit(f'{man_p} exists: new files only')
    base = json.load(open(base_p))
    man = copy.deepcopy(base)
    have_rows = {r['step'] for r in man['layers']}
    new_wheels = {w['slot']: w['sets'] for w in pn['whole_half_wheels'] if w['frame'] == fr}
    new_rows = [s for r in pn['default_rows'] if r['frame'] == fr for s in r['steps']]
    for sets in new_wheels.values():
        if sets[0] not in new_rows:
            new_rows.append(sets[0])
    steps = list(dict.fromkeys(new_rows + [s for v in new_wheels.values() for s in v]))

    def verdict(s):
        v = q2['layers'].get(fr, {}).get(s) or qa['layers'][fr][s]
        return v

    for s in steps:
        if verdict(s)['verdict'] != 'PASS':
            raise SystemExit(f'{fr} {s}: {verdict(s)["verdict"]}, not a QA PASS')
        if gates[s].get('rnd2_changed_outside') != 0:
            raise SystemExit(f'{fr} {s}: RND2 not 0')
        twin = 'r2' if s in R2_FROM[fr] else 'qa1'
        d = os.path.join(W.sdir(c, s), twin)
        if twin == 'r2':
            want = r2sha[f'{fr} {s}']['sha256']
            for fn, h in want.items():
                if sha(os.path.join(d, fn)) != h:
                    raise SystemExit(f'{fr} {s} {fn}: r2 sha differs from round2.partB')
        elif q2['layers'].get(fr, {}).get(s):
            raise SystemExit(f'{fr} {s}: re-checked in round 2 but not listed in R2_FROM')
    z_of = {c['steps'][k]['slot']: 10 * (i + 1) for i, k in enumerate(W.order(c))}
    entries = []
    room, style = c['room'], c['style']
    rel_in = lambda p: os.path.relpath(os.path.join(REPO, p), os.path.join(REPO, OUT))

    def put(sid):
        st = c['steps'][sid]
        slot, prod = st['slot'], st['product']
        twin = 'r2' if sid in R2_FROM[fr] else 'qa1'
        src = os.path.join(W.sdir(c, sid), twin)
        out = {}
        for kind, fn in (('layers', 'layer.png'), ('shadows', 'shadow.png')):
            rel = f'{OUT}/{kind}/{fr}/{slot}/{prod}.png'
            dst = os.path.join(REPO, rel)
            if os.path.exists(dst):
                raise SystemExit(f'{rel} exists: new files only')
            if not dry:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(src, fn), dst)
                if sha(dst) != sha(os.path.join(src, fn)):
                    raise SystemExit(f'{rel}: sha256 differs from the scratch {twin} file')
            out[kind] = rel
        if os.path.exists(os.path.join(src, 'light.png')):
            raise SystemExit(f'{sid}: a light row is not expected in round 2')
        pr = status[sid].get('prompt_record')
        if not dry:
            for kind, rel in out.items():
                p = os.path.join(REPO, rel)
                tag = '' if kind == 'layers' else '-shadow'
                desc = 'layer RGBA (straight alpha)' if kind == 'layers' else 'shadow (L, multiply)'
                entries.append(dict(id=f'fb130-{style}-{room}-{fr}-{slot}-{prod}{tag}', path=rel,
                                    kind=f'{slot} {"default" if st["kind"] == "default" else "wheel option"} {desc}, FB130 round 2',
                                    room=room, style=style, slot=slot, created=DATE,
                                    model='code' if kind != 'layers' else 'nano-banana-2 2K i2i + code cut',
                                    tokens=0, status=STATUS, prompts=pr, sha256=sha(p), bytes=os.path.getsize(p)))
        L = cv2.imread(os.path.join(src, 'layer.png'), cv2.IMREAD_UNCHANGED)
        S = cv2.imread(os.path.join(src, 'shadow.png'), cv2.IMREAD_UNCHANGED)
        g = gates[sid]
        return dict(step=sid, slot=slot, product=prod, card=P1.card_file(prod), layer=rel_in(out['layers']),
                    shadow=rel_in(out['shadows']), scratch=twin, studio=status[sid].get('refs', [None])[0] if status[sid].get('refs') else None,
                    prompt_record=pr,
                    source='nano-banana-2 2K edit, registered, cut and finished in code (scripts/render/fb130/, fb130_mc/, wheel_fb128*.py)'
                           + ('; round-2 $0 code fixes (fix_mc2.py, post_r2.json)' if twin == 'r2' else ''),
                    alpha_px=int((L[..., 3] > 0).sum()), shadow_px=int((S < 255).sum()), bbox_px=g.get('bbox_px'),
                    rnd2=dict(changed_outside=g.get('rnd2_changed_outside')),
                    pasted={k: (g.get('pasted') or {}).get(k) for k in ('score', 'fails', 'edge_rows_x1', 'shadow_rows_x1', 'sharp_ratio', 'grain_ratio')},
                    qa=verdict(sid), atlas=P0.atlas_entry(L, S))

    put_cache = {}
    for sid in new_rows:
        st = c['steps'][sid]
        if st['kind'] != 'default':
            raise SystemExit(f'{fr} {sid}: a row must be a default')
        if sid in have_rows:
            continue
        r = put(sid)
        put_cache[sid] = r
        man['layers'].append(dict(slot=st['slot'], product=r['product'], step=sid, z=z_of[st['slot']], shadow_z=z_of[st['slot']] - 1,
                                  layer=r['layer'], shadow=r['shadow'], scratch=r['scratch'], atlas=r['atlas'],
                                  blend='layer: straight alpha over; shadow: multiply, under the layer'))
    man['layers'] = sorted(man['layers'], key=lambda x: x['z'])
    rows_by_step = {r['step']: r for r in man['layers']}
    for slot, sets_ in new_wheels.items():
        if slot in man['wheels']:
            raise SystemExit(f'{fr} {slot}: the wheel is already published')
        d0 = sets_[0]
        row = rows_by_step[d0]
        r = put_cache.get(d0)
        if r is None:   # the default row came from round 1: describe it from the round-1 row (same files)
            st = c['steps'][d0]
            L = cv2.imread(os.path.join(REPO, OUT, row['layer']), cv2.IMREAD_UNCHANGED)
            S = cv2.imread(os.path.join(REPO, OUT, row['shadow']), cv2.IMREAD_UNCHANGED)
            g = gates[d0]
            r = dict(step=d0, slot=slot, product=st['product'], card=P1.card_file(st['product']), layer=row['layer'],
                     shadow=row['shadow'], scratch=row.get('scratch', 'qa1'),
                     studio=status[d0].get('refs', [None])[0] if status[d0].get('refs') else None,
                     prompt_record=status[d0].get('prompt_record'), alpha_px=int((L[..., 3] > 0).sum()),
                     shadow_px=int((S < 255).sum()), bbox_px=g.get('bbox_px'), rnd2=dict(changed_outside=g.get('rnd2_changed_outside')),
                     qa=verdict(d0), atlas=row['atlas'])
        sets = {r['product']: dict(r, default=True, source="the frame's default row of this manifest (unchanged)", light=None)}
        for o in sets_[1:]:
            ro = put(o)
            sets[ro['product']] = dict(ro, default=False)
        w = dict(slot=slot, z=z_of[slot], shadow_z=z_of[slot] - 1, default=r['product'], order=list(sets), sets=sets,
                 note='a half wheel (2 options, room-wheel 8); the third waits (status/fb130-wheels.json modern_country_master.waiting)')
        qn = next((x for x in pn['whole_half_wheels'] if x['frame'] == fr and x['slot'] == slot), {})
        if qn.get('note'):
            w['qa_note'] = qn['note']
        man['wheels'][slot] = w
        man[slot] = dict(wheel=w)
    all_steps = {r['step'] for r in man['layers']} | {s['step'] for w in man['wheels'].values() for s in w['sets'].values()}
    man['id'] = f'{style}-{room}-{fr}-wheels-fb130-r2'
    man['status'] = STATUS
    man['wheels_fb130_r2'] = dict(
        date=DATE, brief='manager FB130 round 3 part A ($0): publish exactly the QA round-2 additions', qa=f'{QA_P} round2.publishable_now',
        status=STATUS, previous=os.path.basename(base_p), tool='scripts/render/fb130_mc/publish_mc_r2.py',
        repocheck='scripts/render/fb130_mc/repocheck_mc.py --r2',
        added=dict(default_rows=[s for s in new_rows if s not in have_rows], whole_half_wheels=new_wheels),
        kept_out=sorted(k for k in c['steps'] if k not in all_steps),
        notes=[x['note'] for x in pn['default_rows'] if x['frame'] == fr and x.get('note')])
    if dry:
        print(json.dumps(dict(layers=[(x['slot'], x['step'], x['z'], x['layer'], x.get('scratch')) for x in man['layers']],
                              wheels={k: v['order'] for k, v in man['wheels'].items()}, kept_out=man['wheels_fb130_r2']['kept_out']), indent=1))
        return
    json.dump(man, open(man_p, 'w'), indent=1, ensure_ascii=False)
    entries.append(dict(id=f'fb130-{style}-{room}-{fr}-manifest-wheels-r2', path=os.path.relpath(man_p, REPO),
                        kind='layers + wheels review manifest (FB130 round 2 additions)', room=room, style=style, created=DATE,
                        model='code', tokens=0, status=STATUS, sha256=sha(man_p), bytes=os.path.getsize(man_p)))
    AMp = os.path.join(REPO, 'assets/manifest.json')
    AM = json.load(open(AMp))
    have = {a.get('id') for a in AM['assets']}
    for e in entries:
        if e['id'] in have:
            raise SystemExit(f'asset id {e["id"]} exists')
        AM['assets'].append(e)
    json.dump(AM, open(AMp, 'w'), indent=1, ensure_ascii=False)
    print('published', os.path.relpath(man_p, REPO), 'rows', [x['step'] for x in man['layers']], 'wheels',
          {k: v['order'] for k, v in man['wheels'].items()}, 'asset entries', len(entries))


if __name__ == '__main__':
    main()
