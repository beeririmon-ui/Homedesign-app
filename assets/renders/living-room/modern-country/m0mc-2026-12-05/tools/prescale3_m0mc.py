"""prescale3_m0mc.py: fix round 1 of M0-MC (QA M0MC-F2, F3, F6), the products to their card sizes in code before one nano repair edit, 0 tokens.
  python3.12 -I -B prescale3_m0mc.py <hero.png> <plate_reg.png> <masks_dir> <out.png> <out_masks_dir>
The sizes against the clay (QA 2026-12-09, measured at the clay, not the table front):
  tray 278 px -> 146 (x0.533, about its centre)      bowl 200 -> 135 (x0.69, about its centre, 6 px back-left on the tray)
  chamberstick saucer+cup x0.65 about the taper's foot, the taper kept, stretched down to the new cup
  floral covers 305 -> ~222 (x0.73, about the bottom centre)   chenille 267 -> 221 (x0.83, about the bottom centre, a 45 x 45 square)
  floor lamp: the shade x0.87 in width about the pole axis, the round base x0.87 about its foot centre; the vacated wall, panelling
  and floor are the registered plate x the local hero/plate ratio (sigma 25 on a ring), so the structure is the plate's.
The cushions and the table group leave Telea smudges on purpose: the nano repair edit (E1-fix1) repaints them at the new sizes."""
import json
import os
import sys

import cv2
import numpy as np

W, H = 2720, 1530
SC = {'tray': 0.533, 'bowl': 0.69, 'floral-L': 0.73, 'floral-R': 0.73, 'chenille': 0.83}


def nc(v, w, s):
    w = w.astype(np.float32)
    if v.ndim == 3: w = w[..., None]
    a = cv2.GaussianBlur(v * w, (0, 0), s); b = cv2.GaussianBlur(w, (0, 0), s)
    if b.ndim == 2 and a.ndim == 3: b = b[..., None]
    return a / np.maximum(b, 1e-6)


def warp(img, m, A):
    i2 = cv2.warpAffine(img, A, (W, H), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    m2 = cv2.warpAffine(m.astype(np.float32), A, (W, H), flags=cv2.INTER_LINEAR)
    return i2, (m2 > 0.5).astype(np.uint8)


def S(s, cx, cy, sy=None):
    sy = s if sy is None else sy
    return np.float32([[s, 0, cx * (1 - s)], [0, sy, cy * (1 - sy)]])


def bb(m):
    ys, xs = np.nonzero(m); return xs.min(), ys.min(), xs.max(), ys.max()


def main(hero, plate, md, out, omd):
    Hm = cv2.imread(hero); P = cv2.imread(plate); os.makedirs(omd, exist_ok=True)
    M = {f[:-4]: (cv2.imread(f'{md}/{f}', 0) > 127).astype(np.uint8) for f in os.listdir(md) if f.endswith('.png')}
    rep = {}
    # 1. the table group and the cushions: fill the old silhouettes (Telea), lay the scaled patches back, lowest first.
    # The chambersticks: per holder, only the saucer+cup (the bottom 45 rows) is filled and scaled
    # x0.65 about the taper's foot; the taper and its flame stay where they are, their bottom 40 rows stretched down into the new cup.
    cs = M['candles'].sum(0); cut = 1025 + int(np.argmin(cs[1025:1076]))   # the two holders touch: split at the emptiest column
    halves = [M['candles'].copy(), M['candles'].copy()]; halves[0][:, cut:] = 0; halves[1][:, :cut] = 0
    hold = []
    for m in halves:
        x0, y0, x1, y1 = bb(m); wid = m.sum(1)
        yc = y1 - 45; base = m.copy(); base[:yc] = 0   # the saucer and cup: about 4 cm of a 94-101 px wide 10 cm saucer (the mask is blobby round the taper)
        txs = np.nonzero(m[yc - 30:yc - 5].any(0))[0]; tcx = float(np.median(txs)) if len(txs) else (x0 + x1) / 2
        hold.append((m, base, yc, y1, tcx))
    old = np.zeros((H, W), np.uint8)
    for k in ('tray', 'bowl', 'floral-L', 'floral-R', 'chenille'): old |= M[k]
    for _, base, _, _, _ in hold: old |= base
    img = cv2.inpaint(Hm, cv2.dilate(old, np.ones((7, 7), np.uint8)), 9, cv2.INPAINT_TELEA)
    new = {}
    for k in ('floral-L', 'floral-R', 'tray', 'bowl', 'chenille'):
        x0, y0, x1, y1 = bb(M[k]); s = SC[k]
        if k in ('tray', 'bowl'): A = S(s, (x0 + x1) / 2, (y0 + y1) / 2)
        elif k == 'chenille': A = S(s, (x0 + x1) / 2, y1, 1.06)   # 45 x 45: as tall as the florals, not a lumbar
        else: A = S(s, (x0 + x1) / 2, y1)
        if k == 'bowl': A[0, 2] -= 6; A[1, 2] -= 3
        i2, m2 = warp(Hm, M[k], A); new[k] = m2
        a = cv2.GaussianBlur(m2.astype(np.float32), (0, 0), 0.7)[..., None]
        img = (i2 * a + img * (1 - a)).astype(np.uint8)
        nx0, ny0, nx1, ny1 = bb(m2); rep[k] = dict(old_w=int(x1 - x0 + 1), new_w=int(nx1 - nx0 + 1), new_h=int(ny1 - ny0 + 1), s=s)
    cm = np.zeros((H, W), np.uint8); rep['candles'] = []
    for m, base, yc, y1, tcx in hold:
        s = 0.65; ycn = int(round(y1 - (y1 - yc) * s)); c0, c1 = int(tcx) - 11, int(tcx) + 12
        strip = Hm[yc - 40:yc + 2, c0:c1]; sm = m[yc - 40:yc + 2, c0:c1].astype(np.float32)
        hh = ycn + 2 - (yc - 40)
        st = cv2.resize(strip, (c1 - c0, hh), interpolation=cv2.INTER_CUBIC); smm = cv2.resize(sm, (c1 - c0, hh), interpolation=cv2.INTER_LINEAR)
        a = cv2.GaussianBlur(smm, (0, 0), 0.6)[..., None]; reg = img[yc - 40:ycn + 2, c0:c1]
        img[yc - 40:ycn + 2, c0:c1] = (st * a + reg * (1 - a)).astype(np.uint8)
        i2, mb = warp(Hm, base, S(s, tcx, y1))
        a = cv2.GaussianBlur(mb.astype(np.float32), (0, 0), 0.7)[..., None]; img = (i2 * a + img * (1 - a)).astype(np.uint8)
        tm = m.copy(); tm[yc:] = 0; tm[yc - 40:ycn + 2, c0:c1] |= (smm > 0.5).astype(np.uint8)
        cm |= mb | tm; bx, bo = bb(mb), bb(base)
        rep['candles'].append(dict(cup_top=int(yc), new_cup_top=ycn, taper_x=round(tcx, 1), saucer_old_w=int(bo[2] - bo[0] + 1), saucer_new_w=int(bx[2] - bx[0] + 1)))
    new['candles'] = cm
    # 2. the floor lamp: shade x0.87 in width about the pole axis, base x0.87 about its foot; the vacated area from the plate
    fl = M['floor-lamp']; x0, y0, x1, y1 = bb(fl); wid = fl.sum(1)
    pole_rows = [y for y in range(y0 + 200, y1 - 60) if 0 < wid[y] < 85]
    pxs = [np.nonzero(fl[y])[0].mean() for y in pole_rows[::10]]; cx = float(np.median(pxs))
    ys_shade = [y for y in range(y0, y0 + 260) if wid[y] >= 100]; ysh1 = max(ys_shade) + 1
    ys_base = [y for y in range(y1 - 80, y1 + 1) if wid[y] >= 90]; yb0 = min(ys_base)
    shade = fl.copy(); shade[ysh1:] = 0; base = fl.copy(); base[:yb0] = 0; pole = fl & (1 - shade) & (1 - base)
    i_s, m_s = warp(Hm, shade, S(0.87, cx, 0, 1.0)); i_b, m_b = warp(Hm, base, S(0.87, cx, y1))
    newl = m_s | m_b | pole
    Hf, Pf = Hm.astype(np.float32), P.astype(np.float32)
    others = np.zeros((H, W), np.uint8)
    for k, m in M.items():
        if k != 'floor-lamp': others |= m
    ring = (cv2.dilate(fl, np.ones((61, 61), np.uint8)) > 0) & (cv2.dilate(fl, np.ones((9, 9), np.uint8)) == 0) & (others == 0)
    g = nc(Hf / np.maximum(Pf, 4), ring, 25); fillp = np.clip(Pf * np.clip(g, 0.3, 2.5), 0, 255).astype(np.uint8)
    vac = (cv2.dilate(fl, np.ones((5, 5), np.uint8)) > 0) & (newl == 0) & (others == 0)
    va = cv2.GaussianBlur(vac.astype(np.float32), (0, 0), 1.2)[..., None]
    img = (fillp * va + img * (1 - va)).astype(np.uint8)
    for i2, m2 in ((i_s, m_s), (i_b, m_b)):
        a = cv2.GaussianBlur(m2.astype(np.float32), (0, 0), 0.7)[..., None]; img = (i2 * a + img * (1 - a)).astype(np.uint8)
    new['floor-lamp'] = newl
    sb, bbx = bb(m_s), bb(m_b)
    rep['floor-lamp'] = dict(pole_cx=round(cx, 1), shade_old_w=int(bb(shade)[2] - bb(shade)[0] + 1), shade_new_w=int(sb[2] - sb[0] + 1),
                             base_old_w=int(bb(base)[2] - bb(base)[0] + 1), base_new_w=int(bbx[2] - bbx[0] + 1), vacated_px=int(vac.sum()))
    cv2.imwrite(out, img)
    for k, m in M.items(): cv2.imwrite(f'{omd}/{k}.png', (new.get(k, m) * 255).astype(np.uint8))
    zone = np.zeros((H, W), np.uint8)   # the E1 paste zone: the old and new silhouettes of the table group and the cushions, padded
    for k in ('tray', 'bowl', 'candles', 'floral-L', 'floral-R', 'chenille'): zone |= M[k] | new[k]
    cv2.imwrite(f'{omd}/../zone-e1fix1.png', cv2.dilate(zone, np.ones((31, 31), np.uint8)) * 255)
    print(json.dumps(rep))


if __name__ == '__main__':
    main(*sys.argv[1:6])
