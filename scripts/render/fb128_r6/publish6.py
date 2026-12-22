"""publish6.py: FB128 round 6, step A. Publish the round-5 re-QA publishable list (status/qa/fb128-nordic-wheels-qa.json
round5.publishable_now), HD_PUBLIC=0 only (rule 7), exactly:

MB0: bedding: d-bedding as a default row only (v-bedding-3/4 stay out, so the bedding wheel is not whole);
     throw: the whole wheel d-throw (default), v-throw-2, v-throw-5, on the d-bedding default row.
     The pillowcases and cushions slots stay out (d-pillowcases width retake; d-cushions waits for it).
H0:  storage-boxes: d-storage as a default row only (no option).

Checks before anything is written: every step's latest QA verdict is PASS and it is in round5.publishable_now; RND2 0 in
the frame's gates; slot and kind match; each scratch file is older than the commit of the QA round that passed it
(the throw layers: the round-4 B commit 7b94ac2a, as QA round 5 recorded; d-bedding and d-storage: the round-5 QA commit
d705d320), so the published file is the file QA saw.
Files are copied byte for byte. An existing file is never overwritten: every file this round adds goes to a new path with
the suffix `-r5`. The manifest itself is extended in place (as rounds 4 and 5); its earlier versions are in git.

usage: HD_SCRATCH=... python3 publish6.py <MB0|H0> [--dry]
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
SUF = '-r5'
STATUS = "QA-passed (status/qa/fb128-nordic-wheels-qa.json round5); HD_PUBLIC=0 only (rule 7)"
# slot -> steps; the first step is the default row, the rest are wheel options (a slot with one step is a default row only)
PUBLISH = {
    'MB0': {'bedding': ['d-bedding'], 'throw': ['d-throw', 'v-throw-2', 'v-throw-5']},
    'H0': {'storage-boxes': ['d-storage']},
}
T_R4B = 1797729528.0   # 7b94ac2a, round 4 B (2026-12-20 01:18:48 UTC)
T_QA5 = 1797733848.0   # d705d320, the round-5 QA commit (2026-12-20 02:30:48 UTC)
SAW_BEFORE = {('MB0', 'd-throw'): T_R4B, ('MB0', 'v-throw-2'): T_R4B, ('MB0', 'v-throw-5'): T_R4B,
              ('MB0', 'd-bedding'): T_QA5, ('H0', 'd-storage'): T_QA5}
ROUNDS = ('round5', 'round4', 'round3')   # the latest verdict wins; then round 1 (`layers`)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main():
    frame = sys.argv[1]
    dry = '--dry' in sys.argv
    scr = os.path.join(W.SCR, 'fb128', frame)
    c = W.load_cfg(os.path.join(scr, 'cfg.json'))
    gates = json.load(open(os.path.join(scr, 'gates.json')))['steps']
    qa = json.load(open(os.path.join(REPO, 'status/qa/fb128-nordic-wheels-qa.json')))
    q5 = qa['round5']['publishable_now']
    allowed = ' '.join(q5['whole_wheels'].get(frame, []) + q5['default_rows'].get(frame, []))

    def qa_of(sid):
        for r in ROUNDS:
            v = qa[r]['layers'].get(frame, {}).get(sid)
            if v:
                return r, v
        return 'round1', qa['layers'].get(frame, {}).get(sid)

    pub = PUBLISH[frame]
    for slot, steps in pub.items():
        for i, s in enumerate(steps):
            rnd, v = qa_of(s)
            if (v or {}).get('verdict') != 'PASS':
                raise SystemExit(f'{frame} {s}: latest QA verdict ({rnd}) is not PASS')
            if s not in allowed:
                raise SystemExit(f'{frame} {s}: not in round5.publishable_now')
            if gates[s].get('rnd2_changed_outside') != 0:
                raise SystemExit(f'{frame} {s}: RND2 not 0')
            st = c['steps'][s]
            if st['slot'] != slot or st['kind'] != ('default' if i == 0 else 'option'):
                raise SystemExit(f'{frame} {s}: slot / kind mismatch')
            for fn in ('layer.png', 'shadow.png', 'light.png'):
                p = os.path.join(W.sdir(c, s), fn)
                if os.path.exists(p) and os.path.getmtime(p) > SAW_BEFORE[(frame, s)]:
                    raise SystemExit(f'{frame} {s}/{fn}: changed after the file QA saw')
    z_of = {c['steps'][k]['slot']: 10 * (i + 1) for i, k in enumerate(W.order(c))}
    man_p = os.path.join(REPO, OUT, f'manifest-wheels-fb128-{frame}.json')
    man = copy.deepcopy(json.load(open(man_p)))
    rows = {r['slot']: r for r in man['layers']}
    entries = []
    rel_in = lambda p: os.path.relpath(os.path.join(REPO, p), os.path.join(REPO, OUT))

    def put(sid):
        st = c['steps'][sid]
        slot, prod = st['slot'], st['product']
        src = W.sdir(c, sid)
        if os.path.exists(os.path.join(src, 'light.png')):
            raise SystemExit(f'{frame} {sid}: has a light row (not expected in this list)')
        out = {}
        for kind, fn in (('layers', 'layer.png'), ('shadows', 'shadow.png')):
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
                tag = '' if kind == 'layers' else '-shadow'
                desc = 'layer RGBA (straight alpha)' if kind == 'layers' else 'shadow (L, multiply)'
                entries.append(dict(id=f'fb128-nordic-{c["room"]}-{frame}-{slot}-{prod}{tag}{SUF}', path=rel,
                                    kind=f'{slot} {"default" if st["kind"] == "default" else "wheel option"} {desc}, FB128',
                                    room=c['room'], style='nordic', slot=slot, created=DATE,
                                    model='code' if (st.get('recolour') or kind != 'layers') else 'nano-banana-2 2K i2i + code cut',
                                    tokens=0, status=STATUS, prompts=pr, sha256=sha(p), bytes=os.path.getsize(p)))
        g = gates[sid]
        cj = json.load(open(os.path.join(src, 'cut.json')))
        reg = None
        if os.path.exists(os.path.join(src, 'rec.json')):
            rec = json.load(open(os.path.join(src, 'rec.json')))
            reg = rec.get('register') if isinstance(rec, dict) else None
        rnd, v = qa_of(sid)
        return dict(step=sid, slot=slot, product=prod, card=P1.card_file(prod), layer=rel_in(out['layers']),
                    shadow=rel_in(out['shadows']), studio=P1.studio_of(st, sid), prompt_record=pr,
                    source=('code recolour of ' + st['recolour']['from_step'] + ' (' + (st['recolour'].get('source') or '') + ')') if st.get('recolour')
                    else 'nano-banana-2 2K crop edit, registered, cut and finished in code (scripts/render/wheel_fb128*.py, fb128_r3/, fb128_r5/)',
                    alpha_px=cj.get('alpha_px'), shadow_px=cj.get('shadow_px'), bbox_px=g.get('bbox_px'),
                    rnd2=dict(changed_outside=g.get('rnd2_changed_outside')),
                    registration={k: reg.get(k) for k in ('method', 'inliers', 'median_residual_px', 'unchanged_share')} if reg else None,
                    pasted={k: (g.get('pasted') or {}).get(k) for k in ('score', 'fails', 'edge_rows_x1', 'shadow_rows_x1', 'sharp_ratio', 'grain_ratio')},
                    pixcheck={k: x for k, x in (g.get('pixcheck') or {}).items() if not k.endswith('_detail')} or None,
                    qa=dict(v, round=rnd), light=None)

    for slot, steps in pub.items():
        if slot in rows or slot in man['wheels']:
            raise SystemExit(f'{frame} {slot}: already in the manifest')
        d = steps[0]
        r = put(d)
        rows[slot] = dict(slot=slot, product=r['product'], step=d, z=z_of[slot], shadow_z=z_of[slot] - 1,
                          layer=r['layer'], shadow=r['shadow'], blend='layer: straight alpha over; shadow: multiply, under the layer',
                          card=r['card'], rnd2=r['rnd2'], pasted={k: r['pasted'].get(k) for k in ('score', 'fails', 'sharp_ratio', 'grain_ratio')},
                          qa=f'status/qa/fb128-nordic-wheels-qa.json {r["qa"]["round"]}.layers.{frame}.{d}: PASS')
        if len(steps) >= 2:
            sets = {r['product']: dict(r, default=True, source="the frame's default row of this manifest")}
            for o in steps[1:]:
                ro = put(o)
                sets[ro['product']] = dict(ro, default=False)
            w = dict(slot=slot, z=z_of[slot], shadow_z=z_of[slot] - 1, default=r['product'], order=list(sets), sets=sets)
            man['wheels'][slot] = w
            man[slot] = dict(wheel=w)
    man['layers'] = sorted(rows.values(), key=lambda x: x['z'])
    added = [s for v in pub.values() for s in v]
    if 'wheels_fb128' in man:   # MB0 has the round-1 block with its `held` list; H0 (created in round 4) has none
        man['wheels_fb128']['held'] = sorted(set(man['wheels_fb128'].get('held', [])) - set(added))
    man['wheels_fb128_r6'] = dict(
        date=DATE, brief='status/fb128-nordic-wheels.json round6', qa='status/qa/fb128-nordic-wheels-qa.json round5.publishable_now',
        status=STATUS, previous='git history of this file', tool='scripts/render/fb128_r6/publish6.py',
        repocheck='scripts/render/fb128_r4/repocheck4.py', added=pub, new_files_suffix=SUF,
        kept_out={'MB0': ['bedding options v-bedding-3, v-bedding-4 (R5-1, fixed in round 6 B, waiting for re-QA)',
                          'pillowcases (d-pillowcases width retake, R5-3) and cushions (d-cushions waits for it): the throw wheel '
                          'was checked natural with both off (QA round 5)',
                          'v-pillowcases-2, v-sconces-2 (open retake), nightstand-vase, trinket (HOLD R3-4), candles, floor-lamp, magazine'],
                  'H0': ['the key-tray wheel (d-console size; v-key-tray-2/3 pass and wait for it)', 'basket (retake)']}[frame],
        notes=(['bedding is a default row only; throw is a whole wheel (3 options) on it'] if frame == 'MB0' else
               ['storage-boxes is a default row only (no option)']))
    if dry:
        print(json.dumps(dict(layers=[(x['slot'], x['z'], x['layer']) for x in man['layers']],
                              wheels={k: v['order'] for k, v in man['wheels'].items()}), indent=1))
        return
    json.dump(man, open(man_p, 'w'), indent=1, ensure_ascii=False)
    AMp = os.path.join(REPO, 'assets/manifest.json')
    AM = json.load(open(AMp))
    have = {a.get('id'): n for n, a in enumerate(AM['assets'])}
    mid = f'fb128-nordic-{c["room"]}-{frame}-manifest-wheels'
    if mid not in have:
        raise SystemExit(f'{mid}: no manifest row')
    mrow = dict(AM['assets'][have[mid]])
    mrow.update(updated=DATE, status=STATUS, sha256=sha(man_p), bytes=os.path.getsize(man_p))
    AM['assets'][have[mid]] = mrow
    for e in entries:
        if e['id'] in have:
            raise SystemExit(f'asset id {e["id"]} exists')
        AM['assets'].append(e)
    json.dump(AM, open(AMp, 'w'), indent=1, ensure_ascii=False)
    print('published', os.path.relpath(man_p, REPO), 'rows', [x['slot'] for x in man['layers']], 'wheels', list(man['wheels']),
          'asset entries', len(entries), '+ manifest row')


if __name__ == '__main__':
    main()
