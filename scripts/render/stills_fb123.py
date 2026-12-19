"""stills_fb123.py: new studio stills on Gemini (FB123, 2026-12-19) for the sellable products that have no passed still.
Text only (nano-banana-2, 1K, 1:1): no image in any call (studio-stills 2). Every call goes through gemini_run's Ledger
and run_one (one call per job, nothing loops).

usage:
  python3 scripts/render/stills_fb123.py plan --passed <fb122-post index.json> --qa <qa json> --noloss <no_loss json>
      writes status/stills-fb123-jobs.json: the missing list and its order (see RULES below).
  python3 scripts/render/stills_fb123.py run [--ids a,b | --next 40] [--live --cap-usd 78.5]   (dry by default)
  python3 scripts/render/stills_fb123.py review <out dir>
      copies each new take to <out>/<job id>.png, one sheet per style and index.json.

RULES (the plan):
  universe   every (card, option) of a pick in data/selections/*.json (single card or set items), plus the registry's
             still jobs (status/render-jobs.json: selection picks and slot-pool wheel options of the FB101 rooms)
  sellable   scripts/economics/no_loss.py status "ok"
  passed     a card with an ok item in assets/renders/fb122-post-2026-12-18/index.json (branch brand-launch)
  left out   prints (PR1: no print stills until written rights); a card with a published wheel-studio still
             (C.stills_index); a registry job QA passed (only the post framing failed: a code reframe, no new call),
             or QA borderline on the registry only (fixed by the FB122 jobmap pin) or on colour with colourfix2 named;
             a job already retaken in FB122 (its second take waits on QA; a third take of one method is not allowed);
             a pinned job no longer in a selection
  order      1 tour rooms (living-room in every style, dining-room nordic/japandi/modern-country/warm-modern, every
             warm-modern room), then the rest; within each, default options first, never-made before second takes;
             shower curtains last (held on the site)
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402
import gemini_run as G  # noqa: E402
from prompts import fill as P  # noqa: E402

JOBS = 'status/stills-fb123-jobs.json'
ROUND = 'fb123-stills-new-2026-12-19'
PRINT_CARD_SLOTS = ('framed-art', 'framed-art-2', 'framed-prints', 'gallery-art', 'print', 'wall-art')
TOUR = re.compile(r'^(living-room\.[a-z-]+|dining-room\.(nordic|japandi|modern-country|warm-modern)|[a-z-]+\.warm-modern)$')
ROOM_OF = {'dining-room': 'dining'}
STOP_WORDS = ('billing', 'quota', 'RESOURCE_EXHAUSTED', 'exceeded your current')


def scr(*p):
    return os.path.join(C.scratch_root(), 'fb123-new', *p)


def picks_of(path):
    d = C.load(path)
    stem = os.path.basename(path)[:-5]
    for sid, s in (d.get('slots') or {}).items():
        if not isinstance(s, dict):
            continue
        for i, p in enumerate(s.get('picks') or []):
            if not isinstance(p, dict):
                continue
            if p.get('card_id'):
                yield stem, sid, i + 1, p['card_id'], p.get('option'), p.get('sku')
            for it in p.get('items') or []:
                cid, _, rest = str(it).partition(' ')
                yield stem, sid, i + 1, cid, ({'color': rest} if rest else None), None


def okey(cid, opt):
    return cid + '|' + (json.dumps(opt, sort_keys=True) if opt else '')


def plan(a):
    cards = C.cards()
    post = C.load(a.passed)['items']
    qa = C.load(a.qa)
    nl = {r['id']: r['status'] for r in C.load(a.noloss)['rows']}
    passed = {v['card_id'] for v in post.values() if v.get('ok')}
    si = C.stills_index()
    R = {j['id']: j for j in C.load(C.rp('status', 'render-jobs.json'))['jobs']}
    L = C.load(C.rp('status', 'render-ledger.json'))['jobs']
    ret = C.load(C.rp('assets', 'renders', 'fb122-stills-retakes-2026-12-18', 'index.json'))['items']
    retaken = {c for it in ret for c in it['covers_job_ids']}
    sel = {}
    for f in sorted(glob.glob(C.rp('data', 'selections', '*.json'))):
        for stem, sid, n, cid, opt, sku in picks_of(f):
            sel.setdefault(okey(cid, opt), []).append(dict(stem=stem, slot=sid, n=n, cid=cid, opt=opt, sku=sku))
    sel_cards = {}
    for k, v in sel.items():
        sel_cards.setdefault(v[0]['cid'], []).extend(v)
    out, skipped = [], {}

    def skip(why, key):
        skipped.setdefault(why, []).append(key)

    def tour_of(cid):
        return any(TOUR.match(p['stem']) for p in sel_cards.get(cid, []))

    seen_cards_with_job = set()
    for j in R.values():
        if j['stage'] != 'still':
            continue
        cid = j['product']['card_id']
        seen_cards_with_job.add(cid)
        st = str(j.get('status'))
        if st.startswith('duplicate'):
            continue
        key = j['id']
        if cid in passed:
            skip('passed (fb122-post ok)', key); continue
        if nl.get(cid) != 'ok':
            skip(f'not sellable (no-loss {nl.get(cid)})', key); continue
        if cid in si:
            skip('has a published wheel-studio still', key); continue
        if st.startswith('pinned'):
            skip('pinned: not in the current selection', key); continue
        if key in retaken:
            skip('retaken in FB122 (second take waits on QA)', key); continue
        v = (qa.get(key) or {}).get('verdict')
        if v == 'pass':
            skip('QA pass; only the post framing failed (code reframe, no new call)', key); continue
        e = L.get(key) or {}
        take = 2 if e.get('output') else 1
        rs = [x for x in ((qa.get(key) or {}).get('reasons') or []) if not x.startswith(('info', 'post'))]
        if v == 'borderline' and rs and rs[0].startswith('registry:'):
            skip('QA borderline on the job registry only (the pixels are of the card the FB122 jobmap pins): QA re-verdict, no new call', key); continue
        if v == 'borderline' and rs and 'colourfix2' in rs[0]:
            skip('QA borderline colour, QA names colourfix2 in code: no new call', key); continue
        out.append(dict(id=key, source='registry', style=j['style'], room=j['room'], slot=j['slot'], option=j['option'],
                        card_id=cid, pick_option=j['product'].get('option'), sku=j['product'].get('sku'), take=take,
                        prev_qa=v, prev_qa_reasons=(qa.get(key) or {}).get('reasons'), tour=tour_of(cid),
                        default=j['option'] == 1, dims=j['product'].get('dimensions_cm')))
    used_ids = set(R) | set(L)
    done_var = set()
    for k, ps in sel.items():
        p0 = ps[0]
        cid = p0['cid']
        if cid in seen_cards_with_job or not cards.get(cid):
            if not cards.get(cid):
                skip('no card', k)
            continue
        if (cards[cid].get('slot') or '') in PRINT_CARD_SLOTS:
            skip('print (PR1: no print still until written rights)', k); continue
        if cid in passed:
            skip('passed (fb122-post ok)', k); continue
        if nl.get(cid) != 'ok':
            skip(f'not sellable (no-loss {nl.get(cid)})', k); continue
        if cid in si:
            skip('has a published wheel-studio still', k); continue
        if k in done_var:
            continue
        done_var.add(k)
        ps = sorted(ps, key=lambda p: (0 if TOUR.match(p['stem']) else 1, p['n']))
        p0 = ps[0]
        room, style = p0['stem'].split('.', 1)
        room = ROOM_OF.get(room, room)
        n = p0['n']
        jid = f'R-{style}-{room}-studio-still-{p0["slot"]}-{n}'
        while jid in used_ids:
            n += 1
            jid = f'R-{style}-{room}-studio-still-{p0["slot"]}-{n}'
        used_ids.add(jid)
        f = P.facts(cards[cid], p0['opt'])
        out.append(dict(id=jid, source='selection', style=style, room=room, slot=p0['slot'], option=p0['n'], card_id=cid,
                        pick_option=p0['opt'], sku=p0['sku'], take=1, prev_qa=None, prev_qa_reasons=None,
                        tour=any(TOUR.match(p['stem']) for p in ps), default=p0['n'] == 1, dims=f['size_cm'],
                        in_selections=sorted({p['stem'] + '/' + p['slot'] for p in ps})))
    out.sort(key=lambda r: (r['slot'] == 'shower-curtain', not r['tour'], not r['default'], r['take'], r['style'], r['room'], r['id']))
    for i, r in enumerate(out):
        r['order'] = i + 1
    doc = dict(id='stills-fb123-jobs', date='2026-12-19', by='render-agent (FB123)', rules=__doc__.split('RULES (the plan):')[1].strip(),
               sources=dict(passed=os.path.relpath(a.passed, C.rp()) if a.passed.startswith(C.rp()) else 'assets/renders/fb122-post-2026-12-18/index.json (brand-launch branch)',
                            qa='qa/qa-fb122-stills-2026-12-18.json (brand-launch branch)', sellable='scripts/economics/no_loss.py --json (status ok), run 2026-12-19'),
               counts=dict(planned=len(out), tour=sum(r['tour'] for r in out), new_cards=sum(r['source'] == 'selection' for r in out),
                           second_takes=sum(r['take'] == 2 for r in out), skipped={k: len(v) for k, v in skipped.items()}),
               jobs=out, skipped=skipped)
    C.save_json(C.rp(JOBS), doc)
    print(json.dumps(doc['counts'], indent=1))


# ---------------------------------------------------------------- the run
def job_of(r, R):
    """a gemini_run job dict for one plan row: the registry job when there is one, the prompt rebuilt now from the card
    and the sidecars (status/stills-shape.json, stills-measured-hex.json), the output in scratch."""
    card = C.cards()[r['card_id']]
    f = P.facts(card, r.get('pick_option'))
    prompt = r.get('prompt_override') or P.still(f)
    base = dict(R.get(r['id']) or {})
    j = dict(base or dict(id=r['id'], style=r['style'], room=r['room'], frame='studio', stage='still', slot=r['slot'],
                          option=r['option'], executor='gemini', depends_on=[], status='planned'),
             model='nano-banana-2 (gemini-3.1-flash-image); text only',
             output_spec={'aspect_ratio': '1:1', 'image_size': '1K'},
             inputs=[dict(role='text', note='t2i: no image in the call (studio-stills 2)')],
             estimated_cost=dict(google_usd=0.067),
             product=dict(card_id=r['card_id'], card=card.get('_path'), name=f['name'], sku=r.get('sku'), option=r.get('pick_option'),
                          colour_hex=f['hex'], colour_words=f['colour_words'], dimensions_cm=f['size_cm'], material=f['material'], lamp=f['lamp']),
             prompt=dict(template='scripts/render/prompts/still.txt' if not r.get('prompt_override') else 'prompt_override (FB123 rewrite)', filled=prompt),
             output=scr('raw', r['id'] + '.png'))
    j['gates'] = base.get('gates') or 'gates.still'
    return j, f


def bad_prompt(p):
    return not p or any(x in p for x in ('placeholder', 'TODO', 'xxx')) or 'Studio product photograph' not in p


def record(j, f, r, e):
    d = dict(asset_id=j['id'], round=ROUND, date='2026-12-19', card_id=r['card_id'], option=r.get('pick_option'), sku=r.get('sku'),
             model='nano-banana-2 (gemini-3.1-flash-image)', settings=j['output_spec'], input='none (text only)',
             seed='not seedable (Gemini image API: no seed parameter)', prompt=j['prompt']['filled'], prompt_sha=e.get('prompt_sha'),
             hex=f.get('hex'), hex_source=f.get('hex_src'), shape=f.get('shape'), take=r['take'], earlier=e.get('earlier'),
             ledger='status/render-ledger.json#' + j['id'], state=e.get('state'), gates=e.get('gates'))
    C.save_json(C.rp('assets', 'prompts', ROUND, j['id'] + '.json'), d)


def run(a):
    doc = C.load(C.rp(JOBS))
    R = {j['id']: j for j in C.load(C.rp('status', 'render-jobs.json'))['jobs']}
    rd = C.load(C.rp('status', 'render-jobs.json'))
    G.GATE_DEFS.update(rd.get('gates') or {})
    L = G.Ledger(C.rp(G.CFG['ledger_file']))
    S = G.State(list(R.values()), L, G.approvals(C.rp(G.CFG['approvals_file'])))
    rows = doc['jobs'] + list(doc.get('reject_retries') or [])
    if a.ids:
        want = a.ids.split(',')
        rows = [r for r in rows if r['id'] in want]
    else:
        rows = [r for r in rows if not (L.get(r['id']).get('round') == ROUND and L.get(r['id']).get('state') in G.BILLED_STATES)]
        rows = rows[:a.next] if a.next else rows
    plan_ = []
    for r in rows:
        j, f = job_of(r, R)
        if bad_prompt(j['prompt']['filled']):
            print('  skip', r['id'], '- bad prompt'); continue
        e = L.get(j['id'])
        if e.get('state') == 'sending':
            print('  skip', r['id'], '- sending in the ledger'); continue
        if e.get('round') == ROUND and e.get('state') in G.BILLED_STATES and not a.ids:
            continue
        plan_.append((r, j, f))
    est = sum(G.live_price(j) for _, j, _ in plan_)
    print(f"{'LIVE' if a.live else 'DRY'}: {len(plan_)} stills, est ${est:.2f}; ledger spent ${L.d['spent_usd']:.2f}; cap ${a.cap_usd:.2f}")
    if not a.live:
        for r, j, f in plan_[:5]:
            print(' ', r['id'], '|', f.get('hex'), f.get('hex_src'), '|', j['prompt']['filled'][:300])
        return 0
    if a.cap_usd <= 0:
        print('refused: --live needs --cap-usd')
        return 2
    os.makedirs(scr('raw'), exist_ok=True)
    os.makedirs(scr('take1'), exist_ok=True)
    interval = 60.0 / max(1, G.CFG['runner']['rpm'])
    last, ran = 0.0, 0
    for r, j, f in plan_:
        price = G.live_price(j)
        if L.d['spent_usd'] + price > a.cap_usd:
            L.event(f'stills_fb123: stop at the cap {a.cap_usd} before {j["id"]} (spent {L.d["spent_usd"]})')
            print(f'STOP: cap ${a.cap_usd:.2f} (spent ${L.d["spent_usd"]:.2f}); next was {j["id"]}')
            return 4
        e = dict(L.get(j['id']))
        earlier = list(e.get('earlier') or [])
        billed = 0.0
        if e:
            kept = None
            if e.get('output') and os.path.exists(e['output']):
                kept = scr('take1', j['id'] + '.png')
                if not os.path.exists(kept):
                    shutil.copy2(e['output'], kept)
            billed = e.get('billed_prior_usd') or (e.get('cost_usd', 0) if e.get('state') in G.BILLED_STATES else 0)
            earlier.append(dict(output=kept or e.get('output'), state=e.get('state'), gates=e.get('gates'), prompt_sha=e.get('prompt_sha'),
                                finished=e.get('finished'), cost_usd=e.get('cost_usd'), qa_verdict=r.get('prev_qa'),
                                qa_reasons=r.get('prev_qa_reasons'), round=e.get('round')))
        L.set(j['id'], state='retake' if e else 'planned', billed_prior_usd=round(billed, 4), earlier=earlier, round=ROUND,
              card_id=r['card_id'], option=r.get('pick_option'), note=r.get('why') or 'FB123 new studio still (no passed still)')
        rc = G.run_one(j, S, L, price, interval, last)
        last = time.time()
        ran += 1
        e2 = L.get(j['id'])
        record(j, f, r, e2)
        note = str(e2.get('note') or '')
        if rc == 'http-stop' or e2.get('http') in (429, 403) or any(w.lower() in note.lower() for w in STOP_WORDS):
            L.event(f'stills_fb123: stop after {j["id"]} (http {e2.get("http")}: {note[:120]})')
            print('HTTP/billing stop:', e2.get('http'), note[:160])
            return 5
    print(f'ran {ran}; ledger spent ${L.d["spent_usd"]:.2f}')
    return 0


# ---------------------------------------------------------------- the review folder
def review(a):
    import stills_review as V
    doc = C.load(C.rp(JOBS))
    L = C.load(C.rp('status', 'render-ledger.json'))['jobs']
    eye = C.load(a.eye) if a.eye else {}
    extra = C.load(a.extra) if a.extra else {}
    out = a.out if os.path.isabs(a.out) else C.rp(a.out)
    os.makedirs(out, exist_ok=True)
    items = []
    ex = list(extra.get('jobs') or [])
    ex_ids = {r['id'] for r in ex}  # a code-fixed version replaces the raw take of the same job
    rows = [r for r in list(doc['jobs']) + list(doc.get('reject_retries') or []) if r['id'] not in ex_ids] + ex
    for r in rows:
        e = L.get(r['id']) or {}
        src = r.get('png_src') or (e.get('output') if e.get('round') == ROUND else None)
        if not src or not os.path.exists(src):
            continue
        card = C.cards()[r['card_id']]
        f = P.facts(card, r.get('pick_option'))
        dst = os.path.join(out, r['id'] + '.png')
        shutil.copy2(src, dst)
        own2 = any(x.get('round') == ROUND for x in (e.get('earlier') or []))  # a second take within FB123 (after the eye check)
        ear = (e.get('earlier') or [{}])[-1] if r.get('take', 1) > 1 or r.get('png_src') or own2 else {}
        g = r.get('gates') or {k: v for k, v in (e.get('gates') or {}).items() if k != 'deferred'}
        it = dict(id=r['id'], card_id=r['card_id'], sku=r.get('sku'), option=r.get('pick_option'), option_value=f.get('option_value'),
                  hex_used=f.get('hex'), hex_source=f.get('hex_src'), colour_words=f.get('colour_words'), unit=P.unit_of(f),
                  shape_line=(f.get('shape') or {}).get('shape'), not_line=(f.get('shape') or {}).get('not'), staging=P.staging(f).strip(),
                  png=os.path.relpath(dst, C.rp()), prompt_record=f'assets/prompts/{ROUND}/{r["id"]}.json' if not r.get('png_src') else None,
                  kind=r.get('kind') or ('second take (FB123 eye reject or check)' if own2 else 'second take' if r.get('take') == 2 else 'first take'), tour=r.get('tour'),
                  previous_qa=r.get('prev_qa'), state=r.get('state') or e.get('state'), auto_gates=g,
                  auto_gates_pass=(r.get('auto_pass') if 'auto_pass' in r else e.get('state') == 'generated'),
                  eye=eye.get(r['id']), note=r.get('note'),
                  _new=dst, _old=ear.get('output'), style=r['style'])
        it['new_auto_gates'] = g
        items.append(it)
    for st in V.STYLES + ('warm-modern',):
        sub = [it for it in items if it['style'] == st]
        if sub:
            V.sheet(sub, os.path.join(out, f'sheet-{st}.jpg'))
    clean = [{k: v for k, v in it.items() if not k.startswith('_') and k != 'new_auto_gates'} for it in items]
    idx = dict(id=ROUND, date='2026-12-19',
               note='FB123 new studio stills on Gemini (nano-banana-2, 1K 1:1, text only: no image in any call), for sellable products with no '
                    'passed still, plus the decisions on the 6 FB122 eye rejects. Review only: nothing here is published; each still still needs '
                    'studio.py matte + check2.py and QA before the site.',
               plan=JOBS, auto_gate_note='dE00_vs_card is the raw median of every non-backdrop pixel against one hex, exposure not matched; it '
                    'fails most dark products and textiles and is not the colour verdict (check2.py after studio.py decides, studio-stills 4). '
                    'ratio_vs_card in a 3/4 view reads the projected box, so it is "check", not a fail.',
               count=len(clean), auto_pass=sum(1 for i in clean if i['auto_gates_pass']),
               eye_summary={k: sum(1 for i in clean if str(i.get('eye') or '').startswith(k)) for k in ('ok', 'check', 'reject')}, items=clean)
    C.save_json(os.path.join(out, 'index.json'), idx)
    print(len(clean), 'items;', idx['auto_pass'], 'pass the auto gates;', out)


def main(argv=None):
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('plan')
    p.add_argument('--passed', required=True)
    p.add_argument('--qa', required=True)
    p.add_argument('--noloss', required=True)
    p = sp.add_parser('run')
    p.add_argument('--ids', default='')
    p.add_argument('--next', type=int, default=0)
    p.add_argument('--live', action='store_true')
    p.add_argument('--cap-usd', type=float, default=0)
    p = sp.add_parser('review')
    p.add_argument('out')
    p.add_argument('--eye', default='')
    p.add_argument('--extra', default='')
    a = ap.parse_args(argv)
    return {'plan': plan, 'run': run, 'review': review}[a.cmd](a) or 0


if __name__ == '__main__':
    sys.exit(main())
