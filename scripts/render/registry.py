"""registry.py: numbers and prepares every image job of FB101 (the 32 missing rooms, plus the var2-queue rows of the
built frames, linked by their Q ids) and writes status/render-jobs.json and status/render-jobs.md.

usage: python3 scripts/render/registry.py [--out status/render-jobs.json] [--md status/render-jobs.md] [--check]

Job id: R-<style>-<room>-<frame>-<stage>-<slot>-<option>
  stage  clay | still | plate | hero | edit (group edit of defaults) | sample (sample-slot options) | split (stage 3, code)
         | wheel (wheel options 2..8, kids 12) | q (a var2-queue row of a built frame)
  frame  the house-plan camera id (MB0, MB1, K-boy, B1, D0, HT ...); 'studio' for stills
  slot   the selection slot id; 'all' for whole-frame jobs; 'grpN' for a group edit; 'q' for queue rows
  option 0 whole frame, 1 the default, 2.. wheel options; for queue rows the Q id
Ids are deterministic: the same data gives the same ids (slots in selection order, options in pick order, then
the card pool by score).

Rules (FB101, room-pipeline, room-wheel, studio-stills): no image API here; no supplier image is an input of any
job; prints (PR1) are code-only; a slot or option without a product card is 'blocked: product' with its slot id,
EXCEPT a rug slot (RUG_SLOTS) whose default has no card: FB43 makes it a 'coming soon' placeholder. It is drawn in
the hero from a text description (the selection's words, else the Bible's house rug of the style; the brief row is
kept in the record), its records carry status 'placeholder: FB43 ...' and tags ['placeholder: FB43'], and its empty
wheel options wait for partner rugs instead of being blocked (FB101-fix 2026-12-17).
"""
from __future__ import annotations

import argparse
import glob
import os
import json
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from prompts import fill as P  # noqa: E402

CFG = C.config()
SCR = '$HD_SCRATCH/fb101'
PRINT_SLOTS = ('framed-art', 'gallery-art', 'print', 'framed-prints', 'wall-art')

# FB43: rugs are 'coming soon' placeholders, rendered from text, no supplier SKU, no price, no buy button
RUG_SLOTS = ('rug', 'runner-rug', 'dining-rug', 'kitchen-runner')
PH_TAG = 'placeholder: FB43'
# the Bible's house rug of each style, in prompt words; used when the selection only points at a spec
STYLE_RUG = {
    'nordic': dict(rug='a flat-woven wool rug in warm white and oat with fine tone-on-tone lines in charcoal (under 10% of the area), low pile, no long fringe, light (L* 60 or more), at least 6 L* lighter or darker than the floor',
                   runner='a cotton rag-weave (trasmatta) runner in oat #E6DCCB with a thin charcoal #3A3A3A stripe, tone on tone'),
    'modern-country': dict(rug='a faded flat-woven wool rug in cream with a soft sage border, contrast up to 12 L*',
                           runner='a faded flat-woven wool runner in cream with a soft sage border'),
    'boho': dict(rug='a flat-woven wool kilim, sand ground with terracotta and rust, woven not printed',
                 runner='a flat-woven wool kilim runner in sand, terracotta and rust, woven not printed'),
    'mediterranean': dict(rug='a flat jute rug with plain edges, natural honey jute',
                          runner='a flat jute runner with plain edges, natural honey jute'),
    'japandi': dict(rug='a flat weave rug in stone #A39D93, plain, no pattern',
                    runner='a flat weave runner in stone #A39D93, plain, no pattern'),
}
_WEAK = ('the sheet', 'the house rug spec', "placeholder' only", 'the house spec')


def is_rug(sid):
    return sid in RUG_SLOTS


def _brief_row(brief_text, sid):
    import re
    for line in (brief_text or '').splitlines():
        if re.match(r'\|\s*' + re.escape(sid) + r'(\s|\||\()', line):
            return re.sub(r'\s+', ' ', line.strip())[:300]
    return None


def rug_placeholder(sid, s, style, brief_path, brief_text):
    """FB43: the placeholder of a rug slot whose default pick has no card (or that has no picks); None otherwise."""
    import re
    if not is_rug(sid):
        return None
    picks = s.get('picks') or []
    if picks and (picks[0].get('card_id') or picks[0].get('items')):
        return None
    ph = s.get('placeholder')
    spec = ph.get('spec') if isinstance(ph, dict) else None
    why = (picks[0].get('why') if picks else None) or ''
    words = re.sub(r'^\s*DEFAULT:\s*', '', why)
    words = re.sub(r',?\s*from text\b', '', words).strip(' ,;') or (spec or '')
    size = re.search(r'\d{2,3}\s*[x×]\s*\d{2,3}(?:\s*-\s*\d{2,3})?', words)
    if not words or any(w in words for w in _WEAK):
        base = STYLE_RUG.get(style, {}).get('runner' if 'runner' in sid else 'rug', 'a plain flat-woven rug in the colours of the house')
        size = size or re.search(r'\d{2,3}\s*[x×]\s*\d{2,3}', spec or '')
        src = f'Bible {style} house rug (the selection only points at a spec: "{(spec or why)[:80]}")'
        words = base + (f', {size.group(0)}' if size else '')
    else:
        src = 'selection: ' + ('the default pick' if picks else 'placeholder.spec')
    line = (f'a "coming soon" placeholder rug: {words}; lying flat on the floor at its plan size, edges straight, '
            'no logo, no label, no supplier pattern copied; the furniture legs stand on it as in the plate')
    facts = dict(name=f'placeholder rug ({words[:60]})', line=line, size_words='at its plan size', material='', colour_words='',
                 hex='no card', lamp=False, size_cm={}, proportion='', texture='')
    return dict(rule='FB43', tag=PH_TAG, text=words, text_src=src, brief=brief_path, brief_row=_brief_row(brief_text, sid),
                site='"coming soon": no price, no buy button; the slot is a wheel for partner rugs',
                gates='hero gates without dE00/pixcheck vs a card: the Bible rug spec (colour, L*, size in the box) and no copied pattern',
                _facts=facts)

# What already exists or is already queued on var2 for the half-paid rooms (status/estimate-all-rooms-2026-12-16 1,
# status/var2-queue.json). key: (style, room) -> {(stage, frame): ('done', path|None) | ('Q', 'Qnn')}
PRIOR = {
    ('nordic', 'master'): {('clay', 'MB0'): ('done', None), ('clay', 'MB1'): ('done', None),
                           ('plate', 'MB0'): ('done', 'assets/renders/master/nordic/mbn-2026-12-09/plate-MB0N.png'),
                           ('plate', 'MB1'): ('done', None),
                           ('hero', 'MB0'): ('done', 'assets/renders/master/nordic/mbn-2026-12-09/hero-MB0N.png'),
                           ('hero', 'MB1'): ('Q', 'Q04'), ('edit', 'MB0'): ('Q', 'Q16'), ('sample', 'MB0'): ('Q', 'Q17'),
                           ('still', '*'): ('Q', 'Q18'), ('edit', 'MB1'): ('Q', 'Q28'), ('sample', 'MB1'): ('Q', 'Q29'),
                           ('split', '*'): ('Q', 'Q30')},
    ('modern-country', 'master'): {('clay', 'MB0'): ('done', 'assets/renders/master/modern-country/mbmc-2026-12-09/clay/guide-plate-MB0.png'),
                                   ('clay', 'MB1'): ('done', 'assets/renders/master/modern-country/mbmc-2026-12-09/clay/guide-plate-MB1.png'),
                                   ('plate', 'MB0'): ('done', 'assets/renders/master/modern-country/mbmc-2026-12-09/plate-MB0MC.png'),
                                   ('plate', 'MB1'): ('done', 'assets/renders/master/modern-country/mbmc-2026-12-09/plate-MB1MC.png'),
                                   ('hero', 'MB0'): ('done', 'assets/renders/master/modern-country/mbmc-2026-12-09/hero-MB0MC.png'),
                                   ('hero', 'MB1'): ('done', 'assets/renders/master/modern-country/mbmc-2026-12-09/hero-MB1MC.png'),
                                   ('edit', 'MB0'): ('done', 'assets/renders/master/modern-country/mbmc-2026-12-09/stage2/hero-MB0MC-s2.png'),
                                   ('edit', 'MB1'): ('Q', 'Q01'), ('still', '*'): ('Q', 'Q19'), ('split', '*'): ('Q', 'Q31')},
    ('nordic', 'boy'): {('clay', 'K-boy'): ('done', 'assets/renders/kids/nordic/boy-2026-12-12/clay/guide-plate.png'),
                        ('plate', 'K-boy'): ('Q', 'Q20'), ('hero', 'K-boy'): ('Q', 'Q24')},
    ('nordic', 'girl'): {('clay', 'K-girl'): ('done', 'assets/renders/kids/nordic/girl-2026-12-12/clay/guide-plate.png'),
                         ('plate', 'K-girl'): ('Q', 'Q22'), ('hero', 'K-girl'): ('Q', 'Q25')},
    ('modern-country', 'boy'): {('clay', 'K-boy'): ('done', 'assets/renders/kids/modern-country/boy-2026-12-12/clay/guide-plate.png'),
                                ('plate', 'K-boy'): ('Q', 'Q21'), ('hero', 'K-boy'): ('Q', 'Q26')},
    ('modern-country', 'girl'): {('clay', 'K-girl'): ('done', 'assets/renders/kids/modern-country/girl-2026-12-12/clay/guide-plate.png'),
                                 ('plate', 'K-girl'): ('Q', 'Q23'), ('hero', 'K-girl'): ('Q', 'Q27')},
}
LINKED_Q = {v[1] for d in PRIOR.values() for v in d.values() if v[0] == 'Q'} | {'Q02', 'Q03'}  # Q02/Q03 = MB1 MC fixes in the same edit row

GATES = {
    'clay': ['camera = house-plan camera (projection of the plan constants within 0.01 u/v)', 'ids map covers every slot of the frame', 'depth 16-bit'],
    'plate': ['auto: decode, aspect 16:9, size', 'camera-fit: edges vs the clay guide-plate (masks.py edgefit, median <= 4 px)',
              'exposure vs the brief ch.2 targets (wall L*)', 'eye: one contact sheet <= 1600 px (room-pipeline 3.3)'],
    'hero': ['auto: decode, aspect 16:9', 'camera-fit vs the plate (masks.py edgefit)', 'size: px/cm vs the boxes +-5% (room-wheel 4)',
             'dE00 vs card per product <= 5', 'pixcheck x1 + x3 on product areas: no copy', 'eye: one contact sheet'],
    'edit': ['auto: registration to the crop (masks.py reg: unchanged_share >= 0.90, median residual <= 1 px)',
             'size vs card +-5% (room-wheel 4)', 'dE00 vs card <= 5', 'pixcheck x1 + x3: no copy'],
    'sample': ['auto: registration (masks.py reg)', 'RND2 single + every combination (room-wheel 6)', 'pasted test (EDGE, SHADOW, SHARP 0.85-1.15, GRAIN 0.80-1.25, BLACK)',
               'edge bleed (scan_edge_bleed.py)', 'shadow side and grading', 'SKU fidelity: shape, ratio +-8%, size +-5%, colour, pixcheck x1+x3'],
    'wheel': ['auto: registration (masks.py reg)', 'RND2 single + every combination (room-wheel 6)', 'pasted test (EDGE, SHADOW, SHARP 0.85-1.15, GRAIN 0.80-1.25, BLACK)',
              'edge bleed (scan_edge_bleed.py)', 'shadow side and grading', 'SKU fidelity: shape, ratio +-8%, size +-5%, colour, pixcheck x1+x3'],
    'still': ['auto: decode, 1:1', 'auto: pixcheck.py no copy (needs the SKU photos in $HD_SCRATCH/stills/sup/<card>)',
              'auto: dE00 main colour vs the SKU/card <= 3.5 (3.5-5 fix in code)', 'auto: aspect ratio vs card +-8%',
              'shadow side (check2.py halo_by_side)', 'spec 2.1 (check2.py)', 'eye x1 + x2 vs every SKU photo'],
    'split': ['room-pipeline 3.9: alpha from hero - clean plate inside the footprint; pct_gt2 <= 1%; feather ring <= 6 levels; shadows luma only, floor 0.85',
              'RND2: 0 px outside alpha', 'pix gate', 'owner sheet (approval 3 batch)'],
}


def brief_for(style, room, meta):
    """the room's scene brief (room-pipeline stage 0); the selection's stage-1 brief is only the fallback source."""
    for a in C.BRIEF_ALIASES[room]:
        g = sorted(glob.glob(C.rp('briefs', f'scene-{style}-{a}-*.md')))
        if g:
            return C.rel(g[-1]), True
    b = meta.get('brief')
    fb = b.split(' ')[0] if isinstance(b, str) else None
    return f'briefs/scene-{style}-{C.BRIEF_ALIASES[room][0]}-<date>.md (missing; until then: {fb or "the stage-1 sheet"})', False


def look_ref(style):
    t = C.load(f'site/tools/tour/living-room.{style}.json').get('truth')
    if t:
        g = glob.glob(C.rp('assets', 'renders', 'living-room', style, '**', t), recursive=True)
        if g:
            return C.rel(sorted(g)[0])
    return f'site/tools/tour/living-room.{style}.json truth'


def slot_defs(room, style):
    """base slot entries merged with by_style[style] and data/slots/proposed/<file>.json (if master-designer wrote it)."""
    files, _, _ = C.ROOM_FILES[room]
    out, wm, views = {}, {}, {}
    for fn in files:
        d = C.load(f'data/slots/{fn}.json')
        for s in d.get('slots', []):
            out.setdefault(s['id'], dict(s, _file=f'data/slots/{fn}.json'))
        bs = d.get('by_style', {})
        st = bs.get(style) or {}
        for sid, ov in (st.get('slots') or {}).items():
            out[sid] = dict(out.get(sid, {'id': sid}), **ov, _style_override=True)
        for sid, ov in ((bs.get('warm-modern') or {}).get('slots') or {}).items():
            wm.setdefault(sid, ov)
        views[fn] = (bs.get('warm-modern') or {}).get('views') or d.get('views')
        prop = C.rp('data', 'slots', 'proposed', f'{fn}.json')
        if os.path.exists(prop):
            pd = C.load(prop)
            pst = (pd.get('by_style') or {}).get(style, pd)
            for sid, ov in (pst.get('slots') or {}).items() if isinstance(pst.get('slots'), dict) else []:
                out[sid] = dict(out.get(sid, {'id': sid}), **ov, _proposed=C.rel(prop))
        # the style's proposal (data/slots/proposed/<file>.<style>.json): its new slots that carry a plan_m
        sprop = C.rp('data', 'slots', 'proposed', f'{fn}.{style}.json')
        if os.path.exists(sprop):
            for sid, ns in (C.load(sprop).get('new_slots') or {}).items():
                if isinstance(ns, dict) and isinstance(ns.get('plan_m'), dict) and sid not in out:
                    out[sid] = dict(ns, id=sid, _proposed=C.rel(sprop))
    return out, wm, views


def geometry(sid, sdef, wm, views, frame, cams, room):
    """box [u0,u1,v0,v1] of a slot in a frame and where it came from."""
    if sdef and sdef.get('box') and sdef.get('_style_override') and (not sdef.get('frames') or frame in sdef['frames']):
        return C.clip_box(sdef['box']), 'data/slots by_style box'
    if sdef and sdef.get('planned_box') and (not sdef.get('frames') or frame in (sdef.get('planned_frames') or sdef.get('frames') or [frame])):
        return C.clip_box(sdef['planned_box']), 'data/slots planned_box'
    cam = cams.get('K-boy' if frame == 'K-girl' else frame)
    pts = C.plan_points(sdef) if sdef else None
    if cam and pts:
        b = C.clip_box(C.project(cam, pts))
        return b, ('projected from plan_m with ' + cam['src'] + (' (boy coordinates)' if frame == 'K-girl' else '')) if b else 'projected: outside the frame'
    w = wm.get(sid)
    if w and w.get('box') and frame in (w.get('frames') or []):
        return C.clip_box(w['box']), 'warm-modern rendered box (proxy, same camera)'
    return None, None


def pick_products(pick):
    """[(card_id, option)] of a pick (single card or a set)."""
    if pick.get('card_id'):
        return [(pick['card_id'], pick.get('option'))]
    out = []
    for it in pick.get('items') or []:
        parts = str(it).split(' ', 1)
        out.append((parts[0], {'color': parts[1]} if len(parts) > 1 else None))
    return out


def ip_ok(c):
    """FB50/FB101: a lamp in the bath needs a declared IP44 or higher (card safety.ip_rating)."""
    import re
    m = re.match(r'IP\s*(\d)(\d)', str((c.get('safety') or {}).get('ip_rating') or '').upper())
    return bool(m) and int(m.group(1)) >= 4 and int(m.group(2)) >= 4


# the card 'rooms' words that belong to each registry room (cards use the selection stems and older words)
CARD_ROOMS = {
    'master': {'master', 'bedroom'},
    'boy': {'kids', 'kids-boy', 'boy'},
    'girl': {'kids', 'kids-girl', 'girl'},
    'kitchen': {'kitchen', 'dining-room', 'dining', 'kitchen-dining'},
    'work': {'work', 'study', 'office'},
    'bath': {'bath', 'bathroom'},
    'hall': {'hall', 'corridor', 'hallway', 'entrance'},
    'living-room': {'living-room', 'living'},
}


def card_fits(c, room, style):
    """a pool card belongs to the job's room (card 'rooms') and style (card 'style'/'styles', if it has one).
    A card with no rooms (or no style) field keeps the old slot-id-only match (loose-ends 2026-12-17: the boho
    living-room basket walls leaked into framed-art wheels of the bedroom, kitchen, work room and hall)."""
    rooms = c.get('rooms')
    if room and rooms:
        rooms = [rooms] if isinstance(rooms, str) else rooms
        if not CARD_ROOMS.get(room, {room}) & {str(r).lower() for r in rooms}:
            return False
    st = c.get('styles') or c.get('style')
    if style and st:
        st = [st] if isinstance(st, str) else st
        if style not in {str(x).lower() for x in st}:
            return False
    return True


def card_pool(sid, style, taken, room=None):
    """FB82 rule: candidate cards of the slot, style score >= 7, a price row, not already picked; by score.
    Matched on the slot id AND the card's rooms/style (card_fits); a lamp card in the bath must also be IP44+."""
    econ = C.economics()
    pool = []
    for cid, c in C.cards().items():
        if c.get('slot') != sid or cid in taken or c.get('status') != 'candidate' or cid not in econ:
            continue
        if not card_fits(c, room, style):
            continue
        if room == 'bath' and (c.get('lighting') or 'light' in sid or 'sconce' in sid) and not ip_ok(c):
            continue
        sc = ((c.get('style_scores') or {}).get(style) or {}).get('score')
        if isinstance(sc, (int, float)) and sc >= 7:
            pool.append((-sc, cid))
    return [cid for _, cid in sorted(pool)]


def product_record(cid, option, pick=None):
    card = C.cards().get(cid)
    if not card:
        return None
    f = P.facts(card, option)
    st = [s for s in C.stills_index().get(cid, []) if not option or not s.get('option') or
          str((s['option'] or {}).get('color', '')).lower() == str((option or {}).get('color', '')).lower()]
    measured = None
    for s in st:
        measured = s.get('measured_lab') and {'lab': s['measured_lab'], 'src': s['manifest']} or \
            (s.get('measured_lch') and {'lch': s['measured_lch'], 'src': s['manifest']}) or measured
    sku = (pick or {}).get('sku') or next((s['sku'] for s in st if s.get('sku')), None)
    return dict(card_id=cid, card=card.get('_path'), name=f['name'], sku=sku, option=option, colour_hex=f['hex'],
                colour_words=f['colour_words'], measured_colour=measured, dimensions_cm=f['size_cm'],
                material=f['material'], lamp=f['lamp'], still=(st[0]['png'] if st else None), _facts=f)


def is_print(sid, s):
    b = s.get('buyable')
    bl = b if isinstance(b, list) else [b]
    return any(sid.startswith(p) for p in PRINT_SLOTS) or any(str(x).startswith(('PR1', 'internal')) for x in bl)


def costs(stage, n_inputs):
    if stage in ('clay', 'split', 'code'):
        return dict(google_usd=0.0, google_usd_with_retakes=0.0, var2_credits=0, var2_credits_with_retakes=0)
    mk = CFG['models'][CFG['stage_model'][stage]]['id']
    pr = CFG['prices_usd'][mk]
    size = CFG['stage_output'][stage]['image_size']
    tok = n_inputs * CFG['prices_usd']['input_tokens_per_image'] + CFG['prices_usd']['text_tokens_per_job']
    usd = pr['out'][size] + tok * pr['in_per_mtok'] / 1e6
    cr = CFG['var2_credits'][stage]
    k = CFG['retake_factor']
    return dict(google_usd=round(usd, 4), google_usd_with_retakes=round(usd * k, 4), var2_credits=cr, var2_credits_with_retakes=round(cr * k))


class Reg:
    def __init__(self):
        self.jobs, self.by_id, self.still_by_variant = [], {}, {}

    def add(self, j):
        assert j['id'] not in self.by_id, j['id']
        self.by_id[j['id']] = j
        self.jobs.append(j)
        return j

    def job(self, style, room, frame, stage, slot, option, **kw):
        jid = f'R-{style}-{room}-{frame}-{stage}-{slot}-{option}'
        raw_model = kw.pop('model', None)
        model = 'code' if stage in ('clay', 'split') or kw.get('executor') == 'code' else (CFG['stage_model'].get(stage) or 'nano-banana-2')
        ins = kw.pop('inputs', [])
        rec = dict(id=jid, style=style, room=room, frame=frame, stage=stage, slot=slot, option=option,
                   executor=kw.pop('executor', 'code' if model == 'code' else 'gemini'),
                   model=model if model == 'code' else f"{model} ({CFG['models'][model]['id']}); var2 equivalent " + {'plate': 'seedream-5-pro 2K', 'hero': 'seedream-5-pro 2K', 'still': 'flux-2 1K t2i'}.get(stage, 'nano-banana-2 2K'),
                   output_spec=CFG['stage_output'].get(stage), depends_on=kw.pop('depends_on', []), inputs=ins)
        if raw_model:
            rec['model'] = raw_model
        rec.update(kw)
        if stage not in ('clay', 'plate', 'hero', 'still'):
            rec.pop('brief', None)
            rec.pop('selection', None)
        rec.setdefault('gates', f'gates.{stage}' if stage in GATES else [])
        n_img = len([i for i in ins if i.get('role') != 'text'])
        rec['estimated_cost'] = costs('code' if rec['executor'] != 'gemini' else stage, n_img)
        rec.setdefault('status', 'planned')
        return self.add(rec)


def build(pin=True):
    R = Reg()
    est = C.load('status/estimate-all-rooms-2026-12-16.json')
    queue = {q['id']: q for q in C.load('status/var2-queue.json')['jobs']}
    cams = C.cameras()
    blocked = []
    order = ['nordic', 'modern-country', 'boho', 'mediterranean', 'japandi']
    cells = sorted(est['cells'], key=lambda c: (order.index(c['style']), ['master', 'boy', 'girl', 'kitchen', 'work', 'bath', 'hall'].index(c['room'])))
    for cell in cells:
        style, room = cell['style'], cell['room']
        sel, sel_files, meta = selection_for_cell(style, room)
        sdefs, wm, views = slot_defs(room, style)
        prior = PRIOR.get((style, room), {})
        brief, brief_ok = brief_for(style, room, meta)
        frames = room_frames(room, meta)
        scene = meta.get('scene') if isinstance(meta.get('scene'), dict) else {}
        light = scene.get('light') or (meta.get('house_rules') if isinstance(meta.get('house_rules'), str) else '') or 'the house light of the Bible'
        arch = scene.get('architecture') or (meta.get('camera') if isinstance(meta.get('camera'), str) else '') or f'see {brief} ch.1'
        fixed = meta.get('fixed') or meta.get('fixed_plan_b') or 'as in the brief'
        fixed = fixed if isinstance(fixed, str) else '; '.join(f'{k}: {v}' if isinstance(fixed, dict) else str(v) for k, v in (fixed.items() if isinstance(fixed, dict) else enumerate(fixed)))[:600]
        sample = meta.get('sample_slot') or next((sid for sid, s in sel.items() if s.get('sample_slot') is True), None)
        sample_src = 'selection' if sample else None
        if not sample:
            sample = next((sid for sid, s in sel.items() if len(s.get('picks') or []) >= 3 and not is_print(sid, s)), None)
            sample_src = 'fallback: the first full slot (master-designer to confirm in the brief)'
        target = C.KIDS_TARGET if room in ('boy', 'girl') else C.WHEEL_TARGET
        missing_in = [] if brief_ok else ['brief (master-designer, FB101)']
        common = dict(brief=brief, selection=sel_files, missing_inputs=missing_in)
        ctx = dict(room_name=C.ROOM_NAME[room], style_name=C.STYLE_NAME[style], architecture=arch, fixed=fixed,
                   light=light, light_line=f'Light: {light}.', eye_height=105 if room not in ('boy', 'girl') else 100)

        def prior_of(stage, frame):
            return prior.get((stage, frame)) or prior.get((stage, '*'))

        def mark(rec, stage, frame):
            p = prior_of(stage, frame)
            if not p:
                return rec
            if p[0] == 'done':
                rec['status'] = 'done-prior'
                if p[1]:
                    rec['prior_output'] = p[1]
            else:
                rec['status'] = 'queued-var2'
                rec['q_id'] = p[1]
                q = queue.get(p[1], {})
                rec['q_row'] = dict(what=q.get('what'), status=q.get('status'), credits=q.get('credits'), prompt_file=q.get('prompt_file'))
            return rec

        # ---- products of every slot
        slots = []
        btxt = open(C.rp(brief), encoding='utf-8').read() if brief_ok else ''
        for sid, s in sel.items():
            if str(s.get('buyable')) == 'no' and not s.get('picks'):
                continue
            picks = s.get('picks') or []
            opts = []
            taken = set(s.get('exclude') or [])  # cards a Bible rule keeps out of this slot (also out of the pool)
            ph = rug_placeholder(sid, s, style, brief, btxt)
            if ph:  # FB43: option 1 is the text placeholder; the pick (if any) is not a card
                opts.append(dict(src=PH_TAG, products=[], missing=[], placeholder=ph))
                picks = picks[1:]
            for pk in picks:
                prods = pick_products(pk)
                recs = [product_record(cid, op, pk) for cid, op in prods]
                taken.update(cid for cid, _ in prods)
                opts.append(dict(src='selection', pick_why=(pk.get('why') or '')[:160], products=[r for r in recs if r],
                                 missing=[cid for (cid, _), r in zip(prods, recs) if not r] or ([] if prods else ['(no card in the pick)'])))
            for cid in card_pool(sid, style, taken, room):
                r = product_record(cid, None)
                if r:
                    opts.append(dict(src='card pool (FB82 rule: candidate, style score >= 7, price row; designer ranking pending)', products=[r], missing=[]))
            sdef = sdefs.get(sid)
            if isinstance(s.get('plan_m'), dict) and not (sdef or {}).get('plan_m'):
                # geometry the designer proposed for a slot the approved base has not registered yet (the
                # selection carries a copy of data/slots/proposed/<file>.<style>.json; the base is not edited)
                sdef = dict(sdef or {'id': sid}, plan_m=s['plan_m'], envelope_cm=s.get('envelope_cm'),
                            _proposed=s.get('geometry_src') or 'selection plan_m')
            single =(sdef or {}).get('variants') == 1 or str(s.get('buyable')) == 'no'
            if is_rug(sid):
                # FB109 (owner, 2026-12-17): rugs have no wheel for now (no real product to embed); the default only
                opts = opts[:1]
                single = True
            slots.append(dict(id=sid, sel=s, sdef=sdef, opts=opts, print=is_print(sid, s), single=single, placeholder=ph,
                              name=(sdef or {}).get('name_he') and sid.replace('-', ' ') or sid.replace('-', ' ')))

        main = frames[0]
        geo = {}
        for sl in slots:
            for fr in frames:
                b, src = geometry(sl['id'], sl['sdef'], wm, views, fr, cams, room)
                if b:
                    geo[(sl['id'], fr)] = (b, src)
            if not any((sl['id'], fr) in geo for fr in frames):
                geo[(sl['id'], main)] = (None, 'no geometry yet: data/slots/proposed (master-designer) or the clay ids map at fire time')

        def still_job(sl, opt_i, prod, waits):
            """our studio still of one product (variant); reused across rooms and styles."""
            vkey = prod['card_id'] + ('-' + C.slug(prod['option'].get('color')) if isinstance(prod.get('option'), dict) and prod['option'].get('color') else '')
            if prod.get('still'):
                return None, prod['still']
            if vkey in R.still_by_variant:
                j = R.still_by_variant[vkey]
                if waits == 'AP2-BATCH':
                    j['approval']['waits_on'] = 'AP2-BATCH'
                return j['id'], None
            f = prod['_facts']
            rec = R.job(style, room, 'studio', 'still', sl['id'], opt_i,
                        product=strip(prod), variant=vkey,
                        prompt=dict(template='scripts/render/prompts/still.txt', filled=P.still(f)),
                        inputs=[dict(role='text', note='t2i: no image in the call (studio-stills 2)')],
                        mask=None, output=f'{SCR}/stills/{vkey}.png',
                        publish_to=f'assets/renders/wheel-studio/{style}/{C.ROOM_FILES[room][2]}/{sl["id"]}/{vkey}.png',
                        approval=dict(waits_on=waits, reviewed_at='AP3-BATCH' if waits == 'AP2-BATCH' else 'wheel release QA'), **common)
            mark(rec, 'still', '*') if prior_of('still', '*') and waits == 'AP2-BATCH' else None
            R.still_by_variant[vkey] = rec
            return rec['id'], None

        frame_jobs = {}
        for fr in frames:
            cam = cams.get('K-boy' if fr == 'K-girl' else fr, {})
            camline = f"{cam.get('src', 'camera to register')}: loc {cam.get('loc')}, yaw {cam.get('yaw')}, u0 {cam.get('u0')}, v0 {cam.get('v0')}"
            clay = mark(R.job(style, room, fr, 'clay', 'all', 0, executor='code',
                              prompt=dict(template='scripts/render/prompts/clay.txt', filled=P.clay(dict(style=style, room=room, frame=fr, camera=camline, camera_src=cam.get('src'), brief=brief, canvas='2720 x 1530', frame_box=list(C.FRAME_BOX)))),
                              inputs=[dict(role='brief', path=brief), dict(role='selection', path=sel_files[0] if sel_files else None)],
                              mask=None, output=f'{SCR}/{style}/{room}/{fr}/clay/', outputs=['guide-plate.png', 'guide-hero.png', f'ids-{fr}.png', f'ids-{fr}.json', 'depth.png'],
                              camera=camline, approval=dict(waits_on='AP2-BATCH', reviewed_at='AP3-BATCH'), **common), 'clay', fr)
            plate = mark(R.job(style, room, fr, 'plate', 'all', 0, depends_on=[clay['id']],
                               prompt=dict(template='scripts/render/prompts/plate.txt', filled=P.plate(dict(ctx, frame=fr))),
                               inputs=[dict(role='image1 camera and geometry', produced_by=clay['id'], file='guide-plate.png'),
                                       dict(role='image2 look of the house (approved living frame)', path=look_ref(style))],
                               mask=None, output=f'{SCR}/{style}/{room}/{fr}/plate.png',
                               publish_to=f'assets/renders/{C.ROOM_FILES[room][2]}/{style}/fb101-{C.TODAY}/plate-{fr}.png',
                               approval=dict(waits_on='AP2-BATCH', reviewed_at='AP3-BATCH'), **common), 'plate', fr)
            # defaults visible in this frame
            items, deps, ins = [], [plate['id'], clay['id']], []
            vis = [sl for sl in slots if (sl['id'], fr) in geo]
            vis.sort(key=lambda sl: ((geo[(sl['id'], fr)][0] or [9, 9])[0]))
            stills_in = []
            for sl in vis:
                b = geo[(sl['id'], fr)][0]
                if sl['placeholder']:
                    items.append((sl['id'].replace('-', ' '), b, sl['placeholder']['_facts'], None))
                    continue
                if not sl['opts'] or not sl['opts'][0]['products']:
                    continue
                d0 = sl['opts'][0]['products'][0]
                if sl['print']:
                    hw = sl['sel'].get('hero_words')  # e.g. a scroll (J3) instead of a frame; the design still in code
                    items.append((sl['id'].replace('-', ' '), b, dict(d0['_facts'], line=hw) if hw else
                                  dict(d0['_facts'], name='a frame with a blank even print area (the print is added in code, PR1)'), None))
                    continue
                for prod in sl['opts'][0]['products']:
                    jid, path = still_job(sl, 1, prod, 'AP2-BATCH')
                    idx = None
                    if len(stills_in) < CFG['models'][CFG['stage_model']['hero']]['max_object_images'] - 3:
                        stills_in.append(dict(role=f'image{4 + len(stills_in)} studio still of {sl["id"]}', **({'produced_by': jid} if jid else {'path': path})))
                        idx = 3 + len(stills_in)
                        if jid:
                            deps.append(jid)
                    items.append((sl['id'].replace('-', ' '), b, prod['_facts'], idx))
            phs = {sl['id']: PH_TAG for sl in vis if sl['placeholder']}
            hero = mark(R.job(style, room, fr, 'hero', 'all', 0, depends_on=sorted(set(deps)),
                              **({'placeholder_slots': phs, 'tags': [PH_TAG]} if phs else {}),
                              prompt=dict(template='scripts/render/prompts/hero.txt', filled=P.hero(ctx, items)),
                              inputs=[dict(role='image1 the plate', produced_by=plate['id']),
                                      dict(role='image2 materials and colours of the house', path=look_ref(style)),
                                      dict(role='image3 product boxes at card size', produced_by=clay['id'], file='guide-hero.png')] + stills_in,
                              mask=dict(kind='boxes guide (image 3), no mask in the call', boxes={sid: geo[(sid, fr)][0] for sid in [s['id'] for s in vis]},
                                        box_src={sid: geo[(sid, fr)][1] for sid in [s['id'] for s in vis]}),
                              output=f'{SCR}/{style}/{room}/{fr}/hero.png',
                              publish_to=f'assets/renders/{C.ROOM_FILES[room][2]}/{style}/fb101-{C.TODAY}/hero-{fr}.png',
                              approval=dict(waits_on='AP2-BATCH', reviewed_at='AP3-BATCH'), **common), 'hero', fr)
            # group edits of the defaults: up to 4 neighbours per edit, conditional on the hero gate
            grp_ids = []
            groupable = [sl for sl in vis if not sl['print'] and sl['opts'] and sl['opts'][0]['products'] and geo[(sl['id'], fr)][0]]
            for gi in range(0, len(groupable), 4):
                grp = groupable[gi:gi + 4]
                gn = gi // 4 + 1
                union = [min(geo[(s['id'], fr)][0][0] for s in grp), max(geo[(s['id'], fr)][0][1] for s in grp),
                         min(geo[(s['id'], fr)][0][2] for s in grp), max(geo[(s['id'], fr)][0][3] for s in grp)]
                gdeps, gins, gitems = [hero['id']], [dict(role='image1 crop of the hero', produced_by=hero['id'], crop='mask.crop_px')], []
                for s in grp:
                    prod = s['opts'][0]['products'][0]
                    jid, path = still_job(s, 1, prod, 'AP2-BATCH')
                    gins.append(dict(role=f'image{len(gins) + 1} studio still of {s["id"]}', **({'produced_by': jid} if jid else {'path': path})))
                    if jid:
                        gdeps.append(jid)
                    gitems.append((s['id'].replace('-', ' '), None, prod['_facts'], len(gins)))
                g = mark(R.job(style, room, fr, 'edit', f'grp{gn}', 1, depends_on=gdeps,
                               slots=[s['id'] for s in grp], products=[strip(s['opts'][0]['products'][0]) for s in grp],
                               prompt=dict(template='scripts/render/prompts/group_edit.txt', filled=P.group_edit(ctx, gitems), note='boxes in the crop are filled by masks.py prep at fire time'),
                               inputs=gins, mask=mask_spec(hero['id'], [s['id'] for s in grp], union, fr, clay['id'], 'group'),
                               output=f'{SCR}/{style}/{room}/{fr}/edit-grp{gn}.png',
                               conditional='run only for groups the hero gate fails (numbers + one contact sheet); the stage-1 sheets plan about 2 per frame. Mark with: gemini_run.py need <id>',
                               approval=dict(waits_on='AP2-BATCH', reviewed_at='AP3-BATCH'), **common), 'edit', fr)
                grp_ids.append(g['id'])
            # defaults without a product: blocked edit records (they enter the frame by an edit once a card exists)
            for sl in vis:
                if sl['placeholder']:  # FB43: drawn in the hero from text; this record only numbers the default
                    ph = strip(sl['placeholder'])
                    R.job(style, room, fr, 'edit', sl['id'], 1, executor='code', depends_on=[hero['id']], products=[],
                          prompt=dict(template=None, filled=None, note='in the hero prompt: ' + sl['placeholder']['_facts']['line']),
                          inputs=[], mask=mask_spec(hero['id'], [sl['id']], geo[(sl['id'], fr)][0], fr, clay['id'], 'single'),
                          output=f'part of {hero["id"]}', status=f'{PH_TAG} (in the hero, from text)', placeholder=ph, tags=[PH_TAG],
                          approval=dict(waits_on='AP2-BATCH', reviewed_at='AP3-BATCH'), **common)
                    continue
                if not sl['opts'] or not sl['opts'][0]['products']:
                    rec = R.job(style, room, fr, 'edit', sl['id'], 1, depends_on=[hero['id']], products=[],
                                prompt=dict(template='scripts/render/prompts/group_edit.txt', filled=None),
                                inputs=[dict(role='image1 crop of the hero', produced_by=hero['id'])],
                                mask=mask_spec(hero['id'], [sl['id']], geo[(sl['id'], fr)][0], fr, clay['id'], 'single'),
                                output=f'{SCR}/{style}/{room}/{fr}/edit-{sl["id"]}-1.png', status='blocked: product',
                                blocked=dict(reason='product', slot=sl['id'], gap=str(sl['sel'].get('gap'))[:200]),
                                approval=dict(waits_on='AP2-BATCH', reviewed_at='AP3-BATCH'), **common)
                    blocked.append(rec['id'])
            frame_jobs[fr] = dict(hero=hero, edits=grp_ids, clay=clay, vis=vis)

        # sample slot options (approval 3 batch shows them) and the stage-3 split per frame
        for fr in frames:
            fj = frame_jobs[fr]
            samp_ids = []
            for sl in fj['vis']:
                if sl['id'] != sample or sl['single']:
                    continue
                for oi in range(2, C.SAMPLE_TARGET + 1):
                    samp_ids += option_job(R, style, room, fr, 'sample', sl, oi, geo, fj, still_job, 'AP2-BATCH', common, mark, blocked)
            split = mark(R.job(style, room, fr, 'split', 'all', 0, executor='code',
                               depends_on=[fj['hero']['id']] + fj['edits'] + samp_ids,
                               command='room-pipeline stage 3 (Sonnet): masks.py split <hero> <plate> (3.9: w4mask/w4ref/w4build method), shadows, light (run16.py), pix gate, RND2, owner sheet',
                               inputs=[dict(role='hero after edits', produced_by=fj['hero']['id']), dict(role='clean plate', produced_by=R.by_id[f'R-{style}-{room}-{fr}-plate-all-0']['id'])],
                               mask=dict(method='§3.9 split', compute='python3 scripts/render/masks.py split <hero.png> <plate.png> <ids.png> <ids.json> <out_dir>'),
                               output=f'{SCR}/{style}/{room}/{fr}/split/', outputs=['layers/', 'shadows/', 'manifest.json', 'default-frame.png', 'owner-sheet.jpg'],
                               approval=dict(waits_on='AP2-BATCH', reviewed_at='AP3-BATCH'), **common), 'split', fr)
            fj['split'] = split
        # wheel options 2..target (kids 12), every frame where the slot is visible; after approval 3
        for fr in frames:
            fj = frame_jobs[fr]
            for sl in fj['vis']:
                if sl['single']:
                    continue
                first = 2 if sl['id'] != sample else C.SAMPLE_TARGET + 1
                for oi in range(first, target + 1):
                    option_job(R, style, room, fr, 'wheel', sl, oi, geo, fj, still_job, 'AP3-BATCH', common, mark, blocked, parent=fj['split']['id'])
        R.cells = getattr(R, 'cells', []) + [dict(style=style, room=room, frames=frames, brief=brief, brief_exists=brief_ok,
                                                   sample_slot=sample, sample_src=sample_src, selection=sel_files)]
    # var2-queue rows of the built frames (and the queue rows not linked above)
    for qid, q in queue.items():
        if qid in LINKED_Q:
            continue
        add_queue_row(R, q)
    if pin:
        pin_stills(R)
    return R, blocked


STYLES = ('modern-country', 'mediterranean', 'nordic', 'boho', 'japandi')


def parse_still_id(jid):
    """(style, room, slot, option) of R-<style>-<room>-studio-still-<slot>-<option>."""
    head, _, tail = jid[2:].partition('-studio-still-')
    style = next(s for s in STYLES if head.startswith(s + '-'))
    slot, _, opt = tail.rpartition('-')
    return style, head[len(style) + 1:], slot, int(opt) if opt.isdigit() else opt


def pin_stills(R):
    """FB122 QA (2026-12-18): a studio-still id names the card it rendered. The ids the ledger already holds are pinned
    to their variant by status/stills-jobmap.json (stills_sidecars.py jobmap); a build still of a pinned variant takes the
    pinned id, an unpinned still whose id a pinned one holds moves to the next free option number, a second ledger id of
    one variant stays as a 'duplicate' record, and a pinned variant the selection no longer has stays as a 'pinned' record."""
    p = C.rp('status', 'stills-jobmap.json')
    if not os.path.exists(p):
        return
    jm = C.load(p)['jobs']
    by_var = {}
    for jid, e in jm.items():  # the map is in render order: the first id of a variant is canonical
        by_var.setdefault(e['variant'], []).append(jid)
    stills = [j for j in R.jobs if j['stage'] == 'still' and j.get('variant')]
    ren = {}
    for j in stills:
        ids = by_var.get(j['variant'])
        if ids:
            ren[j['id']] = j['id'] if j['id'] in ids else ids[0]
    taken = set(jm) | {j['id'] for j in R.jobs if j['stage'] != 'still'} | set(ren.values())
    taken |= {j['id'] for j in stills if j['id'] not in ren and j['id'] not in jm}
    for j in stills:
        if j['id'] in ren or j['id'] not in jm:
            continue
        st, rm, sl, op = parse_still_id(j['id'])
        n = op if isinstance(op, int) else 1
        while f'R-{st}-{rm}-studio-still-{sl}-{n}' in taken:
            n += 1
        ren[j['id']] = f'R-{st}-{rm}-studio-still-{sl}-{n}'
        taken.add(ren[j['id']])
    for j in R.jobs:
        if j['id'] in ren and ren[j['id']] != j['id']:
            new = ren[j['id']]
            st, rm, sl, op = parse_still_id(new)
            j['pin'] = dict(was=j['id'], rule='FB122 stills-jobmap' + (' (pinned)' if new in jm else ' (moved off a pinned id)'))
            j.update(id=new, style=st, room=rm, slot=sl, option=op)
            if j.get('publish_to'):
                j['publish_to'] = f'assets/renders/wheel-studio/{st}/{C.ROOM_FILES[rm][2]}/{sl}/{j["variant"]}.png'
        j['depends_on'] = [ren.get(d, d) for d in j['depends_on']]
        for i in j.get('inputs') or []:
            if i.get('produced_by') in ren:
                i['produced_by'] = ren[i['produced_by']]
    R.by_id = {j['id']: j for j in R.jobs}
    canon = {j['variant']: j for j in R.jobs if j['stage'] == 'still' and j.get('variant') and j['id'] in jm}
    for jid, e in jm.items():
        if jid in R.by_id:
            continue
        st, rm, sl, op = parse_still_id(jid)
        c = canon.get(e['variant'])
        if c:
            rec = json.loads(json.dumps(c))
            rec.pop('pin', None)
            rec.update(id=jid, style=st, room=rm, slot=sl, option=op, duplicate_of=c['id'],
                       status=f'duplicate (same variant as {c["id"]}; not run again)',
                       publish_to=f'assets/renders/wheel-studio/{st}/{C.ROOM_FILES[rm][2]}/{sl}/{e["variant"]}.png')
        else:
            prod = product_record(e['card_id'], e.get('option')) if e.get('card_id') else None
            if not prod:
                continue
            f = prod['_facts']
            rec = dict(id=jid, style=st, room=rm, frame='studio', stage='still', slot=sl, option=op, executor='gemini',
                       model=f"nano-banana-2 ({CFG['models']['nano-banana-2']['id']}); var2 equivalent flux-2 1K t2i",
                       output_spec=CFG['stage_output']['still'], depends_on=[],
                       inputs=[dict(role='text', note='t2i: no image in the call (studio-stills 2)')], product=strip(prod),
                       variant=e['variant'], prompt=dict(template='scripts/render/prompts/still.txt', filled=P.still(f)),
                       mask=None, output=f'{SCR}/stills/{e["variant"]}.png',
                       publish_to=f'assets/renders/wheel-studio/{st}/{C.ROOM_FILES[rm][2]}/{sl}/{e["variant"]}.png',
                       approval=dict(waits_on='AP3-BATCH', reviewed_at='wheel release QA'), gates='gates.still',
                       estimated_cost=costs('still', 0), status='pinned: not in the current selection (rendered earlier; kept so the id keeps its card)')
        R.add(rec)


def option_job(R, style, room, fr, stage, sl, oi, geo, fj, still_job, waits, common, mark, blocked, parent=None):
    b = geo[(sl['id'], fr)][0]
    parent = parent or fj['hero']['id']
    deps = [parent] + ([] if stage == 'wheel' else fj['edits'])
    empty = oi > len(sl['opts']) or not sl['opts'][oi - 1]['products'] or sl['opts'][oi - 1]['missing']
    if empty and sl.get('placeholder'):  # FB43: an empty option of a placeholder rug waits for a partner rug
        rec = R.job(style, room, fr, stage, sl['id'], oi, executor='code', depends_on=deps, products=[], prompt=None,
                    inputs=[dict(role='image1 crop of the frame', produced_by=parent)],
                    mask=mask_spec(parent, [sl['id']], b, fr, fj['clay']['id'], 'option'), output=f'{SCR}/{style}/{room}/{fr}/{stage}/{sl["id"]}-{oi}.png',
                    status=f'{PH_TAG} (partner slot: no render until a partner rug has a card)', tags=[PH_TAG],
                    placeholder=dict(rule='FB43', tag=PH_TAG, waits_on='a partner rug card (then it is a normal wheel option)'),
                    approval=dict(waits_on=waits, reviewed_at='AP3-BATCH' if stage == 'sample' else 'wheel release QA'), **common)
        return [rec['id']]
    if empty:
        opt = sl['opts'][oi - 1] if oi <= len(sl['opts']) else None
        rec = R.job(style, room, fr, stage, sl['id'], oi, depends_on=deps, products=[strip(p) for p in (opt or {}).get('products', [])],
                    prompt=dict(template='scripts/render/prompts/wheel_option.txt', filled=None),
                    inputs=[dict(role='image1 crop of the frame', produced_by=parent)],
                    mask=mask_spec(parent, [sl['id']], b, fr, fj['clay']['id'], 'option'), output=f'{SCR}/{style}/{room}/{fr}/{stage}/{sl["id"]}-{oi}.png',
                    status='blocked: product', blocked=dict(reason='product', slot=sl['id'], option=oi,
                                                            missing=(opt or {}).get('missing') or ['no candidate card for this option']),
                    approval=dict(waits_on=waits, reviewed_at='AP3-BATCH' if stage == 'sample' else 'wheel release QA'), **common)
        blocked.append(rec['id'])
        return [rec['id']]
    opt = sl['opts'][oi - 1]
    d0 = sl['opts'][0]['products'][0] if sl['opts'][0]['products'] else None
    if not d0 and sl.get('placeholder'):
        d0 = dict(_facts=dict(sl['placeholder']['_facts'], name='the placeholder rug'))
    if sl['print']:
        rec = R.job(style, room, fr, stage, sl['id'], oi, executor='code', depends_on=deps, products=[strip(p) for p in opt['products']],
                    command='print wheel in code: assets/renders/tools/print-art.json + site/tools/tour/print_quads.py (PR1; FB67/FB93)',
                    inputs=[dict(role='frame', produced_by=parent)], prompt=None,
                    mask=mask_spec(parent, [sl['id']], b, fr, fj['clay']['id'], 'print canvas quad'),
                    output=f'{SCR}/{style}/{room}/{fr}/{stage}/{sl["id"]}-{oi}.png',
                    approval=dict(waits_on=waits, reviewed_at='AP3-BATCH' if stage == 'sample' else 'wheel release QA'), **common)
        return [rec['id']]
    prod = opt['products'][0]
    jid, path = still_job(sl, oi, prod, waits)
    if jid:
        deps.append(jid)
    filled = P.wheel_option(d0['_facts'] if d0 else {}, prod['_facts'], dict(sl['sdef'] or {}, id=sl['id']))
    rec = R.job(style, room, fr, stage, sl['id'], oi, depends_on=deps, products=[strip(p) for p in opt['products']], option_src=opt['src'],
                prompt=dict(template='scripts/render/prompts/wheel_option.txt', filled=filled),
                inputs=[dict(role='image1 crop of the frame (16:9, prep)', produced_by=parent, crop='mask.crop_px'),
                        dict(role='image2 our studio still of the option', **({'produced_by': jid} if jid else {'path': path}))],
                mask=mask_spec(parent, [sl['id']], b, fr, fj['clay']['id'], 'option'),
                output=f'{SCR}/{style}/{room}/{fr}/{stage}/{sl["id"]}-{oi}.png',
                publish_via='assets/renders/tools/wheel/publish.py (room-wheel 9): layer, shadow, manifest-wheels row',
                approval=dict(waits_on=waits, reviewed_at='AP3-BATCH' if stage == 'sample' else 'wheel release QA'), **common)
    if stage == 'sample':
        mark(rec, 'sample', fr)
    return [rec['id']]


MASK_METHOD = dict(
    canvas=list(C.CANVAS), frame_box=list(C.FRAME_BOX),
    footprint='the clay ids map of the frame (ids-<frame>.png/.json of the clay job): every label equal to the slot id or starting with "<slot>-" (aliases in masks.ALIAS); without it, box_px dilated 25 px',
    crop='16:9 around the footprint with 0.6x context per side; 960x540 .. 1520x855 px on the canvas (room-wheel 3.2), larger only when the footprint is; upscaled to 2560 wide',
    alpha='after the call: register (SIFT affine, ECC under 40 inliers) + per-channel tone on unchanged pixels, then the edit-vs-parent diff inside the dilated footprint, shadows excluded, morphology, the largest component(s), holes filled, feather 1-2 px, edge RGB from the nearest opaque pixel (room-pipeline 3.9)',
    compute='python3 scripts/render/masks.py prep <job_id> --parent <parent output> [--ids ids.png --ids-json ids.json]; the runner does it from the ledger; then masks.py paste <prep.json> <edit.png> <out>')


def mask_spec(parent, slot_ids, box, frame, clay_id, kind):
    return dict(kind=kind, parent=parent, slots=slot_ids, frame=frame, box_uv=box,
                box_px=C.uv_to_px(box) if box else None, footprint=dict(source=f'{clay_id}: ids-{frame}'), method='MASK_METHOD')


def strip(p):
    return {k: v for k, v in p.items() if not k.startswith('_')}


def selection_for_cell(style, room):
    return C.selection_for(style, room)


def room_frames(room, meta):
    out = []
    for f in meta.get('frames') or []:
        n = C.norm_frame(f)
        if n and n not in out:
            out.append(n)
    if room in ('boy', 'girl'):
        out = ['K-boy' if room == 'boy' else 'K-girl']
    if not out:
        out = {'master': ['MB0', 'MB1'], 'work': ['W0'], 'bath': ['B1', 'B2'], 'hall': ['H0'], 'kitchen': ['D1', 'D2']}[room]
    return out


QSTAGE = [('still', 'still'), ('re-cut', 'q-recut'), ('recolour', 'code'), ('code', 'code'), ('plate', 'plate'), ('hero', 'hero'),
          ('wheel', 'wheel'), ('group edits', 'edit'), ('topaz', 'upscale')]


def queue_row_cards(q, room):
    """product cards a queue row names by supplier pid (its 'what' and eye_gate.sku text): [(card_id, role)].
    The queue rows carry no card ids, so without this the living-room signature walls (FB91/FB99 rows Q81-Q85)
    had no product in any job once sourcing wrote their cards (loose-ends 2026-12-17). Role: 'reserve' when the
    pid stands after the word 'reserve' in eye_gate.sku, 'fallback' after 'fallback', else 'row'."""
    import re
    sku = str((q.get('eye_gate') or {}).get('sku') or '')
    text = ' '.join([str(q.get('what') or ''), sku])
    pids = set(re.findall(r'\b\d{19}\b', text))
    if not pids:
        return []
    econ = C.economics()
    out = []
    for cid, c in sorted(C.cards().items()):
        m = re.search(r'-p-(\d{19})', str((c.get('supplier') or {}).get('product_url') or ''))
        if not m or m.group(1) not in pids or c.get('status') != 'candidate' or cid not in econ:
            continue
        if not card_fits(c, room if room in CARD_ROOMS else None, None):
            continue
        role = 'row'
        for word in ('reserve', 'fallback'):
            i = sku.lower().find(word)
            if i >= 0 and m.group(1) in sku[i:i + 60]:
                role = word
        out.append((cid, role))
    return out


def add_queue_row(R, q):
    what = (q.get('what') or '').lower()
    model = (q.get('model') or '').lower()
    stage = 'edit'
    for k, v in QSTAGE:
        if k in what or k in model:
            stage = v
            break
    if 'flux' in model:
        stage = 'still'
    if model.startswith('code'):
        stage = 'code'
    style = (q.get('style') or 'all').split(',')[0].strip().replace(' ', '-')
    room = (q.get('room') or 'various').replace(' ', '-')
    import re
    tok = re.split(r'[ /,+(]', (q.get('frame') or '').strip())[0]
    frame = C.norm_frame(tok) or (C.norm_frame(tok[:-1]) if tok.endswith('N') else None) or 'various'
    gstage = {'q-recut': 'edit', 'upscale': 'code', 'code': 'code'}.get(stage, stage)
    st = q.get('status')
    status = {'ready': 'queued-var2', 'partial': 'queued-var2', 'blocked': 'queued-var2 (waiting on its deps)', 'merged': 'merged',
              'proposed': 'proposed (not approved)', 'prompt-stub': 'queued-var2 (prompt stub)', 'placeholder': 'blocked: product'}.get(st, st)
    qty = q.get('qty') or 1
    rec = R.job(style, room, frame, 'q', 'q', q['id'], executor='var2-queue' if gstage != 'code' else 'code', q_id=q['id'],
                q_row=dict(what=q.get('what'), model=q.get('model'), qty=qty, credits=q.get('credits'), status=st, wave=q.get('wave'), depends_on=q.get('depends_on'), blocked_on=q.get('blocked_on')),
                prompt=dict(template=None, file=q.get('prompt_file'), filled=None), inputs=[dict(role=k, **(v if isinstance(v, dict) else {'value': v})) for k, v in (q.get('inputs') or {}).items()],
                mask=q.get('mask'), output=f'see the house ledger key {q.get("ledger_key")}', gates=[q.get('gates')] if q.get('gates') else [],
                approval=dict(waits_on='approved (var2 queue)' if 'proposed' not in str(status) else 'owner approval of the line', reviewed_at='QA per room-wheel / studio-stills'),
                status=status, stage_kind=gstage, model=q.get('model'))
    n = qty if isinstance(qty, int) else 1
    if gstage in ('code',):
        rec['estimated_cost'] = costs('code', 0)
    else:
        c1 = costs(gstage if gstage in CFG['stage_output'] else 'edit', 2)
        rec['estimated_cost'] = dict(google_usd=round(c1['google_usd'] * n, 4), google_usd_with_retakes=round(c1['google_usd_with_retakes'] * n, 4),
                                     var2_credits=q.get('credits') or 0, var2_credits_with_retakes=round((q.get('credits') or 0) * CFG['retake_factor']))
    cards = queue_row_cards(q, room)
    if cards:
        rec['products'] = [dict(card_id=cid, card=C.cards()[cid].get('_path'), role=role) for cid, role in cards]
        if 'product card' in str(q.get('blocked_on') or '') and any(r != 'reserve' for _, r in cards):
            rec['cards_note'] = ('the queue row still says blocked_on ' + repr(q.get('blocked_on')) +
                                 ', but these product cards now exist (candidate, price row): the row can move on its other deps')
    if status.startswith('blocked'):
        rec['blocked'] = dict(reason='product', slot=str(q.get('blocked_on') or q.get('depends_on') or 'see the queue row'), queue_row=q['id'])
    if status == 'merged':
        rec['estimated_cost'] = costs('code', 0)


def write_jobs(path, doc):
    """the header pretty, one job per line (diffable, about half the size of an indented dump)."""
    import json
    p = C.rp(path) if not os.path.isabs(path) else path
    head = {k: v for k, v in doc.items() if k != 'jobs'}
    txt = json.dumps(head, ensure_ascii=False, indent=1)[:-2] + ',\n "jobs": [\n'
    txt += ',\n'.join(json.dumps(j, ensure_ascii=False, separators=(',', ':')) for j in doc['jobs']) + '\n ]\n}\n'
    with open(p + '.tmp', 'w', encoding='utf-8') as f:
        f.write(txt)
    os.replace(p + '.tmp', p)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', default=CFG['jobs_file'])
    ap.add_argument('--md', default='status/render-jobs.md')
    ap.add_argument('--check', action='store_true', help='build and print the summary only, write nothing')
    a = ap.parse_args(argv)
    R, blocked = build()
    import summary
    doc = dict(id='render-jobs-fb101', date=C.TODAY, generator='scripts/render/registry.py',
               rule='FB101 (docs/studio-rules-digest.md): every image job numbered in code; run with scripts/render/gemini_run.py; no image API was called to build this',
               id_format='R-<style>-<room>-<frame>-<stage>-<slot>-<option>', config='scripts/render/config.json',
               approvals=CFG['approvals_file'], ledger=CFG['ledger_file'], cells=R.cells, mask_method=MASK_METHOD, gates=GATES,
               totals=summary.totals(R.jobs), jobs=R.jobs)
    if a.check:
        print(summary.short(doc))
        return 0
    write_jobs(a.out, doc)
    with open(C.rp(a.md), 'w', encoding='utf-8') as f:
        f.write(summary.markdown(doc))
    print(summary.short(doc))
    print('wrote', a.out, 'and', a.md)
    return 0


if __name__ == '__main__':
    sys.exit(main())
