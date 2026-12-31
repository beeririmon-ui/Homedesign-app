"""Where a product really stands in today's picture ($0): the layer box of the frame's manifest, thrown back into the room through the camera at the
height the truth sheet gives. python3.12 fitpos.py -> $HD_PREP/fit.json and a list of the differences above 5 cm."""
import json, os, re, sys, numpy as np
from geo2 import Cam, R, FR, box
from truth import T, STYLE, S, expand, dims, WALL
os.environ.setdefault('HD_RAW', '1')


def boxes(frame, style):
    j = json.load(open(R + f'site/tools/tour/{FR[frame]}.{style}.json')); f = j.get('fb148') or (j['layers'] + '/' + j['manifest']); m = json.load(open(R + f)); o = {}
    for r in m['layers']:
        if r.get('frame', frame) not in (frame, FR[frame]) or 'bbox_px' not in r: continue
        o.setdefault(r['slot'], {}).setdefault(r['product'], r['bbox_px'])
    return o


def solve(c, b, z, w, d, h):
    """x, y of the foot so that the drawn box has the same bottom and the same middle"""
    x, y = (c.on('z', z, ((b[0] + b[2]) / 2, b[3])) if (b[3] - c.c[1]) * (c.C[2] - z) > 0 else c.C + c.R[2] * 3)[:2]
    for _ in range(30):
        q = box(c, [x, y, z], w, d, h); e = np.array([(q[0] + q[2] - b[0] - b[2]) / 2, q[3] - b[3]]); k = 1 / c.ppm([x, y, z])
        s = c.R[0] * e[0] * k; g = e[1] * k * c.depth([x, y, z]) / max(.15, c.C[2] - z); x -= s[0] * .7; y -= s[1] * .7; n = c.R[2]; x += n[0] * np.clip(g, -.3, .3) * .5; y += n[1] * np.clip(g, -.3, .3) * .5
    return x, y


if __name__ == '__main__':
    out = {}
    for room, r in T.items():
        print('##', room)
        for f in r['frames']:
            try: B = boxes(f, STYLE(room))
            except Exception as e: print(f, repr(e)); continue
            c = Cam.load(f, STYLE(room))
            for slot, card, pos, size, frs, tag in expand(room):
                base = re.sub(r' (\d|L|R|green|rust|cream|pitcher|jar|plates|bowls)$', '', slot); base = {'cushion': 'cushions'}.get(base, base)
                b = B.get(base, {}).get(card)
                if not b or isinstance(pos, dict) or f not in frs: continue
                ds = dims(size, base) or (None,) * 3; w = ds[0] or .12; h = ds[2] or .2; rec = dict(bbox=b, w_m=round((b[2] - b[0]) / c.ppm(pos), 3), h_m=round((b[3] - b[1]) / c.ppm(pos), 3))
                multi = bool(re.search(r' (\d|L|R|pitcher|jar)$', slot)); rec['group'] = multi
                if WALL.search(base) or 'pendant' in base: p = c.on('x' if pos[0] > 5.7 else 'y', pos[0] if pos[0] > 5.7 else pos[1], ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)); rec['drawn'] = [round(float(v), 2) for v in p]
                elif not multi:
                    if base in ('vanity-tray', 'cutting-boards', 'hand-towel', 'tea-towel'): continue
                    x, y = solve(c, b, pos[2], w, ds[1], h); rec['drawn'] = [round(float(x), 2), round(float(y), 2), pos[2]]
                out[f'{room} {f} {slot}'] = rec
                d = rec.get('drawn'); e = d and max(abs(np.subtract(d, pos)))
                if d is None or e > .05: print(f'  {f} {"*" if f in r["source"][:12] else " "} {slot[:24]:24} sheet {pos} drawn {d} box {b} = {rec["w_m"]:.2f}x{rec["h_m"]:.2f} m, card {size}')
    json.dump(out, open(S + 'fit.json', 'w'), indent=1)
