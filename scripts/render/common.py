"""common.py: shared paths, data loading, cameras and projection for the FB101 render registry.

FB101 (docs/studio-rules-digest.md, 2026-12-16): every image job of every room, wheel and slot is numbered in code,
with its prompt, inputs, mask, gates, output and approval batch, so that only the image calls remain.
No network here. Python 3.11+ (stdlib only; numpy/cv2 are used by masks.py and the runner's gates).
"""
from __future__ import annotations

import glob
import json
import math
import os
import re

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
HERE = os.path.dirname(os.path.abspath(__file__))
TODAY = '2026-12-16'


def rp(*p: str) -> str:
    """Absolute path inside the repo."""
    return os.path.join(REPO, *p)


def rel(p: str) -> str:
    return os.path.relpath(p, REPO) if os.path.isabs(p) else p


def load(p: str):
    with open(p if os.path.isabs(p) else rp(p), encoding='utf-8') as f:
        return json.load(f)


def save_json(p: str, obj) -> None:
    """Atomic write (temp + rename): resume-safe."""
    p = p if os.path.isabs(p) else rp(p)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')
    os.replace(tmp, p)


def config() -> dict:
    return load(os.path.join(HERE, 'config.json'))


def scratch_root() -> str:
    """Images that have not passed a gate stay outside the repo (room-pipeline §3.7)."""
    import tempfile
    return os.environ.get('HD_SCRATCH') or os.path.join(tempfile.gettempdir(), 'hd-scratch')


# ---------------------------------------------------------------- styles, rooms
STYLES = ['nordic', 'modern-country', 'boho', 'mediterranean', 'japandi', 'warm-modern']
STYLE_NAME = {'nordic': 'Nordic', 'modern-country': 'modern country', 'boho': 'boho',
              'mediterranean': 'Mediterranean', 'japandi': 'Japandi', 'warm-modern': 'warm modern'}
ROOM_NAME = {'master': 'master bedroom', 'boy': "boy's room", 'girl': "girl's room", 'work': 'study',
             'bath': 'bathroom', 'hall': 'entrance hall and corridor', 'kitchen': 'kitchen and dining room'}
# room -> (slot files under data/slots/, selection file stems, render folder)
ROOM_FILES = {
    'master': (['master'], ['master'], 'master'),
    'boy': (['kids'], ['boy', 'kids#boy'], 'kids'),
    'girl': (['kids'], ['girl', 'kids#girl'], 'kids'),
    'work': (['work'], ['work'], 'work'),
    'bath': (['bath'], ['bath'], 'bath'),
    'hall': (['hall', 'corridor'], ['hall', 'corridor'], 'hall'),
    'kitchen': (['dining-room'], ['dining-room'], 'dining'),
}
BRIEF_ALIASES = {'master': ['master', 'bedroom'], 'kitchen': ['dining', 'kitchen'], 'hall': ['hall', 'entrance'],
                 'boy': ['boy'], 'girl': ['girl'], 'work': ['work', 'study'], 'bath': ['bath']}
KIDS_TARGET = 12
WHEEL_TARGET = 8
SAMPLE_TARGET = 3


def selection_for(style: str, room: str):
    """The approved selection(s) of a room: (merged slots dict, list of source files, top-level meta)."""
    _, stems, _ = ROOM_FILES[room]
    slots, files, meta = {}, [], {}
    for stem in stems:
        if '#' in stem:
            base, sub = stem.split('#')
            p = rp('data', 'selections', f'{base}.{style}.json')
            if not os.path.exists(p):
                continue
            d = load(p)
            rv = (d.get('rooms') or {}).get(sub)
            if not rv:
                continue
            files.append(rel(p) + '#rooms.' + sub)
            for k, v in d.items():
                if k != 'rooms':
                    meta.setdefault(k, v)
            for k, v in rv.items():
                if k != 'slots':
                    meta[k] = v
            for sid, s in rv['slots'].items():
                slots.setdefault(sid, dict(s, _src=files[-1]))
        else:
            p = rp('data', 'selections', f'{stem}.{style}.json')
            if not os.path.exists(p):
                continue
            d = load(p)
            files.append(rel(p))
            for k, v in d.items():
                if k == 'slots':
                    continue
                if k == 'frames' and 'frames' in meta:
                    meta['frames'] = list(meta['frames']) + [f for f in v if f not in meta['frames']]
                else:
                    meta.setdefault(k, v)
            for sid, s in d['slots'].items():
                slots.setdefault(sid, dict(s, _src=files[-1]))
    return slots, files, meta


# ---------------------------------------------------------------- cameras and frames
CAM_IDS = ['K-girl', 'K-boy', 'HDx', 'MB0', 'MB1', 'H0', 'HT', 'HC', 'D0', 'D1', 'D2', 'B1', 'B2', 'W0', 'C0', 'M0']
CANVAS = (2720, 1530)
FRAME_BOX = (77.49, 43.43, 2642.51, 1486.57)  # the 16:9 frame inside the canvas (house plan 1.3.x)


def norm_frame(label: str) -> str | None:
    s = re.sub(r'\(.*?\)', '', str(label)).strip()
    for c in CAM_IDS:
        if s == c or s.startswith(c + '-') or s.startswith(c + ' ') or s == c + 'N':
            return c
    return None


_CAMS = None


def cameras() -> dict:
    """Shared cameras (docs/house-plan.json cameras) + the frames registered only in the warm-modern shells
    (MB1, D0, HT, HDx, HC), which the other styles reuse (e.g. 'MB1-N ... as warm modern's MB1')."""
    global _CAMS
    if _CAMS is not None:
        return _CAMS
    hp = load('docs/house-plan.json')
    cams = {}
    for c in hp['cameras']:
        if 'lens' in c or 'u0' in c:
            cams[c['id']] = dict(loc=c['loc'], yaw=c['yaw_deg_left'], u0=c.get('u0', 0.5), v0=c.get('v0', 0.46),
                                 src='docs/house-plan.json cameras.' + c['id'])
    wm = hp['style_shells_1_3_1']['warm-modern']
    for room, rv in wm.items():
        cs = rv.get('cameras') if isinstance(rv, dict) else None
        if not isinstance(cs, dict):
            continue
        for cid, c in cs.items():
            if isinstance(c, dict) and 'loc' in c and cid not in cams:
                cams[cid] = dict(loc=c['loc'], yaw=c['yaw_deg_left'], u0=c.get('u0', 0.5), v0=c.get('v0', 0.46),
                                 src=f'docs/house-plan.json style_shells_1_3_1.warm-modern.{room}.cameras.{cid}')
    _CAMS = cams
    return cams


def project(cam: dict, pts) -> list | None:
    """House-plan projection (conventions.projection): d = f.(P-C), x = r.(P-C); u = u0 + 0.6667 x/d;
    v = v0 + 1.1852 (Hc - Z)/d. Returns [u0, u1, v0, v1] of the points in front of the camera, or None."""
    yaw = math.radians(cam['yaw'])
    f = (-math.sin(yaw), -math.cos(yaw))
    r = (math.cos(yaw), -math.sin(yaw))
    cx, cy, hc = cam['loc']
    us, vs = [], []
    for (X, Y, Z) in pts:
        dx, dy = X - cx, Y - cy
        d = f[0] * dx + f[1] * dy
        if d < 0.15:
            continue
        x = r[0] * dx + r[1] * dy
        us.append(cam['u0'] + 0.6667 * x / d)
        vs.append(cam['v0'] + 1.1852 * (hc - Z) / d)
    if len(us) < 2:
        return None
    return [min(us), max(us), min(vs), max(vs)]


def _env_radius(env: dict | None) -> float:
    if not isinstance(env, dict):
        return 0.15
    vals = []
    for k in ('d', 'w', 'dia', 'width', 'l', 'panel_w'):
        v = env.get(k)
        if isinstance(v, (int, float)):
            vals.append(v)
        elif isinstance(v, list) and v and isinstance(v[-1], (int, float)):
            vals.append(v[-1])
    return (max(vals) / 200.0) if vals else 0.15


def plan_points(slot: dict, y_off: float = 0.0):
    """3D sample points of a slot's plan_m (the shapes used in data/slots/*.json)."""
    pm = slot.get('plan_m')
    if not isinstance(pm, dict):
        return None
    z = pm.get('z')
    if not (isinstance(z, list) and len(z) == 2 and all(isinstance(t, (int, float)) for t in z)):
        return None
    pts = []
    if isinstance(pm.get('x'), list) and isinstance(pm.get('y'), list):
        for X in pm['x'][:2]:
            for Y in pm['y'][:2]:
                for Z in z:
                    pts.append((X, Y + y_off, Z))
    elif isinstance(pm.get('x'), list) and isinstance(pm.get('stacks_y'), list):
        for ys in pm['stacks_y']:
            for X in pm['x'][:2]:
                for Y in ys[:2]:
                    for Z in z:
                        pts.append((X, Y + y_off, Z))
    else:
        centers = pm.get('centers') or ([pm['center']] if isinstance(pm.get('center'), list) else None) \
            or pm.get('plates') or ([pm['plate']] if isinstance(pm.get('plate'), list) else None)
        if not centers:
            return None
        rr = _env_radius(slot.get('envelope_cm'))
        for c in centers:
            if not (isinstance(c, list) and len(c) >= 2 and all(isinstance(t, (int, float)) for t in c[:2])):
                continue
            for dx in (-rr, rr):
                for dy in (-rr, rr):
                    for Z in z:
                        pts.append((c[0] + dx, c[1] + dy + y_off, Z))
    pts = [p for p in pts if all(isinstance(t, (int, float)) for t in p)]
    return pts or None


def clip_box(b):
    if not b:
        return None
    u0, u1, v0, v1 = max(0.0, b[0]), min(1.0, b[1]), max(0.0, b[2]), min(1.0, b[3])
    if u1 - u0 < 0.004 or v1 - v0 < 0.004:
        return None
    return [round(u0, 4), round(u1, 4), round(v0, 4), round(v1, 4)]


def uv_to_px(box, canvas=CANVAS, frame_box=FRAME_BOX):
    """[u0,u1,v0,v1] in the 16:9 frame -> pixel [x0,y0,x1,y1] on the canvas."""
    fx0, fy0, fx1, fy1 = frame_box
    sx, sy = canvas[0] / CANVAS[0], canvas[1] / CANVAS[1]
    w, h = (fx1 - fx0), (fy1 - fy0)
    return [int(round((fx0 + box[0] * w) * sx)), int(round((fy0 + box[2] * h) * sy)),
            int(round((fx0 + box[1] * w) * sx)), int(round((fy0 + box[3] * h) * sy))]


# ---------------------------------------------------------------- product cards
_CARDS = None


def cards() -> dict:
    global _CARDS
    if _CARDS is None:
        _CARDS = {}
        for f in glob.glob(rp('data', 'products', '**', '*.json'), recursive=True):
            try:
                d = load(f)
            except Exception:
                continue
            if isinstance(d, dict) and d.get('id'):
                _CARDS[d['id']] = dict(d, _path=rel(f))
    return _CARDS


_ECON = None


def economics() -> dict:
    global _ECON
    if _ECON is None:
        p = rp('data', 'economics', 'products.json')
        _ECON = load(p).get('products', {}) if os.path.exists(p) else {}
    return _ECON


_STILLS = None


def stills_index() -> dict:
    """card_id -> list of existing studio stills (any style): {png, option, sku, measured_lab, manifest}."""
    global _STILLS
    if _STILLS is not None:
        return _STILLS
    idx = {}
    for f in sorted(glob.glob(rp('assets', 'renders', 'wheel-studio', '*', 'manifest*.json'))):
        if f.endswith('-qa.json'):
            continue
        try:
            d = load(f)
        except Exception:
            continue
        style = f.split(os.sep)[-2]
        vs = d.get('variants')
        if isinstance(vs, list):
            for v in vs:
                for p in v.get('products') or []:
                    chk = v.get('check') or {}
                    idx.setdefault(p.get('card_id'), []).append(dict(
                        png=v.get('png'), option=p.get('option'), sku=p.get('sku'), style=style,
                        measured_lab=chk.get('sku_lab'), render_lab=chk.get('render_lab'), manifest=rel(f),
                        variant=v.get('variant')))
        elif isinstance(d, dict):
            for k, v in d.items():
                if isinstance(v, dict) and v.get('file'):
                    idx.setdefault(k, []).append(dict(
                        png=rel(os.path.join(os.path.dirname(f), v['file'])), option=None, sku=None, style=style,
                        measured_lch=v.get('LCh'), manifest=rel(f), variant=k))
    _STILLS = idx
    return idx


def slug(s: str) -> str:
    return re.sub(r'[^a-z0-9]+', '-', str(s).lower()).strip('-')
