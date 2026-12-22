"""stills_post_retake_fb123.py: the retakes of the FB123 studio stills that failed MOCK40's studio post (2026-12-19).
The failure list: assets/renders/fb123-post-2026-12-19/index.json on claude/agent-system-brand-launch-ax87dv (commit
10c4777b or later; read with git show, not merged). Text only (nano-banana-2, 1K, 1:1): no image in any call (studio-stills
2); one take each (studio-stills 7: an id that already had its retake is listed as a second reject, not shot).

The prompt is the FB123 one, rebuilt from the card and the sidecars (status/stills-shape.json, stills-measured-hex.json), with
the shape, size, not and colour lines that passed QA unchanged. Only framing, shadow, separation and lamp-state lines are
added (or, for the hanging pendants, the staging line replaced by a framing one), per post cause:
  shadow    the shadow fell to the left in the raw: key light firmly from the upper left, a soft shadow to the lower right
  matte     torn by the code matte even with lit+rim: a gentle tonal separation from the cream, a soft contact shadow, no
            light edge melting into the cream, no glow; lamps lit only when their card's lighting says so
  edge      check2 raw edge / circle: the whole product well inside the frame, the backdrop even out to the frame edges
  pendant   check2 centre / circle: a short cord and canopy in frame, the whole product centred, 0.68-0.76 incl. the cord
  shadowlen check2 shadow r: a short tight contact shadow
  pad       MOCK39/40 torn notch and broken shadow edge: crisp complete corners and one continuous shadow

usage:
  python3 scripts/render/stills_post_retake_fb123.py plan --post <fb123-post index.json>
  python3 scripts/render/stills_post_retake_fb123.py run [--live --cap-usd N]
  python3 scripts/render/stills_post_retake_fb123.py review <out dir> [--eye eye.json] [--gates gates.json]
"""
from __future__ import annotations

import copy
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402
import stills_fb123 as M  # noqa: E402
from prompts import fill as P  # noqa: E402

JOBS = 'status/stills-fb123-post-retake-jobs.json'
ROUND = 'fb123-post-retake-2026-12-19'
POST = 'assets/renders/fb123-post-2026-12-19/index.json (branch claude/agent-system-brand-launch-ax87dv, commit 965405f1)'

SHADOW = ('Light and shadow, strictly: the one key light is high on the upper left of the frame, so the product\'s lit side faces '
          'left and its only shadow falls to the lower right of it, soft and short{wall}. Nothing darkens the backdrop on the left '
          'side of the product: no shadow to the left, no second shadow.')
SEP = ('For a clean cut-out: the product stands clearly apart from the backdrop, with a gentle tonal separation all round its '
       'outline; its lightest edges and faces read a touch darker and warmer than the paper (soft light, never blown out), so no '
       'edge of the product melts into the off-white backdrop. No glow, no bright rim, no light spill on the backdrop. {shadow}')
SEP_FLOOR = 'One soft, short, continuous contact shadow directly under it, falling slightly to the lower right, its edge soft and unbroken, ending close to the product.'
SEP_WALL = 'One soft, short, continuous shadow on the wall to the lower right of it, its edge soft and unbroken, ending close to the product.'
EDGE = ('Framing: the whole product sits well inside the square, filling about 68 percent of the frame, with wide, even, empty '
        'backdrop margins on every side; the backdrop keeps one even tone right out to all four edges of the frame, no vignette, '
        'no darker corners, no edge or end of the paper visible.')
PENDANT_STAGING = ('It hangs on a short length of its cord, about half the height of the shade, from a small round ceiling canopy; the '
                   'canopy, the short cord and the shade together are the whole product, centred in the square both ways and filling '
                   'about 70 percent of the frame height, with even empty backdrop above the canopy and below the shade; nothing runs '
                   'out of the frame and no ceiling is shown.')
PENDANT_ADD = 'No shadow on the backdrop: the lamp hangs well clear of it.'
CENTRE = ('Framing: the whole product centred in the square both ways, filling about 72 percent of the frame, with even empty '
          'margins on every side; one soft, short contact shadow just under it to the lower right.')
SHADOWLEN = ('Framing and shadow: the whole product, handles included, sits well inside the square, filling about 68 percent of the '
             'frame with wide even margins; its only shadow is a small, tight, soft contact shadow just under the base, reaching no '
             'further than about a tenth of its width to the lower right; no long cast shadow.')
PAD = ('The whole pad sits well inside the square with wide even margins, all four corners crisp, square and complete, nothing cut '
       'or notched.')
FILL80 = 'the product centred and filling about 80 percent of the square frame'
FILL70 = 'the product centred and filling about 70 percent of the square frame'

# qa id (post cause group) -> job ids; the post's own 'why' is read from the index
GROUPS = [
    ('post 1: shadow side', 'shadow', ['R-japandi-hall-studio-still-umbrella-stand-1', 'R-modern-country-master-studio-still-bedside-sconces-1',
                                       'R-nordic-hall-studio-still-umbrella-stand-1', 'R-nordic-hall-studio-still-wall-hooks-2',
                                       'R-warm-modern-bath-studio-still-vanity-sconces-3']),
    ('post 2: torn matte', 'matte', ['R-japandi-hall-studio-still-table-lamp-1', 'R-japandi-hall-studio-still-table-lamp-2',
                                     'R-japandi-hall-studio-still-table-lamp-4', 'R-japandi-hall-studio-still-table-lamp-5',
                                     'R-modern-country-dining-studio-still-kitchen-sconce-2', 'R-modern-country-dining-studio-still-mug-set-2',
                                     'R-modern-country-dining-studio-still-bench-pad-2', 'R-modern-country-hall-studio-still-console-vessel-4',
                                     'R-nordic-dining-studio-still-centerpiece-vase-2', 'R-nordic-hall-studio-still-bench-cushion-2',
                                     'R-nordic-hall-studio-still-exterior-wall-light-1', 'R-boho-hall-studio-still-console-vessel-1']),
    ('post 3: check2 raw edge', 'edge', ['R-boho-hall-studio-still-hanging-planter-1', 'R-japandi-hall-studio-still-ceiling-light-2']),
    ('post 3: check2 pendant framing', 'pendant', ['R-modern-country-dining-studio-still-dining-pendant-1', 'R-nordic-dining-studio-still-dining-pendant-2',
                                                   'R-nordic-master-studio-still-pendant-1', 'R-nordic-master-studio-still-pendant-9']),
    ('post 3: check2 shadow length', 'shadowlen', ['R-nordic-master-studio-still-planter-1']),
    ('post 4: MOCK39/40 pad', 'pad', ['R-mediterranean-kitchen-studio-still-bench-pad-1']),
]


def _scr(*p):
    return os.path.join(C.scratch_root(), 'fb123-post-retake', *p)


def _patch():
    M.JOBS, M.ROUND, M.scr = JOBS, ROUND, _scr


def card_lit(card):
    """the card says the lamp is lit: a lighting record with a light type or a colour temperature"""
    lg = card.get('lighting')
    return isinstance(lg, dict) and bool(lg.get('light_type') or lg.get('color_temp_k'))


def compose(group, f, card, hanging):
    """-> (prompt, added line, notes). The shape/size/not/colour lines come from P.still unchanged."""
    f = copy.deepcopy(f)
    sh = dict(f.get('shape') or {})
    notes = []
    wall = f.get('placement') == 'wall'
    if group == 'matte' and (f.get('lamp') or sh.get('lit')) and not card_lit(card) and not sh.get('unlit'):
        sh.pop('lit', None); sh['unlit'] = True; f['lamp'] = False
        notes.append('lamp switched off: the card has no lighting record (lit only if the card says so)')
    if group == 'pendant' and hanging:
        sh['staging'] = PENDANT_STAGING
        notes.append('staging line replaced by the pendant framing line (cord out of frame -> short cord and canopy in frame)')
    f['shape'] = sh
    base = P.still(f)
    if group in ('edge', 'pendant', 'shadowlen', 'pad'):
        base = base.replace(FILL80, FILL70)
    if group == 'shadow':
        add = SHADOW.format(wall=' (on the wall, to the lower right)' if wall else ' (a contact shadow on the floor, to the lower right)')
    elif group == 'matte':
        add = SEP.format(shadow=SEP_WALL if wall else SEP_FLOOR)
    elif group == 'edge':
        add = EDGE + (' ' + PENDANT_ADD if f.get('placement') == 'ceiling' else '')
        if 'ceiling-light' in (f.get('slot') or '') or f.get('category') == 'lighting':
            sh['staging'] = PENDANT_STAGING
            f['shape'] = sh
            base = P.still(f).replace(FILL80, FILL70)
            notes.append('staging line replaced by the pendant framing line')
    elif group == 'pendant':
        add = (PENDANT_ADD if hanging else CENTRE)
    elif group == 'shadowlen':
        add = SHADOWLEN
    else:
        add = PAD + ' ' + SEP.format(shadow=SEP_FLOOR)
    return base.rstrip() + ' ' + add, add, notes


def plan(a):
    post = C.load(a.post)['items']
    old = C.load(C.rp(M.JOBS))
    rows = {r['id']: r for r in old['jobs'] + list(old.get('reject_retries') or [])}
    R = {j['id']: j for j in C.load(C.rp('status', 'render-jobs.json'))['jobs']}
    L = C.load(C.rp('status', 'render-ledger.json'))['jobs']
    retake_dirs = [d for d in os.listdir(C.rp('assets', 'renders')) if 'retake' in d and d != ROUND]
    cards = C.cards()
    out, second = [], []
    for qa_id, group, ids in GROUPS:
        for jid in ids:
            p = post.get(jid) or {}
            r = dict(rows.get(jid) or {})
            if not r:
                j = R[jid]
                r = dict(id=jid, source='registry', style=j['style'], room=j['room'], slot=j['slot'], option=j['option'],
                         card_id=j['product']['card_id'], pick_option=j['product'].get('option'), sku=j['product'].get('sku'), take=1,
                         tour=False, default=j['option'] == 1, dims=j['product'].get('dimensions_cm'))
            e = L.get(jid) or {}
            earlier_takes = [x for x in (e.get('earlier') or []) if x.get('output')]
            in_dirs = [d for d in retake_dirs if os.path.exists(C.rp('assets', 'renders', d, jid + '.png'))]
            cause = p.get('why') or ''
            if int(e.get('attempts') or 1) > 1 and earlier_takes or in_dirs:
                second.append(dict(qa_id=qa_id, id=jid, card_id=r['card_id'], cause=cause,
                                   why='second reject: already had its one retake (' + (
                                       f'ledger attempts {e.get("attempts")}, an earlier take in {earlier_takes[-1].get("round")}' if earlier_takes else 'in ' + ', '.join(in_dirs))
                                       + '); studio-stills 7: no third take of one method'))
                continue
            card = cards[r['card_id']]
            f = P.facts(card, r.get('pick_option'))
            hanging = 'floor of the backdrop' not in P.staging(f)
            prompt, add, notes = compose(group, f, card, hanging)
            r.pop('prompt_override', None)
            r.update(take=int(r.get('take') or 1) + 1, qa_id=qa_id, group=group, cause=cause, post_src=p.get('src'),
                     post_recipe=p.get('recipe'), added_line=add, prompt_notes=notes, prompt_override=prompt,
                     kind='post retake (framing / shadow / separation line added; shape and colour lines unchanged)',
                     prev_qa=p.get('qa'), why=f'MOCK40 studio post {qa_id}: {cause}')
            out.append(r)
    for i, r in enumerate(out):
        r['order'] = i + 1
    doc = dict(id='stills-fb123-post-retake-jobs', date='2026-12-19', by='render-agent (FB123 post retakes)', post=POST,
               rules=__doc__.strip(), jobs=out, second_rejects_not_shot=second)
    C.save_json(C.rp(JOBS), doc)
    print(len(out), 'retakes planned;', len(second), 'second rejects:', [s['id'] for s in second])


def review(a):
    _patch()
    M.review(a)
    out = a.out if os.path.isabs(a.out) else C.rp(a.out)
    p = os.path.join(out, 'index.json')
    idx = C.load(p)
    doc = C.load(C.rp(JOBS))
    rows = {r['id']: r for r in doc['jobs']}
    gates = C.load(a.gates) if a.gates else {}
    for it in idx['items']:
        r = rows.get(it['id']) or {}
        g = gates.get(it['id']) or {}
        it.update(qa_id=r.get('qa_id'), post_cause=r.get('cause'), group=r.get('group'), added_line=r.get('added_line'),
                  prompt_notes=r.get('prompt_notes'), post_src=r.get('post_src'), post_recipe=r.get('post_recipe'),
                  new_gates=dict(auto=it.get('auto_gates'), **g))
        it['earlier_take'] = '$HD_SCRATCH/fb123-post-retake/take1/' + it['id'] + '.png'
    idx['note'] = ('FB123 retakes of the stills that failed MOCK40\'s studio post (nano-banana-2, 1K 1:1, text only: no image in any '
                   'call; one take each). The shape, size, not and colour lines that passed QA are unchanged; only framing, shadow, '
                   'separation and lamp-state lines were added (added_line). new_gates: the auto gates of the take, then the post '
                   '(studio.from_raw with the MOCK39 fade, the brand-launch studio.py, the post recipe of that id) and check2.py spec 2.1 '
                   'with the MOCK40 gate. Review only: nothing here is published; QA decides.')
    idx['post'] = POST
    idx['second_rejects_not_shot'] = doc.get('second_rejects_not_shot')
    C.save_json(p, idx)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('plan')
    p.add_argument('--post', required=True)
    p = sp.add_parser('run')
    p.add_argument('--ids', default='')
    p.add_argument('--next', type=int, default=0)
    p.add_argument('--live', action='store_true')
    p.add_argument('--cap-usd', type=float, default=0)
    p = sp.add_parser('review')
    p.add_argument('out')
    p.add_argument('--eye', default='')
    p.add_argument('--extra', default='')
    p.add_argument('--gates', default='')
    a = ap.parse_args(argv)
    if a.cmd == 'plan':
        return plan(a) or 0
    if a.cmd == 'run':
        _patch()
        return M.run(a) or 0
    return review(a) or 0


if __name__ == '__main__':
    sys.exit(main())
