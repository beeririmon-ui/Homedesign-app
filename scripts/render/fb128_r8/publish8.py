"""publish8.py: FB128 round 8, step A. Publish the round-7 re-QA default rows (status/qa/fb128-nordic-wheels-qa.json
round7.publishable_now.default_rows), HD_PUBLIC=0 only (rule 7), exactly:

MB0: pillowcases: d-pillowcases-r and cushions: d-cushions, as the two slots' default rows (no options), in one publish,
     never one without the other (R7-1). Over the published bedding and throw wheels.

Checks before anything is written: both verdicts in round7.layers.MB0 are PASS and named in round7 default_rows; RND2 0 in
the frame's gates; slot and kind match; each scratch file is older than the round-7 QA commit 2260628d (the files QA saw);
neither slot has a row yet. Files are copied byte for byte to new paths (suffix -r7); no existing file is overwritten.
The manifest is extended in place; earlier versions are in git.

usage: HD_SCRATCH=... python3 publish8.py MB0 [--dry]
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
SUF = '-r7'
STATUS = "QA-passed (status/qa/fb128-nordic-wheels-qa.json round7); HD_PUBLIC=0 only (rule 7)"
ROWS = ('MB0', [('pillowcases', 'd-pillowcases-r'), ('cushions', 'd-cushions')])
T_QA7 = 1797740585.0   # 2260628d, the round-7 QA commit (2026-12-20 04:23:05 UTC)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main():
    frame = sys.argv[1]
    dry = '--dry' in sys.argv
    fr, rows_in = ROWS
    if frame != fr:
        raise SystemExit(f'{frame}: nothing to publish in round 8')
    scr = os.path.join(W.SCR, 'fb128', frame)
    c = W.load_cfg(os.path.join(scr, 'cfg.json'))
    gates = json.load(open(os.path.join(scr, 'gates.json')))['steps']
    qa = json.load(open(os.path.join(REPO, 'status/qa/fb128-nordic-wheels-qa.json')))
    allowed = ' '.join(qa['round7']['publishable_now']['default_rows'].get(frame, []))
    z_of = {c['steps'][k]['slot']: 10 * (i + 1) for i, k in enumerate(W.order(c))}
    for slot, s in rows_in:
        v = qa['round7']['layers'].get(frame, {}).get(s) or {}
        if not str(v.get('verdict', '')).startswith('PASS'):
            raise SystemExit(f'{frame} {s}: round7 verdict is not PASS')
        if s not in allowed or slot not in allowed:
            raise SystemExit(f'{frame} {s}: not in round7.publishable_now.default_rows')
        if gates[s].get('rnd2_changed_outside') != 0:
            raise SystemExit(f'{frame} {s}: RND2 not 0')
        st = c['steps'][s]
        if st['slot'] != slot or st['kind'] != 'default':
            raise SystemExit(f'{frame} {s}: slot / kind mismatch')
        for fn in ('layer.png', 'shadow.png', 'light.png'):
            p = os.path.join(W.sdir(c, s), fn)
            if fn == 'light.png' and os.path.exists(p):
                raise SystemExit(f'{frame} {s}: has a light row (not expected)')
            if os.path.exists(p) and os.path.getmtime(p) > T_QA7:
                raise SystemExit(f'{frame} {s}/{fn}: changed after the file QA saw')
    man_p = os.path.join(REPO, OUT, f'manifest-wheels-fb128-{frame}.json')
    man = copy.deepcopy(json.load(open(man_p)))
    rows = {r['slot']: r for r in man['layers']}
    zs = {r['z'] for r in man['layers']}
    entries = []
    rel_in = lambda p: os.path.relpath(os.path.join(REPO, p), os.path.join(REPO, OUT))
    for slot, s in rows_in:
        if slot in rows or slot in man['wheels']:
            raise SystemExit(f'{frame} {slot}: already in the manifest')
        if z_of[slot] in zs:
            raise SystemExit(f'{frame} {slot}: z {z_of[slot]} taken')
        st = c['steps'][s]
        prod = st['product']
        src = W.sdir(c, s)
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
        g = gates[s]
        pr = f'{PDIR}/{frame}-{s}.json'
        if not os.path.exists(os.path.join(REPO, pr)):
            pr = None
        v = qa['round7']['layers'][frame][s]
        rows[slot] = dict(slot=slot, product=prod, step=s, z=z_of[slot], shadow_z=z_of[slot] - 1,
                          layer=rel_in(out['layers']), shadow=rel_in(out['shadows']),
                          blend='layer: straight alpha over; shadow: multiply, under the layer', card=P1.card_file(prod),
                          rnd2=dict(changed_outside=g.get('rnd2_changed_outside')),
                          pasted={k: (g.get('pasted') or {}).get(k) for k in ('score', 'fails', 'sharp_ratio', 'grain_ratio')},
                          qa=f'status/qa/fb128-nordic-wheels-qa.json round7.layers.{frame}.{s}: {v["verdict"]}')
        if not dry:
            for kind, rel in out.items():
                p = os.path.join(REPO, rel)
                tag = '' if kind == 'layers' else '-shadow'
                desc = 'layer RGBA (straight alpha)' if kind == 'layers' else 'shadow (L, multiply)'
                entries.append(dict(id=f'fb128-nordic-{c["room"]}-{frame}-{slot}-{prod}{tag}{SUF}', path=rel,
                                    kind=f'{slot} default {desc}, FB128', room=c['room'], style='nordic', slot=slot,
                                    created=DATE, model='code' if kind != 'layers' else 'nano-banana-2 2K i2i + code cut',
                                    tokens=0, status=STATUS, prompts=pr, sha256=sha(p), bytes=os.path.getsize(p)))
    man['layers'] = sorted(rows.values(), key=lambda x: x['z'])
    man['wheels_fb128']['held'] = sorted(set(man['wheels_fb128'].get('held', [])) - {s for _, s in rows_in})
    man['wheels_fb128_r8'] = dict(
        date=DATE, brief='status/fb128-nordic-wheels.json round8', qa='status/qa/fb128-nordic-wheels-qa.json round7.publishable_now',
        status=STATUS, previous='git history of this file', tool='scripts/render/fb128_r8/publish8.py',
        repocheck='scripts/render/fb128_r4/repocheck4.py', added={slot: [s] for slot, s in rows_in}, new_files_suffix=SUF,
        kept_out=['v-pillowcases-2 (R7-3, retake)', 'the R7-1 gap-shadow fix of d-pillowcases-r and the R7-2 fix of v-bedding-4 (await re-QA)'],
        notes=['pillowcases and cushions are default rows only (no wheels); published together, never one without the other (R7-1: '
               'without the cushion the gap shadow of d-pillowcases-r reads as a grey ring)'])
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
    print('published', os.path.relpath(man_p, REPO), 'rows', [r['slot'] for r in man['layers']], 'asset entries', len(entries), '+ manifest row')


if __name__ == '__main__':
    main()
