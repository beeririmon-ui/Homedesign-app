"""run_list.py: FB132 (2026-12-23) - the one ordered run list for Gemini and Seedream, built at $0, no network.

usage:
  HD_SCRATCH=<scratch>/hd python3 scripts/render/run_list.py [--out status/run-list-2026-12-23.json]

What it reads (read only):
  status/render-jobs.json (the FB101 registry: frames, slots, picks, still jobs; its statuses are stale),
  status/render-ledger.json, status/render-ledger-sweep.json, status/seedream-ledger.json (what was billed and done),
  every published manifest-wheels-*.json of the FB128/FB130 frames (what is in the tour), the QA files in status/qa/,
  the approved plates of site/review/approval3-2026-12-19 and approval3b-2026-12-19, the QA-passed still indexes
  (fb122/fb123 post sets) and assets/renders/wheel-studio/, data/slots, data/selections and the product cards,
  and the clay of each frame (the repo copy listed in assets/renders/fb128-rooms-2026-12-19/clay-index.json, else
  $HD_SCRATCH/fb101/<style>/<room>/<frame>/clay/clay.json + ids png): the product boxes at
  card size, the fixed furniture and the window, from which the true-size share, the crop and the shadow side come.

What it writes: the run list JSON (one file). The prompts are filled from scripts/render/prompts/*.txt (fill.py).
The method of every edit is the FB128/FB130 prepared-plate chain (scripts/render/fb130/wheel_fb130.py): defaults are
crop edits of the approved plate, one product per call, each on the composite of the defaults below it; options are crop
edits of the full default composite; refs are only our QA-passed studio stills (never a supplier or SKU photo).
This file is preparation, not an approval to spend (FB132).
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from prompts import fill as P  # noqa: E402
from common import selection_for as P_SEL  # noqa: E402

DATE = '2026-12-23'
CANVAS = (2720, 1530)
SCR = os.environ.get('HD_SCRATCH', '')


def R(*p):
    return os.path.join(REPO, *p)


def load(p):
    with open(p if os.path.isabs(p) else R(p), encoding='utf-8') as f:
        return json.load(f)


def exists(p):
    return bool(p) and os.path.exists(p if os.path.isabs(p) else R(p))


# ------------------------------------------------------------------ measured costs (the ledgers)
def measured():
    L = load('status/render-ledger.json')['jobs']
    S = load('status/seedream-ledger.json')['calls']
    ed = {k: e for k, e in L.items() if k.startswith(('FB128', 'FB130'))}
    st = {k: e for k, e in L.items() if '-studio-still-' in k}
    ok = ok_stills()
    edit_usd = sorted(e['cost_usd'] for e in ed.values())
    # retakes: a step id that repeats an earlier step of the same frame (-r, -r2, a trailing digit or 'r')
    retake_ids = [k for k in ed if re.search(r'(-r\d*$|[a-z]\d$|\dr$)', k)]
    first = len(ed) - len(retake_ids)
    sd_gen = [c for c in S if c.get('state') in ('generated', 'sending')]
    appr = approved_plates()
    sd_accepted = sum(1 for v in appr.values() if 'Seedream' in (v.get('note') or ''))
    still_calls = sum(e.get('attempts', 1) for e in st.values())
    still_ok = len(set(st) & set(ok))
    return dict(
        gemini_edit_2k=dict(usd=round(sum(edit_usd) / len(edit_usd), 4), median=edit_usd[len(edit_usd) // 2], calls=len(ed),
                            formula='0.101 + (1120 x images + 900) x 0.5 / 1e6 per call (config prices_usd; the ledger rows match it: 0.1026 with 2 images, 0.1037 with 4)',
                            source='status/render-ledger.json FB128-*/FB130-* rows (2026-12-19/20)'),
        gemini_still_1k=dict(usd=0.0675, calls=still_calls, source='status/render-ledger.json R-*-studio-still-* rows (every row 0.0675)'),
        seedream_2k=dict(usd=0.093, calls=len(sd_gen), source='status/seedream-ledger.json: 100 generated rows at 2816x1584 with 2 input images, 0.093 each (0.09 + 0.003 for the 2nd image); 11 failed rows billed 0'),
        seedream_still_2k=dict(usd=0.09, source='the same measured 0.09 tier (above 2.61 MP) with no input image: 2048x2048 t2i; not yet called, verify on the first call'),
        retake=dict(
            edit=dict(calls=len(ed), first_takes=first, retakes=len(retake_ids), factor=round(len(ed) / max(1, first), 2),
                      ids=retake_ids, how='calls / first takes on the FB128+FB130 prepared-plate edits (100 calls, every layer that reached the tour came from these)'),
            still=dict(calls=still_calls, accepted=still_ok, factor=round(still_calls / max(1, still_ok), 2),
                       how='billed still calls / stills that passed QA (ok=true in the fb122/fb123 post indexes); includes the 2026-12-17 runs before the FB122 prompt fixes'),
            seedream_plate=dict(calls=len(sd_gen), accepted=sd_accepted, factor=round(len(sd_gen) / max(1, sd_accepted), 2),
                                how='generated Seedream calls / approved plates whose approval note names Seedream (includes the 16-call model comparison on boho MB0)')),
    )


# ------------------------------------------------------------------ what exists
# The still sets in the order the site lets one stand over another (latest first). REG1 fix (2026-12-23): this list had
# fb122-post-retakes before fb122-post-fade, so 46 stills from before the edge fix were fed as refs; the order now comes
# from scripts/assets/tourfiles.py (the registry's copy of the make-stills.ts rule), one source for both.
sys.path.insert(0, os.path.join(REPO, 'scripts', 'assets'))
import tourfiles as TF  # noqa: E402

STILL_SETS = [os.path.basename(d) for d in TF.STILL_SETS]
_OK = None


def ok_stills():
    """still job id -> repo path of its QA-passed still: the site's rule (tourfiles.job_stills = make-stills.ts): the first set,
    in STILL_SETS order, whose row is not `use: old` decides; it stands if ok is not false, use is not none and the webp exists"""
    global _OK
    if _OK is None:
        _OK, bad = {}, {}
        for k, r in TF.job_stills().items():
            if r['ok']:
                _OK[k] = r['webp']
            elif r['set']:
                bad[k] = load(f"{r['set']}/index.json")['items'][k]
        _OK['_bad'] = bad
    return {k: v for k, v in _OK.items() if k != '_bad'}


def bad_stills():
    ok_stills()
    return _OK['_bad']


_WS = None


_EX = None


def studio_excluded():
    """repo paths of wheel-studio stills that site/tools/studio-exclude.json hides (a `still` line names
    <room>/<slot>/<variant> of a wheel-studio manifest; a `file` line names the file): never a ref (REG1 fix, 2026-12-23)"""
    global _EX
    if _EX is not None:
        return _EX
    out = set()
    lines = TF.excludes()
    stills = {x['still'] for x in lines if x.get('still')}
    for x in lines:
        if x.get('file'):
            out.add(x['file'])
    for m in glob.glob(R('assets/renders/wheel-studio/*/manifest.json')):
        for r in load(m).get('variants') or []:
            if f"{r.get('room')}/{r.get('slot')}/{r.get('variant')}" in stills:
                out.update(p for p in (r.get('png'), r.get('webp')) if p)
    for p in list(out):
        out.add(re.sub(r'\.webp$', '.png', p))
        out.add(re.sub(r'\.png$', '.webp', p))
    _EX = out
    return out


def wheel_studio():
    """variant -> repo path of its wheel-studio png, without the stills studio-exclude.json hides. An excluded variant whose
    `-v2` passed (the FB39 backups: the bowl, the swan sconce) maps to the -v2, as the site shows it in its place."""
    global _WS
    if _WS is None:
        _WS = {}
        ex = studio_excluded()
        for p in glob.glob(R('assets/renders/wheel-studio/**/*.png'), recursive=True):
            rel = os.path.relpath(p, REPO)
            if rel in ex:
                continue
            _WS.setdefault(os.path.splitext(os.path.basename(p))[0], rel)
        for v in [v for v in _WS if v.endswith('-v2')]:
            _WS.setdefault(v[:-3], _WS[v])
    return _WS


def approved_plates():
    A = load('site/review/approval3-2026-12-19/manifest.json')['frames']
    B = {(f['style'], f['room'], f['frame']): f for f in load('site/review/approval3b-2026-12-19/manifest.json')['frames']}
    out = {}
    for f in A:
        k = (f['style'], f['room'], f['frame'])
        out[k] = B.get(k, f)
    return out


def published():
    """(style, frame) -> {'keys': {(slot, product)}, 'products': {product}, 'manifests': [...], 'wheels': {slot: [order]}}"""
    out = defaultdict(lambda: dict(keys=set(), products=set(), manifests=[], wheels={}))
    for f in sorted(glob.glob(R('assets/renders/*/*/fb12[0-9]-*/manifest-wheels-*.json')) + glob.glob(R('assets/renders/*/*/fb13[0-9]-*/manifest-wheels-*.json')) +
                    glob.glob(R('assets/renders/fb14[0-9]-*/*/manifest-wheels-*.json'))):  # FB148 (2026-12-25): rendered, HD_PUBLIC=0; done for this list
        d = load(f)
        e = out[(d.get('style'), d.get('frame'))]
        e['manifests'].append(os.path.relpath(f, REPO))
        e['room_dir'] = os.path.relpath(os.path.dirname(f), REPO)
        e['plate'] = d.get('plate')
        for r in d.get('layers') or []:
            if isinstance(r, dict) and r.get('slot'):
                e['keys'].add((r['slot'], r.get('product')))
                e['products'].add(r.get('product'))
        for s, w in (d.get('wheels') or {}).items():
            if isinstance(w, list):  # FB148 manifests: a wheel is the list of its rows, default first
                e['wheels'][s] = list(dict.fromkeys(x.get('product') for x in w if isinstance(x, dict) and x.get('product')))
                for x in w:
                    if isinstance(x, dict) and x.get('product'):
                        e['keys'].add((s, x['product']))
                        e['products'].add(x['product'])
                continue
            e['wheels'][s] = list(w.get('order') or [])
            for p, x in (w.get('sets') or {}).items():
                e['keys'].add((s, p))
                e['products'].add(p)
                for it in x.get('products') or []:
                    if it.get('card_id'):
                        e['products'].add(it['card_id'])
    return out


def pub_slot(pub, slot):
    """the published order of a slot in its frame (default first), [] when the slot has nothing yet"""
    if not pub:
        return []
    if slot in pub['wheels']:
        return pub['wheels'][slot]
    return [p for (s, p) in pub['keys'] if s == slot][:1]


def by_style_block(sdef, card_id, cards_):
    """FB114 by_style rules: a gap, a replaced typology or a removed slot means the clay's pick is not the default"""
    st = str(sdef.get('status') or '')
    if sdef.get('frames') == [] or sdef.get('removed_in_style') or sdef.get('not_used') or sdef.get('catalog_only'):
        return 'not in this style (data/slots by_style: frames [] / removed / catalog only)'
    if st.startswith('gap') or 'full gap' in st:
        return 'gap in data/slots by_style (' + st[:80] + ')'
    rep = str(sdef.get('replaces') or '')
    if card_id and rep.startswith(card_id):
        d = str(sdef.get('default') or '').split(' ')[0].rstrip(',;')
        if d == card_id:  # FB135: the default is another SKU of the same card (the H0 basket at D26 x H20): the pick stands
            return None
        if d in cards_:
            return 'use:' + d
        return 'the clay pick is the replaced typology (' + (sdef.get('typology') or '') + '); the new default has no card yet'
    return None


FB149_RULINGS = 'data/leads/fb147-2026-12-25/rulings.json'


def fb149_ruled(sel_slot, card_id=None):
    """FB149 (2026-12-26): a default the designer ruled in FB149_RULINGS blocked_slots (product / product_fb147 / as in the room)
    stands over a stale by_style 'gap' text, and replaces the published layer of its slot when the card differs"""
    s = sel_slot or {}
    ph = s.get('placeholder') or {}
    if FB149_RULINGS + ' blocked_slots' in str(ph.get('ruling') or ''):
        return True
    pk = (s.get('picks') or [{}])[0]
    return FB149_RULINGS + ' blocked_slots' in str(pk.get('ruling') or '') and (card_id is None or pk.get('card_id') == card_id)


def is_done(pub, slot, card_id):
    if not pub or not card_id:
        return False
    if (slot, card_id) in pub['keys'] or card_id in pub['products']:
        return True
    return any(card_id.startswith(p) or p.startswith(card_id) for p in pub['products'] if p)


# ------------------------------------------------------------------ frame facts from the clay
SLOTS_FILE = {'hall': 'hall', 'entrance': 'hall', 'kitchen': 'dining-room', 'master': 'master', 'boy': 'kids', 'girl': 'kids',
              'work': 'work', 'bath': 'bath', 'corridor': 'corridor'}
APPR_ROOM = {'hall': 'entrance'}


def slot_defs(room, style):
    d = load(f'data/slots/{SLOTS_FILE[room]}.json')
    base = {s['id']: s for s in d.get('slots', []) if isinstance(s, dict)}
    ov = ((d.get('by_style') or {}).get(style) or {}).get('slots') or {}
    out = {}
    for k, v in base.items():
        out[k] = dict(v, **(ov.get(k) or {}))
    return out


CLAY_INDEX = 'assets/renders/fb128-rooms-2026-12-19/clay-index.json'  # REG1: the 54 FB101 clays, saved next to the approved plates
_CI = None


FB135_BOXES = 'assets/renders/fb128-rooms-2026-12-19/fb135-clay-boxes.json'  # FB135 (owner, 2026-12-23): the recomputed boxes (scripts/render/fb135_clay.py)
FB67_TRIO_BOXES = 'assets/renders/fb128-rooms-2026-12-19/fb67-trio-clay-boxes.json'  # FB67 corn_husk_trio (boho MB0/MB1): three round boxes (scripts/render/fb67_trio_clay.py)
_FB135 = None


def fb135_rows():
    global _FB135
    if _FB135 is None:
        _FB135 = {}
        for bf in (FB135_BOXES, FB67_TRIO_BOXES):
            if exists(bf):
                for r in load(bf)['rows']:
                    if r.get('visible') and r.get('record'):
                        _FB135[(r['style'], r['frame'], r['slot'])] = dict(r, _file=bf)
    return _FB135


def clay_of(style, room, frame, raw=False):
    """the frame's clay: the repo copy of CLAY_INDEX (verified against the approved plate) first, else $HD_SCRATCH/fb101.
    FB135: the rows of FB135_BOXES replace (or add) the product record of their slot and take it out of not_visible (raw=True: the clay file only)"""
    global _CI
    if _CI is None:
        _CI = {(r['style'], r['frame']): r['dir'] for r in load(CLAY_INDEX)['frames']} if exists(CLAY_INDEX) else {}
    p = R(_CI[(style, frame)], 'clay.json') if (style, frame) in _CI else os.path.join(SCR, 'fb101', style, room, frame, 'clay', 'clay.json')
    if (not SCR and (style, frame) not in _CI) or not os.path.exists(p):
        return None
    c = json.load(open(p))
    c['_dir'] = os.path.dirname(p)
    if raw:
        return c
    for (st, fr, sl), r in fb135_rows().items():
        if (st, fr) != (style, frame):
            continue
        rec = dict(r['record'], fb135=r.get('_file') or FB135_BOXES)
        c['products'] = [q for q in c.get('products') or [] if q['slot'] != sl] + [rec]
        c['not_visible'] = [q for q in c.get('not_visible') or [] if q != sl]
        c['no_product'] = [q for q in c.get('no_product') or [] if q['slot'] != sl]
    for r in srcb_rows().get((style, frame), []):  # SRC-LAST round B outright defaults (2026-12-25, scripts/render/srcb_clay.py)
        sl = r['slot']
        c['no_product'] = [q for q in c.get('no_product') or [] if q['slot'] != sl]
        c['missing'] = [q for q in c.get('missing') or [] if q['slot'] != sl]
        if r.get('visible') and r.get('record'):
            c['products'] = [q for q in c.get('products') or [] if q['slot'] != sl] + [dict(r['record'], srcb=SRCB_BOXES)]
            c['not_visible'] = [q for q in c.get('not_visible') or [] if q != sl]
        else:
            c['products'] = [q for q in c.get('products') or [] if q['slot'] != sl]
            c['not_visible'] = [q for q in c.get('not_visible') or [] if q != sl] + [sl]
    for r in fb145_rows().get((style, frame), []):  # FB145: the placeholder boxes at the designer's size; an invisible row leaves the frame
        sl = r['slot']
        c['products'] = [q for q in c.get('products') or [] if q['slot'] != sl] + ([dict(r['record'], fb145=FB145_BOXES)] if r.get('visible') else [])
        c['no_product'] = [q for q in c.get('no_product') or [] if q['slot'] != sl]
        c['missing'] = [q for q in c.get('missing') or [] if q['slot'] != sl]
        c['not_visible'] = [q for q in c.get('not_visible') or [] if q != sl] + ([] if r.get('visible') else [sl])
    return c


SRCB_BOXES = 'assets/renders/fb128-rooms-2026-12-19/srcb-clay-boxes.json'  # SRC-LAST round B outright defaults (2026-12-25): scripts/render/srcb_clay.py
FB149_BOXES = 'assets/renders/fb128-rooms-2026-12-19/fb149-clay-boxes.json'  # FB149 defaults (2026-12-26): scripts/render/fb149_clay.py
_SRCB = None


def srcb_rows():
    global _SRCB
    if _SRCB is None:
        _SRCB = defaultdict(list)
        for fp in (SRCB_BOXES, FB149_BOXES):  # FB149 (2026-12-26): the defaults ruled in data/leads/fb147-2026-12-25/rulings.json, the same record format
            if exists(fp):
                for r in load(fp)['rows']:
                    if (r.get('visible') and r.get('record')) or r.get('visible') is False:
                        _SRCB[(r['style'], r['frame'])].append(r)
    return _SRCB


FB145_BOXES = 'assets/renders/fb128-rooms-2026-12-19/fb145-clay-boxes.json'  # FB145 (owner, 2026-12-25): scripts/render/fb145_clay.py
_FB145 = None


def fb145_rows():
    global _FB145
    if _FB145 is None:
        _FB145 = defaultdict(list)
        if exists(FB145_BOXES):
            for r in load(FB145_BOXES)['rows']:
                if r.get('record') or r.get('visible') is False:
                    _FB145[(r['style'], r['frame'])].append(r)
    return _FB145


def window_side(clay, frame):
    """'from the left' / 'from the right' / 'from behind the camera' / None, measured on the ids png"""
    try:
        import cv2
        import numpy as np
        ids = cv2.imread(os.path.join(clay['_dir'], f'ids-{frame}.png'), cv2.IMREAD_UNCHANGED)
        names = json.load(open(os.path.join(clay['_dir'], f'ids-{frame}.json')))
    except Exception:  # noqa: BLE001
        return None
    if ids is None or 'shell-window' not in names:
        return None
    ids = ids[..., 0] if ids.ndim == 3 else ids
    ys, xs = np.nonzero(ids == names['shell-window'])
    if len(xs) < 200:
        return None
    cx = xs.mean() / ids.shape[1]
    return 'left' if cx < 0.4 else 'right' if cx > 0.6 else 'back'


def shadow_words(side):
    return {'left': 'to the right and slightly toward the camera, away from the window on the left',
            'right': 'to the left and slightly toward the camera, away from the window on the right',
            'back': 'toward the camera and slightly down, away from the window in the back wall'}.get(side, P.SHADOW_DEFAULT)


def light_words(side):
    return {'left': 'soft daylight from the window on the left', 'right': 'soft daylight from the window on the right',
            'back': 'soft daylight from the window in the back wall'}.get(side, 'the soft daylight of image 1')


def fixed_words(clay):
    names = []
    for f in clay.get('fixed') or []:
        n = f['name'].replace('fixed-', '').replace('-', ' ')
        if n == 'bed':
            n = 'the bed with its headboard, footboard and frame'
        elif not n.startswith('the '):
            n = 'the ' + n
        if n not in names:
            names.append(n)
    return ', '.join(names)


def support_of(prod, clay):
    """what the product stands on: the floor, a fixed piece, the wall, from the clay's 3D boxes"""
    b = ((prod.get('boxes3d') or [{}])[0]).get('box')
    if not b:
        return None
    x0, x1, y0, y1, z0, z1 = b
    if z0 < 0.04:
        return 'the floor'
    for f in clay.get('fixed') or []:
        fx0, fx1, fy0, fy1, fz0, fz1 = f['box']
        if fx0 - 0.05 <= (x0 + x1) / 2 <= fx1 + 0.05 and fy0 - 0.05 <= (y0 + y1) / 2 <= fy1 + 0.05 and abs(fz1 - z0) < 0.1:
            n = f['name'].replace('fixed-', '').replace('-', ' ')
            return 'the top of the ' + n.rstrip('s') if n.endswith('nightstands') else 'the ' + n
    return None


def crop_for(px, full=False):
    """a 16:9 crop around the box (canvas px), tight: about 2.6x the box, at least 900 px wide"""
    W, H = CANVAS
    if full:
        return [0, 0, W, H]
    x0, y0, x1, y1 = px
    bw, bh = max(1, x1 - x0), max(1, y1 - y0)
    cw = max(bw * 2.6, bh * 2.6 * 16 / 9, 900)
    cw = min(W, cw)
    ch = min(H, cw * 9 / 16)
    cw = ch * 16 / 9 if ch == H else cw
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    cx0 = int(round(min(max(cx - cw / 2, 0), W - cw)))
    cy0 = int(round(min(max(cy - ch / 2, 0), H - ch)))
    return [cx0, cy0, int(round(cx0 + cw)), int(round(cy0 + ch))]


def place_words(prod, clay, crop, sdef, f):
    x0, y0, x1, y1 = prod['_px']
    cx0, cy0, cx1, cy1 = crop
    u = ((x0 + x1) / 2 - cx0) / (cx1 - cx0)
    v = ((y0 + y1) / 2 - cy0) / (cy1 - cy0)
    horiz = 'left' if u < 0.38 else 'right' if u > 0.62 else 'centre'
    vert = 'upper' if v < 0.38 else 'lower' if v > 0.62 else 'middle'
    where = f'in the {vert} {horiz} of image 1, centred at about {u:.2f} of its width from the left and {v:.2f} of its height from the top'.replace('middle centre', 'middle')
    sup = support_of(prod, clay)
    pl = sdef.get('placement') or f.get('placement') or ''
    b = ((prod.get('boxes3d') or [{}])[0]).get('box')
    if pl == 'wall' and b:
        on = f'on the wall, its bottom about {b[4] * 100:.0f} cm above the floor'
    elif pl == 'ceiling':
        on = 'hanging from the ceiling, its cord or stem short and plain'
    elif pl == 'window':
        on = 'at the window, hanging straight from a slim rod or track just under the ceiling to about 1 cm above the floor'
    elif sup:
        on = (f'lying on {sup}' if (slot_is_textile(sdef, f)) else f'standing on {sup}')
    elif pl == 'bed':
        on = 'on the bed'
    else:
        on = 'standing in its place'
    return f'It goes {on}, {where}.'


def slot_is_textile(sdef, f):
    return (sdef.get('id') in P.BED_TEXTILES or sdef.get('id') in BIG or 'textile' in str(sdef.get('category') or '')
            or any(k in str(f.get('category') or '') for k in P.FLAT))


SIDE_OVERRIDE = {'B2': ('left', 'the B2 window is out of frame on the left (FB130 B2 prompts, QA-passed)')}


def share(px, crop):
    bh = px[3] - px[1]
    bw = px[2] - px[0]
    ch, cw = crop[3] - crop[1], crop[2] - crop[0]
    return f'about {min(100, round(100 * bh / ch))}%', f' and about {min(100, round(100 * bw / cw))}% of its width'


BIG = ('bedding', 'bedspread', 'throw', 'curtains', 'shower-curtain', 'rug', 'runner-rug', 'blind', 'roman-blind', 'sofa-cover', 'bench-throw')


# ------------------------------------------------------------------ cards
_CARDS = None


def cards():
    global _CARDS
    if _CARDS is None:
        _CARDS = {}
        for p in glob.glob(R('data/products/**/*.json'), recursive=True):
            try:
                c = json.load(open(p))
            except Exception:  # noqa: BLE001
                continue
            c['_path'] = os.path.relpath(p, REPO)
            _CARDS[c['id']] = c
    return _CARDS


SKU_DIMS = {  # FB135 (data/slots 1.2.1): the card keeps one dimensions_cm; the SKU the slot names has its own size
    ('basket-cj-jute-cotton-rope-cylinder-30-hall', '{"color": "cotton-white", "size": "d26-h20"}'):
        dict(cm=dict(width=26, depth=26, height=20), name='Cotton rope storage basket D26 x H20, warm white cotton rope (CJ SKU CJYD195774301AZ)'),
    ('basket-aliexpress-seagrass-belly-handles-l-32x27-827735', '{"size": "xxl-diameter-30cm"}'):
        dict(cm=dict(width=38, depth=38, height=35), name='Seagrass belly basket with two handles, XXL: top 30 cm, belly 38 cm, 35 cm tall'),
}


FB135_SIZE_CARDS = ('cushions-cj-washed-cotton-frayed', 'cushions-cj-boucle-teddy', 'cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master')


def facts_for(card_id, option, slot):
    c = cards().get(card_id)
    if not c:
        return None
    sk = SKU_DIMS.get((card_id, json.dumps(option, sort_keys=True) if option else None))
    if sk:
        c = dict(c, dimensions_cm=sk['cm'], name=sk['name'])
    m = re.fullmatch(r'(\d+)x(\d+)', str((option or {}).get('size') or '')) if card_id in FB135_SIZE_CARDS and isinstance(option, dict) else None
    if m:  # FB135 rows 74-78: the cover size the option names (the long side is the width)
        a_, b_ = sorted((int(m.group(1)), int(m.group(2))))
        c = dict(c, dimensions_cm=dict(width=b_, depth=None, height=a_))
    f = P.facts(c, option, slot)
    f['_card'] = c['_path']
    return f


H0_BASKET = ('basket-cj-jute-cotton-rope-cylinder-30-hall', '{"color": "cotton-white", "size": "d26-h20"}')
FB135_STILL = 'R-fb135-studio-still-basket-cj-jute-cotton-rope-cylinder-30-hall-d26-h20'  # FB135 (1): a new still of the D26 x H20 SKU, then the default
FB135_ENV = {('nordic', 'hall', 'basket'), ('modern-country', 'master', 'basket')}  # FB135: options must fit the new slot envelope (+-5%)


def fb135_text(card_id, option, prompt):
    """FB135 (1): the stills-shape name and the card material of the hall basket name the 30 x 30 jute SKU; the D26 x H20 SKU is white cotton rope"""
    if not prompt or (card_id, json.dumps(option, sort_keys=True) if option else None) != H0_BASKET:
        return prompt
    return (prompt.replace('coiled rope storage basket, 30 x 30 cm', 'coiled rope storage basket').replace('jute rope, cotton string', 'cotton string')
            .replace('30 cm across and 30 cm tall', '26 cm across and 20 cm tall').replace('about 9 cm high above the rim and 8 cm wide', 'about 6 cm high above the rim and 7 cm wide'))


def a2_text(card_id, option, prompt):
    """DYR-A2 B2: the boho towel is terracotta, measured #B5603F (the card has no hex); B1/B2: sold as a set of 2 (not "1 pc")"""
    if not prompt or card_id != 'hand-towel-aliexpress-pure-linen-towel-38x55' or (option or {}).get('set') != '2pc':
        return prompt
    out = prompt.replace(' (10 colours; 1 pc)', '')
    if (option or {}).get('color') == 'terracota':
        out = out.replace('Colour: terracota.', 'Colour: terracotta (#B5603F).').replace('plain double hem, terracota.', 'plain double hem, terracotta (#B5603F).')
    return out


def fits_env(sdef, f, tol=0.05):
    env = sdef.get('envelope_cm') or {}
    sz = (f or {}).get('size_cm') or {}
    for k, v in (('d', max(sz.get('width') or 0, sz.get('depth') or 0)), ('h', sz.get('height'))):
        if env.get(k) and v and not (env[k][0] * (1 - tol) <= v <= env[k][1] * (1 + tol)):
            return False
    return True


PRINT_SLOTS = ('framed-art', 'framed-art-2', 'gallery-art', 'wall-art', 'art', 'print', 'poster', 'art-print')


def is_print(slot, f):
    cat = (f or {}).get('category', '')
    return slot in PRINT_SLOTS and 'decor' not in cat and 'woven' not in (f or {}).get('name', '').lower() or cat in ('art', 'wall-art', 'print')


# ------------------------------------------------------------------ the build
TIER_ROOMS = ['hall', 'kitchen', 'master', 'boy', 'girl', 'work', 'bath']
TOUR_DONE = {('nordic', 'H0'), ('nordic', 'C0'), ('nordic', 'MB0'), ('nordic', 'MB1'), ('nordic', 'B1'), ('nordic', 'B2'),
             ('nordic', 'K-boy'), ('nordic', 'K-girl'), ('nordic', 'W0'), ('modern-country', 'MB0'), ('modern-country', 'MB1')}
STYLE_TIER = {'nordic': 'a', 'modern-country': 'b', 'japandi': 'c', 'boho': 'c', 'mediterranean': 'c'}
STYLE_ORDER = ['nordic', 'modern-country', 'japandi', 'boho', 'mediterranean']
FRAME_ORDER = {'D0': 0, 'H0': 1, 'HDx': 1, 'HT': 2, 'HC': 3, 'C0': 4, 'D1': 0, 'D2': 1, 'MB0': 0, 'MB1': 1, 'K-boy': 0, 'K-girl': 0,
               'W0': 0, 'B2': 0, 'B1': 1}
HELD = {  # owner/designer holds (status files): never run until answered
    # FB135 (owner, 2026-12-23): the H0 basket (D26 x H20 at (0.95, 6.73)), the MC master basket ((1.25, 17.95), MB1 and MB0) and the
    # MC jug in MB1 are released: data/slots 1.2.1, boxes in FB135_BOXES (scripts/render/fb135_clay.py)
    # FB149 (2026-12-26): the MC master candle-holders hold is released: data/leads/fb147-2026-12-25/rulings.json blocked_slots makes the
    # bronze swan chamberstick (d 13 x h 8.5, known) the default; the beige pair returns after it is measured
    ('modern-country', 'MB1', 'floor-lamp'): 'HOLD: the MC master MB1 clay does not fit the approved plate (masks.camfit shell edges 4.78/372.5: the window wall and the corner differ); a new clay or a camera refit first (status/clay-check-mc-master-2026-12-26.md)',
    ('modern-country', 'MB1', 'planter'): 'HOLD: as the MB1 floor-lamp (the clay does not fit the plate; status/clay-check-mc-master-2026-12-26.md)',
    ('modern-country', 'MB0', 'pendant'): 'out of both frames by the brief', ('modern-country', 'MB1', 'pendant'): 'out of both frames by the brief',
    ('nordic', 'D0', '*'): 'the D0 plate is the porch: exterior slots only (status/fb130-wheels.json rooms.entrance.D0)',
    ('nordic', 'C0', 'ceiling-lights@ceiling-lights-cj-silk-pumpkin-lantern-30'): 'design-rulings-fb132 F3: the silk pumpkin lantern is a second japandi lantern and data/slots/corridor.json replaces it in nordic; hold until the fabric/wood drum is sourced',
    ('modern-country', 'B1', 'window-sill-vase'): 'design-rulings-fb132 7 same_fix_elsewhere: the default is the white milk jug (vase-cj-white-milk-jug-28, 28 cm), over the sill envelope h 18-26 of data/slots/bath.json by_style.modern-country; master-designer re-checks the sill before the MC rooms run (and it waits on the new Seedream jug still RL-still-fb132-seedream-nightstand-vase-cj-white-milk-jug-28 and its QA)',
}
# FB132 design rulings (status/design-rulings-fb132-2026-12-23.json, binding): defaults the by_style text names in prose only,
# the still each jug/carrier job uses, and the jobs the rulings take out (exceptions, kept as published)
RULINGS = 'status/design-rulings-fb132-2026-12-23.json'
DEFAULT_CARD = {  # (style, room, slot) -> the card of the by_style default (ruling 7 and its same_fix_elsewhere)
    ('modern-country', 'master', 'nightstand-vase'): 'nightstand-vase-cj-white-milk-jug-28',
    ('modern-country', 'work', 'desk-vase'): 'desk-vase-cj-white-milk-jug-28',
    ('modern-country', 'bath', 'window-sill-vase'): 'vase-cj-white-milk-jug-28',
}
# SRC-LAST design rulings (status/design-rulings-src-last-2026-12-23.json, master-designer, 2026-12-23), applied 2026-12-23 at $0:
# only the closed defaults and approved options with NO open condition (size, price, stock, a data/slots change), whose clay box is
# already the ruled card, and whose SKU photos were looked at in scratch (view only, never an input) and match the ruling.
# Everything else ruled yes waits in SRC_HELD with its reason. data/selections and data/slots are not changed here.
SRC_RULINGS = 'status/design-rulings-src-last-2026-12-23.json'
# DYR-A2 SKU rulings (status/design-rulings-dyr-a2-sku-2026-12-23.json, master-designer, 2026-12-23), applied 2026-12-23 at $0 with
# data/selections (for_manager): a ruling n written 'A2 <section> n<k>' points into this file. Each `check` was looked at on the SKU
# photos in scratch (view only, never an input); a row whose photo does not match stays in SRC_HELD / blockers.held with the reason.
A2 = 'status/design-rulings-dyr-a2-sku-2026-12-23.json'
# FB67 design rulings (status/design-rulings-fb67-2026-12-23.json, master-designer, 2026-12-23, binding), applied 2026-12-23 at $0 with
# data/selections: the prints outside nordic (each print slot's `fb67_prints` block: an FB67 card whose designs all left the slot, or
# stay only as no_render, leaves the option pool here, so no render job is made for it), the MC stripe towel o2 (dropped), the MC jar
# (bath: the colour below; work desk-candle: no-render, the slot stays empty) and the boho corn husk trio box (FB67_TRIO_BOXES).
FB67 = 'status/design-rulings-fb67-2026-12-23.json'
# FB145 (owner, 2026-12-25, docs/studio-rules.md FB145), applied 2026-12-25 at $0 with data/selections and data/slots:
#  (1) the 32 'fixed' slots (31 of SRC-LAST round B + the nordic entry lamp by hero_blockers if_no) are FB43-style placeholders
#      ('coming-soon' + placeholder {spec, spec_en, cm}, rule FB145): one text-only edit and layer each (kind 'placeholder'), no still,
#      no wheel; boxes at the spec's size in FB145_BOXES (scripts/render/fb145_clay.py);
#  (2) the 27 'omit' slots of round B leave the frames (data/slots by_style frames [] + fb145); the 28 waived earlier stay defined, no
#      product, not drawn (FB145_WAIVED); the 'israel' slots stay open and do not block a render (FB145_ISRAEL).
FB145 = 'docs/studio-rules.md FB145'
FB145_RULINGS = 'status/design-rulings-src-last-b-2026-12-23.json'
FB145_WAIVED = {  # D_waived_27_confirmed (status/src-last-search-brief-2026-12-23.md 6, less the 5 ruled in round B) + E_extra_found door-mat
    ('boho', 'bath', 'ceiling-light'), ('mediterranean', 'bath', 'ceiling-light'), ('modern-country', 'bath', 'ceiling-light'),
    ('boho', 'bath', 'reed-diffuser'), ('mediterranean', 'bath', 'reed-diffuser'), ('modern-country', 'bath', 'reed-diffuser'),
    ('japandi', 'bath', 'storage-basket'), ('modern-country', 'boy', 'floor-cushion'), ('modern-country', 'girl', 'floor-cushion'),
    ('boho', 'boy', 'night-light'), ('boho', 'girl', 'night-light'), ('modern-country', 'boy', 'night-light'), ('modern-country', 'girl', 'night-light'),
    ('boho', 'boy', 'skateboard'), ('mediterranean', 'boy', 'skateboard'), ('modern-country', 'boy', 'skateboard'),
    ('japandi', 'girl', 'doll-pram'), ('mediterranean', 'girl', 'doll-pram'), ('modern-country', 'hall', 'door-mat'), ('nordic', 'hall', 'door-mat'),
    ('boho', 'hall', 'exterior-wall-light'), ('modern-country', 'hall', 'exterior-wall-light'), ('boho', 'hall', 'picture-lights'), ('nordic', 'hall', 'picture-lights'),
    ('boho', 'kitchen', 'step-stool'), ('mediterranean', 'kitchen', 'step-stool'), ('modern-country', 'work', 'magazine-holder'),
    ('boho', 'hall', 'door-mat'),
}
FB145_ISRAEL = {  # C_not_found_46.israel, open: waits for a sold product, does not block the render (the nordic entry lamp is drawn, FB145 (3))
    ('boho', 'kitchen', 'canisters'): 'no: the niche takes the interim acacia canisters if picked, else empty',
    ('mediterranean', 'kitchen', 'canisters'): 'no: rendered with the niche empty and lit; a layer is added later',
    ('boho', 'hall', 'hanging-planter'): 'no: until then the station has one signature type (B1)',
    ('mediterranean', 'bath', 'olive-wood-soap-dish'): 'no: until then the room has one signature type (M6)',
}
# for_manager 1 of the round B rulings, accepted by the manager as the default (2026-12-25): a free-standing or hanging item may be
# up to 20% smaller than its slot envelope after a clay check (fb145-clay-boxes.json undersize_default); larger stays capped at 10%
UNDERSIZE_MAX, OVERSIZE_MAX = 0.20, 0.10


def fb145_omitted(sdef, room=None, style=None, slot=None):
    if sdef.get('frames') == [] and str(sdef.get('fb145') or '').startswith('omit'):
        return True
    if room == 'hall' and slot:  # the corridor slots of the entrance station (data/slots/corridor.json; slot_defs reads hall.json only)
        ov = ((load('data/slots/corridor.json').get('by_style') or {}).get(style) or {}).get('slots', {}).get(slot) or {}
        return ov.get('frames') == [] and str(ov.get('fb145') or '').startswith('omit')
    return False


def in_frame(sdef, frame):
    """data/slots lists the frame for the slot (no list = every frame of the room); the hall's HT/HDx/HC read as H0 (registry.py)"""
    fl = sdef.get('frames')
    if not isinstance(fl, list):
        return True
    if not fl:
        return False
    al = {'HT': {'H0'}, 'HDx': {'H0'}, 'HC': {'H0', 'C0'}}.get(frame, set())
    return bool(set(fl) & ({frame} | al))


def corridor_def(style, slot):
    d = load('data/slots/corridor.json')
    base = next((x for x in d.get('slots', []) if x.get('id') == slot), None)
    if base is None:
        return {}
    return dict(base, **((((d.get('by_style') or {}).get(style) or {}).get('slots') or {}).get(slot) or {}))


def rpath(n):
    """the ruling file and row of a SRC-LAST or DYR-A2 ruling number"""
    if str(n).startswith('FB67 '):
        return f'{FB67} {str(n)[5:]}'
    return f'{A2} {str(n)[3:]}' if str(n).startswith('A2 ') else f'{SRC_RULINGS} {n}'


SRC_DEFAULT = {  # (style, room, slot) -> (card, option, ruling n): a by_style "gap" closed by the designer
    ('boho', 'hall', 'wall-hooks'): ('wall-hooks-cj-walnut-block-peg-set-of-4', None, 8),
    ('boho', 'kitchen', 'cutting-boards'): ('cutting-boards-cj-acacia-paddle-pair-43-35', None, 10),
    ('boho', 'kitchen', 'tableware-set'): ('tableware-set-cj-swirl-coarse-pottery-set-23', None, 16),
    ('mediterranean', 'kitchen', 'open-shelf-ceramics'): ('open-shelf-ceramics-cj-patina-clay-pitcher-and-jar', None, 14),
    ('mediterranean', 'kitchen', 'table-runner'): ('table-runner-aliexpress-french-linen-stonewash-40x140', {'color': 'caramel', 'size': '40x140'}, 15),
    ('modern-country', 'boy', 'toy-basket'): ('toy-basket-cj-jute-rope-cylinder', {'other': 'large'}, 36),
    ('modern-country', 'girl', 'toy-basket'): ('toy-basket-cj-jute-rope-cylinder', {'other': 'large'}, 36),
    # DYR-A2 B1/B2: the hand towels get a SKU of the card (MC: linen, not the missing sage; boho: terracota, the photo's rust linen), sets of 2
    ('modern-country', 'bath', 'hand-towel'): ('hand-towel-aliexpress-pure-linen-towel-38x55', {'color': 'linen', 'set': '2pc'}, 'A2 B_sku n1'),
    ('boho', 'bath', 'hand-towel'): ('hand-towel-aliexpress-pure-linen-towel-38x55', {'color': 'terracota', 'set': '2pc'}, 'A2 B_sku n2'),
}
SRC_OPTION = {  # (style, room, slot) -> [(card, option, ruling n)]: wheel options, after the ones render-jobs already plans
    ('japandi', 'boy', 'bookends'): [('bookends-cj-walnut-bear', None, 65)],
    ('japandi', 'girl', 'bookends'): [('bookends-cj-walnut-bear', None, 65)],
    # DYR-A2 C (replaces SRC-LAST F and ruling 73 for the wheel place): option 2 and option 3 named with colour and SKU; 74 and 78 are out
    ('japandi', 'boy', 'cushions'): [('cushions-cj-linen-look-ivory', {'color': 'ivory-white'}, 'A2 C_kids_cushions japandi option_2'),
                                    ('cushions-cj-linen-look-charcoal', {'color': 'dark-grey', 'style': 'pillow-core-and-pillowcase', 'size': '40x40'}, 'A2 C_kids_cushions japandi option_3')],
    ('japandi', 'girl', 'cushions'): [('cushions-cj-linen-look-ivory', {'color': 'ivory-white'}, 'A2 C_kids_cushions japandi option_2'),
                                     ('cushions-cj-linen-look-charcoal', {'color': 'dark-grey', 'style': 'pillow-core-and-pillowcase', 'size': '40x40'}, 'A2 C_kids_cushions japandi option_3')],
    # FB135 (owner, 2026-12-23): the kids' cushion envelope is square 35-45 and lumbar 30 x 50 (data/slots/kids.json 1.2.1)
    ('nordic', 'boy', 'cushions'): [('cushions-cj-boucle-teddy', {'color': 'white', 'size': '45x45'}, 'A2 C_kids_cushions nordic boy option_2'),
                                   ('cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master', {'color': 'dark-grey-1pcs', 'size': '30x50'}, 'A2 C_kids_cushions nordic boy option_3')],
    ('nordic', 'girl', 'cushions'): [('cushions-cj-boucle-teddy', {'color': 'white', 'size': '45x45'}, 'A2 C_kids_cushions nordic girl option_2'),
                                    ('cushions-aliexpress-french-flax-linen-lumbar-cover-30x50-master', {'color': 'linen-1pcs', 'size': '30x50'}, 'A2 C_kids_cushions nordic girl option_3')],
    ('nordic', 'boy', 'desk-organizer'): [('desk-organizer-cj-cave-stone-pen-cup-8x11', None, 86)],
    ('nordic', 'girl', 'desk-organizer'): [('desk-organizer-cj-cave-stone-pen-cup-8x11', None, 86)],
    ('boho', 'hall', 'wall-hooks'): [('wall-hooks-cj-walnut-brass-hook-rail-4-40', None, 123)],
}
SRC_COND = {  # FB135: rows 74-78 were 'no' only for the old envelope; they name no colour (and 74, 76, 77 no size): the colour is the render-agent's pick, the designer confirms it
    n: ('master-designer confirms the option (' + o + '): ' + SRC_RULINGS + f' row {n} was ruled on the envelope only (FB135 opened it) and names no colour')
    for n, o in ((74, 'white, 45 x 45'), (75, 'the card colour, ivory 45'), (76, 'white, 45 x 45'), (77, 'linen, 30 x 50'), (78, 'bean green, 45'))}
SRC_EXCLUDE = {  # ruling 10: out of the boho cutting-boards wheel (olive wood is M4, mediterranean; 987626 is not for sale)
    ('boho', 'kitchen', 'cutting-boards'): ('cutting-boards-cj-olive-wood-irregular-paddle', 'cutting-boards-aliexpress-acacia-wood-cutting-board-987626'),
}
SRC_HELD = [  # (n, style, rooms, slot, card, role, why): ruled yes, an open condition (or a mismatch seen on the SKU photos)
    (1, 'japandi', ['bath'], 'bath-mat', 'bath-mat-cj-solid-wood-slatted-61x45', 'default', 'price: margin 1.4% at 419 ILS (re-price or a cheaper hinoki mat)'),
    (6, 'japandi', ['boy', 'girl'], 'floor-cushion', 'floor-cushion-cj-woven-straw-futon-50x20', 'option', 'size: measure (the photos show 40x15 and 50x17, the card 50x20)'),
    (12, 'mediterranean', ['kitchen'], 'cutting-boards', 'cutting-boards-cj-olive-wood-irregular-paddle', 'default', 'size: 36x18, width -10% (borderline, clay check), and a tall board 42-48 still missing beside it'),
    (13, 'mediterranean', ['kitchen'], 'floor-vase', 'pool-cj-terracotta-amphora-floor-51', 'default', 'price: margin 0.2% at 959 ILS (owner decision, or a cheaper amphora)'),
    (17, 'japandi', ['master'], 'floor-lamp', 'floor-lamp-aliexpress-wabi-sabi-japan-floor-217361', 'default', 'size: the card has no dimensions (shade diameter, height, tripod spread up to 30, wood tone); price 1,089 ILS at 40%'),
    (19, 'modern-country', ['master'], 'floor-lamp', 'floor-lamp-aliexpress-turned-solid-wood-floor-lamp-with-pleated', 'default', 'price: 16.6% at 849 ILS, under the 25% line; the reddish wood #7A4326 to be graded to the card, not warmed'),
    ('A2 B_sku n5', 'boho', ['master'], 'framed-art', 'framed-art-aliexpress-boho-palm-arch-pair-658063', 'option 3', 'a print (PR1 sheets; sold unframed). SKU 12000052186469683 (tt1775-2pcs, 50 x 70): beige #EFE7DC and #D3BFA4, as the card says (SRC-LAST 22 corrected); never warmed to clay'),
    (24, 'japandi', ['work'], 'bookends', 'bookends-cj-black-walnut-l-bookend-pair', 'default', 'the designer prefers row 25 before the first render (not both in one wheel), and row 25 waits on stock and price'),
    (25, 'japandi', ['work'], 'bookends', 'bookends-cj-beech-arch-pair', 'replacement default', 'stock of SKU E (CJJT101671605EV) and the 169 ILS price against the market'),
    ('FB67 jar_8x8', 'modern-country', ['work'], 'desk-candle', 'candle-cj-embossed-floral-cream-jar-8', 'NO RENDER (was the interim default)', 'FB67 jar_8x8 size.work desk-candle = no-render (2026-12-23): the binding work.json envelope is d 14-19, h 6-10 and the jar is 8 x 8 (the 8 x 13 CJYD275943802BY fails too); drawn larger it is not the SKU, drawn true it is smaller than the slot. The W0-MC desk-candle stays EMPTY until C5 (a turned wood candlestick) is sourced; the jar sells from it only as "also fits"'),
    (27, 'boho', ['work'], 'desk-tray', 'desk-tray-cj-acacia-organic-tray-30x20', 'default (interim)', 'size: a clay check beside the pen cup (width +7%)'),
    (28, 'mediterranean', ['work'], 'desk-tray', 'nightstand-tray-aliexpress-acacia-rounded-rect-tray-30x20-454644', 'default (interim)', 'size: rim height unknown (needs 2-4 cm)'),
    (29, 'nordic', ['work'], 'desk-tray', 'desk-tray-cj-travertine-organic-tray-24', 'default', 'size: 24x17x1.8, depth -6% and height -10% (borderline). The card also sells three marble SKUs: only beige-hole (CJYD238979001AZ) is the travertine'),
    (42, 'boho', ['work'], 'bookends', 'bookends-cj-beech-arch-pair', 'default', 'stock of SKU A (CJJT101671601AZ) and the 169 ILS price'),
    ('A2 B_sku n3', 'mediterranean', ['work'], 'candle-holder', 'candle-holder-aliexpress-retro-black-iron-taper-holder-943321', 'default (temporary)', 'no clay box: the W0 clay has the slot as no_product; the pick (size M, SKU 12000059804185933) is in data/selections now, then clay_fb101.py and this list. A2 check passed on the SKU size chart: M is H 26 with a 10 cm base (ruled 8-11); the turned stem is drawn as in the photo'),
    (44, 'japandi', ['work'], 'pendant', 'pendant-cj-silk-pumpkin-lantern-30', 'default', 'size: lantern height unknown (needs up to 19.8)'),
    (46, 'nordic', ['work'], 'planter', 'planter-cj-seagrass-belly', 'default (interim)', 'no clay box: the W0 clay has the slot as no_product; the pick goes into data/selections first, then clay_fb101.py and this list'),
    (50, 'nordic', ['bath'], 'bin', 'bin-cj-bent-walnut-round-swing-lid', 'default', 'size: diameter 26 against 24 (+8%, borderline, clay check)'),
    (51, 'nordic', ['work'], 'waste-basket', 'bin-cj-bent-walnut-round-swing-lid', 'default', 'price: cost 19.92 USD, shipping and price for SKU CJJT102413504DW'),
    (53, 'modern-country', ['master', 'work'], 'planter', 'planter-cj-mgo-terracotta-rim-pot-38x40', 'default', 'price (25% at 469 ILS, 40% only at 619); the #A37567 tone is on the pink side on the SKU photo too'),
    (57, 'mediterranean', ['work'], 'framed-art-2', 'framed-art-aliexpress-mediterranean-wabi-sabi-poster-802890', 'default', 'a print (PR1 sheets; sold unframed)'),
    ('B', 'japandi', ['hall'], 'framed-art', 'framed-art-aliexpress-blank-canvas-scroll-walnut-rods-30x100-878035', 'default', 'the seller confirms a blank order or prints our file; size 80 against 90 (-11%), a proposed exception for the clay check'),
    (61, 'boho', ['bath'], 'toothbrush-cup', 'toothbrush-cup-cj-bamboo-waisted-cup', 'option', 'stock. SKU: only the plain waist cup (CJJT156894002BY); the hollow one has cut-outs'),
    (62, 'boho', ['boy', 'girl'], 'bookends', 'bookends-cj-beech-arch-pair', 'option', 'stock of A'),
    (63, 'boho', ['boy', 'girl'], 'bookends', 'bookends-cj-beech-arch-pair', 'option', 'stock of C'),
    (68, 'modern-country', ['boy', 'girl'], 'bookends', 'bookends-cj-beech-arch-pair', 'option', 'stock of A'),
    (71, 'nordic', ['work'], 'bookends', 'bookends-cj-beech-arch-pair', 'option', 'beech saturation up to 55; stock of G'),
    (80, 'boho', ['boy', 'girl'], 'desk-organizer', 'desk-organizer-aliexpress-rattan-pen-cup-8x10-763231', 'option', 'stock and shipping today'),
    (81, 'boho', ['boy', 'girl'], 'desk-organizer', 'desk-organizer-aliexpress-household-rattan-organizer-chopstick-060819', 'option', 'size: 8x10 or 9.5 (+5.6%)'),
    (83, 'modern-country', ['boy', 'girl'], 'desk-organizer', 'desk-organizer-aliexpress-rattan-pen-cup-8x10-763231', 'option', 'stock'),
    (89, 'nordic', ['master'], 'bedside-sconces', 'bedside-sconces-cj-linen-wave-flush', 'option', 'size: projection up to 22; price'),
    ('A2 B_sku n6', 'boho', ['master'], 'framed-art', 'wall-decor-cj-braided-corn-husk-round-40', 'default (trio 40 + 30 + 20)', 'A2 check: on the SKU photos the 40, 30 and 20 are one braid in one pale straw tone (match); open: price, stock and the shipping of the trio (the card has shipping for the 40 only, 8.31 USD; cost 1.34 + 1.21 + 0.78 USD). The MB0/MB1 clay box is done 2026-12-23 ($0): three round boxes, group 66 x 64, from status/design-rulings-fb67-2026-12-23.json corn_husk_trio in ' + FB67_TRIO_BOXES + ' (scripts/render/fb67_trio_clay.py)'),
    (94, 'boho', ['work'], 'pendant', 'pendant-aliexpress-rustic-woven-pendant-light-200914-kids', 'option', 'size: height up to 18; re-price'),
]
JUG_CARDS = ('nightstand-vase-cj-white-milk-jug-28', 'desk-vase-cj-white-milk-jug-28', 'vase-cj-white-milk-jug-28')  # one product, three slot cards
JUG_RECUT = 'assets/renders/fb132-recut-2026-12-23/R-modern-country-master-studio-still-nightstand-vase-2-recut.webp'  # QA FAIL (fb132-prep-qa FB132-QA-4)
JUG_REG = 'R-fb132-seedream-nightstand-vase-cj-white-milk-jug-28'  # a synthetic registry row; its run-list job is RL-still-<JUG_REG[2:]>
JUG_JOB = 'RL-still-' + JUG_REG[2:]
JUG_QA = 'status/qa/fb132-prep-qa.json items.2_mc_nightstand_vase_still_recut (FAIL, FB132-QA-4)'
JUG_GATE = ('QA FIRST (ruling 7 if_wrong): the new Seedream text-only still ' + JUG_JOB + ' passes the studio-stills gates and QA compares its silhouette '
            'with the SKU photos of the card (view only, never an input): a tall pear-shaped glossy jug, body 15 cm, about 22 cm with the handle. '
            'The re-cut take 2 (' + JUG_RECUT + ') failed QA (a tankard): never use it')
JUG_SHAPE = dict(
    shape=('A tall pear-shaped ceramic milk jug: a narrow neck about two-thirds as wide as the belly, the body widest about two-thirds of the way down, '
           'a slightly narrower round foot, a small upturned pinched pouring spout at the rim, and a tall loop handle that rises a little above the rim '
           'and joins the upper belly'),
    size=('28 cm tall and 15 cm across the belly (the body almost twice as tall as it is wide), about 22 cm wide including the handle and the spout; '
          'the handle sticks out beyond the 15 cm body'),
    **{'not': 'a straight tapered tankard or mug that is widest at the foot, and not a squat round-bellied pitcher with a short neck'})
JUG_TEXTURE = 'glossy glaze with soft, smooth studio reflections, the reflections soft and broad, not mirror-sharp'
JUG_OPEN_Q = None  # closed: status/design-rulings-src-last-2026-12-23.json G.milk_jug_finish = glossy (the FB132 "satin" is void)
JUG_FINISH_RULING = 'status/design-rulings-src-last-2026-12-23.json G.milk_jug_finish (glossy; FB132 ruling 7 satin void)'
STILL_OVERRIDE = {  # card -> (still path, gate) instead of the registry / wheel-studio still
    # ruling 1 / F1: never the wheel-studio tub (assets/renders/wheel-studio/nordic/magazine-holder-cj-felt-log-basket.png)
    'magazine-holder-cj-felt-log-basket': ('assets/renders/fb123-post-2026-12-19/R-nordic-master-studio-still-magazine-holder-1.webp', None),
}
DROPPED = [  # ruled exceptions: no render, no code; the published layer stays
    dict(id='RL-cond-nordic-master-MB0-d-nightstand-vase', ruling='2_nordic_MB0_vase_093', why='exception: h 0.93 of the card, inside the 10% borderline band; QA passed it with a recorded size exception. Keep -r9-h1; the page states 33 cm'),
    dict(id='RL-cond-nordic-hall-C0-d-ceiling-lights', ruling='3_nordic_C0_lantern', why='exception: WITH the short rod, as published (the card is a shade on a cord set); keep the layer, shadow and light row'),
    dict(id='RL-cond-modern-country-master-MB1-o2-bedding', ruling='5_mc_MB1_v_bedding_2_corner', why='exception: settled in code (-b1, QA passed, in the r4 manifest); leftovers only at x3-x4'),
    dict(id='RL-cond-nordic-hall-H0-d-key-tray', ruling='4_nordic_H0_key_tray', why='exception (w 0.90 of the card): the three QA-passed layers were found in $HD_SCRATCH/fb128/H0/ (d-console, v-key-tray-2, v-key-tray-3); halo_scan FB132 ran on them, QA passed them (fb132-prep-qa) and they are published ($0, RL-code-nordic-hall-H0-key-tray-wheel: done)'),
]
KEY_TRAY_DIR = os.path.join(SCR, 'fb132', 'H0-key-tray') if SCR else ''
KT_DONE = ('done 2026-12-23 (FB132, $0): published at HD_PUBLIC=0 into manifest-wheels-fb128-H0.json from the fb132 QA copies '
           '(v-key-tray-2 sha256 d4c7c1d5...); the d-console row notes the size exception, w 0.90 of the card (ruling #4)')


def magazine_fix(prompt, place=None):
    """ruling 1 (a)-(c) on a felt log carrier prompt: no 'sold empty' lines (they contradict the papers), the true handles, the SKU hex"""
    out = prompt.replace('It is sold empty and shown empty: nothing inside it or on it (no towels, toys, teddy, ball, blanket, books, plants or props). ', '')
    out = out.replace(', and nothing inside the magazine holder', '')
    out = out.replace('Add nothing else: no extra plant, flower, book, magazine,', 'Add nothing else besides the three folded papers inside it: no extra plant, flower, book, magazine,')
    out = out.replace('two long felt handles', 'two straight round light-wood handles on tan leather tabs').replace('#45474B', '#646462')
    out = out.replace('dark charcoal grey felt', 'neutral dark grey felt (not blue)')
    out = re.sub(r' Its shape is the tall felt log carrier of image 2[^\n]*$', '', out.rstrip()) + ' ' + MAG_SHAPE
    return out


# design-rulings-src-last-2026-12-23 G.milk_jug_finish: GLOSSY; the FB132 ruling 7 "satin" is void (the SKU photos show a glossy glaze)
JUG_FINISH = 'Glossy milky warm-white glaze, with one soft, broad reflection, not mirror-sharp.'
JUG_PLACE = ('It stands on the scalloped tray at the back of the nightstand top, behind the petal dish, which stays in front of it; '
             'if its foot does not sit fully on the tray, it stands on the wood directly behind the tray, never on the rim. '
             'Its handle points to the left, away from the bed. ' + JUG_FINISH + ' Empty: no stems, no flowers.')
TOWEL_A2 = 'hand-towel-aliexpress-pure-linen-towel-38x55'
TOWEL_LINEN_STILL = 'assets/renders/wheel-studio/warm-modern/bath/hand-towel/hand-towel-aliexpress-pure-linen-towel-38x55-linen.png'
JAR_PAINT = ('The raised relief of leaves and flowers is painted: small muted coral-clay buds #BF705E (not pink, not red) and small green leaves #9AA58C '
             'on a satin cream body #F1EBDF; it is not a plain cream relief.')  # FB67 jar_8x8 colour.prompt (2026-12-23; was #C99A8E, A2 B8)
JAR_CARD = 'candle-cj-embossed-floral-cream-jar-8'
FB67_ROOM = {'living-room': 'living-room', 'dining-room': 'kitchen', 'hall': 'hall', 'corridor': 'hall', 'master': 'master', 'work': 'work',
             'boy': 'boy', 'girl': 'girl'}
_FB67S = None


def fb67_blocks():
    """(style, run-list room, slot) -> the slot's `fb67_prints` block of data/selections (FB67, 2026-12-23)"""
    global _FB67S
    if _FB67S is None:
        _FB67S = {}
        for f in sorted(glob.glob(R('data', 'selections', '*.json'))):
            stem, style = os.path.basename(f)[:-5].rsplit('.', 1)[0], os.path.basename(f)[:-5].rsplit('.', 1)[-1]
            d = load(f)
            parts = [(stem, d.get('slots') or {})] if 'rooms' not in d else [(r, v.get('slots') or {}) for r, v in d['rooms'].items()]
            for rm, slots in parts:
                for sid, sl in slots.items():
                    if isinstance(sl, dict) and sl.get('fb67_prints') and FB67_ROOM.get(rm):
                        _FB67S[(style, FB67_ROOM[rm], sid)] = dict(sl['fb67_prints'], _src=os.path.relpath(f, REPO))
    return _FB67S


def fb67_out(style, room, slot, card_id):
    """why an FB67 print card makes no render job in this slot (None: it stays, or the rulings do not name it here)"""
    b = fb67_blocks().get((style, room, slot))
    if not b or '-fb67-' not in str(card_id):
        return None
    mine = [o for o in b.get('options') or [] if card_id in o.get('cards', [])]
    if any(o.get('status') == 'keep' for o in mine):
        return None
    left = [o for o in b.get('left') or [] if card_id in o.get('cards', [])]
    if not mine and not left:
        return None
    nr = [o for o in mine if o.get('status') == 'no_render']
    return dict(style=style, room=room, slot=slot, card=card_id, selection=b['_src'], ruling=b.get('ruling'),
                why=('no_render: ' + '; '.join(f"{o['set']}: {o['no_render']}" for o in nr) if nr else
                     'left the slot: ' + '; '.join(f"{o['set']}: {o['reason']}" for o in left)))


def jar_text(card_id, prompt):
    """FB67 jar_8x8: the card's 'pink buds' read as pink; the ruled buds are a muted coral-clay #BF705E (every jar prompt, the still too)"""
    if card_id != JAR_CARD or not prompt:
        return prompt
    p = prompt.replace('hand-touched pink buds', 'hand-touched muted coral-clay buds')
    return p if JAR_PAINT in p else p.rstrip() + ' ' + JAR_PAINT
MAG_SHAPE = ('Its shape is the tall felt log carrier of image 2: 45 cm long with the long side along the wall, 32 cm deep, 40 cm high at the two handle ends, '
             'with a concave rim that dips low in the middle and rises at the two ends; one straight round light-wood handle on tan leather tabs at each end. '
             'The front face is plain felt, with no outer pocket. It is not a low oval tub with a level rim. '
             'Inside it stand three plain folded papers with blank faces: no letters, no pictures.')


class Builder:
    def __init__(self):
        self.reg = load('status/render-jobs.json')
        self.J = {j['id']: j for j in self.reg['jobs']}
        self.pub = published()
        self.appr = approved_plates()
        self.ok = ok_stills()
        self.bad = bad_stills()
        self.ws = wheel_studio()
        self.L = load('status/render-ledger.json')['jobs']
        self.jobs = []
        self.still_jobs = {}
        self.blk = dict(product=Counter(), product_jobs=Counter(), brief=[], plate=[], owner=[], designer=[], still_card=Counter(), held=[], prints=Counter(), nodims=Counter(), placeholder=Counter())
        self.fb149_replace = []  # FB149: a ruled default that replaces a published layer
        self.fb67_out = []  # FB67 (2026-12-23): print cards kept out of a slot's pool by its data/selections fb67_prints block
        self.rblk = defaultdict(list)  # FB145: what keeps a room (style, room) from being rendered whole: [(frame, slot, why)]
        self.fb145 = dict(placeholder=[], omitted=Counter(), waived=Counter(), israel=Counter())
        self.done = []
        self.frames = []
        self.rid2reg = {}

    # --- stills
    def still_by_card(self, card_id, option):
        key = (card_id, json.dumps(option, sort_keys=True) if option else None)
        if not hasattr(self, '_sbc'):
            self._sbc = defaultdict(list)
            for j in self.reg['jobs']:
                if j['stage'] == 'still' and j.get('product'):
                    pr = j['product']
                    self._sbc[(pr.get('card_id'), json.dumps(pr.get('option'), sort_keys=True) if pr.get('option') else None)].append(j['id'])
        ids = self._sbc.get(key) or (self._sbc.get((card_id, None)) if not option else [])
        ok = [i for i in ids or [] if i in self.ok]
        return (ok or ids or [None])[0]

    def new_still(self, card_id, option, slot):
        """a still job the registry never made (the card has no still job): a synthetic registry row, same template"""
        sid = 'R-new-studio-still-' + card_id + ('-' + re.sub(r'[^a-z0-9]+', '-', json.dumps(option).lower()).strip('-') if option else '')
        if sid not in self.J:
            self.J[sid] = dict(id=sid, stage='still', slot=slot, variant=card_id, product=dict(card_id=card_id, option=option), status='new (FB132)')
        return sid

    def still_ref(self, still_id=None, path=None, card_id=None, option=None, slot=None):
        """('ok', repo path) | ('need', still job id) | ('none', why)"""
        if card_id in JUG_CARDS:  # FB132 ruling 7 if_wrong: the take-2 re-cut failed QA; every jug job waits on one new Seedream still
            if JUG_REG not in self.J:
                self.J[JUG_REG] = dict(id=JUG_REG, stage='still', slot='nightstand-vase', variant=JUG_CARDS[0],
                                       product=dict(card_id=JUG_CARDS[0], option=None), status='new (FB132, ruling 7 if_wrong)')
            return ('need', JUG_REG)
        if card_id in STILL_OVERRIDE:  # FB132 ruling 1
            return ('ok', STILL_OVERRIDE[card_id][0])
        if card_id == TOWEL_A2 and (option or {}).get('color') == 'linen' and exists(TOWEL_LINEN_STILL):
            return ('ok', TOWEL_LINEN_STILL)  # DYR-A2 B1 "still": the published linen still of the same card and colour
        if card_id == 'cushions-cj-boucle-teddy' and (option or {}).get('color') == 'white':
            # DYR-A2 C warnings: the published boucle still is Milk Tea 30 x 50, never the white SKU: one white still serves 45 and 50
            sid = self.new_still(card_id, option, slot)
            return ('ok', self.ok[sid]) if sid in self.ok else ('need', sid)
        if (card_id, json.dumps(option, sort_keys=True) if option else None) == H0_BASKET:  # FB135 (1): the D26 x H20 SKU gets its own still
            if FB135_STILL not in self.J:
                self.J[FB135_STILL] = dict(id=FB135_STILL, stage='still', slot='basket', variant=card_id, product=dict(card_id=card_id, option=option),
                                           status='new (FB135 (1): the 30 x 30 still R-nordic-hall-studio-still-basket-1 is another SKU)')
            return ('ok', self.ok[FB135_STILL]) if FB135_STILL in self.ok else ('need', FB135_STILL)
        if path and path in studio_excluded():  # REG1: a path render-jobs.json names that studio-exclude.json hides is no ref
            path = None
            if still_id and self.J.get(still_id, {}).get('variant') == card_id:
                still_id = None  # its still job is the hidden still itself: look the card up again
        if not path and not still_id and card_id:
            v = card_id if not option else None
            if v and v in self.ws:
                return ('ok', self.ws[v])
            still_id = self.still_by_card(card_id, option) or self.new_still(card_id, option, slot)
        if path:
            return ('ok', path) if exists(path) else ('none', 'missing file ' + path)
        if not still_id:
            return ('none', 'no still job')
        if still_id in self.ok:
            return ('ok', self.ok[still_id])
        j = self.J.get(still_id)
        if j:
            v = j.get('variant')
            if v and v in self.ws:
                return ('ok', self.ws[v])
            for k in ('duplicate_of', 'pinned_to', 'merged_into', 'same_as'):
                if j.get(k) and j[k] in self.ok:
                    return ('ok', self.ok[j[k]])
        return ('need', still_id)

    def add_still(self, still_id, tier, style, room, slot, option_n, order_key):
        if still_id in self.still_jobs:
            return self.still_jobs[still_id]['id']
        j = self.J.get(still_id)
        if not j:
            return None
        pr = j.get('product') or {}
        f = facts_for(pr.get('card_id'), pr.get('option'), j.get('slot'))
        if not f:
            self.blk['still_card'][still_id] += 1
            return None
        jug = still_id == JUG_REG
        if jug:  # the SKU described in words (QA fb132-prep-qa fix.describe); the card text and its shape row describe the wrong jug
            f = dict(f, name='White ceramic milk jug vase, 28 x 15 cm', shape=JUG_SHAPE, texture=JUG_TEXTURE, finish='glossy',
                     colour_words='milky warm white')
        tried = self.L.get(still_id, {}).get('attempts', 0)
        twice = jug or tried >= 2 or (still_id in self.bad and 'retake' in str(self.bad[still_id].get('set', '')))
        provider = 'seedream' if twice else 'gemini'
        prompt = jar_text(pr.get('card_id'), a2_text(pr.get('card_id'), pr.get('option'), fb135_text(pr.get('card_id'), pr.get('option'), P.still(f))))
        rid = 'RL-still-' + still_id[2:]
        self.rid2reg[rid] = still_id
        jj = dict(id=rid, tier=tier, kind='still', provider=provider,
                  model='dola-seedream-5-0-pro-260628' if provider == 'seedream' else 'gemini-3.1-flash-image',
                  style=style, room=room, frame='studio', slot=slot, option_n=option_n, registry_id=still_id,
                  card=f['_card'], card_id=f['card_id'], option=pr.get('option'), variant=j.get('variant'),
                  template='scripts/render/prompts/still.txt', prompt=prompt, inputs=[],
                  output=f'$HD_SCRATCH/fb132/stills/{still_id}.png',
                  output_size='2048x2048 (1:1, 2K; published at the wheel-studio size)' if provider == 'seedream' else '1K 1:1 (1024x1024)',
                  gates=['studio-stills: check2 (backdrop, halo_by_side, the shadow side lower right), pixcheck x1 + x3 no copy, dE00 vs the option hex <= 3.5 (5 = fix in code), ratio vs the card +-8%, eye x1-x2',
                         'QA once per batch (EFF1); a still that fails twice leaves the wheel (wheel-pipeline 3)'],
                  depends_on=[], why_provider=('Gemini failed this still twice (ledger attempts / a post-retake reject): method change per wheel-pipeline 3, Seedream t2i 2K'
                                               if twice else 'Gemini 1K t2i: 331 of our stills passed QA on it'),
                  tried_before=tried, _order=order_key)
        if jug:
            jj.update(tried_before=2, method='studio-stills (.claude/skills/studio-stills): Seedream t2i from text only; input none (text only); the SKU photo is never an input or a reference',
                      why_provider=('ruling 7 if_wrong: the two Gemini takes are used up (take 2 a tankard, take 3 fb101-ap3 squat); '
                                    'a new still on Seedream, text only (' + JUG_QA + ')'),
                      replaces=[JUG_RECUT + ' (QA FAIL)'], ruling=RULINGS + ' 7_mc_nightstand_vase_default (if_wrong)', qa=JUG_QA,
                      cards=list(JUG_CARDS), finish_ruling=JUG_FINISH_RULING,
                      gates=jj['gates'] + ['silhouette vs the SKU photos (view only): pear body, neck about 0.68 of the belly, belly about two-thirds down, tall loop handle above the rim, glossy',
                                           'body H/W 1.87 +-8% (28 x 15 cm body); overall width with the handle about 22 cm'])
        self.still_jobs[still_id] = jj
        self.jobs.append(jj)
        return rid

    # --- one frame
    def frame(self, style, room, frame):
        aroom = APPR_ROOM.get(room, room)
        ap = self.appr.get((style, aroom, frame))
        tier = STYLE_TIER[style]
        if (style, frame) in TOUR_DONE:
            tier = 'a'
        fr = dict(style=style, room=room, frame=frame, tier=tier, plate=None, jobs=0, done=0)
        self.frames.append(fr)
        if not ap:
            self.blk['plate'].append(dict(style=style, room=room, frame=frame, why='no approved plate in approval3/3b'))
            self.rblk[(style, room)].append((frame, '*', 'no approved plate'))
            return
        plate = ap.get('source')
        fr['plate'] = plate
        if not exists(plate):
            self.blk['plate'].append(dict(style=style, room=room, frame=frame, why='approved plate file missing: ' + str(plate)))
            self.rblk[(style, room)].append((frame, '*', 'plate file missing'))
            return
        if HELD.get((style, frame, '*')):
            self.blk['held'].append(dict(style=style, frame=frame, slot='*', why=HELD[(style, frame, '*')]))
            return
        clay = clay_of(style, room, frame)
        if not clay:
            self.blk['plate'].append(dict(style=style, room=room, frame=frame, why='no clay.json in $HD_SCRATCH (the boxes, fixed furniture and window come from it)'))
            self.rblk[(style, room)].append((frame, '*', 'no clay'))
            return
        cell = next((c for c in self.reg['cells'] if c['style'] == style and c['room'] == room and frame in c['frames']), {})
        brief = cell.get('brief')
        if not exists(brief):
            alt = sorted(glob.glob(R('briefs', f'scene-{style}-{ {"hall": "entry", "kitchen": "dining"}.get(room, room)}-*.md')))
            brief = os.path.relpath(alt[-1], REPO) if alt else brief
        if not exists(brief):
            self.blk['brief'].append(dict(style=style, room=room, frame=frame, brief=brief))
        sdefs = slot_defs(room, style)
        pub = self.pub.get((style, frame))
        side = window_side(clay, frame) or (SIDE_OVERRIDE.get(frame) or (None,))[0]
        fw = fixed_words(clay)
        hero = self.J.get(f'R-{style}-{room}-{frame}-hero-all-0') or {}
        hero_still = {}
        for i in hero.get('inputs') or []:
            m = re.match(r'image\d+ studio still of (.+)', i.get('role', ''))
            if m:
                hero_still[m.group(1)] = i
        nv = set(clay.get('not_visible') or [])
        for np_ in clay.get('no_product') or []:
            if pub_slot(pub, np_['slot']):  # the tour already has it (FB128/FB130 used a pool card)
                continue
            if fb145_omitted(sdefs.get(np_['slot']) or {}, room, style, np_['slot']):  # FB145 (2): out of the frames, the room is whole without it
                self.fb145['omitted'][(style, room, np_['slot'])] += 1
                continue
            if (style, room, np_['slot']) in FB145_WAIVED:  # FB145 (2): defined, no product, not drawn
                self.fb145['waived'][(style, room, np_['slot'])] += 1
                continue
            if (style, room, np_['slot']) in FB145_ISRAEL:  # open: waits for a sold product; does not block the render
                self.fb145['israel'][(style, room, np_['slot'])] += 1
                self.blk['product'][(style, room, np_['slot'], 'default (israel, FB145: waits for a sold product; does not block the render)')] += 1
                continue
            if re.match(r'(framed-art|framed-prints|gallery-art|wall-art)(-\d+)?$', np_['slot']):  # a print: PR1 / FB67, set in code, outside this list
                continue
            if in_frame(sdefs.get(np_['slot']) or (corridor_def(style, np_['slot']) if room == 'hall' else {}), frame):
                self.rblk[(style, room)].append((frame, np_['slot'], 'no product (default)'))
            self.blk['product'][(style, room, np_['slot'], 'default')] += 1
            self.blk['product_jobs'][(style, room, np_['slot'])] += 3  # its default edit and two option edits in this frame
        prods = []
        for p in clay.get('products') or []:
            if p['slot'] in nv or not p.get('px') or (p['px'][2] - p['px'][0]) < 4:
                continue
            if p.get('placeholder') and p.get('placeholder') != 'FB145':
                self.blk['placeholder'][(style, room, p['slot'])] += 1
                continue
            if fb145_omitted(sdefs.get(p['slot']) or {}, room, style, p['slot']):  # FB145 (2): an omitted slot the old clay drew with a card
                self.fb145['omitted'][(style, room, p['slot'])] += 1
                continue
            if (style, room, p['slot']) in FB145_WAIVED:
                self.fb145['waived'][(style, room, p['slot'])] += 1
                continue
            uv = p.get('uv_clipped') or p['uv']
            p['_px'] = [uv[0] * CANVAS[0], uv[2] * CANVAS[1], uv[1] * CANVAS[0], uv[3] * CANVAS[1]]
            prods.append(p)
        prods.sort(key=lambda p: ((sdefs.get(p['slot']) or {}).get('z', 50), p['_px'][1]))
        base = dict(style=style, room=room, frame=frame, plate=plate, brief=brief)
        prev = None
        defaults = {}
        rk = (STYLE_ORDER.index(style), TIER_ROOMS.index(room) if room in TIER_ROOMS else 9)
        fo = FRAME_ORDER.get(frame, 5)
        sel_, _, _ = P_SEL(style, room)
        for p in prods:
            slot = p['slot']
            sdef = dict(sdefs.get(slot) or {}, id=slot)
            if p.get('placeholder') == 'FB145':  # FB145 (1): drawn as in the room from the designer's words, not sold
                if HELD.get((style, frame, slot)):
                    self.blk['held'].append(dict(style=style, frame=frame, slot=slot, why=HELD[(style, frame, slot)]))
                    self.rblk[(style, room)].append((frame, slot, 'held: ' + HELD[(style, frame, slot)][:90]))
                    continue
                ph = (sel_.get(slot) or {}).get('placeholder') or {}
                if not str(ph.get('rule', '')).startswith('FB145'):
                    self.rblk[(style, room)].append((frame, slot, 'FB145 box without an FB145 placeholder in data/selections'))
                    continue
                if pub_slot(pub, slot) and not fb149_ruled(sel_.get(slot)):
                    continue
                full = (p['_px'][2] - p['_px'][0]) > 0.55 * CANVAS[0]
                crop = crop_for(p['_px'], full=full)
                sh, _ = share(p['_px'], crop)
                pair = len(p.get('boxes3d') or []) == 2
                fact = dict(placement_words=place_words(p, clay, crop, sdef, dict(placement=sdef.get('placement'), category=sdef.get('category'))),
                            share_h=sh, shadow_side=shadow_words(side),
                            light_words=light_words(side), fixed_words=fw)
                if pair:
                    fact['placement_words'] = (fact['placement_words'].replace('It goes ', 'They go ').replace('its bottom', 'the bottom of each')
                                               .replace(', in the ', ', one on each side of the mirror, the pair spanning the ', 1))
                prompt = P.fixed_on_plate(ph, slot, fact, pair=pair)
                jid = f'RL-{style}-{room}-{frame}-p-{slot}'
                deps = [prev] if prev else []
                inputs = [dict(role='image1 crop of the approved plate' if not prev else 'image1 crop of the composite of the defaults below (the chain)',
                               path=plate, crop_px=crop, canvas=list(CANVAS), upscale='LANCZOS to 2720x1530 (FB128)', **({'produced_by': prev} if prev else {}))]
                j = dict(base, id=jid, tier=tier, kind='placeholder', provider='gemini', model='gemini-3.1-flash-image', slot=slot, option_n=1,
                         card=None, card_id=None, option=None, size_cm=ph.get('cm'), box_px=[round(v) for v in p['_px']],
                         placeholder=dict(rule=ph.get('rule'), spec=ph.get('spec'), ruling=ph.get('ruling'), site=ph.get('site'), selection=(sel_.get(slot) or {}).get('_src')),
                         template='scripts/render/prompts/fixed_on_plate.txt', prompt=prompt, inputs=inputs,
                         output=f'$HD_SCRATCH/fb145/{style}/{room}/{frame}/p-{slot}/raw.png', output_size='2K 16:9 (gemini imageSize 2K)', depends_on=deps,
                         gates=['register to the crop (masks.py reg: unchanged_share >= 0.90 on a tight crop, residual <= 1 px)',
                                'size vs the designer\'s spec cm +-5% (the clay box is at the spec size; refit in code only to shrink)',
                                'RND2 0 outside the zone', 'pasted test (EDGE, SHADOW, SHARP 0.85-1.15, GRAIN 0.80-1.25, BLACK)', 'halo_scan (FB-R1): no rim, frame line or box edge at x1-x2',
                                'shadow side as the frame', 'fidelity to the spec words: colour hex dE00 <= 5, shape, count (a pair = 2), the avoid list; no brand, no copied designer piece',
                                'fixed furniture unchanged (occlude in code)', 'the site marks it "כמו בחדר, בקרוב": not sold, no price, no cart (FB145 (1))'],
                         wheel_step=dict(kind='default', slot=slot, product=None, crop=crop, refs=[], aspect='16:9', placeholder='FB145',
                                         zone={'boxes': [[round(p['_px'][0] - 20), round(p['_px'][1] - 20), round(p['_px'][2] + 20), round(p['_px'][3] + 20)]]}),
                         why_provider='Gemini nano-banana-2 2K crop edit, text only (the FB128/FB130 chain; no reference image: the item has no SKU, FB145)',
                         _order=rk + (0, fo, len(self.jobs)))
                self.jobs.append(j)
                self.fb145['placeholder'].append(dict(style=style, room=room, frame=frame, slot=slot, job=jid))
                prev = jid
                fr['jobs'] += 1
                continue
            f = facts_for(p['card_id'], p.get('option'), slot)
            if not f:
                self.blk['product'][(style, room, slot, 'default (card file missing)')] += 1
                self.rblk[(style, room)].append((frame, slot, 'default card file missing'))
                continue
            if is_print(slot, f):
                self.blk['prints'][(style, room, slot)] += 1
                continue
            f67 = fb67_out(style, room, slot, p['card_id'])
            if f67:  # FB67: a default print card whose designs left the slot (or stay only as no_render)
                self.fb67_out.append(dict(f67, role='default'))
                self.blk['product'][(style, room, slot, 'default (FB67: ' + f67['why'][:60] + ')')] += 1
                self.rblk[(style, room)].append((frame, slot, 'FB67: the default print left the slot'))
                continue
            held = HELD.get((style, frame, slot))
            if held:
                self.blk['held'].append(dict(style=style, frame=frame, slot=slot, why=held, card=DEFAULT_CARD.get((style, room, slot)),
                                              **({'depends_on': [JUG_JOB]} if DEFAULT_CARD.get((style, room, slot)) in JUG_CARDS else {})))
                if not held.startswith('out of both frames'):
                    self.rblk[(style, room)].append((frame, slot, 'held: ' + held[:90]))
                continue
            if pub_slot(pub, slot) and fb149_ruled(sel_.get(slot), p['card_id']) and pub_slot(pub, slot)[0] != p['card_id']:
                self.fb149_replace.append(dict(style=style, room=room, frame=frame, slot=slot, published=pub_slot(pub, slot)[0], new_default=p['card_id']))
            elif pub_slot(pub, slot):  # in the tour already (whatever the by_style rule says now)
                defaults[slot] = (dict(p, card_id=pub_slot(pub, slot)[0]) if pub_slot(pub, slot)[0] in cards() else p,
                                  facts_for(pub_slot(pub, slot)[0], None, slot) if pub_slot(pub, slot)[0] in cards() else f)
                fr['done'] += 1
                self.done.append(dict(style=style, frame=frame, slot=slot, product=pub_slot(pub, slot)[0], option_n=1, by='published manifest-wheels'))
                continue
            src_d = SRC_DEFAULT.get((style, room, slot))
            bsb = None if (src_d and src_d[0] == p['card_id'] and src_d[0] in cards()) or fb149_ruled(sel_.get(slot), p['card_id']) else by_style_block(sdef, p['card_id'], cards())
            if src_d and bsb is None:
                p = dict(p, card_id=src_d[0], option=src_d[1], ruling=rpath(src_d[2]))
                f = facts_for(p['card_id'], p['option'], slot)
            if bsb and not bsb.startswith('use:') and DEFAULT_CARD.get((style, room, slot)) in cards():
                bsb = 'use:' + DEFAULT_CARD[(style, room, slot)]  # FB132 ruling 7: the card exists, the by_style text names it in prose
            if bsb and bsb.startswith('use:'):
                p = dict(p, card_id=bsb[4:], option=None)
                f = facts_for(p['card_id'], None, slot)
            elif bsb:
                self.blk['product'][(style, room, slot, 'default: ' + bsb)] += 1
                self.blk['product_jobs'][(style, room, slot)] += 3
                if not bsb.startswith('not in this style'):
                    self.rblk[(style, room)].append((frame, slot, 'default: ' + bsb[:90]))
                continue
            defaults[slot] = (p, f)
            if not f['size_cm']:
                self.blk['nodims'][(style, room, slot, p['card_id'])] += 1
            # the still of the default
            hi = hero_still.get(slot.replace('-', ' ')) or hero_still.get(slot)
            st = self.still_ref(still_id=(hi or {}).get('produced_by'), path=(hi or {}).get('path'), card_id=p['card_id'], option=p.get('option'), slot=slot)
            deps, refs = [], []
            okey = rk + (0, fo, len(self.jobs))
            if st[0] == 'ok':
                refs.append(st[1])
            elif st[0] == 'need':
                sid = self.add_still(st[1], tier, style, room, slot, 1, okey)
                if sid:
                    deps.append(sid)
                    refs.append('<' + sid + '>')
            full = slot in BIG or (p['_px'][2] - p['_px'][0]) > 0.55 * CANVAS[0]
            crop = crop_for(p['_px'], full=full)
            sh, sw = share(p['_px'], crop)
            src = str(p.get('size_src') or '')
            if not re.match(r'card (W ?x ?D ?x ?H|W ?x ?H|H|D ?x ?H)', src):
                sh = None
            if not src.startswith('card W'):
                sw = None
            fact = dict(placement_words=place_words(p, clay, crop, sdef, f), share_h=sh, share_w=sw, shadow_side=shadow_words(side),
                        light_words=light_words(side), fixed_words=fw)
            prompt = fb135_text(p['card_id'], p.get('option'), P.default_on_plate(f, fact, 2 if refs else None, len(refs)))
            jid = f'RL-{style}-{room}-{frame}-d-{slot}'
            inputs = [dict(role='image1 crop of the approved plate' if not prev else 'image1 crop of the composite of the defaults below (the chain)',
                           path=plate, crop_px=crop, canvas=list(CANVAS), upscale='LANCZOS to 2720x1530 (FB128)')]
            if prev:
                inputs[0]['produced_by'] = prev
                deps.append(prev)
            for r in refs:
                inputs.append(dict(role='our QA-passed studio still', produced_by=r[1:-1]) if r.startswith('<') else dict(role='our QA-passed studio still', path=r))
            if not refs:
                self.blk['still_card'][(style, slot, p['card_id'])] += 1
            j = dict(base, id=jid, tier=tier, kind='default', provider='gemini', model='gemini-3.1-flash-image', slot=slot, option_n=1,
                     card=f['_card'], card_id=p['card_id'], option=p.get('option'), size_cm=f['size_cm'], box_px=[round(v) for v in p['_px']],
                     template='scripts/render/prompts/default_on_plate.txt', prompt=prompt, inputs=inputs, output=f'$HD_SCRATCH/fb132/{style}/{room}/{frame}/d-{slot}/raw.png',
                     output_size='2K 16:9 (gemini imageSize 2K)', depends_on=deps,
                     gates=['register to the crop (masks.py reg: unchanged_share >= 0.90 on a tight crop, residual <= 1 px)', 'size vs the card +-5% (room-wheel 4; refit in code only to shrink)',
                            'RND2 0 outside the zone', 'pasted test (EDGE, SHADOW, SHARP 0.85-1.15, GRAIN 0.80-1.25, BLACK)', 'halo_scan (FB-R1): no rim, frame line or box edge at x1-x2',
                            'shadow side as the frame', 'fidelity: shape, count, colour vs our still; nothing added that is not sold', 'fixed furniture unchanged (occlude in code)'],
                     wheel_step=dict(kind='default', slot=slot, product=p['card_id'], crop=crop, refs=[r.strip('<>') for r in refs], aspect='16:9',
                                     zone={'boxes': [[round(p['_px'][0] - 20), round(p['_px'][1] - 20), round(p['_px'][2] + 20), round(p['_px'][3] + 20)]]}),
                     why_provider='Gemini nano-banana-2 2K crop edit: all 106 layers now in the tour came from 100 such calls (FB128/FB130); Seedream has no edit run in the ledger',
                     _order=okey)
            if not f['size_cm']:
                j['gates'].append('NO SIZE GATE: the card has no dimensions (sourcing-agent)')
            self.ruled(j)
            if p.get('ruling'):
                j['ruling'] = p['ruling']
            self.jobs.append(j)
            prev = jid
            fr['jobs'] += 1
        dflt_ids = [j['id'] for j in self.jobs if j.get('frame') == frame and j.get('style') == style and j['kind'] in ('default', 'placeholder')]
        # options: each wheel to 3 (default + 2); a published half wheel gets only what it lacks
        planned = {}
        for slot, (p, df) in defaults.items():
            have = pub_slot(pub, slot)
            if not have and not any(j['id'] == f'RL-{style}-{room}-{frame}-d-{slot}' for j in self.jobs):
                continue
            n_have = max(1, len(have))
            pool = []
            for n in range(2, 13):
                wj = self.J.get(f'R-{style}-{room}-{frame}-wheel-{slot}-{n}') or self.J.get(f'R-{style}-{room}-{frame}-sample-{slot}-{n}')
                if not wj:
                    continue
                if str(wj.get('status')).startswith('blocked'):
                    continue
                if not wj.get('products') or str(wj.get('status')).startswith(('placeholder', 'duplicate')):
                    continue
                cid = wj['products'][0]['card_id']
                rep_ = str(((sdefs.get(slot) or {}).get('replaces')) or '')
                if (style, room, slot) in DEFAULT_CARD and rep_ and any(len(t) >= 6 and t in cid for t in re.split(r'[^a-z0-9-]+', rep_.lower()) if t):
                    continue  # FB132: a slot opened by DEFAULT_CARD keeps out the typology its by_style rule replaced (FB114)
                okey_ = (cid, json.dumps(wj['products'][0].get('option'), sort_keys=True))
                if cid in have or okey_ == (p['card_id'], json.dumps(p.get('option'), sort_keys=True)) or any(okey_ == x[2] for x in pool):
                    if cid in have:
                        self.done.append(dict(style=style, frame=frame, slot=slot, product=cid, option_n=n, by='published manifest-wheels'))
                        fr['done'] += 1
                    continue
                if cid in SRC_EXCLUDE.get((style, room, slot), ()):
                    continue  # SRC-LAST ruling 10
                f67 = fb67_out(style, room, slot, cid)
                if f67:  # FB67: the card's designs left this slot's list, or stay only as no_render
                    if f67 not in self.fb67_out:
                        self.fb67_out.append(f67)
                    continue
                pool.append((cid, wj, okey_))
            for cid, opt, n_r in SRC_OPTION.get((style, room, slot), []):  # SRC-LAST: approved options with no open condition
                okey_ = (cid, json.dumps(opt, sort_keys=True))
                if cid in have or okey_ == (p['card_id'], json.dumps(p.get('option'), sort_keys=True)) or any(okey_ == x[2] for x in pool):
                    continue
                pool.append((cid, dict(id=f'src-last-{n_r}-{cid}', products=[dict(card_id=cid, option=opt)], depends_on=[], inputs=[], ruling=rpath(n_r),
                                       **({'conditional': SRC_COND[n_r], 'fb135': 'docs/studio-rules.md FB135 (4)'} if n_r in SRC_COND else {})), okey_))
            for pk in ((sel_.get(slot) or {}).get('picks') or [])[1:]:  # FB147 (2026-12-26): the designer-approved wheel options in data/selections
                if not pk.get('fb147') or not pk.get('card_id'):
                    continue
                okey_ = (pk['card_id'], json.dumps(pk.get('option'), sort_keys=True))
                if pk['card_id'] in have or okey_ == (p['card_id'], json.dumps(p.get('option'), sort_keys=True)) or any(okey_ == x[2] for x in pool):
                    continue
                pool.append((pk['card_id'], dict(id='fb147-' + pk['card_id'], products=[dict(card_id=pk['card_id'], option=pk.get('option'))], depends_on=[], inputs=[],
                                                 ruling=pk.get('ruling'), **({'priority': pk['priority']} if pk.get('priority') else {})), okey_))
            for k, (cid, wj, _) in enumerate(pool[:max(0, 3 - n_have)]):
                planned[(slot, n_have + 1 + k)] = (p, df, wj)
            short = max(0, 3 - n_have - len(pool))
            for k in range(short):  # the wheel stays short: an option card is missing
                self.blk['product'][(style, room, slot, f'option {3 - short + 1 + k}')] += 1
                self.blk['product_jobs'][(style, room, slot)] += 1
        for (slot, n), (p, df, wj) in sorted(planned.items(), key=lambda kv: (kv[0][1], kv[0][0])):
            if True:
                op = wj['products'][0]
                hk = HELD.get((style, frame, slot + '@' + op['card_id']))
                if hk:
                    self.blk['held'].append(dict(style=style, frame=frame, slot=slot, option_n=n, card=op['card_id'], why=hk))
                    continue
                of = facts_for(op['card_id'], op.get('option'), slot)
                if not of:
                    self.blk['product'][(style, room, slot, f'option {n} (card file missing)')] += 1
                    continue
                if (style, room, slot) in FB135_ENV and not fits_env(dict(sdefs.get(slot) or {}), of):
                    self.blk['product'][(style, room, slot, f'option {n}: {op["card_id"]} {of["size_cm"]} is outside the FB135 envelope {(sdefs.get(slot) or {}).get("envelope_cm")}')] += 1
                    self.blk['product_jobs'][(style, room, slot)] += 1
                    continue
                stid = next((d for d in wj['depends_on'] if '-studio-still-' in d), None)
                sp = next((i.get('path') for i in wj.get('inputs') or [] if 'studio still' in i.get('role', '') and i.get('path')), None)
                st = self.still_ref(still_id=stid, path=sp, card_id=op['card_id'], option=op.get('option'), slot=slot)
                okey = rk + (n, fo, len(self.jobs))
                deps = list(dflt_ids[-1:]) if dflt_ids else []
                refs = []
                if st[0] == 'ok':
                    refs.append(st[1])
                elif st[0] == 'need':
                    sid = self.add_still(st[1], tier, style, room, slot, n, okey)
                    if sid:
                        deps.append(sid)
                        refs.append('<' + sid + '>')
                if not refs:
                    self.blk['still_card'][(style, slot, op['card_id'])] += 1
                same_card = op['card_id'] == p['card_id'] and not pub_slot(pub, slot)[1:] and False or op['card_id'] == p['card_id']
                full = slot in BIG or (p['_px'][2] - p['_px'][0]) > 0.55 * CANVAS[0]
                crop = crop_for(p['_px'], full=full)
                ratio = (of['size_cm'].get('height') or 0) / (df['size_cm'].get('height') or 1) if df['size_cm'].get('height') and of['size_cm'].get('height') else 1
                px2 = list(p['_px'])
                px2[1] = px2[3] - (px2[3] - px2[1]) * ratio
                sh, _ = share(px2, crop)
                if not re.match(r'card (W ?x ?D ?x ?H|W ?x ?H|H|D ?x ?H)', str(p.get('size_src') or '')) or not of['size_cm'].get('height'):
                    sh = None
                sdef = dict(sdefs.get(slot) or {}, id=slot)
                prompt = P.wheel_option(df, of, sdef, dict(shadow_side=shadow_words(side), fixed_words=fw, share_h=sh,
                                                         branch='branch' in str(df.get('name', '')).lower()))
                kind = 'recolour' if same_card else 'option'
                jid = f'RL-{style}-{room}-{frame}-o{n}-{slot}'
                inputs = [dict(role='image1 crop of the full default composite of the frame', produced_by=(dflt_ids[-1] if dflt_ids else None),
                               path=(pub or {}).get('manifests', [None])[-1] if not dflt_ids else plate, crop_px=crop, canvas=list(CANVAS))]
                for r in refs:
                    inputs.append(dict(role='image2 our QA-passed studio still of the option', produced_by=r[1:-1]) if r.startswith('<') else dict(role='image2 our QA-passed studio still of the option', path=r))
                j = dict(base, id=jid, tier=tier, kind=kind, provider='code' if same_card else 'gemini', model='code (recolour_layer.py, $0)' if same_card else 'gemini-3.1-flash-image',
                         slot=slot, option_n=n, card=of['_card'], card_id=op['card_id'], option=op.get('option'), size_cm=of['size_cm'], default_card=p['card_id'],
                         template='scripts/render/prompts/wheel_option.txt', prompt=None if same_card else prompt, inputs=inputs,
                         output=f'$HD_SCRATCH/fb132/{style}/{room}/{frame}/o{n}-{slot}/raw.png', output_size='2K 16:9' if not same_card else 'canvas 2720x1530 layer (code)',
                         depends_on=deps, registry_id=wj['id'],
                         gates=['register to the crop', 'size vs the card +-5% (the default\'s px/cm in this frame)', 'RND2 0 alone and in every overlapping combination', 'pasted test vs the default',
                                'halo_scan (FB-R1)', 'shadow side', 'fidelity vs our still of the option: shape, count, colour', 'same set key in every frame of the room (room-wheel 7)'],
                         wheel_step=dict(kind='option', slot=slot, product=op['card_id'], crop=crop, refs=[r.strip('<>') for r in refs], aspect='16:9'),
                         why_provider=('same card in another colour: a code recolour of the default layer, $0 (room-wheel 2.3)' if same_card else
                                       'Gemini nano-banana-2 2K crop edit of the default composite (the FB128/FB130 v-* steps that passed)'),
                         _order=okey)
                self.ruled(j)
                if wj.get('ruling'):
                    j['ruling'] = wj['ruling']
                for k_ in ('conditional', 'fb135'):
                    if wj.get(k_):
                        j[k_] = wj[k_]
                self.jobs.append(j)
                fr['jobs'] += 1

    def ruled(self, j):
        """FB132 rulings on one job: the jug's QA gate (ruling 7), the felt log carrier prompt (ruling 1 / F1)"""
        if j.get('card_id') in JUG_CARDS:
            j['gates'].insert(0, JUG_GATE)
            j['conditional'] = 'the new Seedream jug still ' + JUG_JOB + ' passes QA, silhouette checked against the SKU photos (ruling 7 if_wrong)'
            j['ruling'] = RULINGS + ' 7_mc_nightstand_vase_default'
            j['finish_ruling'] = JUG_FINISH_RULING
            if JUG_JOB not in j['depends_on']:
                j['depends_on'].append(JUG_JOB)
        if j.get('card_id') in JUG_CARDS and j.get('prompt') and j.get('kind') != 'still':
            # glossy (design-rulings-src-last G): the card's "silky" glaze reads as satin; every prompt of the jug says glossy
            j['prompt'] = j['prompt'].replace('milk jug vase, 28 15 cm', 'milk jug vase, 28 x 15 cm').replace('silky milky-white glaze', 'glossy milky-white glaze')
            if j['card_id'] == 'nightstand-vase-cj-white-milk-jug-28' and j.get('kind') == 'default':
                j['prompt'] = j['prompt'].rstrip() + ' ' + JUG_PLACE
            elif 'Glossy milky warm-white glaze' not in j['prompt']:
                j['prompt'] = j['prompt'].rstrip() + ' ' + JUG_FINISH
            j['finish_ruling'] = JUG_FINISH_RULING
        if j.get('card_id') == TOWEL_A2 and (j.get('option') or {}).get('set') == '2pc' and j.get('prompt'):
            # DYR-A2 B1/B2 page: sold as a set of 2, one towel hangs in the frame
            j['prompt'] = (j['prompt'].replace('add ONLY a set of exactly two pieces (count them: 2, no more, no fewer): ', 'add ONLY one towel, hanging (one of the set of two that is sold): ')
                           .replace('Exactly 2 pieces, as sold: count them. ', 'Exactly one towel in the frame. '))
            j['prompt'] = a2_text(j['card_id'], j['option'], j['prompt'])
        if j.get('card_id') == JAR_CARD and j.get('prompt'):
            j['prompt'] = jar_text(JAR_CARD, j['prompt'])  # DYR-A2 B8: the colour is painted; FB67 jar_8x8: buds #BF705E
            j['ruling'] = A2 + ' B_sku n8; ' + FB67 + ' jar_8x8.colour'
        if j.get('card_id') == 'magazine-holder-cj-felt-log-basket' and j.get('prompt'):
            j['prompt'] = magazine_fix(j['prompt'])
            j['ruling'] = RULINGS + ' 1_nordic_W0_magazine_holder / F1'

    def fixes(self):
        """(a) the known retakes and fixes from the QA and status files (the ones that need a paid call)"""
        out = []
        ws = 'assets/renders/wheel-studio/warm-modern'

        def fix(jid, style, room, frame, slot, kind, card_id, option, refs, prompt, why, gates, conditional=None, provider='gemini', inputs=None, n=1):
            c = cards().get(card_id) or {}
            out.append(dict(id=jid, tier='a', kind=kind, provider=provider, model='gemini-3.1-flash-image', style=style, room=room, frame=frame, slot=slot,
                            option_n=n, card=c.get('_path'), card_id=card_id, option=option, template='scripts/render/prompts/default_on_plate.txt' if kind == 'fix-default' else 'scripts/render/prompts/wheel_option.txt',
                            prompt=prompt, inputs=inputs or [], output=f'$HD_SCRATCH/fb132/fixes/{jid}/raw.png', output_size='2K 16:9', depends_on=[], gates=gates,
                            why=why, conditional=conditional, why_provider='Gemini 2K crop edit, the method of the layer it replaces', _order=(0, 0, 0, 0, len(out))))

        pubdir = {k: v for k, v in self.pub.items()}

        def comp(style, frame):
            p = pubdir.get((style, frame)) or {}
            return [dict(role='image1 crop of the published default composite (plate + the manifest default rows, composed in code by wheel_fb128 stack)', path=(p.get('manifests') or [None])[-1]),
                    dict(role='the approved plate under it', path=p.get('plate'))]

        def opt_prompt(style, frame, slot, dcard, dopt, ocard, oopt, side, extra, share_h=None, fixedw=''):
            df = facts_for(dcard, dopt, slot) or {}
            of = facts_for(ocard, oopt, slot)
            return P.wheel_option(df, of, dict(id=slot), dict(shadow_side=shadow_words(side), fixed_words=fixedw, share_h=share_h)) + ' ' + extra

        def dflt_prompt(card_id, option, slot, place, share_h, side, extra, fixedw=''):
            f = facts_for(card_id, option, slot)
            return P.default_on_plate(f, dict(placement_words=place, share_h=share_h, share_w='', shadow_side=shadow_words(side),
                                              light_words=light_words(side), fixed_words=fixedw), 2, 1) + ' ' + extra

        G_OPT = ['register', 'size vs the card +-5%', 'RND2 0', 'pasted test', 'halo_scan (FB-R1)', 'fidelity vs our still', 'one retake per id (room-wheel 11)']
        # 1-2: the swan candle holders, modern-country MB0 and MB1 (v-candles-2 listed for a retake)
        for fr_, sh in (('MB0', 'about 22%'), ('MB1', 'about 20%')):
            fix(f'RL-fix-modern-country-master-{fr_}-o2-candle-holders', 'modern-country', 'master', fr_, 'candle-holders', 'fix-option',
                'candle-holders-aliexpress-ridged-chamberstick-swan-handle-bronze', None, ['R-modern-country-master-studio-still-candle-holders-2'],
                opt_prompt('modern-country', fr_, 'candle-holders', 'candle-holders-cj-ceramic-chamberstick-beige-pair', None,
                           'candle-holders-aliexpress-ridged-chamberstick-swan-handle-bronze', None, 'left',
                           'The swan handles are small: each rises to about 0.65 of its dish width, not higher (the first take drew the swan 1.43x the card). Two chambersticks, as sold, each dish 13 cm across.', share_h=sh),
                'status/fb130-wheels.json: the swan candles (v-candles-2, both frames) stay listed for a retake when credit returns; the swan was drawn 1.43x the card height',
                G_OPT + ['publish only with the d-candles default (HOLD: card size)'], conditional='publish waits on the d-candles card-size answer (owner question 2); the edit itself can run',
                inputs=comp('modern-country', fr_) + [dict(role='image2 our studio still', path=self.ok.get('R-modern-country-master-studio-still-candle-holders-2'))], n=2)
        # 3-5: nordic B2 vanity smalls, second rejects (0.90 / 0.82 / 0.80 of the card after one retake): method change = one item per call, tight crop
        for slot, card, sh, why in (('toothbrush-cup', 'toothbrush-cup-cj-silver-travertine-cup', 'about 18%', 'd-cup-r 0.82 of the card after its retake'),
                                    ('vanity-vase', 'vanity-vase-aliexpress-sand-oat-bud-vase-g-series', 'about 21%', 'd-vase-r 0.80 of the card after its retake')):
            ref = f'{ws}/bath/{slot}/{card}.png'
            fix(f'RL-fix-nordic-bath-B2-d-{slot}', 'nordic', 'bath', 'B2', slot, 'fix-default', card, None, [ref],
                dflt_prompt(card, None, slot, 'It stands alone on the stone top of the oak washstand, to the right of the basin, at the same spot as now; replace the one that stands there now.',
                            sh, 'left', 'Only this one object changes; the soap dispenser and the other object stay exactly as they are.'),
                'status/qa/fb130-wheels-qa.json round3.listed: ' + why + ' (second rejection: the three-in-one vanity edit draws small). Method change: one object per call, a 1100 px crop',
                G_OPT, inputs=comp('nordic', 'B2') + [dict(role='image2 our studio still', path=ref)])
        ref = f'{ws}/dining/soap-dispenser/soap-dispenser-cj-sand-ribbed-ceramic-pump-bottle.png'
        fix('RL-fix-nordic-bath-B2-o2-soap-dispenser', 'nordic', 'bath', 'B2', 'soap-dispenser', 'fix-option', 'soap-dispenser-cj-sand-ribbed-ceramic-pump-bottle', None, [ref],
            opt_prompt('nordic', 'B2', 'soap-dispenser', 'soap-dispenser-cj-matte-ceramic-cream-black-pump', None, 'soap-dispenser-cj-sand-ribbed-ceramic-pump-bottle', None, 'left',
                       'Only the soap dispenser changes; the cup and the vase beside it stay exactly as they are.', share_h='about 27%'),
            'status/qa/fb130-wheels-qa.json round3.listed: v-smalls-r 0.90 of the card after its retake (second rejection). Method change: one object per call', G_OPT,
            inputs=comp('nordic', 'B2') + [dict(role='image2 our studio still', path=ref)], n=2)
        # 6: nordic W0 magazine holder, and F1 the same retake in nordic MB0 (design-rulings-fb132 1 and F1: the tub drawn; the card and our
        # fb123-post still show the tall felt log carrier). The prompt is fixed per ruling 1 (a)-(c) by magazine_fix.
        stp = STILL_OVERRIDE['magazine-holder-cj-felt-log-basket'][0]
        mag = [('W0', 'work', [1845, 1070, 2069, 1348], None,
                'It stands on the floor between the curtain and the desk, at the spot of the low felt tub that stands there now; replace that tub. It does not cover the desk pedestal or the curtain hem.',
                'status/qa/fb130-wheels-qa.json layers.W0.d-magazine: the shape is the M0-N wheel-studio tub; design-rulings-fb132 1: retake (the card 45 x 32 x 40, concave rim, wood handles)',
                'box = the clay box (card size, $HD_SCRATCH/fb101/nordic/work/W0/clay/clay.json); the share is the box height over the crop height'),
               ('MB0', 'master', [2474, 1112, 2719, 1365], 252,
                'It stands on the floor at the right, at the spot of the low felt tub that stands there now (it runs off the right edge of the frame as now); replace that tub.',
                'design-rulings-fb132 F1: the published MB0 d-magazine-r10 (HD_PUBLIC=0) is the same wrong tub as W0 (curved handle, near-level rim); one edit, same reference and prompt as ruling 1',
                'box = the published r10 tub, the basket body only (x from 2474, the handle end; MOCK46: the old 2409 was the lamp leg piece cut into that layer; the crop is the same); the clay spot (1.04, 18.50) is 27% outside the frame on the right; at its floor contact (1.21, 18.17) the clay camera gives 40 cm = 252 px')]
        # MOCK46 (2026-12-23): in MB0 the floor lamp's lower middle leg stands between the camera and the wall left of the basket; the r10 cut
        # painted it into the basket layer. The cut of the retake keeps it out, and its gates check it with the basket hidden.
        MAG_CUT = {'MB0': dict(
            cut=('cut in code (room-wheel 5): the difference against the default composite inside the box gives the basket layer and its shadow. '
                 'The lamp leg belongs to the floor-lamp layer (d-right) and must not remain in the basket layer: the basket layer keeps only the '
                 "basket's own connected component (body, rim, handles, tabs, papers); any pixel of the floor lamp's legs the edit redraws (the lower "
                 'middle leg at x ~2409-2427, y ~1258-1336, the right leg behind the basket) and its shadow (the leg shadow left of x ~2500) are taken '
                 'out of the basket layer; the floor-lamp layer already carries the whole tripod (MOCK46 scripts/render/mock46/move_leg.py, after QA), '
                 'so nothing of the lamp is added to the basket layer'),
            gates=['the lamp leg is not in the basket layer: the basket layer alpha is one connected component (the basket), none of it left of x 2474 '
                   'below the handle, and its shadow holds no lamp-leg shadow left of x ~2500',
                   'checked with the basket hidden: on the MB0 stack without the magazine-holder row the floor lamp stands whole, all legs to the '
                   'floor, with their shadows (eye x1-x2, scripts/render/mock46/sheet46.py rows 2-4)'])}
        for fr_, rm_, box, hpx, place, why, how in mag:
            crop = crop_for(box)
            sh = f'about {round(100 * (hpx or (box[3] - box[1])) / (crop[3] - crop[1]))}%'
            fix(f'RL-fix-nordic-{rm_}-{fr_}-d-magazine-holder', 'nordic', rm_, fr_, 'magazine-holder', 'fix-default', 'magazine-holder-cj-felt-log-basket', None, [stp],
                magazine_fix(dflt_prompt('magazine-holder-cj-felt-log-basket', None, 'magazine-holder', place, sh, 'left', '')), why,
                G_OPT + ['fidelity (ruling 1): concave rim low in the middle, 40 cm at the handle ends, straight round wood handles on tan tabs, #646462 neutral grey, plain front (no pocket), three blank folded papers'],
                inputs=comp('nordic', fr_) + [dict(role='image2 our studio still (never the wheel-studio tub)', path=stp)])
            out[-1].update(box_px=box, crop_px=crop, box_how=how, ruling=RULINGS + (' 1_nordic_W0_magazine_holder' if fr_ == 'W0' else ' F1'))
            if fr_ in MAG_CUT:
                out[-1]['cut'] = MAG_CUT[fr_]['cut']
                out[-1]['gates'] = out[-1]['gates'] + MAG_CUT[fr_]['gates']
                out[-1]['cut_note'] = ('MOCK46 2026-12-23: the lamp leg moved out of d-magazine r10 in code; QA PASS (status/qa/mock45-qa.json mock46_r2) and '
                                       'published at HD_PUBLIC=0 as the -m46 files (scripts/render/mock45/publish_m45b.py); the edit replaces the -m46 basket')
            out[-1]['inputs'][0]['crop_px'] = crop
        # 7: nordic B1 beige candle (design ruling 2: the black take becomes option 2; the beige default needs check2 of its still, then a full-frame edit)
        stc = self.ok.get('R-nordic-bath-studio-still-candle-1')
        if not stc:  # the nordic beige still failed QA: a still retake first (twice failed -> Seedream), in the fix list before the edit
            sid = self.add_still('R-nordic-bath-studio-still-candle-1', 'a', 'nordic', 'bath', 'candle', 1, (0, 0, 0, 0, len(out)))
            sj = self.jobs.pop()
            sj['why'] = 'R-nordic-bath-studio-still-candle-1 is ok=false (fb122/fb123 post index): the beige default needs its own still before the edit'
            out.append(sj)
        fix('RL-fix-nordic-bath-B1-d-candle', 'nordic', 'bath', 'B1', 'candle', 'fix-default', 'candle-cj-matte-footed-ceramic-cup-12', {'color': 'beige'}, [stc],
            dflt_prompt('candle-cj-matte-footed-ceramic-cup-12', {'color': 'beige'}, 'candle', 'It stands where the candle stands in image 1; replace it with the beige one.', 'about 8%', 'left',
                        'Full frame: keep the whole of image 1 unchanged except this candle.'),
            'status/fb130-wheels.json round2.frames.B1.candle (design ruling 2): the black d-small-r becomes option 2; the beige default CJJT137211302BY needs check2 of R-nordic-bath-studio-still-candle-1, then a full-frame edit',
            G_OPT + ['check2 on R-nordic-bath-studio-still-candle-1 before the call ($0)'],
            inputs=comp('nordic', 'B1') + [dict(role='image2 our studio still', path=stc) if stc else dict(role='image2 our studio still (the retake above)', produced_by=sid)])
        if not stc:
            out[-1]['depends_on'] = [sid]
        # 8-9: nordic MB0/MB1 v-sconces-2 (1.45-1.8x the card and unlit; hangs at the old point)
        for fr_ in ('MB0', 'MB1'):
            fix(f'RL-fix-nordic-master-{fr_}-o2-bedside-sconces', 'nordic', 'master', fr_, 'bedside-sconces', 'fix-option', 'bedside-sconces-cj-linen-wave-flush', None,
                ['assets/renders/wheel-studio/nordic/bedside-sconces-cj-linen-wave-flush.png'],
                opt_prompt('nordic', fr_, 'bedside-sconces', 'bedside-sconces-cj-linen-half-drum-black-trim', None, 'bedside-sconces-cj-linen-wave-flush', None, 'left',
                           'Each sconce hangs at the point of the d-bedwall-r sconce, not at the old point; it is switched on, warm, inside the shade.', share_h='about 9%'),
                'status/fb128-nordic-wheels.json round3.open[0]: v-sconces-2 (both frames) 1.45-1.8x the card and unlit, needs its own retake from our still',
                G_OPT, inputs=comp('nordic', fr_) + [dict(role='image2 our studio still', path='assets/renders/wheel-studio/nordic/bedside-sconces-cj-linen-wave-flush.png')], n=2)
        # 10: kitchen-sconce-3 (modern-country dining) still retake: the raw shadow fell left; mirrored, it became a smudge
        j = self.J.get('R-modern-country-dining-studio-still-kitchen-sconce-3') or {}
        pr = j.get('product') or {}
        f = facts_for(pr.get('card_id') or 'kitchen-sconce-aliexpress-ceramic-brass-gooseneck-434249', pr.get('option'), 'kitchen-sconce')
        if f:
            out.append(dict(id='RL-fix-still-modern-country-dining-kitchen-sconce-3', tier='a', kind='fix-still', provider='gemini', model='gemini-3.1-flash-image',
                            style='modern-country', room='kitchen', frame='studio', slot='kitchen-sconce', option_n=3, card=f['_card'], card_id=f['card_id'], option=pr.get('option'),
                            template='scripts/render/prompts/still.txt', prompt=P.still(f), inputs=[], output='$HD_SCRATCH/fb132/fixes/kitchen-sconce-3/raw.png', output_size='1K 1:1',
                            depends_on=[], gates=['check2 halo_by_side: the shadow falls lower right (no mirror in code)', 'pixcheck', 'dE00', 'eye x1-x2'],
                            why='bad still R-modern-country-dining-studio-still-kitchen-sconce-3: the raw shadow fell left; mirrored in code it became a detached smudge (frontend-dev MOCK41)',
                            why_provider='Gemini 1K t2i still; one retake (the second failure of this still moves it to Seedream)', _order=(0, 0, 0, 0, len(out))))
        # the four conditional retakes were ruled exceptions (design-rulings-fb132 2-5): dropped, see DROPPED
        # ruling 4: the H0 key-tray layers were found; a $0 publish job after QA (nothing paid)
        kt = [os.path.join(KEY_TRAY_DIR, s_, 'layer.png') for s_ in ('d-console', 'v-key-tray-2', 'v-key-tray-3')]
        if KEY_TRAY_DIR and all(os.path.exists(k_) for k_ in kt):
            out.append(dict(id='RL-code-nordic-hall-H0-key-tray-wheel', tier='a', kind='publish', provider='code', model='code (publish, $0)', style='nordic', room='hall', frame='H0',
                            slot='key-tray', option_n=1, card=(cards().get('key-tray-aliexpress-travertine-bathroom-dresser-kitchen-122621') or {}).get('_path'),
                            card_id='key-tray-aliexpress-travertine-bathroom-dresser-kitchen-122621', option=None, template=None, prompt=None,
                            inputs=[dict(role='layer + shadow (QA-passed FB128, halo_scan FB132)', path=os.path.join(KEY_TRAY_DIR, s_, 'layer.png')) for s_ in ('d-console', 'v-key-tray-2', 'v-key-tray-3')],
                            output='assets/renders/master/nordic/fb128-2026-12-19/manifest-wheels-fb128-H0.json (a key-tray wheel: d-console default + v-key-tray-2, v-key-tray-3)',
                            output_size='canvas 2720x1530 layers', depends_on=[],
                            gates=['QA ($0, changed only, EFF1.2): v-key-tray-2 the 27 px frame line halo_scan dropped; all three at x1-x2 on the H0 stack (sheet ' + os.path.join(KEY_TRAY_DIR, 'sheet-H0-key-tray-x2.jpg') + ')',
                                   'RND2 0 in all 12 combinations (halo_scan FB132: 0)', 'row note: size exception, w 0.90 of the card; the page states 24.5 x 12 x 2'],
                            why='design-rulings-fb132 4: exception; the layers exist (QA FB128: d-console look/fidelity PASS, size w 0.89; v-key-tray-2 PASS round5; v-key-tray-3 PASS)',
                            ruling=RULINGS + ' 4_nordic_H0_key_tray', status=KT_DONE, qa='status/qa/fb132-prep-qa.json items.1_nordic_H0_key_tray_wheel: PASS',
                            tool='scripts/render/fb132/publish_h0_key_tray.py', repocheck='scripts/render/fb128_r4/repocheck4.py H0: 12 combinations, 0 px outside the union; every file identical to its QA copy',
                            why_provider='code only', _order=(0, 0, 0, 0, len(out))))
        # REG1 live-frames QA (status/qa/reg1-live-frames-qa.json defects_ranked 1, 3, 4; binding): the paid retakes, run-list jobs only.
        # Image 1 of each edit is the frame composed in code without the slot's row (a $0 prep job, tourstack); image 2 is OUR still
        # (never a SKU photo). The SKU's true shape is written in words from the QA's view-only reading of the SKU photos.
        QR = 'status/qa/reg1-live-frames-qa.json'
        G_R1 = G_OPT + ['the cut and shadow in code against the prep composite (room-wheel 5), the old row replaced only after QA', 'eye x1-x2 and the close-up (QA once, EFF1.2)']

        def prep(jid, cfg, slot, crop, why):
            """the $0 prep of image 1: the frame's stack composed without the slot's row (tourstack.Stack(cfg).compose(skip_slot=slot)), cropped"""
            out.append(dict(id=jid, tier='a', kind='fix-code', provider='code', model='code ($0)', style=cfg.split('.')[1], room=cfg.split('.')[0], frame=None,
                            slot=slot, option_n=1, card=None, card_id=None, option=None, template=None, prompt=None,
                            inputs=[dict(role='the tour config (read only)', path='site/tools/tour/' + cfg)],
                            output=f'$HD_SCRATCH/reg1fix/prep/{jid}.png', output_size=f'crop {crop} of the 2720x1530 compose, LANCZOS to 2720x1530 (FB128)',
                            depends_on=[], gates=['the crop holds no pixel of the old row of ' + slot + ' (skip_slot)', 'the rest of the stack as the tour shows it (the published rows)'],
                            what=f"scripts/render/mock45/tourstack.py: Stack('{cfg}').compose(skip_slot='{slot}', with_lights=False)[crop]", why=why, qa=QR,
                            why_provider='code only', _order=(0, 0, 0, 0, len(out))))
            return jid

        def r1_edit(jid, cfg, frame, slot, card_id, option, still, f_over, place, share_h, side, extra, why, crop, cond=None, still_job=None):
            f = dict(facts_for(card_id, option, slot), **(f_over or {}))
            sh_ = (f_over or {}).get('shape')
            if sh_:  # the true shape in words (default_on_plate has no shape slot)
                extra = (f"Its shape: {sh_['shape'].rstrip('. ')}; {sh_['size'].rstrip('. ')}. It is not {sh_['not'].rstrip('. ')}. " + extra).strip()
            pr = P.default_on_plate(f, dict(placement_words=place, share_h=share_h, share_w='', shadow_side=shadow_words(side),
                                            light_words=light_words(side), fixed_words=''), 2, 1) + ' ' + extra
            pid = prep(jid.replace('RL-fix-', 'RL-prep-'), cfg, slot, crop, 'image 1 of ' + jid)
            ref = dict(role='image2 our studio still', produced_by=still_job) if still_job else dict(role='image2 our studio still', path=still)
            fix(jid, cfg.split('.')[1], cfg.split('.')[0], frame, slot, 'fix-default', card_id, option, [still_job or still], pr, why, G_R1, conditional=cond,
                inputs=[dict(role='image1 crop of the frame composed without the ' + slot + ' row (the prep job)', produced_by=pid, crop_px=crop, canvas=list(CANVAS)), ref])
            out[-1].update(depends_on=[pid] + ([still_job] if still_job else []), crop_px=crop, qa=QR, replaces_row=f'{cfg} rows[{slot}] (after QA)')
            return out[-1]

        # 1. the open-weave drum pendant (M0-B on sale, M0-MED contained): no still of the true SKU passed (R-*-pendant-3 ok false twice):
        # a new Seedream text-only still first (wheel-pipeline 3: a still that failed twice changes method)
        PEN = 'pendant-aliexpress-dense-woven-rattan-dome-pendant'
        PEN_OPT = {'color': 'warm-light', 'size': '40x29'}
        PEN_SHAPE = dict(
            shape=('An open-weave rattan drum pendant shade with rounded shoulders: a flat round crown that rounds over at the shoulders into straight, '
                   'almost vertical sides down to an open hem, woven in an open diagonal lattice with small gaps the warm light shows through, '
                   'with two or three horizontal woven bands around the sides'),
            size='40 cm across and 29 cm tall, wider than it is tall, on a short plain cord', lit=True,
            **{'not': 'a solid dense dome, a half sphere, a bell or a flared low dome; the weave is open, not closed'})
        PEN_TEX = 'an open diagonal lattice weave with small even gaps, two or three horizontal woven bands'
        pf = dict(facts_for(PEN, PEN_OPT, 'pendant'), shape=PEN_SHAPE, name='Open-weave rattan drum pendant with shoulders, 40 x 29 cm', texture=PEN_TEX)
        sjid = 'RL-still-reg1-boho-living-pendant-open-weave-drum'
        out.append(dict(id=sjid, tier='a', kind='still', provider='seedream', model='dola-seedream-5-0-pro-260628', style='boho', room='living', frame='studio',
                        slot='pendant', option_n=1, card=pf['_card'], card_id=PEN, option=PEN_OPT, template='scripts/render/prompts/still.txt', prompt=P.still(pf),
                        inputs=[], output=f'$HD_SCRATCH/reg1fix/stills/{sjid}.png', output_size='2048x2048 (1:1, 2K; published at the wheel-studio size)', depends_on=[],
                        gates=['studio-stills: check2 (backdrop, halo_by_side, the shadow side lower right), pixcheck x1 + x3 no copy, dE00 vs #B98A55 <= 3.5, ratio W/H 1.38 +-8%, eye x1-x2',
                               'silhouette vs the SKU photos (view only, never an input): open diagonal weave, rounded shoulders, straight sides, horizontal bands (QA reg1 M0-B finding 1)'],
                        why=QR + ' defects_ranked 1: no still of the true SKU passes (R-boho-kitchen-studio-still-dining-pendant-3 / R-boho-master-studio-still-pendant-3 ok false after the retake)',
                        why_provider='Seedream t2i 2K, text only (the Gemini still failed twice: wheel-pipeline 3); never a SKU photo as an input', tried_before=2,
                        method='studio-stills (.claude/skills/studio-stills): text only', _order=(0, 0, 0, 0, len(out))))
        for cfg, fr_, crop, sh, cond in (
                ('living-room.boho.json', 'M0-B', crop_for([1403, 0, 1653, 325]), 'about 38%', None),
                ('living-room.mediterranean.json', 'M0-MED', crop_for([1385, 0, 1628, 447]), 'about 50%',
                 'M0-MED keeps the FB54 sale block until this layer passes QA (sale "blocked", open_card false)')):
            st_ = cfg.split('.')[1]
            r1_edit(f'RL-fix-{st_}-living-{fr_}-d-pendant', cfg, fr_, 'pendant', PEN, PEN_OPT, None, dict(shape=PEN_SHAPE, name=pf['name'], texture=PEN_TEX),
                    'It hangs from the ceiling where the pendant hangs in image 1, on the same short cord; replace that shade.', sh, 'left',
                    'Replace the solid dome shade of image 1 with the open-weave drum of image 2; it is switched on, warm light inside the shade.',
                    QR + f' frames[{st_}/living/{fr_}] pendant: a solid dense dome where the SKU is an open diagonal-weave drum with shoulders' + (' (on sale: defects_ranked 1)' if fr_ == 'M0-B' else ' (contained, FB54)'),
                    crop, cond=cond, still_job=sjid)
        # 2. M0-B chambersticks: bronze, swan-neck handle (our passing still R-modern-country-master-studio-still-candle-holders-2)
        CH = 'candle-holders-aliexpress-ridged-chamberstick-swan-handle-bronze'
        r1_edit('RL-fix-boho-living-M0-B-d-candle-holders', 'living-room.boho.json', 'M0-B', 'candle-holders', CH, {'color': 'bronze'},
                self.ok.get('R-modern-country-master-studio-still-candle-holders-2'), None,
                'They stand where the two chambersticks stand in image 1; replace those two.', 'about 30%', 'left',
                'Two chambersticks, as sold, in antique bronze (warm brown-gold metal, not black iron): each a ridged round dish 13 cm across with a short '
                'candle cup and a swan-neck scroll handle that curls up from the rim to about 0.65 of the dish width; a plain cream taper in each.',
                QR + ' defects_ranked 3: rendered dark matte iron with a plain dish and a loop handle',
                crop_for([1430, 1023, 1616, 1254]))
        # 3. the straight-cone bowl on a foot ring, Large White (M0-N, country kitchen D1): conditional on the designer (the $0 alternative:
        # switch the card's option to Large Natural if that matches the render)
        BW = 'bowl-cj-speckled-ivory-wide-bowl-21'
        BW_STILL = 'assets/renders/wheel-studio/warm-modern/living-room/bowl/bowl-cj-speckled-ivory-wide-bowl-21-v2.png'
        BW_SHAPE = dict(shape=('A wide shallow stoneware bowl shaped as a straight open cone (a "rain hat"): straight walls flaring out from a small foot ring '
                               'to a thin rim, no curve in the wall; cream glaze with a tan-brown spiral brush swirl inside'),
                        size='21.3 cm across and 5.2 cm tall, about four times as wide as tall',
                        **{'not': 'a rounded bowl with curved walls, and not a deep bowl'})
        BCOND = ('master-designer: the retake runs only if the card stays on Large White; the $0 alternative is to switch the card to the speckled Large '
                 'Natural SKU if that matches the render (' + QR + ' defects_ranked 4)')
        # DYR-A2 B9 (2026-12-23): the card goes to Large Natural (CJCJ241334802BY) in both frames, so BCOND is answered; the check on the
        # SKU photos (view only, scratch) shows Natural is the same straight "pointed noodle bowl" cone as White (D 21.3 x H 5.2, small foot,
        # raw clay rim), and both frames show a rounded bowl: the shape does not match, so the $0 paths do not close it and both retakes are
        # needed. They wait in blockers.held: a studio still of Natural first (paid, not approved) and the two retakes (paid, not approved).
        self.a2_held = []
        for cfg, fr_, rm_ in (('living-room.nordic.json', 'M0-N', 'living'), ('dining.modern-country.json', 'D1', 'kitchen')):
            st_ = cfg.split('.')[1]
            self.a2_held.append(dict(style=st_, frame=fr_, slot='bowl', card=BW, option={'other': 'large-natural-color'}, sku='CJCJ241334802BY',
                                     role='fix-default (retake)', ruling=A2 + ' B_sku n9',
                                     why=('DYR-A2 B9, check FAILED on the SKU photos: Large Natural is the same straight open cone on a small foot as Large White '
                                          '(D 21.3 x H 5.2, a raw clay rim, matte speckled ivory), and the ' + fr_ + ' layer is a rounded bowl with near-vertical walls: '
                                          'the swap fixes the glaze, not the shape. Needs a studio still of Large Natural (paid, not approved) and then one Gemini 2K retake '
                                          'of RL-fix-' + st_ + '-' + rm_ + '-' + fr_ + '-d-bowl (paid, not approved); "not yet on sale" until QA'),
                                     was=f'RL-fix-{st_}-{rm_}-{fr_}-d-bowl and RL-prep-{st_}-{rm_}-{fr_}-d-bowl (a-conditional, {QR} defects_ranked 4)'))
        # REG1FIX (status/qa/reg1fix-qa.json, binding; 2026-12-23): the paid follow-ups. The tray retake runs (the $0 bowl removal failed:
        # the bowl floats and the rim doubles; a $0 move would change the approved position). Every other item had its one $0 second try
        # ($HD_SCRATCH/reg1fix2, fix_reg1b.py); one that FAILS QA there gets its paid job here, with no third $0 try (coordinator 2026-12-23).
        QF = 'status/qa/reg1fix-qa.json'
        MCC = 'living-room.modern-country.json'
        TRAY = 'desk-tray-aliexpress-bamboo-round-tray-with-scalloped-edge'
        tray_crop = crop_for([1224, 1187, 1377, 1272])
        pid = 'RL-prep-modern-country-living-M0-MC-d-tray-bowl'
        out.append(dict(id=pid, tier='a', kind='fix-code', provider='code', model='code ($0)', style='modern-country', room='living-room', frame=None,
                        slot='tray', option_n=1, card=None, card_id=None, option=None, template=None, prompt=None,
                        inputs=[dict(role='the tour config (read only)', path='site/tools/tour/' + MCC)],
                        output=f'$HD_SCRATCH/reg1fix/prep/{pid}.png', output_size=f'crop {tray_crop} of the 2720x1530 compose, LANCZOS to 2720x1530 (FB128)',
                        depends_on=[], gates=['the crop holds no pixel of the old tray and bowl rows', 'the rest of the stack as the tour shows it (the published rows, the -r1f set A)'],
                        what=f"scripts/render/mock45/tourstack.py: Stack('{MCC}'), rows of the tray and bowl slots left out, compose(with_lights=False)[crop]",
                        why='image 1 of RL-fix-modern-country-living-M0-MC-d-tray-bowl', qa=QF, why_provider='code only', _order=(0, 0, 0, 0, len(out))))
        BWS = 'assets/renders/wheel-studio/warm-modern/living-room/bowl/bowl-cj-speckled-ivory-wide-bowl-21-v2.png'
        ft = facts_for(TRAY, None, 'tray')
        prt = P.default_on_plate(ft, dict(placement_words='It lies on the coffee table where the round tray lies in image 1, at the same size.',
                                          share_h='about 6%', share_w='', shadow_side=shadow_words('left'), light_words=light_words('left'), fixed_words=''), 2, 1)
        prt += (' On the tray, the bowl of image 2 sits on the tray floor, inside the scalloped rim: its foot ring rests on the tray floor with a soft '
                'contact shadow, the far rim of the tray shows once behind the bowl (one rim, not two). One bowl only, empty. Keep the bowl at the '
                'size and place it has in the room now; nothing else changes.')
        fix('RL-fix-modern-country-living-M0-MC-d-tray-bowl', 'modern-country', 'living-room', 'M0-MC', 'tray', 'fix-default', TRAY, None, [BWS], prt,
            QF + ' items[2] (tray): FAIL, the bowl floats over the tray (foot at y 1243, tray floor from 1241-1242) and the far rim doubles; '
            'retake: one Gemini 2K edit of the tray with the bowl seated on its floor, our bowl still as the reference; recut tray + bowl in code',
            G_R1 + ['the bowl foot touches the tray floor (contact shadow), one far rim', 'the bowl at its approved size and position (bbox within 3 px)'],
            inputs=[dict(role='image1 crop of the frame composed without the tray and bowl rows (the prep job)', produced_by=pid, crop_px=tray_crop, canvas=list(CANVAS)),
                    dict(role='image2 our studio still (the bowl)', path=BWS)])
        out[-1].update(depends_on=[pid], crop_px=tray_crop, qa=QF, replaces_row=f'{MCC} rows[tray] and rows[bowl] (after QA)', estimate_usd=0.13,
                       note=('the waffle throw ghost (QA items[3]) passed its $0 second try (' + QF + ' round2 B2) and is published as '
                             'throw-cj-cotton-waffle-ruffle-khaki-150x200-r2f.png; this retake\'s QA re-looks at the exposed throw (round2 B2 '
                             'for_information: a faint seam and light specks ~1345-1365 x 1195-1215, a dark 1-2 px bar at the fill foot ~1292-1310 x 1222)'))
        # the paid jobs after the $0 second tries (reg1fix2): QA round 2 (QF round2, 2026-12-23) FAILED B1, B3 and B4, so each runs (no third
        # $0 try); B2 (the waffle throw) PASSED and was published (-r2f), so its fallback job is dropped
        R2 = '$HD_SCRATCH/reg1fix2 (scripts/render/mock45/fix_reg1b.py, sheet assets/renders/reg1fix-2026-12-23/sheet-r2.jpg)'
        QF2 = QF + ' round2'
        LAMP = 'floor-lamp-aliexpress-turned-solid-wood-floor-lamp-with-pleated'
        LAMPS = 'assets/renders/wheel-studio/modern-country/master/floor-lamp/floor-lamp-aliexpress-turned-solid-wood-floor-lamp-with-pleated.png'
        j_ = r1_edit('RL-fix-modern-country-living-M0-MC-d-floor-lamp', MCC, 'M0-MC', 'floor-lamp', LAMP, None,
                     LAMPS if exists(LAMPS) else self.ok.get(self.still_by_card(LAMP, None) or ''), None,
                     'It stands on the floor where the floor lamp stands in image 1, at the same size; replace that lamp.', 'about 52%', 'left',
                     'It is switched on: warm light inside the pleated shade. The wall round the shade is the plain wall of image 1, no lighter box. '
                     'The lamp is whole: under the shade the slim metal socket and neck sit on the top of the turned wooden stem, the stem runs '
                     'unbroken and smooth-edged from the neck to the base, and the round base disc ends in a smooth curved edge all round, no straight cut. '
                     'The lower rim of the shade is one clean pleated edge with nothing sticking out of it.',
                     QF + ' items[4] (floor lamp): the box round the shade and the base band; ' + QF2 + ' B3 FAIL after the $0 second try ' + R2 +
                     ': the neck a white lump with a chipped stem top where the socket was (~385-415 x 760-790), a pale tab on the shade\'s lower-left '
                     'rim (~362-373 x 757-761), ragged lower stem edges with dark specks, a straight dark cut on the base disc\'s right (~525-545 x 1365-1400)',
                     crop_for([300, 600, 550, 1410]))
        j_.update(estimate_usd=0.13)
        j_['gates'] = j_['gates'] + ['x2 at the neck: the metal socket and neck intact on the stem top, no white lump, no chipped step (~385-415 x 760-790)',
                                     'the shade\'s lower rim clean, no pale tab (~362-373 x 757-761)',
                                     'the stem edges smooth from neck to base, no dark specks or off-colour px; the base disc round with no straight cut (~525-545 x 1365-1400)',
                                     'the refitted shadow (rmse 4.09, QA round2 pass) refitted again to the new cut only if the silhouette moved']
        BP_ = 'bench-pad-aliexpress-linen-look-flat-cushion-130x35x3'
        bp_ids = {}
        for cfg, fr_, box in (('dining.modern-country.json', 'D1', [1100, 1000, 1760, 1200]), ('dining-d2.modern-country.json', 'D2', [0, 1080, 640, 1300])):
            bc = crop_for(box)
            bpp = ('Edit image 1 only on the flat bench pad lying on the bench. Make the pad a warm off-white linen-look fabric (#EEE9DF), as in the '
                   'light of this room: the same shape, size, folds, seams and weave, the woven texture runs right across the sunlit end (not a flat '
                   'cream wash) and it is not blown out, no green or grey cast, no darker patches, bands or boxes on the pad. Everything else (the bench, the table legs, the cabinets, the floor, the rug) stays exactly as it is, pixel for '
                   'pixel. Photorealistic, the same light and grain as image 1.')
            fix(f'RL-fix-modern-country-kitchen-{fr_}-d-bench-pad', 'modern-country', 'kitchen', fr_, 'bench-pad', 'fix-default', BP_, {'color': '1-off-white'}, [], bpp,
                QF + f' items[1] (bench pad {fr_}); ' + QF2 + ' B1 FAIL after the $0 second try ' + R2 + ': the sunlit end a flat cream wash with no weave, '
                'and the plate-copy px stand off the brightened pad as boxes (' + ('D1: a ragged darker band on the back edge at the far end ~1480-1700 x 1040-1060'
                if fr_ == 'D1' else 'D2: a grey-green rectangle on the pad top at the cabinet ~450-510 x 1120-1135') + '). No studio still of this SKU exists: a '
                'colour edit of our own frame, image 1 only, no supplier photo' + ('; the D1 options 3-light-grey and 2-beige are rebuilt from it in code ($0, the jobs below)' if fr_ == 'D1' else ''),
                G_R1 + ['Lab of the pad vs #EEE9DF under the frame light (the D1 curtains white balance)', 'no clipping (RGB >= 254) beyond the published count',
                        'the weave kept across the sunlit end: own-pixel flat px (7x7 std < 1.5 inside alpha >= 250) not above the published file (QA round2 method)',
                        'no plate-copy boxes or bands: the whole pad is from the one edit, none of the old pad px kept (x2)'],
                inputs=[dict(role='image1 crop of the published default composite of ' + cfg + ' (tourstack compose)', path='site/tools/tour/' + cfg, crop_px=bc, canvas=list(CANVAS))])
            out[-1].update(crop_px=bc, qa=QF, estimate_usd=0.13, replaces_row=f'{cfg} rows[bench-pad] (after QA)')
            bp_ids[fr_] = out[-1]['id']
        # the D1 wheel options of the bench pad, rebuilt in code from the new D1 default ($0): same alpha, the card colour by Lab shift
        for n_, opt_, hx_ in ((2, '2-beige', 'beige'), (3, '3-light-grey', 'light grey')):
            out.append(dict(id=f'RL-code-modern-country-kitchen-D1-o{n_}-bench-pad', tier='a', kind='fix-code', provider='code', model='code ($0)',
                            style='modern-country', room='kitchen', frame='D1', slot='bench-pad', option_n=n_, card=(cards().get(BP_) or {}).get('_path'),
                            card_id=BP_, option={'color': opt_}, template=None, prompt=None,
                            inputs=[dict(role='the new D1 default layer (after QA)', produced_by=bp_ids['D1'])],
                            output=f'$HD_SCRATCH/reg1fix/options/bench-pad-{opt_}.png', output_size='canvas 2720x1530 layer (RGBA, straight alpha)',
                            depends_on=[bp_ids['D1']],
                            gates=[f'Lab of the pad vs the card {hx_} hex under the D1 light (QA round2: grey 54 / 1 / 7, beige 59 / 1 / 16)',
                                   'the weave of the new default kept across the sunlit end (flat px not above the default)',
                                   'no blotches: no dark grey-green patches on the pad top or front (beige round2: ~1120-1180 x 1095-1145, ~1030 x 1185, ~800-830 x 1245-1260)',
                                   'alpha identical to the new default; RND2 0 in the D1 combinations', 'eye x1-x2'],
                            what='recolour of the new D1 default in code (the method of the published options), not a call',
                            why=QF2 + f' B1 FAIL (option {opt_} with the default)', qa=QF, why_provider='code only',
                            replaces_row=f'dining.modern-country.json wheels[bench-pad] {opt_} (after QA)', _order=(0, 0, 0, 0, len(out))))
        ff_crop = crop_for([2140, 880, 2520, 1180])
        ffp = ('Edit image 1 only where the wall panelling shows round the armchair back. The wall is sage-green V-groove boards: even vertical '
               'boards of one sage hue with thin grooves, the light falling evenly down them. Remove the lighter and darker rectangles on the boards '
               'left and right of the armchair back (on the right too: the stepped blurred teal blocks with straight horizontal edges), the straight '
               'pale line just above the back, the small pale vertical tab at the top of the arm, and the dark notch between the back and the throw '
               'on the right; continue the boards there on both sides. The armchair, its throw, the cushions and the curtain stay exactly as they are, pixel for '
               'pixel; nothing is added. Photorealistic, the same light and grain as image 1.')
        fix('RL-fix-modern-country-living-M0-MC-d-fixed-furniture', 'modern-country', 'living-room', 'M0-MC', 'fixed-furniture', 'fix-default', None, None, [], ffp,
            QF + ' items[5] (armchair panelling); ' + QF2 + ' B4 FAIL after the $0 second try ' + R2 + ': the left of the back passes, the right '
            'still shows stepped blurred teal blocks (~2410-2480 x 970-1100), and a small vertical tab at the arm top where the old back strip was '
            '(~2228-2234 x 998-1010: fixed-furniture alpha 153-201 in a column of 255). Keep the published set-A-r1f (the B4 set-A copy is not published)',
            G_R1 + ['only the panelling px change (the armchair, throw and curtain within dE76 2)',
                    'both sides of the back: even boards left (x 2190-) and right (~2410-2480 x 970-1100), no blocks or straight edges at x1-x2',
                    'the arm-top tab gone (~2228-2234 x 998-1010): fixed-furniture alpha there a solid 255 or 0 column, no 153-201 holes; set-A-r1f shows no semi-alpha column at x 2233-2234 over it'],
            inputs=[dict(role='image1 crop of the published default composite of ' + MCC + ' (tourstack compose)', path='site/tools/tour/' + MCC, crop_px=ff_crop, canvas=list(CANVAS))])
        out[-1].update(crop_px=ff_crop, qa=QF, estimate_usd=0.13, replaces_row=f'{MCC} rows[fixed-furniture] wall px only (after QA)')
        # MOCK45 round 2 follow-ups (status/qa/mock45-r2-qa.json next + retakes): three $0 code jobs and one conditional retake
        Q45 = 'status/qa/mock45-r2-qa.json'
        D1W = 'assets/renders/dining/warm-modern/stage1-2026-11-20'
        DN = 'assets/renders/dining/nordic/dn-2026-12-09/layers'
        RUN = 'table-runner-aliexpress-french-linen-stonewash-40x140'

        def code45(jid, style, room, frame, slot, card_id, option, inputs, output, what, why, gates, qa, depends=()):
            out.append(dict(id=jid, tier='a', kind='fix-code', provider='code', model='code ($0)', style=style, room=room, frame=frame, slot=slot, option_n=1,
                            card=(cards().get(card_id) or {}).get('_path'), card_id=card_id, option=option, template=None, prompt=None, inputs=inputs,
                            output=output, output_size='canvas layers', depends_on=list(depends), gates=gates, what=what, why=why, qa=qa,
                            why_provider='code only (EFF1.3: a code fix before any paid retake)', _order=(0, 0, 0, 0, len(out))))
        code45('RL-code-warm-modern-dining-D1-curtains-clip', 'warm-modern', 'kitchen', 'D1', 'curtains', 'curtains-aliexpress-linen-blend-s-fold-180502', None,
               [dict(role='the published layer (keep; the MOCK45b fill failed)', path=f'{D1W}/layers/D1/curtains/curtains-aliexpress-linen-blend-s-fold-180502.png'),
                dict(role='the failed fill, for its hem islands', path='$HD_SCRATCH/mock45b/' + f'{D1W}/layers/D1/curtains/curtains-aliexpress-linen-blend-s-fold-180502.png'),
                dict(role='the plate (table back-edge and seat contours)', path=f'{D1W}/plate-D1-fb16.png')],
               f'a new -m45c file beside {D1W}/layers/D1/curtains/curtains-aliexpress-linen-blend-s-fold-180502.png (scratch first, publish after QA)',
               'the MOCK45b fill, clipped to above the table back-edge contour and the chair seat top contour as they are in the plate '
               '(fit the edge line, or a furniture mask from the plate gradient, not from L); alpha only raised. If the hem under the table '
               'cannot close without touching the chair, drop those islands instead (alpha only lowered, the round 1 rank 1 fix)',
               f'{Q45} fixes[wm-D1-curtains]: FAIL (the fill bites the table lip at x 505-540, y 890-907, and fringes the seat rim at x 335-460, y 1030-1045)',
               ['no px changed on the table lip or the seat rim (plate contour mask)', 'alpha only raised (or only lowered for the fallback), no opaque RGB changed',
                'RND2 0 (dining.warm-modern)', 'QA eye x1-x2 once (EFF1.3)'], f'{Q45} fixes[wm-D1-curtains].fix')
        code45('RL-code-warm-modern-dining-D1-runner-footprints', 'warm-modern', 'kitchen', 'D1', 'table-runner', f'{RUN}', {'color': 'caramel'},
               [dict(role='the published runner (MOCK45b)', path=f'{D1W}/layers/D1/table-runner/{RUN}-caramel-fb77-m45b.png')],
               f'a new -m45c file beside {D1W}/layers/D1/table-runner/{RUN}-caramel-fb77-m45b.png',
               "tone the pale 'glassy' footprint px under the two holders (lighter than the local runner, x 660-720 and 750-840, y 900-925) to the "
               "runner's local colour and weave, and let the holders' contact shadow continue over them (darker only)",
               f'{Q45} fixes[wm-D1-table-runner].follow_up: medium, main tour style, visible at x2', ['footprints within the local runner tone at x2',
               'no px outside the footprints changed', 'RND2 0 (dining.warm-modern)', 'QA eye x1-x2 once'], f'{Q45} fixes[wm-D1-table-runner]')
        code45('RL-code-nordic-dining-D1N-runner-linen-fb94', 'nordic', 'kitchen', 'D1N', 'table-runner', f'{RUN}', {'color': 'linen'},
               [dict(role='the linen option (never had the FB94 pass)', path=f'{DN}/table-runner/{RUN}--linen-fix2.png'),
                dict(role='the default row after FB94 (the moved runner px under the holders)', path=f'{DN}/table-runner/{RUN}-fix3-fb94.png'),
                dict(role='the grey and white options after FB94 (the same pass)', path=f'{DN}/table-runner/{RUN}--light-grey-fix2-fb94.png')],
               f'{DN}/table-runner/{RUN}--linen-fix2-fb94.png, then the options.linen ref in layers/manifest-fb94.json (render-agent) and the pin (frontend-dev)',
               'run the FB94 item-19 pass on the linen option: the runner px the candle-holders layer carried move into the runner, recoloured by the '
               'linear Lab fit from the default (as was done for light-grey and white). Do NOT point the option at the fix3-fb94 file: measured $0 '
               '(2026-12-23), the default row is L* 87.9 b* 7.1 and the linen option L* 69.2 b* 11.8 over the same px, dE76 19.7, and the default row '
               'is lighter than the white option (L* 79.0). The swap would change the option colour, not only its edge',
               f'{Q45} dining_rescan_eye rank 13: medium, the wheel lands on linen (default_option) and loads this file',
               ['dE00 of the moved px vs the linen option within 2', 'the dark halo and light patches round both holder bases gone at x2',
                'RND2 0 (dining.nordic)', 'QA eye x1-x2 once'], f'{Q45} dining_rescan_eye[2]')
        out[-1]['note'] = ('for the designer and QA, not part of this job: the default row (fix3-fb94, L* 87.9) is lighter than the linen option the '
                           'wheel loads as its default_option (L* 69.2), so landing on linen changes the runner tone; the card linen is #D9CDB8 (L* about 82.5)')
        fix('RL-retake-warm-modern-dining-D1-runner-footprints', 'warm-modern', 'kitchen', 'D1', 'table-runner', 'fix-default', f'{RUN}', {'color': 'caramel'},
            [f'{D1W}/layers/D1/table-runner/{RUN}-caramel-fb77-m45b.png'],
            dflt_prompt(f'{RUN}', {'color': 'caramel'}, 'table-runner', 'It lies along the table where the runner lies in image 1; keep the candle holders standing on it.',
                        'about 9%', 'left', 'Under each candle holder the runner continues in its own colour and weave, with a soft contact shadow; no pale patch.'),
            f'{Q45} retakes[0]: only if the $0 code pass RL-code-warm-modern-dining-D1-runner-footprints reads flat (designer decision)',
            G_OPT, conditional='only if the $0 code pass reads flat (master-designer decision)',
            inputs=[dict(role='image1 crop of the published default composite (dining.warm-modern D1)', path=f'{D1W}/D1-defaults-fb16-frame.png'),
                    dict(role='image2 our studio still', path=f'assets/renders/wheel-studio/warm-modern/dining/table-runner/{RUN}.png')])
        out[-1].update(tier='a-conditional', depends_on=['RL-code-warm-modern-dining-D1-runner-footprints'], output_size='2K 16:9')
        for o in out:
            for i in o['inputs']:
                if not i.get('path'):
                    i['path'] = None
        return out

    def build(self):
        fx = self.fixes()
        fr = sorted({(j['style'], j['room'], j['frame']) for j in self.reg['jobs'] if j['stage'] in ('wheel', 'sample', 'hero')},
                    key=lambda k: (STYLE_ORDER.index(k[0]) if k[0] in STYLE_ORDER else 9, TIER_ROOMS.index(k[1]) if k[1] in TIER_ROOMS else 9, FRAME_ORDER.get(k[2], 5)))
        for s, r, f in fr:
            if s in STYLE_ORDER:
                self.frame(s, r, f)
        # order: (a) fixes first, then (a) the nordic/modern-country tour frames, then (b), then (c); in each room defaults, o2, o3
        tiers = {'a': 0, 'b': 1, 'c': 2, 'a-conditional': 3}
        rest = sorted(self.jobs, key=lambda j: (tiers[j['tier']],) + tuple(j['_order']))
        cover = {(x['style'], x['frame'], x['slot'], x['card_id']) for x in fx}
        fxid = {(x['style'], x['frame'], x['slot'], x['card_id']): x['id'] for x in fx}
        remap = {j['id']: fxid[(j['style'], j['frame'], j['slot'], j['card_id'])] for j in rest if (j['style'], j['frame'], j['slot'], j['card_id']) in cover}
        rest = [j for j in rest if j['id'] not in remap]
        for j in rest:
            j['depends_on'] = [remap.get(d, d) for d in j.get('depends_on') or []]
            for i in j.get('inputs') or []:
                if i.get('produced_by') in remap:
                    i['produced_by'] = remap[i['produced_by']]
        self.replaced_by_fix = remap
        main_fx = [x for x in fx if x['tier'] == 'a']
        cond = [x for x in fx if x['tier'] == 'a-conditional']
        allj = main_fx + rest + cond
        # within a room the stills sit right before the first job that needs them (their _order already does)
        return allj


# ------------------------------------------------------------------ costs, packages, totals
def price(j, M):
    if j['provider'] == 'code':
        return 0.0, 1.0
    if j['provider'] == 'seedream':
        return M['seedream_still_2k']['usd'] if j['kind'] in ('still',) else M['seedream_2k']['usd'], M['retake']['still']['factor'] if j['kind'] == 'still' else M['retake']['seedream_plate']['factor']
    if j['kind'] in ('still', 'fix-still'):
        return M['gemini_still_1k']['usd'], M['retake']['still']['factor']
    n = 1 + sum(1 for i in j.get('inputs') or [] if 'still' in i.get('role', ''))
    return round(0.101 + (1120 * n + 900) * 0.5 / 1e6, 4), M['retake']['edit']['factor']


def summarise(jobs, M):
    for j in jobs:
        c, fct = price(j, M)
        j['cost_per_call_usd'] = c
        j['retake_factor'] = fct
        j['cost_with_retakes_usd'] = round(c * fct, 4)
    tot = defaultdict(lambda: defaultdict(float))
    for j in jobs:
        if j['tier'] == 'a-conditional':
            continue
        lvl = 'defaults' if j['option_n'] == 1 else f'option{j["option_n"]}'
        for key in (('style', j['style']), ('room', f'{j["style"]}/{j["room"]}'), ('tier', j['tier']), ('provider', j['provider'])):
            tot[key][lvl] += j['cost_with_retakes_usd']
            tot[key]['calls_' + lvl] += 0 if j['provider'] == 'code' else 1
    out = {}
    for (kind, name), v in tot.items():
        d = {k: round(x, 2) if not k.startswith('calls') else int(x) for k, x in v.items()}
        d['at_2_options_usd'] = round(v['defaults'] + v['option2'], 2)
        d['at_3_options_usd'] = round(v['defaults'] + v['option2'] + v['option3'], 2)
        out.setdefault(kind, {})[name] = d
    return out


PACKAGES = [10, 25, 50, 100]


def packages(jobs, fixed=None):
    """cumulative in the run order: a package is the credit from zero; the jobs that fit, per provider.
    A job whose dependency did not fit does not fit either. fixed = {package usd: set of job ids} (the room-first membership,
    rooms.room_first.at_2.package_<P>.job_ids_in_run_order) instead of the tier-order fill."""
    res = []
    for P_ in PACKAGES:
        spent, inn, by = 0.0, set(), defaultdict(lambda: dict(usd=0.0, calls=0, kinds=Counter(), rooms=Counter()))
        for j in jobs:
            if j['tier'] == 'a-conditional' or str(j.get('status') or '').startswith('done'):
                continue  # a done job ($0 publish already made) is in no package
            if fixed is not None:
                if j['id'] not in fixed[P_]:
                    continue
            elif any(d not in inn for d in j.get('depends_on') or [] if d):
                continue
            elif spent + j['cost_with_retakes_usd'] > P_ + 1e-9:
                continue
            spent += j['cost_with_retakes_usd']
            inn.add(j['id'])
            b = by[j['provider']]
            b['usd'] += j['cost_with_retakes_usd']
            b['calls'] += 0 if j['provider'] == 'code' else 1
            b['kinds'][j['kind'] + ('' if j['option_n'] == 1 else f' o{j["option_n"]}')] += 1
            b['rooms'][f'{j["style"]}/{j["room"]}'] += 1
        res.append(dict(usd=P_, spent_with_retakes=round(spent, 2), jobs=len(inn), ids=sorted(inn),
                        per_provider={k: dict(usd=round(v['usd'], 2), calls=v['calls'], kinds=dict(v['kinds']), rooms=dict(v['rooms'])) for k, v in by.items()}))
    return res


def room_plans(B, jobs):
    """FB145: which rooms (style x room, all their frames) can be rendered whole now, what each costs at 2 and at 3 options, and a
    room-first plan: greedy, the room with the least new spend first (its jobs and everything they depend on, less what is bought),
    so a package finishes the most whole rooms per dollar. A room is ready when no frame of it lacks a plate or a clay and no default
    of it waits on a product, a hold or a gap; omitted, waived and 'israel' slots do not count (FB145); FB43 rugs have no job here."""
    byid = {j['id']: j for j in jobs}
    live = [j for j in jobs if j['tier'] != 'a-conditional' and not str(j.get('status') or '').startswith('done')]
    rooms = list(dict.fromkeys((f['style'], f['room']) for f in B.frames))

    def deps(j):
        return [d for d in (j.get('depends_on') or []) if d] + [i['produced_by'] for i in j.get('inputs') or [] if i.get('produced_by')]

    def closure(ids):
        out, st = set(), list(ids)
        while st:
            x = st.pop()
            if x in out or x not in byid:
                continue
            out.add(x)
            st += deps(byid[x])
        return out

    def cost(ids):
        c = defaultdict(float)
        for i in ids:
            c[byid[i]['provider']] += byid[i]['cost_with_retakes_usd']
        return {k: round(v, 2) for k, v in c.items() if v}, round(sum(c.values()), 2)

    own = {lv: {r: {j['id'] for j in live if (j['style'], j['room']) == r and j['option_n'] <= lv} for r in rooms} for lv in (2, 3)}
    frames = defaultdict(list)
    for f in B.frames:
        frames[(f['style'], f['room'])].append(f['frame'])
    ready, blocked, nothing = [], [], []
    for r in rooms:
        why = B.rblk.get(r) or []
        ph = sorted({x['slot'] for x in B.fb145['placeholder'] if (x['style'], x['room']) == r})
        row = dict(style=r[0], room=r[1], frames=frames[r], placeholders_fb145=ph)
        if why:
            row['why'] = [dict(frame=a, slot=b, what=c) for a, b, c in why]
            row['jobs_listed'] = len(own[3][r])
            blocked.append(row)
            continue
        if not own[3][r]:
            row['note'] = 'nothing left to render here (every default and option is published or out of the list)'
            nothing.append(row)
            continue
        for lv in (2, 3):
            cl = closure(own[lv][r])
            by, tot = cost(cl)
            row[f'at_{lv}'] = dict(usd=tot, per_provider=by, jobs=len(own[lv][r]), with_deps=len(cl),
                                   kinds=dict(Counter(byid[i]['kind'] + ('' if byid[i]['option_n'] == 1 else f' o{byid[i]["option_n"]}') for i in own[lv][r])))
        row['jobs_in_order'] = [j['id'] for j in jobs if j['id'] in own[3][r]]
        ready.append(row)

    run_rank = {}  # job id -> the room-first step (at 2 options) that buys it: a shared still runs with the first room that needs it

    def plan(lv, cap=None):
        bought, order, left = set(), [], [x for x in ready]
        spent = defaultdict(float)
        while left:
            best = None
            for x in left:
                new = closure(own[lv][(x['style'], x['room'])]) - bought
                by, tot = cost(new)
                k = (tot, -len(own[lv][(x['style'], x['room'])]))
                if best is None or k < best[0]:
                    best = (k, x, new, by, tot)
            _, x, new, by, tot = best
            if cap is not None and sum(spent.values()) + tot > cap + 1e-9:
                left.remove(x)
                continue
            bought |= new
            if lv == 2 and cap is None:
                for i in new:
                    run_rank.setdefault(i, len(order) + 1)
            for k, v in by.items():
                spent[k] += v
            order.append(dict(style=x['style'], room=x['room'], new_usd=tot, new_per_provider=by, cumulative_usd=round(sum(spent.values()), 2)))
            left.remove(x)
        return dict(rooms=len(order), usd=round(sum(spent.values()), 2), per_provider={k: round(v, 2) for k, v in spent.items()}, order=order,
                    **({'job_ids_in_run_order': [j['id'] for j in jobs if j['id'] in bought]} if cap is not None else {}))

    plans = {f'at_{lv}': dict(all=plan(lv), **{f'package_{P_}': plan(lv, P_) for P_ in PACKAGES}) for lv in (2, 3)}
    # what the run-order packages (the list's own order) finish whole
    whole = {}
    for p in PACKAGES:
        inn = {j['id'] for j in jobs if j.get('package_usd') is not None and j['package_usd'] <= p}
        whole[p] = {f'at_{lv}': [f'{x["style"]}/{x["room"]}' for x in ready if own[lv][(x['style'], x['room'])] <= inn] for lv in (2, 3)}
    top = plans['at_2']['all']['order'][:10]
    return dict(rule='FB145 (2026-12-25): ready = every frame has its approved plate and clay, and every default is a job, a published layer or an FB145 '
                     'placeholder; omitted, waived and israel slots do not block; FB43 rugs are not drawn by this list (blockers.placeholders_fb43)',
                ready=ready, blocked=blocked, nothing_left=nothing, room_first=plans, run_order_packages_finish=whole,
                top10_at_2_options=[dict(rank=i + 1, **x) for i, x in enumerate(top)], _run_rank=run_rank)


ROUND_B_OPEN = {  # round-B rows ruled yes WITH an open condition: not decided here (2026-12-25), they wait in awaiting_decision
    # 2026-12-26: all five were ruled in data/leads/fb147-2026-12-25/rulings.json blocked_slots (FB149) and left this list
}


COORDINATOR_RULINGS = dict(  # the contradictions of the FB145 rebuild, ruled by the coordinator (2026-12-25); nothing here changes a binding document
    date='2026-12-25',
    house_plan='docs/house-plan.json stays unchanged (its fill rule against the FB145 placeholders: FB145 prevails, the plan text is not edited)',
    mediterranean_entry_planter='stays not drawn: no mediterranean entry frame shows it (no H0; not visible in D0, HDx, HT, HC)',
    japandi_entry_scroll='stays held (SRC_HELD B): the data/slots envelope and frame do not match the J3 scroll',
    boho_master_floor_lamps='one job per frame where the clay shows the lamp (MB0 and MB1), as built',
    towel_ladder='the 130-135 envelope (nordic, modern-country) is accepted')


def awaiting_decision(B, rooms):
    """2026-12-25 (coordinator): what still blocks a room after the round-B outright approvals went into data/selections; nothing here is
    decided by the render-agent. One row per (room, slot): the frames, the kind of block and the ruling it waits on."""
    rows = {}
    for x in rooms['blocked']:
        for w in x['why']:
            k = (x['style'], x['room'], w['slot'])
            r = rows.setdefault(k, dict(style=x['style'], room=x['room'], slot=w['slot'], frames=[], blocks=f"{x['style']}/{x['room']}", what=w['what']))
            r['frames'].append(w['frame'])
    out = []
    for k, r in rows.items():
        w = r['what']
        if k in ROUND_B_OPEN:
            r['kind'], r['waits_on'] = 'round B conditional', FB145_RULINGS + ' ' + ROUND_B_OPEN[k]
        elif w.startswith('held'):
            r['kind'], r['waits_on'] = 'held', w
        elif 'gap in data/slots by_style' in w:
            r['kind'], r['waits_on'] = 'by_style gap', w
            pk_ = ((P_SEL(k[0], k[1])[0].get(k[2]) or {}).get('picks') or [{}])[0]
            if str(pk_.get('ruling') or '').startswith(FB145_RULINGS):
                r['waits_on'] += ('; the round-B card ' + pk_['card_id'] + ' (SKU ' + str(pk_.get('sku')) + ') is the default in data/selections since '
                                  '2026-12-25, but data/slots by_style still names a gap: a binding-document change, not made here')
        else:
            held = next((h for h in SRC_HELD if h[1] == k[0] and k[1] in h[2] and h[3] == k[2]), None)
            if held:
                r['kind'], r['waits_on'] = 'SRC_HELD', f'{rpath(held[0])}: {held[6]}'
            else:
                r['kind'], r['waits_on'] = 'no product', 'no approved sold product and no round-B ruling that fills the default'
        out.append(r)
    out.sort(key=lambda r: (r['style'], r['room'], r['slot']))
    return dict(rule='2026-12-25: only the round-B outright approvals (' + FB145_RULINGS + ' A_defaults_14: A1, A2, A3, A5, A6 replaced_by, A7, A9) went '
                     'into data/selections; every row here is undecided (held, SRC_HELD, a certificate, a by_style gap or a conditional ruling)',
                rooms_blocked=len(rooms['blocked']), items=out)


def export(argv):
    """write a wheel_fb130 cfg for one frame from the run list (scratch only): the steps in run order, the prompts as filled.
    usage: run_list.py export <style>/<room>/<frame> <out_dir> [--file status/run-list-2026-12-23.json] [--package 100]"""
    ap = argparse.ArgumentParser()
    ap.add_argument('frame')
    ap.add_argument('out_dir')
    ap.add_argument('--file', default=R('status', f'run-list-{DATE}.json'))
    ap.add_argument('--package', type=float, default=100)
    a = ap.parse_args(argv)
    st, rm, fr = a.frame.split('/')
    doc = load(a.file)
    steps = {}
    plate = None
    for j in doc['jobs']:
        if (j.get('style'), j.get('room'), j.get('frame')) != (st, rm, fr) or not j.get('wheel_step') or j.get('package_usd') is None or j['package_usd'] > a.package:
            continue
        plate = plate or j.get('plate')
        sid = j['id'].split(f'{fr}-', 1)[1]
        steps[sid] = dict(j['wheel_step'], prompt=j['prompt'], run_list_id=j['id'])
    cfg = dict(frame=fr, room=rm, style=st, canvas=list(CANVAS), frame_box=[0, 0] + list(CANVAS), cap_usd=0.0, ledger_prefix=f'FB132-{st[:2].upper()}-{fr}-',
               plate=plate, plate_note='approval3/3b source, upscaled LANCZOS to the 2720 canvas as in FB128', overlap_groups=[],
               note='exported from the run list (FB132). cap_usd is 0 on purpose: set it to the granted credit before any edit. The cut parameters (zone, post fixes) are tuned per step after each edit, as in FB128/FB130.',
               steps=steps)
    os.makedirs(a.out_dir, exist_ok=True)
    out = os.path.join(a.out_dir, 'cfg.json')
    json.dump(cfg, open(out, 'w'), indent=1, ensure_ascii=False)
    print(out, len(steps), 'steps')
    return 0


def sourcing_priority():
    """REG1 (2026-12-23): the sourcing priority from the image registry (`registry.py gaps --what product`, the same walk over
    data/registry/styles/*.json): a slot counts once in each frame that shows it, not in every frame of its room. The registry
    must be built first (registry.py build). The leads of data/leads/src-last-*.json are not read: they wait on the designer."""
    import registry as G  # scripts/assets (on the path with tourfiles)
    S = G.styles_on_disk()
    slot = defaultdict(lambda: dict(default_frames=set(), option_instances=0, options=set(), name_he=None))
    for style, room, fid, f, sl, s, x in G.walk_options(S):
        if not x.get('miss') or 'product' not in x['miss'] or s['state'] in ('exempt', 'hidden', 'off'):
            continue
        r = slot[(style, room, sl)]
        r['name_he'] = r['name_he'] or s.get('name_he')
        r['options'].add(x['n'])
        if x['n'] == 1:
            r['default_frames'].add(fid)
        else:
            r['option_instances'] += 1
    rows = []
    for (style, room, sl), r in slot.items():
        d = len(r['default_frames'])
        # every missing option in each frame that shows it is one edit call; one new still per missing option (the card's)
        unlock = d + r['option_instances'] + len(r['options'])
        rows.append(dict(style=style, room=room, slot=sl, name_he=r['name_he'], default_missing=bool(d), frames_default=sorted(r['default_frames']),
                         default_instances=d, option_instances=r['option_instances'], options_missing=sorted(r['options']), jobs_unlocked=unlock))
    unseen = []
    for style, o in S.items():
        for room, rr in o['rooms'].items():
            for sl in rr.get('no_product_no_frame') or []:
                unseen.append(dict(style=style, room=room, slot=sl))
    rows.sort(key=lambda x: (not x['default_missing'], -x['jobs_unlocked'], x['style'], x['room'], x['slot']))
    dflt = [x for x in rows if x['default_missing']]
    top = [dict(style=x['style'], room=x['room'], slot=x['slot'], default_missing=x['default_missing'], frames=x['frames_default'], jobs_unlocked=x['jobs_unlocked'],
                note='defaults first; then by the edit calls in the frames that show the slot (each missing option once per frame) plus one new still per missing option')
           for x in rows[:30]]
    return dict(
        source='python3 scripts/assets/registry.py gaps --what product (data/registry/styles/*.json; build first). Not read: data/leads/src-last-2026-12-23.json (waits on the designer)',
        counts=dict(default_slots_in_frames=len(dflt), default_instances=sum(x['default_instances'] for x in dflt), default_slots_no_frame=len(unseen),
                    default_slots=len(dflt) + len(unseen), option_instances=sum(x['option_instances'] for x in rows), slots=len(rows)),
        per_style=dict(Counter(x['style'] for x in dflt) + Counter(x['style'] for x in unseen)),
        per_room=dict(Counter(f"{x['style']}/{x['room']}" for x in dflt) + Counter(f"{x['style']}/{x['room']}" for x in unseen)),
        default_slots_no_frame=unseen, top30=top, full_list='registry.py gaps --what product (not copied here: one source)')


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == 'export':
        return export(argv[1:])
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=R('status', f'run-list-{DATE}.json'))
    ap.add_argument('--order', choices=['room-first', 'tiers'], default='room-first',
                    help="which order the packages (jobs[].package_usd, packages) follow: room-first at 2 options (default, 2026-12-25) "
                         "or the old tier order; both are written (package_usd_room_first, package_usd_tiers, packages_room_first, packages_tiers)")
    a = ap.parse_args(argv)
    M = measured()
    B = Builder()
    jobs = B.build()
    totals = summarise(jobs, M)
    pk_t = packages(jobs)
    for j in jobs:
        j['package_usd'] = j['package_usd_tiers'] = next((p['usd'] for p in pk_t if j['id'] in set(p['ids'])), None)
    rooms = room_plans(B, jobs)
    rf = rooms['room_first']['at_2']
    fixed = {P_: set(rf[f'package_{P_}']['job_ids_in_run_order']) for P_ in PACKAGES}
    rank = rooms.pop('_run_rank')
    pk_r = packages(jobs, fixed)
    for j in jobs:
        j['package_usd_room_first'] = next((p['usd'] for p in pk_r if j['id'] in set(p['ids'])), None)
        j['room_first_rank'] = rank.get(j['id'])  # the step of rooms.room_first.at_2.all.order that buys it (None: no ready room needs it)
        j['package_usd'] = j['package_usd_room_first'] if a.order == 'room-first' else j['package_usd_tiers']
    for p in pk_t + pk_r:
        p.pop('ids')
    pk = pk_r if a.order == 'room-first' else pk_t
    awaiting = awaiting_decision(B, rooms)
    # blockers
    prod_slots = Counter()
    for (st, rm, sl, what), n in B.blk['product'].items():
        prod_slots[(st, rm, sl)] += n
    unlock = Counter()
    for (st, rm, sl), n in B.blk['product_jobs'].items():
        unlock[(st, rm, sl)] += n
    for (st, rm, sl, what) in B.blk['product']:  # the new card's studio stills, once per slot (a still per wheel option)
        pass
    stills_per = Counter()
    for (st, rm, sl, what), n in B.blk['product'].items():
        stills_per[(st, rm, sl)] += 3 if what.startswith('default') else 1
    for k in list(unlock):
        unlock[k] += min(3, stills_per[k])
    sp = sourcing_priority()
    blockers = dict(
        missing_product=dict(
            how='a default slot with no pick (clay no_product: the default call, two option calls and their stills wait), or an option 2/3 with no candidate card (registry blocked: product)',
            per_room_slot=[dict(style=k[0], room=k[1], slot=k[2], what=k[3], frames=v) for k, v in sorted(B.blk['product'].items())],
            per_room_slot_note='the run list\'s own count: a slot is counted in every frame of its room, also where no frame shows it (269 frame instances on 2026-12-23). '
                               'It is the input of registry.py build (miss_default), not the sourcing priority: that is `sourcing_priority` (REG1)',
            per_room=dict(Counter(f'{k[0]}/{k[1]}' for k in B.blk['product'])),
            top30_unlock=sp['top30']),
        sourcing_priority=sp,
        missing_brief=B.blk['brief'],
        missing_empty_plate=B.blk['plate'],
        missing_still_source=[dict(style=k[0], slot=k[1], card=k[2]) if isinstance(k, tuple) else dict(still=k) for k in B.blk['still_card']],
        no_card_dimensions=[dict(style=k[0], room=k[1], slot=k[2], card=k[3]) for k in B.blk['nodims']],
        prints_pr1=[dict(style=k[0], room=k[1], slot=k[2]) for k in B.blk['prints']],
        placeholders_fb43=[dict(style=k[0], room=k[1], slot=k[2]) for k in B.blk['placeholder']],
        placeholders_fb145=dict(how=FB145 + ' (1): drawn as in the room from the designer\'s words (data/selections placeholder, rule FB145), not sold; one text-only edit per frame (kind placeholder)',
                                jobs=B.fb145['placeholder'],
                                slots=sorted({(x['style'], x['room'], x['slot']) for x in B.fb145['placeholder']})),
        omitted_fb145=dict(how=FB145 + ' (2): the 27 omit slots of ' + FB145_RULINGS + ' round B leave the frames (data/slots by_style frames [])',
                           frames=[dict(style=k[0], room=k[1], slot=k[2], frames=v) for k, v in sorted(B.fb145['omitted'].items())]),
        waived_fb145=dict(how=FB145 + ' (2): defined, no product, not drawn, until the owner decides (D_waived_27_confirmed + E door-mat)',
                          slots=[dict(style=k[0], room=k[1], slot=k[2], in_frames=B.fb145['waived'].get(k, 0)) for k in sorted(FB145_WAIVED)]),
        israel_open=dict(how=FB145_RULINGS + ' C_not_found_46.israel: waits for a sold product; does not block a render',
                         slots=[dict(style=k[0], room=k[1], slot=k[2], blocks=v, in_frames=B.fb145['israel'].get(k, 0)) for k, v in sorted(FB145_ISRAEL.items())]),
        held=B.blk['held'] + getattr(B, 'a2_held', []) + [
            dict(style=st, frame=fr_['frame'], slot=sl, card=card, role=role, ruling=rpath(n), why=('DYR-A2' if str(n).startswith('A2 ') else 'FB67' if str(n).startswith('FB67 ') else 'SRC-LAST') + (', ruled: ' if str(n).startswith('FB67 ') else ', ruled yes; open: ') + why)
            for (n, st, rooms, sl, card, role, why) in SRC_HELD for rm in rooms for fr_ in B.frames if fr_['style'] == st and fr_['room'] == rm],
        dropped=DROPPED,
        fb67_prints_out=B.fb67_out,
        needs_answer=dict(
            owner=[
                dict(q='modern-country master candle holders: confirm the card size once sourcing-agent measures the dish (d-candles HOLD)', blocks=['MC MB0/MB1 candle-holders default; the swan option is rendered but not published until then'], source='status/fb130-wheels.json'),
                dict(q='Seedream credit for the stills Gemini failed twice (the first 5 are a pilot); the amounts are in packages[].per_provider.seedream', blocks=['the twice-failed stills and the edits that use them'], source='this list, providers.studio_still'),
                dict(q='a targeted sourcing round for the top-30 slots of missing_product (the 2026-10-13 rule: no new sourcing round before the site is up)', blocks=['the default slots and options in missing_product'], source='docs/studio-rules.md 00 (2026-10-13)')],
            designer=[
                dict(q='modern-country bath window-sill-vase: the white milk jug (28 cm) is over the sill envelope h 18-26: re-check the sill (ruling 7 same_fix_elsewhere)', job=None),
],
            qa=[
                dict(q='after the paid run: the new Seedream jug still, studio-stills gates and the silhouette against the SKU photos (view only); the re-cut take 2 failed (' + JUG_QA + ')',
                     job=JUG_JOB, blocks=['MC MB0 nightstand-vase default', 'MC MB1 nightstand-vase default (FB135)', 'MC W0 desk-vase default', 'MC bath window-sill-vase (designer)'])]),
    )
    for j in jobs:
        j.pop('_order', None)
        ws_ = j.get('wheel_step')
        if ws_:
            ws_['refs'] = [B.rid2reg.get(r, r) for r in ws_['refs']]
    doc = dict(
        id=f'run-list-{DATE}', date=DATE, by='render-agent (FB132; rebuilt 2026-12-25 for FB145)', status='PREPARATION ONLY: not an approval to spend (FB132). No call was made to build it.',
        rule='FB132 (docs/studio-rules.md): the jobs in order, one list, the full prompt and the cost per job, Gemini and Seedream separately; on credit day only run.',
        generator='scripts/render/run_list.py (HD_SCRATCH=<scratch>/hd python3 scripts/render/run_list.py)',
        dry_run='python3 scripts/render/gemini_run.py runlist --package 25 (and seedream_run.py runlist --package 25): no network, checks inputs and placeholders',
        method='FB128/FB130 prepared-plate chain (scripts/render/fb130/wheel_fb130.py): defaults one product per call on a tight 16:9 crop of the approved plate (the composite of the defaults below it), options as crop edits of the full default composite, cut/shadow/RND2/halo in code ($0). Refs: our QA-passed studio stills only.',
        providers=dict(
            plate=dict(provider='seedream', model='dola-seedream-5-0-pro-260628 2816x1584', why='most approved plates are Seedream first takes (approval3: 27 of 62 name Seedream t0/r1-r3); Gemini plates needed the FB124/FB125 prepared-plate code', jobs='none left: all 62 plates are approved (missing_empty_plate lists any gap)'),
            default_edit=dict(provider='gemini', model='gemini-3.1-flash-image 2K i2i', why='the FB128/FB130 chain: 100 calls gave every one of the 106 layers now in the tour (nordic 9 frames, modern-country 2); Seedream has never run an edit for us and redraws the whole frame (plates), which breaks RND2'),
            wheel_option=dict(provider='gemini', model='gemini-3.1-flash-image 2K i2i', why='same as the defaults (the v-* steps); same-card colour options are code recolours ($0)'),
            studio_still=dict(provider='gemini (first take) / seedream (after two Gemini failures)', model='gemini-3.1-flash-image 1K t2i; dola-seedream-5-0-pro 2048x2048 t2i', why='331 stills passed QA on Gemini (2.1 calls each); the rule "a still that fails twice changes method" (wheel-pipeline 3) sends the twice-failed ones to Seedream, which has not run a still yet: its first 5 are the pilot'),
            code=dict(provider='code', why='cut, shadow, light, recolour, RND2, halo_scan: $0')),
        measured=M, refresh=dict(done_from_manifests=len(B.done), done=B.done,
                                 note='the registry statuses are stale; a slot/product already in a published manifest-wheels of its frame is done and not in the list'),
        frames=B.frames, totals=totals, order=a.order,
        order_note=('packages and jobs[].package_usd follow ' + ('the room-first order at 2 options (rooms.room_first.at_2; a job of a room not yet '
                    'ready has no package); runners: --order room-first (default) or --order tiers' if a.order == 'room-first' else 'the old tier order (--order tiers)')),
        packages=pk, packages_room_first=pk_r, packages_tiers=pk_t, rooms=rooms, awaiting_decision=awaiting,
        coordinator_rulings=COORDINATOR_RULINGS, blockers=blockers,
        counts=dict(jobs=len(jobs), by_provider=dict(Counter(j['provider'] for j in jobs)), by_kind=dict(Counter(j['kind'] for j in jobs)), by_tier=dict(Counter(j['tier'] for j in jobs))),
        jobs=jobs)
    with open(a.out, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(a.out, json.dumps(doc['counts']))
    for k in ('tier', 'style', 'provider'):
        print(k, json.dumps(totals.get(k), ensure_ascii=False))
    for p in pk:
        print('package', p['usd'], p['spent_with_retakes'], p['jobs'], {k: (v['usd'], v['calls']) for k, v in p['per_provider'].items()})
    return 0


if __name__ == '__main__':
    sys.exit(main())
