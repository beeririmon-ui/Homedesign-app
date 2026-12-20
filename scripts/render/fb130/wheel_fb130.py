"""wheel_fb130.py: FB130 default layers and wheel options in the approved empty nordic rooms (bath B2/B1, ...).

The FB128 method (scripts/render/wheel_fb128.py, read-only here) with three FB130 changes:
  - the ledger is re-read from disk immediately before every write (another render agent may write the same file);
  - the hard stop is cfg.cap_usd = 78.50 on render-ledger.json + render-ledger-sweep.json + this call's estimate;
  - the prompt record of each edit is also copied to assets/prompts/fb130-wheels-2026-12-20/<ledger id>.json.
Every other command (cut, recolour, stack, sheet, reg) is wheel_fb128's own, on this cfg.

usage: HD_SCRATCH=... python3 wheel_fb130.py edit|cut|recolour|stack|sheet|reg <cfg.json> [step] [...]
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

g = W.g
PROMPTS = os.path.join(W.REPO, 'assets/prompts/fb130-wheels-2026-12-20')


def lset(lid, **kw):
    L = g.Ledger(W.MAIN)          # a fresh read: only our row changes
    L.set(lid, **kw)
    return L


def edit(c, sid, dry=False):
    st = c['steps'][sid]
    d = W.sdir(c, sid)
    base = W.base_of(c, sid)
    x0, y0, x1, y1 = W.crop_box(c, st)
    crop = base[y0:y1, x0:x1]
    cp = os.path.join(d, 'crop.png')
    W.cv2.imwrite(cp, crop)
    refs = [W.still(r) for r in st.get('refs', [])]
    paths = [cp] + [r['path'] for r in refs]
    model = g.CFG['models']['nano-banana-2']['id']
    pr = g.CFG['prices_usd'][model]
    est = round(pr['out']['2K'] + (1120 * len(paths) + 900) * pr['in_per_mtok'] / 1e6, 4)
    tot = W.ledgers_total()
    print(f'{sid}: crop {x0},{y0},{x1},{y1} ({x1 - x0}x{y1 - y0}), {len(refs)} refs, est ${est}, ledgers ${tot}, after ${round(tot + est, 4)}')
    if dry:
        return
    tot = W.ledgers_total()       # re-read right before the call
    if tot + est > c['cap_usd']:
        print('CAP STOP', tot, '+', est, '>', c['cap_usd'])
        sys.exit(4)
    lid = c['ledger_prefix'] + sid
    if g.Ledger(W.MAIN).get(lid).get('state') in ('sending', 'generated'):
        print('already in the ledger - use a new step id for a retake')
        sys.exit(3)
    imgs = []
    for p in paths:
        ext = os.path.splitext(p)[1].lower()
        mt = {'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'}.get(ext, 'image/png')
        imgs.append(dict(type='image', mime_type=mt, data=g._b64(p)))
    payload = dict(model=model, input=[dict(type='text', text=st['prompt'])] + imgs, response_modalities=['image'],
                   response_format=dict(type='image', aspect_ratio=st.get('aspect', '16:9'), image_size='2K'))
    lset(lid, state='sending', model=model, cost_usd=est, attempts=1, started=g.now(), stage='wheel-fb130',
         note=f"FB130 {c['style']} {c['room']} {c['frame']} {sid} ({st['kind']} {st['slot']} {st.get('product')})")
    rec = dict(id=lid, step=sid, frame=c['frame'], room=c['room'], style=c['style'], kind=st['kind'], slot=st['slot'],
               product=st.get('product'), model=model, image_size='2K', aspect_ratio=st.get('aspect', '16:9'), crop_px=[x0, y0, x1, y1],
               image1=cp.replace(W.SCR, '$HD_SCRATCH'), image1_sha256=hashlib.sha256(open(cp, 'rb').read()).hexdigest(),
               refs=[dict(r, path=r['path'].replace(W.REPO + '/', ''), sha256=hashlib.sha256(open(r['path'], 'rb').read()).hexdigest()) for r in refs],
               prompt=st['prompt'], usd=est, ledger='status/render-ledger.json', seed=None,
               note='refs are our QA-passed studio stills only (no SKU photo)')
    try:
        img, _ = g.call(model, payload)
    except Exception as e:  # noqa: BLE001
        msg = g._redact(str(e))[:300]
        body = ''
        if hasattr(e, 'read'):
            try:
                body = g._redact(e.read().decode()[:300])
            except Exception:  # noqa: BLE001
                pass
        lset(lid, state='failed', note=msg + ' ' + body, cost_usd=0)
        print('ERR', msg, body)
        sys.exit(5)
    if not img:
        lset(lid, state='failed-billed', note='no image')
        print('no image')
        sys.exit(6)
    raw = os.path.join(d, 'raw.png')
    open(raw, 'wb').write(img)
    reg = W.register(c, sid)
    rec['register'] = reg
    rec['output'] = raw.replace(W.SCR, '$HD_SCRATCH')
    json.dump(rec, open(os.path.join(d, 'rec.json'), 'w'), indent=1, ensure_ascii=False)
    os.makedirs(PROMPTS, exist_ok=True)
    json.dump(rec, open(os.path.join(PROMPTS, lid + '.json'), 'w'), indent=1, ensure_ascii=False)
    lset(lid, state='generated', output=rec['output'], finished=g.now(), gates=dict(register=reg))
    print(sid, 'ok; register', reg.get('method'), reg.get('inliers'), reg.get('median_residual_px'), 'unchanged', reg.get('unchanged_share'))


def main():
    cmd, cfgp = sys.argv[1], sys.argv[2]
    c = W.load_cfg(cfgp)
    if cmd == 'edit':
        edit(c, sys.argv[3], dry='--dry' in sys.argv)
    else:
        W.main()


if __name__ == '__main__':
    main()
