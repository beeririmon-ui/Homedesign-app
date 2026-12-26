"""gemini_run.py: runs the FB101 image jobs of status/render-jobs.json against Google Gemini (Nano Banana 2).

usage:
  python3 scripts/render/gemini_run.py [run] [filters] [--dry-run | --live --cap-usd N]
  python3 scripts/render/gemini_run.py status            the ledger and the next runnable jobs
  python3 scripts/render/gemini_run.py mark <id> done --output <path> [--note ..]   a code job (clay, split, print) or a var2 row is done
  python3 scripts/render/gemini_run.py need <id>         run a conditional group edit (the hero gate failed for its group)
  python3 scripts/render/gemini_run.py preview <id>      the request body of one job, images replaced by their paths (no network)
  python3 scripts/render/gemini_run.py runlist [--file status/run-list-2026-12-23.json] [--package 25] [--provider gemini] [--order room-first|tiers]
        FB132 dry run of the run list: no network, no key, nothing written. For every job of the packages up to --package:
        each input file exists (or is made by an earlier job inside the same packages), the prompt is filled (no {placeholder},
        no non-English text, no 'None'), and the request body builds for the config model and size. Exit 1 if any job fails.

smoke test: --smoke --live --ids <a still id>   one t2i still (~$0.07) to check the key, endpoint and parsing; scratch only.
filters: --batch AP2|AP3  --stage plate,hero,...  --style S  --room R  --ids id1,id2  --max-jobs N  --include-q
dry run (the default): no network, nothing written; it lists what would run now and why the rest waits.
  --simulate-all   assume every approval, code job and var2-queue row is done, and print the whole order and spend.
live: --live needs --cap-usd > 0, GEMINI_API_KEY in the environment (or config google.auth = 'proxy'), and the
  approval batch granted in status/render-approvals.json. The key is never printed or written anywhere.

Ledger (resume-safe, status/render-ledger.json): 'sending' is written before each call and counted in the spend;
a 'sending' entry with no output after a crash is NOT re-sent automatically (it may have been billed): check it,
then `mark <id> failed` or re-run it with --retry-sending.
Stop points: the run stops when the jobs of the granted batch are exhausted and the next batch waits on the owner
(exit code 3), at the cap (exit code 4), or on repeated HTTP errors (exit code 5).
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

CFG = C.config()
DONE = ('done', 'generated', 'skipped')
BATCH_ALIAS = {'AP2': 'AP2-BATCH', 'AP3': 'AP3-BATCH'}
GATE_DEFS = {}  # gates.<stage> -> the list, from the jobs file


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')


def expand(p: str | None) -> str | None:
    if not p:
        return p
    p = p.replace('$HD_SCRATCH', C.scratch_root())
    return p if os.path.isabs(p) else C.rp(p)


BILLED_STATES = ('sending', 'done', 'generated', 'gate-fail', 'failed-billed')


def spent(jobs):
    """the billed total: a job's cost_usd while its state is a billed one, else the cost of its earlier billed attempts
    (billed_prior_usd). FB122 fix: a job set to 'retake' (or 'input-error') no longer drops its earlier takes from the
    spend, so the cap check before the retake call counts them."""
    return round(sum(x.get('cost_usd', 0) if x.get('state') in BILLED_STATES else x.get('billed_prior_usd', 0) or 0
                     for x in jobs.values()), 4)


class Ledger:
    def __init__(self, path):
        self.path = path
        self.d = C.load(path) if os.path.exists(path) else dict(id='render-ledger-fb101', created=now(), spent_usd=0.0, jobs={}, events=[])

    def get(self, jid):
        return self.d['jobs'].get(jid, {})

    def set(self, jid, **kw):
        e = self.d['jobs'].setdefault(jid, {})
        e.update(kw)
        e['updated'] = now()
        self.d['spent_usd'] = spent(self.d['jobs'])
        C.save_json(self.path, self.d)

    def event(self, msg):
        self.d['events'].append(dict(t=now(), msg=msg))
        C.save_json(self.path, self.d)


def approvals(path):
    if not os.path.exists(path):
        return {}
    out = {}
    for k, v in C.load(path).get('batches', {}).items():
        out[k] = bool(v.get('granted'))
        for st in v.get('granted_stages') or []:  # a partial grant: only these stages of the batch
            out[f'{k}:{st}'] = True
    return out


# ---------------------------------------------------------------- dependency state
class State:
    def __init__(self, jobs, ledger, appr, sim=False, include_q=False):
        self.J = {j['id']: j for j in jobs}
        self.L, self.appr, self.sim, self.include_q = ledger, appr, sim, include_q
        self.virtual = {}  # dry-run: jobs assumed done in this pass
        self.smoke = False

    def output(self, jid):
        j, e = self.J.get(jid), self.L.get(jid)
        if e.get('output'):
            return e['output']
        if j and j.get('prior_output'):
            return C.rp(j['prior_output'])
        if jid in self.virtual:
            return '(dry-run output of ' + jid + ')'
        return None

    def done(self, jid):
        j = self.J.get(jid)
        if j is None:
            return False
        if jid in self.virtual or self.L.get(jid).get('state') in DONE or j.get('status') == 'done-prior':
            return True
        if self.sim and (j['executor'] != 'gemini' or str(j.get('status')).startswith('queued-var2')):
            return True
        if j.get('conditional') and not self.L.get(jid).get('need'):
            return all(self.done(d) for d in j['depends_on'] if d != jid)  # not needed: satisfied once its parent is done
        return False

    def why_not(self, j):
        """None if runnable now, else the reason."""
        st = str(j.get('status'))
        if st.startswith('placeholder'):  # FB43 rug: drawn in the hero from text, or a partner slot
            return st
        if j['executor'] != 'gemini' and not (self.include_q and j['executor'] == 'var2-queue'):
            return 'code job (mark it done when the code has run)' if j['executor'] == 'code' else 'var2-queue row (--include-q to run it here)'
        if st.startswith('blocked'):
            return st + ' (' + ', '.join(f'{k} {v}' for k, v in (j.get('blocked') or {}).items() if k in ('slot', 'option')) + ')'
        if st == 'done-prior' or self.done(j['id']) and not j.get('conditional'):
            return 'done'
        if st.startswith('queued-var2') and not self.include_q:
            return 'on the var2 queue as ' + str(j.get('q_id'))
        if st.startswith(('proposed', 'duplicate', 'pinned')) or st == 'merged':  # FB122 stills-jobmap records
            return st
        e = self.L.get(j['id'])
        if e.get('state') == 'sending':
            return 'sending in the ledger (unknown outcome; --retry-sending after checking)'
        if e.get('state') == 'gate-fail':
            return 'gate-fail (retake only by decision: --ids ' + j['id'] + ' --retake)'
        if j.get('conditional') and not e.get('need'):
            return 'conditional (not marked need)'
        w = (j.get('approval') or {}).get('waits_on')
        if w in ('AP2-BATCH', 'AP3-BATCH') and not (self.sim or self.appr.get(w) or self.appr.get(f"{w}:{j['stage']}") or (self.smoke and j['stage'] == 'still')):
            return f'waits on the owner: {w}'
        if j.get('missing_inputs') and not self.sim:
            return 'missing input: ' + ', '.join(j['missing_inputs'])
        miss = [d for d in j['depends_on'] if not self.done(d)]
        if miss:
            return 'waits on ' + ', '.join(miss[:3]) + (' ...' if len(miss) > 3 else '')
        return None


def select(jobs, a):
    out = []
    stages = set(a.stage.split(',')) if a.stage else None
    ids = set(a.ids.split(',')) if a.ids else None
    batch = BATCH_ALIAS.get(a.batch, a.batch) if a.batch else None
    for j in jobs:
        if ids and j['id'] not in ids:
            continue
        if stages and j['stage'] not in stages:
            continue
        if a.style and j['style'] != a.style:
            continue
        if a.room and j['room'] != a.room:
            continue
        if batch and (j.get('approval') or {}).get('waits_on') != batch:
            continue
        out.append(j)
    return out


# ---------------------------------------------------------------- request building
def _b64(p):
    with open(p, 'rb') as f:
        return base64.b64encode(f.read()).decode()


def resolve_inputs(j, S, prep_dir, dry):
    """image paths in order (image1, image2, ...), preparing crops and guides in code."""
    import masks
    paths = []
    for i in j['inputs']:
        if i.get('role') == 'text':
            continue
        if i.get('path'):
            paths.append(C.rp(i['path']))
            continue
        src = S.output(i['produced_by'])
        if src is None:
            raise RuntimeError(f"input of {j['id']} not produced yet: {i['produced_by']}")
        if dry:
            paths.append(f"{src}{' / ' + i['file'] if i.get('file') else ''}{' (crop)' if i.get('crop') else ''}")
            continue
        if i.get('file'):  # a file inside a code job's output folder (clay)
            p = os.path.join(src, i['file']) if os.path.isdir(src) else src
            if not os.path.exists(p) and i['file'] == 'guide-hero.png':
                p = masks.boxes_guide(j, os.path.join(prep_dir, 'boxes.png'), S.output(j['depends_on'][1]) if len(j['depends_on']) > 1 else None)
            paths.append(p)
        elif i.get('crop'):
            clay = S.output(j['mask']['footprint']['source'].split(':')[0])
            ids = os.path.join(clay, f"ids-{j['frame']}.png") if clay and os.path.isdir(clay) else None
            idj = os.path.join(clay, f"ids-{j['frame']}.json") if clay and os.path.isdir(clay) else None
            parent = src if not os.path.isdir(src) else os.path.join(src, 'default-frame.png')
            others = sorted({x['slot'] for x in S.J.values() if x['style'] == j['style'] and x['room'] == j['room']})
            masks.prep(j['mask'], parent, prep_dir, ids, idj, others)
            paths.append(os.path.join(prep_dir, 'crop.png'))
        else:
            paths.append(src if not os.path.isdir(src) else os.path.join(src, 'default-frame.png'))
    return paths


def body(j, prompt, image_paths, dry):
    out = CFG['stage_output'].get(j['stage']) or CFG['stage_output']['edit']
    model = CFG['models'][CFG['stage_model'].get(j['stage'], 'nano-banana-2')]['id']
    imgs = [dict(type='image', mime_type='image/png', data=(f'<{p}>' if dry else _b64(p))) for p in image_paths]
    if CFG['google']['legacy_generate_content']['use']:
        parts = [dict(text=prompt)] + [dict(inline_data=dict(mime_type=i['mime_type'], data=i['data'])) for i in imgs]
        return model, dict(contents=[dict(parts=parts)], generationConfig=dict(responseModalities=['IMAGE'],
                                                                           imageConfig=dict(aspectRatio=out['aspect_ratio'], imageSize=out['image_size'])))
    return model, dict(model=model, input=[dict(type='text', text=prompt)] + imgs, response_modalities=['image'],
                       response_format=dict(type='image', aspect_ratio=out['aspect_ratio'], image_size=out['image_size']))


def call(model, payload):
    g = CFG['google']
    leg = g['legacy_generate_content']['use']
    url = g['legacy_generate_content']['endpoint'].format(model=model) if leg else g['endpoint']
    headers = {'Content-Type': 'application/json', 'Api-Revision': g['api_revision']}
    if g.get('auth', 'env') == 'env':
        key = os.environ.get(g['key_env'])
        if not key:
            raise SystemExit(f"{g['key_env']} is not set (or set config google.auth to 'proxy'); nothing was sent")
        headers[g['key_header']] = key
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers, method='POST')
    with urllib.request.urlopen(req, timeout=g['timeout_s']) as r:
        resp = json.loads(r.read().decode())
    return parse(resp, leg), resp


def parse(resp, legacy=False):
    if legacy:
        for c in resp.get('candidates') or []:
            for p in (c.get('content') or {}).get('parts') or []:
                d = p.get('inlineData') or p.get('inline_data')
                if d and d.get('data'):
                    return base64.b64decode(d['data'])
        return None
    imgs = [b for s in resp.get('steps') or [] if s.get('type') == 'model_output' for b in s.get('content') or [] if b.get('type') == 'image']
    if not imgs and (resp.get('output_image') or {}).get('data'):
        return base64.b64decode(resp['output_image']['data'])
    return base64.b64decode(imgs[-1]['data']) if imgs else None


def _redact(s):
    k = os.environ.get(CFG['google']['key_env'])
    return s.replace(k, '***') if k else s


# ---------------------------------------------------------------- gates the runner can run alone
def de00(lab1, lab2):
    import math
    L1, a1, b1 = lab1
    L2, a2, b2 = lab2
    C1, C2 = math.hypot(a1, b1), math.hypot(a2, b2)
    Cb = (C1 + C2) / 2
    G = 0.5 * (1 - math.sqrt(Cb ** 7 / (Cb ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = math.hypot(a1p, b1), math.hypot(a2p, b2)
    h1p = math.degrees(math.atan2(b1, a1p)) % 360
    h2p = math.degrees(math.atan2(b2, a2p)) % 360
    dLp, dCp = L2 - L1, C2p - C1p
    dhp = 0 if C1p * C2p == 0 else (h2p - h1p if abs(h2p - h1p) <= 180 else h2p - h1p - 360 if h2p > h1p else h2p - h1p + 360)
    dHp = 2 * math.sqrt(C1p * C2p) * math.sin(math.radians(dhp / 2))
    Lbp, Cbp = (L1 + L2) / 2, (C1p + C2p) / 2
    hbp = h1p + h2p if C1p * C2p == 0 else ((h1p + h2p) / 2 if abs(h1p - h2p) <= 180 else (h1p + h2p + 360) / 2 if h1p + h2p < 360 else (h1p + h2p - 360) / 2)
    T = 1 - 0.17 * math.cos(math.radians(hbp - 30)) + 0.24 * math.cos(math.radians(2 * hbp)) + 0.32 * math.cos(math.radians(3 * hbp + 6)) - 0.20 * math.cos(math.radians(4 * hbp - 63))
    Sl = 1 + 0.015 * (Lbp - 50) ** 2 / math.sqrt(20 + (Lbp - 50) ** 2)
    Sc, Sh = 1 + 0.045 * Cbp, 1 + 0.015 * Cbp * T
    Rt = -2 * math.sqrt(Cbp ** 7 / (Cbp ** 7 + 25 ** 7)) * math.sin(math.radians(60 * math.exp(-((hbp - 275) / 25) ** 2)))
    return math.sqrt((dLp / Sl) ** 2 + (dCp / Sc) ** 2 + (dHp / Sh) ** 2 + Rt * (dCp / Sc) * (dHp / Sh))


def hex_lab(h):
    import cv2
    import numpy as np
    h = h.lstrip('#')
    px = np.uint8([[[int(h[4:6], 16), int(h[2:4], 16), int(h[0:2], 16)]]])
    l = cv2.cvtColor(px, cv2.COLOR_BGR2Lab).astype(float)[0, 0]
    return (l[0] * 100 / 255, l[1] - 128, l[2] - 128)


def auto_gates(j, out_png, S, prep_dir):
    import cv2
    import numpy as np
    import masks
    res = {}
    im = cv2.imread(out_png)
    if im is None:
        return {'decode': 'fail'}
    ar = im.shape[1] / im.shape[0]
    want = 1.0 if j['stage'] == 'still' else 16 / 9
    res['decode_aspect'] = 'pass' if abs(ar - want) < 0.02 else f'fail (aspect {ar:.3f})'
    if j['stage'] == 'still':
        lab = masks.labf(im)
        bg = (np.abs(lab[..., 0] - 92) < 4) & (np.abs(lab[..., 1]) < 4) & (np.abs(lab[..., 2] - 7) < 6)
        prod = ~bg
        prod = cv2.morphologyEx(prod.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)) > 0
        if prod.sum() < 500:
            res['product_found'] = 'fail'
            return res
        hexc = (j.get('product') or {}).get('colour_hex') or ''
        if hexc.startswith('#') and len(hexc) == 7:
            core = cv2.erode(prod.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
            med = np.median(lab[core if core.any() else prod], axis=0)
            d = de00(tuple(med), hex_lab(hexc))
            res['dE00_vs_card'] = f"{'pass' if d <= 3.5 else 'fix-in-code' if d <= 5 else 'fail'} ({d:.2f}; exposure not matched: check2.py decides)"
        ys, xs = np.nonzero(prod)
        dims = (j.get('product') or {}).get('dimensions_cm') or {}
        if dims.get('width') and dims.get('height'):
            r_img = (ys.max() - ys.min()) / max(1, xs.max() - xs.min())
            r_card = dims['height'] / dims['width']
            dev = r_img / r_card - 1
            res['ratio_vs_card'] = f"{'pass' if abs(dev) <= 0.08 else 'check (3/4 view)'} ({dev:+.1%})"
        sup = os.path.join(C.scratch_root(), 'stills', 'sup', (j.get('product') or {}).get('card_id', ''))
        tool = C.rp('assets', 'renders', 'tools', 'stills', 'pixcheck.py')
        if os.path.isdir(sup) and os.path.exists(tool):
            r = subprocess.run([sys.executable, '-I', '-B', tool, out_png, j['product']['card_id']], capture_output=True, text=True)
            res['pixcheck'] = 'pass (no copy)' if 'no copy' in r.stdout else 'fail: ' + r.stdout.strip()[-120:]
        else:
            res['pixcheck'] = 'pending (no SKU photos in $HD_SCRATCH/stills/sup; not a pass)'
    elif j['stage'] in ('edit', 'sample', 'wheel'):
        pj = os.path.join(prep_dir, 'prep.json')
        if os.path.exists(pj):
            rec = masks.paste(pj, out_png, os.path.join(prep_dir, 'paste'))
            res['registration'] = rec['gate_registration'] + f" (unchanged {rec['registration']['unchanged_share']}, residual {rec['registration']['median_residual_px']})"
    elif j['stage'] in ('plate', 'hero'):
        ref = None
        for d in j['depends_on']:
            if d.endswith('-clay-all-0') and j['stage'] == 'plate':
                o = S.output(d)
                ref = os.path.join(o, 'guide-plate.png') if o and os.path.isdir(o) else o
            if d.endswith('-plate-all-0') and j['stage'] == 'hero':
                ref = S.output(d)
        if ref and os.path.exists(ref):
            res['camera_fit'] = masks.edgefit(out_png, ref)['gate']
    gl = j.get('gates', [])
    if isinstance(gl, str):
        gl = GATE_DEFS.get(gl.split('.', 1)[-1], [])
    for g in gl:
        if not g.startswith('auto:'):
            res.setdefault('deferred', []).append(g)
    return res


def gates_pass(res):
    return all(not str(v).startswith('fail') for k, v in res.items() if k != 'deferred')


# ---------------------------------------------------------------- the run
def run(a):
    jobs_doc = C.load(a.jobs)
    jobs = jobs_doc['jobs']
    GATE_DEFS.update(jobs_doc.get('gates') or {})
    L = Ledger(a.ledger)
    appr = approvals(a.approvals)
    S = State(jobs, L, appr, sim=a.simulate_all, include_q=a.include_q)
    if a.smoke:
        # the API check: one studio still (t2i, no image input, ~$0.07), output in scratch only, never published
        S.smoke = True
        a.max_jobs, a.stage = 1, 'still'
        a.cap_usd = min(a.cap_usd or 0.5, 0.5)
    sel = select(jobs, a)
    live = a.live
    if live and a.cap_usd <= 0:
        print('refused: a live run needs --cap-usd > 0 (config runner.cap_usd_default is 0)')
        return 2
    # topological order: the registry order is already parents-first; repeat passes until nothing new runs
    order = {j['id']: i for i, j in enumerate(jobs)}
    sel.sort(key=lambda j: order[j['id']])
    ran, spent_plan, waits = [], 0.0, {}
    interval = 60.0 / max(1, CFG['runner']['rpm'])
    last = 0.0
    progressed = True
    retaken = set()
    while progressed:
        progressed = False
        for j in sel:
            if j['id'] in S.virtual or (L.get(j['id']).get('state') in DONE and not a.retake):
                continue
            if live and a.retry_sending and L.get(j['id']).get('state') == 'sending':
                L.set(j['id'], state='failed-billed', note='re-sent by --retry-sending')
            if live and a.retake and L.get(j['id']).get('state') == 'gate-fail' and j['id'] not in retaken:
                retaken.add(j['id'])  # one retake per job per invocation (the loop repeats passes)
                L.set(j['id'], state='retake', note='retake by decision')
            why = S.why_not(j)
            if why:
                waits[j['id']] = why
                continue
            waits.pop(j['id'], None)
            est = live_price(j)
            if a.max_jobs and len(ran) >= a.max_jobs:
                break
            if not live:
                S.virtual[j['id']] = True
                ran.append(j['id'])
                spent_plan += est
                progressed = True
                continue
            if L.d['spent_usd'] + est > a.cap_usd:
                L.event(f'stop at the cap {a.cap_usd} before {j["id"]} (spent {L.d["spent_usd"]})')
                print(f'STOP: cap ${a.cap_usd:.2f} reached (spent ${L.d["spent_usd"]:.2f}); next was {j["id"]}')
                return 4
            rc = run_one(j, S, L, est, interval, last)
            last = time.time()
            if rc == 'http-stop':
                return 5
            ran.append(j['id'])
            progressed = True
        if a.max_jobs and len(ran) >= a.max_jobs:
            break
    report(a, sel, ran, waits, spent_plan, L, appr, live)
    nxt = [w for w in waits.values() if w.startswith('waits on the owner')]
    if nxt and not a.simulate_all:
        print(f'STOP POINT: {len(nxt)} selected jobs wait on an owner approval batch ({", ".join(sorted(set(nxt)))}).')
        return 3
    return 0


def live_price(j):
    """the price of one call with the model the config names NOW (a stage moved to another model costs that model's price)"""
    if j['stage'] in ('clay', 'split', 'code'):
        return 0.0
    mk = CFG['models'][CFG['stage_model'].get(j['stage'], 'nano-banana-2')]['id']
    pr = CFG['prices_usd'][mk]
    size = (CFG['stage_output'].get(j['stage']) or CFG['stage_output']['edit'])['image_size']
    n = sum(1 for i in j.get('inputs') or [] if i.get('role') != 'text')
    tok = n * CFG['prices_usd']['input_tokens_per_image'] + CFG['prices_usd']['text_tokens_per_job']
    return round(max(pr['out'].get(size) or max(pr['out'].values()), j['estimated_cost']['google_usd'] if mk == CFG['models']['nano-banana-2']['id'] else 0) + tok * pr['in_per_mtok'] / 1e6, 4)


def run_one(j, S, L, est, interval, last):
    wait = interval - (time.time() - last)
    if wait > 0:
        time.sleep(wait)
    out_png = expand(j['output'])
    prep_dir = os.path.join(C.scratch_root(), 'fb101', 'prep', j['id'])
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    os.makedirs(prep_dir, exist_ok=True)
    try:
        paths = resolve_inputs(j, S, prep_dir, dry=False)
    except Exception as e:  # noqa: BLE001
        L.set(j['id'], state='input-error', note=str(e)[:300])
        print(f"{j['id']}: input error: {e}")
        return 'skip'
    prompt = fill_runtime_prompt(j, prep_dir)
    model, payload = body(j, prompt, paths, dry=False)
    attempts = L.get(j['id']).get('attempts', 0)
    billed = L.get(j['id']).get('billed_prior_usd', 0)  # cost of earlier billed attempts of this job
    L.set(j['id'], state='sending', model=model, cost_usd=round(billed + est, 4), attempts=attempts + 1, started=now(), inputs=paths, prompt_sha=_sha(prompt))
    backoff = CFG['runner']['backoff_s']
    for k in range(CFG['runner']['max_retries'] + 1):
        try:
            img, resp = call(model, payload)
            break
        except urllib.error.HTTPError as e:
            code = e.code
            msg = _redact(e.read().decode(errors='replace')[:400])
            if code in CFG['runner']['retry_on_http'] and k < CFG['runner']['max_retries']:
                time.sleep(backoff[min(k, len(backoff) - 1)])
                continue
            unbilled = code >= 400 and code < 500 and code != 429
            L.set(j['id'], state='failed' if unbilled else 'failed-billed', http=code, note=msg,
                  cost_usd=billed if unbilled else round(billed + est, 4), billed_prior_usd=billed if unbilled else round(billed + est, 4))
            print(f"{j['id']}: HTTP {code}: {msg[:160]}")
            return 'http-stop' if code in (401, 403) or k >= CFG['runner']['max_retries'] else 'fail'
        except (urllib.error.URLError, TimeoutError) as e:
            if k < CFG['runner']['max_retries']:
                time.sleep(backoff[min(k, len(backoff) - 1)])
                continue
            L.set(j['id'], state='sending', note='network error after retries: ' + _redact(str(e))[:200])
            return 'http-stop'
    if not img:
        L.set(j['id'], state='failed-billed', note='no image in the response: ' + json.dumps(resp)[:300], billed_prior_usd=round(billed + est, 4))
        return 'fail'
    with open(out_png, 'wb') as f:
        f.write(img)
    res = auto_gates(j, out_png, S, prep_dir)
    ok = gates_pass(res)
    L.set(j['id'], state='generated' if ok else 'gate-fail', output=out_png, gates=res, finished=now(), http=None, billed_prior_usd=round(billed + est, 4),
          response_id=resp.get('id') if isinstance(resp, dict) else None)
    print(f"{j['id']}: {'generated' if ok else 'GATE-FAIL'} {json.dumps({k: v for k, v in res.items() if k != 'deferred'})}")
    return 'ok'


def fill_runtime_prompt(j, prep_dir):
    """the registry prompt, with the crop boxes that masks.prep measured."""
    p = (j.get('prompt') or {}).get('filled') or ''
    pj = os.path.join(prep_dir, 'prep.json')
    if j['stage'] == 'edit' and os.path.exists(pj):
        bx = json.load(open(pj)).get('boxes_in_crop') or {}
        for s in j.get('slots', []):
            b = bx.get(s)
            if b:
                p = p.replace(f'The {s.replace("-", " ")}:', f'The {s.replace("-", " ")} at x {b[0]:.2f}-{b[1]:.2f}, y {b[2]:.2f}-{b[3]:.2f} of the crop:', 1)
    return p


def _sha(s):
    import hashlib
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def report(a, sel, ran, waits, spent_plan, L, appr, live):
    from collections import Counter
    mode = 'LIVE' if live else ('DRY-RUN (simulate-all)' if a.simulate_all else 'DRY-RUN')
    print(f'{mode}: selected {len(sel)}, {"ran" if live else "would run"} {len(ran)}, est. ${spent_plan:.2f}; ledger spent ${L.d["spent_usd"]:.2f}; approvals {appr}')
    st = Counter(sel_j['stage'] for sel_j in sel if sel_j['id'] in set(ran))
    if st:
        print('  by stage:', dict(st))
    for r in ran[:a.show]:
        print('  +', r)
    if len(ran) > a.show:
        print(f'  ... {len(ran) - a.show} more')
    reasons = Counter(w.split(' (')[0].split(':')[0] if not w.startswith('waits on R-') else 'waits on dependencies' for w in waits.values())
    for k, v in reasons.most_common(12):
        print(f'  waiting: {v:5d}  {k}')


def runlist(a):
    """FB132: the dry run of status/run-list-*.json (no network: call() is never reached from here)."""
    import re as _re
    doc = C.load(a.file)
    jobs = doc['jobs']
    upto = float(a.package)
    key = {'tiers': 'package_usd_tiers', 'fb149': 'package_usd_fb149'}.get(getattr(a, 'order', 'room-first'), 'package_usd_room_first')
    key = key if any(key in j for j in jobs) else 'package_usd'  # an older run list: its own package_usd
    inpk = [j for j in jobs if j.get(key) is not None and j[key] <= upto]
    if key == 'package_usd_room_first':  # run room by room (rooms.room_first.at_2), each room in the list order
        pos = {j['id']: n for n, j in enumerate(jobs)}
        jobs = sorted(jobs, key=lambda j: (j.get('room_first_rank') or 10 ** 6, pos[j['id']]))
    if key == 'package_usd_fb149':  # 2026-12-26: the order of fb149_order (scripts/render/run_list_fb149.py)
        jobs = sorted(jobs, key=lambda j: j.get('fb149_rank') or 10 ** 6)
    known, seen = {j['id'] for j in inpk}, set()
    done = {(d['style'], d['frame'], d['slot']) for d in (doc.get('refresh') or {}).get('done') or []}
    res, fails = [], []
    from registry_gate import Gate  # REG1: no superseded or rejected picture is ever fed to a paid call
    gate = Gate()
    for j in jobs:
        if j not in inpk:
            continue
        seen.add(j['id'])
        if j['provider'] != a.provider:
            continue
        why = gate.why(j) if j['provider'] != 'code' else []
        if j['provider'] != 'code':
            pr = j.get('prompt') or ''
            if not pr.strip():
                why.append('empty prompt')
            ph = _re.findall(r'\{[A-Za-z_]+\}', pr)
            if ph:
                why.append('unfilled ' + ','.join(sorted(set(ph))))
            if _re.search(r'[^\x00-\x7F]', pr):
                why.append('non-English text in the prompt')
            if _re.search(r'\bNone\b', pr):
                why.append("'None' in the prompt")
        paths = []
        for i in j.get('inputs') or []:
            pb, pth = i.get('produced_by'), i.get('path')
            if pb:
                if pb not in known:
                    why.append(f'input made by {pb}, which is not in the packages up to ${upto:g}')
                elif pb not in seen:
                    why.append(f'input made by {pb}, which runs later')
                paths.append(f'<output of {pb}>')
            elif pth:
                if not os.path.exists(C.rp(pth) if not os.path.isabs(pth) else pth):
                    why.append('missing file ' + pth)
                paths.append(pth)
            else:
                why.append('an input with neither a file nor a producing job')
        for d in j.get('depends_on') or []:
            if d and d not in known:
                why.append(f'depends on {d}, not in the packages')
        if j['provider'] == 'gemini':
            stage = 'still' if j['kind'] in ('still', 'fix-still') else 'wheel'
            model, payload = body(dict(j, stage=stage), j.get('prompt') or '', paths, dry=True)
            want = '1K' if stage == 'still' else '2K'
            got = (payload.get('response_format') or {}).get('image_size') or ((payload.get('generationConfig') or {}).get('imageConfig') or {}).get('imageSize')
            if model != CFG['models']['nano-banana-2']['id'] or got != want:
                why.append(f'body: model {model}, size {got} (want {want})')
            if len([x for x in payload.get('input') or [] if x.get('type') == 'image']) != len(paths):
                why.append('body: image count')
        res.append(j['id'])
        if why:
            fails.append((j['id'], why))
    print(f"RUNLIST DRY-RUN ({a.provider}, {key}, packages up to ${upto:g}): {len(res)} jobs checked, {len(res) - len(fails)} pass, {len(fails)} fail; no network, nothing written")
    for jid, why in fails[:40]:
        print('  FAIL', jid, '|', '; '.join(why))
    return 1 if fails else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description='FB101 Gemini runner (dry-run by default)')
    ap.add_argument('cmd', nargs='?', default='run', choices=['run', 'status', 'mark', 'need', 'preview', 'runlist'])
    ap.add_argument('arg', nargs='*')
    ap.add_argument('--jobs', default=C.rp(CFG['jobs_file']))
    ap.add_argument('--ledger', default=C.rp(CFG['ledger_file']))
    ap.add_argument('--approvals', default=C.rp(CFG['approvals_file']))
    ap.add_argument('--dry-run', action='store_true', default=True)
    ap.add_argument('--live', action='store_true')
    ap.add_argument('--cap-usd', type=float, default=float(CFG['runner']['cap_usd_default']))
    ap.add_argument('--batch')
    ap.add_argument('--stage')
    ap.add_argument('--style')
    ap.add_argument('--room')
    ap.add_argument('--ids')
    ap.add_argument('--max-jobs', type=int, default=0)
    ap.add_argument('--include-q', action='store_true')
    ap.add_argument('--simulate-all', action='store_true')
    ap.add_argument('--retry-sending', action='store_true')
    ap.add_argument('--retake', action='store_true')
    ap.add_argument('--show', type=int, default=15)
    ap.add_argument('--smoke', action='store_true', help='one studio still only (API check); bypasses the batch approval for that one call, cap $0.50')
    ap.add_argument('--output')
    ap.add_argument('--file', default=C.rp('status', 'run-list-2026-12-23.json'), help='runlist: the run list')
    ap.add_argument('--package', default='25', help='runlist: the packages up to this many USD (10, 25, 50, 100)')
    ap.add_argument('--provider', default='gemini', help='runlist: gemini | code')
    ap.add_argument('--order', default='room-first', choices=['room-first', 'tiers', 'fb149'], help='runlist: room-first at 2 options (default) or the old tier order')
    ap.add_argument('--note', default='')
    ap.add_argument('--approval', default='', help='runlist --live only: FB148')
    ap.add_argument('--prompt-add', default='', help='runlist --live only: one corrective sentence of a retake')
    a = ap.parse_args(argv)
    if a.cmd == 'run':
        return run(a)
    if a.cmd == 'runlist':
        if a.live:
            if a.approval not in ('FB148', 'FB150') or a.cap_usd <= 0:
                print('refused: runlist is a dry run only (FB132: preparation is not an approval to spend); the one exception is '
                      '--approval FB148 with --cap-usd (fb148_run.py: the 13 ready rooms only)')
                return 2
            import fb148_run
            return fb148_run.live(a)
        return runlist(a)
    L = Ledger(a.ledger)
    if a.cmd == 'mark':
        jid, state = a.arg[0], (a.arg[1] if len(a.arg) > 1 else 'done')
        if state not in ('done', 'failed', 'skipped'):
            raise SystemExit('mark <id> done|failed|skipped')
        L.set(jid, state=state, output=os.path.abspath(a.output) if a.output else L.get(jid).get('output'), note=a.note, by='mark')
        print(jid, state)
        return 0
    if a.cmd == 'need':
        L.set(a.arg[0], need=True, note=a.note or 'hero gate failed for this group')
        print(a.arg[0], 'needed')
        return 0
    if a.cmd == 'preview':
        J = {j['id']: j for j in C.load(a.jobs)['jobs']}
        j = J[a.arg[0]]
        S = State(list(J.values()), L, approvals(a.approvals), sim=True)
        for d in j['depends_on']:
            S.virtual[d] = True
        paths = resolve_inputs(j, S, '/nonexistent', dry=True)
        model, payload = body(j, (j.get('prompt') or {}).get('filled') or '', paths, dry=True)
        print(json.dumps(dict(endpoint=CFG['google']['endpoint'], model=model, body=payload), ensure_ascii=False, indent=1))
        return 0
    if a.cmd == 'status':
        from collections import Counter
        print(f"ledger {a.ledger}: spent ${L.d['spent_usd']:.2f}; states {dict(Counter(e.get('state') for e in L.d['jobs'].values()))}")
        a.cmd = 'run'
        a.live = False
        return run(a)
    return 0


if __name__ == '__main__':
    sys.exit(main())
