"""prompt.py: the text that goes with a visitor's photo (FB134, FB137). Pure text, no network.

The words are the designer's: the fixed prompt is read from docs/specs/design-your-room-r1-prompt.md section 3 at run time (its
sha is kept with every job), and the phrases below are that section's tables. test_pilot.py checks that each one is still
in the document, so a change there cannot be missed here.

What the document does not have yet is a photo things have to leave (FB137). TAKE_OUT, CLEAN and ONE_PASS are this file's
own draft, marked so in every job until master-designer passes it.
"""
from __future__ import annotations

import hashlib
import os
import re

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DOC = os.path.join(REPO, 'docs', 'specs', 'design-your-room-r1-prompt.md')

PLACE = {
    'floor': 'It stands on the floor, its base or all its feet on the filled magenta shape, no nearer to the camera and no farther away. That shape shows only how far into the room it stands, not how wide it is: from side to side it stays between the two upright sides of its outline, its middle on the middle of its outline',
    'wall': 'It hangs flat on the wall, parallel to it, inside the outline',
    'surface': "It stands on the {table}, its bottom on the outline's lower edge",
    'hang': "It hangs from the ceiling by its own cord, straight up from the outline's top; where the photograph ends, the cord leaves the picture",
    'cushions': 'It stands on the seat at the {left/right} end of the sofa, leaning on the backrest, filled and soft, its lower edge pressed a little into the seat. Every cushion fits whole inside its own outline, also its four corners: no corner and no side crosses the line, and right outside the line the sofa and the wall behind it are seen',
    'throw': 'It is folded lengthwise and laid over the {left/right} end of the sofa and down its front, inside the outline, in a few loose natural folds; it does not reach the floor',
}
EXTRA = {
    'cushions': 'Its studio photo shows the empty flat cover; here the same cover is on a cushion',
    'throw': 'Its studio photo shows it folded in a stack; here the same blanket is in use, the same weave, edge and fringe',
    'art': 'A thin plain {frame} frame, 1 cm wide, around a blank warm-white sheet. Nothing is drawn on the sheet',
    'art-row': '{units} equal frames in one row, 6 cm apart',
    'lamp': 'It is switched on: the shade glows evenly, warm, {kelvin} K. In daylight this is a gentle glow, with only a faint warm light on the wall right behind the shade. That glow and that faint light are the one exception to the light rules below (only the light of image 1, no glow around a product); a light rim, a pale outline or a cut-out edge is wrong on the lamp too. Unlike the other products it throws no shadow of itself on the wall: no dark shape of the lamp beside it and no shadow with a sharp edge, only a thin soft one where it touches the floor or the table. No cable, plug or switch of it is seen on its stand, on the wall or on the floor; those already in image 1 stay',
    'basket': 'Empty, as sold',
    'vase': 'Empty: no branch, no flower',
    'candles': 'With one plain cream candle, not lit',
}
# the document's 10.1: where and how wide, in shares of image 1 as it is sent (one decimal always). After the placement
NUMBERS = {
    'cushion': 'Corner to corner it is {w}% of the width of image 1.',
    'cushions': 'Corner to corner the left one is {w1}% of the width of image 1 and the right one {w2}%.',
    'floor': 'The middle of its foot is {x}% from the left edge of image 1, and its top is {y}% from the top edge.',
    'floor, foot hidden': 'Its top is {y}% from the top edge of image 1.',
}
LIGHT = {
    'side': 'The daylight comes from the {left}: each product is lighter on its {left} side and its shadow falls to the {right}, as soft as the shadows already in the photograph.',
    'back': 'The window is behind the products: their side toward the camera is in soft shade, and their shadows fall toward the camera.',
    'front': "The light comes from the camera's side: the products are evenly lit, and their shadows fall behind them.",
    'unknown': 'The light has no clear direction: only a small soft shadow under each product.',
}
ROOM = {
    'busy': 'The room is full of everyday things. Every one that is not listed as leaving stays, where it is and as it is: clothes, toys, cables, papers. The products stand among them; they do not replace them.',
    'dark': 'The photograph is dark, and it stays as dark. The products are as dim as the things beside them, with little colour and soft edges.',
    'dark-lamp': 'Only the new lamp gives light: its shade glows, and a small pool of warm light falls on the wall and floor right beside it.',
    'angle': 'The wall runs away from the camera at an angle: the products follow it, as their outlines do.',
}
FRAME = {'warm-modern': 'walnut', 'modern-country': 'walnut', 'nordic': 'black', 'japandi': 'black', 'boho': 'light oak', 'mediterranean': 'light oak'}
DARK, TOO_DARK = 35, 20
AGAIN = {'size': 'Item {k} came out {ratio} times its size: it must end at its outline', 'room': 'The {thing} changed: it stays exactly as in image 1'}

# ---------- this file's own draft (FB137): what leaves the photo ----------
OUT_GUIDE = 'Cyan stripes cover the things that leave the room.'
TAKE_OUT = """THE THINGS THAT LEAVE. Take these {m} things out of image 1, each one covered with cyan stripes in image 2:
{outs}
Each one leaves whole, also where the stripes miss a thin part of it (a foot, a cord, a chain, a fringe, a stem), and with all that belongs to it: what is in it, its shadow on the floor, the wall and the furniture, its reflection in glass, a mirror or a polished surface, and the light it gives. What it lies on, stands on or leans against stays whole, also where the stripes cover a part of it, unless it is in this list too.
In its place the room goes on as it must be there: the wall with its own texture and its skirting, the floorboards or tiles in the same direction with their joints running on, the rug in the same weave, the window and its curtain, the table top, the furniture behind it whole. The part of a sofa, a bed or a chair that was under a cushion or a blanket has the same fabric or wood as the part beside it, with its own seams and without a dent. The sunlight and the shadows of the things that stay run on across the place, with the same softness and the same grain as around it. A thing that stays and stands in front of a leaving one keeps its place and its edge.
No blur, no smooth patch, no stain, no darker spot, no outline and no shadow without its thing is left, and nothing new comes in its place{but}. A thing without cyan stripes stays, also when it looks alike or stands beside it."""
AGAIN_OUT = 'The {thing} is still partly there: it must be gone completely, with its shadow, and the wall, the floor or the furniture behind it goes on in its place'
CLEAN = """Image 1 is a photograph of a real room, taken with a phone. It is the picture to edit. Keep its exact framing, camera, perspective and size: do not zoom, crop, widen or re-frame it.

Image 2 is a guide drawn over the same photograph. {guide} The guide is only a map: nothing drawn on it is copied. The result has no stripe and no tinted patch; where image 2 shows stripes, the result shows the room itself.

{take_out}

THE ROOM. Everything else in image 1 stays exactly as it is, also what is not pretty: the walls and the marks on them, sockets, cables, the floor, the windows and the view, curtains, rugs, doors, all the other furniture and everything that lies on it or on the floor. Do not tidy, clean, repaint, straighten, brighten or improve the room. Nothing else is moved or removed, and nothing is added.

{room_lines}
No people, animals, text or logo are added."""
# the document's sentence -> the same sentence when things leave in the same pass
ONE_PASS = [
    ('The guide is only a map: nothing drawn on it is copied. The result has no magenta line, no number in a circle and no tinted patch; where image 2 shows one of them, the result shows the room itself or the product.',
     OUT_GUIDE + ' Where an outline lies over stripes, the striped thing leaves and the product of that outline stands there instead. The guide is only a map: nothing drawn on it is copied. The result has no magenta line, no number in a circle, no cyan stripe and no tinted patch; where image 2 shows one of them, the result shows the room itself or the product.'),
    ('Nothing is moved or removed to make space.', 'Nothing is moved or removed but the things listed as leaving. A product is never the old thing in another colour: it has the shape of its own studio photo and the size of its outline, and where the old thing reached past that outline the room behind it is seen.'),
]


def sha(s):
    return hashlib.sha256(s.encode() if isinstance(s, str) else s).hexdigest()[:16]


def document(path=DOC):
    """(the fixed prompt of section 3, its paragraphs joined to one line each; the whole document)"""
    with open(path, encoding='utf-8') as f:
        doc = f.read()
    m = re.search(r'^## 3\..*?^```\n(.*?)^```', doc, re.S | re.M)
    if not m:
        raise SystemExit('the fixed prompt is not where it was in ' + os.path.relpath(path, REPO))
    raw = m.group(1).rstrip()
    lines, out = raw.split('\n'), []
    for line in lines:
        s = line.strip()
        fresh = not s or s.startswith('{') or re.match(r'Image \d|Images \d|No people', s) or not out or out[-1] == '' or re.fullmatch(r'\{[^}]*\}', out[-1])
        if fresh:
            out.append(s)
        else:
            out[-1] += ' ' + s
    t = '\n'.join(out)
    need = ['{last}', '{n}', '{for each item}', '{end}', '{light_line}', '{room_lines}', '{pieces}']
    if [x for x in need if x not in t]:
        raise SystemExit('the fixed prompt lost ' + ', '.join(x for x in need if x not in t))
    return t, doc


def num(v):
    return '%g' % round(float(v), 1)


def pct(v):
    return num(v) if v < 10 else str(round(v))


def size_words(i):
    s = i['size']
    if i['mount'] == 'textile':
        a, b = sorted([s['w'], s.get('d') or s['w']])
        return f'{num(a)} x {num(b)} cm' + (f', folded to about {num(a / 3)} cm wide' if i['kind'] == 'throw' else '')
    d = f", {num(s['d'])} cm deep" if s.get('d') and i['mount'] != 'wall' else ''
    return f"{num(s['w'])} cm wide{d} and {num(s['h'])} cm tall"


WORDS = {2: 'two', 3: 'three', 4: 'four'}


def middle(quad):
    """the middle of a square on the floor as the camera sees it: where its diagonals cross"""
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = quad
    d = (x1 - x3) * (y2 - y4) - (y1 - y3) * (x2 - x4)
    if abs(d) < 1e-6:
        return sum(q[0] for q in quad) / 4, sum(q[1] for q in quad) / 4
    a, b = x1 * y3 - y1 * x3, x2 * y4 - y2 * x4
    return (a * (x2 - x4) - (x1 - x3) * b) / d, (a * (y2 - y4) - (y1 - y3) * b) / d


def numbers(i, p):
    """10.1: how wide a cushion is, each one by itself; where a thing on the floor has its foot and its top. Of the picture that
    is sent, its border included. A foot that is hidden, or not whole in the picture, has no x"""
    px, py = p.get('pad') or (0, 0)
    W, H = p['w'], p['h']
    say = lambda v, of: f'{100 * v / of:.1f}'
    boxes = sorted((s['box'] for s in i['shapes']), key=lambda b: b[0] + b[2] / 2)
    if i['kind'] == 'cushions' and len(boxes) <= 2:
        w = [say(b[2], W) for b in boxes]
        return NUMBERS['cushion'].replace('{w}', w[0]) if len(w) == 1 else NUMBERS['cushions'].replace('{w1}', w[0]).replace('{w2}', w[1])
    if i['mount'] != 'floor' or len(boxes) != 1 or boxes[0][1] < 0:
        return ''
    foot = i['shapes'][0].get('foot')
    x = middle([(q['x'], q['y']) for q in foot])[0] if foot and not i.get('foot_hidden') else None
    ok = x is not None and 0 <= x <= W - 2 * px
    return NUMBERS['floor' if ok else 'floor, foot hidden'].replace('{x}', say(x + px, W) if ok else '').replace('{y}', say(boxes[0][1] + py, H))


def item_line(t, i, p):
    """one product in the document's words. i: a plan item with its card's words (name, material, colour, hex, kelvin, img);
    p: {room, style, w, h, pad}, the picture as it is sent"""
    room, style, H = p['room'], p['style'], p['h']
    k, u, art = i['n'], i['units'], i['kind'] == 'art'
    place = PLACE.get(i['kind'] if i['mount'] == 'textile' else i['mount'])
    if u > 1 and i['kind'] == 'cushions':
        place = place.replace('It stands on the seat at the {left/right} end', 'One stands on the seat at each end').replace('leaning', 'each leaning').replace('its lower edge', 'the lower edge')
    place = place.replace('{left/right}', i.get('end') or 'left').replace('{table}', {'living': 'coffee table', 'dining': 'dining table', 'work': 'desk'}.get(room, 'table'))
    extra = []
    if i.get('lamp'):
        extra.append(EXTRA['lamp'].replace('{kelvin}', str(i.get('kelvin') or 2700)))
    key = 'vase' if i['slot'].endswith('vase') else i['kind']
    if key in EXTRA and (key != 'cushions' or i.get('flat')):
        extra.append(EXTRA[key].replace('{frame}', FRAME[style]))
    if art and u > 1:
        extra.append(EXTRA['art-row'].replace('{units}', WORDS[u].capitalize()))
    h = max(s['box'][3] for s in i['shapes'])
    v = {'k': k, 'name_en': i['name_en'], 'source': 'no reference image' if art else f"from image {i['img']}", 'size': size_words(i), 'material': i['material'],
         'colour words': i['colour'], 'hex': i['hex'], 'units': 'one piece' if u == 1 else f'{WORDS[u]} equal pieces, one inside each of the {WORDS[u]} outlines numbered {k}',
         'placement': place, 'pct_h': pct(100 * h / H), 'extra': '. '.join(extra) + ('.' if extra else '')}
    say = numbers(i, p)
    if say:
        if '{placement}.' not in t:
            raise SystemExit('the fixed prompt lost {placement}.')
        t = t.replace('{placement}.', '{placement}. ' + say)
    for a, b in v.items():
        t = t.replace('{' + a + '}', str(b))
    return re.sub(r'\s+', ' ', t).strip()


def take_out(outs, comes_in):
    rows = '\n'.join(f"- {o['name']}" for o in outs)
    return TAKE_OUT.format(m=len(outs), outs=rows, but=' but the products below' if comes_in else '')


def light_line(light):
    if light in ('left', 'right'):
        return LIGHT['side'].replace('{left}', light).replace('{right}', 'right' if light == 'left' else 'left')
    return LIGHT[light]


def room_lines(p, items):
    out = [ROOM['busy']] if p.get('busy') else []
    if p['L'] < DARK:
        out.append(ROOM['dark'] + (' ' + ROOM['dark-lamp'] if any(i.get('lamp') for i in items) else ''))
    if abs(p.get('wall_angle') or 0) > 12 and items:
        out.append(ROOM['angle'])
    if not items:  # nothing comes in: only what the lines say of the room
        out = [x.split(' The products ')[0] for x in out]
    return '\n'.join(out)


def build(mode, p, items, outs, again=None):
    """mode: 'one' (out and in together), 'clean' (out only), 'place' (in only). p: {room, style, light, busy, L, wall_angle, w, h, pad}.
    Returns (text, record)."""
    t, _ = document()
    rec = dict(doc_sha=sha(t), mode=mode, draft=bool(outs))
    if mode == 'clean':
        s = CLEAN.format(guide=OUT_GUIDE, take_out=take_out(outs, False), room_lines=room_lines(p, []))
    else:
        head, rest = t.split('{for each item}', 1)
        row, tail = rest.split('{end}', 1)
        n = sum(i['units'] for i in items)
        last = max([i['img'] for i in items if i.get('img')] or [2])
        s = head + '\n'.join(item_line(row.strip(), i, p) for i in items) + tail
        if last == 2:  # prints only: there is no studio photo to speak of
            s = re.sub(r'Images 3 to \{last\}[^\n]*\n', '', s)
        s = (s.replace('Images 3 to {last} are', 'Image 3 is' if last == 3 else f'Images 3 to {last} are').replace('{last}', str(last)).replace('{light_line}', light_line(p['light']))
             .replace('{room_lines}', room_lines(p, items)))
        s = s.replace('Add these {n} things', 'Add this one thing' if n == 1 else f'Add these {n} things').replace('{pieces}', str(n)).replace('{n}', str(n))
        if mode == 'one' and outs:
            for a, b in ONE_PASS:
                if a not in s:
                    raise SystemExit('the fixed prompt no longer says: ' + a)
                s = s.replace(a, b)
            s = s.replace('\nAdd th', '\n' + take_out(outs, True) + '\n\nAdd th', 1)
    if again:
        s += '\n' + ' '.join(x.rstrip('.') + '.' for x in again)
    s = re.sub(r'[ \t]+\n', '\n', re.sub(r'\n{3,}', '\n\n', s)).strip()
    return s, dict(rec, sha=sha(s), words=len(s.split()))


def problems(s):
    """what must never be sent"""
    out = []
    if re.search(r'\{[^}\n]*\}', s):
        out.append('unfilled ' + ', '.join(sorted(set(re.findall(r'\{[^}\n]*\}', s)))))
    if re.search(r'[^\x00-\x7F]', s):
        out.append('text that is not English: ' + repr(''.join(sorted(set(re.findall(r'[^\x00-\x7F]', s)))[:12])))
    if re.search(r'\bNone\b|\bnull\b|\bundefined\b|\bnan\b', s):
        out.append('an empty value in the text')
    if not s.strip():
        out.append('no text')
    return out
