"""fb150_row.py <style-room> <frame> <step> <suffix> "<what>" ($0): one scratch layer into the repo as new files with the suffix; only the rows of that step change in the
CURRENT manifest (layer, shadow, light, measures, a fix note with the previous files). No file is written over, the z order and every other row stay."""
import json
import os
import shutil
import sys

import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_edge as ED  # noqa: E402
import fb148_run as F  # noqa: E402

room, fr, step, suf, what = sys.argv[1:6]
d = os.path.join(F.REPO, 'assets/renders/fb148-2026-12-25', room)
mp = os.path.join(d, f'manifest-wheels-fb148-{fr}.json')
raw = open(mp, encoding='utf-8').read()
m = json.loads(raw)
z0 = [(r['slot'], r['z']) for r in m['layers']]
w = os.path.join(F.scr(), 'fb148', f'{room}-{fr}', step)
rows = [r for r in m['layers'] + [q for v in m['wheels'].values() for q in v] if r.get('step') == step]
assert rows, 'no row'
r0, e = dict(rows[0]), {}
for a in ('layer', 'shadow', 'light'):
    if not os.path.exists(f'{w}/{a}.png'):
        continue
    rel = f"{a if a == 'light' else a + 's'}/{fr}/{r0['slot']}/{r0['product']}{suf}.png"
    assert not os.path.exists(os.path.join(d, rel)), rel
    os.makedirs(os.path.dirname(os.path.join(d, rel)), exist_ok=True)
    shutil.copy(f'{w}/{a}.png', os.path.join(d, rel))
    e[a] = rel
L, S = cv2.imread(f'{w}/layer.png', -1), cv2.imread(f'{w}/shadow.png', -1)
c = json.load(open(f'{w}/cut.json'))
e.update(edge_gates=ED.gates(r0['slot'], L, S), alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int((S < 255).sum()), bbox_px=c['bbox_px'],
         fix=dict(round='QA round 11', by=c.get('by', 'scripts/render/fb148_cut.py'), what=what, previous=dict(layer=r0['layer'], shadow=r0['shadow'])))
for r in rows:
    r.update(e)
assert z0 == [(r['slot'], r['z']) for r in m['layers']]
json.dump(m, open(mp, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(e['layer'], e['bbox_px'], e['edge_gates'])
