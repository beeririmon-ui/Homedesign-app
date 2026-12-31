"""How far today's picture is from its camera ($0). Projects the plan's lines (corners, sill, counter, shelf, table, bed) and finds the picture's own edge
beside each. python3.12 camcheck.py [room] -> $HD_PREP/cam-<room>-<frame>.jpg (red = camera, green = nearest strong edge) and cam.json (px at 2720 wide).
The offset is across the line. A value near the search limit is a wrong snap: read those by eye."""
import json, os, sys, cv2, numpy as np
from geo2 import Cam
from truth import T, STYLE, S
import sources
L = {
 'master': {'corner': [(-2.3, 17.66, .7), (-2.3, 17.66, 2.2)], 'left table top front': [(-2.1, 18.06, .55), (-1.65, 18.06, .55)], 'right table top front': [(.25, 18.06, .55), (.7, 18.06, .55)], 'right table right side': [(.7, 18.06, .1), (.7, 18.06, .5)],
            'window near jamb': [(-2.3, 19.6, .85), (-2.3, 19.6, 1.9)], 'window far jamb': [(-2.3, 18.1, .85), (-2.3, 18.1, 1.9)], 'sill': [(-2.3, 18.25, .75), (-2.3, 19.5, .75)], 'floor line, bed wall': [(.8, 17.66, 0), (1.7, 17.66, 0)], 'bed foot corner': [(.2, 19.66, .05), (.2, 19.66, .4)]},
 'bath': {'corner': [(6.25, 9.95, .6), (6.25, 9.95, 2.0)], 'window left': [(3.45, 9.95, 1.1), (3.45, 9.95, 1.9)], 'window right': [(4.25, 9.95, 1.1), (4.25, 9.95, 1.9)], 'WC ledge front': [(3.35, 10.15, .95), (4.35, 10.15, .95)],
          'vanity top front': [(5.77, 11.8, .88), (5.77, 12.8, .88)], 'vanity top left end': [(5.8, 11.75, .88), (6.22, 11.75, .88)], 'mirror left': [(6.25, 11.8, 1.2), (6.25, 11.8, 1.9)], 'mirror right': [(6.25, 12.8, 1.2), (6.25, 12.8, 1.9)], 'mirror bottom': [(6.25, 11.85, 1.15), (6.25, 12.75, 1.15)]},
 'kitchen': {'corner': [(7.25, 0, 1.7), (7.25, 0, 2.6)], 'counter front, left': [(6.6, .8, .9), (6.6, 2.05, .9)], 'counter front, right': [(6.6, 3.15, .9), (6.6, 4.1, .9)], 'shelf front, left': [(7.0, .85, 1.55), (7.0, 1.95, 1.55)], 'shelf front, right': [(7.0, 3.25, 1.55), (7.0, 4.1, 1.55)],
             'hood left foot': [(6.75, 2.15, 1.6), (6.75, 2.15, 1.75)], 'hood right foot': [(6.75, 3.05, 1.6), (6.75, 3.05, 1.75)], 'counter foot': [(6.65, 3.15, .08), (6.65, 4.1, .08)], 'window right': [(4.75, 0, .9), (4.75, 0, 2.2)], 'sill': [(3.6, 0, .75), (4.6, 0, .75)],
             'table long edge': [(3.95, 2.075, .75), (5.3, 2.075, .75)], 'table end': [(5.4, 1.3, .75), (5.4, 2.0, .75)], 'bench end': [(5.3, 2.32, .45), (5.3, 2.63, .45)]},
 'living': {'corner': [(-2.3, 0, .9), (-2.3, 0, 2.2)], 'floor line': [(-1.3, 0, 0), (-1.0, 0, 0)], 'door near jamb': [(-2.3, 2.7, .3), (-2.3, 2.7, 1.8)], 'door far jamb': [(-2.3, .9, .4), (-2.3, .9, 1.8)], 'table front': [(-.35, 2.07, .38), (.75, 2.07, .38)], 'table right end': [(.8, 1.42, .38), (.8, 2.02, .38)],
            'prints bottom': [(-.6, 0, 1.06), (1.0, 0, 1.06)], 'beam underside': [(-1.5, .28, 2.8), (1.5, .28, 2.8)]}}
R_ = 75


def snap(g, p, q, r=R_):
    n = 60; t = np.linspace(.04, .96, n)[:, None]; pts = p * (1 - t) + q * t; d = (q - p) / np.hypot(*(q - p)); nr = np.array([-d[1], d[0]])
    if abs(nr[0]) > abs(nr[1]): nr = nr * np.sign(nr[0])
    else: nr = nr * np.sign(nr[1])
    ok = (pts[:, 0] > 6) & (pts[:, 0] < g.shape[1] - 6) & (pts[:, 1] > 6) & (pts[:, 1] < g.shape[0] - 6)
    if ok.mean() < .5: return None
    pts = pts[ok]; o = np.arange(-r, r + 1); best = (0, None)
    prof = lambda dd: cv2.remap(g, (pts[:, None, 0] + o[None] * nr[0] + dd[:, None] * nr[0]).astype(np.float32), (pts[:, None, 1] + o[None] * nr[1] + dd[:, None] * nr[1]).astype(np.float32), 1, borderMode=cv2.BORDER_REPLICATE)
    for k in np.linspace(-14, 14, 15):  # small tilt
        m = cv2.GaussianBlur(prof(np.linspace(-k, k, len(pts))), (5, 1), 0); e = np.abs(np.median(m[:, 4:] - m[:, :-4], 0)); e = e * (1 - .25 * np.abs(o[2:-2]) / r); i = e.argmax()
        if e[i] > best[0]: best = (float(e[i]), int(o[2:-2][i]), k)
    return dict(off=best[1], tilt=round(float(best[2])), strength=round(best[0], 1), at=[p + nr * (best[1] - best[2]), q + nr * (best[1] + best[2])])


def run(rooms):
    out = {}
    for room in rooms:
        for f in T[room]['frames']:
            c = Cam.load(f, STYLE(room)); im = sources.src(f, STYLE(room)); g = cv2.GaussianBlur(cv2.cvtColor(im, 6), (0, 0), 1.5).astype(np.float32); v = (im * .8 + 30).astype(np.uint8); r = {}
            for n, (a, b) in L[room.rsplit('-', 1)[1]].items():
                p, q = np.array(c.px(np.array([a, b], float)))
                if np.isnan([*p, *q]).any(): continue
                s = snap(g, p, q)
                if not s: continue
                r[n] = {k: s[k] for k in ('off', 'tilt', 'strength')}; cv2.line(v, tuple(map(int, p)), tuple(map(int, q)), (0, 0, 255), 3); cv2.line(v, *[tuple(map(int, w)) for w in s['at']], (0, 230, 0), 3)
                x, y = (p + q) / 2; cv2.putText(v, f'{n} {s["off"]}', (int(x) + 8, int(y) - 8), 0, .8, (0, 0, 0), 5); cv2.putText(v, f'{n} {s["off"]}', (int(x) + 8, int(y) - 8), 0, .8, (0, 255, 255), 2)
            out[f'{room} {f}'] = r; cv2.imwrite(S + f'cam-{room}-{f}.jpg', cv2.resize(v, (1360, 765), interpolation=3), [1, 85]); print(room, f, {k: (w['off'], w['strength']) for k, w in r.items()})
    json.dump(out, open(S + 'cam.json', 'w'), indent=1)


if __name__ == '__main__': run(sys.argv[1:] or T)
