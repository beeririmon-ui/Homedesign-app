"""ledger.py: the round's spend (scratch copy; the final jobs file goes to the repo). add '<json>' | sum"""
import json, sys, os
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import WR  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
P = os.path.join(WR, 'jobs.json')
if os.path.exists(P):
    d = json.load(open(P))
elif os.environ.get('HD_CAP'):
    d = dict(cap=int(os.environ['HD_CAP']), jobs=[])
else:
    raise SystemExit(f'ledger: no {P}; start a round with HD_CAP=<the cap the owner approved>')
if sys.argv[1] == 'add':
    for j in json.loads(sys.argv[2]) if sys.argv[2].startswith('[') else [json.loads(sys.argv[2])]:
        d['jobs'].append(j)
    json.dump(d, open(P, 'w'), indent=1, ensure_ascii=False)
t = sum(j.get('tokens', 0) for j in d['jobs'])
by = {}
for j in d['jobs']:
    by[j.get('room', '?')] = by.get(j.get('room', '?'), 0) + j.get('tokens', 0)
bb = {}
for j in d['jobs']:
    if j.get('budget'):
        bb[j['budget']] = bb.get(j['budget'], 0) + j.get('tokens', 0)
print('spent', t, 'of', d['cap'], by, *(['by budget', bb] if bb else []))
