"""clay_fb101.py: the generic clay builder of the FB101 'clay' jobs (runbook 2026-12-16 5, step 2). Code only: 0 image calls.

usage:
  HD_SCRATCH=... python3 scripts/render/clay_fb101.py <job_id> [<job_id> ...]
  HD_SCRATCH=... python3 scripts/render/clay_fb101.py --all [--style S] [--sheets]
  python3 scripts/render/clay_fb101.py --compare <guide-plate.png> <ids.png> <ids.json> <ref-ids.png> <ref-ids.json>

Method (clay_mbmc.py / clay_kids.py, generalised): one camera from docs/house-plan.json (cameras, else the warm-modern
shells' cameras, via common.cameras()); 24 mm, 16:9, tilt 0; the camera frame fills the 2720 x 1530 canvas, as in
clay_mbmc.py (u = u0 + 0.6667 x/d, v = v0 + 1.1852 (Hc - Z)/d, times the canvas size). A z-buffer rasteriser in numpy
(1/d is affine on screen for a plane) replaces the painter's order, so the whole house can be drawn and every opening
shows the room behind it.
  - shell: every room rectangle of docs/house-plan.json rooms (+ the porch of footprint.porch, open to the south) as
    floor, ceiling and four wall planes at the interior faces, with holes for openings and windows on that plane; the
    reveals (jambs, head, sill) across the wall thickness; window glass at the outer face (0.35); closed leaves for the
    doors the plan says are closed (front door, laundry).
  - fixed furniture (plate and hero): the slots of kind 'fixed-product' (data/slots, by_style, proposed) at their
    plan_m; the built-ins of house-plan fixed_1_1 that have no slot (work shelf x, bath ledge / mirror, kitchen run).
  - products (hero only): every slot of the selection whose default pick has a card, at the card's size (width, depth,
    height) placed in the slot's plan_m (anchored to the wall it touches, standing on its plan Z, hanging from it for
    pendants and curtains); a rug slot without a card is the FB43 placeholder at its plan size; flat textiles keep the
    plan envelope (the card gives the flat cloth size, not the folded or draped one). Slots with no plan_m are skipped
    and listed as missing in clay.json; nothing is invented.
Outputs in the job's output dir: guide-plate.png, guide-hero.png, ids-<frame>.png (8-bit, or 16-bit past 255 labels) +
ids-<frame>.json ({label: value}, one label per slot id, masks.ids_masks() format), depth.png (16-bit, planar forward
distance in metres x 5000, 65535 = nothing) and clay.json (camera, boxes in frame fractions and pixels, sources).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402
import registry as R  # noqa: E402
from prompts import fill as P  # noqa: E402

W, H = C.CANVAS
FX, FY, NEAR = 24 / 36, 24 / 20.25, 0.05
LIGHT = np.array([-0.85, -0.20, 0.45]); LIGHT /= np.linalg.norm(LIGHT)
EXT_T = 0.35


def hexc(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


COL = dict(wall=hexc('#ECE5DA'), floor=hexc('#B8895A'), ceiling=hexc('#F3ECDF'), glass=hexc('#AEB8BE'), reveal=hexc('#E4DCCD'),
           sill=hexc('#C9A77E'), leaf=hexc('#9C7A55'), porch=hexc('#D8C8AE'), fixed=hexc('#D9C3A0'), fixed2=hexc('#C8A57C'),
           mattress=hexc('#F4F1EA'), stone=hexc('#D8C8AE'), mirror=hexc('#C9D2D6'), bg=(128, 128, 128))
PROD_PAL = [hexc(h) for h in ('#C98F6B', '#7E9C8A', '#B9A06A', '#8C8FB0', '#C47F87', '#6F9DB2', '#A7B567', '#B98AB8',
                              '#D2A65A', '#7BA6A0', '#B07A5A', '#9AA0A8')]

HANG = ('pendant', 'ceiling-light', 'ceiling-lights', 'curtain', 'blind', 'hanging', 'noren')
WALL_HUNG = ('sconce', 'art', 'prints', 'mirror', 'hooks', 'pegs', 'towel-ring', 'wall-', 'picture-light', 'night-light',
             'tea-towel', 'hand-towel', 'bookshelf', 'shelf-boxes')
FLAT_TEXTILE = ('bedding', 'throw', 'bedspread', 'duvet', 'runner', 'towel', 'blanket', 'pad', 'cushion', 'pillow', 'mat',
                'rug', 'curtain', 'blind', 'placemat', 'cover', 'noren')


# ---------------------------------------------------------------- camera
class Cam:
    def __init__(self, cid, c):
        self.id, self.src = cid, c.get('src')
        self.C = np.array(c['loc'], float)
        self.yaw, self.u0, self.v0 = float(c['yaw']), float(c['u0']), float(c['v0'])
        y = math.radians(self.yaw)
        self.f = np.array([-math.sin(y), -math.cos(y)])
        self.r = np.array([math.cos(y), -math.sin(y)])

    def d(self, p):
        return (p[0] - self.C[0]) * self.f[0] + (p[1] - self.C[1]) * self.f[1]

    def proj(self, p):
        d = self.d(p)
        xr = (p[0] - self.C[0]) * self.r[0] + (p[1] - self.C[1]) * self.r[1]
        return (self.u0 + FX * xr / d) * W, (self.v0 - FY * (p[2] - self.C[2]) / d) * H

    def uv(self, p):
        x, y = self.proj(p)
        return x / W, y / H

    def clip(self, poly):
        out = []
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            da, db = self.d(a) - NEAR, self.d(b) - NEAR
            if da >= 0:
                out.append(a)
            if (da >= 0) != (db >= 0):
                t = da / (da - db)
                out.append(tuple(a[k] + t * (b[k] - a[k]) for k in range(3)))
        return out


# ---------------------------------------------------------------- z-buffer rasteriser
class Raster:
    def __init__(self, cam):
        self.cam = cam
        self.rgb = np.zeros((H, W, 3), np.uint8); self.rgb[:] = COL['bg']
        self.inv = np.zeros((H, W), np.float64)          # 1/d, 0 = nothing
        self.lab = np.zeros((H, W), np.int32)
        self.names = {}

    def label(self, name):
        if name not in self.names:
            self.names[name] = len(self.names) + 1
        return self.names[name]

    def face(self, poly, rgb, name, shade=True):
        cam = self.cam
        p = cam.clip([tuple(map(float, q)) for q in poly])
        if len(p) < 3:
            return
        P3 = np.array(p)
        n = np.cross(P3[1] - P3[0], P3[2] - P3[0])
        for i in range(3, len(P3)):
            if np.linalg.norm(n) > 1e-12:
                break
            n = np.cross(P3[1] - P3[0], P3[i] - P3[0])
        nn = np.linalg.norm(n)
        if nn < 1e-12:
            return
        n = n / nn
        k = 1.0
        if shade:
            if np.dot(n, cam.C - P3[0]) < 0:
                n = -n
            k = 0.74 + 0.26 * max(0.0, float(np.dot(n, LIGHT)))
        q = np.array([cam.proj(v) for v in p])
        x0, y0 = max(0, int(math.floor(q[:, 0].min()))), max(0, int(math.floor(q[:, 1].min())))
        x1, y1 = min(W, int(math.ceil(q[:, 0].max())) + 1), min(H, int(math.ceil(q[:, 1].max())) + 1)
        if x1 <= x0 or y1 <= y0:
            return
        m = np.zeros((y1 - y0, x1 - x0), np.uint8)
        pts = np.round((q - [x0, y0]) * 16).astype(np.int32)   # pixel (i, j) sampled at (i, j), as PIL in clay_mbmc.py
        cv2.fillPoly(m, [pts], 1, lineType=cv2.LINE_8, shift=4)
        if not m.any():
            return
        inv_v = np.array([1.0 / cam.d(v) for v in p])
        A = np.c_[q[:, 0], q[:, 1], np.ones(len(q))]
        coef, *_ = np.linalg.lstsq(A, inv_v, rcond=None)
        gx, gy = np.meshgrid(np.arange(x0, x1, dtype=float), np.arange(y0, y1, dtype=float))
        iv = coef[0] * gx + coef[1] * gy + coef[2]
        iv = np.clip(iv, inv_v.min() * 0.98, inv_v.max() * 1.02)
        sub = self.inv[y0:y1, x0:x1]
        ok = m.astype(bool) & (iv > sub * (1 + 1e-9))
        if not ok.any():
            return
        sub[ok] = iv[ok]
        self.rgb[y0:y1, x0:x1][ok] = tuple(int(min(255, v * k)) for v in rgb)
        self.lab[y0:y1, x0:x1][ok] = self.label(name)

    def box(self, b, rgb, name):
        x0, x1, y0, y1, z0, z1 = b
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        for f in [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (3, 2, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)]:
            self.face([v[i] for i in f], rgb, name)

    def cyl(self, cx, cy, r, z0, z1, rgb, name, n=24):
        a = [2 * math.pi * i / n for i in range(n)]
        lo = [(cx + r * math.cos(t), cy + r * math.sin(t), z0) for t in a]
        hi = [(cx + r * math.cos(t), cy + r * math.sin(t), z1) for t in a]
        for i in range(n):
            j = (i + 1) % n
            self.face([lo[i], lo[j], hi[j], hi[i]], rgb, name)
        self.face(hi, rgb, name); self.face(lo, rgb, name)


# ---------------------------------------------------------------- the house shell (docs/house-plan.json)
def house():
    hp = C.load('docs/house-plan.json')
    rooms = [dict(id=r['id'], x=r['x'], y=r['y'], h=r.get('h', 3.0)) for r in hp['rooms']]
    po = hp['footprint'].get('porch')
    if po:
        rooms.append(dict(id='porch', x=po['x'], y=po['y'], h=3.0, open_side='x1'))
    return hp, rooms


def _rng(o, k):
    v = o.get(k)
    return [float(v[0]), float(v[1])] if isinstance(v, list) and len(v) == 2 else None


def holes_for(hp, axis, plane, lo, hi):
    """openings and windows on the wall plane axis=plane (axis 'x': the wall at X=plane runs along Y)."""
    out = []
    pk = 'plane_x' if axis == 'x' else 'plane_y'
    along = 'y' if axis == 'x' else 'x'
    for o in hp['openings']:
        pr = o.get(pk)
        if pr is None:
            continue
        pr = pr if isinstance(pr, list) else [pr, pr]
        if min(abs(plane - pr[0]), abs(plane - pr[1])) > 0.011:
            continue
        a = _rng(o, along)
        if not a or a[1] <= lo or a[0] >= hi:
            continue
        z = _rng(o, 'z') or [0.0, 2.4]
        closed = 'closed' in str(o.get('type', ''))
        out.append(dict(id=o['id'], kind='door', a=a, z=z, plane=pr, closed=closed))
    for w in hp['windows']:
        pv = w.get(pk)
        if pv is None or abs(plane - float(pv)) > 0.011:
            continue
        a = _rng(w, along)
        if not a or a[1] <= lo or a[0] >= hi:
            continue
        out.append(dict(id=w['id'], kind='window', a=a, z=[float(w.get('sill', 0.75)), float(w.get('head', 2.7))], plane=[pv, pv],
                        reveal=w.get('reveal_m'), head_shape=w.get('head_shape'), spring=w.get('spring_m')))
    return sorted(out, key=lambda h: h['a'][0])


def wall_rects(lo, hi, zt, holes):
    """the wall rectangle [lo,hi] x [0,zt] minus the holes, as (a0, a1, z0, z1) rectangles."""
    out, a = [], lo
    for h in holes:
        h0, h1 = max(lo, h['a'][0]), min(hi, h['a'][1])
        if h0 > a:
            out.append((a, h0, 0.0, zt))
        if h['z'][0] > 0:
            out.append((h0, h1, 0.0, h['z'][0]))
        if h['z'][1] < zt:
            out.append((h0, h1, h['z'][1], zt))
        a = max(a, h1)
    if a < hi:
        out.append((a, hi, 0.0, zt))
    return out


def draw_shell(rs, hp, rooms):
    done_reveal = set()
    for rm in rooms:
        (X0, X1), (Y0, Y1), zt = rm['x'], rm['y'], rm['h']
        porch = rm['id'] == 'porch'
        fc = COL['porch'] if porch else COL['floor']
        rs.face([(X0, Y0, 0), (X1, Y0, 0), (X1, Y1, 0), (X0, Y1, 0)], fc, 'shell-floor', shade=False)
        if not rm.get('ceil_custom'):
            rs.face([(X0, Y0, zt), (X1, Y0, zt), (X1, Y1, zt), (X0, Y1, zt)], COL['ceiling'], 'shell-ceiling', shade=False)
        walls = [('x', X0, Y0, Y1, -1), ('x', X1, Y0, Y1, +1), ('y', Y0, X0, X1, -1), ('y', Y1, X0, X1, +1)]
        for axis, pl, lo, hi, out_sign in walls:
            if rm.get('open_side') == 'x1' and axis == 'x' and pl == X1:
                continue
            hs = holes_for(hp, axis, pl, lo, hi)
            for a0, a1, z0, z1 in wall_rects(lo, hi, zt, hs):
                if a1 - a0 < 1e-4 or z1 - z0 < 1e-4:
                    continue
                if axis == 'x':
                    q = [(pl, a0, z0), (pl, a1, z0), (pl, a1, z1), (pl, a0, z1)]
                else:
                    q = [(a0, pl, z0), (a1, pl, z0), (a1, pl, z1), (a0, pl, z1)]
                rs.face(q, COL['porch'] if porch else COL['wall'], 'shell-wall', shade=False)
            for h in hs:
                key = (h['id'], round(pl, 3))
                if key in done_reveal:
                    continue
                done_reveal.add(key)
                pr = sorted(map(float, h['plane']))
                if h['kind'] == 'window':
                    t = float(h.get('reveal') or EXT_T) * out_sign
                    p0, p1 = sorted([pl, pl + t])
                    glass_pl = pl + t
                else:
                    p0, p1 = (pr if pr[1] - pr[0] > 1e-3 else [pl, pl])
                    glass_pl = None
                (a0, a1), (z0, z1) = h['a'], h['z']
                nm = 'shell-window' if h['kind'] == 'window' else 'shell-reveal'
                for a in (a0, a1):   # jambs
                    if p1 - p0 > 1e-3:
                        q = [(p0, a, z0), (p1, a, z0), (p1, a, z1), (p0, a, z1)] if axis == 'x' else \
                            [(a, p0, z0), (a, p1, z0), (a, p1, z1), (a, p0, z1)]
                        rs.face(q, COL['reveal'], nm)
                for z, cc in ((z1, COL['reveal']), (z0, COL['sill'])):   # head and sill
                    if p1 - p0 > 1e-3 and (z > 0.001):
                        q = [(p0, a0, z), (p1, a0, z), (p1, a1, z), (p0, a1, z)] if axis == 'x' else \
                            [(a0, p0, z), (a0, p1, z), (a1, p1, z), (a1, p0, z)]
                        rs.face(q, cc, nm)
                if glass_pl is not None:
                    q = [(glass_pl, a0, z0), (glass_pl, a1, z0), (glass_pl, a1, z1), (glass_pl, a0, z1)] if axis == 'x' else \
                        [(a0, glass_pl, z0), (a1, glass_pl, z0), (a1, glass_pl, z1), (a0, glass_pl, z1)]
                    rs.face(q, COL['glass'], 'shell-window', shade=False)
                elif h['closed']:
                    lp = (p0 + p1) / 2 if 'front' not in h['id'] else p0 + 0.03
                    q = [(lp, a0, z0), (lp, a1, z0), (lp, a1, z1), (lp, a0, z1)] if axis == 'x' else \
                        [(a0, lp, z0), (a1, lp, z0), (a1, lp, z1), (a0, lp, z1)]
                    rs.face(q, COL['leaf'], 'shell-door-leaf')


# ---------------------------------------------------------------- slot geometry: plan_m -> anchor boxes
def room_of(rooms, x, y, tol=0.06):
    for rm in rooms:
        if rm['x'][0] - tol <= x <= rm['x'][1] + tol and rm['y'][0] - tol <= y <= rm['y'][1] + tol:
            return rm
    return None


def _num2(v):
    return isinstance(v, list) and len(v) >= 2 and all(isinstance(t, (int, float)) for t in v[:2])


def anchors(pm):
    """plan_m -> list of (kind, box) with kind 'box' (x,y,z ranges), 'point' (centre on the floor plan, z range) or
    'plate' (a point on a wall, z centre); None when the plan has no usable 3D geometry."""
    if not isinstance(pm, dict):
        return None
    out = []
    for sub in ('standing', 'lying'):
        if isinstance(pm.get(sub), dict):
            for a in anchors(pm[sub]) or []:
                out.append(a)
    if out:
        return out
    z = pm.get('z')
    if not _num2(z):
        return None
    z = [float(z[0]), float(z[1])]
    xs = pm.get('x')
    if isinstance(xs, list) and xs and isinstance(xs[0], list):
        xs_l = [x for x in xs if _num2(x)]
    elif _num2(xs):
        xs_l = [xs]
    else:
        xs_l = []
    if xs_l and _num2(pm.get('y')):
        for x in xs_l:
            out.append(('box', (float(x[0]), float(x[1]), float(pm['y'][0]), float(pm['y'][1]), z[0], z[1])))
        return out
    if xs_l and isinstance(pm.get('stacks_y'), list):
        for ys in pm['stacks_y']:
            if _num2(ys):
                for x in xs_l:
                    out.append(('box', (float(x[0]), float(x[1]), float(ys[0]), float(ys[1]), z[0], z[1])))
        return out or None
    plates = pm.get('plates') or ([pm['plate']] if _num2(pm.get('plate')) else None)
    if plates:
        for p in plates:
            if _num2(p):
                zc = float(p[2]) if len(p) > 2 and isinstance(p[2], (int, float)) else (z[0] + z[1]) / 2
                out.append(('plate', (float(p[0]), float(p[1]), zc, z[0], z[1])))
        return out or None
    cs = pm.get('centers') or ([pm['center']] if _num2(pm.get('center')) else None) or \
        ([pm['gather']] if _num2(pm.get('gather')) else None)
    if cs:
        for c in cs:
            if _num2(c):
                out.append(('point', (float(c[0]), float(c[1]), z[0], z[1])))
        return out or None
    return None


def card_dims(card, option):
    if not card:
        return {}
    f = P.facts(card, option)
    return {k: float(v) / 100 for k, v in (f.get('size_cm') or {}).items() if isinstance(v, (int, float)) and v > 0}


def has(sid, words):
    return any(w in sid for w in words)


def place(sid, kind, a, dims, rooms, is_fixed=False, env=None):
    """one product box (x0,x1,y0,y1,z0,z1), its shape and the size source."""
    W_, D_, H_ = dims.get('width'), dims.get('depth'), dims.get('height')
    hang, wall_hung, flat_t = has(sid, HANG), has(sid, WALL_HUNG), has(sid, FLAT_TEXTILE)
    if kind == 'plate':
        px, py, zc, z0, z1 = a
        rm = room_of(rooms, px, py)
        wall_axis, sgn = None, 0
        if rm:
            dx = [abs(px - rm['x'][0]), abs(px - rm['x'][1])]; dy = [abs(py - rm['y'][0]), abs(py - rm['y'][1])]
            if min(dx) <= min(dy):
                wall_axis, sgn = 'x', (1 if dx[0] <= dx[1] else -1)
            else:
                wall_axis, sgn = 'y', (1 if dy[0] <= dy[1] else -1)
        er = C._env_radius(env)
        w = W_ or 2 * er; h = H_ or (z1 - z0); dp = D_ or min(W_ or 2 * er, 0.22)
        src = 'card ' + ('W x H' + (' x D' if D_ else ', depth = min(W, 22 cm)') if W_ and H_ else 'partial: plan z for the height') \
            if W_ else 'plan envelope (card has no dimensions)'
        if not W_ and not H_:
            h = z1 - z0
        zz = (zc - h / 2, zc + h / 2)
        if wall_axis == 'x':
            xs = (px, px + sgn * dp) if sgn else (px - dp / 2, px + dp / 2)
            return (min(xs), max(xs), py - w / 2, py + w / 2) + zz, 'box', src
        xs = (py, py + sgn * dp) if sgn else (py - dp / 2, py + dp / 2)
        return (px - w / 2, px + w / 2, min(xs), max(xs)) + zz, 'box', src
    if kind == 'point':
        cx, cy, z0, z1 = a
        env_r = C._env_radius(env)
        if not (W_ or D_ or H_):
            return (cx - env_r, cx + env_r, cy - env_r, cy + env_r, z0, z1), 'cyl', \
                f'plan centre + z, slot envelope r {env_r:.2f} (card has no dimensions)'
        gathered = has(sid, ('curtain', 'blind', 'noren')) and len(dims) <= 2
        if gathered:   # a curtain gathered at a point (shower curtain): a stack, not the cloth width
            env_r = min(env_r, 0.15)
        cloth = gathered or (flat_t and len(dims) <= 2 and (W_ or 0) * (H_ or D_ or 0) > 1.5 * (2 * env_r) ** 2)
        if cloth:   # a cloth card (throw, shower curtain) at a point: the slot envelope footprint; a curtain hangs its drop
            hh = H_ or D_
            zz = (max(0.0, z1 - hh), z1) if has(sid, ('curtain', 'blind', 'noren')) and hh else (z0, z1)
            return (cx - env_r, cx + env_r, cy - env_r, cy + env_r) + zz, 'box', \
                f'plan point + slot envelope r {env_r:.2f} (flat cloth card {(W_ or 0) * 100:.0f} x {(hh or 0) * 100:.0f} cm, gathered/draped)'
        w = W_ or D_ or 2 * env_r; d = D_ or W_ or 2 * env_r
        h = H_ or (z1 - z0)
        rm = room_of(rooms, cx, cy)
        if rm and w != d:   # long side parallel to the nearest wall
            dx = min(abs(cx - rm['x'][0]), abs(cx - rm['x'][1])); dy = min(abs(cy - rm['y'][0]), abs(cy - rm['y'][1]))
            if dx < dy:
                w, d = d, w
        zz = (z1 - h, z1) if hang else (z0, z0 + h)
        shape = 'cyl' if abs(w - d) <= 0.15 * max(w, d) else 'box'
        src = 'card W x D x H' if (W_ and H_) else ('card W, plan z for the height' if W_ else 'card H, slot envelope for the footprint')
        return (cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2) + zz, shape, src
    x0, x1, y0, y1, z0, z1 = a
    ex, ey, ez = x1 - x0, y1 - y0, z1 - z0
    if is_fixed or not (W_ or D_ or H_):
        return a, 'box', ('plan_m (fixed furniture)' if is_fixed else 'plan envelope (card has no dimensions)')
    long_x = ex >= ey
    thin = min(ex, ey) <= 0.065
    cloth = flat_t and len(dims) == 2
    if cloth and not H_:   # W x D cloth (a throw 230 x 200): read as W x H
        W_, H_, D_ = W_, D_, None
    if cloth and (W_ * H_ > 1.5 * max(ex * ey, 1e-6) or not thin) and not (wall_hung and thin) and \
            not (ez <= 0.2 and W_ * H_ <= 1.5 * max(ex * ey, 1e-6)):
        # a flat textile card (cloth size): folded on a bed or a bench, draped, stacked; the plan keeps the envelope
        if has(sid, ('curtain', 'blind', 'noren')):
            zz = (max(0.0, z1 - H_), z1)
            return (x0, x1, y0, y1) + zz, 'box', f'plan stack footprint, card drop {H_ * 100:.0f} cm from the plan top'
        return a, 'box', f'plan envelope (flat textile card {W_ * 100:.0f} x {H_ * 100:.0f} cm folded/draped)'
    rm = room_of(rooms, (x0 + x1) / 2, (y0 + y1) / 2)
    if thin and W_ and H_ and not D_:   # a panel on (or parallel to) a wall: W along the wall, H up, plan thickness
        w, dp, h = W_, max(min(ex, ey), 0.02), H_
    else:
        w = W_ or (ex if long_x else ey)
        dp = D_ or (min(ex, ey) if not (W_ and H_) else min(min(ex, ey), 0.15))
        h = H_ or ez
        if flat_t and not D_ and ez <= 0.2 and W_ and H_ and not thin:   # lying (pillowcase, mat): W x H on the floor plan
            w, dp, h = W_, H_, ez
    sx, sy = (w, dp) if long_x else (dp, w)

    def anchor1(lo, hi, size, walls):
        if walls and abs(lo - walls[0]) <= 0.03:
            return lo, lo + size
        if walls and abs(hi - walls[1]) <= 0.03:
            return hi - size, hi
        c = (lo + hi) / 2
        return c - size / 2, c + size / 2
    xx = anchor1(x0, x1, sx, rm['x'] if rm else None)
    yy = anchor1(y0, y1, sy, rm['y'] if rm else None)
    if hang:
        zz = (z1 - h, z1)
    elif wall_hung and z0 > 0.3 and thin:
        zc = (z0 + z1) / 2; zz = (zc - h / 2, zc + h / 2)
    else:
        zz = (z0, z0 + h)
    src = 'card ' + 'x'.join(k[0].upper() for k in ('width', 'depth', 'height') if dims.get(k)) + \
          (', plan for the rest' if len(dims) < 3 else '')
    return xx + yy + zz, 'box', src


# ---------------------------------------------------------------- fixed furniture
def fixed_items(room, sdefs, hp, frame, style=None, meta=None):
    """[(name, box, rgb, note)] of the room's fixed furniture: fixed-product slots at plan_m + fixed_1_1 built-ins.
    A fixed-product slot registered for other styles only ('styles') is drawn only when the selection's 'fixed' text names it."""
    fx = hp['fixed_1_1']
    out, notes = [], []
    ftxt = (meta or {}).get('fixed') or (meta or {}).get('fixed_plan_b') or ''
    ftxt = (ftxt if isinstance(ftxt, str) else json.dumps(ftxt)).lower()
    if ftxt:
        notes.append('selection fixed text: ' + ftxt[:300])
    for sid, s in sdefs.items():
        if s.get('kind') != 'fixed-product':
            continue
        sts = s.get('styles')
        if style and isinstance(sts, list) and style not in sts:
            stem = sid.replace('wall-', '').replace('dining-', '').rstrip('s')
            if stem not in ftxt:
                notes.append(f'{sid}: fixed-product of {sts} only, not named in the selection fixed text (not drawn)')
                continue
            notes.append(f'{sid}: fixed-product of {sts}, drawn because the selection fixed text names it')
        pm = s.get('plan_m')
        if sid == 'shelf' and isinstance(pm, dict) and 'x' not in pm and room == 'work':
            pm = dict(pm, x=fx['work']['shelf']['x'])
        an = anchors(pm)
        if not an:
            notes.append(f'{sid}: fixed-product without plan_m (not drawn)')
            continue
        for k, a in an:
            if k == 'point':
                cx, cy, z0, z1 = a
                cm = None
                for grp in fx.values():
                    if isinstance(grp, dict):
                        for nm, it in grp.items():
                            if isinstance(it, dict) and it.get('cm') and nm.rstrip('s') in sid and _num2(it.get('centre') or it.get('center') or [cx, cy]):
                                cm = it['cm']
                if 'chair' in sid:
                    out.append(('fixed-' + sid, (cx - .22, cx + .22, cy - .22, cy + .22, z0, min(z1, 0.45)), COL['fixed2'], 'chair seat'))
                    tables = [b for n, b, *_ in out if 'table' in n or 'desk' in n]
                    ty = (tables[0][2] + tables[0][3]) / 2 if tables else None
                    by = (cy + .20, cy + .22) if (ty is not None and ty < cy) else (cy - .22, cy - .20)
                    out.append(('fixed-' + sid, (cx - .22, cx + .22) + by + (0.45, z1), COL['fixed2'], 'chair back'))
                    continue
                w, d = (cm[0] / 100, cm[1] / 100) if cm else (0.45, 0.45)
                out.append(('fixed-' + sid, (cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, z1 - 0.04, z1), COL['fixed'], 'top'))
                for lx in (cx - w / 2 + .03, cx + w / 2 - .07):
                    for ly in (cy - d / 2 + .03, cy + d / 2 - .07):
                        out.append(('fixed-' + sid, (lx, lx + .04, ly, ly + .04, z0, z1 - .04), COL['fixed'], 'leg'))
                continue
            if k != 'box':
                continue
            x0, x1, y0, y1, z0, z1 = a
            if sid == 'bed':
                mt = fx.get('kids', {}).get('bed', {}).get('mattress_top') if room in ('boy', 'girl') else 0.50
                rm_y = min(abs(y0 - y) for y in (y0,))
                out.append(('fixed-bed', (x0, x1, y0, y1, z0 + 0.06, mt - 0.18), COL['fixed'], 'frame'))
                out.append(('fixed-bed', (x0 + .02, x1 - .02, y0 + .02, y1 - .02, mt - 0.18, mt), COL['mattress'], 'mattress'))
                # head (and foot) boards on the short sides; the head on the wall side
                if (x1 - x0) > (y1 - y0):   # long axis X (kids: head on the window corner, X0)
                    out.append(('fixed-bed', (x0, x0 + .04, y0, y1, 0, z1), COL['fixed'], 'head'))
                    out.append(('fixed-bed', (x1 - .04, x1, y0, y1, 0, z1), COL['fixed'], 'foot'))
                else:
                    out.append(('fixed-bed', (x0, x1, y0, y0 + .05, 0, z1), COL['fixed'], 'head'))
                del rm_y
                continue
            if any(t in sid for t in ('desk', 'console', 'vanity', 'table')) and z1 > 0.6:
                out.append(('fixed-' + sid, (x0, x1, y0, y1, z1 - 0.04, z1), COL['fixed'], 'top'))
                body = (x0 + .02, x1 - .02, y0 + .02, y1 - .02, 0.0, z1 - 0.04)
                out.append(('fixed-' + sid, body, COL['fixed2'], 'body'))
                continue
            out.append(('fixed-' + sid, a, COL['fixed'], 'plan_m'))
    # built-ins of house-plan fixed_1_1 with no slot
    if room == 'bath':
        b = fx['bath']
        lg = b['wc']['ledge']
        out.append(('fixed-wc-ledge', (lg['x'][0], lg['x'][1], lg['y'][0], lg['y'][1], 0.0, lg['top']), COL['stone'], 'fixed_1_1.bath.wc.ledge'))
        cx = b['wc']['centre_x']
        out.append(('fixed-wc', (cx - .18, cx + .18, lg['y'][1], lg['y'][1] + .54, .25, .42), COL['mattress'], 'wall-hung WC 36 x 54'))
        mi = b['mirror_U6']
        out.append(('fixed-mirror', (6.23, 6.25, mi['y'][0], mi['y'][1], mi['z'][0], mi['z'][1]), COL['mirror'], 'fixed_1_1.bath.mirror_U6'))
        if not any(n == 'fixed-vanity' for n, *_ in out):
            v = b['vanity']
            out.append(('fixed-vanity', (6.25 - v['cm'][1] / 100, 6.25, v['y'][0], v['y'][1], 0.0, 0.88), COL['fixed'], 'fixed_1_1.bath.vanity'))
        sh = b['shower']
        out.append(('fixed-shower-cladding', (sh['x'][0], sh['x'][1], sh['y'][0], sh['y'][0] + .02, 0, 2.2), COL['stone'], 'cladding to 2.20'))
        out.append(('fixed-shower-cladding', (sh['x'][1] - .02, sh['x'][1], sh['y'][0], sh['y'][1], 0, 2.2), COL['stone'], 'cladding to 2.20'))
    if room == 'kitchen':
        k = fx['kitchen-dining']['kitchen_run']
        lu = k['lower_units']
        out.append(('fixed-kitchen-run', (lu['front_x'], 7.25, lu['y'][0], lu['y'][1], 0, lu['top']), COL['fixed2'], 'lower units'))
        hd = k['hood']
        out.append(('fixed-kitchen-run', (7.25 - hd['depth'], 7.25, hd['y'][0], hd['y'][1], hd['z'][0], hd['z'][1]), COL['wall'], 'hood'))
        for s in k['shelves']:
            out.append(('fixed-kitchen-run', (7.0, 7.25, s['y'][0], s['y'][1], s['bottom_z'] - .03, s['bottom_z']), COL['fixed'], 'shelf'))
        tu = k['tall_units']
        out.append(('fixed-kitchen-run', (lu['front_x'], 7.25, tu['y'][0], tu['y'][1], 0, tu['top']), COL['fixed2'], 'tall units'))
        wt = k.get('west_wall_tall_run')
        if wt:
            out.append(('fixed-kitchen-run', (wt['x'][0], wt['x'][1], wt['y'][0], wt['y'][1], 0, 2.4), COL['fixed2'], 'west tall run'))
    return out, notes


def fixed_fix(fixed, notes, job):
    """FB124: a job's own correction of the fixed list (ad-hoc kitchen jobs): job['fixed_fix'] = {"drop": [src, ...],
    "add": [{"name", "box", "col", "src"}, ...]}. E.g. japandi D2: the tall units split round the open coffee niche of the
    spec (Y 4.30-5.20, Z 0.90-2.05) and the west tall run dropped (the side wall is plaster)."""
    fx = job.get('fixed_fix')
    if not fx:
        return fixed, notes
    drop = set(fx.get('drop') or [])
    out = [f for f in fixed if f[3] not in drop]
    for a in fx.get('add') or []:
        out.append((a['name'], tuple(float(v) for v in a['box']), COL[a.get('col', 'fixed2')], a.get('src', 'fixed_fix')))
    return out, list(notes) + [f"fixed_fix: dropped {sorted(drop)}, added {[a.get('src') for a in fx.get('add') or []]}"]


# ---------------------------------------------------------------- one job
def scene_for(job):
    style, room, frame = job['style'], job['room'], job['frame']
    cams = C.cameras()
    cam_id = 'K-boy' if frame == 'K-girl' else frame   # registry convention: kids slots are in boy coordinates
    if cam_id not in cams:
        raise RuntimeError(f'camera {frame} not in house-plan')
    cam = Cam(cam_id, cams[cam_id])
    sel, sel_files, meta = C.selection_for(style, room)
    sdefs, wm, views = R.slot_defs(room, style)
    return cam, sel, sel_files, meta, sdefs


def products_for(job, sel, sdefs, rooms):
    """[(slot, card_id|None, boxes[(box, shape)], size_src, note)], missing [(slot, why)], no_product [(slot, why)]"""
    prods, missing, nop = [], [], []
    brief = job.get('brief') or ''
    for sid, s in sel.items():
        if (sdefs.get(sid) or {}).get('kind') == 'fixed-product':
            continue
        picks = s.get('picks') or []
        ph = R.rug_placeholder(sid, s, job['style'], brief, '')
        card, cid, opt = None, None, None
        if not ph:
            if not picks:
                nop.append((sid, f"no pick (buyable: {s.get('buyable')})")); continue
            pr = R.pick_products(picks[0])
            if not pr:
                nop.append((sid, 'default pick has no card')); continue
            cid, opt = pr[0]
            card = C.cards().get(cid)
        sdef = sdefs.get(sid) or {}
        pm = sdef.get('plan_m')
        if not isinstance(pm, dict) and isinstance(s.get('plan_m'), dict):
            pm = s['plan_m']
        an = anchors(pm)
        if not an:
            why = 'no plan_m in data/slots (+by_style, proposed) or the selection'
            if sdef.get('box'):
                why += '; only a 2D frame box (by_style box), no 3D position'
            elif isinstance(pm, dict):
                why = 'plan_m without a usable z or x/y: ' + json.dumps(pm)[:120]
            missing.append((sid, why)); continue
        dims = {} if ph else card_dims(card, opt)
        boxes, srcs = [], set()
        pair = card and re.search(r'\bpair\b|set of 2|2 ?pcs|2-pack', (cid + ' ' + str(card.get('name') or '')).lower().replace('-', ' '))
        if pair and len(an) == 1 and an[0][0] == 'box' and dims.get('width'):
            x0, x1, y0, y1, z0, z1 = an[0][1]
            if max(x1 - x0, y1 - y0) >= 1.8 * dims['width']:   # a pair in one plan box: two items, side by side
                if x1 - x0 >= y1 - y0:
                    xm = (x0 + x1) / 2; an = [('box', (x0, xm, y0, y1, z0, z1)), ('box', (xm, x1, y0, y1, z0, z1))]
                else:
                    ym = (y0 + y1) / 2; an = [('box', (x0, x1, y0, ym, z0, z1)), ('box', (x0, x1, ym, y1, z0, z1))]
                srcs.add('pair card: two items in the plan box')
        for k, a in an:
            if ph:
                b = a if k == 'box' else (a[0] - .5, a[0] + .5, a[1] - .5, a[1] + .5, 0, .012)
                boxes.append((b, 'box')); srcs.add('FB43 placeholder: plan envelope (no card)')
                continue
            b, shape, src = place(sid, k, a, dims, rooms, env=sdef.get('envelope_cm') or s.get('envelope_cm'))
            boxes.append((b, shape)); srcs.add(src)
        note = '' if card or ph else f'card {cid} not found: plan envelope'
        if not card and not ph:
            boxes = [((a if k == 'box' else (a[0] - .15, a[0] + .15, a[1] - .15, a[1] + .15, a[-2], a[-1])), 'box') for k, a in an]
            srcs = {'plan envelope (card file missing)'}
        prods.append(dict(slot=sid, card_id=cid, option=opt, card_cm={k: round(v * 100, 1) for k, v in dims.items()},
                          boxes=boxes, size_src='; '.join(sorted(srcs)), note=note, placeholder=bool(ph)))
    return prods, missing, nop


# ---------------------------------------------------------------- FB119: per style x room architecture (clay_fields_new)
ARCH_JSON = 'docs/proposals/fb118-room-architecture-2026-12-18.json'
COL.update(vault=hexc('#E9E1D3'), beam=hexc('#7A5A3E'), builtin=hexc('#D8CFC0'), stone=hexc('#BFAE93'),
           wainscot=hexc('#C3C7B4'), rail=hexc('#B5AE9F'), step=hexc('#8E6E50'))


def arch_for(job, hp, rooms):
    """FB118/FB119 architecture of this style and room (env HD_ARCH_JSON, else ARCH_JSON). Patches, in place, the room's
    ceiling height and its windows (sill, head, head shape, reveal); returns what draw_arch adds. None when absent."""
    path = os.environ.get('HD_ARCH_JSON') or os.path.join(C.ROOT if hasattr(C, 'ROOT') else os.getcwd(), ARCH_JSON)
    if not os.path.exists(path):
        return None
    spec_key = {'hall': 'entry'}.get(job['room'], job['room'])
    spec = (json.load(open(path)).get('styles', {}).get(job['style'], {}).get('rooms', {}) or {}).get(spec_key)
    if not spec:
        return None
    # plan room: kitchen -> kitchen-dining; K-girl is drawn with the K-boy camera in boy coordinates (registry convention)
    plan_room = {'kitchen': 'kitchen-dining', 'girl': 'boy'}.get(job['room'], job['room'])
    rm = next((r for r in rooms if r['id'] == plan_room), None)
    if rm is None:
        return None
    drawn = []
    ce = spec.get('ceiling') or {}
    det = ce.get('details') or {}
    form = det.get('form', 'flat')
    top = float(ce.get('height_m') or rm['h'])
    if form == 'barrel':
        top = float(det.get('apex_m', top))
    if form == 'monopitch':
        hs = re.findall(r'at (\d\.\d+)', str(det.get('high_side', ''))) + re.findall(r'at (\d\.\d+)', str(det.get('low_side', '')))
        top = max([top] + [float(v) for v in hs])
    rm['h'] = top
    if form in ('barrel', 'monopitch'):
        rm['ceil_custom'] = True
    drawn.append(f'ceiling {form} to {top}')
    w = spec.get('window') or {}
    for win in hp['windows']:
        if win.get('room') == plan_room and w.get('sill_m') is not None:
            for k_src, k_dst in (('sill_m', 'sill'), ('head_m', 'head')):
                if w.get(k_src) is not None:
                    win[k_dst] = float(w[k_src])
            for k in ('reveal_m', 'head_shape', 'spring_m'):
                if w.get(k) is not None:
                    win[k] = w[k]
            drawn.append(f"window {win['id']} sill {win.get('sill')} head {win.get('head')} {win.get('head_shape', 'flat')} reveal {win.get('reveal_m', EXT_T)}")
    if form in ('tray', 'drop-panel'):
        drawn.append(f'ceiling {form}: not drawn (flat at {top})')
    return dict(src=os.path.relpath(path) if path.startswith(os.getcwd()) else ARCH_JSON, spec=spec, room=rm, form=form, det=det,
                drawn=drawn, job_room=job['room'])


LUNETTE_W = 0.15   # the band's face width (m); the spec gives 5 cm proud and the box, not the width


def lunette_band(rs, b, det, xs, n=48):
    """FB123 (mediterranean work, spec builtins 'lunette band on the east wall'): the vault section on the end wall as a
    5 cm proud plaster band, not the spec's bounding box drawn solid. The band follows the vault's own curve (draw_arch: an
    ellipse from spring_m at the side walls to apex_m at apex_x), LUNETTE_W wide below it, and comes down the two corners as
    plain returns to the box bottom (z0). Its front face is at the box's camera side, its soffit (the underside, which the
    camera sees) between the wall and that face. The first piece goes through rs.box (prep_plate_fb119 numbers each built-in
    by its box call), the rest through rs.face with the same label."""
    x0, x1, y0, y1, z0, z1 = b
    X0, X1 = xs
    sp, ap = float(det.get('spring_m', z1 - 0.45)), float(det.get('apex_m', z1))
    c = float(det.get('apex_x', (X0 + X1) / 2))
    half = max(c - X0, X1 - c)
    w = LUNETTE_W
    z = lambda t: sp + (ap - sp) * math.sqrt(max(0.0, 1 - ((t - c) / half) ** 2))
    col, name = COL['builtin'], 'shell-builtin'
    # the two corner returns: from z0 up into the band (their top hidden behind the band face)
    rs.box((X0, X0 + w, y0, y1, z0, z(X0 + w) - w + 0.01), col, name)
    _box_faces(rs, (X1 - w, X1, y0, y1, z0, z(X1 - w) - w + 0.01), col, name)
    yw, yf = (y0, y1) if abs(y0 - (rs.cam.C[1])) > abs(y1 - rs.cam.C[1]) else (y1, y0)   # wall side, camera side
    ts = [X0 + (X1 - X0) * i / n for i in range(n + 1)]
    for t0, t1 in zip(ts, ts[1:]):
        a0, a1 = z(t0), z(t1)
        rs.face([(t0, yf, a0 - w), (t1, yf, a1 - w), (t1, yf, a1), (t0, yf, a0)], col, name)            # front face
        rs.face([(t0, yw, a0 - w), (t1, yw, a1 - w), (t1, yf, a1 - w), (t0, yf, a0 - w)], col, name)    # soffit
    return f'lunette band {w} m wide, {abs(y1 - y0) * 100:.0f} cm proud, on the vault curve (spring {sp}, apex {ap} at {c}), corner returns to {z0}'


def _box_faces(rs, b, rgb, name):
    x0, x1, y0, y1, z0, z1 = b
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    for f in [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (3, 2, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)]:
        rs.face([v[i] for i in f], rgb, name)


def draw_arch(rs, hp, rooms, arch):
    """ceiling forms and members, built-in boxes, a lowered floor zone, wainscot / rails / stone patches, arched window heads;
    every piece is a shell-* label, so masks.camfit (with ids) counts its lines as shell lines."""
    spec, rm, form, det = arch['spec'], arch['room'], arch['form'], arch['det']
    (X0, X1), (Y0, Y1), zt = rm['x'], rm['y'], rm['h']
    d = arch['drawn']
    if form == 'barrel':
        ax = det.get('axis', 'Y'); sp = float(det.get('spring_m', zt - 0.4)); ap = float(det.get('apex_m', zt))
        lo, hi = (X0, X1) if ax == 'Y' else (Y0, Y1)
        c = float(det.get('apex_x', (lo + hi) / 2)) if ax == 'Y' else (lo + hi) / 2
        half = max(c - lo, hi - c)
        n = 24
        ts = [lo + (hi - lo) * i / n for i in range(n + 1)]
        z = lambda t: sp + (ap - sp) * math.sqrt(max(0.0, 1 - ((t - c) / half) ** 2))
        for t0, t1 in zip(ts, ts[1:]):
            q = [(t0, Y0, z(t0)), (t1, Y0, z(t1)), (t1, Y1, z(t1)), (t0, Y1, z(t0))] if ax == 'Y' else \
                [(X0, t0, z(t0)), (X0, t1, z(t1)), (X1, t1, z(t1)), (X1, t0, z(t0))]
            rs.face(q, COL['vault'], 'shell-vault')
        d.append(f'barrel vault axis {ax} spring {sp} apex {ap}')
    elif form == 'monopitch':
        zl = float((re.findall(r'at (\d\.\d+)', str(det.get('low_side', ''))) or [zt])[0])
        zh = float((re.findall(r'at (\d\.\d+)', str(det.get('high_side', ''))) or [zt])[0])
        low_x0 = 'X -2.30' in str(det.get('low_side', '')) or str(X0) in str(det.get('low_side', ''))
        za, zb = (zl, zh) if low_x0 else (zh, zl)
        rs.face([(X0, Y0, za), (X1, Y0, zb), (X1, Y1, zb), (X0, Y1, za)], COL['ceiling'], 'shell-ceiling', shade=False)
        d.append(f'monopitch {za} at X {X0} to {zb} at X {X1}')
        slope = lambda x: za + (zb - za) * (x - X0) / (X1 - X0)
    for m in det.get('members') or []:
        kind = m.get('kind', 'beam'); wcm, hcm = (m.get('size_cm') or [14, 20])[:2]
        bw, bh = wcm / 100, hcm / 100; spc = float(m.get('spacing_m') or 0)
        ax = m.get('axis', 'Y')
        if kind == 'wall-plate':
            if form == 'monopitch':
                xw = X0 if low_x0 else X1 - bw
                rs.box((xw, xw + bw, Y0, Y1, slope(xw) - bh, slope(xw)), COL['beam'], 'shell-beam')
            continue
        if not spc and int(m.get('count') or 0) == 1 and m.get('bottom_m') is not None and (m.get('centre_y') is not None or m.get('centre_x') is not None):
            # FB124: one member placed by the spec (the japandi kitchen hari, round log 24 along X at Y 2.60, bottom 2.68, from the
            # bearing pocket to the hood face); before this it was skipped (no spacing) and the model invented its own log
            xs_ = [float(v) for v in re.findall(r'X (-?\d+\.\d+)', str(m.get('extent', '')))]
            ys_ = [float(v) for v in re.findall(r'Y (-?\d+\.\d+)', str(m.get('extent', '')))]
            zb_ = float(m['bottom_m']); r_ = bw / 2
            if ax == 'X':
                a0, a1 = (min(xs_), max(xs_)) if len(xs_) >= 2 else (X0, X1)
                cc = float(m['centre_y'])
            else:
                a0, a1 = (min(ys_), max(ys_)) if len(ys_) >= 2 else (Y0, Y1)
                cc = float(m['centre_x'])
            zc = zb_ + bh / 2
            if 'round' in str(m.get('section', '')):   # an 8-sided prism: the clay reads it as a log, not a square beam
                pts = [(cc + r_ * np.cos(t), zc + (bh / 2) * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 9)[:-1] + np.pi / 8]
                for (c0, z0), (c1, z1) in zip(pts, pts[1:] + pts[:1]):
                    q = ([(a0, c0, z0), (a1, c0, z0), (a1, c1, z1), (a0, c1, z1)] if ax == 'X' else
                         [(c0, a0, z0), (c0, a1, z0), (c1, a1, z1), (c1, a0, z1)])
                    rs.face(q, COL['beam'], 'shell-beam')
            else:
                rs.box((a0, a1, cc - r_, cc + r_, zb_, zb_ + bh) if ax == 'X' else (cc - r_, cc + r_, a0, a1, zb_, zb_ + bh), COL['beam'], 'shell-beam')
            d.append(f'one {kind} {wcm}x{hcm} axis {ax} at {cc} from {a0} to {a1}, bottom {zb_}')
            continue
        if not spc:
            continue
        if form == 'monopitch' and ax == 'X':   # rafters along X, following the slope
            y = Y0 + spc / 2
            while y < Y1 - 1e-6:
                y0, y1 = y - bw / 2, y + bw / 2
                for yy in (y0, y1):
                    rs.face([(X0, yy, slope(X0)), (X1, yy, slope(X1)), (X1, yy, slope(X1) - bh), (X0, yy, slope(X0) - bh)], COL['beam'], 'shell-beam')
                rs.face([(X0, y0, slope(X0) - bh), (X1, y0, slope(X1) - bh), (X1, y1, slope(X1) - bh), (X0, y1, slope(X0) - bh)], COL['beam'], 'shell-beam')
                y += spc
            d.append(f'{kind}s {wcm}x{hcm} every {spc} along X under the slope')
            continue
        zb_ = float(m.get('bottom_m', zt - bh))
        lo, hi = (X0, X1) if ax == 'Y' else (Y0, Y1)
        t = lo + spc / 2
        while t < hi - 1e-6:
            b = (t - bw / 2, t + bw / 2, Y0, Y1, zb_, zb_ + bh) if ax == 'Y' else (X0, X1, t - bw / 2, t + bw / 2, zb_, zb_ + bh)
            rs.box(b, COL['beam'], 'shell-beam')
            t += spc
        d.append(f'{kind}s {wcm}x{hcm} every {spc} axis {ax} bottom {zb_}')
    for b in spec.get('builtins') or []:
        if b.get('box') and len(b['box']) == 6:
            if 'lunette' in str(b.get('name', '')) and form == 'barrel' and det.get('axis', 'Y') == 'Y':
                d.append(lunette_band(rs, tuple(float(v) for v in b['box']), det, (X0, X1)))
                continue
            rs.box(tuple(float(v) for v in b['box']), COL['builtin'], 'shell-builtin')
            d.append(f"builtin {b.get('name')} {b['box']}")
    fl = spec.get('floor')
    st = (fl.get('step') if isinstance(fl, dict) else None) or spec.get('floor_step')
    if isinstance(st, dict) and st.get('x') and st.get('y'):
        (sx0, sx1), (sy0, sy1), dz = st['x'], st['y'], float(st.get('dz', 0.12))
        rs.face([(sx0, sy0, 0.002), (sx1, sy0, 0.002), (sx1, sy1, 0.002), (sx0, sy1, 0.002)], COL['step'], 'shell-step', shade=False)
        d.append(f'lowered floor {st}')
    walls = str(spec.get('walls', ''))
    # east (desk) wall of the work room is the Y0 plane; patches sit 5 mm proud of it
    ye = Y0 + 0.005
    # FB125: + beadboard (modern-country bath "sage beadboard to 1.20 with a ... plate-rail cap"; without it the first match was
    # "shower ... tiles to 2.20", so the sage band ran to 2.20 on all walls with no cap)
    mw = re.search(r'(?:wainscot|beadboard|block|band|panel|tiles?|tadelakt|splash)[^;.]*?\bto (\d\.\d+)', walls)
    clause = next((c for c in re.split(r';', walls) if mw and mw.group(0) in c), '')
    if mw and arch.get('job_room') == 'kitchen' and 'behind the run' in clause:
        # FB124 (master-designer fb119 review 2.5): a splash "behind the run" is on the run wall (X1) over the run only, not a
        # band on all walls (the japandi D2 side wall drew a limestone band where the spec has plain clay plaster)
        zw = float(mw.group(1))
        yr = re.search(r'Y (\d+\.\d+)-(\d+\.\d+)', clause)
        ya, yb = (float(yr.group(1)), float(yr.group(2))) if yr else (0.75, 4.20)
        rs.face([(X1 - .005, ya, 0), (X1 - .005, yb, 0), (X1 - .005, yb, zw), (X1 - .005, ya, zw)], COL['wainscot'], 'shell-wainscot', shade=False)
        d.append(f'splash to {zw} behind the run only (X {X1}, Y {ya}-{yb})')
        mw = None
    if mw:
        zw = float(mw.group(1))
        cap = bool(re.search(r'wainscot|beadboard|\bcap\b', mw.group(0)))   # a painted band / block has no rail, only its line
        # FB125: the band and its cap stop at the door openings of each wall (hall H0: the band ran across the living opening
        # at 0.23-0.48 and closed it to the cap line); windows are left as before
        for axis, pl, lo, hi, off in (('y', Y0, X0, X1, .005), ('y', Y1, X0, X1, -.005), ('x', X0, Y0, Y1, .005), ('x', X1, Y0, Y1, -.005)):
            doors = [h for h in holes_for(hp, axis, pl, lo, hi) if h['kind'] == 'door']
            segs, a = [], lo
            for h in doors:
                if h['a'][0] > a:
                    segs.append((a, h['a'][0]))
                a = max(a, h['a'][1])
            if a < hi:
                segs.append((a, hi))
            for a0, a1 in segs:
                if axis == 'y':
                    q = [(a0, pl + off, 0), (a1, pl + off, 0), (a1, pl + off, zw), (a0, pl + off, zw)]
                    b = (a0, a1, min(pl, pl + 8 * off), max(pl, pl + 8 * off), zw, zw + .04)
                else:
                    q = [(pl + off, a0, 0), (pl + off, a1, 0), (pl + off, a1, zw), (pl + off, a0, zw)]
                    b = (min(pl, pl + 8 * off), max(pl, pl + 8 * off), a0, a1, zw, zw + .04)
                rs.face(q, COL['wainscot'], 'shell-wainscot', shade=False)
                if cap:
                    rs.box(b, COL['rail'], 'shell-rail')
        d.append(f"{'wainscot' if cap else 'painted band'} to {zw}{' with cap rail' if cap else ''} on all walls")
    mr = re.search(r'rails at ([\d., and]+)', walls) if arch.get('job_room') == 'work' else None
    if mr:
        zs = [float(v) for v in re.findall(r'\d\.\d+', mr.group(1))]
        for zr in zs:
            rs.box((X0, X1, Y0, Y0 + .045, zr - .02, zr + .02), COL['rail'], 'shell-rail')
        d.append(f'panel rails at {zs} on the east wall')
    ms = re.search(r'X (-?\d+\.\d+)\.\.(-?\d+\.\d+), Z (\d+\.\d+)-(\d+\.\d+)', walls)
    if ms and ('stone' in walls or 'rubble' in walls) and arch.get('job_room') == 'work':
        x0_, x1_, z0_, z1_ = map(float, ms.groups())
        rs.face([(x0_, ye, z0_), (x1_, ye, z0_), (x1_, ye, z1_), (x0_, ye, z1_)], COL['stone'], 'shell-stone', shade=False)
        d.append(f'stone patch X {x0_}..{x1_} Z {z0_}-{z1_} on the east wall')
    # arched window heads: fill the head corners above the arc with wall, on the inner wall plane
    for win in hp['windows']:
        if win.get('room') != rm['id'] or win.get('head_shape') not in ('segmental', 'round') or win.get('plane_x') is None:
            continue
        px = float(win['plane_x']) + (0.004 if abs(float(win['plane_x']) - X0) < 0.02 else -0.004)
        ya, yb = map(float, win['y']); zh = float(win['head']); zs = float(win.get('spring_m') or (zh - (yb - ya) / 2))
        n = 16; ys = [ya + (yb - ya) * i / n for i in range(n + 1)]; c, hw = (ya + yb) / 2, (yb - ya) / 2
        arc = [(px, y, zs + (zh - zs) * math.sqrt(max(0.0, 1 - ((y - c) / hw) ** 2))) for y in ys]
        rs.face([(px, ya, zh)] + arc + [(px, yb, zh)], COL['wall'], 'shell-wall', shade=False)
        d.append(f"{win.get('head_shape')} head on {win['id']}, spring {zs}")


def colour_of(sid):
    return PROD_PAL[int(hashlib.md5(sid.encode()).hexdigest(), 16) % len(PROD_PAL)]


def render(cam, hp, rooms, fixed, prods, arch=None):
    rs = Raster(cam)
    draw_shell(rs, hp, rooms)
    if arch:
        draw_arch(rs, hp, rooms, arch)
    for name, b, rgb, _ in fixed:
        rs.box(b, rgb, name)
    for p in prods or []:
        rgb = colour_of(p['slot'])
        for b, shape in p['boxes']:
            if shape == 'cyl':
                rs.cyl((b[0] + b[1]) / 2, (b[2] + b[3]) / 2, max(b[1] - b[0], b[3] - b[2]) / 2, b[4], b[5], rgb, p['slot'])
            else:
                rs.box(b, rgb, p['slot'])
    return rs


def frame_uv(cam, b):
    pts = [(x, y, z) for x in b[:2] for y in b[2:4] for z in b[4:]]
    pts = [p for p in pts if cam.d(p) > 0.15]
    if len(pts) < 2:
        return None
    uv = [cam.uv(p) for p in pts]
    return [round(min(u for u, _ in uv), 4), round(max(u for u, _ in uv), 4), round(min(v for _, v in uv), 4), round(max(v for _, v in uv), 4)]


def write_ids(path, lab, names):
    used = {n: v for n, v in names.items() if (lab == v).any()}
    # renumber densely, keep the order of first use
    remap = np.zeros(max(names.values(), default=0) + 1, np.int32)
    out = {}
    for i, (n, v) in enumerate(used.items(), 1):
        remap[v] = i; out[n] = i
    lab2 = remap[lab]
    img = lab2.astype(np.uint8) if len(out) <= 255 else lab2.astype(np.uint16)
    cv2.imwrite(path, img)
    with open(path[:-4] + '.json', 'w') as f:
        json.dump(out, f)
    return lab2, out


def build_job(job, out_dir=None):
    out = out_dir or os.path.expandvars(job['output'])
    if '$' in out:
        raise RuntimeError('HD_SCRATCH is not set')
    os.makedirs(out, exist_ok=True)
    hp, rooms = house()
    cam, sel, sel_files, meta, sdefs = scene_for(job)
    fixed, fnotes = fixed_items(job['room'], sdefs, hp, job['frame'], job['style'], meta)
    fixed, fnotes = fixed_fix(fixed, fnotes, job)
    prods, missing, nop = products_for(job, sel, sdefs, rooms)
    arch = arch_for(job, hp, rooms)
    plate = render(cam, hp, rooms, fixed, None, arch)
    cv2.imwrite(os.path.join(out, 'guide-plate.png'), cv2.cvtColor(plate.rgb, cv2.COLOR_RGB2BGR))
    hero = render(cam, hp, rooms, fixed, prods, arch)
    cv2.imwrite(os.path.join(out, 'guide-hero.png'), cv2.cvtColor(hero.rgb, cv2.COLOR_RGB2BGR))
    fr = job['frame']
    lab, ids = write_ids(os.path.join(out, f'ids-{fr}.png'), hero.lab, hero.names)
    dep = np.full((H, W), 65535, np.uint16)
    ok = hero.inv > 0
    dep[ok] = np.clip(5000.0 / hero.inv[ok], 0, 65534).astype(np.uint16)
    cv2.imwrite(os.path.join(out, 'depth.png'), dep)
    # records
    recs, not_visible = [], []
    for p in prods:
        v = ids.get(p['slot'])
        m = (lab == v) if v else None
        px = None
        if m is not None and m.any():
            ys, xs = np.nonzero(m)
            px = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        uvs = [frame_uv(cam, b) for b, _ in p['boxes']]
        uvs = [u for u in uvs if u]
        uv = [min(u[0] for u in uvs), max(u[1] for u in uvs), min(u[2] for u in uvs), max(u[3] for u in uvs)] if uvs else None
        rec = dict(slot=p['slot'], card_id=p['card_id'], option=p['option'], placeholder=p['placeholder'], card_cm=p['card_cm'],
                   size_src=p['size_src'], boxes3d=[dict(box=[round(t, 4) for t in b], shape=s) for b, s in p['boxes']],
                   uv=uv, uv_clipped=C.clip_box(uv) if uv else None, px=px, px_area=int(m.sum()) if m is not None else 0,
                   label=v, note=p['note'] or None)
        recs.append(rec)
        if not px:
            not_visible.append(p['slot'])
    plate_lab = set(plate.names)
    doc = dict(job=job['id'], style=job['style'], room=job['room'], frame=fr, tool='scripts/render/clay_fb101.py', image_calls=0,
               camera=dict(id=cam.id, loc=cam.C.tolist(), yaw_deg_left=cam.yaw, u0=cam.u0, v0=cam.v0, lens_mm=24, tilt=0,
                           src=cam.src, job_camera=job.get('camera'),
                           note=('K-girl drawn with the K-boy camera in boy coordinates (registry convention; the house plan: '
                                 'girl = boy + 3.63 in Y, so the image is the same)') if fr == 'K-girl' else None,
                           projection='u = u0 + 0.6667 x/d, v = v0 + 1.1852 (Hc - Z)/d; the camera frame fills the canvas '
                                      '(as clay_mbmc.py); uv below are frame fractions of this camera, px = uv x canvas'),
               canvas=[W, H], frame_box_registry=list(C.FRAME_BOX),
               depth='depth.png: uint16 planar forward distance d in metres x 5000; 65535 = nothing',
               ids=dict(file=f'ids-{fr}.png', json=f'ids-{fr}.json', labels=len(ids), dtype='uint8' if len(ids) <= 255 else 'uint16',
                        rule='one label per slot id (masks.ids_masks); fixed furniture as fixed-<slot>, the shell as shell-*'),
               fixed=[dict(name=n, box=[round(t, 4) for t in b], src=s) for n, b, _, s in fixed], fixed_notes=fnotes,
               products=recs, missing=[dict(slot=s, why=w) for s, w in missing], no_product=[dict(slot=s, why=w) for s, w in nop],
               not_visible=not_visible,
               sources=dict(house_plan='docs/house-plan.json (rooms, footprint.porch, openings, windows, fixed_1_1, cameras)',
                            slots=sorted({v.get('_file') for v in sdefs.values() if v.get('_file')} |
                                         {v.get('_proposed') for v in sdefs.values() if v.get('_proposed')}),
                            selection=sel_files, brief=job.get('brief'), cards=sorted({p['card_id'] for p in prods if p['card_id']}),
                            method='clay_mbmc.py / clay_kids.py, generalised'),
               shell_note='house-plan base geometry (interior faces, 0.35 window reveals, closed leaves per the plan); style finishes '
                          '(panelling, colour blocks, stone, arches) are the brief\'s words for the plate, not drawn here',
               plate_labels=sorted(plate_lab),
               architecture=(dict(src=arch['src'], drawn=list(dict.fromkeys(arch['drawn'])),
                                  in_view=sorted(n for n in ids if n.startswith('shell-'))) if arch else None))
    C.save_json(os.path.join(out, 'clay.json'), doc)
    return doc, out


# ---------------------------------------------------------------- checks and the pilot comparison
def shell_class(n):
    """1 floor, 2 ceiling, 3 wall, 4 window, 0 anything else (furniture, products, rug); both naming schemes
    (this tool's shell-*, clay_mbmc.py's floor / wall-X0 / panelling / window-glass ...)."""
    n = n.replace('shell-', '', 1) if n.startswith('shell-') else n
    if n == 'floor':
        return 1
    if n == 'ceiling':
        return 2
    if n.startswith('window'):
        return 4
    if n.startswith('wall') or n in ('panelling', 'cap-rail', 'reveal', 'door-leaf'):
        return 3
    return 0


def classes(ids_png, ids_json):
    lab = cv2.imread(ids_png, cv2.IMREAD_UNCHANGED).astype(np.int32)
    names = json.load(open(ids_json))
    lut = np.zeros(max(names.values()) + 1, np.int32)
    for n, v in names.items():
        lut[v] = shell_class(n)
    return lut[lab]


def boundaries(cl):
    b = np.zeros(cl.shape, bool)
    for dy, dx in ((0, 1), (1, 0)):
        a, c = cl[:cl.shape[0] - dy, :cl.shape[1] - dx], cl[dy:, dx:]
        e = (a != c) & (a > 0) & (c > 0)
        b[:cl.shape[0] - dy, :cl.shape[1] - dx] |= e
    return b


def compare(mine_png, mine_json, ref_png, ref_json):
    """median distance (px) from the shell class boundaries of this clay to the same boundaries of a reference clay,
    on pixels where both maps agree on the classes around the boundary (furniture occludes differently)."""
    a, b = classes(mine_png, mine_json), classes(ref_png, ref_json)
    ba, bb = boundaries(a), boundaries(b)
    dist = cv2.distanceTransform((~bb).astype(np.uint8), cv2.DIST_L2, 5)
    sel = ba & (a > 0)
    # keep the boundary pixels whose class pair also exists in the reference within 12 px
    k = np.ones((25, 25), np.uint8)
    pres = {}
    for c in (1, 2, 3, 4):
        pres[c] = cv2.dilate((b == c).astype(np.uint8), k).astype(bool)
    keep = sel.copy()
    for c in (1, 2, 3, 4):
        keep &= ~((a == c) & ~pres[c])
    d = dist[keep]
    d = d[d < 40]
    return dict(median_px=round(float(np.median(d)), 2) if d.size else None, p90_px=round(float(np.percentile(d, 90)), 2) if d.size else None,
                n=int(d.size), share_within_4=round(float((d <= 4).mean()), 3) if d.size else None)


def offset_shift(mine_png, mine_json, ref_png, ref_json, rng=8):
    """the integer (dx, dy) shift of this clay's shell boundaries that best matches the reference's (chamfer)."""
    a, b = classes(mine_png, mine_json), classes(ref_png, ref_json)
    ba, bb = boundaries(a), boundaries(b)
    dist = cv2.distanceTransform((~bb).astype(np.uint8), cv2.DIST_L2, 5)
    ys, xs = np.nonzero(ba)
    best = None
    for dy in range(-rng, rng + 1):
        for dx in range(-rng, rng + 1):
            yy, xx = ys + dy, xs + dx
            ok = (yy >= 0) & (yy < H) & (xx >= 0) & (xx < W)
            d = dist[yy[ok], xx[ok]]
            s = float(np.median(np.minimum(d, 40)))
            if best is None or s < best[0]:
                best = (s, dx, dy)
    return dict(best_dx=best[1], best_dy=best[2], median_at_best=round(best[0], 2))


def check_job(job, out):
    import masks
    fr = job['frame']
    need = ['guide-plate.png', 'guide-hero.png', f'ids-{fr}.png', f'ids-{fr}.json', 'depth.png', 'clay.json']
    miss = [n for n in need if not os.path.exists(os.path.join(out, n))]
    if miss:
        return False, 'missing outputs: ' + ', '.join(miss)
    doc = json.load(open(os.path.join(out, 'clay.json')))
    slots = [p['slot'] for p in doc['products'] if p['px']]
    fps = masks.ids_masks(os.path.join(out, f'ids-{fr}.png'), os.path.join(out, f'ids-{fr}.json'), slots)
    bad = [s for s in slots if s not in fps or not fps[s].any()]
    if bad:
        return False, 'ids_masks did not load: ' + ', '.join(bad)
    im = cv2.imread(os.path.join(out, 'guide-plate.png'))
    dp = cv2.imread(os.path.join(out, 'depth.png'), cv2.IMREAD_UNCHANGED)
    if im is None or im.shape[:2] != (H, W) or dp is None or dp.dtype != np.uint16:
        return False, 'bad image format'
    valid = float((dp < 65535).mean())
    if valid < 0.98:
        return False, f'depth covers only {valid:.3f} of the canvas (the camera looks into the void)'
    if not slots:
        why = '; '.join(f"{p['slot']}" for p in doc['products'][:6])
        return True, (f'no product of the selection is visible in this frame (occluded or outside: {why}); plate = hero; '
                      f'no_product: {", ".join(n["slot"] for n in doc["no_product"])}; depth valid {valid:.3f}')
    return True, f'{len(slots)} slots visible, ids_masks loads all; depth valid {valid:.3f}; missing {len(doc["missing"])}'


# ---------------------------------------------------------------- contact sheets
def sheet(style, results, path):
    tw, th = 640, 360
    items = [r for r in results if r['style'] == style]
    cols = 4
    rows = max(1, math.ceil(len(items) / cols))
    sh = np.full((rows * (th + 34) + 10, cols * (tw + 10) + 10, 3), 245, np.uint8)
    for i, r in enumerate(items):
        x, y = 10 + (i % cols) * (tw + 10), 10 + (i // cols) * (th + 34)
        p = os.path.join(r['out'], 'guide-hero.png')
        im = cv2.imread(p) if os.path.exists(p) else None
        if im is not None:
            sh[y:y + th, x:x + tw] = cv2.resize(im, (tw, th), interpolation=cv2.INTER_AREA)
        lab = f"{r['room']} {r['frame']}  {'ok' if r['ok'] else 'FAIL'}  vis {r.get('n_vis', 0)} / miss {r.get('n_miss', 0)}"
        cv2.putText(sh, lab, (x + 4, y + th + 24), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (40, 40, 40) if r['ok'] else (0, 0, 200), 1, cv2.LINE_AA)
    cv2.putText(sh, '', (0, 0), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    cv2.imwrite(path, sh, [cv2.IMWRITE_JPEG_QUALITY, 85])
    return path


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('ids', nargs='*')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--style')
    ap.add_argument('--sheets', action='store_true')
    ap.add_argument('--compare', nargs=4, metavar=('IDS', 'IDS_JSON', 'REF_IDS', 'REF_IDS_JSON'))
    a = ap.parse_args(argv)
    if a.compare:
        print(json.dumps(dict(compare(*a.compare), **offset_shift(*a.compare))))
        return 0
    jobs = {j['id']: j for j in C.load('status/render-jobs.json')['jobs'] if j.get('stage') == 'clay'}
    sel = list(jobs) if a.all else a.ids
    if a.style:
        sel = [i for i in sel if jobs[i]['style'] == a.style]
    results = []
    for jid in sel:
        j = jobs.get(jid)
        if not j:
            print(jid, 'not a clay job'); continue
        try:
            doc, out = build_job(j)
            ok, why = check_job(j, out)
            results.append(dict(id=jid, style=j['style'], room=j['room'], frame=j['frame'], out=out, ok=ok, why=why,
                                n_vis=sum(1 for p in doc['products'] if p['px']), n_miss=len(doc['missing']),
                                missing=[m['slot'] for m in doc['missing']]))
        except Exception as e:  # noqa: BLE001
            results.append(dict(id=jid, style=j['style'], room=j['room'], frame=j['frame'], out=os.path.expandvars(j['output']),
                                ok=False, why=f'{type(e).__name__}: {e}'))
        r = results[-1]
        print(('OK  ' if r['ok'] else 'FAIL'), jid, '|', r['why'], '| missing:', ','.join(r.get('missing') or []))
    if a.sheets:
        root = os.path.join(C.scratch_root(), 'fb101')
        for st in sorted({r['style'] for r in results}):
            print('sheet', sheet(st, results, os.path.join(root, f'clay-sheet-{st}.jpg')))
    C.save_json(os.path.join(C.scratch_root(), 'fb101', 'clay-run.json'), results)
    return 0 if all(r['ok'] for r in results) else 1


if __name__ == '__main__':
    sys.exit(main())
