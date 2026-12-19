"""stills_retake.py: one retake of chosen studio stills on Gemini (FB122 QA, 2026-12-18), through gemini_run's Ledger,
run_one and auto gates. Each job runs at most once per invocation; nothing loops.

usage:
  python3 scripts/render/stills_retake.py --ids id1,id2 [--live --cap-usd 79]   (dry by default: prints the plan)

Per job: the earlier take is copied to $HD_SCRATCH/fb122-retake/take1/<id>.png and listed under 'earlier' in the
ledger entry; the new take is written to $HD_SCRATCH/fb122-retake/raw/<id>.png (not over the shared variant file);
the cap check counts every billed attempt (gemini_run.spent). The prompt is the one in status/render-jobs.json
(rebuilt by registry.py with the FB122 prompt fixes). Text only: no image is sent (studio-stills 2).
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import gemini_run as G  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--ids', required=True)
    ap.add_argument('--live', action='store_true')
    ap.add_argument('--cap-usd', type=float, default=0)
    ap.add_argument('--qa', default='', help='a QA json (job -> verdict) to copy the earlier verdict into the ledger')
    a = ap.parse_args(argv)
    doc = C.load(C.rp(G.CFG['jobs_file']))
    G.GATE_DEFS.update(doc.get('gates') or {})
    J = {j['id']: j for j in doc['jobs']}
    L = G.Ledger(C.rp(G.CFG['ledger_file']))
    appr = G.approvals(C.rp(G.CFG['approvals_file']))
    qa = C.load(a.qa) if a.qa else {}
    S = G.State(doc['jobs'], L, appr)
    root = os.path.join(C.scratch_root(), 'fb122-retake')
    os.makedirs(os.path.join(root, 'take1'), exist_ok=True)
    os.makedirs(os.path.join(root, 'raw'), exist_ok=True)
    ids = [i for i in a.ids.split(',') if i]
    if a.live and a.cap_usd <= 0:
        print('refused: --live needs --cap-usd')
        return 2
    plan, skip = [], []
    for jid in ids:
        j = J.get(jid)
        if not j or j['stage'] != 'still' or j['executor'] != 'gemini':
            skip.append((jid, 'not a Gemini still in render-jobs'))
            continue
        st = str(j.get('status'))
        if st != 'planned':
            skip.append((jid, st))
            continue
        w = (j.get('approval') or {}).get('waits_on')
        if w in ('AP2-BATCH', 'AP3-BATCH') and not (appr.get(w) or appr.get(f'{w}:still')):
            skip.append((jid, f'waits on {w}'))
            continue
        if not (j.get('prompt') or {}).get('filled') or any(x in j['prompt']['filled'] for x in ('placeholder', 'TODO', 'xxx')):
            skip.append((jid, 'no prompt or a placeholder prompt'))
            continue
        plan.append(j)
    est = sum(G.live_price(j) for j in plan)
    print(f"{'LIVE' if a.live else 'DRY'}: {len(plan)} retakes, est ${est:.2f}; ledger spent ${L.d['spent_usd']:.2f}; cap ${a.cap_usd:.2f}")
    for jid, why in skip:
        print('  skip', jid, '-', why)
    if not a.live:
        return 0
    interval = 60.0 / max(1, G.CFG['runner']['rpm'])
    last, ran = 0.0, 0
    for j in plan:
        e = dict(L.get(j['id']))
        price = G.live_price(j)
        if L.d['spent_usd'] + price > a.cap_usd:
            L.event(f'stills_retake: stop at the cap {a.cap_usd} before {j["id"]} (spent {L.d["spent_usd"]})')
            print(f'STOP: cap ${a.cap_usd:.2f} (spent ${L.d["spent_usd"]:.2f}); next was {j["id"]}')
            return 4
        prev_out = e.get('output')
        kept = None
        if prev_out and os.path.exists(prev_out):
            kept = os.path.join(root, 'take1', j['id'] + '.png')
            if not os.path.exists(kept):
                shutil.copy2(prev_out, kept)
        billed = e.get('billed_prior_usd') or (e.get('cost_usd', 0) if e.get('state') in G.BILLED_STATES else 0)
        earlier = list(e.get('earlier') or []) + ([dict(output=kept or prev_out, state=e.get('state'), gates=e.get('gates'), prompt_sha=e.get('prompt_sha'),
                                                        finished=e.get('finished'), cost_usd=e.get('cost_usd'),
                                                        qa_verdict=(qa.get(j['id']) or {}).get('verdict'), qa_reasons=(qa.get(j['id']) or {}).get('reasons'))] if e else [])
        L.set(j['id'], state='retake', billed_prior_usd=round(billed, 4), earlier=earlier, note='FB122 retake by decision (QA qa-fb122-stills-2026-12-18)')
        j = dict(j, output=os.path.join(root, 'raw', j['id'] + '.png'))
        rc = G.run_one(j, S, L, price, interval, last)
        last = time.time()
        ran += 1
        if rc == 'http-stop':
            print('HTTP stop')
            return 5
    print(f'ran {ran}; ledger spent ${L.d["spent_usd"]:.2f}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
