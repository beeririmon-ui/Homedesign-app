"""pixall.py <out.jsonl>: pixcheck.py on every still of this batch in the manifest (post.round 'stills...') whose card has supplier photos in scratch."""
import json, subprocess, sys, os
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import REPO, ST  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
m = json.load(open(f'{REPO}/assets/renders/wheel-studio/warm-modern/manifest.json'))
out = open(sys.argv[1], 'w')
for e in m['variants']:
    if not str(e.get('post', {}).get('round', '')).startswith('stills'): continue
    for p in e['products'][:1]:
        cid = p['card_id']
        if not os.path.isdir(f'{ST}/sup/{cid}'): out.write(json.dumps(dict(variant=e['variant'], card=cid, verdict='no photos in scratch')) + '\n'); continue
        r = subprocess.run(['python3.12', '-I', '-B', _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), 'pixcheck.py'), f"{REPO}/{e['png']}", cid], capture_output=True, text=True)
        d = json.loads(r.stdout or '{}') if r.stdout else dict(err=r.stderr[-300:])
        d.update(variant=e['variant'], room=e['room'], slot=e['slot']); out.write(json.dumps(d) + '\n'); out.flush()
