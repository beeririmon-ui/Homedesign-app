"""status130.py: merge a JSON object into status/fb130-wheels.json under round2.<key> (read right before the write).
usage: python3 status130.py <key> '<json>'   (a dict merges into an existing dict; anything else replaces)"""
import json
import os
import sys

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
p = os.path.join(R, 'status/fb130-wheels.json')
d = json.load(open(p))
r2 = d.setdefault('round2', {})
k, v = sys.argv[1], json.loads(sys.argv[2])
if isinstance(v, dict) and isinstance(r2.get(k), dict):
    r2[k].update(v)
else:
    r2[k] = v
json.dump(d, open(p, 'w'), indent=1, ensure_ascii=False)
print('round2.' + k, 'written')
