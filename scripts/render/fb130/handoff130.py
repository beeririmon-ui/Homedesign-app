"""handoff130.py: status/fb130-wheels.json from the FB130 cfgs, gates and ledger rows ($0).

usage: HD_SCRATCH=... python3 handoff130.py <room>/<frame> [<room>/<frame> ...]
Each frame entry: per slot the default and its options, with the step, layer/shadow scratch paths, gates (RND2, pasted,
size), the documented code fixes (post130 + finish), the spend of the edit behind it and the open items written in
the frame's cfg ('open'). The existing file is merged (other rooms kept).
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

OUT = os.path.join(W.REPO, 'status/fb130-wheels.json')


def frame_entry(rf):
    cfgp = os.path.join(W.SCR, 'fb130', rf, 'cfg.json')
    c = W.load_cfg(cfgp)
    gates = json.load(open(os.path.join(c['_dir'], 'gates.json')))
    led = json.load(open(W.MAIN))['jobs']
    rows = {k: v for k, v in led.items() if k.startswith(c['ledger_prefix'])}
    spend = round(sum(v.get('cost_usd', 0) for v in rows.values() if v.get('state') in ('generated', 'sending', 'failed-billed')), 4)
    slots = {}
    for sid, st in c['steps'].items():
        g = gates['steps'].get(sid)
        if g is None:
            continue
        d = W.sdir(c, sid)
        post = json.load(open(os.path.join(d, 'post130.json'))) if os.path.exists(os.path.join(d, 'post130.json')) else []
        fin = json.load(open(os.path.join(d, 'finish.json'))) if os.path.exists(os.path.join(d, 'finish.json')) else None
        src = st.get('edit_of', sid)
        e = dict(step=sid, product=st.get('product'), set_products=st.get('set_products'),
                 layer=f'$HD_SCRATCH/fb130/{rf}/{sid}/layer.png', shadow=f'$HD_SCRATCH/fb130/{rf}/{sid}/shadow.png',
                 how=('code recolour ($0): ' + st['recolour']['source']) if st.get('recolour') else
                     (f'nano-banana-2 2K edit {c["ledger_prefix"]}{src}' + (' (shared edit)' if src != sid else '')),
                 prompt_record=None if st.get('recolour') else f'assets/prompts/fb130-wheels-2026-12-20/{c["ledger_prefix"]}{src}.json',
                 refs=c['steps'].get(src, {}).get('refs') if not st.get('recolour') else [st.get('studio_ref')],
                 bbox_px=g.get('bbox_px'), alpha_px=g.get('alpha_px'), shadow_px=g.get('shadow_px'),
                 rnd2_changed_outside=g.get('rnd2_changed_outside'), pasted=g.get('pasted'), pasted_default=g.get('pasted_default'),
                 pixcheck=g.get('pixcheck'), code_fixes=[dict(fix=p['fix'], opts={k: v for k, v in p['opts'].items() if k != 'polys'}) for p in post],
                 refit=st.get('refit'), true_black=bool(st.get('true_black')),
                 finish={k: fin.get(k) for k in ('sharp', 'grain', 'black', 'how') if k in fin} if fin else None,
                 eye=st.get('eye'), atlas=atlas_note(g.get('bbox_px')))
        s = slots.setdefault(st['slot'], dict(default=None, options=[]))
        if st['kind'] == 'default':
            s['default'] = e
        else:
            s['options'].append(e)
    dropped = {k: v.get('dropped') for k, v in c['_dropped'].items()}
    return dict(plate=c['plate'], canvas=c['canvas'], cfg=cfgp.replace(W.SCR, '$HD_SCRATCH'), spend_usd=spend, ledger_rows=sorted(rows),
                dropped_takes=dropped, combos=dict(n=len(gates.get('combos', [])), all_zero=gates.get('combos_all_zero')),
                rnd2_note=c.get('rnd2_note', 'no two wheel zones of this frame overlap (the boxes are disjoint): each option alone covers every combination'),
                slots=slots, open=c.get('open', []), waiting=c.get('waiting', []))


def atlas_note(bb):
    if not bb:
        return None
    w, h = bb[2] - bb[0] + 1, bb[3] - bb[1] + 1
    return f'pack the {w}x{h} bbox crop (layer + its shadow ring, pad 8 px) into the frame\'s existing atlas sheet; offset = bbox origin {bb[0]},{bb[1]}'


def main():
    out = json.load(open(OUT)) if os.path.exists(OUT) else dict(
        id='fb130-wheels', date='2026-12-20', owner_decision='FB130 (docs/studio-rules.md): fill the approved empty rooms, keep producing until the credit ends',
        method=('scripts/render/fb130/wheel_fb130.py (wheel_fb128 with a fresh ledger read before each write and the $78.50 two-ledger stop) + '
                'post130.py (documented code fixes, replayed from the cfg after every cut) + wheel_fb128_finish.py (SHARP/GRAIN/BLACK in code); '
                'refs only our QA-passed studio stills; no SKU photo as input; full-frame edits where a crop edit re-framed'),
        publish='NOT published: HD_PUBLIC=0, no manifest-wheels, layers only in $HD_SCRATCH/fb130/<room>/<frame>/<step>/; review sheets in assets/renders/fb130-wheels-2026-12-20/',
        rooms={})
    for rf in sys.argv[1:]:
        room, frame = rf.split('/')
        out['rooms'].setdefault(room, {})[frame] = frame_entry(rf)
    L = json.load(open(W.MAIN))
    S = json.load(open(W.SWEEP))
    fb = [v for k, v in L['jobs'].items() if k.startswith('FB130-')]
    out['spend'] = dict(fb130_usd=round(sum(v.get('cost_usd', 0) for v in fb if v.get('state') in ('generated', 'sending', 'failed-billed')), 4),
                        calls=len(fb), render_ledger=L['spent_usd'], sweep_ledger=S['spent_usd'], total=round(L['spent_usd'] + S['spent_usd'], 4),
                        stop=78.5, left=round(78.5 - L['spent_usd'] - S['spent_usd'], 4))
    json.dump(out, open(OUT, 'w'), indent=1, ensure_ascii=False)
    print('wrote', OUT, out['spend'])


if __name__ == '__main__':
    main()
