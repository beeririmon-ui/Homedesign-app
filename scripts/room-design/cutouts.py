#!/usr/bin/env python3
"""cutouts.py: the cut-out of every product of the render catalogue, made once from OUR OWN studio still and kept. $0, no network.

  python3 scripts/room-design/cutouts.py build [--sheet <folder>]     every product of the catalogue; writes the masks and the sheets
  python3 scripts/room-design/cutouts.py eye <product id> ok|fails ["why"]   what an eye said of one, after looking at the sheet
  python3 scripts/room-design/cutouts.py use <product id> grabcut-clean|paper-fit|auto   hold one of the two cuts for it

`assets/room-design/cutouts/<product id>.png` is the product's mask over its still (1024 px, the still of export_catalog.py):
white where the product is. It is our own studio work: it is made of the still that pilot.still_of names (ours, live or ready in
the registry; a supplier's photo never), and it holds no pixel of a picture at all, only where the product lies in ours.
`index.json` beside it says, for every product: the still and its hash (a new still asks for a new mask), how the mask was made,
and what an eye said. A mask a hand drew (`from: hand`) is never written over. Only a mask that an eye called ok is pasted without
a warning (live_local.py) and may go to a deploy.

How a mask is made (FB29: one continuous cream paper, L* 92 a* 1 b* 7; one contact shadow, to the right and down):
 - a thing with a colour of its own (wood, rope, clay, black): live_local.cut_mask, which starts from the pilot's GrabCut against
   the paper, takes the paper out from between legs and inside handles, and straightens two long straight sides;
 - a white or cream thing, of which that cut loses a part (a white cushion came out as half of itself): `whole`, below. The paper
   is fitted as a smooth field in Lab; what is neither the flat paper nor its soft shadow, and hangs together with what is surely
   the thing, is the thing. The lit side of a white thing has the paper's colour, but it has a weave, a glaze or an edge.
What neither does: tell a white thing's smooth shaded side from the shadow beside it. Such a product keeps a scrap of shadow or
loses a flank, and is named for a hand or for a new still (the sheet, on mid-grey, shows both).
"""
from __future__ import annotations

import argparse
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pilot as PL  # noqa: E402

M = PL.M
DIR = os.path.join(PL.REPO, 'assets', 'room-design', 'cutouts')
INDEX = os.path.join(DIR, 'index.json')
K3 = np.ones((3, 3), np.uint8)


def paper_fit(lab, ok):
    """the cream paper as a smooth field: a surface of the second degree through the pixels that are surely the paper"""
    H, W = lab.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    yy, xx = yy / H - 0.5, xx / W - 0.5
    A = np.stack([np.ones_like(xx), xx, yy, xx * xx, xx * yy, yy * yy], -1).reshape(-1, 6)
    idx = np.nonzero(ok.ravel())[0]
    idx = idx[::max(1, len(idx) // 40000)]
    co = np.linalg.lstsq(A[idx], lab.reshape(-1, 3)[idx], rcond=None)[0]
    return (A @ co).reshape(H, W, 3).astype(np.float32)


def whole(still):
    """the mask of a pale thing on the paper (see the top of the file), or None"""
    H, W = still.shape[:2]
    lab, g = M.lab(M.blur(still, 0.8)).astype(np.float32), PL.blur_abs(still)
    e = max(6, round(0.03 * H))
    frame = np.zeros((H, W), bool)
    frame[:e] = frame[-e:] = frame[:, :e] = frame[:, -e:] = True
    fit = paper_fit(lab, frame)
    # how flat the paper itself is in this file: a still that was enlarged or packed hard has a grain of its own
    flat = g < max(1.5, 1.8 * float(np.percentile(g[frame], 95)))
    for _ in range(2):
        d = lab - fit
        near = (np.abs(d[..., 0]) < 1.5) & (np.hypot(d[..., 1], d[..., 2]) < 1.2) & flat
        _, lbl = cv2.connectedComponents(near.astype(np.uint8), connectivity=4)
        ids = np.unique(lbl[frame & near])
        paper = np.isin(lbl, ids[ids > 0])
        fit = paper_fit(lab, paper)
    d = lab - fit
    dL, dc = d[..., 0], np.hypot(d[..., 1], d[..., 2])
    # the soft shadow: the paper's own hue, darker, without an edge
    shadow = (dL < -1.0) & (dL > -40) & (dc < 2.2) & (g < 2.0)
    sure = cv2.morphologyEx((((dc > 4.0) | (dL > 3.0) | (dL < -45) | ((g > 3.0) & ((dc > 2.0) | (np.abs(dL) > 4)))) & ~paper).astype(np.uint8), cv2.MORPH_OPEN, K3)
    n, lbl, st, _ = cv2.connectedComponentsWithStats(sure, connectivity=8)
    if n < 2:
        return None
    top = st[1:, cv2.CC_STAT_AREA].max()
    fg = cv2.erode(np.isin(lbl, [c for c in range(1, n) if st[c, cv2.CC_STAT_AREA] > 0.02 * top]).astype(np.uint8), K3) > 0
    # the paper seen through the thing (inside a handle, between legs): flat paper with a strongly different thing around it
    holes = np.zeros((H, W), bool)
    n, lbl, st, _ = cv2.connectedComponentsWithStats((near & ~paper).astype(np.uint8), connectivity=4)
    for c in range(1, n):
        if st[c, cv2.CC_STAT_AREA] < 120:
            continue
        comp = lbl == c
        ring = (cv2.dilate(comp.astype(np.uint8), np.ones((11, 11), np.uint8)) > 0) & ~comp & ~near
        if ring.sum() > 20 and np.percentile(dc[ring] + np.abs(dL[ring]) / 3, 50) > 8:
            holes |= comp
    # what is neither the flat paper nor its soft shadow, and hangs together with what is surely the thing, is the thing
    _, lbl = cv2.connectedComponents(((~paper & ~shadow & ~holes) | fg).astype(np.uint8), connectivity=8)
    ids = np.unique(lbl[fg])
    m = np.isin(lbl, ids[ids > 0]) & ~holes
    # a patch in the shadow's colour is the thing's own shaded part when the thing is nearly all around it
    n, lbl = cv2.connectedComponents((shadow & ~paper & ~m).astype(np.uint8), connectivity=8)
    grown, beside = cv2.dilate(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0, cv2.dilate((paper | holes).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    for c in range(1, n):
        comp = lbl == c
        rim = cv2.dilate(comp.astype(np.uint8), K3) > 0
        a, b = int((rim & grown).sum()), int((rim & beside).sum())
        if a > 0 and b <= 0.15 * a:
            m |= comp
    # a flat patch of the paper's colour that the paper does not reach, with the thing all around it: the thing's own (a glaze)
    n, lbl = cv2.connectedComponents((~m & ~paper & ~holes).astype(np.uint8), connectivity=4)
    for c in range(1, n):
        comp = lbl == c
        rim = (cv2.dilate(comp.astype(np.uint8), K3) > 0) & ~comp
        if rim.any() and (rim & m).sum() >= 0.9 * rim.sum():
            m |= comp
    # on the shadow's side (right and down) a thin, smooth, darker tongue that an opening takes away is the shadow's end
    ys, xs = np.nonzero(m)
    if len(ys):
        r = max(5, round(0.03 * (xs.max() - xs.min())))
        opened = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))) > 0
        side = np.zeros((H, W), bool)
        side[:, int(xs.mean()):] = True
        side[int(np.percentile(ys, 60)):] = True
        m &= ~(~opened & side & (dL < -1.0) & (g < 2.5))
    m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2) > 0.5
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) > 0
    n, lbl, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
    if n > 2:
        top = st[1:, cv2.CC_STAT_AREA].max()
        m = np.isin(lbl, [c for c in range(1, n) if st[c, cv2.CC_STAT_AREA] > 0.04 * top])
    return m if m.any() else None


def no_shadow(still, m):
    """What came along of the contact shadow leaves the mask of a thing with a hue of its own. Measured on our stills (2026-12-24):
    the shadow on the cream paper is the paper made darker AND warmer (b* higher by 5 to 12, a* hardly moved), and flat. So the
    flat, darker, warmer pixels that are reached from outside the mask through such pixels go, and the plain paper that came
    along goes too. (the mask, whether anything was taken)"""
    H, W = still.shape[:2]
    lab, g = M.lab(M.blur(still, 0.8)).astype(np.float32), PL.blur_abs(still)
    e = max(6, round(0.03 * H))
    frame = np.zeros((H, W), bool)
    frame[:e] = frame[-e:] = frame[:, :e] = frame[:, -e:] = True
    d = lab - paper_fit(lab, frame)
    dL, dc = d[..., 0], np.hypot(d[..., 1], d[..., 2])
    flat = g < max(1.5, 1.8 * float(np.percentile(g[frame], 95)))
    warm = flat & (dL < -2) & (dL > -62) & (np.abs(d[..., 1]) < 4) & (d[..., 2] > 1.5) & (dc < 12.5)
    # only beside a thing that is far from the paper's hue in every part of it: a cream cushion, a lit shade and a pale stone are
    # flat, warm and a little darker than the paper themselves (the first try of this rule ate them), and keep their scrap
    core = m & ~warm
    hue = float(np.percentile(dc[core], 10)) if core.sum() > 500 else 0.0
    if hue >= 8:
        like, most = m & ((warm & (dc < min(12.5, 0.6 * hue))) | (flat & (np.abs(dL) < 2.5) & (dc < 2.5))), 0.3
    else:
        # a pale thing: only where the shadow lies (FB29: to the right and down), in the lowest and the rightmost tenth of
        # the mask, and never more than a small part of it
        ys, xs = np.nonzero(m)
        band = np.zeros((H, W), bool)
        band[int(np.percentile(ys, 90)):] = True
        band[:, int(np.percentile(xs, 93)):] = True
        # and only of a thing with a weave: its own surface is not flat, so what is flat, warm and darker at its rim is the
        # shadow. A smooth pale thing (a stone ball, a glazed bowl, a fabric cube) is flat and warm at its rim itself
        if float((flat & m & ~band).sum()) > 0.35 * float((m & ~band).sum()):
            return m, False
        like, most = m & warm & band, 0.06
    reach = ~m
    for _ in range(max(H, W)):
        more = (cv2.dilate(reach.astype(np.uint8), K3) > 0) & (like | reach)
        if (more == reach).all():
            break
        reach = more
    out = cv2.morphologyEx((m & ~reach).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
    n, lbl, st, _ = cv2.connectedComponentsWithStats(out.astype(np.uint8), connectivity=8)
    if n > 2:
        top = st[1:, cv2.CC_STAT_AREA].max()
        out = np.isin(lbl, [c for c in range(1, n) if st[c, cv2.CC_STAT_AREA] > 0.04 * top])
    # a thing is not made much smaller by its shadow: then the rule was wrong for it, and it is left as it was
    return (out, bool((m & ~out).sum() > 50)) if out.sum() > (1 - most) * m.sum() else (m, False)


def soft_shadow(still, m):
    """A second way of taking the contact shadow off, for a thing that keeps a scrap of it (a pale or two-coloured thing, which
    no_shadow leaves alone). It uses what is known of our stills (FB29): the shadow falls to the right and down, and it is the
    fitted paper made darker and warmer, as flat as the paper itself. The mask is entered only from its right and from below,
    and only through pixels that are as flat as the paper, darker than it and warmer; the thing's own edge is not flat, so
    where the mask ends on the thing itself there is no way in, and where it ends in the fading shadow there is.
    It is not safe for every thing (a smooth pale shade in its own shadow is flat, darker and warmer too): it is used for a
    product only after an eye saw that it helped (`post` in index.json). (the mask, whether anything was taken)"""
    H, W = still.shape[:2]
    lab, g = M.lab(M.blur(still, 0.8)).astype(np.float32), PL.blur_abs(still)
    e = max(6, round(0.03 * H))
    frame = np.zeros((H, W), bool)
    frame[:e] = frame[-e:] = frame[:, :e] = frame[:, -e:] = True
    d = lab - paper_fit(lab, frame)
    dL, dc = d[..., 0], np.hypot(d[..., 1], d[..., 2])
    flat = g < max(0.7, 1.3 * float(np.percentile(g[frame], 95)))
    # (the shadow fades into the plain paper at its far end, so the plain paper is a way in too)
    # (measured beside a raffia piece that leans on the wall: the deeper the shadow the warmer, L* -37 with a* +7 and b* +13;
    # so the hue it may have grows with how dark it is)
    deep = np.abs(dL)
    like = m & flat & (((dL < -1.5) & (dL > -62) & (d[..., 1] > -2) & (d[..., 1] < 2 + 0.2 * deep) & (d[..., 2] > 0.5) & (dc < 4 + 0.45 * deep)) | ((deep < 2.5) & (dc < 2.5)))
    ys, xs = np.nonzero(m)
    side = np.zeros((H, W), bool)
    side[:, int(xs.mean()):] = True
    side[int(ys.mean()):] = True
    reach = ~m & side
    for _ in range(max(H, W)):
        more = (cv2.dilate(reach.astype(np.uint8), K3) > 0) & (like | reach)
        if (more == reach).all():
            break
        reach = more
    out = cv2.morphologyEx((m & ~reach).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) > 0
    n, lbl, st, _ = cv2.connectedComponentsWithStats(out.astype(np.uint8), connectivity=8)
    if n > 2:
        top = st[1:, cv2.CC_STAT_AREA].max()
        out = np.isin(lbl, [c for c in range(1, n) if st[c, cv2.CC_STAT_AREA] > 0.04 * top])
    return (out, bool((m & ~out).sum() > 50)) if out.sum() > 0.6 * m.sum() else (m, False)


def cutout(still, use=None, post=None):
    """(the product's mask over its still, how it was made). `use` holds one of the two cuts, when an eye chose it"""
    if use == 'grabcut-clean':
        import live_local as LL
        m, how = LL.cut_mask(still)[0], 'grabcut-clean'
    elif use == 'paper-fit':
        m, how = whole(still), 'paper-fit'
    else:
        m, how = cutout0(still)
    m, cleaned = no_shadow(still, m)
    how += '+no-shadow' if cleaned else ''
    if post == 'soft-shadow':
        m, cleaned = soft_shadow(still, m)
        how += '+soft-shadow' if cleaned else ''
    return m, how


def cutout0(still):
    import live_local as LL
    a, _ = LL.cut_mask(still)
    b = whole(still)
    if b is None:
        return a, 'grabcut-clean'
    # The cut by the fitted paper is taken when the first one lost a part of the THING: what it has more must show the thing
    # itself (a hue that is not the paper's, a weave, a light of its own), not flat paper. A tripod lamp has more in it by a
    # quarter, all of it the paper between its legs (seen 2026-12-24), and keeps the first cut.
    H, W = still.shape[:2]
    lab, g = M.lab(M.blur(still, 0.8)).astype(np.float32), PL.blur_abs(still)
    e = max(6, round(0.03 * H))
    frame = np.zeros((H, W), bool)
    frame[:e] = frame[-e:] = frame[:, :e] = frame[:, -e:] = True
    d = lab - paper_fit(lab, frame)
    thing = (np.hypot(d[..., 1], d[..., 2]) > 4.0) | (d[..., 0] > 3.0) | (g > max(2.0, 2.4 * float(np.percentile(g[frame], 95))))
    lost = (b & ~a & thing).sum() / max(1, a.sum())

    def fill(m):
        ys, xs = np.nonzero(m)
        return m.sum() / max(1, (ys.max() - ys.min() + 1) * (xs.max() - xs.min() + 1))
    # (and not when it took in the paper: a thing fills its own box, the paper around it does not)
    if lost > 0.06 and b.sum() < 2.2 * a.sum() and fill(b) >= 0.9 * fill(a):
        return b, 'paper-fit'
    return a, 'grabcut-clean'


def still_1024(pid):
    """the product's still as export_catalog.py writes it, or (None, why)"""
    path, why = PL.still_of(pid)
    if why:
        return None, why
    im = cv2.imread(os.path.join(PL.REPO, path))
    if max(im.shape[:2]) != 1024:
        im = cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_LANCZOS4 if max(im.shape[:2]) < 1024 else cv2.INTER_AREA)
    # the very pixels of the file the catalogue holds (a JPEG of quality 92): the mask is of that file
    return cv2.imdecode(np.frombuffer(PL.jpeg_bytes(im, 92), np.uint8), cv2.IMREAD_COLOR), path


def index():
    return PL.load(INDEX) if os.path.exists(INDEX) else dict(version=1, products={})


def mask_of(pid, still):
    """the kept mask of a product when it was made of this very still, else one made now. (mask, its line of the index)"""
    row = index()['products'].get(pid) or {}
    f = os.path.join(DIR, pid + '.png')
    if row and os.path.exists(f) and row.get('still_sha') == PL.sha(still.tobytes()):
        return cv2.imread(f, cv2.IMREAD_GRAYSCALE) > 127, row
    m, how = cutout(still)
    return m, {'from': how + ', made now and not kept', 'eye': None}


def tiles(rows, path, start=1, tile=220, cols=9):
    """a contact sheet on mid-grey, where a bitten edge and a scrap of the paper both show; every tile has its number"""
    out = []
    for k, (m, im) in enumerate(rows):
        t = np.full((tile, tile, 3), 128, np.uint8)
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        a = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.8)[y0:y1, x0:x1, None]
        v = (im[y0:y1, x0:x1].astype(np.float32) * a + 128 * (1 - a)).astype(np.uint8)
        f = (tile - 24) / max(v.shape[:2])
        v = cv2.resize(v, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
        oy, ox = (tile - v.shape[0]) // 2 + 8, (tile - v.shape[1]) // 2
        t[oy:oy + v.shape[0], ox:ox + v.shape[1]] = v
        for colour, thick in (((0, 0, 0), 3), ((255, 255, 255), 1)):
            cv2.putText(t, str(start + k), (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, colour, thick)
        out.append(t)
    while len(out) % cols:
        out.append(np.full((tile, tile, 3), 128, np.uint8))
    cv2.imwrite(path, np.vstack([np.hstack(out[i:i + cols]) for i in range(0, len(out), cols)]), [cv2.IMWRITE_JPEG_QUALITY, 90])


def build(sheet, only=None):
    import export_catalog as X
    os.makedirs(DIR, exist_ok=True)
    idx, rows, names = index(), [], []
    for c in sorted(X.candidates(), key=lambda c: c['product']['id']):
        pid = c['product']['id']
        w = PL.names().get((PL.catalog(pid) or {}).get('card_id'))
        if not w or w.get('skip'):
            continue
        im, path = still_1024(pid)
        if im is None:
            continue
        sha, old, f = PL.sha(im.tobytes()), idx['products'].get(pid) or {}, os.path.join(DIR, pid + '.png')
        if old.get('by') == 'candidates.py' and old.get('still_sha') == sha and os.path.exists(f):
            m = cv2.imread(f, cv2.IMREAD_GRAYSCALE) > 127  # cut by candidates.py and passed by QA: kept as it is while its still is the same
        elif (old.get('from') == 'hand' or (only and pid not in only)) and os.path.exists(f):
            m = cv2.imread(f, cv2.IMREAD_GRAYSCALE) > 127
            idx['products'][pid] = dict(old, still=path, still_sha=sha)
        else:
            m, how = cutout(im, old.get('use'), old.get('post'))
            cv2.imwrite(f, m.astype(np.uint8) * 255, [cv2.IMWRITE_PNG_COMPRESSION, 9])
            same = old.get('still_sha') == sha and old.get('from') == how
            idx['products'][pid] = dict(still=path, still_sha=sha, **{'from': how}, **({'use': old['use']} if old.get('use') else {}), **({'post': old['post']} if old.get('post') else {}),
                                        eye=old.get('eye') if same else None, why=old.get('why') if same else None)
        rows.append((m, im))
        names.append(pid)
    PL.save(INDEX, idx)
    os.makedirs(sheet, exist_ok=True)
    half = (len(rows) + 1) // 2
    for k, part in enumerate((rows[:half], rows[half:])):
        tiles(part, os.path.join(sheet, f'cutouts-{k + 1}.jpg'), start=1 + k * half)
    for k, pid in enumerate(names):
        row = idx['products'][pid]
        print(f"{k + 1:3d} {pid}  [{row['from']}]  eye: {row.get('eye') or '-'}{' (' + row['why'] + ')' if row.get('why') else ''}")
    print(f'{len(rows)} masks in {DIR}; the sheets on mid-grey: {sheet}/cutouts-1.jpg, cutouts-2.jpg')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build')
    b.add_argument('--sheet', default=os.path.join(PL.work(), 'cutouts'))
    b.add_argument('--only', default='', help='product ids, with commas: only their masks are made again')
    u = sub.add_parser('use', help='hold one of the two cuts for a product, when an eye chose it; then build --only it')
    u.add_argument('product')
    u.add_argument('cut', choices=['grabcut-clean', 'paper-fit', 'auto'])
    e = sub.add_parser('eye')
    e.add_argument('product')
    e.add_argument('said', choices=['ok', 'fails'])
    e.add_argument('why', nargs='?', default=None)
    a = ap.parse_args(argv)
    if a.cmd == 'build':
        return build(a.sheet, set(a.only.split(',')) if a.only else None)
    idx = index()
    if a.product not in idx['products']:
        raise SystemExit(f'{a.product}: no mask of it (cutouts.py build)')
    if a.cmd == 'use':
        idx['products'][a.product].pop('use', None)
        if a.cut != 'auto':
            idx['products'][a.product]['use'] = a.cut
        return PL.save(INDEX, idx)
    idx['products'][a.product].update(eye=a.said, why=a.why)
    PL.save(INDEX, idx)


if __name__ == '__main__':
    main()
