"""publish_mc.py: FB130 modern-country master, round 2 part A. Publish exactly status/qa/fb130-mc-master-qa.json
publishable_now, HD_PUBLIC=0 only (rule 7), as review manifests (the publish130.py pattern):
assets/renders/master/modern-country/fb130-2026-12-20/manifest-wheels-fb130-<frame>.json, with the layer and shadow files beside it.

  rows   = publishable_now.default_rows of the frame + the default of every whole half wheel of the frame
  wheels = publishable_now.whole_half_wheels of the frame (default + one option, room-wheel 8)
The dropped MB0 d-throw-r is not in any stack (load_cfg drops it; also asserted). Nothing else of the cfg is published.

Checks before anything is written: every step is a QA PASS and named in publishable_now; RND2 0 in gates.qa1.json; every
scratch file is older than the QA commit 3e193ca6 and sha-identical to its <step>/qa1/ copy (the files QA saw); the copied
repo file is sha-identical to the qa1 copy; no target path exists (never overwrite). Each row and set carries scratch='qa1',
so repocheck_mc.py compares it with <step>/qa1/.

usage: HD_SCRATCH=... python3 publish_mc.py <MB0|MB1> [--dry]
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
import wheel_fb128 as W  # noqa: E402
import wheel_fb128_publish as P1  # noqa: E402
import publish130 as P0  # noqa: E402

REPO = W.REPO
DATE = '2026-12-20'
T_QA = 1797771488.0   # 3e193ca6, the FB130 modern-country master QA commit
QA_P = 'status/qa/fb130-mc-master-qa.json'
STATUS = f"QA-passed ({QA_P} publishable_now); HD_PUBLIC=0 only (rule 7)"
OUT = 'assets/renders/master/modern-country/fb130-2026-12-20'
sha = P0.sha


def plan(qa, fr):
    pn = qa['publishable_now']
    wheels = {w['slot']: w['sets'] for w in pn['whole_half_wheels'] if w['frame'] == fr}
    rows = [s for r in pn['default_rows'] if r['frame'] == fr for s in r['steps']]
    for sets in wheels.values():
        if sets[0] not in rows:
            rows.append(sets[0])
    return wheels, rows


def studio_of(se, slot, prod):
    refs = se.get('refs') or []
    for r in refs:
        if prod in r:
            return r
    for r in refs:
        if slot in r:
            return r
    return refs[0] if refs else None


def main():
    fr = sys.argv[1]
    dry = '--dry' in sys.argv
    scr = os.path.join(W.SCR, 'fb130/master-mc', fr)
    c = W.load_cfg(os.path.join(scr, 'cfg.qa1.json'))
    assert 'd-throw-r' not in c['steps'], 'd-throw-r must be dropped'
    qa = json.load(open(os.path.join(REPO, QA_P)))
    gates = json.load(open(os.path.join(scr, 'gates.qa1.json')))['steps']
    status = json.load(open(os.path.join(REPO, 'status/fb130-wheels.json')))['modern_country_master']['frames'][fr]['steps']
    wheels, rows = plan(qa, fr)
    steps = list(rows) + [s for v in wheels.values() for s in v if s not in rows]
    assert 'd-throw-r' not in steps
    for s in steps:
        v = qa['layers'][fr][s]['verdict']
        if v != 'PASS':
            raise SystemExit(f'{fr} {s}: {v}, not a QA PASS')
        if gates[s].get('rnd2_changed_outside') != 0:
            raise SystemExit(f'{fr} {s}: RND2 not 0')
        d = W.sdir(c, s)
        for fn in ('layer.png', 'shadow.png', 'light.png'):
            p = os.path.join(d, 'qa1', fn)
            if not os.path.exists(p):
                if fn == 'light.png':
                    continue
                raise SystemExit(f'{p} missing')
            if os.path.getmtime(p) > T_QA:
                raise SystemExit(f'{p} is newer than the QA commit')
            if sha(p) != sha(os.path.join(d, fn)):
                raise SystemExit(f'{p} differs from the current scratch file')
    z_of = {c['steps'][k]['slot']: 10 * (i + 1) for i, k in enumerate(W.order(c))}
    man_p = os.path.join(REPO, OUT, f'manifest-wheels-fb130-{fr}.json')
    if os.path.exists(man_p):
        raise SystemExit(f'{man_p} exists: new files only')
    entries = []
    room, style = c['room'], c['style']

    def put(sid):
        st = c['steps'][sid]
        slot, prod = st['slot'], st['product']
        src = os.path.join(W.sdir(c, sid), 'qa1')
        files = {'layers': 'layer.png', 'shadows': 'shadow.png'}
        if os.path.exists(os.path.join(src, 'light.png')):
            files['light'] = 'light.png'
        out = {}
        for kind, fn in files.items():
            rel = f'{OUT}/{kind}/{fr}/{slot}/{prod}.png'
            dst = os.path.join(REPO, rel)
            if os.path.exists(dst):
                raise SystemExit(f'{rel} exists: new files only')
            if not dry:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(src, fn), dst)
                if sha(dst) != sha(os.path.join(src, fn)):
                    raise SystemExit(f'{rel}: sha256 differs from the scratch qa1 file')
            out[kind] = rel
        se = status[sid]
        pr = se.get('prompt_record')
        if not dry:
            for kind, rel in out.items():
                p = os.path.join(REPO, rel)
                tag = {'layers': '', 'shadows': '-shadow', 'light': '-light'}[kind]
                desc = {'layers': 'layer RGBA (straight alpha)', 'shadows': 'shadow (L, multiply)',
                        'light': 'light row RGB (screen x (1 - every alpha))'}[kind]
                entries.append(dict(id=f'fb130-{style}-{room}-{fr}-{slot}-{prod}{tag}', path=rel,
                                    kind=f'{slot} {"default" if st["kind"] == "default" else "wheel option"} {desc}, FB130',
                                    room=room, style=style, slot=slot, created=DATE,
                                    model='code' if kind != 'layers' else 'nano-banana-2 2K i2i + code cut',
                                    tokens=0, status=STATUS, prompts=pr, sha256=sha(p), bytes=os.path.getsize(p)))
        L = cv2.imread(os.path.join(src, 'layer.png'), cv2.IMREAD_UNCHANGED)
        S = cv2.imread(os.path.join(src, 'shadow.png'), cv2.IMREAD_UNCHANGED)
        g = gates[sid]
        rel_in = lambda p: os.path.relpath(os.path.join(REPO, p), os.path.join(REPO, OUT))
        return dict(step=sid, slot=slot, product=prod, card=P1.card_file(prod), layer=rel_in(out['layers']),
                    shadow=rel_in(out['shadows']), light_file=rel_in(out['light']) if 'light' in out else None,
                    scratch='qa1', studio=studio_of(se, slot, prod), prompt_record=pr,
                    source='nano-banana-2 2K edit, registered, cut and finished in code (scripts/render/fb130/, fb130_mc/, wheel_fb128*.py)',
                    alpha_px=g.get('alpha_px'), shadow_px=g.get('shadow_px'), bbox_px=g.get('bbox_px'),
                    rnd2=dict(changed_outside=g.get('rnd2_changed_outside')),
                    pasted={k: (g.get('pasted') or {}).get(k) for k in ('score', 'fails', 'edge_rows_x1', 'shadow_rows_x1', 'sharp_ratio', 'grain_ratio')},
                    qa=qa['layers'][fr][sid], atlas=P0.atlas_entry(L, S))

    man = dict(id=f'{style}-{room}-{fr}-wheels-fb130', frame=fr, room=room, style=style, canvas=c['canvas'], plate=c['plate'],
               status=STATUS,
               note='The frame has no layer manifest yet; this file carries the QA-passed default rows (`layers`, z = the FB130 cut '
                    'order) and the whole half wheels on them. Compose: the plate (LANCZOS to the canvas), then per row its shadow '
                    '(multiply) and its layer (straight alpha) in z order. The dropped d-throw-r is in no stack.',
               layers=[], wheels={})
    lights, rws = [], {}
    for sid in rows:
        st = c['steps'][sid]
        if st['kind'] != 'default':
            raise SystemExit(f'{fr} {sid}: a row must be a default')
        r = put(sid)
        rws[st['slot']] = dict(slot=st['slot'], product=r['product'], step=sid, z=z_of[st['slot']], shadow_z=z_of[st['slot']] - 1,
                               layer=r['layer'], shadow=r['shadow'], scratch='qa1', atlas=r['atlas'],
                               blend='layer: straight alpha over; shadow: multiply, under the layer', _r=r)
        if r['light_file']:
            Lp = cv2.imread(os.path.join(W.sdir(c, sid), 'qa1', 'light.png'))
            lights.append(dict(product=r['product'], slot=st['slot'], step=sid, file=r['light_file'], z=900, blend='screen',
                               px=int((Lp.max(2) > 0).sum()), scratch='qa1', note='screen x (1 - every alpha of the stack)'))
    for slot, sets_ in wheels.items():
        r = rws[slot]['_r']
        lf = r.pop('light_file')
        sets = {r['product']: dict(r, default=True, source="the frame's default row of this manifest (unchanged)", light=lf)}
        for o in sets_[1:]:
            ro = put(o)
            ro.pop('light_file')
            sets[ro['product']] = dict(ro, default=False)
        w = dict(slot=slot, z=z_of[slot], shadow_z=z_of[slot] - 1, default=r['product'], order=list(sets), sets=sets,
                 note='a half wheel (2 options, room-wheel 8); the third waits (status/fb130-wheels.json modern_country_master.waiting)')
        if 'note' in next((x for x in qa['publishable_now']['whole_half_wheels'] if x['frame'] == fr and x['slot'] == slot), {}):
            w['qa_note'] = next(x for x in qa['publishable_now']['whole_half_wheels'] if x['frame'] == fr and x['slot'] == slot)['note']
        man['wheels'][slot] = w
        man[slot] = dict(wheel=w)
    for v in rws.values():
        v.pop('_r', None)
    man['layers'] = sorted(rws.values(), key=lambda x: x['z'])
    if lights:
        man['light'] = lights
    kept_out = sorted(k for k in c['steps'] if k not in steps)
    man['wheels_fb130'] = dict(
        date=DATE, brief='status/fb130-wheels.json modern_country_master', qa=f'{QA_P} publishable_now', status=STATUS,
        tool='scripts/render/fb130_mc/publish_mc.py', repocheck='scripts/render/fb130_mc/repocheck_mc.py',
        published=dict(default_rows=rows, whole_half_wheels=wheels), kept_out=kept_out,
        dropped=['d-throw-r (FB128 G5; not in any stack)'] if fr == 'MB0' else [],
        atlas=('review manifest only: the atlas pages are the site build\'s (make-tour-room.ts, frontend-dev); each row/set '
               'carries its atlas crop and offset; 0 share-build files added'),
        notes=[x['note'] for x in qa['publishable_now']['default_rows'] if x['frame'] == fr and x.get('note')])
    if dry:
        print(json.dumps(dict(layers=[(x['slot'], x['step'], x['z'], x['layer']) for x in man['layers']],
                              wheels={k: v['order'] for k, v in man['wheels'].items()}, light=lights, kept_out=kept_out), indent=1))
        return
    os.makedirs(os.path.dirname(man_p), exist_ok=True)
    json.dump(man, open(man_p, 'w'), indent=1, ensure_ascii=False)
    entries.append(dict(id=f'fb130-{style}-{room}-{fr}-manifest-wheels', path=os.path.relpath(man_p, REPO),
                        kind='layers + wheels review manifest (FB130)', room=room, style=style, created=DATE,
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
          {k: v['order'] for k, v in man['wheels'].items()}, 'lights', len(lights), 'asset entries', len(entries))


if __name__ == '__main__':
    main()
