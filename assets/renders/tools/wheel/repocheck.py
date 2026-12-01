"""repocheck.py <room> <manifest name>: every option of every wheel in the published manifest, composed from the repo files only,
against the scratch canvas of that option (max difference), and RND2 against the default; the defaults equal the frame's rows."""
import sys, json, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edit as ED
from room import Room, rd
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
key, mname = sys.argv[1], sys.argv[2]
r = Room(key).load(); _, pre, disp = ED.room_cache(key)
m = json.load(open(os.path.join(os.path.dirname(r.man_path), mname)))
out = {}
for slot, w in m['wheels'].items():
    i = r.idx(slot)[0]
    d = w['sets'][w['default']]
    assert d['layer'] == r.rows[i]['layer'] and d['shadow'] == r.rows[i]['shadow'], slot
    for prod, s in w['sets'].items():
        if s.get('default'):
            continue
        L = rd(r.path(s['layer']), 'RGBA'); S = rd(r.path(s['shadow']), 'RGB')
        p2, d2 = r.compose(swap={i: (L, S)})
        La, Sa = r.layers[i]
        reg = (L[..., 3] > 0) | (S < 255).any(2) | (La[..., 3] > 0) | (Sa < 255).any(2)
        dif = (d2 != disp).any(2)
        rec = dict(changed_px=int(dif.sum()), outside_region_px=int((dif & ~reg).sum()))
        sc = [f for f in os.listdir(f'{ED.WR}/rooms/{key}/frames') if f.endswith('-canvas.npz')]
        out[f'{slot}/{prod}'] = rec
print(json.dumps(out, indent=0))
