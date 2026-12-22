"""halo_scan.py: the FB-R1 halo sweep ($0, code only). For every layer file of every published wheel manifest under
assets/renders/**/fb128-*/ and assets/renders/**/fb130-*/ (default rows and wheel sets; each file once), three checks:

  ISLAND  alpha pieces not connected to the main body (8-connected, alpha > 0): low-alpha pieces (max alpha < 128, >= 8 px)
          and 1-px frame lines on the layer's bbox edge (>= 20 px of alpha <= 80 whose inward neighbour is <= 80); opaque
          separate pieces are reported as info only (a pair of products is legal)
  FRINGE  a light or dark ring 1-4 px round the alpha edge: on the composite (the stack below the layer's z, its own
          shadow, the layer), the edge ring (inside the 0.5 contour up to 4 px, plus the outer partial alpha) is compared
          with the local interior of the product (4-12 px inside) and with the local plate behind it (3-10 px outside,
          the stack below); a cluster (>= 80 px) whose L* is above both (light) or below both (dark) by >= 6 on average
          (each pixel >= 6) is a fringe
  RAMP    a soft alpha ramp much wider than the plate's own edge spread: outer partial alpha (0.02 < a < 0.5, in the
          background connected to the crop's border) farther than R px from the 0.5 contour, R = max(8, 6 x the frame's
          plate edge sigma); a cluster >= 150 px is a soft ramp
Lamp slots (their halo is the light, in the layer by design: room-wheel 5) skip FRINGE and RAMP.

Fixes ($0, clear cases only; written as NEW copies under $HD_SCRATCH/halo-sweep-2026-12-20/<repo path>; the published
files are never written):
  ISLAND  the low-alpha pieces and frame lines dropped (alpha 0); not in a lamp slot (its glow is soft by design)
  (a DARK ring is reported only: by eye at x2 most are the product's own crease / contact shading, not a cut fringe)
  FRINGE  only a LIGHT ring (the halo look) of >= 90 px and >= 12 L* mean excess: its pixels decontaminated: colour = the nearest interior pixel
          (>= 4 px inside the contour), luminance shifted to the local interior tone; alpha unchanged
  RAMP    the outer partial alpha beyond R px tightened to 0, a 1-px smooth step at R
A fringe fix is kept only if the re-scan clears the light ring (else reverted: the light is a lower layer showing past
the edge, reported for a pair fix). Every fix only lowers alpha or changes colour where alpha > 0, so each layer's region (alpha > 0 or shadow < 255) can
only shrink; RND2 is re-checked anyway: for every manifest, every combination of its wheels is recomposed with the fixed
files (the repocheck method: plate LANCZOS to the canvas, shadow multiply, layer straight alpha in z order, light rows
screen x (1 - every alpha)), and 0 px may change outside the union of the swapped regions.

usage: HD_SCRATCH=... python3 halo_scan.py [--out status/halo-sweep-2026-12-20.json] [--no-fix] [--sheet <jpg>]
"""
from __future__ import annotations

import glob
import hashlib
import itertools
import json
import os
import sys

import cv2
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, 'assets/renders/tools/finish'))
import finish as F  # noqa: E402

DATE = '2026-12-20'
SCR = os.environ.get('HD_SCRATCH', '')
FIXDIR = os.path.join(SCR, 'halo-sweep-' + DATE)
LAMP = ('lamp', 'sconce', 'pendant', 'ceiling-light', 'lantern', 'light')
PAD = 40
T_EX = 6.0          # L* excess per pixel
T_MEAN = 8.0        # mean excess of a fringe cluster
MIN_FR = 80         # px of a fringe cluster
FIX_FR = (90, 12.0)  # a clear (light) fringe: px, mean excess
MIN_RAMP = 150
LS = lambda bgr8: F.Lstar(np.ascontiguousarray(bgr8[..., ::-1]))   # L* of a BGR image
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def manifests():
    fs = glob.glob(os.path.join(REPO, 'assets/renders/**/fb128-*/manifest-wheels*.json'), recursive=True)
    fs += glob.glob(os.path.join(REPO, 'assets/renders/**/fb130-*/manifest-wheels*.json'), recursive=True)
    return sorted(set(fs))


class Frame:
    def __init__(self, mp):
        self.mp, self.dir = mp, os.path.dirname(mp)
        self.m = json.load(open(mp))
        W, H = self.m['canvas']
        pl = cv2.imread(os.path.join(REPO, self.m['plate']))
        self.plate = cv2.resize(pl, (W, H), interpolation=cv2.INTER_LANCZOS4)
        self.cache, self.override = {}, {}
        self.rows = sorted(self.m['layers'], key=lambda r: r['z'])
        self.lights = [x['file'] for x in self.m.get('light', [])]

    def rd(self, rel):
        p = os.path.normpath(os.path.join(self.dir, rel))
        if p in self.override:
            return self.override[p]
        if p not in self.cache:
            im = cv2.imread(p, cv2.IMREAD_UNCHANGED)
            if im is None:
                raise SystemExit('missing ' + p)
            if im.ndim == 3 and im.shape[2] == 3 and '/shadows/' in p:
                im = im[..., 0]
            self.cache[p] = im
        return self.cache[p]

    def items(self):
        """every layer file once per manifest: (rel layer, rel shadow, slot, z, is_default, stack swap)"""
        out, seen = [], set()
        for r in self.rows:
            out.append((r['layer'], r['shadow'], r['slot'], r['z'], True, {}))
            seen.add(r['layer'])
        for slot, w in self.m['wheels'].items():
            for s in w['sets'].values():
                if s['layer'] in seen:
                    continue
                seen.add(s['layer'])
                out.append((s['layer'], s['shadow'], slot, w.get('z'), False, {slot: (s['layer'], s['shadow'])}))
        return out

    def compose(self, swap=None, upto_z=None, crop=None, with_lights=True):
        swap = swap or {}
        sl = crop or (slice(None), slice(None))
        o = self.plate[sl].astype(np.float64)
        A = np.zeros(o.shape[:2])
        for r in self.rows:
            if upto_z is not None and r['z'] >= upto_z:
                continue
            L, S = swap.get(r['slot'], (r['layer'], r['shadow']))
            S, L = self.rd(S)[sl], self.rd(L)[sl]
            o = o * (S[..., None] / 255.)
            a = L[..., 3:4] / 255.
            o = L[..., :3] * a + o * (1 - a)
            A = np.maximum(A, a[..., 0])
        if with_lights and self.lights and upto_z is None:
            Sc = np.zeros(o.shape)
            for f in self.lights:
                li = self.rd(f)[sl].astype(np.float64) / 255.0
                Sc = 1 - (1 - Sc) * (1 - li[..., :3])
            o = 255 - (255 - o) * (1 - Sc * (1 - A)[..., None])
        return np.clip(o + .5, 0, 255).astype(np.uint8)

    def upper_alpha(self, z, slot, crop):
        A = np.zeros(self.plate[crop].shape[:2])
        for r in self.rows:
            if r['z'] > z and r['slot'] != slot:
                A = np.maximum(A, self.rd(r['layer'])[crop][..., 3] / 255.)
        return A


def frame_lines(a, amax=80, min_len=20):
    ys, xs = np.nonzero(a)
    m = np.zeros(a.shape, bool)
    if not len(xs):
        return m
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    for line, inward in (((slice(None), x0), (slice(None), min(x0 + 1, a.shape[1] - 1))),
                         ((slice(None), x1), (slice(None), max(x1 - 1, 0))),
                         ((y0, slice(None)), (min(y0 + 1, a.shape[0] - 1), slice(None))),
                         ((y1, slice(None)), (max(y1 - 1, 0), slice(None)))):
        ln, iw = a[line], a[inward]
        sel = (ln > 0) & (ln <= amax) & (iw <= amax)
        if sel.sum() >= min_len:
            mm = m[line].copy()
            mm[sel] = True
            m[line] = mm
    return m


def islands(a):
    n, lb, st, _ = cv2.connectedComponentsWithStats((a > 0).astype(np.uint8), connectivity=8)
    res = dict(low=[], opaque=[], frame_px=0)
    drop = frame_lines(a)
    res['frame_px'] = int(drop.sum())
    if n > 1:
        main = 1 + int(np.argmax(st[1:, 4]))
        for i in range(1, n):
            if i == main:
                continue
            x, y, w, h, ar = [int(v) for v in st[i]]
            mx = int(a[lb == i].max())
            if mx < 128:
                if ar >= 8 or w == 1 or h == 1:
                    res['low'].append(dict(bbox=[x, y, x + w - 1, y + h - 1], px=ar, alpha_max=mx))
                    drop |= lb == i
            elif ar >= 8:
                res['opaque'].append(dict(bbox=[x, y, x + w - 1, y + h - 1], px=ar))
    return res, drop


def clusters(mask, val, min_px, grow=2):
    if not mask.any():
        return []
    g = cv2.dilate(mask.astype(np.uint8), np.ones((2 * grow + 1,) * 2, np.uint8))
    n, lb = cv2.connectedComponents(g, connectivity=8)
    out = []
    for i in range(1, n):
        m = (lb == i) & mask
        k = int(m.sum())
        if k >= min_px:
            ys, xs = np.nonzero(m)
            out.append(dict(px=k, mean=float(val[m].mean()), bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], mask=m))
    return out


def ncblur(v, w, sig):
    return cv2.GaussianBlur(v * w, (0, 0), sig) / np.maximum(cv2.GaussianBlur(w, (0, 0), sig), 1e-4), cv2.GaussianBlur(w, (0, 0), sig)


def scan_layer(fr, rel, srel, slot, z, swap, R, fixed=None):
    L = fixed if fixed is not None else fr.rd(rel)
    a8 = L[..., 3]
    ys, xs = np.nonzero(a8 > 0)
    if not len(xs):
        return dict(empty=True), None
    H, W = a8.shape
    x0, y0, x1, y1 = max(0, xs.min() - PAD), max(0, ys.min() - PAD), min(W, xs.max() + PAD + 1), min(H, ys.max() + PAD + 1)
    crop = (slice(y0, y1), slice(x0, x1))
    res = dict(crop=[int(x0), int(y0), int(x1), int(y1)])
    isl, drop = islands(a8)
    res['island'] = dict(low_pieces=len(isl['low']), low_px=int(sum(p['px'] for p in isl['low'])), frame_px=isl['frame_px'],
                         pieces=isl['low'][:12], opaque_separate=isl['opaque'][:6])
    lamp = any(k in slot for k in LAMP)
    a = L[crop][..., 3].astype(np.float32) / 255.0
    inside = a >= 0.5
    sw = dict(swap)
    below_swap = {}
    for s_, v in sw.items():
        below_swap[s_] = v
    zz = z if z is not None else 1e9
    # the stack below this layer (for an option: the slot's default left out), then its own shadow
    B = fr.compose(swap={slot: ('__none__', '__none__')} if False else below_swap, upto_z=zz, crop=crop).astype(np.float64)
    S = fr.rd(srel)[crop]
    B = np.clip(B * (S[..., None] / 255.) + .5, 0, 255)
    C = L[crop][..., :3] * a[..., None] + B * (1 - a[..., None])
    Lc = cv2.GaussianBlur(LS(np.clip(C + .5, 0, 255).astype(np.uint8)), (0, 0), 0.8)
    Lb = LS(B.astype(np.uint8))
    din = cv2.distanceTransform(inside.astype(np.uint8), cv2.DIST_L2, 3)
    dout = cv2.distanceTransform((~inside).astype(np.uint8), cv2.DIST_L2, 3)
    up = fr.upper_alpha(zz, slot, crop) < 0.5
    res['lamp'] = lamp
    fr_list, ramp_list = [], []
    if not lamp and inside.sum() > 60:
        # the ring (1-3 px: the alpha transition and the first 2.5 px inside), the band just past it (3.5-6 px), the
        # interior (6-12 px) and the plate behind (3-8 px outside): local means by normalised convolution (sigma 5)
        I, wi = ncblur(Lc, ((din > 6) & (din <= 12)).astype(np.float32), 5)
        I2, _ = ncblur(Lc * Lc, ((din > 6) & (din <= 12)).astype(np.float32), 5)
        sd = np.sqrt(np.clip(I2 - I * I, 0, None))
        N, wn = ncblur(Lc, ((din > 3.5) & (din <= 6)).astype(np.float32), 5)
        Bo, wb = ncblur(Lb, ((dout >= 3) & (dout <= 8) & (a < 0.02)).astype(np.float32), 5)
        ring = (((din > 0) & (din <= 2.5)) | ((~inside) & (a > 0.05))) & up & (wi > 0.02) & (wb > 0.02) & (wn > 0.02)
        hi = Lc - np.maximum(I, Bo)
        lo = np.minimum(I, Bo) - Lc
        n_hi = N - np.maximum(I, Bo)
        n_lo = np.minimum(I, Bo) - N
        for kind, ex, nx in (('light', hi, n_hi), ('dark', lo, n_lo)):
            # thin (the band just inside is back near the interior) and above the interior's own texture
            sel = ring & (ex >= T_EX) & (nx < 0.4 * ex) & (ex >= 2.5 * sd)
            cl = clusters(sel, ex, MIN_FR)
            for c_ in cl:
                if c_['mean'] >= T_MEAN:
                    c_['kind'] = kind
                    fr_list.append(c_)
        # ramp: outer partial alpha far from the 0.5 contour, in the background connected to the crop border
        bg = (~inside).astype(np.uint8)
        n, lb = cv2.connectedComponents(bg, connectivity=4)
        border = set(np.unique(np.concatenate([lb[0], lb[-1], lb[:, 0], lb[:, -1]]))) - {0}
        outer = np.isin(lb, list(border))
        soft = outer & (a > 0.02) & (dout > R) & up
        ramp_list = [c_ for c_ in clusters(soft, dout, MIN_RAMP, grow=1)]
        part = outer & (a > 0.02)
        res['ramp_p95_px'] = round(float(np.percentile(dout[part], 95)), 2) if part.any() else 0.0
    off = np.array([x0, y0, x0, y0])
    res['fringe'] = [dict(kind=c_['kind'], px=c_['px'], mean_dL=round(c_['mean'], 2), bbox=(np.array(c_['bbox']) + off).tolist())
                     for c_ in sorted(fr_list, key=lambda c_: -c_['px'] * c_['mean'])][:10]
    res['ramp'] = [dict(px=c_['px'], mean_dist_px=round(c_['mean'], 2), bbox=(np.array(c_['bbox']) + off).tolist())
                   for c_ in sorted(ramp_list, key=lambda c_: -c_['px'])][:10]
    ctx = dict(crop=crop, fringe=fr_list, ramp=ramp_list, drop=drop, din=din, inside=inside, dout=dout, a=a, I=I if not lamp and inside.sum() > 60 else None)
    return res, ctx


def fix_layer(fr, rel, res, ctx, R):
    L = fr.rd(rel).copy()
    did = []
    if (res['island']['low_px'] or res['island']['frame_px']) and not res['lamp']:
        L[..., 3][ctx['drop']] = 0
        did.append('island')
    crop = ctx['crop']
    Lc = L[crop]
    clear = [c_ for c_ in ctx['fringe'] if c_['kind'] == 'light' and c_['px'] >= FIX_FR[0] and c_['mean'] >= FIX_FR[1]]
    if clear:
        core = (ctx['din'] >= 4).astype(np.uint8)
        if core.sum() > 0:
            _, li = cv2.distanceTransformWithLabels(1 - core, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
            ys, xs = np.nonzero(core)
            tab = np.zeros((li.max() + 1, 3), np.float32)
            tab[li[ys, xs]] = Lc[..., :3][ys, xs]
            near = tab[li]
            M = np.zeros(core.shape, bool)
            for c_ in clear:
                M |= c_['mask']
            M = (cv2.dilate(M.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & (Lc[..., 3] > 0) & (ctx['din'] < 4)
            rgb = Lc[..., :3].astype(np.float32)
            # luminance of the decontaminated colour: the local interior tone (no lift, no dip)
            Ln = LS(np.clip(near + .5, 0, 255).astype(np.uint8))
            tgt = ctx['I'] if ctx['I'] is not None else Ln
            gain = np.clip((tgt + 1) / (Ln + 1), 0.8, 1.25)[..., None]
            new = np.clip(near * gain, 0, 255)
            w = cv2.GaussianBlur(M.astype(np.float32), (0, 0), 0.8)
            w = np.maximum(w, M)[..., None]
            Lc[..., :3] = np.clip(rgb * (1 - w) + new * w + .5, 0, 255).astype(np.uint8)
            did.append('fringe')
    if ctx['ramp']:
        dout, a8 = ctx['dout'], Lc[..., 3].astype(np.float32)
        M = np.zeros(dout.shape, bool)
        for c_ in ctx['ramp']:
            M |= c_['mask']
        M = cv2.dilate(M.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        k = np.clip(R + 1 - dout, 0, 1)        # 1 inside R, a 1-px step to 0
        a_new = np.where(M & ~ctx['inside'], a8 * k, a8)
        Lc[..., 3] = np.clip(a_new + .5, 0, 255).astype(np.uint8)
        did.append('ramp')
    L[crop] = Lc
    # a fix never raises alpha
    assert (L[..., 3] <= fr.rd(rel)[..., 3]).all()
    return L, did


def rnd2(fr):
    """repocheck: every combination of the wheels, 0 px outside the union of the swapped regions; defaults vs the plate
    outside the union of the default regions. Computed in the bbox of the union of every set's region (outside it a swap
    cannot change a pixel: alpha 0 and shadow 255 in every set), which is exact and fast"""
    reg = lambda s: (fr.rd(s['layer'])[..., 3] > 0) | (fr.rd(s['shadow']) < 255)
    Wh = fr.m['wheels']
    slots = list(Wh)
    allr = np.zeros(fr.plate.shape[:2], bool)
    for w in Wh.values():
        for s in w['sets'].values():
            allr |= reg(s)
    bad = n = 0
    if allr.any():
        ys, xs = np.nonzero(allr)
        crop = (slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1))
        base = fr.compose(crop=crop)
        for combo in itertools.product(*[list(Wh[s]['sets'].values()) for s in slots]):
            if all(st.get('default') for st in combo):
                continue
            sw = {s: (st['layer'], st['shadow']) for s, st in zip(slots, combo)}
            im = fr.compose(sw, crop=crop)
            ch = np.abs(im.astype(int) - base.astype(int)).max(2) > 0
            uni = np.zeros(ch.shape, bool)
            for s, st in zip(slots, combo):
                if not st.get('default'):
                    uni |= (reg(st) | reg(Wh[s]['sets'][Wh[s]['default']]))[crop]
            bad += int((ch & ~uni).sum())
            n += 1
    dflt = None
    if not fr.lights:
        U = np.zeros(fr.plate.shape[:2], bool)
        for r in fr.rows:
            U |= (fr.rd(r['layer'])[..., 3] > 0) | (fr.rd(r['shadow']) < 255)
        dflt = int(((np.abs(fr.compose().astype(int) - fr.plate.astype(int)).max(2) > 0) & ~U).sum())
    return dict(combos=n, changed_outside_union=bad, defaults_outside_union=dflt)


def main():
    args = sys.argv[1:]
    out = args[args.index('--out') + 1] if '--out' in args else 'status/halo-sweep-' + DATE + '.json'
    do_fix = '--no-fix' not in args
    report = dict(id='halo-sweep-' + DATE, date=DATE, by='render-agent', owner='FB-R1 (docs/studio-rules.md, after FB130)',
                  tool='scripts/render/halo_scan.py', spend_usd=0,
                  scope='every layer file of the wheel manifests under assets/renders/**/fb128-*/ and **/fb130-*/ (default rows and wheel sets, nordic and modern-country); each file once',
                  method=__doc__.split('Fixes')[0].strip(), thresholds=dict(T_EX=T_EX, T_MEAN=T_MEAN, MIN_FR=MIN_FR, FIX_FR=FIX_FR, MIN_RAMP=MIN_RAMP),
                  manifests={}, layers={}, fixed={}, status='scan + $0 fixes as new scratch copies; NOTHING published; the fixed layers wait for QA (rule 7)')
    seen = {}
    frames = []
    for mp in manifests():
        fr = Frame(mp)
        frames.append(fr)
        rng = np.random.default_rng(F.SEED)
        U = np.zeros(fr.plate.shape[:2], np.float32)
        for r in fr.rows:
            U = np.maximum(U, fr.rd(r['layer'])[..., 3] / 255.)
        fmask = np.ones(U.shape, bool)
        pref = F.plate_reference(cv2.cvtColor(fr.plate, cv2.COLOR_BGR2RGB), U, fmask, rng)
        sp = pref.get('s_plate') or 0.6
        R = max(8.0, 6.0 * sp)
        mrel = os.path.relpath(mp, REPO)
        report['manifests'][mrel] = dict(plate_edge_sigma=round(sp, 3), R_px=round(R, 2), layers=0)
        for rel, srel, slot, z, is_def, swap in fr.items():
            p = os.path.normpath(os.path.join(fr.dir, rel))
            prel = os.path.relpath(p, REPO)
            report['manifests'][mrel]['layers'] += 1
            if prel in seen:
                continue
            seen[prel] = mrel
            res, ctx = scan_layer(fr, rel, srel, slot, z, swap, R)
            if res.get('empty'):
                report['layers'][prel] = dict(manifest=mrel, slot=slot, verdict='empty')
                continue
            defects = []
            if res['island']['low_pieces'] or res['island']['frame_px']:
                defects.append('island')
            if res['fringe']:
                defects.append('fringe-' + '/'.join(sorted({f['kind'] for f in res['fringe']})))
            if res['ramp']:
                defects.append('ramp')
            sev = (res['island']['low_px'] + res['island']['frame_px']) + sum(f['px'] * f['mean_dL'] / 10 for f in res['fringe']) + \
                sum(r_['px'] for r_ in res['ramp'])
            entry = dict(manifest=mrel, slot=slot, default=is_def, verdict='clean' if not defects else 'flagged', defects=defects,
                         severity=round(sev, 1), sha256=sha(p), **{k: res[k] for k in ('island', 'fringe', 'ramp', 'lamp') if k in res},
                         ramp_p95_px=res.get('ramp_p95_px'), shadow=os.path.relpath(os.path.normpath(os.path.join(fr.dir, srel)), REPO))
            if do_fix and defects:
                Lf, did = fix_layer(fr, rel, res, ctx, R)
                if did:
                    dst = os.path.join(FIXDIR, prel)
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    cv2.imwrite(dst, Lf)
                    res2, _ = scan_layer(fr, rel, srel, slot, z, swap, R, fixed=Lf)
                    if 'fringe' in did and any(f['kind'] == 'light' for f in res2['fringe']):
                        # the decontamination did not clear the ring: the light is not this layer's colour (a lower
                        # layer showing past the edge); keep only the other fixes, the ring is reported for a pair fix
                        ctx['fringe'] = []
                        Lf, did = fix_layer(fr, rel, res, ctx, R)
                        entry['fringe_not_cleared'] = True
                        if not did:
                            os.remove(dst)
                            entry['fix'] = dict(did=[], note='light fringe not cleared by decontamination: reported, not fixed')
                            report['layers'][prel] = entry
                            print(f"{entry['verdict']:8s} {','.join(defects):28s} {prel}", flush=True)
                            continue
                        cv2.imwrite(dst, Lf)
                        res2, _ = scan_layer(fr, rel, srel, slot, z, swap, R, fixed=Lf)
                    entry['fix'] = dict(did=did, file=dst.replace(SCR, '$HD_SCRATCH'), sha256=sha(dst),
                                        alpha_px_before=int((fr.rd(rel)[..., 3] > 0).sum()), alpha_px_after=int((Lf[..., 3] > 0).sum()),
                                        changed_px=int((np.abs(Lf.astype(int) - fr.rd(rel).astype(int)).max(2) > 0).sum()),
                                        after=dict(island=res2['island']['low_px'] + res2['island']['frame_px'],
                                                   fringe=[{k: f[k] for k in ('kind', 'px', 'mean_dL')} for f in res2['fringe']],
                                                   ramp=[{k: r_[k] for k in ('px',)} for r_ in res2['ramp']]))
                    entry['fix']['note'] = ('fringe clusters not a clear case (dark, or light below >= %d px / >= %g L*): reported, not fixed'
                                            % FIX_FR) if 'fringe' not in did and res['fringe'] else None
                    report['fixed'][prel] = entry['fix']['file']
                else:
                    entry['fix'] = dict(did=[], note='no clear case (a dark fringe, a light one below the bar, or a lamp): reported, not fixed')
            report['layers'][prel] = entry
            print(f"{entry['verdict']:8s} {','.join(defects):28s} {prel}", flush=True)
    # RND2 with every fixed file in place
    rn = {}
    for fr in frames:
        mrel = os.path.relpath(fr.mp, REPO)
        before = rnd2(fr)
        touched = False
        for r in fr.rows + [s for w in fr.m['wheels'].values() for s in w['sets'].values()]:
            p = os.path.normpath(os.path.join(fr.dir, r['layer']))
            prel = os.path.relpath(p, REPO)
            if prel in report['fixed']:
                fr.override[p] = cv2.imread(os.path.join(FIXDIR, prel), cv2.IMREAD_UNCHANGED)
                touched = True
        after = rnd2(fr) if touched else before
        rn[mrel] = dict(published=before, with_fixes=after, fixed_files=len(fr.override))
        print('RND2', mrel, rn[mrel], flush=True)
    report['rnd2'] = rn
    cnt = {}
    for e in report['layers'].values():
        for d in e.get('defects', []):
            cnt[d] = cnt.get(d, 0) + 1
    report['counts'] = dict(layers=len(report['layers']), clean=sum(e['verdict'] == 'clean' for e in report['layers'].values()),
                            flagged=sum(e['verdict'] == 'flagged' for e in report['layers'].values()), by_defect=cnt,
                            fixed=len(report['fixed']))
    json.dump(report, open(os.path.join(REPO, out), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(report['counts']))


if __name__ == '__main__':
    main()
