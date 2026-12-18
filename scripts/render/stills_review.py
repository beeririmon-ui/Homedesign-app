"""stills_review.py: the review folder of the FB122 studio-still retakes (our own Gemini stills only; no supplier image).

usage: python3 scripts/render/stills_review.py <ids file> <out dir> [--qa qa.json] [--eye eye.json]
Copies each new still (the ledger output) to <out>/<job id>.png, writes one contact sheet per style
(sheet-<style>.jpg: the new take large, the earlier take small, label = job id, card_id, auto gates) and index.json.
"""
from __future__ import annotations

import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
from prompts import fill as P  # noqa: E402

STYLES = ('nordic', 'modern-country', 'boho', 'mediterranean', 'japandi')


def gate_short(g):
    g = g or {}
    out = []
    for k, lab in (('dE00_vs_card', 'dE'), ('ratio_vs_card', 'ratio'), ('pixcheck', 'pix')):
        v = str(g.get(k) or '')
        if v:
            out.append(f"{lab} {v.split(' (')[0]}" + (f" {v.split('(')[1].split(';')[0].rstrip(')')}" if '(' in v and k != 'pixcheck' else ''))
    return ' | '.join(out)


def sheet(items, path):
    import cv2
    import numpy as np
    W, w, H = 360, 150, 360 + 54
    cols = 4
    rows = (len(items) + cols - 1) // cols
    canvas = np.full((max(1, rows) * H, cols * (W + w + 8), 3), 255, np.uint8)
    for n, it in enumerate(items):
        r, c = divmod(n, cols)
        x0, y0 = c * (W + w + 8), r * H
        new = cv2.imread(it['_new'])
        if new is not None:
            canvas[y0:y0 + W, x0:x0 + W] = cv2.resize(new, (W, W), interpolation=cv2.INTER_AREA)
        old = cv2.imread(it['_old']) if it.get('_old') else None
        if old is not None:
            canvas[y0:y0 + w, x0 + W + 4:x0 + W + 4 + w] = cv2.resize(old, (w, w), interpolation=cv2.INTER_AREA)
            cv2.putText(canvas, 'earlier take', (x0 + W + 6, y0 + w + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (90, 90, 90), 1)
        col = (0, 110, 0) if it['auto_gates_pass'] else (0, 0, 200)
        lines = [it['id'][2:].replace('-studio-still-', ' / '), it['card_id'][:62], ('PASS ' if it['auto_gates_pass'] else 'FAIL ') + gate_short(it['new_auto_gates'])]
        for i, t in enumerate(lines):
            cv2.putText(canvas, t[:70], (x0 + 2, y0 + W + 14 + i * 14), cv2.FONT_HERSHEY_SIMPLEX, 0.37, col if i == 2 else (0, 0, 0), 1)
    cv2.imwrite(path, canvas, [cv2.IMWRITE_JPEG_QUALITY, 82])


def main(argv):
    ids = [i for i in open(argv[0]).read().replace('\n', ',').split(',') if i]
    out = C.rp(argv[1]) if not os.path.isabs(argv[1]) else argv[1]
    qa = C.load(argv[argv.index('--qa') + 1]) if '--qa' in argv else {}
    eye = C.load(argv[argv.index('--eye') + 1]) if '--eye' in argv else {}
    os.makedirs(out, exist_ok=True)
    J = {j['id']: j for j in C.load(C.rp('status', 'render-jobs.json'))['jobs']}
    L = C.load(C.rp('status', 'render-ledger.json'))['jobs']
    dups = {}
    for j in J.values():
        if j.get('duplicate_of'):
            dups.setdefault(j['duplicate_of'], []).append(j['id'])
    items = []
    for jid in ids:
        j, e = J.get(jid), L.get(jid, {})
        if not j or not e.get('output') or not os.path.exists(e['output']) or 'fb122-retake' not in e['output']:
            continue
        pr = j['product']
        card = C.cards()[pr['card_id']]
        f = P.facts(card, pr.get('option'))
        dst = os.path.join(out, jid + '.png')
        shutil.copy2(e['output'], dst)
        ear = (e.get('earlier') or [{}])[-1]
        covers = [jid] + dups.get(jid, [])
        it = dict(id=jid, card_id=pr['card_id'], option=pr.get('option'), option_value=f.get('option_value'),
                  hex_used=f.get('hex'), hex_source=f.get('hex_src'), colour_words=f.get('colour_words'),
                  unit=P.unit_of(f), shape_line=(f.get('shape') or {}).get('shape'), not_line=(f.get('shape') or {}).get('not'),
                  staging=P.staging(f).strip(), png=os.path.relpath(dst, C.rp()),
                  previous_qa={k: (qa.get(k) or {}).get('verdict') for k in covers if k in qa},
                  previous_qa_reason=next((r for k in covers for r in (qa.get(k) or {}).get('reasons', []) if not r.startswith(('info', 'post'))), None),
                  covers_job_ids=covers, prompt_sha=e.get('prompt_sha'), state=e.get('state'),
                  new_auto_gates={k: v for k, v in (e.get('gates') or {}).items() if k != 'deferred'},
                  auto_gates_pass=e.get('state') == 'generated', eye=eye.get(jid),
                  _new=dst, _old=ear.get('output'))
        items.append(it)
    for st in STYLES:
        sub = [it for it in items if J[it['id']]['style'] == st]
        if sub:
            sheet(sub, os.path.join(out, f'sheet-{st}.jpg'))
    clean = [{k: v for k, v in it.items() if not k.startswith('_')} for it in items]
    doc = dict(id='fb122-stills-retakes-2026-12-18', note='FB122 QA retakes of studio stills on Gemini (nano-banana-2, t2i: no image in any call). Review only: '
               'nothing here is published; each still still needs studio.py matte + check2.py and QA before the site.',
               qa_source='qa/qa-fb122-stills-2026-12-18.json (branch claude/agent-system-brand-launch-ax87dv)',
               fixes='status/stills-shape.json, status/stills-measured-hex.json, status/stills-jobmap.json; scripts/render/prompts/fill.py',
               count=len(clean), auto_pass=sum(1 for i in clean if i['auto_gates_pass']), items=clean)
    with open(os.path.join(out, 'index.json'), 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print(len(clean), 'items;', doc['auto_pass'], 'pass the auto gates;', out)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
