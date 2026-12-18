"""masks.py: masks from a parent image plus slot geometry (FB101), with the room-pipeline 3.9 method.

usage:
  python3 scripts/render/masks.py prep <job_id> [--parent img] [--ids ids.png --ids-json ids.json] [--out dir]
      crop 16:9 around the slot footprint of the job's mask spec (room-wheel 3.2), the full-canvas mask and the crop
      mask; writes crop.png (upscaled to 2560 wide), mask.png, mask-crop.png, prep.json
  python3 scripts/render/masks.py paste <prep.json> <edit.png> <out_dir>
      register the edit to the crop (SIFT affine, ECC fallback), tone per channel on unchanged pixels, alpha from the
      edit-vs-parent difference inside the dilated footprint, morphology, the largest component(s), feather; edge RGB
      from the nearest opaque pixel (3.9); writes layer.png (RGBA canvas), reg.json
  python3 scripts/render/masks.py split <hero.png> <plate.png> <ids.png> <ids.json> <out_dir>
      stage-3 split of a whole frame: per slot alpha from hero - toned plate inside the clay footprint (w4mask method),
      luma-only shadows (floor 0.85), and the composite check pct_gt2 (target <= 1%)
  python3 scripts/render/masks.py edgefit <a.png> <b.png>      camera-fit gate: median edge distance in px
  python3 scripts/render/masks.py boxes <hero_job_id> <out.png> the product-box guide (image 3 of the hero) from the slot boxes,
      when the clay guide-hero.png is not there
  python3 scripts/render/masks.py selftest

Sources: the proven split tools w4mask.py / w4ref.py / w4build.py (modern-country kitchen, scratch mc-dining/tools/,
room-pipeline 3.9) are ported here (tone_plate, lcc_plus, fill, the dE threshold on the footprint ring, the shadow
exclusion); assets/renders/tools/wheel/edit.py is the registration and cut reference (room-wheel 3). No network.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

try:
    import cv2
except ImportError:  # pragma: no cover
    cv2 = None

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

K = lambda n: np.ones((n, n), np.uint8)  # noqa: E731


def _need_cv2():
    if cv2 is None:
        raise SystemExit('masks.py needs opencv-python (cv2)')


def read(p):
    _need_cv2()
    im = cv2.imread(p, cv2.IMREAD_COLOR)
    if im is None:
        raise SystemExit(f'cannot read {p}')
    return im


def to_canvas(im):
    """Every frame image is handled at the canvas size 2720 x 1530 (16:9)."""
    if (im.shape[1], im.shape[0]) != C.CANVAS:
        im = cv2.resize(im, C.CANVAS, interpolation=cv2.INTER_AREA if im.shape[1] > C.CANVAS[0] else cv2.INTER_CUBIC)
    return im


def labf(b):
    l = cv2.cvtColor(b, cv2.COLOR_BGR2Lab).astype(np.float32)
    l[..., 0] *= 100 / 255
    l[..., 1:] -= 128
    return l


# ---------------------------------------------------------------- footprints
ALIAS = {'bedside-sconces': ['sconce'], 'kitchen-sconce': ['sconce'], 'vanity-sconces': ['sconce'], 'framed-prints': ['framed-prints'],
         'wall-sconce': ['wall-sconce'], 'pendant': ['pendant'], 'dining-pendant': ['pendant', 'dining-pendant']}


def ids_masks(ids_png, ids_json, slot_ids, others=()):
    """clay ids map -> {slot: bool mask}; a slot owns every label equal to it or starting with '<slot>-' (or an alias
    prefix of ALIAS), except labels that belong to a longer slot id of the same room (framed-art vs framed-art-2)."""
    lab = cv2.imread(ids_png, cv2.IMREAD_UNCHANGED)
    if lab is None:
        return {}
    if lab.ndim == 3:
        lab = lab[..., 0] if (lab[..., 0] == lab[..., 1]).all() else (lab[..., 2].astype(np.int32) << 16 | lab[..., 1].astype(np.int32) << 8 | lab[..., 0])
    lab = cv2.resize(lab.astype(np.int32).astype(np.float32), C.CANVAS, interpolation=cv2.INTER_NEAREST).astype(np.int32) \
        if (lab.shape[1], lab.shape[0]) != C.CANVAS else lab.astype(np.int32)
    names = json.load(open(ids_json))
    out = {}
    longer = [o for o in others if o not in slot_ids]
    for s in slot_ids:
        pref = [s] + ALIAS.get(s, [])
        vals = [v for n, v in names.items()
                if any(n == p or n.startswith(p + '-') for p in pref)
                and not any(len(o) > len(s) and (n == o or n.startswith(o + '-')) for o in longer)]
        if vals:
            out[s] = np.isin(lab, vals)
    return out


def box_mask(box_px, pad=25):
    m = np.zeros((C.CANVAS[1], C.CANVAS[0]), bool)
    x0, y0, x1, y1 = box_px
    m[max(0, y0 - pad):min(C.CANVAS[1], y1 + pad), max(0, x0 - pad):min(C.CANVAS[0], x1 + pad)] = True
    return m


def crop_box(fp, ctx=0.6, mn=(960, 540), mx=(1520, 855)):
    """16:9 crop around a footprint with context; clamped to [mn, mx] and to the canvas (room-wheel 3.2).
    A footprint larger than mx gets a crop that covers it (the size cap yields to coverage)."""
    ys, xs = np.nonzero(fp)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    w, h = (x1 - x0) * (1 + 2 * ctx), (y1 - y0) * (1 + 2 * ctx)
    w = max(w, h * 16 / 9, mn[0])
    w = min(w, mx[0]) if (x1 - x0) <= mx[0] and (y1 - y0) <= mx[1] else max(w, (x1 - x0), (y1 - y0) * 16 / 9)
    w = min(w, C.CANVAS[0])
    h = w * 9 / 16
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    X0 = int(round(min(max(cx - w / 2, 0), C.CANVAS[0] - w)))
    Y0 = int(round(min(max(cy - h / 2, 0), C.CANVAS[1] - h)))
    return [X0, Y0, X0 + int(round(w)), Y0 + int(round(h))]


def prep(spec, parent_png, out_dir, ids_png=None, ids_json=None, others=()):
    """spec = a job's 'mask' record. Writes crop.png (2560 wide), mask.png, mask-crop.png, prep.json."""
    _need_cv2()
    os.makedirs(out_dir, exist_ok=True)
    im = to_canvas(read(parent_png))
    fps = ids_masks(ids_png, ids_json, spec['slots'], others) if ids_png and ids_json and os.path.exists(ids_png) else {}
    fp = np.zeros((C.CANVAS[1], C.CANVAS[0]), bool)
    src = []
    for s in spec['slots']:
        if s in fps and fps[s].sum() >= 20:
            fp |= cv2.dilate(fps[s].astype(np.uint8), K(25)) > 0
            src.append(f'{s}: clay ids')
    if not fp.any():
        if not spec.get('box_px'):
            raise SystemExit('no footprint: neither a clay ids label nor a slot box (data/slots/proposed or the clay first)')
        fp = box_mask(spec['box_px'])
        src.append('slot box (dilated 25 px)')
    cb = crop_box(fp)
    x0, y0, x1, y1 = cb
    crop = im[y0:y1, x0:x1]
    up = cv2.resize(crop, (2560, int(round(2560 * (y1 - y0) / (x1 - x0)))), interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(os.path.join(out_dir, 'crop.png'), up)
    cv2.imwrite(os.path.join(out_dir, 'mask.png'), fp.astype(np.uint8) * 255)
    cv2.imwrite(os.path.join(out_dir, 'mask-crop.png'), cv2.resize(fp[y0:y1, x0:x1].astype(np.uint8) * 255, (up.shape[1], up.shape[0]), interpolation=cv2.INTER_NEAREST))
    rec = dict(parent=os.path.abspath(parent_png), crop_px=cb, upscale=up.shape[1] / (x1 - x0), footprint=src,
               footprint_px=int(fp.sum()), slots=spec['slots'],
               boxes_in_crop={s: _box_in_crop(spec.get('box_px'), cb) for s in spec['slots']})
    json.dump(rec, open(os.path.join(out_dir, 'prep.json'), 'w'), indent=1)
    return rec


def _box_in_crop(bp, cb):
    if not bp:
        return None
    x0, y0, x1, y1 = cb
    w, h = x1 - x0, y1 - y0
    return [round(max(0, (bp[0] - x0) / w), 3), round(min(1, (bp[2] - x0) / w), 3), round(max(0, (bp[1] - y0) / h), 3), round(min(1, (bp[3] - y0) / h), 3)]


# ---------------------------------------------------------------- registration and paste (room-wheel 3.4-3.7)
def register(ref, mov, fp=None):
    """Align mov to ref: SIFT + RANSAC affine; ECC (affine) when fewer than 40 inliers. Then per-channel tone
    (gain/offset) fitted on pixels outside the footprint. Returns (aligned, stats)."""
    g1, g2 = cv2.cvtColor(ref, cv2.COLOR_BGR2GRAY), cv2.cvtColor(mov, cv2.COLOR_BGR2GRAY)
    stats = dict(method=None, inliers=0, median_residual_px=None)
    Mx = None
    try:
        sift = cv2.SIFT_create(4000)
        k1, d1 = sift.detectAndCompute(g1, None)
        k2, d2 = sift.detectAndCompute(g2, None)
        if d1 is not None and d2 is not None and len(k1) > 10 and len(k2) > 10:
            m = cv2.BFMatcher().knnMatch(d2, d1, k=2)
            good = [a for a, b in (x for x in m if len(x) == 2) if a.distance < 0.75 * b.distance]
            if len(good) >= 12:
                src = np.float32([k2[g.queryIdx].pt for g in good])
                dst = np.float32([k1[g.trainIdx].pt for g in good])
                Mx, inl = cv2.estimateAffine2D(src, dst, ransacReprojThreshold=3.0)
                if Mx is not None:
                    inl = inl.ravel().astype(bool)
                    res = np.linalg.norm((src[inl] @ Mx[:, :2].T + Mx[:, 2]) - dst[inl], axis=1)
                    stats.update(method='sift-affine', inliers=int(inl.sum()), median_residual_px=round(float(np.median(res)), 3))
    except cv2.error:
        Mx = None
    if Mx is None or stats['inliers'] < 40:
        Mx = np.eye(2, 3, dtype=np.float32)
        try:
            _, Mx = cv2.findTransformECC(g1.astype(np.float32), g2.astype(np.float32), Mx, cv2.MOTION_AFFINE,
                                         (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), None, 5)
            stats['method'] = 'ecc-affine'
        except cv2.error:
            stats['method'] = 'identity (registration failed)'
    al = cv2.warpAffine(mov, Mx, (ref.shape[1], ref.shape[0]), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    bg = np.ones(ref.shape[:2], bool) if fp is None else ~(cv2.dilate(fp.astype(np.uint8), K(41)) > 0)
    out = al.astype(np.float32)
    for c in range(3):
        a, b = out[..., c][bg], ref[..., c][bg].astype(np.float32)
        if a.size > 100:
            A = np.vstack([a, np.ones_like(a)]).T
            gain, off = np.linalg.lstsq(A, b, rcond=None)[0]
            out[..., c] = out[..., c] * gain + off
    out = np.clip(out, 0, 255).astype(np.uint8)
    diff = np.abs(out.astype(np.int16) - ref.astype(np.int16)).max(axis=2)
    stats['unchanged_share'] = round(float((diff[bg] <= 6).mean()), 4) if bg.any() else None
    stats['affine'] = np.asarray(Mx).round(5).tolist()
    return out, stats


def lcc_plus(m, minfrac=0.03, gap=9):
    n, l, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    if n <= 1:
        return m.astype(bool)
    big = 1 + int(np.argmax(st[1:, 4]))
    main = l == big
    near = cv2.dilate(main.astype(np.uint8), K(2 * gap + 1)) > 0
    keep = main.copy()
    for i in range(1, n):
        if i != big and (st[i, 4] >= minfrac * st[big, 4] or ((l == i) & near).any() and st[i, 4] >= 20):
            keep |= l == i
    return keep


def fill_holes(m):
    cnt, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    o = np.zeros(m.shape, np.uint8)
    cv2.drawContours(o, cnt, -1, 1, -1)
    return o > 0


def alpha_from_diff(new, base, fp_core, fp):
    """3.9: alpha from the difference new - base inside the footprint, without shadows; morphology, the largest
    component(s), holes filled, feather 1-2 px."""
    dl = labf(new) - labf(base)
    dE = cv2.GaussianBlur(np.linalg.norm(dl, axis=2), (0, 0), 0.8)
    dab = np.linalg.norm(dl[..., 1:], axis=2)
    ring = fp & ~(cv2.dilate(fp_core.astype(np.uint8), K(15)) > 0)
    thr = float(np.clip(np.percentile(dE[ring], 80) * 1.5 + 3, 7, 16)) if ring.sum() > 200 else 9.0
    shadow = (dl[..., 0] < -2.5) & (dab < 3.0 + 0.12 * np.abs(dl[..., 0])) & ~(cv2.erode(fp_core.astype(np.uint8), K(5)) > 0)
    cand = (dE > thr) & fp & ~shadow
    cand |= (cv2.erode(fp_core.astype(np.uint8), K(7)) > 0) & (dE > thr * 0.6)
    k = cv2.morphologyEx(cand.astype(np.uint8), cv2.MORPH_CLOSE, K(5))
    k = cv2.morphologyEx(k, cv2.MORPH_OPEN, K(3)) > 0
    k = fill_holes(lcc_plus(k)) if k.any() else k
    a = cv2.GaussianBlur(k.astype(np.float32), (0, 0), 1.0)
    return np.clip(a, 0, 1), dict(threshold_dE=round(thr, 2), alpha_px=int(k.sum()))


def edge_rgb(img, a):
    """semi-transparent edge pixels take the RGB of the nearest opaque product pixel (3.9), never 0."""
    opaque = (a >= 0.98).astype(np.uint8)
    if not opaque.any():
        return img
    _, lab = cv2.distanceTransformWithLabels(1 - opaque, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(opaque)
    lut = np.zeros((lab.max() + 1, 3), np.uint8)
    lut[lab[ys, xs]] = img[ys, xs]
    out = img.copy()
    edge = (a > 0) & (a < 0.98)
    out[edge] = lut[lab[edge]]
    return out


def paste(prep_json, edit_png, out_dir):
    _need_cv2()
    pr = json.load(open(prep_json))
    d = os.path.dirname(prep_json)
    crop = cv2.imread(os.path.join(d, 'crop.png'))
    fpc = cv2.imread(os.path.join(d, 'mask-crop.png'), 0) > 127
    ed = cv2.imread(edit_png)
    ed = cv2.resize(ed, (crop.shape[1], crop.shape[0]), interpolation=cv2.INTER_AREA)
    al, st = register(crop, ed, fpc)
    core = cv2.erode(fpc.astype(np.uint8), K(25)) > 0
    a, ast = alpha_from_diff(al, crop, core if core.any() else fpc, fpc)
    x0, y0, x1, y1 = pr['crop_px']
    small = cv2.resize(al, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    sa = cv2.resize(a, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
    layer = np.zeros((C.CANVAS[1], C.CANVAS[0], 4), np.uint8)
    rgb = edge_rgb(small, sa)
    layer[y0:y1, x0:x1, :3] = rgb
    layer[y0:y1, x0:x1, 3] = np.round(sa * 255).astype(np.uint8)
    os.makedirs(out_dir, exist_ok=True)
    cv2.imwrite(os.path.join(out_dir, 'layer.png'), layer)
    rec = dict(registration=st, alpha=ast, crop_px=pr['crop_px'],
               gate_registration='pass' if (st['unchanged_share'] or 0) >= 0.90 and (st['median_residual_px'] is None or st['median_residual_px'] <= 1.0) else 'fail')
    json.dump(rec, open(os.path.join(out_dir, 'reg.json'), 'w'), indent=1)
    return rec


# ---------------------------------------------------------------- stage-3 split of a frame (3.9)
def tone_plate(h, pr, fp):
    bg = ~fp
    hf, pf = h.astype(np.float32), pr.astype(np.float32)
    out = pf.copy()
    w = bg.astype(np.float32)
    for c in range(3):
        num = cv2.GaussianBlur((hf[..., c] - pf[..., c]) * w, (0, 0), 45)
        den = cv2.GaussianBlur(w, (0, 0), 45)
        out[..., c] = pf[..., c] + num / np.maximum(den, 1e-3)
    return np.clip(out, 0, 255).astype(np.uint8)


def split(hero_png, plate_png, ids_png, ids_json, out_dir):
    _need_cv2()
    h, p = to_canvas(read(hero_png)), to_canvas(read(plate_png))
    names = json.load(open(ids_json))
    slots = sorted({n.rsplit('-', 1)[0] if n.rsplit('-', 1)[-1].isdigit() else n for n in names})
    fps = ids_masks(ids_png, ids_json, slots)
    U = np.zeros(h.shape[:2], bool)
    for m in fps.values():
        U |= cv2.dilate(m.astype(np.uint8), K(41)) > 0
    pt = tone_plate(h, p, U)
    os.makedirs(os.path.join(out_dir, 'layers'), exist_ok=True)
    os.makedirs(os.path.join(out_dir, 'shadows'), exist_ok=True)
    comp = pt.astype(np.float32)
    rows = {}
    alpha_all = np.zeros(h.shape[:2], np.float32)
    for s, m in fps.items():
        if m.sum() < 20:
            continue
        fp = cv2.dilate(m.astype(np.uint8), K(41)) > 0
        a, st = alpha_from_diff(h, pt, m, fp)
        rgb = edge_rgb(h, a)
        lay = np.dstack([rgb, np.round(a * 255).astype(np.uint8)])
        cv2.imwrite(os.path.join(out_dir, 'layers', f'{s}.png'), lay)
        # luma-only shadow inside the footprint ring, floor 0.85, not clipped at 255 (3.9)
        lh = labf(h)[..., 0] + 1e-3
        lp = labf(pt)[..., 0] + 1e-3
        ratio = np.where(fp & (a < 0.02), np.clip(lh / lp, 0.85, 1.0), 1.0).astype(np.float32)
        ratio = cv2.GaussianBlur(ratio, (0, 0), 2.5)
        cv2.imwrite(os.path.join(out_dir, 'shadows', f'{s}.png'), np.round(ratio * 255).astype(np.uint8))
        comp = comp * ratio[..., None]
        comp = comp * (1 - a[..., None]) + rgb.astype(np.float32) * a[..., None]
        alpha_all = np.maximum(alpha_all, a)
        rows[s] = st
    comp = np.clip(np.round(comp), 0, 255).astype(np.uint8)
    cv2.imwrite(os.path.join(out_dir, 'default-frame.png'), comp)
    diff = np.abs(comp.astype(np.int16) - h.astype(np.int16)).max(axis=2)
    pct_gt2 = float((diff > 2).mean() * 100)
    outside = diff[alpha_all < 0.02]
    rec = dict(slots=rows, pct_gt2=round(pct_gt2, 3), outside_alpha_max=int(outside.max()) if outside.size else 0,
               gate_split='pass' if pct_gt2 <= 1.0 else 'fail (pct_gt2 > 1%)')
    json.dump(rec, open(os.path.join(out_dir, 'split.json'), 'w'), indent=1)
    return rec


# ---------------------------------------------------------------- gates and guides
def edgefit(a_png, b_png):
    a, b = to_canvas(read(a_png)), to_canvas(read(b_png))
    ea = cv2.Canny(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), 60, 160) > 0
    eb = cv2.Canny(cv2.cvtColor(b, cv2.COLOR_BGR2GRAY), 60, 160) > 0
    if not ea.any() or not eb.any():
        return dict(median_px=None, gate='fail (no edges)')
    dt = cv2.distanceTransform((~eb).astype(np.uint8), cv2.DIST_L2, 3)
    med = float(np.median(dt[ea]))
    return dict(median_px=round(med, 2), gate='pass' if med <= 4 else 'fail')


def boxes_guide(job, out_png, base_png=None):
    _need_cv2()
    im = to_canvas(read(base_png)) if base_png else np.full((C.CANVAS[1], C.CANVAS[0], 3), 200, np.uint8)
    for s, b in (job['mask'].get('boxes') or {}).items():
        if not b:
            continue
        x0, y0, x1, y1 = C.uv_to_px(b)
        cv2.rectangle(im, (x0, y0), (x1, y1), (40, 40, 220), 4)
        cv2.putText(im, s, (x0 + 6, y0 + 32), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (40, 40, 220), 2)
    cv2.imwrite(out_png, im)
    return out_png


def selftest():
    """synthetic: a room with a box product; the edit changes only the product; the alpha must cover it and nothing else."""
    _need_cv2()
    rng = np.random.default_rng(1)
    base = np.clip(rng.normal(180, 6, (C.CANVAS[1], C.CANVAS[0], 3)), 0, 255).astype(np.uint8)
    base = cv2.GaussianBlur(base, (0, 0), 3)
    cv2.rectangle(base, (900, 600), (1300, 1000), (120, 140, 160), -1)
    for i in range(40):
        cv2.circle(base, tuple(int(v) for v in rng.integers(100, 2600, 2)), int(rng.integers(8, 40)), tuple(int(v) for v in rng.integers(40, 240, 3)), -1)
    edit = base.copy()
    cv2.rectangle(edit, (950, 650), (1250, 950), (60, 90, 200), -1)
    fp = box_mask([950, 650, 1250, 950], pad=30)
    a, st = alpha_from_diff(edit, base, box_mask([950, 650, 1250, 950], pad=0), fp)
    inside = a[660:940, 960:1240].mean()
    outside = a[~fp].max()
    al, rs = register(base, edit, fp)
    cb = crop_box(fp)
    ok = inside > 0.95 and outside == 0 and (rs['unchanged_share'] or 0) > 0.95 and abs((cb[2] - cb[0]) / (cb[3] - cb[1]) - 16 / 9) < 0.01
    print(json.dumps(dict(inside=round(float(inside), 3), outside_max=float(outside), registration=rs['method'], unchanged=rs['unchanged_share'], crop=cb, ok=bool(ok))))
    return ok


def main(argv):
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == 'selftest':
        return 0 if selftest() else 1
    if cmd == 'prep':
        import argparse
        ap = argparse.ArgumentParser()
        ap.add_argument('job')
        ap.add_argument('--parent')
        ap.add_argument('--ids')
        ap.add_argument('--ids-json')
        ap.add_argument('--out')
        a = ap.parse_args(argv[1:])
        jobs = {j['id']: j for j in C.load(C.config()['jobs_file'])['jobs']}
        j = jobs[a.job]
        others = sorted({x['slot'] for x in jobs.values() if x['style'] == j['style'] and x['room'] == j['room']})
        if not a.parent:
            raise SystemExit('--parent <image> is needed (the runner passes the parent output from the ledger)')
        out = a.out or os.path.join(C.scratch_root(), 'fb101', 'prep', a.job)
        print(json.dumps(prep(j['mask'], a.parent, out, a.ids, a.ids_json, others), indent=1))
        return 0
    if cmd == 'paste':
        print(json.dumps(paste(argv[1], argv[2], argv[3]), indent=1))
        return 0
    if cmd == 'split':
        print(json.dumps(split(*argv[1:6]), indent=1))
        return 0
    if cmd == 'edgefit':
        print(json.dumps(edgefit(argv[1], argv[2])))
        return 0
    if cmd == 'boxes':
        jobs = {j['id']: j for j in C.load(C.config()['jobs_file'])['jobs']}
        print(boxes_guide(jobs[argv[1]], argv[2], argv[3] if len(argv) > 3 else None))
        return 0
    raise SystemExit(f'unknown command {cmd}')


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))


def camfit(photo_png, clay_png, med_max=5.0, p90_max=30.0, ids_png=None, ids_json=None):
    """camera-fit of a PHOTO (plate/hero) against its flat CLAY guide (2026-12-17, owner OK).
    Distance from each clay edge to the nearest photo edge, so texture inside the photo's surfaces
    (wood grain, plaster, sun stripes) does not count. Calibrated on the approved var2 plates
    mbmc-2026-12-09 plate-MB0MC (3.69 / 23.9) and plate-MB1MC (3.82 / 19.3). With ids_png/ids_json only the
    shell lines count (wall/floor/ceiling/window/door meeting lines): median <= 4, p90 <= 20 (approved 0.95/12.7,
    1.91/6.7), because the clay's fixed furniture is house-plan base geometry, not the style's pieces. edgefit() stays for
    photo-vs-photo checks (hero vs plate), where the 4 px gate was meant."""
    _need_cv2()
    a, b = to_canvas(read(photo_png)), to_canvas(read(clay_png))
    ea = cv2.Canny(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), 60, 160) > 0
    eb = cv2.Canny(cv2.cvtColor(b, cv2.COLOR_BGR2GRAY), 20, 60) > 0
    scope = 'all clay edges'
    if ids_png and ids_json:
        # shell only: keep clay edges that border a shell-* label (walls, floor, ceiling, window, door, reveal).
        # Fixed furniture is drawn from the house-plan base geometry, not the style's own pieces (round table,
        # bench...), so its lines are not the camera test.
        ids = cv2.imread(ids_png, cv2.IMREAD_UNCHANGED)
        ids = ids[..., 0] if ids.ndim == 3 else ids
        if (ids.shape[1], ids.shape[0]) != C.CANVAS:
            ids = cv2.resize(ids, C.CANVAS, interpolation=cv2.INTER_NEAREST)
        names = json.load(open(ids_json))
        es = eb & _shell_shell(ids, names)
        if es.sum() >= 2000:  # enough shell lines in view; else (a frame filled by furniture) keep all clay edges
            eb, scope = es, 'shell edges only'
            med_max, p90_max = min(med_max, 4.0), min(p90_max, 20.0)  # shell-only scale: approved plates 0.95/12.7, 1.91/6.7
    if not ea.any() or not eb.any():
        return dict(median_px=None, p90_px=None, gate='fail (no edges)')
    d = cv2.distanceTransform((~ea).astype(np.uint8), cv2.DIST_L2, 3)[eb]
    med, p90 = float(np.median(d)), float(np.percentile(d, 90))
    return dict(median_px=round(med, 2), p90_px=round(p90, 1), scope=scope,
                gate='pass' if med <= med_max and p90 <= p90_max else 'fail')


def _is_shell(name):
    """shell labels: clay_fb101 'shell-*'; the older clays name them floor, ceiling, wall-*, window-*, door-*"""
    n = str(name)
    return n.startswith(('shell-', 'wall', 'window', 'door', 'floor', 'ceiling', 'reveal', 'opening'))


def _shell_shell(ids, names):
    """pixels where two different shell labels meet (wall/floor, wall/window ...): the lines a plate must keep"""
    sh = {v for k, v in names.items() if _is_shell(k)}
    m = np.isin(ids, list(sh))
    mx = cv2.dilate(ids.astype(np.uint8), np.ones((5, 5), np.uint8)); mn = cv2.erode(ids.astype(np.uint8), np.ones((5, 5), np.uint8))
    return m & (mx != mn) & np.isin(mx, list(sh)) & np.isin(mn, list(sh))
