"""publish4.py: FB128 round 4, step A. Publish the round-3 re-QA publishable list (status/qa/fb128-nordic-wheels-qa.json
round3.publishable_now), HD_PUBLIC=0 only (rule 7).

MB1: extends the published manifest-wheels-fb128-MB1.json (the manager's instruction for this round):
  - bedding becomes a wheel: d-bedding (the published default row, unchanged) + v-bedding-3;
  - throw: the round-3 scratch files of d-throw, v-throw-2, v-throw-5 replace the published ones;
  - nightstand-vase: the fixed d-vase replaces the published one (the dark tray edge at its foot);
  - bedside-sconces: d-bedwall-r as a default row only, with its light row (screen x (1 - every alpha)).
H0: creates manifest-wheels-fb128-H0.json: bench-cushion (d-bench-cushion-r, default only), bench-throw
  (d-bench-throw, v-bench-throw-3), wall-hooks (d-hooks2, v-hooks-3).
Kept out: MB1 d-rug, d-trinket-r (HOLD), d-candles, d-right; v-bedding-4; every failed or held layer.

Files are copied byte for byte from the scratch (the exact files QA saw). An existing file is never overwritten: a replaced
file goes to a new path with the suffix `-r3` and the old file stays in the repo (rollback), out of the manifest.

usage: HD_SCRATCH=... python3 publish4.py <MB1|H0> [--dry]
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
STATUS = "QA-passed (status/qa/fb128-nordic-wheels-qa.json round3); HD_PUBLIC=0 only (rule 7)"
PLATES = dict(P1.PLATES, H0='assets/renders/fb119-rooms-2026-12-18/hall-prep/plate-nordic-hall-H0-e1.jpg')
PUBLISH = {
    'MB1': {'bedding': ['d-bedding', 'v-bedding-3'],
            'throw': ['d-throw', 'v-throw-2', 'v-throw-5'],
            'nightstand-vase': ['d-vase'],
            'bedside-sconces': ['d-bedwall-r']},
    'H0': {'bench-cushion': ['d-bench-cushion-r'],
           'bench-throw': ['d-bench-throw', 'v-bench-throw-3'],
           'wall-hooks': ['d-hooks2', 'v-hooks-3']},
}
PROMPT_OF = {('MB1', 'd-vase'): 'MB1-d-vase.json'}   # written by this round (the vase shares the d-bedwall edit)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def verdict(frame, sid):
    qa = json.load(open(os.path.join(REPO, 'status/qa/fb128-nordic-wheels-qa.json')))
    r3 = qa['round3']['layers'].get(frame, {})
    if sid in r3:
        return r3[sid].get('verdict')
    return qa['layers'].get(frame, {}).get(sid, {}).get('verdict')   # unchanged since round 1 (v-hooks-3, MB1 d-bedding)


def main():
    frame = sys.argv[1]
    dry = '--dry' in sys.argv
    scr = os.path.join(W.SCR, 'fb128', frame)
    c = W.load_cfg(os.path.join(scr, 'cfg.json'))
    gates = json.load(open(os.path.join(scr, 'gates.json')))['steps']
    pub = PUBLISH[frame]
    for slot, steps in pub.items():
        for s in steps:
            if verdict(frame, s) != 'PASS':
                raise SystemExit(f'{frame} {s}: not a QA PASS')
            if gates[s].get('rnd2_changed_outside') != 0:
                raise SystemExit(f'{frame} {s}: RND2 not 0')
            if c['steps'][s]['slot'] != slot:
                raise SystemExit(f'{frame} {s}: slot mismatch')
    z_of = {c['steps'][k]['slot']: 10 * (i + 1) for i, k in enumerate(W.order(c))}
    man_p = os.path.join(REPO, OUT, f'manifest-wheels-fb128-{frame}.json')
    old = json.load(open(man_p)) if os.path.exists(man_p) else None
    entries, superseded = [], []
    qa_all = json.load(open(os.path.join(REPO, 'status/qa/fb128-nordic-wheels-qa.json')))

    def qa_of(sid):
        return qa_all['round3']['layers'].get(frame, {}).get(sid) or qa_all['layers'].get(frame, {}).get(sid)

    def put(sid):
        st = c['steps'][sid]
        slot, prod = st['slot'], st['product']
        src = W.sdir(c, sid)
        files = {'layers': 'layer.png', 'shadows': 'shadow.png'}
        if os.path.exists(os.path.join(src, 'light.png')):
            files['light'] = 'light.png'
        out, reused = {}, set()
        for kind, fn in files.items():
            s_p = os.path.join(src, fn)
            rel = f'{OUT}/{kind}/{frame}/{slot}/{prod}.png'
            dst = os.path.join(REPO, rel)
            if os.path.exists(dst):
                if sha(dst) == sha(s_p):
                    out[kind] = rel          # the published file is the file QA passed: keep it and its asset row
                    reused.add(kind)
                    continue
                superseded.append(rel)
                rel = f'{OUT}/{kind}/{frame}/{slot}/{prod}-r3.png'
                dst = os.path.join(REPO, rel)
                if os.path.exists(dst):
                    raise SystemExit(f'{rel} exists: new files only')
            if not dry:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(s_p, dst)
            out[kind] = rel
        pr = f'{PDIR}/{PROMPT_OF.get((frame, sid), f"{frame}-{sid}.json")}'
        if not dry:
            for kind in out:
                if kind in reused:
                    continue
                p = os.path.join(REPO, out[kind])
                tag = {'layers': '', 'shadows': '-shadow', 'light': '-light'}[kind]
                r3 = '-r3' if out[kind].endswith('-r3.png') else ''
                desc = {'layers': 'layer RGBA (straight alpha)', 'shadows': 'shadow (L, multiply)',
                        'light': 'light row RGB (screen x (1 - every alpha))'}[kind]
                entries.append(dict(id=f'fb128-nordic-{c["room"]}-{frame}-{slot}-{prod}{tag}{r3}', path=out[kind],
                                    kind=f'{slot} {"default" if st["kind"] == "default" else "wheel option"} {desc}, FB128',
                                    room=c['room'], style='nordic', slot=slot, created=DATE,
                                    model='code' if (st.get('recolour') or kind != 'layers') else 'nano-banana-2 2K i2i + code cut',
                                    tokens=0, status=STATUS, prompts=pr, sha256=sha(p), bytes=os.path.getsize(p)))
        g = gates[sid]
        rel_in = lambda p: os.path.relpath(os.path.join(REPO, p), os.path.join(REPO, OUT))
        cj = json.load(open(os.path.join(src, 'cut.json')))
        reg = None
        if os.path.exists(os.path.join(src, 'rec.json')):
            rec = json.load(open(os.path.join(src, 'rec.json')))
            reg = rec.get('register') if isinstance(rec, dict) else None
        return dict(step=sid, slot=slot, product=prod, card=P1.card_file(prod), layer=rel_in(out['layers']),
                    shadow=rel_in(out['shadows']), light_file=rel_in(out['light']) if 'light' in out else None,
                    studio=P1.studio_of(st, sid), prompt_record=pr,
                    source=('code recolour of ' + st['recolour']['from_step'] + ' (' + (st['recolour'].get('source') or '') + ')') if st.get('recolour')
                    else 'nano-banana-2 2K crop edit, registered, cut and finished in code (scripts/render/wheel_fb128*.py, fb128_r3/)',
                    alpha_px=cj.get('alpha_px'), shadow_px=cj.get('shadow_px'), bbox_px=g.get('bbox_px'),
                    rnd2=dict(changed_outside=g.get('rnd2_changed_outside')),
                    registration={k: reg.get(k) for k in ('method', 'inliers', 'median_residual_px', 'unchanged_share')} if reg else None,
                    pasted={k: (g.get('pasted') or {}).get(k) for k in ('score', 'fails', 'edge_rows_x1', 'shadow_rows_x1', 'sharp_ratio', 'grain_ratio')},
                    pixcheck={k: v for k, v in (g.get('pixcheck') or {}).items() if not k.endswith('_detail')} or None,
                    qa=qa_of(sid), light=None)

    if old:
        man = copy.deepcopy(old)
        rows = {r['slot']: r for r in man['layers']}
    else:
        man = dict(id=f'nordic-{c["room"]}-{frame}-wheels-fb128', frame=frame, room=c['room'], style='nordic', canvas=c['canvas'],
                   plate=PLATES[frame], status=STATUS,
                   note='MOCK42: the frame has no layer manifest yet; this file carries its default stack (`layers`, z = the FB128 cut order) '
                        'and the wheels on it. Compose: the plate, then per row its shadow (multiply) and its layer (straight alpha) in z order.',
                   layers=[], wheels={})
        rows = {}
    lights = list(man.get('light') or [])
    for slot, steps in pub.items():
        d = steps[0]
        assert c['steps'][d]['kind'] == 'default', d
        r = put(d)
        rows[slot] = dict(slot=slot, product=r['product'], step=d, z=z_of[slot], shadow_z=z_of[slot] - 1,
                          layer=r['layer'], shadow=r['shadow'], blend='layer: straight alpha over; shadow: multiply, under the layer')
        if r['light_file']:
            lights = [x for x in lights if x.get('slot') != slot]
            import cv2  # noqa: PLC0415
            Lp = cv2.imread(os.path.join(W.sdir(c, d), 'light.png'))
            lights.append(dict(product=r['product'], slot=slot, step=d, file=r['light_file'], z=900, blend='screen',
                               px=int((Lp.max(2) > 0).sum()),
                               note='screen x (1 - every alpha of the stack), over the whole composite; the sconce glow inside the '
                                    'linen is in the layer. Kept only with its default (no other sconce option is published)'))
        r_light = r.pop('light_file')
        sets = {r['product']: dict(r, default=True, source="the frame's default row of this manifest",
                                   light=('light row ' + r_light) if r_light else None)}
        for o in steps[1:]:
            ro = put(o)
            ro.pop('light_file')
            sets[ro['product']] = dict(ro, default=False)
        if len(sets) >= 2:
            w = dict(slot=slot, z=z_of[slot], shadow_z=z_of[slot] - 1, default=r['product'], order=list(sets), sets=sets)
            man['wheels'][slot] = w
            man[slot] = dict(wheel=w)
    man['layers'] = sorted(rows.values(), key=lambda x: x['z'])
    if lights:
        man['light'] = lights
    kept_out = {'MB1': ['d-rug (not a wheel; black wedge, fix list)', 'd-trinket-r (HOLD, R3-4)', 'd-candles (FAIL)', 'd-right (FAIL)',
                        'v-bedding-4 (FAIL, R3-3)', 'v-sconces-2, v-smalls, v-candles-2 (open retakes)', 'dropped d-pillowcases'],
                'H0': ['d-basket, v-basket-2 (FAIL / retake)', 'd-console, v-key-tray-2, v-key-tray-3 (key-tray wheel: d-console size, '
                       'v-key-tray-2 FAIL)', 'd-storage (FAIL)', 'dropped d-bench-cushion, d-hooks']}[frame]
    man['wheels_fb128_r4'] = dict(
        date=DATE, brief='status/fb128-nordic-wheels.json (round3, round4)', qa='status/qa/fb128-nordic-wheels-qa.json round3.publishable_now',
        status=STATUS, previous=(f'git history of this file (round-1 publish, 2026-12-19)' if old else None),
        tool='scripts/render/fb128_r4/publish4.py', repocheck='scripts/render/fb128_r4/repocheck4.py',
        added={s: v for s, v in pub.items()}, superseded_files=superseded, kept_out=kept_out,
        qa_sheet='assets/renders/fb128-nordic-wheels-2026-12-19/sheet-nordic-%s-r3.jpg' % frame,
        notes=(['bench-throw and wall-hooks are half wheels (2 options); the third waits for its gap'] if frame == 'H0' else
               ['the throw and vase files replaced here keep their old files in the repo for rollback; they are not in this manifest',
                'the light row is new to this manifest: compose plate, rows (shadow multiply, layer over) in z order, then the light rows '
                '(screen x (1 - max alpha of every row))']))
    if old:
        man['wheels_fb128']['held'] = sorted(set(man['wheels_fb128'].get('held', [])) - {s for v in pub.values() for s in v})
    if dry:
        print(json.dumps(dict(layers=[(x['slot'], x['layer']) for x in man['layers']], wheels={k: v['order'] for k, v in man['wheels'].items()},
                              light=lights, superseded=superseded), indent=1))
        return
    json.dump(man, open(man_p, 'w'), indent=1, ensure_ascii=False)
    entries.append(dict(id=f'fb128-nordic-{c["room"]}-{frame}-manifest-wheels', path=os.path.relpath(man_p, REPO),
                        kind='layers + wheels manifest (FB128)', room=c['room'], style='nordic', created=DATE if not old else '2026-12-19',
                        updated=DATE, model='code', tokens=0, status=STATUS, sha256=sha(man_p), bytes=os.path.getsize(man_p)))
    AMp = os.path.join(REPO, 'assets/manifest.json')
    AM = json.load(open(AMp))
    have = {a.get('id'): n for n, a in enumerate(AM['assets'])}
    for e in entries:
        if e['id'] in have:
            AM['assets'][have[e['id']]] = e
        else:
            AM['assets'].append(e)
    for rel in superseded:   # the replaced files stay in the repo for rollback; mark their rows
        for a in AM['assets']:
            if a.get('path') == rel:
                a['status'] = f'superseded {DATE} by the -r3 file (FB128 round 4); kept for rollback, not in the manifest'
    json.dump(AM, open(AMp, 'w'), indent=1, ensure_ascii=False)
    print('published', os.path.relpath(man_p, REPO), 'rows', len(man['layers']), 'wheels', list(man['wheels']),
          'lights', len(lights), 'asset entries', len(entries), 'superseded', superseded)


if __name__ == '__main__':
    main()
