"""fix131.py: FB130 round 3, part B: the QA round-2 fix list in code ($0), replayable from the cfg. Extends
scripts/render/fb130_r2/fix130.py (same 'run' and 'one' commands, same cfg 'post130' / 'post_finish' lists) with:

  hem_rebuild  a hanging textile's feet rebuilt inside json.box (canvas px): per column the fabric run from the box top
               (alpha > 200 and dE76 <= json.dE to that column's fabric median in the json.ref rows above the box; holes
               closed 3x5) gives the bottom b(x); b is closed (1-D, json.close px: narrow notches between folds filled) and
               opened (json.open px: thin spikes dropped), then Gaussian-smoothed (json.sigma px: the step corners rounded).
               Below b the alpha goes, above it the alpha is 255 with a 1-px anti-aliased edge; every pixel that is newly
               opaque or off the fabric colour takes the colour of the nearest fabric pixel above it in the same column
               (mirrored, so the slub grain carries). json.cols: only columns whose alpha at the box top is 255. json.keep_shadow:
               the shadow stays as it is (a recolour keeps the default's hem shadows); else the shadow under new fabric is 255.
  poly_clip    the alpha inside json.box kept only inside json.poly (a hand polygon, canvas px), 0.8 px feather; with
               json.from_qa1 the polygon may instead be the qa1 alpha > 127 (the round-1 outline) dilated by json.grow px
  speck_drop   alpha components (alpha > 8) under json.max_px inside json.box are dropped, with their shadow
  recut_poly   (json.shift [dx, dy]: the raw moved like the layer; json.restore_all: alpha = the snapped polygon, colour = raw)
               a hand polygon (json.poly) snapped by GrabCut (post130.snap, +-json.band px) on the RAW registered edit
               (edit_full) gives the product's alpha inside json.box; json.restore: inside it the colour comes from the raw
               edit (the leg the old cut lost); outside it inside json.box the alpha (and the shadow, json.shadow_drop) go
  stain_fill   inside json.box the pixels with L* < json.L_max (or dE76 > json.dE to the median of the box's wood) on the
               product are refilled from the nearest good wood pixel (Telea inpaint on the colour, alpha kept)
usage: HD_SCRATCH=... python3 fix131.py run <cfg> <step,...>  |  one <cfg> <step> <fix> '<json>'
"""
from __future__ import annotations

import json
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'fb130'))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'fb130_r2'))
import wheel_fb128 as W  # noqa: E402
import post130 as P  # noqa: E402
import fix130 as F0  # noqa: E402


def _run1d(v, w, op):
    if w < 2:
        return v
    k = np.ones((1, int(w)), np.uint8)
    a = v.astype(np.float32)[None, :]
    a = cv2.dilate(a, k, borderType=cv2.BORDER_REPLICATE) if op == 'max' else cv2.erode(a, k, borderType=cv2.BORDER_REPLICATE)
    return a[0]


def hem_rebuild(c, sid, J, cut=True):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    x0, y0, x1, y1 = J['box']
    a = L[..., 3]
    lab = W.lab(np.ascontiguousarray(L[..., :3]))
    ref = J.get('ref', 60)
    cols = [x for x in range(x0, x1) if a[y0, x] == 255] if J.get('cols', True) else list(range(x0, x1))
    xs = np.array(cols)
    b = np.full(len(cols), y0, np.float32)
    good = np.zeros(a.shape, bool)
    for i, x in enumerate(cols):
        r = lab[y0 - ref:y0, x][a[y0 - ref:y0, x] == 255]
        if not len(r):
            continue
        med = np.median(r, 0)
        de = np.linalg.norm(lab[y0:y1, x] - med, axis=1)
        good[y0:y1, x] = (a[y0:y1, x] > 200) & (de <= J.get('dE', 12))
    gm = cv2.morphologyEx(good.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 3), np.uint8)) > 0
    for i, x in enumerate(cols):
        col = gm[y0:y1, x]
        nz = np.nonzero(~col)[0]
        b[i] = y0 + (nz[0] if len(nz) else y1 - y0)
    # the gaps between columns that are not in cols (other curtain parts) are handled as separate runs
    runs, cur = [], [0]
    for i in range(1, len(cols)):
        if cols[i] != cols[i - 1] + 1:
            runs.append(cur)
            cur = []
        cur.append(i)
    runs.append(cur)
    bs = b.copy()
    for rr in runs:
        v = b[rr]
        v = _run1d(_run1d(v, J.get('close', 15), 'max'), J.get('close', 15), 'min')     # fill narrow notches (lower = larger y)
        v = _run1d(_run1d(v, J.get('open', 7), 'min'), J.get('open', 7), 'max')        # drop thin spikes
        if J.get('sigma', 1.5) > 0 and len(v) > 3:
            v = cv2.GaussianBlur(v.reshape(1, -1).astype(np.float32), (0, 0), J.get('sigma', 1.5), borderType=cv2.BORDER_REPLICATE)[0]
        bs[rr] = v
    na = a.astype(np.float32).copy()
    newly = np.zeros(a.shape, bool)
    for i, x in enumerate(cols):
        yb = float(bs[i])
        ys = np.arange(y0, y1, dtype=np.float32)
        cov = np.clip(yb - ys, 0, 1)            # 1 above the hem, a fraction on its row, 0 below
        newcol = 255 * cov
        newly[y0:y1, x] = (newcol > 127) & ~good[y0:y1, x]
        na[y0:y1, x] = newcol
    # colour: newly opaque or off-colour pixels take the nearest fabric pixel above (mirrored about the run top)
    out = L[..., :3].copy()
    for i, x in enumerate(cols):
        ysb = np.nonzero(newly[y0:y1, x])[0]
        if not len(ysb):
            continue
        colgood = good[:, x].copy()
        colgood[:y0 - ref] = False
        colgood[y0 - ref:y0] = a[y0 - ref:y0, x] == 255
        for yy in ysb + y0:
            up = np.nonzero(colgood[:yy])[0]
            if not len(up):
                continue
            top = up[-1]
            run_top = top
            while run_top - 1 >= 0 and colgood[run_top - 1] and top - run_top < 24:
                run_top -= 1
            span = max(top - run_top + 1, 1)
            k = (yy - top - 1) % span
            out[yy, x] = L[top - k, x, :3]
    blur = cv2.GaussianBlur(out, (0, 0), 0.6)
    nm = newly.copy()
    out[nm] = blur[nm]
    L[..., :3] = out
    L[..., 3] = np.clip(na + 0.5, 0, 255).astype(np.uint8)
    if not J.get('keep_shadow'):
        S[(L[..., 3] == 255) & newly] = 255
    F0._save(d, L, S, cut)
    F0._upd_cut(d, L, S)
    P.record(d, dict(fix='hem_rebuild', opts=J, newly_px=int(newly.sum()), cols=len(cols)))
    print(sid, 'hem_rebuild cols', len(cols), 'newly opaque/filled', int(newly.sum()))


def poly_clip(c, sid, J, cut=True):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    x0, y0, x1, y1 = J['box']
    m = np.zeros(L.shape[:2], np.uint8)
    if J.get('poly'):
        cv2.fillPoly(m, [np.int32(J['poly'])], 1)
    if J.get('from_qa1'):
        Lq = cv2.imread(os.path.join(d, 'qa1', 'layer.png'), cv2.IMREAD_UNCHANGED)
        q = (Lq[..., 3] > 127).astype(np.uint8)
        g = int(J.get('grow', 0))
        if g:
            q = cv2.dilate(q, np.ones((2 * g + 1,) * 2, np.uint8))
        m |= q
    for pg in J.get('minus', []):
        cv2.fillPoly(m, [np.int32(pg)], 0)
    k = cv2.GaussianBlur(m.astype(np.float32), (0, 0), J.get('feather', 0.8))
    k = np.where(cv2.erode(m, np.ones((3, 3), np.uint8)) > 0, 1.0, k)
    box = np.zeros(m.shape, bool)
    box[y0:y1, x0:x1] = True
    A = L[..., 3].astype(np.float32)
    n = int(((A > 0) & (m == 0) & box).sum())
    A = np.where(box, A * k, A)
    L[..., 3] = (A + 0.5).astype(np.uint8)
    if J.get('shadow_drop'):
        S[box & (m == 0) & (L[..., 3] == 0) & (S < 255)] = 255
    F0._save(d, L, S, cut)
    F0._upd_cut(d, L, S)
    P.record(d, dict(fix='poly_clip', opts=J, dropped_px=n))
    print(sid, 'poly_clip dropped', n)


def speck_drop(c, sid, J, cut=True):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    x0, y0, x1, y1 = J['box']
    m = (L[..., 3] > J.get('a_min', 8)).astype(np.uint8)
    n_, lb, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    box = np.zeros(m.shape, bool)
    box[y0:y1, x0:x1] = True
    drop = np.zeros(m.shape, bool)
    for i in range(1, n_):
        if st[i, cv2.CC_STAT_AREA] < J['max_px']:
            drop |= (lb == i)
    drop &= box
    # with the low-alpha fringe round each dropped speck
    drop = (cv2.dilate(drop.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & box & (L[..., 3] < 255) | drop
    L[..., 3][drop] = 0
    if J.get('shadow', True):
        S[drop] = 255
    F0._save(d, L, S, cut)
    F0._upd_cut(d, L, S)
    P.record(d, dict(fix='speck_drop', opts=J, px=int(drop.sum())))
    print(sid, 'speck_drop', int(drop.sum()))


def stain_fill(c, sid, J, cut=True):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    x0, y0, x1, y1 = J['box']
    sub = np.ascontiguousarray(L[y0:y1, x0:x1, :3])
    lab = W.lab(sub)
    a = L[y0:y1, x0:x1, 3]
    on = a > 128
    ref = J.get('ref_box')
    if ref:
        rx0, ry0, rx1, ry1 = ref
        rl = W.lab(np.ascontiguousarray(L[ry0:ry1, rx0:rx1, :3]))[L[ry0:ry1, rx0:rx1, 3] == 255]
    else:
        rl = lab[a == 255]
    med = np.median(rl, 0)
    de = np.linalg.norm(lab - med, axis=2)
    bad = on & ((lab[..., 0] < J.get('L_max', -1)) | (de > J.get('dE', 999)))
    bad = cv2.morphologyEx(bad.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    if J.get('min_area'):
        n_, lb, st, _ = cv2.connectedComponentsWithStats(bad, connectivity=8)
        for i in range(1, n_):
            if st[i, cv2.CC_STAT_AREA] < J['min_area']:
                bad[lb == i] = 0
    g = int(J.get('grow', 1))
    bad = cv2.dilate(bad, np.ones((2 * g + 1, 2 * g + 1), np.uint8)) & on.astype(np.uint8)
    fix = cv2.inpaint(sub, (bad | (~on).astype(np.uint8)) * 0 + bad, J.get('r', 5), cv2.INPAINT_TELEA)
    # keep the grain: add the high-pass of a neighbouring good patch (vertical shift json.grain_dy)
    dy = J.get('grain_dy', 0)
    if dy:
        hp = sub.astype(np.float32) - cv2.GaussianBlur(sub, (0, 0), 2).astype(np.float32)
        hp = np.roll(hp, dy, axis=0)
        fix = np.clip(fix.astype(np.float32) + hp * (bad[..., None] > 0), 0, 255).astype(np.uint8)
    sub[bad > 0] = fix[bad > 0]
    L[y0:y1, x0:x1, :3] = sub
    F0._save(d, L, S, cut)
    P.record(d, dict(fix='stain_fill', opts=J, px=int(bad.sum()), ref_lab=[round(float(v), 2) for v in med]))
    print(sid, 'stain_fill px', int(bad.sum()), 'ref', [round(float(v), 1) for v in med])


def recut_poly(c, sid, J, cut=True):
    d = W.sdir(c, sid)
    L, S = F0._rw(d)
    E = P.edit_full(c, sid)
    if J.get('shift'):           # the layer was moved (post130.shift): the raw edit moved the same way
        dx, dy = J['shift']
        E = cv2.warpAffine(E, np.float32([[1, 0, dx], [0, 1, dy]]), (E.shape[1], E.shape[0]), flags=cv2.INTER_NEAREST,
                           borderMode=cv2.BORDER_REPLICATE)
    x0, y0, x1, y1 = J['box']
    m = P.snap(E, J['poly'], J.get('band', 3)) if J.get('band', 3) > 0 else None
    if m is None or J.get('band', 3) == 0:
        m = np.zeros(L.shape[:2], np.uint8)
        cv2.fillPoly(m, [np.int32(J['poly'])], 1)
    m = m.astype(np.uint8)
    for pg in J.get('minus', []):
        cv2.fillPoly(m, [np.int32(pg)], 0)
    box = np.zeros(m.shape, bool)
    box[y0:y1, x0:x1] = True
    k = cv2.GaussianBlur(m.astype(np.float32), (0, 0), J.get('feather', 0.9))
    k = np.where(cv2.erode(m, np.ones((3, 3), np.uint8)) > 0, 1.0, k)
    A = L[..., 3].astype(np.float32)
    old = A.copy()
    rs = np.zeros(m.shape, bool)
    if J.get('restore_all'):     # the whole product from the raw edit (the old cut's steps, halo and boxes all go)
        rs |= (m > 0) | ((k > 0) & box)
    for rp in J.get('restore', []):     # polygons where the colour and full alpha come from the raw edit (a lost leg)
        q = np.zeros(m.shape, np.uint8)
        cv2.fillPoly(q, [np.int32(rp)], 1)
        rs |= (q > 0) & (m > 0)
    A = np.where(box, np.where(rs, 255 * k, A * k), A)
    if J.get('restore_all'):
        A = np.where(box, 255 * k, A)
    L[..., :3][rs] = E[..., :3][rs] if E.shape[2] >= 3 else L[..., :3][rs]
    L[..., 3] = np.clip(A + 0.5, 0, 255).astype(np.uint8)
    if J.get('shadow_drop'):
        sd = box & (m == 0) & (old > 0) & (L[..., 3] < 8)
        S[sd] = 255
    if rs.any():
        S[rs & (L[..., 3] == 255)] = 255
    F0._save(d, L, S, cut)
    F0._upd_cut(d, L, S)
    P.record(d, dict(fix='recut_poly', opts=J, kept_px=int((m > 0).sum()), restored_px=int(rs.sum())))
    print(sid, 'recut_poly kept', int((m > 0).sum()), 'restored', int(rs.sum()))


NEW = {'hem_rebuild': hem_rebuild, 'poly_clip': poly_clip, 'speck_drop': speck_drop, 'stain_fill': stain_fill, 'recut_poly': recut_poly}


def main():
    F0.registry()
    F0.REG.update(NEW)
    P.FIX.update(NEW)
    cmd, cfgp = sys.argv[1], sys.argv[2]
    c = W.load_cfg(cfgp)
    if cmd == 'run':
        for sid in sys.argv[3].split(','):
            F0.run(c, sid)
    elif cmd == 'one':
        F0.REG[sys.argv[4]](c, sys.argv[3], json.loads(sys.argv[5]))


if __name__ == '__main__':
    main()
