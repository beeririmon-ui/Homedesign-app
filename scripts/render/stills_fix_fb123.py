"""stills_fix_fb123.py: the code fixes (0 calls) of three FB122 eye rejects (studio-stills 6). Our own Gemini stills only;
no supplier image is read here (the target colours were measured beforehand, in $HD_SCRATCH with python3 -I).

usage: python3 scripts/render/stills_fix_fb123.py <out dir>
  shower-stool-1     the backdrop: the room corner and window light in the top-left are replaced by the backdrop's own
                     tone, row by row (sampled from the clean right side of the same row); the product is not touched
  wall-sconce-1      the wall plate and the arm (dark walnut) to the SKU's pale natural wood, a Lab mapping on a mask of
                     the dark warm-brown wood pixels only (not the bamboo globe, not the black cord); colourfix2.py greyed the grain
  shower-curtain-7   mid denim blue to the card's navy #2A3657, colourfix2.py on the product mask
Each output is <out>/<job id>.png with a <job id>.fix.json record (the input sha256, the method, the numbers).
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402

SRC = C.rp('assets', 'renders', 'fb122-stills-retakes-2026-12-18')
CF2 = C.rp('assets', 'renders', 'tools', 'wheel', 'colourfix2.py')


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def lab_of(im):
    return cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2Lab)


def backdrop_mask(lab):
    """the backdrop: light, low chroma, warm (the take's own backdrop is about L 89, a 2, b 7)"""
    return (lab[..., 0] > 80) & (np.abs(lab[..., 1]) < 5) & (lab[..., 2] > 2) & (lab[..., 2] < 14)


def product_mask(im):
    lab = lab_of(im)
    bg = backdrop_mask(lab)
    pm = (~bg).astype(np.uint8)
    pm = cv2.morphologyEx(pm, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lbl, st, _ = cv2.connectedComponentsWithStats(pm)
    if n > 1:
        k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
        pm = (lbl == k).astype(np.uint8)
    pm = cv2.morphologyEx(pm, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    return pm > 0


def colourfix(src, dst, mask, target, why):
    shutil.copy2(src, dst)
    cv2.imwrite(dst.replace('.png', '-mask.png'), (mask * 255).astype(np.uint8))
    json.dump({}, open(dst.replace('.png', '.json'), 'w'))
    r = subprocess.run([sys.executable, '-I', '-B', CF2, dst, str(target[0]), str(target[1]), str(target[2]), why], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-400:])
    rec = json.load(open(dst.replace('.png', '.json')))
    os.remove(dst.replace('.png', '.json'))
    os.remove(dst.replace('.png', '-mask.png'))
    return rec.get('colour_fix')


def fix_stool(src, dst):
    im = cv2.imread(src)
    h, w = im.shape[:2]
    prod = product_mask(im)
    keep = cv2.dilate(prod.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
    region = np.zeros((h, w), bool)
    region[: int(0.70 * h), : int(0.34 * w)] = True
    region &= ~keep
    # a smooth backdrop model (2nd-order polynomial in x, y per BGR channel) fitted on the clean backdrop outside the region
    fitm = ~keep & ~cv2.dilate(region.astype(np.uint8), np.ones((41, 41), np.uint8)).astype(bool)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn, yn = xx / w, yy / h
    A = np.stack([np.ones_like(xn), xn, yn, xn * yn, xn ** 2, yn ** 2], -1)
    sel = fitm[::4, ::4]
    Af = A[::4, ::4][sel]
    model = np.zeros_like(im, dtype=np.float32)
    for c in range(3):
        coef, *_ = np.linalg.lstsq(Af, im[::4, ::4, c][sel].astype(np.float32), rcond=None)
        model[..., c] = A @ coef
    wgt = cv2.GaussianBlur(region.astype(np.float32), (0, 0), 14)[..., None]
    wgt[keep] = 0
    out = model * wgt + im.astype(np.float32) * (1 - wgt)
    cv2.imwrite(dst, np.clip(np.rint(out), 0, 255).astype(np.uint8))
    return dict(method='top-left backdrop region (x < 0.34, y < 0.70, outside the product + 12 px) replaced by a smooth 2nd-order backdrop '
                       'model fitted on the clean backdrop of the same take, 14 px soft seam; product pixels unchanged',
                changed_px=int(region.sum()))


def fix_corner(src, dst, x1=0.22, y1=0.40):
    """a studio prop (a softbox edge) in the top-left corner: the same backdrop model as fix_stool, on x < x1, y < y1"""
    im = cv2.imread(src)
    h, w = im.shape[:2]
    lab = lab_of(im)
    dark = (lab[..., 0] < 80) | (np.abs(lab[..., 1]) > 6)
    region = np.zeros((h, w), bool)
    region[: int(y1 * h), : int(x1 * w)] = True
    prod = product_mask(im) & ~region
    keep = cv2.dilate(prod.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0
    region &= ~keep
    fitm = ~keep & ~cv2.dilate(region.astype(np.uint8), np.ones((41, 41), np.uint8)).astype(bool) & ~dark
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn, yn = xx / w, yy / h
    A = np.stack([np.ones_like(xn), xn, yn, xn * yn, xn ** 2, yn ** 2], -1)
    sel = fitm[::4, ::4]
    model = np.zeros_like(im, dtype=np.float32)
    for c in range(3):
        coef, *_ = np.linalg.lstsq(A[::4, ::4][sel], im[::4, ::4, c][sel].astype(np.float32), rcond=None)
        model[..., c] = A @ coef
    wgt = cv2.GaussianBlur(cv2.dilate(region.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(np.float32), (0, 0), 8)[..., None]
    wgt[keep] = 0
    out = model * wgt + im.astype(np.float32) * (1 - wgt)
    cv2.imwrite(dst, np.clip(np.rint(out), 0, 255).astype(np.uint8))
    return dict(method=f'top-left corner (x < {x1}, y < {y1}) outside the product replaced by a smooth 2nd-order backdrop model fitted on the '
                       'clean backdrop of the same take, 8 px soft seam; the product pixels unchanged', changed_px=int(region.sum()))


def fix_sconce(src, dst):
    im = cv2.imread(src)
    lab = lab_of(im)
    prod = product_mask(im)
    wood = prod & (lab[..., 0] < 62) & (lab[..., 0] > 15) & (lab[..., 1] > 8) & (lab[..., 2] > 10)
    h, w = im.shape[:2]
    # the plate and the arm are left of and above the globe; the globe (bamboo) is lighter and more yellow
    wood &= ~((lab[..., 0] > 55) & (lab[..., 2] > 30))
    wood = cv2.morphologyEx(wood.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lbl, st, _ = cv2.connectedComponentsWithStats(wood)
    keep = np.zeros_like(wood)
    for k in range(1, n):
        if st[k, cv2.CC_STAT_AREA] > 2000:
            keep[lbl == k] = 1
    # colourfix2.py (L* scaled x1.6, a*, b* shifted) turned the grain grey-green: the dark grain lines are scaled with it. Here the
    # same targets, the texture's spread compressed (L* 0.55, a*/b* 0.5) so the pale wood keeps a soft grain
    m = keep > 0
    L0, a0, b0 = [float(np.median(lab[m][:, i])) for i in range(3)]
    new = lab.copy()
    new[..., 0] = np.clip(58.6 + (lab[..., 0] - L0) * 0.55, 0, 100)
    new[..., 1] = 5.0 + (lab[..., 1] - a0) * 0.5
    new[..., 2] = 17.5 + (lab[..., 2] - b0) * 0.5
    wgt = cv2.GaussianBlur(cv2.erode(keep, np.ones((3, 3), np.uint8)).astype(np.float32), (0, 0), 1.0)[..., None]
    rgb = cv2.cvtColor(new, cv2.COLOR_Lab2BGR) * wgt + im.astype(np.float32) / 255 * (1 - wgt)
    cv2.imwrite(dst, np.clip(np.rint(rgb * 255), 0, 255).astype(np.uint8))
    return dict(method='wood mask (product pixels with L 15-62, a > 8, b > 10, not the yellow bamboo; components > 2000 px) mapped in Lab to '
                       'the SKU arm colour L 58.6 a 5.0 b 17.5 (measured on the SKU photo, arm crop), the grain spread compressed '
                       '(L x0.55, a/b x0.5); colourfix2.py tried first and rejected by eye (the grain went grey-green)',
                mask_px=int(keep.sum()), main_before=[round(L0, 1), round(a0, 1), round(b0, 1)])


def fix_curtain(src, dst):
    im = cv2.imread(src)
    prod = product_mask(im)
    px = np.uint8([[[0x57, 0x36, 0x2A]]])  # #2A3657 in BGR
    t = cv2.cvtColor(px.astype(np.float32) / 255, cv2.COLOR_BGR2Lab)[0, 0]
    rec = colourfix(src, dst, prod, (round(float(t[0]), 1), round(float(t[1]), 1), round(float(t[2]), 1)),
                    'FB122 eye reject: mid denim blue; the SKU is navy (card dominant_hex #2A3657)')
    return dict(method='colourfix2.py on the product mask toward the card navy #2A3657', target_lab=[round(float(x), 1) for x in t],
                mask_px=int(prod.sum()), colour_fix=rec)


# wall-sconce-1: both code fixes were rejected by eye (colourfix2 greyed the grain; the Lab mapping left grey wood with dark
# streaks), so it goes to one t2i take with a rewritten prompt instead (stills_fb123.py reject_retries). fix_sconce is kept
# for the record and can be run by name: python3 scripts/render/stills_fix_fb123.py <out> --sconce
FIXES = {'R-boho-bath-studio-still-shower-stool-1': fix_stool, 'R-mediterranean-bath-studio-still-shower-curtain-7': fix_curtain}


# FB123 takes with a studio prop in the frame (the raw take in $HD_SCRATCH/fb123-new/raw)
FIXES_NEW = {'R-modern-country-hall-studio-still-ceiling-lights-1': fix_corner}


def main(argv):
    out = argv[0] if os.path.isabs(argv[0]) else C.rp(argv[0])
    os.makedirs(out, exist_ok=True)
    todo = dict(FIXES, **({'R-boho-boy-studio-still-wall-sconce-1': fix_sconce} if '--sconce' in argv else {}))
    todo.update(FIXES_NEW)
    for jid, fn in todo.items():
        src = os.path.join(SRC, jid + '.png') if jid not in FIXES_NEW else os.path.join(C.scratch_root(), 'fb123-new', 'raw', jid + '.png')
        dst = os.path.join(out, jid + '.png')
        rec = fn(src, dst)
        rec.update(job=jid, input=os.path.relpath(src, C.rp()) if src.startswith(C.rp()) else '$HD_SCRATCH/fb123-new/raw/' + jid + '.png', input_sha256=sha(src), output_sha256=sha(dst), calls=0, date='2026-12-19')
        C.save_json(os.path.join(out, jid + '.fix.json'), rec)
        print(jid, json.dumps(rec)[:300])


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
