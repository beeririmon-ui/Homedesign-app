"""run_list_fb149.py: the run order of 2026-12-26 (coordinator task after FB148 / FB149), built at $0, no network.

usage:
  HD_SCRATCH=<scratch>/hd python3 scripts/render/run_list.py --out status/run-list-2026-12-26.json
  python3 scripts/render/run_list_fb149.py [--file status/run-list-2026-12-26.json] [--google-left 17.63]

It reads the run list run_list.py wrote (all jobs, prompts, inputs and gates stay there) and adds `fb149_order`:
  (a) the FB148-L2 fixes of status/backlog-low.md (code first, then the re-edits and the stills they need);
  (b) the rooms that opened (ready now, nothing rendered yet), whole room by whole room, 2 options, cheapest first;
  (c) in the rooms already rendered (FB128 / FB130 published, or FB148 at HD_PUBLIC=0): the missing defaults, then what brings
      each wheel to 2;
  (d) the rest (option 3, the older fix jobs, the conditional ones).
Costs are the measured FB148 cost per job, retakes included (status/render-ledger.json, the 295 FB148 calls of 2026-12-25), Google and
Seedream apart; a running Google total marks what fits in the Google money left (default $17.63: the $124.41 cap less the $106.78
spent). A job that needs a Seedream still (itself or through its inputs) waits for Seedream credit. The .md next to the JSON is written too.
This file is preparation, not an approval to spend (FB132).
"""
from __future__ import annotations

import argparse
import json
import os
import re
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
LEDGER = 'status/render-ledger.json'
QA = 'docs/qa/fb148-2026-12-25.json'
BACKLOG = 'status/backlog-low.md (FB148-L2)'
FB148_ROOMS = {('nordic', 'hall'), ('nordic', 'girl'), ('nordic', 'boy'), ('modern-country', 'hall'), ('modern-country', 'boy'), ('modern-country', 'girl'),
               ('boho', 'boy'), ('boho', 'girl'), ('mediterranean', 'boy'), ('mediterranean', 'girl'), ('japandi', 'girl'), ('japandi', 'boy'), ('mediterranean', 'bath')}


def R(*p):
    return os.path.join(REPO, *p)


def load(p):
    return json.load(open(R(p) if not os.path.isabs(p) else p, encoding='utf-8'))


def measured():
    """FB148 cost per job, retakes included: total billed / distinct jobs, per kind"""
    L = load(LEDGER)['jobs']
    k = defaultdict(lambda: [0.0, set(), 0])
    for key, v in L.items():
        if not key.startswith('FB148'):
            continue
        base = re.sub(r'-t\d+$', '', key)
        if base.startswith('FB148-still'):
            kd = 'still'
        else:
            m = re.search(r'-(d|o\d+|p|f|x)-', base)
            kd = {'d': 'default', 'p': 'placeholder', 'f': 'fix', 'x': 'fix'}.get(m.group(1), 'option') if m else 'other'
        k[kd][0] += v.get('cost_usd') or 0
        k[kd][1].add(base)
        k[kd][2] += 1
    out = {kd: dict(usd=round(c, 4), jobs=len(b), calls=n, per_job=round(c / len(b), 4)) for kd, (c, b, n) in k.items()}
    out['_source'] = LEDGER + ': the FB148 rows (2026-12-25), billed cost / distinct jobs, so the retakes are in'
    return out


def job_cost(j, M):
    if j['provider'] == 'code':
        return 0.0
    if j['provider'] == 'seedream':
        return j.get('cost_with_retakes_usd') or 0.0  # no Seedream edit or still billed yet: the list price x the run_list retake factor
    kind = j['kind']
    key = {'default': 'default', 'placeholder': 'placeholder', 'option': 'option', 'still': 'still', 'fix-still': 'still'}.get(kind, 'default')
    return M[key]['per_job'] if key in M else (j.get('cost_with_retakes_usd') or 0.0)


L2 = [  # status/backlog-low.md FB148-L2 and docs/qa/fb148-2026-12-25.json: the code fixes ($0) first, then the stills and re-edits
    dict(id='L2-code-modern-country-hall-C0-gallery-stool', provider='code', kind='fix-code', style='modern-country', room='hall', frame='C0', slot='gallery-stool',
         card_id='gallery-stool-cj-cane-seat-round-stool-32x45', what='the lower half of the back leg in another tone and stepped edges on three legs: repaint the leg from the front leg, smooth the rims'),
    dict(id='L2-code-modern-country-hall-H0-bench-cushion-o2', provider='code', kind='fix-code', style='modern-country', room='hall', frame='H0', slot='bench-cushion',
         card_id='bench-cushion-aliexpress-double-piping-cushion-110x35x5', what='a torn seam and a light triangle by the throw, a stepped back corner: clean the cut and the corner'),
    dict(id='L2-code-modern-country-hall-H0-bench-throw', provider='code', kind='fix-code', style='modern-country', room='hall', frame='H0', slot='bench-throw',
         card_id='bench-throw-cj-cotton-waffle-blanket-150x200', what='a large brown-grey patch with a hard edge under the throw on the bench and the floor (x1): cut the patch from the layer and the shadow'),
    dict(id='L2-code-mediterranean-boy-K-boy-bedspread-o2', provider='code', kind='fix-code', style='mediterranean', room='boy', frame='K-boy', slot='bedspread',
         card_id='bedspread-cj-waffle-gauze-fringe-150x200', what='the coffee option: a large beige tear inside the right basket handle and a light patch right of the basket (x1.5)'),
    dict(id='L2-code-mediterranean-girl-K-girl-soft-toy', provider='code', kind='fix-code', style='mediterranean', room='girl', frame='K-girl', slot='soft-toy',
         card_id='soft-toy-aliexpress-30cm-lovely-curly-teddy-548628', what='a beige rectangle by the right foot and smears on the duvet beside it'),
    dict(id='L2-code-nordic-girl-K-girl-desk-organizer', provider='code', kind='fix-code', style='nordic', room='girl', frame='K-girl', slot='desk-organizer',
         card_id='pen-cup-cj-walnut-beech-square-pen-cup-8x11', what='a purple-grey rectangle behind the pencils; the published layer stays until it is fixed'),
    dict(id='L2-still-shower-dispensers-ribbed-terracotta', provider='gemini', kind='still', style='mediterranean', room='bath', frame='studio', slot='shower-dispensers',
         card_id='shower-dispensers-cj-ribbed-terracotta-pump-bottle-set3', what='a new studio still: an almost straight body ribbed up to the pump (the QA saw a drop shape with a long smooth neck)'),
    dict(id='L2-edit-mediterranean-bath-B1-shower-dispensers', provider='gemini', kind='default', style='mediterranean', room='bath', frame='B1', slot='shower-dispensers',
         card_id='shower-dispensers-cj-ribbed-terracotta-pump-bottle-set3', depends_on=['L2-still-shower-dispensers-ribbed-terracotta'], what='re-edit of the default on the new still'),
    dict(id='L2-edit-mediterranean-bath-B2-shower-dispensers', provider='gemini', kind='default', style='mediterranean', room='bath', frame='B2', slot='shower-dispensers',
         card_id='shower-dispensers-cj-ribbed-terracotta-pump-bottle-set3', depends_on=['L2-still-shower-dispensers-ribbed-terracotta'], what='re-edit of the default on the new still'),
    dict(id='L2-still-cushions-farmhouse-floral', provider='gemini', kind='still', style='mediterranean', room='girl', frame='studio', slot='cushions',
         card_id='cushions-aliexpress-farmhouse-floral-pillow-covers-166217', what='a new studio still: cream covers with a floral print (the QA saw plain taupe cushions with fringes)'),
    dict(id='L2-edit-mediterranean-girl-K-girl-cushions', provider='gemini', kind='default', style='mediterranean', room='girl', frame='K-girl', slot='cushions',
         card_id='cushions-aliexpress-farmhouse-floral-pillow-covers-166217', depends_on=['L2-still-cushions-farmhouse-floral'], what='re-edit of the default on the new still'),
]
L2_NOTES = ['a lamp or bookend sold as a pair and drawn as one (vanity sconces, wall sconce, picture light, bookends): written on the card and the product page, $0, no render',
            'standing bears and bunnies: a QA note, not a fail (no job)']


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--file', default='status/run-list-2026-12-26.json')
    ap.add_argument('--google-left', type=float, default=17.63)
    a = ap.parse_args(argv)
    d = load(a.file)
    M = measured()
    jobs = d['jobs']
    byid = {j['id']: j for j in jobs}

    def deps(j):
        return [x for x in (j.get('depends_on') or []) if x] + [i['produced_by'] for i in j.get('inputs') or [] if i.get('produced_by')]

    def closure(ids):
        out, st = [], list(ids)
        seen = set()
        while st:
            x = st.pop()
            if x in seen or x not in byid:
                continue
            seen.add(x)
            out.append(x)
            st += deps(byid[x])
        return seen

    seed = {}

    def needs_seedream(i, stack=()):
        if i in seed:
            return seed[i]
        j = byid.get(i)
        if not j or i in stack:
            return False
        r = j['provider'] == 'seedream' or any(needs_seedream(x, stack + (i,)) for x in deps(j))
        seed[i] = r
        return r

    rendered = set(FB148_ROOMS)
    for f in d.get('frames') or []:
        if f.get('done'):
            rendered.add((f['style'], f['room']))
    ready = {(r['style'], r['room']) for r in d['rooms']['ready']}
    live = [j for j in jobs if not str(j.get('status') or '').startswith('done')]
    taken = set()
    groups = []

    # (a)
    ga = []
    for x in L2:
        j = dict(x, group='a', ref=BACKLOG + '; ' + QA, depends_on=x.get('depends_on') or [])
        j['cost_usd'] = 0.0 if j['provider'] == 'code' else M['still' if j['kind'] == 'still' else 'default']['per_job']
        ga.append(j)
    groups.append(('a', 'FB148-L2 fixes', ga))

    # (b) opened rooms, whole, 2 options, cheapest first
    opened = sorted(ready - rendered)
    own = {r: {j['id'] for j in live if (j['style'], j['room']) == r and j['option_n'] <= 2 and j['tier'] != 'a-conditional'} for r in opened}
    gb, left = [], list(opened)
    while left:
        best = None
        for r in left:
            new = closure(own[r]) - taken
            c = sum(job_cost(byid[i], M) for i in new if byid[i]['provider'] == 'gemini')
            k = (c, r)
            if best is None or k < best[0]:
                best = (k, r, new)
        _, r, new = best
        order = [j['id'] for j in jobs if j['id'] in new]
        gb.append(dict(style=r[0], room=r[1], jobs=order))
        taken |= new
        left.remove(r)
    groups.append(('b', 'rooms opened, whole room by room, 2 options, cheapest first', gb))

    # (c) rendered rooms: missing defaults, then options to 2
    gc = []
    for r in sorted(rendered, key=lambda r: (r not in FB148_ROOMS, r)):
        ids = {j['id'] for j in live if (j['style'], j['room']) == r and j['tier'] != 'a-conditional' and not j['kind'].startswith('fix')
               and (j['option_n'] <= 2) and j['kind'] != 'publish'}
        new = closure(ids) - taken
        if new:
            gc.append(dict(style=r[0], room=r[1], jobs=[j['id'] for j in jobs if j['id'] in new]))
            taken |= new
    groups.append(('c', 'rooms already rendered (FB128/FB130 on the site, FB148 at HD_PUBLIC=0): missing defaults, then each wheel to 2', gc))

    # (d) the rest
    rest = [j['id'] for j in jobs if j['id'] not in taken and not str(j.get('status') or '').startswith('done')]
    groups.append(('d', 'the rest: option 3, the older fix jobs (tier a of 2026-12-23), the conditional ones', [dict(style='*', room='*', jobs=rest)]))

    # running totals
    run_g = run_s = 0.0
    rows = []
    for g, title, items in groups:
        if g == 'a':
            for j in items:
                c = j['cost_usd']
                if j['provider'] == 'gemini':
                    run_g += c
                rows.append(dict(group=g, unit=j['id'], style=j['style'], room=j['room'], google_usd=round(c if j['provider'] == 'gemini' else 0, 4), seedream_usd=0.0,
                                 cum_google_usd=round(run_g, 2), cum_seedream_usd=round(run_s, 2), fits_google_left=run_g <= a.google_left + 1e-9, waits_seedream=False))
            continue
        for it in items:
            gg = sum(job_cost(byid[i], M) for i in it['jobs'] if byid[i]['provider'] == 'gemini' and not needs_seedream(i))
            gw = sum(job_cost(byid[i], M) for i in it['jobs'] if byid[i]['provider'] == 'gemini' and needs_seedream(i))
            ss = sum(job_cost(byid[i], M) for i in it['jobs'] if byid[i]['provider'] == 'seedream')
            run_g += gg
            run_s += ss
            it.update(n_jobs=len(it['jobs']), google_usd=round(gg, 2), google_after_seedream_usd=round(gw, 2), seedream_usd=round(ss, 2),
                      seedream_stills=sum(1 for i in it['jobs'] if byid[i]['provider'] == 'seedream'),
                      jobs_waiting_seedream=sum(1 for i in it['jobs'] if needs_seedream(i) and byid[i]['provider'] != 'seedream'),
                      kinds=dict(Counter(byid[i]['kind'] + ('' if byid[i]['option_n'] <= 1 else f' o{byid[i]["option_n"]}') for i in it['jobs'])))
            rows.append(dict(group=g, unit=f'{it["style"]}/{it["room"]}', style=it['style'], room=it['room'], google_usd=it['google_usd'],
                             google_after_seedream_usd=it['google_after_seedream_usd'], seedream_usd=it['seedream_usd'],
                             cum_google_usd=round(run_g, 2), cum_seedream_usd=round(run_s, 2), fits_google_left=run_g <= a.google_left + 1e-9,
                             waits_seedream=bool(it['seedream_stills'] or it['jobs_waiting_seedream'])))
    seq = []
    for g, _, items in groups:
        if g == 'a':
            seq += [x['id'] for x in items]
        else:
            for it in items:
                seq += it['jobs']
    later = sum(r['google_after_seedream_usd'] for r in rows if 'google_after_seedream_usd' in r)
    cum = 0.0  # the runners' --order fb149: each list job gets its rank and the running cost (measured, all providers) in this order
    for n, i in enumerate([x for x in seq if x in byid]):
        cum += job_cost(byid[i], M)
        byid[i]['fb149_rank'] = n + 1
        byid[i]['package_usd_fb149'] = round(cum, 4)
        byid[i]['cost_measured_fb148_usd'] = round(job_cost(byid[i], M), 4)
    d['fb149_order'] = dict(
        date='2026-12-26', by='render session ($0, no network)', tool='scripts/render/run_list_fb149.py',
        rule='coordinator task 2026-12-26: (a) FB148-L2, (b) opened rooms whole, 2 options, cheapest first, (c) rendered rooms to 2, (d) the rest; '
             'measured FB148 cost with retakes; Google and Seedream apart; the Google money left marks the cut',
        google_left_usd=a.google_left, measured_cost=M,
        runners='gemini_run.py runlist --order fb149 --file <this file> --package <usd>, seedream_run.py runlist --order fb149 (jobs[].fb149_rank, jobs[].package_usd_fb149); the (a) jobs are not list jobs: the code fixes are done by hand and the two stills and three re-edits get their prompts when (a) runs',
        note='Google sums leave out the Google edits that wait on a Seedream still (google_after_seedream_usd): they run only after Seedream credit. '
             'Rooms of warm modern are not in this list (no FB101 clay); its 31 FB147 options are in data/selections/fb147-warm-modern-wheel.json.',
        groups=[dict(group=g, title=t, items=items) for g, t, items in groups], rows=rows, sequence=seq, l2_notes=L2_NOTES,
        totals=dict(google_now_usd=round(run_g, 2), google_after_seedream_usd=round(later, 2), seedream_usd=round(run_s, 2),
                    cut_after=[r['unit'] for r in rows if r['fits_google_left']][-1:] or None))
    with open(R(a.file), 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')
    md(d, a.file)
    print(json.dumps(d['fb149_order']['totals']), 'groups', {g['group']: len(g['items']) for g in d['fb149_order']['groups']})


HE_ST = {'nordic': 'נורדי', 'modern-country': 'כפרי-מודרני', 'boho': 'בוהו', 'mediterranean': 'ים-תיכוני', 'japandi': "ג'פנדי", '*': '*'}
HE_RM = {'hall': 'כניסה', 'boy': 'בן', 'girl': 'בת', 'bath': 'רחצה', 'master': 'הורים', 'work': 'עבודה', 'kitchen': 'מטבח', '*': '*'}


def md(d, path):
    o = d['fb149_order']
    M = o['measured_cost']
    L = [f'# רשימת העבודה, ‏2026-12-26 (אחרי FB148 ו-FB149)', '',
         '> **הכנה בלבד, לא אישור הוצאה (FB132).** לא נשלחה אף קריאה בתשלום.',
         f'> הקובץ המלא: `{path}` (כל משימה, הפרומפט, הקלטים והשערים). המחוללים: `scripts/render/run_list.py` ואחריו `scripts/render/run_list_fb149.py` ‏($0, בלי רשת).', '',
         '## העלות שנמדדה ב-FB148 (כולל חזרות)', '',
         '| סוג | קריאות | משימות | $ למשימה |', '| --- | --- | --- | --- |']
    for k in ('default', 'option', 'placeholder', 'still', 'fix'):
        if k in M:
            L.append(f'| {k} | {M[k]["calls"]} | {M[k]["jobs"]} | {M[k]["per_job"]:.4f} |')
    L += ['', 'Seedream: עוד לא חויב אף פריט, ולכן מחיר הרשימה כפול מקדם החזרות של run_list.', '',
          f'## הסדר. יתרת Google: ${o["google_left_usd"]:.2f}', '',
          '| קבוצה | יחידה | Google $ | Google אחרי Seedream $ | Seedream $ | מצטבר Google | מצטבר Seedream | ביתרה | מחכה ל-Seedream |',
          '| --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    for r in o['rows']:
        u = r['unit'] if r['group'] == 'a' else f'{HE_ST.get(r["style"], r["style"])} {HE_RM.get(r["room"], r["room"])}'
        L.append(f'| {r["group"]} | {u} | {r["google_usd"]:.2f} | {r.get("google_after_seedream_usd", 0):.2f} | {r["seedream_usd"]:.2f} | {r["cum_google_usd"]:.2f} | {r["cum_seedream_usd"]:.2f} | '
                 f'{"כן" if r["fits_google_left"] else "לא"} | {"כן" if r["waits_seedream"] else ""} |')
    t = o['totals']
    L += ['', f'**סה"כ:** Google עכשיו ${t["google_now_usd"]:.2f}; Google שמחכה לסטילס של Seedream ${t["google_after_seedream_usd"]:.2f}; Seedream ${t["seedream_usd"]:.2f}.', '',
          '## הערות (א)', ''] + [f'- {x}' for x in o['l2_notes']] + ['', o['note'], '']
    with open(R(path[:-5] + '.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(L))


if __name__ == '__main__':
    main()
