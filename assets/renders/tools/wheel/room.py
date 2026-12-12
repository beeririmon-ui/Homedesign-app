"""room.py: load a tour room's current stack (the site's own config in site/tools/tour), compose it exactly as the site's gates do
(finish.compose; FB16 rooms: the house grade on the composite, then the glows), swap a slot's layer, and make frame views.
Read only on the repo.

FB82 (2026-12-13, render-agent): every live tour frame of every style. A key of CFG is a warm-modern room as before; any other key
is a tour config's name, `<config>.<style>` (e.g. `living-room.nordic`, `dining-d2.japandi`): its gate kind decides the compose,
exactly as the site's gate does it (site/tools/tour/gate_stack.py, gate_finish.py, gate_fb16.py): `stack` (the folder's own
compose module, or the site's compose_stack.py; a nested frame `manifest_frame`, a split manifest's `frame_id` rows and
`lights`, `wheel_rows`), `finish` and `fb16` (as before). `python3.12 -I room.py living-room.nordic` prints its gate."""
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
        self.cfg_name = CFG[key] + '.warm-modern' if key in CFG else key
        c = json.load(open(TOUR + self.cfg_name + '.json'))
        self.c = c
        self.style = c.get('style', 'warm-modern')
        self.kind = c.get('gate', {}).get('kind')
        self.frame_key = c.get('frame_id') or c.get('camera')   # the site's FRAME: a wheel's `frame` key
        self.extra_rows = []                                   # FB82: the frame's other rows of a slot (default false, split options)
        if self.kind == 'stack':
            self._init_stack(c)
            return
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
        self.extra_rows = [x for x in m['layers'] if here(x) and x.get('default', True) is False]
        L = m['light'] if isinstance(m['light'], list) else [m['light']]
        self.light_rows = [x for x in L if here(x)]
        self.base_path = os.path.join(self.folder, c.get('plate', 'plate.png')) if self.fb16 else os.path.normpath(os.path.join(self.mdir, m['base']))
        self.frame_box = m['frame_box']
        self.truth = os.path.join(self.folder, c['truth'])

    def _init_stack(self, c):
        """FB82: a `stack` frame, as site/tools/tour/gate_stack.py reads it (and make-tour-room.ts: PLATE, splitFormat, wheel_rows)"""
        import importlib.util
        self.folder = os.path.join(REPO, c['layers'])
        self.man_path = os.path.join(self.folder, c['manifest'])
        self.mdir = os.path.dirname(self.man_path)
        mall = json.load(open(self.man_path))
        m = {**mall, **mall['frames'][c['manifest_frame']]} if c.get('manifest_frame') else mall
        self.m = m
        self.fb16 = False
        self.split = 'light' not in mall and isinstance(mall.get('lights'), list)
        fid = c.get('frame_id') if self.split else None
        self.fid = fid
        pick = dict(c.get('wheel_rows') or {})
        here = lambda x: not x.get('retired') and (not fid or x.get('frame') == fid)
        rows, extra = [], []
        for x in m['layers']:
            if not here(x):
                continue
            if x.get('default', True) is False or (x['slot'] in pick and x['product'] != pick[x['slot']]):
                extra.append(x)
            else:
                rows.append(x)
            for k, f in (x.get('options') or {}).items():          # a split manifest's runner colours (MOCK25)
                if k != x.get('default_option'):
                    extra.append(dict(slot=x['slot'], product=f"{x['product']}-{k}", layer=f, shadow=x.get('shadow'), z=x.get('z'), default=False))
        self.rows, self.extra_rows = rows, extra
        if 'light' not in m:
            L = [x for x in m['lights'] if not fid or x.get('frame') == fid or (not x.get('frame') and any(r['product'] == x.get('product') for r in rows))]
        else:
            L = m['light'] if isinstance(m['light'], list) else [m['light']]
        self.light_rows = L
        self.base_path = os.path.join(self.folder, c.get('plate', 'plate.png'))
        cv = m.get('canvas') or c.get('canvas')
        self.frame_box = m.get('frame_box') or ([0, 0, cv[0], cv[1]] if cv else None)
        self.truth = os.path.join(self.folder, c['truth'])
        mod = c['gate']['module']
        mod = os.path.join(REPO, mod) if mod.startswith('site/') else os.path.join(self.folder, mod)
        spec = importlib.util.spec_from_file_location('stack_compose_' + self.key.replace('.', '_').replace('-', '_'), mod)
        md = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(md)
        self._stack_compose = getattr(md, c['gate'].get('func', 'compose'))
        self.gate_max = c['gate'].get('max', 0)

    def path(self, f):
        if self.kind == 'stack':
            return os.path.join(self.folder, f)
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
        if self.kind == 'stack':      # a row without a shadow darkens nothing (MOCK24); a light's file may be `light` (M0-MC)
            self.layers = [(L, rd(self.path(x['shadow']), 'RGB') if x.get('shadow') else np.full(L.shape[:2] + (3,), 255, np.uint8))
                           for x in self.rows for L in [rd(self.path(x['layer']), 'RGBA')]]
            self.lights = [rd(self.path(x.get('file') or x['light']), 'RGB') for x in self.light_rows]
            if self.frame_box is None:
                self.frame_box = [0, 0, self.base.shape[1], self.base.shape[0]]
            return self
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
        if self.kind == 'stack':
            lays = [(self.rows[i]['slot'], *swap.get(i, l)) for i, l in enumerate(self.layers) if i not in drop]
            lk = [((x.get('lamps') or [x.get('slot') or x.get('product')])[0]) for x in self.light_rows]
            lights = [(lk[i], x) for i, x in ((i, (light_swap or {}).get(i, l)) for i, l in enumerate(self.lights)) if x is not None]
            pre = self._stack_compose(self.base, lays, lights)
            return pre, pre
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
        if self.kind == 'stack':      # gate_stack.py: the folder's own downscale (INTER_AREA) to a smaller truth; within the config's max
            mine = disp if t.shape == disp.shape else cv2.resize(disp, (t.shape[1], t.shape[0]), interpolation=cv2.INTER_AREA)
            d = np.abs(mine.astype(int) - t.astype(int))
            return dict(max=int(d.max()), differing=int((d > 0).sum()), limit=self.gate_max, ok=bool(d.max() <= self.gate_max))
        mine = disp if t.shape == disp.shape else self.frame(disp, (t.shape[1], t.shape[0]))
        d = np.abs(mine.astype(int) - t.astype(int))
        return dict(max=int(d.max()), mean=round(float(d.mean()), 3), p99=float(np.percentile(d, 99)), over8=round(float((d.max(2) > 8).mean()), 5))


if __name__ == '__main__':
    for k in sys.argv[1:]:
        r = Room(k).load()
        pre, disp = r.compose()
        print(k, r.kind, r.fid or r.frame_key, len(r.rows), 'lights', len(r.lights), 'gate', r.gate(disp))
