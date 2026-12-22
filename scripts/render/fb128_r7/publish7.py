"""publish7.py: FB128 round 7, step A. Publish the round-6 re-QA publishable list (status/qa/fb128-nordic-wheels-qa.json
round6.publishable_now), HD_PUBLIC=0 only (rule 7), exactly:

MB0: bedding: the whole wheel d-bedding (default; already the published default row, its -r5 files are reused, not copied
     again), v-bedding-3, v-bedding-4 (new -r6 files), under the published throw wheel. Pillowcases and cushions stay out.

Checks before anything is written: each option's latest QA verdict (round6 first) is PASS and it is named in
round6.publishable_now; RND2 0 in the frame's gates; slot and kind match; each scratch file is older than the round-6 QA
commit db9a1c35 (the files QA saw); the default row in the manifest is d-bedding and its files are sha256-identical to
scratch. Files are copied byte for byte to new paths (suffix -r6); no existing file is overwritten. The manifest is
extended in place; earlier versions are in git.

usage: HD_SCRATCH=... python3 publish7.py MB0 [--dry]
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
SUF = '-r6'
STATUS = "QA-passed (status/qa/fb128-nordic-wheels-qa.json round6); HD_PUBLIC=0 only (rule 7)"
WHEEL = ('MB0', 'bedding', 'd-bedding', ['v-bedding-3', 'v-bedding-4'])
T_QA6 = 1797736643.0   # db9a1c35, the round-6 QA commit (2026-12-20 03:17:23 UTC)
ROUNDS = ('round6', 'round5', 'round4', 'round3')   # the latest verdict wins; then round 1 (`layers`)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main():
    frame = sys.argv[1]
    dry = '--dry' in sys.argv
    fr, slot, dflt, opts = WHEEL
    if frame != fr:
        raise SystemExit(f'{frame}: nothing to publish in round 7')
    scr = os.path.join(W.SCR, 'fb128', frame)
    c = W.load_cfg(os.path.join(scr, 'cfg.json'))
    gates = json.load(open(os.path.join(scr, 'gates.json')))['steps']
    qa = json.load(open(os.path.join(REPO, 'status/qa/fb128-nordic-wheels-qa.json')))
    allowed = ' '.join(qa['round6']['publishable_now']['whole_wheels'].get(frame, []))

    def qa_of(sid):
        for r in ROUNDS:
            v = qa[r].get('layers', {}).get(frame, {}).get(sid)
            if v:
                return r, v
        return 'round1', qa['layers'].get(frame, {}).get(sid)

    for i, s in enumerate([dflt] + opts):
        rnd, v = qa_of(s)
        if (v or {}).get('verdict') != 'PASS':
            raise SystemExit(f'{frame} {s}: latest QA verdict ({rnd}) is not PASS')
        if s not in allowed:
            raise SystemExit(f'{frame} {s}: not in round6.publishable_now')
        if gates[s].get('rnd2_changed_outside') != 0:
            raise SystemExit(f'{frame} {s}: RND2 not 0')
        st = c['steps'][s]
        if st['slot'] != slot or st['kind'] != ('default' if i == 0 else 'option'):
            raise SystemExit(f'{frame} {s}: slot / kind mismatch')
        for fn in ('layer.png', 'shadow.png', 'light.png'):
            p = os.path.join(W.sdir(c, s), fn)
            if os.path.exists(p) and os.path.getmtime(p) > T_QA6:
                raise SystemExit(f'{frame} {s}/{fn}: changed after the file QA saw')
    man_p = os.path.join(REPO, OUT, f'manifest-wheels-fb128-{frame}.json')
    man = copy.deepcopy(json.load(open(man_p)))
    rows = {r['slot']: r for r in man['layers']}
    if slot not in rows or rows[slot]['step'] != dflt:
        raise SystemExit(f'{frame} {slot}: default row is not {dflt}')
    if slot in man['wheels']:
        raise SystemExit(f'{frame} {slot}: wheel already in the manifest')
    drow = rows[slot]
    for k, fn in (('layer', 'layer.png'), ('shadow', 'shadow.png')):
        if sha(os.path.join(REPO, OUT, drow[k])) != sha(os.path.join(W.sdir(c, dflt), fn)):
            raise SystemExit(f'{frame} {dflt}: published default {k} differs from scratch')
    entries = []
    rel_in = lambda p: os.path.relpath(os.path.join(REPO, p), os.path.join(REPO, OUT))

    def info(sid, out):
        st = c['steps'][sid]
        prod = st['product']
        src = W.sdir(c, sid)
        pr = f'{PDIR}/{frame}-{sid}.json'
        if not os.path.exists(os.path.join(REPO, pr)):
            pr = None
        g = gates[sid]
        cj = json.load(open(os.path.join(src, 'cut.json')))
        reg = None
        if os.path.exists(os.path.join(src, 'rec.json')):
            rec = json.load(open(os.path.join(src, 'rec.json')))
            reg = rec.get('register') if isinstance(rec, dict) else None
        rnd, v = qa_of(sid)
        return dict(step=sid, slot=slot, product=prod, card=P1.card_file(prod), layer=out['layers'],
                    shadow=out['shadows'], studio=P1.studio_of(st, sid), prompt_record=pr,
                    source='nano-banana-2 2K crop edit, registered, cut and finished in code (scripts/render/wheel_fb128*.py, fb128_r3/, fb128_r5/, fb128_r6/postfix6.py)',
                    alpha_px=cj.get('alpha_px'), shadow_px=cj.get('shadow_px'), bbox_px=g.get('bbox_px'),
                    rnd2=dict(changed_outside=g.get('rnd2_changed_outside')),
                    registration={k: reg.get(k) for k in ('method', 'inliers', 'median_residual_px', 'unchanged_share')} if reg else None,
                    pasted={k: (g.get('pasted') or {}).get(k) for k in ('score', 'fails', 'edge_rows_x1', 'shadow_rows_x1', 'sharp_ratio', 'grain_ratio')},
                    pixcheck={k: x for k, x in (g.get('pixcheck') or {}).items() if not k.endswith('_detail')} or None,
                    qa=dict(v, round=rnd), light=None), pr

    def put(sid):
        st = c['steps'][sid]
        prod = st['product']
        src = W.sdir(c, sid)
        if os.path.exists(os.path.join(src, 'light.png')):
            raise SystemExit(f'{frame} {sid}: has a light row (not expected)')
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
        r, pr = info(sid, {k: rel_in(v) for k, v in out.items()})
        if not dry:
            for kind, rel in out.items():
                p = os.path.join(REPO, rel)
                tag = '' if kind == 'layers' else '-shadow'
                desc = 'layer RGBA (straight alpha)' if kind == 'layers' else 'shadow (L, multiply)'
                entries.append(dict(id=f'fb128-nordic-{c["room"]}-{frame}-{slot}-{prod}{tag}{SUF}', path=rel,
                                    kind=f'{slot} wheel option {desc}, FB128', room=c['room'], style='nordic', slot=slot,
                                    created=DATE, model='code' if kind != 'layers' else 'nano-banana-2 2K i2i + code cut',
                                    tokens=0, status=STATUS, prompts=pr, sha256=sha(p), bytes=os.path.getsize(p)))
        return r

    d, _ = info(dflt, {'layers': drow['layer'], 'shadows': drow['shadow']})
    sets = {d['product']: dict(d, default=True, source="the frame's default row of this manifest (published round 6, -r5 files)")}
    for o in opts:
        ro = put(o)
        sets[ro['product']] = dict(ro, default=False)
    w = dict(slot=slot, z=drow['z'], shadow_z=drow['shadow_z'], default=d['product'], order=list(sets), sets=sets)
    man['wheels'][slot] = w
    man[slot] = dict(wheel=w)
    man['wheels_fb128']['held'] = sorted(set(man['wheels_fb128'].get('held', [])) - set(opts))
    man['wheels_fb128_r7'] = dict(
        date=DATE, brief='status/fb128-nordic-wheels.json round7', qa='status/qa/fb128-nordic-wheels-qa.json round6.publishable_now',
        status=STATUS, previous='git history of this file', tool='scripts/render/fb128_r7/publish7.py',
        repocheck='scripts/render/fb128_r4/repocheck4.py', added={slot: [dflt] + opts}, new_files_suffix=SUF,
        kept_out=['pillowcases (d-pillowcases width retake, R5-3) and cushions (d-cushions waits for it): the bedding options '
                  'were checked natural with both off and on (QA round 6)',
                  'v-pillowcases-2, v-sconces-2 (open retake), nightstand-vase, trinket (HOLD R3-4), candles, floor-lamp, magazine'],
        notes=['bedding is now a whole wheel (3 options) under the throw wheel; the default reuses the round-6 -r5 row files'])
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
    print('published', os.path.relpath(man_p, REPO), 'wheels', list(man['wheels']), 'asset entries', len(entries), '+ manifest row')


if __name__ == '__main__':
    main()
