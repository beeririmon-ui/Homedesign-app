"""fb67_trio_clay.py: the boho master corn husk trio (MB0, MB1), its three round clay boxes, computed at $0, no image call.

usage:
  python3 scripts/render/fb67_trio_clay.py [--out assets/renders/fb128-rooms-2026-12-19/fb67-trio-clay-boxes.json]

The ruling (status/design-rulings-fb67-2026-12-23.json corn_husk_trio, master-designer, binding) places three braided corn
husk rounds (40, 30 and 20 cm, one card, three SKUs) on the bed wall (Y 17.66) inside the terracotta arch, each on its own
hidden hook, depth 2 cm: the 40 at X -1.03..-0.63, Z 1.34..1.74; the 30 at X -0.72..-0.42, Z 1.10..1.40; the 20 at
X -0.57..-0.37, Z 1.42..1.62 (group 66 x 64, X -1.03..-0.37, Z 1.10..1.74). It replaces the seagrass leaf box (33 x 50).

The camera is the clay's own record (clay_fb101.Cam, as fb135_clay.py), the clay is the repo copy
(assets/renders/fb128-rooms-2026-12-19/boho/clay/master-MB0 and master-MB1, unchanged). Each round is projected with
clay_fb101.frame_uv() (its square bounding box: the round fills it edge to edge) and rasterised alone against the clay
depth, where only the shell and the fixed furniture occlude (fb135_clay.occluders). data/slots is not changed: the slot's
base plan_m belongs to the print pair, and the boho registration ("inside the terracotta arch", 60-100 x 60-90) governs
(the ruling's slot_note). run_list.py applies the rows of this file over the clay (clay_of), as it does FB135_BOXES.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import clay_fb101 as CF  # noqa: E402
import fb135_clay as F  # noqa: E402
import run_list as RL  # noqa: E402

OUT = 'assets/renders/fb128-rooms-2026-12-19/fb67-trio-clay-boxes.json'
RULING = 'status/design-rulings-fb67-2026-12-23.json corn_husk_trio'
WALL_Y = 17.66
DEPTH = 0.02
CARD = 'wall-decor-cj-braided-corn-husk-round-40'
HEAD_NOTE = ('the clay draws the bed head as a solid box to Z 1.15 (clay.json fixed-bed "head"); the ruling reads the headboard at 0.85, '
             'so in the clay the lowest 5 cm of the 30 (Z 1.10) sit behind it. The px box is the whole round; the approved plate decides '
             '(eye check of the crop before the paid call)')


def pieces():
    r = RL.load('status/design-rulings-fb67-2026-12-23.json')['corn_husk_trio']
    out = []
    for p in r['pieces']:
        sx, sz = p['spans']['x'], p['spans']['z']
        out.append(dict(d_cm=p['d_cm'], sku=r['skus'][str(p['d_cm'])], role=p['role'],
                        box=[round(sx[0], 4), round(sx[1], 4), WALL_Y, round(WALL_Y + DEPTH, 4), round(sz[0], 4), round(sz[1], 4)]))
    return r, out


def one(frame, ruling, ps):
    clay = RL.clay_of('boho', 'master', frame, raw=True)
    if not clay:
        return dict(style='boho', room='master', frame=frame, slot='framed-art', error='no clay')
    src = os.path.relpath(clay['_dir'], REPO)
    old = next((p for p in clay['products'] if p['slot'] == 'framed-art'), None)
    cam = F.cam_of(clay)
    occ = F.occluders(clay, 'framed-art')
    ids = cv2.imread(os.path.join(clay['_dir'], f'ids-{frame}.png'), cv2.IMREAD_UNCHANGED)
    ids = ids[..., 0] if ids.ndim == 3 else ids
    names = {v: k for k, v in json.load(open(os.path.join(clay['_dir'], f'ids-{frame}.json'))).items()}
    rows, uvs = [], []
    for p in ps:
        uv = CF.frame_uv(cam, p['box'])
        rs = CF.Raster(cam)
        rs.box(p['box'], (200, 100, 50), 'framed-art')
        mine = rs.inv > 0
        dprod = np.where(mine, 1.0 / np.where(mine, rs.inv, 1), np.inf)
        vis = mine & (dprod <= occ * 1.002)
        full, shown = int(mine.sum()), int(vis.sum())
        px, _ = F.box_px(uv) if uv else (None, None)
        uvs.append(uv)
        hid = mine & ~vis
        by = {}
        if hid.any():
            for v in np.unique(ids[hid]):
                by[names.get(int(v), str(int(v)))] = int((ids[hid] == v).sum())
            ys, _ = np.nonzero(hid)
        rows.append(dict(d_cm=p['d_cm'], sku=p['sku'], role=p['role'], box3d=p['box'], uv=uv,
                         px=[round(v) for v in px] if px else None,
                         px_size=[round(px[2] - px[0]), round(px[3] - px[1])] if px else None,
                         clay_visible_share=round(shown / max(1, full), 3),
                         **({'clay_hidden_by': by, 'clay_hidden_rows_px': [int(ys.min()), int(ys.max()) + 1],
                             'clay_note': HEAD_NOTE if 'fixed-bed' in by else None} if by else {})))
    uvs = [u for u in uvs if u]
    guv = [min(u[0] for u in uvs), max(u[1] for u in uvs), min(u[2] for u in uvs), max(u[3] for u in uvs)]
    gpx, guvc = F.box_px(guv)
    oldpx = F.box_px(old['uv'])[0] if old and old.get('uv') else None
    visible = all(r['clay_visible_share'] >= 0.15 for r in rows)
    rec = dict(slot='framed-art', card_id=CARD, option=None, placeholder=False,
               set='trio 40, 30 and 20', skus=[p['sku'] for p in ps],
               card_cm=dict(width=66, depth=2, height=64),
               size_src='FB67 corn_husk_trio group_box 66 x 64 (rounds 40, 30, 20; SKUs ' + ', '.join(p['sku'] for p in ps) + ')',
               boxes3d=[dict(box=p['box'], shape='box', round=True, d_cm=p['d_cm'], sku=p['sku']) for p in ps],
               uv=guv, uv_clipped=guvc, px=[round(v) for v in gpx] if visible else None, px_area=None, label=(old or {}).get('label'),
               pieces_px=[dict(d_cm=r['d_cm'], px=r['px']) for r in rows],
               note='FB67 trio: three round boxes (each the square bounding box of its round, depth 2 cm, own hidden hook); ' + RULING)
    return dict(style='boho', room='master', frame=frame, slot='framed-art', what='FB67 corn husk trio replaces the seagrass leaf box (33 x 50)',
                clay=src, camera=clay['camera']['job_camera'], card_id=CARD, ruling=RULING,
                frame_of_reference=ruling['frame_of_reference'], pieces=rows,
                old_box_px=[round(v) for v in oldpx] if oldpx else None, old_card_id=(old or {}).get('card_id'), old_card_cm=(old or {}).get('card_cm'),
                new_box_px=[round(v) for v in gpx], change=F.change(oldpx, gpx), visible=visible,
                held='price, stock and shipping of the trio stay held (the card has shipping for the 40 only): run_list.py SRC_HELD A2 B_sku n6',
                record=rec)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=OUT)
    a = ap.parse_args(argv)
    ruling, ps = pieces()
    rows = [one(fr, ruling, ps) for fr in ('MB0', 'MB1')]
    doc = dict(id='fb67-trio-clay-boxes-2026-12-23', date='2026-12-23', by='render-agent ($0, no image call)', rule=RULING,
               tool='scripts/render/fb67_trio_clay.py (clay_fb101 Cam/frame_uv/Raster from the clay camera record; occlusion as fb135_clay.py)',
               read_by='scripts/render/run_list.py clay_of(): each row with visible=true replaces the product record of its slot (as FB135_BOXES)',
               note='the clay files are unchanged (clay-index.json sha256); data/slots is unchanged (the ruling slot_note)', rows=rows)
    with open(os.path.join(REPO, a.out) if not os.path.isabs(a.out) else a.out, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')
    for r in rows:
        print(r['frame'], 'visible', r.get('visible'), 'old', r.get('old_box_px'), 'group', r.get('new_box_px'), r.get('change'))
        for p in r.get('pieces') or []:
            print('  ', p['d_cm'], p['px'], p['px_size'], 'vis', p['clay_visible_share'])


if __name__ == '__main__':
    main()
