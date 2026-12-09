"""split_fix1_m0mc.py: fix round 1 of M0-MC (QA 2026-12-09 F1, F4-F6; design review ch3 and the curtain condition), 0 tokens.
  python3.12 -I -B split_fix1_m0mc.py assemble <pre.png> <scratch m0-mc>     E1-fix1 and E3-fix1 registered and pasted -> fix1/h-fix1.png,
                                                                            masks -> fix1/masks (E1 by GrabCut in a band, sconces by
                                                                            masks_m0mc.py, the vase from the remove-bg alpha)
  python3.12 -I -B split_fix1_m0mc.py split <scratch m0-mc> <out_root>      split_m0mc.main with the changes below, then the post fixes
split_m0mc.py is not changed: its main() is patched in memory (inspect + exec):
  F1a  G = a lower envelope of the hero/plate ratio at sigma 300 (two passes), so no lamp-pool mound is baked into the base
  F1c  the empty room keeps the hero's furniture, de-lit (x the smooth base/hero ratio of the room round it); under the products the
       table is its own top (Telea) and the sofa and armchair are the plate's, tone-matched; a 20 px band round the furniture is the
       hero's too (no plate arms or legs outside it); dark pixels (L < 35) left in the bottom-right corner box are filled (F1b)
  F6   the floor-lamp and sconce rects leave the excluded zone (their fill is now the plate's or the edit's wall)
post: the vase layer takes the remove-bg alpha (F4); the curtains: the inner stack edges straightened (a robust line from head to
hem) and the right stack continued to the floor behind the armchair (F5, designer condition); sage panelling and specks under
1500 px dropped from the fixed-furniture and cushions alphas round the armchair (F5); the floor-lamp shadow feathered (sigma 12, F6)."""
import inspect
import json
import os
import subprocess
import sys

import cv2
import numpy as np

T = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, T)
import split_m0mc as S0  # noqa: E402

W, H = 2720, 1530
PY = [sys.executable, '-I', '-B']


def gc_band(img, m, e=4, d=10):
    if m.sum() == 0: return m
    gm = np.full(m.shape, cv2.GC_BGD, np.uint8)
    gm[cv2.dilate(m, np.ones((2 * d + 1,) * 2, np.uint8)) > 0] = cv2.GC_PR_BGD
    gm[m > 0] = cv2.GC_PR_FGD; gm[cv2.erode(m, np.ones((2 * e + 1,) * 2, np.uint8)) > 0] = cv2.GC_FGD
    ys, xs = np.nonzero(gm != cv2.GC_BGD); x0, x1, y0, y1 = max(xs.min() - 20, 0), min(xs.max() + 21, W), max(ys.min() - 20, 0), min(ys.max() + 21, H)
    sub = gm[y0:y1, x0:x1].copy(); bg, fg = np.zeros((1, 65), np.float64), np.zeros((1, 65), np.float64)
    cv2.grabCut(np.ascontiguousarray(img[y0:y1, x0:x1]), sub, None, bg, fg, 5, cv2.GC_INIT_WITH_MASK)
    out = np.zeros_like(m); out[y0:y1, x0:x1] = ((sub == cv2.GC_FGD) | (sub == cv2.GC_PR_FGD)).astype(np.uint8); return out


def assemble(pre, sc):
    ed, fx = f'{sc}/edits', f'{sc}/fix1'; env = dict(os.environ, HD_SCRATCH=os.path.dirname(sc))
    run = lambda *a: subprocess.run(PY + [f'{T}/edit_m0mc.py', *a], check=True, env=env, capture_output=True, text=True).stdout.strip()
    rep = {'e1fix1_reg': run('reg', 'e1fix1', f'{fx}/e1fix1-r1.png')[-300:], 'e3fix1_reg': run('reg', 'e3fix1', f'{fx}/e3fix1-r1.png')[-300:]}
    z3 = np.zeros((H, W), np.uint8); z3[540:880, 590:770] = 255; z3[540:880, 1475:1665] = 255; cv2.imwrite(f'{fx}/zone-e3fix1.png', z3)
    run('paste', pre, 'e1fix1', f'{fx}/zone-e1fix1.png', f'{fx}/h-e1fix1.png', '9')
    run('paste', f'{fx}/h-e1fix1.png', 'e3fix1', f'{fx}/zone-e3fix1.png', f'{fx}/h-fix1.png', '15')
    Hm = cv2.imread(f'{fx}/h-fix1.png'); md = f'{fx}/masks'
    for k in ('tray', 'bowl', 'candles', 'floral-L', 'floral-R', 'chenille'):
        m = (cv2.imread(f'{md}/{k}.png', 0) > 127).astype(np.uint8); m2 = gc_band(Hm, m)
        if k != 'candles': m2 = cv2.morphologyEx(m2, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        cv2.imwrite(f'{md}/{k}.png', m2 * 255)
    tmp = f'{fx}/masks-sconce'; os.makedirs(tmp, exist_ok=True)
    subprocess.run(PY + [f'{T}/masks_m0mc.py', f'{fx}/h-fix1.png', f'{sc}/split/plate-reg.png', tmp], check=True, capture_output=True)
    for k in ('sconce-L', 'sconce-R'): cv2.imwrite(f'{md}/{k}.png', cv2.imread(f'{tmp}/{k}.png', 0))
    # the vase: the remove-bg alpha (x4 crop of 1830,600-2090,900) back to canvas scale
    v = cv2.imread(f'{fx}/vase-bg.png', cv2.IMREAD_UNCHANGED); a = cv2.resize(v[..., 3], (260, 300), interpolation=cv2.INTER_AREA)
    A = np.zeros((H, W), np.uint8); A[600:900, 1830:2090] = a; cv2.imwrite(f'{fx}/vase-alpha.png', A)
    cv2.imwrite(f'{md}/vase.png', ((A > 127) * 255).astype(np.uint8))
    for k in ('sconce-L', 'sconce-R', 'tray', 'bowl', 'candles', 'floral-L', 'floral-R', 'chenille', 'floor-lamp', 'vase'):
        ys, xs = np.nonzero(cv2.imread(f'{md}/{k}.png', 0) > 127); rep[k] = [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]
    print(json.dumps(rep))


def patch_main():
    src = inspect.getsource(S0.main)
    rp = [("    G = np.clip(nc(ratio, room, 80), 0.3, 1.0) * 0.985",
           "    G = np.clip(nc(ratio, room, 80), 0.3, 1.0)\n    for _ in range(2): G = np.clip(nc(np.minimum(ratio, G), room, 300), 0.3, 1.0)\n    G = G * 0.985"),
          ("    for x0, y0, x1, y1 in ((850, 100, 1204, 304), (610, 550, 750, 700), (1505, 550, 1645, 700), (290, 600, 550, 780)):\n        excl",
           "    for x0, y0, x1, y1 in ((850, 100, 1204, 304),):\n        excl"),
          ("    BASEFIX[0] = int(fixm.sum())\n", "    BASEFIX[0] = int(fixm.sum())\n    base = FURN(base, Hf, M, allm, room)\n")]
    for a, b in rp:
        assert a in src, a[:60]; src = src.replace(a, b)
    S0.FURN = furniture; exec(src, S0.__dict__)


def furniture(base, Hf, M, allm, room):
    nc, luma = S0.nc, S0.luma
    F = (M['sofa'] | M['table'] | M['armchair']).astype(np.uint8); prod = np.zeros((H, W), np.uint8)
    for k, m in M.items():   # every product mask, also where it lies on the furniture (the furniture masks include what sits on them)
        if k not in ('sofa', 'table', 'armchair'): prod |= m.astype(np.uint8)
    ringr = ((cv2.dilate(F, np.ones((151, 151), np.uint8)) > 0) & (room > 0)).astype(np.float32)
    gdl = np.clip(nc(np.clip(luma(base) / np.maximum(luma(Hf), 0.02), 0.3, 1.2), ringr, 120), 0.4, 1.1)
    Hd = np.clip(Hf * gdl[..., None], 0, 1)
    vis = F & (1 - prod); ghost = ((cv2.dilate(F, np.ones((41, 41), np.uint8)) > 0) & (F == 0) & (prod == 0)).astype(np.uint8)
    hole = F & prod
    g2 = nc(np.clip(luma(Hd) / np.maximum(luma(base), 0.02), 0.3, 3.0), vis.astype(np.float32), 40)
    under = np.clip(base * g2[..., None], 0, 1)
    tabh = (M['table'] & prod).astype(np.uint8)
    tv = (M['table'] & (1 - prod)).astype(bool)   # the table under the runner and the group: each row along the grain, from the
    for y in np.nonzero(tabh.any(1))[0]:           # nearest visible table pixels left and right in the same row
        xs = np.nonzero(tabh[y])[0]; L_ = np.nonzero(tv[y, :xs.min()])[0]; R_ = np.nonzero(tv[y, xs.max() + 1:])[0]
        if len(L_) == 0 or len(R_) == 0: continue
        xl, xr = int(L_.max()), int(xs.max() + 1 + R_.min()); t = ((xs - xl) / max(xr - xl, 1))[:, None]
        under[y, xs] = Hd[y, xl] * (1 - t) + Hd[y, xr] * t
    a = cv2.GaussianBlur((vis | ghost).astype(np.float32), (0, 0), 2.0); a[vis > 0] = 1.0
    new = base * (1 - a[..., None]) + Hd * a[..., None]; new[hole > 0] = under[hole > 0]
    b8 = (np.clip(new, 0, 1) * 255).astype(np.uint8); L = S0.lab(b8)[..., 0] * 100 / 255
    dark = np.zeros((H, W), np.uint8); dark[1400:1530, 2540:2720] = (L[1400:1530, 2540:2720] < 35).astype(np.uint8)
    FIX1['corner_dark_px'] = int(dark.sum())
    if dark.any(): b8 = cv2.inpaint(b8, cv2.dilate(dark, np.ones((9, 9), np.uint8)), 11, cv2.INPAINT_TELEA)
    return b8.astype(np.float32) / 255


FIX1 = {}


def straighten(rgba, cols, side):
    a = rgba[..., 3]; ys = [y for y in range(140, 1356) if (a[y, cols[0]:cols[1]] > 128).any()]
    if len(ys) < 50: return 0
    e = np.array([(cols[0] + (np.nonzero(a[y, cols[0]:cols[1]] > 128)[0].max() if side == 'right' else np.nonzero(a[y, cols[0]:cols[1]] > 128)[0].min())) for y in ys], np.float32)
    yv = np.array(ys, np.float32); keep = np.ones(len(ys), bool)
    for _ in range(3):
        p = np.polyfit(yv[keep], e[keep], 1); r = e - np.polyval(p, yv); keep = np.abs(r) < max(2.5, 2 * np.std(r[keep]))
    n = 0
    for y, ee in zip(ys, e):
        ln = int(round(np.polyval(p, y)))
        if side == 'right':
            if ee > ln + 1: rgba[y, ln + 2:int(ee) + 1] = 0; n += 1
            elif ee < ln - 1:
                src = rgba[y, int(ee) - 6:int(ee) + 1]; k = ln + 1 - int(ee)
                rgba[y, int(ee) + 1:ln + 2] = np.resize(src, (k, 4)) if False else src[np.arange(k) % len(src)]; n += 1
            rgba[y, ln + 1, 3] = rgba[y, ln + 1, 3] // 2
        else:
            if ee < ln - 1: rgba[y, int(ee):ln - 1] = 0; n += 1
            elif ee > ln + 1:
                src = rgba[y, int(ee):int(ee) + 7]; k = int(ee) - ln + 1
                rgba[y, ln - 1:int(ee)] = src[np.arange(k) % len(src)]; n += 1
            rgba[y, ln - 1, 3] = rgba[y, ln - 1, 3] // 2
    return n


def post(rows, sc):
    fx = f'{sc}/fix1'; out = []
    va = cv2.imread(f'{fx}/vase-alpha.png', 0)
    for slot, prod, z, pub, rgba, sh in rows:
        rgba = rgba.copy()
        if slot == 'vase':
            rgba[..., 3] = va; FIX1['vase_alpha_px'] = int((va > 0).sum())
        if slot == 'curtains':
            al = rgba[..., 3]; cols = np.nonzero(al[400:1000].max(0) > 128)[0]; xs_r = cols[cols >= 2000]
            ext = 0
            for x in range(int(xs_r.min()), int(xs_r.max()) + 1) if len(xs_r) else []:
                c = np.nonzero(al[:, x] > 128)[0]
                if len(c) == 0 or c.max() >= 1355: continue
                r = int(c.max()) - 6; band = rgba[r - 80:r, x].copy()
                for y in range(r, 1361): rgba[y, x] = band[(y - r) % 80]
                ext += 1
            FIX1['curtain_R_cols_extended'] = ext
            FIX1['curtain_L_rows_straightened'] = straighten(rgba, (1600, 2000), 'right')
            FIX1['curtain_R_rows_straightened'] = straighten(rgba, (2000, 2600), 'left')
        if slot in ('fixed-furniture', 'cushions'):
            reg = rgba[850:1300, 2080:2720]; L = S0.lab(np.ascontiguousarray(reg[..., :3])); sage = (L[..., 1] - 128.0) < -3
            al = reg[..., 3].copy(); al[sage] = 0
            n, lab, st, _ = cv2.connectedComponentsWithStats((al > 0).astype(np.uint8))
            for i in range(1, n):
                if st[i, cv2.CC_STAT_AREA] < 1500: al[lab == i] = 0
            FIX1[f'{slot}_armchair_alpha_dropped'] = int(((reg[..., 3] > 0) & (al == 0)).sum()); reg[..., 3] = al
        if slot == 'floor-lamp' and sh is not None:
            m = rgba[..., 3] > 0; d = 255 - sh.astype(np.float32); db = cv2.GaussianBlur(d, (0, 0), 12)
            sh = np.clip(255 - np.where(m, d, np.maximum(db, d * 0)), 0, 255).astype(np.uint8)
        out.append((slot, prod, z, pub, rgba, sh))
    return out


def split(sc, root):
    patch_main(); fx = f'{sc}/fix1'
    Hg, Pg, base, lights, rows, M = S0.main(f'{fx}/h-fix1.png', f'{sc}/split/plate-reg.png', f'{fx}/masks', root, f'{fx}/split')
    rows = post(rows, sc)
    S0.finish(Hg, Pg, base, lights, rows, M, root, f'{fx}/split')
    print(json.dumps(FIX1))


def tidy(sc):
    """After the nano returns, two code corrections (0 tokens): nano drew the tray back at about 280 px (again, as in E4) while the bowl,
    the candles and the cushions held their sizes, so the tray and bowl are the code pre-scale's (146 and 136 px) over a table top
    refilled row by row along its grain; and the straight drums came at about 72 x 65 px (h/w 0.9), so each drum is scaled to 64.7 px
    wide and 0.61 of that tall about its top centre, the wall under it refilled (Telea)."""
    import prescale3_m0mc as P3
    fx = f'{sc}/fix1'; Hm = cv2.imread(f'{fx}/h-fix1.png'); cv2.imwrite(f'{fx}/h-fix1-nano.png', Hm); pre = cv2.imread(f'{fx}/h-fix1-pre.png')
    md, om = f'{sc}/split/masks', f'{fx}/masks'; rep = {}
    o = {k: (cv2.imread(f'{md}/{k}.png', 0) > 127).astype(np.uint8) for k in ('tray', 'bowl')}
    n = {}
    for k, s in (('tray', 0.533), ('bowl', 0.69)):
        x0, y0, x1, y1 = P3.bb(o[k]); A = P3.S(s, (x0 + x1) / 2, (y0 + y1) / 2)
        if k == 'bowl': A[0, 2] -= 6; A[1, 2] -= 3
        n[k] = P3.warp(Hm, o[k], A)[1]
    grp = n['tray'] | n['bowl']; K = (cv2.dilate(o['tray'] | o['bowl'], np.ones((41, 41), np.uint8)) > 0) & (grp == 0)
    img = Hm.copy()
    for y in np.nonzero(K.any(1))[0]:
        xs = np.nonzero(K[y])[0]; xl, xr = xs.min() - 1, xs.max() + 1
        for x in xs:
            t = (x - xl) / max(xr - xl, 1); img[y, x] = (Hm[y, max(xl - 2, 0)] * (1 - t) + Hm[y, min(xr + 2, W - 1)] * t).astype(np.uint8)
    img = cv2.inpaint(img, cv2.dilate(K.astype(np.uint8), np.ones((3, 3), np.uint8)) & (1 - cv2.dilate(grp, np.ones((3, 3), np.uint8))) & (cv2.erode(K.astype(np.uint8), np.ones((9, 9), np.uint8)) == 0).astype(np.uint8), 3, cv2.INPAINT_TELEA)
    sh = cv2.GaussianBlur(np.roll(n['tray'], 5, 0).astype(np.float32), (0, 0), 5) * (1 - n['tray']) * 0.22
    img = (img * (1 - sh[..., None])).astype(np.uint8)
    a = cv2.GaussianBlur(grp.astype(np.float32), (0, 0), 0.7)[..., None]; img = (pre * a + img * (1 - a)).astype(np.uint8)
    for k in ('tray', 'bowl'):
        cv2.imwrite(f'{om}/{k}.png', n[k] * 255); b = P3.bb(n[k]); rep[k] = int(b[2] - b[0] + 1)
    for k in ('sconce-L', 'sconce-R'):
        m = (cv2.imread(f'{om}/{k}.png', 0) > 127).astype(np.uint8); wid = m.sum(1); rows = np.nonzero(wid > 40)[0]
        dy0, dy1 = int(rows.min()), int(rows.max()); cols = np.nonzero(m[dy0:dy1 + 1].any(0))[0]; dx0, dx1 = int(cols.min()), int(cols.max())
        drum = m.copy(); drum[:dy0] = 0; w0, h0 = dx1 - dx0 + 1, dy1 - dy0 + 1; sx = 64.7 / w0; sy = 0.61 * 64.7 / h0
        A = np.float32([[sx, 0, (dx0 + dx1) / 2 * (1 - sx)], [0, sy, dy0 * (1 - sy)]])
        i2, m2 = P3.warp(img, drum, A)
        img = cv2.inpaint(img, cv2.dilate(drum, np.ones((7, 7), np.uint8)) & (1 - m2), 7, cv2.INPAINT_TELEA)
        a = cv2.GaussianBlur(m2.astype(np.float32), (0, 0), 0.7)[..., None]; img = (i2 * a + img * (1 - a)).astype(np.uint8)
        m3 = m.copy(); m3[dy0:] = 0; m3 |= m2; cv2.imwrite(f'{om}/{k}.png', m3 * 255)
        b = P3.bb(m2); rep[k] = dict(drum_was=[w0, h0], drum_now=[int(b[2] - b[0] + 1), int(b[3] - b[1] + 1)])
    cv2.imwrite(f'{fx}/h-fix1.png', img); print(json.dumps(rep))


if __name__ == '__main__':
    if sys.argv[1] == 'assemble': assemble(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == 'tidy': tidy(sys.argv[2])
    else: split(sys.argv[2], sys.argv[3])
