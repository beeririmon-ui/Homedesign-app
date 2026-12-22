"""handoff_mc.py: writes the modern_country_master section of status/fb130-wheels.json from the frame cfgs, cuts and gates
(only that key is replaced; the file is re-read right before the write). usage: HD_SCRATCH=... python3 handoff_mc.py MB0 [MB1]"""
from __future__ import annotations

import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import wheel_fb128 as W  # noqa: E402

SCR = os.environ['HD_SCRATCH']
BASE = os.path.join(SCR, 'fb130/master-mc')
OUT = os.path.join(W.REPO, 'status/fb130-wheels.json')
EXTRA = os.path.join(HERE, 'handoff_extra.json')   # waiting list, notes, spend: kept by hand next to this tool


def frame_block(fr):
    c = W.load_cfg(os.path.join(BASE, fr, 'cfg.json'))
    gates = json.load(open(os.path.join(c['_dir'], 'gates.json'))) if os.path.exists(os.path.join(c['_dir'], 'gates.json')) else {}
    steps = {}
    for sid, st in c['steps'].items():
        d = W.sdir(c, sid)
        if not os.path.exists(os.path.join(d, 'layer.png')):
            continue
        L, S = W.lay(c, sid)
        sup = (L[..., 3] > 0) | (S < 255)
        ys, xs = np.nonzero(sup)
        x0, y0 = max(int(xs.min()) - 8, 0), max(int(ys.min()) - 8, 0)
        x1, y1 = min(int(xs.max()) + 9, c['canvas'][0]), min(int(ys.max()) + 9, c['canvas'][1])
        cj = json.load(open(os.path.join(d, 'cut.json')))
        fin = json.load(open(os.path.join(d, 'finish.json'))) if os.path.exists(os.path.join(d, 'finish.json')) else None
        g = (gates.get('steps') or {}).get(sid, {})
        src = st.get('edit_of', sid)
        steps[sid] = dict(
            kind=st['kind'], slot=st['slot'], product=st.get('product'), edit_of=st.get('edit_of'),
            ledger_id=c['ledger_prefix'] + src, prompt_record=f"assets/prompts/fb130-wheels-2026-12-20/{c['ledger_prefix'] + src}.json",
            refs=c['steps'][src].get('refs'),
            atlas=dict(bbox_px=[x0, y0, x1, y1], offset_px=[x0, y0], pad_px=8, size_px=[x1 - x0, y1 - y0],
                       note='crop of layer.png and shadow.png (and light.png if any) to this box; the offset is where the crop sits on the 2720x1530 canvas'),
            alpha_px=cj.get('alpha_px'), shadow_px=cj.get('shadow_px'), alpha_bbox_px=cj.get('bbox_px'),
            size=st.get('size_note'), code_fixes=[dict(fix=n, why=J.get('why')) for n, J in st.get('post130', [])],
            finish={k: fin.get(k) for k in ('before', 'after')} if isinstance(fin, dict) else None,
            rnd2_changed_outside=g.get('rnd2_changed_outside'), pasted=g.get('pasted'), pixcheck=g.get('pixcheck'),
            scratch=f"$HD_SCRATCH/fb130/master-mc/{fr}/{sid}/" + '{layer,shadow}.png')
    return dict(cfg=f'$HD_SCRATCH/fb130/master-mc/{fr}/cfg.json (built by scripts/render/fb130_mc/mk_{fr.lower()}.py)',
                plate=c['plate'], z_order=[k for k in W.order(c) if k in steps],
                combos=gates.get('combos'), combos_all_zero=gates.get('combos_all_zero'),
                sheet=f'assets/renders/fb130-wheels-2026-12-20/sheet-modern-country-master-{fr}.jpg', steps=steps)


def main():
    block = dict(json.load(open(EXTRA)) if os.path.exists(EXTRA) else {})
    block['frames'] = {fr: frame_block(fr) for fr in sys.argv[1:]}
    tot = W.ledgers_total()
    block.setdefault('spend', {})['ledgers_total_now'] = tot
    d = json.load(open(OUT))          # fresh read: only our key changes
    d['modern_country_master'] = block
    json.dump(d, open(OUT, 'w'), indent=1, ensure_ascii=False)
    print('handoff written', list(block['frames']), 'ledgers', tot)


if __name__ == '__main__':
    main()
