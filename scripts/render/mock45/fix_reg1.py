"""fix_reg1.py (REG1 live-frames QA, $0, code only): the six code fixes of status/qa/reg1-live-frames-qa.json (binding)
that need no paid call. Every fix starts from the PUBLISHED file and is written as a NEW copy under
$HD_SCRATCH/reg1fix/<repo path> (same file name); the published files and the manifests are never written. Nothing is
published: the copies wait for QA. The log ($HD_SCRATCH/reg1fix/fixes.json) states what was measured on the written files.

  bench-pad   modern-country kitchen D1 and D2 (defaults_ranked 2): the default recoloured from its green cast to the card's
              1-off-white #EEE9DF under the frame's light (the white balance measured on the D1 curtains against their card
              hex); L* (the shading and weave) kept. The D1 options 3-light-grey #BDBDBB and 2-beige #D9CBB3 rebuilt from the
              corrected default: the FB82 L* factor of each option (its mean L* over the default's, measured on the published
              files) and the option hex at the same white balance; alpha and shadows as published
  double-bowl M0-MC (rank 5): the small bowl baked into the tray layer (fb94c) replaced by the tray's own top surface (row
              interpolation between the clean tray pixels either side, the tray grain kept), the part above the tray rim
              dropped (alpha only lowered), the dark blot at the lower-left rim taken out; the blurred old bowl in the waffle
              throw (the sofa-cover layer over the sofa, table and armchair) refilled from the throw's own waffle one period away
  floor-lamp  M0-MC (rank 6): the stepped box of lit wall round the shade and the hard floor band behind the base: the layer's
              cover pixels (not lamp) rebuilt from the plate round the layer, row by row (the wall, skirting and floor lines
              are horizontal), so its edge meets the plate; the lamp itself (shade, stem, base) unchanged; 24 px feather
  armchair    M0-MC (rank 8, M0MC-F5): the tone blocks on the panelling left and right of the armchair back rebuilt in the
              fixed-furniture layer (alpha only raised over the plate, never over the curtains): the V-groove boards from a
              clean band above them, the light from the clean columns; the straight cut of the pale strip above the armchair
              (y 998) is left for QA (the curtains run behind the armchair: no straight cut in them)
  set-A       M0-MC cushions set A (rank 9): the light rim on the armchair throw edge decontaminated (edgefix.decontam)
  basket      M0-W (rank 7): re-cut from hero-HW-fix1.png between the armchair uprights (x 470-565): the hero's basket pixels
              (where the hero differs from the plate) added, so the straight edge at x 487 and the pale wall go

usage: HD_SCRATCH=... python3 scripts/render/mock45/fix_reg1.py [item ...]
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import edgefix as E  # noqa: E402
import tourstack as T  # noqa: E402

REPO = T.REPO
SCR = os.environ.get('HD_SCRATCH') or sys.exit('HD_SCRATCH not set')
OUT = os.path.join(SCR, 'reg1fix')
LOGP = os.path.join(OUT, 'fixes.json')
QA = 'status/qa/reg1-live-frames-qa.json'
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
log = json.load(open(LOGP)) if os.path.exists(LOGP) else dict(id='reg1fix-code-fixes-2026-12-23', spend_usd=0, published=False, qa=QA, items={})

MC = 'living-room.modern-country.json'
DMC = 'assets/renders/dining/modern-country/dmc-2026-12-09'
BP = 'bench-pad-aliexpress-linen-look-flat-cushion-130x35x3'


def rel(p):
    return os.path.relpath(p, REPO) if os.path.isabs(p) else p


def rd(p):
    return cv2.imread(os.path.join(REPO, rel(p)), cv2.IMREAD_UNCHANGED)


def write(p, im):
    dst = os.path.join(OUT, rel(p))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    cv2.imwrite(dst, im)
    return dst


def lab(bgr):
    """float Lab (L 0-100, a, b signed) of a uint8 BGR image"""
    x = cv2.cvtColor(np.clip(bgr, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float64)
    return np.dstack([x[..., 0] * 100 / 255, x[..., 1] - 128, x[..., 2] - 128])


def bgr(lab_):
    x = np.dstack([lab_[..., 0] * 255 / 100, lab_[..., 1] + 128, lab_[..., 2] + 128])
    return cv2.cvtColor(np.clip(x + .5, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def hex_lab(h):
    c = np.array([[[int(h[5:7], 16), int(h[3:5], 16), int(h[1:3], 16)]]], np.uint8)
    return lab(c)[0, 0]


def row_of(cfg, slot):
    s = T.Stack(cfg)
    return s, [r for r in s.rows if r['slot'] == slot][0]


def item(name, d):
    log['items'][name] = d
    print(name, json.dumps(d, ensure_ascii=False)[:600])


# ------------------------------------------------------------------ 1 bench pad (D1, D2)
def wb_cast(s):
    """(da, db) of the frame's light at unit L: the curtains layer (white linen) against its card dominant hex"""
    cr = [r for r in s.rows if r['slot'] == 'curtains'][0]
    C = s.rd(cr['layer'])
    m = C[..., 3] >= 250
    cl = lab(C[..., :3])[m]
    card_id = os.path.splitext(os.path.basename(cr['layer']))[0]
    hx = None
    for root, _, fs in os.walk(os.path.join(REPO, 'data/products')):
        for f in fs:
            if f == card_id + '.json':
                hx = (json.load(open(os.path.join(root, f))).get('colors') or {}).get('dominant_hex')
    ref = hex_lab(hx or '#EEE9DF')
    Lm = float(np.median(cl[:, 0]))
    k = Lm / ref[0]
    # the a* cast is held to +-1 (the curtains' measured +3 reads pink on a grey; the room light is warm, i.e. b*)
    return (float(np.clip(np.median(cl[:, 1]) - ref[1] * k, -1, 1)), float(np.median(cl[:, 2]) - ref[2] * k),
            dict(curtain=rel(cr['layer']), card=card_id, hex=hx, L=round(Lm, 1), light_factor=round(k, 3)))


def recolour(L, target_lab, cast, Lfac=1.0):
    """keep the alpha and the L* structure (x Lfac); move a*, b* to the target hex at this L under the frame's cast"""
    out = L.copy()
    m = L[..., 3] > 0
    x = lab(L[..., :3])
    solid = L[..., 3] >= 250
    mL = float(np.mean(x[solid][:, 0]))
    nL = x[..., 0] * Lfac
    k = (mL * Lfac) / target_lab[0]
    ta, tb = cast[0] + target_lab[1] * k, cast[1] + target_lab[2] * k
    ma, mb = float(np.mean(x[solid][:, 1])), float(np.mean(x[solid][:, 2]))
    y = np.dstack([nL, x[..., 1] - ma + ta, x[..., 2] - mb + tb])
    out[..., :3] = np.where(m[..., None], bgr(y), L[..., :3])
    after = lab(out[..., :3])[solid]
    return out, dict(before_lab=[round(float(v), 1) for v in np.mean(x[solid], 0)], after_lab=[round(float(v), 1) for v in np.mean(after, 0)],
                     target_ab=[round(ta, 1), round(tb, 1)], L_factor=round(Lfac, 3))


def do_bench_pad():
    s1 = T.Stack('dining.modern-country.json')
    da, db, wb = wb_cast(s1)
    res = dict(white_balance=dict(wb, cast_ab=[round(da, 2), round(db, 2)], how='median a*, b* of the D1 curtains (alpha >= 250) minus their card hex at the measured L*'))
    off = hex_lab('#EEE9DF')
    new_d1 = None
    for fr in ('D1', 'D2'):
        p = f'{DMC}/{fr}/layers/bench-pad/{BP}.png'
        L = rd(p)
        solid0 = L[..., 3] >= 250
        lf = wb['light_factor'] * off[0] / float(np.mean(lab(L[..., :3])[solid0][:, 0]))   # the off-white at the frame's light (the curtains' factor)
        out, m = recolour(L, off, (da, db), lf)
        dst = write(p, out)
        res[fr] = dict(file=p, out=dst, sha256=sha(dst), **m)
        if fr == 'D1':
            new_d1, old_d1 = out, L
    old = lab(old_d1[..., :3])
    solid = old_d1[..., 3] >= 250
    for opt, hx in (('3-light-grey', '#BDBDBB'), ('2-beige', '#D9CBB3')):
        p = f'{DMC}/fb82/layers/D1/bench-pad/{BP}-{opt}.png'
        O = rd(p)
        so = (O[..., 3] >= 250) & solid
        fac = float(np.mean(lab(O[..., :3])[so][:, 0]) / np.mean(old[so][:, 0]))
        base = new_d1.copy()
        base[..., 3] = O[..., 3]
        out, m = recolour(base, hex_lab(hx), (da, db), fac)
        dst = write(p, out)
        res[opt] = dict(file=p, out=dst, sha256=sha(dst), hex=hx, how='the corrected D1 default, the FB82 L* factor of this option (published option over published default)', **m)
    item('bench-pad', res)


# ------------------------------------------------------------------ 2 M0-MC double bowl
def do_double_bowl():
    s, tr = row_of(MC, 'tray')
    L = s.rd(tr['layer']).copy()
    a = L[..., 3]
    x0, x1, y0, y1 = 1274, 1332, 1234, 1252     # the baked bowl on the tray (QA canvas 1220-1375 x 1180-1265; measured on the layer)
    top = {}
    for x in range(x0 - 10, x1 + 10):
        ys = np.nonzero(a[:, x] > 128)[0]
        top[x] = int(ys.min()) if len(ys) else None
    rim = int(np.median([top[x] for x in (x0 - 8, x0 - 6, x1 + 6, x1 + 8) if top.get(x)]))   # the tray's far rim, clear of the bowl
    before = int((a[y0:y1, x0:x1] > 0).sum())
    for y in range(y0, y1):
        xl, xr = x0 - 4, x1 + 3
        if a[y, xl] < 200 or a[y, xr] < 200:
            if y < rim:
                L[y, x0:x1, 3] = 0
            continue
        cl, cr_ = L[y, xl - 3:xl + 1, :3].astype(float).mean(0), L[y, xr:xr + 4, :3].astype(float).mean(0)
        t = np.linspace(0, 1, x1 - x0)[:, None]
        fill = cl * (1 - t) + cr_ * t
        grain = L[min(y + 6, y1 + 6), x0:x1, :3].astype(float) - cv2.blur(L[min(y + 6, y1 + 6):min(y + 7, y1 + 7), x0 - 8:x1 + 8, :3].astype(np.float32), (9, 1))[0, 8:-8]
        L[y, x0:x1, :3] = np.clip(fill + 0.6 * grain, 0, 255).astype(np.uint8)
        L[y, x0:x1, 3] = 255
    L[y0:rim, x0:x1, 3] = 0                          # above the far rim: no tray, no bowl
    lb = lab(L[..., :3])
    blot = (L[..., 3] > 0) & (lb[..., 0] < 24)
    blot[:, 1290:] = False
    blot[:1250] = False
    n_blot = int(blot.sum())
    L[blot, 3] = 0
    dst = write(tr['layer'], L)
    res = dict(tray=dict(file=rel(tr['layer']), out=dst, sha256=sha(dst), bowl_box=[x0, y0, x1, y1], far_rim_y=rim, px_before=before,
                         px_after=int((L[y0:y1, x0:x1, 3] > 0).sum()), dark_blot_px_dropped=n_blot))
    # the waffle throw (sofa-cover) over the sofa: the blurred old bowl
    s, sc = row_of(MC, 'sofa-cover')
    W = s.rd(sc['layer']).copy()
    roi = (slice(1178, 1228), slice(1215, 1385))
    g = cv2.cvtColor(W[..., :3], cv2.COLOR_BGR2GRAY).astype(np.float32)
    std = np.sqrt(np.maximum(cv2.blur(g * g, (7, 7)) - cv2.blur(g, (7, 7)) ** 2, 0))
    ghost = np.zeros(g.shape, bool)
    ghost[roi] = (std[roi] < 6.0) & (W[roi][..., 3] > 0)
    ghost = cv2.morphologyEx(ghost.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    n, lb_, st, _ = cv2.connectedComponentsWithStats(ghost)
    keep = np.zeros_like(ghost, bool)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] >= 150:
            keep |= lb_ == i
    keep = cv2.dilate(keep.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & (W[..., 3] > 0)
    # the waffle period along x, measured on a clean band of the same rows left of the ghost
    band = g[1180:1225, 1000:1210]
    prof = band.mean(0) - band.mean()
    ac = np.correlate(prof, prof, 'full')[len(prof) - 1:]
    per = int(np.argmax(ac[6:40]) + 6)
    ys, xs = np.nonzero(keep)
    span = xs.max() - xs.min() + 1
    dx = -per * int(np.ceil((span + 8) / per))
    src = np.roll(W[..., :3], -dx, axis=1)            # the texture one whole number of periods to the left
    # tone: the source band and the ghost's surround, matched in mean L*
    ring = cv2.dilate(keep.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool) & ~keep & (W[..., 3] > 0)
    dL = float(lab(W[..., :3])[ring][:, 0].mean() - lab(src)[keep][:, 0].mean())
    sl = lab(src)
    sl[..., 0] += dL
    srcb = bgr(sl)
    f = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 1.5)[..., None]
    W[..., :3] = np.clip(srcb * f + W[..., :3] * (1 - f), 0, 255).astype(np.uint8)
    dst = write(sc['layer'], W)
    res['sofa-cover'] = dict(file=rel(sc['layer']), out=dst, sha256=sha(dst), ghost_px=int(keep.sum()), waffle_period_px=per, source_dx=dx, tone_dL=round(dL, 2),
                             note='the QA names the fixed-furniture (sofa-table-armchair) layer; measured: the ghost is in the waffle throw over it (sofa-cover, z 50); the fixed-furniture layer has no ghost there')
    item('double-bowl', res)


# ------------------------------------------------------------------ 3 M0-MC floor lamp
def row_fill(base, region):
    """per row, the linear blend of base between the first clean pixel left and right of `region` (a bool mask)"""
    out = base.astype(np.float64).copy()
    H, W = region.shape
    for y in np.nonzero(region.any(1))[0]:
        xs = np.nonzero(region[y])[0]
        xl, xr = max(0, xs.min() - 3), min(W - 1, xs.max() + 3)
        cl = base[y, max(0, xl - 4):xl + 1].astype(float).mean(0)
        cr = base[y, xr:xr + 5].astype(float).mean(0)
        t = (np.arange(xl, xr + 1) - xl) / max(1, xr - xl)
        out[y, xl:xr + 1] = cl * (1 - t[:, None]) + cr * t[:, None]
    return out


def do_floor_lamp():
    s, r = row_of(MC, 'floor-lamp')
    L = s.rd(r['layer']).copy()
    a = L[..., 3].copy()
    under = s.compose(upto_z=r['z'], with_lights=False)
    region = a > 0
    # (a) the box round the shade (QA canvas 300-510 x 610-800): its wall pixels take the plate continued row by row from
    # outside the layer (the plate under the box still holds the old, larger lamp: the alpha stays, so it stays covered)
    roi = np.zeros(a.shape, bool)
    roi[600:806, 296:516] = True
    wall = row_fill(under, cv2.dilate(region.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool))
    wall = cv2.GaussianBlur(wall, (1, 9), 0)        # smooth along y only (the wall lines are horizontal)
    d = np.linalg.norm(lab(L[..., :3]) - lab(wall), axis=2)
    lamp = ((d > 9) & region & roi).astype(np.uint8)
    lamp = cv2.morphologyEx(lamp, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lb_, st, _ = cv2.connectedComponentsWithStats(lamp)
    big = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA])) if n > 1 else 0
    core = lb_ == big
    for i in range(1, n):   # pieces within 4 px of the shade stay (the socket, the stem top)
        if i != big and st[i, cv2.CC_STAT_AREA] >= 40:
            pi = lb_ == i
            if (cv2.dilate(pi.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool) & core).any():
                core |= pi
    core = cv2.morphologyEx(core.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)).astype(bool)
    hole = core.astype(np.uint8)
    cv2.floodFill(hole, None, (0, 0), 1)
    core |= ~hole.astype(bool)
    core = (core & roi) | (region & ~roi)          # outside the shade ROI the layer is unchanged
    cover = region & ~core
    # the lamps' light (screen x (1 - every alpha) in the tour's compose) does not reach under the layer: bake it into the
    # continued wall, so the cover reads as the lit wall round it
    Sc = np.zeros(wall.shape)
    for f in s.lights:
        li = s.rd(f)[..., :3].astype(np.float64) / 255.0
        Sc = 1 - (1 - Sc) * (1 - li)
    wall = 255 - (255 - wall) * (1 - Sc)
    fl = cv2.GaussianBlur(core.astype(np.float32), (0, 0), 1.0)[..., None]
    rgb = L[..., :3].astype(np.float64) * fl + wall * (1 - fl)
    L[..., :3] = np.clip(rgb + .5, 0, 255).astype(np.uint8)
    # (b) the hard band behind the base (QA 330-500 x 1330-1360): a 5-row stripe of the layer at y 1345-1349 is half
    # transparent across the base, so the plate's old base shows through; closed column by column between rows 1344 and 1350
    band = 0
    for x in range(320, 515):
        if a[1344, x] >= 200 and a[1350, x] >= 200:
            for k, y in enumerate(range(1345, 1350)):
                t = (k + 1) / 6.0
                L[y, x, :3] = np.clip(L[1344, x, :3] * (1 - t) + L[1350, x, :3] * t + .5, 0, 255).astype(np.uint8)
                L[y, x, 3] = 255
                band += 1
    dst = write(r['layer'], L)
    item('floor-lamp', dict(file=rel(r['layer']), out=dst, sha256=sha(dst), shade_roi=[296, 600, 516, 806], lamp_px_in_roi=int((core & roi).sum()),
                            cover_px_recoloured=int(cover.sum()), band_px_closed=band,
                            how='(a) the cover pixels of the shade ROI (dE76 > 9 from the plate continued row by row is lamp; the rest is cover) take that continued plate, '
                                'so the box edge meets the plate, with the lamp light screen baked in (the tour light does not reach under a layer); alpha unchanged (the plate under it has the old lamp); the lamp pixels unchanged. (b) the half-transparent '
                                'stripe y 1345-1349 through the base closed (alpha 255, RGB interpolated between rows 1344 and 1350)'))


# ------------------------------------------------------------------ 4 M0-MC armchair blocks
def do_armchair():
    s, r = row_of(MC, 'fixed-furniture')
    L = s.rd(r['layer']).copy()
    P = s.plate
    cur = s.rd([q for q in s.rows if q['slot'] == 'curtains'][0]['layer'])[..., 3]
    x0, x1, y0, y1 = 2150, 2480, 900, 1170
    ref = (920, 935)                                    # a clean band of the boards above the blocks
    pl = lab(P)
    colp = pl[ref[0]:ref[1], :].mean(0)                 # per column: the boards and grooves
    clean_cols = list(range(2160, 2195))                # clean board columns left of the blocks: the light down the wall
    rowL = pl[:, clean_cols].mean(1)
    model = colp[None, :, :] + (rowL[:, None, :] - rowL[ref[0]:ref[1]].mean(0)[None, None, :])
    d = np.abs(pl - model)
    dev = (d[..., 0] > 3.5) | (np.hypot(d[..., 1], d[..., 2]) > 3.0)
    box = np.zeros(dev.shape, bool)
    box[y0:y1, x0:x1] = True
    free = (L[..., 3] < 128) & (cur < 8)                # wall the tour shows from the plate
    blk = dev & box & free
    blk = cv2.morphologyEx(blk.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lb_, st, _ = cv2.connectedComponentsWithStats(blk)
    keep = np.zeros(blk.shape, bool)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] >= 120:
            keep |= lb_ == i
    keep = cv2.dilate(keep.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool) & box & (cur < 8)
    fill = bgr(model)
    grain = P.astype(np.float64) - cv2.GaussianBlur(P.astype(np.float64), (0, 0), 2.0)
    fill = np.clip(fill.astype(np.float64) + 0.7 * grain, 0, 255).astype(np.uint8)
    fa = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 2.0)
    a0 = L[..., 3].astype(np.float32) / 255
    a1 = np.maximum(a0, fa)                              # alpha only raised
    add = (a1 > a0 + 1e-3)
    rgb = np.where(add[..., None], (fill * fa[..., None] + L[..., :3] * a0[..., None]) / np.maximum(a1, 1e-6)[..., None], L[..., :3])
    L[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    L[..., 3] = np.clip(a1 * 255 + .5, 0, 255).astype(np.uint8)
    dst = write(r['layer'], L)
    item('armchair', dict(file=rel(r['layer']), out=dst, sha256=sha(dst), rebuilt_px=int(keep.sum()), box=[x0, y0, x1, y1],
                          how='boards model = the column profile of a clean band (y 920-935) + the light of clean columns (x 2160-2195) down the wall; '
                              'blocks = plate pixels off the model (dL* > 3.5 or dC > 3.0), not under the curtains or the armchair; filled in the fixed-furniture '
                              'layer (alpha only raised), the plate grain kept',
                          not_done='the curtain hem: the curtains layer runs to y 1360 behind the armchair (no straight cut in it); the straight line at y ~998 is the top of the armchair layer, left as is (QA to judge at x2)'))


# ------------------------------------------------------------------ 5 M0-MC cushions set A
def do_set_a():
    s = T.Stack(MC)
    p = None
    for w in s.wheels.values():
        for k, rows in w['sets'].items():
            for r_ in rows:
                if r_['layer'].endswith('/cushions/set-A.png'):
                    p = r_['layer']
    p = p or [r for r in s.rows if r['slot'] == 'cushions'][0]['layer']
    L = s.rd(p)
    roi = np.zeros(L.shape[:2], bool)
    roi[1045:1167, 2178:2216] = True
    lb0 = lab(L[..., :3])
    out = E.decontam(L, roi, width=3.0)
    rim = roi & (L[..., 3] > 0) & (L[..., 3] < 255)
    dst = write(p, out)
    lb1 = lab(out[..., :3])
    m = roi & (L[..., 3] > 0)
    item('set-A', dict(file=rel(p), out=dst, sha256=sha(dst), roi=[2178, 1045, 2216, 1167], rim_px=int(rim.sum()),
                       mean_L_roi_before=round(float(lb0[m][:, 0].mean()), 1), mean_L_roi_after=round(float(lb1[m][:, 0].mean()), 1),
                       how='edgefix.decontam width 3: the rim takes the nearest interior colour, its L* moved to the local interior tone; alpha unchanged'))


# ------------------------------------------------------------------ 6 M0-W basket
def do_basket():
    cfg = 'living-room-m0w.warm-modern.json'
    s, r = row_of(cfg, 'basket')
    L = s.rd(r['layer']).copy()
    D = 'assets/renders/living-room/warm-modern/fb13-2026-11-25'
    H = rd(f'{D}/hero-HW-fix1.png')[..., :3]
    P = s.plate
    d = np.linalg.norm(lab(H) - lab(P), axis=2)
    gap = np.zeros(d.shape, bool)
    gap[1090:1372, 470:566] = True
    add = (d > 10) & gap
    add = cv2.morphologyEx(add.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)).astype(bool)
    core = L[..., 3] > 128
    n, lb_, st, _ = cv2.connectedComponentsWithStats((add | core).astype(np.uint8))
    lab_core = set(np.unique(lb_[core])) - {0}
    add &= np.isin(lb_, list(lab_core))                 # only what joins the basket
    add = cv2.morphologyEx(add.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)).astype(bool) & gap
    hard = (d > 6) & gap                               # the soft edge where the hero leaves the plate
    aa = np.clip((d - 6) / 6.0, 0, 1) * hard
    aa = np.where(add, 1.0, aa * cv2.dilate(add.astype(np.uint8), np.ones((5, 5), np.uint8)))
    a0 = L[..., 3].astype(np.float32) / 255
    a1 = np.maximum(a0, aa.astype(np.float32))
    upd = a1 > a0 + 1e-3
    L[..., :3] = np.where(upd[..., None], H, L[..., :3])
    L[..., 3] = np.clip(a1 * 255 + .5, 0, 255).astype(np.uint8)
    dst = write(r['layer'], L)
    item('basket', dict(file=rel(r['layer']), out=dst, sha256=sha(dst), hero=f'{D}/hero-HW-fix1.png', added_px=int(upd.sum()), gap_box=[470, 1090, 566, 1372],
                        how='hero pixels that differ from the plate (dE76 > 10, soft from 6) inside the gap between the armchair uprights and joined to the basket; alpha only raised; the armchair stays the plate (hero = plate there)'))


ITEMS = dict(**{'bench-pad': do_bench_pad, 'double-bowl': do_double_bowl, 'floor-lamp': do_floor_lamp, 'armchair': do_armchair, 'set-A': do_set_a, 'basket': do_basket})

if __name__ == '__main__':
    want = sys.argv[1:] or list(ITEMS)
    for k in want:
        ITEMS[k]()
    os.makedirs(OUT, exist_ok=True)
    json.dump(log, open(LOGP, 'w'), ensure_ascii=False, indent=1)
    print(LOGP)
