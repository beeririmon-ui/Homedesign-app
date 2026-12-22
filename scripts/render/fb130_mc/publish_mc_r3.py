"""publish_mc_r3.py: FB130 modern-country master, FB-R1 part A2. Publish exactly status/qa/fb130-mc-master-qa.json
round3.publishable_now, HD_PUBLIC=0 only (rule 7), as NEW review manifests beside the round-2 ones:
assets/renders/master/modern-country/fb130-2026-12-20/manifest-wheels-fb130-r3-<frame>.json.

The new manifest = the current round-2 manifest of the frame (with the FB-R1 halo -h1 repoints, scripts/render/halo_sweep/
publish_h1.py) +
  MB0: d-throw r3 as a new default row (z 30, the cut-order rule); the d-bedding row stays on the -h1 file, which IS
       d-bedding r3 (sha256 f8dd327e..., checked; its scratch twin becomes r3); the bedding wheel d-bedding r3 (default,
       the row) + v-bedding-2 r2 (round-2 PASS, offered now that d-throw passes);
  MB1: d-throw r3 replaces the published r2 layer (new -r3 file; the shadow is byte-identical to the r2 shadow and is reused).
Only new files are written. The round-1 and round-2 manifests are not touched. Old layer rows in assets/manifest.json that are
replaced (MB1 d-throw r2) are marked superseded.

usage: HD_SCRATCH=... python3 publish_mc_r3.py <MB0|MB1> [--dry]
"""
from __future__ import annotations

import copy
import hashlib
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
STATUS = f"QA-passed ({QA_P} round3.publishable_now); HD_PUBLIC=0 only (rule 7)"
STATUS2 = f"QA-passed ({QA_P} round2.layers, offered per round3.publishable_now); HD_PUBLIC=0 only (rule 7)"
OUT = 'assets/renders/master/modern-country/fb130-2026-12-20'
D_BED_R3 = 'f8dd327e11c41836d984c1df6b1ba1cb4065553bdca57f96b5a77028f69eb408'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
BLEND = 'layer: straight alpha over; shadow: multiply, under the layer'


def main():
    fr = sys.argv[1]
    dry = '--dry' in sys.argv
    scr = os.path.join(W.SCR, 'fb130/master-mc', fr)
    c = W.load_cfg(os.path.join(scr, 'cfg.json'))
    qa = json.load(open(os.path.join(REPO, QA_P)))
    q3 = qa['round3']
    fw = json.load(open(os.path.join(REPO, 'status/fb130-wheels.json')))['modern_country_master']
    r3sha = fw['round3']['partB']['steps']
    r2sha = fw['round2']['partB']['steps']
    status = fw['frames'][fr]['steps']
    g3 = json.load(open(os.path.join(scr, 'gates.r3.json')))['steps']
    base_p = os.path.join(REPO, OUT, f'manifest-wheels-fb130-r2-{fr}.json')
    man_p = os.path.join(REPO, OUT, f'manifest-wheels-fb130-r3-{fr}.json')
    if os.path.exists(man_p):
        raise SystemExit(f'{man_p} exists: new files only')
    man = copy.deepcopy(json.load(open(base_p)))
    O = os.path.join(REPO, OUT)
    rel_in = lambda p: os.path.relpath(os.path.join(REPO, p), O)
    z_of = {}
    for k in W.order(c):
        z_of.setdefault(c['steps'][k]['slot'], 10 * (len(z_of) + 1))
    for s in ('d-throw', 'd-bedding') if fr == 'MB0' else ('d-throw',):
        if q3['layers'][fr][s]['verdict'] != 'PASS':
            raise SystemExit(f'{fr} {s}: round3 not PASS')
        if g3[s]['rnd2_changed_outside'] != 0:
            raise SystemExit(f'{fr} {s}: RND2 not 0')
        for fn, h in r3sha[f'{fr} {s}']['sha256'].items():
            if sha(os.path.join(W.sdir(c, s), 'r3', fn)) != h:
                raise SystemExit(f'{fr} {s}/r3/{fn}: sha differs from round3.partB')
    entries, superseded, copies = [], [], []

    def new_file(kind, slot, prod, suf, src):
        rel = f'{OUT}/{kind}/{fr}/{slot}/{prod}{suf}.png'
        if os.path.exists(os.path.join(REPO, rel)):
            raise SystemExit(f'{rel} exists: new files only')
        copies.append((src, rel))
        return rel

    def asset(rel, slot, role, kind, status, pr, round_):
        tag = '' if kind == 'layers' else '-shadow'
        desc = 'layer RGBA (straight alpha)' if kind == 'layers' else 'shadow (L, multiply)'
        prod = os.path.basename(rel)[:-4]
        return dict(id=f'fb130-{c["style"]}-{c["room"]}-{fr}-{slot}-{prod}{tag}', path=rel,
                    kind=f'{slot} {role} {desc}, FB130 {round_}', room=c['room'], style=c['style'], slot=slot, created=DATE,
                    model='nano-banana-2 2K i2i + code cut' if kind == 'layers' else 'code', tokens=0, status=status,
                    prompts=pr)

    added = {}
    if fr == 'MB0':
        # d-throw r3: new default row
        s = 'd-throw'
        st = c['steps'][s]
        slot, prod = st['slot'], st['product']
        if any(r['slot'] == slot for r in man['layers']) or slot in man['wheels']:
            raise SystemExit('MB0 throw: a row / wheel exists already')
        d = os.path.join(W.sdir(c, s), 'r3')
        lr = new_file('layers', slot, prod, '-r3', os.path.join(d, 'layer.png'))
        sr = new_file('shadows', slot, prod, '-r3', os.path.join(d, 'shadow.png'))
        pr = status[s].get('prompt_record')
        entries += [asset(lr, slot, 'default', 'layers', STATUS, pr, 'round 3'), asset(sr, slot, 'default', 'shadows', STATUS, pr, 'round 3')]
        L = cv2.imread(os.path.join(d, 'layer.png'), -1)
        S = cv2.imread(os.path.join(d, 'shadow.png'), -1)
        man['layers'].append(dict(slot=slot, product=prod, step=s, z=z_of[slot], shadow_z=z_of[slot] - 1, layer=rel_in(lr),
                                  shadow=rel_in(sr), scratch='r3', atlas=P0.atlas_entry(L, S), blend=BLEND, card=P1.card_file(prod),
                                  rnd2=dict(changed_outside=0), pasted=r3sha[f'{fr} {s}']['pasted'],
                                  qa=f'{QA_P} round3.layers.MB0.d-throw: PASS', prompt_record=pr,
                                  source='round-2 file + round-3 $0 fix (fix_mc3.py drop_islands: the 1-px bbox frame dropped)'))
        man['layers'].sort(key=lambda r: r['z'])
        added['rows'] = ['d-throw r3']
        # d-bedding: the row is the -h1 file = d-bedding r3
        row = next(r for r in man['layers'] if r['step'] == 'd-bedding')
        if sha(os.path.join(O, row['layer'])) != D_BED_R3:
            raise SystemExit('MB0 d-bedding row is not the r3 file')
        if sha(os.path.join(O, row['shadow'])) != r3sha['MB0 d-bedding']['sha256']['shadow.png']:
            raise SystemExit('MB0 d-bedding shadow is not the r3 shadow')
        row['scratch'] = 'r3'
        row['round3'] = ('d-bedding r3 (round3 PASS) = this -h1 file, byte-identical (one replacement serves the halo sweep '
                         'and round 3); scratch twin r3')
        added['replaced'] = ['d-bedding r2 -> r3 (the -h1 file, published in FB-R1 A1)']
        # bedding wheel: d-bedding r3 + v-bedding-2 r2
        o = 'v-bedding-2'
        if qa['round2']['layers']['MB0'][o]['verdict'] != 'PASS' or q3['layers']['MB0']['bedding_wheel']['verdict'][:4] != 'PASS':
            raise SystemExit('MB0 v-bedding-2 / bedding wheel not PASS')
        do = os.path.join(W.sdir(c, o), 'r2')
        for fn, h in r2sha['MB0 v-bedding-2']['sha256'].items():
            if sha(os.path.join(do, fn)) != h:
                raise SystemExit(f'MB0 v-bedding-2/r2/{fn}: sha differs from round2.partB')
        so = c['steps'][o]
        op = so['product']
        olr = new_file('layers', 'bedding', op, '-r2', os.path.join(do, 'layer.png'))
        osr = new_file('shadows', 'bedding', op, '-r2', os.path.join(do, 'shadow.png'))
        opr = status[o].get('prompt_record')
        entries += [asset(olr, 'bedding', 'wheel option', 'layers', STATUS2, opr, 'round 2'),
                    asset(osr, 'bedding', 'wheel option', 'shadows', STATUS2, opr, 'round 2')]
        Lo = cv2.imread(os.path.join(do, 'layer.png'), -1)
        So = cv2.imread(os.path.join(do, 'shadow.png'), -1)
        Ld = cv2.imread(os.path.join(O, row['layer']), -1)
        Sd = cv2.imread(os.path.join(O, row['shadow']), -1)
        g2 = json.load(open(os.path.join(scr, 'gates.r2.json')))['steps']
        ref = (status[o].get('refs') or [None])[0]
        sets = {
            row['product']: dict(step='d-bedding', slot='bedding', product=row['product'], card=P1.card_file(row['product']),
                                 layer=row['layer'], shadow=row['shadow'], scratch='r3', default=True,
                                 studio=(status['d-bedding'].get('refs') or [None])[0], prompt_record=status['d-bedding'].get('prompt_record'),
                                 source="the frame's default row of this manifest (d-bedding r3 = the -h1 file)",
                                 alpha_px=int((Ld[..., 3] > 0).sum()), shadow_px=int((Sd < 255).sum()), bbox_px=g3['d-bedding']['bbox_px'],
                                 rnd2=dict(changed_outside=0), qa=q3['layers']['MB0']['d-bedding'], atlas=row.get('atlas'), light=None),
            op: dict(step=o, slot='bedding', product=op, card=P1.card_file(op), layer=rel_in(olr), shadow=rel_in(osr), scratch='r2',
                     default=False, studio=ref, prompt_record=opr,
                     source='nano-banana-2 2K edit, registered, cut and finished in code; round-2 $0 code fixes (fix_mc2.py, post_r2.json)',
                     alpha_px=int((Lo[..., 3] > 0).sum()), shadow_px=int((So < 255).sum()), bbox_px=g3[o]['bbox_px'],
                     rnd2=dict(changed_outside=g3[o]['rnd2_changed_outside'], note='gates.r3.json with d-throw r3; QA round3 bed-group combos 26/26 zero'),
                     pasted={k: (g2[o].get('pasted') or {}).get(k) for k in ('score', 'fails', 'sharp_ratio', 'grain_ratio')},
                     qa=dict(verdict='PASS', note=f"{QA_P} round2.layers.MB0.v-bedding-2 + round3.layers.MB0.bedding_wheel: "
                             + q3['layers']['MB0']['bedding_wheel']['note']),
                     atlas=P0.atlas_entry(Lo, So), light=None)}
        w = dict(slot='bedding', z=row['z'], shadow_z=row['shadow_z'], default=row['product'], order=list(sets), sets=sets,
                 note='a half wheel (2 options, room-wheel 8); the third waits (status/fb130-wheels.json modern_country_master.waiting). '
                      'Under the throw and the pillowcases rows (bed group): combinations checked by repocheck_mc --r3')
        man['wheels']['bedding'] = w
        man['bedding'] = dict(wheel=w)
        added['wheels'] = {'bedding': ['d-bedding r3', 'v-bedding-2 r2']}
    else:
        s = 'd-throw'
        row = next(r for r in man['layers'] if r['step'] == s)
        d = os.path.join(W.sdir(c, s), 'r3')
        if sha(os.path.join(O, row['shadow'])) != sha(os.path.join(d, 'shadow.png')):
            raise SystemExit('MB1 d-throw: the r3 shadow differs from the published r2 shadow')
        old = os.path.relpath(os.path.join(O, row['layer']), REPO)
        lr = new_file('layers', row['slot'], row['product'], '-r3', os.path.join(d, 'layer.png'))
        pr = status[s].get('prompt_record')
        entries.append(asset(lr, row['slot'], 'default', 'layers', STATUS, pr, 'round 3'))
        superseded.append((old, entries[-1]['id']))
        L = cv2.imread(os.path.join(d, 'layer.png'), -1)
        S = cv2.imread(os.path.join(d, 'shadow.png'), -1)
        row.update(layer=rel_in(lr), scratch='r3', atlas=P0.atlas_entry(L, S),
                   round3=dict(previous_layer=os.path.relpath(os.path.join(REPO, old), O), qa=f'{QA_P} round3.layers.MB1.d-throw: PASS',
                               note='round-3 $0 fix (fix_mc3.py drop_carried: the carried default-linen wedge and 1-px seam at '
                                    'the far-left tip dropped); shadow unchanged (same file)'))
        added['replaced'] = ['d-throw r2 -> r3']
    all_steps = {r['step'] for r in man['layers']} | {x['step'] for w in man['wheels'].values() for x in w['sets'].values()}
    man['id'] = f'{c["style"]}-{c["room"]}-{fr}-wheels-fb130-r3'
    man['status'] = STATUS
    man['wheels_fb130_r3'] = dict(
        date=DATE, brief='manager FB-R1 part A2 ($0): publish exactly round3.publishable_now', qa=f'{QA_P} round3.publishable_now',
        status=STATUS, previous=os.path.basename(base_p), tool='scripts/render/fb130_mc/publish_mc_r3.py',
        repocheck='scripts/render/fb130_mc/repocheck_mc.py --r3', added=added,
        kept_out=sorted(k for k in c['steps'] if k not in all_steps),
        not_now=q3['publishable_now']['not_now'])
    if dry:
        print(json.dumps(dict(layers=[(x['slot'], x['step'], x['z'], x['layer'], x.get('scratch')) for x in man['layers']],
                              wheels={k: v['order'] for k, v in man['wheels'].items()}, copies=[r for _, r in copies],
                              kept_out=man['wheels_fb130_r3']['kept_out']), indent=1))
        return
    for src, rel in copies:
        dst = os.path.join(REPO, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        if sha(dst) != sha(src):
            raise SystemExit(f'{rel}: copy differs')
    for e in entries:
        p = os.path.join(REPO, e['path'])
        e.update(sha256=sha(p), bytes=os.path.getsize(p))
    json.dump(man, open(man_p, 'w'), indent=1, ensure_ascii=False)
    entries.append(dict(id=f'fb130-{c["style"]}-{c["room"]}-{fr}-manifest-wheels-r3', path=os.path.relpath(man_p, REPO),
                        kind='layers + wheels review manifest (FB130 round 3 additions)', room=c['room'], style=c['style'],
                        created=DATE, model='code', tokens=0, status=STATUS, sha256=sha(man_p), bytes=os.path.getsize(man_p)))
    AMp = os.path.join(REPO, 'assets/manifest.json')
    AM = json.load(open(AMp))
    have = {a.get('id') for a in AM['assets']}
    for e in entries:
        if e['id'] in have:
            raise SystemExit(f'asset id {e["id"]} exists')
        AM['assets'].append(e)
    for old, by in superseded:
        rows = [a for a in AM['assets'] if a.get('path') == old]
        if len(rows) != 1:
            raise SystemExit(f'{old}: {len(rows)} asset rows')
        rows[0]['status'] = f'superseded 2026-12-20 by {by} (FB130 round 3); kept for rollback; was: ' + str(rows[0].get('status'))
        rows[0]['superseded_by'] = by
    json.dump(AM, open(AMp, 'w'), indent=1, ensure_ascii=False)
    print('published', os.path.relpath(man_p, REPO), 'rows', [x['step'] for x in man['layers']], 'wheels',
          {k: v['order'] for k, v in man['wheels'].items()}, 'asset entries', len(entries))


if __name__ == '__main__':
    main()
