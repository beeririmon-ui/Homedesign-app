"""jobsout.py: the round's spend into the repo: the scratch ledger (HD_SCRATCH/<HD_WHEEL_DIR>/jobs.json, kept by ledger.py) ->
assets/prompts/<round>/jobs.json. Round 1's header is the default; another round's ledger carries its own id, brief, plan, decision,
estimate_tool and `out` (the repo-relative output path), or HD_JOBS_OUT names the output. Jobs with a `budget` tag are also summed by budget."""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import REPO, WR  # noqa: E402
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
d = json.load(open(os.path.join(WR, 'jobs.json')))
by = {}
for j in d['jobs']:
    by[j['room']] = by.get(j['room'], 0) + j.get('tokens', 0)
meta = dict(id='wm-wheels-r1-2026-11-28', brief='briefs/wm-wheels-round1-2026-11-28.md', plan='docs/proposals/wm-wheels-plan-2026-11-28.md 5.1',
            decision='FB28, FB29 (2026-11-28): round 1, expected 17,840, cap 22,300', estimate_tool='var2_estimate_cost: nano-banana-2 2K i2i 400, flux-2 1K i2i 250, remove-background 50')
meta.update({k: d[k] for k in meta if k in d})
out = dict(meta, cap=d['cap'], tokens_total=sum(by.values()), by_room=by)
bb = {}
for j in d['jobs']:
    if j.get('budget'):
        bb[j['budget']] = bb.get(j['budget'], 0) + j.get('tokens', 0)
if bb:
    out['by_budget'] = bb
out['jobs'] = d['jobs']
dest = os.environ.get('HD_JOBS_OUT') or os.path.join(REPO, d.get('out', 'assets/prompts/wm-wheels-r1-2026-11-28/jobs.json'))
json.dump(out, open(dest, 'w'), indent=1, ensure_ascii=False)
print(dest, out['tokens_total'], by, *(['by budget', bb] if bb else []))
