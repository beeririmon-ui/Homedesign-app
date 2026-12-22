"""status131.py: merge a JSON object into status/fb130-wheels.json under round3.<key> (read right before the write).
usage: python3 status131.py <key> '<json>'   (a dict merges into an existing dict; anything else replaces)"""
import json
import os
import sys

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
p = os.path.join(R, 'status/fb130-wheels.json')
d = json.load(open(p))
r3 = d.setdefault('round3', {})
k, v = sys.argv[1], json.loads(sys.argv[2])
if isinstance(v, dict) and isinstance(r3.get(k), dict):
    r3[k].update(v)
else:
    r3[k] = v
json.dump(d, open(p, 'w'), indent=1, ensure_ascii=False)
print('round3.' + k, 'written')
