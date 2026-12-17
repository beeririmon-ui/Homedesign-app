"""fill.py: fills the stage templates in this folder (plate, hero, group_edit, wheel_option, still, clay) from the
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
    """The colour value of the card's options matching the pick's option ({'color': ...} or a label)."""
    want = None
    if isinstance(option, dict):
        want = option.get('color') or option.get('colour')
    elif isinstance(option, str):
        want = option
    if not want:
        return None
    w = str(want).lower().strip()
    for ax in ((card.get('options') or {}).get('axes') or []) if isinstance(card.get('options'), dict) else []:
        if ax.get('id') not in ('color', 'colour'):
            continue
        for v in ax.get('values') or []:
            keys = [str(v.get(k, '')).lower() for k in ('id', 'label_src', 'label_he')]
            if any(w == k or (w and w in k) for k in keys if k):
                return v
    return None


FLAT = ('textile', 'rug', 'curtain', 'bedding', 'bedspread', 'throw', 'quilt', 'runner', 'towel', 'blind', 'mat', 'sheet', 'pillowcase', 'cushion cover')


def facts(card: dict | None, option=None, slot_name: str = '') -> dict:
    """Product facts for the prompt and the record: name, size, colour, material, texture, lamp."""
    if not card:
        return {}
    dims = card.get('dimensions_cm') or {}
    w, d, h = _num(dims.get('width')), _num(dims.get('depth')), _num(dims.get('height'))
    size = {k: v for k, v in (('width', w), ('depth', d), ('height', h)) if v}
    cat = str(card.get('category') or '') + ' ' + str(card.get('slot') or '')
    flat = any(k in cat for k in FLAT) and not d and w and h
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
    hexc = (ov or {}).get('hex') or cols.get('dominant_hex') or 'no hex on the card'
    colour_words = ''
    if ov:
        colour_words = str(ov.get('label_src') or ov.get('id') or '').replace('-', ' ').lower()
    if not colour_words and isinstance(option, dict) and option.get('color'):
        colour_words = str(option['color']).replace('-', ' ')
    if not colour_words:
        colour_words = (cols.get('temperature') or 'its card') + ' tone'
    mats = card.get('materials') or []
    material = ', '.join(re.sub(r'\s*\(.*?\)', '', m) for m in mats if isinstance(m, str)) or 'as on the card'
    lighting = card.get('lighting')
    is_lamp = bool(lighting) and lighting not in ('none', 'no') or card.get('category') == 'lighting'
    name = re.sub(r'\s+', ' ', card.get('name') or card['id']).strip()
    return dict(card_id=card['id'], card=card.get('_path'), name=name, size_cm=size, size_words=size_words,
                proportion=proportion, hex=hexc, colour_words=colour_words, material=material,
                texture=card.get('texture') or '', finish=card.get('finish') or '', lamp=is_lamp,
                placement=card.get('placement'), option=option)


def product_line(slot_name: str, box, f: dict, still_idx: int | None) -> str:
    where = f'(x {box[0]:.3f}-{box[1]:.3f}, y {box[2]:.3f}-{box[3]:.3f})' if box else '(at its slot; the box of image 3)'
    if f.get('line'):  # a text-only item (FB43 rug placeholder): no card, no still
        return f'- {slot_name} {where}: {f["line"]};'
    ref = f', exactly as in image {still_idx}' if still_idx else ''
    lit = '; switched on at 50%, warm light only, soft pools where the brief puts them' if f.get('lamp') else ''
    return (f'- {slot_name} {where}: {f["name"]}, {f["size_words"]}, {f["material"]}, {f["colour_words"]} '
            f'({f["hex"]}){ref}{lit};')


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
                   f', {f["colour_words"]} ({f["hex"]}). Same place, true to its size.'
                   + (' Switched on, its glow where the brief puts it.' if f.get('lamp') else ''))
    return fill('group_edit', refs_line=refs_line, n=len(items), edit_lines='\n'.join(out), **ctx)


SURFACE = {'floor': 'the floor', 'wall': 'the wall', 'window': 'the window reveal', 'ceiling': 'the ceiling',
           'surface': 'the surface it stands on', 'bed': 'the bed'}


def wheel_option(default_f: dict, opt_f: dict, slot: dict) -> str:
    surface = slot.get('placement_detail') or SURFACE.get(slot.get('placement') or opt_f.get('placement') or '', 'the surface it stands on')
    surface = surface if surface.startswith('the ') else 'the ' + surface
    dh = (default_f.get('size_cm') or {}).get('height')
    oh = (opt_f.get('size_cm') or {}).get('height')
    size_ratio = f', about {oh / dh:.2f} times its height' if dh and oh and abs(oh / dh - 1) > 0.05 else ''
    lamp = ' Switched on, with its glow where the old one had it; the soft warm light on the wall below each lamp exactly as it is.' if opt_f.get('lamp') else ''
    branch = ' Keep the same branch.' if 'vase' in (slot.get('id') or '') else ''
    return fill('wheel_option',
                default_words=f'{default_f.get("name", "default product")} ({default_f.get("colour_words", "")})',
                default_short=(default_f.get('name') or 'old one').split(',')[0],
                product_words=f'{opt_f["name"]} ({opt_f["colour_words"]})',
                size_words=opt_f['size_words'] + (f', {opt_f["proportion"]}' if opt_f.get('proportion') else ''),
                material=opt_f['material'], colour_words=f'{opt_f["colour_words"]}, {opt_f["hex"]}',
                not_line='', size_ratio=size_ratio, surface=surface, lamp_line=lamp, branch_line=branch)


def still(f: dict, unit: str = 'one product') -> str:
    shape = f'{f["size_words"]}' + (f', {f["proportion"]}' if f.get('proportion') else '') + '. '
    lit = 'The lamp is switched on and glows a warm 2700 K from within; the light stays inside the shade and does not light the backdrop around it. ' if f.get('lamp') else ''
    place = {'wall': 'It is shown upright against the backdrop wall. ', 'ceiling': 'It hangs from above on its cord, the whole cord not shown. ',
             'window': 'Textiles are shown folded neatly as sold, in a clean pile on the floor of the backdrop. '}.get(f.get('placement'), 'It stands on the floor of the backdrop. ')
    return fill('still', unit=unit, name=f['name'], shape_words=shape,
                material_words=f'Material: {f["material"]}. ', texture_words=(f'Texture: {f["texture"]}. ' if f.get('texture') else ''),
                colour_words=f['colour_words'], hex=f['hex'] or 'card colour',
                unit_note='', placement_words=place, lit=lit)


def clay(ctx: dict) -> str:
    return fill('clay', **ctx)
