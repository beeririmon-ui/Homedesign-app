"""srcb_clay.py: the clay boxes of the defaults the designer approved outright in SRC-LAST round B, at $0, no image call.

usage:
  python3 scripts/render/srcb_clay.py [--out assets/renders/fb128-rooms-2026-12-19/srcb-clay-boxes.json]

Rows: status/design-rulings-src-last-b-2026-12-23.json A_defaults_14 rows with an outright yes (A1, A2, A3, A5, A6 replaced_by, A7;
A9 is recorded in data/selections but its slot is in no frame). Applied to data/selections on 2026-12-25 (coordinator task). Each
default is placed at its card SKU size in every clay frame of its room that data/slots lists for the slot (the hall's HT/HDx/HC read as
H0, run_list.in_frame), with fb135_clay.one() (clay_fb101 anchors/place/frame_uv/Raster against the clay depth). The clay files are
not changed: run_list.py applies this file over them (clay_of, as fb135-clay-boxes.json).
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import clay_fb101 as CF  # noqa: E402
import fb135_clay as F35  # noqa: E402
import run_list as RL  # noqa: E402

OUT = 'assets/renders/fb128-rooms-2026-12-19/srcb-clay-boxes.json'
RF = 'status/design-rulings-src-last-b-2026-12-23.json'
ROWS = {  # (style, room, slot): card, option, size of the SKU, the ruling row
    ('mediterranean', 'bath', 'ledge-planter'): dict(card_id='ledge-planter-aliexpress-terracotta-rim-pot-4pk-14x12', option=None,
                                                     cm=dict(width=13.7, depth=13.7, height=12), sku='12000047743649592', src=RF + ' A_defaults_14 A1'),
    ('modern-country', 'bath', 'ledge-planter'): dict(card_id='ledge-planter-aliexpress-terracotta-rim-pot-4pk-14x12', option=None,
                                                      cm=dict(width=13.7, depth=13.7, height=12), sku='12000047743649592', src=RF + ' A_defaults_14 A2'),
    ('japandi', 'bath', 'bath-bucket'): dict(card_id='bath-bucket-aliexpress-sauna-bucket-ladle-4l', option=None,
                                             cm=dict(width=26, depth=22, height=15), sku='12000056897338245', src=RF + ' A_defaults_14 A3 (the handle to 26 is drawn)'),
    ('mediterranean', 'hall', 'wall-hooks'): dict(card_id='wall-hooks-aliexpress-black-rail-5-tri-hooks-40', option={'color': '1pc'},
                                                  cm=dict(width=40, depth=7, height=12.7), sku='12000045922399150', src=RF + ' A_defaults_14 A5'),
    ('boho', 'hall', 'bench-cushion'): dict(card_id='bench-cushion-aliexpress-piped-bench-pad-110x40', option={'color': 'p-brown-18', 'size': '110x40x3-43x16x1in'},
                                            cm=dict(width=110, depth=40, height=3), sku='12000052705467298', src=RF + ' A_defaults_14 A6 replaced_by'),
    ('boho', 'bath', 'bin'): dict(card_id='bin-aliexpress-wood-veneer-round-bin-23x30', option={'color': 'c-a'},
                                  cm=dict(width=23, depth=23, height=30), sku='12000029448444424', src=RF + ' A_defaults_14 A7'),
}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=OUT)
    a = ap.parse_args(argv)
    hp, rooms = CF.house()
    rl = RL.load('status/run-list-2026-12-23.json')
    F35.SKU_SIZE.update(ROWS)
    real = RL.slot_defs
    rows = []
    for (st, rm, sl), r in ROWS.items():
        for f in [x['frame'] for x in rl['frames'] if (x['style'], x['room']) == (st, rm) and x.get('plate')]:
            sdef = real(rm, st).get(sl) or {}
            if not RL.in_frame(sdef, f):
                continue
            # fb135_clay.one() tests `frame in frames`: the hall alias frames (HT/HDx/HC for H0) are passed through
            RL.slot_defs = lambda room, style, _f=f: {k: (dict(v, frames=[_f]) if k == sl else v) for k, v in real(room, style).items()}
            try:
                row = F35.one(st, rm, f, sl, 'SRC-LAST round B default (' + r['src'] + ')', hp, rooms)
            finally:
                RL.slot_defs = real
            if row.get('error') == 'behind the camera':
                row['visible'] = False  # run_list.clay_of moves the slot to not_visible in this frame
            if row.get('record'):
                row['record']['note'] = 'SRC-LAST round B default, 2026-12-25 (' + r['src'] + ')'
                row['record']['size_src'] = 'card SKU ' + r['sku'] + ' ' + r['src']
            rows.append(row)
    doc = dict(id='srcb-clay-boxes-2026-12-25', date='2026-12-25', by='render-agent ($0, no image call)', rule=RF + ' A_defaults_14 (outright yes); data/selections 2026-12-25',
               tool='scripts/render/srcb_clay.py (fb135_clay.one: clay_fb101 anchors/place/frame_uv/Raster, occlusion by the clay depth of the shell and fixed furniture)',
               read_by='scripts/render/run_list.py clay_of(): each row with visible=true replaces (or adds) the product record of its slot and leaves no_product; visible=false (behind the camera) moves the slot to not_visible',
               rows=rows)
    with open(os.path.join(REPO, a.out) if not os.path.isabs(a.out) else a.out, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    for r in rows:
        print(r['style'], r['frame'], r['slot'], 'vis', r.get('visible'), r.get('clay_visible_share'), 'new', r.get('new_box_px'), r.get('error', ''))


if __name__ == '__main__':
    main()
