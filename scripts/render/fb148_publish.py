"""fb148_publish.py <style>/<room>/<frame> [...]: the FB148 layers of a frame into the repo ($0), the manifest, and the owner sheet.

Writes assets/renders/fb148-2026-12-25/<style>-<room>/: layers/, shadows/, light/ (<frame>/<slot>/<product>.png), defaults-<frame>.webp,
manifest-wheels-fb148-<frame>.json (status: waits on QA; HD_PUBLIC=0) and, for the room, sheets/<style>-<room>.jpg.
Rows of a published manifest stay by path (source "published"), nothing of them is copied or changed. RND2 is measured per option:
the option in place of its default changes no pixel outside the alpha, shadow and light of the two."""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fb148_run as F  # noqa: E402
import fb148_edge as W_ED  # noqa: E402
import wheel_fb128 as W  # noqa: E402

ROOT = 'assets/renders/fb148-2026-12-25'


def rect(b):
    return b


def rnd2(c, sid, full, full_l):
    st = c['steps'][sid]
    d0 = [k for k in W.order(c) if c['steps'][k]['slot'] == st['slot']]
    reg = np.zeros(full.shape[:2], bool)
    for k in [sid] + d0:
        L, S = W.lay(c, k)
        if L is None:
            continue
        reg |= (L[..., 3] > 0) | (S < 255)
        lp = os.path.join(W.sdir(c, k), 'light.png')
        if os.path.exists(lp):
            reg |= cv2.imread(lp).max(2) > 0
    sw = {st['slot']: sid}
    im = W.lit(c, W.all_defaults(c, sw), sw)
    return int(((np.abs(im.astype(int) - full_l.astype(int)).max(2) > 0) & ~reg).sum()), im


def frame(spec):
    st, rm, fr = spec.split('/')
    J, ids = F.runlist()
    cp = os.path.join(F.scr(), 'fb148', f'{st}-{rm}-{fr}', 'cfg.json')
    c = W.load_cfg(cp)
    c['steps'] = {k: v for k, v in c['steps'].items() if not k.startswith('f-') or v['kind'] == 'default'}        # a repaired default stays in the room picture (its file is in fixes/); the repair round of the published layers goes to fixes/, never into a room
    out = os.path.join(F.REPO, ROOT, f'{st}-{rm}')
    pub = F.PUB.get((st, rm, fr))
    pm = json.load(open(os.path.join(F.REPO, pub))) if pub else None
    full = W.all_defaults(c)
    full_l = W.lit(c, full)
    os.makedirs(out, exist_ok=True)
    cv2.imwrite(os.path.join(out, f'defaults-{fr}.webp'), full_l, [cv2.IMWRITE_WEBP_QUALITY, 90])
    layers, wheels, z, tiles = [], {}, 0, []
    for sid, s in c['steps'].items():
        d = W.sdir(c, sid)
        if not os.path.exists(os.path.join(d, 'layer.png')):
            continue
        if sid.startswith('f-'):      # the repaired default: a row that points to fixes/, nothing is written here
            fx = json.load(open(os.path.join(F.REPO, ROOT, 'fixes/index.json')))['rows']
            r = next((r for r in fx if r['slot'] == s['slot'] and f'/{st}-{rm}-{fr}/' in r['layer'] and r['role'] == 'default'), None)
            z += 10
            layers.append(dict(slot=s['slot'], product=s['product'], z=z, shadow_z=z - 1, source='fixes', **({'layer': r['layer'], 'shadow': r['shadow']} if r else {'missing': 'no row in fixes/index.json'})))
            continue
        if s.get('published'):
            z += 10
            r = next(r for r in pm['layers'] if r['slot'] == s['slot'])
            row = dict(slot=s['slot'], product=s['product'], z=z, shadow_z=z - 1, source='published', manifest=pub, layer=r['layer'], shadow=r['shadow'])
            if os.path.exists(os.path.join(d, 'layer.fb128.png')) and not np.array_equal(cv2.imread(os.path.join(d, 'layer.png'), -1), cv2.imread(os.path.join(d, 'layer.fb128.png'), -1)):
                row.update(source='the published layer repaired in code (scripts/render/fb148_fixpub.py)', previous=dict(layer=r['layer'], shadow=r['shadow']))
                for kind, fld in (('layer', 'layers'), ('shadow', 'shadows')):
                    rel = f'{fld}/{fr}/{s["slot"]}/{s["product"]}.png'
                    os.makedirs(os.path.dirname(os.path.join(out, rel)), exist_ok=True)
                    shutil.copy(os.path.join(d, kind + '.png'), os.path.join(out, rel))
                    row[kind] = rel
            layers.append(row)
            continue
        j = J[s['run_list_id']]
        name = s.get('product') or 'fixed-' + s['slot']
        if s.get('recolour') or (j.get('option') and s['kind'] == 'option' and j.get('default_card') == name):
            name += '--' + '-'.join(str(v) for v in (j.get('option') or {}).values()).lower().replace(' ', '-').replace('/', '-')
        row = dict(slot=s['slot'], product=s.get('product'), card=j.get('card'), option=j.get('option'), run_list_id=s['run_list_id'], step=sid)
        cp_ = os.path.join(F.REPO, j['card']) if j.get('card') else ''
        if os.path.isfile(cp_):
            cd = json.load(open(cp_))
            o_ = cd.get('options')
            hit = [v for v in (o_ if isinstance(o_, list) else []) if isinstance(v, dict) and v.get('sku') and j.get('option') and all(str(q) in json.dumps(v, ensure_ascii=False) for q in j['option'].values())]
            row['sku'] = hit[0]['sku'] if hit else F.sku_of(cd, j.get('option'))        # the drawn look is this SKU (null: the shop gives none)
        if j.get('substitution') and s['kind'] == 'default':
            row.update(substitution=j['substitution'], first_choice=j.get('first_choice'))
        if s.get('placeholder'):
            row['placeholder'] = dict(rule='FB145', site=j['placeholder'].get('site') if j.get('placeholder') else None)
        if s.get('qa'):
            row['qa'] = s['qa']
        for kind, fld in (('layer', 'layers'), ('shadow', 'shadows'), ('light', 'light')):
            p = os.path.join(d, kind + '.png')
            if os.path.exists(p):
                rel = f'{fld}/{fr}/{s["slot"]}/{name}.png'
                q = os.path.join(out, rel)
                os.makedirs(os.path.dirname(q), exist_ok=True)
                px = cv2.imread(p, cv2.IMREAD_UNCHANGED)
                v = 1           # FB150 (2026-12-29): a file that is in the repo is never written over; a changed layer gets the next name (--v2, --v3)
                while os.path.exists(q) and not np.array_equal(cv2.imread(q, cv2.IMREAD_UNCHANGED), px):
                    v += 1
                    rel = f'{fld}/{fr}/{s["slot"]}/{name}--v{v}.png'
                    q = os.path.join(out, rel)
                if not os.path.exists(q):
                    cv2.imwrite(q, px, [cv2.IMWRITE_PNG_COMPRESSION, 9])
                    print('new file', rel)
                row[kind] = rel
        cj = json.load(open(os.path.join(d, 'cut.json')))
        cj['edge_gates'] = W_ED.gates(s['slot'], *W.lay(c, sid))
        if not cj['edge_gates']['ok'] and not s.get('edge_ok') and s['slot'] not in ('floor-planter', 'planter'):      # leaves: the rough measure is for a smooth product
            raise SystemExit(f'{spec} {sid}: the edge gate fails {cj["edge_gates"]} (fix the cut, or note edge_ok in the cfg)')
        row['edge_gates'] = cj.get('edge_gates')
        if cj.get('recolour'):
            row['recolour'] = cj['recolour']
        row.update({k: cj.get(k) for k in ('alpha_px', 'alpha_255_px', 'shadow_px', 'bbox_px')})
        rec = json.load(open(os.path.join(d, 'rec.json'))) if os.path.exists(os.path.join(d, 'rec.json')) else {}
        if rec.get('register'):
            row['registration'] = rec['register']
            row['prompt_record'] = f'assets/prompts/fb148-wheels-2026-12-25/{rec["id"]}.json'
        if s['kind'] == 'default':
            z += 10
            row.update(z=z, shadow_z=z - 1, default=True)
            layers.append(row)
            wheels.setdefault(s['slot'], []).append(row)
        else:
            n, im = rnd2(c, sid, full, full_l)
            row.update(rnd2=dict(changed_outside=n), default=False)
            wheels.setdefault(s['slot'], []).append(row)
            tiles.append((s['slot'], name, im, cj['bbox_px'], n))
    waits = []
    for i in ids:
        j = J[i]
        if (j['style'], j['room'], j['frame']) == (st, rm, fr) and j['kind'] != 'still':
            sid = F.sid_of(j)
            s = json.load(open(cp))['steps'].get(sid, {})
            if not os.path.exists(os.path.join(c['_dir'], sid, 'layer.png')):
                why = s.get('dropped')
                if not why:
                    try:
                        F.guard(i, F.BASE_USD + F.NEW_USD, 'FB148', J, set(ids), 0, {})
                        why = 'waits on the default of its slot or on its still'
                    except F.Refused as e:
                        why = str(e)
                waits.append(dict(id=i, slot=j['slot'], kind=j['kind'], why=why))
    m = dict(id=f'{st}-{rm}-{fr}-wheels-fb148', frame=fr, room=rm, style=st, canvas=list(F.CANVAS), plate=c['plate'], created=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),
             status='waits on QA (FB148); HD_PUBLIC=0 only', compose='the plate, then per row in z order its shadow (multiply) and its layer (straight alpha); last the light rows (screen x (1 - every alpha))',
             previous=pub, layers=layers, wheels=wheels, missing=waits)
    json.dump(m, open(os.path.join(out, f'manifest-wheels-fb148-{fr}.json'), 'w'), indent=1, ensure_ascii=False)
    print(spec, 'layers', len(layers), 'options', len(tiles), 'rnd2', [t[4] for t in tiles], 'missing', len(waits))
    return full_l, tiles, spec


def sheet(parts, path):
    fs = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    ft = ImageFont.truetype(fs, 20) if os.path.exists(fs) else ImageFont.load_default()
    Wd, gap = 2000, 10
    rows = []
    for full, tiles, spec in parts:
        rows.append((cv2.resize(full, (Wd, round(Wd * 9 / 16)), interpolation=cv2.INTER_AREA), [], spec))
        tw, th = (Wd - 3 * gap) // 4, 0
        th = round(tw * 9 / 16)
        cells = []
        for slot, name, im, b, _ in tiles:
            w = float(np.clip(max((b[2] - b[0]) * 1.9, (b[3] - b[1]) * 1.6 * 16 / 9, 560), 0, 2720))
            h = w * 9 / 16
            x = int(np.clip((b[0] + b[2]) / 2 - w / 2, 0, 2720 - w))
            y = int(np.clip((b[1] + b[3]) / 2 - h / 2, 0, 1530 - h))
            cells.append((slot + ' 2', cv2.resize(im[y:y + int(h), x:x + int(w)], (tw, th), interpolation=cv2.INTER_AREA if w > tw else cv2.INTER_CUBIC)))
        for i in range(0, len(cells), 4):
            rows.append((None, cells[i:i + 4], ''))
    H = sum((r[0].shape[0] if r[0] is not None else r[1][0][1].shape[0] + 26) + gap for r in rows)
    sh = Image.new('RGB', (Wd, H), 'white')
    dr = ImageDraw.Draw(sh)
    y = 0
    for big, cells, spec in rows:
        if big is not None:
            sh.paste(Image.fromarray(big[..., ::-1]), (0, y))
            y += big.shape[0] + gap
        else:
            x = 0
            for t, im in cells:
                dr.text((x + 4, y + 1), t, fill='black', font=ft)
                sh.paste(Image.fromarray(im[..., ::-1]), (x, y + 24))
                x += im.shape[1] + gap
            y += cells[0][1].shape[0] + 26 + gap
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sh.save(path, quality=86)
    print('sheet', path, sh.size)


def x2(specs, path, w=470, h=300):
    """every layer at x2 of the frame px: the raw Gemini edit | the composite of the layer (for the pasted check)"""
    import fb148_cut as FC
    cells = []
    for spec in specs:
        name = spec.replace('/', '-')
        c = W.load_cfg(os.path.join(F.scr(), 'fb148', name, 'cfg.json'))
        c['steps'] = {k: v for k, v in c['steps'].items() if not k.startswith('f-') or v['kind'] == 'default'}
        for sid, s in c['steps'].items():
            if sid.startswith('f-'):
                continue
            d = W.sdir(c, sid)
            if not os.path.exists(os.path.join(d, 'layer.png')) or (s.get('published') and not os.path.exists(os.path.join(d, 'layer.fb128.png'))):
                continue
            b = json.load(open(os.path.join(d, 'cut.json')))['bbox_px']
            sw = {s['slot']: sid}
            im = W.lit(c, W.all_defaults(c, sw), sw)
            if s.get('published'):
                a0 = [cv2.imread(os.path.join(d, k + '.fb128.png'), -1) for k in ('layer', 'shadow')]
                E = W.compose(W.under_of(c, sid), [a0])
            elif os.path.exists(os.path.join(d, 'reg.png')):
                E = FC.edit_full(c, sid)[0]
            else:
                E = im
            # large pieces: the lower left part, where the contact is
            x = int(np.clip((b[0] + b[2]) / 2 - w / 2, 0, 2720 - w)) if b[2] - b[0] < w else int(np.clip((b[0] + b[2]) / 2 - w / 2, 0, 2720 - w))
            y = int(np.clip((b[1] + b[3]) / 2 - h / 2, 0, 1530 - h)) if b[3] - b[1] < h else int(np.clip((b[1] + b[3]) / 2 - h / 2, 0, 1530 - h))
            z = [cv2.resize(i[y:y + h, x:x + w], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC) for i in (E, im)]
            for q, t in zip(z, ('FB128 as published' if s.get('published') else 'raw edit', f'{sid} composite x2')):
                cv2.rectangle(q, (0, 0), (430, 24), (255, 255, 255), -1)
                cv2.putText(q, t, (5, 18), 0, .55, (0, 0, 0), 1, cv2.LINE_AA)
            cells.append(np.hstack([z[0], z[1]]))
    rows = [np.hstack([cells[i], np.full((2 * h, 12, 3), 255, np.uint8), cells[i + 1] if i + 1 < len(cells) else np.full_like(cells[i], 255)]) for i in range(0, len(cells), 2)]
    cv2.imwrite(path, np.vstack(rows), [1, 84])
    print('x2', path, len(cells))


if __name__ == '__main__':
    P = [frame(s) for s in sys.argv[1:]]
    a = sys.argv[1].split('/')
    sheet(P, os.path.join(F.REPO, ROOT, 'sheets', f'{a[0]}-{a[1]}.jpg'))
    x2(sys.argv[1:], os.path.join(F.REPO, ROOT, 'sheets', f'{a[0]}-{a[1]}-x2.jpg'))
