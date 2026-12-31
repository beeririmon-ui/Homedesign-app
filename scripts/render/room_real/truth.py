"""The truth sheet run through the cameras ($0). python3.12 truth.py check -> $HD_PREP/truth.json: every item of every room, per frame its pixel
box, size and pixels per metre; claims that fail (outside the frame, off its surface, two things in one place). python3.12 truth.py draw <room> [frame ...]
-> overlay of every item on today's picture. `FIX` holds the corrections found in the prep round; HD_RAW=1 reads the sheet as the designer wrote it."""
import json, os, re, sys
import numpy as np
from geo2 import Cam, R, box, quad
S = os.environ.get('HD_PREP', '/tmp/claude-0/s/413234451779/scratchpad/prep') + '/'
T = json.load(open(R + 'docs/briefs/two-view-truth-2026-12-31.json'))['rooms']
FIXF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'truth_fix.json')
FIX = json.load(open(FIXF)) if os.path.exists(FIXF) and not os.environ.get('HD_RAW') else {}
STYLE = lambda room: room.rsplit('-', 1)[0]
# how a thing is placed: up = stands on pos (round unless a depth is known); wy / wx = flat on a wall, pos = centre; hang = pos is the bottom; flat = lies on pos
WALL = re.compile('sconce|framed-art|wall-decor|towel-ring'); FLAT = re.compile('tray|mat$|runner|rug'); SOFT = re.compile('bedding|throw|cover|curtain|towels|bench-pad|hand-towel|tea-towel|pillow|cushion')
DEP = {'magazine-holder': .22, 'pillowcases': .22, 'cushion': .14, 'cushion green': .14, 'cushion rust': .16, 'cushion cream': .16, 'cutting-boards': .04, 'framed-art': .03, 'hand-towel': .05, 'tea-towel': .04}


def dims(s, slot):
    """metres (w, d or None, h) from the designer's size text; missing numbers become None"""
    if not s: return None
    m = re.search(r'd (\d+) h (\d+)', s)
    if m: return int(m[1]) / 100, None, int(m[2]) / 100
    m = re.search(r'([\d.?]+)x([\d.?]+)(?:x([\d.?]+))?', s)
    if not m:
        m = re.search(r'h (\d+)', s); return (.4, None, int(m[1]) / 100) if m else None
    v = [None if q in (None, '?') else float(q) / 100 for q in m.groups()]
    if v[2] is not None or s.count('x') > 1 and '?' in s: return v[0], v[1], v[2] or .02
    if re.search('tray|mat$|rug|runner', slot): return v[0], v[1], .02
    return v[0], DEP.get(slot), v[1]


def expand(room):
    """[(name, card, points or None, size, frames, tag, flat?)] one row per piece"""
    for i in T[room]['items'] + FIX.get(room, {}).get('add', []):
        slot, card, pos, size, frames, tag, note = i; f = FIX.get(room, {}).get('items', {}).get(slot, {})
        pos = f.get('pos', pos); size = f.get('size', size); frames = f.get('frames', frames)
        if isinstance(pos, dict): yield slot, card, pos, size, frames, tag; continue
        ps = pos if isinstance(pos[0], list) else [pos]
        for n, p in enumerate(ps): yield (slot + (f' {n + 1}' if len(ps) > 1 else ''), card, p, size, frames, tag)


def place(c, slot, pos, size):
    """pixel polygon or box and px per metre"""
    d = dims(size, re.sub(r' \d$', '', slot)); base = re.sub(r' (\d|L|R)$', '', slot); room_ = 'living' if 'living' in c.name else ''
    if base == 'throw' and room_: pos = dict(x=[1.05, 1.4], y=[.1, .95])
    if isinstance(pos, dict):
        g = lambda k, z: [z, z] if k not in pos else pos[k] if isinstance(pos[k], list) and len(pos[k]) == 2 else [pos[k]] * 2 if not isinstance(pos[k], list) else [min(pos[k]), max(pos[k])]
        x, y = g('x', 0), g('y', 0); z = pos.get('z') or ([.001, .001] if re.search('rug|runner', slot) else [pos.get('bottom', 0), pos.get('rod_z', pos.get('top', 2.6))])
        if slot == 'throw': z = [.56, .62]
        if slot == 'framed-art': y = [0, 0]
        if slot == 'throw' and room_ == 'living': y, z = [.1, .9], [.3, .8]
        if slot == 'sofa-cover': y, z = [.1, .95], [.44, .8]
        q = c.px(np.array([[a, b, e] for a in x for b in y for e in z], float)); m = [np.mean(x), np.mean(y), np.mean(z)]
        return dict(box=[float(np.nanmin(q[:, 0])), float(np.nanmin(q[:, 1])), float(np.nanmax(q[:, 0])), float(np.nanmax(q[:, 1]))], ppm=c.ppm(m), depth=c.depth(m))
    w, dp, h = d if d else (.12, None, .2); w = w or (h or .2) * .55; h = h or w * .5; x, y, z = pos
    if WALL.search(base): ax = 'x' if x > 5.7 else 'y'; q = quad(c, pos, w, h, ax); b = [*q.min(0), *q.max(0)]
    elif base in ('bath-mat', 'table-runner'):
        if base == 'bath-mat': w, dp = min(w, dp), max(w, dp)
        elif 'dining' in c.name: w, dp = max(w, dp), min(w, dp)
        q = quad(c, pos, w, dp, 'z'); b = [*q.min(0), *q.max(0)]
    elif base in ('hand-towel', 'cutting-boards'): b = box(c, [x, y, z], .05, w, h)
    elif base == 'tea-towel': b = box(c, [x, y, z - h * .5], .04, w / 2, h * .5)
    elif base == 'bedding': b = box(c, [x, 18.75, .5], 1.9, 1.9, .1)
    elif base == 'bench-pad': b = box(c, pos, w, dp, h)
    elif base == 'bath-towels': b = box(c, pos, .12, .36, .8)
    elif 'curtain' in base: b = box(c, pos, .1, .25, h)
    elif 'nightstand-tray' in base or base in ('tray', 'bowl') or 'vanity-tray' in base: b = box(c, pos, w if 'vanity' not in base else dp, dp if 'vanity' not in base else w, h)
    else: b = box(c, pos, w, dp, h)
    return dict(box=[float(v) for v in b], ppm=c.ppm(pos), depth=c.depth(pos), known=bool(d and dims(size, base)[0] and dims(size, base)[2]))


# surfaces: name -> (x0, x1, y0, y1, z); a small thing standing at that height must have its whole foot on it
def surfaces(room):
    if 'master' in room: return {'left table': (-2.10, -1.65, 17.66, 18.06, .55), 'right table': (.25, .70, 17.66, 18.06, .55), 'sill': (-2.62, -2.28, 18.10, 19.60, .75), **({'ledge': (-2.3, 3.1, 17.66, 17.86, 1.10)} if room.startswith('med') else {})}
    if 'bath' in room: return {'vanity': (5.77, 6.25, 11.75, 12.85, .88), **({'niche': (5.5, 6.05, 9.8, 9.95, .87)} if room.startswith('med') else {'niche': (6.25, 6.35, 10.3, 10.9, 1.05)} if room.startswith('mod') else {}), 'window sill': (3.45, 4.25, 9.75, 9.95, 1.0), 'WC ledge': (3.3, 4.4, 9.95, 10.15, .95), **({'bench': (5.2, 6.25, 9.95, 10.35, .45)} if room.startswith('boho') else {})}
    if 'kitchen' in room: return {'table': (3.8, 5.4, 1.225, 2.075, .75) if 'boho' not in room else ('round', 4.5, 1.65, .8, .75), 'counter': (6.60, 7.25, 0, 4.2, .90), 'shelf 1': (7.0, 7.25, .75, 2.05, 1.6), 'shelf 2': (7.0, 7.25, 3.15, 4.2, 1.6)}
    return {'table': (-.4, .8, 1.37, 2.07, .38)}


BED = [(-1.72, .32, 17.72, 19.75, 0, .57)]
BLOCK = {'mediterranean-master': BED, 'nordic-master': BED, 'japandi-master': [(-1.75, .35, 17.72, 19.81, 0, .52)], 'boho-living': [(-.4, .8, 1.37, 2.07, .33, .38)],
         'mediterranean-kitchen': [(6.75, 7.25, 2.15, 3.05, 1.55, 3), (3.8, 5.4, 1.225, 2.075, .70, .75), (3.9, 5.3, 2.3, 2.65, 0, .5)], 'boho-kitchen': [(6.75, 7.25, 2.15, 3.05, 1.55, 3), (6.6, 7.25, 2.15, 2.3, .9, 1.6), (6.6, 7.25, 2.9, 3.05, .9, 1.6), (3.7, 5.3, 1.3, 2.0, .68, .75), (3.9, 5.3, 2.3, 2.67, 0, .45)],
         'modern-country-kitchen': [(6.75, 7.25, 2.15, 3.05, 1.55, 3), (3.8, 5.4, 1.225, 2.075, .70, .75), (3.9, 5.3, 2.3, 2.65, 0, .5)],
         'mediterranean-bath': [(5.77, 6.25, 11.75, 12.85, 0, .88), (5.55, 6.15, 11.13, 11.17, 0, 1.95)], 'boho-bath': [(5.77, 6.25, 11.75, 12.85, .8, .88), (5.17, 5.23, 10.35, 10.85, 0, 2.12)], 'modern-country-bath': [(5.77, 6.25, 11.75, 12.85, .7, .88), (5.17, 5.23, 10.55, 11.1, 0, 2.05)]}


def hidden(c, room, pos, d):
    """share of the thing that fixed furniture, the chimney or the curtain hides from this camera (rough: boxes)"""
    w, dp, h = (d[0] or .12), (d[1] or d[0] or .12), (d[2] or .2); n = []
    for i in (-.4, 0, .4):
        for j in (-.4, 0, .4):
            for k in (.1, .5, .9):
                p = np.array(pos, float) + [i * w, j * dp, k * h]; r = p - c.C; hit = False
                for b in BLOCK.get(room, []):
                    if b[0] <= pos[0] <= b[1] and b[2] <= pos[1] <= b[3] and b[4] - .02 <= pos[2] <= b[5] + .06: continue
                    lo, hi = np.array(b[::2]), np.array(b[1::2]); t = np.sort(np.array([(lo - c.C) / np.where(abs(r) < 1e-9, 1e-9, r), (hi - c.C) / np.where(abs(r) < 1e-9, 1e-9, r)]), 0); a, z = t[0].max(), t[1].min(); hit |= a < z and z > 0 and a < .985
                n.append(hit)
    return float(np.mean(n))


def check():
    out = {}
    for room, r in T.items():
        rows = []; feet = []
        for slot, card, pos, size, frames, tag in expand(room):
            e = dict(slot=slot, card=card, pos=pos, size=size, tag=tag, claimed=frames, views={}, flags=[])
            for f in r['frames']:
                c = Cam.load(f, STYLE(room)); v = place(c, slot, pos, size); x0, y0, x1, y1 = v['box']
                a = max(0, min(x1, c.W) - max(x0, 0)) * max(0, min(y1, c.H) - max(y0, 0)) / max(1, (x1 - x0) * (y1 - y0)) if v['depth'] > .2 else 0
                v['seen'] = round(a, 2); e['views'][f] = {k: ([round(q) for q in w] if k == 'box' else round(w, 2) if isinstance(w, float) else w) for k, w in v.items()}
                if isinstance(pos, list) and a > .2 and not WALL.search(slot) and not SOFT.search(slot):
                    hd = hidden(c, room, pos, dims(size, slot) or (None,) * 3); e['views'][f]['hidden'] = round(hd, 2)
                    if hd > .2: e['flags'].append(f'{f}: about {round(hd * 100)}% hidden behind furniture')
                if f in frames and a < .98: e['flags'].append(f'{f}: {round(a * 100)}% in the frame')
                if f not in frames and a > .25: e['flags'].append(f'{f}: not listed, but {round(a * 100)}% falls in the frame')
            if isinstance(pos, list):
                d = dims(size, re.sub(r' \d$', '', slot)); base = re.sub(r' (\d|L|R)$', '', slot); w = d and d[0]; dp = d and (d[1] or d[0])
                if w and not WALL.search(base) and not SOFT.search(base) and 'pendant' not in base and 'mat' not in base:
                    if base in ('vanity-tray', 'cutting-boards'): w, dp = dp if base != 'cutting-boards' else .04, w
                    if base == 'table-runner': continue
                    x, y, z = pos; near = [(k, s) for k, s in surfaces(room).items() if abs(s[-1] - z) < .035]
                    if near:
                        def over(s):
                            if s[0] == 'round': return max(0, np.hypot(x - s[1], y - s[2]) + max(w, dp) / 2 - s[3])
                            return max(0, s[0] - (x - w / 2), x + w / 2 - s[1], s[2] - (y - dp / 2), y + dp / 2 - s[3])
                        k, s = min(near, key=lambda t: over(t[1])); o = over(s); e['on'] = k
                        if o > .012: e['flags'].append(f'foot passes the edge of the {k} by {o * 100:.0f} cm')
                    feet.append((slot, x, y, z, w, dp, d[1] is None, d[2] or .1, e))
            rows.append(e)
        for i, a in enumerate(feet):
            for b in feet[i + 1:]:
                if 'floor-lamp' in a[0] + b[0] and abs(a[1] - b[1]) > .26: continue  # the shade is above; the foot is 26 cm
                if a[3] >= b[3] + b[7] or b[3] >= a[3] + a[7]: continue
                tr = [t for t in (a, b) if 'tray' in t[0]]
                if len(tr) == 1: continue
                if a[6] and b[6]: g = np.hypot(a[1] - b[1], a[2] - b[2]) - (a[4] + b[4]) / 2
                else: g = max(abs(a[1] - b[1]) - (a[4] + b[4]) / 2, abs(a[2] - b[2]) - (a[5] + b[5]) / 2)
                if g < -.004: a[8]['flags'].append(f'runs into {b[0]} by {-g * 100:.1f} cm')
        out[room] = rows
    json.dump(out, open(S + ('truth-raw.json' if os.environ.get('HD_RAW') else 'truth.json'), 'w'), indent=1); return out


def draw(room, frames=None, out=None):
    import cv2, sources
    for f in frames or T[room]['frames']:
        i = sources.src(f, STYLE(room)); c = Cam.load(f, STYLE(room)); i = (i * .72 + 40).astype(np.uint8)
        for n, (slot, card, pos, size, frs, tag) in enumerate(expand(room)):
            v = place(c, slot, pos, size)
            if v['depth'] < .2 or f not in frs: continue
            col = [(0, 0, 255), (0, 220, 0), (255, 90, 0), (0, 200, 255), (255, 0, 255), (255, 220, 0)][n % 6]; x0, y0, x1, y1 = map(int, v['box'])
            cv2.rectangle(i, (x0, y0), (x1, y1), col, 4); cv2.putText(i, slot[:18], (max(4, x0), max(24, y0 - 6)), 0, .8, (0, 0, 0), 6); cv2.putText(i, slot[:18], (max(4, x0), max(24, y0 - 6)), 0, .8, col, 2)
        p = S + f'ov-{room}-{f}.jpg'; cv2.imwrite(p, cv2.resize(i, (1700, 956), interpolation=3), [1, 85]); print(p)


if __name__ == '__main__':
    if sys.argv[1] == 'check':
        for k, rows in check().items():
            print('##', k)
            for e in rows:
                if e['flags']: print('  ', e['slot'], e['pos'], '|', '; '.join(e['flags']))
    elif sys.argv[2] == 'all': [draw(k) for k in T]
    else: draw(sys.argv[2], sys.argv[3:] or None)
