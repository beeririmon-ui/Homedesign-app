"""fb158_edit.py: one paid nano-banana-2 2K edit over a contact sheet of up to four crops of our own pictures (FB158). No supplier photo is ever sent.
sheet(job, tiles, live): tiles = [dict(id, img (float BGR of the crop, native px), box [x0, y0, x1, y1] on the canvas, text, keep (mask of what may change, optional))]
-> $W158/edit/<job>/sheet.png, raw.png, and per tile <id>.png: the return registered to the crop, tone set on what did not change, at native size.
The ledger is read again right before every write. A 402 (or 401/403/429 that stays) stops the round: exit 5, no retry."""
import hashlib
import json
import os
import sys

import cv2
import numpy as np

from fb158_lib import REPO, SC
import gemini_run as g
import masks

MAIN = os.path.join(REPO, 'status/render-ledger.json')
PROMPTS = os.path.join(REPO, 'assets/prompts/fb158-wheels-2026-12-30')
RAW = os.path.join(REPO, 'assets/renders/fb158-2026-12-30/raw')
TW, TH, GAP = 1368, 760, 16
HEAD = ('This image is a contact sheet of {n} separate photographs of finished rooms, divided by plain grey lines. Keep the sheet exactly: the same grid, the same grey lines, every photograph in its own cell with the same framing, camera, perspective, light and colours. '
        'Do not move, zoom, crop, mix or re-frame anything. In each photograph change ONLY what is written for it; every other thing stays exactly the same, pixel for pixel.\n')
HEAD1 = 'This is one finished photograph of a room. Keep its framing, camera, perspective, light and colours exactly: do not move, zoom, crop or re-frame. Change ONLY what is written here; every other thing stays exactly the same, pixel for pixel.\n'
TAIL = ('\nReal photograph quality: true material, fine natural texture, the light and the shadows of that room. No lettering, logo, label or number anywhere. No glow, halo or pale outline around an object. Add nothing else.')
POS = {1: ['the photograph'], 2: ['LEFT', 'RIGHT'], 4: ['TOP LEFT', 'TOP RIGHT', 'BOTTOM LEFT', 'BOTTOM RIGHT']}


def layout(n):
    return [(0, 0)] if n == 1 else [((i % 2) * (TW + GAP), (i // 2) * (TH + GAP)) for i in range(n)]


def sheet(job, tiles, live=False):
    d = f'{SC}/edit/{job}'
    os.makedirs(d, exist_ok=True)
    n = len(tiles)
    big = n == 1
    W, H = (2752, 1536) if big else (2 * TW + GAP, 2 * TH + GAP)
    S = np.full((H, W, 3), 128, np.uint8)
    for t, (x, y) in zip(tiles, layout(4 if not big else 1)):
        im = np.clip(t['img'], 0, 255).astype(np.uint8)
        S[y:y + (H if big else TH), x:x + (W if big else TW)] = cv2.resize(im, (W, H) if big else (TW, TH), interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(d + '/sheet.png', S)
    names = POS[4] if not big else POS[1]
    prompt = (HEAD1 + tiles[0]['text'] if big else HEAD.format(n=n)) + ('' if big else '\n').join([] if big else [f'{names[i]}: {t["text"]}' for i, t in enumerate(tiles)]) + TAIL
    if n == 3:
        prompt += ' The BOTTOM RIGHT cell is empty plain grey and stays so.'
    assert all(ord(c) < 128 for c in prompt), 'ascii'
    open(d + '/prompt.txt', 'w').write(prompt)
    model = g.CFG['models']['nano-banana-2']['id']
    pr = g.CFG['prices_usd'][model]
    est = round(pr['out']['2K'] + (1120 + 900) * pr['in_per_mtok'] / 1e6, 4)
    json.dump([dict(id=t['id'], box=[int(v) for v in t['box']], text=t['text']) for t in tiles], open(d + '/tiles.json', 'w'))
    if not live:
        print(job, 'dry', n, 'tiles, est', est)
        return None
    lid = 'FB158-' + job
    e = g.Ledger(MAIN).get(lid)
    if e.get('state') in ('sending', 'generated'):
        raise SystemExit(f'{lid} is already {e["state"]} in the ledger: a retake needs its own job name')
    payload = dict(model=model, input=[dict(type='text', text=prompt), dict(type='image', mime_type='image/png', data=g._b64(d + '/sheet.png'))], response_modalities=['image'], response_format=dict(type='image', aspect_ratio='16:9', image_size='2K'))
    g.Ledger(MAIN).set(lid, state='sending', model=model, cost_usd=est, attempts=1, started=g.now(), stage='wheel-fb158', note='FB158 thin wheels: ' + ', '.join(t['id'] for t in tiles))
    try:
        img, _ = g.call(model, payload)
    except Exception as x:  # noqa: BLE001
        body = g._redact(x.read().decode(errors='replace')[:300]) if hasattr(x, 'read') else ''
        code = getattr(x, 'code', None)
        g.Ledger(MAIN).set(lid, state='failed' if code else 'sending', http=code, note=(g._redact(str(x)) + ' ' + body)[:400], cost_usd=0 if code else est)
        print('STOP', lid, code, g._redact(str(x))[:200], body[:200])
        sys.exit(5)
    if not img:
        g.Ledger(MAIN).set(lid, state='failed-billed', note='no image in the response')
        print(lid, 'no image')
        return None
    open(d + '/raw.png', 'wb').write(img)
    R = cv2.imread(d + '/raw.png')
    os.makedirs(RAW, exist_ok=True)
    os.makedirs(PROMPTS, exist_ok=True)
    cv2.imwrite(f'{RAW}/{job}.webp', R, [cv2.IMWRITE_WEBP_QUALITY, 92])
    st = cutup(job, tiles)
    json.dump(dict(id=lid, model=model, image_size='2K', prompt=prompt, inputs='one contact sheet of our own room pictures (no supplier image)', sheet_sha256=hashlib.sha256(open(d + '/sheet.png', 'rb').read()).hexdigest(),
                   raw=f'assets/renders/fb158-2026-12-30/raw/{job}.webp', tiles=[dict(id=t['id'], box_px=[int(v) for v in t['box']], register=st[t['id']]) for t in tiles], usd=est, ledger='status/render-ledger.json'), open(f'{PROMPTS}/{lid}.json', 'w'), indent=1, ensure_ascii=False)
    g.Ledger(MAIN).set(lid, state='generated', output=f'assets/renders/fb158-2026-12-30/raw/{job}.webp', finished=g.now(), gates=st)
    return st


def cutup(job, tiles):
    d = f'{SC}/edit/{job}'
    big = len(tiles) == 1
    S = cv2.imread(d + '/sheet.png')
    R = cv2.resize(cv2.imread(d + '/raw.png'), (S.shape[1], S.shape[0]), interpolation=cv2.INTER_AREA)
    st = {}
    for t, (x, y) in zip(tiles, layout(4 if not big else 1)):
        h, w = S.shape[:2] if big else (TH, TW)
        a, b = S[y:y + h, x:x + w], R[y:y + h, x:x + w]
        fp = None
        if t.get('keep') is not None:
            fp = cv2.resize(t['keep'].astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST) > 0
        o, s = masks.register(a, b, fp=fp)
        if s['method'] != 'sift-affine':        # too few points: the cell itself is the registration (the grid comes back in place)
            o, s = b, dict(s, method='grid', affine=[[1, 0, 0], [0, 1, 0]])
        A = np.float32(s['affine'])
        o = cv2.warpAffine(b, A, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)        # geometry only: the tone is set where the px are used
        if abs(A[0, 0] - 1) > .03 or abs(A[1, 1] - 1) > .03 or abs(A[0, 2]) > 40 or abs(A[1, 2]) > 40:
            s['warn'] = 'large move'
        x0, y0, x1, y1 = [int(v) for v in t['box']]
        cv2.imwrite(f'{d}/{t["id"]}.png', cv2.resize(o, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA))
        cv2.imwrite(f'{d}/{t["id"]}-big.png', o)
        st[t['id']] = {k: v for k, v in s.items() if k != 'affine'} | dict(affine=[[round(v, 4) for v in r] for r in s['affine']])
        print(job, t['id'], {k: v for k, v in s.items()})
    return st
