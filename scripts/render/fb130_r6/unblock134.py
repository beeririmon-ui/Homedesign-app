"""unblock134.py: FB130 round 6. After publish134.py and a clean repocheck132 K-girl (0 px outside the union, every file
identical to its QA-seen scratch twin), set wheels.bedding.blocks_public = false on the K-girl review manifest, with a note
(status/qa/fb130-wheels-qa.json round5.blocks_public). Runs repocheck132 itself and refuses on any failure. HD_PUBLIC stays 0.

usage: HD_SCRATCH=... python3 unblock134.py
"""
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = 'assets/renders/girl/nordic/fb130-2026-12-20'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()

r = subprocess.run([sys.executable, os.path.join(os.path.dirname(HERE), 'fb130_r4/repocheck132.py'), 'K-girl'],
                   capture_output=True, text=True)
out = r.stdout.strip()
print(out)
if r.returncode or 'changed outside union 0 |' not in out or 'all identical to the QA-seen scratch' not in out:
    raise SystemExit('repocheck132 not clean: blocks_public unchanged')
man_p = os.path.join(REPO, OUT, 'manifest-wheels-fb130-K-girl.json')
man = json.load(open(man_p))
w = man['wheels']['bedding']
s = w['sets']['bedding-cj-stripe-cotton-single-set-light-brown']
if not s['layer'].endswith('-r3.png') or s.get('scratch') != 'r5':
    raise SystemExit('v-bedding-2 set not the round-5 file')
w['blocks_public'] = False
note = dict(w.get('note') or {})
note['blocks_public'] = False
note.pop('blocks_public_still', None)
note['unblocked'] = dict(date='2026-12-20', by='render-agent (FB130 round 6)',
                         why='QA round 5 PASS (R4-K1 closed): both sets now read whole alone (d-bedding -r3, v-bedding-2 -r3); '
                             'status/qa/fb130-wheels-qa.json round5.blocks_public conditions 1-3 met',
                         repocheck='repocheck132 K-girl: ' + out,
                         scope='review manifest only: HD_PUBLIC stays 0; HD_PUBLIC=1 needs the full milestone audit (EFF1.2)')
w['note'] = note
man['bedding'] = dict(wheel=w)
man['wheels_fb130']['round6']['blocks_public'] = 'wheels.bedding.blocks_public: true -> false (unblock134.py, after repocheck132)'
json.dump(man, open(man_p, 'w'), indent=1, ensure_ascii=False)
AMp = os.path.join(REPO, 'assets/manifest.json')
AM = json.load(open(AMp))
for a in AM['assets']:
    if a.get('id') == 'fb130-nordic-girl-K-girl-manifest-wheels':
        a.update(sha256=sha(man_p), bytes=os.path.getsize(man_p),
                 note='round 6: v-bedding-2 set replaced by the -r3 file (publish134.py); bedding blocks_public false (unblock134.py)')
json.dump(AM, open(AMp, 'w'), indent=1, ensure_ascii=False)
print('bedding blocks_public -> false')
