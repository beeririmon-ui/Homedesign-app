"""prep_plate_fb119.py: the prepared model input of an FB119 empty plate (the var2 B1/B2 method, generalised). Code only, 0 calls.

The var2 plates that held the camera (B2 2026-11-17, B1 2026-11-19: assets/renders/bath/warm-modern/*/tools/prep_*plate.py)
were image-to-image from a PREPARED plate, not the raw grey clay: the framing blockout recoloured through its id pass, so the
model sees the house's own materials and tones on the clay's exact geometry and only has to make it photographic.
This does the same for any FB119 frame, from clay_fb101's outputs ($HD_SCRATCH/fb101/<style>/<room>/<frame>/clay/):
  1. the plate's own label map: the clay plate is re-rendered with clay_fb101's functions (the hero ids map carries the
     products, the plate has none); each built-in gets its own label (shell-builtin#i = spec builtins[i]), so a kakel hood,
     an oak niche and an LED line get their own material. The re-render must equal guide-plate.png pixel for pixel.
  2. materials: every shell and fixed-furniture label gets its FB119 colour from
     docs/proposals/fb118-room-architecture-2026-12-18.json styles.<style>.rooms.<room> (walls, wainscot/band/splash,
     floor, ceiling, window frame, built-ins, fixed furniture: the hex given there; otherwise a keyword of that text, else
     the style's living-room reference, styles.<style>.dna), plus a texture hint in world coordinates from the clay depth:
     floor boards along the spec axis (or tiles on a grid), plaster mottle, wood grain, rubble stone, tile grid, bright glass.
  3. shading: the clay's own face shading (its k = 0.74-1.0 Lambert term, read back as clay / flat colour), a soft window
     light field, and a depth-crease occlusion (a pixel farther than its neighbourhood: inner corners, under furniture).
     Lightness comes from the target colour times that shading; a*/b* from the target, with the texture's small variation.
Outputs next to the clay (scratch): prep-plate.png (2720 x 1530), ids-plate-<frame>.png/.json (the plate labels, for
compose_plate_fb119.py) and prep.json (the material table, sources and the shading parameters).

usage: HD_SCRATCH=... python3 scripts/render/prep_plate_fb119.py [--wide 1.25] <clay job id | path/to/adhoc-job.json> [...]
--wide F: the same camera with a lens F times wider (24/F mm), written to <clay>-wF/ (guide-plate, ids-<frame>, prep-plate,
ids-plate, prep.json). plates_gemini.py --wide F sends that and crops the result back round (u0, v0): a pinhole centre crop
is exactly the 24 mm frame, and the model holds a wider frame better than a close one (FB123 sweep and the D1 prep take).
"""
from __future__ import annotations

import json
import math
import os
import re
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clay_fb101 as CF  # noqa: E402
import common as C  # noqa: E402

ARCH = 'docs/proposals/fb118-room-architecture-2026-12-18.json'
ROOM_KEY = {'hall': 'entry'}
FF_KEY = {'dining-table': 'table', 'dining-chairs': 'chairs', 'dining-bench': 'bench', 'kitchen-run': 'lower_units'}
HEX = re.compile(r'#[0-9A-Fa-f]{6}')
BAND = re.compile(r'wainscot|block|band|panel|tile|splash|kakel|tadelakt|frieze|skirting|dark band', re.I)
# material words -> (hex, texture); first match wins, so the specific words come first
WORDS = [
    (r'smoked[- ]oak', '#4E3D30', 'wood'), (r'whitened[- ]oak|white oil', '#D6BF9E', 'wood'), (r'natural oak', '#C49A6C', 'wood'),
    (r'dark mango|mango', '#5E4430', 'wood'), (r'olive', '#8A6A4C', 'wood'), (r'pine', '#9A7454', 'wood'), (r'walnut', '#6B4A33', 'wood'),
    (r'oak', '#B88E60', 'wood'), (r'cane|rattan|rush|paper-cord', '#C8A46E', 'wood'), (r'rubble|limestone|stone', '#CBB89A', 'stone'),
    (r'cotto|terracotta', '#B4683F', 'tile'), (r'kakel|tile', '#EEE8DD', 'tile'), (r'ink|black', '#2B2825', 'paint'),
    (r'limewash|lime|plaster|clay', None, 'plaster'), (r'painted|eggshell', None, 'paint'), (r'LED', '#F6EEDC', 'paint'),
]
M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
WP = np.array([0.95047, 1.0, 1.08883])


def to_lab(rgb):
    l = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    f = l @ M.T / WP
    f = np.where(f > 216 / 24389, np.cbrt(f), (24389 / 27 * f + 16) / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def from_lab(lab):
    fy = (lab[..., 0] + 16) / 116
    f = np.stack([fy + lab[..., 1] / 500, fy, fy - lab[..., 2] / 200], -1)
    xyz = np.where(f ** 3 > 216 / 24389, f ** 3, (116 * f - 16) / (24389 / 27)) * WP
    l = np.clip(xyz @ np.linalg.inv(M).T, 0, 1)
    return np.where(l <= 0.0031308, 12.92 * l, 1.055 * l ** (1 / 2.4) - 0.055)


def hex_lab(h):
    return to_lab(np.array([[int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]]))[0]


def load_job(arg):
    if arg.endswith('.json') and os.path.exists(arg):
        return json.load(open(arg))
    jobs = {j['id']: j for j in C.load('status/render-jobs.json')['jobs']}
    if arg not in jobs:
        raise SystemExit(f'{arg}: not a clay job and not an ad-hoc job file')
    return jobs[arg]


def clay_dir(job):
    return os.path.expandvars(job['output']).rstrip('/')


# ------------------------------------------------------------------ 1. the plate label map
def plate_render(job):
    """re-render the plate (no products) with a label per built-in; returns (raster, cam)"""
    orig = CF.Raster.box

    def box(self, b, rgb, name):
        if name == 'shell-builtin':
            self._bi = getattr(self, '_bi', -1) + 1
            name = f'shell-builtin#{self._bi}'
        return orig(self, b, rgb, name)

    oface = CF.Raster.face

    def face(self, poly, rgb, name, shade=True):   # FB123: a built-in drawn as faces (the lunette band) keeps its box's number
        if name == 'shell-builtin' and getattr(self, '_bi', -1) >= 0:
            name = f'shell-builtin#{self._bi}'
        return oface(self, poly, rgb, name, shade)

    CF.Raster.box = box
    CF.Raster.face = face
    try:
        hp, rooms = CF.house()
        cam, sel, sf, meta, sdefs = CF.scene_for(job)
        fixed, _ = CF.fixed_items(job['room'], sdefs, hp, job['frame'], job['style'], meta)
        fixed, _ = CF.fixed_fix(fixed, [], job)
        arch = CF.arch_for(job, hp, rooms)
        rs = CF.render(cam, hp, rooms, fixed, None, arch)
    finally:
        CF.Raster.box = orig
        CF.Raster.face = oface
    return rs, cam, arch


# ------------------------------------------------------------------ 2. materials
def word_mat(text, dflt_hex, dflt_tex='paint'):
    h = HEX.findall(text or '')
    head = re.split(r'[;,]', text or '')[0] if h else (text or '')   # the material named with the hex (first clause)
    for pat, wh, tex in WORDS:
        if re.search(pat, head, re.I):
            if tex == 'stone' and re.search(r'honed', head, re.I):
                tex = 'honed'
            return (h[0] if h else (wh or dflt_hex)), tex, (f'hex in spec' if h else f'keyword "{pat.split("|")[0]}"')
    return (h[0] if h else dflt_hex), dflt_tex, ('hex in spec' if h else 'style dna')


def materials(arch_doc, style, room, labels, builtins):
    st = arch_doc['styles'][style]
    s = st['rooms'][ROOM_KEY.get(room, room)]
    dna = st['dna']
    dna_wall = (HEX.findall(dna.get('walls', '')) or ['#F1EBE0'])[0]
    dna_floor = (HEX.findall(dna.get('floor', '')) or ['#B8895A'])[-1]
    walls = str(s.get('walls', ''))
    segs = [x.strip() for x in re.split(r';', walls) if x.strip()]
    wall_seg = next((x for x in segs if HEX.search(x) and not BAND.search(x.split('#')[0][-40:] + ' ' + x[:30])), None)
    wall_seg = wall_seg or next((x for x in segs if re.search(r'other walls|rest|above|plaster|limewash', x, re.I) and HEX.search(x)), None)
    wall_hex = (HEX.findall(wall_seg)[-1] if wall_seg else None) or dna_wall
    if style == 'nordic' and room == 'girl':
        wall_hex = '#F4F1EC'   # the 1.25-2.20 field; the block below is the wainscot label
    band_seg = next((x for x in segs if BAND.search(x) and HEX.search(x)), '')
    out = {}
    fl = s.get('floor')
    fl = fl if isinstance(fl, str) else json.dumps(fl)
    win = (s.get('window') or {}).get('frame') or dna.get('window', '')
    ce = s.get('ceiling') or {}
    ce_txt = json.dumps(ce, ensure_ascii=False)
    ff = s.get('fixed_furniture') or {}
    for lab in labels:
        if lab == 'shell-floor':
            h, tex, src = word_mat(fl, dna_floor, 'wood')
            tex = 'tile' if re.search(r'cotto|tile|cement', fl, re.I) else 'boards'
            axis = 'X' if re.search(r'along X', fl) else 'Y'
            size = [float(v) / 100 for v in (re.findall(r'(\d+)\s*x\s*\d+', fl) or ['30'])][:1] if tex == 'tile' else \
                [float((re.findall(r'boards (\d+)', fl) or re.findall(r'(\d{2}) ?(?:cm|-)', fl) or ['20'])[0]) / 100]
            out[lab] = dict(hex=HEX.findall(fl)[0] if HEX.findall(fl) else dna_floor, tex=tex, axis=axis, size_m=size[0],
                            src='spec floor' if HEX.findall(fl) else f'style dna floor ({dna_floor})', text=fl[:120])
        elif lab in ('shell-wall', 'shell-reveal'):
            out[lab] = dict(hex=wall_hex, tex='plaster', src='spec walls' if wall_seg else 'style dna walls', text=(wall_seg or dna.get('walls', ''))[:120])
        elif lab == 'shell-wainscot':
            h = (HEX.findall(band_seg) or [wall_hex])[0]
            tex = 'tile' if re.search(r'tile|kakel', band_seg, re.I) else ('honed' if re.search(r'honed', band_seg, re.I) else ('stone' if re.search(r'stone|limestone', band_seg, re.I) else 'plaster'))
            out[lab] = dict(hex=h, tex=tex, size_m=0.13, src='spec walls band', text=band_seg[:120])
        elif lab == 'shell-rail':
            out[lab] = dict(hex=(HEX.findall(band_seg) or [wall_hex])[0], tex='paint', src='spec walls (panel / band colour)', text=band_seg[:80])
        elif lab in ('shell-ceiling', 'shell-vault'):
            cdet = {k: v for k, v in (ce.get('details') or {}).items() if k != 'members'}
            h = (HEX.findall(json.dumps(cdet) + ' ' + str(ce.get('type', ''))) or [None])[0]
            if style == 'japandi' and room != 'kitchen':
                h = h or '#3E3128'
            out[lab] = dict(hex=h or wall_hex, tex='plaster', src='spec ceiling' if h else 'wall colour', text=ce_txt[:120])
        elif lab == 'shell-beam':
            h, tex, src = word_mat(ce_txt + ' ' + dna.get('ceiling', ''), '#7A5536', 'wood')
            out[lab] = dict(hex=(HEX.findall(dna.get('ceiling', '')) or [h])[0], tex='wood', src='spec ceiling / dna beams', text=ce_txt[:80])
        elif lab == 'shell-window':
            h, tex, src = word_mat(win, '#F4F1EC', 'paint')
            if re.search(r'lime colour|wall colour|painted white|white timber', win, re.I) and not HEX.search(win):
                h = wall_hex if 'lime' in win else '#F4F1EC'
            out[lab] = dict(hex=h, tex='window', src=src, text=win[:120])
        elif lab == 'shell-stone':
            out[lab] = dict(hex='#CBB89A', tex='stone', src='keyword "limestone rubble" (no hex in spec)', text=walls[:120])
        elif lab == 'shell-step':
            out[lab] = dict(hex=dna_floor, tex='paint', src='dna floor', text='')
        elif lab.startswith('shell-builtin#'):
            i = int(lab.split('#')[1])
            b = builtins[i] if i < len(builtins) else {}
            nm = b.get('name', '')
            if re.search(r'kakel', nm, re.I):
                h = (HEX.findall(walls[walls.find('kakel'):]) or ['#EEE8DD'])[0]; tex = 'tile'
                src = 'spec walls kakel'
            elif re.search(r'panel', nm, re.I):
                h = (HEX.findall(band_seg) or HEX.findall(walls) or [wall_hex])[0]; tex = 'paint'; src = 'spec walls panels'
            elif re.match(r'\W*(continuous )?LED', nm):
                h, tex, src = '#F6EEDC', 'paint', 'LED line'
            elif re.search(r'niche', nm, re.I) and re.search(r'oak|wood', nm, re.I):
                h, tex, src = word_mat(nm, '#B88E60', 'wood')
            elif re.search(r'rubble|stone', nm, re.I):
                h, tex, src = '#CBB89A', 'stone', 'keyword stone'
            else:
                h, tex, src = wall_hex, 'plaster', 'wall colour (plaster built-in)'
            out[lab] = dict(hex=h, tex=tex, src=src, text=nm[:120], size_m=0.13)
        elif lab.startswith('fixed-'):
            k = lab[6:]
            t = ff.get(FF_KEY.get(k, k)) or ff.get(k.rstrip('s')) or ''
            if re.search(r"as the boy", t) and 'boy' in st['rooms']:
                t = (st['rooms']['boy'].get('fixed_furniture') or {}).get(FF_KEY.get(k, k), t) + ' ' + t
            if not t:
                t = (st['rooms'].get('living-room', {}) or {}).get('fixed_furniture', {}).get(k, '') or dna.get('floor', '')
            h, tex, src = word_mat(t, dna_floor, 'wood')
            if tex == 'plaster':
                h = h if HEX.search(t) else wall_hex
            out[lab] = dict(hex=h, tex=tex if tex != 'plaster' else 'plaster', src=src, text=t[:120])
    for lab, m in OVR.get((style, room), {}).items():   # FB125: the rooms whose spec words the keyword table above misreads
        if lab in labels:
            out[lab] = dict(m, src='FB125 override: ' + m.get('src', 'spec text'))
    return out


# FB125 (2026-12-19): bath, entry and boy specs carry no hex in the room's own wall / floor text, so materials() fell back to
# the style dna and read the shower cladding, the mirror and the floors as wood. One row per label, from the spec words
# (docs/proposals/fb118-room-architecture-2026-12-18.json); hexes are the spec's, or an L* the spec states.
_MIRROR = dict(hex='#8F9395', tex='honed', src='mirror (shell U6): plain neutral glass, no reflection invented')
OVR = {
    ('nordic', 'bath'): {
        'shell-floor': dict(hex='#D9CDB8', tex='tile', size_m=0.6, src='oat limestone-look porcelain 60 x 120'),
        'shell-wall': dict(hex='#F4F1EC', tex='plaster', src='washable mineral #F4F1EC elsewhere'),
        'shell-ceiling': dict(hex='#F4F1EC', tex='plaster', src='flat ceiling, wall colour'),
        'fixed-shower-cladding': dict(hex='#D9CDB8', tex='honed', src='honed oat limestone #D9CDB8 in the shower'),
        'fixed-mirror': _MIRROR},
    ('japandi', 'bath'): {
        'shell-floor': dict(hex='#B9B2A8', tex='honed', src='warm grey micro-cement (8 L over #A39D93)'),
        'shell-wall': dict(hex='#B9B2A8', tex='honed', src='warm grey micro-cement, 8 L lighter than the stone #A39D93'),
        'shell-ceiling': dict(hex='#4E3D30', tex='wood', src='sealed smoked-oak slats'),
        'fixed-shower-cladding': dict(hex='#B9B2A8', tex='honed', src='monolithic micro-cement'),
        'fixed-mirror': dict(_MIRROR, src='mirror in a thin ink frame (shell)')},
    ('modern-country', 'bath'): {
        'shell-floor': dict(hex='#EDE4D3', tex='tile', size_m=0.15, src='cream matte 15 x 15 tiles'),
        'shell-wainscot': dict(hex='#B9BCA8', tex='paint', src='sage beadboard to 1.20 (dna sage #B9BCA8)'),
        'shell-rail': dict(hex='#B8895A', tex='wood', src='6 cm honey-oak plate-rail cap'),
        'shell-builtin#0': dict(hex='#EDE4D3', tex='tile', size_m=0.15, src='WC ledge clad in cream tile'),
        'fixed-shower-cladding': dict(hex='#EFE7D6', tex='tile', size_m=0.1, src='shower cream 7.5 x 15 tiles to 2.20'),
        'fixed-wc': dict(hex='#F2EFEA', tex='paint', src='white ceramic WC'),
        'fixed-vanity': dict(hex='#A9AE96', tex='paint', src='sage-painted Shaker washstand'),
        'fixed-mirror': _MIRROR},
    ('nordic', 'hall'): {
        'shell-wall': dict(hex='#F4F1EC', tex='plaster', src='plaster above the wainscot'),
        'shell-reveal': dict(hex='#F4F1EC', tex='plaster', src='plaster'),
        'shell-wainscot': dict(hex='#ECE6DC', tex='paint', src='frame-and-panel wainscot #ECE6DC eggshell'),
        'shell-rail': dict(hex='#ECE6DC', tex='paint', src='wainscot cap / picture rail, painted')},
    ('modern-country', 'hall'): {
        'shell-wainscot': dict(hex='#B9BCA8', tex='paint', src='sage V-groove wainscot to 1.10 (dna sage #B9BCA8)'),
        'shell-rail': dict(hex='#B9BCA8', tex='paint', src='wainscot cap, sage'),
        'shell-builtin#0': dict(hex='#B9BCA8', tex='paint', src='light well lined in sage V-groove boards')},
    ('boho', 'boy'): {
        'shell-wainscot': dict(hex='#969879', tex='plaster', src='light olive plaster band (L ~62)')},
    # FB126 (2026-12-19): nordic master MB0 (G-M4). materials() read #E7E2D9 (the moulded-panel infill) as the wall and the
    # wainscot, the cap as paint and the wall-colour nightstands as oak; the floor is herringbone, not boards
    ('nordic', 'master'): {
        'shell-wall': dict(hex='#F4F1EC', tex='plaster', src='rest #F4F1EC'),
        'shell-reveal': dict(hex='#F4F1EC', tex='plaster', src='rest #F4F1EC'),
        'shell-wainscot': dict(hex='#ECE6DC', tex='paint', src='G-M4 frame-and-panel wainscot to 1.25, painted #ECE6DC eggshell (Bible)'),
        'shell-rail': dict(hex='#D6BF9E', tex='wood', src='3 cm oak cap (whitened oak)'),
        'shell-floor': dict(hex='#D6BF9E', tex='herringbone', size_m=0.09, length_m=0.54, src='whitened oak herringbone 9 x 54 at 45 deg'),
        'fixed-nightstands': dict(hex='#F4F1EC', tex='paint', src='painted wall-colour boxes')},
}
# FB126: panel work the clay draws as one flat band / wall, drawn in the prep so image 1 carries it (the model then has no
# need to take it from image 2): the wainscot as frame-and-panel fields, and one applied-moulding panel on the bed wall
PANELS = {('nordic', 'master'): dict(
    wainscot=dict(label='shell-wainscot', z=(0.24, 1.10), pitch=0.62, stile=0.10),
    moulding=[dict(label='shell-wall', axis=1, val=17.66, u=(-1.80, 0.40), z=(1.45, 2.45), inside='#E7E2D9', width=0.035,
                   src='G-M4: applied-moulding panel 2.20 x 1.00 centred on the bed (X -0.70), bottom 1.45, #E7E2D9 limewash inside')],
    headboard=dict(label='fixed-bed', x=-0.70, y=17.71, z_min=0.62, src='low headboard 1.15 in two flat panels'))}
# FB125: one wall of a label in another material (nordic B2: the vanity wall X 6.25 is full-height honed limestone)
WALL_OVR = {('nordic', 'bath'): [('shell-wall', 0, 6.25, 0.06, dict(hex='#D9CDB8', tex='honed',
                                                                    src='FB125: honed oat limestone #D9CDB8 floor to ceiling on the vanity wall (X 6.25)'))]}


# ------------------------------------------------------------------ 3. texture and shading
def world(rs, cam):
    yy, xx = np.mgrid[0:CF.H, 0:CF.W].astype(np.float64)
    ok = rs.inv > 0
    d = np.where(ok, 1.0 / np.maximum(rs.inv, 1e-9), 50.0)
    xr = (xx / CF.W - cam.u0) * d / CF.FX
    Z = cam.C[2] - (yy / CF.H - cam.v0) * d / CF.FY
    X = cam.C[0] + d * cam.f[0] + xr * cam.r[0]
    Y = cam.C[1] + d * cam.f[1] + xr * cam.r[1]
    return X, Y, Z, d, ok


def gblur(a, sigma):
    """a Gaussian blur; large sigmas on a 1/8 image (the field is smooth at that scale anyway)"""
    a = a.astype(np.float32)
    if sigma < 24:
        return cv2.GaussianBlur(a, (0, 0), sigma)
    h, w = a.shape[:2]
    s = cv2.resize(a, (w // 8, h // 8), interpolation=cv2.INTER_AREA)
    s = cv2.GaussianBlur(s, (0, 0), sigma / 8)
    return cv2.resize(s, (w, h), interpolation=cv2.INTER_LINEAR)


def hashn(a, b, seed=0):
    """a per-cell pseudo random in [0, 1) from integer cell ids"""
    v = np.sin(a * 12.9898 + b * 78.233 + seed * 37.719) * 43758.5453
    return v - np.floor(v)


def noise(shape, sigma, seed):
    r = np.random.default_rng(seed).standard_normal((shape[0] // 4 + 1, shape[1] // 4 + 1)).astype(np.float32)
    r = gblur(r, max(0.6, sigma / 4))
    r = cv2.resize(r, (shape[1], shape[0]), interpolation=cv2.INTER_CUBIC)
    return r / (r.std() + 1e-6)


def texture(mat, m, X, Y, Z, d, plane):
    """(dL, da, db) fields on the mask m; plane: 'floor', 'wallx' (normal X), 'wally' (normal Y), 'other'"""
    H_, W_ = m.shape
    dL = np.zeros((H_, W_)); da = np.zeros_like(dL); db = np.zeros_like(dL)
    tex = mat['tex']
    if tex == 'boards' and plane == 'floor':
        w = float(mat.get('size_m') or 0.2)
        across = X if mat.get('axis') == 'Y' else Y          # boards along Y: seams at constant X
        along = Y if mat.get('axis') == 'Y' else X
        bi = np.floor(across / w)
        L = 3.2
        ei = np.floor((along + hashn(bi, 1, 3) * L) / L)
        tone = hashn(bi, ei, 5) - 0.5
        fs = np.abs(across / w - np.round(across / w)) * w          # distance to a seam, m
        fe = np.abs((along + hashn(bi, 1, 3) * L) / L - np.round((along + hashn(bi, 1, 3) * L) / L)) * L
        px_m = d / (CF.FX * CF.W)                                   # metres per pixel at that depth
        seam = np.clip(1.4 - np.minimum(fs, fe) / np.maximum(px_m, 1e-4), 0, 1)
        grain = noise(m.shape, 3, 11) * 0.6
        dL = tone * 5.0 + grain - seam * 9.0
        db = tone * 1.6
    elif tex == 'herringbone' and plane == 'floor':   # FB126: planks w x l at 45 deg, columns of width l cos45 along Y
        w = float(mat.get('size_m') or 0.09); l = float(mat.get('length_m') or 0.54)
        cw = l * 0.7071
        c = np.floor(X / cw)
        par = np.mod(c, 2)
        q = np.where(par == 0, X + Y, X - Y) / 1.4142 + par * w / 2       # across the planks of the column
        pi = np.floor(q / w)
        tone = hashn(c, pi, 5) - 0.5
        fq = np.abs(q / w - np.round(q / w)) * w
        fc = np.abs(X / cw - np.round(X / cw)) * cw
        px_m = d / (CF.FX * CF.W)
        seam = np.clip(1.4 - np.minimum(fq, fc) / np.maximum(px_m, 1e-4), 0, 1)
        dL = tone * 5.0 + noise(m.shape, 3, 11) * 0.6 - seam * 8.0
        db = tone * 1.6
    elif tex == 'tile':
        s = float(mat.get('size_m') or 0.3)
        if plane == 'floor':
            u, v = X, Y
        elif plane == 'wallx':
            u, v = Y, Z
        else:
            u, v = X, Z
        iu, iv = np.floor(u / s), np.floor(v / s)
        tone = hashn(iu, iv, 7) - 0.5
        fu = np.abs(u / s - np.round(u / s)) * s
        fv = np.abs(v / s - np.round(v / s)) * s
        px_m = d / (CF.FX * CF.W)
        joint = np.clip(1.2 - np.minimum(fu, fv) / np.maximum(px_m * 1.2, 1e-4), 0, 1)
        jL = 6.0 if hex_lab(mat['hex'])[0] < 80 else 7.0
        dL = tone * 4.0 + joint * (jL if hex_lab(mat['hex'])[0] < 60 else -jL)
        db = tone * 1.5
    elif tex == 'plaster':
        dL = noise(m.shape, 60, 21) * 0.7 + noise(m.shape, 12, 22) * 0.3
        db = noise(m.shape, 80, 23) * 0.4
    elif tex == 'honed':
        dL = noise(m.shape, 30, 35) * 1.2 + noise(m.shape, 5, 36) * 0.6
        db = noise(m.shape, 50, 37) * 0.5
    elif tex == 'stone':
        n1 = noise(m.shape, 22, 31)
        dL = np.where(n1 > 0.9, -9.0, 0.0) + noise(m.shape, 40, 32) * 5.0 + noise(m.shape, 6, 33) * 1.5
        db = noise(m.shape, 30, 34) * 2.0
        dL = cv2.GaussianBlur(dL.astype(np.float32), (0, 0), 2)
    elif tex == 'wood':
        g = noise((m.shape[0] // 6 + 1, m.shape[1]), 2, 41)
        g = cv2.resize(g, (m.shape[1], m.shape[0]), interpolation=cv2.INTER_LINEAR)
        dL = g * 1.8
        db = g * 0.5
    return dL, da, db


def plane_of(rs, X, Y, Z):
    """per-pixel plane class from the world gradient (floor: Z constant ~0; a wall: X or Y constant)"""
    gx = [np.abs(cv2.Sobel(v.astype(np.float32), cv2.CV_32F, 1, 0)) + np.abs(cv2.Sobel(v.astype(np.float32), cv2.CV_32F, 0, 1)) for v in (X, Y, Z)]
    k = np.argmin(np.stack(gx), 0)          # the coordinate that stays constant on the face
    return k   # 0: X const (wallx), 1: Y const (wally), 2: Z const (floor/ceiling/tops)


def draw_panels(pn, rs, names, X, Y, Z, d, pk, out, shade, ao, lf):
    """FB126: frame-and-panel fields in the wainscot and applied-moulding panels, in world metres (L* steps only)"""
    px_m = d / (CF.FX * CF.W)
    rec = {}
    wn = pn.get('wainscot')
    if wn and wn['label'] in names:
        mm = rs.lab == names[wn['label']]
        u = np.where(pk == 0, Y, X)                       # along the wall
        z0, z1 = wn['z']
        p, st = wn['pitch'], wn['stile']
        fu = np.mod(u, p)
        field = mm & (Z > z0) & (Z < z1) & (fu > st / 2) & (fu < p - st / 2)
        dz = np.minimum(Z - z0, z1 - Z); du = np.minimum(fu - st / 2, p - st / 2 - fu)
        edge = field & (np.minimum(dz, du) < 2.2 * px_m + 0.012)
        near = np.argmin(np.stack([z1 - Z, fu - st / 2, Z - z0, p - st / 2 - fu]), 0)   # top, left, bottom, right
        top_left = edge & (near <= 1)
        out[field, 0] -= 1.5
        out[edge & top_left, 0] -= 7.0
        out[edge & ~top_left, 0] += 3.0
        rec['wainscot_fields'] = dict(px=int(field.sum()), z=wn['z'], pitch_m=p, stile_m=st)
    for mo in pn.get('moulding', []):
        if mo['label'] not in names:
            continue
        mm = (rs.lab == names[mo['label']]) & (pk == mo['axis']) & (np.abs((X, Y)[mo['axis']] - mo['val']) < 0.06)
        u = X if mo['axis'] == 1 else Y
        (u0, u1), (z0, z1), wd = mo['u'], mo['z'], mo['width']
        ins = mm & (u > u0) & (u < u1) & (Z > z0) & (Z < z1)
        dist = np.minimum(np.minimum(u - u0, u1 - u), np.minimum(Z - z0, z1 - Z))
        band = ins & (dist < wd)
        inner = ins & ~band
        t = hex_lab(mo['inside'])
        f = shade[inner] ** 1.3 / 0.93 * (0.88 + 0.16 * lf[inner]) * ao[inner]
        out[inner, 0] = np.clip(116 * np.cbrt(np.clip(((t[0] + 16) / 116) ** 3 * f, 1e-6, 1)) - 16 + noise(inner.shape, 60, 24)[inner] * 0.8, 2, 99)
        out[inner, 1], out[inner, 2] = t[1], t[2]
        lo = band & ((Z - z0 < wd) | (u - u0 < wd))
        out[band, 0] += 2.5                                   # the moulding catches the light
        out[band & (dist > wd - 2.2 * px_m), 0] -= 8.0        # its inner shadow line
        out[lo & (dist < 2.2 * px_m), 0] -= 5.0
        rec[f"moulding@{'XY'[mo['axis']]}={mo['val']}"] = dict(px=int(ins.sum()), u=mo['u'], z=mo['z'], src=mo['src'])
    hb = pn.get('headboard')
    if hb and hb['label'] in names:   # the low headboard in two flat panels: one groove on the bed axis
        mm = (rs.lab == names[hb['label']]) & (Z > hb['z_min']) & (pk == 1) & (np.abs(Y - hb['y']) < 0.08)
        g = mm & (np.abs(X - hb['x']) < np.maximum(1.6 * px_m, 0.006))
        out[g, 0] -= 9.0
        rec['headboard_groove'] = dict(px=int(g.sum()), x=hb['x'], src=hb['src'])
    return rec


def prep(job, arch_doc, wide=None):
    cd = clay_dir(job)
    fr = job['frame']
    if wide:   # the same camera with a wider lens (FX / wide); the centre crop round (u0, v0) by 1/wide is the 24 mm frame
        fx0, fy0 = CF.FX, CF.FY
        CF.FX, CF.FY = fx0 / wide, fy0 / wide
        try:
            rs, cam, arch = plate_render(job)
        finally:
            CF.FX, CF.FY = fx0, fy0
        cd = f'{cd}-w{wide:g}'
        os.makedirs(cd, exist_ok=True)
        cv2.imwrite(f'{cd}/guide-plate.png', cv2.cvtColor(rs.rgb, cv2.COLOR_RGB2BGR))
        CF.write_ids(f'{cd}/ids-{fr}.png', rs.lab, rs.names)      # for clay_lines.lines() of the wide frame
        clay = rs.rgb.copy()
        CF.FX, CF.FY = fx0 / wide, fy0 / wide                      # world() below must use the same lens
    else:
        rs, cam, arch = plate_render(job)
        clay = cv2.cvtColor(cv2.imread(f'{cd}/guide-plate.png'), cv2.COLOR_BGR2RGB)
        if not (clay == rs.rgb).all():
            raise SystemExit(f"{job.get('id')}: the re-render differs from guide-plate.png (rebuild the clay first)")
    try:
        return _prep(job, arch_doc, wide, cd, fr, rs, cam, arch, clay)
    finally:
        if wide:
            CF.FX, CF.FY = fx0, fy0


def _prep(job, arch_doc, wide, cd, fr, rs, cam, arch, clay):
    names = {n: v for n, v in rs.names.items() if (rs.lab == v).any()}
    builtins = [b for b in (arch['spec'].get('builtins') or []) if b.get('box') and len(b['box']) == 6]
    mats = materials(arch_doc, job['style'], job['room'], names, builtins)
    X, Y, Z, d, ok = world(rs, cam)
    pk = plane_of(rs, X, Y, Z)
    lab_c = to_lab(clay.astype(np.float64) / 255)
    out = np.zeros_like(lab_c)
    out[..., 0] = 60
    # the clay's own Lambert term: clay / its flat colour (every label is one flat colour times k)
    shade = np.ones(clay.shape[:2])
    win = np.zeros(clay.shape[:2], bool)
    for n, v in names.items():
        mm = rs.lab == v
        Lc = lab_c[mm][:, 0]
        Yc = ((Lc + 16) / 116) ** 3
        shade[mm] = np.clip(Yc / np.percentile(Yc, 99.5), 0.6, 1)   # k / k_max: 0.74-1 on the clay's faces
        if n == 'shell-window':
            win |= mm
    # the window glass inside shell-window: the clay's blue-grey glass (b* < 1) vs the warm frame / reveal
    glass = win & (lab_c[..., 2] < 1.5)
    frame = win & ~glass
    # light: a soft field from the glass; occlusion from depth creases
    lf = gblur(glass, 420)
    lf = lf / (lf.max() + 1e-6)
    db_ = gblur(d, 18)
    crease = np.clip((d - db_) / np.maximum(d, 0.3), 0, 0.2)
    ao = 1 - 2.2 * crease
    ao = cv2.GaussianBlur(ao.astype(np.float32), (0, 0), 4)
    rec = {}
    for n, v in names.items():
        mm = rs.lab == v
        if n == 'shell-window':
            mm = frame
        if n not in mats or not mm.any():
            continue
        mat = mats[n]
        t = hex_lab(mat['hex'])
        k = pk[mm]
        plane = 'floor' if n in ('shell-floor', 'shell-step') else ('wallx' if np.median(k) == 0 else 'wally')
        dL, da, dbb = texture(mat, mm, X, Y, Z, d, plane)
        f = shade[mm] ** 1.3 / 0.93 * (0.88 + 0.16 * lf[mm]) * ao[mm]
        # in linear light: target Y times the factor, then back to L*
        Yt = ((t[0] + 16) / 116) ** 3
        Lp = 116 * np.cbrt(np.clip(Yt * f, 1e-6, 1)) - 16 + dL[mm]
        if n.startswith('shell-builtin#') and mat['tex'] == 'plaster':   # a plaster built-in in the wall colour: a proud band / niche
            ed = cv2.morphologyEx(mm.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((7, 7), np.uint8))[mm] > 0
            Lp = Lp - 3.0 - 6.0 * ed                                         # one step darker, its outline in shadow, so it reads
            mat = dict(mat, note='3 L* under the wall, a 7 px shadow outline')
        out[mm, 0] = np.clip(Lp, 2, 99)
        out[mm, 1] = t[1] + da[mm]
        out[mm, 2] = t[2] + dbb[mm]
        rec[n] = dict(mat, px=int(mm.sum()), target_lab=[round(float(x), 1) for x in t], plane=plane)
        if n == 'fixed-bed':   # the clay's mattress (#F4F1EA, neutral) inside the bed label: a bare off-white mattress, no bedding
            mt = mm & (lab_c[..., 0] > 70) & (np.abs(lab_c[..., 2]) < 3.5)
            if mt.any():
                tm = hex_lab('#EEEAE3')
                Ym = ((tm[0] + 16) / 116) ** 3 * shade[mt] ** 1.3 / 0.93 * ao[mt]
                out[mt, 0] = 116 * np.cbrt(np.clip(Ym, 1e-6, 1)) - 16
                out[mt, 1], out[mt, 2] = tm[1], tm[2]
                rec['fixed-bed']['mattress'] = dict(hex='#EEEAE3', px=int(mt.sum()), src="the clay's mattress box (bare, no bedding)")
    for n, axis, val, tol, mat in WALL_OVR.get((job['style'], job['room']), []):   # FB125: one wall of a label
        if n not in names:
            continue
        mm = (rs.lab == names[n]) & (np.abs((X, Y)[axis] - val) < tol) & (pk == axis)
        if not mm.any():
            continue
        t = hex_lab(mat['hex'])
        dL, da, dbb = texture(mat, mm, X, Y, Z, d, 'wallx' if axis == 0 else 'wally')
        f = shade[mm] ** 1.3 / 0.93 * (0.88 + 0.16 * lf[mm]) * ao[mm]
        out[mm, 0] = np.clip(116 * np.cbrt(np.clip(((t[0] + 16) / 116) ** 3 * f, 1e-6, 1)) - 16 + dL[mm], 2, 99)
        out[mm, 1] = t[1] + da[mm]
        out[mm, 2] = t[2] + dbb[mm]
        rec[f'{n}@{"XY"[axis]}={val}'] = dict(mat, px=int(mm.sum()), target_lab=[round(float(x), 1) for x in t])
    pn = PANELS.get((job['style'], job['room']))
    if pn:
        rec['panels'] = draw_panels(pn, rs, names, X, Y, Z, d, pk, out, shade, ao, lf)
    # glass: bright, cool, a soft vertical gradient (sky above, a paler band below); kept plain so no view is invented
    if glass.any():
        yy = np.mgrid[0:clay.shape[0], 0:clay.shape[1]][0] / clay.shape[0]
        out[glass, 0] = np.clip(94 - 8 * yy[glass], 80, 96)
        out[glass, 1] = -1.0
        out[glass, 2] = -5.0 + 3 * yy[glass]
        rec['glass'] = dict(px=int(glass.sum()), L='94 at the top to 86 at the bottom', ab=[-1, '-5 to -2'])
    bg = ~np.isin(rs.lab, list(names.values()))
    out[bg] = lab_c[bg]
    rgb = from_lab(out)
    o8 = np.clip(np.rint(rgb * 255), 0, 255).astype(np.uint8)
    cv2.imwrite(f'{cd}/prep-plate.png', cv2.cvtColor(o8, cv2.COLOR_RGB2BGR))
    lab2, ids = CF.write_ids(f'{cd}/ids-plate-{fr}.png', rs.lab, rs.names)
    gl = int(max(ids.values()) + 1)
    lab2[glass] = gl
    ids['shell-window-glass'] = gl
    cv2.imwrite(f'{cd}/ids-plate-{fr}.png', lab2.astype(np.uint8))
    json.dump(ids, open(f'{cd}/ids-plate-{fr}.json', 'w'))
    doc = dict(tool='scripts/render/prep_plate_fb119.py', job=job.get('id'), style=job['style'], room=job['room'], frame=fr,
               clay=f'{cd}/guide-plate.png', spec=f"{ARCH} styles.{job['style']}.rooms.{ROOM_KEY.get(job['room'], job['room'])}",
               method='var2 B1/B2 prep_plate generalised: plate labels re-rendered, FB119 colours + world-space texture hints, '
                      'clay Lambert x window field x depth-crease occlusion, L* from the target in linear light',
               shading=dict(lambert='(k / k_max)^1.3 / 0.93', window_field='0.88 + 0.16 blur(glass, 420)', occlusion='1 - 2.2 crease, crease = (d - blur(d, 18)) / d clipped 0-0.2'),
               materials=rec, out=f'{cd}/prep-plate.png', ids=f'{cd}/ids-plate-{fr}.png',
               wide=dict(factor=wide, lens_mm=round(24 / wide, 2), u0=cam.u0, v0=cam.v0,
                         crop='centre crop round (u0, v0) by 1/factor = the 24 mm frame') if wide else None)
    json.dump(doc, open(f'{cd}/prep.json', 'w'), indent=1, ensure_ascii=False)
    return doc


def main(argv=None):
    os.chdir(os.path.dirname(os.path.dirname(HERE)))
    arch_doc = json.load(open(ARCH))
    args = list(argv or sys.argv[1:])
    wide = None
    if '--wide' in args:
        i = args.index('--wide'); wide = float(args[i + 1]); del args[i:i + 2]
    for a in args:
        doc = prep(load_job(a), arch_doc, wide)
        print(doc['job'], doc['out'])
        for n, m in doc['materials'].items():
            print(f"   {n:24s} {m.get('hex', ''):8s} {m.get('tex', ''):8s} {m.get('src', '')}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
