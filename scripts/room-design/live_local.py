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

The room: one of the pilot's cases (pilot.py case c1 ...), or a photo the owner sent for the pilot (r1 ..., FB136) after somebody saw
that there are no people in it; by its code. For an r room `--eye` is the way: the first reader's answer is corrected by hand in
room.json, and the plan is made of the corrected list (eye_answer). Its photo, the plan and the result are only in the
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


def eye_answer(room, w, h):
    """room.json, corrected by eye, in the words of a first reader's answer (0..1000, [y, x]), so that the server plans from it at $0;
    and what leaves with no product in its place, which the server's own plan has no way to say (an icon only swaps). An object may
    have its `outline` ([x, y] shares), as it was drawn by eye. A thing that stays must have a kind no ticked icon swaps.
    (the answer, [{name, kind, box, mask} in px])"""
    k = lambda p: [round(min(1, max(0, p[1])) * 1000), round(min(1, max(0, p[0])) * 1000)]
    line = lambda v: dict(kind=v.get('kind', 'wall'), a=k(v['a']), b=k(v['b']))
    objs, out = [], []
    for o in room['objects']:
        x, y, bw, bh = o['box']
        if o['action'] == 'remove':
            out.append(dict(id=f"x{o['id']}", kind=o['kind'], name=o['name'], box=[round(x * w), round(y * h), round(bw * w), round(bh * h)],
                            **({'mask': [dict(x=round(a * w), y=round(b * h)) for a, b in o['outline']]} if o.get('outline') else {})))
            continue
        objs.append(dict(kind=o['kind'], name=o['name'], box=k([x, y]) + k([x + bw, y + bh]), mask=[k(q) for q in o['outline']] if o.get('outline') else None, hidden=bool(o.get('hidden')), sure=100,
                         **({'on': o['on']} if o.get('on') else {})))
    ref, wall = room.get('reference'), room.get('wall')
    return dict(photo='ok', room=room['room'], objects=objs, reference=line(ref) if ref else None, wall=line(wall) if wall else None, light=room['light'], windows=[k(b[:2]) + k([b[0] + b[2], b[1] + b[3]]) for b in room.get('windows') or []],
                floor=room.get('floor') or 'unknown', free=[dict(where=f['where'], box=k(f['box'][:2]) + k([f['box'][0] + f['box'][2], f['box'][1] + f['box'][3]])) for f in room.get('free') or []], anchors=[]), out


def eye_regions(plan, room, w, h):
    """where a thing leaves and its outline was drawn by eye, the picture may change only in that outline and a little around it
    (region_mask), not in the whole box: in a full room a box holds half of the things that stay"""
    drawn = [(o['box'], o['outline']) for o in room['objects'] if o.get('outline') and o['action'] != 'keep']
    for r in plan.get('regions') or []:
        if r['of'] != 'out':
            continue
        b = r.get('own') or r['box']
        hit = next((line for box, line in drawn if all(abs(u - v) <= 3 for u, v in zip([box[0] * w, box[1] * h, box[2] * w, box[3] * h], b))), None)
        if hit:
            r['outline'] = [[x * w, y * h] for x, y in hit]


def move_plan(plan, nudge, room=None, w=0, h=0):
    """a piece moved by hand is moved in the plan itself: its outline, its base and its region go with it, so that the page looks for
    it, measures it and takes its shadow where it was really pasted. With a room corrected by eye, what stays beside the new
    place is kept there too. (what was moved, for the server's own copy: [{n, box, by}])"""
    done = []
    for line in plan['lines']:
        for at, b in enumerate(sorted(line['pieces'], key=lambda q: q[0])):
            dx, dy = nudge.get((line['n'], at)) or nudge.get(line['n'], (0, 0))
            if not (dx or dy):
                continue
            was = list(b)
            done.append(dict(n=line['n'], box=was, by=[dx, dy]))
            near = lambda q: all(abs(u - v) < 1 for u, v in zip(q, was))
            for g in plan.get('geometry') or []:
                if g['n'] == line['n'] and near(g['box']):
                    g['box'] = [was[0] + dx, was[1] + dy, *was[2:]]
                    for f in g.get('foot') or []:
                        f.update(x=f['x'] + dx, y=f['y'] + dy)
            for r in plan['regions']:
                if r['of'] == 'in' and near(r['own']):
                    r['own'], r['box'] = [was[0] + dx, was[1] + dy, *was[2:]], [r['box'][0] + dx, r['box'][1] + dy, *r['box'][2:]]
                    if room:
                        far = lambda k: k[0] > r['box'][0] + r['box'][2] or k[0] + k[2] < r['box'][0] or k[1] > r['box'][1] + r['box'][3] or k[1] + k[3] < r['box'][1]
                        stays = [[o['box'][0] * w - 10, o['box'][1] * h - 10, o['box'][2] * w + 20, o['box'][3] * h + 20] for o in room['objects'] if o['action'] == 'keep' and o['kind'] not in ('sofa', 'armchair', 'table', 'bed', 'shelf', 'rug', 'curtain', 'tv')]
                        r['keep'] = [k for k in stays if not far(k)]
            b[0], b[1] = was[0] + dx, was[1] + dy
    return done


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


def cut_mask(still):
    """The product of one of OUR OWN studio stills, for a thing that has a colour of its own: (its mask over the still, whether it
    is pale). $0, no model. cutouts.py chooses between this and the cut by the fitted paper, and keeps the masks.
    It starts from the pilot's still_mask (GrabCut against the cream backdrop at 512 px, every hole filled), which the design check of
    2026-12-24 found bitten and ragged on a white shade and with the backdrop left between legs and inside handles. So, at the
    still's own size:
    1. the steps of the 512 px mask are smoothed;
    2. the backdrop is taken out where it is seen through the thing or beside it: a flat patch of the backdrop's own colour (or of
       its soft shadow) that reaches the outside within 3% of the still, or that lies inside with a strongly different thing
       around it (wood, rope). A pale patch inside a white thing has pale neighbours and stays;
    3. a thing with two long straight sides (a tube shade, a basket's wall) gets them back straight: each side is the line most
       of its rows agree on, and where the mask was bitten inside that line near an end of it, it is filled to the line."""
    import cv2
    import numpy as np
    M = PL.M
    H, W = still.shape[:2]
    m = cv2.GaussianBlur(cv2.resize(np.asarray(PL.still_mask(still), np.uint8), (W, H), interpolation=cv2.INTER_NEAREST).astype(np.float32), (0, 0), 1.5) > 0.5
    e = 8
    bg = np.median(np.concatenate([still[:e].reshape(-1, 3), still[-e:].reshape(-1, 3), still[:, :e].reshape(-1, 3), still[:, -e:].reshape(-1, 3)]), 0)
    lab, lb = M.lab(M.blur(still, 0.8)), M.lab(np.uint8([[bg]]))[0, 0]
    d, de = lab - lb, M.de00(lab, np.broadcast_to(lb, lab.shape))
    g = PL.blur_abs(still)
    like = (de < 2.5) | ((g < 2.0) & (d[..., 0] < -1.0) & (d[..., 0] > -34) & (np.abs(d[..., 1]) < 2.2) & (np.abs(d[..., 2]) < 4.5))
    # under a thing that has a colour of its own (rope, wood) the dark shadow at its foot is told from it by having none
    if np.abs(np.median(d[m], 0)[1:]).max() > 6:
        low = np.zeros_like(m)
        low[int(np.percentile(np.nonzero(m.any(1))[0], 75)):] = True
        like |= low & (g < 2.5) & (d[..., 0] < -1.0) & (d[..., 0] > -58) & (np.abs(d[..., 1]) < 3.5) & (np.abs(d[..., 2]) < 4.5)
    cand = m & like
    k3 = np.ones((3, 3), np.uint8)
    # 2a. beside the thing: the backdrop that the mask took in at its rim
    reach = ~m
    for _ in range(round(0.03 * max(H, W))):
        grown = (cv2.dilate(reach.astype(np.uint8), k3) > 0) & (cand | ~m)
        if (grown == reach).all():
            break
        reach = grown
    # a pale thing on the cream backdrop (a white vase, a white cushion) is not told from it by colour: its rim is left as the pilot's
    # mask has it, which is often bitten. By eye, about 9 of the catalogue's 54 came out bitten on 2026-12-24 (white vases, bowls,
    # a basket, a cushion), and this measure names only 3 of them: such a thing needs an alpha made once and looked at
    pale = float(np.median(de[m])) < 6
    strip = (reach & m) if not pale else np.zeros_like(m)
    # 2b. through the thing: between legs, inside handles
    holes = np.zeros_like(m)
    # (a little further from the backdrop's colour is still the backdrop here: a narrow gap is tinted by what stands beside it)
    n, lbl, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx((m & (like | (de < 4.0)) & ~strip).astype(np.uint8), cv2.MORPH_OPEN, k3), connectivity=8)
    for c in range(1, n):
        if st[c, cv2.CC_STAT_AREA] < 0.0004 * m.sum():
            continue
        comp = lbl == c
        ring = (cv2.dilate(comp.astype(np.uint8), np.ones((11, 11), np.uint8)) > 0) & m & ~cand & (de >= 4.0)
        if ring.sum() > 20 and np.percentile(de[ring], 60) > 10:
            holes |= cv2.dilate(comp.astype(np.uint8), k3) > 0
    m1 = m & ~strip & ~holes
    # 3. two long straight sides
    rows = np.nonzero(m1.any(1))[0]
    if len(rows) > 40:
        left, right = m1.argmax(1)[rows].astype(np.float32), (W - 1 - m1[:, ::-1].argmax(1)[rows]).astype(np.float32)
        tol = max(2.0, 0.004 * H)

        def side(vals):
            best = None
            for sl in np.linspace(-0.3, 0.3, 121):
                c = vals - sl * rows
                hist, edges = np.histogram(c, bins=np.arange(c.min() - tol, c.max() + 2 * tol, tol))
                v = hist[:-1] + hist[1:]
                if len(v) and (best is None or v.max() > best[0]):
                    best = (v.max(), sl, edges[v.argmax() + 1])
            if best is None:
                return None
            _, sl, c0 = best
            ok = np.abs(vals - (sl * rows + c0)) <= tol
            if ok.sum() < 20:
                return None
            sl, c0 = np.polyfit(rows[ok], vals[ok], 1)
            ok = np.abs(vals - (sl * rows + c0)) <= tol
            # the straight part is the longest run of rows that agree with the line, with no gap of 3% of the thing in it
            hit = rows[ok]
            cuts = np.nonzero(np.diff(hit) > 0.03 * (rows[-1] - rows[0]))[0]
            runs = list(zip(np.concatenate([[0], cuts + 1]), np.concatenate([cuts, [len(hit) - 1]])))
            i, j = max(runs, key=lambda r: hit[r[1]] - hit[r[0]])
            y1, y2 = float(hit[i]), float(hit[j])
            span = (rows >= y1) & (rows <= y2)
            return dict(s=sl, c=c0, y1=y1, y2=y2, share=float(ok[span].mean()))
        a, b = side(left), side(right)
        tall = rows[-1] - rows[0]
        if a and b and min(a['share'], b['share']) >= 0.7 and min(a['y2'] - a['y1'], b['y2'] - b['y1']) >= 0.25 * tall:
            both = min(a['y2'], b['y2']) - max(a['y1'], b['y1'])
            if both >= 0.6 * min(a['y2'] - a['y1'], b['y2'] - b['y1']):
                def end(pick, inner):
                    """an end of the straight part: the longer side's, when the shorter one was only bitten there (its rows lie inside its line)"""
                    far, near = pick(a[inner], b[inner]), (a[inner] + b[inner]) - pick(a[inner], b[inner])
                    if abs(far - near) > 0.35 * max(a['y2'] - a['y1'], b['y2'] - b['y1']):
                        return near
                    gap = (rows >= min(far, near)) & (rows <= max(far, near))
                    inside = (left[gap] >= a['s'] * rows[gap] + a['c'] - tol) & (right[gap] <= b['s'] * rows[gap] + b['c'] + tol)
                    return far if gap.sum() and inside.mean() >= 0.9 else near
                top, bot = end(min, 'y1'), end(max, 'y2')
                ys = np.arange(int(np.floor(top)), int(np.ceil(bot)) + 1)
                quad = np.zeros((H, W), np.uint8)
                pts = np.array([[a['s'] * ys[0] + a['c'], ys[0]], [b['s'] * ys[0] + b['c'], ys[0]], [b['s'] * ys[-1] + b['c'], ys[-1]], [a['s'] * ys[-1] + a['c'], ys[-1]]])
                cv2.fillPoly(quad, [np.round(pts).astype(np.int32)], 1)
                r = max(2, round(0.03 * (pts[1, 0] - pts[0, 0])))
                quad = cv2.morphologyEx(quad, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
                band = np.zeros((H, W), bool)
                band[ys[0]:ys[-1] + 1] = True
                # inside the straight part the sides are the lines: what stuck out by a little is cut, what was bitten is filled
                over = (cv2.dilate(quad, np.ones((1, 2 * round(2 * tol) + 1), np.uint8)) > 0) & band
                m1 = (m1 & ~over) | ((quad > 0) & ~holes)
    # at the foot, a thin scrap in the backdrop's own hue (the shadow under a leg) is no part of the thing; wood and rope have a hue
    feet = np.zeros_like(m1)
    feet[int(np.percentile(np.nonzero(m1.any(1))[0], 85)):] = True
    thin = m1 & ~(cv2.morphologyEx(m1.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11))) > 0)
    m1 = m1 & ~(thin & feet & (np.abs(d[..., 1]) < 3.0) & (np.abs(d[..., 2]) < 5.5) & (d[..., 0] > -60) & (d[..., 0] < 4))
    # a scrap one or two px thin is no part of a thing
    m1 = cv2.morphologyEx(m1.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
    n, lbl, st, _ = cv2.connectedComponentsWithStats(m1.astype(np.uint8), connectivity=8)
    if n > 2:
        top = st[1:, cv2.CC_STAT_AREA].max()
        m1 = np.isin(lbl, [c for c in range(1, n) if st[c, cv2.CC_STAT_AREA] > 0.04 * top])
    return m1, pale


def body_of(a):
    """the body of a cut-out without its handles, its loops and its twigs: what an opening by a twelfth of its width leaves.
    (x0, y0, x1, y1) in the cut-out; the whole of it when nothing is left"""
    import cv2
    import numpy as np
    r = max(2, round(a.shape[1] / 24))
    m = cv2.morphologyEx((a > 0.5).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    ys, xs = np.nonzero(m)
    return (0, 0, a.shape[1], a.shape[0]) if not len(ys) else (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


def frontal(cut, a, w, h):
    """A cushion, as the designer ruled it (design check of 2026-12-24): its still shows it turned sideways, with its lower edge on
    a slant, and on a sofa that is seen from the front the model turned it to the camera and made it wider (k7). So the paste
    does the turning itself: the cut-out's four corners are brought to a rectangle of the plan's full width and 0.95 of its
    height (it leans), and its lower edge is made straight over the middle four fifths of it, to lie on the seat line.
    (its pixels, its alpha, both w x 0.95 h)"""
    import cv2
    import numpy as np
    W, H = max(2, round(w)), max(2, round(0.95 * h))
    cs, _ = cv2.findContours((a > 0.5).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    hull = cv2.convexHull(max(cs, key=cv2.contourArea))
    eps, quad = 0.02 * cv2.arcLength(hull, True), None
    for _ in range(40):
        ap = cv2.approxPolyDP(hull, eps, True)
        if len(ap) <= 4:
            quad = ap.reshape(-1, 2).astype(np.float32) if len(ap) == 4 else None
            break
        eps *= 1.15
    if quad is None:
        quad = cv2.boxPoints(cv2.minAreaRect(hull)).astype(np.float32)
    top, low = sorted(quad[np.argsort(quad[:, 1])[:2]], key=lambda q: q[0]), sorted(quad[np.argsort(quad[:, 1])[2:]], key=lambda q: q[0])
    T = cv2.getPerspectiveTransform(np.float32([top[0], top[1], low[1], low[0]]), np.float32([[0, 0], [W - 1, 0], [W - 1, H - 1], [0, H - 1]]))
    piece = cv2.warpPerspective(cut, T, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    alpha = cv2.warpPerspective(a.astype(np.float32), T, (W, H), flags=cv2.INTER_LINEAR, borderValue=0)
    # the lower edge: every column of the middle four fifths is drawn down to the last row, less and less towards the corners
    solid = alpha > 0.5
    low_of = np.where(solid.any(0), H - 1 - solid[::-1].argmax(0), H - 1).astype(np.float32)
    low_of = cv2.GaussianBlur(low_of.reshape(1, -1), (0, 0), max(1.0, 0.02 * W)).ravel()
    xs = np.arange(W, dtype=np.float32)
    t = np.clip(np.minimum(xs, W - 1 - xs) / (0.1 * W), 0, 1)
    k = 1 + t * ((low_of + 1) / H - 1)
    map_x, map_y = np.tile(xs, (H, 1)), np.arange(H, dtype=np.float32)[:, None] * k[None, :]
    return cv2.remap(piece, map_x, map_y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), cv2.remap(alpha, map_x, map_y, cv2.INTER_LINEAR, borderValue=0)


def paste_products(photo, plan, cat, out, nudge=None, fit='plan', lean=0.0):
    """`composite`: each product cut out of OUR OWN studio still (never a supplier's photo: the catalogue folder holds only stills the
    registry calls live or ready) by its kept mask (cutouts.py), brought to its outline's size and pasted into the photo at its
    place. No frame, no number, no stripe.
    Its size (the designer's, 2026-12-24): a lamp and a tall vase (taller than 1.3 times its width) by the outline's height; a
    basket, a bowl and a wide vase by the outline's width, measured on the body without its handles and twigs (body_of); a
    throw by its width; a cushion is turned to the front and fills the outline's width and 0.95 of its height (frontal).
    `fit` 'height' is the paste of k3 and k4.
    Its place: a thing on the floor stands by the plan's base (the outline is drawn through the middle of its base, and the
    lowest point of the cut-out is the FRONT of its base); on a wall its middle is on the outline's middle; a soft thing lies
    with its lower edge on the outline's lower edge, the seat line, and what stays in front of a cushion (a throw) is cut out
    of it (`stays` of the plan, the first reader's outline: it is rough, and the cut is said).
    In code, too: a product that is not a lamp is no brighter than the brightest thing near it (25% darker at the most); a floor
    product gets a contact line and a soft shadow away from the light, and a cushion a thin dark line and a soft shadow on the seat.
    `nudge` {n: (dx, dy)} moves a piece by hand, px. Writes composed-input.jpg, pasted.json (where every piece was really put: the
    prompt's percentages are made of it, and the measure after the call) and pasted-mask.png (which px are which piece)"""
    import cv2
    import numpy as np
    import cutouts as CU
    im = cv2.imread(photo).astype(np.float32)
    src = im.copy()
    feet = {}
    for p in (plan.get('geometry') or []):
        feet.setdefault(p['n'], []).append(p)
    side = {'left': 1, 'right': -1}.get(plan.get('light'), 0)
    put, label = [], np.zeros(im.shape[:2], np.uint8)
    for line in plan['lines']:
        if not line['n']:
            continue
        icon = line['icon']
        still = cv2.imread(os.path.join(cat, 'room-design', 'stills', line['product_id'] + '.jpg'))
        m, how = CU.mask_of(line['product_id'], still)
        ys, xs = np.nonzero(m)
        cut, a = still[ys.min():ys.max() + 1, xs.min():xs.max() + 1], m[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32)
        if how.get('eye') != 'ok':
            print(f"  CUT-OUT NOT APPROVED: {line['product_id']} ({how.get('eye') or 'not looked at'}: {how.get('why') or how.get('from')}): look at it in the composed picture")
        fringe = None
        if icon == 'cushions':
            full = a.shape
            # a clean placeholder: without a bitten fringe or the paper between its threads (tidy_soft)
            a = tidy_soft(a)
            ys, xs = np.nonzero(a > 0.5)
            cut, a = cut[ys.min():ys.max() + 1, xs.min():xs.max() + 1], a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            # the card's size is the cloth's, and the placeholder has no fringe; the model draws the fringe. So a cushion with
            # tassels at its sides comes back wider by them, and that is its true size (r1, 2026-12-30: 1.3 times, refused twice)
            fringe = [round(full[1] / a.shape[1], 3), round(full[0] / a.shape[0], 3)]
        bx0, by0, bx1, by1 = body_of(a)
        geo = sorted(feet.get(line['n'], []), key=lambda p: p['box'][0])
        for at, (x, y, w, h) in enumerate(sorted(line['pieces'], key=lambda b: b[0])):
            if icon == 'cushions' and fit == 'plan':
                piece, alpha = frontal(cut, a, w, h)
                ph, pw = alpha.shape
            else:
                tall = (by1 - by0) > 1.3 * (bx1 - bx0)
                if icon in ('cushions', 'throw'):
                    k = w / cut.shape[1]
                elif fit == 'plan' and (icon in ('basket', 'bowl') or (icon == 'vase' and not tall)):
                    k = w / (bx1 - bx0)
                elif fit == 'plan' and icon == 'vase':
                    k = h / (by1 - by0)
                else:
                    k = h / cut.shape[0]
                pw, ph = max(2, round(cut.shape[1] * k)), max(2, round(cut.shape[0] * k))
                piece, alpha = cv2.resize(cut, (pw, ph), interpolation=cv2.INTER_AREA).astype(np.float32), cv2.resize(a, (pw, ph), interpolation=cv2.INTER_AREA)
            foot = (geo[at].get('foot') if at < len(geo) else None) or None
            base, depth = y + h, 0
            if foot:
                # by the plan's base: no foot of the cut-out may stand behind the back edge of the plan's footprint, which is
                # where the wall is. The cut-out's lowest point is its front foot; its feet at the two sides are further back
                # (a tripod's back legs; the middle of a round base), by `back` px. So a thing deeper than the one it replaces
                # comes forward off the skirting, and any other keeps its front on the outline's lower edge
                fy = sorted(f['y'] for f in foot)
                depth = (fy[2] + fy[3]) / 2 - (fy[0] + fy[1]) / 2
                # (its feet are what stands in the lowest eighth of it: a lamp's shade is wider than its base and is no foot)
                solid = alpha > 0.5
                solid[:int(0.88 * ph)] = False
                cols = np.nonzero(solid.any(0))[0]
                lows = []
                if len(cols):
                    band = max(2, round(0.12 * (cols[-1] - cols[0] + 1)))
                    lows = [np.nonzero(solid[:, c].any(1))[0].max() for c in (slice(cols[0], cols[0] + band), slice(cols[-1] - band + 1, cols[-1] + 1)) if solid[:, c].any()]
                back = (ph - 1 - min(lows)) if lows else 0
                # (the first reader's wall line is good to about 1% of the picture: that much is kept clear of it)
                base = max(y + h, (fy[0] + fy[1]) / 2 + back + 0.008 * im.shape[0])
            dx, dy = (nudge or {}).get((line['n'], at)) or (nudge or {}).get(line['n'], (0, 0))
            x0 = round(x + w / 2 - pw / 2 + dx)
            y0 = round(y + h / 2 - ph / 2 + dy) if icon == 'art' else round(base - ph + dy)
            x0, y0 = max(0, min(im.shape[1] - pw, x0)), max(0, min(im.shape[0] - ph, y0))
            turn = 0.0
            if lean and icon == 'cushions' and len(line['pieces']) > 1:
                # a pair of cushions leans a little apart, each towards its own end of the sofa
                turn = lean if at == 0 else -lean if at == len(line['pieces']) - 1 else 0.0  # (positive is anticlockwise)
            if icon == 'cushions':
                # a cushion's own pixels are what the page shows in the end: its outline is smoothed (a jagged step of the mask
                # goes), and the studio's backdrop is taken out of its rim (a pale rim shows on a dark cushion)
                alpha = (cv2.GaussianBlur((alpha > 0.5).astype(np.float32), (0, 0), 3.5) > 0.5).astype(np.float32)
                piece = clean_rim(piece.clip(0, 255).astype(np.uint8), alpha).astype(np.float32)
            # the mask is drawn in by a little over one px, so no rim of the backdrop comes with the thing
            small = cut.shape[1] / pw
            if icon in ('cushions', 'throw') or small < 2:
                alpha = cv2.GaussianBlur(cv2.erode((alpha > 0.5).astype(np.float32), np.ones((3, 3), np.uint8)), (0, 0), 0.7)
            else:
                # made small, in a photo of a whole room: a handle is 3 px there, and that rim would take it away. So the rim is
                # drawn in at the still's own size, and a px is as covered as it really is
                r = max(1, round(small * 0.4))
                own = cv2.erode((a > 0.5).astype(np.float32), np.ones((2 * r + 1, 2 * r + 1), np.uint8))
                if icon == 'art':
                    # a sliver of the studio's shadow under a round thing: gone, when nothing of the thing itself is that thin
                    whole = cv2.morphologyEx(own, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))
                    own = whole if whole.sum() > 0.98 * own.sum() else own
                    # a round thing is round: its outline is the ellipse that fits it, without the scraps of shadow at its rim
                    cs, _ = cv2.findContours(own.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
                    oval = np.zeros(own.shape, np.uint8)
                    cv2.ellipse(oval, cv2.fitEllipse(max(cs, key=cv2.contourArea)), 1, -1)
                    if (oval > 0)[own > 0].sum() > 0.97 * max(own.sum(), oval.sum()):
                        own = np.minimum(own, oval.astype(np.float32))
                alpha = cv2.resize(own, (pw, ph), interpolation=cv2.INTER_AREA)
            if turn:
                # about the middle of its lower edge, which stays on the seat line
                R = cv2.getRotationMatrix2D((pw / 2, ph - 1), turn, 1.0)
                piece = cv2.warpAffine(piece, R, (pw, ph), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
                alpha = cv2.warpAffine(alpha, R, (pw, ph), flags=cv2.INTER_LINEAR, borderValue=0)
            hidden = 0.0
            if icon == 'cushions':
                # what stays in front of it (a throw over the arm) is in front of it again
                front = np.zeros(im.shape[:2], np.uint8)
                for st in (plan.get('stays') or []):
                    if st['kind'] == 'throw' and len(st.get('mask') or []) >= 3:
                        cv2.fillPoly(front, [np.round(np.float32([[q['x'], q['y']] for q in st['mask']])).astype(np.int32)], 1)
                cover = cv2.GaussianBlur(front[y0:y0 + ph, x0:x0 + pw].astype(np.float32), (0, 0), 1.2)
                hidden = float((alpha * cover).sum() / max(1.0, alpha.sum()))
                alpha = alpha * (1 - cover)
            alpha = alpha[..., None]
            gain = 1.0
            if icon != 'lamp':
                # no brighter than the brightest thing near it in the photograph
                gx0, gy0, gx1, gy1 = max(0, x0 - pw // 2), max(0, y0 - ph // 2), min(im.shape[1], x0 + pw + pw // 2), min(im.shape[0], y0 + ph + ph // 2)
                near = cv2.cvtColor(src[gy0:gy1, gx0:gx1].astype(np.uint8), cv2.COLOR_BGR2GRAY)
                mine = cv2.cvtColor(piece.clip(0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY)[alpha[..., 0] > 0.9]
                if mine.size:
                    gain = float(np.clip(np.percentile(near, 95) / max(1.0, np.percentile(mine, 95)), 0.75, 1.0))
                    piece = piece * gain
            soft = None
            if foot and icon != 'art':
                # the soft shadow on the floor, away from the light, and (not under a lamp's thin feet) the dark line of contact
                cx, cy, soft = x0 + pw / 2, y0 + ph - depth / 2, np.zeros(im.shape[:2], np.float32)
                cv2.ellipse(soft, (round(cx + side * 0.12 * pw), round(cy)), (round(0.56 * pw), max(3, round(0.8 * depth + 0.03 * pw))), 0, 0, 360, 0.18 if icon == 'lamp' else 0.32, -1)
                soft = cv2.GaussianBlur(soft, (0, 0), max(2.0, 0.07 * pw))
                if icon != 'lamp':
                    line_ = np.zeros(im.shape[:2], np.float32)
                    cv2.ellipse(line_, (round(cx), round(cy)), (round(0.5 * pw), max(2, round(0.5 * depth) + 1)), 0, 0, 360, 0.4, -1)
                    soft = np.maximum(soft, cv2.GaussianBlur(line_, (0, 0), 1.5))
            elif icon in ('cushions', 'throw'):
                # on the seat: a soft shadow under its lower edge, a little away from the light, and a thin dark line where it touches
                soft, line_ = np.zeros(im.shape[:2], np.float32), np.zeros(im.shape[:2], np.float32)
                cv2.rectangle(soft, (round(x0 + 0.06 * pw + side * 0.04 * pw), round(y0 + ph - 0.05 * ph)), (round(x0 + 0.94 * pw + side * 0.04 * pw), round(y0 + ph + 0.05 * ph)), 0.26, -1)
                cv2.rectangle(line_, (round(x0 + 0.08 * pw), y0 + ph - 2), (round(x0 + 0.92 * pw), y0 + ph + 1), 0.4, -1)
                soft = np.maximum(cv2.GaussianBlur(soft, (0, 0), max(2.0, 0.035 * ph)), cv2.GaussianBlur(line_, (0, 0), 1.2))
            if soft is not None:
                im *= (1 - soft)[..., None]
            im[y0:y0 + ph, x0:x0 + pw] = im[y0:y0 + ph, x0:x0 + pw] * (1 - alpha) + piece * alpha
            put.append(dict(n=line['n'], kind=icon, box=[x0, y0, pw, ph], outline=[round(v) for v in (x, y, w, h)], base=round(base), gain=round(gain, 2), nudge=[dx, dy],
                            **({'fringe': fringe} if fringe and max(fringe) > 1.1 else {}), **({'hidden': round(hidden, 2)} if hidden > 0.005 else {})))
            label[y0:y0 + ph, x0:x0 + pw][alpha[..., 0] > 0.5] = len(put)
    path = os.path.join(out, 'composed-input.jpg')
    with open(path, 'wb') as f:
        f.write(PL.jpeg_bytes(im.clip(0, 255).astype(np.uint8), 92))
    PL.save(os.path.join(out, 'pasted.json'), put)
    cv2.imwrite(os.path.join(out, 'pasted-mask.png'), label)
    print('  the picture with the products pasted in, that the model is asked to finish (look at it before paying):', path)
    for p in put:
        print(f"    pasted {p['n']} {p['kind']}: box {p['box']} (the plan's outline {p['outline']}), its foot at y={p['box'][1] + p['box'][3]}, {round(100 * (1 - p['gain']))}% darker"
              + (f", moved by hand {p['nudge']}" if any(p['nudge']) else '') + (f", {round(100 * p['hidden'])}% of it behind what stays in front" if p.get('hidden') else ''))
    return path


def to_photo(raw, ref, boxes):
    """A model's picture brought onto the picture it was made from (`ref`): to its size, then registered by what did not change
    (the pilot's own: SIFT outside `boxes`, an affine). A 2K 16:9 file of Gemini is 2752 x 1536, wider than 16:9 by 0.8%, and
    nothing may be pasted onto it or measured in it before this (k5, 2026-12-24: the products were pasted onto the model's
    own size, at the photo's coordinates, and the server refused the picture). (the picture, how it was registered)"""
    import numpy as np
    import measure as M
    fitted, squeeze = M.fit(raw, (ref.shape[1], ref.shape[0]))
    inside = np.zeros(ref.shape[:2], bool)
    for x, y, w, h in boxes:
        inside[max(0, int(y)):int(y + h) + 1, max(0, int(x)):int(x + w) + 1] = True
    return M.align(ref, fitted, inside, squeeze)


def region_mask(shape, regions, of, also=(), things=None):
    """Where the result may differ from the picture before it, 0..1 with a soft rim: the regions of one kind ('out' or 'in'). A
    region is its box without the boxes of the things that stay (`keep`), except inside the thing's own box (`own`): a region
    never cuts a thing that stays (the design check of 2026-12-24: the old lamp's region took half of a wall light).
    `things` (the `in` regions, after the seat call): which px are a pasted product itself, 0..1. Inside a thing that stays, only
    those px are the region, not the product's whole box: the edge of the visitor's own throw behind the new lamp's legs is the
    photo's, and only the legs are the result's (k8: the model took the throw's edge away between the legs, and the whole box
    was taken from it)"""
    import cv2
    import numpy as np
    m = np.zeros(shape[:2], np.float32)
    rect = lambda b: (slice(max(0, int(b[1])), int(b[1] + b[3]) + 1), slice(max(0, int(b[0])), int(b[0] + b[2]) + 1))
    over = lambda b, c: max(0, min(b[0] + b[2], c[0] + c[2]) - max(b[0], c[0])) * max(0, min(b[1] + b[3], c[1] + c[3]) - max(b[1], c[1]))
    for r in regions:
        if r['of'] != of:
            continue
        if r.get('outline'):
            # drawn by eye: that shape and 0.8% of the picture around it, for its soft edge and its close shadow
            one = np.zeros(shape[:2], np.uint8)
            cv2.fillPoly(one, [np.round(np.float32(r['outline'])).astype(np.int32)], 1)
            k = 2 * round(0.008 * max(shape[:2])) + 1
            m = np.maximum(m, cv2.dilate(one, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))).astype(np.float32))
            continue
        one = np.zeros(shape[:2], np.float32)
        one[rect(r['box'])] = 1
        own = np.zeros(shape[:2], np.float32)
        own[rect(r.get('own') or r['box'])] = 1
        if things is not None:
            # `also`: the box the product was really pasted in (it stands a little lower than its outline: its front foot)
            for b in also:
                if r.get('own') and over(b, r['own']) > 0.5 * b[2] * b[3]:
                    one[rect(b)] = 1
        for k in r.get('keep') or []:
            one[rect(k)] = 0
        if things is None:
            m = np.maximum(m, np.maximum(one, own * (np.float32(1) if r.get('own') else one)))
        else:
            m = np.maximum(m, one)
    if things is None:
        # the picture is not made yet: all of the box the product is pasted in is its region, whatever stays beside it
        for b in also:
            m[rect(b)] = 1
    soft = cv2.GaussianBlur(m, (0, 0), 6)
    # the soft rim does not run into a thing that stays: its box keeps 10 px around it, and the thing itself is left at 0
    guard = np.zeros(shape[:2], np.float32)
    for r in regions:
        if r['of'] == of and not r.get('outline'):
            for k in r.get('keep') or []:
                guard[rect([k[0] + 5, k[1] + 5, k[2] - 10, k[3] - 10])] = 1
    soft = soft * np.where(m > 0.5, 1, 1 - cv2.GaussianBlur(guard, (0, 0), 2))
    return soft if things is None else np.maximum(soft, things)


def strip_room(photo, raw, regions):
    """`clean-composite`, what the page does with the first call's picture: it is brought onto the photo (to_photo), and the
    photo's own pixels are put back everywhere but where a thing left (the plan's `out` regions, with a soft rim). So what stayed
    stays by construction, and the picture the products are pasted onto has the photo's size. (the picture, the registration)"""
    import numpy as np
    warped, how = to_photo(raw, photo, [r['box'] for r in regions if r['of'] == 'out'])
    m = region_mask(photo.shape, regions, 'out')[..., None]
    return (photo.astype(np.float32) * (1 - m) + warped.astype(np.float32) * m).clip(0, 255).astype(np.uint8), how


OWN = ('cushions',)  # the kinds that have own pixels to fall back to (a throw has none)
# FB144 (the owner, 2026-12-24: a cushion in its own pixels "lies like a Photoshop cut-out"): a soft product is drawn anew by
# the model, and its size is put right here, by one scale for width and height, by its width (check.ts SOFT_FIX, the designer's)
SOFT_KINDS = ('cushions', 'throw')
SOFT_FIX = dict(cushions=dict(keep=(0.95, 1.03), fix=(0.85, 1.25), h_after=(0.90, 1.03)), throw=dict(keep=(0.95, 1.03), fix=(0.90, 1.15), h_after=(0.85, 1.15)))
COLOUR_FIX = 8.0  # a hue that drifted by no more is put right in code


def tidy_soft(a, deep=0.03):
    """A cushion's cut-out mask, made a clean placeholder (the designer's, FB144: the sage cushion's fringes were pasted bitten,
    with white dots of the studio's paper between their threads, and the model copied them). The ragged part of its outline
    goes (an opening by 3.5% of its width), and its rim is drawn in by 3% of its width: a fringe goes whole, and so does the
    band where the cloth's edge is mixed with the paper (measured on our four cushions: the rim of the rust one is 16 lighter
    and half as strong in colour as the cloth beside it). The model draws the edge, the piping and the fringe anew from the
    studio photo. Nothing is added to the mask. (the mask)"""
    import cv2
    import numpy as np
    m = (a > 0.5).astype(np.uint8)
    xs = np.nonzero(m.any(0))[0]
    if len(xs) < 40:
        return a
    wide = int(xs[-1] - xs[0] + 1)
    disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    body = cv2.erode(cv2.morphologyEx(m, cv2.MORPH_OPEN, disc(max(3, round(0.035 * wide)))), disc(max(1, round(deep * wide))))
    n, cc, stats, _ = cv2.connectedComponentsWithStats(body)
    if n < 2:
        return a
    body = (cc == 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))).astype(np.float32)
    return ((cv2.GaussianBlur(body, (0, 0), max(1.5, 0.006 * wide)) > 0.5) & (m > 0)).astype(np.float32)


def soft_outline(res, base, mine, box, cover):
    """The px of a soft product as the model drew it, cut out of the result (a GrabCut, seeded by where it was pasted): the
    middle of the pasted shape is surely the thing, a rim of a fifth of its width around it is open, and what did not change
    from the stripped room, or lies under a thing that stays in front, is surely not. It also finds a white cushion on a pale
    sofa, which has no hue to be found by (k8). (the mask, whether it is clean enough to measure and to carry: one filled
    shape of about the pasted size, with no arm reaching out of it)"""
    import cv2
    import numpy as np
    x, y, w, h = box
    H, W = res.shape[:2]
    x0, y0, x1, y1 = max(0, x - int(0.4 * w)), max(0, y - int(0.4 * h)), min(W, x + w + int(0.4 * w)), min(H, y + h + int(0.3 * h))
    full = np.zeros((H, W), np.uint8)
    seed = mine[y0:y1, x0:x1].astype(np.uint8)
    if seed.sum() < 200:
        return full, False
    disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    sure, maybe, around = cv2.erode(seed, disc(max(2, int(0.12 * w)))), cv2.dilate(seed, disc(max(2, int(0.05 * w)))), cv2.dilate(seed, disc(max(3, int(0.2 * w))))
    a, b = (np.clip(i[y0:y1, x0:x1], 0, 255).astype(np.uint8) for i in (res, base))
    same = cv2.GaussianBlur(np.abs(a.astype(np.float32) - b.astype(np.float32)).sum(2), (0, 0), 2) < 8
    g = np.full(seed.shape, cv2.GC_BGD, np.uint8)
    g[around > 0], g[maybe > 0], g[sure > 0] = cv2.GC_PR_BGD, cv2.GC_PR_FGD, cv2.GC_FGD
    g[same & (sure == 0)] = cv2.GC_BGD
    g[cover[y0:y1, x0:x1] > 0.5] = cv2.GC_BGD
    cv2.setRNGSeed(5)
    try:
        cv2.grabCut(a, g, None, np.zeros((1, 65)), np.zeros((1, 65)), 5, cv2.GC_INIT_WITH_MASK)
    except cv2.error:
        return full, False
    m = ((g == cv2.GC_FGD) | (g == cv2.GC_PR_FGD)).astype(np.uint8)
    # a thin tail (the dark line under it, a bridge to something else) is not the thing
    m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)), cv2.MORPH_OPEN, disc(max(2, int(0.035 * w))))
    cnt, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cnt:
        return full, False
    c = max(cnt, key=cv2.contourArea)
    one = np.zeros_like(m)
    cv2.drawContours(one, [c], -1, 1, -1)
    bx, by, bw, bh = cv2.boundingRect(c)
    inside = bx > 1 and by > 1 and bx + bw < x1 - x0 - 1 and by + bh < y1 - y0 - 1
    # (a filled cushion's sides curve in between its pinched corners: measured on n1's four drawn cushions it fills 0.84 to
    # 0.91 of its hull and 0.73 to 0.81 of its box. A cut that ran out into the sofa fills far less, or has no room in the window)
    clean = bool(inside and one.sum() > 0.6 * w * h and one.sum() / max(1.0, cv2.contourArea(cv2.convexHull(c))) > 0.78 and one.sum() / max(1.0, bw * bh) > 0.66)
    full[y0:y1, x0:x1] = one
    return full, clean


def soft_width(mask):
    """A soft thing's width and height in its mask, as the designer measures a cushion: between the tips of its upper corners
    (the widest rows of its upper third), without its shadow and without the loose threads of a fringe (an opening by 4% of
    its width takes them off: the pasted placeholder has none either). A filled cushion's body is narrower than its corners,
    and its nominal size is seam to seam. (width, height, its box)"""
    import cv2
    import numpy as np
    m = (np.asarray(mask) > 0).astype(np.uint8)
    xs = np.nonzero(m.any(0))[0]
    if len(xs) < 8:
        return 0.0, 0.0, None
    r = max(2, round(0.04 * (xs[-1] - xs[0] + 1)))
    opened = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    m = opened if opened.any() else m
    ys, xs = np.nonzero(m)
    y0, y1 = ys.min(), ys.max()
    rows = m[y0:y0 + int(0.35 * (y1 - y0)) + 1]
    wide = np.array([np.ptp(np.nonzero(r_)[0]) + 1 for r_ in rows if r_.any()] or [0])
    return float(np.percentile(wide, 95)), float(y1 - y0 + 1), (int(xs.min()), int(y0), int(xs.max() - xs.min() + 1), int(y1 - y0 + 1))


def fit_soft(final, room, res, res_lab, base, mine, p, read, cover, hue=None, hue_back=False):
    """A soft product that the model drew, brought to the size it was pasted at (the designer's, FB144), in `final`.
    One scale for its width and its height, by its width: stretching the two apart bends a weave and the corners. Its width
    is measured in its own outline (soft_outline); where that is not clean, it is taken from the second reader's box (`read`),
    which reads a tenth too wide (k8, k9b) and carries a rougher shape: a last resort, and said.
    Within 0.95 to 1.03 of the pasted width nothing is touched; within SOFT_FIX's `fix` it is scaled; outside it, or when its
    height after the scaling is out of `h_after`, the picture is to be asked for again (`did` 'again').
    It is scaled about the middle of its base; when a thing that stays covers one of its sides (a throw over the arm), about the
    end of its base on that side, so no gap opens between the two; and what is in front of it is the result's own, drawn last.
    Around the smaller thing the room (`room`: the stripped room, with a lamp's light) comes back, with the shadow the model
    drew laid on it: the blurred share by which the result is darker than the stripped room, made smaller and moved with the
    thing. A strip of 10 px under its base, the dent it presses into the seat, goes with it. Its edge is softened by a little
    over 1 px, and the change to the result around it takes 20 to 30 px.
    `hue`: the mean hue (a, b) it was pasted with; how far the drawn thing's is from it is said (`drift`). `hue_back`: a drift of
    no more than COLOUR_FIX is put right: its hue moves as a whole to the pasted one, and its lightness stays the result's.
    (what was done: how it was measured, the ratio, the scale, its height after, how far its hue is from the pasted one)"""
    import cv2
    import numpy as np
    x, y, w, h = p['box']
    H, W = final.shape[:2]
    rule = SOFT_FIX[p['kind']]
    drawn, clean = soft_outline(res, base, mine, p['box'], cover)
    pw, ph, _ = soft_width(mine)
    how = dict(n=p['n'], kind=p['kind'], box=p['box'], by=None, w=None, h=None, did='kept', scale=1.0)
    if clean and pw > 0:
        dw, dh, dbox = soft_width(drawn)
        fw, fh = p.get('fringe') or (1, 1)
        how.update(by='outline', w=round(dw / pw / fw, 3), h=round(dh / ph / fh, 3))
    elif read:
        how.update(by='reader', w=float(read['w']), h=float(read['h']))
    else:
        return dict(how, did='unmeasured')
    r = how['w']
    # where it stands: the middle of its base, or the end of its base on the side a staying thing covers
    ax, ay = (dbox[0] + dbox[2] / 2, dbox[1] + dbox[3]) if how['by'] == 'outline' else (x + w / 2, y + h)
    hid = cover[y:y + h, x:x + w]
    if p.get('hidden', 0) > 0.005 and hid.sum() > 0:
        right = float((hid * np.arange(w)[None, :]).sum() / hid.sum()) > w / 2
        ax = (x + w if right else x) if how['by'] != 'outline' else (dbox[0] + dbox[2] if right else dbox[0])
    if how['by'] == 'outline':
        take = cv2.GaussianBlur(drawn.astype(np.float32), (0, 0), 1.2)
    else:
        # no outline of its own: the pasted shape, as much larger as the reader found it, and 3 px more
        grown = cv2.warpAffine(mine.astype(np.float32), np.float32([[r, 0, ax * (1 - r)], [0, r, ay * (1 - r)]]), (W, H), flags=cv2.INTER_LINEAR)
        take = cv2.GaussianBlur(cv2.dilate(grown, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))), (0, 0), 1.2)
    how['drift'] = None
    sel = take > 0.9
    if hue is not None and sel.sum() > 100:
        ab = res_lab[..., 1:][sel].mean(0)
        how['drift'] = round(float(np.hypot(*(ab - hue))), 1)
        if hue_back and how['drift'] <= COLOUR_FIX:
            back = res_lab.copy()
            back[..., 1:] += (np.float32(hue) - ab) * take[..., None]
            res = cv2.cvtColor(back, cv2.COLOR_Lab2BGR) * 255
            how['hue_back'] = True
    lo, hi = rule['fix']
    if rule['keep'][0] <= r <= rule['keep'][1]:
        if how.get('hue_back'):
            final[:] = final * (1 - take[..., None]) + res * take[..., None]
        return how
    if not lo <= r <= hi:
        return dict(how, did='again')
    s = 1.0 / r
    how.update(did='scaled', scale=round(s, 3), h_after=round(how['h'] * s, 3))
    if not rule['h_after'][0] <= how['h_after'] <= rule['h_after'][1]:
        how['did'] = 'again'  # the picture is still put right by its width, and asked for again
    T = np.float32([[s, 0, ax * (1 - s)], [0, s, ay * (1 - s)]])
    # the dent under its base goes with it: 10 px below its own px
    dent = cv2.warpAffine(take, np.float32([[1, 0, 0], [0, 1, 10]]), (W, H))
    carried = np.maximum(take, dent)
    # the shadow it throws: how much darker the result is than the stripped room, seen wide and never read off the thing itself
    grey = lambda im: cv2.cvtColor(np.clip(im, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32) + 1.0
    v = 1 - cv2.dilate((carried > 0.05).astype(np.float32), np.ones((9, 9), np.uint8))
    shade, got = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    for wide in (6, 18, 54):
        den = cv2.GaussianBlur(v, (0, 0), wide)
        part = np.clip((den - 0.05) / 0.45, 0, 1) * (1 - got)
        shade += cv2.GaussianBlur(grey(res) / grey(room) * v, (0, 0), wide) / np.maximum(den, 0.05) * part
        got += part
    shade = np.clip(shade + (1 - got), 0.3, 1.0)  # only what darkens
    # where this is done: all of the thing as it was drawn (up to an eighth wider on each side) and its shadow, and 20 px more
    # for the soft change to the result around it
    zone = np.zeros((H, W), np.float32)
    mx, my = int(0.125 * w) + 20, int(0.125 * h) + 20
    zone[max(0, y - 2 * my):min(H, y + h + my), max(0, x - mx - 14):min(W, x + w + mx + 14)] = 1
    zone = cv2.GaussianBlur(zone, (0, 0), 8)[..., None]
    moved_ = lambda im, edge: cv2.warpAffine(im, T, (W, H), flags=cv2.INTER_CUBIC if im.ndim == 3 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=edge)
    shade2 = moved_(shade, 1.0)[..., None]
    alpha = cv2.GaussianBlur(moved_(carried, 0.0), (0, 0), 1.2)[..., None]
    thing = moved_(res.astype(np.float32), 0)
    out = room * shade2 * (1 - alpha) + thing * alpha
    front = cv2.GaussianBlur(cover, (0, 0), 3)[..., None]
    out = out * (1 - front) + res * front
    final[:] = final * (1 - zone) + out * zone
    return how





def soft_edge(mask):
    """The edge of a cut-out whose own pixels are shown (the designer's, 2026-12-24): its outline smoothed at 3 to 4 px (a
    jagged step goes, a corner stays), drawn in by 1 px, softened by a little over 1 px"""
    import cv2
    import numpy as np
    m = (cv2.GaussianBlur((mask > 0.5).astype(np.float32), (0, 0), 3.5) > 0.5).astype(np.float32)
    return cv2.GaussianBlur(cv2.erode(m, np.ones((3, 3), np.uint8)), (0, 0), 1.2)


def clean_rim(piece, mask):
    """the studio's backdrop is taken out of a cut-out's rim: its outer 3 px are drawn again from the px inside them"""
    import cv2
    import numpy as np
    inner = cv2.erode((mask > 0.5).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    if inner.sum() < 50:
        return piece
    ys, xs = np.nonzero(mask > 0.5)
    y0, y1, x0, x1 = max(0, ys.min() - 6), ys.max() + 7, max(0, xs.min() - 6), xs.max() + 7
    out = piece.copy()
    out[y0:y1, x0:x1] = cv2.inpaint(piece[y0:y1, x0:x1], (1 - inner[y0:y1, x0:x1]) * 255, 4, cv2.INPAINT_TELEA)
    return out


def lamp_light(d_lp, box, shape):
    """Where a lit lamp's light falls on the room around it, 0..1: from the lamp outward for as long as the picture is more
    than 1 L* lighter than the room was (the designer's, 2026-12-24), and from there a fade of 80 px. k8: the glow on the wall
    ended in a straight upright line, the edge of the lamp's region"""
    import cv2
    import numpy as np
    x, y, w, h = (int(v) for v in box)
    reach = int(0.8 * h)
    win = np.zeros(shape[:2], bool)
    win[max(0, y - reach // 2):y + h + reach // 4, max(0, x - reach):x + w + reach] = True
    seed = np.zeros(shape[:2], bool)
    seed[max(0, y - 12):y + h + 12, max(0, x - 12):x + w + 12] = True
    n, cc = cv2.connectedComponents((((d_lp[..., 0] > 1.0) & win) | seed).astype(np.uint8))
    lit = np.isin(cc, np.unique(cc[seed]))
    t = np.clip(1 - cv2.distanceTransform((~lit).astype(np.uint8), cv2.DIST_L2, 5) / 80.0, 0, 1)
    return t * t * (3 - 2 * t)


def regions_of(p, regions):
    """the `in` regions that are a pasted product's: those whose own box is mostly the box it was pasted in"""
    x, y, w, h = p['box']
    over = lambda r: max(0, min(x + w, r[0] + r[2]) - max(x, r[0])) * max(0, min(y + h, r[1] + r[3]) - max(y, r[1]))
    return [r for r in regions if r['of'] == 'in' and r.get('own') and over(r['own']) > 0.5 * min(w * h, r['own'][2] * r['own'][3])]


def strangers(res_lab, base_lab, area, things):
    """How many px of a hard product's region show a thing that is neither the room nor a product (n1's second try, 2026-12-24:
    the model drew a second basket in front of the lamp, and the page took it with the lamp's region). A px counts when the
    picture is far from the stripped room there (22 in Lab, seen at 2 px) AND the surface is another one: its fine texture is
    much stronger or much weaker than the room's was. Light and shadow on the same wall, sofa or floor keep its texture, and
    do not count. Measured: none on n1's first try and on k8, 668 px beside k9b's lamp (the sofa's arm, redrawn a little),
    2322 and 1537 px on n1's second try. (the largest joined patch, px)"""
    import cv2
    import numpy as np
    soft = lambda im: cv2.GaussianBlur(im, (0, 0), 2)
    far = np.linalg.norm(soft(res_lab) - soft(base_lab), axis=2) > 22
    fine = lambda L: cv2.GaussianBlur(np.abs(L - cv2.GaussianBlur(L, (0, 0), 2)), (0, 0), 6)
    a, b = fine(res_lab[..., 0]), fine(base_lab[..., 0])
    other = (np.maximum(a, b) / (np.minimum(a, b) + 0.4) > 1.8) & (np.abs(a - b) > 0.6)
    near = cv2.dilate(things.astype(np.uint8), np.ones((31, 31), np.uint8)) > 0
    m = cv2.morphologyEx((far & other & area & ~near).astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    n, _, stats, _ = cv2.connectedComponentsWithStats(m)
    return int(stats[1:, cv2.CC_STAT_AREA].max()) if n > 1 else 0


STRANGER = 0.025  # of the product's pasted box: a larger patch of another thing in its region fails the product in that try


def page_layer(out, stripped, result, regions, own_pixels=(), light=None, stays=(), sizes=None, lit=(), list_only=(), hue_back=()):
    """One try's picture, made the page's (page_picture puts the tries together). The seat call's picture is brought onto the
    stripped room (to_photo) and to its tone (the pilot's one curve for the whole picture, fitted where nothing may change: a
    sofa that came back pinker comes home), and only inside the `in` regions is it taken; everywhere else the stripped room,
    which outside what left is the photo itself, px for px. Inside a thing that stays, only the product's own px are taken.
    A lit lamp (`lit`: the plan's numbers) lights the room past its region: its light, and nothing else of the result, is laid
    over the stripped room for as far as it reaches (lamp_light).
    A product that is not a lamp keeps the hue it was pasted with and takes its lightness from the result (the designer's,
    2026-12-24: the honey basket came back khaki-grey), held to the designer's limit: so in this picture a hard product's hue
    and lightness are inside the limits by construction, and the colour gate (moved) judges this picture, not the raw result.
    A soft product (a cushion, a folded throw) is the model's own drawing (FB144), brought to its pasted size in code
    (fit_soft); what was done to each is written to soft.json. `hue_back` (the plan's numbers): its hue is put back too.
    `own_pixels` (the fallback, kinds or the plan's numbers; the designer's, only after the drawing failed on its weave or
    colour): the model's cushion is not shown: the sofa and the wall around and under it are the stripped room's, the cushion
    is the cut-out as it was pasted with its edge made soft (soft_edge, clean_rim), its light is the result's lightness
    brought down to the pasted box (`sizes`: how much larger the reader found the model's cushion) and blurred at 8% of its
    width, with a shade of up to 7 L* on its side away from the window and up to 8 at its lower edge, and it touches the seat
    by a 2 px line, a soft shadow of 10 to 14 px on the seat and a soft one on the backrest away from the light.
    `list_only` (the plan's numbers): a product that is not shown from this picture; its place is the stripped room.
    (the picture, what was done to each soft product, the words of it, the tone's fit, and for each hard product the px of a
    thing that is neither the room nor the product inside its region)"""
    import cv2
    import numpy as np
    import measure as M
    base = cv2.imread(stripped)
    sent = cv2.imread(os.path.join(out, 'composed-input.jpg'))
    put = PL.load(os.path.join(out, 'pasted.json'))
    label = cv2.imread(os.path.join(out, 'pasted-mask.png'), cv2.IMREAD_GRAYSCALE) if os.path.exists(os.path.join(out, 'pasted-mask.png')) else np.zeros(base.shape[:2], np.uint8)
    H, W = base.shape[:2]
    room = [r['box'] for r in regions if r['of'] == 'in'] + [[p['box'][0] - p['box'][2], p['box'][1] - p['box'][3] // 2, 3 * p['box'][2], 2 * p['box'][3]] for p in put]
    came, how = to_photo(cv2.imread(result), base, room)
    own = lambda p: p['kind'] in own_pixels or p['n'] in own_pixels
    ours = lambda p: own(p) or p['n'] in list_only
    drawn = lambda p: p['kind'] in SOFT_KINDS and not ours(p)
    # which px are a product of the result (its pasted px and 3 px of the model's own edge), and where nothing of the result is shown
    things, zones = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    for k, p in enumerate(put):
        if ours(p):
            x, y, w, h = p['box']
            z = np.zeros((H, W), np.float32)
            z[max(0, y - h // 4):y + h + h // 4, max(0, x - w // 4):x + w + w // 4] = 1
            zones = np.maximum(zones, cv2.GaussianBlur(z, (0, 0), 8))  # a soft change of 20 to 30 px to the result
        else:
            # (a soft thing is drawn anew, a little fuller than its paste: an eighth of its width is its own too)
            reach = 2 * max(3, round(0.13 * p['box'][2])) + 1 if drawn(p) else 7
            things = np.maximum(things, cv2.GaussianBlur(cv2.dilate((label == k + 1).astype(np.float32), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (reach, reach))), (0, 0), 1.5))
    # (a product that is not shown from this picture gives it no region either: its place is another try's, or the stripped room's)
    mine_ = [r for r in regions if r['of'] == 'in' and any(not ours(p) for p in put if r in regions_of(p, regions))]
    m = region_mask(base.shape, mine_, 'in', [p['box'] for p in put if not ours(p)], things) * (1 - zones)
    toned, tone = M.tone_of(base, came, region_mask(base.shape, regions, 'in', [p['box'] for p in put]) < 0.01)
    as_lab = lambda im: cv2.cvtColor(np.clip(im, 0, 255).astype(np.float32) / 255, cv2.COLOR_BGR2Lab)
    lab, base_lab = as_lab(toned), as_lab(base)
    # the light of a lit lamp on the room: what the result is lighter by, seen wide (10 px) and never read off a product
    canvas = base.astype(np.float32)
    lamps = [p for p in put if p['kind'] == 'lamp' and p['n'] in lit and not ours(p)]
    if lamps:
        v = 1 - np.maximum(cv2.dilate((things > 0.05).astype(np.float32), np.ones((11, 11), np.uint8)), (zones > 0.05).astype(np.float32))
        d_lp, got = np.zeros_like(lab), np.zeros((H, W), np.float32)
        for wide in (10, 30, 90):
            # behind a product the light is not seen: it is carried in from around it, from further out when it must be
            den = cv2.GaussianBlur(v, (0, 0), wide)
            take = np.clip((den - 0.05) / 0.45, 0, 1) * (1 - got)
            d_lp += cv2.GaussianBlur((lab - base_lab) * v[..., None], (0, 0), wide) / np.maximum(den, 0.05)[..., None] * take[..., None]
            got += take
        reach = np.zeros((H, W), np.float32)
        for p in lamps:
            reach = np.maximum(reach, lamp_light(d_lp, p['box'], base.shape))
        glow = d_lp * (reach * np.clip(d_lp[..., 0], 0, 1))[..., None]  # light only: a lamp darkens nothing
        canvas = cv2.cvtColor(np.clip(base_lab + glow, [0, -127, -127], [100, 127, 127]).astype(np.float32), cv2.COLOR_Lab2BGR) * 255
    pasted_lab = as_lab(cv2.GaussianBlur(sent, (0, 0), 1.0))
    kept = []
    for k, p in enumerate(put):
        if ours(p) or drawn(p) or p['kind'] == 'lamp':
            continue
        mine = cv2.GaussianBlur(cv2.erode((label == k + 1).astype(np.float32), np.ones((5, 5), np.uint8)), (0, 0), 1.5)[..., None]
        lab[..., 1:] = lab[..., 1:] * (1 - mine) + pasted_lab[..., 1:] * mine
        # and its lightness: the model's shading stays, and where it went past the limit it is brought back to it. What is
        # held is how far the product's lightness went from the pasted one seen wide (8% of its width), so every side of
        # it stays inside the limit and no fine shading is lost (the basket of k6 and k7 came back 17 darker on its
        # shade side, after it was darkened in the paste already)
        sel = mine[..., 0] > 0.9
        if sel.sum() > 100:
            hard, wide, hold = (label == k + 1).astype(np.float32), max(4.0, 0.08 * p['box'][2]), TONE['dL'] - 2
            went = cv2.GaussianBlur((lab[..., 0] - pasted_lab[..., 0]) * hard, (0, 0), wide) / (cv2.GaussianBlur(hard, (0, 0), wide) + 1e-3)
            over = went - np.clip(went, -hold, hold)
            if float(np.abs(over[sel]).max()) > 0.05:
                lab[..., 0] = np.clip(lab[..., 0] - over * mine[..., 0], 0, 100)
                kept.append(f"{p['kind']} (lightness {went[sel].min():+.0f} to {went[sel].max():+.0f}, held to {-hold:.0f} to {hold:+.0f})")
                continue
        kept.append(p['kind'])
    final = canvas * (1 - m[..., None]) + cv2.cvtColor(lab, cv2.COLOR_Lab2BGR) * 255 * m[..., None]
    # a thing that is neither the room nor the product, inside a hard product's region (n1's second try: a second basket)
    found = {}
    for k, p in enumerate(put):
        if not ours(p) and not drawn(p):
            area = region_mask(base.shape, regions_of(p, regions), 'in', [p['box']], np.zeros((H, W), np.float32)) > 0.5
            found[p['n']] = max(found.get(p['n'], 0), strangers(lab, base_lab, area, label > 0))
    # what stays in front of a soft thing (a throw over the arm): no shadow of ours is drawn on it
    front = np.zeros((H, W), np.uint8)
    for st in stays or []:
        if st.get('kind') == 'throw' and len(st.get('mask') or []) >= 3:
            cv2.fillPoly(front, [np.round(np.float32([[q['x'], q['y']] for q in st['mask']])).astype(np.int32)], 1)
    cover = cv2.GaussianBlur(front.astype(np.float32), (0, 0), 1.2)
    away = {'left': 1, 'right': -1}.get(light, 0)  # the side away from the window
    step = lambda t: (lambda c: c * c * (3 - 2 * c))(np.clip(t, 0, 1))
    nth, soft = {}, []
    res = cv2.cvtColor(lab, cv2.COLOR_Lab2BGR) * 255
    for k, p in enumerate(put):
        at = nth[p['n']] = nth.get(p['n'], -1) + 1
        if drawn(p):
            # the model's own drawing of a soft thing, brought to the size it was pasted at
            read = (sizes or {}).get(str(p['n'])) or (sizes or {}).get(p['n']) or []
            mine = label == k + 1
            inner = cv2.erode(mine.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
            hue = pasted_lab[..., 1:][inner].mean(0) if inner.sum() > 100 else None
            how = fit_soft(final, canvas, res, lab, base, mine, p, read[at] if at < len(read) else None, cover, hue, p['n'] in hue_back)
            soft.append(dict(how, piece=at))
            kept.append(f"{p['kind']} (drawn by the model: " + (f"{how['w']:.2f} times as wide by its {how['by']}, {'left as it is' if how['did'] == 'kept' else 'brought to its pasted width' + (', and to be asked for again' if how['did'] == 'again' and how['scale'] != 1 else '') if how['did'] != 'again' or how['scale'] != 1 else 'too far to put right: to be asked for again'}" if how['by'] else 'not measured')
                        + (', its hue put back' if how.get('hue_back') else '') + ')')
            continue
        if not own(p) or p['n'] in list_only:
            continue
        x, y, w, h = p['box']
        pad = max(24, w // 4)
        X0, Y0, X1, Y1 = max(0, x - pad), max(0, y - pad), min(W, x + w + pad), min(H, y + h + pad)
        a0 = label[Y0:Y1, X0:X1] == k + 1
        if a0.sum() < 50:
            continue
        A = soft_edge(a0)[..., None]
        pl = as_lab(clean_rim(sent[Y0:Y1, X0:X1], a0))
        # the light: the result's lightness over the model's own cushion, brought down to the box ours was pasted in
        read = (sizes or {}).get(str(p['n'])) or (sizes or {}).get(p['n']) or []
        sw, sh = (float(np.clip(read[at][d], 0.9, 1.3)) for d in ('w', 'h')) if at < len(read) else (1.0, 1.0)
        cx, by = x + w / 2, y + h
        res_l = cv2.warpAffine(lab[..., 0], np.float32([[sw, 0, cx * (1 - sw)], [0, sh, by * (1 - sh)]]), (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)[Y0:Y1, X0:X1]
        wide, hard = max(4.0, 0.08 * w), a0.astype(np.float32)
        den = cv2.GaussianBlur(hard, (0, 0), wide) + 1e-3
        lit_by = np.clip((cv2.GaussianBlur(res_l * hard, (0, 0), wide) - cv2.GaussianBlur(pl[..., 0] * hard, (0, 0), wide)) / den, -12, 12)
        yy, xx = np.mgrid[Y0:Y1, X0:X1].astype(np.float32)
        tx = step((xx - (x + 0.85 * w)) / (0.15 * w)) if away > 0 else step(((x + 0.15 * w) - xx) / (0.15 * w)) if away < 0 else np.zeros_like(xx)
        sx, sy = 7 * tx, 8 * step((yy - (y + 0.88 * h)) / (0.12 * h))
        pl[..., 0] = np.clip(pl[..., 0] + lit_by - (np.maximum(sx, sy) + 0.5 * np.minimum(sx, sy)), 0, 100)
        # its touch: a soft shadow on the backrest away from the light, a soft one of 10 to 14 px on the seat, a 2 px dark line
        dx = away * max(4, round(0.045 * w))
        back = cv2.GaussianBlur(cv2.warpAffine(hard, np.float32([[1, 0, dx], [0, 1, 2]]), (X1 - X0, Y1 - Y0)), (0, 0), max(3.0, 0.03 * w)) * 0.2 * (yy < y + h - 1)
        seat, line_ = np.zeros_like(hard), np.zeros_like(hard)
        cv2.rectangle(seat, (round(x + 0.05 * w + 0.03 * w * away) - X0, y + h - 2 - Y0), (round(x + 0.95 * w + 0.03 * w * away) - X0, y + h + 11 - Y0), 0.4, -1)
        cv2.rectangle(line_, (round(x + 0.07 * w) - X0, y + h - 1 - Y0), (round(x + 0.93 * w) - X0, y + h - Y0), 0.55, -1)
        shadow = np.maximum(np.maximum(back, cv2.GaussianBlur(seat, (0, 0), 4.0)), cv2.GaussianBlur(line_, (0, 0), 0.8)) * (1 - cover[Y0:Y1, X0:X1])
        win = final[Y0:Y1, X0:X1] * (1 - shadow[..., None])
        final[Y0:Y1, X0:X1] = win * (1 - A) + cv2.cvtColor(pl, cv2.COLOR_Lab2BGR) * 255 * A
        kept.append(f"{p['kind']} (its own pixels)")
    return final, soft, kept, tone, found


def page_picture(out, stripped, result, regions, own_pixels=(), light=None, stays=(), sizes=None, lit=(), list_only=(), hue_back=(), take=None, name='composed.jpg'):
    """composed.jpg: the picture the page finally shows, and the one a judge looks at (page_layer makes one try's picture).
    `take` {the plan's number: another try's raw picture}: a product that passed in an earlier try keeps that try's picture in
    its own place, whatever a later try drew there (n1, 2026-12-24: the second try was asked for the cushions' width, drew a
    second basket in front of the lamp, and replaced a lamp and a basket that had passed). So a second try can only add what
    it was asked for. A lamp's light outside its region is laid on top from the try the lamp is taken from.
    Writes soft.json (what was done to each soft product) and strangers.json (a foreign thing in a hard product's region)"""
    import cv2
    import numpy as np
    take = take or {}
    put = PL.load(os.path.join(out, 'pasted.json'))
    final, soft, kept, tone, found = page_layer(out, stripped, result, regions, own_pixels, light, stays, sizes, lit, tuple(list_only) + tuple(take), hue_back)
    for other in sorted(set(take.values())):
        ns = [n for n in take if take[n] == other and n not in list_only]
        if not ns:
            continue
        rest = tuple(p['n'] for p in put if p['n'] not in ns)
        layer, soft2, kept2, _, found2 = page_layer(out, stripped, other, regions, own_pixels, light, stays, None, lit, tuple(list_only) + rest, hue_back)
        base = cv2.imread(stripped).astype(np.float32)
        # its own place: its regions and the box it was pasted in (a soft thing: as far as its size was put right)
        area = np.zeros(base.shape[:2], np.float32)
        for p in put:
            if p['n'] in ns:
                x, y, w, h = p['box']
                mx, my = (int(0.125 * w) + 34, int(0.125 * h) + 20) if p['kind'] in SOFT_KINDS else (6, 6)
                one = region_mask(base.shape, regions_of(p, regions), 'in', [[x - mx, y - 2 * my if p['kind'] in SOFT_KINDS else y - my, w + 2 * mx, h + (3 if p['kind'] in SOFT_KINDS else 2) * my]])
                area = np.maximum(area, one)
        area = area[..., None]
        final = (final + (layer - base) * (1 - area)) * (1 - area) + layer * area
        soft, kept, found = soft + soft2, kept + [f"{x} (from an earlier try)" for x in kept2], {**found, **found2}
    path = os.path.join(out, name)
    with open(path, 'wb') as f:
        f.write(PL.jpeg_bytes(final.clip(0, 255).astype(np.uint8), 93))
    PL.save(os.path.join(out, 'soft.json'), soft)
    PL.save(os.path.join(out, 'strangers.json'), {str(k): v for k, v in found.items()})
    print(f"  the picture the page shows (the result inside the regions, at the room's tone ({tone.get('by_dE')} dE moved); the stripped room everywhere else"
          + (f"; the pasted hue kept for: {', '.join(kept)}" if kept else '') + (f"; in the list only, not in the picture: {sorted(set(list_only))}" if list_only else '')
          + (f"; kept from an earlier try: {sorted(take)}" if take else '') + '):', path)
    return path


def new_lines(pic, base, win, axis):
    """the lines of `pic` that `base` has not, in a window, across one direction (axis 0: the upright lines, which tell a width).
    A faint line counts almost as a strong one: the edge of a lit shade against the wall it lights is faint"""
    import cv2
    import numpy as np
    x0, y0, x1, y1 = win

    def grad(im):
        g = cv2.GaussianBlur(cv2.cvtColor(im[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY).astype(np.float32), (0, 0), 1.5)
        return np.abs(cv2.Sobel(g, cv2.CV_32F, 1, 0) if axis == 0 else cv2.Sobel(g, cv2.CV_32F, 0, 1))
    return np.minimum(np.clip(grad(pic) - cv2.dilate(grad(base), np.ones((7, 7), np.uint8)), 0, None), 12.0) / 12.0


def stretch(a, b):
    """the profile `b` is the profile `a` stretched by how much, and shifted at its middle by how many px? (how alike, scale, shift)"""
    import numpy as np
    n = len(a)
    xs, c = np.arange(n, dtype=np.float32), (n - 1) / 2
    a0, b0, best = (a - a.mean()) / (a.std() + 1e-6), (b - b.mean()) / (b.std() + 1e-6), (-2.0, 1.0, 0.0)
    for k in np.arange(0.6, 1.7001, 0.004):
        for t in np.arange(-round(0.25 * n), round(0.25 * n) + 1, 1.0):
            w = np.interp((xs - c - t) / k + c, xs, a0, left=0, right=0)
            cc = float(np.dot(w - w.mean(), b0) / ((w.std() + 1e-6) * n))
            if cc > best[0]:
                best = (cc, float(k), float(t))
    return best


def size_kept(sent, came, base, box):
    """How much wider and taller is the pasted product in `came` (the model's picture) than in `sent` (what it was given), and how
    far did its foot and its middle go? `base` is the same room without it. Width and height are fitted apart, each from the
    profile of the product's own new lines across that direction (new_lines), so the whole outline votes and not its last px.
    Measured, 2026-12-24: a pasted picture scaled by 3% and by 10% reads 1.03 and 1.10 (within 0.4%); k3's lamp, redrawn taller,
    reads h x1.29 (the reader: 1.32); k4's lamp reads w x0.96 where a ruler says 0.99, since its legs came back thinner and its
    shade's edge softer: the measure is good to a px or two on each side, which is 3 to 4% of a thing 100 px wide"""
    x, y, w, h = box
    mx, my = round(0.45 * w) + 12, round(0.45 * h) + 12
    win = (max(0, x - mx), max(0, y - my), min(sent.shape[1], x + w + mx), min(sent.shape[0], y + h + my))
    out = {}
    import cv2
    for axis, name, at in ((0, 'w', x + w / 2 - win[0]), (1, 'h', y + h - win[1])):
        pa, pb = (cv2.GaussianBlur(new_lines(i, base, win, axis).sum(axis).reshape(1, -1), (0, 0), 1.5).ravel() for i in (sent, came))
        cc, k, t = stretch(pa, pb)
        # a point of the product at `at` (its middle for the width, its foot for the height) went this far
        out[name], out[name + '_alike'], out['side_px' if axis == 0 else 'foot_px'] = round(k, 3), round(cc, 2), round(t + (k - 1) * (at - (len(pa) - 1) / 2), 1)
    return out


def tone_kept(sent, came, base, box, lit=False):
    """Did the product keep its own colours? Its pixels (where the pasted picture differs from the room without it) are parted in
    two by their colour in the pasted picture (a basket: its body and its shade side), and for each part the mean change in Lab
    is said: dL, how much lighter or darker the room's light made it, which the wording allows; dab, how far its hue and chroma
    went, which is a colour drawn again when it is large. Measured on two pictures only (k4, k6, 2026-12-24): the lamp's shade and
    legs went by dab 2 to 6 and dL 0 to -10, the basket in its dark corner by dab 3 to 6 and dL -11 to -17, and the room itself,
    far from the products, by dab 1.6. The designer's gate (TONE): hue over 5 or lightness over 12 fails.
    `lit`: a lamp the prompt asks to glow. Its shade is the largest joined area that was pasted at L* 75 or more, and is a part
    of its own (`part` 'shade', with how light it and the wall beside it are now); the rest of it, legs and base, is the other
    part. A light base, or a lamp that is not lit, is parted like any thing"""
    import cv2
    import numpy as np
    x, y, w, h = box
    s, c, b = (i[y:y + h, x:x + w] for i in (sent, came, base))
    m = cv2.erode((np.abs(s.astype(int) - b.astype(int)).sum(2) > 14).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    if m.sum() < 200:
        return []
    ls, lc = (cv2.cvtColor(cv2.GaussianBlur(i, (0, 0), 1.5).astype(np.float32) / 255, cv2.COLOR_BGR2Lab) for i in (s, c))

    def part(sel, **more):
        d = (lc[sel] - ls[sel]).mean(0)
        return dict(share=round(float(sel.sum() / m.sum()), 2), was=[round(float(v), 1) for v in ls[sel].mean(0)], dL=round(float(d[0]), 1), dab=round(float(np.hypot(d[1], d[2])), 1),
                    da=round(float(d[1]), 1), db=round(float(d[2]), 1), **more)
    if lit:
        n, cc, stats, _ = cv2.connectedComponentsWithStats((m & (ls[..., 0] >= 75)).astype(np.uint8))
        big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA])) if n > 1 else 0
        if big and stats[big, cv2.CC_STAT_AREA] >= 0.08 * m.sum():
            shade = cc == big
            sx, sy, sw, sh = (int(stats[big, k]) for k in (cv2.CC_STAT_LEFT, cv2.CC_STAT_TOP, cv2.CC_STAT_WIDTH, cv2.CC_STAT_HEIGHT))
            # the wall beside the shade, at its height: a strip as wide as the shade, a quarter of its width away from it, on the
            # side that was the darker one before the lamp came (the side with no patch of sun on it)
            strips = []
            for x0 in (x + sx - sw // 4 - sw, x + sx + sw + sw // 4):
                x0, x1 = max(0, x0), min(came.shape[1], x0 + sw)
                if x1 - x0 >= 8:
                    win = (slice(y + sy, y + sy + sh), slice(x0, x1))
                    strips.append(tuple(float(np.median(cv2.cvtColor(i[win].astype(np.float32) / 255, cv2.COLOR_BGR2Lab)[..., 0])) for i in (base, came)))
            wall = min(strips)[1] if strips else None
            rest = m & ~shade
            return [part(shade, part='shade', now=round(float(np.median(lc[..., 0][shade])), 1), **({'wall': round(wall, 1)} if wall is not None else {}))] + (
                [part(rest, part='rest')] if rest.sum() >= 0.08 * m.sum() else [])
    P = ls[m]
    cv2.setRNGSeed(3)
    _, lab, _ = cv2.kmeans(P.astype(np.float32), 2, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 3, cv2.KMEANS_PP_CENTERS)
    parts = []
    for j in range(2):
        sel = np.zeros(m.shape, bool)
        sel[m] = lab.ravel() == j
        if sel.sum() >= 0.08 * m.sum():
            parts.append(part(sel))
    return parts


def tone_ok(kind, parts):
    """The colour gate (the designer's, 2026-12-24): a part may go 12 in lightness and 5 in hue.
    The lit shade of a lamp (tone_kept's part 'shade') is the one exception, the designer's too (after k8: its shade went 8.9
    in hue and failed, though the prompt itself asks for a shade that glows warm). Its hue may go toward warm only, by 14 in
    all: b* up (a fall of up to 2 is noise) and a* between -2 and +6, past which the shade is greenish or orange. Its lightness
    may go up by 12 and down by 8 only: a shade that darkened more looks switched off. It stays lighter by 10 at least than
    the legs and the base, and by 5 at least than the wall beside it (against dark legs a shade that is off passes too).
    The legs and the base are held to 12 and 5 like any thing. Its shape is the size gate's. (whether it passes, why not)"""
    why = []
    for t in parts:
        if t.get('part') == 'shade':
            if not -TONE['lit_down'] <= t['dL'] <= TONE['dL']:
                why.append(f"the lit shade's lightness {t['dL']:+.1f}")
            if t['dab'] > TONE['lit_dab'] or t['db'] < -2 or not -2 <= t['da'] <= 6:
                why.append(f"the lit shade's hue {t['dab']:.1f} (a* {t['da']:+.1f}, b* {t['db']:+.1f}), not only warmer")
            now = t.get('now', t['was'][0] + t['dL'])
            if any(o is not t and now - (o['was'][0] + o['dL']) < 10 for o in parts):
                why.append('the shade is not the light part of the lamp')
            if t.get('wall') is not None and now - t['wall'] < 5:
                why.append(f"the shade is not lighter than the wall beside it ({now:.0f} to {t['wall']:.0f})")
            continue
        if abs(t['dL']) > TONE['dL']:
            why.append(f"lightness {t['dL']:+.1f}")
        if t['dab'] > TONE['dab']:
            why.append(f"hue {t['dab']:.1f}")
    plain = [t for t in parts if not t.get('part')]
    if len(plain) > 1 and abs(plain[0]['dL'] - plain[1]['dL']) > TONE['apart']:
        why.append('its parts were lit apart')
    return not why, '; '.join(why)


TONE = dict(dab=5.0, dL=12.0, apart=15.0, lit_dab=14.0, lit_down=8.0)  # tone_kept, the designer's (2026-12-24): the basket of k7 came back 17 darker after it was darkened in the paste, and must not pass
GREW = 0.03  # the designer's gate for a hard thing (design check of 2026-12-24): 3% of its size
GREW_PX = 2  # and what the measure itself may be off by: a px on each side. Together 5% of its size at the most, never under 2 px
GREW_MOST = 0.05
ALIKE = 0.5  # below this the product's lines are not the ones that were pasted: it was drawn again
# a soft thing against the box it was pasted in (the designer's): shares of its width and its height; a cushion's middle may go 3%
SOFT = dict(cushions=dict(w=(-0.08, 0.05), h=(-0.10, 0.03), shift=0.03), throw=dict(w=(-0.05, 0.05), h=(-0.15, 0.15), shift=None))


def moved(out, result=None, base=None, composed=None, regions=(), verdict=None, own_pixels=(), lit=(), shown=None, fits=None, kept=None, found=None, name='moved.json'):
    """After the call: did the model keep every pasted product where it was and as big as it was?
    With `base` (the same room without the products: the stripped picture of `clean-composite`, at the photo's size) the result
    is first brought onto it (to_photo).
    A hard thing is measured in code against the picture that was sent (size_kept): its width, height, foot and middle. More than
    3% and 2 px (5% at the most) fails, and so does a product whose lines are no longer the pasted ones.
    A soft thing (a cushion, a throw) is NOT measured in code: a white cushion on a pale sofa has no outline the code can hold
    (k7: the fit of its lines locked onto the weave and the shadow under it and read the left one 1.33 times as wide, where the
    eye and the second reader say 1.10). It is held to the second reader's boxes (`verdict`, against the pasted boxes) under
    the designer's ranges; without a reader it is left to the eye, and the gate does not pass.
    A soft thing the model drew anew (FB144) is held by what the page did to it (`fits`, page_picture's soft.json): left as it
    is, brought to its pasted width, or too far to put right, which fails. A thing of `own_pixels` (the fallback, kinds or
    numbers) is not held at all: the page shows the cut-out's own pixels at the size they were pasted. Whether either is
    shown is the second reader's look at the finished picture.
    Its colours (tone_kept): lightness up to 12, hue up to 5; the lit shade of a lamp of `lit` by its own rule (tone_ok).
    `kept` {number: its rows}: a product that passed in an earlier try and is shown from that try is not judged again.
    `found` {number: px}: a thing that is neither the room nor the product inside a hard product's region (strangers); more
    than STRANGER of its box fails the product in this try.
    They are judged in `shown`, the picture the page shows (page_picture: the room's tone, the pasted hue, the lightness held),
    since that is what the visitor sees; what they were in the raw result is kept beside (`tone_raw`) and fails nothing.
    Printed and written to moved.json; returns whether every product passed (None: not measured)"""
    import cv2
    import numpy as np
    if not result:
        return None
    a = cv2.imread(composed or os.path.join(out, 'composed-input.jpg'))
    put = PL.load(os.path.join(out, 'pasted.json'))
    c = cv2.imread(base) if base else None
    if c is not None and c.shape != a.shape:
        raise SystemExit('the stripped room is not of the size of the pasted picture: nothing can be measured')
    b = cv2.imread(result)
    if c is not None:
        room = [r['box'] for r in regions if r['of'] == 'in'] + [[p['box'][0] - p['box'][2], p['box'][1] - p['box'][3] // 2, 3 * p['box'][2], 2 * p['box'][3]] for p in put]
        b, how = to_photo(b, c, room)
        print(f"  the result on the stripped room: {how.get('method')}, {how.get('inliers')} points, off by {how.get('shift_px')} px")
    else:
        b = cv2.resize(b, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_AREA)
    seen = cv2.imread(shown) if shown else None
    rows, ok, nth = [], True if c is not None else None, {}
    for n, old in (kept or {}).items():
        rows += [dict(r, kept=True) for r in old]
        print(f"  pasted {n} {old[0]['kind'] if old else ''}: passed in an earlier try, and is shown from it")
    for p in put:
        if p['n'] in (kept or {}):
            nth[p['n']] = nth.get(p['n'], -1) + 1
            continue
        x, y, w, h = p['box']
        ga, gb = (cv2.cvtColor(i[y:y + h, x:x + w], cv2.COLOR_BGR2GRAY).astype(np.float32) for i in (a, b))
        (dx, dy), _ = cv2.phaseCorrelate(ga, gb)
        row = dict(n=p['n'], kind=p['kind'], shift_px=[round(dx, 1), round(dy, 1)], changed=round(float(np.abs(ga - gb).mean()), 1))
        k = nth[p['n']] = nth.get(p['n'], -1) + 1  # the pieces of one product, left to right, as the reader's boxes are
        if c is not None:
            row.update(size_kept(a, b, c, p['box']))
            soft = SOFT.get(p['kind'])
            fit = next((x for x in fits or [] if x['n'] == p['n'] and x['piece'] == k), None)
            if fit and not (p['kind'] in own_pixels or p['n'] in own_pixels):
                row.update(drawn=True, fit={a: fit.get(a) for a in ('by', 'w', 'h', 'did', 'scale', 'h_after', 'drift', 'hue_back')})
                row['pass'], row['tone_pass'] = fit['did'] in ('kept', 'scaled'), True
                print(f"  pasted {p['n']} {p['kind']}: drawn by the model, "
                      + (f"w x{fit['w']:.2f}, h x{fit['h']:.2f} by its {fit['by']}: " if fit['by'] else 'not measured (no outline of its own, and no reader): ')
                      + dict(kept='left as it is', scaled=f"scaled by {fit['scale']:.3f} to its pasted width (its height then x{fit.get('h_after') or 0:.2f})",
                             again='to be asked for again' + (f" (scaled by {fit['scale']:.3f} meanwhile)" if fit['scale'] != 1 else ''), unmeasured='the eye decides')[fit['did']]
                      + (f"; its hue {fit['drift']} from the pasted one" + (' (put back)' if fit.get('hue_back') else '') if fit.get('drift') is not None else '')
                      + f": {'pass' if row['pass'] else 'FAIL'}")
                rows.append(row)
                continue
            if p['kind'] in own_pixels or p['n'] in own_pixels:
                read = ((verdict or {}).get('sizes') or {}).get(str(p['n'])) or ((verdict or {}).get('sizes') or {}).get(p['n']) or []
                row.update(own=True, **({'reader': read[k]} if k < len(read) else {}))
                row['pass'] = row['tone_pass'] = True
                print(f"  pasted {p['n']} {p['kind']}: the page shows its own pixels, at the size it was pasted"
                      + (f" (the model's own, not shown: w x{read[k]['w']:.2f}, h x{read[k]['h']:.2f})" if k < len(read) else ''))
                rows.append(row)
                continue
            if soft:
                read = ((verdict or {}).get('sizes') or {}).get(str(p['n'])) or ((verdict or {}).get('sizes') or {}).get(p['n']) or []
                if k < len(read):
                    row['reader'] = read[k]
                    row['pass'] = all(lo <= read[k][d] - 1 <= hi for d, (lo, hi) in (('w', soft['w']), ('h', soft['h'])))
                    said = f"the second reader: w x{read[k]['w']:.2f}, h x{read[k]['h']:.2f} (allowed w {soft['w'][0]:+.0%} to {soft['w'][1]:+.0%}, h {soft['h'][0]:+.0%} to {soft['h'][1]:+.0%})"
                else:
                    row['pass'], said = False, 'no second reader measured it: the eye decides, and the gate does not pass'
                print(f"  pasted {p['n']} {p['kind']}: {said}: {'pass' if row['pass'] else 'FAIL'}  [the code read w x{row['w']:.2f}, h x{row['h']:.2f}: not held to, a soft thing has no outline it can hold]")
            else:
                tol = lambda of: max(GREW_PX, min(GREW * of + GREW_PX, GREW_MOST * of))
                row['pass'] = (min(row['w_alike'], row['h_alike']) >= ALIKE
                               and all(abs(v) <= tol(of) for v, of in (((row['w'] - 1) * w, w), ((row['h'] - 1) * h, h), (row['side_px'], w), (row['foot_px'], h))))
                print(f"  pasted {p['n']} {p['kind']}: w x{row['w']:.2f}, h x{row['h']:.2f}, its foot {row['foot_px']:+.1f} px, its middle {row['side_px']:+.1f} px, alike {row['w_alike']:.2f}/{row['h_alike']:.2f}"
                      f": {'pass' if row['pass'] else 'FAIL (over 3% and 2 px, or drawn again)'}")
                alien = int((found or {}).get(p['n'], (found or {}).get(str(p['n']), 0)))
                if alien > STRANGER * w * h:
                    row.update(stranger_px=alien)
                    row['pass'] = False
                    print(f"  pasted {p['n']} {p['kind']}: ANOTHER THING CAME INTO ITS PLACE ({alien} px that are neither the room nor the product): FAIL; this try is not shown there")
            glows = p['kind'] == 'lamp' and p['n'] in lit
            row['tone'] = tone_kept(a, b if seen is None else seen, c, p['box'], glows)
            row['tone_pass'], row['tone_why'] = tone_ok(p['kind'], row['tone'])
            if seen is not None:
                row['tone_raw'] = tone_kept(a, b, c, p['box'], glows)
            ok = ok and row['pass'] and row['tone_pass']
            print(f"  pasted {p['n']} {p['kind']}: its colours, part by part (dL, dab): " + ', '.join(f"{t.get('part') or 'part'} {t['dL']:+.1f}/{t['dab']:.1f}" for t in row['tone'])
                  + f": {'pass' if row['tone_pass'] else 'FAIL (' + row['tone_why'] + ')'}"
                  + (" [in the page's picture; in the raw result: " + ', '.join(f"{t['dL']:+.1f}/{t['dab']:.1f}" for t in row['tone_raw']) + (']' if tone_ok(p['kind'], row['tone_raw'])[0] else ', which would fail]') if seen is not None else ''))
        else:
            print(f"  pasted {p['n']} {p['kind']}: its patch shifted {row['shift_px']} px, changed {row['changed']} (no picture without the products: its size was not measured)")
        rows.append(row)
    PL.save(os.path.join(out, name), rows)
    return ok


def lit_of(plan, cat):
    """the plan's numbers of the lamps the prompt asks to glow: a lamp whose words carry a colour of light (kelvin)"""
    words = {p['product']['id']: p.get('words') or {} for p in PL.load(os.path.join(cat, 'room-design', 'catalog.json'))['products']}
    return {l['n'] for l in plan['lines'] if l['n'] and l['icon'] == 'lamp' and words.get(l['product_id'], {}).get('kelvin')}


def page_work(out, base, result, plan, cat, verdict, own=(), look=None, kept=None, tag=''):
    """What the page does once a picture came, in its order (FB144): the finished picture, with every soft product the model
    drew brought to its pasted size; the code gate (sizes in the result, colours in the finished picture, no foreign thing in
    a hard product's region); the second reader's look at that picture (`look`: a function that sends it, with the numbers
    shown by their own pixels and each soft product's hue drift, and gives what comes next for each; None in a walk that pays
    nothing); and what the look asks for: a hue put back, a cushion's own pixels and a look at those, or a product left in the
    list only. `own`: kinds or numbers shown by their own pixels from the start (for the eye only).
    `kept` {number: dict(result, rows, soft)}: the products that passed in an earlier try. They are shown from that try and
    are not judged again: a second try can only add what it was asked for (n1: the second try replaced a lamp and a basket
    that had passed with a picture in which a second basket stood in front of the lamp).
    `tag` names this try's files ('-try1': composed-try1.jpg, moved-try1.json).
    (the gate; what the page ended with: `own`, `only`, `hue`, the products that passed here, with what is needed to keep
    them, and for those that did not: [{n, ratio}] and what the look found wrong, for the words of a second try)"""
    lit = lit_of(plan, cat)
    kept = kept or {}
    end = dict(own=tuple(own), only=(), hue=(), sizes=[], again=False, fails=[], failed=[], passed={})
    take = {n: v['result'] for n, v in kept.items()}
    draw = lambda: page_picture(out, base, result, plan['regions'], end['own'], plan.get('light'), plan.get('stays') or (), (verdict or {}).get('sizes'), lit, end['only'], end['hue'],
                                take, f'composed{tag}.jpg')
    shown = draw()
    soft = PL.load(os.path.join(out, 'soft.json'))
    gate = moved(out, result, base, regions=plan['regions'], verdict=verdict, own_pixels=end['own'], lit=lit, shown=shown, fits=soft,
                 kept={n: v['rows'] for n, v in kept.items()}, found=PL.load(os.path.join(out, 'strangers.json')), name=f'moved{tag}.json')
    rows = PL.load(os.path.join(out, f'moved{tag}.json'))
    numbers = sorted({l['n'] for l in plan['lines'] if l['n']})
    ok = {n: all(r.get('pass') and r.get('tone_pass', True) for r in rows if r['n'] == n) for n in numbers}
    # a width the page could not put right is asked for again, in the designer's sentence; so is a hard product that failed
    # (a hard product: only when it is its size that failed, by more than the gate's 3%, not when another thing came into its place)
    wide = lambda n: [x['w'] for x in soft if x['n'] == n and x['did'] == 'again' and x.get('w')] + [r[d] for r in rows if r['n'] == n and not r.get('drawn') and not r.get('pass') and 'w' in r
                                                                                                  for d in ('w', 'h') if abs(r[d] - 1) > GREW]
    end['sizes'] = [dict(n=n, ratio=round(max(wide(n), key=lambda v: abs(v - 1)), 2)) for n in numbers if not ok[n] and n not in kept and wide(n)]
    said = []
    if look and any(l['n'] and l['icon'] in SOFT_KINDS and l['n'] not in kept for l in plan['lines']):
        for _ in range(2):  # the look at the drawn picture, and one more at a cushion's own pixels
            drift = [dict(n=n, dab=max(x['drift'] for x in soft if x['n'] == n and x.get('drift') is not None)) for n in sorted({x['n'] for x in soft if x.get('drift') is not None})]
            said = [x for x in (look(shown, [n for n in end['own'] if isinstance(n, int)], drift) or []) if x['n'] not in kept]
            for x in said:
                print(f"  the second reader on item {x['n']}: {', '.join(x['fails']) or 'no fault'}: {x['next']}")
            take_ = lambda what: tuple(x['n'] for x in said if x['next'] == what)
            if take_('again'):
                end['fails'] = [dict(code=c, n=x['n']) for x in said if x['next'] == 'again' for c in x['fails']]
                for n in take_('again'):
                    ok[n] = False
                break
            end.update(hue=end['hue'] + take_('colour'), only=end['only'] + take_('list'), own=end['own'] + take_('own'))
            if take_('colour') or take_('list') or take_('own'):
                shown = draw()
                soft = PL.load(os.path.join(out, 'soft.json'))
            if take_('list'):
                print(f"  IN THE LIST ONLY: {sorted(take_('list'))} leave the picture (the page says: a product is in the list only)")
            if not take_('own'):
                break
    for n in numbers:
        if n in kept:
            end['passed'][n] = kept[n]
        elif ok[n] and n not in end['only']:
            end['passed'][n] = dict(result=result, rows=[r for r in rows if r['n'] == n], soft=[x for x in soft if x['n'] == n])
        elif n not in end['only']:
            end['failed'].append(n)
    end['again'] = bool(end['failed'])
    if gate is False:
        print('  THE CODE GATE FAILS: a pasted product moved or changed its size by more than 3%, a soft one is too far to put right, another thing came into its place, or a colour went')
    if end['again']:
        print(f"  TO BE ASKED FOR AGAIN (the job's second try), and only these: {end['failed']} {end['sizes'] or ''} {end['fails'] or ''}; what passed is kept as it is: {sorted(end['passed'])}")
    return gate, end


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
        # a failed call says its status and the provider's own reason (the server scrubs it: no key, nothing of a picture)
        print(f"  call {c['role']:6s} {c['provider']:12s} ${c['cost_micros'] / 1e6:.4f}  {c['ms'] / 1000:.1f} s  {c['fault'] or 'ok'}"
              + (f" (HTTP {c.get('http')}: {PL.hide(c.get('why') or 'no reason was given')})" if c['fault'] else ''))
    for p in (rec.get('run') or {}).get('parts') or []:
        print(f"  the second reader, crop {p['n']}:", json.dumps(p.get('verdict'), ensure_ascii=False)[:400])
    if rec.get('run'):
        r = rec['run']
        print(f"  the run, {r['ms'] / 1000:.1f} s: HTTP {r['status']}  {json.dumps(r.get('job') or r.get('failed'), ensure_ascii=False)}")
        if r.get('verdict'):
            print('  the second reader:', json.dumps(r['verdict'], ensure_ascii=False)[:600])
        if rec.get('look'):
            print("  the second reader on the page's finished picture:", json.dumps(rec['look'], ensure_ascii=False)[:300])
        if r.get('picture'):
            print('  the picture as the model gave it (the page puts the photo back around the regions of plan.json):', r['picture'])
    if rec.get('error'):
        print('  STOPPED:', PL.hide(rec['error']))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('room')
    ap.add_argument('--renderer', choices=['gemini', 'seedream'], required=True)
    ap.add_argument('--cleaner', choices=['gemini', 'seedream'])
    ap.add_argument('--nudge', default='', help="composite: move a pasted product by hand, px: 'lamp:dx,dy;basket:dx,dy' (the icon's name, or the plan's number; 'cushions.2' is the second piece from the left alone). For the pilot only: the page has no hand")
    ap.add_argument('--clean-from-run', default='', help="clean-composite: an earlier run of this tool whose first call was paid for (c1-live-clean-composite-gemini-k5): its stripped room is used again, the first call is not made, and only the seat is paid for")
    ap.add_argument('--clean-file', default='', help="clean-composite: a stripped room in the scratch, at the photo's size, looked at and put right by hand (scraps, a second strip): the products are pasted onto it as it is, and no first call is made")
    ap.add_argument('--strip-again', default='', help="with --only-clean and --eye: ids of room.json ('12,15'). Only these leave, from the picture of --clean-file: what the first strip left standing")
    ap.add_argument('--only-clean', action='store_true', help='clean-composite: the first call alone. Its stripped room is looked at, and a later run pastes onto it (--clean-from-run), so no product is paid for on a room that was stripped badly')
    ap.add_argument('--lean', type=float, default=0.0, help='composite: a pair of cushions is pasted leaning apart by this many degrees (0: upright, as its still shows it)')
    ap.add_argument('--own-pixels', default='none', help="for the eye only: kinds (cushions) shown by their own pasted pixels from the start. The default (FB144) is the model's own drawing, brought to its pasted size in code; its own pixels come in only as the look's fallback")
    ap.add_argument('--choose', default='', help="the product an icon is turned to, as the visitor's wheel does: 'cushions:<product id>' (several with ';'). It must be offered in the style (--allow lets a product in)")
    ap.add_argument('--any-cutout', action='store_true', help='composite: offer every product, also one whose cut-out no eye approved (the way of the runs up to k9; the tool then says which is not approved)')
    ap.add_argument('--try', dest='try_', type=int, default=0, help="with --page-again: the page's work on the raw picture of that try alone (1: try1-result.jpg); it writes composed-try1.jpg and moved-try1.json and touches nothing else")
    ap.add_argument('--page-again', action='store_true', help="no call and no walk: the page's own work (the code gate and composed.jpg) is done again on the files of a run that was paid for already, by its name (--tag)")
    ap.add_argument('--fit', choices=['plan', 'height'], default='plan', help="composite: 'plan' brings a basket, a bowl and a vase to the outline's width (a basket's handles are not in its card's height); 'height' is the paste of k3 and k4")
    ap.add_argument('--clean-from', default='', help="clean-composite: a pilot job whose final picture is the stripped room, already paid for (c1-clean-seedream): the first call is not made, and the seat step is tested alone")
    ap.add_argument('--passes', choices=['one', 'two', 'items', 'composite', 'clean-composite'], default='one', help='items: one call a product, on a crop of the photo cut here, put back here. composite: the products are cut out of our own stills and pasted in here, and one call finishes the picture (no guide)')
    ap.add_argument('--check', choices=['advise', 'enforce', 'off'], default='advise')
    ap.add_argument('--see', choices=['flash', 'lite'], default='flash')
    ap.add_argument('--style')
    ap.add_argument('--ticks', help='icons, comma separated (default: the ready ticks)')
    ap.add_argument('--cap', type=int, default=4, help='products in one picture')
    ap.add_argument('--see-from', help="a pilot `see` job whose paid answer is the diagnosis (c1-see-flash38): no call to the reader, and the very sheet that was looked at is what is sent")
    ap.add_argument('--eye', action='store_true', help='the plan is made of room.json as it was corrected by eye (no call to the reader): its objects, their outlines, its free places, and what it removes with nothing in its place')
    ap.add_argument('--allow', help='products let into the style by name, comma separated, as room.json `allow` does in the pilot: a technical check, never the look of the style')
    ap.add_argument('--guide', choices=['apart', 'dim', 'dim-apart'], default='apart', help="apart: the server's dark sheet. dim: the designer's plan B, the same shapes over a dimmed grey copy of the photo, sent as the page would send a guide drawn over the photo, with the wording of `over`. dim-apart: the same picture with the wording of `apart` (the hybrid: the base yellow, image 2 said to be a grey copy)")
    ap.add_argument('--marks', choices=['full', 'quiet'], default='full', help='quiet (dim guides only): corner ticks instead of whole frames and no number badges: less for a model to copy')
    ap.add_argument('--old-size', action='store_true', help='a product that replaces a bigger thing is told how much smaller it is (ROOM_DESIGN_OLD_SIZE=on, a draft sentence)')
    ap.add_argument('--tag', default='a', help='a letter that tells runs of the same setting apart')
    ap.add_argument('--approve')
    ap.add_argument('--cap-usd', type=float)
    a = ap.parse_args(argv)
    if not PL.ROOM_ID.match(a.room) or a.room[0] not in 'cr':
        raise SystemExit("one of our own rooms (c0..c9), or a photo the owner sent for the pilot (r1..r9, FB136): never a visitor's")
    photo = PL.rdir(a.room, 'work.jpg')
    if not os.path.exists(photo):
        raise SystemExit(f'{a.room}: no photo (pilot.py case {a.room})')
    if a.room[0] == 'r' and not os.path.exists(PL.rdir(a.room, 'room.json')):
        raise SystemExit(f'{a.room}: no room.json (pilot.py diagnosed {a.room}); nothing was sent')
    room, meta = PL.load(PL.rdir(a.room, 'room.json')), PL.load(PL.rdir(a.room, 'meta.json'))
    if a.room[0] == 'r' and not (room.get('seen') or {}).get('no_people'):
        raise SystemExit(f'{a.room}: nothing was sent: nobody has looked that there are no people in the photo (pilot.py photo --no-people <who looked>)')
    clean_file = os.path.abspath(a.clean_file) if a.clean_file else ''
    if clean_file:
        import cv2
        im = cv2.imread(clean_file)
        if os.path.commonpath([clean_file, PL.work()]) != PL.work() or im is None or (im.shape[1], im.shape[0]) != (meta['w'], meta['h']):
            raise SystemExit("--clean-file: a picture in the scratch folder, at the photo's size; nothing was sent")
    if a.strip_again:
        if not (a.only_clean and a.eye and clean_file):
            raise SystemExit('--strip-again needs --only-clean, --eye and --clean-file; nothing was sent')
        ids = {int(i) for i in a.strip_again.split(',')}
        room['objects'] = [dict(o, action='remove') if o['id'] in ids else o for o in room['objects'] if o['action'] == 'keep' or o['id'] in ids]
        photo = clean_file
    if a.room[0] == 'r' and 'seedream' in (a.renderer, a.cleaner):
        raise SystemExit("a photo of the owner's home goes only to Google in this tool: --renderer gemini; nothing was sent")
    live = a.approve is not None
    if live and (a.approve != PL.RULE or not a.cap_usd or a.cap_usd <= 0):
        raise SystemExit(f'a live run needs --approve {PL.RULE} and --cap-usd over 0; nothing was sent')
    if live and a.cap_usd > PL.CAP:
        raise SystemExit(f'the cap of the pilot is ${PL.CAP:.2f} ({PL.RULE}); nothing was sent')

    # where the page pastes, the catalogue is written with its cut-outs: the server then offers only a product whose cut-out an
    # eye approved (cutouts.py), as the site's own catalogue will. --any-cutout is the old way: every product, approved or not
    pastes = a.passes in ('composite', 'clean-composite') and not a.any_cutout
    cat = os.path.join(PL.work(), 'live', 'catalog-cutouts' if pastes else 'catalog')
    if not os.path.exists(os.path.join(cat, 'room-design', 'catalog.json')) or (pastes and os.path.getmtime(os.path.join(cat, 'room-design', 'catalog.json')) < os.path.getmtime(os.path.join(PL.REPO, 'assets', 'room-design', 'cutouts', 'index.json'))):
        done, left = X.build(cat, cutouts=pastes)
        print(f"the catalog: {len(done)} products with words and a still of ours, {len(left)} left out" + (f"; {sum(1 for p in done if (p.get('words') or {}).get('cutout'))} of them with an approved cut-out, and only those are offered" if pastes else ''))
    see = None
    if a.see_from:
        see = PL.jdir(a.see_from, 'answer.json')
        if not a.see_from.startswith(a.room + '-see-') or not os.path.exists(see):
            raise SystemExit(f'{a.see_from}: no answer of a diagnosis of {a.room} in the scratch; nothing was sent')
    also = []
    if a.eye:
        if a.see_from:
            raise SystemExit('--eye or --see-from, not both')
        ans, also = eye_answer(room, meta['w'], meta['h'])
        see = PL.rdir(a.room, 'answer-eye.json')
        PL.save(see, ans)
    name = f"{a.room}-live-{a.passes}-{a.renderer}{'+' + a.cleaner if a.cleaner else ''}{'-' + a.guide if a.guide != 'apart' else ''}{'-quiet' if a.marks == 'quiet' else ''}{'-old' if a.old_size else ''}-{a.tag}"
    job = dict(photo=photo, catalog_dir=cat, out_dir=os.path.join(PL.work(), 'live', name), cap_usd=0, style=a.style, width_cm=(room.get('reference') or {}).get('width_cm'),
               focal35=room.get('focal35') or meta.get('focal35'), height_cm=room.get('height_cm'), see_answer=see, also_out=also or None, allow=a.allow.split(',') if a.allow else None,
               ref=dict(kind=room['reference']['kind'], a=dict(x=room['reference']['a'][0] * meta['w'], y=room['reference']['a'][1] * meta['h']), b=dict(x=room['reference']['b'][0] * meta['w'], y=room['reference']['b'][1] * meta['h'])) if room.get('reference') else None, ticks=a.ticks.split(',') if a.ticks else None,
               env=dict(ROOM_DESIGN_RENDERER=a.renderer, ROOM_DESIGN_CLEANER=a.cleaner, ROOM_DESIGN_PASSES=a.passes, ROOM_DESIGN_GUIDE='apart', ROOM_DESIGN_CHECK=a.check, ROOM_DESIGN_SEE_MODEL=a.see,
                        ROOM_DESIGN_CAP=str(a.cap), ROOM_DESIGN_OLD_SIZE='on' if a.old_size else None, ROOM_DESIGN_MARKS='quiet' if a.marks == 'quiet' and a.guide == 'dim-apart' else None))
    own = tuple(k for k in a.own_pixels.split(',') if k and k != 'none')
    if a.choose:
        job['chosen'] = {f'icon:{k}': v for k, _, v in (part.partition(':') for part in a.choose.split(';'))}
    if a.page_again:
        out = job['out_dir']
        raw = f'try{a.try_}-result.jpg' if a.try_ else 'result.jpg'
        need = [f for f in (raw, 'cleaned-fit.jpg', 'composed-input.jpg', 'pasted.json', 'pasted-mask.png', 'plan.json') if not os.path.exists(os.path.join(out, f))]
        if a.passes != 'clean-composite' or need:
            raise SystemExit(f'{name}: not a run of clean-composite with its files ({need}); nothing was done')
        paid = next((j for k, j in PL.Ledger().d['jobs'].items() if k.startswith(name + '-') and (j.get('result') or {}).get('verdict')), {})
        print(f"{name}: the page's own work again, on the files of the run (no call)" + (f', on its try {a.try_} alone' if a.try_ else ''))
        # (the ledger has the reader's verdict of the run's last picture only: an earlier try is judged by the code alone)
        said = None if a.try_ else (paid.get('result') or {}).get('verdict')
        _, end = page_work(out, os.path.join(out, 'cleaned-fit.jpg'), os.path.join(out, raw), PL.load(os.path.join(out, 'plan.json')), cat, said, own, tag=f'-try{a.try_}' if a.try_ else '')
        print(f"  passed: {sorted(end['passed'])}; to be asked for again: {end['failed']}; what the page did to each soft product: {os.path.join(out, 'soft.json')}")
        return
    print(f'{name}: the dry walk (the server\'s mock models, no call)')
    dry = server(dict(job, mode='mock'), False)
    if a.eye and dry.get('plan'):
        eye_regions(dry['plan'], room, meta['w'], meta['h'])
    if a.passes == 'items' and (dry.get('plan') or {}).get('crops'):
        cut_crops(photo, job, dry['plan'], a)
        dry = server(dict(job, mode='mock'), False)
        compose(photo, dry, job['out_dir'])
    elif a.passes in ('composite', 'clean-composite') and (dry.get('plan') or {}).get('composed'):
        nudge = {}
        for part in (a.nudge.split(';') if a.nudge else []):
            n, _, v = part.partition(':')
            n, _, which = n.partition('.')  # 'cushions.2': the second one from the left alone
            # by the icon's name ('lamp:25,0') or by the plan's number: a number is another product when the ticks change
            line = next((x for x in dry['plan']['lines'] if x['n'] and (x['icon'] == n or str(x['n']) == n)), None)
            if not line:
                raise SystemExit(f'--nudge {part}: no such product in the plan; nothing was sent')
            nudge[(line['n'], int(which) - 1) if which else line['n']] = tuple(int(c) for c in v.split(','))
        if nudge:
            job['moved'] = move_plan(dry['plan'], nudge, room if a.eye else None, meta['w'], meta['h'])
            nudge = {}
        # `clean-composite`: the products are pasted onto the stripped room. From a pilot job that was paid for already (the seat
        # step alone), else from the first call; in the dry walk that call is the mock's, which gives the photo back as it is
        strip = a.passes == 'clean-composite' and dry['plan']['steps'][0] == 'clean'
        fitted = os.path.join(job['out_dir'], 'cleaned-fit.jpg')

        def stripped(raw_path):
            """the first call's picture, made ready for the paste: onto the photo, with the photo's own pixels around what left"""
            import cv2
            im, how = strip_room(cv2.imread(photo), cv2.imread(raw_path), dry['plan']['regions'])
            if how.get('method') != 'sift-affine':
                raise SystemExit('the stripped room cannot be matched to the photo: nothing is pasted onto it, and nothing more was sent')
            with open(fitted, 'wb') as f:
                f.write(PL.jpeg_bytes(im, 95))
            print(f"  the stripped room on the photo ({how['inliers']} points, off by {how['shift_px']} px; the photo's own pixels around what left):", fitted)
            return fitted
        if strip and a.clean_from:
            import cv2
            src = PL.jdir(a.clean_from, 'final.png')
            if not a.clean_from.startswith(a.room + '-clean') or not os.path.exists(src):
                raise SystemExit(f'{a.clean_from}: no stripped picture of {a.room} in the scratch; nothing was sent')
            im = cv2.imread(src)
            if (im.shape[1], im.shape[0]) != (meta['w'], meta['h']):
                raise SystemExit(f'{a.clean_from}: its picture is not the size of the photo; nothing was sent')
            cleaned = fitted
            with open(cleaned, 'wb') as f:
                f.write(PL.jpeg_bytes(im, 95))
            print('  the stripped room, from a pilot job already paid for (whole: it took out more than this plan asks):', cleaned)
        elif strip and clean_file and not a.strip_again:
            cleaned = clean_file
        elif strip and a.clean_from_run:
            src = next((os.path.join(PL.work(), 'live', a.clean_from_run, f) for f in ('cleaned.jpg', 'cleaned.png') if os.path.exists(os.path.join(PL.work(), 'live', a.clean_from_run, f))), None)
            if not a.clean_from_run.startswith(a.room + '-live-clean-composite-') or not src:
                raise SystemExit(f'{a.clean_from_run}: no stripped picture of {a.room} from a run of this tool; nothing was sent')
            cleaned = stripped(src)
        elif strip:
            cleaned = (server(dict(job, mode='mock', stage='clean'), False).get('run') or {}).get('cleaned')
            print("  the stripped room: in the dry walk the mock gives the photo back, so the old things are still in the pasted picture; the paid run pastes onto the real one")
        else:
            cleaned = None
        job['guide_file'] = paste_products(cleaned or photo, dry['plan'], cat, job['out_dir'], nudge, a.fit, a.lean)
        if strip:
            job['clean_file'] = cleaned
        job['pasted_file'] = os.path.join(job['out_dir'], 'pasted.json')
        for f in os.listdir(job['out_dir']):
            if f.startswith('call-') and '-clean' not in f:
                os.remove(os.path.join(job['out_dir'], f))
        moved_plan = dry['plan']  # with what was moved by hand and drawn by eye: the server's own copy knows neither
        dry = server(dict(job, mode='mock'), False)
        if dry.get('plan'):
            dry['plan'] = moved_plan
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
    if a.passes == 'clean-composite' and (dry.get('run') or {}).get('picture') and (dry.get('plan') or {}).get('composed'):
        # the mock gives the pasted picture back: what the page makes of it shows a cushion's edge and its touch, with no light of a model
        print("  the page's own work on the mock's picture (the pasted one: a cushion's own pixels, its edge and its shadow, before any model lit it):")
        # (nothing leaves: the photo itself is the room before the products)
        shown = page_picture(job['out_dir'], job.get('clean_file') or photo, dry['run']['picture'], dry['plan']['regions'], own, dry['plan'].get('light'), dry['plan'].get('stays') or (), None, lit_of(dry['plan'], cat))
        if any(x['n'] and x['icon'] in SOFT_KINDS for x in dry['plan']['lines']):
            # the look is walked too: the mock has no reader, so nothing is judged, but the address takes the page's picture
            seen = (server(dict(job, mode='mock', stage='look', look_file=shown), False).get('run') or {})
            print(f"  the second reader's look at that picture, walked dry: HTTP {seen.get('status')}, {[(x['n'], x['next']) for x in (seen.get('look') or {}).get('soft') or []]} (the paid run asks the real reader: once a try, and once more for a cushion's own pixels)")
            if seen.get('status') != 200:
                dry['error'] = 'the look at the finished picture was refused: ' + json.dumps(seen.get('failed'), ensure_ascii=False)
    print(f"  what the paid run sends, to read before paying: {job['out_dir']}/call-1-*.prompt.txt and call-1-*-image-*")
    w = dry['worst_micros']
    worst = {'google': 0, 'byteplus': 0}
    worst['google'] += w['see'] + 2 * w['check']
    n = len((dry.get('plan') or {}).get('crops') or []) if a.passes == 'items' else 1
    worst['google'] += (n - 1) * 2 * w['check']
    worst[ACCOUNT[a.renderer]] += n * 2 * w['render']
    if a.passes == 'two' or (a.passes == 'clean-composite' and not (a.clean_from or a.clean_from_run or clean_file) and (dry.get('plan') or {}).get('steps', [''])[0] == 'clean'):
        worst[ACCOUNT[a.cleaner or a.renderer]] += 2 * w['clean']
    looked = a.passes == 'clean-composite' and any(x['n'] and x['icon'] in SOFT_KINDS for x in (dry.get('plan') or {}).get('lines') or [])
    if looked:
        worst['google'] += 3 * w['check']  # the second reader's look at the page's finished picture: once a try, and once more at a cushion's own pixels
    held = None
    if a.only_clean:
        held = round(sum(worst.values()) / 1e6, 4)  # the server holds the price of a whole run before its first call; what this run may spend is `worst`
        if a.passes != 'clean-composite' or a.clean_from or a.clean_from_run or (dry.get('plan') or {}).get('steps', [''])[0] != 'clean':
            raise SystemExit('--only-clean: there is nothing to strip in this run; nothing was sent')
        worst = {'google': w['see'], 'byteplus': 0}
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
            first = None
            reused = a.clean_from or a.clean_from_run or (clean_file and not a.strip_again)
            base = job.get('clean_file') if a.passes == 'clean-composite' and reused else None
            if a.passes == 'clean-composite' and dry['plan']['steps'][0] != 'clean':
                base = photo  # nothing leaves: the photo itself is the room without the products
            if a.passes == 'clean-composite' and not reused and dry['plan']['steps'][0] == 'clean':
                # the first call: the room is stripped; the products are pasted onto what came back, and only then the second call
                for f in ('cleaned.jpg', 'cleaned.png'):  # the mock's, of the dry walk: it is the photo itself, and never a stripped room
                    if os.path.exists(os.path.join(job['out_dir'], f)):
                        os.remove(os.path.join(job['out_dir'], f))
                first = server(dict(job, mode='live', cap_usd=held or total, stage='clean'), True)
                cleaned = (first.get('run') or {}).get('cleaned')
                if cleaned:
                    base = job['clean_file'] = stripped(cleaned)
                    job['guide_file'] = paste_products(base, dry['plan'], cat, job['out_dir'], nudge, a.fit, a.lean)
            if first is not None and (a.only_clean or not (first.get('run') or {}).get('cleaned')):
                rec = first  # it was all that was asked, or the room was not stripped: nothing is pasted and no second call is made
            else:
                rec = server(dict(job, mode='live', cap_usd=total), True)
                rec['calls'] = ((first or {}).get('calls') or []) + (rec.get('calls') or [])
            compose(photo, rec, job['out_dir'])
            if a.passes in ('composite', 'clean-composite'):
                got = (rec.get('run') or {}).get('picture')
                if got and base:
                    seed = dict(tries=1)

                    def look(shown, own_n, drift):
                        seen = server(dict(job, mode='live', cap_usd=total, stage='look', look_file=shown, look_own=own_n, look_drift=drift, seed=seed), True)
                        rec['calls'] = (rec.get('calls') or []) + (seen.get('calls') or [])
                        rec['look'] = (rec.get('look') or []) + [(seen.get('run') or {}).get('look') or dict(error=seen.get('error') or (seen.get('run') or {}).get('failed'))]
                        return (rec['look'][-1] or {}).get('soft')
                    gate, end = page_work(job['out_dir'], base, got, dry['plan'], cat, (rec.get('run') or {}).get('verdict'), own, look if looked else None)
                    rec['tries'] = [dict(verdict=(rec.get('run') or {}).get('verdict'), passed=sorted(end['passed']), failed=end['failed'])]
                    if end['again']:
                        # the job's second try: only for what failed, told what was wrong in the designer's sentences. What passed
                        # is kept from the first picture, whose files stay beside the second's
                        for f in ('result.jpg', 'composed.jpg', 'moved.json', 'soft.json', 'strangers.json'):
                            if os.path.exists(os.path.join(job['out_dir'], f)):
                                os.replace(os.path.join(job['out_dir'], f), os.path.join(job['out_dir'], 'try1-' + f))
                        kept = {n: dict(v, result=os.path.join(job['out_dir'], 'try1-result.jpg')) for n, v in end['passed'].items()}
                        seed = dict(tries=1, soft_fails=end['fails'])
                        more = server(dict(job, mode='live', cap_usd=total, sizes=end['sizes'], only=end['failed'], seed=seed), True)
                        rec['calls'] = (rec.get('calls') or []) + (more.get('calls') or [])
                        seed = dict(tries=2)
                        got = (more.get('run') or {}).get('picture')
                        if got:
                            rec['run'] = more.get('run')
                            gate, end = page_work(job['out_dir'], base, got, dry['plan'], cat, (rec.get('run') or {}).get('verdict'), own, look if looked else None, kept=kept)
                            rec['tries'].append(dict(verdict=(rec.get('run') or {}).get('verdict'), passed=sorted(end['passed']), failed=end['failed'], kept=sorted(kept)))
                        else:
                            print('  the second try gave no picture: the first one stands (try1-composed.jpg), with what did not pass in it')
                    rec['page'] = dict(gate=gate, **{k: end[k] for k in ('own', 'only', 'hue', 'again')})
                elif got:
                    moved(job['out_dir'], got, base, regions=dry['plan']['regions'], verdict=(rec.get('run') or {}).get('verdict'), own_pixels=())
        except Exception as e:  # nobody saw how it ended: it stays at its worst
            L.event(f'{name}: no end was seen ({PL.hide(str(e))}); it stays at its worst (pilot.py settle)')
            raise SystemExit(f'{name}: the run died; the ledger keeps it at its worst')
        show(rec)
        PL.save(os.path.join(job['out_dir'], 'plan.json'), dry['plan'])  # the plan the page worked by (--page-again reads it)
        # every call of the run, with why a failed one failed: to read afterwards (k9's refusal left nothing behind)
        PL.save(os.path.join(job['out_dir'], 'calls.json'), [dict(c, why=PL.hide(c['why'])) if c.get('why') else c for c in rec.get('calls') or []])
        paid = {p: 0.0 for p in worst}
        for c in rec.get('calls') or []:
            paid[ACCOUNT.get(c['provider'], 'google')] = paid.get(ACCOUNT.get(c['provider'], 'google'), 0.0) + c['cost_micros'] / 1e6
        ok = bool((rec.get('run') or {}).get('cleaned' if a.only_clean else 'picture'))
        for p in worst:
            calls = [dict(role=c['role'], model=c['model'], usd=round(c['cost_micros'] / 1e6, 5), s=round(c['ms'] / 1000, 1), http=c['http'], fault=c['fault'],
                          **({'why': PL.hide(c['why'])} if c.get('why') else {})) for c in rec.get('calls') or [] if ACCOUNT.get(c['provider'], 'google') == p]
            L.set(f'{name}-{p}', state='generated' if ok else 'failed-billed', cost_usd=round(paid.get(p, 0.0), 5), calls=calls,
                  result=dict(picture=ok, verdict=(rec.get('run') or {}).get('verdict'), look=rec.get('look'), page=rec.get('page'), tries=rec.get('tries'), run=(rec.get('run') or {}).get('job') or ((rec.get('run') or {}).get('failed') or {}).get('error'), stopped=PL.hide(rec['error']) if rec.get('error') else None))
            if any(c['fault'] == 'money' for c in calls):
                L.d['stopped'][p] = f'{name}: the provider says it has no credit or quota left'
                L.write()
        L.event(f"{name}: {'a picture' if ok else 'no picture'}, ${sum(paid.values()):.4f}")
        print(f"spent ${L.spent():.3f} of ${PL.STOP:.2f}: {L.d['by_provider']}")


if __name__ == '__main__':
    main()
