"""record133.py: write a frame's round-5 records into status/fb130-wheels.json round5.frames.<frame> (read right before
the write): per fixed step its fix list (post130.json), finish result, gates (RND2, pasted) and the qa3 copy; plus notes.

usage: HD_SCRATCH=... python3 record133.py <frame> <step,...> '<json notes: {"<step>": "...", "_frame": {...}}>'
"""
import json
import os
import sys

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
RD = {'B2': 'bath/B2', 'B1': 'bath/B1', 'K-boy': 'boy/K-boy', 'K-girl': 'girl/K-girl', 'W0': 'work/W0', 'C0': 'corridor/C0'}
SCR = os.environ['HD_SCRATCH']
fr, steps, notes = sys.argv[1], [s for s in sys.argv[2].split(',') if s], json.loads(sys.argv[3])
d = os.path.join(SCR, 'fb130', RD[fr])
g = json.load(open(os.path.join(d, 'gates.json')))
cfg = json.load(open(os.path.join(d, 'cfg.json')))['steps']
out = {}
for s in steps:
    sd = os.path.join(d, s)
    pj = os.path.join(sd, 'post130.json')
    fj = os.path.join(sd, 'finish.json')
    gr = g['steps'].get(s, {})
    fin = json.load(open(fj)) if os.path.exists(fj) else {}
    out[s] = dict(
        status='round-5 $0 fix in scratch, awaiting re-QA (not published)',
        layer=f'$HD_SCRATCH/fb130/{RD[fr]}/{s}/layer.png', shadow=f'$HD_SCRATCH/fb130/{RD[fr]}/{s}/shadow.png',
        qa4=f'$HD_SCRATCH/fb130/{RD[fr]}/{s}/qa4/', recolour=cfg[s].get('recolour'),
        fixes=[dict(fix=e['fix'], opts={k: v for k, v in e['opts'].items()}) for e in (json.load(open(pj)) if os.path.exists(pj) else [])],
        post_finish=cfg[s].get('post_finish'), post130=cfg[s].get('post130'),
        finish=dict(before=fin.get('before'), after=fin.get('after')),
        gates=dict(rnd2_changed_outside=gr.get('rnd2_changed_outside'), bbox_px=gr.get('bbox_px'), alpha_px=gr.get('alpha_px'),
                   shadow_px=gr.get('shadow_px'), pasted={k: (gr.get('pasted') or {}).get(k) for k in ('score', 'fails', 'sharp_ratio', 'grain_ratio', 'edge_rows_x1', 'shadow_rows_x1')}),
        note=notes.get(s))
p = os.path.join(R, 'status/fb130-wheels.json')
D = json.load(open(p))
fr_rec = D.setdefault("round5", {}).setdefault('frames', {}).setdefault(fr, {})
fr_rec.setdefault('steps', {}).update(out)
fr_rec.update(notes.get('_frame', {}))
fr_rec['combos_all_zero'] = g.get('combos_all_zero')
fr_rec['rnd2_all_zero'] = all((r.get('rnd2_changed_outside') or 0) == 0 for r in g['steps'].values())
json.dump(D, open(p, 'w'), indent=1, ensure_ascii=False)
print(fr, 'recorded', list(out), 'rnd2 all zero', fr_rec['rnd2_all_zero'])
