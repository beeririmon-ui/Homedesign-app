"""fb150_w21_handoff.py <key> <note file> <n>:<steps> ... ($0): my option rows for QA into status/render-fb148-verdicts.json, and git add of every file they name."""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_run as F  # noqa: E402
from fb150_w21_lib import REPO, mpath, split  # noqa: E402
from fb150_w21_mat import MAT  # noqa: E402

key, note, rows, files = sys.argv[1], open(sys.argv[2], encoding='utf-8').read().strip(), [], []
for a in sys.argv[3:]:
    n, st = a.split(':')
    s_, r_, f_ = split(n)
    d = f'assets/renders/fb148-2026-12-25/{s_}-{r_}'
    m = json.load(open(mpath(n), encoding='utf-8'))
    files.append(os.path.relpath(mpath(n), REPO))
    for s in st.split(','):
        x = next(q for w in [m['layers'], *m['wheels'].values()] for q in w if q.get('step') == s)
        row = dict(room=f'{s_}-{r_}', frame=f_, step=s, slot=x['slot'], product=x['product'], sku=x['sku'], option=x.get('option'), layer=f"{d}/{x['layer']}", shadow=f"{d}/{x['shadow']}",
                   edge_ok=x['edge_gates'].get('ok'), rnd2=(x.get('rnd2') or {}).get('changed_outside'), made=x.get('made'), fix=x.get('fix'), default=x.get('default'), prompt_record=x.get('prompt_record'), sku_note=x.get('sku_note'))
        if x.get('light'):
            row['light'] = f"{d}/{x['light']}"
        t = (x.get('made') or {}).get('still') or ((x.get('fix') or {}).get('how') or {}).get('mat')
        if t:
            row['still'] = MAT.get(t, {}).get('file') or f'assets/renders/fb148-2026-12-25/stills/still-f150-{t}.webp'
        if x.get('no_default'):
            row.update(no_default=True, z=x['z'])
        rows.append({k: v for k, v in row.items() if v is not None})
        files += [row[k] for k in ('layer', 'shadow', 'light', 'still', 'prompt_record') if row.get(k)]
miss = [f for f in files if not os.path.exists(os.path.join(REPO, f))]
assert not miss, miss
V = F.verdicts()
V[key] = dict(note=note, date=os.environ.get('ROUND_DATE', '2026-12-29'), by=os.environ.get('ROUND_BY', 'render-agent, wheels21'), status='waits on QA', rows=rows)
t = F.VERDICTS + '.tmp'
json.dump(V, open(t, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
os.replace(t, F.VERDICTS)
ex = subprocess.run(['git', '-C', REPO, 'ls-files', '-o', '--exclude-standard', 'scripts/render', 'assets/prompts/fb148-wheels-2026-12-25', 'assets/renders/fb148-2026-12-25/raw', 'assets/renders/fb148-2026-12-25/stills'], capture_output=True, text=True).stdout.split()
g = [f for f in ex if 'w21' in f or 'w22' in f or '/raw/' in f or '/stills/' in f or 'assets/prompts' in f]
r = subprocess.run(['git', '-C', REPO, 'add', '--', *sorted(set(files + g)), 'status/render-fb148-verdicts.json', 'status/render-ledger.json', 'scripts/render/fb150_sku.json', 'scripts/render/fb148_run.py'], capture_output=True, text=True)
print(key, len(rows), 'git', r.returncode, r.stderr[:400])
