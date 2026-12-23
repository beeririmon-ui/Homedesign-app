"""fb135_clay.py: FB135 (owner, 2026-12-23) - the clay boxes of the four approved slot changes, recomputed at $0, no image call.

usage:
  HD_SCRATCH=<scratch>/hd python3 scripts/render/fb135_clay.py [--out assets/renders/fb128-rooms-2026-12-19/fb135-clay-boxes.json]

What it does: for every frame a changed slot is in (data/slots 1.2.1: hall nordic basket, master modern-country basket and
nightstand-vase, kids cushions), it reads the frame's clay (the repo copy of clay-index.json, else $HD_SCRATCH/fb101: the
modern-country master clays are not in the repo), builds the clay_fb101 camera from the clay's own camera record, places the
product box with clay_fb101.anchors() + place() at the size of the card SKU the slot names, projects it with frame_uv(), and
rasterises it alone (clay_fb101.Raster) against the clay depth.png, where only the shell and the fixed furniture occlude (the
other products of the hero are cleared, as is the old box of the slot itself). The clay files are not changed (their sha256 is
in clay-index.json): run_list.py applies this file over them (clay_of).

A box that changes by more than 5% (width, height or area of the frame box) against the clay's old record is flagged.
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
import run_list as RL  # noqa: E402

OUT = 'assets/renders/fb128-rooms-2026-12-19/fb135-clay-boxes.json'
RULE = 'docs/studio-rules.md FB135 (owner, 2026-12-23: "מאשר"); data/slots 1.2.1 (hall, master, kids)'
# the card SKU each changed slot names (the cards keep one dimensions_cm; the size of the SKU comes from data/slots 1.2.1)
SKU_SIZE = {
    ('nordic', 'hall', 'basket'): dict(card_id='basket-cj-jute-cotton-rope-cylinder-30-hall', option={'color': 'cotton-white', 'size': 'd26-h20'},
                                       cm=dict(width=26, depth=26, height=20), sku='CJYD195774301AZ',
                                       src='data/slots/hall.json by_style.nordic.slots.basket.default (D26 x H20)'),
    ('modern-country', 'master', 'basket'): dict(card_id='basket-aliexpress-seagrass-belly-handles-l-32x27-827735', option={'size': 'xxl-diameter-30cm'},
                                                 cm=dict(width=38, depth=38, height=35), sku='12000060799827737',
                                                 src='data/slots/master.json by_style.modern-country.slots.basket.default (XXL: belly 38, H 35)'),
    ('modern-country', 'master', 'nightstand-vase'): dict(card_id='nightstand-vase-cj-white-milk-jug-28', option=None,
                                                          cm=dict(width=15, depth=15, height=28), sku=None,
                                                          src='data/slots/master.json by_style.modern-country.slots.nightstand-vase.default (28 x 15)'),
}
CHANGES = [  # (style, room, frame, slot, what changed)
    ('nordic', 'hall', 'H0', 'basket', 'FB135 (1): D26 x H20 of the same card, at (0.95, 6.73); envelope d 26-34, h 20-30'),
    ('modern-country', 'master', 'MB1', 'basket', 'FB135 (2): under the oak shelf, (1.25, 17.95), frames [MB1, MB0]'),
    ('modern-country', 'master', 'MB0', 'basket', 'FB135 (2): as MB1'),
    ('modern-country', 'master', 'MB1', 'nightstand-vase', 'FB135 (3): the glossy white jug also in MB1'),
    ('modern-country', 'master', 'MB0', 'nightstand-vase', 'FB135 (3): the jug card 28 x 15 (the clay was built on the amphora 26)'),
] + [(st, rm, fr, 'cushions', 'FB135 (4): envelope square 35-45, lumbar 30 x 50 (the plan box is unchanged)')
     for st in RL.STYLE_ORDER for rm, fr in (('boy', 'K-boy'), ('girl', 'K-girl'))]
# the plate and the plan disagree with the clay's solid stand-ins here (the clay draws fixed pieces as solid boxes)
VIS_NOTE = {
    ('nordic', 'H0', 'basket'): ('the clay bench is a solid box (0.80-1.20 x 6.55-7.75 x 0-0.45) and the basket stands under it: the clay hides it; '
                                 'the approved plate shows the bench on legs and the floor under it, so the projected box is the job box'),
    ('modern-country', 'MB1', 'nightstand-vase'): ('the clay built-in covers the box; the approved plate shows the left nightstand top clear '
                                                   '(run-list held note, design-rulings-fb132 7): the projected box is the job box; eye check of the crop first'),
}


def cam_of(clay):
    c = clay['camera']
    return CF.Cam(c['id'], dict(loc=c['loc'], yaw=c['yaw_deg_left'], u0=c['u0'], v0=c['v0'], src=c.get('src')))


def occluders(clay, slot):
    """depth (m) of the shell and the fixed furniture only: the other products' pixels are cleared (inf)"""
    d = clay['_dir']
    dep = cv2.imread(os.path.join(d, 'depth.png'), cv2.IMREAD_UNCHANGED).astype(np.float64)
    ids = cv2.imread(os.path.join(d, f"ids-{clay['frame']}.png"), cv2.IMREAD_UNCHANGED)
    ids = ids[..., 0] if ids.ndim == 3 else ids
    names = json.load(open(os.path.join(d, f"ids-{clay['frame']}.json")))
    keep = np.zeros(ids.shape, bool)
    for n, v in names.items():
        if n.startswith(('shell-', 'fixed-')):
            keep |= ids == v
    m = np.where(dep >= 65535, np.inf, dep / 5000.0)
    m[~keep] = np.inf
    return m


def box_px(uv):
    W, H = RL.CANVAS
    u = CF.C.clip_box(uv)
    if not u:
        return None, None  # wholly outside the frame
    return [u[0] * W, u[2] * H, u[1] * W, u[3] * H], u


def change(old, new):
    if not old:
        return None
    ow, oh, nw, nh = old[2] - old[0], old[3] - old[1], new[2] - new[0], new[3] - new[1]
    r = dict(w=round(nw / ow - 1, 4) if ow else None, h=round(nh / oh - 1, 4) if oh else None,
             area=round(nw * nh / (ow * oh) - 1, 4) if ow * oh else None,
             centre_px=[round((new[0] + new[2] - old[0] - old[2]) / 2, 1), round((new[1] + new[3] - old[1] - old[3]) / 2, 1)])
    r['over_5pct'] = any(abs(v) > 0.05 for v in (r['w'], r['h'], r['area']) if v is not None)
    return r


def one(style, room, frame, slot, what, hp, rooms):
    clay = RL.clay_of(style, room, frame, raw=True)
    if not clay:
        return dict(style=style, room=room, frame=frame, slot=slot, error='no clay')
    src = os.path.relpath(clay['_dir'], REPO) if clay['_dir'].startswith(REPO) else clay['_dir'].replace(RL.SCR, '$HD_SCRATCH')
    sdef = RL.slot_defs(room, style).get(slot) or {}
    old = next((p for p in clay['products'] if p['slot'] == slot), None)
    sz = SKU_SIZE.get((style, room, slot))
    if sz:
        card_id, option, dims_cm = sz['card_id'], sz['option'], sz['cm']
    elif old:
        card_id, option, dims_cm = old['card_id'], old['option'], old['card_cm']
    else:
        return dict(style=style, room=room, frame=frame, slot=slot, error='no clay record and no SKU size')
    dims = {k: float(v) / 100 for k, v in dims_cm.items()}
    pm = sdef.get('plan_m')
    # K-girl: the kids slots and the K-girl clay are both in boy coordinates (clay_fb101 scene_for)
    an = CF.anchors(pm)
    boxes = []
    for k, a in an or []:
        b, shape, ssrc = CF.place(slot, k, a, dims, rooms, env=sdef.get('envelope_cm'))
        boxes.append((b, shape, ssrc))
    cam = cam_of(clay)
    uvs = [CF.frame_uv(cam, b) for b, _, _ in boxes]
    uvs = [u for u in uvs if u]
    if not uvs:
        return dict(style=style, room=room, frame=frame, slot=slot, clay=src, error='behind the camera')
    uv = [min(u[0] for u in uvs), max(u[1] for u in uvs), min(u[2] for u in uvs), max(u[3] for u in uvs)]
    rs = CF.Raster(cam)
    for b, shape, _ in boxes:
        if shape == 'cyl':
            rs.cyl((b[0] + b[1]) / 2, (b[2] + b[3]) / 2, max(b[1] - b[0], b[3] - b[2]) / 2, b[4], b[5], (200, 100, 50), slot)
        else:
            rs.box(b, (200, 100, 50), slot)
    mine = rs.inv > 0
    dprod = np.where(mine, 1.0 / np.where(mine, rs.inv, 1), np.inf)
    occ = occluders(clay, slot)
    vis = mine & (dprod <= occ * 1.002)
    full = int(mine.sum())
    shown = int(vis.sum())
    px_vis = None
    if shown:
        ys, xs = np.nonzero(vis)
        px_vis = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
    newpx, uvc = box_px(uv)
    oldpx = box_px(old['uv'])[0] if old and old.get('uv') else None
    if newpx is None:
        return dict(style=style, room=room, frame=frame, slot=slot, what=what, clay=src, error='the projected box is outside the frame', uv=uv)
    frames_ok = frame in (sdef.get('frames') or [frame])
    note = VIS_NOTE.get((style, frame, slot))
    visible = frames_ok and (shown / max(1, full) >= 0.15 or bool(note))
    rec = dict(slot=slot, card_id=card_id, option=option, placeholder=False, card_cm=dims_cm,
               size_src=('card SKU ' + (sz['sku'] or '') + ' ' + sz['src']) if sz else (old or {}).get('size_src'),
               boxes3d=[dict(box=[round(t, 4) for t in b], shape=s) for b, s, _ in boxes], uv=uv, uv_clipped=uvc,
               px=[round(v) for v in newpx] if visible else None, px_area=shown, label=(old or {}).get('label'),
               note='FB135 ' + (note or ''))
    return dict(style=style, room=room, frame=frame, slot=slot, what=what, clay=src, camera=clay['camera']['job_camera'],
                plan_m=pm, card_id=card_id, option=option, size_cm=dims_cm, old_box_px=[round(v) for v in oldpx] if oldpx else None,
                old_card_cm=(old or {}).get('card_cm'), old_visible=bool(old and old.get('px')),
                new_box_px=[round(v) for v in newpx], clay_visible_share=round(shown / max(1, full), 3), visible_px=px_vis,
                visible=visible, visibility_note=note, change=change(oldpx, newpx), record=rec)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=OUT)
    a = ap.parse_args(argv)
    hp, rooms = CF.house()
    rows = [one(*c, hp, rooms) for c in CHANGES]
    flagged = [r for r in rows if (r.get('change') or {}).get('over_5pct')]
    doc = dict(id='fb135-clay-boxes-2026-12-23', date='2026-12-23', by='render-agent ($0, no image call)', rule=RULE,
               tool='scripts/render/fb135_clay.py (clay_fb101 anchors/place/frame_uv/Raster, the clay camera record; occlusion by the clay depth of the shell and fixed furniture)',
               read_by='scripts/render/run_list.py clay_of(): each row with visible=true replaces (or adds) the product record of its slot and leaves not_visible',
               note='the clay files are unchanged (clay-index.json sha256). modern-country MB0/MB1 have no repo clay: their clay is $HD_SCRATCH/fb101 (the copy run_list.py reads)',
               over_5pct=[f"{r['style']} {r['frame']} {r['slot']}: w {r['change']['w']:+.1%}, h {r['change']['h']:+.1%}, area {r['change']['area']:+.1%}" for r in flagged],
               rows=rows)
    with open(os.path.join(REPO, a.out) if not os.path.isabs(a.out) else a.out, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    for r in rows:
        print(r['style'], r['frame'], r['slot'], 'vis', r.get('visible'), r.get('clay_visible_share'), 'old', r.get('old_box_px'), 'new', r.get('new_box_px'),
              (r.get('change') or {}), r.get('error', ''))
    print('over 5%:', doc['over_5pct'])


if __name__ == '__main__':
    main()
