"""corner_fb125.py: rebuild the D1 inside corner in code on the fb124-e1 plate, 0 tokens (FB125, master-designer ruling
docs/reviews/fb119-stuck-plates-2026-12-19.md 5.4, branch claude/agent-system-brand-launch-ax87dv).

usage: python3 scripts/render/corner_fb125.py --style nordic|japandi --src <fb124-e1 png> --clay <clay dir> --out <png>

The fb124 column edit left a plaster pier from the cornice (nordic) or the log (japandi) to the floor, with the visible
corner at u ~0.39 instead of the clay corner at u 0.443. Per the ruling, in code:
  A  the window-wall plaster continues to the corner: a copy of the window wall just left of the pier, moved along the
     wall's own lines (cornice bottom and skirting / shadow-gap line, slopes measured on the plate), tone carried on
     from the seam row by row; below the wall's floor line the floor comes from just below (the pier's base moves up);
  B  the corner, then the run-wall plaster from the corner to the run start (u 0.467): above the shelf line the run
     wall mirrored about a grout line (seamless), below it the pier's camera-facing plaster (the run wall's own
     orientation) graded to the run wall, its skirting moved up and scaled onto the corner floor line;
  C  the pier's side face replaced by the run wall: the shelf carried left to the run start with its own end, and the
     splash carried left to ~0.47 (nordic: whole kakel tiles, grout on grout; japandi: the stone);
  japandi: the log and everything above it stay untouched.
The table, the chairs and the bench stay the plate's own pixels (protected); where a copy's source falls on furniture,
a second source further along is used, then inpainting. A record <out>.json holds every parameter."""
import argparse, json, os
import cv2, numpy as np

CFG = {
    'nordic': dict(
        ua=0.392,                     # the visible (wrong) corner = the pier's left edge
        uc=0.4475,                    # the corner: the cornice apex of the plate (clay 0.443)
        ur=0.467,                     # run start (clay kitchen-run 0.467; the worktop starts at 0.462)
        um=0.5285,                    # the right end of the shelf / splash rebuild: a kakel grout line
        uw=0.560, grain_w=0.085,      # the run-wall plaster above the shelf: rebuilt to uw (past the pier's cast shadow)
        top_A=(0.0418, 0.40, 0.6),    # window-wall cornice bottom: (v at u, u, slope dv/du)
        top_R=(0.0758, 0.46, -0.39),  # run-wall cornice bottom
        floor_A=(0.6967, 0.35, -0.40),   # window-wall floor line
        skirt_A=(0.6627, 0.38, -0.44),   # window-wall skirting top
        pier_base=(0.6941, 0.4475, 0.30),
        pier_skirt=0.6665,
        shelf=(0.315, 0.3345), shelf_end=0.497, led=(0.332, 0.556, -0.09), shelf_h=0.0128,
        splash=(0.337, 0.4855), splash_edge=0.5147,
        tile=0.0443,                  # 3 kakel columns: grout 0.5728 -> 0.5285, edge 0.5147 -> 0.4704
        tile_slope=((0.367, -0.058), (0.445, 0.02)), shelf_slope=-0.09,   # the courses converge on the horizon (grout rows measured)
        deshadow=(0.50, 0.556, 0.556),          # the pier's cast shadow on the shelf/splash: lifted on [0.50, 0.556] to the tone at 0.556
        protect_labels=('fixed-dining-table', 'fixed-dining-chairs', 'fixed-dining-bench'),
        protect_boxes=[[0.388, 0.60, 0.4012, 1.0], [0.503, 0.60, 0.517, 1.0]],     # the two table legs
        protect_polys=[],
    ),
    'japandi': dict(
        ua=0.383, uc=0.443, ur=0.467, um=0.556, uw=0.560, grain_w=0.08,
        top_A=(0.170, 0.40, 0.0),     # the log's bottom edge (measured 0.169 at 0.39-0.46, 0.15 at 0.52): plain plaster below it
        top_R=(0.170, 0.44, -0.30),
        seam_fade=0.03,               # the stone copy fades into the plate over the last 0.03 before um
        lowA_vertical=True, pier_front_end=0.4605, chair_u=0.426, chair_v=0.652,
        floor_A=(0.7013, 0.335, -0.35),  # the window wall's 1 cm shadow gap at the floor
        skirt_A=None,
        pier_base=(0.6925, 0.43, 0.12),
        pier_skirt=None,
        shelf=(0.312, 0.328), shelf_end=0.487, led=(0.3307, 0.51, -0.11), shelf_h=0.0135,
        splash=(0.333, 0.502), splash_edge=0.508,
        tile=0.06,                    # stone: any shift, clear of the pier's light
        tile_slope=((0.35, 0.0), (0.45, 0.0)), shelf_slope=-0.11,
        deshadow=(0.50, 0.556, 0.556),
        protect_labels=('fixed-dining-table', 'fixed-dining-bench'),
        protect_boxes=[[0.386, 0.60, 0.402, 1.0], [0.501, 0.60, 0.519, 1.0]],
        protect_polys=[[[0.4262, 0.652], [0.468, 0.646], [0.468, 0.62], [0.49, 0.62], [0.49, 1.0], [0.4262, 1.0]],  # the right chair
                       [[0.32, 0.645], [0.3935, 0.645], [0.3935, 1.0], [0.32, 1.0]]],                             # the left chair
    ),
}


def line(p, u):
    v0, u0, s = p
    return v0 + s * (u - u0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--style', required=True, choices=CFG)
    ap.add_argument('--src', required=True)
    ap.add_argument('--clay', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    c = CFG[a.style]
    im = cv2.imread(a.src)
    h, w = im.shape[:2]
    I = im.astype(np.float32)
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    U, V = X / w, Y / h

    ids = cv2.imread(f'{a.clay}/ids-plate-D1.png', cv2.IMREAD_UNCHANGED)
    ids = ids[..., 0] if ids.ndim == 3 else ids
    if ids.shape[:2] != (h, w):
        ids = cv2.resize(ids, (w, h), interpolation=cv2.INTER_NEAREST)
    names = json.load(open(f'{a.clay}/ids-plate-D1.json'))
    P = np.isin(ids, [names[k] for k in c['protect_labels'] if k in names]).astype(np.uint8)
    P = cv2.dilate(P, np.ones((13, 13), np.uint8))
    for x0, y0, x1, y1 in c['protect_boxes']:
        P[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = 1
    for poly in c['protect_polys']:
        cv2.fillPoly(P, [np.int32([[x * w, y * h] for x, y in poly])], 1)
    P = P > 0
    P8 = P.astype(np.uint8) * 255

    def sample(mx, my):
        return cv2.remap(im, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)

    def srcP(mx, my):
        return cv2.remap(P8, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_NEAREST) > 0

    def copy(maps, region):
        """the first source that is not furniture; what is left is inpainted"""
        N = sample(*maps[0])
        bad = srcP(*maps[0]) & region & ~P
        for mp in maps[1:]:
            alt = sample(*mp)
            ok = bad & ~srcP(*mp)
            N[ok] = alt[ok]
            bad &= ~ok
        nb = int(bad.sum())
        if nb:
            N = cv2.inpaint(np.clip(N, 0, 255).astype(np.uint8), cv2.dilate(bad.astype(np.uint8), np.ones((3, 3), np.uint8)) * 255,
                            5, cv2.INPAINT_TELEA).astype(np.float32)
        return N, nb

    rec = dict(style=a.style, src=a.src, cfg=c)
    vf_c = line(c['floor_A'], c['uc'])
    vs_c = line(c['skirt_A'], c['uc']) if c['skirt_A'] else None
    sh0, sh1 = c['shelf']                     # scalar bounds (the band at the anchor)
    SH0 = line(c['led'], U) - c['shelf_h']    # the shelf band follows the LED line (it rises to the right)
    SH1 = line(c['led'], U) + 0.0025
    BOT = 0.75                                   # the floor shift dies out here (under the table)

    # ---- A: the window wall continued from ua to uc
    dA = c['uc'] - c['ua']
    topA, vfA, pb = line(c['top_A'], U), line(c['floor_A'], U), line(c['pier_base'], U)
    # the wall's lines matter at the cornice and at the skirting only; between them the plaster is copied straight across
    # (so the copy above the table top never reaches into the table)
    sA = np.where(V < 0.25, c['top_A'][2] * np.clip((0.25 - V) / np.maximum(0.25 - topA, 1e-3), 0, 1),
                  c['floor_A'][2] * np.clip((V - 0.56) / 0.04, 0, 1))      # full skirting slope from 0.60 (the ramp is behind the table top)
    regA = (U >= c['ua'] - 0.002) & (U < c['uc']) & (V >= topA + 0.002) & (V < BOT)
    # the wall: copied along its lines from ua - dA (alternative sources where the first falls on the table)
    wmaps = [(X - d * w, (V - sA * d + up) * h) for d, up in ((dA, 0.0), (dA + 0.016, 0.0), (dA - 0.016, 0.0), (dA + 0.03, 0.0), (dA, -0.012), (dA, 0.02))]
    Nwall, badA = copy(wmaps, regA & (V <= vfA + 0.004))
    # the floor: from just below (the pier's base moves up onto the wall's floor line), dying out at BOT
    fy = (V + (pb - vfA).clip(0) * np.clip((BOT - V) / np.maximum(BOT - vfA, 1e-3), 0, 1)) * h
    Nfloor, badF = copy([(X, fy)], regA & (V > vfA - 0.004))
    al = np.clip((V - vfA) * h / 3.0 + 0.5, 0, 1)[..., None]
    NA = Nwall * (1 - al) + Nfloor * al
    badA += badF
    if c.get('lowA_vertical'):
        # (japandi) the window wall below the table is hidden by the left chair in the copy's source: there the pier's own
        # plaster is used, its base (the 1 cm shadow gap) bent onto the wall's floor line, graded to the window wall below
        lo = V > 0.62
        r0 = np.where(U < c['chair_u'], 0.62, c['chair_v'])     # behind the right chair's seat nothing needs to move
        sh = (pb - vfA).clip(0) * np.where(V <= vfA, np.clip((V - r0) / np.maximum(vfA - r0, 1e-3), 0, 1),
                                           np.clip((BOT - V) / np.maximum(BOT - vfA, 1e-3), 0, 1))
        Nv, bv = copy([(X, (V + sh) * h)], regA & lo)
        xs_ = int(c['ua'] * w)
        rr_ = slice(int(0.63 * h), int(0.655 * h))
        gv = (I[rr_, xs_ - 12:xs_ - 3].reshape(-1, 3).mean(0) + 1) / (I[rr_, xs_ + 6:xs_ + 30].reshape(-1, 3).mean(0) + 1)
        Nv = np.where((V <= vfA + 0.002)[..., None], Nv * gv[None, None, :], Nv)
        bl = np.clip((V - 0.615) / 0.01, 0, 1)[..., None]
        NA = NA * (1 - bl) + Nv * bl
        badA += bv
        rec['A_low_gain'] = [round(float(x), 3) for x in gv]
    xs = int(c['ua'] * w)
    ref = I[:, xs - 14:xs - 4].mean(1)
    cop = NA[:, xs + 4:xs + 14].mean(1)
    gr = cv2.GaussianBlur(((ref + 1) / (cop + 1)).reshape(h, 1, 3), (1, 0), sigmaX=0.1, sigmaY=9).reshape(h, 3)
    rowsA = (np.arange(h) / h > line(c['top_A'], c['ua']) + 0.004) & (np.arange(h) / h < (line(c['skirt_A'], c['ua']) if c['skirt_A'] else line(c['floor_A'], c['ua'])) - 0.004)
    gr[~rowsA] = 1.0
    gr = np.clip(gr, 0.8, 1.25)
    NA = NA * gr[:, None, :]
    rec['A'] = dict(shift_u=round(dA, 4), src_furniture_inpainted_px=badA,
                    gain_median=[round(float(x), 3) for x in np.median(gr[rowsA], 0)])

    # ---- run-wall plaster above the shelf, from the corner to uw (past the pier's cast shadow): per row (measured from the
    # cornice line) the tone runs from the pier's camera-facing plaster at the corner to the clean run wall at uw; the
    # plaster grain is the run wall's own (high-pass of [uw, uw + gw], mirror-tiled)
    um, uw, gw = c['um'], c['uw'], c['grain_w']
    topR = line(c['top_R'], U)
    t = V - topR
    Ib = cv2.GaussianBlur(I, (0, 0), 10)
    HP = I - Ib
    def prof(u0, u1):
        cols = np.arange(int(u0 * w), int(u1 * w))
        tt = (np.arange(h)[:, None] / h - line(c['top_R'], cols[None, :] / w))
        vals = Ib[:, cols]
        bins = np.round(tt * h).astype(int)
        keep = (np.arange(h)[:, None] / h < line(c['led'], cols[None, :] / w) - c['shelf_h'] - 0.004)
        keep = np.broadcast_to(keep, bins.shape)
        acc = np.zeros((h * 2, 3)); n = np.zeros(h * 2)
        np.add.at(acc, bins[keep] + h, vals[keep].reshape(-1, 3)); np.add.at(n, bins[keep] + h, 1)
        pr = acc / np.maximum(n, 1)[:, None]
        idx = np.arange(h * 2); okb = n > 0
        return np.stack([np.interp(idx, idx[okb], pr[okb, k]) for k in range(3)], 1)
    pl, prr = prof(c['uc'] + 0.002, c['uc'] + 0.012), prof(uw, uw + 0.01)
    ti = np.clip(np.round(t * h).astype(int) + h, 0, 2 * h - 1)
    f = np.clip((U - c['uc']) / (uw - c['uc']), 0, 1)[..., None]
    tone = pl[ti] * (1 - f) + prr[ti] * f
    xg = uw + np.abs(((U - c['uc']) % (2 * gw)) - gw)       # mirror-tiled grain source
    yl = sh0 - 0.03
    yg = np.where(V > yl, 2 * yl - V, V) * h                   # grain rows mirrored away from the shelf edge
    grain = cv2.remap(HP, (xg * w).astype(np.float32), yg.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    Nw = tone + grain
    regW = (U >= c['uc']) & (U < uw) & (V >= topR + 0.002) & (V < SH0)
    # ---- shelf: translated so its end moves from shelf_end to ur
    # the pier's cast shadow on the shelf and the splash (to ~0.55) lifted first, by a low-frequency gain per row
    # towards the clean run wall at the anchor (the shelf / splash copies are taken from this de-shadowed image)
    d0, d1, da = c['deshadow']
    Ids = I.copy()
    rows = slice(int((sh0 - 0.01) * h), int(c['splash'][1] * h))
    cols = slice(int(d0 * w), int(d1 * w))
    anc = Ib[rows, int(da * w):int((da + 0.01) * w)].mean(1)
    gds = np.clip((anc[:, None, :] + 1) / (Ib[rows, cols] + 1), 1.0, 2.5)
    ramp = np.clip((d1 - U[rows, cols]) / 0.008, 0, 1)[..., None]        # 1 inside, fading to 1.0 gain at d1
    gds = 1 + (cv2.GaussianBlur(gds, (0, 0), 3) - 1) * ramp
    Ids[rows, cols] = I[rows, cols] * gds
    ids8 = np.clip(Ids + 0.5, 0, 255).astype(np.uint8)
    def sample_ds(mx, my):
        return cv2.remap(ids8, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    regD = np.zeros((h, w), bool); regD[rows, cols] = True
    regD &= (U >= c['um']) & (V >= SH0)
    # ---- shelf: translated so its end moves from shelf_end to ur (its line slope kept), to us
    dS = c['shelf_end'] - c['ur']
    Ns = sample_ds(X + dS * w, (V + c['shelf_slope'] * dS) * h)
    regS = (U >= c['ur']) & (U < c['deshadow'][1]) & (V >= SH0) & (V < SH1)
    # ---- splash
    dT = c['tile']
    (tv1, ts1), (tv2, ts2) = c['tile_slope']
    st_ = ts1 + (ts2 - ts1) * (V - tv1) / (tv2 - tv1)
    Nt = sample_ds(X + dT * w, (V + st_ * dT) * h)
    # tone: per row, the copy matched to the plate just right of um (a low-frequency gain, so the seam carries no step)
    bo = cv2.GaussianBlur(Ids, (0, 0), 6)[:, int(um * w):int((um + 0.008) * w)].mean(1)
    bc = cv2.GaussianBlur(Nt, (0, 0), 6)[:, int((um - 0.008) * w):int(um * w)].mean(1)
    gt = cv2.GaussianBlur(((bo + 1) / (bc + 1)).reshape(h, 1, 3), (1, 0), sigmaX=0.1, sigmaY=6).reshape(h, 3).clip(0.7, 1.4)
    Nt = Nt * gt[:, None, :]
    t0 = c['splash_edge'] - dT if a.style == 'nordic' else c['ur']
    regT = (U >= t0) & (U < um) & (V >= SH1) & (V < c['splash'][1])
    # left of the splash, between the shelf and the worktop: run-wall plaster (the pier pixels graded, below)
    rec['C'] = dict(wall_to_u=uw, end_u=um, shelf_end=[c['shelf_end'], c['ur']], splash_edge=[c['splash_edge'], round(t0, 4)], tile_shift_u=dT)

    # ---- B: the pier's camera-facing plaster below the shelf line, graded to the run wall; skirting / base moved up
    d_base = (pb - vf_c)
    if vs_c is not None:
        k = (pb - c['pier_skirt']) / max(vf_c - vs_c, 1e-3)
        ysrc = np.where(V >= vs_c, c['pier_skirt'] + (V - vs_c) * k,
                        V + (c['pier_skirt'] - vs_c) * np.clip((V - 0.60) / max(vs_c - 0.60, 1e-3), 0, 1))
    else:
        b0 = c.get('chair_v', 0.60)
        ysrc = V + d_base * np.clip((V - b0) / max(vf_c - b0, 1e-3), 0, 1)
    ysrc = np.where(V > vf_c, V + d_base * np.clip((BOT - V) / max(BOT - vf_c, 1e-3), 0, 1), ysrc)
    regB = (U >= c['uc']) & (U < c['ur']) & (V >= SH0) & (V < BOT)
    regB2 = (U >= c['ur']) & (U < t0) & (V >= SH0) & (V < c['splash'][1])     # the strip left of the new splash
    NB, badB = copy([(np.minimum(X, c.get('pier_front_end', 1.0) * w), ysrc * h)], regB)
    rr = slice(int((sh0 - 0.06) * h), int((sh0 - 0.012) * h))
    cc = slice(int(c['uc'] * w) + 6, int(c['ur'] * w) - 6)
    gb = (Nw[rr, cc].reshape(-1, 3).mean(0) + 1) / (I[rr, cc].reshape(-1, 3).mean(0) + 1)
    plaster = V < ((vs_c if vs_c is not None else vf_c) - 0.002)
    NB = np.where(plaster[..., None], NB * gb[None, None, :], NB)
    if vs_c is not None:
        # the skirting turns the corner with the window wall's own profile: A's column at the corner, carried across B
        # (horizontal on the camera-facing run wall), with the corner's tone step
        c0, c1 = int((c['uc'] - 0.005) * w), int((c['uc'] - 0.001) * w)
        colA = NA[:, c0:c1].mean(1)
        pa = slice(int((vs_c - 0.03) * h), int((vs_c - 0.008) * h))
        gsk = (NB[pa, int(c['uc'] * w) + 4:int(c['ur'] * w) - 4].reshape(-1, 3).mean(0) + 1) / (colA[pa].mean(0) + 1)
        sk = (V >= vs_c - 0.004) & (V <= vf_c + 0.0015)
        skB = np.broadcast_to((colA * gsk)[:, None, :], NB.shape)
        al = np.clip(np.minimum((V - (vs_c - 0.006)) * h / 2.0, ((vf_c + 0.0035) - V) * h / 2.0), 0, 1)[..., None]
        NB = NB * (1 - al) + skB * al
        rec['B_skirting_gain'] = [round(float(x), 3) for x in gsk]
    rec['B'] = dict(gain=[round(float(x), 3) for x in gb], base_moved_up_v=round(float(line(c['pier_base'], c['uc']) - vf_c), 4),
                    corner_floor_v=round(vf_c, 4), corner_skirting_top_v=vs_c and round(vs_c, 4), src_furniture_inpainted_px=badB)

    # ---- composite: furniture protected, soft seams
    out = I.copy()
    layers = (('A', regA, NA), ('W', regW, Nw), ('D', regD, Ids), ('S', regS, Ns), ('T', regT, Nt), ('B', regB | regB2, NB))
    allm = np.zeros((h, w), bool)
    sf = c.get('seam_fade', 0.0)
    for name, reg, N_ in layers:
        m = cv2.GaussianBlur((reg & ~P).astype(np.float32), (0, 0), 1.2)
        if name == 'T' and sf:
            m = m * np.clip((um - U) / sf, 0, 1)
        m = np.where(P, 0, m)
        out = out * (1 - m[..., None]) + N_ * m[..., None]
        rec.setdefault(name, {})['px'] = int((reg & ~P).sum())
        allm |= reg & ~P
    if os.environ.get('CORNER_DEBUG'):
        for nm, N_ in (('NA', NA), ('NB', NB), ('Nw', Nw)):
            cv2.imwrite(a.out[:-4] + f'-dbg-{nm}.png', np.clip(N_, 0, 255).astype(np.uint8))
    cv2.imwrite(a.out, np.clip(out + 0.5, 0, 255).astype(np.uint8))
    cv2.imwrite(a.out[:-4] + '-mask.png', (allm * 255).astype(np.uint8))
    rec['out'] = a.out
    json.dump(rec, open(a.out[:-4] + '.json', 'w'), indent=1)
    print(json.dumps({k: rec[k] for k in ('A', 'B', 'C')}))


if __name__ == '__main__':
    main()
