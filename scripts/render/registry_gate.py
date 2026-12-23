"""registry_gate.py: REG1 gate of the run-list dry runs (2026-12-23), $0, no network.

A picture a paid call is fed (an input image, a ref) must stand in the image registry (data/registry/assets.json,
written by scripts/assets/registry.py build): an input whose status is `superseded` or `rejected` fails the dry run,
and so does a repo picture the registry does not list (it is not in git or the registry is stale: build first).
Outputs of earlier jobs ($HD_SCRATCH/..., `produced_by`) are not repo files and are not checked here.

  from registry_gate import Gate
  g = Gate()                    # reads data/registry/assets.json once
  g.why(job)                    # [] when every repo picture the job names stands, else one line per picture
"""
from __future__ import annotations

import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
ASSETS = 'data/registry/assets.json'
OUT = ('superseded', 'rejected')
PIC = re.compile(r'(?<![\w$/])assets/[\w./@+-]+\.(?:png|jpe?g|webp)')


def statuses(path=None):
    """{repo path: (status, by)} from data/registry/assets.json"""
    with open(path or os.path.join(REPO, ASSETS), encoding='utf-8') as f:
        a = json.load(f)
    out = {}
    for d, rows in a['dirs'].items():
        for r in rows:
            out[f'{d}/{r[0]}'] = (a['status'][r[2]], r[5] if len(r) > 5 else None)
    return out


def pictures(job):
    """the repo pictures a job feeds the model: its inputs and the refs of its wheel step"""
    feed = [job.get('inputs') or [], (job.get('wheel_step') or {}).get('refs') or []]
    return sorted(set(PIC.findall(json.dumps(feed))))


class Gate:
    def __init__(self, st=None):
        self.st = statuses() if st is None else st

    def why(self, job):
        out = []
        for p in pictures(job):
            s, by = self.st.get(p, ('not in the registry', None))
            if s in OUT:
                out.append(f'input {s} in the registry: {p}' + (f' (by {by})' if by else ''))
            elif s == 'not in the registry':
                out.append(f'input not in the registry (not in git, or run registry.py build): {p}')
        return out
