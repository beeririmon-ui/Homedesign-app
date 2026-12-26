"""fb149_clay.py: the clay boxes of the defaults set on 2026-12-26 from the FB147 rulings (FB149), at $0, no image call.

usage:
  HD_SCRATCH=<scratch>/hd python3 scripts/render/fb149_clay.py [--out assets/renders/fb128-rooms-2026-12-19/fb149-clay-boxes.json]

Rows: data/leads/fb147-2026-12-25/rulings.json blocked_slots with ruling product / product_fb147 (the mediterranean kitchen
floor vase is out: FB149 left it empty), as now recorded as the default (picks[0]) in data/selections. Each default is placed
at its size (the ruling's size where it gives one, else the card) in every clay frame of its room that data/slots lists for the
slot, with fb135_clay.one() (the srcb_clay.py method). A frame whose clay already holds the same card is skipped. The clay
files are not changed: run_list.py applies this file over them (clay_of, as srcb-clay-boxes.json).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import clay_fb101 as CF  # noqa: E402
import common as C  # noqa: E402
import fb135_clay as F35  # noqa: E402
import run_list as RL  # noqa: E402

OUT = 'assets/renders/fb128-rooms-2026-12-19/fb149-clay-boxes.json'
RF = 'data/leads/fb147-2026-12-25/rulings.json'
# sizes the ruling states in words (cm); the rest come from the card
SIZE = {
    ('boho', 'kitchen', 'floor-vase'): dict(width=22, depth=22, height=60),   # 'd 22 x h 60, by the photo ratio' (the undersize exception)
    ('boho', 'master', 'framed-art'): None,                                     # the corn husk trio: its own boxes in fb67-trio-clay-boxes.json
    ('mediterranean', 'master', 'shelf-vase-left'): dict(width=20, depth=20, height=31),
    ('modern-country', 'master', 'candle-holders'): dict(width=13, depth=13, height=8.5),
    ('modern-country', 'work', 'desk-candle'): dict(width=8, depth=8, height=8),
    ('nordic', 'work', 'planter'): dict(width=35, depth=35, height=37),
    ('japandi', 'master', 'floor-lamp'): dict(width=29, depth=29, height=128),
    ('nordic', 'work', 'desk-tray'): dict(width=24, depth=17, height=1.8),
    ('japandi', 'bath', 'bath-mat'): dict(width=60, depth=40, height=1.5),     # '60 x 40, the long side parallel to the vanity'; a flat mat
}


def card(cid):
    p = glob.glob(os.path.join(REPO, 'data', 'products', '**', cid + '.json'), recursive=True)
    return json.load(open(p[0])) if p else None


def rows_wanted():
    d = RL.load(RF)
    out = []
    for i, b in enumerate(d['blocked_slots']):
        if b['ruling'] not in ('product', 'product_fb147') or (b['style'], b['room'], b['slot']) == ('mediterranean', 'kitchen', 'floor-vase'):
            continue
        key = (b['style'], b['room'], b['slot'])
        if key in SIZE and SIZE[key] is None:
            continue
        sel, _, _ = C.selection_for(b['style'], b['room'])
        pk = ((sel.get(b['slot']) or {}).get('picks') or [{}])[0]
        if pk.get('card_id') != b['card_id']:
            raise SystemExit(f'{key}: data/selections default is {pk.get("card_id")}, not {b["card_id"]}')
        cm = SIZE.get(key) or {k: v for k, v in (card(b['card_id']) or {}).get('dimensions_cm', {}).items() if v}
        if len(cm) < 3:
            cm = None  # no full size: only a frame whose clay already holds the card can pass (skipped there)
        out.append((key, dict(card_id=b['card_id'], option=pk.get('option'), cm=cm, sku=pk.get('sku') or '', src=f'{RF} blocked_slots[{i}]')))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=OUT)
    a = ap.parse_args(argv)
    hp, rooms = CF.house()
    rl = RL.load('status/run-list-2026-12-23.json')
    want = rows_wanted()
    F35.SKU_SIZE.update({k: v for k, v in want if v['cm']})
    real = RL.slot_defs
    rows, skipped = [], []
    for (st, rm, sl), r in want:
        for f in [x['frame'] for x in rl['frames'] if (x['style'], x['room']) == (st, rm) and x.get('plate')]:
            sdef = real(rm, st).get(sl) or {}
            if not RL.in_frame(sdef, f):
                continue
            raw = RL.clay_of(st, rm, f, raw=True) or {}
            old = next((p for p in raw.get('products') or [] if p['slot'] == sl), None)
            if old and old.get('card_id') == r['card_id'] and old.get('px'):
                skipped.append(dict(style=st, room=rm, frame=f, slot=sl, why='the clay already holds this card'))
                continue
            if not r['cm']:
                skipped.append(dict(style=st, room=rm, frame=f, slot=sl, why='no full size on the card or in the ruling: a box waits for sourcing', blocks=True))
                continue
            RL.slot_defs = lambda room, style, _f=f: {k: (dict(v, frames=[_f]) if k == sl else v) for k, v in real(room, style).items()}
            try:
                row = F35.one(st, rm, f, sl, 'FB149 default (' + r['src'] + ')', hp, rooms)
            finally:
                RL.slot_defs = real
            if row.get('error') == 'behind the camera':
                row['visible'] = False
            if row.get('record'):
                row['record']['note'] = 'FB149 default, 2026-12-26 (' + r['src'] + ')'
                row['record']['size_src'] = ('card SKU ' + r['sku'] + ' ' if r['sku'] else 'card ') + r['src']
            rows.append(row)
    doc = dict(id='fb149-clay-boxes-2026-12-26', date='2026-12-26', by='render session ($0, no image call)',
               rule='docs/studio-rules.md FB149 and ' + RF + ' blocked_slots (product, product_fb147); data/selections 2026-12-26',
               tool='scripts/render/fb149_clay.py (fb135_clay.one: clay_fb101 anchors/place/frame_uv/Raster, occlusion by the clay depth of the shell and fixed furniture)',
               read_by='scripts/render/run_list.py clay_of(): each row with visible=true replaces (or adds) the product record of its slot and leaves no_product; visible=false (behind the camera) moves the slot to not_visible',
               skipped=skipped, rows=rows)
    with open(os.path.join(REPO, a.out) if not os.path.isabs(a.out) else a.out, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    for r in rows:
        print(r['style'], r['room'], r['frame'], r['slot'], 'vis', r.get('visible'), r.get('clay_visible_share'), 'new', r.get('new_box_px'), r.get('error', ''))
    print('skipped', len(skipped))


if __name__ == '__main__':
    main()
