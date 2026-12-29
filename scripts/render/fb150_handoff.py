"""fb150_handoff.py <key> "<note>" <style>/<room>/<frame>[:step,step] ... ($0): the rows of a room for QA, into status/render-fb148-verdicts.json.
Without steps every layer of the frame's manifest that is not a published one; each row has the paths, the still, the edge gate, rnd2 and the prompt record."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_run as F  # noqa: E402

key, note, rows = sys.argv[1], sys.argv[2], []
J, _ = F.runlist()
for a in sys.argv[3:]:
    spec, _, st = a.partition(':')
    s, r, f = spec.split('/')
    d = f'assets/renders/fb148-2026-12-25/{s}-{r}'
    m = json.load(open(os.path.join(F.REPO, d, f'manifest-wheels-fb148-{f}.json')))
    seen = set()
    for x in m['layers'] + [y for w in m['wheels'].values() for y in w]:
        k = x.get('step')
        if not k or k in seen or (st and k not in st.split(',')):
            continue
        seen.add(k)
        p = [q for q in F.refs_of(J[x['run_list_id']])] if x.get('run_list_id') in J else []
        row = dict(room=f'{s}-{r}', frame=f, step=k, slot=x['slot'], product=x.get('product'), sku=x.get('sku'), option=x.get('option'), layer=f'{d}/{x["layer"]}', shadow=f'{d}/{x["shadow"]}',
                   still=(f'assets/renders/fb148-2026-12-25/stills/{os.path.basename(p[0])[:-4]}.webp' if p and '/stills/' in p[0] else p[0].replace(F.REPO + '/', '') if p else None),
                   edge_ok=(x.get('edge_gates') or {}).get('ok'), prompt_record=x.get('prompt_record'))
        if x.get('substitution'):
            row['note'] = x['substitution']
        if x.get('light'):
            row['light'] = f'{d}/{x["light"]}'
        if x.get('rnd2'):
            row['rnd2'] = x['rnd2']['changed_outside']
        rows.append({q: v for q, v in row.items() if v is not None})
V = F.verdicts()
V[key] = dict(note=note, rows=rows)
json.dump(V, open(F.VERDICTS, 'w'), indent=1, ensure_ascii=False)
print(key, len(rows), 'missing files', [r['layer'] for r in rows if not os.path.exists(os.path.join(F.REPO, r['layer']))], 'no still', [r['step'] for r in rows if r.get('still') and not os.path.exists(os.path.join(F.REPO, r['still']))])
