"""fill.py: fills the stage templates in this folder (plate, hero, group_edit, wheel_option, default_on_plate, still, clay) from the
brief/selection scene text, the slot and the product card. Pure text, no network.

The templates keep the wording of the prompts that passed (each file's first line names its source)."""
from __future__ import annotations

import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))


class _Safe(dict):
    def __missing__(self, k):
        return '{' + k + '}'


def template(name: str) -> str:
    with open(os.path.join(HERE, name + '.txt'), encoding='utf-8') as f:
        return '\n'.join(l for l in f.read().splitlines() if not l.startswith('#')).strip()


def fill(_tname: str, **kw) -> str:
    return template(_tname).format_map(_Safe(kw))


def _num(v):
    if isinstance(v, (int, float)):
        return v
    if isinstance(v, list) and v and isinstance(v[-1], (int, float)):
        return v[-1]
    return None


def _fmt(x):
    return ('%g' % round(x, 1)) if isinstance(x, (int, float)) else str(x)


def option_value(card: dict, option) -> dict | None:
    """The option value of the card that the pick's option names ({'color': ...}, {'wood': ...}, {'style': ...} or a
    label). Colour axes first, then any axis (CJ cards keep colours on an axis called 'other'). FB122: the matched
    value carries '_axis', so the hex and the SKU photo come from the option, not from the base card."""
    wants = []
    if isinstance(option, dict):
        wants = [str(v) for k, v in option.items() if v and k in ('color', 'colour')] + \
                [str(v) for k, v in option.items() if v and k not in ('color', 'colour')]
    elif isinstance(option, str):
        wants = [option]
    if not wants or not isinstance(card.get('options'), dict):
        return None
    axes = (card['options'].get('axes') or [])
    axes = sorted(axes, key=lambda ax: 0 if ax.get('id') in ('color', 'colour') else 1)
    for mode in ('exact', 'in-label', 'label-in'):
        for want in wants:
            w = want.lower().strip()
            ws, wf = _slug(w), _slug(w).replace('-', '')
            for ax in axes:
                for v in ax.get('values') or []:
                    keys = [str(v.get(k, '')).lower() for k in ('id', 'label_src', 'label_he') if v.get(k)]
                    if mode == 'exact':
                        hit = any(w == k or ws == _slug(k) for k in keys)
                    elif mode == 'in-label':
                        hit = any(ws and ws in _slug(k) for k in keys)
                    else:  # free text that names the value ('a charcoal tone (4.2)', 'brushed gold only', '(20 x 10)')
                        hit = any(len(_slug(k).replace('-', '')) >= 3 and re.search(r'(^|-)' + re.escape(_slug(k)) + r'($|-)', ws)
                                  or (len(_slug(k)) >= 4 and _slug(k).replace('-', '') == wf) for k in keys)
                    if hit:
                        return dict(v, _axis=ax.get('id'))
    return None


def _slug(s):
    return re.sub(r'[^a-z0-9]+', '-', str(s).lower()).strip('-')


def _sidecar(name):
    p = os.path.join(HERE, '..', '..', '..', 'status', name)
    if not os.path.exists(p):
        return {}
    import json
    with open(p, encoding='utf-8') as f:
        return json.load(f)


_SIDE = {}


def sidecar(name):
    if name not in _SIDE:
        _SIDE[name] = _sidecar(name)
    return _SIDE[name]


def is_base_option(card: dict, ov: dict) -> bool:
    """the option is the card's own colour (the one its dominant_hex was measured on): the in-room SKU, or its label in
    the card name or id."""
    skus = (card.get('options') or {}).get('skus') or []
    if any(s.get('in_room') and ov.get('id') in (s.get('values') or {}).values() for s in skus):
        return True
    lab = _slug(ov.get('label_src') or ov.get('id') or '')
    return bool(lab) and (lab in _slug(card.get('name') or '') or card.get('id', '').endswith('-' + lab))


def option_hex(card: dict, option, ov: dict | None):
    """(hex, source). The option's own hex; else the hex measured on the option's SKU photo
    (status/stills-measured-hex.json); the base card hex only for the base colour; else none (FB122)."""
    meas = sidecar('stills-measured-hex.json').get('entries') or {}
    cols = card.get('colors') or {}
    if ov:
        if ov.get('hex'):
            return ov['hex'], 'option hex'
        m = meas.get(f"{card['id']}|{ov.get('id')}")
        if m:
            return m['hex'], 'measured on the option SKU photo'
        if is_base_option(card, ov) and cols.get('dominant_hex'):
            return cols['dominant_hex'], 'card dominant_hex (the base colour)'
        return None, 'no hex for this option'
    if option and not ov:  # an option the card axes do not name (free text): measured, else none
        m = meas.get(f"{card['id']}|{_slug(next(iter(option.values())) if isinstance(option, dict) else option)}")
        if m:
            return m['hex'], 'measured on the option SKU photo'
        txt = _slug(' '.join(str(v) for v in option.values()) if isinstance(option, dict) else option)
        if cols.get('dominant_hex') and txt and txt in _slug(card.get('name') or ''):
            return cols['dominant_hex'], 'card dominant_hex (the option is the colour in the card name)'
        return None, 'no hex for this option (free text option)'
    if cols.get('dominant_hex'):
        return cols['dominant_hex'], 'card dominant_hex'
    m = meas.get(f"{card['id']}|")
    if m:
        return m['hex'], 'measured on the SKU photo'
    return None, 'no hex on the card'


FLAT = ('textile', 'rug', 'curtain', 'bedding', 'bedspread', 'throw', 'quilt', 'runner', 'towel', 'blind', 'mat', 'sheet', 'pillowcase', 'cushion cover')


def facts(card: dict | None, option=None, slot_name: str = '') -> dict:
    """Product facts for the prompt and the record: name, size, colour, material, texture, lamp."""
    if not card:
        return {}
    dims = card.get('dimensions_cm') or {}
    w, d, h = _num(dims.get('width')), _num(dims.get('depth')), _num(dims.get('height'))
    size = {k: v for k, v in (('width', w), ('depth', d), ('height', h)) if v}
    cat = str(card.get('category') or '') + ' ' + str(card.get('slot') or '')
    flat = any(k in cat for k in FLAT) and w and h and not (d and d > 2 and h > 2)
    if flat and h and h <= 2 and d:  # FB122: a blanket listed as 200 x 230 x 1 is a 200 x 230 textile, not a 1 cm slab
        h = d
    if flat:
        size_words = f'{_fmt(w)} x {_fmt(h)} cm (a flat textile)'
        proportion = ''
    elif w and h:
        size_words = f'{_fmt(w)} cm wide and {_fmt(h)} cm tall' + (f', {_fmt(d)} cm deep' if d and d != w else '')
        ratio = h / w
        proportion = f'about {ratio:.1f} times as tall as it is wide' if ratio >= 1.15 else (
            f'about {1 / ratio:.1f} times as wide as it is tall' if ratio <= 0.87 else 'about as tall as it is wide')
    elif any(size.values()):
        size_words = ', '.join(f'{k} {_fmt(v)} cm' for k, v in size.items())
        proportion = ''
    else:
        size_words, proportion = 'at the size of the default it replaces (the card has no dimensions)', ''
    cols = card.get('colors') or {}
    ov = option_value(card, option)
    alias = shape_for(card['id'], None, option).get('alias')  # a pick that names a value the card spells otherwise
    if alias and not ov:
        ov = option_value(card, {'color': alias})
    hexc, hex_src = option_hex(card, option, ov)
    colour_words = ''
    if ov:
        colour_words = str(ov.get('label_src') or ov.get('id') or '').replace('-', ' ').lower()
    if not colour_words and isinstance(option, dict) and (option.get('color') or option.get('colour')):
        colour_words = str(option.get('color') or option.get('colour')).replace('-', ' ')
    if not colour_words and isinstance(option, dict) and option:
        colour_words = ' '.join(str(v) for v in option.values()).replace('-', ' ')
    shp = shape_for(card['id'], ov, option)
    if shp.get('colour'):
        colour_words = shp['colour']
    if shp.get('hex'):
        hexc, hex_src = shp['hex'], 'stills-shape.json (set by eye from the SKU photo)'
    if not colour_words:
        colour_words = (cols.get('temperature') or 'its card') + ' tone'
    mats = card.get('materials') or []
    material = ', '.join(re.sub(r'\s*\(.*?\)', '', m) for m in mats if isinstance(m, str)) or 'as on the card'
    lighting = card.get('lighting')
    is_lamp = bool(lighting) and lighting not in ('none', 'no') or card.get('category') == 'lighting'
    name = re.sub(r'\s+', ' ', card.get('name') or card['id']).strip()
    if ov and not is_base_option(card, ov):  # FB122: the title names the base colour; keep only the option's
        for ax in card['options'].get('axes') or []:
            if ax.get('id') != ov.get('_axis'):
                continue
            for v in ax.get('values') or []:
                lab = str(v.get('label_src') or v.get('label_he') or '')
                for cand in sorted({lab, ' '.join(lab.split()[:-1]) if len(lab.split()) > 1 else ''}, key=lambda t: (-len(t), t)):  # FB132: a set iterated by hash order made the name differ run to run
                    if len(cand) > 2 and v.get('id') != ov.get('id'):
                        name = re.sub(r'(?i),?\s*\b' + re.escape(cand) + r'\b', '', name).strip(' ,')
        name = re.sub(r'\s+', ' ', re.sub(r"''|\"\"|\(\s*\)", ' ', name)).strip(' ,')  # FB132: no empty quotes left by a removed label
    return dict(card_id=card['id'], card=card.get('_path'), name=name, size_cm=size, size_words=size_words,
                proportion=proportion, hex=hexc, hex_src=hex_src, colour_words=colour_words, material=material,
                texture=card.get('texture') or '', finish=card.get('finish') or '', lamp=is_lamp,
                placement=card.get('placement'), option=option, option_value=(ov or {}).get('id'),
                category=str(card.get('category') or ''), slot=str(card.get('slot') or ''), shape=shp)


def shape_for(card_id: str, ov, option) -> dict:
    """the per-card override of status/stills-shape.json (studio-stills 8): shape, not, unit, staging, colour, hex.
    A key '<card_id>|<option value id>' wins over '<card_id>'."""
    d = sidecar('stills-shape.json').get('cards') or {}
    out = dict(d.get(card_id) or {})
    txt = _slug(' '.join(str(v) for v in option.values()) if isinstance(option, dict) else option) if option else ''
    for k in ([f'{card_id}|{txt}'] if txt else []) + ([f"{card_id}|{ov.get('id')}"] if ov else []):
        if d.get(k):
            out.update(d[k])
    return out


def product_line(slot_name: str, box, f: dict, still_idx: int | None) -> str:
    where = f'(x {box[0]:.3f}-{box[1]:.3f}, y {box[2]:.3f}-{box[3]:.3f})' if box else '(at its slot; the box of image 3)'
    if f.get('line'):  # a text-only item (FB43 rug placeholder): no card, no still
        return f'- {slot_name} {where}: {f["line"]};'
    ref = f', exactly as in image {still_idx}' if still_idx else ''
    lit = '; switched on at 50%, warm light only, soft pools where the brief puts them' if f.get('lamp') else ''
    return (f'- {slot_name} {where}: {f["name"]}, {f["size_words"]}, {f["material"]}, {f["colour_words"]} '
            f'{_hx(f)}{ref}{lit};')


def plate(ctx: dict) -> str:
    return fill('plate', **ctx)


def hero(ctx: dict, items: list) -> str:
    """items: [(slot_name, box, facts, still_image_index or None)]"""
    stills = [(it[0], it[3]) for it in items if it[3]]
    stills_line = ''
    if stills:
        a, b = stills[0][1], stills[-1][1]
        rng = f'Image {a}' if a == b else f'Images {a} to {b}'
        stills_line = f' {rng} are our own studio photos of: ' + ', '.join(f'{s} (image {i})' for s, i in stills) + '.'
    lines = '\n'.join(product_line(*it) for it in items) or '- (no product with a card in this frame yet)'
    return fill('hero', stills_line=stills_line, product_lines=lines, **ctx)


def group_edit(ctx: dict, items: list) -> str:
    """items: [(slot_name, box_in_crop, facts, ref_image_index or None)]"""
    refs = [it for it in items if it[3]]
    refs_line = (' ' + ', '.join(f'Image {it[3]}' for it in refs) +
                 (' is' if len(refs) == 1 else ' are') + ' our own studio photo' + ('' if len(refs) == 1 else 's') +
                 ' of ' + ', '.join(it[0] for it in refs) + '; use them only as the shape and colour reference.') if refs else ''
    out = []
    for i, (sn, box, f, ri) in enumerate(items, 1):
        where = f' at x {box[0]:.2f}-{box[1]:.2f}, y {box[2]:.2f}-{box[3]:.2f} of the crop' if box else ''
        ref = f' (image {ri})' if ri else ''
        out.append(f'{i}. The {sn}{where}: make it exactly {f["name"]}{ref}: {f["size_words"]}'
                   + (f', {f["proportion"]}' if f.get('proportion') else '') +
                   f', {f["material"]}' + (f', {f["texture"]}' if f.get('texture') else '') +
                   f', {f["colour_words"]}{_hx(f)}. Same place, true to its size.'
                   + (' Switched on, its glow where the brief puts it.' if f.get('lamp') else ''))
    ctx = dict(dict(verb='change', shadow_side=SHADOW_DEFAULT, fixed_line='', nothing_else=NOTHING_ELSE), **ctx)
    return fill('group_edit', refs_line=refs_line, n=len(items), edit_lines='\n'.join(out), **ctx)


SURFACE = {'floor': 'the floor', 'wall': 'the wall', 'window': 'the window reveal', 'ceiling': 'the ceiling',
           'surface': 'the surface it stands on', 'bed': 'the bed'}


def wheel_option(default_f: dict, opt_f: dict, slot: dict, frame: dict | None = None) -> str:
    """FB132: frame (optional) = {'shadow_side', 'fixed_words', 'share_h'}: the frame facts the run list measures.
    Without it (registry.py) every new line falls back to a safe generic sentence, so no placeholder is left."""
    frame = frame or {}
    surface = slot.get('placement_detail') or SURFACE.get(slot.get('placement') or opt_f.get('placement') or '', 'the surface it stands on')
    surface = surface if surface.startswith('the ') else 'the ' + surface
    dh = (default_f.get('size_cm') or {}).get('height')
    oh = (opt_f.get('size_cm') or {}).get('height')
    size_ratio = f', about {oh / dh:.2f} times the height of the old one' if dh and oh and abs(oh / dh - 1) > 0.05 else ''
    share_line = f'; from its lowest to its highest point it is {frame["share_h"]} of the height of image 1' if frame.get('share_h') else ''
    lamp = ' Switched on, with its glow where the old one had it; the soft warm light on the wall below each lamp exactly as it is.' if opt_f.get('lamp') else ''
    branch = ' Keep the same branch.' if 'vase' in (slot.get('id') or '') and frame.get('branch') else ''
    return fill('wheel_option',
                default_words=f'{short_name(default_f) if default_f else "default product"}' + (f' ({default_f.get("colour_words", "")})' if default_f.get('colour_words') else ''),
                default_short=short_name(default_f) if default_f else 'old one',
                product_words=f'{clean_name(opt_f)} ({opt_f["colour_words"]})',
                count_words=count_words(opt_f),
                size_words=opt_f['size_words'] + (f', {opt_f["proportion"]}' if opt_f.get('proportion') else ''),
                material=latin(pick_alt(opt_f['material'], opt_f)) or 'as on the card', colour_words=opt_f["colour_words"] + (f', {opt_f["hex"]}' if opt_f.get('hex') else ''),
                not_line=(' It is not ' + opt_f['shape']['not'].rstrip('. ') + '.') if (opt_f.get('shape') or {}).get('not') else '',
                size_ratio=size_ratio, share_line=share_line, unit_line=unit_line(opt_f), empty_line=empty_line(opt_f),
                surface=surface, shadow_side=frame.get('shadow_side') or SHADOW_DEFAULT,
                lamp_line=lamp, branch_line=branch, fixed_line=fixed_line(frame.get('fixed_words'), slot.get('id') or ''),
                nothing_else=nothing_else(opt_f))


def default_on_plate(f: dict, frame: dict, ref_idx: int | None, n_refs: int) -> str:
    """FB132: one default product added to the plate crop (the FB128/FB130 chain). frame = {'placement_words',
    'share_h', 'share_w', 'shadow_side', 'light_words', 'fixed_words'}."""
    refs_line = ''
    if n_refs == 1:
        refs_line = ' Image 2 is our own studio photo of the product, a shape and colour reference only.'
    elif n_refs > 1:
        refs_line = f' Images 2 to {n_refs + 1} are our own studio photos, shape and colour references only.'
    lamp = (' It is switched on at 50%: warm 2700 K light inside the shade and a soft warm pool on the wall or surface just around it, no beam, no hard edge.'
            if f.get('lamp') else '')
    tex = f', {f["texture"]}' if f.get('texture') else ''
    return fill('default_on_plate', refs_line=refs_line, count_words=count_words(f), product_words=clean_name(f),
                ref_words=(f', the product in image {ref_idx}' if ref_idx else ''), size_words=f['size_words'],
                proportion_words=(f', {f["proportion"]}' if f.get('proportion') else ''), material=latin(pick_alt(f['material'], f)) or 'as on the card',
                texture_words=(', ' + latin(pick_alt(f['texture'], f))) if latin(f.get('texture') or '') else '', colour_words=f['colour_words'] + _hx(f),
                placement_words=frame.get('placement_words') or 'In its place in the room, as the clay box shows.',
                true_size_line=true_size_line(frame),
                unit_line=unit_line(f), empty_line=empty_line(f), lamp_line=lamp,
                light_words=frame.get('light_words') or 'the daylight of image 1', shadow_side=frame.get('shadow_side') or SHADOW_DEFAULT,
                fixed_line=fixed_line(frame.get('fixed_words'), f.get('slot') or ''), nothing_else=nothing_else(f))


def true_size_line(frame: dict) -> str:
    """the share of image 1 only where the clay box is the card's own size (size_src 'card ...'), else the card cm alone"""
    h, w = frame.get('share_h'), frame.get('share_w')
    if h:
        return f'True size: from its lowest to its highest point it is {h} of the height of image 1{w or ""}; draw it exactly that size, not larger and not smaller.'
    if w:
        pc = re.search(r'(\d+)%', w).group(1)
        return f'True size: from end to end it is about {pc}% of the width of image 1; draw it exactly that size, not larger and not smaller.'
    return 'True size: exactly its card size in centimetres against the furniture of image 1, not larger and not smaller.'


SHADOW_DEFAULT = 'away from the window light'
NOTHING_ELSE = 'no extra plant, flower, book, magazine, toy, towel, blanket, cushion, candle, vase, tray or lamp'
CONTAINERS = ('basket', 'tray', 'bowl', 'box', 'boxes', 'bin', 'storage', 'holder', 'caddy', 'crate', 'dish', 'organizer', 'organiser', 'planter', 'pot', 'umbrella')


def clean_name(f: dict) -> str:
    """the product in plain words: the stills-shape name, else the card name without supplier tags, alternatives
    ("walnut or beech"), non-Latin script or marketing tails (FB132: the K-boy/K-girl walnut pen cup; Korean text)."""
    sh = f.get('shape') or {}
    n = sh.get('name') or f.get('name') or f.get('card_id') or 'the product'
    n = re.sub(r'\((?:[^()]*\b(?:CJ|AliExpress|AE|listing|supplier)\b[^()]*)\)', '', n)
    n = re.sub(r'[^\x00-\x7F]+', '', n)
    n = pick_alt(n, f)
    parts = [p.strip() for p in n.split(',') if p.strip()]
    n = ', '.join(parts[:3]) if parts else n
    n = re.sub(r'\s+', ' ', n).strip(' ,;-') or 'the product'
    if len(n) > 72 and not sh.get('name'):  # a marketplace title: the slot noun and the material say it better
        noun = (f.get('slot') or 'product').replace('-', ' ')
        mat = latin(pick_alt(f.get('material') or '', f)).split(',')[0].strip().lower()
        n = f'{noun} in {mat}' if mat and mat != 'as on the card' else ' '.join(n.split()[:9])
    return n


def short_name(f: dict) -> str:
    return re.sub(r'\s*\([^)]*\)', '', clean_name(f)).split(',')[0].strip() or 'old one'


def latin(text: str) -> str:
    """drop the parts of a card field that are not in English (Hebrew notes, Korean or Chinese supplier text)"""
    if not text:
        return text
    parts = [x.strip() for x in re.split(r'[,;]', text)]
    return ', '.join(x for x in parts if x and not re.search(r'[^\x00-\x7F]', x))


def _opt_words(f):
    w = ' '.join(str(v) for v in ((f.get('option') or {}).values() if isinstance(f.get('option'), dict) else [f.get('option') or '']))
    return {x for x in re.findall(r'[a-z]{3,}', (w + ' ' + (f.get('option_value') or '') + ' ' + (f.get('colour_words') or '')).lower())}


def pick_alt(text: str, f: dict) -> str:
    """'solid black walnut or solid beech' -> 'solid beech' when the sold option is beech; an alternative that names
    no option word keeps its first part. Only 'A or B' inside one clause is touched."""
    if not text or ' or ' not in text:
        return text
    want = _opt_words(f)

    def one(m):
        a, b = m.group(1), m.group(2)
        wa, wb = set(re.findall(r'[a-z]{3,}', a.lower())), set(re.findall(r'[a-z]{3,}', b.lower()))
        if want & wb and not want & wa:
            return b
        return a
    return re.sub(r'([^,;()]+?) or ([^,;()]+)', one, text)


NUM = {'2': 'two', '3': 'three', '4': 'four', '5': 'five', '6': 'six', '7': 'seven', '8': 'eight'}


def piece_count(f: dict):
    """(n, noun) of the sold unit from the stills-shape unit, the card name or the size words, else (None, None)."""
    sh = f.get('shape') or {}
    txt = ' '.join(str(x) for x in (sh.get('unit'), f.get('name'), f.get('card_id'))).lower()
    m = re.search(r'set[ -]?of[ -]?(\d)|(\d)\s*(?:pcs|pieces|-piece|piece)\b|(\d)\s+(?:brass |wooden |wood |oak |black |white )?(pegs|hooks|knobs|panels|candles|candle holders|boxes|baskets|plates|bowls|cups|mugs|jars)\b|\b(\d)\s*-?\s*(pegs|hooks)\b', txt)
    if m:
        n = next(g for g in m.groups()[:3] + (m.group(5),) if g)
        noun = m.group(4) or m.group(6) or 'pieces'
        return int(n), noun
    if re.search(r'\bpair\b|set ?of ?2\b|set2\b|\b2 ?pcs\b', txt):
        return 2, 'pieces'
    return None, None


def count_words(f: dict) -> str:
    n, noun = piece_count(f)
    if n and n > 1:
        return f'a set of exactly {NUM.get(str(n), n)} {noun} (count them: {n}, no more, no fewer):'
    return 'one'


def unit_line(f: dict) -> str:
    n, noun = piece_count(f)
    return f'Exactly {n} {noun}, as sold: count them. ' if n and n > 1 else ''


def is_container(f: dict) -> bool:
    t = ' '.join(str(x) for x in (f.get('slot'), f.get('category'), f.get('card_id'))).lower()
    return any(re.search(r'\b' + w + r'\b', t) for w in CONTAINERS) and not f.get('lamp') and 'vase' not in t


def empty_line(f: dict) -> str:
    return ('It is sold empty and shown empty: nothing inside it or on it (no towels, toys, teddy, ball, blanket, books, '
            'plants or props). ') if is_container(f) else ''


def nothing_else(f: dict) -> str:
    return NOTHING_ELSE + (', and nothing inside the ' + (f.get('slot') or 'product').replace('-', ' ') if is_container(f) else '')


BED_TEXTILES = ('bedding', 'bedspread', 'throw', 'pillowcases', 'pillowcase', 'cushions', 'bench-throw', 'quilt')


def fixed_line(words, slot: str = '') -> str:
    if not words:
        return ''
    tail = ('; where the bedding meets the bed frame, the frame stays in front: the footboard and the rails are never covered, lowered or redrawn'
            if slot in BED_TEXTILES and 'bed' in words else '')
    return (f' The fixed furniture ({words}) is part of the room: it stays exactly as in image 1, never redrawn, moved, '
            f'lowered or covered{tail}.')


def _hx(f):
    return f' ({f["hex"]})' if f.get('hex') else ''


# FB122 (QA 2026-12-18): staging by kind (studio-stills 1 and spec 2.3). Folded textiles never lie flat as a slab or
# stand up as a panel, and no bed or mattress is drawn: a bedding set is a stepped folded stack.
STAGING = [
    (('shower-curtain',), 'The shower curtain is shown folded as sold: a neat folded stack about a third of its width, on the floor of the backdrop, the top hem with its eyelets or hooks facing the camera; not hung, no rod, no wire, no rings running out of the frame, no floor line. '),
    (('bedding',), 'Shown folded as sold, never on a bed: a neat stepped stack on the floor of the backdrop, the folded duvet cover at the bottom, then the folded sheet, then the pillowcases on top, each layer set back 3 to 5 cm so every piece shows; no bed, no mattress, no headboard, no pillows inside. '),
    (('pillowcase', 'pillowcases'), 'Shown as flat empty covers, folded once and stacked, on the floor of the backdrop; not pillows, nothing inside, no bed. '),
    (('throw', 'bedspread', 'bench-throw', 'sofa-cover'), 'The blanket is shown folded as sold: folded into a soft rectangle in several layers so the folded edges and the layers show, one top corner folded back, lying on the floor of the backdrop; not laid flat as one sheet, not a mattress or a pad, not stood up as a panel, no bed, no sofa. '),
    (('bath-towels', 'hand-towel', 'tea-towel'), 'The towel is shown folded as sold: folded in thirds and stacked, the whole towel well inside the frame with empty backdrop around it; not hung, not cropped by the frame. '),
    (('curtains', 'roman-blind'), 'Textiles are shown folded neatly as sold, in a clean pile on the floor of the backdrop, the heading tape facing the camera. '),
]


def staging(f: dict) -> str:
    sh = f.get('shape') or {}
    if sh.get('staging'):
        return sh['staging'].rstrip() + ' '
    slot, cat = f.get('slot') or '', f.get('category') or ''
    for words, line in STAGING:
        if slot in words or cat in words:
            return line
    return {'wall': 'It is shown upright against the backdrop wall. ', 'ceiling': 'It hangs from above on its cord, the whole cord not shown. ',
            'window': 'Textiles are shown folded neatly as sold, in a clean pile on the floor of the backdrop. '}.get(f.get('placement'), 'It stands on the floor of the backdrop. ')


def unit_of(f: dict) -> str:
    sh = f.get('shape') or {}
    if sh.get('unit'):
        return sh['unit']
    n = (f.get('name') or '').lower() + ' ' + (f.get('card_id') or '')
    if re.search(r'\bset ?of ?3\b|set3\b|\b3 ?pcs\b|\btrio\b|three-piece', n):
        return 'a set of three (exactly three pieces, no more)'
    if re.search(r'\bpair\b|set ?of ?2\b|set2\b|\b2 ?pcs\b', n):
        return 'a pair (exactly two pieces)'
    return 'one product (a single piece)'


def still(f: dict, unit: str | None = None) -> str:
    sh = f.get('shape') or {}
    shape = (sh['size'].rstrip('. ') if sh.get('size') else f'{f["size_words"]}' + (f', {f["proportion"]}' if f.get('proportion') else '')) + '. '
    if sh.get('shape'):
        shape = sh['shape'].rstrip('. ') + '. ' + shape
    if sh.get('not'):
        shape += 'It is not ' + sh['not'].rstrip('. ') + '. '
    lit = 'The lamp is switched on and glows a warm 2700 K from within; the light stays inside the shade and does not light the backdrop around it. ' if (f.get('lamp') or sh.get('lit')) and not sh.get('unlit') else ''
    if sh.get('unlit'):
        lit = 'The lamp is switched off. '
    return fill('still', unit=unit or unit_of(f), name=clean_name(f), shape_words=shape,
                material_words=f'Material: {latin(pick_alt(f["material"], f)) or "as described"}. ', texture_words=(f'Texture: {latin(pick_alt(f["texture"], f))}. ' if latin(f.get('texture') or '') else ''),
                colour_words=f['colour_words'], hex=_hx(f),
                unit_note=(' ' + sh['unit_note'].rstrip('. ') + '.') if sh.get('unit_note') else '',
                count_line=(' ' + unit_line(f).strip()) if unit_line(f) else '', empty_line=(' ' + empty_line(f).strip()) if empty_line(f) else '',
                placement_words=staging(f), lit=lit)


def clay(ctx: dict) -> str:
    return fill('clay', **ctx)


def fixed_on_plate(ph: dict, slot: str, frame: dict, pair: bool = False) -> str:
    """FB145: an 'as in the room, coming soon' placeholder added to the plate crop from the designer's words only (no reference
    image). ph = the selection's placeholder (spec_en, cm, lit, plant, avoid); frame = {'placement_words', 'share_h', 'shadow_side',
    'light_words', 'fixed_words', 'pot'}."""
    item = latin(ph.get('spec_en') or '').strip().rstrip('.')
    plant = latin(re.sub(r'\s*\(filler, not sold\)', '', ph.get('plant') or '')).strip()
    h = frame.get('share_h')
    if h and plant:
        size = f'True size: the pot, from its base to its rim, is {h} of the height of image 1; draw it exactly that size, not larger and not smaller.'
    elif h:
        size = f'True size: from its lowest to its highest point it is {h} of the height of image 1; draw it exactly that size, not larger and not smaller.'
    else:
        size = 'True size: exactly the centimetres given, against the furniture of image 1, not larger and not smaller.'
    lamp = (' It is switched on at 50%: warm 2700 K light inside the shade or the glass and a soft warm pool on the wall or surface just around it, '
            'no beam, no hard edge, and the bulb is not visible.' if ph.get('lit') else '')
    av = latin(ph.get('avoid') or '').strip()
    ne = NOTHING_ELSE
    if plant:
        ne = ne.replace('no extra plant, ', 'no other plant, ')
    if ph.get('lit'):
        ne = ne.replace(' or lamp', ' or other lamp')
    if pair:
        item = 'a matching pair of exactly two identical lamps, one in each place (count them: 2), each ' + item
    return fill('fixed_on_plate', count_words='', item_words=item, placement_words=frame.get('placement_words') or 'In its place in the room, as the clay box shows.',
                true_size_line=size, plant_line=(f' The pot holds {plant}; the plant is part of the room, not a product.' if plant else ''),
                lamp_line=lamp, light_words=frame.get('light_words') or 'the daylight of image 1', shadow_side=frame.get('shadow_side') or SHADOW_DEFAULT,
                fixed_line=fixed_line(frame.get('fixed_words'), slot), avoid_line=(f' Not {av}.' if av else ''), nothing_else=ne)
