"""fb150_w21_replace.py <n> <step,step..> "<what>" [--dry] ($0): published rows get a new picture (layer, shadow) from $HD_SCRATCH as NEW files; the old paths stay in the fix note.
The manifest is read again right before the write; only the rows of these steps change (default row and wheel row alike), no z, no order."""
import json
import os
import shutil
import sys

import cv2

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fb150_w21_lib import ED, SC, mpath  # noqa: E402

n, steps, what = sys.argv[1], sys.argv[2].split(','), sys.argv[3]
p, dry = mpath(n), '--dry' in sys.argv
out = os.path.dirname(p)
fr = n.split('-')[-1] if not n.endswith(('K-boy', 'K-girl')) else 'K-' + n.rsplit('-', 1)[1]
m = json.load(open(p, encoding='utf-8'))
z0 = [(r['slot'], r['z']) for r in m['layers']]
for step in steps:
    d = f'{SC}/fb148/{n}/{step}'
    c = json.load(open(d + '/cut.json'))
    assert c['by'].startswith('fb150_w21'), step
    R = [r for r in m['layers'] + [q for v in m['wheels'].values() for q in v] if (r.get('step') or 'pub-' + r['slot']) == step]
    assert R, (n, step)
    r0, e = dict(R[0]), {}
    for a, fld in (('layer', 'layers'), ('shadow', 'shadows')):
        v = 2
        while os.path.exists(os.path.join(out, f"{fld}/{fr}/{r0['slot']}/{r0['product'] or r0['slot']}--v{v}.png")):
            v += 1
        e[a] = f"{fld}/{fr}/{r0['slot']}/{r0['product'] or r0['slot']}--v{v}.png"
        if not dry:
            os.makedirs(os.path.dirname(os.path.join(out, e[a])), exist_ok=True)
            shutil.copy(f'{d}/{a}.png', os.path.join(out, e[a]))
    L, S = cv2.imread(d + '/layer.png', -1), cv2.imread(d + '/shadow.png', -1)
    e.update(edge_gates=ED.gates(r0['slot'], L, S), alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int((S < 255).sum()), bbox_px=c['bbox_px'],
             fix=dict(round='FB157 and QA rounds, 2026-12-29', by='scripts/render/' + c['by'], how=c.get('solid') or c.get('place') or c.get('recolour'), what=what, previous=dict(layer=r0['layer'], shadow=r0['shadow'])))
    if os.path.exists(d + '/light.png') and r0.get('light'):
        v = 2
        while os.path.exists(os.path.join(out, f"light/{fr}/{r0['slot']}/{r0['product']}--v{v}.png")):
            v += 1
        e['light'] = f"light/{fr}/{r0['slot']}/{r0['product']}--v{v}.png"
        e['fix']['previous']['light'] = r0['light']
        if not dry:
            shutil.copy(d + '/light.png', os.path.join(out, e['light']))
    if c['by'] in ('fb150_w21_diff.py', 'fb150_w21_curt.py') and os.path.exists(d + '/rec.json'):
        e['prompt_record'] = f"assets/prompts/fb148-wheels-2026-12-25/{json.load(open(d + '/rec.json'))['id']}.json"
        e['made'] = dict(by='scripts/render/' + c['by'], round='FB150 wheels, 2026-12-30')
    if r0['slot'] == 'paper-towel-holder':
        e['not_included'] = dict(item='paper roll', he='גליל הנייר לא כלול', note='drawn as filling, as in the supplier photos; the product page has to say it (coordinator, 2026-12-29)')
    for r in R:
        r.update(e)
        r.pop('manifest', None)
    print(n, step, str(r0['product'])[:50], e['layer'].split('--')[-1], 'edge', e['edge_gates'].get('ok'), len(R))
assert z0 == [(r['slot'], r['z']) for r in m['layers']]
if not dry:
    json.dump(m, open(p + '.tmp', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    os.replace(p + '.tmp', p)
