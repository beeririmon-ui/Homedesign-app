"""seedance_run.py: the Seedance pilot (FB-R1 (4), FB132): one room transition, first + last frame image-to-video, against
BytePlus ModelArk directly (not var2), compared side by side with kling-3-omni on var2. Prepared 2026-12-23, NOT run.

usage:
  python3 scripts/render/seedance_run.py frames  [--pilot <json>]          compose the first frame in code ($0, no network)
  python3 scripts/render/seedance_run.py dry-run [--pilot <json>]          resolve and check every input, build the request,
                                                                           price it; no network call, nothing is sent
  python3 scripts/render/seedance_run.py kling   [--pilot <json>]          print the matching var2 kling request (no call)
  python3 scripts/render/seedance_run.py models                            GET /models (free, lists Seedance ids and status)
  python3 scripts/render/seedance_run.py run --approve <owner-approval-id> --cap-usd <usd> [--pilot <json>] [--model <id>]
        the paid call: refused without --approve (the owner's approval id, e.g. the studio-rules FB number that approves
        the pilot), refused when spent + this call > --cap-usd, refused when the pilot's inputs changed since the dry run

The key comes from the environment variable Seedream_api_key (or ARK_API_KEY): the same ModelArk key as Seedream. It is
never printed or written. Every call is logged in status/seedance-ledger.json: 'sending' is written before the call and
counted in the spend, so a crash never re-sends a call that may have been billed.

API (docs.byteplus.com/docs/en/modelark/seedance-2-6.md, read 2026-12-23): POST {base}/contents/generations/tasks with
model, content [{type: text}, {type: image_url, role: first_frame}, {type: image_url, role: last_frame}], ratio
'adaptive' (required for first/last frame), duration (4-30 s on 2.5/2.6), resolution, watermark, generate_audio; 24 fps
fixed. Poll GET {base}/contents/generations/tasks/{id} until status succeeded|failed; the clip is content.video_url.
Price (docs.byteplus.com/docs/en/modelark/model-pricing.md, read 2026-12-23): USD per million tokens, tokens =
(input video s + output s) * w * h * fps / 1024; the billed figure is usage.completion_tokens.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
BASE = 'https://ark.ap-southeast.bytepluses.com/api/v3'
LEDGER = os.path.join(ROOT, 'status', 'seedance-ledger.json')
PILOT = os.path.join(ROOT, 'status', 'seedance-pilot-2026-12-23.json')
# USD per million output tokens, no video input (model-pricing page, read 2026-12-23)
PRICES = {
    'dreamina-seedance-2-6-261215': {'720p': 11.70, '1080p': 12.80},
    'dreamina-seedance-2-6-flash-261215': {'480p': 5.20, '720p': 4.70, '1080p': 4.20},
    'dreamina-seedance-2-5-260628': {'480p': 10.70, '720p': 10.70, '1080p': 11.70},
    'dreamina-seedance-2-0-260128': {'480p': 7.00, '720p': 7.00, '1080p': 7.70},
}
RES = {'480p': (854, 480), '720p': (1280, 720), '1080p': (1920, 1080)}
APPROVAL_RE = re.compile(r'^[A-Za-z][A-Za-z0-9._-]{2,40}$')


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')


def P(rel):
    return os.path.join(ROOT, rel)


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def load_pilot(path):
    return json.load(open(path))


def tokens(res, seconds, fps=24):
    w, h = RES[res]
    return int(seconds * w * h * fps / 1024)


def price(model, res, seconds):
    return round(PRICES[model][res] * tokens(res, seconds) / 1e6, 4)


# ---------- the first frame, composed in code ($0) ----------
def cmd_frames(a):
    """H0 default composition: the approved plate at the canvas size (sharp lanczos3, as site/tools/make-tour-room.ts
    reads a plate_upscale plate), then per manifest row shadow multiply + straight-alpha layer in z order
    (site/tools/tour/compose_stack.py compose, float32, one rounding), then the 1920 copy (sharp lanczos3). Read only on
    site/; writes only the pilot's stills."""
    import numpy as np
    from PIL import Image
    pl = load_pilot(a.pilot)
    ff = pl['frames']['first']
    folder = P(ff['layers_folder'])
    man = json.load(open(os.path.join(folder, ff['manifest'])))
    W, H = man['canvas']
    out_1920 = P(ff['path'])
    import tempfile
    out_canvas = a.canvas_out or os.path.join(tempfile.mkdtemp(prefix='seedance-h0-'), 'h0-default-canvas.png')  # not committed
    os.makedirs(os.path.dirname(out_1920), exist_ok=True)
    tmp = out_1920 + '.plate.tmp.png'
    sharp = P('site/node_modules/sharp')
    js = ("const s=require(process.argv[1]);s(process.argv[2]).removeAlpha().resize(+process.argv[4],+process.argv[5],"
          "{kernel:'lanczos3'}).toColourspace('srgb').png().toFile(process.argv[3]).then(()=>0,e=>{console.error(e);process.exit(1)})")
    subprocess.run(['node', '-e', js, sharp, P(man['plate']), tmp, str(W), str(H)], check=True)
    plate = np.array(Image.open(tmp).convert('RGB'))
    os.remove(tmp)
    sys.path.insert(0, P('site/tools/tour'))
    from compose_stack import compose  # read only
    rows = []
    for L in sorted(man['layers'], key=lambda r: r['z']):
        lay = np.array(Image.open(os.path.join(folder, L['layer'])).convert('RGBA'))
        sh = np.array(Image.open(os.path.join(folder, L['shadow'])).convert('RGB'))
        rows.append((L['slot'], lay, sh))
    frame = compose(plate, rows, [])
    Image.fromarray(frame).save(out_canvas, optimize=True)
    js2 = ("const s=require(process.argv[1]);s(process.argv[2]).resize(1920,1080,{kernel:'lanczos3'}).png()"
           ".toFile(process.argv[3]).then(()=>0,e=>{console.error(e);process.exit(1)})")
    subprocess.run(['node', '-e', js2, sharp, out_canvas, out_1920], check=True)
    print('ok', out_canvas, f'{W}x{H}', sha(out_canvas)[:16])
    print('ok', os.path.relpath(out_1920, ROOT), '1920x1080', sha(out_1920))
    return 0


# ---------- checks shared by dry-run and run ----------
def check_inputs(pl):
    from PIL import Image
    errs, info = [], {}
    for end in ('first', 'last'):
        f = pl['frames'][end]
        p = P(f['path'])
        if not os.path.exists(p):
            errs.append(f'{end}: missing {f["path"]} (run: seedance_run.py frames)')
            continue
        im = Image.open(p)
        h = sha(p)
        info[end] = dict(path=f['path'], size=list(im.size), mode=im.mode, sha256=h, bytes=os.path.getsize(p))
        if list(im.size) != [1920, 1080]:
            errs.append(f'{end}: {im.size} is not 1920x1080')
        if f.get('sha256') and f['sha256'] != h:
            errs.append(f'{end}: sha256 changed since the pilot file was written ({h[:12]} != {f["sha256"][:12]})')
        for src in f.get('sources', []):
            if not os.path.exists(P(src['path'])):
                errs.append(f'{end}: source missing {src["path"]}')
            elif src.get('sha256') and sha(P(src['path'])) != src['sha256']:
                errs.append(f'{end}: source changed {src["path"]}')
        for q in f.get('qa_files', []):
            if not os.path.exists(P(q)):
                errs.append(f'{end}: QA file missing {q}')
    pr = P(pl['prompt']['file'])
    if not os.path.exists(pr):
        errs.append('prompt file missing')
    else:
        txt = open(pr).read().strip()
        info['prompt'] = dict(file=pl['prompt']['file'], chars=len(txt), sha256=hashlib.sha256(txt.encode()).hexdigest()[:16])
        if pl['prompt'].get('sha256_16') and pl['prompt']['sha256_16'] != info['prompt']['sha256']:
            errs.append('prompt changed since the pilot file was written')
    return errs, info


def body(pl, model, inline=True):
    s = pl['seedance']
    txt = open(P(pl['prompt']['file'])).read().strip()

    def img(end):
        p = P(pl['frames'][end]['path'])
        url = ('data:image/png;base64,' + base64.b64encode(open(p, 'rb').read()).decode()) if inline else f'<data:image/png;base64 of {pl["frames"][end]["path"]}>'
        return {'type': 'image_url', 'role': f'{end}_frame', 'image_url': {'url': url}}
    return {'model': model, 'content': [{'type': 'text', 'text': txt}, img('first'), img('last')],
            'ratio': 'adaptive', 'resolution': s['resolution'], 'duration': s['duration_s'],
            'watermark': False, 'generate_audio': False, 'seed': s.get('seed', 20261223)}


def cmd_dry(a):
    pl = load_pilot(a.pilot)
    model = a.model or pl['seedance']['model']
    errs, info = check_inputs(pl)
    s = pl['seedance']
    k = pl['kling']
    out = dict(dry_run=True, network_calls=0, at=now(), inputs=info,
               seedance=dict(endpoint=BASE + '/contents/generations/tasks', request=body(pl, model, inline=False) if not errs else None,
                             tokens=tokens(s['resolution'], s['duration_s']), price_usd=price(model, s['resolution'], s['duration_s']) if model in PRICES else 'unknown model: price to be confirmed',
                             key_in_env=bool(os.environ.get('Seedream_api_key') or os.environ.get('ARK_API_KEY'))),
               kling=dict(tool='var2_create_video', model=k['model'], duration_s=k['duration_s'], credits=k['credits_per_s'] * k['duration_s']),
               errors=errs)
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 1 if errs else 0


def cmd_kling(a):
    pl = load_pilot(a.pilot)
    errs, _ = check_inputs(pl)
    k = pl['kling']
    print(json.dumps(dict(note='var2 MCP call, made by the coordinator only after the owner approves; upload both frames '
                               'with var2_request_upload + PUT first and pass the returned public_url values',
                          tool='var2_create_video', args=dict(model=k['model'], mode='image-to-video',
                          first_frame_url='<public_url of ' + pl['frames']['first']['path'] + '>',
                          last_frame_url='<public_url of ' + pl['frames']['last']['path'] + '>',
                          prompt=open(P(pl['prompt']['file'])).read().strip(), duration=k['duration_s'],
                          resolution='1080p', aspect_ratio='16:9', sound=False, idempotency_key=k['idempotency_key']),
                          price_check='var2_estimate_cost first', errors=errs), indent=1, ensure_ascii=False))
    return 1 if errs else 0


# ---------- network ----------
def key():
    k = os.environ.get('Seedream_api_key') or os.environ.get('ARK_API_KEY')
    if not k:
        sys.exit('no key: set Seedream_api_key in the environment')
    return k.strip()


def call(method, path, b=None, timeout=300):
    req = urllib.request.Request(BASE + path, method=method, data=json.dumps(b).encode() if b is not None else None,
                                 headers={'Authorization': 'Bearer ' + key(), 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except Exception:
            return e.code, {'error': {'message': str(e)}}


def cmd_models(_):
    st, d = call('GET', '/models')
    print('http', st)
    if st != 200:
        print(d.get('error', d))
        return 1
    for m in d.get('data', []):
        if 'seedance' in m.get('id', ''):
            print(m['id'], m.get('status'), ','.join(m.get('task_type') or []))
    return 0


def ledger():
    if os.path.exists(LEDGER):
        return json.load(open(LEDGER))
    return dict(id='seedance-ledger', created=now(), note='direct BytePlus ModelArk Seedance calls; seedream-ledger.json is separate',
                spent_usd=0.0, calls=[])


def save(d):
    d['spent_usd'] = round(sum(c.get('cost_usd', 0) for c in d['calls']), 4)
    with open(LEDGER, 'w') as f:
        json.dump(d, f, indent=1, ensure_ascii=False)
        f.write('\n')


def cmd_run(a):
    if not a.approve or not APPROVAL_RE.match(a.approve) or a.approve.lower() in ('dry', 'test', 'none', 'approve', 'yes'):
        sys.exit('refused: the paid call needs --approve <owner-approval-id> (the studio-rules entry where the owner approved the pilot)')
    pl = load_pilot(a.pilot)
    errs, info = check_inputs(pl)
    if errs:
        sys.exit('refused: inputs do not resolve: ' + '; '.join(errs))
    model = a.model or pl['seedance']['model']
    s = pl['seedance']
    cost = price(model, s['resolution'], s['duration_s']) if model in PRICES else None
    if cost is None:
        sys.exit(f'refused: no price for {model}; add it to PRICES from the ModelArk pricing page first')
    L = ledger()
    spent = sum(c.get('cost_usd', 0) for c in L['calls'])
    if spent + cost > a.cap_usd + 1e-9:
        sys.exit(f'cap: spent {spent:.3f} + {cost:.3f} > cap {a.cap_usd}')
    entry = dict(job=pl['id'], approval=a.approve, model=model, resolution=s['resolution'], duration_s=s['duration_s'],
                 inputs={k: v['sha256'] for k, v in info.items() if 'sha256' in v and k != 'prompt'},
                 prompt_sha=info['prompt']['sha256'], state='sending', cost_usd=cost, started=now())
    L['calls'].append(entry)
    save(L)
    st, d = call('POST', '/contents/generations/tasks', body(pl, model))
    entry['http'] = st
    if st != 200 or not d.get('id'):
        entry['state'] = 'failed'
        entry['error'] = re.sub(r'account \d+', 'account <id>', (d.get('error') or {}).get('message', ''))[:300]
        if st in (400, 401, 403, 404):
            entry['cost_usd'] = 0.0
        save(L)
        print('failed', st, entry['error'])
        return 2
    entry['task_id'] = d['id']
    entry['state'] = 'queued'
    save(L)
    t0 = time.time()
    while time.time() - t0 < 1800:
        time.sleep(15)
        st, d = call('GET', '/contents/generations/tasks/' + entry['task_id'])
        status = d.get('status')
        if status in ('succeeded', 'failed', 'cancelled', 'expired'):
            break
    entry['updated'] = now()
    entry['state'] = d.get('status', 'timeout')
    if d.get('usage'):
        entry['usage'] = d['usage']
        ct = d['usage'].get('completion_tokens')
        if ct:
            entry['cost_usd'] = round(PRICES[model][s['resolution']] * ct / 1e6, 4)
    if entry['state'] != 'succeeded':
        entry['error'] = str((d.get('error') or {}).get('message', ''))[:300]
        if entry['state'] == 'failed':
            entry['cost_usd'] = 0.0
        save(L)
        print('not succeeded', entry['state'], entry.get('error'))
        return 3
    url = (d.get('content') or {}).get('video_url')
    out = P(pl['seedance']['take_path'])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    urllib.request.urlretrieve(url, out)
    entry['output'] = os.path.relpath(out, ROOT)
    entry['output_sha256'] = sha(out)
    save(L)
    print('ok', entry['output'], 'cost', entry['cost_usd'], 'spent', L['spent_usd'])
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    for name in ('frames', 'dry-run', 'kling'):
        s = sub.add_parser(name)
        s.add_argument('--pilot', default=PILOT)
        s.add_argument('--model')
        if name == 'frames':
            s.add_argument('--canvas-out', help='where to keep the canvas-size composition (default: a temp dir)')
    sub.add_parser('models')
    r = sub.add_parser('run')
    r.add_argument('--pilot', default=PILOT)
    r.add_argument('--model')
    r.add_argument('--approve', required=True, help="the owner's approval id (e.g. the studio-rules FB entry)")
    r.add_argument('--cap-usd', type=float, required=True)
    a = ap.parse_args()
    return {'frames': cmd_frames, 'dry-run': cmd_dry, 'kling': cmd_kling, 'models': cmd_models, 'run': cmd_run}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
