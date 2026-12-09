"""split_fix1_m0b.py (stage 5 fix1, patched from split_m0b.py): hero4 (empty table under the runner), runner moved, no runner holes in the layers below.
split_m0b.py: the layer stack of M0-B (stage 3, 0 tokens). python3.12 -B split_m0b.py <out_root>
grade (grade_m0b, product pixels protected) -> base = graded plate-2 x smooth gain (lower envelope, no lamp pool, sun mismatch baked) ->
light per lamp (screen, only near the lamps) -> layers (hero inside the silhouette + 2 px; higher-z holes inpainted; fixed furniture = lit plate)
-> shadows (residual ring; runner synthetic, confined to the runner union; none for pendant, rug, curtains) -> frames, RND2, hero diff."""
import sys, hashlib
from c3lib_m0b import *
root = sys.argv[1]; Mk = lambda k: mk(cv2.imread(f'{S5}/masks/candles-fix1.png' if k == 'candles' else f'{S3}/masks/{k}.png', 0) > 127)
S5 = f'{SP}/s5'; hero3, plate = rd(f'{S5}/hero4.png'), rd(f'{S2}/plate-2.png')
PID = dict(curtains='curtains-aliexpress-natural-reed-roller-blind', art='framed-art-aliexpress-boho-terracotta-sage-trio-718532',
  sconce='wall-sconce-aliexpress-handwoven-rattan-wall-lamp-915640', decor='wall-decor-cj-water-hyacinth-round-38', rug='rug-placeholder-m0b-kilim-terracotta',
  planter='planter-cj-seagrass-belly', fixed='fixed-furniture-m0b-sofa-table', cover='bedspread-cj-waffle-gauze-fringe-150x200', basket='basket-cj-seagrass-belly-xl',
  r1='table-runner-aliexpress-boho-macrame-table-runners-263532', r2='table-runner-cj-woven-crochet-coffee-stripe-120', r3='table-runner-aliexpress-french-linen-stonewash-40x140',
  tray='desk-tray-cj-acacia-organic-tray-30x20', candles='candle-holders-aliexpress-ridged-chamberstick-swan-handle-bronze', bowl='bowl-aliexpress-carved-paulownia-dough-bowl-25-223208',
  pendant='pendant-aliexpress-dense-woven-rattan-dome-pendant')
# ---- masks patched here: frames filled, pecan by colour, the rest as made
SC = json.load(open(f'{S5}/move.json'))['candles_shift_px']; D = np.load(f'{S5}/D-fix1.npy').astype(np.float32); ids = cv2.imread(f'{SP}/clay/ids16-hero.png', -1)
m = clos(mk((D > 12) & (dil(mk(ids == 31), 6) > 0)), 2); fr = np.zeros((H, W), np.uint8)
for c in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
    if cv2.contourArea(c) > 3000: cv2.drawContours(fr, [c], -1, 1, -1)
L0 = lab(hero3); box = np.zeros((H, W), np.uint8); box[960:1400, 1840:2300] = 1
pec = mk(((L0[..., 1] - 128) > 7) & (L0[..., 0] < 158) & (box > 0)); pec = biggest(clos(pec, 3)); pec = dil(pec, 2)
mm = {k: Mk(k) for k in ('curtains', 'sconce-L', 'sconce-R', 'wall-decor', 'rug', 'planter', 'fixed', 'waffle', 'rust', 'olive', 'cream', 'basket', 'tray', 'bowl', 'candles', 'pendant', 'table-only')}
mm['frames'] = fr; mm['pecan'] = pec
RU = mk(cv2.imread(f'{S5}/masks/runner-union-t-fix1.png', 0) > 127); RUo = mk(cv2.imread(f'{S3}/masks/runner-union-t.png', 0) > 127); RUd = dil(RU, 3)
RO = dil(mk(cv2.imread(f'{SP}/s2/runner/union-mask.png', 0) > 127), 6); RO[1285:, 1340:1480] = 1; RO_old = RO | RUo; RO = np.zeros_like(RO)   # fix1: hero4 has the empty table, no hole where the runner stood
for k in ('sconce-L', 'sconce-R', 'wall-decor', 'planter', 'basket', 'waffle', 'rust', 'olive', 'cream', 'pecan', 'candles', 'pendant'):
    mm[k] = mk(mm[k] | (clos(mk((D > 16) & (dil(mm[k], 10) > 0)), 1)))
mm['waffle'] &= 1 - mm['table-only']; mm['waffle'] &= 1 - (mm['rust'] | mm['olive'] | mm['cream'] | mm['pecan'])
for k in ('rust', 'olive', 'cream'): mm[k] &= 1 - mm['table-only']
mm['pendant'] |= mk(ids == 53) & mk(dil(mk(ids == 53), 2))
cold = mk(cv2.imread(f'{S3}/masks/candles.png', 0) > 127); Zt = mk(cv2.imread(f'{S5}/masks/Z-fix1.png', 0) > 127); oth = np.zeros((H, W), np.uint8)
for k in mm:
    if k not in ('fixed', 'table-only'): oth |= mm[k]
mm['fixed'] |= mk((Zt | dil(cold, 8)) & (1 - oth))   # fix1: the empty table and the old candle place belong to the fixed layer (the base must not show through)
LAY = [  # slot, key in PID, z, masks, public
 ('curtains', 'curtains', 10, ['curtains'], True), ('framed-art', 'art', 12, ['frames'], False), ('accent-sconces', 'sconce', 12, ['sconce-L', 'sconce-R'], True),
 ('wall-decor', 'decor', 12, ['wall-decor'], True), ('rug', 'rug', 20, ['rug'], True), ('planter', 'planter', 32, ['planter'], True),
 ('fixed-furniture', 'fixed', 40, ['fixed'], True), ('sofa-cover', 'cover', 50, ['waffle'], True), ('cushions', 'set-A', 55, ['rust', 'olive', 'cream', 'pecan'], True),
 ('basket', 'basket', 60, ['basket'], True), ('table-runner', 'r1', 62, ['RUNNER'], True), ('tray', 'tray', 63, ['tray'], True),
 ('candle-holders', 'candles', 65, ['candles'], True), ('bowl', 'bowl', 65, ['bowl'], True), ('pendant', 'pendant', 80, ['pendant'], True)]
# ---- grade with product protection (same protection for the hero, the variants and the plate-less checks)
prot = np.zeros((H, W), np.uint8)
for k in ('sconce-L', 'sconce-R', 'wall-decor', 'planter', 'waffle', 'rust', 'olive', 'cream', 'pecan', 'basket', 'tray', 'bowl', 'candles', 'pendant', 'frames'): prot |= mm[k]
prot = mk(clos(prot & (D > 14), 1)); pass   # fix1: no runner in hero4, the empty table is graded like the rest of the table
Hg = grade_pp(hero3, prot); Pg = grade_pp(plate, np.zeros((H, W), np.uint8))
Hf, Pf = Hg.astype(np.float32) / 255, Pg.astype(np.float32) / 255
allm = np.zeros((H, W), np.uint8)
for k in mm:
    if k not in ('table-only',): allm |= mm[k]
allm |= RUd | RO | dil(RO_old, 3)
excl = np.zeros((H, W), np.uint8); excl[0:1000, 0:520] = 1   # the window and its view (hero and plate draw them differently), the curtain
room = ((dil(allm, 25) == 0) & (excl == 0) & np.isin(ids, [1, 2, 3, 5, 6, 7, 13])).astype(np.float32)
ratio = np.clip(luma(Hf) / np.maximum(luma(Pf), .02), 0, 1.0)
G = np.clip(nc(ratio, room, 80), .3, 1.0)
for _ in range(2): G = np.clip(nc(np.minimum(ratio, G), room, 300), .3, 1.0)
G *= .985; base = np.clip(Pf * G[..., None], 0, 1)
# ---- light
room2 = ((dil(allm, 40) == 0) & (excl == 0)).astype(np.float32)
Lraw = np.clip(1 - (1 - Hf) / np.maximum(1 - base, .03), 0, .97)
Lf, Lc = nc(Lraw, room2, 20), nc(Lraw, room2, 50); wf = cv2.GaussianBlur(room2, (0, 0), 20)[..., None]
Lt = np.clip(Lf * np.clip(wf * 3, 0, 1) + Lc * (1 - np.clip(wf * 3, 0, 1)), 0, .97)
Lt *= (1 - cv2.GaussianBlur(excl.astype(np.float32), (0, 0), 12))[..., None]
cen = lambda m: tuple(int(v) for v in np.argwhere(m).mean(0)[::-1])
b = bb(mm['pendant']); pc = ((b[0] + b[2]) // 2, b[3] - 40)
LAMPS = {'pendant': (pc, 560, .8), 'sconce': ([cen(mm['sconce-L']), cen(mm['sconce-R'])], 230, 1.0), 'candles': ([(1486 + SC, 1050), (1547 + SC, 1095)], 130, .3)}
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); Wt = {}
for k, (c, r, s) in LAMPS.items():
    cs = c if isinstance(c, list) else [c]; Wt[k] = s * np.max([np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)) for cx, cy in cs], 0)
tot = sum(Wt.values()); alloc = np.clip(tot / .3, 0, 1)
Lamp = Lt * alloc[..., None]; base = np.clip(1 - (1 - base) * (1 - Lt * (1 - alloc[..., None])), 0, 1)   # the sun mismatch away from the lamps is baked into the base
lights = {k: np.clip(Lamp * (w / np.maximum(tot, 1e-6))[..., None] * 255, 0, 255).astype(np.uint8) for k, w in Wt.items()}
lit_plate = 1 - (1 - base) * (1 - Lamp)
# ---- runner variant layers (graded like the hero, same protection)
RL = {}
for v, key in (('v1', 'r1'), ('v2', 'r2'), ('v3', 'r3')):
    R = cv2.imread(f'{S5}/runner-{v}-fix1.png', -1); g = grade_pp(np.ascontiguousarray(R[..., :3]), np.ones((H, W), np.uint8)); RL[key] = np.dstack([g, R[..., 3]])
# ---- layers, bottom up
zs = sorted(LAY, key=lambda t: t[2]); partm = {}
for slot, key, z, parts, pub in zs:
    m = np.zeros((H, W), np.uint8)
    for p in parts: m |= (RU if p == 'RUNNER' else mm[p])
    partm[slot] = m
higher = {}
for i, (slot, *_r) in enumerate(zs):
    hm = np.zeros((H, W), np.uint8)
    for s2, _, z2, _p, _ in zs[i + 1:]:
        if s2 == 'table-runner': continue   # fix1: under the runner hero4 is clean
        if z2 > _r[1]: hm |= partm[s2]
    higher[slot] = hm
rows = []; ringall = np.zeros((H, W), np.float32)
num = 1 - (1 - Hf) / np.maximum(1 - Lamp, .03)
for slot, key, z, parts, pub in zs:
    m = partm[slot]; a = cv2.GaussianBlur(dil(m, 2).astype(np.float32), (0, 0), .8); a[m > 0] = 1
    rgb = Hg.copy(); hole = higher[slot] & m
    if slot == 'fixed-furniture':
        hole = hole | (RO & m); vis = (m & (1 - higher[slot]) & (1 - RO)).astype(np.float32); gain = nc(Hf / np.maximum(lit_plate, .02), vis, 40)
        fill = np.clip(lit_plate * gain * 255, 0, 255).astype(np.uint8); rgb[hole > 0] = fill[hole > 0]
        tv = mk(mm['table-only'] & (1 - hole) & (1 - RO) & (1 - higher[slot]))   # the table: each hole row along the grain from the nearest visible table pixels, hero's own
        th = mk(hole & mm['table-only'] & RO & (np.arange(H)[:, None] < 1300)); Hh = Hg.astype(np.float32)
        for y in np.nonzero(th.any(1))[0]:
            xs = np.nonzero(th[y])[0]; Lx = np.nonzero(tv[y, :xs.min()])[0]; Rx = np.nonzero(tv[y, xs.max() + 1:])[0]
            if len(Lx) == 0 and len(Rx) == 0: continue
            xl = int(Lx.max()) if len(Lx) else None; xr = int(xs.max() + 1 + Rx.min()) if len(Rx) else None
            for x in xs:
                if xl is None: rgb[y, x] = Hh[y, xr].astype(np.uint8)
                elif xr is None: rgb[y, x] = Hh[y, xl].astype(np.uint8)
                else: t = (x - xl) / max(xr - xl, 1); rgb[y, x] = (Hh[y, xl] * (1 - t) + Hh[y, xr] * t).astype(np.uint8)
        lo = mk(hole & mm['table-only'] & RO & (np.arange(H)[:, None] >= 1300)); rgb[lo > 0] = np.roll(Hg, -150, 1)[lo > 0]   # the slats are long: the same rows 150 px to the right
        # the plate's own furniture is the fixed layer's truth where the hero has products on it
    elif slot == 'rug':
        h2 = mk(dil(mm['tray'] | mm['bowl'] | mm['candles'], 8) & m & (1 - mm['fixed'])) | hole
        lw = mk(h2 & (np.arange(H)[:, None] >= 1300)); rgb[lw > 0] = np.roll(Hg, -150, 1)[lw > 0]; rgb = cv2.inpaint(rgb, mk(h2 & (1 - lw)), 9, cv2.INPAINT_TELEA)
    elif hole.any():
        rgb = cv2.inpaint(rgb, dil(hole, 2) & dil(m, 2), 9, cv2.INPAINT_TELEA)
    if slot == 'table-runner': rgb = None
    sh = None
    if slot not in ('pendant', 'rug', 'curtains', 'table-runner'):
        R = 50 if slot in ('fixed-furniture', 'basket', 'planter', 'sofa-cover', 'cushions') else 18
        dist = cv2.distanceTransform((1 - m).astype(np.uint8), cv2.DIST_L2, 5)
        ring = (dist <= R) & (m == 0) & (dil(allm, 2) == 0) & (excl == 0)
        S = np.clip(luma(num) / np.maximum(luma(base), .02), .35, 1.2)
        far = ring & (dist > .7 * R); ref = float(np.median(S[far])) if far.sum() > 50 else 1.0
        Sr = np.clip(S / max(ref, .3), .35 if R == 50 else .6, 1.0); taper = np.clip(1 - dist / R, 0, 1)
        S = np.where(ring, 1 - (1 - Sr) * taper, 1.0).astype(np.float32); S = cv2.GaussianBlur(S, (0, 0), 2.0); S[S > .99] = 1.0
        S[ringall > 0] = 1.0; ringall[S < 1.0] = 1; sh = np.clip(S * 255, 0, 255).astype(np.uint8)
    if slot == 'table-runner':
        rows.append((slot, key, z, pub, None, None)); continue
    rows.append((slot, PID.get(key, key), z, pub, np.dstack([rgb, np.clip(a * 255, 0, 255).astype(np.uint8)]), sh))
# runner rows: three variants, shadow synthetic inside the union
def rsh(rg):
    mr = (rg[..., 3] > 127).astype(np.float32); s = cv2.GaussianBlur(np.roll(mr, (5, 3), (0, 1)), (0, 0), 5) * (1 - mr) * .30
    s *= cv2.GaussianBlur(dil(RU, 34).astype(np.float32), (0, 0), 4); return np.clip((1 - s) * 255, 0, 255).astype(np.uint8)
final = []
for slot, prod, z, pub, rgba, sh in rows:
    if slot == 'table-runner':
        for key in ('r1', 'r2', 'r3'): final.append((slot, PID[key], z, pub, RL[key], rsh(RL[key])))
    else: final.append((slot, prod, z, pub, rgba, sh))
LP = {'pendant': PID['pendant'], 'sconce': PID['sconce'], 'candles': PID['candles']}
LPUB = {k: True for k in LP}
def compose(rowsel, lt):
    o = base.astype(np.float64) * 255; keep = np.ones((H, W))
    for rgba, sh in rowsel:
        a = rgba[..., 3:4].astype(np.float64) / 255
        if sh is not None: o = o * (sh.astype(np.float64)[..., None] / 255)
        o = rgba[..., :3] * a + o * (1 - a); keep *= 1 - a[..., 0]
    for Lq in lt: o = 255 - (255 - o) * (1 - Lq.astype(np.float64) / 255 * keep[..., None])
    return np.clip(np.round(o), 0, 255).astype(np.uint8)
def frame(public, rk):
    r = [(g, s) for sl, p, z, pb, g, s in final if (pb or not public) and (sl != 'table-runner' or p == PID[rk])]
    return compose(r, [lights[k] for k in lights])
w = lambda p, im: (os.makedirs(os.path.dirname(p), exist_ok=True), cv2.imwrite(p, im))
man = []
for slot, prod, z, pub, rgba, sh in final:
    rgba = rgba.copy(); rgba[rgba[..., 3] == 0] = 0
    lp = f'layers/{slot}/{prod}.png'; w(f'{root}/{lp}', rgba)
    e = dict(slot=slot, product=prod, z=z, public=pub, layer=lp, alpha_px=int((rgba[..., 3] > 0).sum()))
    if sh is not None: sp = f'shadows/{slot}/{prod}.png'; w(f'{root}/{sp}', sh); e.update(shadow=sp, shadow_z=z - 1, shadow_px=int((sh < 255).sum()))
    ys, xs = np.nonzero(rgba[..., 3] > 0); e['bbox_px'] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]; man.append(e)
for k, Lq in lights.items(): w(f'{root}/light/{LP[k]}.png', Lq)
w(f'{root}/plate-PB2.png', (base * 255).astype(np.uint8)); w(f'{root}/hero-HB.png', Hg)
pubf, intf = {k: frame(True, k) for k in ('r1', 'r2', 'r3')}, {k: frame(False, k) for k in ('r1', 'r2', 'r3')}
for k in pubf: cv2.imwrite(f'{S5}/comp-public-{k}.png', pubf[k]); cv2.imwrite(f'{S5}/comp-internal-{k}.png', intf[k])
# checks: RND2 (the 3 variants outside the runner union + shadow zone), the internal composite vs the graded hero
zone = dil(RU, 40); d12 = np.abs(intf['r1'].astype(int) - intf['r2'].astype(int)).max(2); d13 = np.abs(intf['r1'].astype(int) - intf['r3'].astype(int)).max(2)
dh = np.abs(intf['r1'].astype(np.int16) - Hg.astype(np.int16)).mean(2); nm = (zone == 0) & (excl == 0)
chk = dict(rnd2_max_diff_outside_union40=[int(d12[zone == 0].max()), int(d13[zone == 0].max())], stack_vs_hero_mean=round(float(dh[nm].mean()), 2), stack_vs_hero_p99=round(float(np.percentile(dh[nm], 99)), 1),
           light_px_clip=int(sum((Lq >= 247).sum() for Lq in lights.values())), alloc_baked_mean=round(float((1 - alloc).mean()), 3))
cov = np.zeros((H, W), np.float32)
for sl, p, z, pb, g, s_ in final:
    if sl != 'table-runner' or p == PID['r1']: cov = np.maximum(cov, g[..., 3].astype(np.float32) / 255)
chk['uncovered_px_table_zone'] = int(((cov < .5) & (mk(dil(mm['table-only'], 6) | dil(cold, 8) | Zt) > 0)).sum())
cv2.imwrite(f'{S5}/diff-vs-hero.png', np.clip(cv2.resize(dh, (1360, 765)) * 6, 0, 255).astype(np.uint8))
np.save(f'{S5}/group-masks.npy', np.stack([partm[s] for s, *_ in zs]).astype(np.uint8))
json.dump(dict(layers=man, lights=[dict(product=LP[k], light=f'light/{LP[k]}.png', z=90, blend='screen x (1 - every alpha)') for k in lights], checks=chk), open(f'{S5}/split-part.json', 'w'), indent=1)
print(json.dumps(chk)); print(len(man), 'layers')
