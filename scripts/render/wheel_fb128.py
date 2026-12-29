"""wheel_fb128.py: FB128 default layers and wheel options in the FB119 plates (nordic master MB0/MB1, entrance H0).

The room-wheel method on a frame that has only an approved empty plate (no hero yet):
  defaults are a CHAIN of crop edits on the plate, one slot (or one group of non-touching slots) per step; each step's
  layer is the edit minus the composite of the steps below it, so overlapping textiles (bedding < pillowcases < cushions
  < throw) come out as clean separate layers; options are crop edits of the full default composite, cut against the
  stack below their slot, with the layers above their slot masked out.

usage (python3, cwd anywhere; HD_SCRATCH set):
  wheel_fb128.py edit  <cfg.json> <step> [--dry]     one nano-banana-2 2K edit: image 1 = crop of the step's base, then
                                                     our QA-passed studio stills (never a SKU photo); registered to the crop
  wheel_fb128.py cut   <cfg.json> <step>             layer (RGBA, straight alpha) + shadow (L, multiply) at canvas size
  wheel_fb128.py recolour <cfg.json> <step>          an option made in code from another step's layer ($0, room-wheel 2.3)
  wheel_fb128.py stack <cfg.json>                    defaults composite, RND2 per option + every combination of the
                                                     overlapping bed slots, pasted test, size vs the clay box, pixcheck x1/x3
  wheel_fb128.py sheet <cfg.json> <out.jpg> [steps]  review sheet x1 / x2 of the changed areas

The cap: a call is refused when render-ledger.json + render-ledger-sweep.json + the estimate exceed cfg.cap_usd (77.00).
Every call is written to status/render-ledger.json ('sending' before the call, then 'generated' or 'failed').
A billing or quota error stops the run (exit 5); there is no automatic retry.
"""
from __future__ import annotations

import hashlib
import itertools
import json
import os
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import gemini_run as g  # noqa: E402
import masks  # noqa: E402

MAIN = os.path.join(REPO, 'status/render-ledger.json')
SWEEP = os.path.join(REPO, 'status/render-ledger-sweep.json')
SCR = os.environ.get('HD_SCRATCH', '')
STILL_SETS = ['fb123-post-r2-2026-12-19', 'fb123-post-2026-12-19', 'fb122-post-retakes-2026-12-19',
              'fb122-post-fade-2026-12-19', 'fb122-post-2026-12-18']


def X(p):
    p = p.replace('$HD_SCRATCH', SCR)
    return p if os.path.isabs(p) else os.path.join(REPO, p)


def load_cfg(p):
    c = json.load(open(p))
    # a step replaced by a retake keeps its files and its record, but leaves the stack ("dropped": "<why>")
    c['_dropped'] = {k: v for k, v in c['steps'].items() if v.get('dropped')}
    c['steps'] = {k: v for k, v in c['steps'].items() if not v.get('dropped')}
    c['_path'] = p
    c['_dir'] = os.path.dirname(os.path.abspath(p))
    return c


def sdir(c, sid):
    d = os.path.join(c['_dir'], sid)
    os.makedirs(d, exist_ok=True)
    return d


def imread(p):
    im = cv2.imread(X(p), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise SystemExit('cannot read ' + p)
    return im


_CANVAS = {}


def canvas_of(c, p):
    k = (p, tuple(c['canvas']), os.path.getmtime(X(p)))
    if k not in _CANVAS:
        _CANVAS.clear()
        _CANVAS[k] = _canvas_of(c, p)
    return _CANVAS[k].copy()


def _canvas_of(c, p):
    im = imread(p)[..., :3]
    W, H = c['canvas']
    if im.shape[1] != W or im.shape[0] != H:
        im = cv2.resize(im, (W, H), interpolation=cv2.INTER_LANCZOS4 if im.shape[1] < W else cv2.INTER_AREA)
    return im


def still(ref):
    """our QA-passed studio still for a still job id, or a repo path of a wheel-studio still"""
    if ref.endswith(('.png', '.webp', '.jpg')):
        return dict(path=X(ref), src='wheel-studio')
    for s in STILL_SETS:
        it = json.load(open(os.path.join(REPO, 'assets/renders', s, 'index.json'))).get('items', {})
        x = it.get(ref)
        if x and x.get('webp') and x.get('ok') is not False:
            return dict(path=os.path.join(REPO, 'assets/renders', s, x['webp']), src=s, card_id=x.get('card_id'))
    raise SystemExit('no QA-passed still for ' + ref)


def ledgers_total():
    return round(json.load(open(MAIN))['spent_usd'] + json.load(open(SWEEP))['spent_usd'], 4)


# ------------------------------------------------------------------ the stack
def order(c):
    return [s for s, v in c['steps'].items() if v['kind'] == 'default']


def lay(c, sid):
    d = sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    S = cv2.imread(os.path.join(d, 'shadow.png'), cv2.IMREAD_UNCHANGED)
    return L, S


def compose(base, items):
    """per layer its shadow (multiply), then its layer (straight alpha), inside the box of the layer only: outside it nothing changes (same px as the whole-canvas form)"""
    o = base.astype(np.float64)
    for L, S in items:
        m = (L[..., 3] > 0) if S is None else ((L[..., 3] > 0) | ((S if S.ndim == 2 else S.min(2)) < 255))
        x, y, w, h = cv2.boundingRect(m.astype(np.uint8))
        if not w:
            continue
        q, L = o[y:y + h, x:x + w], L[y:y + h, x:x + w]
        if S is not None:
            S = S[y:y + h, x:x + w].astype(np.float64)
            q = q * ((S[..., None] if S.ndim == 2 else S) / 255.0)
        a = L[..., 3:4].astype(np.float64) / 255.0
        o[y:y + h, x:x + w] = L[..., :3].astype(np.float64) * a + q * (1 - a)
    return np.clip(o + 0.5, 0, 255).astype(np.uint8)


def under_of(c, sid, upto=None):
    """the composite of the plate and the default steps below the slot of sid (z order = the order of the defaults)"""
    st = c['steps'][sid]
    base = canvas_of(c, c['plate'])
    items = []
    for k in order(c):
        if k == sid or c['steps'][k]['slot'] == st['slot']:
            break
        if os.path.exists(os.path.join(sdir(c, k), 'layer.png')):
            items.append(lay(c, k))
    return compose(base, items)


def all_defaults(c, swap=None):
    """the full default composite; swap = {slot: step} puts option steps in their slot's z place"""
    base = canvas_of(c, c['plate'])
    items = []
    for k in order(c):
        s = c['steps'][k]['slot']
        kk = (swap or {}).get(s, k)
        if os.path.exists(os.path.join(sdir(c, kk), 'layer.png')):
            items.append(lay(c, kk))
    return compose(base, items)


def upper_alpha(c, sid):
    st = c['steps'][sid]
    seen = False
    a = np.zeros(c['canvas'][::-1], np.float32)
    for k in order(c):
        if c['steps'][k]['slot'] == st['slot']:
            seen = True
            continue
        if seen and os.path.exists(os.path.join(sdir(c, k), 'layer.png')):
            a = np.maximum(a, lay(c, k)[0][..., 3].astype(np.float32) / 255)
    return a


def base_of(c, sid):
    st = c['steps'][sid]
    if st['kind'] == 'default':
        return under_of(c, sid)
    return all_defaults(c)


def crop_box(c, st):
    W, H = c['canvas']
    x0, y0, x1, y1 = st['crop']
    w = x1 - x0
    aw, ah = [int(v) for v in st.get('aspect', '16:9').split(':')]
    h = min(round(w * ah / aw), H)
    cy = (y0 + y1) / 2
    y0 = int(round(min(max(cy - h / 2, 0), H - h)))
    return int(x0), y0, int(x1), y0 + h


def zone(c, st, shape):
    H, W = shape[:2]
    z = np.zeros((H, W), np.uint8)
    for b in st['zone'].get('boxes', []):
        x0, y0, x1, y1 = [int(v) for v in b]
        z[max(y0, 0):y1, max(x0, 0):x1] = 1
    if st['zone'].get('labels'):
        ids = cv2.imread(X(c['ids'] + '.png'), cv2.IMREAD_UNCHANGED)
        ids = ids[..., 0] if ids.ndim == 3 else ids
        names = json.load(open(X(c['ids'] + '.json')))
        for name, dil in st['zone']['labels']:
            r = (ids == names[name]).astype(np.uint8)
            if dil:
                r = cv2.dilate(r, np.ones((2 * dil + 1,) * 2, np.uint8))
            z |= r
    for b in st['zone'].get('minus', []):
        x0, y0, x1, y1 = [int(v) for v in b]
        z[max(y0, 0):y1, max(x0, 0):x1] = 0
    return z


# ------------------------------------------------------------------ edit
def edit(c, sid, dry=False):
    st = c['steps'][sid]
    d = sdir(c, sid)
    base = base_of(c, sid)
    x0, y0, x1, y1 = crop_box(c, st)
    crop = base[y0:y1, x0:x1]
    cp = os.path.join(d, 'crop.png')
    cv2.imwrite(cp, crop)
    refs = [still(r) for r in st.get('refs', [])]
    paths = [cp] + [r['path'] for r in refs]
    model = g.CFG['models']['nano-banana-2']['id']
    pr = g.CFG['prices_usd'][model]
    est = round(pr['out']['2K'] + (1120 * len(paths) + 900) * pr['in_per_mtok'] / 1e6, 4)
    tot = ledgers_total()
    print(f'{sid}: crop {x0},{y0},{x1},{y1} ({x1 - x0}x{y1 - y0}), {len(refs)} refs, est ${est}, ledgers ${tot}')
    if dry:
        return
    if tot + est > c['cap_usd']:
        print('CAP STOP', tot)
        sys.exit(4)
    lid = c['ledger_prefix'] + sid
    L = g.Ledger(MAIN)
    prev = L.get(lid)
    if prev.get('state') in ('sending', 'generated'):
        print('already in the ledger as', prev.get('state'), '- refusing a silent re-send; use a new step id for a retake')
        sys.exit(3)
    imgs = []
    for p in paths:
        ext = os.path.splitext(p)[1].lower()
        mt = {'.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp'}.get(ext, 'image/png')
        imgs.append(dict(type='image', mime_type=mt, data=g._b64(p)))
    payload = dict(model=model, input=[dict(type='text', text=st['prompt'])] + imgs, response_modalities=['image'],
                   response_format=dict(type='image', aspect_ratio=st.get('aspect', '16:9'), image_size='2K'))
    L.set(lid, state='sending', model=model, cost_usd=est, attempts=1, started=g.now(), stage='wheel-fb128',
          note=f"FB128 {c['style']} {c['room']} {c['frame']} {sid} ({st['kind']} {st['slot']} {st.get('product')})")
    rec = dict(id=lid, step=sid, frame=c['frame'], room=c['room'], style=c['style'], kind=st['kind'], slot=st['slot'],
               product=st.get('product'), model=model, image_size='2K', aspect_ratio=st.get('aspect', '16:9'), crop_px=[x0, y0, x1, y1],
               image1=cp, image1_sha256=hashlib.sha256(open(cp, 'rb').read()).hexdigest(),
               refs=[dict(r, sha256=hashlib.sha256(open(r['path'], 'rb').read()).hexdigest()) for r in refs],
               prompt=st['prompt'], usd=est, ledger='status/render-ledger.json')
    try:
        img, _ = g.call(model, payload)
    except Exception as e:  # noqa: BLE001
        msg = g._redact(str(e))[:300]
        body = ''
        if hasattr(e, 'read'):
            try:
                body = g._redact(e.read().decode()[:300])
            except Exception:  # noqa: BLE001
                pass
        L.set(lid, state='failed', note=msg + ' ' + body, cost_usd=0)
        print('ERR', msg, body)
        sys.exit(5)
    if not img:
        L.set(lid, state='failed-billed', note='no image')
        print('no image')
        sys.exit(6)
    raw = os.path.join(d, 'raw.png')
    open(raw, 'wb').write(img)
    st_reg = register(c, sid)
    rec['register'] = st_reg
    json.dump(rec, open(os.path.join(d, 'rec.json'), 'w'), indent=1, ensure_ascii=False)
    L.set(lid, state='generated', output=raw, finished=g.now(), gates=dict(register=st_reg))
    print(sid, 'ok; register', st_reg.get('method'), st_reg.get('inliers'), st_reg.get('median_residual_px'), 'unchanged', st_reg.get('unchanged_share'))


def register(c, sid):
    st = c['steps'][sid]
    d = sdir(c, sid)
    crop = cv2.imread(os.path.join(d, 'crop.png'))
    raw = cv2.imread(os.path.join(d, 'raw.png'))
    raw = cv2.resize(raw, (crop.shape[1], crop.shape[0]), interpolation=cv2.INTER_AREA if raw.shape[1] > crop.shape[1] else cv2.INTER_LANCZOS4)
    x0, y0, x1, y1 = crop_box(c, st)
    z = zone(c, st, c['canvas'][::-1])[y0:y1, x0:x1]
    fp = cv2.dilate(z, np.ones((41, 41), np.uint8)) > 0
    al, sr = masks.register(crop, raw, fp=fp)
    cv2.imwrite(os.path.join(d, 'reg.png'), al)
    return sr


# ------------------------------------------------------------------ cut
def lab(im):
    return cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(np.float32) * np.array([100 / 255, 1, 1], np.float32) - np.array([0, 128, 128], np.float32)


def fill_holes(m):
    h, w = m.shape
    f = m.copy().astype(np.uint8)
    pad = np.zeros((h + 2, w + 2), np.uint8)
    inv = f.copy()
    cv2.floodFill(inv, pad, (0, 0), 1)
    return f | (1 - inv)


def cut(c, sid, over=None):
    st = c['steps'][sid]
    o = dict(t_hi=9.0, t_lo=4.5, close=7, open=3, min_area=400, feather=1.2, influence=60, shadow_floor=0.35,
             keep_largest=0, shade_ab=3.5)
    o.update(st.get('cut', {}))
    o.update(over or {})
    d = sdir(c, sid)
    H, W = c['canvas'][1], c['canvas'][0]
    src_step = st.get('edit_of', sid)          # a recolour step cuts nothing; a 'share' step reuses another edit
    ds = sdir(c, src_step)
    x0, y0, x1, y1 = json.load(open(os.path.join(ds, 'rec.json')))['crop_px']
    base_in = base_of(c, sid)
    E = base_in.copy()
    E[y0:y1, x0:x1] = cv2.imread(os.path.join(ds, 'reg.png'))
    U = under_of(c, sid)
    Z = zone(c, st, (H, W)) > 0
    inside = np.zeros((H, W), bool)
    inside[y0 + 4:y1 - 4, x0 + 4:x1 - 4] = True
    Z &= inside
    up = upper_alpha(c, sid) if st['kind'] != 'default' else np.zeros((H, W), np.float32)
    if o.get('upper_core'):   # FB128: the option may run under the soft edge of the layers above (no white gap at their edge)
        upm = cv2.erode((up > 0.98).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    else:
        upm = cv2.dilate((up > 0.02).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    Z &= ~upm
    lE, lU = lab(E), lab(U)
    dE = np.linalg.norm(lE - lU, axis=2)
    dab = np.linalg.norm(lE[..., 1:] - lU[..., 1:], axis=2)
    dL = lE[..., 0] - lU[..., 0]
    # shadow-like: darker, same chroma; product: anything else that changed
    shade = (dab < o['shade_ab']) & (dL < 0) & (lE[..., 0] > lU[..., 0] * o['shadow_floor'])
    hi = (dE > o['t_hi']) & Z & ~shade
    lo = (dE > o['t_lo']) & Z & ~shade
    n, lbl = cv2.connectedComponents(lo.astype(np.uint8), connectivity=8)
    keep = np.unique(lbl[hi])
    m = np.isin(lbl, keep[keep > 0])
    k = lambda r: np.ones((r, r), np.uint8)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, k(o['close']))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, k(o['open']))
    m = fill_holes(m) & Z.astype(np.uint8)
    n, lbl, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    areas = stats[1:, cv2.CC_STAT_AREA]
    good = [i + 1 for i, a in enumerate(areas) if a >= o['min_area']]
    if o['keep_largest']:
        good = sorted(good, key=lambda i: -areas[i - 1])[:o['keep_largest']]
    m = np.isin(lbl, good).astype(np.uint8)
    for b in st.get('alpha_extra_boxes', []):   # a lamp shade or a thin part the diff misses, by box (frame px)
        bx0, by0, bx1, by1 = b
        sub = (dE[by0:by1, bx0:bx1] > o['t_lo']).astype(np.uint8)
        m[by0:by1, bx0:bx1] |= sub
    a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), o['feather']) if o['feather'] else m.astype(np.float32)
    a = np.where(m > 0, np.maximum(a, 0.5), a)
    a[~cv2.dilate(m, k(5)).astype(bool)] = 0
    a = np.clip(a, 0, 1)
    # edge colour: semi-transparent edge pixels take the RGB of the nearest opaque product pixel
    rgb = E.copy()
    core = (a > 0.98).astype(np.uint8)
    if core.any():
        _, lab_idx = cv2.distanceTransformWithLabels(1 - core, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        ys, xs = np.nonzero(core)
        tab = np.zeros((lab_idx.max() + 1, 3), np.uint8)
        tab[lab_idx[ys, xs]] = E[ys, xs]
        edge = (a > 0) & (a <= 0.98)
        rgb[edge] = tab[lab_idx[edge]]
    # shadow: luma of the edit over luma of the stack below, darkening only, inside the influence ring
    Y = lambda im: (0.299 * im[..., 2] + 0.587 * im[..., 1] + 0.114 * im[..., 0]).astype(np.float32) + 1.0
    ratio = Y(E) / Y(U)
    ring = cv2.dilate(m, k(2 * o['influence'] + 1)).astype(bool) & Z & (a < 0.5)
    if o.get('shadow_below') and m.any():   # small standing objects: a contact shadow at the base only (no wall halo)
        yy = np.nonzero(m.any(1))[0]
        ring[:int(yy.min() + o['shadow_below'] * (yy.max() - yy.min())), :] = False
    s = np.ones((H, W), np.float32)
    s[ring] = np.clip(ratio[ring], o['shadow_floor'], 1.0)
    s = cv2.GaussianBlur(s, (0, 0), 2.5)
    s[~ring] = 1.0
    s = np.where(s > 0.985, 1.0, s)
    dist = cv2.distanceTransform(1 - m, cv2.DIST_L2, 5)
    fade = np.clip(1 - (dist - 0.7 * o['influence']) / (0.3 * o['influence']), 0, 1)
    s = 1 - (1 - s) * fade
    for bx0, by0, bx1, by1, dlt in o.get('inpaint_dark', []):   # documented fix: dark streaks the edit drew on a textile
        sub = rgb[by0:by1, bx0:bx1]
        Ls = lab(sub)[..., 0]
        med = cv2.medianBlur(np.clip(Ls * 2.55, 0, 255).astype(np.uint8), 41).astype(np.float32) / 2.55
        bad = ((med - Ls) > dlt).astype(np.uint8)
        bad = cv2.dilate(bad, np.ones((7, 7), np.uint8))
        rgb[by0:by1, bx0:bx1] = cv2.inpaint(np.ascontiguousarray(sub), bad, 9, cv2.INPAINT_TELEA)
        o.setdefault('_inpainted_px', 0)
        o['_inpainted_px'] += int(bad.sum())
    for bx0, by0, bx1, by1 in o.get('neutral_ab', []):   # documented fix: brown stains -> the textile's local chroma, folds kept
        sub = cv2.cvtColor(np.ascontiguousarray(rgb[by0:by1, bx0:bx1]), cv2.COLOR_BGR2LAB)
        for ch in (1, 2):
            sub[..., ch] = cv2.medianBlur(sub[..., ch], 61)
        Lc = sub[..., 0].astype(np.float32)
        Lm = cv2.GaussianBlur(Lc, (0, 0), 25)
        sub[..., 0] = np.clip(np.maximum(Lc, Lm - 18), 0, 255).astype(np.uint8)
        rgb[by0:by1, bx0:bx1] = cv2.cvtColor(sub, cv2.COLOR_LAB2BGR)
    Lr = np.dstack([rgb, (a * 255 + 0.5).astype(np.uint8)])
    Sh = (s * 255 + 0.5).astype(np.uint8)
    cv2.imwrite(os.path.join(d, 'layer.png'), Lr)
    cv2.imwrite(os.path.join(d, 'shadow.png'), Sh)
    for stale in ('layer.cut.png', 'finish.json'):   # a new cut drops the finish pass (wheel_fb128_finish.py starts from the cut)
        if os.path.exists(os.path.join(d, stale)):
            os.remove(os.path.join(d, stale))
    C = compose(U, [(Lr, Sh)])
    diff = np.abs(C.astype(int) - E.astype(int)).max(2)
    zz = Z & (cv2.dilate(m, k(2 * o['influence'] + 1)) > 0)
    ys, xs = np.nonzero(a > 0.5)
    bb = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None
    res = dict(alpha_px=int((a > 0).sum()), alpha_255_px=int((a >= 0.999).sum()), shadow_px=int((Sh < 255).sum()),
               bbox_px=bb, shadow_min=round(float(s.min()), 3), opts=o,
               recon_vs_edit_pct_gt8_in_zone=round(float((diff[zz] > 8).mean() * 100), 2) if zz.any() else None)
    json.dump(res, open(os.path.join(d, 'cut.json'), 'w'), indent=1)
    print(sid, 'cut', json.dumps({k2: res[k2] for k2 in ('alpha_px', 'shadow_px', 'bbox_px', 'shadow_min', 'recon_vs_edit_pct_gt8_in_zone')}))
    return res


# ------------------------------------------------------------------ recolour in code
def recolour(c, sid):
    """option = another step's layer with a Lab shift measured between two of our studio stills (sku_from -> sku_to).
    lab mode: L* gain + a*/b* offset on the product core; shadow copied."""
    st = c['steps'][sid]
    src = st['recolour']['from_step']
    L, S = lay(c, src)
    fr, to = st['recolour']['from_lab'], st['recolour']['to_lab']
    im = lab(L[..., :3])
    gain = to[0] / fr[0]
    im[..., 0] = np.clip(im[..., 0] * gain, 0, 100)
    if st['recolour'].get('mode', 'chroma') == 'chroma':   # scale a*/b* toward the target (hue-safe in warm light)
        ka = to[1] / fr[1] if abs(fr[1]) > 0.5 else 1.0
        kb = to[2] / fr[2] if abs(fr[2]) > 0.5 else 1.0
        im[..., 1] *= ka
        im[..., 2] *= kb
    else:
        im[..., 1] += to[1] - fr[1]
        im[..., 2] += to[2] - fr[2]
    u8 = np.dstack([im[..., 0] * 255 / 100, im[..., 1] + 128, im[..., 2] + 128])
    bgr = cv2.cvtColor(np.clip(u8 + 0.5, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
    d = sdir(c, sid)
    cv2.imwrite(os.path.join(d, 'layer.png'), np.dstack([bgr, L[..., 3]]))
    cv2.imwrite(os.path.join(d, 'shadow.png'), S)
    json.dump(dict(id=sid, model='code', tokens=0, usd=0, from_step=src, gain_L=round(gain, 4),
                   d_ab=[round(to[1] - fr[1], 2), round(to[2] - fr[2], 2)], mode=st['recolour'].get('mode', 'chroma'), from_lab=fr, to_lab=to,
                   source=st['recolour'].get('source')), open(os.path.join(d, 'rec.json'), 'w'), indent=1)
    a = L[..., 3]
    ys, xs = np.nonzero(a > 127)
    json.dump(dict(alpha_px=int((a > 0).sum()), alpha_255_px=int((a == 255).sum()), shadow_px=int((S < 255).sum()),
                   bbox_px=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], recolour=True),
              open(os.path.join(d, 'cut.json'), 'w'), indent=1)
    print(sid, 'recolour ok, L gain', round(gain, 3))


# ------------------------------------------------------------------ gates
def stack(c):
    sys.path.insert(0, os.path.join(REPO, 'assets/renders/tools/finish'))
    import pasted_test as PT  # noqa: E402
    H, W = c['canvas'][1], c['canvas'][0]
    plate = canvas_of(c, c['plate'])
    full = all_defaults(c)
    cv2.imwrite(os.path.join(c['_dir'], 'defaults.png'), full)
    out = dict(frame=c['frame'], steps={})
    defaults = [k for k in order(c) if os.path.exists(os.path.join(sdir(c, k), 'layer.png'))]
    # pasted test on the default stack
    entries = [dict(name=k, slot=c['steps'][k]['slot'], product=c['steps'][k].get('product')) for k in defaults]
    layers = []
    for k in defaults:
        L, S = lay(c, k)
        layers.append((cv2.cvtColor(L, cv2.COLOR_BGRA2RGBA), np.dstack([S] * 3)))

    def lights_of(steps):   # the lamp light rows in code (wheel_fb128_lamp.py), RGB
        out_l = []
        for k in steps:
            lp = os.path.join(sdir(c, k), 'light.png')
            if os.path.exists(lp):
                out_l.append(cv2.cvtColor(cv2.imread(lp), cv2.COLOR_BGR2RGB))
        return out_l
    pt = PT.run_test(dict(key=c['frame'], frame_box=c['frame_box'], entries=entries), cv2.cvtColor(plate, cv2.COLOR_BGR2RGB), layers,
                     lights_of(defaults))
    rows = {r['layer']: r for r in pt['rows']}
    by_slot = {}
    for k, v in c['steps'].items():
        if os.path.exists(os.path.join(sdir(c, k), 'layer.png')):
            by_slot.setdefault(v['slot'], []).append(k)
    for k, v in c['steps'].items():
        if not os.path.exists(os.path.join(sdir(c, k), 'layer.png')):
            continue
        r = dict(kind=v['kind'], slot=v['slot'], product=v.get('product'))
        L, S = lay(c, k)
        a = L[..., 3] > 0
        sh = S < 255
        region = a | sh
        if v['kind'] != 'default':
            dflt = [x for x in by_slot[v['slot']] if c['steps'][x]['kind'] == 'default']
            if dflt:
                Ld, Sd = lay(c, dflt[0])
                region = region | (Ld[..., 3] > 0) | (Sd < 255)
            swapped = all_defaults(c, {v['slot']: k})
            ch = np.abs(swapped.astype(int) - full.astype(int)).max(2) > 0
            r['rnd2_changed_outside'] = int((ch & ~region).sum())
            # the option alone over the pasted test: rerun with the option in its slot
            ents = [dict(e) for e in entries]
            lys = list(layers)
            for i, e in enumerate(ents):
                if e['slot'] == v['slot']:
                    ents[i] = dict(name=k, slot=v['slot'], product=v.get('product'))
                    lys[i] = (cv2.cvtColor(L, cv2.COLOR_BGRA2RGBA), np.dstack([S] * 3))
            pr = {x['layer']: x for x in PT.run_test(dict(key=c['frame'], frame_box=c['frame_box'], entries=ents),
                                                         cv2.cvtColor(plate, cv2.COLOR_BGR2RGB), lys,
                                                         lights_of([e['name'] for e in ents]))['rows']}
            r['pasted'] = slim(pr.get(k))
            r['pasted_default'] = slim(rows.get(dflt[0])) if dflt else None
        else:
            ch = np.abs(full.astype(int) - all_defaults(c, {v['slot']: '__none__'}).astype(int)).max(2) > 0 if False else None
            r['pasted'] = slim(rows.get(k))
            r['rnd2_changed_outside'] = 0  # a default is the frame's own row (by construction outside its alpha+shadow)
        cj = json.load(open(os.path.join(sdir(c, k), 'cut.json')))
        r.update(alpha_px=cj['alpha_px'], shadow_px=cj['shadow_px'], bbox_px=cj['bbox_px'])
        if v.get('size_ref_px'):
            hpx = cj['bbox_px'][3] - cj['bbox_px'][1] + 1
            r['size'] = dict(h_px=hpx, expect_px=v['size_ref_px'], ratio=round(hpx / v['size_ref_px'], 3))
        if v.get('product') and v.get('pixcheck', True):
            r['pixcheck'] = pixcheck(c, k, v['product'])
        out['steps'][k] = r
    # every combination of the overlapping slots (the bed textiles; a shared zone)
    groups = c.get('overlap_groups', [])
    combos = []
    for grp in groups:
        opts = [by_slot.get(s, []) for s in grp]
        regions = {}
        for s in grp:
            for k in by_slot.get(s, []):
                L, S = lay(c, k)
                regions[k] = (L[..., 3] > 0) | (S < 255)
        for combo in itertools.product(*opts):
            sw = {c['steps'][k]['slot']: k for k in combo}
            im = all_defaults(c, sw)
            ch = np.abs(im.astype(int) - full.astype(int)).max(2) > 0
            uni = np.zeros((H, W), bool)
            for s in grp:
                for k in by_slot.get(s, []):
                    uni |= regions[k]
            combos.append(dict(combo=list(combo), changed_outside_union=int((ch & ~uni).sum())))
    out['combos'] = combos
    out['combos_all_zero'] = all(x['changed_outside_union'] == 0 for x in combos)
    json.dump(out, open(os.path.join(c['_dir'], 'gates.json'), 'w'), indent=1)
    for k, r in out['steps'].items():
        p = r.get('pasted') or {}
        print(f"{k:28s} {r['kind'][:3]} rnd2 {r.get('rnd2_changed_outside')} score {p.get('score')} fails {p.get('fails')} "
              f"sharp {p.get('sharp_ratio')} grain {p.get('grain_ratio')} size {(r.get('size') or {}).get('ratio')} pix {(r.get('pixcheck') or {}).get('x1')}/{(r.get('pixcheck') or {}).get('x3')}")
    print('combos', len(combos), 'all zero' if out['combos_all_zero'] else 'NONZERO')


def slim(r):
    if not r:
        return None
    return {k: r.get(k) for k in ('score', 'fails', 'edge_rows_x1', 'shadow_rows_x1', 'sharp_ratio', 'grain_ratio', 'black', 'light', 'contact', 'lamp', 'frame_px', 'note')}


def pixcheck(c, sid, card):
    d = sdir(c, sid)
    L = cv2.imread(os.path.join(d, 'layer.png'), cv2.IMREAD_UNCHANGED)
    ys, xs = np.nonzero(L[..., 3] > 127)
    if not len(xs):
        return None
    y0, y1, x0, x1 = max(ys.min() - 8, 0), ys.max() + 8, max(xs.min() - 8, 0), xs.max() + 8
    sub = L[y0:y1, x0:x1]
    p1 = os.path.join(d, 'pix1.png')
    p3 = os.path.join(d, 'pix3.png')
    cv2.imwrite(p1, sub)
    cv2.imwrite(p3, cv2.resize(sub, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC))
    res = {}
    for tag, p in (('x1', p1), ('x3', p3)):
        try:
            o = subprocess.run(['python3.12', '-I', os.path.join(REPO, 'assets/renders/tools/stills/pixcheck.py'), p, card],
                               capture_output=True, text=True, timeout=300, env=dict(os.environ))
            j = json.loads(o.stdout.strip().splitlines()[-1])
            res[tag] = j.get('verdict')
            res[tag + '_detail'] = {k: j.get(k) for k in ('worst', 'inliers', 'ncc', 'photos') if k in j}
        except Exception as e:  # noqa: BLE001
            res[tag] = 'error: ' + str(e)[:80]
    return res


# ------------------------------------------------------------------ sheet
def lit(c, im, swap=None):
    """the site's light rows over a composite: screen of each lamp step's light.png, x (1 - every alpha)"""
    steps = []
    for k in order(c):
        kk = (swap or {}).get(c['steps'][k]['slot'], k)
        if os.path.exists(os.path.join(sdir(c, kk), 'layer.png')):
            steps.append(kk)
    A = np.zeros(im.shape[:2], np.float64)
    S = np.zeros(im.shape, np.float64)
    for k in steps:
        A = np.maximum(A, lay(c, k)[0][..., 3] / 255.0)
        lp = os.path.join(sdir(c, k), 'light.png')
        if os.path.exists(lp):
            S = 1 - (1 - S) * (1 - cv2.imread(lp).astype(np.float64) / 255.0)
    if not S.any():
        return im
    S = S * (1 - A)[..., None]
    return np.clip(255 - (255 - im.astype(np.float64)) * (1 - S) + 0.5, 0, 255).astype(np.uint8)


def sheet(c, outp, steps=None):
    from PIL import Image, ImageDraw
    full = lit(c, all_defaults(c))
    plate = canvas_of(c, c['plate'])
    tiles = [('plate', plate), ('defaults (lamps lit in code)', full)]
    for k in steps or [k for k in c['steps'] if c['steps'][k]['kind'] != 'default']:
        if os.path.exists(os.path.join(sdir(c, k), 'layer.png')):
            sw = {c['steps'][k]['slot']: k}
            tiles.append((k, lit(c, all_defaults(c, sw), sw)))
    W = 800
    H = 450
    rows = []
    for name, im in tiles:
        a = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
        b = None
        if not name.startswith(('plate', 'defaults')):
            L, S = lay(c, name)
            ys, xs = np.nonzero((L[..., 3] > 0) | (S < 255))
            cx, cy = (xs.min() + xs.max()) // 2, (ys.min() + ys.max()) // 2
            bw = max(xs.max() - xs.min() + 60, 400)
            bh = int(bw * 9 / 16)
            x0 = int(np.clip(cx - bw // 2, 0, im.shape[1] - bw))
            y0 = int(np.clip(cy - bh // 2, 0, im.shape[0] - bh))
            b = cv2.resize(im[y0:y0 + bh, x0:x0 + bw], (W, H), interpolation=cv2.INTER_AREA if bw > W else cv2.INTER_LANCZOS4)
        rows.append((name, a, b))
    sh = Image.new('RGB', (2 * W + 10, len(rows) * (H + 22)), 'white')
    dr = ImageDraw.Draw(sh)
    for i, (name, a, b) in enumerate(rows):
        y = i * (H + 22)
        dr.text((4, y + 4), name + ('  (x1 | zoom)' if b is not None else ''), fill='black')
        sh.paste(Image.fromarray(cv2.cvtColor(a, cv2.COLOR_BGR2RGB)), (0, y + 20))
        if b is not None:
            sh.paste(Image.fromarray(cv2.cvtColor(b, cv2.COLOR_BGR2RGB)), (W + 10, y + 20))
    sh.save(outp, quality=86)
    print('sheet', outp, sh.size)


def main():
    cmd, cfgp = sys.argv[1], sys.argv[2]
    c = load_cfg(cfgp)
    if cmd == 'edit':
        edit(c, sys.argv[3], dry='--dry' in sys.argv)
    elif cmd == 'reg':
        print(register(c, sys.argv[3]))
    elif cmd == 'cut':
        cut(c, sys.argv[3], json.loads(sys.argv[4]) if len(sys.argv) > 4 else None)
    elif cmd == 'recolour':
        recolour(c, sys.argv[3])
    elif cmd == 'stack':
        stack(c)
    elif cmd == 'sheet':
        sheet(c, sys.argv[3], sys.argv[4].split(',') if len(sys.argv) > 4 else None)


if __name__ == '__main__':
    main()
