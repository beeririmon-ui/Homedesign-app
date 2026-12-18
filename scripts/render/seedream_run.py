"""seedream_run.py: one image job against BytePlus ModelArk Seedream (direct API, not var2).

usage:
  python3 scripts/render/seedream_run.py models                      check the key (lists Seedream models, no spend)
  python3 scripts/render/seedream_run.py run --id <job id> --prompt-file <txt> --image <png> [--image <png> ...]
        --out <png> [--model dola-seedream-5-0-pro-260628] [--size 2816x1584] [--seed N] --cap-usd 1.0

The key comes from the environment variable Seedream_api_key (or ARK_API_KEY). It is never printed or written.
Every call is logged in status/seedream-ledger.json: 'sending' is written before the call and counted in the spend,
so a crash never re-sends a call that may have been billed. The run refuses when spent + this call > --cap-usd.

Price (BytePlus ModelArk pricing page, read 2026-12-17), dola-seedream-5-0-pro-260628, single-image generation:
output > 2.61 MP (above 1.5K): $0.09; <= 2.61 MP: $0.045; input images: first free, each further $0.003.
Request shape (docs.byteplus.com/en/docs/modelark/image-generation-api): POST {base}/images/generations with
model, prompt, image (string or list, URL or data:image/<fmt>;base64,...), size ('2K' or 'WxH', pro <= 4,624,220 px),
output_format png|jpeg, response_format url|b64_json, watermark (default true). Reply: data[].b64_json|url, usage.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
BASE = 'https://ark.ap-southeast.bytepluses.com/api/v3'
LEDGER = os.path.join(ROOT, 'status', 'seedream-ledger.json')
DEFAULT_MODEL = 'dola-seedream-5-0-pro-260628'
PRICES = {  # model -> (output usd above 2.61 MP, output usd at or below, input usd from the 2nd image)
    'dola-seedream-5-0-pro-260628': (0.09, 0.045, 0.003),
    'dola-seedream-5-0-flash-260915': (0.018, 0.018, 0.0),
}


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')


def key():
    k = os.environ.get('Seedream_api_key') or os.environ.get('ARK_API_KEY')
    if not k:
        sys.exit('no key: set Seedream_api_key in the environment')
    return k.strip()


def call(method, path, body=None, timeout=300):
    req = urllib.request.Request(BASE + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Authorization': 'Bearer ' + key(), 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except Exception:
            return e.code, {'error': {'message': str(e)}}


def price(model, size, n_inputs):
    hi, lo, extra = PRICES.get(model, PRICES[DEFAULT_MODEL])
    w, h = (int(v) for v in size.lower().split('x')) if 'x' in size.lower() else (2816, 1584)
    return round((hi if w * h > 2_610_000 else lo) + extra * max(0, n_inputs - 1), 4)


def ledger():
    if os.path.exists(LEDGER):
        return json.load(open(LEDGER))
    return dict(id='seedream-ledger', created=now(), note='direct BytePlus ModelArk calls; status/render-ledger.json is separate',
                spent_usd=0.0, calls=[])


def save(d):
    d['spent_usd'] = round(sum(c.get('cost_usd', 0) for c in d['calls']), 4)
    with open(LEDGER, 'w') as f:
        json.dump(d, f, indent=1, ensure_ascii=False)
        f.write('\n')


def data_uri(p):
    ext = os.path.splitext(p)[1].lower().lstrip('.').replace('jpg', 'jpeg')
    return f'data:image/{ext};base64,' + base64.b64encode(open(p, 'rb').read()).decode()


def rel(p):
    p = os.path.abspath(p)
    return os.path.relpath(p, ROOT) if p.startswith(ROOT) else p


def cmd_models(_):
    st, d = call('GET', '/models')
    print('http', st)
    if st != 200:
        print(d.get('error', d))
        return 1
    for m in d.get('data', []):
        if 'seedream' in m.get('id', ''):
            print(m['id'], m.get('status'), ','.join(m.get('task_type') or []))
    return 0


def cmd_run(a):
    prompt = open(a.prompt_file).read().strip()
    cost = price(a.model, a.size, len(a.image))
    L = ledger()
    spent = sum(c.get('cost_usd', 0) for c in L['calls'])
    if spent + cost > a.cap_usd + 1e-9:
        sys.exit(f'cap: spent {spent:.3f} + {cost:.3f} > cap {a.cap_usd}')
    body = dict(model=a.model, prompt=prompt, image=[data_uri(p) for p in a.image], size=a.size,
                output_format='png', response_format='b64_json', watermark=False)
    if a.seed is not None:
        body['seed'] = a.seed
    entry = dict(job=a.id, model=a.model, size=a.size, inputs=[rel(p) for p in a.image],
                 prompt_file=rel(a.prompt_file), prompt_sha=hashlib.sha256(prompt.encode()).hexdigest()[:16],
                 state='sending', cost_usd=cost, started=now())
    L['calls'].append(entry)
    save(L)
    st, d = call('POST', '/images/generations', body)
    entry['http'] = st
    entry['updated'] = now()
    if st != 200 or not d.get('data'):
        entry['state'] = 'failed'
        entry['error'] = re.sub(r'account \d+', 'account <id>', (d.get('error') or {}).get('message', ''))[:300]
        if 'not billed' in entry['error'].lower() or st in (400, 401, 403, 404):
            entry['cost_usd'] = 0.0
        save(L)
        print('failed', st, entry['error'])
        return 2
    item = d['data'][0]
    entry['request_id'] = d.get('id') or d.get('request_id') or ''
    entry['usage'] = d.get('usage')
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    if item.get('b64_json'):
        open(a.out, 'wb').write(base64.b64decode(item['b64_json']))
    else:
        urllib.request.urlretrieve(item['url'], a.out)
    entry['state'] = 'generated'
    entry['output'] = rel(a.out)
    entry['out_size'] = item.get('size')
    save(L)
    print('ok', a.out, item.get('size'), 'cost', cost, 'spent', L['spent_usd'])
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('models')
    r = sub.add_parser('run')
    r.add_argument('--id', required=True)
    r.add_argument('--prompt-file', required=True)
    r.add_argument('--image', action='append', default=[])
    r.add_argument('--out', required=True)
    r.add_argument('--model', default=DEFAULT_MODEL)
    r.add_argument('--size', default='2816x1584')
    r.add_argument('--seed', type=int)
    r.add_argument('--cap-usd', type=float, required=True)
    a = ap.parse_args()
    return cmd_models(a) if a.cmd == 'models' else cmd_run(a)


def gate(entry_job, edgefit):
    """record a gate result on the latest call of a job."""
    L = ledger()
    for c in reversed(L['calls']):
        if c['job'] == entry_job:
            c['gate'] = edgefit
            break
    save(L)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'gate':  # gate <job> '<json>'
        gate(sys.argv[2], json.loads(sys.argv[3]))
    else:
        sys.exit(main())
