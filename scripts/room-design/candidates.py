#!/usr/bin/env python3
"""candidates.py: cut-outs that wait for an eye (MOCK62). $0, no network. Nothing here reaches the export.

  python3 scripts/room-design/candidates.py build [product id ...]    the masks and the index
  python3 scripts/room-design/candidates.py sheet <folder> [id ...]   the sheets: dark, light and coloured ground, x2, with sizes
  python3 scripts/room-design/candidates.py approve <qa file>         what QA passed goes to the folder above and to names.json

`assets/room-design/cutouts/candidates/<product id>.png` is the mask over the still (1024 px, JPEG 92, as in cutouts.py), and
`index.json` beside it says of which still, on what evidence that still passed QA, how it was cut, and what is missing before it
can be used. export_catalog.py and make-room-design.ts read only the folder above, so a candidate is not on the page until
someone else said yes to it. `approve` reads that from the QA file (rows of `id`, `verdict`, `reason`, `mask_sha`), never from here.
A verdict is of one mask: the row's `mask_sha` is the hash of the file QA read (pilot.sha), and a row without one, or of another
mask, says nothing. So a mask that was cut again waits for its own reading, and a `fail` of the mask before it does not stop it. Of
two readings of the same mask the later one holds (the date in the name of the QA file, then the order of the rows). `seen` in the
index is the mask that `eye` is about. Every candidate with an `eye: ok` for the mask it has now is then moved, but only when its
still is the one the registry gives the product (pilot.still_of): the others keep their `eye` and wait, and the same command takes
them once the registry has the still. A product with a `hold` in candidates.json does not go in at all.

A cut starts from one of the cutters of cutouts.py (or, for a lit lamp, whose shade has the paper's own light, from an outline
drawn by hand), and then:
 - seg:  the paper is fitted far from the thing, and what is paper or its soft shadow is taken out by GrabCut;
 - snap: the edge moves to where the colour changes, each point against the colours beside it, which takes the cream halo away;
 - the hints of cut_hints.json: `cut` and `add` polygons in still pixels, where an eye saw a scrap of shadow or a lost flank.
"""
from __future__ import annotations

import json
import os
import re
import sys
from multiprocessing import Pool

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cutouts as CU  # noqa: E402
import pilot as PL  # noqa: E402

M = PL.M
DIR = os.path.join(CU.DIR, 'candidates')
INDEX = os.path.join(DIR, 'index.json')
HINTS = os.path.join(HERE, 'cut_hints.json')
BY = 'candidates.py'
LIST = os.path.join(HERE, 'candidates.json')


def E(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def G(a, s):
    return cv2.GaussianBlur(a, (0, 0), s)


def u8(m):
    return m.astype(np.uint8)


def still(path):
    im = cv2.imread(os.path.join(PL.REPO, path))
    if max(im.shape[:2]) != 1024:
        im = cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_LANCZOS4 if max(im.shape[:2]) < 1024 else cv2.INTER_AREA)
    return cv2.imdecode(np.frombuffer(PL.jpeg_bytes(im, 92), np.uint8), cv2.IMREAD_COLOR)


def keep(m, frac=0.03):
    n, lbl, st, _ = cv2.connectedComponentsWithStats(u8(m), connectivity=8)
    if n < 2:
        return m
    top = st[1:, cv2.CC_STAT_AREA].max()
    return np.isin(lbl, [c for c in range(1, n) if st[c, cv2.CC_STAT_AREA] > frac * top])


def poly(shape, points):
    """a polygon in still pixels, to a sixteenth of a pixel"""
    m = np.zeros(shape[:2], np.uint8)
    cv2.fillPoly(m, [np.round(np.array(points, np.float64) * 16).astype(np.int32)], 1, cv2.LINE_8, 4)
    return m > 0


def paper(im, far):
    """Lab, and the paper as a smooth field of the fourth degree through the pixels far from the thing"""
    lab = M.lab(M.blur(im, 1.0)).astype(np.float32)
    H, W = lab.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    yy, xx = yy / H - 0.5, xx / W - 0.5
    A = np.stack([xx**i * yy**j for i in range(5) for j in range(5 - i)], -1).reshape(H * W, -1)
    ok = far
    for _ in range(4):
        idx = np.nonzero(ok.ravel())[0]
        idx = idx[:: max(1, len(idx) // 30000)]
        fit = (A @ np.linalg.lstsq(A[idx], lab.reshape(-1, 3)[idx], rcond=None)[0]).reshape(H, W, 3)
        e = np.abs(lab - fit).max(-1)
        ok = far & (e < max(1.2, np.percentile(e[ok], 85)))
    return lab, fit.astype(np.float32)


def seg(im, base, pale=False, grow=14):
    g = PL.blur_abs(im)
    far = ~(cv2.dilate(u8(base), E(45)) > 0)
    lab, fit = paper(im, far)
    d = lab - fit
    dL, deep = d[..., 0], np.abs(d[..., 0])
    # what is left of the hue after the shadow's own warm shift
    ch = np.hypot(d[..., 1] - np.where(dL < 0, 0.1 * deep, 0), d[..., 2] - np.where(dL < 0, 0.25 * deep, 0))
    flat = G(g, 1.5) < max(1.5, 2.0 * float(np.percentile(g[far], 95)))
    bg = flat & (dL < 3) & (dL > -45) & (ch < (3 if pale else 3 + 0.18 * deep))
    rim = np.zeros_like(base)
    rim[:8] = rim[-8:] = rim[:, :8] = rim[:, -8:] = True
    _, lbl = cv2.connectedComponents(u8(bg), connectivity=4)
    ids = np.unique(lbl[rim & bg])
    out = np.isin(lbl, ids[ids > 0])
    n, lbl, st, _ = cv2.connectedComponentsWithStats(u8(bg & ~out), connectivity=4)
    holes = np.zeros_like(base)
    for c in range(1, n):
        if st[c, cv2.CC_STAT_AREA] > 250:
            q = lbl == c
            if not pale or np.median(deep[q]) < 6:
                holes |= q
    near = cv2.dilate(u8(base), E(grow)) > 0
    fg = cv2.erode(u8(~bg & near), E(2)) > 0
    fg |= cv2.erode(u8(base & ~out & ~holes), E(5)) > 0
    tri = np.full(base.shape, cv2.GC_PR_BGD, np.uint8)
    tri[base & ~out] = cv2.GC_PR_FGD
    tri[(cv2.erode(u8(out | holes), E(2)) > 0) | ~near] = cv2.GC_BGD
    tri[keep(fg)] = cv2.GC_FGD
    cv2.setRNGSeed(1)
    cv2.grabCut(im, tri, None, np.zeros((1, 65)), np.zeros((1, 65)), 3, cv2.GC_INIT_WITH_MASK)
    return keep(G(((tri == cv2.GC_FGD) | (tri == cv2.GC_PR_FGD)).astype(np.float32), 1.3) > 0.5)


def snap(im, m, band, sig=9, it=60):
    f = M.lab(M.blur(im, 0.7)).astype(np.float32)
    f[..., 0] *= 0.7
    core, lim = cv2.erode(u8(m), E(band)) > 0, cv2.dilate(u8(m), E(4)) > 0

    def mean(w):
        s = G(w, sig) + 1e-4
        return np.stack([G(f[..., c] * w, sig) / s for c in range(3)], -1)
    for k in range(it):
        w = m.astype(np.float32)
        a, b = mean(w), mean(1 - w)
        s = ((f - b) ** 2).sum(-1) - ((f - a) ** 2).sum(-1)
        s = G(np.clip(s / (((a - b) ** 2).sum(-1) + 4), -1, 1), 1.6)
        edge = (cv2.dilate(u8(m), E(1)) > 0) & ~(cv2.erode(u8(m), E(1)) > 0)
        new = m.copy()
        new[edge] = s[edge] > 0
        new = (new | core) & lim
        if k % 10 == 9:
            new = G(new.astype(np.float32), 1.5) > 0.5
        if (new == m).all():
            break
        m = new
    return keep(G(m.astype(np.float32), 1.2) > 0.5)


def start(im, how):
    if how == 'auto+grabcut-clean':  # a shade from the first, a stem from the second
        a, b = start(im, 'auto'), start(im, 'grabcut-clean')
        ys = np.nonzero(b)[0]
        y = int(ys.min() + 0.3 * (ys.max() - ys.min()))
        b[:y] |= a[:y]
        return b
    return CU.cutout(im, **({} if how == 'auto' else {'post': how} if how == 'soft-shadow' else {'use': how}))[0]


def cut(im, h):
    if h.get('outline'):
        m = np.zeros(im.shape[:2], bool)
        for p in h['outline']:
            m |= poly(im.shape, p)
        return m, 'drawn by hand'
    b = start(im, h['base'])
    m = snap(im, seg(im, b, h.get('pale', False)), h['band'])
    if h.get('close'):
        m = np.pad(m, 20)
        m = (cv2.morphologyEx(u8(m), cv2.MORPH_CLOSE, E(h['close'])) > 0)[20:-20, 20:-20]
    if h.get('above'):
        m[: h['above']] = False
    for p in h.get('add', []):
        m |= poly(im.shape, p)
    for p in h.get('cut', []):
        m &= ~poly(im.shape, p)
    m = keep(cv2.morphologyEx(u8(m), cv2.MORPH_OPEN, E(2)) > 0) if not h.get('above') else keep(m)
    return m, h['base'] + '+seg+snap' + ('+hints by hand' if h.get('cut') or h.get('add') else '')


def write(f, b):
    """a new file under the old name: a copy of the tree may hold a hard link to the old one"""
    with open(f + '.new', 'wb') as g:
        g.write(b)
    os.replace(f + '.new', f)


def file_sha(f):
    with open(f, 'rb') as g:
        return PL.sha(g.read())


def one(row):
    im = still(row['still'])
    m, how = cut(im, PL.load(HINTS)[row['id']])
    write(os.path.join(DIR, row['id'] + '.png'), cv2.imencode('.png', u8(m) * 255, [cv2.IMWRITE_PNG_COMPRESSION, 9])[1].tobytes())
    ys, xs = np.nonzero(m)
    return row['id'], dict(row, still_sha=PL.sha(im.tobytes()), **{'from': how}, box=[int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)])


def build(only):
    os.makedirs(DIR, exist_ok=True)
    old = PL.load(INDEX)['products'] if os.path.exists(INDEX) else {}
    kept = CU.index()['products']
    rows = [r for r in PL.load(LIST)['products'] if (r['id'] in only if only else (kept.get(r['id']) or {}).get('by') != BY)]
    with Pool(4) as p:
        made = dict(p.imap(one, rows))
    for pid, r in made.items():
        was = old.get(pid) or {}
        same = was.get('seen') == file_sha(os.path.join(DIR, pid + '.png')) and was.get('still_sha') == r['still_sha']
        r.pop('id')
        # `seen` stays: it is the mask QA read, and tells that this one is another
        old[pid] = dict(r, over_plan=None, eye=was.get('eye') if same else None, why=was.get('why') if same else None, **{k: was[k] for k in ('seen', 'qa_cut') if k in was})
    save(old)


def save(products):
    note = 'candidates only: the export does not read this folder; `eye` is what QA said'
    write(INDEX, (json.dumps(dict(version=1, note=note, products=dict(sorted(products.items()))), ensure_ascii=False, indent=1) + '\n').encode('utf-8'))


def day(name):
    """the date in the name of a QA file; '' when it has none"""
    return (re.findall(r'\d{4}-\d{2}-\d{2}', os.path.basename(name or '')) or [''])[-1]


def verdicts(idx, qa, rows, shas):
    """What a QA file says of the masks that lie here now goes into the index. `shas`: the hash of every one of them. (what the
    file says of other masks, as lines to print)"""
    other = []
    for q in rows:
        pid = q['id']
        if pid not in idx:
            continue
        r = idx[pid]
        if q.get('mask_sha') != shas[pid]:
            other.append(f"not of this mask  {pid}: the row is of {q.get('mask_sha') or 'no mask by hash'}, the mask here is {shas[pid]}")
            continue
        if r.get('seen') == shas[pid] and r.get('eye') and day(r.get('qa_cut')) > day(qa):
            other.append(f"an older reading  {pid}: {r['qa_cut']} is later")
            continue
        r.update(eye='ok' if q['verdict'] == 'pass' else 'fails', why=q['reason'], qa_cut=qa, seen=shas[pid])
    return other


def approve(qa):
    idx, kept, words = PL.load(INDEX)['products'], CU.index(), PL.names()
    hold = {r['id']: r['hold'] for r in PL.load(LIST)['products'] if r.get('hold')}
    shas = {pid: file_sha(os.path.join(DIR, pid + '.png')) for pid in idx}
    for line in verdicts(idx, os.path.relpath(os.path.abspath(qa), PL.REPO), PL.load(qa), shas):
        print(line)
    for pid in list(idx):
        r = idx[pid]
        f = os.path.join(DIR, pid + '.png')
        if r.get('eye') != 'ok' or r.get('seen') != shas[pid]:
            continue
        path, why = PL.still_of(pid)
        wait = hold.get(pid) or (None if path == r['still'] else f"its still is not the product's in the registry yet ({why or path})")
        if wait:
            print(f'waits  {pid}: {wait}')
            continue
        os.replace(f, os.path.join(CU.DIR, pid + '.png'))
        kept['products'][pid] = dict(still=r['still'], still_sha=r['still_sha'], **{'from': r['from']}, by=BY, eye='ok', why=r['why'], qa=r['qa_cut'])
        words[r['card']] = r['words']
        del idx[pid]
        print(f'in     {pid}')
    kept['products'] = dict(sorted(kept['products'].items()))
    PL.save(CU.INDEX, kept)
    PL.save(os.path.join(HERE, 'names.json'), dict(sorted(words.items())))
    save(idx)


GROUNDS = [('dark', (38, 34, 32)), ('light', (246, 248, 250)), ('coloured', (150, 96, 40))]


def pasted(im, m, ground, size):
    """as the page pastes it: cut-out over a flat ground, scaled to `size` pixels on the longer side"""
    ys, xs = np.nonzero(m)
    y0, y1, x0, x1 = max(0, ys.min() - 6), ys.max() + 7, max(0, xs.min() - 6), xs.max() + 7
    a = G(cv2.erode(u8(m), E(1)).astype(np.float32), 0.8)[y0:y1, x0:x1, None]
    v = im[y0:y1, x0:x1].astype(np.float32) * a + np.array(ground, np.float32) * (1 - a)
    f = size / max(v.shape[:2])
    return cv2.resize(v.clip(0, 255).astype(np.uint8), None, fx=f, fy=f, interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_CUBIC)


def sheet(folder, only=(), per=3, size=560):
    """x2: the longer side of the thing is 560 pixels, about twice what it gets in the made picture"""
    os.makedirs(folder, exist_ok=True)
    idx = PL.load(INDEX)['products']
    order = sorted((k for k in idx if not only or k in only), key=lambda k: (idx[k]['icon'], k))
    for n in range(0, len(order), per):
        lines = []
        for pid in order[n: n + per]:
            r = idx[pid]
            im, m = still(r['still']), cv2.imread(os.path.join(DIR, pid + '.png'), 0) > 127
            tiles = []
            for _, bg in GROUNDS:
                v = pasted(im, m, bg, size)
                t = np.full((max(v.shape[0] + 30, 240), size + 30, 3), bg, np.uint8)
                x = (t.shape[1] - v.shape[1]) // 2
                t[15: 15 + v.shape[0], x: x + v.shape[1]] = v
                tiles.append(t)
            line = np.hstack(tiles)
            head = np.full((46, line.shape[1], 3), 255, np.uint8)
            d = r['size_cm']
            cv2.putText(head, f"{r['icon']}: {pid}", (8, 18), 0, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
            cv2.putText(head, f"{d}   {', '.join(r['styles'])}   {r['words']['name']}", (8, 38), 0, 0.45, (70, 70, 70), 1, cv2.LINE_AA)
            lines += [head, line]
        cv2.imwrite(os.path.join(folder, f'candidates-{n // per + 1:02d}.jpg'), np.vstack(lines), [cv2.IMWRITE_JPEG_QUALITY, 90])


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'build':
        build(sys.argv[2:])
    elif len(sys.argv) > 2 and sys.argv[1] == 'sheet':
        sheet(sys.argv[2], sys.argv[3:])
    elif len(sys.argv) == 3 and sys.argv[1] == 'approve':
        approve(sys.argv[2])
    else:
        sys.exit(__doc__)
