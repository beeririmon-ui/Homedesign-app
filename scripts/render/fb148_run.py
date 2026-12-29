"""fb148_run.py: the paid Google run of FB148 (2026-12-25) over status/run-list-2026-12-23.json, room by room.

FB148 (docs/studio-rules.md, status/decisions.json): the owner approved up to $50 in total; Google gets at most $46 of NEW spend.
The start point is the combined ledger total before the first call (render-ledger.json + render-ledger-sweep.json): BASE_USD.
So --cap-usd is a value of the COMBINED total and can never pass BASE_USD + 46. Every call counts, also a retake and the smoke.
Seedream has no credit: its stills wait and never move to Google, and an edit that needs one of them waits too.
The one modern-country/master job of the package waits on the original clay (branch claude/render-gemini-run): HOLD_ROOMS.

usage (HD_SCRATCH set):
  gemini_run.py runlist --live --approval FB148 --cap-usd 124.40 --ids <run list ids>   the only way to a paid call (live() below)
        --retake   the second and last take of an id (a third is refused)
  fb148_run.py cfg <style>/<room>/<frame>      writes $HD_SCRATCH/fb148/<frame>/cfg.json (published layers below, then the run list steps)
  fb148_run.py accept|reject <still id> [why]  the eye verdict on a still; an edit only takes an accepted still
  fb148_run.py plan [rank]                     what can run, what waits
  fb148_run.py chain <style>/<room>/<frame> d|o --cap-usd N   edits + cuts in run order, stops at the first billing or access error
  fb148_run.py status                          spend against the cap
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gemini_run as g  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
RUNLIST = os.path.join(REPO, 'status/run-list-2026-12-23.json')
MAIN = os.path.join(REPO, 'status/render-ledger.json')
SWEEP = os.path.join(REPO, 'status/render-ledger-sweep.json')
VERDICTS = os.path.join(REPO, 'status/render-fb148-verdicts.json')
PROMPTS = os.path.join(REPO, 'assets/prompts/fb148-wheels-2026-12-25')
BASE_USD = 78.4084   # render-ledger 72.3523 + sweep 6.0561, read before the first FB148 call
NEW_USD = 46.0
MAX_TAKES = 2
MIN_FREE_GB = 1.0
FIX_USD = 5.0
QA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fb148_qa.json')
QA3_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fb148_qa3.json')
F150_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fb150_sku.json')
L2_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fb148_l2.json')
SKU_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fb148_sku.json')
RUNLIST2 = os.path.join(REPO, 'status/run-list-2026-12-26.json')
# the second run (the coordinator, 2026-12-26, inside the same $46): the rooms FB149 opened, in this order
NEXT = [('japandi', 'hall'), ('mediterranean', 'hall'), ('boho', 'hall'), ('japandi', 'work'), ('mediterranean', 'work'), ('modern-country', 'work'), ('boho', 'work'), ('boho', 'bath')]
ROOMS = [('nordic', 'hall'), ('nordic', 'girl'), ('nordic', 'boy'), ('modern-country', 'hall'), ('modern-country', 'boy'),
         ('modern-country', 'girl'), ('boho', 'boy'), ('boho', 'girl'), ('mediterranean', 'boy'), ('mediterranean', 'girl'),
         ('japandi', 'girl'), ('japandi', 'boy'), ('mediterranean', 'bath')]
ROOMS += NEXT
# FB150 (docs/studio-rules.md, the owner, 2026-12-26: no budget limit), for status/run-list-2026-12-26.json and the open QA rows only. The coordinator's
# working stop: $125 of new money over both providers, counted from the ledgers at that moment.
FB150_GOOGLE = 123.6211
FB150_SEEDREAM = 9.579
FB150_NEW = 276.3789      # was 125.0: FB153 (the owner, 2026-12-29) removed the working stop of $248.62; the stop is a 402 from Google. The runner still wants a number: $400 in all
FB150_CAP = round(FB150_GOOGLE + FB150_NEW, 4)
SEEDREAM_LEDGER = os.path.join(REPO, 'status/seedream-ledger.json')
MORE = [('nordic', 'work'), ('nordic', 'master'), ('nordic', 'bath'), ('modern-country', 'master'), ('modern-country', 'bath'), ('japandi', 'master'), ('japandi', 'bath'),
        ('mediterranean', 'kitchen'), ('mediterranean', 'master'), ('boho', 'kitchen'), ('boho', 'master'),
        ('warm-modern', 'kitchen'), ('warm-modern', 'boy'), ('warm-modern', 'girl'), ('warm-modern', 'bath'), ('warm-modern', 'master'), ('mediterranean', 'living')]      # FB154 curtains, 2026-12-29
HOLD_ROOMS = {('modern-country', 'master'): 'waits on the original clay (branch claude/render-gemini-run)'}
PUB = {('nordic', 'master', 'MB0'): 'assets/renders/master/nordic/fb128-2026-12-19/manifest-wheels-fb128-MB0.json',
       ('nordic', 'master', 'MB1'): 'assets/renders/master/nordic/fb128-2026-12-19/manifest-wheels-fb128-MB1.json',
       ('modern-country', 'master', 'MB1'): 'assets/renders/master/modern-country/fb130-2026-12-20/manifest-wheels-fb130-r4-MB1.json',
       ('nordic', 'hall', 'H0'): 'assets/renders/master/nordic/fb128-2026-12-19/manifest-wheels-fb128-H0.json',
       ('nordic', 'boy', 'K-boy'): 'assets/renders/boy/nordic/fb130-2026-12-20/manifest-wheels-fb130-K-boy.json',
       ('nordic', 'girl', 'K-girl'): 'assets/renders/girl/nordic/fb130-2026-12-20/manifest-wheels-fb130-K-girl.json'}
for _s, _r, _f, _m in (('modern-country', 'master', 'MB0', 'master/modern-country/fb130-2026-12-20/manifest-wheels-fb130-r3-MB0.json'),
                       ('nordic', 'bath', 'B2', 'bath/nordic/fb130-2026-12-20/manifest-wheels-fb130-B2.json'),
                       ('nordic', 'bath', 'B1', 'bath/nordic/fb130-2026-12-20/manifest-wheels-fb130-B1.json'),
                       ('nordic', 'work', 'W0', 'work/nordic/fb130-2026-12-20/manifest-wheels-fb130-W0.json')):
    PUB[(_s, _r, _f)] = 'assets/renders/' + _m
BELOW = {'bedspread': 'cushions'}   # a new default that lies under a published one
CANVAS = (2720, 1530)
CODE_SLOTS = {'framed-prints'}   # FB67/FB78: the seller's artwork by homography in code, $0 (an edit from text would invent another picture)


# Three more edits, one call each, no second take (the coordinator, 2026-12-25, inside the same $46): the two H0 re-edits below, and the
# second take of the nordic girl pillowcase option (that one is a normal --retake of its run list id).
_TAIL = ('Lit only by the light already in image 1 (soft daylight from the window on the left); its shadow falls to the right and slightly toward the camera, '
         'soft edges, no hard black shadow. No glow, light rim or pale outline around the product, no rectangular patch, box edge or seam anywhere. No lettering, logo or brand name. '
         'Add nothing else. Everything else in image 1 stays exactly the same: the camera, the framing, the walls, the floor, the bench, the console, the colours and the light.')
_HEAD = ('Image 1 is the photograph to edit; keep its exact framing and camera: do not zoom, crop, widen or re-frame it. '
         'Image 2 is our own studio photo of the product, a shape and colour reference only. ')
EXTRA = {
    'RL-nordic-hall-H0-x-bench-cushion': dict(
        slot='bench-cushion', card_id='bench-cushion-aliexpress-linen-look-box-cushion-110x35x5', still='R-nordic-hall-studio-still-bench-cushion-1',
        crop=[0, 900, 1120, 1530], box_px=[0, 1166, 646, 1478],
        prompt=_HEAD + 'In image 1, add ONLY one boxed bench cushion, the product in image 2: 110 cm long, 35 cm deep, 5 cm thick, matte linen-look weave, rice grey (light warm grey-beige). '
        'It lies flat on the wooden seat of the bench on the left and covers the whole depth of the seat, from the backrest to the front edge of the seat; its front edge runs exactly '
        'parallel to the front edge of the seat and stops just at it, it does not hang over it. The whole front face of the cushion, 5 cm high, is visible and complete along its full length, '
        'with a crisp piped edge above and below, and a thin contact shadow where it touches the wood. The cushion is matte fabric, not vinyl, no shine. ' + _TAIL),
    'RL-nordic-hall-H0-x-storage-boxes': dict(
        slot='storage-boxes', card_id='storage-boxes-cj-cotton-rope-lidded-basket-46x36-white', still='R-nordic-hall-studio-still-storage-boxes-1',
        crop=[1480, 990, 2440, 1530], box_px=[1765, 1245, 2043, 1499],
        prompt=_HEAD + 'In image 1, add ONLY one lidded cotton-rope basket, the product in image 2: 46 cm wide and 36 cm tall, off-white coiled cotton rope, a flat round lid with one loop handle '
        'on top and two small side handles. It stands on the wooden floor under the console table, between its legs, centred at about 0.44 of the width of image 1, its base at about 0.94 of the height. '
        'True size: about 29% of the width and about 47% of the height of image 1, lid and handle included. It sits flat and firmly on the floor: a clean, smooth, symmetrical oval base line and a soft dark '
        'contact shadow right under and just around the base. Smooth, clean sides. ' + _TAIL),
}


class Refused(Exception):
    pass


def scr():
    s = os.environ.get('HD_SCRATCH', '')
    if not s:
        raise SystemExit('HD_SCRATCH is not set')
    return s


def total():
    sd = json.load(open(SEEDREAM_LEDGER))['spent_usd'] - FB150_SEEDREAM       # Seedream money since FB150 counts in the same stop
    return round(sum(json.load(open(p))['spent_usd'] for p in (MAIN, SWEEP)) + max(0, sd), 4)


def _refix(j):
    """a fix job names the published composite and the plate as inputs: here the base is built from the cfg, so only the still stays; the crop goes round the published layer"""
    pub = PUB.get((j['style'], j['room'], j['frame']))
    if not pub:
        return
    m = json.load(open(os.path.join(REPO, pub)))
    j['plate'] = m['plate']
    r = next((r for r in m['layers'] if r['slot'] == j['slot']), None)
    b = j.get('box_px')
    if not b and r:
        import cv2
        import numpy as np
        ys, xs = np.nonzero(cv2.imread(os.path.join(REPO, os.path.dirname(pub), r['layer']), -1)[..., 3] > 127)
        b = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
    crop = j['inputs'][0].get('crop_px')
    if not crop and b:
        w = min(2720, max(900, 2.4 * (b[2] - b[0]), 2.2 * (b[3] - b[1]) * 16 / 9))
        h = w * 9 / 16
        x, y = min(max((b[0] + b[2] - w) / 2, 0), 2720 - w), min(max((b[1] + b[3] - h) / 2, 0), 1530 - h)
        crop = [int(x), int(y), int(x + w), int(y + h)]
    j.update(box_px=b, inputs=[j['inputs'][0], j['inputs'][-1]], wheel_step=dict(kind=j['kind'], slot=j['slot'], product=j['card_id'], crop=crop, aspect='16:9'))
    if j['kind'] == 'default':
        import re
        j['prompt'] = re.sub(r', at the spot of the [^.;]*; replace that [a-z ]+\.', '.', j['prompt'])


def crop_round(b, k=2.4):
    """a 16:9 crop round a box: the room round the product stays readable, a small product is not lost"""
    w = min(2720, max(900, k * (b[2] - b[0]), (k - .2) * (b[3] - b[1]) * 16 / 9))
    h = w * 9 / 16
    x, y = min(max((b[0] + b[2] - w) / 2, 0), 2720 - w), min(max((b[1] + b[3] - h) / 2, 0), 1530 - h)
    return [int(x), int(y), int(x + w), int(y + h)]


PLACE_FILE = os.path.join(HERE, 'fb150_place.json')


def _place(J):
    """FB150: the place of a slot, looked at on the real plate (fb150_place.json: "<style>-<room>-<frame>" -> slot -> box, text, what, stage, size, crop, swap).
    The list draws its boxes from the plan camera; where the plate has no surface there, the box and the words of the place come from here."""
    if not os.path.exists(PLACE_FILE):
        return
    import re
    T = json.load(open(PLACE_FILE, encoding='utf-8'))
    for f_, d_ in T.items():        # a default whose first choice failed fidelity: the option the coordinator named stands in its place
        for sl, x in d_.items():
            if x.get('new_card'):       # a default the designer replaced by another product (a ruling with its file): the job takes that card, its still comes from 'use'
                k = 'RL-' + f_ + '-d-' + sl
                cd = json.load(open(os.path.join(REPO, x['new_card']), encoding='utf-8'))
                J[k] = dict(J[k], card_id=cd['id'], card=x['new_card'], option=None, size_cm=cd.get('dimensions_cm'), first_choice=J[k].get('card_id'), substitution=x['new_card_why'],
                            inputs=[J[k]['inputs'][0], dict(role='our studio still, checked against the SKU', produced_by='RL-still-f150-' + x['new_still'])],
                            wheel_step=dict(J[k]['wheel_step'], product=cd['id']))
            if not x.get('sub'):
                continue
            pre = 'RL-' + f_ + '-'
            o = next((q for q in J.values() if q['id'].startswith(pre + 'o') and q['slot'] == sl and q.get('card_id') == x['sub']), None)
            k = pre + 'd-' + sl
            if o and k in J:
                J[k] = dict(J[k], card_id=o['card_id'], card=o.get('card'), option=o.get('option'), inputs=o['inputs'], substitution='default by substitution, first choice failed fidelity',
                            first_choice=J[k].get('card_id'), wheel_step=dict(J[k]['wheel_step'], product=o['card_id']))
                J[o['id']] = dict(o, dropped='it is the default of this slot (default by substitution, first choice failed fidelity)')
                for q in [q for q in J if q.startswith(pre + 'o') and J[q]['slot'] == sl and J[q].get('prompt')]:
                    t = re.sub(r'replace ONLY the .*? with (a set of|one|\d)', r'replace ONLY the product that is in that spot now with \1', J[q]['prompt'], count=1)
                    t = re.sub(r'Same spot and same height as the [^,]*,', 'Same spot as the old one,', t)
                    J[q] = dict(J[q], prompt=re.sub(r', about [0-9.]+ times the (height|width) of the old one', '', t))
    ST = json.load(open(F150_FILE, encoding='utf-8'))['stills']

    def seen(j):        # QA round 11: the words of the still that was checked against the SKU photo, not the card text (a wrong hue, one piece of a set, ribs)
        n = [str(q.get('produced_by') or '') for q in j.get('inputs') or []]
        t = next((ST[q[len('RL-still-f150-'):]] for q in n if q.startswith('RL-still-f150-') and q[len('RL-still-f150-'):] in ST), None)
        if not t or j['style'] not in ('mediterranean', 'boho'):
            return None
        return t.get('room') or (None if re.search(r'fold|lying flat|one on the other', t['text']) else t['text'].rstrip('. ') + f" (main colour {t['hex']})")
    for i, j in list(J.items()):
        F_ = T.get(f"{j['style']}-{j['room']}-{j['frame']}")
        if not F_ or j['kind'] not in ('default', 'placeholder', 'option') or not j.get('prompt') or j.get('fix'):
            continue
        x = F_.get(j['slot'], {})
        if j['kind'] == 'option':
            o = x.get('options', {}).get(j.get('card_id'), {})
            j = dict(j, auto_crop=not x.get('crop'), wheel_step=dict(j['wheel_step'], **({'crop': x['crop']} if x.get('crop') else {}), **({'aspect': x['aspect']} if x.get('aspect') else {})))
            j['prompt'] = re.sub(r'; from its lowest to its highest point it is about [^:;.]*: not larger and not smaller', ': not larger and not smaller', j['prompt'])
            w_ = o.get('desc') or seen(j)
            if w_:
                w_ = w_[0].lower() + w_[1:]
                j['prompt'] = re.sub(r'replace ONLY .*?\. (?=Same spot|It )', lambda m: f'replace ONLY the product that is in that spot now, all of its pieces, with this product from image 2: {w_}. ', j['prompt'], count=1, flags=re.S)
                j['prompt'] = re.sub(r'Same spot and same height as the [^,]*,', 'Same spot as the old one,', j['prompt'])
                j['prompt'] = re.sub(r', about [0-9.]+ times the (height|width) of the old one', '', j['prompt'])
            for a, b in x.get('swap', []) + o.get('swap', []):
                j['prompt'] = j['prompt'].replace(a, b)
            if o.get('drop'):
                j['dropped'] = o['drop']
            j['prompt'] += ' ' + ' '.join(v for v in (x.get('option_add'), o.get('add')) if v) if x.get('option_add') or o.get('add') else ''
            if x.get('option_stage') or x.get('stage'):
                j['stage'] = x.get('option_stage') or x['stage']
            J[i] = j
            continue
        if not x.get('text') and not x.get('drop'):
            continue
        if x.get('drop'):
            J[i] = dict(j, dropped=x['drop'])
            continue
        b = x.get('box') or j['box_px']
        c = x.get('crop') or crop_round(b)
        j = dict(j, box_px=b, wheel_step=dict(j['wheel_step'], crop=c))
        P = j['prompt']
        a = re.search(r'(It goes |It lies flat )', P)
        z = re.search(r'\nLit only by|Lit only by', P)
        if a and z:
            w, h = c[2] - c[0], c[3] - c[1]
            mid = P[a.start():z.start()]
            keep = ' '.join(re.findall(r'(It is switched on.*?\.(?= [A-Z]|\s*$)|It is sold empty.*?\)\.|The pot holds.*?not a product\.)', mid, re.S))
            at = f"It is centred at about {(b[0] + b[2]) / 2 / w - c[0] / w:.2f} of the width of image 1 from the left and {(b[1] + b[3]) / 2 / h - c[1] / h:.2f} of its height from the top."
            size = f" True size: about {100 * (b[3] - b[1]) / h:.0f}% of the height and about {100 * (b[2] - b[0]) / w:.0f}% of the width of image 1; draw it that size, not larger and not smaller." if x.get('size', True) else ' True to its size in centimetres against the furniture.'
            head = P[:a.start()]
            w_ = x.get('what') or seen(j)
            if w_:
                head = head[:head.index('add ONLY ') + 9] + w_[0].lower() + w_[1:] + ', the product in image 2. '
            j['prompt'] = head.replace('add ONLY exactly', 'add exactly') + x['text'] + ' ' + (at if x.get('at', True) else '') + size + ' ' + keep + '\n' + P[z.start():].lstrip()
        if x.get('stage'):
            j['stage'] = x['stage']
        if x.get('one_more'):      # one take over the usual two, only where the coordinator ordered it by name; the reason stands in the file
            j['max_takes'] = MAX_TAKES + 1
        J[i] = j


def sku_of(cd, option=None):
    """the SKU id of the drawn variant: the one whose option values match the option of the job, the room size first (QA round 11: ids of another colour); else the card's own"""
    base = (cd.get('supplier') or {}).get('sku')
    ks = (cd.get('options') or {}).get('skus') if isinstance(cd.get('options'), dict) else None
    n = lambda t: str(t).lower().replace('-', ' ').strip()  # noqa: E731
    want = [n(v) for v in (option or {}).values()]
    if not ks or not want:
        return base
    room = next((k for k in ks if k.get('in_room')), next((k for k in ks if k.get('id') == base), ks[0])).get('values') or {}
    ok = [k for k in ks if all(any(w == n(v) or n(v).startswith(w + ' ') or w.startswith(n(v) + ' ') or n(v).endswith(' ' + w) for v in (k.get('values') or {}).values()) for w in want)]
    ok.sort(key=lambda k: -sum(room.get(a) == v for a, v in (k.get('values') or {}).items()))
    return ok[0]['id'] if ok else base


def runlist(path=RUNLIST):
    d = json.load(open(path, encoding='utf-8'))
    J, ids = {j['id']: j for j in d['jobs']}, d['rooms']['room_first']['at_2']['package_50']['job_ids_in_run_order']
    for k, x in EXTRA.items():
        J[k] = dict(id=k, style='nordic', room='hall', frame='H0', kind='default', provider='gemini', model='gemini-3.1-flash-image', slot=x['slot'], card_id=x['card_id'],
                    prompt=x['prompt'], box_px=x['box_px'], plate=J['RL-nordic-hall-H0-d-basket']['plate'], cost_per_call_usd=0.1026, max_takes=1, room_first_rank=1, extra=True,
                    inputs=[dict(role='image1 crop of the approved plate'), dict(role='our QA-passed studio still', path=x['still'])],
                    wheel_step=dict(kind='default', slot=x['slot'], product=x['card_id'], crop=x['crop'], aspect='16:9'))
    # the repair round (the coordinator, 2026-12-25): one new edit for a published FB128/FB130 layer that still looks pasted after the $0 fix,
    # one call per layer, at most FIX_USD together, inside the same $46
    fix = []
    import fb148_sweep_lib as SW
    fr = SW.frames(REPO)
    for x in json.load(open(os.path.join(HERE, 'fb148_fix_edits.json'))):
        if not x['still']:
            continue
        k = f"RL-{x['style']}-{x['room']}-{x['frame']}-f-{x['slot']}"
        verb = 'replace ONLY the product in that spot with' if x['kind'] == 'option' else 'add ONLY'
        prompt = (_HEAD + f"In image 1, {verb} {x['what']}, the product in image 2. {x['where']} True to its size in centimetres against the furniture. "
                  'Real materials, crisp natural edges, a soft contact shadow where it touches. ' + _TAIL)
        J[k] = dict(id=k, style=x['style'], room=x['room'], frame=x['frame'], kind=x['kind'], provider='gemini', model='gemini-3.1-flash-image', slot=x['slot'], card_id=x['card_id'],
                    prompt=prompt, box_px=x['box_px'], plate=fr[(x['style'], x['room'], x['frame'])][1]['plate'], cost_per_call_usd=0.1026, max_takes=1, room_first_rank=99, extra=True, fix=True,
                    inputs=[dict(role='image1 crop'), dict(role='our QA-passed studio still', path=x['still'])],
                    wheel_step=dict(kind=x['kind'], slot=x['slot'], product=x['card_id'], crop=x['crop'], aspect='16:9'))
        fix.append(k)
    # the 2026-12-26 list: the opened rooms and their stills
    d2 = json.load(open(RUNLIST2, encoding='utf-8'))
    J2, had = {j['id']: j for j in d2['jobs']}, set(ids)
    more = []
    for u in next(g_ for g_ in d2['fb149_order']['groups'] if g_['group'] == 'b')['items']:
        if (u['style'], u['room']) not in NEXT:
            continue
        for i in u['jobs']:
            if i not in had and i not in more:
                J[i] = dict(J2[i], next=True)       # a still of a held room is text only: it does not need that room's clay
                more.append(i)
    for i in list(more):                 # a still another room of the list pays for first
        for x in J[i].get('inputs') or []:
            k = x.get('produced_by')
            if k and k not in had and k not in more:
                J[k] = dict(J2.get(k, J.get(k)), next=True)
                more.append(k)
    for i, j in J2.items():
        J.setdefault(i, j)
    fb150, PLACE = [], json.load(open(F150_FILE, encoding='utf-8')).get('place', {})
    for i, j in J2.items():         # FB150: the whole list; a fix job is a default or an option that takes the place of the published one
        if j['provider'] == 'code' or i in had or i in more:
            continue
        j = dict(j, fb150=True)
        j.pop('qa', None)          # in the list it is a note, here it is a QA file
        if j['kind'].startswith('fix-'):
            j.update(kind=j['kind'][4:], refix=True, extra=True)
            _refix(j)
        pl = PLACE.get(i)
        if pl:                      # a fix job whose slot has no row in the published manifest: the place by hand
            j.update(box_px=pl['box'], wheel_step=dict(j['wheel_step'], crop=pl['crop']))
            for old in (', to the right of the basin, at the same spot as now; replace the one that stands there now.', 'where the candle stands in image 1; replace it with the beige one.'):
                j['prompt'] = j['prompt'].replace(old, pl['text'])
        J[i] = j
        fb150.append(i)
    for i, x in json.load(open(F150_FILE, encoding='utf-8')).get('new', {}).items():      # a published layer that QA sent back and the list has no job for
        j = J[x['like']]
        J[i] = dict(j, id=i, slot=x['slot'], card_id=x['card_id'], card=None, option=None, option_n=1, box_px=x['box'], extra=True, refix=True, why=x['why'], kind=x.get('kind', j['kind']),
                    wheel_step=dict(j['wheel_step'], slot=x['slot'], product=x['card_id'], crop=x['crop'], kind=x.get('kind', j['wheel_step']['kind'])))
        if x.get('home'):           # FB154: a frame of the first houses, whose rows live in other manifests (fb150_w21_lib.OLD)
            J[i].update(x['home'])
        fb150.append(i)
    # QA rounds: a new still where it does not match the SKU, then one more edit with a corrected text
    t0 = J['RL-still-new-studio-still-desk-organizer-cj-cave-stone-pen-cup-8x11']
    tail = t0['prompt'][t0['prompt'].index('Shot on a seamless'):]
    fix_s = []
    for Q, qf in ((json.load(open(f, encoding='utf-8')), f) for f in (QA_FILE, L2_FILE, SKU_FILE, QA3_FILE, F150_FILE)):
        tag = Q.get('tag', 'qa')
        for n, x in Q['stills'].items():
            place = x['place'] if 'place' in x else 'It stands on the floor of the backdrop. ' if x['stand'] else 'It is fixed on the plain backdrop wall, seen at a slight angle. '
            J[f'RL-still-{tag}-{n}'] = dict(t0, id=f'RL-still-{tag}-{n}', slot=n, card_id=x['card'], card=None, max_takes=Q.get('still_takes', 1), extra=True, qa=qf,
                                            prompt='Studio product photograph of one product exactly as described (same shape, proportions, colours and materials): '
                                            f"{x['text']} Main colour about {x['hex']}. {place}" + tail)
            fix_s.append(f'RL-still-{tag}-{n}')
        for k, x in Q['edits'].items():
            j = J[k]
            verb = 'replace ONLY the product in that spot with' if j['kind'] == 'option' and not x.get('nodef') else 'add ONLY'
            ws = dict(j['wheel_step'], **({'crop': x['crop']} if x.get('crop') else {}))
            inp = j['inputs'] if not (x.get('still') or x.get('path')) else [j['inputs'][0], dict(role='our studio still, checked against the SKU', **(
                dict(produced_by=f"RL-still-{tag}-{x['still']}") if x.get('still') else dict(path=os.path.expandvars(x['path']))))]
            J[k] = dict(j, nodef=x.get('nodef'), skip=x.get('skip'), image1=x.get('image1'), auto_crop=False, qa=qf, max_takes=x.get('max', Q.get('take', 2)), wheel_step=ws, inputs=inp,
                        prompt=_HEAD + f"In image 1, {verb} {x['what']}, the product in image 2. {x['where']} True to its size in centimetres against the furniture. "
                        'Real materials, crisp natural edges, a soft contact shadow where it touches. ' + _TAIL)
            if 'stage' in x:
                J[k]['stage'] = x['stage']
            if x.get('card_id'):
                J[k].update(card_id=x['card_id'], card=x['card'], option=x.get('option'), extra=True, fix_card=True)
                J[k]['wheel_step']['product'] = x['card_id']
    U = json.load(open(SKU_FILE, encoding='utf-8'))         # the still each card of the opened rooms is drawn from, after the look at the SKU photos
    U2 = json.load(open(F150_FILE, encoding='utf-8'))
    U = dict(U, drop={**U['drop'], **U2['drop']}, use={**U['use'], **U2['use']})
    for i in more + fb150:
        j = J[i]
        if i in U['drop']:
            J[i] = dict(j, dropped=U['drop'][i])
        o_ = '|'.join(str(v) for v in (j.get('option') or {}).values())
        u = U['use'].get(f"{j.get('card_id')}|{o_}") or U['use'].get(j.get('card_id'))
        if j['kind'] in ('default', 'option') and u:
            new = dict(role='our studio still, checked against the SKU')
            if u.startswith('path:'):
                new['path'] = u[5:]
            elif 'RL-' + u in J:
                new['produced_by'] = 'RL-' + u
            else:
                new['path'] = os.path.join(scr(), 'fb148', 'stills', u + '.png')
            J[i] = dict(J[i], inputs=[j['inputs'][0], new])
    _place(J)
    ids = ids + [i for i in more if i not in had] + fb150
    return J, ids + list(EXTRA) + fix + fix_s


def lid_of(jid, take):
    return 'FB148-' + jid[3:] + ('' if take == 1 else f'-t{take}')


def takes(jid, led):
    """the takes of a job that were sent (any state but a call the API refused unbilled)"""
    return [t for t in range(1, 9) if led.get(lid_of(jid, t), {}).get('state') not in (None, 'failed')]


FOLDED = 'Image 2 shows the textile folded, only for its fabric, colour and pattern: never draw a folded stack in the room. '
STAGED = {   # FB20: folded in the studio, in use in the room (the first pillowcase take put the folded stack on the bed)
    'pillowcase': 'In the room the covers are on the bed pillows: exactly two plump, softly creased pillows, in the same place and the same pose at the head of the bed',
    'bedding': 'In the room it is a made bed: the duvet lies open over the mattress in natural soft folds, its top edge turned down, tucked INSIDE the bed frame, '
               'behind the footboard; the footboard and the side rail stay fully visible',
    'bedspread': 'In the room it lies open across the lower half of the bed, over the duvet, with natural folds, hanging a little over the long front side only; '
                 'it is clearly a separate layer over the duvet and stays INSIDE the bed, behind the footboard, which stays fully visible from top to floor',
    'bench-throw': 'In the room it is laid loosely over one end of the bench, with natural folds and one corner hanging',
    'chair-throw': 'In the room it is OPEN: thrown over the back rest of the chair, hanging down in soft folds',
    'throw': 'In the room it is OPEN: laid across the lower half of the bed in natural soft folds, one side hanging over the front of the bed',
    'bath-towels': 'In the room the towels hang open from their rail or ladder, in natural vertical folds',
    'hand-towel': 'In the room it hangs open from its ring or rail, in natural vertical folds',
    'shower-curtain': 'In the room it hangs open from its rod in vertical folds',
    'roman-blind': 'In the room it is ONE wide blind that spans the whole window opening, from the left edge of the picture to the right window jamb, fixed at the very top of the window '
                   'and drawn UP: its soft folds hang over only the top third of the glass, and the lower panes, the handles and the sill stay free. It is never fully lowered, '
                   'never on the wall beside the window, and there is no second blind',
    'bath-mat': 'In the room it lies flat and open on the floor',
}


def staging(j):
    if j.get('stage') is not None:
        return j['stage']
    if j['slot'] == 'soft-toy' and j['kind'] in ('default', 'option'):
        return 'The soft toy SITS on the bed, leaning back against the pillow with its legs stretched out in front of it, soft and relaxed; it never stands.'
    if j['slot'].endswith('tray') and j['kind'] in ('default', 'option'):
        return 'The tray lies FLAT, its whole base on the surface; it never stands upright or leans on the wall.'
    if 'curtain' in j['slot'] and j['slot'] != 'shower-curtain' and j['kind'] in ('default', 'option'):
        return 'The curtain hangs open at full length in soft vertical folds, with its own weave, sheerness and edge finish, never folded.'
    s = STAGED.get(j['slot'])
    return '' if j.get('fix') else FOLDED + s + '.' if s and j['kind'] in ('default', 'option') else ''


def verdicts():
    return json.load(open(VERDICTS)) if os.path.exists(VERDICTS) else {}


def guard(jid, cap, approval, J, ids, spent, led, retake=False):
    """every rule of the FB148 approval, before a call; raises Refused. Pure: no network, no writes. Returns the take number."""
    if approval not in ('FB148', 'FB150'):
        raise Refused('a live run list needs --approval FB148 or FB150')
    if not cap or cap <= 0:
        raise Refused('a live run needs --cap-usd > 0')
    top = FB150_CAP if approval == 'FB150' else BASE_USD + NEW_USD
    if cap > top + 1e-6:
        raise Refused(f'--cap-usd {cap} is over the approved {top:.4f}')
    j = J.get(jid)
    if j is None or jid not in ids:
        raise Refused(f'{jid} is not in the FB148 part of the run list')
    if j.get('fb150') and approval != 'FB150':
        raise Refused(f'{jid} needs --approval FB150')
    if j['provider'] != 'gemini' and not (approval == 'FB150' and j['provider'] == 'seedream' and j['kind'] == 'still'):
        raise Refused(f'{jid} is a {j["provider"]} job')
    if j.get('qa') and os.path.exists(j['qa']):          # a QA round file; in the list the same key is only a note
        Q = json.load(open(j['qa'], encoding='utf-8'))
        done = sum(v.get('cost_usd', 0) for k, v in led.items() if k.startswith(f"FB148-still-{Q.get('tag', 'qa')}-") or (k.endswith(f"-t{Q.get('take', 2)}") and 'RL-' + k[6:-3] in Q['edits']))
        if done + j['cost_per_call_usd'] > Q['usd']:
            raise Refused(f"the QA round has ${Q['usd']}")
    if j.get('fix'):
        if sum(v.get('cost_usd', 0) for k, v in led.items() if k.startswith('FB148-') and '-f-' in k) + j['cost_per_call_usd'] > FIX_USD:
            raise Refused(f'CAP: the repair round has ${FIX_USD}')
    elif (j['style'], j['room']) in HOLD_ROOMS and not j.get('next') and approval != 'FB150':
        raise Refused(f'{jid} {HOLD_ROOMS[(j["style"], j["room"])]}')
    if j['kind'] != 'still' and not j.get('fix') and (j['style'], j['room']) not in ROOMS + (MORE if approval == 'FB150' else []):
        raise Refused(f'{jid} is not in the 13 rooms')
    if j.get('dropped'):
        raise Refused(f"{jid} is not drawn: {j['dropped']}")
    if j['slot'] in CODE_SLOTS:
        raise Refused(f'{jid} is drawn in code (FB67/FB78, fb148_print.py)')
    for i in j.get('inputs') or []:
        p = i.get('produced_by')
        if p and J[p]['provider'] == 'seedream' and approval != 'FB150':
            raise Refused(f'{jid} waits on the Seedream still {p}')
        if p and (J[p]['style'], J[p]['room']) in HOLD_ROOMS and not J[p].get('next') and approval != 'FB150':
            raise Refused(f'{jid} waits on {p}, which {HOLD_ROOMS[(J[p]["style"], J[p]["room"])]}')
    n = takes(jid, led)
    if n and not retake:
        raise Refused(f'{jid} was already sent (take {max(n)}); --retake for the second and last take')
    mx = j.get('max_takes', MAX_TAKES)
    if len(n) >= mx:
        raise Refused(f'{jid} had {mx} takes: stop the slot')
    if spent + j['cost_per_call_usd'] + 0.002 > cap:
        raise Refused(f'CAP: {spent} + {j["cost_per_call_usd"]} > {cap}')
    return max(n or [0]) + 1


# ---------------------------------------------------------------- the frame cfg of wheel_fb128
def fdir(j):
    return os.path.join(scr(), 'fb148', f"{j['style']}-{j['room']}-{j['frame']}")


def sid_of(j):
    return j['id'].split(f"{j['frame']}-", 1)[1]


def still_png(jid):
    return os.path.join(scr(), 'fb148', 'stills', jid[3:] + '.png')


def refs_of(j):
    out = []
    for i in (j.get('inputs') or [])[1:]:
        if i.get('produced_by'):
            out.append(still_png(i['produced_by']))
        elif i.get('path'):
            p = i['path']
            if p.startswith('R-'):
                import wheel_fb128 as W
                p = W.still(p)['path']
            out.append(p)
    return out


KEEP = ('c148', 'edit_of', 'edge_ok', 'cut', 'zone', 'zone_set', 'refit', 'dropped', 'max_blur', 'no_edge_fix', 'true_black', 'band_sharp', 'lamp', 'keep_hue', 'recolour')


def make_cfg(style, room, frame):
    J, ids = runlist()
    inp = set(ids) | {i for i in J if J[i]['kind'] == 'recolour' and style in ('mediterranean', 'boho')}      # the $0 recolours are not in the paid run order
    js = [J[i] for i in J if i in inp and (J[i]['style'], J[i]['room'], J[i]['frame']) == (style, room, frame) and J[i]['kind'] != 'still' and J[i].get('wheel_step')]
    root = fdir(js[0])
    os.makedirs(root, exist_ok=True)
    cp = os.path.join(root, 'cfg.json')
    old = json.load(open(cp))['steps'] if os.path.exists(cp) else {}
    steps = {}
    pub = PUB.get((style, room, frame))
    plate = next(j['plate'] for j in js if j.get('plate'))
    if pub:
        import cv2
        import numpy as np
        m = json.load(open(os.path.join(REPO, pub)))
        assert m['plate'] == plate, (m['plate'], plate)
        for r in sorted(m['layers'], key=lambda r: r['z']):
            sid = 'pub-' + r['slot']
            d = os.path.join(root, sid)
            os.makedirs(d, exist_ok=True)
            for a in ('layer', 'shadow'):
                shutil.copy(os.path.join(REPO, os.path.dirname(pub), r[a]), os.path.join(d, a + '.png'))
            L = cv2.imread(os.path.join(d, 'layer.png'), -1)
            S = cv2.imread(os.path.join(d, 'shadow.png'), -1)
            if S.ndim == 3:
                S = S[..., 0]
                cv2.imwrite(os.path.join(d, 'shadow.png'), S)
            ys, xs = np.nonzero(L[..., 3] > 127)
            json.dump(dict(alpha_px=int((L[..., 3] > 0).sum()), shadow_px=int((S < 255).sum()),
                           bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]), open(os.path.join(d, 'cut.json'), 'w'))
            steps[sid] = dict(kind='default', slot=r['slot'], product=r['product'], published=True, pixcheck=False, zone=dict(boxes=[]))
    for j in js:
        sid = sid_of(j)
        st = dict(j['wheel_step'], prompt=j.get('prompt'), run_list_id=j['id'], refs=refs_of(j), box=j.get('box_px'), pixcheck=False)
        for k in KEEP:
            if k in old.get(sid, {}):
                st[k] = old[sid][k]
        if j.get('extra') and not j.get('fix_card'):
            if st.get('dropped') or st['kind'] == 'option' or 'pub-' + j['slot'] not in steps:
                steps[sid] = st
            else:       # in the z place of the published row it replaces; the published one stays as the backup
                steps = {(sid if k == 'pub-' + j['slot'] else k): (st if k == 'pub-' + j['slot'] else v) for k, v in steps.items()}
            continue
        over = 'pub-' + BELOW.get(j['slot'], '-')
        if st['kind'] == 'default' and over in steps:
            new = {}
            for k, v in steps.items():
                if k == over:
                    new[sid] = st
                new[k] = v
            steps = new
        else:
            steps[sid] = st
    cfg = dict(frame=frame, room=room, style=style, canvas=list(CANVAS), frame_box=[0, 0] + list(CANVAS), cap_usd=0.0, ledger_prefix='FB148-',
               plate=plate, overlap_groups=[], steps=steps)
    json.dump(cfg, open(cp, 'w'), indent=1, ensure_ascii=False)
    return cp


def sent_crop(W, c, sid):
    """the crop that was really sent (rec.json), else the one of the cfg"""
    st = c['steps'][sid]
    p = os.path.join(W.sdir(c, st.get('edit_of', sid)), 'rec.json')
    if os.path.exists(p) and os.path.exists(os.path.join(os.path.dirname(p), 'reg.png')):
        q = json.load(open(p)).get('crop_px')
        if q and tuple(st['crop']) != tuple(q):
            return tuple(q)
    return W.crop_box(c, st)


def auto_zone(W, c, sid, pad=True):
    """a search zone round the card box (a default) or the old product (an option)"""
    st = c['steps'][sid]
    b = st.get('box')
    if st['kind'] != 'default':
        for k in W.order(c):
            if c['steps'][k]['slot'] == st['slot'] and os.path.exists(os.path.join(W.sdir(c, k), 'cut.json')):
                b = json.load(open(os.path.join(W.sdir(c, k), 'cut.json')))['bbox_px']
    if not b:
        b = st['crop']
    x0, y0, x1, y1 = sent_crop(W, c, sid)
    if not pad:
        return [int(v) for v in b]
    p = max(24, int((0.45 if st['kind'] == 'default' else 0.35) * max(b[2] - b[0], b[3] - b[1])))
    p = min(p, 150)
    dn = 280 if st['slot'] in ('bedding', 'bedspread', 'bench-throw', 'throw') else p      # a textile hangs below its flat card box
    lf = 260 if st['slot'] == 'bedspread' else p
    return [max(b[0] - lf, x0), max(b[1] - p, y0), min(b[2] + p, x1), min(b[3] + dn, y1)]


def cut_step(cp, sid):
    """one cut at a time on the machine (another session builds beside it), and only with 5 GB free"""
    import fcntl
    with open(os.path.join(scr(), 'heavy.lock'), 'w') as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        while next(int(x.split()[1]) for x in open('/proc/meminfo') if x.startswith('MemAvailable')) < 5e6:
            time.sleep(5)
        return _cut_step(cp, sid)


def _cut_step(cp, sid):
    import fb148_cut
    import wheel_fb128 as W
    r = fb148_cut.cut(W.load_cfg(cp), sid)
    for grow in (() if 'sconce' in json.load(open(cp))['steps'][sid]['slot'] or 'lamp' in json.load(open(cp))['steps'][sid]['slot'] else (.5, 1.0, 1.8)):          # the card box was too tight for what was drawn: a wider zone, as far as the piece goes
        st = json.load(open(cp))['steps'][sid]
        o = st.get('c148') or {}
        if not (r.get('clipped') or not r.get('bbox_px')) or o.get('poly') or (o.get('box') and not o.get('auto_box')):
            break
        c = W.load_cfg(cp)
        x0, y0, x1, y1 = sent_crop(W, c, sid)
        b = auto_zone(W, c, sid)
        gx, gy = grow * max(b[2] - b[0], 80), grow * max(b[3] - b[1], 80)
        q = json.load(open(cp))
        q['steps'][sid]['c148'] = dict(o, box=[int(max(b[0] - gx, x0)), int(max(b[1] - gy, y0)), int(min(b[2] + gx, x1)), int(min(b[3] + gy, y1))], auto_box=True)
        json.dump(q, open(cp, 'w'), indent=1, ensure_ascii=False)
        r = fb148_cut.cut(W.load_cfg(cp), sid)
    return r


# ---------------------------------------------------------------- the paid call
def lset(lid, **kw):
    import fcntl
    with open(os.path.join(scr(), 'ledger.lock'), 'w') as fh:     # two frames may run side by side
        fcntl.flock(fh, fcntl.LOCK_EX)
        L = g.Ledger(MAIN)   # a fresh read: only our row changes
        L.set(lid, **kw)


def free_gb():
    s = os.statvfs(scr())
    return s.f_bavail * s.f_frsize / 1e9


_last = [0.0]
APPROVAL = ['FB148']


def send(j, prompt, paths, take, aspect, size, extra):
    """one call, no automatic retry. 0 ok, 5 = an access, billing or network stop, 6 = billed with no picture"""
    model = g.CFG['models']['nano-banana-2']['id']
    pr = g.CFG['prices_usd'][model]
    est = round(pr['out'][size] + (1120 * len(paths) + 900) * pr['in_per_mtok'] / 1e6, 4)
    lid = lid_of(j['id'], take)
    imgs = []
    for p in paths:
        ext = os.path.splitext(p)[1].lower()
        imgs.append(dict(type='image', mime_type={'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'}.get(ext, 'image/png'), data=g._b64(p)))
    payload = dict(model=model, input=[dict(type='text', text=prompt)] + imgs, response_modalities=['image'],
                   response_format=dict(type='image', aspect_ratio=aspect, image_size=size))
    wait = 60.0 / g.CFG['runner']['rpm'] - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    lset(lid, state='sending', model=model, cost_usd=est, attempts=1, started=g.now(), stage='fb148', approval=APPROVAL[0],
         note=f"FB148 {j['style']} {j['room']} {j['frame']} {j['kind']} {j['slot']} {j.get('card_id')} take {take}")
    rec = dict(id=lid, run_list_id=j['id'], take=take, style=j['style'], room=j['room'], frame=j['frame'], kind=j['kind'], slot=j['slot'],
               product=j.get('card_id'), option=j.get('option'), model=model, image_size=size, aspect_ratio=aspect, seed=None, prompt=prompt, usd=est,
               refs=[dict(path=p.replace(REPO + '/', '').replace(scr(), '$HD_SCRATCH'), sha256=hashlib.sha256(open(p, 'rb').read()).hexdigest()) for p in paths],
               ledger='status/render-ledger.json', approval=APPROVAL[0], flat=True, note='refs are our own plate composite and our own studio stills only (no SKU photo)', **extra)
    _last[0] = time.time()
    try:
        img, resp = g.call(model, payload)
    except Exception as e:  # noqa: BLE001
        code = getattr(e, 'code', None)
        msg = g._redact(str(e))[:200]
        if hasattr(e, 'read'):
            try:
                msg += ' ' + g._redact(e.read().decode(errors='replace')[:300])
            except Exception:  # noqa: BLE001
                pass
        unbilled = code is not None and 400 <= code < 500
        lset(lid, state='failed' if unbilled else 'failed-billed', cost_usd=0 if unbilled else est, http=code, note=msg)
        print('ERR', lid, code, msg)
        if code == 400 and 'failed to generate' in msg:      # the model gave no picture, not an access or billing error: go on
            return 6, None, rec
        return 5, None, rec
    if not img:
        why = g._redact(json.dumps(resp)[:300]) if isinstance(resp, dict) else ''
        lset(lid, state='failed-billed', note='no image in the response ' + why)
        print('no image', lid, why[:200])
        return 6, None, rec
    return 0, img, rec


def seedream_still(j, prompt, take, out):
    """one 2048x2048 text-only still, in seedream-ledger.json; a mirror row at $0 in the main ledger, for the take count. rc as send()"""
    import seedream_run as sd
    lid, size = lid_of(j['id'], take), '2048x2048'
    L = sd.ledger()
    e = dict(job=lid, model=sd.DEFAULT_MODEL, size=size, inputs=[], prompt_sha=hashlib.sha256(prompt.encode()).hexdigest()[:16], state='sending',
             cost_usd=sd.price(sd.DEFAULT_MODEL, size, 0), started=sd.now(), approval=APPROVAL[0])
    L['calls'].append(e)
    sd.save(L)
    st, d = sd.call('POST', '/images/generations', dict(model=sd.DEFAULT_MODEL, prompt=prompt, size=size, output_format='png', response_format='b64_json', watermark=False))
    e.update(http=st, updated=sd.now())
    if st != 200 or not d.get('data'):
        import re
        e.update(state='failed', error=re.sub(r'account \d+', 'account <id>', (d.get('error') or {}).get('message', ''))[:300])
        if 400 <= st < 500:
            e['cost_usd'] = 0.0
        sd.save(L)
        print('ERR seedream', lid, st, e['error'])
        return 5
    e.update(state='generated', output=out.replace(scr(), '$HD_SCRATCH'), out_size=d['data'][0].get('size'), usage=d.get('usage'))
    sd.save(L)
    import base64
    open(out, 'wb').write(base64.b64decode(d['data'][0]['b64_json']))
    lset(lid, state='generated', model=sd.DEFAULT_MODEL, cost_usd=0, stage='fb148', approval=APPROVAL[0], output=e['output'], finished=g.now(), note='billed in status/seedream-ledger.json')
    save_rec(dict(id=lid, run_list_id=j['id'], take=take, kind='still', slot=j['slot'], product=j.get('card_id'), option=j.get('option'), model=sd.DEFAULT_MODEL, image_size=size,
                  seed=None, prompt=prompt, usd=e['cost_usd'], refs=[], ledger='status/seedream-ledger.json', approval=APPROVAL[0], output=e['output']))
    return 0


def save_rec(rec):
    os.makedirs(PROMPTS, exist_ok=True)
    json.dump(rec, open(os.path.join(PROMPTS, rec['id'] + '.json'), 'w'), indent=1, ensure_ascii=False)


def one(jid, cap, approval, retake=False, prompt_add=''):
    J, ids = runlist()
    APPROVAL[0] = approval
    led = json.load(open(MAIN))['jobs']
    take = guard(jid, cap, approval, J, set(ids), total(), led, retake)
    if free_gb() < MIN_FREE_GB:
        raise Refused(f'disk: {free_gb():.2f} GB free')
    from registry_gate import Gate
    j = J[jid]
    why = [] if j.get('extra') and not j.get('refix') else Gate().why(j)     # an extra uses only the approved plate and a QA-passed still
    if why:
        raise Refused(f'registry gate: {why}')
    prompt = ' '.join(x for x in (j['prompt'], staging(j), prompt_add) if x)
    if j['kind'] == 'still' and j['provider'] == 'seedream':
        out = still_png(jid)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if os.path.exists(out):
            shutil.copy(out, out.replace('.png', f'-t{take - 1}.png'))
        rc = seedream_still(j, prompt, take, out)
        if not rc:
            print(jid, 'still ok (seedream) take', take, 'total', total(), flush=True)
        return rc
    if j['kind'] == 'still':
        rc, img, rec = send(j, prompt, [], take, '1:1', '1K', {})
        if rc:
            return rc
        out = still_png(jid)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        if os.path.exists(out):
            shutil.copy(out, out.replace('.png', f'-t{take - 1}.png'))
        open(out, 'wb').write(img)
        rec['output'] = out.replace(scr(), '$HD_SCRATCH')
        save_rec(rec)
        lset(rec['id'], state='generated', output=rec['output'], finished=g.now())
        print(jid, 'still ok take', take, 'total', total(), flush=True)
        return 0
    import wheel_fb128 as W
    V = verdicts()
    for i in j['inputs'][1:]:
        p = i.get('produced_by')
        if p and V.get(p, {}).get('ok') is not True:
            raise Refused(f'{jid}: the still {p} is not accepted')
    cp = os.path.join(fdir(j), 'cfg.json')
    c = W.load_cfg(cp)
    sid = sid_of(j)
    st = c['steps'][sid]
    if st['kind'] != 'default' and not j.get('nodef') and not j.get('skip') and not any(c['steps'][k]['slot'] == st['slot'] and os.path.exists(os.path.join(W.sdir(c, k), 'layer.png')) for k in W.order(c)):
        raise Refused(f'{jid} waits on the default of its slot (the edit replaces it)')
    if j.get('auto_crop'):
        bb = [json.load(open(os.path.join(W.sdir(c, k), 'cut.json')))['bbox_px'] for k in W.order(c) if c['steps'][k]['slot'] == st['slot'] and os.path.exists(os.path.join(W.sdir(c, k), 'layer.png'))]
        if bb and bb[0]:
            st['crop'] = crop_round(bb[0])
    d = W.sdir(c, sid)
    x0, y0, x1, y1 = W.crop_box(c, st)
    crop = os.path.join(d, 'crop.png')
    if j.get('image1'):        # FB157 pilot: the composition drawn in code, on our own plate
        W.cv2.imwrite(crop, W.cv2.imread(os.path.join(scr(), j['image1']))[y0:y1, x0:x1])
    elif j.get('skip'):        # FB150 wheels: the picture without a neighbour that lies on the product (its layer comes back on top)
        import fb150_w21_lib as B21
        W.cv2.imwrite(crop, B21.room(os.path.basename(fdir(j)), skip=j['skip'])[y0:y1, x0:x1])
    else:
        W.cv2.imwrite(crop, W.base_of(c, sid)[y0:y1, x0:x1])
    rc, img, rec = send(j, prompt, [crop] + [W.X(r) for r in st['refs']], take, st.get('aspect', '16:9'), '2K', dict(step=sid, crop_px=[x0, y0, x1, y1]))
    if rc:
        return rc
    raw = os.path.join(d, 'raw.png')
    if os.path.exists(os.path.join(d, 'raw.jpg')):
        os.replace(os.path.join(d, 'raw.jpg'), os.path.join(d, f'raw-t{take - 1}.jpg'))
    open(raw, 'wb').write(img)
    rp_ = os.path.join(d, 'rec.json')
    if os.path.exists(rp_):
        os.remove(rp_)
    c['steps'][sid]['zone'] = dict(boxes=[auto_zone(W, c, sid)])
    rec['register'] = W.register(c, sid)
    W.cv2.imwrite(os.path.join(d, 'raw.jpg'), W.cv2.imread(raw), [1, 95])     # disk: the full return as jpg, reg.png stays lossless
    rd = os.path.join(REPO, 'assets/renders/fb148-2026-12-25/raw', f"{j['style']}-{j['room']}-{j['frame']}")     # FB150: the paid return is in the repo before any cut, so a lost machine costs nothing
    os.makedirs(rd, exist_ok=True)
    W.cv2.imwrite(os.path.join(rd, f'{sid}-t{take}.webp'), W.cv2.imread(raw), [W.cv2.IMWRITE_WEBP_QUALITY, 86])
    os.remove(raw)
    rec['output'] = raw.replace(scr(), '$HD_SCRATCH').replace('raw.png', 'raw.jpg')
    json.dump(rec, open(os.path.join(d, 'rec.json'), 'w'), indent=1, ensure_ascii=False)
    save_rec(rec)
    r = rec['register']
    lset(rec['id'], state='generated', output=rec['output'], finished=g.now(), gates=dict(register=r))
    print(sid, 'ok take', take, 'register', r.get('inliers'), r.get('median_residual_px'), 'unchanged', r.get('unchanged_share'), 'total', total(), flush=True)
    return 0


def live(a):
    """gemini_run.py runlist --live: the door to a paid run list call"""
    if not a.ids:
        print('refused: a live run list needs --ids')
        return 2
    for jid in a.ids.split(','):
        try:
            rc = one(jid, a.cap_usd, a.approval, a.retake, a.prompt_add)
        except Refused as e:
            print('REFUSED', e)
            return 4 if str(e).startswith('CAP') else 2
        if rc:
            return rc
    return 0


def chain(frame, which, cap, approval='FB148'):
    cp = make_cfg(*frame.split('/'))
    J, _ = runlist()
    for sid, s in list(json.load(open(cp))['steps'].items()):
        jid = s.get('run_list_id')
        if s.get('dropped'):
            continue
        if not jid or J[jid]['provider'] != 'gemini' or (s['kind'] == 'default') != (which == 'd') or (J[jid].get('option_n') or 1) > (3 if approval == 'FB150' else 2):       # FB151: every option of the list, room by room
            continue
        if takes(jid, json.load(open(MAIN))['jobs']):
            continue
        try:
            rc = one(jid, cap, approval)
        except Refused as e:
            print('SKIP', e, flush=True)
            if str(e).startswith(('CAP', 'disk')):
                return 4
            continue
        if rc == 5:
            return 5
        if rc == 0:
            try:
                cut_step(cp, sid)
            except Exception as e:  # noqa: BLE001
                print('CUT FAIL', sid, type(e).__name__, e, flush=True)
    return 0


def plan(rank=None):
    J, ids = runlist()
    led = json.load(open(MAIN))['jobs']
    V = verdicts()
    for i in ids:
        j = J[i]
        if rank and j['room_first_rank'] != int(rank):
            continue
        try:
            guard(i, BASE_USD + NEW_USD, 'FB148', J, set(ids), total(), led)
            s = 'can run'
        except Refused as e:
            s = str(e)
        print(j['room_first_rank'], j['kind'], i, '|', s, '|', V.get(i, ''))


def main():
    a = sys.argv[1:]
    if a[0] == 'cfg':
        print(make_cfg(*a[1].split('/')))
    elif a[0] in ('accept', 'reject'):
        V = verdicts()
        V[a[1]] = dict(ok=a[0] == 'accept', note=' '.join(a[2:]), t=g.now())
        json.dump(V, open(VERDICTS, 'w'), indent=1, ensure_ascii=False)
    elif a[0] == 'plan':
        plan(*a[1:2])
    elif a[0] == 'cut':
        cut_step(os.path.join(scr(), 'fb148', a[1].replace('/', '-'), 'cfg.json'), a[2])
    elif a[0] == 'chain':
        return chain(a[1], a[2], float(a[a.index('--cap-usd') + 1]), a[a.index('--approval') + 1] if '--approval' in a else 'FB148')
    elif a[0] == 'status':
        t = total()
        print(f'combined ${t}, FB150 ${t - FB150_GOOGLE:.4f} of ${FB150_NEW}, cap at ${FB150_CAP}, disk {free_gb():.2f} GB')
    return 0


if __name__ == '__main__':
    sys.exit(main())
