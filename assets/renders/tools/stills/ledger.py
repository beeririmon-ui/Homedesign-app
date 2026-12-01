"""ledger.py add <key> <room> <slot> <model> <tokens> <pid> [why] | verdict <key> <text> | total : the spend in assets/prompts/wm-stills-2026-11-28/jobs.json"""
import json, sys
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import REPO  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
F = _o.environ.get('HD_JOBS') or _o.path.join(REPO, 'assets/prompts/wm-stills-2026-11-28/jobs.json')   # HD_JOBS: another round's ledger
j = json.load(open(F)); a = sys.argv[1:]
if a[0] == 'add':
    r = dict(key=a[1], room=a[2], slot=a[3], model=a[4], tokens=int(a[5]), pid=a[6], date=__import__('datetime').date.today().isoformat())
    if len(a) > 7: r['why'] = a[7]
    j['jobs'].append(r)
elif a[0] == 'verdict':
    for x in j['jobs']:
        if x.get('key') == a[1]: x['verdict'] = a[2]
j['tokens_total'] = sum(x.get('tokens', 0) for x in j['jobs'])
br = {}
for x in j['jobs']: br[x['room']] = br.get(x['room'], 0) + x.get('tokens', 0)
j['by_room'] = br
json.dump(j, open(F, 'w'), indent=1, ensure_ascii=False)
print(j['tokens_total'], br)
