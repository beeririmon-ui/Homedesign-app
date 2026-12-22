"""wheel_fb128_publish.py: publish the QA-passed FB128 layers (status/qa/fb128-nordic-wheels-qa.json publishable_now) to a
manifest-wheels per frame, HD_PUBLIC=0 only (room-wheel 9; rule 7).

The FB119 nordic master frames have no layer manifest yet (MOCK42: the approved rooms go in empty), so the manifest carries
its own default stack (`layers`, in the FB128 chain order, the z order the layers were cut in) and the wheels on it
(`wheels.<slot>` and `<slot>.wheel`, room-wheel 9). A slot with one passed set is a default row only, not a wheel (2-12 options).
Files are copied byte for byte from the scratch (the exact files QA saw; sha256 kept); an existing file is never overwritten.
No light rows: none of the published slots is a lamp.

usage: HD_SCRATCH=... python3 wheel_fb128_publish.py <frame> [--dry]
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wheel_fb128 as W  # noqa: E402

REPO = W.REPO
DATE = '2026-12-19'
OUT = 'assets/renders/master/nordic/fb128-2026-12-19'
PDIR = 'assets/prompts/fb128-nordic-wheels-2026-12-19'
STATUS = "QA-passed (status/qa/fb128-nordic-wheels-qa.json); HD_PUBLIC=0 only (rule 7)"
PLATES = {'MB0': 'assets/renders/fb119-rooms-2026-12-18/master-prep/plate-nordic-master-MB0.jpg',
          'MB1': 'assets/renders/fb119-rooms-2026-12-18/master/plate-nordic-master-MB1.jpg'}
# the QA verdict's publishable_now, as asked (MB1: d-rug and the dropped d-pillowcases left out of the stack)
PUBLISH = {
    'MB0': {'curtains': ['d-curtains3', 'v-curtains-2', 'v-curtains-3']},
    'MB1': {'curtains': ['d-curtains3', 'v-curtains-2', 'v-curtains-3'],
            'bedding': ['d-bedding'],
            'pillowcases': ['d-pillowcases-r', 'v-pillowcases-2r'],
            'cushions': ['d-cushions'],
            'throw': ['d-throw', 'v-throw-2', 'v-throw-5'],
            'nightstand-vase': ['d-vase']},
}
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def card_file(cid):
    f = glob.glob(f'{REPO}/data/products/**/{cid}.json', recursive=True)
    return os.path.relpath(f[0], REPO) if f else None


def studio_of(st, sid):
    refs = st.get('refs') or []
    cands = list(refs[:1])
    if st.get('recolour'):
        cands.append('R-nordic-master-studio-still-' + st['slot'] + '-' + sid.split('-')[-1])
    for r in cands:
        try:
            return os.path.relpath(W.still(r)['path'], REPO)
        except SystemExit:
            continue
    return None


def main():
    frame = sys.argv[1]
    dry = '--dry' in sys.argv
    scr = os.path.join(W.SCR, 'fb128', frame)
    c = W.load_cfg(os.path.join(scr, 'cfg.json'))
    status = json.load(open(os.path.join(REPO, 'status/fb128-nordic-wheels.json')))['frames'][frame]['slots']
    qa = json.load(open(os.path.join(REPO, 'status/qa/fb128-nordic-wheels-qa.json')))['layers'][frame]
    gst = {s['step']: s for slot in status.values() for s in slot}
    pub = PUBLISH[frame]
    for slot, steps in pub.items():
        for s in steps:
            if qa.get(s, {}).get('verdict') != 'PASS':
                raise SystemExit(f'{frame} {s}: not a QA PASS')
            if gst[s]['gates'].get('rnd2_changed_outside') != 0:
                raise SystemExit(f'{frame} {s}: RND2 not 0')
    order = [k for k in W.order(c) if c['steps'][k]['slot'] in pub and k in pub[c['steps'][k]['slot']]]
    z_of = {c['steps'][k]['slot']: 10 * (i + 1) for i, k in enumerate(W.order(c))}   # the chain order the layers were cut in
    entries, layers, wheels = [], [], {}

    def put(sid):
        st = c['steps'][sid]
        slot, prod = st['slot'], st['product']
        src = W.sdir(c, sid)
        out = {}
        for kind in ('layers', 'shadows'):
            rel = f'{OUT}/{kind}/{frame}/{slot}/{prod}.png'
            dst = os.path.join(REPO, rel)
            if os.path.exists(dst):
                raise SystemExit(f'{rel} exists: new files only')
            if not dry:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(src, 'layer.png' if kind == 'layers' else 'shadow.png'), dst)
            out[kind] = rel
        pr = f'{PDIR}/{frame}-{sid}.json'
        if not dry:
            for kind, tag in (('layers', ''), ('shadows', '-shadow')):
                p = os.path.join(REPO, out[kind])
                entries.append(dict(id=f'fb128-nordic-master-{frame}-{slot}-{prod}{tag}', path=out[kind],
                                    kind=f'{slot} {"default" if st["kind"] == "default" else "wheel option"} '
                                         f'{"layer RGBA (straight alpha)" if kind == "layers" else "shadow (L, multiply)"}, FB128',
                                    room='master', style='nordic', slot=slot, created=DATE,
                                    model='code' if (st.get('recolour') or kind == 'shadows') else 'nano-banana-2 2K i2i + code cut',
                                    tokens=0, status=STATUS, prompts=pr, sha256=sha(p), bytes=os.path.getsize(p)))
        g = gst[sid]['gates']
        rel_in = lambda p: os.path.relpath(p, os.path.join(REPO, OUT))
        return dict(step=sid, slot=slot, product=prod, card=card_file(prod), layer=rel_in(os.path.join(REPO, out['layers'])),
                    shadow=rel_in(os.path.join(REPO, out['shadows'])), studio=studio_of(st, sid), prompt_record=pr,
                    source=('code recolour of ' + st['recolour']['from_step'] + ' (' + (st['recolour'].get('source') or '') + ')') if st.get('recolour')
                    else f'nano-banana-2 2K crop edit, registered, cut and finished in code (scripts/render/wheel_fb128*.py)',
                    alpha_px=None, bbox_px=g.get('bbox_px'), rnd2=dict(changed_outside=g.get('rnd2_changed_outside')),
                    registration={k: (g.get('register') or {}).get(k) for k in ('method', 'inliers', 'median_residual_px', 'unchanged_share')} if g.get('register') else None,
                    pasted={k: (g.get('pasted') or {}).get(k) for k in ('score', 'fails', 'edge_rows_x1', 'shadow_rows_x1', 'sharp_ratio', 'grain_ratio')},
                    pixcheck=g.get('pixcheck'), refit=(gst[sid].get('finish') or {}).get('refit'), qa=qa[sid], light=None)

    for k in order:
        r = put(k)
        slot = r['slot']
        layers.append(dict(slot=slot, product=r['product'], step=k, z=z_of[slot], shadow_z=z_of[slot] - 1,
                           layer=r['layer'], shadow=r['shadow'], blend='layer: straight alpha over; shadow: multiply, under the layer'))
        sets = {r['product']: dict(r, default=True, source="the frame's default row of this manifest (unchanged)")}
        for o in pub[slot]:
            if o == k:
                continue
            ro = put(o)
            sets[ro['product']] = dict(ro, default=False)
        if len(sets) >= 2:
            wheels[slot] = dict(slot=slot, z=z_of[slot], shadow_z=z_of[slot] - 1, default=r['product'], order=list(sets), sets=sets)
    man = dict(id=f'nordic-master-{frame}-wheels-fb128', frame=frame, room='master', style='nordic', canvas=c['canvas'],
               plate=PLATES[frame], status=STATUS,
               note='MOCK42: the frame has no layer manifest yet; this file carries its default stack (`layers`, z = the FB128 cut order) '
                    'and the wheels on it. Compose: the plate, then per row its shadow (multiply) and its layer (straight alpha) in z order. '
                    'No light rows (no lamp published).',
               layers=layers, wheels=wheels)
    for slot, w in wheels.items():
        man[slot] = dict(wheel=w)
    man['wheels_fb128'] = dict(date=DATE, brief='status/fb128-nordic-wheels.json', qa='status/qa/fb128-nordic-wheels-qa.json',
                               status=STATUS, previous=None, how='per slot: `<slot>.wheel` and `wheels.<slot>`; each option changes only its own slot region (RND2 0)',
                               lights='none published (the lamps wait for their fixes)', jobs=f'{PDIR}/{frame}-cfg.json',
                               qa_sheet=f'assets/renders/fb128-nordic-wheels-2026-12-19/sheet-nordic-{frame}.jpg',
                               held=sorted(k for k in c['steps'] if not any(k in v for v in pub.values())),
                               dropped=sorted(c['_dropped']),
                               notes=['MB1: d-rug and the dropped d-pillowcases are not in the stack (QA G5)'] if frame == 'MB1' else [])
    out = os.path.join(REPO, OUT, f'manifest-wheels-fb128-{frame}.json')
    if os.path.exists(out):
        raise SystemExit(f'{out} exists')
    if dry:
        print(json.dumps(dict(layers=layers, wheels={k: v['order'] for k, v in wheels.items()}), indent=1))
        return
    json.dump(man, open(out, 'w'), indent=1, ensure_ascii=False)
    entries.append(dict(id=f'fb128-nordic-master-{frame}-manifest-wheels', path=os.path.relpath(out, REPO),
                        kind='layers + wheels manifest (FB128)', room='master', style='nordic', created=DATE, model='code', tokens=0,
                        status=STATUS, sha256=sha(out), bytes=os.path.getsize(out)))
    AMp = os.path.join(REPO, 'assets/manifest.json')
    AM = json.load(open(AMp))
    have = {a.get('id'): n for n, a in enumerate(AM['assets'])}
    for e in entries:
        if e['id'] in have:
            AM['assets'][have[e['id']]] = e
        else:
            AM['assets'].append(e)
    json.dump(AM, open(AMp, 'w'), indent=1, ensure_ascii=False)
    print('published', os.path.relpath(out, REPO), 'rows', len(layers), 'wheels', list(wheels), 'asset entries', len(entries))


if __name__ == '__main__':
    main()
