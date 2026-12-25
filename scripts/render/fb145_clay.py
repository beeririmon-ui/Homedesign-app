"""fb145_clay.py: FB145 (owner, 2026-12-25) - the clay boxes of the 'as in the room, coming soon' placeholders, at $0, no image call.

usage:
  HD_SCRATCH=<scratch>/hd python3 scripts/render/fb145_clay.py [--out assets/renders/fb128-rooms-2026-12-19/fb145-clay-boxes.json]

What it does (the fb135_clay.py method): every selection slot whose placeholder carries rule 'FB145' (data/selections, the designer's
drawing spec of status/design-rulings-src-last-b-2026-12-23.json: hero_blockers, B, C, E) is placed in each clay frame of its style and
room at the spec's own size (placeholder.cm), with clay_fb101.anchors() + place(), projected with frame_uv() and rasterised alone
(clay_fb101.Raster) against the clay depth.png, where only the shell and the fixed furniture occlude. A slot is visible in a frame
when at least 15% of its box shows (as fb135_clay.py; the cut east mirror lamp in B1, 11%, is not counted, data/slots bath frame_note).
The clay files are not changed (their sha256 is in clay-index.json): run_list.py applies this file over them (clay_of): a visible row
replaces (or adds) the record of its slot, an invisible one moves the slot to not_visible. Leaning ladders: the plan box touches a
wall, so the width runs along that wall and the depth (the lean) away from it.

It also runs the clay check of the envelope changes of FB145: the towel ladders at 1.35 (nordic and modern-country were 150-170 in
data/slots by_style), and the for_manager 1 undersize default (a free-standing or hanging item up to 20% under its envelope after a
clay check, over it up to 10%): the three products the designer named (checks[], information only; no selection is changed here).
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import clay_fb101 as CF  # noqa: E402
import common as C  # noqa: E402
import fb135_clay as F35  # noqa: E402
import run_list as RL  # noqa: E402

OUT = 'assets/renders/fb128-rooms-2026-12-19/fb145-clay-boxes.json'
RULE = 'docs/studio-rules.md FB145 (owner, 2026-12-25: "לאשר את ההצעה"); status/design-rulings-src-last-b-2026-12-23.json'
ROOMS = ('hall', 'master', 'boy', 'girl', 'work', 'bath', 'kitchen')
VISIBLE = 0.15
# the for_manager 1 undersize default, checked on the three products the designer named (card size against the slot envelope)
UNDERSIZE = [
    dict(style='japandi', room='hall', slot='framed-art', card_id='framed-art-aliexpress-blank-canvas-scroll-walnut-rods-30x100-878035',
         cm=dict(width=30, depth=2, height=80), env_override={'h': [90, 90]}, ruling='SRC_HELD B (run_list.py): size 80 against 90 (-11%)', hanging=True,
         env_note='the 30 x 90 scroll of J3 / Bible 13.6 the ruling names; the data/slots base envelope is w 50-60, h 50-60 (a square frame), and no japandi hall frame (D0, HT, HC) lists the slot (its frames: H0)'),
    dict(style='boho', room='kitchen', slot='floor-vase', card_id='floor-vase-cj-indonesian-rattan-floor-vase-60',
         cm=dict(width=21.5, depth=21.5, height=60), ruling='B_conditional_9[3] (B4) replaced_by: the diameter by the photo ratio 21-22', hanging=False),
    dict(style='mediterranean', room='master', slot='shelf-vase-left', card_id='vase-aliexpress-vintage-distressed-clay-vase-589009',
         cm=dict(width=15, depth=15, height=31), ruling='B_conditional_9[6] (B7): diameter 15 against 18 (-17%)', hanging=False),
]


def frames_of(style, room):
    rl = RL.load('status/run-list-2026-12-23.json')
    return [f['frame'] for f in rl['frames'] if f['style'] == style and f['room'] == room and f.get('plate')]


def oriented(sid, k, a, dims, rooms, env):
    """clay_fb101.place(), except a box anchor that touches a wall: the width along the wall (a leaning ladder)"""
    if k == 'box':
        x0, x1, y0, y1, z0, z1 = a
        rm = CF.room_of(rooms, (x0 + x1) / 2, (y0 + y1) / 2)
        if rm and dims.get('width') and dims.get('depth'):
            w, d, h = dims['width'], dims['depth'], dims.get('height') or (z1 - z0)
            on_x = min(abs(x0 - rm['x'][0]), abs(x1 - rm['x'][1])) <= 0.03
            on_y = min(abs(y0 - rm['y'][0]), abs(y1 - rm['y'][1])) <= 0.03
            if on_x and not on_y:
                xs = (x1 - d, x1) if abs(x1 - rm['x'][1]) <= 0.03 else (x0, x0 + d)
                cy = (y0 + y1) / 2
                return (xs[0], xs[1], cy - w / 2, cy + w / 2, z0, z0 + h), 'box', 'FB145 spec W x D x H, width along the wall'
            if on_y and not on_x:
                ys = (y1 - d, y1) if abs(y1 - rm['y'][1]) <= 0.03 else (y0, y0 + d)
                cx = (x0 + x1) / 2
                return (cx - w / 2, cx + w / 2, ys[0], ys[1], z0, z0 + h), 'box', 'FB145 spec W x D x H, width along the wall'
    b, shape, src = CF.place(sid, k, a, dims, rooms, env=env)
    return b, shape, src.replace('card', 'FB145 spec')


def project(clay, slot, boxes):
    cam = F35.cam_of(clay)
    uvs = [u for u in (CF.frame_uv(cam, b) for b, _, _ in boxes) if u]
    if not uvs:
        return None
    uv = [min(u[0] for u in uvs), max(u[1] for u in uvs), min(u[2] for u in uvs), max(u[3] for u in uvs)]
    rs = CF.Raster(cam)
    for b, shape, _ in boxes:
        if shape == 'cyl':
            rs.cyl((b[0] + b[1]) / 2, (b[2] + b[3]) / 2, max(b[1] - b[0], b[3] - b[2]) / 2, b[4], b[5], (200, 100, 50), slot)
        else:
            rs.box(b, (200, 100, 50), slot)
    mine = rs.inv > 0
    dprod = np.where(mine, 1.0 / np.where(mine, rs.inv, 1), np.inf)
    vis = mine & (dprod <= F35.occluders(clay, slot) * 1.002)
    full, shown = int(mine.sum()), int(vis.sum())
    px_vis = None
    if shown:
        ys, xs = np.nonzero(vis)
        px_vis = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
    return dict(uv=uv, full=full, shown=shown, px_vis=px_vis)


def env_check(sdef, cm):
    """each envelope range the spec size can be read against: under (-), over (+), as fractions"""
    env = sdef.get('envelope_cm') or {}
    keys = dict(w='width', width='width', d='width', pot_d='width', shade_d='width', h='height', pot_h='height', l='depth')
    out = {}
    for k, v in env.items():
        if k not in keys or not cm.get(keys[k]):
            continue
        lo, hi = (v, v) if isinstance(v, (int, float)) else (v[0], v[-1]) if isinstance(v, list) and v and all(isinstance(x, (int, float)) for x in v) else (None, None)
        if lo is None:
            continue
        x = cm[keys[k]]
        out[k] = dict(spec=x, env=[lo, hi], under=round(x / lo - 1, 3) if x < lo else 0, over=round(x / hi - 1, 3) if x > hi else 0)
    return out


def one(style, room, frame, slot, sp, hp, rooms):
    clay = RL.clay_of(style, room, frame, raw=True)
    if not clay:
        return dict(style=style, room=room, frame=frame, slot=slot, error='no clay')
    src = os.path.relpath(clay['_dir'], REPO) if clay['_dir'].startswith(REPO) else clay['_dir'].replace(RL.SCR, '$HD_SCRATCH')
    sdef = RL.slot_defs(room, style).get(slot) or {}
    dims = {k: float(v) / 100 for k, v in sp['cm'].items()}
    an = CF.anchors(sdef.get('plan_m'))
    if not an:
        return dict(style=style, room=room, frame=frame, slot=slot, clay=src, error='no plan_m')
    boxes = [oriented(slot, k, a, dims, rooms, sdef.get('envelope_cm')) for k, a in an]
    pr = project(clay, slot, boxes)
    old = next((p for p in clay.get('products') or [] if p['slot'] == slot), None)
    was = 'product' if old else ('no_product' if any(x['slot'] == slot for x in clay.get('no_product') or []) else
                                 'missing' if any(x['slot'] == slot for x in clay.get('missing') or []) else 'absent')
    if not pr:
        return dict(style=style, room=room, frame=frame, slot=slot, clay=src, was=was, visible=False, why='behind the camera')
    newpx, uvc = F35.box_px(pr['uv'])
    share = pr['shown'] / max(1, pr['full'])
    visible = bool(newpx) and share >= VISIBLE
    rec = dict(slot=slot, card_id=None, option=None, placeholder='FB145', card_cm=sp['cm'],
               size_src='FB145 spec W x D x H (' + sp.get('ruling', '') + ')',
               boxes3d=[dict(box=[round(t, 4) for t in b], shape=s) for b, s, _ in boxes], uv=pr['uv'], uv_clipped=uvc,
               px=[round(v) for v in newpx] if visible and newpx else None, px_area=pr['shown'], label=(old or {}).get('label'),
               note='FB145 placeholder: ' + sp['spec_en'][:120])
    oldpx = F35.box_px(old['uv'])[0] if old and old.get('uv') else None
    return dict(style=style, room=room, frame=frame, slot=slot, clay=src, was=was, old_card=(old or {}).get('card_id'),
                plan_m=sdef.get('plan_m'), size_cm=sp['cm'], slot_frames=sdef.get('frames'), new_box_px=[round(v) for v in newpx] if newpx else None,
                old_box_px=[round(v) for v in oldpx] if oldpx else None, change=F35.change(oldpx, newpx) if newpx else None,
                clay_visible_share=round(share, 3), visible_px=pr['px_vis'], visible=visible,
                envelope=env_check(sdef, sp['cm']), record=rec)


def undersize_check(u, hp, rooms):
    rows = []
    for frame in frames_of(u['style'], u['room']):
        sdef = RL.slot_defs(u['room'], u['style']).get(u['slot']) or {}
        clay = RL.clay_of(u['style'], u['room'], frame, raw=True)
        an = CF.anchors(sdef.get('plan_m'))
        if not clay or not an:
            rows.append(dict(frame=frame, error='no clay' if not clay else 'no plan_m'))
            continue
        dims = {k: float(v) / 100 for k, v in u['cm'].items()}
        boxes = [oriented(u['slot'], k, a, dims, rooms, sdef.get('envelope_cm')) for k, a in an]
        pr = project(clay, u['slot'], boxes)
        if not pr:
            rows.append(dict(frame=frame, visible=False, why='behind the camera'))
            continue
        share = pr['shown'] / max(1, pr['full'])
        rows.append(dict(frame=frame, visible=share >= VISIBLE, clay_visible_share=round(share, 3), box_px=[round(v) for v in (F35.box_px(pr['uv'])[0] or [])],
                         visible_px=pr['px_vis'], fits_plan=all(b[1] - b[0] <= 1e-6 + (an[0][1][1] - an[0][1][0] if an[0][0] == 'box' else 9) for b, _, _ in boxes)))
    sd = RL.slot_defs(u['room'], u['style']).get(u['slot']) or {}
    env = env_check(dict(sd, envelope_cm=u['env_override']) if u.get('env_override') else sd, u['cm'])
    worst_under = min([v['under'] for v in env.values()] or [0])
    worst_over = max([v['over'] for v in env.values()] or [0])
    size_ok = worst_under >= -0.20 and worst_over <= 0.10
    shows = any(r.get('visible') for r in rows)
    return dict(u, envelope=env, under=worst_under, over=worst_over, frames=rows, size_ok=size_ok, shows_in_clay=shows,
                verdict=('passes the for_manager 1 default (-20% / +10%) and shows in the clay' if size_ok and shows else
                         'the size passes, but no frame of the room shows the slot in the clay' if size_ok else 'the size does not pass'),
                note='information only: the card is not put into data/selections here (its other conditions stay with the designer and sourcing)')


def specs():
    out = []
    for style in RL.STYLE_ORDER:
        for room in ROOMS:
            sel, files, _ = C.selection_for(style, room)
            for slot, s in sel.items():
                ph = s.get('placeholder')
                if isinstance(ph, dict) and str(ph.get('rule', '')).startswith('FB145'):
                    out.append((style, room, slot, ph, s.get('_src')))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=OUT)
    a = ap.parse_args(argv)
    hp, rooms = CF.house()
    rows, missing = [], []
    for style, room, slot, ph, src in specs():
        sp = dict(ph, ruling=ph.get('ruling', ''))
        fr = frames_of(style, room)
        got = [one(style, room, f, slot, sp, hp, rooms) for f in fr]
        rows += got
        if not any(r.get('visible') for r in got):
            missing.append(f'{style} {room} {slot}: visible in no frame ({", ".join(f"{r["frame"]} {r.get("clay_visible_share", r.get("error", r.get("why")))}" for r in got)})')
    checks = [undersize_check(u, hp, rooms) for u in UNDERSIZE]
    ladders = [r for r in rows if r['slot'] == 'towel-ladder']
    doc = dict(id='fb145-clay-boxes-2026-12-25', date='2026-12-25', by='render-agent ($0, no image call)', rule=RULE,
               tool='scripts/render/fb145_clay.py (fb135_clay.py method: clay_fb101 anchors/place/frame_uv/Raster on the clay camera record; occlusion by the clay depth of the shell and fixed furniture)',
               read_by='scripts/render/run_list.py clay_of(): a visible row replaces (or adds) the record of its slot; an invisible row moves it to not_visible',
               visible_rule=f'at least {VISIBLE:.0%} of the box shows past the shell and the fixed furniture',
               counts=dict(slots=len({(r['style'], r['room'], r['slot']) for r in rows}), frame_rows=len(rows), visible=sum(1 for r in rows if r.get('visible'))),
               not_visible_anywhere=missing,
               envelope_change=dict(what='towel-ladder: nordic and modern-country h 150-170 -> 130-135 (data/slots/bath.json by_style; the slot top is 1.35)',
                                    rows=[dict(style=r['style'], frame=r['frame'], visible=r.get('visible'), share=r.get('clay_visible_share'), box=r.get('new_box_px'), envelope=r.get('envelope')) for r in ladders]),
               undersize_default=dict(rule='for_manager 1 (status/design-rulings-src-last-b-2026-12-23.json), accepted by the manager as the default: '
                                           'a free-standing or hanging item may be up to 20% smaller than its envelope after a clay check; larger stays capped at 10%',
                                      checks=checks),
               rows=rows)
    with open(os.path.join(REPO, a.out) if not os.path.isabs(a.out) else a.out, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write('\n')
    for r in rows:
        print(r['style'], r['room'], r['frame'], r['slot'], 'vis', r.get('visible'), r.get('clay_visible_share'), r.get('new_box_px'), r.get('was'), r.get('error', ''))
    print('not visible anywhere:', missing)
    for c in checks:
        print('undersize', c['style'], c['slot'], c['under'], c['over'], c['verdict'], [(x['frame'], x.get('visible'), x.get('clay_visible_share')) for x in c['frames']])
    return 0


if __name__ == '__main__':
    sys.exit(main())
