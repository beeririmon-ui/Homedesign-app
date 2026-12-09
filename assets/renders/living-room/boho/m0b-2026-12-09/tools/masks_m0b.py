"""masks_m0b.py: product masks of the M0-B hero (clay ids as the prior, hero-vs-plate difference, GrabCut in a band). 0 tokens."""
from c3lib_m0b import *
ids = cv2.imread(f'{SP}/clay/ids16-hero.png', -1)
C = lambda *k: mk(np.isin(ids, k))
hero, plate = rd(f'{S2}/hero-s2.png'), rd(f'{S2}/plate-2.png')
allc = C(30, 31, 32, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 50, 52, 53, 138, 238, 338, 438)
room = (np.isin(ids, [1, 2, 3, 5, 6, 7, 13]) & (dil(allc, 40) == 0)).astype(np.float32)
Hf, Pf = hero.astype(np.float32) / 255, plate.astype(np.float32) / 255
ratio = np.clip(luma(Hf) / np.maximum(luma(Pf), .02), 0, 1.3)
G = np.clip(nc(ratio, room, 80), .3, 1.3)
Pg = np.clip(Pf * G[..., None], 0, 1)
D = np.linalg.norm(lab((Pg * 255).astype(np.uint8)) - lab(hero), axis=2); D = cv2.GaussianBlur(D, (0, 0), 1.2)
np.save(f'{S3}/D.npy', D.astype(np.float16)); cv2.imwrite(f'{S3}/Pg-pre.png', (Pg * 255).astype(np.uint8))
SPEC = {  # name: (clay ids, band dilation, D threshold or None, e, d)
 'sconce-L': None, 'sconce-R': None,
 'wall-decor': ((35,), 12, 14, 4, 8), 'frames': ((31,), 4, None, 6, 12), 'pendant': ((43, 53), 30, 20, 4, 8),
 'planter': ((36, 50), 35, 25, 5, 8), 'basket': ((39,), 20, 20, 4, 8), 'waffle': ((37,), 6, None, 10, 14),
 'rust': ((138,), 8, None, 8, 12), 'olive': ((238,), 8, None, 8, 12), 'cream': ((338,), 8, None, 8, 12), 'pecan': ((438,), 8, None, 8, 12),
 'tray': ((40,), 30, 18, 4, 8), 'bowl': ((42,), 25, 18, 4, 8), 'candles': ((41, 52), 22, 18, 3, 8), 'runner': ((44,), 20, None, 6, 14),
 'curtains': ((30,), 8, None, 20, 50), 'rug': ((34,), 25, 14, 6, 10)}
sc = C(32); n, lb, st, _ = cv2.connectedComponentsWithStats(sc); L = sorted(range(1, n), key=lambda i: st[i, 0])
M = {}
for nm, i in (('sconce-L', L[0]), ('sconce-R', L[-1])):
    c = (lb == i).astype(np.uint8); SPEC[nm] = None
    seed = (dil(c, 22) > 0) & (D > 18); M[nm] = biggest(gc_band(hero, clos(seed.astype(np.uint8), 3) & dil(c, 22), 3, 8))
for nm, s in SPEC.items():
    if s is None: continue
    ci, dd, t, e, d = s; c = C(*ci)
    if nm == 'rug':
        seed = ((dil(c, dd) > 0) & (D > t)).astype(np.uint8); M[nm] = biggest(clos(seed, 4)); continue
    seed = (dil(c, dd) > 0) & (D > t) if t else c > 0
    seed = clos(seed.astype(np.uint8), 3)
    if t: seed &= dil(c, dd)
    M[nm] = biggest(gc_band(hero, seed, e, d)) if nm != 'curtains' else gc_band(hero, c, e, d)
# fixed furniture from the empty plate (the plate's own furniture)
F = C(20, 21, 22)
M['fixed'] = biggest(gc_band(plate, F, 6, 14))
M['sofa-only'] = mk(M['fixed'] & dil(C(20, 22), 4)); M['table-only'] = mk(M['fixed'] & dil(C(21), 4))
for k, m in M.items(): cv2.imwrite(f'{S3}/masks/{k}.png', m * 255)
print({k: (int(m.sum()), bb(m) if m.any() else None) for k, m in M.items()})
o = hero.copy(); rng = np.random.RandomState(3)
for k, m in M.items():
    c = tuple(int(v) for v in rng.randint(40, 255, 3))
    for cc in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]: cv2.drawContours(o, [cc], -1, c, 3)
cv2.imwrite(f'{S3}/ov-masks.jpg', cv2.resize(o, (2000, 1125), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 85])
