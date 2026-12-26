"""fb148_status.py: writes status/render-fb148-2026-12-25.md from the ledger, the manifests, the verdicts and the notes ($0)."""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_run as F  # noqa: E402

J, ids = F.runlist()
led = {k: v for k, v in json.load(open(F.MAIN))['jobs'].items() if k.startswith('FB148')}
V = F.verdicts()
np_ = os.path.join(F.REPO, 'status/render-fb148-notes.json')
N = json.load(open(np_)) if os.path.exists(np_) else {}
t = F.total()
o = ['# ריצת הרינדור FB148 (Google, ‏2026-12-25)', '',
     f'> הקובץ נוצר בקוד: `scripts/render/fb148_status.py`. ההוצאה החדשה: **${t - F.BASE_USD:.2f}** מתוך $46 ({len(led)} קריאות). הלדג\'ר המשולב: ${t:.4f}, התחיל ב-${F.BASE_USD}, והתקרה ${F.BASE_USD + F.NEW_USD:.2f}.',
     '> הריצה השנייה (2026-12-26) הוסיפה את L2 ושבעה חדרים, והם מחכים ל-QA. שום שכבה לא נכנסה לסיור. כל המניפסטים מסומנים `HD_PUBLIC=0`.', '',
     'להמשך מאותה נקודה: `python3 scripts/render/fb148_run.py plan` (מה נשאר), ‏`... status` (הוצאה). המצב נשמר ב-`$HD_SCRATCH/fb148`.', '', '## חדרים', '',
     '| חדר | פריים | ברירות מחדל חדשות | אפשרויות | חסר | גיליון |', '| --- | --- | --- | --- | --- | --- |']
det = []
for st, rm in F.ROOMS:
    fs = sorted(glob.glob(os.path.join(F.REPO, f'assets/renders/fb148-2026-12-25/{st}-{rm}/manifest-wheels-fb148-*.json')))
    if not fs:
        o.append(f'| {st} {rm} | | | | עוד לא רץ | |')
    for f in fs:
        m = json.load(open(f))
        nd = [r['slot'] for r in m['layers'] if r['source'] != 'published'] if all('source' in r for r in m['layers']) else [r['slot'] for r in m['layers'] if r.get('source') != 'published']
        no = [f"{s}" for s, w in m['wheels'].items() for r in w if not r.get('default')]
        o.append(f"| {st} {rm} | {m['frame']} | {len(nd)} | {len(no)} | {len(m['missing'])} | `assets/renders/fb148-2026-12-25/sheets/{st}-{rm}.jpg` |")
        det += ['', f"### {st} {rm} {m['frame']}", '', '- **נכנסו:** ' + (', '.join(nd) or 'אין') + ('. אפשרות 2: ' + ', '.join(no) if no else '') + '.']
        for x in m['missing']:
            det.append(f"- **{x['slot']}** ({'אפשרות 2' if x['kind'] in ('option', 'recolour') else 'ברירת מחדל'}): {x['why']}")
o += det
o += ['', '## סטילס', '']
for i in ids:
    if J[i]['kind'] == 'still' and i in V:
        o.append(f"- {'עבר' if V[i]['ok'] else 'נפסל'}: `{i[9:]}`: {V[i]['note']}")
o += ['', '## מחכים ל-Seedream', ''] + [f'- `{i[9:]}`' for i in ids if J[i]['provider'] == 'seedream']
for h, L in N.items():
    o += ['', '## ' + h, ''] + ['- ' + x for x in L]
sp = os.path.join(F.scr(), 'sweep.json')
if os.path.exists(sp):
    S = json.load(open(sp))
    bad = [x for x in S if x.get('fails') or x.get('error')]
    o += ['', f'## בדיקת שוליים וצל מגע לשכבות FB128/FB130 שבאתר ({len(bad)} נכשלות מתוך {len(S)})', '',
          'הבדיקה: `scripts/render/fb148_sweep.py`, ‏$0. לא תוקן דבר; מחכה להחלטת המנהל. הסף לשוליים: `soft` ‏0.5 ומעלה, `rough` עד 0.75 (טקסטיל עד 1.1). הסף לצל מגע: 0.08.', '',
          '| סגנון | פריים | עמדה | תפקיד | נכשל | soft | rough | צל מגע | מוצר |', '| --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    he = dict(jag='שוליים', contact='צל מגע')
    for x in bad:
        o.append(f"| {x['style']} | {x['frame']} | {x['slot']} | {'ברירת מחדל' if x['role'] == 'default' else 'אפשרות'} | {', '.join(he[k] for k in x['fails'])} | {x['jag'].get('soft', '')} | {x['jag'].get('rough', '')} | {(x.get('contact') or {}).get('dark', '')} | `{x['product']}` |")
open(os.path.join(F.REPO, 'status/render-fb148-2026-12-25.md'), 'w').write('\n'.join(o) + '\n')
print('status', len(o), 'lines; new', round(t - F.BASE_USD, 2))
