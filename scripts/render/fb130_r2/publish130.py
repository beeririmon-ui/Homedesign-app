"""publish130.py: FB130 round 2, part A. Publish exactly status/qa/fb130-wheels-qa.json publishable_now, HD_PUBLIC=0 only
(rule 7), as review manifests: assets/renders/<room>/nordic/fb130-2026-12-20/manifest-wheels-fb130-<frame>.json with the
layer, shadow (and light) files beside it (the FB128 pattern, scripts/render/fb128_r4/publish4.py).

The atlas plan (status/fb130-wheels.json atlas): the share build is at 496/500 files, so no layer may become a share-build
file of its own. The atlas pages are written by the site build (site/tools/make-tour-room.ts, frontend-dev) from a frame's
wheel manifest; these frames have no tour room and no atlas pages in the share build yet, and the render tooling does not
write site/. So the layers go to the review manifests only (0 share-build files added), and every row and set carries its
atlas entry (the padded bbox crop and its offset) for the site build to pack into the frame's atlas sheet.

Checks before anything is written: each step is a QA PASS (round 1) and named in publishable_now; RND2 0 in the round-1
gates; every scratch file is older than the QA commit acea3883 and byte-identical to its <step>/qa1/ copy (the files QA saw);
no target path exists (never overwrite).

usage: HD_SCRATCH=... python3 publish130.py <B2|B1|K-boy|K-girl|W0|C0> [--dry]
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402
import wheel_fb128_publish as P1  # noqa: E402

REPO = W.REPO
DATE = '2026-12-20'
T_QA = 1797752097.0   # acea3883, the FB130 QA commit
STATUS = "QA-passed (status/qa/fb130-wheels-qa.json publishable_now); HD_PUBLIC=0 only (rule 7)"
ROOM_DIR = {'B2': 'bath/B2', 'B1': 'bath/B1', 'K-boy': 'boy/K-boy', 'K-girl': 'girl/K-girl', 'W0': 'work/W0', 'C0': 'corridor/C0'}
ROOM_KEY = {'B2': 'bath', 'B1': 'bath', 'K-boy': 'boy', 'K-girl': 'girl', 'W0': 'work', 'C0': 'corridor'}
OUT_OF = lambda room: f'assets/renders/{room}/nordic/fb130-2026-12-20'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def plan(qa, fr):
    pn = qa['publishable_now']
    wheels = {w['slot']: w['sets'] for w in pn['whole_wheels'] if w['frame'] == fr}
    rows = [s for r in pn['default_rows'] if r['frame'] == fr for s in r['steps']]
    return wheels, rows


def status_step(fr, sid):
    st = json.load(open(os.path.join(REPO, 'status/fb130-wheels.json')))['rooms'][ROOM_KEY[fr]][fr]['slots']
    for slot in st.values():
        for e in [slot['default']] + slot.get('options', []):
            if e and e['step'] == sid:
                return e
    raise SystemExit(f'{fr} {sid}: not in status/fb130-wheels.json')


def atlas_entry(L, S, pad=8):
    m = (L[..., 3] > 0) | (S < 255)
    ys, xs = np.nonzero(m)
    H, Wd = m.shape
    x0, y0 = max(int(xs.min()) - pad, 0), max(int(ys.min()) - pad, 0)
    x1, y1 = min(int(xs.max()) + 1 + pad, Wd), min(int(ys.max()) + 1 + pad, H)
    return dict(crop_px=[x0, y0, x1 - x0, y1 - y0], offset=[x0, y0], pad=pad,
                plan="pack this crop of the layer and of its shadow into the frame's atlas sheet at the site build "
                     "(make-tour-room.ts); compose at the offset; no file of its own in the share build")


def main():
    fr = sys.argv[1]
    dry = '--dry' in sys.argv
    scr = os.path.join(W.SCR, 'fb130', ROOM_DIR[fr])
    c = W.load_cfg(os.path.join(scr, 'cfg.json'))
    qa = json.load(open(os.path.join(REPO, 'status/qa/fb130-wheels-qa.json')))
    gates = json.load(open(os.path.join(scr, 'gates.qa1.json')))['steps']
    wheels, rows = plan(qa, fr)
    room = c['room']
    OUT = OUT_OF(room)
    steps = list(rows) + [s for v in wheels.values() for s in v if s not in rows]
    for s in steps:
        v = qa['layers'][fr][s]['verdict']
        if v != 'PASS':
            raise SystemExit(f'{fr} {s}: {v}, not a QA PASS')
        if gates[s].get('rnd2_changed_outside') != 0:
            raise SystemExit(f'{fr} {s}: RND2 not 0')
        d = W.sdir(c, s)
        for fn in ('layer.png', 'shadow.png', 'light.png'):
            p = os.path.join(d, fn)
            if os.path.exists(p):
                if os.path.getmtime(p) > T_QA:
                    raise SystemExit(f'{p} is newer than the QA commit')
                if sha(p) != sha(os.path.join(d, 'qa1', fn)):
                    raise SystemExit(f'{p} differs from its qa1 copy')
    order_all = W.order(c)
    z_of = {c['steps'][k]['slot']: 10 * (i + 1) for i, k in enumerate(order_all)}
    man_p = os.path.join(REPO, OUT, f'manifest-wheels-fb130-{fr}.json')
    if os.path.exists(man_p):
        raise SystemExit(f'{man_p} exists: new files only')
    entries = []

    def put(sid):
        st = c['steps'][sid]
        slot, prod = st['slot'], st['product']
        src = W.sdir(c, sid)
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
            out[kind] = rel
        se = status_step(fr, sid)
        pr = se.get('prompt_record')
        if not dry:
            for kind, rel in out.items():
                p = os.path.join(REPO, rel)
                tag = {'layers': '', 'shadows': '-shadow', 'light': '-light'}[kind]
                desc = {'layers': 'layer RGBA (straight alpha)', 'shadows': 'shadow (L, multiply)',
                        'light': 'light row RGB (screen x (1 - every alpha))'}[kind]
                entries.append(dict(id=f'fb130-nordic-{room}-{fr}-{slot}-{prod}{tag}', path=rel,
                                    kind=f'{slot} {"default" if st["kind"] == "default" else "wheel option"} {desc}, FB130',
                                    room=room, style='nordic', slot=slot, created=DATE,
                                    model='code' if kind != 'layers' else 'nano-banana-2 2K i2i + code cut',
                                    tokens=0, status=STATUS, prompts=pr, sha256=sha(p), bytes=os.path.getsize(p)))
        L = cv2.imread(os.path.join(src, 'layer.png'), cv2.IMREAD_UNCHANGED)
        S = cv2.imread(os.path.join(src, 'shadow.png'), cv2.IMREAD_UNCHANGED)
        g = gates[sid]
        rel_in = lambda p: os.path.relpath(os.path.join(REPO, p), os.path.join(REPO, OUT))
        refs = se.get('refs') or []
        return dict(step=sid, slot=slot, product=prod, card=P1.card_file(prod), layer=rel_in(out['layers']),
                    shadow=rel_in(out['shadows']), light_file=rel_in(out['light']) if 'light' in out else None,
                    studio=refs[0] if refs else None, prompt_record=pr,
                    source='nano-banana-2 2K edit, registered, cut and finished in code (scripts/render/fb130/, wheel_fb128*.py)',
                    alpha_px=g.get('alpha_px'), shadow_px=g.get('shadow_px'), bbox_px=g.get('bbox_px'),
                    rnd2=dict(changed_outside=g.get('rnd2_changed_outside')),
                    pasted={k: (g.get('pasted') or {}).get(k) for k in ('score', 'fails', 'edge_rows_x1', 'shadow_rows_x1', 'sharp_ratio', 'grain_ratio')},
                    qa=qa['layers'][fr][sid], atlas=atlas_entry(L, S))

    man = dict(id=f'nordic-{room}-{fr}-wheels-fb130', frame=fr, room=room, style='nordic', canvas=c['canvas'], plate=c['plate'],
               status=STATUS,
               note='The frame has no layer manifest yet; this file carries the QA-passed default rows (`layers`, z = the FB130 cut '
                    'order) and the whole wheels on them. Compose: the plate (LANCZOS to the canvas), then per row its shadow (multiply) '
                    'and its layer (straight alpha) in z order, then the light rows (screen x (1 - max alpha of every row)).',
               layers=[], wheels={})
    lights = []
    rws = {}
    for sid in steps:
        st = c['steps'][sid]
        if st['kind'] != 'default':
            continue
        r = put(sid)
        rws[st['slot']] = dict(slot=st['slot'], product=r['product'], step=sid, z=z_of[st['slot']], shadow_z=z_of[st['slot']] - 1,
                               layer=r['layer'], shadow=r['shadow'], atlas=r['atlas'],
                               blend='layer: straight alpha over; shadow: multiply, under the layer')
        if r['light_file']:
            Lp = cv2.imread(os.path.join(W.sdir(c, sid), 'light.png'))
            lights.append(dict(product=r['product'], slot=st['slot'], step=sid, file=r['light_file'], z=900, blend='screen',
                               px=int((Lp.max(2) > 0).sum()), note='screen x (1 - every alpha of the stack); the lamp is lit in code'))
        rws[st['slot']]['_r'] = r
    for slot, sets_ in wheels.items():
        d = sets_[0]
        r = rws[slot].pop('_r')
        lf = r.pop('light_file')
        sets = {r['product']: dict(r, default=True, source="the frame's default row of this manifest", light=lf)}
        for o in sets_[1:]:
            ro = put(o)
            ro.pop('light_file')
            sets[ro['product']] = dict(ro, default=False)
        w = dict(slot=slot, z=z_of[slot], shadow_z=z_of[slot] - 1, default=r['product'], order=list(sets), sets=sets)
        man['wheels'][slot] = w
        man[slot] = dict(wheel=w)
    for v in rws.values():
        v.pop('_r', None)
    man['layers'] = sorted(rws.values(), key=lambda x: x['z'])
    if lights:
        man['light'] = lights
    held = sorted(k for k in c['steps'] if k not in steps)
    man['wheels_fb130'] = dict(
        date=DATE, brief='status/fb130-wheels.json (round2)', qa='status/qa/fb130-wheels-qa.json publishable_now', status=STATUS,
        tool='scripts/render/fb130_r2/publish130.py', repocheck='scripts/render/fb130_r2/repocheck130.py',
        published=dict(default_rows=rows, whole_wheels=wheels), kept_out=held,
        atlas=('review manifest only: the share build is at 496/500 files; the atlas pages are the site build\'s '
               '(make-tour-room.ts, frontend-dev) and this frame has none yet; each row/set carries its atlas crop and offset; '
               '0 share-build files added'),
        notes=[qa['publishable_now']['whole_wheels'][1]['note']] if fr == 'K-girl' else [])
    if dry:
        print(json.dumps(dict(layers=[(x['slot'], x['step'], x['layer']) for x in man['layers']],
                              wheels={k: v['order'] for k, v in man['wheels'].items()}, light=lights, kept_out=held), indent=1))
        return
    os.makedirs(os.path.dirname(man_p), exist_ok=True)
    json.dump(man, open(man_p, 'w'), indent=1, ensure_ascii=False)
    entries.append(dict(id=f'fb130-nordic-{room}-{fr}-manifest-wheels', path=os.path.relpath(man_p, REPO),
                        kind='layers + wheels review manifest (FB130)', room=room, style='nordic', created=DATE,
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
