"""publish5.py: FB128 round 5, step A. Publish the round-4 re-QA publishable list (status/qa/fb128-nordic-wheels-qa.json
round4.publishable_now), HD_PUBLIC=0 only (rule 7), exactly:

MB0: bedside-sconces: d-bedwall-r as a default row only (v-sconces-2 stays out), with its light row
     (screen x (1 - every alpha)).
MB1: candle-holders: d-candles as a default row only (v-candles-2 stays out); rug: d-rug as a default stack row
     (the studio's 'coming soon' placeholder rug, no SKU; not a wheel).
Both manifests: the stale top-level `note` ('No light rows (no lamp published)') rewritten (R4-7).

Files are copied byte for byte from the scratch (the exact files QA saw; each must be older than the round-4 B commit).
An existing file is never overwritten: every file this round adds goes to a new path with the suffix `-r4`.
The manifest itself is extended in place (as round 4); its earlier versions are in git.

usage: HD_SCRATCH=... python3 publish5.py <MB0|MB1> [--dry]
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
SUF = '-r4'
QA_ROUND = 'round4'
STATUS = "QA-passed (status/qa/fb128-nordic-wheels-qa.json round4); HD_PUBLIC=0 only (rule 7)"
PUBLISH = {
    'MB0': {'bedside-sconces': ['d-bedwall-r']},
    'MB1': {'candle-holders': ['d-candles'], 'rug': ['d-rug']},
}
# a default row without a SKU: the placeholder rug (house naming: rug-placeholder-<where>-<what>)
PRODUCT_OF = {('MB1', 'd-rug'): 'rug-placeholder-nordic-mb1-oat-flat-weave'}
NOTE = ('MOCK42: the frame has no layer manifest yet; this file carries its default stack (`layers`, z = the FB128 cut order) '
        'and the wheels on it. Compose: the plate, then per row its shadow (multiply) and its layer (straight alpha) in z order, '
        'then the `light` rows (screen x (1 - max alpha of every row)) over the whole composite.')
B_COMMIT_UTC = 1797729528.0   # 7b94ac2a, round 4 B (2026-12-20 01:18:48 UTC): QA round 4 saw the files of this commit's scratch
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main():
    frame = sys.argv[1]
    dry = '--dry' in sys.argv
    scr = os.path.join(W.SCR, 'fb128', frame)
    c = W.load_cfg(os.path.join(scr, 'cfg.json'))
    gates = json.load(open(os.path.join(scr, 'gates.json')))['steps']
    qa = json.load(open(os.path.join(REPO, 'status/qa/fb128-nordic-wheels-qa.json')))
    q4 = qa[QA_ROUND]['layers'].get(frame, {})
    pub = PUBLISH[frame]
    for slot, steps in pub.items():
        for s in steps:
            if (q4.get(s) or {}).get('verdict') != 'PASS':
                raise SystemExit(f'{frame} {s}: not a round-4 QA PASS')
            if gates[s].get('rnd2_changed_outside') != 0:
                raise SystemExit(f'{frame} {s}: RND2 not 0')
            if c['steps'][s]['slot'] != slot or c['steps'][s]['kind'] != 'default':
                raise SystemExit(f'{frame} {s}: slot / kind mismatch')
            for fn in ('layer.png', 'shadow.png', 'light.png'):
                p = os.path.join(W.sdir(c, s), fn)
                if os.path.exists(p) and os.path.getmtime(p) > B_COMMIT_UTC:
                    raise SystemExit(f'{frame} {s}/{fn}: changed after the file QA saw')
    z_of = {c['steps'][k]['slot']: 10 * (i + 1) for i, k in enumerate(W.order(c))}
    man_p = os.path.join(REPO, OUT, f'manifest-wheels-fb128-{frame}.json')
    old = json.load(open(man_p))
    man = copy.deepcopy(old)
    rows = {r['slot']: r for r in man['layers']}
    entries = []
    lights = list(man.get('light') or [])
    rel_in = lambda p: os.path.relpath(os.path.join(REPO, p), os.path.join(REPO, OUT))
    for slot, steps in pub.items():
        sid = steps[0]
        st = c['steps'][sid]
        prod = PRODUCT_OF.get((frame, sid)) or st['product']
        src = W.sdir(c, sid)
        files = {'layers': 'layer.png', 'shadows': 'shadow.png'}
        if os.path.exists(os.path.join(src, 'light.png')):
            files['light'] = 'light.png'
        out = {}
        for kind, fn in files.items():
            rel = f'{OUT}/{kind}/{frame}/{slot}/{prod}{SUF}.png'
            dst = os.path.join(REPO, rel)
            if os.path.exists(dst):
                raise SystemExit(f'{rel} exists: new files only')
            if not dry:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(src, fn), dst)
            out[kind] = rel
        pr = f'{PDIR}/{frame}-{sid}.json'
        if not os.path.exists(os.path.join(REPO, pr)):
            pr = None
        if not dry:
            for kind, rel in out.items():
                p = os.path.join(REPO, rel)
                tag = {'layers': '', 'shadows': '-shadow', 'light': '-light'}[kind]
                desc = {'layers': 'layer RGBA (straight alpha)', 'shadows': 'shadow (L, multiply)',
                        'light': 'light row RGB (screen x (1 - every alpha))'}[kind]
                entries.append(dict(id=f'fb128-nordic-{c["room"]}-{frame}-{slot}-{prod}{tag}{SUF}', path=rel,
                                    kind=f'{slot} default {desc}, FB128' + (' (placeholder rug, no SKU)' if prod.startswith('rug-placeholder') else ''),
                                    room=c['room'], style='nordic', slot=slot, created=DATE,
                                    model='code' if kind != 'layers' else 'nano-banana-2 2K i2i + code cut',
                                    tokens=0, status=STATUS, prompts=pr, sha256=sha(p), bytes=os.path.getsize(p)))
        g = gates[sid]
        rows[slot] = dict(slot=slot, product=prod, step=sid, z=z_of[slot], shadow_z=z_of[slot] - 1,
                          layer=rel_in(out['layers']), shadow=rel_in(out['shadows']),
                          blend='layer: straight alpha over; shadow: multiply, under the layer',
                          card=P1.card_file(st['product']) if st.get('product') else None,
                          rnd2=dict(changed_outside=g.get('rnd2_changed_outside')),
                          pasted={k: (g.get('pasted') or {}).get(k) for k in ('score', 'fails', 'sharp_ratio', 'grain_ratio')},
                          qa=f'status/qa/fb128-nordic-wheels-qa.json {QA_ROUND}.layers.{frame}.{sid}: PASS')
        if prod.startswith('rug-placeholder'):
            rows[slot].update(placeholder=True, note="the studio's 'coming soon' placeholder rug (no SKU), a default stack row, not a wheel")
        if 'light' in out:
            import cv2  # noqa: PLC0415
            Lp = cv2.imread(os.path.join(src, 'light.png'))
            lights = [x for x in lights if x.get('slot') != slot]
            lights.append(dict(product=prod, slot=slot, step=sid, file=rel_in(out['light']), z=900, blend='screen',
                               px=int((Lp.max(2) > 0).sum()),
                               note='screen x (1 - every alpha of the stack), over the whole composite; the sconce glow inside the '
                                    'linen is in the layer. Kept only with its default (no other sconce option is published)'))
    man['layers'] = sorted(rows.values(), key=lambda x: x['z'])
    if lights:
        man['light'] = lights
    man['note'] = NOTE
    added = [s for v in pub.values() for s in v]
    man['wheels_fb128']['held'] = sorted(set(man['wheels_fb128'].get('held', [])) - set(added))
    if frame == 'MB0':
        man['wheels_fb128']['lights'] = 'see `light` (round 5: the bedside-sconce default)'
    man['wheels_fb128_r5'] = dict(
        date=DATE, brief='status/fb128-nordic-wheels.json round5', qa=f'status/qa/fb128-nordic-wheels-qa.json {QA_ROUND}.publishable_now',
        status=STATUS, previous='git history of this file', tool='scripts/render/fb128_r5/publish5.py',
        repocheck='scripts/render/fb128_r4/repocheck4.py', added=pub, new_files_suffix=SUF,
        kept_out={'MB0': ['v-sconces-2 (open retake)', 'bedding, throw, pillowcase, cushion, nightstand-vase, trinket (HOLD R3-4), candle, '
                          'floor-lamp and magazine slots (fix list / re-QA)'],
                  'MB1': ['v-candles-2', 'd-trinket-r (HOLD R3-4)', 'd-right (FAIL)', 'v-bedding-4 (FAIL)']}[frame],
        notes=['the top-level `note` rewritten (R4-7: it said there were no light rows)'] +
              (['d-rug is a default row only: the placeholder rug, no SKU, no wheel'] if frame == 'MB1' else []))
    if dry:
        print(json.dumps(dict(layers=[(x['slot'], x['layer']) for x in man['layers']], light=[x['file'] for x in lights]), indent=1))
        return
    json.dump(man, open(man_p, 'w'), indent=1, ensure_ascii=False)
    AMp = os.path.join(REPO, 'assets/manifest.json')
    AM = json.load(open(AMp))
    have = {a.get('id'): n for n, a in enumerate(AM['assets'])}
    mid = f'fb128-nordic-{c["room"]}-{frame}-manifest-wheels'
    mrow = dict(AM['assets'][have[mid]]) if mid in have else dict(id=mid, path=os.path.relpath(man_p, REPO),
                                                                    kind='layers + wheels manifest (FB128)', room=c['room'],
                                                                    style='nordic', created='2026-12-19', model='code', tokens=0)
    mrow.update(updated=DATE, status=STATUS, sha256=sha(man_p), bytes=os.path.getsize(man_p))
    entries.append(mrow)
    for e in entries:
        if e['id'] in have:
            if e['id'] != mid:
                raise SystemExit(f'asset id {e["id"]} exists')
            AM['assets'][have[e['id']]] = e
        else:
            AM['assets'].append(e)
    json.dump(AM, open(AMp, 'w'), indent=1, ensure_ascii=False)
    print('published', os.path.relpath(man_p, REPO), 'rows', [x['slot'] for x in man['layers']], 'lights', len(lights),
          'asset entries', len(entries))


if __name__ == '__main__':
    main()
