"""summary.py: totals of status/render-jobs.json (per house, room, stage and approval batch; blocked-by-product
list; estimated cost on Google vs on var2) and the status/render-jobs.md page. Used by registry.py."""
from __future__ import annotations

from collections import OrderedDict, defaultdict

STAGES = ['clay', 'still', 'plate', 'hero', 'edit', 'sample', 'split', 'wheel', 'q']


def _acc():
    return dict(jobs=0, image_jobs=0, planned=0, blocked=0, placeholder=0, done_prior=0, queued_var2=0, conditional=0,
                google_usd=0.0, google_usd_r=0.0, var2=0, var2_r=0)


def _add(a, j):
    a['jobs'] += 1
    st = str(j.get('status'))
    img = j.get('executor') in ('gemini', 'var2-queue')
    a['image_jobs'] += img
    if st.startswith('blocked'):
        a['blocked'] += 1
        return
    if st.startswith('placeholder'):  # FB43 rugs: in the hero from text, or a partner slot; no cost of its own
        a['placeholder'] += 1
        return
    if st == 'done-prior':
        a['done_prior'] += 1
        return
    if st.startswith('queued-var2') or st.startswith('proposed') or st == 'merged':
        a['queued_var2'] += 1
        return
    a['planned'] += 1
    if j.get('conditional'):
        a['conditional'] += 1
    c = j.get('estimated_cost') or {}
    a['google_usd'] += c.get('google_usd', 0)
    a['google_usd_r'] += c.get('google_usd_with_retakes', 0)
    a['var2'] += c.get('var2_credits', 0)
    a['var2_r'] += c.get('var2_credits_with_retakes', 0)


def totals(jobs):
    out = OrderedDict()
    for key in ('style', 'stage', 'batch', 'room'):
        d = defaultdict(_acc)
        for j in jobs:
            if key == 'batch':
                k = (j.get('approval') or {}).get('waits_on', '-')
            elif key == 'room':
                k = f"{j['style']}/{j['room']}"
            else:
                k = j[key]
            _add(d[k], j)
        out[key] = {k: _round(v) for k, v in d.items()}
    allj = _acc()
    for j in jobs:
        _add(allj, j)
    out['all'] = _round(allj)
    # expected group edits: the stage-1 sheets plan about 2 per frame; the rest are conditional
    nonc = [j for j in jobs if j['stage'] == 'edit' and j.get('conditional') and j['status'] == 'planned']
    frames = {(j['style'], j['room'], j['frame']) for j in nonc}
    if nonc:
        per = sum(j['estimated_cost']['google_usd'] for j in nonc) / len(nonc)
        perv = sum(j['estimated_cost']['var2_credits'] for j in nonc) / len(nonc)
        exp = min(len(nonc), 2 * len(frames))
        out['group_edits_expected'] = dict(planned=len(nonc), expected=exp, frames=len(frames),
                                           google_usd_if_all=round(per * len(nonc), 2), google_usd_expected=round(per * exp, 2),
                                           var2_if_all=round(perv * len(nonc)), var2_expected=round(perv * exp))
    bl = defaultdict(list)
    for j in jobs:
        b = j.get('blocked')
        if b and b.get('reason') == 'product':
            bl[f"{j['style']}/{j['room']}"].append(dict(slot=b['slot'], option=j['option'], frame=j['frame'], stage=j['stage'], id=j['id']))
    out['blocked_by_product'] = {k: v for k, v in bl.items()}
    out['blocked_slots'] = {k: sorted({x['slot'] for x in v}) for k, v in bl.items()}
    return out


def _round(a):
    return {k: (round(v, 2) if isinstance(v, float) else v) for k, v in a.items()}


def _row(name, a):
    return (f"| {name} | {a['jobs']} | {a['planned']} | {a['conditional']} | {a['blocked']} | {a.get('placeholder', 0)} | {a['done_prior']} | {a['queued_var2']} | "
            f"${a['google_usd']:,.2f} | ${a['google_usd_r']:,.2f} | {a['var2']:,} | {a['var2_r']:,} |")


HDR = ('| | jobs | planned | of them conditional | blocked | placeholder (FB43) | done before | on the var2 queue | Google $ | Google $ ×1.25 | var2 credits | var2 ×1.25 |\n'
       '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |')


def markdown(doc):
    t = doc['totals']
    a = t['all']
    g = t.get('group_edits_expected', {})
    L = [f"# משימות התמונה של FB101 ({doc['date']})", '',
         '> נוצר בקוד: `python3 scripts/render/registry.py`. הנתונים המלאים לכל משימה (תלויות, מודל, פרומפט, קלטים, מסכה, פלט, שערים, עלות, נקודת אישור, סטטוס): `status/render-jobs.json`. ההרצה: `scripts/render/gemini_run.py`, ההוראות: `docs/render-runbook-2026-12-16.md`. **לא נקראה שום API של תמונות.**',
         '', '## 0. בקצרה', '',
         f"- **{a['jobs']:,} משימות** במספור קבוע `{doc['id_format']}`; {a['image_jobs']:,} מהן קריאות תמונה, והשאר קוד (clay, פיצול, הדפסים).",
         f"- **מוכנות להרצה (planned):** {a['planned']:,}; **חסומות במוצר חסר:** {a['blocked']:,}; **ממלאי מקום של שטיח (FB43):** {a.get('placeholder', 0):,} (ברירת המחדל מצוירת בגיבור מטקסט; אפשרויות ריקות מחכות לשטיח של שותף); כבר נעשו: {a['done_prior']}; בתור של var2 (שורות Q): {a['queued_var2']}.",
         f"- **עלות משוערת של כל ה-planned:** Google ‏${a['google_usd']:,.2f} (×1.25 לטייקים: ${a['google_usd_r']:,.2f}) מול var2 ‏{a['var2']:,} קרדיט (×1.25: {a['var2_r']:,}).",
         (f"- **עריכות הקבוצה מותנות:** {g['planned']} רשומות, אבל לפי גיליונות שלב 1 צפויות כ-{g['expected']} (2 לפריים, {g['frames']} פריימים). "
          f"הצפי: ${g['google_usd_expected']:,.2f} במקום ${g['google_usd_if_all']:,.2f} ב-Google, {g['var2_expected']:,} במקום {g['var2_if_all']:,} ב-var2.") if g else '',
         '', '## 1. לפי שלב', '', HDR]
    for s in STAGES:
        if s in t['stage']:
            L.append(_row(s, t['stage'][s]))
    L += ['', '## 2. לפי נקודת אישור (FB101: מנות)', '',
          '- **AP2-BATCH:** אישור 2 לכל הבריפים והמוצרים יחד. פותח את clay, הסטילס של ברירות המחדל ועמדת הדוגמה, הפלייטים, הגיבורים, עריכות הקבוצה, הדוגמה והפיצול.',
          '- **AP3-BATCH:** אישור 3 לכל מעטפות החדרים ועמדת הדוגמה יחד. פותח את אפשרויות הגלגל 2–8 (ילדים 12) והסטילס שלהן.', '', HDR]
    for k, v in t['batch'].items():
        L.append(_row(k, v))
    L += ['', '## 3. לפי בית', '', HDR]
    for k, v in t['style'].items():
        L.append(_row(k, v))
    L += ['', '## 4. לפי חדר', '', HDR]
    for k, v in t['room'].items():
        L.append(_row(k, v))
    L += ['', '## 5. חסום במוצר: העמדות', '',
          'משימה חסומה כשאין כרטיס מוצר לברירת המחדל או לאפשרות. אפשרויות 4–8 (ילדים 9–12) חסומות ברובן כי אין עוד מועמדים בבחירה ובמאגר הכרטיסים (כלל FB82: מועמד, ציון סגנון 7 ומעלה, שורת מחיר).', '',
          '| חדר | משימות חסומות | עמדות |', '| --- | --- | --- |']
    for k, v in t['blocked_by_product'].items():
        L.append(f"| {k} | {len(v)} | {', '.join(t['blocked_slots'][k])} |")
    L += ['', '## 6. החדרים', '', '| חדר | פריימים | בריף | עמדת דוגמה |', '| --- | --- | --- | --- |']
    for c in doc['cells']:
        L.append(f"| {c['style']}/{c['room']} | {', '.join(c['frames'])} | {'`' + c['brief'] + '`' if c['brief_exists'] else '**חסר** (master-designer)'} | {c['sample_slot']}{'' if c['sample_src'] == 'selection' else ' (ברירת מחדל זמנית)'} |")
    L += ['', '## 7. מקרא', '',
          '- **planned:** הכול מוכן חוץ מהתמונה עצמה; רצה כשהתלויות גמורות והאישור ניתן.',
          '- **done before / on the var2 queue:** כבר נעשה, או שורת Q מאושרת ב-`status/var2-queue.json`. לא נספרים בעלות, כדי שלא ישולם פעמיים.',
          '- **conditional:** עריכת קבוצה רצה רק אם שער הגיבור נכשל בקבוצה (`gemini_run.py need <id>`).',
          '- **מחירי Google:** ‏gemini-3.1-flash-image ‏(Nano Banana 2): ‏2K ‏$0.101, ‏1K ‏$0.067 לתמונה, ועוד קלט ($0.50 למיליון טוקן, 1,120 לתמונה). **var2:** ‏seedream ‏650, ‏nano ‏400, ‏flux-2 עם מט 320.', '']
    return '\n'.join(x for x in L if x is not None) + '\n'


def short(doc):
    t = doc['totals']
    a = t['all']
    lines = [f"jobs {a['jobs']} (image {a['image_jobs']}), planned {a['planned']}, blocked {a['blocked']}, placeholder {a.get('placeholder', 0)}, done-prior {a['done_prior']}, var2-queue {a['queued_var2']}",
             f"cost planned: google ${a['google_usd']:.2f} (x1.25 ${a['google_usd_r']:.2f}) vs var2 {a['var2']} credits (x1.25 {a['var2_r']})"]
    for s in STAGES:
        v = t['stage'].get(s)
        if v:
            lines.append(f"  {s:7s} jobs {v['jobs']:5d} planned {v['planned']:5d} blocked {v['blocked']:5d} placeholder {v.get('placeholder', 0):4d} google ${v['google_usd']:9.2f} var2 {v['var2']:8d}")
    for k, v in t['batch'].items():
        lines.append(f"  batch {k}: jobs {v['jobs']} planned {v['planned']} blocked {v['blocked']} google ${v['google_usd']:.2f}")
    if t.get('group_edits_expected'):
        lines.append('  group edits: ' + str(t['group_edits_expected']))
    return '\n'.join(lines)
