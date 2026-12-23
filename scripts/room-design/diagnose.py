"""diagnose.py: "what is in the room" (design-your-room.md 0.2 section 4), asked of a vision model: the words, the schema of the
answer, what it becomes in code, and how good it is against a room we know (cases.py). Pure: no network here.

The kinds are the page's own (OBJECT_KINDS, site/shared/src/room-design/types.ts); test_pilot.py compares the two lists.
The model finds and names. It measures nothing: sizes are always the code's (scale.ts).
"""
from __future__ import annotations

import cv2
import numpy as np

KINDS = ['sofa', 'armchair', 'table', 'bed', 'shelf', 'tv', 'rug', 'curtain', 'floor-lamp', 'table-lamp', 'ceiling-light', 'wall-light', 'art', 'cushions', 'throw',
         'planter', 'vase', 'bowl', 'candles', 'basket', 'small']
FURNITURE = ('sofa', 'armchair', 'table', 'bed', 'shelf', 'tv')
MOUNT = {'art': 'wall', 'wall-light': 'wall', 'shelf': 'wall', 'curtain': 'wall', 'tv': 'wall', 'ceiling-light': 'hang', 'cushions': 'textile', 'throw': 'textile', 'candles': 'surface',
         'bowl': 'surface', 'small': 'surface', 'vase': 'surface', 'table-lamp': 'surface'}
LAMPS = ('floor-lamp', 'table-lamp', 'ceiling-light', 'wall-light')
LIGHTS = ['left', 'right', 'front', 'back', 'unknown']

PROMPT = """This is a photo of a room in somebody's home. List what is in it, so that a program can ask the owner what to keep, what to replace and what to take away. Answer with the JSON only.

Every coordinate is a whole number from 0 to 1000: a point is [y, x], a box is [ymin, xmin, ymax, xmax], of the photo's height and width.

objects: every separate thing a person would point at, the biggest first: the furniture, then lamps, textiles, pictures, plants and vases, then the small things that lie about. One entry for each thing: three cushions are three entries, two candle holders are two. Not the walls, the floor, the windows, the doors, sockets or cables.
 - kind: the closest of the list. A chair, a bench or a pouf is "armchair"; a coffee table, a desk or a kitchen counter is "table"; a cabinet or a rack on the wall is "shelf"; a framed picture, a print or a mirror is "art"; a plant with its pot is "planter"; a tray or a dish is "bowl"; a bin or a magazine rack is "basket"; anything little that has no kind of its own (a remote, a cup, books, bottles) is "small".
 - name: 4 to 12 plain English words that let another person find exactly this one: its colour, its material, and where it stands ("the grey wool cushion at the right end of the sofa").
 - box: around the part of it that is seen.
 - mask: 8 to 24 points around the part of it that is seen, in order along its edge, close to the edge.
 - hidden: true when another thing stands in front of a part of it.
 - sure: 0 to 100.

reference: the one thing whose width is easiest to measure in this photo: wide, seen from the front, its two lower ends not hidden and standing on the floor. a and b are its left and right ends where they meet the floor, at its front. null when there is none.

wall: the longest wall seen: a and b are two points far apart on the line where it meets the floor (also where furniture hides the line).

light: where the daylight comes from, by the shadows in the photo: "left", "right", "back" (a window in the photo, behind the things), "front" (from the camera's side), or "unknown" (lamps only, or no clear direction).

windows: a box around each window that is seen.

floor: "tile", "wood", "carpet" or "unknown".

free: up to 5 places where something could be added and nothing stands now: "wall" (a bare part of a wall at eye height), "corner" (a free piece of floor beside furniture or in a corner), "surface" (a free part of a table's top). A box for each.

anchors: things whose real size is nearly the same in every home, when they are seen whole: "door" (a and b: its lower and its upper end on the same side), "ceiling" (a and b: one point of a wall's lower edge and the point of its upper edge right above it), "tile" (a and b: two neighbouring corners of one floor tile). An empty list when there is none.

photo: "ok", or the one thing that is wrong with it: "people" (any person or a part of one), "not_a_room", "dark", "blurred", "too_close" (hardly any floor is seen)."""

_pt = {'type': 'array', 'items': {'type': 'integer', 'minimum': 0, 'maximum': 1000}, 'minItems': 2, 'maxItems': 2}
_box = {'type': 'array', 'items': {'type': 'integer', 'minimum': 0, 'maximum': 1000}, 'minItems': 4, 'maxItems': 4}
SCHEMA = {
    'type': 'object',
    'properties': {
        'photo': {'type': 'string', 'enum': ['ok', 'people', 'not_a_room', 'dark', 'blurred', 'too_close']},
        'room': {'type': ['string', 'null'], 'enum': ['living', 'dining', 'bedroom', 'kids', 'work', 'entrance', None]},
        'objects': {'type': 'array', 'maxItems': 45, 'items': {
            'type': 'object',
            'properties': {'kind': {'type': 'string', 'enum': KINDS}, 'name': {'type': 'string'}, 'box': _box, 'mask': {'type': 'array', 'items': _pt, 'minItems': 3, 'maxItems': 40},
                           'hidden': {'type': 'boolean'}, 'sure': {'type': 'integer', 'minimum': 0, 'maximum': 100}},
            'required': ['kind', 'name', 'box', 'mask', 'hidden', 'sure']}},
        'reference': {'type': ['object', 'null'], 'properties': {'kind': {'type': 'string', 'enum': ['sofa', 'table', 'bed', 'wall', 'door']}, 'a': _pt, 'b': _pt}, 'required': ['kind', 'a', 'b']},
        'wall': {'type': ['object', 'null'], 'properties': {'a': _pt, 'b': _pt}, 'required': ['a', 'b']},
        'light': {'type': 'string', 'enum': LIGHTS},
        'windows': {'type': 'array', 'maxItems': 6, 'items': _box},
        'floor': {'type': 'string', 'enum': ['tile', 'wood', 'carpet', 'unknown']},
        'free': {'type': 'array', 'maxItems': 5, 'items': {'type': 'object', 'properties': {'where': {'type': 'string', 'enum': ['wall', 'corner', 'surface']}, 'box': _box}, 'required': ['where', 'box']}},
        'anchors': {'type': 'array', 'maxItems': 6, 'items': {'type': 'object', 'properties': {'kind': {'type': 'string', 'enum': ['door', 'ceiling', 'tile']}, 'a': _pt, 'b': _pt},
                                                              'required': ['kind', 'a', 'b']}},
    },
    'required': ['photo', 'room', 'objects', 'reference', 'wall', 'light', 'windows', 'floor', 'free', 'anchors'],
}


def sent_schema(s=...):
    """SCHEMA as the API can serve it. Google builds one state machine of a schema, and a bounded list inside a bounded list
    (45 objects x 40 points x two numbers of 0..1000) is "too many states for serving": HTTP 400 on all four first calls,
    2026-12-23, nothing billed. So the bounds of the open lists and of the numbers are left to the words of the prompt and to
    check(); only the fixed sizes stay (a point is 2 numbers, a box 4)."""
    s = SCHEMA if s is ... else s
    if isinstance(s, list):
        return [sent_schema(v) for v in s]
    if not isinstance(s, dict):
        return s
    fixed = 'minItems' in s and s.get('minItems') == s.get('maxItems')
    return {k: sent_schema(v) for k, v in s.items() if k not in ('minimum', 'maximum') and (fixed or k not in ('minItems', 'maxItems'))}


# ---------------------------------------------------------------- the answer, checked by hand: the API does not enforce every keyword
def check(a):
    """what is wrong with an answer, or []"""
    bad = []
    if not isinstance(a, dict):
        return ['not an object']
    bad += ['no ' + k for k in SCHEMA['required'] if k not in a]
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and -5 <= v <= 1005
    pt = lambda p: isinstance(p, list) and len(p) == 2 and all(map(num, p))
    box = lambda b: isinstance(b, list) and len(b) == 4 and all(map(num, b)) and b[2] > b[0] and b[3] > b[1]
    for i, o in enumerate(a.get('objects') or []):
        if not isinstance(o, dict) or o.get('kind') not in KINDS or not box(o.get('box')) or not isinstance(o.get('name'), str):
            bad.append(f'object {i}')
        elif not (isinstance(o.get('mask'), list) and len(o['mask']) >= 3 and all(map(pt, o['mask']))):
            o['mask'] = None  # its box still says where it is
    for k in ('reference', 'wall'):
        v = a.get(k)
        if v is not None and not (isinstance(v, dict) and pt(v.get('a')) and pt(v.get('b'))):
            bad.append(k)
    if a.get('light') not in LIGHTS:
        bad.append('light')
    return bad


def poly_mask(points, w, h):
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.int32([[round(x / 1000 * w), round(y / 1000 * h)] for y, x in points])], 1)
    return m > 0


def tighten(photo, m, box):
    """a rough outline brought to the thing's own edge (GrabCut, in code, $0): the outline's inside is sure, its rim is not"""
    x0, y0, x1, y1 = box
    H, W = m.shape
    p = max(8, int(0.12 * max(x1 - x0, y1 - y0)))
    s = slice(max(0, y0 - p), min(H, y1 + p)), slice(max(0, x0 - p), min(W, x1 + p))
    k = m[s].astype(np.uint8)
    n = max(3, int(0.06 * max(x1 - x0, y1 - y0))) | 1
    e = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
    g = np.full(k.shape, cv2.GC_BGD, np.uint8)
    g[cv2.dilate(k, e) > 0] = cv2.GC_PR_BGD
    g[k > 0] = cv2.GC_PR_FGD
    g[cv2.erode(k, e) > 0] = cv2.GC_FGD
    if not (g == cv2.GC_FGD).any() or not (g == cv2.GC_BGD).any():
        return m
    try:
        cv2.grabCut(photo[s].copy(), g, None, np.zeros((1, 65)), np.zeros((1, 65)), 3, cv2.GC_INIT_WITH_MASK)
    except cv2.error:
        return m
    out = np.zeros_like(m)
    out[s] = (g == cv2.GC_FGD) | (g == cv2.GC_PR_FGD)
    return out if 0.6 < out.sum() / max(1, m.sum()) < 1.6 else m


# ---------------------------------------------------------------- 5.1: the marks that come ready
SWAPS = {'cushions': 'cushions', 'throw': 'throw', 'floor-lamp': 'floor-lamp', 'art': 'art', 'vase': 'vase', 'basket': 'basket', 'bowl': 'bowl', 'candles': 'candles', 'wall-light': 'wall-light'}


def action_for(kind):
    """(action, the shop's kind that takes its place). A planter stays in the pilot (r1-prompt section 1), and a ceiling lamp: how far
    away it hangs is not known from one photo"""
    return ('remove', None) if kind == 'small' else ('replace', SWAPS[kind]) if kind in SWAPS else ('keep', None)


def objects_of(a, photo, sure=40):
    """the answer as the pilot's objects, with the marks of 5.1, and a mask for each"""
    h, w = photo.shape[:2]
    out, masks = [], {}
    ref = a.get('reference') or {}
    for i, o in enumerate(sorted((o for o in a['objects'] if o.get('sure', 100) >= sure), key=lambda o: -(o['box'][2] - o['box'][0]) * (o['box'][3] - o['box'][1])), 1):
        y0, x0, y1, x1 = (min(1000, max(0, v)) / 1000 for v in o['box'])
        act, new = action_for(o['kind'])
        r = dict(id=i, kind=o['kind'], name=o['name'].strip(), action=act, box=[x0, y0, x1 - x0, y1 - y0], sure=o.get('sure'), hidden=bool(o.get('hidden')))
        if new:
            r['with'] = new
        if ref.get('kind') == o['kind'] and not any(q.get('reference') for q in out):
            r['reference'] = True
        out.append(r)
        px = [int(x0 * w), int(y0 * h), max(int(x0 * w) + 2, int(x1 * w)), max(int(y0 * h) + 2, int(y1 * h))]
        m = poly_mask(o['mask'], w, h) if o.get('mask') else None
        if m is None or m.sum() < 30:
            m = np.zeros((h, w), bool)
            m[px[1]:px[3], px[0]:px[2]] = True
        masks[i] = tighten(photo, m, px)
    return out, masks


# ---------------------------------------------------------------- how good it is, against a room we know
SAME = [{'table', 'shelf'}, {'bowl', 'small', 'candles'}, {'basket', 'small'}, {'vase', 'small'}, {'cushions', 'throw'}, {'armchair', 'table'}, {'candles', 'vase'}]
alike = lambda a, b: a == b or any({a, b} <= s for s in SAME)


def iou(p, q):
    x0, y0, x1, y1 = max(p[0], q[0]), max(p[1], q[1]), min(p[0] + p[2], q[0] + q[2]), min(p[1] + p[3], q[1] + q[3])
    k = max(0, x1 - x0) * max(0, y1 - y0)
    return k / (p[2] * p[3] + q[2] * q[3] - k) if k else 0.0


def score(a, photo, room, masks):
    """the answer against the true list: what it found of what had to be decided on, what it missed, what it saw that is not in our
    list (the furniture painted in the plate is in it by eye), and how close its boxes and outlines are"""
    h, w = photo.shape[:2]
    got = [dict(kind=o['kind'], name=o['name'], box=[o['box'][1] / 1000, o['box'][0] / 1000, (o['box'][3] - o['box'][1]) / 1000, (o['box'][2] - o['box'][0]) / 1000], raw=o) for o in a['objects']]
    truth = []
    for t in room['objects']:
        m = masks.get(t['id'])
        parts = [t['box']]
        if m is not None and t['kind'] in ('art', 'wall-light', 'candles', 'ceiling-light'):  # two of a kind in one layer: either way of counting is right
            n, _, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)))
            big = [st[i] for i in range(1, n) if st[i, 4] > 0.2 * st[1:, 4].max()]
            parts = [[s[0] / w, s[1] / h, s[2] / w, s[3] / h] for s in big] if len(big) > 1 else parts
        truth.append(dict(t, parts=parts))
    used, rows = set(), []
    for t in truth:
        best = max(((iou(p, g['box']), i) for p in t['parts'] + [t['box']] for i, g in enumerate(got) if i not in used), default=(0, None))
        ok = best[0] >= (0.3 if t.get('fixed') else 0.4)
        r = dict(id=t['id'], kind=t['kind'], action=t['action'], fixed=bool(t.get('fixed')), found=ok, iou=round(best[0], 2))
        if ok:
            g = got[best[1]]
            used.add(best[1])
            for p in t['parts']:  # the other one of a pair, or the same thing said twice: never another kind of thing that overlaps it
                for i, q in enumerate(got):  # (the chair under a throw and the table over a rug were lost this way, 2026-12-23)
                    if i not in used and alike(q['kind'], t['kind']) and iou(p, q['box']) >= 0.4:
                        used.add(i)
            r.update(said=g['kind'], right=alike(g['kind'], t['kind']), name=g['name'])
            m = masks.get(t['id'])
            if m is not None and g['raw'].get('mask') and len(t['parts']) == 1:
                pm = poly_mask(g['raw']['mask'], w, h)
                x0, y0, x1, y1 = (int(g['box'][0] * w), int(g['box'][1] * h), int((g['box'][0] + g['box'][2]) * w), int((g['box'][1] + g['box'][3]) * h))
                tm = tighten(photo, pm, (x0, y0, x1, y1))
                r['mask_iou'] = round(float((pm & m).sum() / max(1, (pm | m).sum())), 2)
                r['mask_iou_code'] = round(float((tm & m).sum() / max(1, (tm | m).sum())), 2)
        rows.append(r)
    ours = [r for r in rows if not r['fixed']]
    ask = [r for r in ours if r['action'] != 'keep']
    med = lambda v: round(float(np.median(v)), 2) if v else None
    out = dict(objects=len(got), truth=len(ours), found=sum(r['found'] for r in ours), recall=round(sum(r['found'] for r in ours) / max(1, len(ours)), 2),
               asked=len(ask), asked_found=sum(r['found'] for r in ask), kind_right=round(sum(bool(r.get('right')) for r in ours) / max(1, sum(r['found'] for r in ours)), 2),
               box_iou=med([r['iou'] for r in ours if r['found']]), mask_iou=med([r['mask_iou'] for r in ours if 'mask_iou' in r]),
               mask_iou_code=med([r['mask_iou_code'] for r in ours if 'mask_iou_code' in r]), furniture_found=f"{sum(r['found'] for r in rows if r['fixed'])}/{sum(r['fixed'] for r in rows)}",
               missed=[r['id'] for r in ours if not r['found']], extra=[f"{g['kind']}: {g['name']}" for i, g in enumerate(got) if i not in used], light=dict(said=a.get('light'), true=room['light'], right=a.get('light') == room['light']),
               photo=a.get('photo'))
    ref = room.get('reference')
    if ref and a.get('reference'):
        e = [np.hypot((a['reference'][k][1] / 1000 - ref[k][0]) * w, (a['reference'][k][0] / 1000 - ref[k][1]) * h) for k in 'ab']
        out['reference_px'] = [round(float(v), 1) for v in e]
        lp = np.hypot((ref['a'][0] - ref['b'][0]) * w, (ref['a'][1] - ref['b'][1]) * h)
        out['reference_share'] = round(float(max(e) / lp), 3)  # the worse end against the thing's own width: what the scale would be off by
    if room.get('wall') and a.get('wall'):
        A, B = (np.array([room['wall'][k][0] * w, room['wall'][k][1] * h]) for k in 'ab')
        d = (B - A) / np.linalg.norm(B - A)
        out['wall_px'] = [round(float(abs((p[1] / 1000 * w - A[0]) * d[1] - (p[0] / 1000 * h - A[1]) * d[0])), 1) for p in (a['wall']['a'], a['wall']['b'])]
    # what the questionnaire needs: everything that has to be decided on is there, and in its place
    out['gate'] = 'pass' if out['asked_found'] >= 0.85 * max(1, out['asked']) and out['recall'] >= 0.75 and (out['box_iou'] or 0) >= 0.7 else 'fail'
    out['rows'] = rows
    return plain(out)


def plain(v):
    """numpy's numbers as Python's: a box read off a mask is numpy's, and a record has to be written as JSON (the first paid
    diagnosis was kept but not read for this, 2026-12-23)"""
    if isinstance(v, dict):
        return {k: plain(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [plain(x) for x in v]
    if isinstance(v, np.generic):
        return v.item()
    return v
