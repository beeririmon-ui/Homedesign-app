"""fb150_w21_publish.py <n> <step,step..> [--dry] ($0): the finished options of a frame into the repo. New files only; the manifest is read again right before the write and only my own
option rows are added (or replaced, for a step I published before). A slot with no default yet gets the rows with no_default, z and shadow_z: the default picture of the room does not change."""
import json
import os
import shutil
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_run as F  # noqa: E402
from fb150_w21_lib import ED, SC, img, man, mpath, rnd2, slot_of, zmap  # noqa: E402

OV = {('japandi-bath', 'o3-bath-mat'): dict(sku='CJYD220237101AZ', why='one variant only; the card names the parent CJYD2202371'),
      ('modern-country-master', 'o3-pillowcases'): dict(option={'color': 'pea green'}, sku='12000048653852326', why='the card sells no sage: the nearest sold colour, drawn after its own photo'),
      ('modern-country-boy', 'o3-cushions'): dict(option={'color': 'grass green, with core', 'size': '45x45'}, sku='CJZT225803413MN', why='the job said sage, which is not sold; grass green 45x45 is the drawn one'),
      ('nordic-hall', 'o3-bench-throw'): dict(option={'color': 'white', 'size': '150x200'}, sku='CJYD205807526ZA', why='the room SKU of the card is pecan; the drawn colour is white'),
      ('nordic-work', 'o3-chair-throw'): dict(option={'color': 'white', 'size': '150x200'}, sku='CJYD205807526ZA', why='the room SKU of the card is pecan; the drawn colour is white')}
n, steps = sys.argv[1], sys.argv[2].split(',')
J, _ = F.runlist()
out = os.path.dirname(mpath(n))
fr = n.split('-')[-1] if not n.endswith(('K-boy', 'K-girl')) else 'K-' + n.rsplit('-', 1)[1]
room_ = os.path.basename(out)
new = []
for s in steps:
    d = f'{SC}/fb148/{n}/{s}'
    j = next(q for i, q in J.items() if i in (f'RL-{n}-{s}', f'RL-fix-{n}-{s}'))
    cd = json.load(open(os.path.join(F.REPO, j['card']), encoding='utf-8'))
    L, S = cv2.imread(d + '/layer.png', -1), cv2.imread(d + '/shadow.png', -1)
    cut = json.load(open(d + '/cut.json'))
    sl = slot_of(n, s)
    ov = OV.get((room_, s), {})
    opt = ov.get('option') or j.get('option')
    m = man(n)
    others = [r.get('product') for r in m['wheels'].get(sl, []) if r.get('step') != s] + [r.get('product') for r in m['layers'] if r['slot'] == sl]
    name = j['card_id'] + ('--' + '-'.join(str(v) for v in (opt or {}).values()).lower().replace(' ', '-').replace(',', '').replace('/', '-') if j['card_id'] in others else '')
    row = dict(slot=sl, product=name, card=j['card'], option=opt, run_list_id=j['id'], step=s, sku=ov.get('sku') or F.sku_of(cd, j.get('option')))
    if ov:
        row['sku_note'] = ov['why']
    for a, fld in (('layer', 'layers'), ('shadow', 'shadows'), ('light', 'light')):
        if not os.path.exists(f'{d}/{a}.png'):
            continue
        v, rel = 1, f'{fld}/{fr}/{sl}/{name}.png'
        while os.path.exists(os.path.join(out, rel)) and not np.array_equal(cv2.imread(os.path.join(out, rel), -1), cv2.imread(f'{d}/{a}.png', -1)):
            v += 1
            rel = f'{fld}/{fr}/{sl}/{name}--v{v}.png'
        if not os.path.exists(os.path.join(out, rel)) and '--dry' not in sys.argv:
            os.makedirs(os.path.dirname(os.path.join(out, rel)), exist_ok=True)
            cv2.imwrite(os.path.join(out, rel), cv2.imread(f'{d}/{a}.png', -1), [cv2.IMWRITE_PNG_COMPRESSION, 9])
        row[a] = rel
    r2 = rnd2(n, s)
    row.update(edge_gates=ED.gates(sl, L, S), alpha_px=int((L[..., 3] > 0).sum()), alpha_255_px=int((L[..., 3] == 255).sum()), shadow_px=int((S < 255).sum()), bbox_px=cut['bbox_px'],
               made=dict(by='scripts/render/' + cut['by'], round=os.environ.get('ROUND', 'FB150 wheels, 2026-12-29'), **({'still': cut['place']['mat']} if cut.get('place') else {}), **({'recolour_of': cut['recolour']['src']} if cut.get('recolour') else {})),
               rnd2=dict(changed_outside=r2), default=False)
    if cut['by'] in ('fb150_w21_hand.py', 'fb150_w21_curt.py', 'fb150_w21_diff.py', 'fb150_w21_bed.py'):
        t = max(F.takes(j['id'], json.load(open(F.MAIN))['jobs']))
        row['prompt_record'] = f"assets/prompts/fb148-wheels-2026-12-25/{F.lid_of(j['id'], t)}.json"
        assert os.path.exists(os.path.join(F.REPO, row['prompt_record'])), row['prompt_record']
    if sl not in {r['slot'] for r in m['layers']}:
        zz = zmap(n)[sl]
        assert all(abs(zz - r['z']) > 1 for r in m['layers'])
        row.update(no_default=True, z=zz, shadow_z=zz - 1)
    new.append(row)
    print(n, s, name, 'sku', row['sku'], 'rnd2', r2, 'edge', row['edge_gates'].get('ok'), row.get('z', ''))
if '--dry' not in sys.argv:
    p = mpath(n)
    m = json.load(open(p, encoding='utf-8'))
    before = json.dumps(m['layers'], ensure_ascii=False)
    for r in new:
        w = m['wheels'].setdefault(r['slot'], [])
        w[:] = [q for q in w if q.get('step') != r['step']] + [r]
    ids = {r['run_list_id'] for r in new}
    m['missing'] = [q for q in m.get('missing', []) if not (isinstance(q, dict) and q.get('id') in ids)]
    assert before == json.dumps(m['layers'], ensure_ascii=False)
    t = p + '.tmp'
    json.dump(m, open(t, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    os.replace(t, p)
