"""publish_h0_key_tray.py: FB132 ($0). Publish the nordic hall H0 key-tray wheel (status/qa/fb132-prep-qa.json
items.1_nordic_H0_key_tray_wheel: PASS), HD_PUBLIC=0 only (rule 7), into
assets/renders/master/nordic/fb128-2026-12-19/manifest-wheels-fb128-H0.json:

  key-tray: d-console (the default row, size exception w 0.90 of the card, design-rulings-fb132 #4),
            v-key-tray-2 (the FB132 halo_scan fix, sha256 d4c7c1d5..., never the fb128 file 5bebdc94...), v-key-tray-3.

The files come from the QA copies in $HD_SCRATCH/fb132/H0-key-tray/<step>/ (layer.png + shadow.png), byte for byte, to
NEW paths only (an existing file is never overwritten). The manifest is extended in place (as rounds 4 and 6; its earlier
versions are in git). assets/manifest.json: a row per new file, and the H0 manifest row gets the new sha256 / bytes.

Scratch twin (so repocheck4's "identical to the file QA saw" holds; publish_b1.py pattern): $HD_SCRATCH/fb128/H0/v-key-tray-2/
pre-fb132/ keeps the fb128 step files, then the step's layer.png takes the fb132 copy as a new inode.

usage: HD_SCRATCH=... python3 publish_h0_key_tray.py [--dry]
"""
from __future__ import annotations

import copy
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
SCR = os.environ['HD_SCRATCH']
DATE = '2026-12-23'
OUT = P1.OUT
PDIR = P1.PDIR
FRAME, SLOT, Z = 'H0', 'key-tray', 30
STEPS = ['d-console', 'v-key-tray-2', 'v-key-tray-3']
QA_P = 'status/qa/fb132-prep-qa.json'
QA_KEY = '1_nordic_H0_key_tray_wheel'
RULING = 'status/design-rulings-fb132-2026-12-23.json 4_nordic_H0_key_tray'
NOTE = 'size exception, w 0.90 of the card (ruling #4, FB132)'
STATUS = f"QA-passed ({QA_P} items.{QA_KEY}); HD_PUBLIC=0 only (rule 7)"
COPIES = os.path.join(SCR, 'fb132', 'H0-key-tray')
EXPECT = {  # the files QA passed (fb132-prep-qa layers.<step>.file and the halo_scan record)
    ('d-console', 'layer.png'): '69cd8ad359ee824061e48b575a163426e057d7480cd85fb93948d21a8a1405cf',
    ('v-key-tray-2', 'layer.png'): 'd4c7c1d537535acfc068a93e18be6e365b8da8e70efdf2f5d3f005136b353d7a',
    ('v-key-tray-3', 'layer.png'): 'a098b37d955c5b7df80eb5d3b9fe3184f61ab6cb25f2db820fccda94a2fb4c76',
}
NOT_THIS = '5bebdc94c02be691c40a6c6f71a90926cdacad6b0b68f5a2c541c2ae7812c203'  # the unfixed fb128 v-key-tray-2 layer
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def bbox(a):
    ys, xs = np.nonzero(a)
    return [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]


def main():
    dry = '--dry' in sys.argv
    q = json.load(open(os.path.join(REPO, QA_P)))['items'][QA_KEY]
    if q['verdict'] != 'PASS':
        raise SystemExit('QA item 1 is not PASS')
    for s in STEPS:
        if not q['layers'][s]['verdict'].startswith('PASS'):
            raise SystemExit(f'{s}: QA verdict not PASS')
    if q['rnd2']['verdict'] != 'PASS':
        raise SystemExit('RND2 not PASS')
    for (s, fn), h in EXPECT.items():
        if sha(os.path.join(COPIES, s, fn)) != h:
            raise SystemExit(f'{s}/{fn}: sha256 differs from the QA copy')
    if sha(os.path.join(COPIES, 'v-key-tray-2', 'layer.png')) == NOT_THIS:
        raise SystemExit('v-key-tray-2 is the unfixed fb128 file')
    c = W.load_cfg(os.path.join(SCR, 'fb128', FRAME, 'cfg.json'))
    gates = json.load(open(os.path.join(SCR, 'fb128', FRAME, 'gates.json')))['steps']
    man_p = os.path.join(REPO, OUT, f'manifest-wheels-fb128-{FRAME}.json')
    man = copy.deepcopy(json.load(open(man_p)))
    if SLOT in man['wheels'] or any(r['slot'] == SLOT for r in man['layers']):
        raise SystemExit(f'{SLOT}: already in the manifest')
    rel_in = lambda p: os.path.relpath(os.path.join(REPO, p), os.path.join(REPO, OUT))
    copies, entries, sets = [], [], {}
    for i, sid in enumerate(STEPS):
        st = c['steps'][sid]
        if st['slot'] != SLOT or st['kind'] != ('default' if i == 0 else 'option'):
            raise SystemExit(f'{sid}: slot / kind mismatch')
        if gates[sid].get('rnd2_changed_outside') != 0:
            raise SystemExit(f'{sid}: RND2 not 0')
        prod = st['product']
        out = {}
        for kind, fn in (('layers', 'layer.png'), ('shadows', 'shadow.png')):
            rel = f'{OUT}/{kind}/{FRAME}/{SLOT}/{prod}.png'
            if os.path.exists(os.path.join(REPO, rel)):
                raise SystemExit(f'{rel} exists: new files only')
            copies.append((os.path.join(COPIES, sid, fn), rel))
            out[kind] = rel
        L = cv2.imread(os.path.join(COPIES, sid, 'layer.png'), -1)
        S = cv2.imread(os.path.join(COPIES, sid, 'shadow.png'), -1)
        a = L[..., 3] > 0
        pr = f'{PDIR}/{FRAME}-{sid}.json'
        pr = pr if os.path.exists(os.path.join(REPO, pr)) else None
        g = gates[sid]
        reg = None
        rp = os.path.join(SCR, 'fb128', FRAME, sid, 'rec.json')
        if os.path.exists(rp):
            rec = json.load(open(rp))
            reg = rec.get('register') if isinstance(rec, dict) else None
        ql = q['layers'][sid]
        e = dict(step=sid, slot=SLOT, product=prod, card=P1.card_file(prod), layer=rel_in(out['layers']), shadow=rel_in(out['shadows']),
                 studio=P1.studio_of(st, sid), prompt_record=pr,
                 source='nano-banana-2 2K crop edit, registered, cut and finished in code (scripts/render/wheel_fb128*.py, fb128_r3/, fb128_r5/)'
                        + ('; FB132 halo_scan fix: a 27 px frame line at row 986 made transparent (no other pixel differs)' if sid == 'v-key-tray-2' else ''),
                 alpha_px=int(a.sum()), shadow_px=int((S < 255).sum()), bbox_px=bbox(a),
                 rnd2=dict(changed_outside=0, note=f'{QA_P} items.{QA_KEY}.rnd2: 12 combinations, 0'),
                 registration={k: reg.get(k) for k in ('method', 'inliers', 'median_residual_px', 'unchanged_share')} if reg else None,
                 pasted={k: (g.get('pasted') or {}).get(k) for k in ('score', 'fails', 'edge_rows_x1', 'shadow_rows_x1', 'sharp_ratio', 'grain_ratio')},
                 pixcheck={k: x for k, x in (g.get('pixcheck') or {}).items() if not k.endswith('_detail')} or None,
                 qa=dict(verdict=ql['verdict'], note=f'{QA_P} items.{QA_KEY}.layers.{sid}: ' + ql['fidelity']),
                 sha256=EXPECT[(sid, 'layer.png')], light=None, default=(i == 0))
        if i == 0:
            e.update(note=NOTE, size_exception=dict(w_of_card=0.90, ruling=RULING, page='the page states 24.5 x 12 x 2'),
                     source="the frame's default row of this manifest")
        sets[prod] = e
        for kind, rel in out.items():
            tag = '' if kind == 'layers' else '-shadow'
            desc = 'layer RGBA (straight alpha)' if kind == 'layers' else 'shadow (L, multiply)'
            entries.append(dict(id=f'fb132-nordic-hall-{FRAME}-{SLOT}-{prod}{tag}', path=rel,
                                kind=f'{SLOT} {"default" if i == 0 else "wheel option"} {desc}, FB128 (published FB132)',
                                room='hall', style='nordic', slot=SLOT, created=DATE,
                                model='nano-banana-2 2K i2i + code cut' + (' + FB132 halo_scan fix' if sid == 'v-key-tray-2' else '') if kind == 'layers' else 'code',
                                tokens=0, status=STATUS, prompts=pr, **({'note': NOTE} if i == 0 else {})))
    d = sets[next(iter(sets))]
    row = dict(slot=SLOT, product=d['product'], step='d-console', z=Z, shadow_z=Z - 1, layer=d['layer'], shadow=d['shadow'],
               blend='layer: straight alpha over; shadow: multiply, under the layer', card=d['card'], rnd2=d['rnd2'],
               pasted={k: d['pasted'].get(k) for k in ('score', 'fails', 'sharp_ratio', 'grain_ratio')},
               qa=f'{QA_P} items.{QA_KEY}.layers.d-console: PASS (with the size exception)', note=NOTE,
               size_exception=d['size_exception'])
    w = dict(slot=SLOT, z=Z, shadow_z=Z - 1, default=d['product'], order=list(sets), sets=sets, note=NOTE + ' on the default d-console')
    man['layers'] = sorted(man['layers'] + [row], key=lambda x: x['z'])
    man['wheels'][SLOT] = w
    man[SLOT] = dict(wheel=w)
    man['wheels_fb132'] = dict(
        date=DATE, brief='manager FB132 ($0): publish the H0 key-tray wheel', qa=f'{QA_P} items.{QA_KEY}', ruling=RULING, status=STATUS,
        previous='git history of this file', tool='scripts/render/fb132/publish_h0_key_tray.py', repocheck='scripts/render/fb128_r4/repocheck4.py',
        added={SLOT: STEPS}, source='$HD_SCRATCH/fb132/H0-key-tray/<step>/ (the QA copies)',
        notes=[NOTE + ' on the d-console row', 'v-key-tray-2 is the FB132 halo_scan fix (sha256 d4c7c1d5...), not the fb128 file (5bebdc94...)',
               'known low: FB128-R5-2e (v-key-tray-2 base pocket) stays in status/backlog-low.md'],
        kept_out=['basket (owner, design-rulings-fb132 8)'])
    if 'wheels_fb128_r6' in man:
        ko = man['wheels_fb128_r6'].get('kept_out') or []
        man['wheels_fb128_r6']['kept_out_now'] = [k for k in ko if not k.startswith('the key-tray wheel')]
    print(json.dumps(dict(copies=[r for _, r in copies], layers=[(x['slot'], x['z']) for x in man['layers']],
                          wheels={k: v['order'] for k, v in man['wheels'].items()}), indent=1))
    if dry:
        return
    for src, rel in copies:
        dst = os.path.join(REPO, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        if sha(dst) != sha(src):
            raise SystemExit(f'{rel}: copy differs')
    # the scratch twin for repocheck4 (fb128/H0/<step>/layer.png = the file QA saw)
    sd = os.path.join(SCR, 'fb128', FRAME, 'v-key-tray-2')
    pre = os.path.join(sd, 'pre-fb132')
    if not os.path.exists(pre):
        os.makedirs(pre)
        for fn in ('layer.png', 'shadow.png'):
            shutil.copy2(os.path.join(sd, fn), os.path.join(pre, fn))
    tmp = os.path.join(sd, 'layer.png.fb132tmp')
    shutil.copyfile(os.path.join(COPIES, 'v-key-tray-2', 'layer.png'), tmp)
    os.replace(tmp, os.path.join(sd, 'layer.png'))
    json.dump(man, open(man_p, 'w'), indent=1, ensure_ascii=False)
    AMp = os.path.join(REPO, 'assets/manifest.json')
    AM = json.load(open(AMp))
    have = {a.get('id'): n for n, a in enumerate(AM['assets'])}
    mid = f'fb128-nordic-hall-{FRAME}-manifest-wheels'
    if mid not in have:
        raise SystemExit(f'{mid}: no manifest row')
    AM['assets'][have[mid]].update(updated=DATE, sha256=sha(man_p), bytes=os.path.getsize(man_p))
    for e in entries:
        if e['id'] in have:
            raise SystemExit(f'asset id {e["id"]} exists')
        p = os.path.join(REPO, e['path'])
        e.update(sha256=sha(p), bytes=os.path.getsize(p))
        AM['assets'].append(e)
    json.dump(AM, open(AMp, 'w'), indent=1, ensure_ascii=False)
    print('published', os.path.relpath(man_p, REPO), 'wheels', list(man['wheels']), 'asset rows', len(entries), '+ manifest row')


if __name__ == '__main__':
    main()
