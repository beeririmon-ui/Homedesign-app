"""publish134.py: FB130 round 6. Publish status/qa/fb130-wheels-qa.json round5.publishable_now, HD_PUBLIC=0 only (rule 7):
K-girl v-bedding-2-r5 as a new file (layers|shadows/K-girl/bedding/<product>-r3.png; the round-1 file is not overwritten),
replacing the v-bedding-2 set of the bedding wheel (the old set goes to wheels.bedding.superseded, its two asset rows are marked
superseded). The new set has scratch='r5', so fb130_r4/repocheck132.py compares it with <step>/r5/.
Checks: QA round-5 verdict PASS; r5/layer.png sha256 ce81133e..., r5/shadow.png baf83862...; r5 = current scratch; r5 mtimes
before the QA round-5 commit 422661ab; destination paths unused. Does not touch blocks_public (unblock134.py does, after repocheck).

usage: HD_SCRATCH=... python3 publish134.py [--dry]
"""
import hashlib
import json
import os
import shutil
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCR = os.environ['HD_SCRATCH']
DATE = '2026-12-20'
T_QA5 = 1797763968.0  # 422661ab
LAYER_SHA = 'ce81133ec67406dc9e84547428324a09a017a646f9a0a9e274c3461c1e3769fa'
SHADOW_SHA = 'baf838629e681476590aa4a6a5487d39f1d7a3bcb7b48221a0885b6d41d4a9fa'
OUT = 'assets/renders/girl/nordic/fb130-2026-12-20'
STEP, SLOT, PROD, SUF = 'v-bedding-2', 'bedding', 'bedding-cj-stripe-cotton-single-set-light-brown', 'r3'
STATUS = "QA-passed (status/qa/fb130-wheels-qa.json round5.publishable_now); HD_PUBLIC=0 only (rule 7)"
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main():
    dry = '--dry' in sys.argv
    qa = json.load(open(os.path.join(REPO, 'status/qa/fb130-wheels-qa.json')))['round5']
    assert qa['publishable_now']['HD_PUBLIC'] == 0
    q = qa['layers']['K-girl']['v-bedding-2-r5']
    if not q['verdict'].startswith('PASS'):
        raise SystemExit('not a round-5 PASS')
    d = os.path.join(SCR, 'fb130/girl/K-girl', STEP)
    src = {'layers': os.path.join(d, 'r5/layer.png'), 'shadows': os.path.join(d, 'r5/shadow.png')}
    want = {'layers': LAYER_SHA, 'shadows': SHADOW_SHA}
    for k, p in src.items():
        if sha(p) != want[k]:
            raise SystemExit(f'{p}: sha256 != {want[k][:8]}')
        if sha(p) != sha(os.path.join(d, os.path.basename(p))):
            raise SystemExit(f'{p} differs from the current scratch')
        if os.path.getmtime(p) > T_QA5:
            raise SystemExit(f'{p} newer than the QA round-5 commit')
    man_p = os.path.join(REPO, OUT, 'manifest-wheels-fb130-K-girl.json')
    man = json.load(open(man_p))
    w = man['wheels'][SLOT]
    assert man[SLOT]['wheel'] == w
    old = w['sets'][PROD]
    if old['step'] != STEP or old.get('default'):
        raise SystemExit('unexpected v-bedding-2 set')
    rel = {}
    for kind, p in src.items():
        r = f'{kind}/K-girl/{SLOT}/{PROD}-{SUF}.png'
        dst = os.path.join(REPO, OUT, r)
        if os.path.exists(dst):
            raise SystemExit(f'{r} exists: new files only')
        rel[kind] = r
    if dry:
        print(json.dumps(rel, indent=1))
        return
    for kind, r in rel.items():
        shutil.copyfile(src[kind], os.path.join(REPO, OUT, r))
        assert sha(os.path.join(REPO, OUT, r)) == want[kind]
    nset = dict(old, layer=rel['layers'], shadow=rel['shadows'], scratch='r5', round='r6 (round-5 cut)',
                source=old['source'] + '; $0 fixes (fb130_r2..fb130_r5: poly, drop_box, head_clean, seam_restore)',
                qa=q, rnd2=dict(changed_outside=qa['combinations']['rnd2']['K-girl']['outside_union_worst_px']))
    nset.pop('superseded', None)
    w.setdefault('superseded', []).append(dict(old, superseded=dict(
        date=DATE, by=rel['layers'], round='r6',
        why='R3-K1 / R4-K1: the round-1 layer shows the bunny legs and pillow fragments without those rows; replaced by the '
            'round-5 cut QA passed (status/qa/fb130-wheels-qa.json round5 layers.K-girl.v-bedding-2-r5)')))
    w['sets'][PROD] = nset
    note = dict(w.get('note') or {})
    note['replaced'] = list(note.get('replaced', [])) + [f'v-bedding-2 -> {rel["layers"]} (r6)']
    note['replaced_by_pending'] = [p for p in note.get('replaced_by_pending', []) if not p.startswith('v-bedding-2')]
    w['note'] = note
    man[SLOT] = dict(wheel=w)
    man['wheels_fb130']['round6'] = dict(
        date=DATE, qa='status/qa/fb130-wheels-qa.json round5.publishable_now', status=STATUS,
        tool='scripts/render/fb130_r6/publish134.py, unblock134.py', repocheck='scripts/render/fb130_r4/repocheck132.py',
        replaced_sets={STEP: rel['layers']},
        files='new paths only: <kind>/K-girl/bedding/<product>-r3.png (the round-1 file kept); scratch twin <step>/r5/')
    json.dump(man, open(man_p, 'w'), indent=1, ensure_ascii=False)
    AMp = os.path.join(REPO, 'assets/manifest.json')
    AM = json.load(open(AMp))
    ids = {a.get('id') for a in AM['assets']}
    pr = old.get('prompt_record')
    for kind, r in rel.items():
        tag = '' if kind == 'layers' else '-shadow'
        e = dict(id=f'fb130-nordic-girl-K-girl-{SLOT}-{PROD}-{SUF}{tag}', path=f'{OUT}/{r}',
                 kind='bedding wheel option ' + ('layer RGBA (straight alpha)' if kind == 'layers' else 'shadow (L, multiply)')
                      + ', FB130 round-5 cut',
                 room='girl', style='nordic', slot=SLOT, created=DATE,
                 model='nano-banana-2 2K i2i + code cut' if kind == 'layers' else 'code', tokens=0, status=STATUS,
                 prompts=pr, sha256=want[kind], bytes=os.path.getsize(os.path.join(REPO, OUT, r)))
        if e['id'] in ids:
            raise SystemExit(f'asset id {e["id"]} exists')
        AM['assets'].append(e)
    oldp = {f'{OUT}/{old["layer"]}': f'{OUT}/{rel["layers"]}', f'{OUT}/{old["shadow"]}': f'{OUT}/{rel["shadows"]}'}
    n = 0
    for a in AM['assets']:
        if a.get('path') in oldp:
            a['superseded'] = dict(date=DATE, round='FB130 r6', by=[oldp[a['path']]],
                                   note='kept in the repo; no longer referenced by the review manifest (wheels.bedding.superseded)')
            a['status'] = 'superseded (FB130 round 6): ' + a.get('status', '')
            n += 1
    if n != 2:
        raise SystemExit(f'superseded asset rows {n} != 2')
    for a in AM['assets']:
        if a.get('id') == 'fb130-nordic-girl-K-girl-manifest-wheels':
            a.update(sha256=sha(man_p), bytes=os.path.getsize(man_p), updated=DATE,
                     note='round 6: v-bedding-2 set replaced by the -r3 file (publish134.py)')
    json.dump(AM, open(AMp, 'w'), indent=1, ensure_ascii=False)
    print('published', rel, 'superseded asset rows', n)


if __name__ == '__main__':
    main()
