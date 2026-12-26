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


def left():
    """what is left, one sum per room: the open rows of QA round 3 and every unsent job of status/run-list-2026-12-26.json, a still before its edit"""
    Q = json.load(open(F.QA3_FILE))
    R = json.load(open(os.path.join(F.REPO, 'status/run-list-2026-12-26.json')))['jobs']
    cost = dict(still=.0828, seedream=.2088, default=.1249, option=.1222, placeholder=.102)      # measured in FB148, retakes in
    L_ = json.load(open(F.MAIN))['jobs']
    off = set()
    for f in glob.glob(os.path.join(F.REPO, 'assets/renders/fb148-2026-12-25/*/manifest-wheels-fb148-*.json')):
        off |= {x['id'] for x in json.load(open(f))['missing'] if any(w in x['why'] for w in ('not drawn', 'not in the wheel', 'the same product'))}
    T, seen, det_ = {}, set(), []
    row = lambda r: T.setdefault(r, dict(gs=0, ge=0, ss=0, wait=0, gusd=0.0, susd=0.0))  # noqa: E731
    for x in Q['left']:
        r = row(x['room'])
        n = x['still'] == 'new' and x['card'] not in seen
        if n:
            seen.add(x['card'])
            r['gs'] += 1
            r['gusd'] += cost['still']
        r['ge'] += 1
        e = cost['option' if x['role'].startswith('option') else 'default']
        r['gusd'] += e
        st_ = 'סטיל חדש ($0.083), ואז עריכה' if n else 'סטיל חדש (משותף, נספר למעלה), ואז עריכה' if x['still'] == 'new' else 'עריכה בלבד'
        det_.append(f"| {x['room']} | {x['slot']} | {'אפשרות 2' if x['role'].startswith('option') else 'ברירת מחדל'} | `{x['card']}` | {st_} | {x['why']} | ${e + (cost['still'] if n else 0):.2f} |")
    for x in Q['left_stills']:
        r = row(x['room'])
        r['gs'] += 1
        r['gusd'] += cost['still']
        det_.append(f"| {x['room']} | סטיל | – | `{x['card']}` | סטיל בלבד | {x['why']} | $0.08 |")
    by = {j['id']: j for j in R}
    for j in R:
        if j['provider'] == 'code' or j['id'] in off or any(L_.get(F.lid_of(j['id'], t), {}).get('state') not in (None, 'failed') for t in (1, 2, 3)):
            continue
        r = row(f"{j['style']}/{j['room']}".replace('boho/living-room', 'boho/living').replace('boho/living', 'boho/living-room'))
        if 'still' in j['kind']:
            k = 'ss' if j['provider'] == 'seedream' else 'gs'
            r[k] += 1
            r['susd' if k == 'ss' else 'gusd'] += cost['seedream' if k == 'ss' else 'still']
        else:
            r['ge'] += 1
            r['gusd'] += cost['placeholder'] if j['kind'] == 'placeholder' else cost['option'] if 'option' in j['kind'] else cost['default']
            r['wait'] += any(by.get(i.get('produced_by'), {}).get('provider') == 'seedream' for i in j.get('inputs') or [])
    op = ['boho/bath'] + [f'{a}/{b}' for a, b in F.ROOMS if (a, b) != ('boho', 'bath')]
    out = ['', '## מה נשאר, מתומחר (אין אישור הוצאה)', '',
           'לפי העלות שנמדדה ב-FB148, כולל ניסיונות חוזרים: סטיל Google $0.083, ברירת מחדל $0.125, אפשרות $0.122, מוצר קבוע $0.102, סטיל Seedream $0.209 (הערכה, עוד לא נמדד). '
           'קודם הסטיל, בדיקה מול ה-SKU, ורק אז העריכה. סטיל שמשמש כמה חדרים נספר פעם אחת, בחדר הראשון. הסכומים כוללים את כל מה שלא נשלח ב-`status/run-list-2026-12-26.json` (גם אפשרות 3) ואת הכשלים הפתוחים של סבב QA 3.', '',
           '| חדר | סטילס Google | עריכות Google | מהן מחכות לסטיל Seedream | Google | סטילס Seedream | Seedream | סכום לחדר |', '| --- | --- | --- | --- | --- | --- | --- | --- |']
    tot = [0.0, 0.0]
    for g, rs in (('21 חדרי FB148', [r for r in op if r in T]), ('שאר החדרים', sorted(r for r in T if r not in op))):
        sg, ss = sum(T[r]['gusd'] for r in rs), sum(T[r]['susd'] for r in rs)
        for r in rs:
            t_ = T[r]
            out.append(f"| {r} | {t_['gs']} | {t_['ge']} | {t_['wait']} | ${t_['gusd']:.2f} | {t_['ss']} | ${t_['susd']:.2f} | **${t_['gusd'] + t_['susd']:.2f}** |")
        out.append(f'| **{g}** | | | | **${sg:.2f}** | | **${ss:.2f}** | **${sg + ss:.2f}** |')
        tot[0] += sg
        tot[1] += ss
    out.append(f'| **הכול** | | | | **${tot[0]:.2f}** | | **${tot[1]:.2f}** | **${sum(tot):.2f}** |')
    print('left', {r: round(v['gusd'] + v['susd'], 2) for r, v in T.items()}, [round(v, 2) for v in tot])
    qg = sum(cost['option' if x['role'].startswith('option') else 'default'] for x in Q['left']) + cost['still'] * (len(seen) + len(Q['left_stills']))
    return out + ['', f'### הכשלים הפתוחים של סבב QA 3 (${qg:.2f}, Google בלבד, כבר בתוך הסכומים שלמעלה)', '',
                  '| חדר | עמדה | תפקיד | כרטיס | מה צריך | למה | סכום |', '| --- | --- | --- | --- | --- | --- | --- |'] + det_


for st, rm in F.ROOMS + F.MORE:
    fs = sorted(glob.glob(os.path.join(F.REPO, f'assets/renders/fb148-2026-12-25/{st}-{rm}/manifest-wheels-fb148-*.json')))
    if not fs:
        o.append(f'| {st} {rm} | | | | עוד לא רץ | |')
    for f in fs:
        m = json.load(open(f))
        nd = [r['slot'] for r in m['layers'] if r['source'] not in ('published', 'fixes')] if all('source' in r for r in m['layers']) else [r['slot'] for r in m['layers'] if r.get('source') not in ('published', 'fixes')]
        no = [f"{s}" for s, w in m['wheels'].items() for r in w if not r.get('default')]
        o.append(f"| {st} {rm} | {m['frame']} | {len(nd)} | {len(no)} | {len(m['missing'])} | `assets/renders/fb148-2026-12-25/sheets/{st}-{rm}.jpg` |")
        det += ['', f"### {st} {rm} {m['frame']}", '', '- **נכנסו:** ' + (', '.join(nd) or 'אין') + ('. אפשרות 2: ' + ', '.join(no) if no else '') + '.']
        for x in m['missing']:
            det.append(f"- **{x['slot']}** ({'אפשרות 2' if x['kind'] in ('option', 'recolour') else 'ברירת מחדל'}): {x['why']}")
o += left()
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
