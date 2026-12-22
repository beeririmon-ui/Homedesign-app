"""status133.py: merge a JSON object into status/fb130-wheels.json under round5.<key> (read right before the write).
usage: python3 status133.py <key> '<json>'   (a dict merges into an existing dict; anything else replaces)"""
import json
import os
import sys

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
p = os.path.join(R, 'status/fb130-wheels.json')
d = json.load(open(p))
r5 = d.setdefault('round5', {})
k, v = sys.argv[1], json.loads(sys.argv[2])
if isinstance(v, dict) and isinstance(r5.get(k), dict):
    r5[k].update(v)
else:
    r5[k] = v
json.dump(d, open(p, 'w'), indent=1, ensure_ascii=False)
print('round5.' + k, 'written')
