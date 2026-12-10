"""publish_fix1_m0b.py (stage 5, 0 tokens): copy the changed / new layers of s5/out to the repo as *-fix1.png, the fix1 frames and sheets,
write manifest-m0b-split-fix1.json (every path checked to exist), pix-m0b-fix1.json, checks-m0b-fix1.json and the prompt record; git add only."""
import os, json, shutil, subprocess
SP = '/tmp/claude-0/-home-user-homedesign-app/1b393486-20a3-508a-a0b0-d78a98b7d2b6/scratchpad/m0-b'; S5 = f'{SP}/s5'
REPO = '/home/user/homedesign-app'; R = f'{REPO}/assets/renders/living-room/boho/m0b-2026-12-09'
ck = json.load(open(f'{S5}/checks-fix1.json')); ch = ck['changed_vs_repo']; pix = json.load(open(f'{S5}/pix/results.json'))
assert not pix.get('flagged'), 'pix flagged: stop'
assert ck['split']['rnd2_max_diff_outside_union40'] == [0, 0], 'RND2 not 0'
fx = lambda rel: rel[:-4] + '-fix1' + rel[-4:]
added = []
def cp(src, rel):
    dst = f'{R}/{rel}'; os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst); added.append(dst)
for rel in sorted(ch): cp(f'{S5}/out/{rel}', fx(rel))
for f in ('default-frame-m0b-fix1.png', 'default-frame-m0b-internal-fix1.png', 'qa-sheet-m0b-fix1.jpg', 'owner-sheet-m0b-fix1.jpg'): cp(f'{S5}/final/{f}', f)
cp(f'{S5}/tools/reg_fix1.py', 'tools/reg_fix1_m0b.py')
sp = json.load(open(f'{S5}/split-part.json')); mp = lambda p: fx(p) if p in ch else p
for e in sp['layers']:
    e['layer'] = mp(e['layer'])
    if 'shadow' in e: e['shadow'] = mp(e['shadow'])
for e in sp['lights']: e['light'] = mp(e['light'])
mv = json.load(open(f'{S5}/move.json'))
man = dict(frame='M0-B', round='fix1 (2026-12-10)', base=mp('plate-PB2.png'), hero=mp('hero-HB.png'),
           frames=dict(public_default='default-frame-m0b-fix1.png', internal_default='default-frame-m0b-internal-fix1.png', owner_sheet='owner-sheet-m0b-fix1.jpg', qa_sheet='qa-sheet-m0b-fix1.jpg'),
           layers=sp['layers'], lights=sp['lights'], checks=ck['split'], ghosts=ck['ghosts'], runner_to_candles_cm=mv['gaps_cm_v123'],
           notes=['the table under the runner is the registered empty-table edit (pid b2a964d0-65d3-4284-a8ab-469900e4bef2), in the fixed layer for every variant',
                  'runner v2 and v3 are in the repo for the first time (fix1)', 'candle holders not moved: clearance logged as M0B-L5'])
paths = [man['base'], man['hero']] + list(man['frames'].values()) + [e['layer'] for e in man['layers']] + [e['shadow'] for e in man['layers'] if 'shadow' in e] + [e['light'] for e in man['lights']]
missing = [p for p in paths if not os.path.exists(f'{R}/{p}')]; assert not missing, missing
json.dump(man, open(f'{R}/manifest-m0b-split-fix1.json', 'w'), indent=1); added.append(f'{R}/manifest-m0b-split-fix1.json')
json.dump(pix, open(f'{R}/pix-m0b-fix1.json', 'w'), indent=1); json.dump(ck, open(f'{R}/checks-m0b-fix1.json', 'w'), indent=1); added += [f'{R}/pix-m0b-fix1.json', f'{R}/checks-m0b-fix1.json']
pr = f'{REPO}/assets/prompts/styles-hero-2026-12-03/boho-m0b-table-empty-fix1.json'
json.dump(dict(asset='boho M0-B empty table under the runner (fix1)', model='nano-banana-2', type='image-to-image', resolution='2K', aspect_ratio='16:9', seed=None,
               idempotency_key='boho-m0b-table-empty-fix1-20261209', pid='b2a964d0-65d3-4284-a8ab-469900e4bef2', tokens=400, supplier_images='none',
               input=json.load(open(f'{S5}/crop.json')), registration=json.load(open(f'{S5}/reg.json')), prompt=open(f'{SP}/prompts/table-empty-fix1.txt').read().strip()),
          open(pr, 'w'), indent=1); added.append(pr)
added += [f'{R}/tools/{t}' for t in ('prep_fix1_m0b.py', 'split_fix1_m0b.py', 'check_fix1_m0b.py', 'pix_fix1_m0b.py', 'publish_fix1_m0b.py')]
added.append(f'{REPO}/assets/prompts/styles-hero-2026-12-03/jobs.json')
subprocess.run(['git', '-C', REPO, 'add', '--'] + added, check=True)
print(len(added), 'files added;', len(ch), 'changed layers as -fix1;', 'manifest paths', len(paths), 'all exist')
