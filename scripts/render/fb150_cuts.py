"""fb150_cuts.py <file.json> ($0): a list of hand cuts in one process (one heavy process at a time on the machine).
file: [[frame-dir, step, {c148 json}], ...]; "circle": [x, y, r] or a list of them, and "boxp": [x0, y0, x1, y1], are written as polygons;
"h": wanted height in px, or "w": wanted width: the scale to the card size is measured on the first cut and applied in a second one."""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fb148_cut as FC  # noqa: E402

for n, sid, o in json.load(open(sys.argv[1])):
    o = dict(o)
    h, w = o.pop('h', None), o.pop('w', None)
    if 'circle' in o:
        cs = o.pop('circle')
        cs = cs if isinstance(cs[0], list) else [cs]
        o['poly'] = [[[round(x + r * math.cos(t / 24 * math.pi)), round(y + (c[3] if len(c) > 3 else r) * math.sin(t / 24 * math.pi))] for t in range(48)] for c in cs for x, y, r in [c[:3]]]
    if 'parts' in o:         # polygons, plus strokes {"s": [[x, y], ..], "w": width} (rods, cords) and ellipses {"e": [x, y, rx, ry]}
        P = []
        for q in o.pop('parts'):
            if isinstance(q, dict) and 'e' in q:
                x, y, rx, ry = q['e']
                P.append([[round(x + rx * math.cos(t / 24 * math.pi)), round(y + ry * math.sin(t / 24 * math.pi))] for t in range(48)])
            elif isinstance(q, dict):
                r = q['w'] / 2
                for (xa, ya), (xb, yb) in zip(q['s'], q['s'][1:]):
                    a = math.atan2(yb - ya, xb - xa)
                    dx, dy = -math.sin(a) * r, math.cos(a) * r
                    P.append([[round(xa + dx), round(ya + dy)], [round(xb + dx), round(yb + dy)], [round(xb - dx), round(yb - dy)], [round(xa - dx), round(ya - dy)]])
                for x, y in q['s']:
                    P.append([[round(x + r * math.cos(t / 6 * math.pi)), round(y + r * math.sin(t / 6 * math.pi))] for t in range(12)])
            else:
                P.append(q)
        o['poly'] = P
    o.setdefault('auto_box', None)
    if 'poly' in o:
        o.setdefault('box', None)
    if h or w:
        o['scale'] = None
        mv, o['move'] = o.get('move'), None
        r = FC.cut(FC.load(n, sid, o), sid)
        b = r['bbox_px']
        k = min(1.0, h / (b[3] - b[1]) if h else w / (b[2] - b[0]))
        o.update(scale=round(k, 3) if k < .97 else None, move=mv)
    try:
        FC.cut(FC.load(n, sid, o), sid)
    except Exception as e:  # noqa: BLE001
        print('CUT FAIL', n, sid, type(e).__name__, e)
