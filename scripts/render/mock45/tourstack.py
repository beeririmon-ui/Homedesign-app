"""tourstack.py (MOCK45, $0, code only): the layer stack of every frame the tour reads, from site/tools/tour/*.json
(read-only), in one shape for the edge scan, the fixes and RND2.

A tour config names a render folder (`layers`), its manifest (`manifest`, with `manifest_frame` for a shared D1/D2 file),
its wheel manifests (`wheel_manifest`, `wheel_manifests`) and the plate. Every format the site reads is walked:
  - default rows: the manifest's `layers` (default not false, not retired)
  - options: `wheels` {slot: {sets | options}} (a set may carry `rows`), a file that is itself a list wheel
    ({slot, default, options: [{set, layer, shadow}]}), `<key>.wheel` specs, and a row's own `options` {colour: layer}
  - lights: `light` / `lights` rows ({file} or {light}), screen x (1 - every alpha)
Paths resolve against the folder, the manifest's folder, their parents, then the repo. This is a superset of what the
page shows (a wheel a config leaves out is still scanned); the FB16 grade and glows are not applied (the scan compares
the layer with its own surroundings, so a global grade does not change a verdict).

The compose is the manifests' formula: plate (LANCZOS to the canvas), per row in z order shadow multiply then the layer
straight alpha, lights screen x (1 - every alpha).
"""
from __future__ import annotations

import glob
import itertools
import json
import os

import cv2
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TOUR = os.path.join(REPO, 'site/tools/tour')
WHITE = '__white__'   # a row without a shadow file
ROLLBACK = {'living-room.warm-modern.json'}   # frames.json: the phase 2 living room is the rollback (make-tour.ts), not shown


def tour_configs():
    """the tour files make-tour-rooms.ts builds: frames.json's (the tour style) and every <frame>.<style>.json of a menu style"""
    idx = json.load(open(os.path.join(TOUR, 'frames.json')))
    menu = json.load(open(os.path.join(TOUR, 'styles.json')))
    out = [f"{idx['living_room']}.{idx['style']}.json"] + [f"{f}.{idx['style']}.json" for r in idx['rooms'] for f in r['frames']]
    for p in sorted(glob.glob(os.path.join(TOUR, '*.*.json'))):
        n = os.path.basename(p)
        parts = n[:-5].split('.')
        if len(parts) == 2 and parts[1] != idx['style'] and parts[1] in menu['order'] and n not in ROLLBACK:
            out.append(n)
    return [n for n in dict.fromkeys(out) if os.path.exists(os.path.join(TOUR, n))]


def _res(bases, rel):
    if not rel or not isinstance(rel, str):
        return None
    if os.path.isabs(rel):
        return rel if os.path.exists(rel) else None
    for b in bases:
        p = os.path.normpath(os.path.join(b, rel))
        if os.path.exists(p):
            return p
    return None


class Stack:
    def __init__(self, cfg_name):
        self.cfg_name = cfg_name
        self.c = json.load(open(os.path.join(TOUR, cfg_name)))
        c = self.c
        if 'layers' in c:
            self.dir = os.path.join(REPO, c['layers'])
            mp = os.path.join(self.dir, c['manifest'])
        else:
            mp = os.path.join(REPO, c['manifest'])
            self.dir = os.path.dirname(mp)
        self.mp = mp
        m = json.load(open(mp))
        mf = c.get('manifest_frame')
        if mf:
            m = {**m, **m['frames'][mf]}
        self.m = m
        # MOCK45 T1: a config's `frame_id` (the site's split-manifest adapter, make-tour-room.ts inFrame) keeps only the
        # rows, lights and wheel sets whose `frame` is that frame (exactly); a light without a frame is the frame's whose row
        # draws its lamp (the split format)
        self.fid = c.get('frame_id') if not mf else None
        self.frame = mf or self.fid or m.get('frame')
        md = os.path.dirname(mp)
        self.bases = [self.dir, md, os.path.dirname(self.dir), os.path.dirname(md), os.path.dirname(os.path.dirname(self.dir)), REPO]
        pl = _res([self.dir, md, REPO], c.get('plate')) or _res([REPO, self.dir], m.get('plate'))
        if not pl:
            raise SystemExit(f'{cfg_name}: no plate')
        self.plate_path = pl
        im = cv2.imread(pl)
        W, H = m.get('canvas') or c.get('canvas') or (im.shape[1], im.shape[0])
        self.canvas = (int(W), int(H))
        self.plate = im if (im.shape[1], im.shape[0]) == self.canvas else cv2.resize(im, self.canvas, interpolation=cv2.INTER_LANCZOS4)
        self.cache, self.override = {}, {}
        self.missing = []
        self.shadow_paths = set()
        # default rows
        self.rows = []
        for r in m.get('layers', []):
            if not isinstance(r, dict) or not r.get('layer') or r.get('retired') or r.get('default') is False:
                continue
            if mf and r.get('frame') and not self._same_frame(r['frame']):
                continue
            if self.fid and r.get('frame') != self.fid:
                continue
            L, S = self.res(r['layer']), self.res(r.get('shadow'))
            if not L:
                self.missing.append(r['layer'])
                continue
            self.rows.append(dict(slot=r['slot'], z=float(r.get('z', 0)), layer=L, shadow=S, product=r.get('product')))
            if S:
                self.shadow_paths.add(S)
        self.rows.sort(key=lambda r: r['z'])
        self.zof = {}
        for r in self.rows:
            self.zof.setdefault(r['slot'], r['z'])
        # wheels: slot -> {default: key, z, sets: {key: [rows]}}
        self.wheels = {}
        files = [mp] + [os.path.join(self.dir, f) for f in ([c['wheel_manifest']] if c.get('wheel_manifest') else []) + list(c.get('wheel_manifests') or [])]
        self.wheel_files = []
        for f in files:
            if not os.path.exists(f):
                continue
            self.wheel_files.append(f)
            w = json.load(open(f))
            self._wheels_of(w)
        # lights
        self.lights = []
        lt = m.get('light') if 'light' in m else m.get('lights')
        lt = [lt] if isinstance(lt, dict) else (lt if isinstance(lt, list) else [])
        for x in lt:
            if not isinstance(x, dict):
                continue
            if mf and x.get('frame') and not self._same_frame(x['frame']):
                continue
            if self.fid and x.get('frame') != self.fid and not (not x.get('frame') and 'lights' in m and 'light' not in m and any(
                    r.get('product') == x.get('product') and r.get('frame') == self.fid for r in m.get('layers', []) if isinstance(r, dict))):
                continue
            p = self.res(x.get('file') or x.get('light'))
            if p:
                self.lights.append(p)

    def _same_frame(self, f):
        mf = self.c.get('manifest_frame') or ''
        return f == mf or mf.startswith(f + '-') or f.startswith(mf)

    def res(self, rel):
        return _res(self.bases, rel)

    def _add_set(self, slot, key, rows, default, z=None):
        w = self.wheels.setdefault(slot, dict(default=None, z=z if z is not None else self.zof.get(slot), sets={}))
        if z is not None and w['z'] is None:
            w['z'] = z
        if default:
            w['default'] = key
        if key in w['sets']:
            return
        rr = []
        for r in rows:
            if not isinstance(r.get('layer'), str) or not r['layer'].endswith('.png'):
                continue
            if self.fid and r.get('frame') and r['frame'] != self.fid:
                continue
            L, S = self.res(r.get('layer')), self.res(r.get('shadow'))
            if not L:
                self.missing.append(r.get('layer'))
                continue
            rr.append(dict(slot=r.get('slot') or slot, z=float(r['z']) if r.get('z') is not None else None, layer=L, shadow=S))
            if S:
                self.shadow_paths.add(S)
        if rr:
            w['sets'][key] = rr

    def _wheel_spec(self, slot, w):
        if not isinstance(w, dict):
            return
        if w.get('frame') and self.c.get('manifest_frame') and not self._same_frame(w['frame']):
            return
        if self.fid and w.get('frame') and w['frame'] != self.fid:
            return
        slot = w.get('slot') or slot
        z = w.get('z')
        dk = w.get('default')
        if isinstance(w.get('sets'), dict):
            for k, s in w['sets'].items():
                if not isinstance(s, dict):
                    continue
                rows = s.get('rows') if isinstance(s.get('rows'), list) else [s]
                self._add_set(slot, k, rows, s.get('default') is True or k == dk, z)
        elif isinstance(w.get('options'), dict):
            for k, s in w['options'].items():
                if isinstance(s, dict):
                    rows = s.get('rows') if isinstance(s.get('rows'), list) else [s]
                    self._add_set(slot, k, rows, k == dk, z)
        elif isinstance(w.get('options'), list):
            for s in w['options']:
                if isinstance(s, dict) and s.get('layer'):
                    k = 'set-' + str(s.get('set'))
                    self._add_set(slot, k, [s], str(s.get('set')) == str(dk), z)

    def _wheels_of(self, w):
        if isinstance(w.get('wheels'), dict):
            for slot, spec in w['wheels'].items():
                self._wheel_spec(slot, spec)
        elif isinstance(w.get('wheels'), list):
            for spec in w['wheels']:
                self._wheel_spec(spec.get('slot'), spec)
        if isinstance(w.get('slot'), str) and isinstance(w.get('options'), list):
            self._wheel_spec(w['slot'], w)
        for k, v in w.items():
            if isinstance(v, dict) and isinstance(v.get('wheel'), dict):
                self._wheel_spec(v['wheel'].get('slot') or k, v['wheel'])
        for r in w.get('layers', []) if isinstance(w.get('layers'), list) else []:
            if self.fid and isinstance(r, dict) and r.get('frame') != self.fid:
                continue
            if isinstance(r, dict) and isinstance(r.get('options'), dict) and r.get('layer'):
                for col, f in r['options'].items():
                    if isinstance(f, str):
                        self._add_set(r['slot'], 'colour-' + col, [dict(layer=f, shadow=r.get('shadow'))], col == r.get('default_option'))
        # a wheel's default set is the default row: make sure the row's own files are its default
        for slot, wh in self.wheels.items():
            if wh['default'] is None:
                for k, rows in wh['sets'].items():
                    if any(rr['layer'] in {r['layer'] for r in self.rows} for rr in rows):
                        wh['default'] = k

    # -------------------------------------------------------------------------------------------------------------
    def rd(self, p, shadow=False):
        if p is None:
            return None
        if p == WHITE:
            return np.full(self.plate.shape[:2], 255, np.uint8)
        shadow = shadow or p in self.shadow_paths
        p = self.override.get(p, p)
        key = (p, shadow)
        if key not in self.cache:
            im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
            if im is None:
                raise SystemExit('missing ' + p)
            if shadow:
                if im.ndim == 3:
                    im = im[..., :3].min(2) if im.shape[2] >= 3 else im[..., 0]
            else:
                if im.ndim == 2:
                    im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGRA)
                elif im.shape[2] == 3:
                    im = np.dstack([im, np.full(im.shape[:2], 255, np.uint8)])
            if (im.shape[1], im.shape[0]) != self.canvas:
                raise SystemExit(f'{p}: {im.shape[1]}x{im.shape[0]}, not the canvas {self.canvas}')
            self.cache[key] = im
        return self.cache[key]

    def items(self):
        """every distinct layer file the frame can show: (layer, shadow, slot, z, is_default, swap)"""
        out, seen = [], set()
        for r in self.rows:
            if r['layer'] in seen:
                continue
            seen.add(r['layer'])
            out.append((r['layer'], r['shadow'], r['slot'], r['z'], True, {}))
        for slot, w in self.wheels.items():
            for k, rows in w['sets'].items():
                for rr in rows:
                    if rr['layer'] in seen:
                        continue
                    seen.add(rr['layer'])
                    z = rr['z'] if rr['z'] is not None else (w['z'] if w['z'] is not None else self.zof.get(slot, 50))
                    out.append((rr['layer'], rr['shadow'], slot, z, False, {slot: k}))
        return out

    def stack_rows(self, swap=None):
        """the default rows with each swapped slot's rows replaced by the chosen set's"""
        swap = swap or {}
        rows = [r for r in self.rows if r['slot'] not in swap]
        for slot, k in swap.items():
            w = self.wheels[slot]
            for rr in w['sets'][k]:
                z = rr['z'] if rr['z'] is not None else (w['z'] if w['z'] is not None else self.zof.get(slot, 50))
                rows.append(dict(slot=slot, z=z, layer=rr['layer'], shadow=rr['shadow']))
        return sorted(rows, key=lambda r: r['z'])

    def compose(self, swap=None, upto_z=None, crop=None, with_lights=True, skip_slot=None, rows=None):
        sl = crop or (slice(None), slice(None))
        o = self.plate[sl].astype(np.float64)
        A = np.zeros(o.shape[:2])
        for r in (rows if rows is not None else self.stack_rows(swap)):
            if upto_z is not None and r['z'] >= upto_z:
                continue
            if skip_slot and r['slot'] == skip_slot:
                continue
            S = self.rd(r['shadow'], True)
            if S is not None:
                o = o * (S[sl][..., None] / 255.)
            L = self.rd(r['layer'])[sl]
            a = L[..., 3:4] / 255.
            o = L[..., :3] * a + o * (1 - a)
            A = np.maximum(A, a[..., 0])
        if with_lights and self.lights and upto_z is None:
            Sc = np.zeros(o.shape)
            for f in self.lights:
                li = self.rd(f)[sl][..., :3].astype(np.float64) / 255.0
                Sc = 1 - (1 - Sc) * (1 - li)
            o = 255 - (255 - o) * (1 - Sc * (1 - A)[..., None])
        return np.clip(o + .5, 0, 255).astype(np.uint8)

    def upper_alpha(self, z, slot, crop):
        A = np.zeros(self.plate[crop].shape[:2])
        for r in self.rows:
            if r['z'] > z and r['slot'] != slot:
                A = np.maximum(A, self.rd(r['layer'])[crop][..., 3] / 255.)
        return A

    def region(self, rows):
        R = np.zeros(self.plate.shape[:2], bool)
        for r in rows:
            R |= self.rd(r['layer'])[..., 3] > 0
            S = self.rd(r['shadow'], True)
            if S is not None:
                R |= S < 255
        return R

    def rnd2(self, slots=None, max_combos=4096):
        """repocheck: every combination of the wheels (or of `slots`, the rest at default), each against the all-defaults
        composite: 0 px may change outside the union of the swapped regions (option + default); computed in the bbox of
        the union of every set's region (outside it no swap can change a pixel)"""
        Wh = {s: w for s, w in self.wheels.items() if len(w['sets']) > 1 and w['default'] in w['sets'] and (slots is None or s in slots)}
        names = list(Wh)
        allr = np.zeros(self.plate.shape[:2], bool)
        for w in Wh.values():
            for rows in w['sets'].values():
                allr |= self.region(rows)
        if not allr.any():
            return dict(combos=0, changed_outside_union=0, slots=names)
        ys, xs = np.nonzero(allr)
        crop = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
        base = self.compose(crop=crop).astype(int)
        regs = {(s, k): self.region(rows)[crop] for s, w in Wh.items() for k, rows in w['sets'].items()}
        bad = n = 0
        worst = None
        for combo in itertools.product(*[list(Wh[s]['sets']) for s in names]):
            sw = {s: k for s, k in zip(names, combo) if k != Wh[s]['default']}
            if not sw:
                continue
            n += 1
            if n > max_combos:
                break
            im = self.compose(sw, crop=crop).astype(int)
            ch = np.abs(im - base).max(2) > 0
            uni = np.zeros(ch.shape, bool)
            for s, k in sw.items():
                uni |= regs[(s, k)] | regs[(s, Wh[s]['default'])]
            b = int((ch & ~uni).sum())
            if b and worst is None:
                worst = sw
            bad += b
        return dict(combos=min(n, max_combos), truncated=n > max_combos, changed_outside_union=bad, slots=names, first_bad=worst)
