"""cases.py: furnished rooms we know everything about, for stage 1 of the pilot (design-your-room.md 11.1), at $0.

A frame of the tour is a plate and one layer, one shadow and one light per product. So the same frame can be composed with
every product (the "photo" of a furnished room) and without the ones that must leave (the truth), by the very same formula
(scripts/render/mock45/tourstack.py, read only). What a model removes is then measured against the real background, and what
it finds in the room against the real list of products, their boxes and their outlines.

  c0  the warm-modern living room with its furniture only (M0-W, the empty plate): products are added
  c1  the same room full (14 layers): replace 3 kinds, remove 3 (the throw too: design check 2026-12-23), one pass against two. The lamps' light on the wall is left
      out of both pictures: the other lamps' light files have the old lamp's silhouette cut in them, so it is no truth
  c2  the warm-modern study (W0, 19 layers): eight things leave, some of them on or behind others
  c3  the japandi dining room in the evening (D1, 19 layers): a dark room, two lamps, things on a runner

Only frames whose layers the registry calls live are used (data/registry); a case fails to build when one is not.
"""
from __future__ import annotations

import math
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, 'scripts', 'render', 'mock45'))

SIDE = 2048
# (slot, parts, kind, English name, action, the shop's kind that takes its place). parts: 'all', or a rectangle of the 2720
# canvas that holds this part of the layer (one layer can hold three cushions and a throw)
C1 = [
    ('basket', 'all', 'basket', 'the tall rope basket behind the armchair, under the window', 'replace', 'basket'),
    ('floor-lamp', 'all', 'floor-lamp', 'the floor lamp with the pleated shade, right of the sofa', 'replace', 'floor-lamp'),
    ('cushions', (1190, 890, 300, 265), 'cushions', 'the rust ribbed cushion at the left end of the sofa', 'replace', 'cushions'),
    ('cushions', (1685, 975, 330, 200), 'cushions', 'the beige cushion on the sofa', 'replace', 'cushions'),
    ('cushions', (1830, 870, 320, 185), 'cushions', 'the grey cushion on the sofa', 'replace', 'cushions'),
    ('cushions', (1770, 1050, 520, 420), 'throw', 'the brown throw over the right arm of the sofa', 'remove', None),
    ('magazine-holder', 'all', 'basket', 'the magazine rack on the floor at the right', 'remove', None),
    ('vase', 'all', 'vase', 'the white vase with dried stems on the window sill', 'remove', None),
    ('bowl', 'all', 'bowl', 'the black bowl on the coffee table', 'keep', None),
    ('coffee-table', 'all', 'table', 'the light oak coffee table', 'keep', None),
    ('rug', 'all', 'rug', 'the cream rug', 'keep', None),
    ('framed-art', 'all', 'art', 'the three framed prints over the sofa', 'keep', None),
    ('accent-sconces', 'all', 'wall-light', 'the two wall lights', 'keep', None),
    ('candle-holders', 'all', 'candles', 'the two stone candle holders on the coffee table', 'keep', None),
    ('planter', 'all', 'planter', 'the olive tree in a pot', 'keep', None),
    ('curtains', 'all', 'curtain', 'the sheer curtain', 'keep', None),
    ('pendant', 'all', 'ceiling-light', 'the tiered pendant lamp', 'keep', None),
]
C2 = [
    ('basket', 'all', 'basket', 'the two-tone rope basket under the desk', 'remove', None),
    ('waste-basket', 'all', 'basket', 'the brown paper bin under the desk', 'remove', None),
    ('magazine-holder', 'all', 'basket', 'the magazine rack on the floor at the right', 'remove', None),
    ('chair-throw', 'all', 'throw', 'the caramel blanket over the back of the chair', 'remove', None),
    ('desk-organizer', 'all', 'small', 'the pen cup with pencils on the desk', 'remove', None),
    ('desk-dish', 'all', 'small', 'the small clay dish on the desk', 'remove', None),
    ('desk-candle', 'all', 'small', 'the pale bowl candle at the right end of the desk', 'remove', None),
    ('desk-tray', 'all', 'bowl', 'the pale stone tray on the desk, at the left', 'remove', None),
    ('desk-vase', 'all', 'vase', 'the faceted white vase on the desk', 'keep', None),
    ('rug', 'all', 'rug', 'the cream rug', 'keep', None),
    ('framed-art', 'all', 'art', 'the framed landscape over the desk', 'keep', None),
    ('framed-art-2', 'all', 'art', 'the framed print on the right wall', 'keep', None),
    ('wall-sconce', 'all', 'wall-light', 'the square stone wall light', 'keep', None),
    ('planter', 'all', 'planter', 'the palm in a ribbed pot', 'keep', None),
    ('bookends', 'all', 'small', 'the white books on the shelf', 'keep', None),
    ('shelf-object', 'all', 'bowl', 'the walnut bowl on the shelf', 'keep', None),
    ('shelf-vase', 'all', 'vase', 'the white vase on the shelf', 'keep', None),
    ('curtains', 'all', 'curtain', 'the sheer curtain', 'keep', None),
    ('pendant', 'all', 'ceiling-light', 'the paper pendant lamp', 'keep', None),
]
C3 = [
    ('candle-holders', 'all', 'candles', 'the two black candle holders with candles on the table', 'remove', None),
    ('centerpiece-vase', 'all', 'vase', 'the white vase with its branch on the table', 'remove', None),
    ('cutting-boards', 'all', 'small', 'the wooden cutting boards against the kitchen wall', 'remove', None),
    ('condiment-cruet', 'all', 'small', 'the oil bottle on the counter', 'remove', None),
    ('condiment-mills', 'all', 'small', 'the two mills on the counter', 'remove', None),
    ('bowl', 'all', 'bowl', 'the bowl of pears on the counter', 'keep', None),
    ('sink-dispenser', 'all', 'small', 'the soap bottle by the sink', 'keep', None),
    ('open-shelf-ceramics', 'all', 'vase', 'the black jar on the shelf', 'keep', None),
    ('kitchen-sconce', 'all', 'wall-light', 'the small wall light over the shelf', 'keep', None),
    ('table-runner', 'all', 'small', 'the runner on the table', 'keep', None),
    ('bench-pad', 'all', 'cushions', 'the long pad on the bench', 'keep', None),
    ('dining-rug', 'all', 'rug', 'the rug under the table', 'keep', None),
    ('kitchen-runner', 'all', 'rug', 'the runner rug by the kitchen', 'keep', None),
    ('curtains', 'all', 'curtain', 'the sheer curtain', 'keep', None),
    ('dining-pendant', 'all', 'ceiling-light', 'the two paper pendant lamps', 'keep', None),
]
# furniture that is painted in the plate: its box by eye on the 2720 canvas. The third value: it is the thing whose width is given
FIXED = {
    'c1': [('sofa', 'the boucle sofa', (1035, 969, 1147, 459), True), ('armchair', 'the armchair at the left edge', (0, 1108, 593, 422), False)],
    'c2': [('table', 'the walnut desk', (893, 880, 940, 450), False), ('armchair', 'the chair at the desk', (1190, 850, 330, 660), False)],
    'c3': [('table', 'the long dining table', (127, 850, 1300, 680), False), ('armchair', 'the chair at the left of the table', (130, 860, 400, 440), False),
           ('armchair', 'the bench', (762, 1035, 951, 495), False), ('table', 'the dark kitchen counter', (1260, 700, 1460, 330), False)],
}
ALSO = {'vase-sprig': 'centerpiece-vase', 'bowl-pears': 'bowl', 'sink-tray': 'sink-dispenser'}  # layers that belong to another thing

CASES = {
    'c0': dict(cfg='living-room-m0w.warm-modern.json', room='living', styles=['warm-modern'], light='left', rows=[], add='auto', geometry='M0-W'),
    'c1': dict(cfg='living-room-m0w.warm-modern.json', room='living', styles=['nordic'], light='left', rows=C1, add=[], geometry='M0-W', lights=False, bad=[(620, 1130, 55, 70)],
               # the one product under 7 for its style that a person let in (pilot.py STYLE_MIN): the card says nordic 6.0, dark walnut legs
               allow=[dict(product_id='floor-lamp-wenyun-walnut-tripod-tube-jzjwt', by='master-designer, design check 2026-12-23',
                           why='for the technical check only, while no floor lamp of nordic 7 or more can be sent; never shown as a nordic look')],
               # the three products master-designer passed on 2026-12-23 and the first paid run drew: every later run of c1 is compared on these.
               # Without this the page's own ranking takes the two-tone basket (nordic 7.0) before the white one (8.0): it does not rank by the score
               only=['basket-cotton-rope-white-oz7y4', 'cushions-chenille-check-milky-white-icq08', 'floor-lamp-wenyun-walnut-tripod-tube-jzjwt']),
    'c2': dict(cfg='work.warm-modern.json', room='work', styles=['warm-modern'], light='left', rows=C2, add=[], geometry=None),
    'c3': dict(cfg='dining.japandi.json', room='dining', styles=['japandi'], light='unknown', rows=C3, add=[], geometry=None, bad=[(490, 825, 45, 45)]),
}


# ---------------------------------------------------------------- the known camera of M0-W
def m0w(w, h):
    """the visitor's marks of M0-W, and its true camera, in px of a w x h picture. The camera: site/.generated tour record
    (camera_from layers/manifest-wheel-pecan-fix2.json), checked against the plate by eye: the floor line, the corner and the
    sofa's plinth fall on it."""
    k = w / 2720
    fb = [v * k for v in (77.485, 43.428, 2642.515, 1486.572)]
    fw, fh = fb[2] - fb[0], fb[3] - fb[1]
    f, cx, cy, H = 0.9723 * fw, fb[0] + 0.5 * fw, fb[1] + 0.555 * fh, 105
    yaw = math.radians(14)
    F, R = (-math.sin(yaw), -math.cos(yaw)), (math.cos(yaw), -math.sin(yaw))

    def cam(X, Y):
        dx, dy = X - 95, Y - 555
        return dict(x=dx * R[0] + dy * R[1], y=dx * F[0] + dy * F[1], z=0)

    def px(X, Y, Z=0):
        c = cam(X, Y)
        return [(cx + f * c['x'] / c['y']) / w, (cy - f * (Z - H) / c['y']) / h]
    diag = math.hypot(36, 24)
    return dict(
        height_cm=H, focal35=round(f * diag / math.hypot(w, h), 2),
        # the sofa's plinth, 212 wide, at its front on the floor (the build: clay-m0w.json)
        reference=dict(kind='sofa', a=px(-86, 91), b=px(126, 91), width_cm=212),
        wall=dict(a=px(-230, 0), b=px(236, 0)),
        checks=[dict(name='from the corner to the sofa', on='floor', a=px(-230, 0), b=px(-86, 91), width_cm=round(math.hypot(144, 91), 1)),
                dict(name="the sofa's back", on='wall', a=px(-90, 0, 78), b=px(130, 0, 78), width_cm=220)],
        truth=dict(camera=dict(f=f, cx=cx, cy=cy, h=H, pitch=0), wall=dict(a=cam(-230, 0), b=cam(250, 0))))


# ---------------------------------------------------------------- the pictures
def live(path, status):
    rel = os.path.relpath(path, REPO)
    if status(rel) != 'live':
        raise SystemExit(f'{rel}: the registry says {status(rel)}, a case is built of live layers only')


def build(cid, status):
    """(photo, truth or None, room record, masks by object id; 0: where the truth is not true). status(path) -> the registry's
    word for a file. A layer is cut where another product stood on it (a tray under a pen cup, a table under a bowl): only
    things whose place is whole in the other layers are taken out, and `bad` holds the few px that are not."""
    import tourstack as T
    c = CASES[cid]
    s = T.Stack(c['cfg'])
    W, H = s.canvas
    size = (SIDE, round(SIDE * H / W))
    small = lambda im: cv2.resize(im, size, interpolation=cv2.INTER_AREA)
    live(s.plate_path, status)
    owner = lambda slot: ALSO.get(slot, slot)
    rec = dict(id=cid, room=c['room'], styles=c['styles'], light=c['light'], add=c['add'], case=True, seen=dict(no_people=True, by='our own render'), allow=c.get('allow', []),
               only=c.get('only'))
    if c['geometry']:
        rec.update(m0w(*size))
    if not c['rows']:
        fx = [dict(id=1, kind='sofa', name='the boucle sofa', action='keep', box=[1035 / W, 969 / H, 1147 / W, 459 / H], reference=True),
              dict(id=2, kind='armchair', name='the armchair at the left edge', action='keep', box=[0, 1108 / H, 593 / W, 422 / H])]
        return small(s.plate), None, dict(rec, objects=fx), {}
    # every other picture of a case is composed here, never read from a finished frame: one formula for the photo and the truth
    for r in s.rows:
        live(r['layer'], status)
        if r['shadow'] and r['shadow'] != T.WHITE:
            live(r['shadow'], status)
    # what the eye sees of each layer: its alpha under everything drawn after it
    seen = {}
    for i, r in enumerate(s.rows):
        a = s.rd(r['layer'])[..., 3] / 255.0
        for q in s.rows[i + 1:]:
            a = a * (1 - s.rd(q['layer'])[..., 3] / 255.0)
        k = owner(r['slot'])
        seen[k] = np.maximum(seen.get(k, 0), a)
    leaves = {x[0] for x in c['rows'] if x[4] != 'keep'}
    stay = [r for r in s.rows if owner(r['slot']) not in leaves]
    lights = list(s.lights) if c.get('lights', True) else []
    s.lights = lights
    gone = {r['product'] for r in s.rows if owner(r['slot']) in leaves}
    photo = s.compose()
    s.lights = [p for p in lights if not any(g and os.path.basename(p).startswith(g) for g in gone)]
    truth = s.compose(rows=stay)
    objects, masks = [], {}
    for n, (slot, part, kind, name, action, new) in enumerate(c['rows'], 1):
        a = seen[slot]
        if part != 'all':
            x, y, w, h = part
            k = np.zeros_like(a)
            k[y:y + h, x:x + w] = 1
            a = a * k
            if (slot, kind) == ('cushions', 'throw'):  # the throw is what is left when the cushions are out
                for x, y, w, h in [q[1] for q in c['rows'] if q[0] == slot and q[2] == 'cushions']:
                    a[y:y + h, x:x + w] = 0
        m = cv2.resize(a.astype(np.float32), size, interpolation=cv2.INTER_AREA) > 0.5
        ys, xs = np.nonzero(m)
        if len(ys) < 60:
            continue
        b = [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]
        masks[n] = m
        o = dict(id=n, kind=kind, name=name, action=action, box=[b[0] / size[0], b[1] / size[1], b[2] / size[0], b[3] / size[1]])
        if new:
            o['with'] = new
        objects.append(o)
    for kind, name, (x, y, w, h), ref in FIXED.get(cid, []):
        objects.append(dict(id=len(c['rows']) + len(objects) + 1, kind=kind, name=name, action='keep', fixed=True, box=[x / W, y / H, w / W, h / H], **({'reference': True} if ref else {})))
    masks[0] = np.zeros((size[1], size[0]), bool)
    for x, y, w, h in c.get('bad', []):
        k = SIDE / W
        masks[0][int(y * k):int((y + h) * k) + 1, int(x * k):int((x + w) * k) + 1] = True
    if cid == 'c1':  # the armchair hides the foot of the basket: where it stands is in the layer
        m = s.rd(next(r['layer'] for r in s.rows if r['slot'] == 'basket'))[..., 3] > 127
        ys, xs = np.nonzero(m)
        objects[0]['contact'] = [float((xs.min() + xs.max()) / 2 / W), float(ys.max() / H)]
    return small(photo), small(truth), dict(rec, objects=objects), masks
