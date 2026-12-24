#!/usr/bin/env python3
"""live_local.py: the server's real path, end to end, on one of our own rooms (DYR-R2; FB136, FB141).

  python3 scripts/room-design/live_local.py c1 --renderer gemini                       the dry run (the default): $0, no call
  python3 scripts/room-design/live_local.py c1 --renderer gemini --approve FB136 --cap-usd 1.00     the calls
  ... --see-from c1-see-flash38     the diagnosis the pilot paid for already ($0): the dry run then shows the real plan and sheet

What runs is the Worker's own code (site/api/src/room-design: routes, service, providers), started by live_server.mts with a
store in memory: the photo is read by the vision model, the plan is made from the ready ticks, the image model is asked, and
the second reader looks at the result. Nothing of it is a stand-in when --approve is given.

The dry run walks the same path with the server's `mock` models (no key, no call) and says what the live run would cost at the
most. A live run is refused without `--approve FB136 --cap-usd <n>`; `--cap-usd` is, as in pilot.py, the most the whole pilot
may have spent when this run ends, and the run also stops by itself at $4.70.

Money: through the pilot's own ledger (pilot.py Ledger, status/dyr-pilot-ledger.json), under its lock. The most the run can
cost is written BEFORE anything is sent, per provider, and settled to what the server counted for each call. A run that dies
on the way stays in the ledger at its worst, as `sending`: `pilot.py settle` closes it.

The room: one of the pilot's cases (pilot.py case c1 ...), by its code. Its photo, the plan and the result are only in the
scratch folder (DYR_WORK). The keys come from the environment (GEMINI_API_KEY; BYTEPLUS_ARK_API_KEY, or the pilot's
Seedream_api_key) and are never printed or written. The guide is the server's own (`apart`), or with `--guide dim` the same shapes over a dimmed copy of the photo.
Every prompt that is sent, and every picture a model gives back (also one the gate then refuses), is kept beside the plan.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import export_catalog as X  # noqa: E402
import pilot as PL  # noqa: E402

ACCOUNT = {'gemini': 'google', 'gemini-see': 'google', 'gemini-check': 'google', 'seedream': 'byteplus'}


def server(job, live):
    env = {k: v for k, v in os.environ.items() if k in ('PATH', 'HOME', 'LANG', 'TMPDIR', 'NODE_EXTRA_CA_CERTS', 'HTTPS_PROXY', 'https_proxy', 'HTTP_PROXY', 'http_proxy', 'NO_PROXY', 'no_proxy', 'SSL_CERT_FILE')}
    if live:  # the keys go to the child's environment only: never to an argument, a file or the screen
        env['GEMINI_API_KEY'] = (os.environ.get('GEMINI_API_KEY') or '').strip()
        env['BYTEPLUS_ARK_API_KEY'] = (os.environ.get('BYTEPLUS_ARK_API_KEY') or os.environ.get('Seedream_api_key') or os.environ.get('ARK_API_KEY') or '').strip()
    r = subprocess.run([os.path.join(PL.REPO, 'site', 'node_modules', '.bin', 'tsx'), '--tsconfig', os.path.join(HERE, 'tsconfig.json'), os.path.join(HERE, 'live_server.mts')],
                       input=json.dumps(job), capture_output=True, text=True, cwd=HERE, env=env, timeout=900)
    line = next((x for x in reversed(r.stdout.strip().splitlines()) if x.startswith('{')), None)
    if r.returncode or not line:
        raise RuntimeError('live_server.mts gave no answer: ' + PL.hide(next((x for x in r.stderr.splitlines() if 'Error' in x), 'no word')))
    return json.loads(line)


def dim_guide(photo, sheet, plan, yellow=False, quiet=False, name='guide-dim.jpg'):
    """the designer's plan B (design-check-dyr-r3, section 2): the server's own shapes over a grey, dimmed copy of the photo, so the
    model sees the room under every outline and nothing of the copy can be taken for the picture to edit.
    yellow: the base on the floor stays yellow, as the wording of `apart` says; else it is magenta at 25%, as the wording of `over` says.
    quiet: no whole frame and no number in a circle (a closed bright shape and a numeral are what an image model copies most
    readily): four thin corner ticks mark each outline's extent, and the text's place in percent says which product is which"""
    import cv2
    import numpy as np
    im, g = cv2.imread(photo), cv2.imread(sheet)
    out = (cv2.cvtColor(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR).astype(np.float32) * 0.55)
    drawn = np.abs(g.astype(np.int32) - 32).sum(axis=2) > 60
    base = drawn & (g[..., 0] < 80) & (g[..., 1] > 150) & (g[..., 2] > 200)
    cyan = drawn & (g[..., 0] > 200) & (g[..., 2] < 80)
    keep = (cyan if quiet else drawn & ~base)
    out[keep] = g[keep]
    out[base] = g[base] if yellow else out[base] * 0.75 + np.float32([168, 0, 255]) * 0.25
    if quiet:
        # where a frame or a number's circle lay over the stripes, the stripes go on (the sheet's own pattern)
        stripe = max(6, round(max(im.shape[:2]) * 0.006))
        yy, xx = np.mgrid[0:im.shape[0], 0:im.shape[1]]
        inside = cv2.morphologyEx(cyan.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((4 * stripe + 1, 4 * stripe + 1), np.uint8)) > 0
        hole = drawn & ~cyan & ~base & inside & ((xx + yy) % (2 * stripe) < stripe)
        out[hole] = (255, 212, 0)
    out = out.clip(0, 255).astype(np.uint8)
    if quiet:
        t = max(2, round(max(im.shape[:2]) * 0.002))
        for line in plan['lines']:
            for x, y, w, h in line['pieces']:
                k = round(0.22 * min(w, h))
                for cx, cy, sx, sy in ((x, y, 1, 1), (x + w, y, -1, 1), (x, y + h, 1, -1), (x + w, y + h, -1, -1)):
                    cv2.line(out, (round(cx), round(cy)), (round(cx + sx * k), round(cy)), (168, 0, 255), t)
                    cv2.line(out, (round(cx), round(cy)), (round(cx), round(cy + sy * k)), (168, 0, 255), t)
    path = os.path.join(os.path.dirname(sheet), name)
    with open(path, 'wb') as f:
        f.write(PL.jpeg_bytes(out, 92))
    return path


def cut_crops(photo, job, plan, a):
    """`items`: the crops the plan names, cut from the photo as the page's canvas would cut them (bare JPEGs), and for a dim guide the
    crop's own sheet over a dimmed copy of the crop. Written beside the plan, where the run reads them"""
    import cv2
    out = job['out_dir']
    im = cv2.imread(photo)
    for f in os.listdir(out):
        if f.startswith(('call-', 'crop-', 'guide-', 'part-')):
            os.remove(os.path.join(out, f))
    for c in plan['crops']:
        x, y, w, h = [int(v) for v in c['rect']]
        path = os.path.join(out, f"crop-{c['n']}.jpg")
        with open(path, 'wb') as f:
            f.write(PL.jpeg_bytes(im[y:y + h, x:x + w], 92))
        if a.guide != 'apart':
            line = next(l for l in plan['lines'] if l['n'] == c['n'])
            local = dict(lines=[dict(pieces=[[b[0] - x, b[1] - y, b[2], b[3]] for b in line['pieces']])])
            dim_guide(path, os.path.join(out, f"sheet-{c['n']}.png"), local, yellow=a.guide == 'dim-apart', quiet=a.marks == 'quiet', name=f"guide-{c['n']}.jpg")
    job['crops_dir'] = out
    if a.guide != 'apart':
        job['env']['ROOM_DESIGN_GUIDE'] = 'over' if a.guide == 'dim' else 'dim'
    print(f"  {len(plan['crops'])} crops cut: {out}/crop-<n>.jpg" + ('' if a.guide == 'apart' else ' and guide-<n>.jpg'))


def compose(photo, rec, out):
    """`items`: every crop's result put back into the photo, in the plan's order (a later product lies over an earlier one), only in
    its own regions and with a soft edge; everywhere else the photo's own pixels. No registration and no tone calibration here: the
    page does both (room-wheel section 3); a crop that came back shifted shows as a seam, and that is what to look for"""
    import cv2
    import numpy as np
    parts = (rec.get('run') or {}).get('parts')
    if not parts:
        return
    crops = {c['n']: c for c in rec['plan']['crops']}
    im = cv2.imread(photo).astype(np.float32)
    for p in parts:
        x, y, w, h = [int(v) for v in p['rect']]
        got = cv2.resize(cv2.imread(p['file']), (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)
        mask = np.zeros(im.shape[:2], np.float32)
        for rx, ry, rw, rh in crops[p['n']]['regions']:
            mask[max(y, int(ry)):min(y + h, int(ry + rh)), max(x, int(rx)):min(x + w, int(rx + rw))] = 1
        k = max(5, int(0.04 * min(w, h)) | 1)
        mask = cv2.GaussianBlur(cv2.erode(mask, np.ones((k, k), np.uint8)), (k, k), 0)[y:y + h, x:x + w, None]
        im[y:y + h, x:x + w] = im[y:y + h, x:x + w] * (1 - mask) + got * mask
    path = os.path.join(out, 'composed.jpg')
    cv2.imwrite(path, im.clip(0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
    print('  the composed picture (the crops put back into the photo):', path)


def paste_products(photo, plan, cat, out):
    """`composite`: each product cut out of OUR OWN studio still (never a supplier's photo: the catalogue folder holds only stills the
    registry calls live or ready) by the pilot's still_mask (GrabCut against the cream backdrop, the soft shadow left out), brought to
    its outline's size and pasted into the photo at its place: its height is the outline's (a cushion: its width), its own proportions
    kept, its foot on the outline's foot (on a wall: its middle on the outline's middle). No frame, no number, no stripe.
    Writes composed-input.jpg and pasted.json (where every piece was put, for the measure after the call)"""
    import cv2
    import numpy as np
    im = cv2.imread(photo).astype(np.float32)
    put = []
    for line in plan['lines']:
        if not line['n']:
            continue
        still = cv2.imread(os.path.join(cat, 'room-design', 'stills', line['product_id'] + '.jpg'))
        m = PL.still_mask(still)
        m = cv2.resize(np.asarray(m, np.uint8), (still.shape[1], still.shape[0]), interpolation=cv2.INTER_NEAREST)
        ys, xs = np.nonzero(m)
        cut, a = still[ys.min():ys.max() + 1, xs.min():xs.max() + 1], m[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32)
        # a white thing on the cream backdrop is where the cut fails (a cushion came out as half of itself, 2026-12-24): a soft
        # or round thing that fills less than 0.7 of its own box is said so, loudly, and the eye decides
        fill = float(a.mean())
        if line['icon'] not in ('lamp', 'candles') and fill < 0.7:
            print(f"  ALPHA DOUBTFUL: {line['product_id']} fills {fill:.2f} of its box in its still: look at it in the composed picture")
        for x, y, w, h in line['pieces']:
            k = (w / cut.shape[1]) if line['icon'] in ('cushions', 'throw') else (h / cut.shape[0])
            pw, ph = max(2, round(cut.shape[1] * k)), max(2, round(cut.shape[0] * k))
            x0 = round(x + w / 2 - pw / 2)
            y0 = round(y + h / 2 - ph / 2) if line['icon'] == 'art' else round(y + h - ph)
            x0, y0 = max(0, min(im.shape[1] - pw, x0)), max(0, min(im.shape[0] - ph, y0))
            piece = cv2.resize(cut, (pw, ph), interpolation=cv2.INTER_AREA).astype(np.float32)
            alpha = cv2.GaussianBlur(cv2.resize(a, (pw, ph), interpolation=cv2.INTER_AREA), (0, 0), 0.8)[..., None]
            im[y0:y0 + ph, x0:x0 + pw] = im[y0:y0 + ph, x0:x0 + pw] * (1 - alpha) + piece * alpha
            put.append(dict(n=line['n'], kind=line['icon'], box=[x0, y0, pw, ph], outline=[round(v) for v in (x, y, w, h)], still_share=round(float(m.mean()), 3)))
    path = os.path.join(out, 'composed-input.jpg')
    with open(path, 'wb') as f:
        f.write(PL.jpeg_bytes(im.clip(0, 255).astype(np.uint8), 92))
    PL.save(os.path.join(out, 'pasted.json'), put)
    print('  the picture with the products pasted in, that the model is asked to finish (look at it before paying):', path)
    return path


def moved(out, rec):
    """`composite`, after the call: how far each pasted product moved or changed, in code, against the picture that was sent. The shift
    is a phase correlation of the product's own patch; `changed` is the mean difference inside it (0..255): a product that was redrawn
    or resized shows in both. Printed and written to moved.json; the eye decides until the numbers have a history"""
    import cv2
    import numpy as np
    pic = (rec.get('run') or {}).get('picture')
    if not pic:
        return
    a = cv2.imread(os.path.join(out, 'composed-input.jpg'))
    b = cv2.resize(cv2.imread(pic), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_AREA)
    rows = []
    for p in PL.load(os.path.join(out, 'pasted.json')):
        x, y, w, h = p['box']
        ga, gb = (cv2.cvtColor(i[y:y + h, x:x + w], cv2.COLOR_BGR2GRAY).astype(np.float32) for i in (a, b))
        (dx, dy), _ = cv2.phaseCorrelate(ga, gb)
        rows.append(dict(n=p['n'], kind=p['kind'], shift_px=[round(dx, 1), round(dy, 1)], shift_share=round(float(np.hypot(dx, dy) / max(w, h)), 3), changed=round(float(np.abs(ga - gb).mean()), 1)))
        print(f"  pasted {p['n']} {p['kind']}: moved {rows[-1]['shift_px']} px ({100 * rows[-1]['shift_share']:.1f}% of its size), changed {rows[-1]['changed']}")
    PL.save(os.path.join(out, 'moved.json'), rows)


def show(rec):
    d, p = rec.get('diagnose') or {}, rec.get('plan') or {}
    if d:
        print(f"  the diagnosis, {d['ms'] / 1000:.1f} s: {len(d['objects'])} things, free {d['free']}, anchors {d['anchors']}, light {d['light']}; asks {'nothing' if not d['ask'] else d['ask']['kind']}")
        print('   ', ' '.join(d['objects']))
    if rec.get('guide'):
        print('  the sheet that goes as image 2 (look at it before paying):', rec['guide'])
    if rec.get('menu'):
        print('  the tiles:', ' '.join(rec['menu']))
    if p:
        print(f"  the plan: {p['steps']}, {p['outs']} leave, total {p['total_agorot'] / 100:.0f} ILS")
        for l in p['lines']:
            print(f"    {l['n'] or '-'} {l['icon']:9s} {l['from']:7s} {l['where'] or 'list only':9s} {l['product_id']}")
    for c in rec.get('calls') or []:
        print(f"  call {c['role']:6s} {c['provider']:12s} ${c['cost_micros'] / 1e6:.4f}  {c['ms'] / 1000:.1f} s  {c['fault'] or 'ok'}")
    for p in (rec.get('run') or {}).get('parts') or []:
        print(f"  the second reader, crop {p['n']}:", json.dumps(p.get('verdict'), ensure_ascii=False)[:400])
    if rec.get('run'):
        r = rec['run']
        print(f"  the run, {r['ms'] / 1000:.1f} s: HTTP {r['status']}  {json.dumps(r.get('job') or r.get('failed'), ensure_ascii=False)}")
        if r.get('verdict'):
            print('  the second reader:', json.dumps(r['verdict'], ensure_ascii=False)[:600])
        if r.get('picture'):
            print('  the picture as the model gave it (the page puts the photo back around the regions of plan.json):', r['picture'])
    if rec.get('error'):
        print('  STOPPED:', PL.hide(rec['error']))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('room')
    ap.add_argument('--renderer', choices=['gemini', 'seedream'], required=True)
    ap.add_argument('--cleaner', choices=['gemini', 'seedream'])
    ap.add_argument('--passes', choices=['one', 'two', 'items', 'composite'], default='one', help='items: one call a product, on a crop of the photo cut here, put back here. composite: the products are cut out of our own stills and pasted in here, and one call finishes the picture (no guide)')
    ap.add_argument('--check', choices=['advise', 'enforce', 'off'], default='advise')
    ap.add_argument('--see', choices=['flash', 'lite'], default='flash')
    ap.add_argument('--style')
    ap.add_argument('--ticks', help='icons, comma separated (default: the ready ticks)')
    ap.add_argument('--cap', type=int, default=4, help='products in one picture')
    ap.add_argument('--see-from', help="a pilot `see` job whose paid answer is the diagnosis (c1-see-flash38): no call to the reader, and the very sheet that was looked at is what is sent")
    ap.add_argument('--allow', help='products let into the style by name, comma separated, as room.json `allow` does in the pilot: a technical check, never the look of the style')
    ap.add_argument('--guide', choices=['apart', 'dim', 'dim-apart'], default='apart', help="apart: the server's dark sheet. dim: the designer's plan B, the same shapes over a dimmed grey copy of the photo, sent as the page would send a guide drawn over the photo, with the wording of `over`. dim-apart: the same picture with the wording of `apart` (the hybrid: the base yellow, image 2 said to be a grey copy)")
    ap.add_argument('--marks', choices=['full', 'quiet'], default='full', help='quiet (dim guides only): corner ticks instead of whole frames and no number badges: less for a model to copy')
    ap.add_argument('--old-size', action='store_true', help='a product that replaces a bigger thing is told how much smaller it is (ROOM_DESIGN_OLD_SIZE=on, a draft sentence)')
    ap.add_argument('--tag', default='a', help='a letter that tells runs of the same setting apart')
    ap.add_argument('--approve')
    ap.add_argument('--cap-usd', type=float)
    a = ap.parse_args(argv)
    if not PL.ROOM_ID.match(a.room) or a.room[0] != 'c':
        raise SystemExit('one of our own rooms only (c0..c9): a visitor\'s or the owner\'s photo is not for this tool')
    photo = PL.rdir(a.room, 'work.jpg')
    if not os.path.exists(photo):
        raise SystemExit(f'{a.room}: no photo (pilot.py case {a.room})')
    room, meta = PL.load(PL.rdir(a.room, 'room.json')), PL.load(PL.rdir(a.room, 'meta.json'))
    live = a.approve is not None
    if live and (a.approve != PL.RULE or not a.cap_usd or a.cap_usd <= 0):
        raise SystemExit(f'a live run needs --approve {PL.RULE} and --cap-usd over 0; nothing was sent')
    if live and a.cap_usd > PL.CAP:
        raise SystemExit(f'the cap of the pilot is ${PL.CAP:.2f} ({PL.RULE}); nothing was sent')

    cat = os.path.join(PL.work(), 'live', 'catalog')
    if not os.path.exists(os.path.join(cat, 'room-design', 'catalog.json')):
        done, left = X.build(cat)
        print(f'the catalog: {len(done)} products with words and a still of ours, {len(left)} left out')
    see = None
    if a.see_from:
        see = PL.jdir(a.see_from, 'answer.json')
        if not a.see_from.startswith(a.room + '-see-') or not os.path.exists(see):
            raise SystemExit(f'{a.see_from}: no answer of a diagnosis of {a.room} in the scratch; nothing was sent')
    name = f"{a.room}-live-{a.passes}-{a.renderer}{'+' + a.cleaner if a.cleaner else ''}{'-' + a.guide if a.guide != 'apart' else ''}{'-quiet' if a.marks == 'quiet' else ''}{'-old' if a.old_size else ''}-{a.tag}"
    job = dict(photo=photo, catalog_dir=cat, out_dir=os.path.join(PL.work(), 'live', name), cap_usd=0, style=a.style, width_cm=(room.get('reference') or {}).get('width_cm'),
               focal35=room.get('focal35') or meta.get('focal35'), height_cm=room.get('height_cm'), see_answer=see, allow=a.allow.split(',') if a.allow else None,
               ref=dict(kind=room['reference']['kind'], a=dict(x=room['reference']['a'][0] * meta['w'], y=room['reference']['a'][1] * meta['h']), b=dict(x=room['reference']['b'][0] * meta['w'], y=room['reference']['b'][1] * meta['h'])) if room.get('reference') else None, ticks=a.ticks.split(',') if a.ticks else None,
               env=dict(ROOM_DESIGN_RENDERER=a.renderer, ROOM_DESIGN_CLEANER=a.cleaner, ROOM_DESIGN_PASSES=a.passes, ROOM_DESIGN_GUIDE='apart', ROOM_DESIGN_CHECK=a.check, ROOM_DESIGN_SEE_MODEL=a.see,
                        ROOM_DESIGN_CAP=str(a.cap), ROOM_DESIGN_OLD_SIZE='on' if a.old_size else None, ROOM_DESIGN_MARKS='quiet' if a.marks == 'quiet' and a.guide == 'dim-apart' else None))
    print(f'{name}: the dry walk (the server\'s mock models, no call)')
    dry = server(dict(job, mode='mock'), False)
    if a.passes == 'items' and (dry.get('plan') or {}).get('crops'):
        cut_crops(photo, job, dry['plan'], a)
        dry = server(dict(job, mode='mock'), False)
        compose(photo, dry, job['out_dir'])
    elif a.passes == 'composite' and (dry.get('plan') or {}).get('composed'):
        job['guide_file'] = paste_products(photo, dry['plan'], cat, job['out_dir'])
        for f in os.listdir(job['out_dir']):
            if f.startswith('call-'):
                os.remove(os.path.join(job['out_dir'], f))
        dry = server(dict(job, mode='mock'), False)
    elif a.guide != 'apart' and dry.get('guide'):
        job['guide_file'] = dim_guide(photo, dry['guide'], dry['plan'], yellow=a.guide == 'dim-apart', quiet=a.marks == 'quiet')
        job['env']['ROOM_DESIGN_GUIDE'] = 'over' if a.guide == 'dim' else 'dim'
        # the walk again, as the paid run will go: the prompt and the images it writes are the very ones that will be sent
        for f in os.listdir(job['out_dir']):  # what the first walk wrote of a dark sheet is not what will be sent
            if f.startswith('call-'):
                os.remove(os.path.join(job['out_dir'], f))
        dry = server(dict(job, mode='mock'), False)
        print('  plan B, the guide over a dimmed copy of the photo (look at it before paying):', job['guide_file'])
    show(dry)
    print(f"  what the paid run sends, to read before paying: {job['out_dir']}/call-1-*.prompt.txt and call-1-*-image-*")
    w = dry['worst_micros']
    worst = {'google': 0, 'byteplus': 0}
    worst['google'] += w['see'] + 2 * w['check']
    n = len((dry.get('plan') or {}).get('crops') or []) if a.passes == 'items' else 1
    worst['google'] += (n - 1) * 2 * w['check']
    worst[ACCOUNT[a.renderer]] += n * 2 * w['render']
    if a.passes == 'two':
        worst[ACCOUNT[a.cleaner or a.renderer]] += 2 * w['clean']
    worst = {k: round(v / 1e6, 4) for k, v in worst.items() if v}
    total = round(sum(worst.values()), 4)
    L = PL.Ledger()
    print(f"at the most ${total:.3f} ({worst}): the diagnosis, and two tries of every pass and the check; the pilot has spent ${L.spent():.3f}, and stops at ${PL.STOP:.2f}")
    if dry.get('error'):
        raise SystemExit('the dry walk stopped: nothing would be sent')
    if not live:
        print('dry run, no call was made')
        return
    missing = [k for k, ok in (('GEMINI_API_KEY', os.environ.get('GEMINI_API_KEY')), ('BYTEPLUS_ARK_API_KEY or Seedream_api_key', 'byteplus' not in worst or os.environ.get('BYTEPLUS_ARK_API_KEY') or os.environ.get('Seedream_api_key') or os.environ.get('ARK_API_KEY'))) if not ok]
    if missing:
        raise SystemExit('not in the environment: ' + ', '.join(missing) + '; nothing was sent')
    with PL.locked(L.path):
        L = PL.Ledger()
        top = min(a.cap_usd, PL.STOP)
        if any(L.d['stopped'].get(p) for p in worst):
            raise SystemExit(f"STOP: a provider is stopped in the ledger ({L.d['stopped']}); pilot.py resume opens it. Nothing was sent")
        if any((L.d['jobs'].get(f'{name}-{p}') or {}).get('state') for p in worst):
            raise SystemExit(f'{name} is in the ledger already: a run is paid once (another --tag for a new one). Nothing was sent')
        if L.spent() + total > top:
            raise SystemExit(f'STOP: ${L.spent():.3f} spent, and this run costs up to ${total:.3f}: over ${top:.2f}. Nothing was sent')
        # the cost is written before the call: a crash never pays twice, and never pays unseen
        for p, usd in worst.items():
            L.set(f'{name}-{p}', state='sending', account=p, mode='live', model=a.renderer, est_usd=usd, cost_usd=usd, started=PL.now(), store=False,
                  note='the server\'s own path (live_local.py): the cost of every call of this provider in the run')
        L.event(f'{name}: sending, up to ${total:.3f}')
        try:
            rec = server(dict(job, mode='live', cap_usd=total), True)
            compose(photo, rec, job['out_dir'])
            if a.passes == 'composite':
                moved(job['out_dir'], rec)
        except Exception as e:  # nobody saw how it ended: it stays at its worst
            L.event(f'{name}: no end was seen ({PL.hide(str(e))}); it stays at its worst (pilot.py settle)')
            raise SystemExit(f'{name}: the run died; the ledger keeps it at its worst')
        show(rec)
        paid = {p: 0.0 for p in worst}
        for c in rec.get('calls') or []:
            paid[ACCOUNT.get(c['provider'], 'google')] = paid.get(ACCOUNT.get(c['provider'], 'google'), 0.0) + c['cost_micros'] / 1e6
        ok = bool((rec.get('run') or {}).get('picture'))
        for p in worst:
            calls = [dict(role=c['role'], model=c['model'], usd=round(c['cost_micros'] / 1e6, 5), s=round(c['ms'] / 1000, 1), http=c['http'], fault=c['fault']) for c in rec.get('calls') or [] if ACCOUNT.get(c['provider'], 'google') == p]
            L.set(f'{name}-{p}', state='generated' if ok else 'failed-billed', cost_usd=round(paid.get(p, 0.0), 5), calls=calls,
                  result=dict(picture=ok, verdict=(rec.get('run') or {}).get('verdict'), run=(rec.get('run') or {}).get('job') or ((rec.get('run') or {}).get('failed') or {}).get('error'), stopped=PL.hide(rec['error']) if rec.get('error') else None))
            if any(c['fault'] == 'money' for c in calls):
                L.d['stopped'][p] = f'{name}: the provider says it has no credit or quota left'
                L.write()
        L.event(f"{name}: {'a picture' if ok else 'no picture'}, ${sum(paid.values()):.4f}")
        print(f"spent ${L.spent():.3f} of ${PL.STOP:.2f}: {L.d['by_provider']}")


if __name__ == '__main__':
    main()
