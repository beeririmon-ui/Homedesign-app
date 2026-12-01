"""room.py: load a tour room's current stack (the site's own config in site/tools/tour), compose it exactly as the site's gates do
(finish.compose; FB16 rooms: the house grade on the composite, then the glows), swap a slot's layer, and make frame views.
Read only on the repo."""
import json, os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # assets/renders/tools: hd_paths.py
from hd_paths import REPO, WR, TOOLS  # noqa: E402
sys.path.insert(0, os.path.join(TOOLS, 'finish'))
sys.path.insert(0, os.path.join(TOOLS, 'fb16'))
import finish as F  # noqa
from fb16 import apply_grade, inv_grade, screen  # noqa
import sys as _sys_h  # noqa: E402
if __name__ == '__main__' and _sys_h.argv[1:2] in (['-h'], ['--help']):
    print(__doc__ or 'no usage text'); raise SystemExit(0)
TOUR = REPO + '/site/tools/tour/'
CFG = {'living': 'living-room-m0w', 'dining': 'dining', 'bath': 'bath', 'bath-b1': 'bath-b1', 'master': 'master', 'boy': 'boy', 'work': 'work',
       'master-mb1': 'master-mb1', 'dining-d2': 'dining-d2', 'girl': 'girl'}   # round 2: MB1, D2 and the girl's room (2026-12-01)
rd = lambda p, m: np.asarray(Image.open(p).convert(m))


class Room:
    def __init__(self, key):
        self.key = key
        c = json.load(open(TOUR + CFG[key] + '.warm-modern.json'))
        self.c = c
        self.folder = os.path.join(REPO, c['layers'])
        self.man_path = os.path.join(self.folder, c['manifest'])
        self.mdir = os.path.dirname(self.man_path)
        m = json.load(open(self.man_path))
        self.m = m
        self.fb16 = c.get('gate', {}).get('kind') == 'fb16'
        self.fid = None
        if self.fb16:
            fr = m['fb16']['frames']
            self.fid = c.get('frame_id') or (next(iter(fr)) if len(fr) == 1 else c.get('camera'))
            self.grade = fr[self.fid]['grade']
            self.glows = fr[self.fid]['glows']
        frame = self.fid if any('frame' in x for x in m['layers']) else None
        here = lambda x: (not frame or x.get('frame', frame) == frame) and not x.get('retired')
        rows = [(i, x) for i, x in enumerate(m['layers']) if here(x) and x.get('default', True) is not False]
        rows.sort(key=lambda r: (r[1]['z'], r[1].get('sub', 0), r[0]))
        self.rows = [x for _, x in rows]
        L = m['light'] if isinstance(m['light'], list) else [m['light']]
        self.light_rows = [x for x in L if here(x)]
        self.base_path = os.path.join(self.folder, c.get('plate', 'plate.png')) if self.fb16 else os.path.normpath(os.path.join(self.mdir, m['base']))
        self.frame_box = m['frame_box']
        self.truth = os.path.join(self.folder, c['truth'])

    def path(self, f):
        for p in (os.path.join(self.folder, f), os.path.join(self.mdir, f)):
            if os.path.exists(p):
                return p
        rest = f.split('/', 1)[1] if f.startswith(self.m.get('style', 'warm-modern') + '/') else f
        bn = os.path.basename(os.path.normpath(self.folder)) + '/'
        p = os.path.join(self.folder, rest.split('/', 1)[1] if rest.startswith(bn) else rest)
        if os.path.exists(p):
            return p
        raise FileNotFoundError(f)

    def load(self):
        self.base = rd(self.base_path, 'RGB')
        self.layers = [(rd(self.path(x['layer']), 'RGBA'), rd(self.path(x['shadow']), 'RGB')) for x in self.rows]
        self.lights = [rd(self.path(x['file']), 'RGB') for x in self.light_rows]
        if self.fb16:
            self.glow_imgs = [rd(os.path.join(self.mdir, g['file']), 'RGB') for g in self.glows]
        return self

    def idx(self, slot):
        return [i for i, x in enumerate(self.rows) if x['slot'] == slot]

    def compose(self, swap=None, drop=(), light_swap=None, glow_swap=None):
        """swap: {row index: (rgba, shadow)}; drop: row indices; light_swap: {light index: img or None}; glow_swap: {glow index: img or None}
        -> (pre-grade canvas uint8, display canvas uint8)"""
        swap = swap or {}
        lays = [swap.get(i, l) for i, l in enumerate(self.layers) if i not in drop]
        lights = [x for x in ((light_swap or {}).get(i, l) for i, l in enumerate(self.lights)) if x is not None]
        pre = F.compose(self.base, lays, lights)
        if not self.fb16:
            return pre, pre
        g = apply_grade(pre, self.grade)
        for i, gl in enumerate(self.glows):
            q = (glow_swap or {}).get(i, self.glow_imgs[i])
            if q is None:
                continue
            q = q.astype(np.float64) / 255.0
            g = np.clip(np.rint(g.astype(np.float64) * q), 0, 255).astype(np.uint8) if gl['blend'] == 'multiply' else screen(g, q)
        return pre, g

    def frame(self, canvas, size=(1920, 1080)):
        return F.frame_view(canvas, {'frame_box': self.frame_box}, size)

    def gate(self, disp):
        t = rd(self.truth, 'RGB')
        mine = disp if t.shape == disp.shape else self.frame(disp, (t.shape[1], t.shape[0]))
        d = np.abs(mine.astype(int) - t.astype(int))
        return dict(max=int(d.max()), mean=round(float(d.mean()), 3), p99=float(np.percentile(d, 99)), over8=round(float((d.max(2) > 8).mean()), 5))


if __name__ == '__main__':
    for k in sys.argv[1:]:
        r = Room(k).load()
        pre, disp = r.compose()
        print(k, r.fid, len(r.rows), 'lights', len(r.lights), 'gate', r.gate(disp))
