"""still11.py: FB128 round 11, part B (R10-1, $0). Re-cut the recolour mask of our studio still
R-nordic-master-studio-still-trinket-dish-2 on the dish silhouette only, and write -v3 (the original and -v2 untouched).

The still has no alpha (RGB webp, no matte on disk: neither the fb101 raw PNG nor the fb122 webps carry one), so the
silhouette is cut from the still's own edge ("alpha edge"):
  1. seed = the round-10 chroma/speckle mask (post10 op_still) eroded by ERODE px: surely dish, clear of the shadow strip
     QA found (4-6 px of cast / contact shadow inside the -v2 mask);
  2. background markers = everything outside that mask dilated by 2 px;
  3. watershed (OpenCV, on the still itself, blur sigma 0.6) between them: the boundary lands on the biggest colour step
     of the dish's own outline (dark rim -> cast shadow, base -> contact line), not on the soft shadow ramp;
  4. a 1-px inward feather (weight 1 from 1.5 px inside the silhouette, 0 at its edge): every pixel outside the
     silhouette, the whole cast and contact shadow included, stays byte-identical to the original (lossless webp).
The recolour itself is the round-10 one (L* + 8 with a soft shoulder above 88; a*/b* = (v - core) x chroma ratio + target).

Checks written to $HD_SCRATCH/fb128/r11-still/still11.json: dE00 against #D6C3A3 (round-10 measures + QA's L* 10-90 core),
pixels changed outside the silhouette (must be 0), the ring 1-40 px outside, L* profiles across the dish edge on the
right wall and under the base (the R10-1 rows/columns), and x1 / x2 / x4 crops for the eye.

usage: HD_SCRATCH=... python3.12 still11.py [--trial]
"""
from __future__ import annotations

import hashlib
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'fb128_r10'))
import wheel_fb128 as W  # noqa: E402
import post10 as P10  # noqa: E402

sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
to_lab, from_lab, de00, main_colour = P10.to_lab, P10.from_lab, P10.de00, P10.main_colour
ERODE = 9
OUTD = os.path.join(W.SCR, 'fb128', 'r11-still')


def v2_mask(lab):
    """the round-10 mask, exactly as post10.op_still built it"""
    C = np.hypot(lab[..., 1], lab[..., 2])
    hpL = lab[..., 0] - cv2.GaussianBlur(lab[..., 0], (0, 0), 1.5)
    sd = np.sqrt(cv2.GaussianBlur(hpL ** 2, (0, 0), 1.5))
    m = (((C > 20) & (sd > 0.8)) | ((sd > 1.2) & (C > 10) & (lab[..., 0] < 78))) & (lab[..., 0] < 89)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lb, stt, _ = cv2.connectedComponentsWithStats(m)
    m = lb == (1 + np.argmax(stt[1:, 4]))
    return ndi.binary_fill_holes(cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)).astype(bool))


def silhouette(lab, m2, img):
    disk = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    fg = cv2.erode(m2.astype(np.uint8), disk(ERODE)).astype(bool)
    bg = ~cv2.dilate(m2.astype(np.uint8), disk(2)).astype(bool)
    g = np.zeros(lab.shape[:2], np.float32)
    for c, wt in ((0, 1.0), (1, 0.5), (2, 0.5)):
        ch = cv2.GaussianBlur(lab[..., c], (0, 0), 0.8)
        g += wt * np.hypot(cv2.Sobel(ch, cv2.CV_32F, 1, 0), cv2.Sobel(ch, cv2.CV_32F, 0, 1))
    mk = np.zeros(lab.shape[:2], np.int32)
    mk[bg] = 1
    mk[fg] = 2
    # OpenCV's watershed floods from the markers by the colour step between neighbours, so the boundary lands on the
    # biggest step of the still's own outline inside the band (dark rim -> cast shadow, dish base -> contact line)
    cv2.watershed(cv2.GaussianBlur(img, (0, 0), 0.6), mk)
    s = mk == 2
    s = ndi.binary_fill_holes(s)
    s = cv2.morphologyEx(s.astype(np.uint8), cv2.MORPH_OPEN, disk(1)).astype(bool)
    n, lb, stt, _ = cv2.connectedComponentsWithStats(s.astype(np.uint8))
    return lb == (1 + np.argmax(stt[1:, 4])), fg, g


def qa_core(lab, m):
    """QA's measure: 5-px-eroded core, L* 10-90 percentile band, median"""
    core = cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    px = lab[core]
    lo, hi = np.percentile(px[:, 0], [10, 90])
    return np.median(px[(px[:, 0] >= lo) & (px[:, 0] <= hi)], 0)


def main():
    src = W.still('R-nordic-master-studio-still-trinket-dish-2')['path']
    v2 = src.replace('trinket-dish-2.webp', 'trinket-dish-2-v2.webp')
    dst = src.replace('trinket-dish-2.webp', 'trinket-dish-2-v3.webp')
    if '--trial' in sys.argv:                              # iterate in scratch; the repo file is written once
        dst = os.path.join(OUTD, 'v3-trial.webp')
        if os.path.exists(dst):
            os.remove(dst)
    if os.path.exists(dst):
        raise SystemExit(f'{dst} exists: never overwrite')
    h_src, h_v2 = sha(src), sha(v2)
    rgb = np.asarray(Image.open(src).convert('RGB'))
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    lab = to_lab(bgr)
    m2 = v2_mask(lab)
    s, fg, g = silhouette(lab, m2, bgr)
    # inward feather: 1 at >= 1.5 px inside, 0 at the edge; nothing outside the silhouette is touched
    din = ndi.distance_transform_edt(s)
    w = np.clip((din - 0.5) / 1.0, 0, 1).astype(np.float32)
    w[~s] = 0
    sel = w > 0
    me = cv2.erode(s.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)
    mc0 = main_colour(lab, me)
    tL = float(mc0[0] + 8.0)
    new, k = P10.recolour_lab(lab, sel, mc0, tL, P10.TRAY['target_ab'], shoulder=88.0)
    new = lab * (1 - w[..., None]) + new * w[..., None]
    out = from_lab(new)
    out[~sel] = bgr[~sel]                                  # exact: no rounding drift outside the weight
    os.makedirs(OUTD, exist_ok=True)
    Image.fromarray(cv2.cvtColor(out, cv2.COLOR_BGR2RGB)).save(dst, 'WEBP', lossless=True, quality=100, method=6)
    back_bgr = cv2.cvtColor(np.asarray(Image.open(dst).convert('RGB')), cv2.COLOR_RGB2BGR)
    back = to_lab(back_bgr)
    v2bgr = cv2.cvtColor(np.asarray(Image.open(v2).convert('RGB')), cv2.COLOR_RGB2BGR)
    v2lab = to_lab(v2bgr)
    chg = np.abs(back_bgr.astype(int) - bgr.astype(int)).max(2) > 0
    chg_v2 = np.abs(v2bgr.astype(int) - bgr.astype(int)).max(2) > 0
    dout = ndi.distance_transform_edt(~s)
    ring = lambda a, b: (dout >= a) & (dout <= b)
    mcw = main_colour(back, me)
    qc = qa_core(back, s)
    card = P10.CARD
    ys, xs = np.where(chg)
    # R10-1 profiles: right outer wall (rows 215-265, columns 392-412) and under the base (column 150, rows 300-345)
    prof_right = {int(y): dict(orig=[round(float(v), 1) for v in lab[y, 392:413, 0]],
                               v2=[round(float(v), 1) for v in v2lab[y, 392:413, 0]],
                               v3=[round(float(v), 1) for v in back[y, 392:413, 0]],
                               edge_x=int(np.where(s[y])[0].max()) if s[y].any() else None) for y in (220, 240, 260)}
    prof_base = {int(x): dict(orig=[round(float(v), 1) for v in lab[300:346, x, 0]],
                              v2=[round(float(v), 1) for v in v2lab[300:346, x, 0]],
                              v3=[round(float(v), 1) for v in back[300:346, x, 0]],
                              edge_y=int(np.where(s[:, x])[0].max()) if s[:, x].any() else None) for x in (150, 250, 330)}
    # fringe test: the -v2 fault was a strip of shadow lifted inside the mask. In -v3: (a) 0 px changed outside the
    # silhouette; (b) the strip -v2 lifted (changed in -v2, outside the -v3 silhouette) is identical to the original;
    # (c) the step across the edge: L* just inside (1-3 px) minus just outside (1-3 px) along the right wall and the base,
    #     original vs -v3 (a pale outline would show as a lighter band just outside, which is impossible here by (a))
    strip = chg_v2 & ~s
    din_b = din
    inn = s & (din_b >= 1) & (din_b <= 3)
    outr = ring(1, 3)
    rw = (np.mgrid[:512, :512][1] >= 380) & (np.mgrid[:512, :512][0] >= 180) & (np.mgrid[:512, :512][0] <= 290)
    bs = (np.mgrid[:512, :512][0] >= 290)
    step = {}
    for nm, R in (('right_wall', rw), ('base', bs)):
        step[nm] = dict(orig=round(float(lab[inn & R, 0].mean() - lab[outr & R, 0].mean()), 2),
                        v2=round(float(v2lab[inn & R, 0].mean() - v2lab[outr & R, 0].mean()), 2),
                        v3=round(float(back[inn & R, 0].mean() - back[outr & R, 0].mean()), 2),
                        outside_ring_dL_v3=round(float(np.abs(back[outr & R, 0] - lab[outr & R, 0]).max()), 3),
                        outside_ring_dL_v2=round(float((v2lab[outr & R, 0] - lab[outr & R, 0]).mean()), 2))
    far = dout > 120
    rec = dict(op='still R10-1', tool='scripts/render/fb128_r11/still11.py', src=os.path.relpath(src, W.REPO),
               src_sha256=h_src, v2=os.path.relpath(v2, W.REPO), v2_sha256=h_v2, out=os.path.relpath(dst, W.REPO),
               out_sha256=sha(dst), untouched=dict(src=sha(src) == h_src, v2=sha(v2) == h_v2),
               ruling='status/design-rulings-fb130.json rulings.6_MB0_MB1_trinket_tray',
               target=dict(hex=P10.CARD_HEX, a=P10.TRAY['target_ab'][0], b=P10.TRAY['target_ab'][1], L_lift=8.0, shoulder=88.0),
               mask=dict(v2_px=int(m2.sum()), seed_px=int(fg.sum()), silhouette_px=int(s.sum()),
                         v2_minus_v3_px=int((m2 & ~s).sum()), v3_minus_v2_px=int((s & ~m2).sum()),
                         how=f'seed = the round-10 mask eroded {ERODE} px; background = outside it dilated 2 px; watershed (OpenCV) on '
                             'the still (blur sigma 0.6); holes filled, opened 1 px; inward feather '
                             '1 px (0 at the edge, 1 from 1.5 px inside)'),
               colour=dict(before=P10.de_report(mc0, mc0[0]), after_webp=P10.de_report(mcw, mcw[0]),
                           qa_core_after=dict(lab=[round(float(v), 2) for v in qc],
                                              de00_L_shift=round(float(de00(np.array([card[0], qc[1], qc[2]]), card)), 2)),
                           chroma_ratio=round(float(k), 4)),
               changed=dict(px=int(chg.sum()), outside_silhouette_px=int((chg & ~s).sum()),
                            bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None,
                            v2_strip_px=int(strip.sum()), v2_strip_identical_to_original=bool((~chg[strip]).all()),
                            ring_1_40_max_dRGB=int(np.abs(back_bgr[ring(1, 40)].astype(int) - bgr[ring(1, 40)].astype(int)).max())),
               edge_step_L=step, backdrop=dict(before=[round(float(v), 2) for v in np.median(lab[far], 0)],
                                               after=[round(float(v), 2) for v in np.median(back[far], 0)]),
               profiles=dict(right_wall_x392_412=prof_right, base_y300_345=prof_base))
    json.dump(rec, open(os.path.join(OUTD, 'still11.json'), 'w'), indent=1, default=float)
    # eye: x1 / x2 / x4 crops, original | -v2 | -v3, plus the silhouette outline (separate)
    def crop(im, b, z):
        x0, y0, x1, y1 = b
        return cv2.resize(im[y0:y1, x0:x1], ((x1 - x0) * z, (y1 - y0) * z), interpolation=cv2.INTER_NEAREST)
    rows = []
    for b, z in (((0, 0, 512, 512), 1), ((300, 180, 430, 300), 4), ((100, 270, 260, 350), 4), ((60, 120, 430, 360), 2)):
        tiles = [crop(x, b, z) for x in (bgr, v2bgr, back_bgr)]
        ol = back_bgr.copy()
        e = s & ~cv2.erode(s.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
        ol[e] = (0, 0, 255)
        tiles.append(crop(ol, b, z))
        rows.append(np.hstack([np.pad(t, ((4, 4), (4, 4), (0, 0)), constant_values=255) for t in tiles]))
    for i, r in enumerate(rows):
        cv2.imwrite(os.path.join(OUTD, f'eye{i}.png'), r)
    print(json.dumps({k: rec[k] for k in ('mask', 'colour', 'changed', 'edge_step_L', 'backdrop')}, indent=1, default=float))


if __name__ == '__main__':
    main()
